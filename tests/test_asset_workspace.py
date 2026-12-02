"""Per-execution scratch reclamation without touching uploads or evidence."""
import io
import json
from pathlib import Path
import subprocess
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock, patch
import zipfile

import pytest

from execution.process import ProcessCleanupError
from web_console.assets import AssetStore


PROJECT = Path(__file__).resolve().parents[1]


def uploaded(store, source, *, kind='python', backend='host'):
    entry = 'test.py' if kind == 'python' else 'test.c'
    files = {
        'manifest.json': json.dumps({'schema_version': '1.0', 'kind': kind,
            'entry': entry, 'data': 'data.json', 'target': {'backend': backend}}),
        entry: source,
        'data.json': json.dumps({'cases': [{'id': 'one', 'input': {}, 'expected': 7}]}),
    }
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return store.upload('fixture.zip', stream.getvalue())


@pytest.mark.parametrize('actual', [7, 8])
def test_validation_reclaims_scratch_and_preserves_upload_and_evidence(tmp_path, actual):
    store = AssetStore(tmp_path, PROJECT)
    source = (
        'from pathlib import Path\nimport os\n'
        'def run_tests(data, context):\n'
        f'    assert Path.cwd() != Path({str(PROJECT)!r})\n'
        '    Path("relative-temp.txt").write_text("scratch")\n'
        '    Path(os.environ["TMP"], "temp.txt").write_text("scratch")\n'
        '    Path(__file__).write_text("changed working copy")\n'
        '    Path(context["output_dir"], "diagnostic.txt").write_text("keep")\n'
        f'    return [{{"id": "one", "actual": {actual}}}]\n'
    )
    asset = uploaded(store, source)
    original = store.root / asset['id'] / 'files' / 'test.py'
    result = store.validate(asset['id'], execute=True)
    execution = next((store.root / asset['id'] / 'executions').iterdir())
    assert result['report']['status'] == ('PASS' if actual == 7 else 'FAIL')
    assert original.read_text() == source
    assert not (original.parent / 'relative-temp.txt').exists()
    assert not (PROJECT / 'relative-temp.txt').exists()
    receipt = json.loads((execution / 'workspace.json').read_text())
    assert receipt['status'] == 'CLEANED'
    assert not list(execution.glob('.work-*'))
    assert (execution / 'diagnostic.txt').read_text() == 'keep'
    assert (execution / 'validation-worker.log').exists()
    report = json.loads((execution / 'report.json').read_text())
    assert report['cleanup']['status'] == 'CLEANED'
    assert result['report']['cleanup']['status'] == 'CLEANED'


def test_missing_board_port_does_not_allocate_scratch(tmp_path):
    store = AssetStore(tmp_path, PROJECT)
    asset = uploaded(store, 'int asset_evaluate(void) { return 0; }', kind='c', backend='esp-idf-serial')
    output = tmp_path / 'new-output'
    with patch('web_console.assets.idf_dependency_status', return_value=(True, 'fixture')):
        with pytest.raises(ValueError, match='serial board'):
            store.execution_spec(asset['id'], {'output_dir': str(output)})
    assert not output.exists()


def test_validation_launch_failure_cleans_allocated_scratch(tmp_path):
    store = AssetStore(tmp_path, PROJECT)
    asset = uploaded(store, 'def run_tests(data, context): return []')
    with patch('subprocess.Popen', side_effect=OSError('fixture spawn failure')):
        with pytest.raises(OSError, match='spawn failure'):
            store.validate(asset['id'], execute=True)
    execution = next((store.root / asset['id'] / 'executions').iterdir())
    assert json.loads((execution / 'workspace.json').read_text())['status'] == 'CLEANED'
    assert not list(execution.glob('.work-*'))


def test_validation_uncertain_process_exit_retains_scratch(tmp_path):
    store = AssetStore(tmp_path, PROJECT)
    asset = uploaded(store, 'def run_tests(data, context): return []')
    child = Mock(pid=123456)
    child.wait.side_effect = subprocess.TimeoutExpired('fixture', 1)
    with patch('web_console.assets.subprocess.Popen', return_value=child), \
         patch('execution.process._terminate', side_effect=ProcessCleanupError('unconfirmed fixture')):
        with pytest.raises(ProcessCleanupError):
            store.validate(asset['id'], execute=True)
    execution = next((store.root / asset['id'] / 'executions').iterdir())
    assert json.loads((execution / 'workspace.json').read_text())['status'] == 'DEFERRED'
    assert list(execution.glob('.work-*'))


