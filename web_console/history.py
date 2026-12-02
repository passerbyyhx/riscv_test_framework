"""Private local evidence storage and optional test-history database synchronization."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import ssl
import threading
import uuid

from web_console.report_io import validate_report

TABLE = 'riscv_test_reports'
_KEYRING_SERVICE = 'riscv-test-framework.console.database'
_CONFIG_LOCK = threading.RLock()


class CredentialStorageError(RuntimeError):
    """A secure credential store is unavailable; plaintext fallback is prohibited."""


class DatabaseUnavailable(RuntimeError):
    """A configured history database cannot currently be used."""


def _now():
    return datetime.now(timezone.utc).isoformat()


def _directory(path):
    # Existing parents may be user-selected shared folders, not framework-owned.
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    return path


def _write_json(path, value):
    _directory(path.parent)
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.pending')
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
            json.dump(value, stream, ensure_ascii=False, allow_nan=False, indent=2)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def _display_metadata(report):
    """Project recorded naming fields without device identifiers or evidence payloads."""
    configuration = report.get('configuration')
    configuration = configuration if isinstance(configuration, dict) else {}
    metadata = {}
    groups = configuration.get('groups')
    if isinstance(groups, list):
        metadata['groups'] = [group for group in groups if isinstance(group, str) and group]
    catalog_id = configuration.get('catalog_id')
    if isinstance(catalog_id, str) and catalog_id:
        metadata['catalog_id'] = catalog_id
    boards = configuration.get('boards')
    if isinstance(boards, list):
        metadata['boards'] = []
        for board in boards:
            if not isinstance(board, dict):
                continue
            display = {}
            if isinstance(board.get('profile_id'), str) and board['profile_id']:
                display['profile_id'] = board['profile_id']
            snapshot = board.get('snapshot')
            if isinstance(snapshot, dict):
                names = {key: snapshot[key] for key in ('model', 'name')
                         if isinstance(snapshot.get(key), str) and snapshot[key]}
                if names:
                    display['snapshot'] = names
            if display:
                metadata['boards'].append(display)
    started_at = report.get('started_at')
    if isinstance(started_at, str) and started_at:
        metadata['started_at'] = started_at
    return metadata


def _summary(report, run_id, source, created_at, digest, sync_status='LOCAL_ONLY'):
    return {'id': run_id, 'run_id': run_id, 'status': report.get('status', 'UNKNOWN'),
            'source': source, 'created_at': created_at, 'finished_at': report.get('finished_at'),
            'target': report.get('target'), 'provider': report.get('provider'),
            'case_count': len(report.get('cases', [])), 'counts': report.get('counts', {}),
            'sha256': digest, 'sync_status': sync_status,
            'display_metadata': _display_metadata(report)}


class HistoryStore:
    """Canonical local reports remain available when an external database is down."""

    def __init__(self, state_dir):
        self.state_dir = Path(state_dir).resolve()
        self.directory = _directory(self.state_dir / 'history')
        self.path = self.directory / 'reports.sqlite3'
        with self._connection() as connection:
            connection.executescript('''
                CREATE TABLE IF NOT EXISTS reports (
                    run_id TEXT PRIMARY KEY, payload_sha256 TEXT NOT NULL,
                    report_json TEXT NOT NULL, summary_json TEXT NOT NULL,
                    source TEXT NOT NULL, created_at TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS preferences (key TEXT PRIMARY KEY, value TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS outbox (
                    connection_id TEXT NOT NULL, run_id TEXT NOT NULL,
                    state TEXT NOT NULL DEFAULT 'PENDING', last_error TEXT,
                    updated_at TEXT NOT NULL, PRIMARY KEY (connection_id, run_id),
                    FOREIGN KEY (run_id) REFERENCES reports(run_id));
            ''')
        if os.name != 'nt':
            self.path.chmod(0o600)

    @contextmanager
    def _connection(self):
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute('PRAGMA foreign_keys=ON')
            connection.execute('PRAGMA busy_timeout=10000')
            with connection:
                yield connection
        finally:
            connection.close()

    def _active_id(self, connection):
        row = connection.execute("SELECT value FROM preferences WHERE key='active_connection'").fetchone()
        return row['value'] if row and row['value'] else None

    def save(self, report, source='run'):
        encoded = validate_report(report)
        digest = sha256(encoded.encode('utf-8')).hexdigest()
        run_id = report.get('run_id', report.get('id')) or 'import-' + digest[:24]
        if not isinstance(run_id, str) or not run_id.strip() or len(run_id) > 255:
            raise ValueError('Report run_id must be a nonempty string of at most 255 characters')
        if not isinstance(source, str) or len(source) > 64:
            raise ValueError('Report source must be a short string')
        created = _now()
        summary = _summary(report, run_id, source, created, digest)
        with self._connection() as connection:
            connection.execute('BEGIN IMMEDIATE')
            prior = connection.execute('SELECT payload_sha256,summary_json FROM reports WHERE run_id=?', (run_id,)).fetchone()
            if prior:
                if prior['payload_sha256'] != digest:
                    raise ValueError('A report with this run ID already contains different evidence')
                summary = json.loads(prior['summary_json'])
            else:
                connection.execute('INSERT INTO reports VALUES (?,?,?,?,?,?)',
                                   (run_id, digest, encoded, json.dumps(summary), source, created))
            active = self._active_id(connection)
            if active:
                connection.execute('INSERT OR IGNORE INTO outbox (connection_id,run_id,updated_at) VALUES (?,?,?)',
                                   (active, run_id, created))
                row = connection.execute('SELECT state FROM outbox WHERE connection_id=? AND run_id=?', (active, run_id)).fetchone()
                summary['sync_status'] = row['state']
        return summary

    def list_reports(self, limit=200, offset=0):
        limit, offset = _pagination(limit, offset)
        with self._connection() as connection:
            active = self._active_id(connection)
            # Legacy summaries are enriched only in the response. SQLite projects
            # small naming fields so Python never loads their large case arrays.
            rows = connection.execute('''SELECT r.summary_json,o.state AS sync_state,
                CASE WHEN json_type(r.summary_json,'$.display_metadata') IS NOT 'object'
                    THEN json_extract(r.report_json,'$.configuration.groups',
                                      '$.configuration.catalog_id','$.started_at')
                END AS display_fields,
                CASE WHEN json_type(r.summary_json,'$.display_metadata') IS NOT 'object'
                          AND json_type(r.report_json,'$.configuration.boards')='array'
                    THEN (SELECT json_group_array(json_object(
                        'profile_id',json_extract(b.value,'$.profile_id'),
                        'snapshot',json_object('model',json_extract(b.value,'$.snapshot.model'),
                                               'name',json_extract(b.value,'$.snapshot.name'))))
                        FROM json_each(r.report_json,'$.configuration.boards') b
                        WHERE b.type='object')
                END AS display_boards
                FROM reports r '''
                'LEFT JOIN outbox o ON o.run_id=r.run_id AND o.connection_id=? '
                'ORDER BY r.created_at DESC,r.run_id LIMIT ? OFFSET ?', (active or '', limit, offset)).fetchall()
        result = []
        for row in rows:
            summary = json.loads(row['summary_json'])
            if not isinstance(summary.get('display_metadata'), dict):
                groups, catalog_id, started_at = json.loads(row['display_fields'])
                boards = json.loads(row['display_boards']) if row['display_boards'] is not None else None
                summary['display_metadata'] = _display_metadata({
                    'configuration': {'groups': groups, 'catalog_id': catalog_id, 'boards': boards},
                    'started_at': started_at})
            summary['sync_status'] = row['sync_state'] or 'LOCAL_ONLY'
            result.append(summary)
        return result

    def get_report(self, run_id):
        with self._connection() as connection:
            row = connection.execute('SELECT report_json FROM reports WHERE run_id=?', (str(run_id),)).fetchone()
        if row is None:
            raise KeyError('Report not found')
        return json.loads(row['report_json'])


def _pagination(limit, offset):
    if type(limit) is not int or type(offset) is not int or not 1 <= limit <= 2000 or offset < 0:
        raise ValueError('Use a limit from 1 to 2000 and a nonnegative offset')
    return limit, offset


class _SQLiteBackend:
    def __init__(self, config, create=False):
        self.path = Path(config['file_path'])
        if create:
            _directory(self.path.parent)
            self.connection = sqlite3.connect(self.path, timeout=config['connection_timeout'])
        else:
            # URI read-write mode deliberately does not create a missing outage file.
            self.connection = sqlite3.connect(self.path.as_uri() + '?mode=rw', uri=True,
                                             timeout=config['connection_timeout'])
        self.connection.row_factory = sqlite3.Row
        self.connection.execute('PRAGMA busy_timeout=10000')

    def close(self):
        self.connection.close()

    def check(self):
        self.connection.execute('SELECT 1').fetchone()
        present = self.connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (TABLE,)).fetchone()
        if present:
            names = {row['name'] for row in self.connection.execute('PRAGMA table_info(riscv_test_reports)')}
            if not {'run_id', 'payload_sha256', 'report_json', 'source', 'saved_at'} <= names:
                raise DatabaseUnavailable('Existing test-history table has an incompatible schema')
            self.connection.execute('SELECT run_id FROM riscv_test_reports LIMIT 1').fetchone()
        return bool(present)

    def initialize(self):
        self.connection.execute('''CREATE TABLE IF NOT EXISTS riscv_test_reports (
            run_id TEXT PRIMARY KEY, payload_sha256 TEXT NOT NULL,
            report_json TEXT NOT NULL, source TEXT NOT NULL, saved_at TEXT NOT NULL)''')
        self.connection.commit()
        self.check()
        # Check write permission without persisting a fake test result.
        self.connection.execute('BEGIN IMMEDIATE')
        try:
            self.connection.execute('INSERT INTO riscv_test_reports VALUES (?,?,?,?,?)',
                ('connection-check-' + uuid.uuid4().hex, '0'*64, '{}', 'connection-check', _now()))
        finally:
            self.connection.rollback()

    def write(self, row):
        with self.connection:
            self.connection.execute('BEGIN IMMEDIATE')
            prior = self.connection.execute('SELECT payload_sha256 FROM riscv_test_reports WHERE run_id=?', (row['run_id'],)).fetchone()
            if prior:
                if prior['payload_sha256'] != row['payload_sha256']:
                    raise ValueError('Remote run ID conflicts with different evidence')
                return False
            self.connection.execute('INSERT INTO riscv_test_reports VALUES (?,?,?,?,?)',
                (row['run_id'], row['payload_sha256'], row['report_json'], row['source'], row['created_at']))
        return True

    def read(self, run_id=None, limit=200, offset=0):
        if run_id is not None:
            row = self.connection.execute('SELECT * FROM riscv_test_reports WHERE run_id=?', (run_id,)).fetchone()
            return [dict(row)] if row else []
        return [dict(row) for row in self.connection.execute(
            'SELECT * FROM riscv_test_reports ORDER BY saved_at DESC,run_id LIMIT ? OFFSET ?', (limit, offset))]


class _SQLAlchemyBackend:
    def __init__(self, config, secret, create=False):
        try:
            import sqlalchemy as sa
        except ImportError as error:
            raise DatabaseUnavailable('Remote history requires SQLAlchemy plus PyMySQL or pyodbc; install the database dependencies') from error
        self.sa = sa
        kind = config['type']
        query = {}
        arguments = {}
        if kind == 'mssql':
            driver = 'mssql+pyodbc'
            query = {'driver': config['driver'], 'Encrypt': 'yes' if config['encrypt'] else 'no',
                     'TrustServerCertificate': 'yes' if config['trust_server_certificate'] else 'no'}
            arguments['timeout'] = config['connection_timeout']
        else:
            driver = 'mysql+pymysql'
            arguments.update(connect_timeout=config['connection_timeout'], read_timeout=config['connection_timeout'],
                             write_timeout=config['connection_timeout'])
            if config['encrypt']:
                arguments['ssl'] = ssl.create_default_context(cafile=config.get('ssl_ca'))
        url = sa.engine.URL.create(driver, username=config['username'], password=secret,
            host=config['host'], port=config['port'], database=config['database'], query=query)
        try:
            self.engine = sa.create_engine(url, connect_args=arguments, pool_pre_ping=True, pool_recycle=300,
                                          hide_parameters=True)
        except (ImportError, ModuleNotFoundError) as error:
            raise DatabaseUnavailable('The selected database driver is not installed; install PyMySQL for MySQL or pyodbc and an ODBC driver for MSSQL') from error
        text_type = sa.UnicodeText()
        if kind == 'mysql':
            from sqlalchemy.dialects.mysql import LONGTEXT
            text_type = LONGTEXT(charset='utf8mb4')
        self.metadata = sa.MetaData()
        self.table = sa.Table(TABLE, self.metadata,
            sa.Column('run_id', sa.String(255), primary_key=True),
            sa.Column('payload_sha256', sa.String(64), nullable=False),
            sa.Column('report_json', text_type, nullable=False),
            sa.Column('source', sa.String(64), nullable=False),
            sa.Column('saved_at', sa.String(64), nullable=False))

    def close(self):
        self.engine.dispose()

    def check(self):
        with self.engine.connect() as connection:
            connection.execute(self.sa.text('SELECT 1'))
            inspector = self.sa.inspect(connection)
            present = inspector.has_table(TABLE)
            if present:
                names = {column['name'] for column in inspector.get_columns(TABLE)}
                if not {'run_id', 'payload_sha256', 'report_json', 'source', 'saved_at'} <= names:
                    raise DatabaseUnavailable('Existing test-history table has an incompatible schema')
                connection.execute(self.sa.select(self.table.c.run_id).limit(1)).fetchall()
        return present

    def initialize(self):
        self.metadata.create_all(self.engine, tables=[self.table])
        self.check()
        with self.engine.connect() as connection:
            transaction = connection.begin()
            try:
                connection.execute(self.table.insert().values(run_id='connection-check-' + uuid.uuid4().hex,
                    payload_sha256='0'*64, report_json='{}', source='connection-check', saved_at=_now()))
            finally:
                transaction.rollback()

    def write(self, row):
        def existing(connection):
            return connection.execute(self.sa.select(self.table.c.payload_sha256).where(
                self.table.c.run_id == row['run_id'])).scalar_one_or_none()
        try:
            with self.engine.begin() as connection:
                prior = existing(connection)
                if prior is not None:
                    if prior != row['payload_sha256']:
                        raise ValueError('Remote run ID conflicts with different evidence')
                    return False
                connection.execute(self.table.insert().values(run_id=row['run_id'],
                    payload_sha256=row['payload_sha256'], report_json=row['report_json'],
                    source=row['source'], saved_at=row['created_at']))
            return True
        except self.sa.exc.IntegrityError:
            with self.engine.connect() as connection:
                if existing(connection) == row['payload_sha256']:
                    return False
            raise ValueError('Remote run ID conflicts with different evidence') from None

    def read(self, run_id=None, limit=200, offset=0):
        statement = self.sa.select(self.table)
        if run_id is not None:
            statement = statement.where(self.table.c.run_id == run_id)
        else:
            statement = statement.order_by(self.table.c.saved_at.desc(), self.table.c.run_id).limit(limit).offset(offset)
        with self.engine.connect() as connection:
            return [dict(row) for row in connection.execute(statement).mappings()]


class DatabaseManager:
    """Optional database connections; configuration and secrets stay local."""

    def __init__(self, state_dir, keyring_backend=None):
        self.state_dir = Path(state_dir).resolve()
        self.store = HistoryStore(self.state_dir)
        self.config_path = _directory(self.state_dir/'connections')/'connections.json'
        self._keyring_override = keyring_backend
        self._transient = {}

    def _configs(self):
        with _CONFIG_LOCK:
            if not self.config_path.exists():
                return []
            value = json.loads(self.config_path.read_text(encoding='utf-8'))
            if value.get('schema_version') != 1 or not isinstance(value.get('connections'), list):
                raise ValueError('Local database connection settings have an unsupported schema')
            return value['connections']

    def _keyring(self):
        if self._keyring_override is False:
            raise CredentialStorageError('Secure system credential storage is unavailable; disable remembered credentials to connect for this session only')
        if self._keyring_override is not None:
            return self._keyring_override
        try:
            import keyring
            backend = keyring.get_keyring()
            candidates = getattr(backend, 'backends', [backend])
            for candidate in candidates:
                name = type(candidate).__module__.casefold()
                if name.startswith(('keyring.backends.windows', 'keyring.backends.macos',
                    'keyring.backends.secretservice', 'keyring.backends.kwallet', 'keyring.backends.libsecret')):
                    return candidate
        except Exception:
            pass
        raise CredentialStorageError('Secure system credential storage is unavailable; disable remembered credentials to connect for this session only')

    def _normalize(self, value):
        if not isinstance(value, dict):
            raise ValueError('Database configuration must be an object')
        kind = str(value.get('type', '')).lower()
        if kind not in {'sqlite', 'mysql', 'mssql'}:
            raise ValueError('Choose SQLite, MySQL, or MSSQL')
        identifier = str(value.get('id') or uuid.uuid4().hex)
        if not re_identifier(identifier):
            raise ValueError('Invalid connection identifier')
        name = str(value.get('name') or kind.upper()).strip()
        if not name or len(name) > 100:
            raise ValueError('Connection name must contain 1 to 100 characters')
        timeout = value.get('connection_timeout', 10)
        if type(timeout) is not int or not 1 <= timeout <= 120:
            raise ValueError('Connection timeout must be from 1 to 120 seconds')
        config = {'id': identifier, 'name': name, 'type': kind, 'connection_timeout': timeout,
                  'remember_password': value.get('remember_password', True)}
        if type(config['remember_password']) is not bool:
            raise ValueError('remember_password must be a boolean')
        if kind == 'sqlite':
            raw = value.get('file_path') or value.get('database')
            if not isinstance(raw, str) or not raw.strip() or raw == ':memory:' or '\x00' in raw:
                raise ValueError('SQLite requires a persistent database file path')
            path = Path(raw).expanduser()
            if not path.is_absolute():
                path = self.state_dir/'test-databases'/path
            config['file_path'] = str(path.resolve())
        else:
            for key in ('host', 'database', 'username'):
                field = value.get(key)
                if not isinstance(field, str) or not field.strip() or len(field) > 255 or '\x00' in field:
                    raise ValueError('Remote database host, database, and username are required')
                config[key] = field.strip()
            port = value.get('port', 3306 if kind == 'mysql' else 1433)
            if type(port) is not int or not 1 <= port <= 65535:
                raise ValueError('Database port must be from 1 to 65535')
            config['port'] = port
            for key, default in [('encrypt', True), ('trust_server_certificate', False)]:
                config[key] = value.get(key, default)
                if type(config[key]) is not bool:
                    raise ValueError('Database encryption settings must be boolean')
            config['driver'] = str(value.get('driver') or 'ODBC Driver 18 for SQL Server')
            if len(config['driver']) > 120 or any(c in config['driver'] for c in ';{}\x00'):
                raise ValueError('Invalid ODBC driver name')
            if value.get('ssl_ca'):
                config['ssl_ca'] = str(Path(value['ssl_ca']).expanduser().resolve())
        return config

    def _public(self, config, active_id=None):
        return {**{key: value for key, value in config.items() if key not in {'remember_password', 'credential_ref'}},
                'credential_saved': bool(config.get('credential_ref')), 'active': config['id'] == active_id}

    def _resolve(self, value):
        if isinstance(value, str):
            for config in self._configs():
                if config['id'] == value:
                    return config, self._secret(config)
            raise KeyError('Database connection not found')
        config = self._normalize(value)
        if value.get('id'):
            prior = next((item for item in self._configs() if item['id'] == config['id']), None)
            destination_keys = ('type', 'file_path', 'host', 'port', 'database', 'username', 'driver')
            if prior and any(prior.get(key) != config.get(key) for key in destination_keys):
                raise ValueError('A saved connection cannot change its database destination; choose New connection')
        if config['type'] == 'sqlite':
            return config, None
        secret = value.get('password')
        if secret is None and value.get('id'):
            saved = next((item for item in self._configs() if item['id'] == config['id']), None)
            if saved:
                config['credential_ref'] = saved.get('credential_ref')
                secret = self._secret(saved)
        if secret is not None and not isinstance(secret, str):
            raise ValueError('Database secret must be text')
        return config, secret

    def _secret(self, config):
        if config['id'] in self._transient:
            return self._transient[config['id']]
        if config.get('credential_ref'):
            try:
                return self._keyring().get_password(_KEYRING_SERVICE, config['credential_ref'])
            except CredentialStorageError:
                raise
            except Exception:
                raise CredentialStorageError('Stored database credential could not be read from the system credential store') from None
        return None

    def save_connection(self, value):
        config, secret = self._resolve(value)
        if config['type'] != 'sqlite' and secret is not None:
            if config['remember_password']:
                reference = config['id']
                try:
                    self._keyring().set_password(_KEYRING_SERVICE, reference, secret)
                except CredentialStorageError:
                    raise
                except Exception:
                    raise CredentialStorageError('Database credential could not be saved to the system credential store') from None
                config['credential_ref'] = reference
                self._transient.pop(config['id'], None)
            else:
                self._transient[config['id']] = secret
                config.pop('credential_ref', None)
        with _CONFIG_LOCK:
            connections = self._configs()
            connections = [item for item in connections if item['id'] != config['id']] + [config]
            _write_json(self.config_path, {'schema_version': 1, 'connections': connections})
        return self._public(config, self.status()['active_id'])

    def list_connections(self):
        active = self.status()['active_id']
        return [self._public(config, active) for config in self._configs()]

    @contextmanager
    def _backend(self, config, secret, create=False):
        backend = None
        try:
            backend = _SQLiteBackend(config, create) if config['type'] == 'sqlite' else _SQLAlchemyBackend(config, secret, create)
            yield backend
        except (ValueError, DatabaseUnavailable, CredentialStorageError):
            raise
        except Exception as error:
            # Driver errors may contain connection strings; never expose their raw text.
            raise DatabaseUnavailable('Database operation failed (' + type(error).__name__ + '). Verify availability, settings, and permissions') from None
        finally:
            if backend is not None:
                backend.close()

    def test(self, value):
        config, secret = self._resolve(value)
        public = self._public(config)
        if config['type'] == 'sqlite' and not Path(config['file_path']).exists():
            return {'status': 'NOT_INITIALIZED', 'connection': public, 'schema_ready': False,
                    'message': 'Choose Connect to create this test-history database; no file has been created'}
        try:
            with self._backend(config, secret) as backend:
                schema_ready = backend.check()
            return {'status': 'CONNECTED', 'connection': public, 'schema_ready': schema_ready,
                    'message': 'Connection and read check succeeded; write permission is checked by Connect'}
        except (DatabaseUnavailable, CredentialStorageError) as error:
            return {'status': 'ERROR', 'connection': public, 'schema_ready': False, 'error': str(error)}


    def connect(self, value):
        config, secret = self._resolve(value)
        # Fail before external schema mutation if requested secret persistence cannot work.
        if config['type'] != 'sqlite' and secret is not None and config['remember_password']:
            self._keyring()
        with self._backend(config, secret, create=True) as backend:
            backend.initialize()
        saving = {**config}
        if secret is not None:
            saving['password'] = secret
        public = self.save_connection(saving)
        with self.store._connection() as connection:
            connection.execute("INSERT INTO preferences(key,value) VALUES ('active_connection',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (config['id'],))
            connection.execute('INSERT OR IGNORE INTO outbox(connection_id,run_id,updated_at) SELECT ?,run_id,? FROM reports', (config['id'], _now()))
        return {**public, 'active': True, 'status': 'CONNECTED', 'pending': self.status()['pending']}

    def disconnect(self):
        with self.store._connection() as connection:
            connection.execute("DELETE FROM preferences WHERE key='active_connection'")
        self._transient.clear()
        return {'status': 'DISCONNECTED', 'active_id': None}

    def status(self, connection_id=None):
        with self.store._connection() as connection:
            active = self.store._active_id(connection)
            selected = connection_id or active
            counts = {row['state']: row['n'] for row in connection.execute(
                'SELECT state,COUNT(*) AS n FROM outbox WHERE connection_id=? GROUP BY state', (selected or '',))}
        return {'active_id': active, 'connection_id': selected, 'pending': counts.get('PENDING', 0),
                'synced': counts.get('SYNCED', 0), 'conflicts': counts.get('CONFLICT', 0)}

    def sync(self, connection_id=None, limit=100):
        limit, _ = _pagination(limit, 0)
        identifier = connection_id or self.status()['active_id']
        if not identifier:
            return {'status': 'LOCAL_ONLY', 'synced': 0, 'pending': 0, 'conflicts': 0}
        try:
            config, secret = self._resolve(identifier)
            with self.store._connection() as connection:
                rows = connection.execute('SELECT r.* FROM reports r JOIN outbox o ON o.run_id=r.run_id '
                    "WHERE o.connection_id=? AND o.state='PENDING' ORDER BY r.created_at,r.run_id LIMIT ?", (identifier, limit)).fetchall()
            if not rows:
                current = self.status(identifier)
                return {'status': 'SYNCED' if not current['conflicts'] else 'CONFLICT', 'synced': 0,
                        'pending': current['pending'], 'conflicts': current['conflicts']}
            synced, conflicts = 0, 0
            with self._backend(config, secret) as backend:
                if not backend.check():
                    raise DatabaseUnavailable('The test-history table is unavailable; reconnect explicitly to initialize it')
                for row in rows:
                    try:
                        backend.write(row)
                    except ValueError:
                        conflicts += 1
                        state, error = 'CONFLICT', 'Remote run ID conflicts with different evidence'
                    else:
                        synced += 1
                        state, error = 'SYNCED', None
                    with self.store._connection() as connection:
                        connection.execute('UPDATE outbox SET state=?,last_error=?,updated_at=? WHERE connection_id=? AND run_id=?',
                                           (state, error, _now(), identifier, row['run_id']))
            current = self.status(identifier)
            return {'status': 'CONFLICT' if conflicts else ('PENDING' if current['pending'] else 'SYNCED'),
                    'synced': synced, 'pending': current['pending'], 'conflicts': current['conflicts']}
        except (DatabaseUnavailable, CredentialStorageError) as error:
            with self.store._connection() as connection:
                connection.execute("UPDATE outbox SET last_error=?,updated_at=? WHERE connection_id=? AND state='PENDING'",
                                   (str(error), _now(), identifier))
            current = self.status(identifier)
            return {'status': 'PENDING', 'synced': 0, 'pending': current['pending'],
                    'conflicts': current['conflicts'], 'error': str(error)}

    def history(self, connection_id=None, limit=200, offset=0):
        limit, offset = _pagination(limit, offset)
        identifier = connection_id or self.status()['active_id']
        if not identifier:
            return []
        config, secret = self._resolve(identifier)
        with self._backend(config, secret) as backend:
            if not backend.check():
                raise DatabaseUnavailable('The test-history schema has not been initialized')
            rows = backend.read(limit=limit, offset=offset)
        result = []
        for row in rows:
            report = json.loads(row['report_json'])
            canonical = validate_report(report)
            if sha256(canonical.encode()).hexdigest() != row['payload_sha256']:
                raise ValueError('Stored database report checksum mismatch')
            result.append(_summary(report, row['run_id'], 'database', row['saved_at'], row['payload_sha256'], 'SYNCED'))
        return result

    def fetch_report(self, run_id, connection_id=None):
        identifier = connection_id or self.status()['active_id']
        if not identifier:
            raise KeyError('No database connection is selected')
        config, secret = self._resolve(identifier)
        with self._backend(config, secret) as backend:
            if not backend.check():
                raise DatabaseUnavailable('The test-history schema has not been initialized')
            rows = backend.read(run_id=str(run_id))
        if not rows:
            raise KeyError('Report not found in the selected database')
        report = json.loads(rows[0]['report_json'])
        if sha256(validate_report(report).encode()).hexdigest() != rows[0]['payload_sha256']:
            raise ValueError('Stored database report checksum mismatch')
        return report


def re_identifier(value):
    return bool(value) and len(value) <= 80 and all(character.isascii() and (character.isalnum() or character in '-_') for character in value)
