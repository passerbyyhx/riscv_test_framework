from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest
import os
import stat

from web_console.history import HistoryStore, DatabaseManager, CredentialStorageError


class FakeSecureKeyring:
    def __init__(self):
        self.values = {}

    def set_password(self, service, username, password):
        self.values[service, username] = password

    def get_password(self, service, username):
        return self.values.get((service, username))

    def delete_password(self, service, username):
        self.values.pop((service, username), None)


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.store = HistoryStore(self.root / 'state')

    def tearDown(self):
        self.temp.cleanup()

    def test_save_is_durable_idempotent_and_conflicts_are_explicit(self):
        report = {'run_id': 'run-1', 'status': 'PASS', 'cases': [], 'sum': 2**64}
        first = self.store.save(report)
        self.assertEqual(first['id'], self.store.save(report, source='csv')['id'])
        reopened = HistoryStore(self.root / 'state')
        self.assertEqual(reopened.get_report('run-1'), report)
        self.assertEqual(len(reopened.list_reports()), 1)
        with self.assertRaises(ValueError):
            reopened.save({**report, 'status': 'FAIL'})

    def test_sqlite_backfill_after_disconnection_does_not_duplicate_runs(self):
        database = self.root / 'external' / 'history.sqlite3'
        manager = DatabaseManager(self.root / 'state')
        self.store.save({'run_id': 'before-connect', 'status': 'PASS', 'cases': []})
        connection = manager.connect({'type': 'sqlite', 'file_path': str(database), 'name': 'Lab'})
        self.assertEqual(manager.sync()['synced'], 1)
        self.assertEqual(manager.sync()['synced'], 0)
        moved = database.with_suffix('.offline')
        database.rename(moved)
        self.store.save({'run_id': 'during-outage', 'status': 'FAIL', 'cases': []})
        result = manager.sync()
        self.assertEqual(result['status'], 'PENDING')
        self.assertEqual(len(self.store.list_reports()), 2)
        self.assertFalse(database.exists())
        moved.rename(database)
        self.assertEqual(manager.sync()['synced'], 1)
        self.assertEqual(len(manager.history()), 2)
        self.assertEqual(DatabaseManager(self.root/'state').status()['active_id'], connection['id'])
        with closing(sqlite3.connect(database)) as handle:
            self.assertEqual(handle.execute('SELECT COUNT(*) FROM riscv_test_reports').fetchone()[0], 2)

    def test_saved_remote_secrets_are_only_in_the_keyring(self):
        keyring = FakeSecureKeyring()
        manager = DatabaseManager(self.root/'state', keyring_backend=keyring)
        connection = manager.save_connection({'type': 'mysql', 'host': 'server.example',
            'database': 'tests', 'username': 'tester', 'password': 'unique-secret-921'})
        self.assertTrue(connection['credential_saved'])
        all_text = '\n'.join(p.read_text(errors='ignore') for p in (self.root/'state').rglob('*') if p.is_file())
        self.assertNotIn('unique-secret-921', all_text)
        self.assertNotIn('password', str(manager.list_connections()).lower())
        self.assertIn('unique-secret-921', keyring.values.values())

    def test_missing_secure_keyring_does_not_fall_back_to_plaintext(self):
        manager = DatabaseManager(self.root/'state', keyring_backend=False)
        with self.assertRaises(CredentialStorageError):
            manager.save_connection({'type': 'mysql', 'host': 'localhost', 'database': 'tests',
                                     'username': 'tester', 'password': 'never-plaintext'})
        self.assertEqual(manager.list_connections(), [])

    def test_syncing_a_nonactive_connection_reports_its_own_pending_count(self):
        manager = DatabaseManager(self.root/'state')
        self.store.save({'run_id': 'shared-run', 'status': 'PASS', 'cases': []})
        first = manager.connect({'type': 'sqlite', 'file_path': str(self.root/'one.sqlite')})
        manager.connect({'type': 'sqlite', 'file_path': str(self.root/'two.sqlite')})
        result = manager.sync(first['id'])
        self.assertEqual(result['synced'], 1)
        self.assertEqual(result['pending'], 0)
        self.assertEqual(manager.status()['pending'], 1)

    def test_remote_identity_conflict_preserves_local_and_remote_evidence(self):
        manager = DatabaseManager(self.root/'state')
        database = self.root/'conflict.sqlite'
        manager.connect({'type': 'sqlite', 'file_path': str(database)})
        self.store.save({'run_id': 'same-id', 'status': 'PASS', 'cases': []})
        with closing(sqlite3.connect(database)) as handle:
            with handle:
                handle.execute('INSERT INTO riscv_test_reports VALUES (?,?,?,?,?)',
                               ('same-id', 'different-hash', '{"status":"FAIL"}', 'external', '2026-01-01'))
        result = manager.sync()
        self.assertEqual(result['status'], 'CONFLICT')
        self.assertEqual(result['conflicts'], 1)
        self.assertEqual(self.store.get_report('same-id')['status'], 'PASS')
        with closing(sqlite3.connect(database)) as handle:
            self.assertEqual(handle.execute('SELECT payload_sha256 FROM riscv_test_reports').fetchone()[0], 'different-hash')

    def test_connection_test_does_not_create_a_database(self):
        database = self.root/'not-created.sqlite'
        result = DatabaseManager(self.root/'state').test({'type': 'sqlite', 'file_path': str(database)})
        self.assertEqual(result['status'], 'NOT_INITIALIZED')
        self.assertFalse(database.exists())

    def test_saved_destination_is_immutable_and_a_new_connection_backfills_independently(self):
        manager = DatabaseManager(self.root/'state')
        first = manager.connect({'type': 'sqlite', 'file_path': str(self.root/'one.sqlite')})
        self.store.save({'run_id': 'original-run', 'status': 'PASS', 'cases': []})
        self.assertEqual(manager.sync()['synced'], 1)
        changed = {**first, 'file_path': str(self.root/'two.sqlite')}
        for operation in (manager.save_connection, manager.connect):
            with self.subTest(operation=operation.__name__):
                with self.assertRaisesRegex(ValueError, 'New connection'):
                    operation(changed)
        self.assertFalse((self.root/'two.sqlite').exists())
        self.assertEqual(manager.status()['synced'], 1)
        manager.save_connection({**first, 'name': 'Renamed history'})
        second = manager.connect({'type': 'sqlite', 'file_path': str(self.root/'two.sqlite')})
        self.assertNotEqual(first['id'], second['id'])
        self.assertEqual(manager.sync()['synced'], 1)
        self.assertEqual([r['run_id'] for r in manager.history()], ['original-run'])

    @unittest.skipIf(os.name == 'nt', 'POSIX directory permissions')
    def test_connecting_external_sqlite_preserves_existing_parent_permissions(self):
        parent = self.root / 'shared-directory'
        parent.mkdir()
        parent.chmod(0o755)
        DatabaseManager(self.root/'state').connect({'type':'sqlite', 'file_path':str(parent/'tests.sqlite')})
        self.assertEqual(stat.S_IMODE(parent.stat().st_mode), 0o755)


if __name__ == '__main__':
    unittest.main()
