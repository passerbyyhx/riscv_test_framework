"""Asset supervisors release scratch only after process ownership is settled."""
import json
import os
from pathlib import Path
import sys

import pytest

from execution.process import ProcessCleanupError
from web_console import job_worker
from web_console.jobs import JobManager


PROJECT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('raises_cleanup_error', [True, False])
def test_cancellation_cannot_acknowledge_unconfirmed_process_exit(tmp_path, monkeypatch, raises_cleanup_error):
    manager = JobManager(PROJECT, tmp_path, launch_workers=False)
    job = manager.submit_run({'mode': 'asset', 'asset_id': 'fixture'})

    def uncertain(_board, _index, _request, journal, *_paths):
        (journal.directory / 'cancel.request').touch()
        if raises_cleanup_error:
            raise ProcessCleanupError('Fixture child exit remains unconfirmed')
        return {'status': 'UNKNOWN', 'cases': [], 'counts': {},
                'details': {'error_type': 'ProcessCleanupError', 'reconciliation_required': True}}

    monkeypatch.setattr(job_worker, '_one_asset', uncertain)
    job_worker.execute_job(PROJECT, tmp_path, job['id'])

    finished = manager.get_job(job['id'])
    assert finished['status'] == 'UNKNOWN'
    assert finished['reconciliation_required'] is True
    assert finished['cancellation_acknowledged'] is False
    assert finished['result']['status'] == 'UNKNOWN'


def _fixture(tmp_path, monkeypatch, *, status='PASS', details=None, tail=''):
    from execution.workspace import RunWorkspace
    manager = JobManager(PROJECT, tmp_path, launch_workers=False)
    job = manager.submit_run({'mode': 'asset', 'asset_id': 'fixture'})
    journal = job_worker.Journal(manager._directory(job['id']))
    output = journal.directory / 'asset-output' / '1'
    workspace = RunWorkspace.create(output)
    (workspace.path / 'temporary.o').write_text('scratch')
    (output / 'firmware.bin').write_bytes(b'firmware')
    (output / 'compile.command.json').write_text(json.dumps({'returncode': 0, 'stopped_process_tree': True}))
    report_path = output / 'report.json'
    report = {'status': status, 'cases': [], 'counts': {}, 'details': details or {}}
    script = '\n'.join([
        'import json, time', 'from pathlib import Path',
        f'Path({str(report_path)!r}).write_text({json.dumps(report)!r}, encoding="utf-8")',
        'print("fixture output", flush=True)', tail,
    ])
    spec = {'argv': [sys.executable, '-B', '-c', script], 'report_path': str(report_path),
            'workspace_path': str(workspace.path), 'timeout_s': 5, 'env': dict(os.environ)}
    monkeypatch.setattr('web_console.assets.AssetStore.execution_spec', lambda *_args, **_kwargs: spec)
    # These fixture scripts never spawn descendants. Model a confirmed owner
    # stop without requiring Windows taskkill access in the offline sandbox.
    def stop_fixture_worker(process):
        if process.poll() is None:
            process.kill()
        process.wait(timeout=5)
        return True

    monkeypatch.setattr(job_worker, '_stop_child', stop_fixture_worker)
    return journal, output, workspace, spec


def _run(journal, tmp_path):
    return job_worker._asset_process(None, 0, {'asset_id': 'fixture'}, journal, PROJECT, tmp_path)


@pytest.mark.parametrize('status', ['PASS', 'FAIL', 'ERROR'])
def test_parent_cleans_only_scratch_and_preserves_report_verdict(tmp_path, monkeypatch, status):
    journal, output, workspace, _spec = _fixture(tmp_path, monkeypatch, status=status)

    report = _run(journal, tmp_path)

    assert not workspace.path.exists()
    assert report['status'] == status
    assert report['cleanup']['status'] == 'CLEANED'
    assert json.loads((output / 'report.json').read_text())['cleanup']['status'] == 'CLEANED'
    assert json.loads(workspace.receipt_path.read_text())['status'] == 'CLEANED'
    assert (output / 'firmware.bin').read_bytes() == b'firmware'
    assert (output / 'compile.command.json').exists()
    assert (journal.directory / 'asset-worker-1.log').read_text().strip() == 'fixture output'
    aggregate = job_worker._aggregate([report], journal, {'mode': 'asset', 'asset_id': 'fixture'})
    assert aggregate['children'][0]['cleanup']['status'] == 'CLEANED'


