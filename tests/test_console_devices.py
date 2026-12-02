"""Device identities and catalog updates remain independent of private registrations."""
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from web_console.devices import DeviceRegistry


def port(device='COM4', serial='AABBCCDDEEFF', location='1-2', vid=0x303A, pid=0x1001):
    return SimpleNamespace(device=device, serial_number=serial, location=location,
                           vid=vid, pid=pid, manufacturer='Espressif', product='USB JTAG',
                           description='USB serial', interface='serial')


class DeviceRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(__file__).resolve().parents[1]
        self.ports = [port()]
        self.registry = DeviceRegistry(Path(self.temp.name), self.root,
                                       port_provider=lambda: self.ports)

    def test_shared_usb_ids_are_candidates_not_exact_models(self):
        result = self.registry.discover()
        device = result['devices'][0]
        self.assertEqual(device['recognition'], 'candidate')
        self.assertIsNone(device['profile_id'])
        self.assertEqual({x['profile_id'] for x in device['candidates']},
                         {'xiao-esp32c6', 'waveshare-esp32-c6-lcd-1.47'})
        self.assertEqual(device['parameters'], {})

    def test_confirmed_unit_is_recognized_after_port_change_without_rule_promotion(self):
        device = self.registry.discover()['devices'][0]
        confirmation = self.registry.confirm(device['id'], 'xiao-esp32c6', 'Bench board')
        self.assertTrue(confirmation['persisted'])
        self.ports = [port('COM18', location='2-5')]
        again = DeviceRegistry(Path(self.temp.name), self.root, port_provider=lambda: self.ports)
        device = again.discover()['devices'][0]
        self.assertEqual(device['recognition'], 'user_registered')
        self.assertEqual(device['profile_id'], 'xiao-esp32c6')
        self.assertEqual(device['alias'], 'Bench board')
        self.assertEqual(device['model_validation'], 'UNVERIFIED')
        self.assertTrue(all(x['validation']['status'] == 'UNVERIFIED' for x in again.list_profiles()))

    def test_missing_serial_only_allows_session_assignment(self):
        self.ports = [port(serial=None)]
        device = self.registry.discover()['devices'][0]
        self.assertIsNone(device['identity_id'])
        result = self.registry.confirm(device['id'], 'xiao-esp32c6')
        self.assertFalse(result['persisted'])
        self.assertEqual(self.registry.discover()['devices'][0]['recognition'], 'session_assigned')
        self.ports = [port('COM19', serial=None)]
        self.assertIsNone(self.registry.discover()['devices'][0]['profile_id'])

    def test_repeated_serial_on_distinct_usb_devices_is_not_silently_merged(self):
        self.ports = [port('COM4', location='1-2'), port('COM5', location='1-3')]
        devices = self.registry.discover()['devices']
        self.assertEqual(len(devices), 2)
        self.assertTrue(all(x['identity_conflict'] for x in devices))
        self.assertTrue(all(x['identity_id'] is None for x in devices))
        self.assertFalse(self.registry.confirm(devices[0]['id'], 'xiao-esp32c6')['persisted'])

    def test_interfaces_of_same_proven_usb_device_are_grouped(self):
        self.ports = [port('COM4', location='1-2:1.0'), port('COM5', location='1-2:1.2')]
        devices = self.registry.discover()['devices']
        self.assertEqual(len(devices), 1)
        self.assertEqual(devices[0]['ports'], ['COM4', 'COM5'])
        self.assertFalse(devices[0]['identity_conflict'])

    def test_reserved_native_usb_serial_is_not_a_stable_unit_identity(self):
        for serial in ('000000000000', 'FFFFFFFFFFFF', 'AABBCCDDEEFF00', 'ABBBCCDDEEFF'):
            self.ports = [port(serial=serial)]
            device = self.registry.discover()['devices'][0]
            self.assertIsNone(device['identity_id'], serial)


    def test_bridge_identity_does_not_become_physical_board_identity(self):
        self.ports = [port(vid=0x10C4, pid=0xEA60, serial='BRIDGE001')]
        device = self.registry.discover()['devices'][0]
        self.assertEqual(device['identity_scope'], 'usb_interface')
        self.assertIsNone(device['identity_id'])
        confirmation = self.registry.confirm(device['id'], 'xiao-esp32c6')
        self.assertFalse(confirmation['persisted'])

    def test_private_rule_conflict_remains_candidates(self):
        self.registry.save_profile({'id':'lab-c6', 'name':'Lab C6',
                                    'match':{'vid':0x303A, 'pid':0x1001},
                                    'parameters':{'flash_bytes':4194304}})
        device = self.registry.discover()['devices'][0]
        self.assertEqual(len(device['candidates']), 3)
        self.assertIsNone(device['profile_id'])
        self.assertTrue(device['rule_conflict'])

    def test_public_update_preserves_private_data_and_previous_version(self):
        self.registry.save_profile({'id':'lab-c6', 'name':'Lab model'})
        device = self.registry.discover()['devices'][0]
        self.registry.confirm(device['id'], 'xiao-esp32c6', 'Private alias')
        profiles = [x for x in self.registry.list_profiles() if x['source']=='public']
        catalog = {'schema_version':1, 'version':'0.2.0', 'profiles':profiles}
        result = self.registry.apply_update({'catalog':catalog, 'expected_version':'0.1.0'})
        self.assertEqual(result['version'], '0.2.0')
        self.assertTrue(result['rollback_available'])
        self.assertIn('lab-c6', {x['id'] for x in self.registry.list_profiles()})
        self.assertEqual(self.registry.discover()['devices'][0]['alias'], 'Private alias')
        self.assertEqual(self.registry.check_updates()['status'], 'UNCONFIGURED')
        snapshots = list((Path(self.temp.name)/'devices'/'catalog-snapshots').glob('*.json'))
        self.assertTrue(snapshots)
        for snapshot in snapshots:
            self.assertNotIn('Private alias', snapshot.read_text())
            self.assertNotIn('AABBCCDDEEFF', snapshot.read_text())

    def test_stale_update_and_public_private_id_collision_are_rejected(self):
        profiles = [x for x in self.registry.list_profiles() if x['source']=='public']
        with self.assertRaisesRegex(ValueError, 'changed'):
            self.registry.apply_update({'catalog':{'schema_version':1,'version':'0.2.0','profiles':profiles},
                                        'expected_version':'9.0.0'})
        self.registry.save_profile({'id':'lab-c6','name':'Private model'})
        profiles.append({'id':'lab-c6','name':'Conflicting public model'})
        with self.assertRaisesRegex(ValueError, 'private'):
            self.registry.apply_update({'schema_version':1,'version':'0.2.0','profiles':profiles})

    def test_catalog_rejects_executable_fields_and_duplicate_ids(self):
        with self.assertRaises(ValueError):
            self.registry.apply_update({'schema_version':1,'version':'0.2.0',
                'profiles':[{'id':'bad','name':'Bad','python':'import os'}]})
        with self.assertRaises(ValueError):
            self.registry.apply_update({'schema_version':1,'version':'0.2.0',
                'profiles':[{'id':'same','name':'One'},{'id':'same','name':'Two'}]})

    def test_update_check_downloads_but_never_applies(self):
        profiles = [x for x in self.registry.list_profiles() if x['source'] == 'public']
        catalog = {'schema_version': 1, 'version': '0.2.0', 'profiles': profiles}
        registry = DeviceRegistry(Path(self.temp.name), self.root,
                                  port_provider=lambda: self.ports,
                                  update_source={'manifest_url': 'https://raw.githubusercontent.com/example/catalog/main/index.json'})
        with patch('web_console.devices._fetch_json', return_value=(json.dumps(catalog).encode(), catalog)):
            result = registry.check_updates()
        self.assertEqual(result['status'], 'UPDATE_AVAILABLE')
        self.assertTrue(result['manual_apply_required'])
        self.assertEqual(registry.catalog_snapshot()['version'], '0.1.0')
        registry.apply_update({'use_downloaded': True, 'expected_version': '0.1.0'})
        self.assertEqual(registry.catalog_snapshot()['version'], '0.2.0')

    def test_explicit_rollback_restores_previous_catalog_without_private_changes(self):
        self.registry.save_profile({'id': 'private-rule', 'name': 'Private rule'})
        profiles = [x for x in self.registry.list_profiles() if x['source'] == 'public']
        self.registry.apply_update({'schema_version': 1, 'version': '0.2.0', 'profiles': profiles})
        result = self.registry.apply_update({'rollback': True, 'version': '0.1.0', 'expected_version': '0.2.0'})
        self.assertEqual(result['version'], '0.1.0')
        self.assertIn('private-rule', {x['id'] for x in self.registry.list_profiles()})
        with self.assertRaises(ValueError):
            self.registry.apply_update({'rollback': 'false'})

    def test_manual_confirmation_does_not_promote_custom_rule_validation(self):
        profile = self.registry.save_profile({'id': 'private-model', 'name': 'Private model',
                'validation': {'status': 'HARDWARE_TESTED', 'scope': ['one sample'], 'evidence': ['user note']},
                'match': {'vid': 0x303A, 'pid': 0x1001}})
        self.assertEqual(profile['validation']['status'], 'UNVERIFIED')
        device = self.registry.discover()['devices'][0]
        self.registry.confirm(device['id'], 'private-model')
        self.assertEqual(next(p for p in self.registry.list_profiles() if p['id'] == 'private-model')['validation']['status'], 'UNVERIFIED')

    def test_invalid_update_source_and_schema_are_explicit(self):
        registry = DeviceRegistry(Path(self.temp.name), self.root,
                                  update_source={'manifest_url': 'http://127.0.0.1/private'})
        self.assertEqual(registry.check_updates()['status'], 'CHECK_FAILED')
        profiles = [x for x in self.registry.list_profiles() if x['source'] == 'public']
        with self.assertRaises(ValueError):
            self.registry.apply_update({'schema_version': 1.0, 'version': '0.2.0', 'profiles': profiles})


    def test_driver_absence_is_explicit(self):
        with patch('web_console.devices._read_ports', side_effect=ImportError('no pyserial')):
            result = DeviceRegistry(Path(self.temp.name), self.root).discover()
        self.assertEqual(result['status'], 'DRIVER_UNAVAILABLE')
        self.assertEqual(result['devices'], [])


if __name__ == '__main__':
    unittest.main()
