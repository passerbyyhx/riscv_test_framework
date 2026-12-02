"""Discovery regression tests use synthetic providers and never enumerate USB."""
import builtins
from hashlib import sha256
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from web_console.device_guard import snapshot_device, verify_board
from web_console.devices import DeviceRegistry, _port_data


def interface(device='COM9', *, serial='10:20:30:40:50:60', location='1-2'):
    return {'device': device, 'serial_number': serial, 'location': location,
            'vid': 0x303A, 'pid': 0x1001, 'manufacturer': 'Espressif',
            'product': 'USB JTAG', 'description': 'Synthetic USB serial',
            'interface': 'serial'}


def malformed_interfaces():
    for shape in ('mapping', 'object'):
        for value in ('missing', None, ''):
            record = interface()
            record['description'] = 'invalid-usb-secret'
            if value == 'missing':
                del record['device']
            else:
                record['device'] = value
            yield shape, value, record if shape == 'mapping' else SimpleNamespace(**record)


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.state_dir = Path(temporary.name)
        self.project_dir = Path(__file__).resolve().parents[1]
        self.records = [interface()]
        self.registry = DeviceRegistry(self.state_dir, self.project_dir,
                                       port_provider=lambda: self.records)

    def assert_limitations_retained(self, result):
        self.assertIn('Passive USB metadata does not prove a commercial board model.', result['limitations'])
        self.assertIn('USB bridge identity and transient port/location are not physical board identities.', result['limitations'])
        self.assertIn('Hardware verification has not been performed by this console.', result['limitations'])
        self.assertEqual(result['catalog_version'], '0.1.0')
        self.assertRegex(result['catalog_id'], r'^[0-9a-f]{64}$')

    def test_missing_ports_preserve_valid_records_in_either_order(self):
        for shape, value, invalid in malformed_interfaces():
            for invalid_index in (0, 1):
                with self.subTest(shape=shape, value=value, invalid_index=invalid_index):
                    self.records = [interface()]
                    self.records.insert(invalid_index, invalid)
                    result = self.registry.discover()
                    self.assertEqual(result['status'], 'PARTIAL')
                    self.assertEqual([device['port'] for device in result['devices']], ['COM9'])
                    self.assertEqual(result['skipped_count'], 1)
                    self.assertEqual(result['diagnostics'], [{'index': invalid_index, 'reason': 'MISSING_PORT'}])
                    self.assertNotIn('invalid-usb-secret', json.dumps(result))
                    self.assert_limitations_retained(result)

    def test_mixed_snapshot_retains_all_valid_devices_and_candidate_ambiguity(self):
        invalid = {'description': 'invalid-usb-secret'}
        self.records = [invalid, SimpleNamespace(**interface('COM20')),
                        invalid, interface('COM3', serial='20:30:40:50:60:70'), invalid]
        result = self.registry.discover()
        self.assertEqual(result['status'], 'PARTIAL')
        self.assertEqual([device['port'] for device in result['devices']], ['COM20', 'COM3'])
        self.assertEqual(result['skipped_count'], 3)
        self.assertEqual(result['diagnostics'], [{'index': index, 'reason': 'MISSING_PORT'} for index in (0, 2, 4)])
        for device in result['devices']:
            self.assertEqual(device['recognition'], 'candidate')
            self.assertEqual({candidate['profile_id'] for candidate in device['candidates']},
                             {'xiao-esp32c6', 'waveshare-esp32-c6-lcd-1.47'})
            self.assertIsNone(device['profile_id'])
            self.assertTrue(device['rule_conflict'])
            self.assertEqual(device['parameters'], {})
            self.assertEqual(device['model_validation'], 'UNVERIFIED')

    def test_all_missing_ports_are_an_error_distinct_from_no_interfaces(self):
        self.records = [record for _, _, record in malformed_interfaces()]
        result = self.registry.discover()
        self.assertEqual(result['status'], 'DISCOVERY_ERROR')
        self.assertEqual(result['devices'], [])
        self.assertEqual(result.get('skipped_count'), 6)
        self.assertEqual(result['diagnostics'], [{'index': index, 'reason': 'MISSING_PORT'} for index in range(6)])
        self.assert_limitations_retained(result)
        self.records = []
        empty = self.registry.discover()
        self.assertEqual(empty['status'], 'OK')
        self.assertEqual(empty['devices'], [])
        self.assert_limitations_retained(empty)

    def test_skipped_record_diagnostics_are_bounded_without_losing_count(self):
        self.records = [{'description': 'invalid-usb-secret'} for _ in range(100)] + [interface()]
        result = self.registry.discover()
        self.assertEqual(result['status'], 'PARTIAL')
        self.assertEqual(result['skipped_count'], 100)
        self.assertEqual(len(result['diagnostics']), 20)
        self.assertEqual(result['diagnostics'], [{'index': index, 'reason': 'MISSING_PORT'} for index in range(20)])
        self.assertNotIn('invalid-usb-secret', json.dumps(result))

    def test_provider_call_failures_discard_any_previous_snapshot(self):
        for error_type in (OSError, ValueError):
            with self.subTest(error_type=error_type):
                self.records = [interface()]
                registry = DeviceRegistry(self.state_dir, self.project_dir,
                                           port_provider=lambda: self.records)
                self.assertEqual(len(registry.discover()['devices']), 1)

                def failed_provider():
                    raise error_type('synthetic enumeration failed')

                registry._port_provider = failed_provider
                result = registry.discover()
                self.assertEqual(result['status'], 'DISCOVERY_ERROR')
                self.assertEqual(result['devices'], [])
                self.assertNotIn('skipped_count', result)

    def test_provider_iteration_failures_discard_valid_and_invalid_prefix(self):
        for error_type in (OSError, ValueError):
            with self.subTest(error_type=error_type):
                def failed_iteration():
                    yield interface()
                    yield {'description': 'invalid-usb-secret'}
                    raise error_type('synthetic iterator failed')

                registry = DeviceRegistry(self.state_dir, self.project_dir,
                                           port_provider=failed_iteration)
                result = registry.discover()
                self.assertEqual(result['status'], 'DISCOVERY_ERROR')
                self.assertEqual(result['devices'], [])
                self.assertEqual(result['limitations'], ['synthetic iterator failed'])
                self.assertNotIn('skipped_count', result)

    def test_missing_serial_import_is_driver_unavailable_without_enumerating(self):
        real_import = builtins.__import__

        def without_serial(name, *args, **kwargs):
            if name == 'serial.tools':
                raise ImportError('synthetic missing pyserial')
            return real_import(name, *args, **kwargs)

        registry = DeviceRegistry(self.state_dir, self.project_dir)
        with patch('builtins.__import__', side_effect=without_serial):
            result = registry.discover()
        self.assertEqual(result['status'], 'DRIVER_UNAVAILABLE')
        self.assertEqual(result['devices'], [])

    def test_record_processing_errors_are_not_classified_as_bad_ports(self):
        class BrokenRecord(dict):
            def get(self, key, default=None):
                if key == 'description':
                    raise ValueError('synthetic record conversion bug')
                return super().get(key, default)

        self.records = [interface(), BrokenRecord(interface())]
        with self.assertRaisesRegex(ValueError, 'record conversion bug'):
            self.registry.discover()

    def test_unexpected_record_and_provider_errors_propagate(self):
        for error_type in (RuntimeError, AttributeError):
            with self.subTest(error_type=error_type):
                class BrokenRecord(dict):
                    def get(self, key, default=None):
                        raise error_type('synthetic record bug')

                self.records = [interface(), BrokenRecord()]
                with self.assertRaisesRegex(error_type, 'record bug'):
                    self.registry.discover()

                def failed_provider():
                    raise error_type('synthetic provider bug')

                registry = DeviceRegistry(self.state_dir, self.project_dir,
                                           port_provider=failed_provider)
                with self.assertRaisesRegex(error_type, 'provider bug'):
                    registry.discover()

    def test_partial_snapshot_preserves_registration_after_port_change(self):
        device = self.registry.discover()['devices'][0]
        expected_id = sha256(b'esp-native-mac:102030405060').hexdigest()
        self.assertEqual(device['identity_id'], expected_id)
        confirmation = self.registry.confirm(device['id'], 'xiao-esp32c6', 'Synthetic bench')
        self.assertTrue(confirmation['persisted'])
        self.records = [{}, interface('COM30', location='3-4')]
        registry = DeviceRegistry(self.state_dir, self.project_dir,
                                   port_provider=lambda: self.records)
        result = registry.discover()
        self.assertEqual(result['status'], 'PARTIAL')
        registered = result['devices'][0]
        self.assertEqual(registered['id'], expected_id)
        self.assertEqual(registered['identity_id'], expected_id)
        self.assertEqual(registered['recognition'], 'user_registered')
        self.assertEqual(registered['profile_id'], 'xiao-esp32c6')
        self.assertEqual(registered['alias'], 'Synthetic bench')
        self.assertEqual(registered['model_validation'], 'UNVERIFIED')

    def test_partial_snapshot_keeps_duplicate_identity_conflicts(self):
        self.records = [{}, interface(), interface('COM10', location='2-3')]
        result = self.registry.discover()
        self.assertEqual(result['status'], 'PARTIAL')
        self.assertEqual(len(result['devices']), 2)
        for device in result['devices']:
            self.assertTrue(device['identity_conflict'])
            self.assertIsNone(device['identity_id'])
            with self.assertRaises(ValueError):
                snapshot_device(device, device['port'])

    def test_missing_ports_remain_strict_for_normalization_and_selected_chip_identity(self):
        observed = interface()
        observed['identity_id'] = sha256(b'esp-native-mac:102030405060').hexdigest()
        board = {'port': 'COM9', 'identity_id': observed['identity_id'],
                 'device_snapshot': snapshot_device(observed, 'COM9')}
        for shape, value, invalid in malformed_interfaces():
            with self.subTest(shape=shape, value=value):
                with self.assertRaisesRegex(ValueError, 'without a port'):
                    _port_data(invalid)
                with self.assertRaisesRegex(ValueError, 'without a port'):
                    verify_board(board, ports_provider=lambda: [interface(), invalid])


if __name__ == '__main__':
    unittest.main()
