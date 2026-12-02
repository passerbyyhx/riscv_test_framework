"""Physical identity checks use synthetic interfaces, never real hardware."""
from hashlib import sha256
import importlib.util
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import sys
import unittest
from unittest.mock import patch
import zipfile

from fastapi.testclient import TestClient
from web_console.app import create_app
from web_console.device_guard import snapshot_device, verify_board
from web_console.native_guard import install_guards


def board(serial='10:20:30:40:50:60', port='COM9'):
    chip_id = sha256(('esp-native-mac:' + serial.replace(':', '').lower()).encode()).hexdigest()
    device = {'identity_id': chip_id, 'serial_number': serial, 'vid': 0x303a, 'pid': 0x1001}
    return {'port': port, 'identity_id': chip_id, 'device_snapshot': snapshot_device(device, port)}


def interface(serial='10:20:30:40:50:60', port='COM9', location='1-2'):
    return SimpleNamespace(device=port, serial_number=serial, vid=0x303a, pid=0x1001, location=location)


class DeviceGuardTests(unittest.TestCase):
    def native_engine(self):
        vendor = Path(__file__).resolve().parents[1] / 'vendor' / 'native'
        with patch.dict(sys.modules), patch.object(sys, 'path', [str(vendor), *sys.path]):
            sys.modules.pop('source_vectors', None)
            spec = importlib.util.spec_from_file_location('guard_port_fixture', vendor / 'act4_dualboard.py')
            engine = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = engine
            spec.loader.exec_module(engine)
        return engine

    def test_guarded_vendor_port_selection_preserves_valid_rows_with_portless_neighbors(self):
        for missing in ('absent', None, ''):
            selected = {'port': 'COM9', 'description': 'Synthetic native USB', 'vid': 0x303a,
                        'pid': 0x1001, 'serial_number': '10:20:30:40:50:60', 'location': '1-2',
                        'extra': 'preserved metadata'}
            unrelated = {'vid': 0x04f9, 'pid': 0x0749, 'serial_number': 'synthetic-printer'}
            if missing != 'absent':
                unrelated['port'] = missing
            with self.subTest(missing=missing):
                engine = self.native_engine()
                engine.list_ports = lambda: [unrelated, selected]
                install_guards(engine, board())
                self.assertIs(engine.port_record('COM9'), selected)
                self.assertEqual(engine.resolve_port(selected, timeout=0.1), 'COM9')
                self.assertEqual(selected['extra'], 'preserved metadata')

    def test_guarded_vendor_list_rejects_portless_selected_identity(self):
        selected = {'port': 'COM9', 'vid': 0x303a, 'pid': 0x1001,
                    'serial_number': '10:20:30:40:50:60', 'location': '1-2'}
        engine = self.native_engine()
        engine.list_ports = lambda: [selected, {**selected, 'port': None}]
        install_guards(engine, board())
        with self.assertRaisesRegex(ValueError, 'without a port'):
            engine.list_ports()

    def test_guarded_vendor_list_propagates_incomplete_enumeration(self):
        def failed_enumeration():
            yield {'port': 'COM9', 'vid': 0x303a, 'pid': 0x1001,
                   'serial_number': '10:20:30:40:50:60', 'location': '1-2'}
            raise OSError('synthetic vendor enumeration interrupted')
        engine = self.native_engine()
        engine.list_ports = failed_enumeration
        install_guards(engine, board())
        with self.assertRaisesRegex(OSError, 'vendor enumeration interrupted'):
            engine.list_ports()

    def test_unrelated_portless_usb_interfaces_do_not_block_selected_chip(self):
        for missing in ('absent', None, ''):
            record = {'vid': 0x04f9, 'pid': 0x0749, 'manufacturer': 'Brother',
                      'serial_number': 'synthetic-printer', 'location': '9-1'}
            if missing != 'absent':
                record['device'] = missing
            for raw in (record, SimpleNamespace(**record)):
                for first in (False, True):
                    with self.subTest(missing=missing, shape=type(raw).__name__, first=first):
                        ports = [raw, interface()] if first else [interface(), raw]
                        result = verify_board(board(), ports_provider=lambda: ports)
                        self.assertEqual(result, {'serial_number': '10:20:30:40:50:60',
                                                  'vid': 0x303a, 'pid': 0x1001})

    def test_unrelated_portless_record_never_substitutes_for_selected_chip(self):
        unrelated = SimpleNamespace(device='', vid=0x04f9, pid=0x0749)
        for ports in ([unrelated],
                      [unrelated, interface('20:30:40:50:60:70')],
                      [interface(), unrelated, interface(port='COM10', location='1-3')],
                      [interface(), unrelated, interface()]):
            with self.subTest(ports=ports), self.assertRaisesRegex(ValueError, 'missing|another device|ambiguous'):
                verify_board(board(), ports_provider=lambda: ports)

    def test_port_enumeration_failure_is_not_replaced_with_partial_observations(self):
        def failed_enumeration():
            yield interface()
            yield SimpleNamespace(device='', vid=0x04f9, pid=0x0749)
            raise OSError('synthetic enumeration interrupted')
        with self.assertRaisesRegex(OSError, 'enumeration interrupted'):
            verify_board(board(), ports_provider=failed_enumeration)

    def test_flash_guard_accepts_selected_chip_with_unrelated_portless_interface(self):
        from serial.tools import list_ports
        flashes, probes = [], []
        def probe(port, directory, environment):
            probes.append(port)
            return '10:20:30:40:50:60'
        engine = SimpleNamespace(command=lambda argv: flashes.append(argv), probe_c6=probe,
                                 list_ports=lambda: [])
        install_guards(engine, board())
        observed = [SimpleNamespace(device='', vid=0x04f9, pid=0x0749), interface()]
        with patch.object(list_ports, 'comports', return_value=observed):
            engine.probe_c6('COM9', Path('/synthetic'), {})
            engine.command(['idf.py', '-p', 'COM9', 'flash'])
        self.assertEqual(probes, ['COM9', 'COM9'])
        self.assertEqual(flashes, [['idf.py', '-p', 'COM9', 'flash']])

    def test_flash_guard_still_rejects_port_swap_with_portless_neighbor(self):
        from serial.tools import list_ports
        flashes, probes = [], []
        def probe(port, directory, environment):
            probes.append(port)
            return '10:20:30:40:50:60'
        engine = SimpleNamespace(command=lambda argv: flashes.append(argv), probe_c6=probe,
                                 list_ports=lambda: [])
        install_guards(engine, board())
        observed = [interface(), SimpleNamespace(device='', vid=0x04f9, pid=0x0749)]
        with patch.object(list_ports, 'comports', side_effect=lambda: observed):
            engine.probe_c6('COM9', Path('/synthetic'), {})
            observed[0] = interface('20:30:40:50:60:70')
            with self.assertRaisesRegex(ValueError, 'another device'):
                engine.command(['idf.py', '-p', 'COM9', 'flash'])
        self.assertEqual(probes, ['COM9'])
        self.assertEqual(flashes, [])

    def test_selected_port_substitution_or_missing_identity_is_blocked(self):
        for ports in ([], [interface('20:30:40:50:60:70')], [interface(), interface(port='COM10', location='1-3')]):
            with self.subTest(ports=ports), self.assertRaisesRegex(ValueError, 'missing|ambiguous'):
                verify_board(board(), ports_provider=lambda: ports)
        with self.assertRaisesRegex(ValueError, 'snapshot'):
            verify_board({'port': 'COM9'}, ports_provider=lambda: [interface()])

    def test_matching_chip_and_two_interfaces_at_same_location_are_accepted(self):
        result = verify_board(board(), ports_provider=lambda: [interface(location='1-2:1.0'), interface(port='COM10', location='1-2:1.1')])
        self.assertEqual(result['serial_number'], '10:20:30:40:50:60')

    def test_usb_bridge_is_not_promoted_to_physical_chip_identity(self):
        with self.assertRaisesRegex(ValueError, 'native-USB chip identity'):
            snapshot_device({'serial_number': 'bridge-serial', 'vid': 0x10c4, 'pid': 0xea60, 'identity_id': 'client-supplied'}, 'COM9')

    def test_native_flash_rechecks_usb_and_chip_and_never_calls_flash_after_swap(self):
        calls = []
        engine = SimpleNamespace(command=lambda argv, *args, **kwargs: calls.append(argv),
                                 probe_c6=lambda *args: '10:20:30:40:50:60', list_ports=lambda: [])
        install_guards(engine, board())
        with patch('web_console.native_guard.verify_board', side_effect=[{}, ValueError('port substituted')]):
            engine.probe_c6('COM9', Path('/tmp'), {})
            with self.assertRaisesRegex(ValueError, 'substituted'):
                engine.command(['idf.py', '-p', 'COM9', 'flash'])
        self.assertEqual(calls, [])

    def test_native_flash_rejects_changed_chip_probe_and_accepts_matching_probe(self):
        for changed in (False, True):
            calls, probes = [], iter(['first', 'second' if changed else 'first'])
            engine = SimpleNamespace(command=lambda argv, *args, **kwargs: calls.append(argv),
                                     probe_c6=lambda *args: next(probes), list_ports=lambda: [])
            install_guards(engine, board())
            with patch('web_console.native_guard.verify_board', return_value={}):
                engine.probe_c6('COM9', Path('/tmp'), {})
                if changed:
                    with self.assertRaisesRegex(ValueError, 'Chip identity changed'):
                        engine.command(['idf.py', '-p', 'COM9', 'flash'])
                else:
                    engine.command(['idf.py', '-p', 'COM9', 'flash'])
            self.assertEqual(len(calls), 0 if changed else 1)

    def test_admission_freezes_observed_identity_and_rejects_client_spoof(self):
        with tempfile.TemporaryDirectory() as temporary:
            app = create_app(state_dir=Path(temporary))
            app.state.service('jobs').launch_workers = False
            registry = app.state.service('devices')
            profile = registry.list_profiles()[0]
            observed = {**board()['device_snapshot'], 'ports': ['COM9']}
            with TestClient(app, base_url='http://127.0.0.1') as client, patch.object(registry, 'discover', return_value={'devices': [observed]}):
                token = client.get('/api/session').json()['token']
                request = {'mode': 'native', 'groups': ['ADD'], 'boards': [
                    {'profile_id': profile['id'], 'port': 'COM9', 'identity_id': 'spoof'}]}
                self.assertEqual(client.post('/api/runs', json=request, headers={'X-Console-Token': token}).status_code, 422)
                request['boards'][0].update(identity_id=observed['identity_id'], device_snapshot={'identity_id': 'spoof'})
                response = client.post('/api/runs', json=request, headers={'X-Console-Token': token})
                self.assertEqual(response.status_code, 202, response.text)
                admitted = response.json()['request']['boards'][0]
                self.assertEqual(admitted['device_snapshot']['identity_id'], observed['identity_id'])

    def test_uploaded_idf_port_substitution_during_build_never_flashes(self):
        from web_console.assets import AssetStore
        from web_console.asset_worker import execute
        from serial.tools import list_ports
        with tempfile.TemporaryDirectory() as temporary:
            project = Path(__file__).resolve().parents[1]
            archive = io.BytesIO()
            with zipfile.ZipFile(archive, 'w') as bundle:
                for path in (project / 'examples/web_assets/esp32c6_sum').iterdir():
                    if path.is_file():
                        bundle.write(path, path.name)
            asset = AssetStore(temporary, project).upload('test.zip', archive.getvalue())
            connected, commands = [interface()], []

            def sdk_command(*args):
                commands.append(args[4])
                if args[4] == 'build':
                    connected[:] = [interface('20:30:40:50:60:70')]

            with patch.object(list_ports, 'comports', side_effect=lambda: connected), \
                 patch('web_console.asset_worker._idf_runtime', return_value=('python', {}, Path('/fixture/idf.py'))), \
                 patch('web_console.asset_worker._idf_command', side_effect=sdk_command):
                report = execute(Path(temporary) / 'assets' / asset['id'], project,
                                 Path(temporary) / 'result.json', 900, board=board(), trusted_root=temporary)
            self.assertEqual(commands, ['set-target', 'build'])
            self.assertEqual(report['status'], 'ERROR')
            self.assertFalse(report['hardware_execution_attempted'])
            self.assertIn('another device', ' '.join(report['details']['errors']))

    def test_native_adapter_routes_guarded_ui_plan_without_changing_cli_default(self):
        from backends.native import NativeBackend
        from common.models import RunPlan, TargetProfile
        from providers.native import NativeProvider
        backend = NativeBackend()
        config = {'port': 'COM9', 'type': 'xiao', 'console_device_guard': board()}
        plan = RunPlan('fixture', 'native', TargetProfile('desk', 'native', config),
                       tuple(NativeProvider().discover({'tests': 'ADD'})), {}, {}, ())
        argv = backend.commands(plan, Path('/tmp/guarded-native'))[0][0]
        self.assertEqual(Path(argv[2]).parts[-2:], ('web_console', 'native_guard.py'))
        self.assertEqual(json.loads(argv[4])['identity_id'], board()['identity_id'])
        self.assertIn('--', argv)
        self.assertEqual(len(backend.planning_inputs(plan.target, plan.items, plan.options)), 3)
        config.pop('console_device_guard')
        self.assertEqual(Path(backend.commands(plan, Path('/tmp/plain-native'))[0][0][2]).parts[-3:],
                         ('vendor', 'native', 'act4_dualboard.py'))


if __name__ == '__main__':
    unittest.main()