def test_validation_worker_declared_unknown_keeps_work_files(tmp_path):
    store = AssetStore(tmp_path, PROJECT)
    asset = uploaded(store, 'def run_tests(data, context): return []')
    def worker(argv, **kwargs):
        report_path = Path(argv[argv.index('--output') + 1])
        report_path.write_text(json.dumps({'status': 'UNKNOWN', 'cases': [], 'details': {}, 'validation': {}}))
        return Mock(wait=Mock(return_value=2), returncode=2)
    with patch('web_console.assets.subprocess.Popen', side_effect=worker):
        result = store.validate(asset['id'], execute=True)
    assert result['report']['cleanup']['status'] == 'DEFERRED'
    assert result['report']['status'] == 'UNKNOWN'


@pytest.mark.parametrize('fail_build', [False, True])
def test_generated_firmware_survives_owned_workspace_cleanup(tmp_path, fail_build):
    from execution.workspace import RunWorkspace
    from web_console.asset_worker import execute
    store = AssetStore(tmp_path / 'stored', PROJECT)
    asset = uploaded(store, 'int asset_evaluate(void) { return 0; }', kind='c', backend='esp-idf-serial')
    output = tmp_path / 'attempt' / 'report.json'
    serial_tools = ModuleType('serial.tools')
    serial_tools.list_ports = SimpleNamespace(comports=lambda: [])
    def command(argv, project, environment, output_dir, stage, timeout):
        (Path(output_dir) / (stage + '.log')).write_text('keep diagnostics')
        if stage == 'build':
            build = project / 'build'
            build.mkdir()
            (build / 'app.bin').write_bytes(b'firmware')
            (build / 'app.elf').write_bytes(b'elf')
            (build / 'flasher_args.json').write_text('{"flash_files":{"0x10000":"app.bin"}}')
            (build / 'huge-object.o').write_bytes(b'disposable')
            (build / 'log').mkdir()
            (build / 'log/idf_py_stdout_output_1').write_text('raw IDF stdout')
            if fail_build:
                raise ValueError('fixture build failure')
    def collect(port, token, count, accept, output_dir, timeout, **options):
        accept({'id': 'one', 'actual': 7})
        return {'completed': True}
    with patch.dict('sys.modules', {'serial': ModuleType('serial'), 'serial.tools': serial_tools}), \
         patch('web_console.device_guard.verify_board', return_value={}), \
         patch('web_console.asset_worker._idf_runtime', return_value=('python', {}, Path('/fixture/idf.py'))), \
         patch('web_console.asset_worker._idf_command', side_effect=command), \
         patch('web_console.asset_worker._serial_collect', side_effect=collect):
        report = execute(store.root / asset['id'], PROJECT, output, board={'port': 'FIXTURE'})
    assert report['status'] == ('ERROR' if fail_build else 'PASS')
    workspace = RunWorkspace.load(output.parent)
    assert workspace.cleanup(True)['status'] == 'CLEANED'
    assert not workspace.path.exists()
    assert (output.parent / 'firmware/build/app.bin').read_bytes() == b'firmware'
    assert (output.parent / 'firmware/build/app.elf').read_bytes() == b'elf'
    assert (output.parent / 'firmware/build/flasher_args.json').exists()
    assert (output.parent / 'firmware/main/test.c').exists()
    assert not (output.parent / 'firmware/build/huge-object.o').exists()
    assert (output.parent / 'firmware/build/log/idf_py_stdout_output_1').read_text() == 'raw IDF stdout'
    assert (output.parent / 'build.log').read_text() == 'keep diagnostics'
    assert all(Path(item['path']).exists() for item in report['artifacts'])


def test_validation_firmware_preservation_failure_defers_cleanup(tmp_path):
    store = AssetStore(tmp_path, PROJECT)
    asset = uploaded(store, 'def run_tests(data, context): return []')
    def worker(argv, **kwargs):
        report_path = Path(argv[argv.index('--output') + 1])
        report_path.write_text(json.dumps({'status': 'ERROR', 'details': {'cleanup_deferred': True}, 'validation': {}}))
        return Mock(wait=Mock(return_value=2), returncode=2)
    with patch('web_console.assets.subprocess.Popen', side_effect=worker):
        result = store.validate(asset['id'], execute=True)
    assert result['report']['cleanup']['status'] == 'DEFERRED'
    assert result['report']['status'] == 'ERROR'


