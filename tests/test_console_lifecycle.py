"""Regression evidence for uploaded process ownership and report attribution."""
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

import pytest

from execution.process import ProcessCleanupError
from web_console.asset_worker import _host_command
from web_console.job_worker import Journal, _aggregate, _asset_process
from web_console.jobs import JobManager
from web_console.report_io import export_csv, import_csv


PROJECT = Path(__file__).resolve().parents[1]


def _journal(tmp_path):
    manager = JobManager(PROJECT, tmp_path, launch_workers=False)
    job = manager.submit_run({'mode': 'demo'})
    return Journal(manager._directory(job['id']))


def test_host_protocol_preserves_stdin_stderr_and_private_environment(tmp_path, monkeypatch):
    monkeypatch.setenv('DATABASE_PASSWORD', 'excluded-fixture-value')
    program = 'import os,sys; print(sys.stdin.read().strip()); print(os.getenv("DATABASE_PASSWORD","absent"),file=sys.stderr)'
    result = _host_command([sys.executable, '-c', program], tmp_path, tmp_path,
                           'program', 3, input_text='{"id":"case","actual":5}\n')
    assert result.returncode == 0
    assert json.loads((tmp_path / 'program.stdout.jsonl').read_text())['actual'] == 5
    assert (tmp_path / 'program.stderr.log').read_text().strip() == 'absent'
    evidence = json.loads((tmp_path / 'program.command.json').read_text())
    assert evidence['stopped_process_tree'] is True


@pytest.mark.skipif(os.name == 'nt', reason='POSIX process-group regression; Windows uses taskkill /T')
def test_host_timeout_stops_grandchildren_and_records_cleanup(tmp_path):
    pid_path = tmp_path / 'grandchild.pid'
    program = ('import subprocess,sys,time; from pathlib import Path; '
               'child=subprocess.Popen([sys.executable,"-c","import time; time.sleep(60)"]); '
               f'Path({str(pid_path)!r}).write_text(str(child.pid)); time.sleep(60)')
    with pytest.raises(TimeoutError):
        _host_command([sys.executable, '-c', program], tmp_path, tmp_path, 'program', 0.4)
    pid = int(pid_path.read_text())
    stat = Path(f'/proc/{pid}/stat')
    assert not stat.exists() or stat.read_text().split()[2] == 'Z'
    evidence = json.loads((tmp_path / 'program.command.json').read_text())
    assert evidence['timed_out'] is True
    assert evidence['stopped_process_tree'] is True
    assert isinstance(evidence['returncode'], int)


def test_nonfinite_asset_stdout_is_logged_and_worker_is_reaped(tmp_path):
    journal = _journal(tmp_path)
    report_path = tmp_path / 'child' / 'report.json'
    report_path.parent.mkdir()
    script = ('import json,time; from pathlib import Path; '
              'print(\'{"kind":"progress","current":NaN}\',flush=True); '
              'print(\'{"kind":"progress","current":1e999}\',flush=True); '
              'time.sleep(0.1); '
              f'Path({str(report_path)!r}).write_text(json.dumps({{"status":"PASS","cases":[],"counts":{{}}}}))')
    spec = {'argv': [sys.executable, '-c', script], 'report_path': str(report_path), 'timeout_s': 3}
    with patch('web_console.assets.AssetStore.execution_spec', return_value=spec):
        report = _asset_process(None, 0, {'asset_id': 'fixture'}, journal, PROJECT, tmp_path)
    assert report['status'] == 'PASS'
    events = [json.loads(line) for line in (journal.directory / 'events.jsonl').read_text().splitlines()]
    assert len([event for event in events if event['kind'] == 'log']) == 2


def test_asset_output_handler_exception_stops_owned_worker(tmp_path):
    journal = _journal(tmp_path)
    report_path = tmp_path / 'child' / 'report.json'
    report_path.parent.mkdir()
    script = 'import time; print(\'{"kind":"fixture_event"}\',flush=True); time.sleep(60)'
    spec = {'argv': [sys.executable, '-c', script], 'report_path': str(report_path), 'timeout_s': 3}
    actual_popen, children = subprocess.Popen, []
    def capture(*args, **kwargs):
        child = actual_popen(*args, **kwargs)
        if Path(args[0][0]).stem.casefold() != 'taskkill':
            children.append(child)
        return child
    original_emit = journal.emit
    def emit(kind, **fields):
        if kind == 'fixture_event':
            raise RuntimeError('fixture journal failure')
        return original_emit(kind, **fields)
    with patch('web_console.assets.AssetStore.execution_spec', return_value=spec), \
         patch('web_console.job_worker.subprocess.Popen', side_effect=capture), \
         patch.object(journal, 'emit', side_effect=emit):
        with pytest.raises(RuntimeError, match='journal failure'):
            _asset_process(None, 0, {'asset_id': 'fixture'}, journal, PROJECT, tmp_path)
    assert len(children) == 1
    assert children[0].poll() is not None