@pytest.mark.parametrize('failure_point', ['spec', 'stage', 'spawn'])
def test_parent_cleans_allocated_scratch_when_startup_fails(tmp_path, monkeypatch, failure_point):
    journal, _output, workspace, _spec = _fixture(tmp_path, monkeypatch)

    def fail(*_args, **_kwargs):
        raise OSError('fixture startup failure')

    if failure_point == 'spec':
        monkeypatch.setattr('web_console.assets.AssetStore.execution_spec', fail)
    elif failure_point == 'stage':
        monkeypatch.setattr(journal, 'stage', fail)
    else:
        monkeypatch.setattr(job_worker.subprocess, 'Popen', fail)

    with pytest.raises(OSError, match='fixture startup failure'):
        _run(journal, tmp_path)

    assert not workspace.path.exists()
    assert json.loads(workspace.receipt_path.read_text())['status'] == 'CLEANED'


def test_parent_cleans_after_report_decode_failure(tmp_path, monkeypatch):
    journal, output, workspace, spec = _fixture(tmp_path, monkeypatch)
    spec['argv'] = [sys.executable, '-B', '-c',
                    f'from pathlib import Path; Path({spec["report_path"]!r}).write_text("invalid report")']

    with pytest.raises(json.JSONDecodeError):
        _run(journal, tmp_path)

    assert not workspace.path.exists()
    assert (output / 'report.json').read_text() == 'invalid report'
    assert json.loads(workspace.receipt_path.read_text())['status'] == 'CLEANED'


@pytest.mark.parametrize('failure_point', ['reader', 'log', 'event'])
def test_parent_cleans_after_output_failure_and_confirmed_stop(tmp_path, monkeypatch, failure_point):
    journal, _output, workspace, _spec = _fixture(tmp_path, monkeypatch, tail='time.sleep(60)')

    def fail(*_args, **_kwargs):
        raise RuntimeError('fixture output failure')

    if failure_point == 'reader':
        monkeypatch.setattr(job_worker.threading.Thread, 'start', fail)
    elif failure_point == 'log':
        original_open = Path.open

        def open_path(path, *args, **kwargs):
            if path.name == 'asset-worker-1.log':
                fail()
            return original_open(path, *args, **kwargs)

        monkeypatch.setattr(Path, 'open', open_path)
    else:
        original_emit = journal.emit

        def emit(kind, **fields):
            if kind == 'log':
                fail()
            return original_emit(kind, **fields)

        monkeypatch.setattr(journal, 'emit', emit)

    with pytest.raises(RuntimeError, match='fixture output failure'):
        _run(journal, tmp_path)

    assert not workspace.path.exists()
    assert json.loads(workspace.receipt_path.read_text())['status'] == 'CLEANED'


@pytest.mark.parametrize('reason', ['CANCELLED', 'TIMEOUT'])
def test_confirmed_parent_stop_cleans_scratch_and_persists_reason(tmp_path, monkeypatch, reason):
    journal, output, workspace, spec = _fixture(tmp_path, monkeypatch, tail='time.sleep(60)')
    original_emit = journal.emit
    if reason == 'TIMEOUT':
        spec['timeout_s'] = 1

    def stop_after_output(kind, **fields):
        result = original_emit(kind, **fields)
        if kind == 'log' and reason == 'CANCELLED':
            (journal.directory / 'cancel.request').touch()
        return result

    monkeypatch.setattr(journal, 'emit', stop_after_output)
    report = _run(journal, tmp_path)

    assert report['status'] == reason
    assert not workspace.path.exists()
    assert report['cleanup']['status'] == 'CLEANED'
    assert json.loads((output / 'report.json').read_text())['status'] == reason


@pytest.mark.parametrize('status,details', [
    ('UNKNOWN', {}), ('ERROR', {'error_type': 'ProcessCleanupError'}),
])
def test_worker_uncertainty_defers_cleanup_even_when_supervisor_exits(tmp_path, monkeypatch, status, details):
    journal, output, workspace, _spec = _fixture(tmp_path, monkeypatch, status=status, details=details)

    report = _run(journal, tmp_path)

    assert workspace.path.exists()
    assert report['status'] == 'UNKNOWN'
    assert report['cleanup']['status'] == 'DEFERRED'
    assert json.loads((output / 'report.json').read_text())['cleanup']['status'] == 'DEFERRED'