def test_parent_keeps_firmware_when_worker_exits_without_report(tmp_path):
    from execution.workspace import RunWorkspace
    from web_console.job_worker import _asset_process
    journal = SimpleNamespace(directory=tmp_path / 'job')
    output = journal.directory / 'asset-output' / '1'
    workspace = RunWorkspace.create(output)
    build = workspace.path / 'idf_project/build'
    build.mkdir(parents=True)
    (build / 'app.bin').write_bytes(b'completed before cancellation')
    (build / 'huge-object.o').write_bytes(b'temporary')
    sources = workspace.path / 'idf_project/main/build'
    sources.mkdir(parents=True)
    (sources / 'helper.c').write_text('generated source evidence')
    def stopped_worker(board, index, spec, journal, project_dir, ownership):
        ownership.update(started=True, stopped=True)
        return {'status': 'CANCELLED', 'details': {}, 'cases': []}
    with patch('web_console.assets.AssetStore.execution_spec', return_value={'report_path': str(output / 'report.json')}), \
         patch('web_console.job_worker._run_asset_process', side_effect=stopped_worker):
        report = _asset_process(None, 0, {'asset_id': 'fixture'}, journal, PROJECT, tmp_path)
    assert report['cleanup']['status'] == 'CLEANED'
    assert not workspace.path.exists()
    assert (output / 'firmware/build/app.bin').read_bytes() == b'completed before cancellation'
    assert (output / 'firmware/main/build/helper.c').read_text() == 'generated source evidence'


def test_validation_timeout_honors_already_written_unknown_report(tmp_path):
    store = AssetStore(tmp_path, PROJECT)
    asset = uploaded(store, 'def run_tests(data, context): return []')
    def worker(argv, **kwargs):
        report_path = Path(argv[argv.index('--output') + 1])
        report_path.write_text(json.dumps({'status': 'UNKNOWN', 'details': {}, 'validation': {}}))
        return Mock(wait=Mock(side_effect=subprocess.TimeoutExpired('fixture', 1)))
    with patch('web_console.assets.subprocess.Popen', side_effect=worker), \
         patch('execution.process._terminate'):
        result = store.validate(asset['id'], execute=True)
    execution = next((store.root / asset['id'] / 'executions').iterdir())
    assert result['layers']['offline']['status'] == 'TIMEOUT'
    assert json.loads((execution / 'workspace.json').read_text())['status'] == 'DEFERRED'
    assert list(execution.glob('.work-*'))


def test_validation_cleanup_receipt_tamper_preserves_test_verdict(tmp_path):
    store = AssetStore(tmp_path, PROJECT)
    asset = uploaded(store, 'def run_tests(data, context): return []')
    def worker(argv, **kwargs):
        report_path = Path(argv[argv.index('--output') + 1])
        report_path.write_text(json.dumps({'status': 'PASS', 'details': {}, 'validation': {}}))
        (report_path.parent / 'workspace.json').write_text('{}')
        return Mock(wait=Mock(return_value=0), returncode=0)
    with patch('web_console.assets.subprocess.Popen', side_effect=worker):
        result = store.validate(asset['id'], execute=True)
    assert result['report']['status'] == 'PASS'
    assert result['report']['cleanup']['status'] == 'ERROR'
    execution = next((store.root / asset['id'] / 'executions').iterdir())
    assert list(execution.glob('.work-*'))


@pytest.mark.parametrize('stage', ['host', 'idf'])
@pytest.mark.parametrize('stop_error', [OSError('fixture stop failure'), subprocess.TimeoutExpired('taskkill', 1)])
def test_command_termination_errors_never_claim_confirmed_cleanup(tmp_path, stage, stop_error):
    from web_console.asset_worker import _host_command, _idf_command
    stream_path = tmp_path / 'empty-output'
    stream_path.write_bytes(b'')
    with stream_path.open('rb') as stream:
        child = Mock(pid=123456, stdout=stream, poll=Mock(return_value=None))
        with patch('execution.process.subprocess.Popen', return_value=child), \
             patch('execution.process._terminate', side_effect=stop_error):
            with pytest.raises(ProcessCleanupError):
                if stage == 'host':
                    _host_command(['fixture'], tmp_path, tmp_path, 'program', 0.01)
                else:
                    _idf_command(['fixture'], tmp_path, {}, tmp_path, 'build', 0.01)
    journal = tmp_path / ('program.command.json' if stage == 'host' else 'build.command.json')
    evidence = json.loads(journal.read_text())
    assert evidence['returncode'] is None
    assert evidence['stopped_process_tree'] is False