def test_asset_reader_start_failure_stops_owned_worker(tmp_path):
    journal = _journal(tmp_path)
    spec = {'argv': [sys.executable, '-c', 'import time; time.sleep(60)'],
            'report_path': str(tmp_path / 'report.json'), 'timeout_s': 3}
    actual_popen, children = subprocess.Popen, []
    def capture(*args, **kwargs):
        child = actual_popen(*args, **kwargs)
        if Path(args[0][0]).stem.casefold() != 'taskkill':
            children.append(child)
        return child
    with patch('web_console.assets.AssetStore.execution_spec', return_value=spec), \
         patch('web_console.job_worker.subprocess.Popen', side_effect=capture), \
         patch('web_console.job_worker.threading.Thread.start', side_effect=RuntimeError('reader unavailable')):
        with pytest.raises(RuntimeError, match='reader unavailable'):
            _asset_process(None, 0, {'asset_id': 'fixture'}, journal, PROJECT, tmp_path)
    assert len(children) == 1
    assert children[0].poll() is not None
    assert children[0].stdout.closed


def test_asset_output_failure_requires_confirmed_cleanup(tmp_path):
    journal = _journal(tmp_path)
    report_path = tmp_path / 'child' / 'report.json'
    report_path.parent.mkdir()
    script = 'print(\'{"kind":"fixture_event"}\',flush=True)'
    spec = {'argv': [sys.executable, '-c', script], 'report_path': str(report_path), 'timeout_s': 3}
    original_emit = journal.emit
    def emit(kind, **fields):
        if kind == 'fixture_event':
            raise RuntimeError('fixture journal failure')
        return original_emit(kind, **fields)
    with patch('web_console.assets.AssetStore.execution_spec', return_value=spec), \
         patch.object(journal, 'emit', side_effect=emit), \
         patch('web_console.job_worker._stop_child', return_value=False):
        with pytest.raises(ProcessCleanupError, match='unconfirmed'):
            _asset_process(None, 0, {'asset_id': 'fixture'}, journal, PROJECT, tmp_path)


def test_aggregate_native_not_run_is_counted_once(tmp_path):
    from providers.native import NativeProvider
    size = len(NativeProvider().discover({'tests': ['ADD']}))
    report = _aggregate([{'status': 'ERROR', 'counts': {'scheduled': size, 'not_run': size}}],
        _journal(tmp_path), {'mode': 'native', 'groups': ['ADD'], 'boards': [{'port': 'COM1'}]})
    assert report['counts']['scheduled'] == size
    assert report['counts']['not_run'] == size
    assert len(report['cases']) == size


def test_two_board_asset_reports_keep_attribution_and_evidence_through_csv(tmp_path):
    children = []
    for identity in ('board-a', 'board-b'):
        children.append({'run_id': identity, 'attempt_id': identity + '-attempt', 'status': 'PASS',
            'target': {'id': identity, 'backend': 'esp-idf-serial'}, 'verification_scope': 'board-serial',
            'hardware_tested': True, 'validation': {'compile': {'status': 'PASS'}},
            'artifacts': [{'kind': 'serial-log', 'path': identity + '/serial.log'}],
            'cases': [{'case_id': 'same-case', 'target_id': identity, 'status': 'PASS',
                       'expected': 5, 'actual': 5, 'attempt_id': identity + '-attempt'}],
            'counts': {'passed': 1}})
    report = _aggregate(children, _journal(tmp_path), {'mode': 'asset', 'asset_id': 'fixture'})
    restored = import_csv(export_csv(report))
    assert {row['target_id'] for row in restored['cases']} == {'board-a', 'board-b'}
    assert [row['target'] for row in restored['children']] == [row['target'] for row in children]
    for row in restored['children']:
        assert row['validation']['compile']['status'] == 'PASS'
        assert row['hardware_tested'] is True
        assert row['verification_scope'] == 'board-serial'
        assert row['artifacts']