def test_unpreserved_firmware_defers_cleanup_without_changing_test_verdict(tmp_path, monkeypatch):
    journal, output, workspace, _spec = _fixture(tmp_path, monkeypatch, status='ERROR', details={
        'cleanup_deferred': True, 'error': 'Firmware evidence could not be copied'})

    report = _run(journal, tmp_path)

    assert workspace.path.exists()
    assert report['status'] == 'ERROR'
    assert report['cleanup']['status'] == 'DEFERRED'
    assert json.loads((output / 'report.json').read_text())['details']['cleanup_deferred'] is True


def test_cleanup_error_does_not_replace_failed_test_verdict(tmp_path, monkeypatch):
    journal, output, workspace, _spec = _fixture(tmp_path, monkeypatch, status='FAIL')
    original_unlink = Path.unlink

    def unlink(path, *args, **kwargs):
        if path == workspace.path / 'temporary.o':
            raise PermissionError('fixture scratch file remains open')
        return original_unlink(path, *args, **kwargs)

    monkeypatch.setattr(Path, 'unlink', unlink)
    report = _run(journal, tmp_path)

    assert report['status'] == 'FAIL'
    assert report['cleanup']['status'] == 'ERROR'
    assert (workspace.path / 'temporary.o').exists()
    assert json.loads((output / 'report.json').read_text())['status'] == 'FAIL'


def test_unfinished_command_journal_defers_parent_cleanup(tmp_path, monkeypatch):
    journal, output, workspace, _spec = _fixture(tmp_path, monkeypatch)
    (output / 'compile.command.json').write_text(json.dumps({'returncode': None, 'stopped_process_tree': False}))

    with pytest.raises(ProcessCleanupError):
        _run(journal, tmp_path)

    assert workspace.path.exists()
    assert json.loads(workspace.receipt_path.read_text())['status'] == 'DEFERRED'


def test_cancellation_does_not_replace_worker_uncertainty(tmp_path, monkeypatch):
    journal, _output, workspace, _spec = _fixture(tmp_path, monkeypatch, status='UNKNOWN', tail='time.sleep(60)')
    original_emit = journal.emit

    def cancel_after_output(kind, **fields):
        result = original_emit(kind, **fields)
        if kind == 'log':
            (journal.directory / 'cancel.request').touch()
        return result

    monkeypatch.setattr(journal, 'emit', cancel_after_output)
    report = _run(journal, tmp_path)

    assert report['status'] == 'UNKNOWN'
    assert report['cleanup']['status'] == 'DEFERRED'
    assert workspace.path.exists()


def test_failed_first_termination_keeps_scratch_after_later_stop_succeeds(tmp_path, monkeypatch):
    journal, _output, workspace, spec = _fixture(tmp_path, monkeypatch, tail='time.sleep(60)')
    spec['timeout_s'] = -1
    original_stop = job_worker._stop_child
    stop_attempts = []

    def stop(process):
        stop_attempts.append(process)
        return False if len(stop_attempts) == 1 else original_stop(process)

    monkeypatch.setattr(job_worker, '_stop_child', stop)
    with pytest.raises(ProcessCleanupError):
        _run(journal, tmp_path)

    assert stop_attempts[-1].poll() is not None
    assert workspace.path.exists()
    assert json.loads(workspace.receipt_path.read_text())['status'] == 'DEFERRED'


def test_cleanup_exception_without_message_still_defers_scratch_removal(tmp_path, monkeypatch):
    journal, _output, workspace, _spec = _fixture(tmp_path, monkeypatch, tail='time.sleep(60)')
    original_emit = journal.emit

    def uncertain(kind, **fields):
        if kind == 'log':
            raise ProcessCleanupError()
        return original_emit(kind, **fields)

    monkeypatch.setattr(journal, 'emit', uncertain)
    with pytest.raises(ProcessCleanupError) as raised:
        _run(journal, tmp_path)

    assert workspace.path.exists()
    assert raised.value.cleanup['status'] == 'DEFERRED'
