"""Integration of providers, immutable plans, locks, event journal, and reports."""
import hashlib
import json
import pytest
import re
from pathlib import Path
from unittest.mock import Mock
import xml.etree.ElementTree as ET
from common.models import BackendResult, TargetProfile, TestItem
from common.registry import register
from common.services.planning import create_plan
from common.services.runs import run_plan, request_cancel

class FixtureProvider:
    def discover(self, options):
        from pathlib import Path
        path = Path(options['source'])
        return [TestItem('fixture:case', 'fixture', 'example', str(path), 'case', hashlib.sha256(path.read_bytes()).hexdigest())]

class CountingBackend:
    calls = 0
    def execute(self, plan, context):
        type(self).calls += 1
        context.emit('case_completed', current=1, total=1, unit='case')
        return BackendResult('FAIL', {'unit':'case','executed':1,'passed':0,'failed':1},
                             [{'case_id':'fixture:case','status':'FAIL','expected':2,'actual':3}])

def test_failed_observation_retained_and_duplicate_request_not_reexecuted(tmp_path, monkeypatch):
    monkeypatch.setenv('RISCV_TEST_CACHE', str(tmp_path / 'cache'))
    source = tmp_path / 'fixture.txt'
    source.write_text('operand fixture')
    register('provider','fixture',FixtureProvider)
    register('backend','counting',CountingBackend)
    CountingBackend.calls = 0
    plan = create_plan('fixture', TargetProfile('fixture','counting'), {'source':str(source)})
    result = run_plan(plan, tmp_path / 'results', idempotency_key='single-submission')
    again = run_plan(plan, tmp_path / 'results', idempotency_key='single-submission')
    assert result['status'] == again['status'] == 'FAIL'
    assert result['run_id'] == again['run_id']
    assert CountingBackend.calls == 1
    from pathlib import Path
    directory = Path(result['run_dir'])
    assert json.loads((directory / 'report.json').read_text())['cases'][0]['actual'] == 3
    assert request_cancel(directory)['requested'] is False
    source.unlink()
    archived = run_plan(plan, tmp_path / 'results', idempotency_key='single-submission')
    assert archived['run_id'] == result['run_id']
    assert CountingBackend.calls == 1
    with pytest.raises(ValueError, match='changed'):
        run_plan(plan, tmp_path / 'results', idempotency_key='different-submission')


def test_real_run_elapsed_and_broken_console_are_retained(tmp_path, monkeypatch):
    monkeypatch.setenv('RISCV_TEST_CACHE', str(tmp_path / 'cache'))
    source = tmp_path / 'fixture.txt'
    source.write_text('fixture')
    register('provider', 'fixture', FixtureProvider)
    register('backend', 'counting', CountingBackend)
    plan = create_plan('fixture', TargetProfile('fixture', 'counting'), {'source':str(source)})
    def broken_console(event):
        raise BrokenPipeError('Console disconnected')
    # Windows clocks can return the same tick across this fast fixture.
    clock = Mock()
    clock.monotonic.side_effect = (100.0, 100.25, 100.5)
    monkeypatch.setattr('common.services.runs.time', clock)
    result = run_plan(plan, tmp_path / 'results', subscriber=broken_console)
    directory = Path(result['run_dir'])
    assert result['status'] == 'FAIL'
    assert 'BrokenPipeError' in result['event_delivery_warning']
    assert result['execution_elapsed_s'] == 0.25
    assert result['end_to_end_elapsed_s'] == 0.5
    html = (directory / 'report.html').read_text()
    payload = json.loads(re.search(r'<script id="report-data" type="application/json">(.*?)</script>', html, re.S).group(1))
    assert payload['execution_elapsed_s'] == result['execution_elapsed_s']
    assert 'num(data.execution_elapsed_s)' in html
    events = [json.loads(row) for row in (directory / 'events.jsonl').read_text().splitlines()]
    assert events[-1]['kind'] == 'run_finished'


@pytest.mark.parametrize('invalid_kind', ['exception', 'nonfinite'])
def test_backend_operational_errors_are_terminal_and_not_green_junit(tmp_path, monkeypatch, invalid_kind):
    monkeypatch.setenv('RISCV_TEST_CACHE', str(tmp_path / 'cache'))
    source = tmp_path / 'fixture.txt'
    source.write_text('fixture')
    class InvalidBackend:
        def execute(self, plan, context):
            if invalid_kind == 'exception':
                raise OSError('Compiler is missing')
            return BackendResult('PASS', cases=[{'case_id':'fixture:case', 'status':'PASS', 'actual':float('inf')}])
    register('provider', 'fixture', FixtureProvider)
    register('backend', 'invalid-fixture', InvalidBackend)
    plan = create_plan('fixture', TargetProfile('fixture', 'invalid-fixture'), {'source':str(source)})
    result = run_plan(plan, tmp_path / 'results')
    assert result['status'] == 'ERROR'
    directory = Path(result['run_dir'])
    assert json.loads((directory / 'state.json').read_text())['status'] == 'ERROR'
    assert ET.parse(directory / 'junit.xml').getroot().attrib['errors'] == '1'


def test_serial_lock_identity_matches_normalized_native_port():
    from common.services.runs import _resources
    assert _resources(TargetProfile('a', 'native', {'port':' COM4 '})) == _resources(TargetProfile('b', 'native', {'port':'com4'}))


def test_uncertain_process_cleanup_retains_physical_resource_lock(tmp_path, monkeypatch):
    from execution.process import ProcessCleanupError
    from execution.lock import LockBusy
    monkeypatch.setenv('RISCV_TEST_CACHE', str(tmp_path / 'cache'))
    source = tmp_path / 'fixture.txt'
    source.write_text('fixture')
    class UncertainBackend:
        def execute(self, plan, context):
            raise ProcessCleanupError('Child termination could not be verified')
    register('provider', 'fixture', FixtureProvider)
    register('backend', 'uncertain-fixture', UncertainBackend)
    plan = create_plan('fixture', TargetProfile('fixture', 'uncertain-fixture', {'port':'COM4'}), {'source':str(source)})
    result = run_plan(plan, tmp_path / 'results')
    assert result['status'] == 'UNKNOWN'
    lock = Path(result['details']['retained_resource_locks'][0])
    assert json.loads(lock.read_text())['reconciliation_required']
    with pytest.raises(LockBusy):
        run_plan(plan, tmp_path / 'other-results')

def test_empty_selection_is_no_tests(tmp_path, monkeypatch):
    monkeypatch.setenv('RISCV_TEST_CACHE', str(tmp_path / 'cache'))
    source = tmp_path / 'fixture.txt'
    source.write_text('fixture')
    register('provider','fixture',FixtureProvider)
    register('backend','counting',CountingBackend)
    plan = create_plan('fixture', TargetProfile('fixture','counting'), {'source':str(source)}, select=['absent'])
    assert run_plan(plan, tmp_path / 'results')['status'] == 'NO_TESTS'
