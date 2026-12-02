"""Regression coverage for upstream provenance, placement, and interruption."""
import hashlib
import json
import os
from pathlib import Path
import shlex
import sys
import time

import pytest

from backends.upstream import Backend, _dut_command, classify_summary, passthrough
from common.models import RunContext, RunPlan, TargetProfile, TestItem
from execution.placement import command_for
from scripts.release import check_upstream_snapshot


def _batch(tmp_path, command, *, count=1, **settings):
    elfs = tmp_path / 'elfs'
    elfs.mkdir()
    run = tmp_path / 'run'
    run.mkdir()
    items = []
    for index in range(count):
        (elfs / f'{index}.elf').write_text('fixture')
        items.append(TestItem(f'upstream:{index}', 'upstream', str(index), 'unused',
                              metadata={'relative_path': f'{index}.S'}))
    target = TargetProfile('fixture', 'upstream', {'command': command, 'elf_dir': str(elfs),
                                                  'root': str(tmp_path), **settings})
    inputs = Backend().planning_inputs(target, items, {})
    plan = RunPlan('fixture', 'upstream', target, tuple(items), {}, inputs, ())
    return plan, RunContext('run', 'attempt', run, lambda *a, **k: None, run / 'cancel')


def test_failed_summary_after_pass_on_same_line_is_not_swallowed():
    text = 'RVCP-SUMMARY: TEST PASSED - Test File "a" RVCP-SUMMARY: TEST FAILED - Test File "b"'
    outcome = classify_summary(text, 0)
    assert outcome['status'] == 'FAIL'
    assert outcome['summaries'] == ['PASSED', 'FAILED']


def test_make_absolute_path_assignment_is_mapped(tmp_path):
    execution = {'kind':'container', 'image':'sha256:' + 'a' * 64,
                 'mounts':[{'local':str(tmp_path), 'remote':'/workspace'}]}
    placed = command_for(execution, ['make', 'tests', f'CONFIG_FILES={tmp_path}/target.yaml'], cwd=tmp_path)
    assert placed.argv[-1] == 'CONFIG_FILES=/workspace/target.yaml'


def test_debug_relative_script_is_bound_and_drift_prevents_execution(tmp_path):
    script = tmp_path / 'dut-debug.py'
    script.write_text('print(\'RVCP-SUMMARY: TEST PASSED - Test File "fixture"\')\n')
    (tmp_path / 'dut.py').write_text('raise RuntimeError("Wrong debug setting")\n')
    plan, context = _batch(tmp_path, shlex.join([sys.executable, 'dut{debug:-debug}.py']), debug=True)
    assert str(script.resolve()) in plan.inputs
    assert str((tmp_path / 'dut.py').resolve()) not in plan.inputs
    assert Backend().execute(plan, context).status == 'PASS'
    script.write_text('raise RuntimeError("Changed input must not launch")\n')
    outcome = Backend().execute(plan, context)
    assert outcome.status == 'ERROR'
    assert outcome.counts['executed'] == 0
    assert 'command input changed' in outcome.cases[0]['reason']


@pytest.mark.skipif(os.name == 'nt', reason='POSIX executable fixture')
@pytest.mark.parametrize('command,path_value', [('./bin/dut', None), ('dut', 'bin')])
def test_dut_resolution_uses_runtime_directory_and_relative_path(tmp_path, command, path_value):
    folder = tmp_path / 'bin'
    folder.mkdir()
    script = folder / 'dut'
    script.write_text(f'#!{sys.executable}\nprint(\'RVCP-SUMMARY: TEST PASSED - Test File "fixture"\')\n')
    script.chmod(0o755)
    settings = {'env': {'PATH': path_value}} if path_value is not None else {}
    plan, context = _batch(tmp_path, command, **settings)
    assert str(script.resolve()) in plan.inputs
    assert Backend().execute(plan, context).status == 'PASS'


@pytest.mark.parametrize('component', ['source.zip', 'catalog.json', 'members.json'])
def test_release_check_rejects_each_changed_snapshot_component(tmp_path, component):
    manifest = {}
    for name, key in [('source.zip', 'archive_sha256'), ('catalog.json', 'catalog_sha256'),
                      ('members.json', 'members_sha256')]:
        contents = name.encode()
        (tmp_path / name).write_bytes(contents)
        manifest[key] = hashlib.sha256(contents).hexdigest()
    manifest['archive_bytes'] = (tmp_path / 'source.zip').stat().st_size
    (tmp_path / 'snapshot.json').write_text(json.dumps(manifest))
    check_upstream_snapshot(tmp_path)
    (tmp_path / component).write_bytes(b'changed')
    with pytest.raises(ValueError, match=component.replace('.', r'\.')):
        check_upstream_snapshot(tmp_path)


@pytest.mark.parametrize('operation', ['act', 'run-tests'])
def test_managed_container_activates_mise_and_locked_workspace_python(tmp_path, monkeypatch, operation):
    (tmp_path / 'framework').mkdir()
    calls = []
    monkeypatch.setattr('execution.process.run_command', lambda argv, **kw: calls.append((argv, kw)))
    execution = {'kind': 'container', 'image': 'sha256:' + 'a' * 64, 'tool_environment': 'mise',
                 'mounts': [{'local': str(tmp_path), 'remote': '/workspace'}]}
    passthrough(operation, ['--help'], root=tmp_path, execution=execution)
    argv = calls[0][0]
    tail = argv[argv.index(execution['image']) + 1:]
    if operation == 'act':
        assert tail == ['mise', 'exec', '--', 'uv', 'run', '--frozen', '--package', 'act', 'act', '--help']
    else:
        assert tail == ['mise', 'exec', '--', 'uv', 'run', '--frozen', '--all-packages', 'python',
                        '/workspace/run_tests.py', '--help']
    execution.pop('tool_environment')
    calls.clear()
    passthrough(operation, ['--help'], root=tmp_path, execution=execution)
    assert 'mise' not in calls[0][0]


@pytest.mark.parametrize('kind', ['container', 'ssh'])
def test_combined_cvw_plusargs_map_before_remote_shell_quoting(tmp_path, kind):
    execution = {'kind': kind, 'mounts': [{'local': str(tmp_path), 'remote': '/workspace with spaces'}]}
    execution.update({'image': 'sha256:' + 'b' * 64} if kind == 'container' else {'host': 'clear'})
    settings = {'command': 'dut --trace=__TRACEFILE__ "+UART_LOG=1 +UART_LOG_FILE=__SUMMARYFILE__"',
                'elf_dir': str(tmp_path), 'execution': execution}
    args, env, cwd, inputs, replacements = _dut_command(
        settings, tmp_path / 'demo.elf', tmp_path / 'run' / 'trace', tmp_path / 'run' / 'summary')
    placed = command_for(execution, args, cwd=cwd, env=env, path_replacements=replacements)
    assert not inputs  # Remote executable bytes are not claimed as locally verified.
    if kind == 'container':
        effective = placed.argv[placed.argv.index(execution['image']) + 1:]
    else:
        remote = shlex.split(placed.argv[-1])
        effective = remote[remote.index('env') + 1:]
    assert effective == ['dut', '--trace=/workspace with spaces/run/trace',
                         '+UART_LOG=1 +UART_LOG_FILE=/workspace with spaces/run/summary',
                         '/workspace with spaces/demo.elf']


def test_interrupt_cancels_queued_and_active_dut_processes(tmp_path, monkeypatch):
    script = tmp_path / 'dut.py'
    starts = tmp_path / 'started.txt'
    script.write_text('import sys, time\nfrom pathlib import Path\n'
                      f'with Path({str(starts)!r}).open("a") as stream: stream.write(sys.argv[1]+"\\n")\n'
                      'time.sleep(20)\n')
    plan, context = _batch(tmp_path, shlex.join([sys.executable, str(script)]), count=4, jobs=1)
    def interrupt_after_launch(futures):
        deadline = time.monotonic() + 5
        while not starts.exists():
            assert time.monotonic() < deadline, 'DUT fixture did not start'
            time.sleep(.01)
        raise KeyboardInterrupt
    monkeypatch.setattr('backends.upstream.as_completed', interrupt_after_launch)
    outcome = Backend().execute(plan, context)
    assert outcome.status == 'CANCELLED'
    assert len(outcome.cases) == 4
    assert all(row['status'] == 'CANCELLED' for row in outcome.cases)
    assert len(starts.read_text().splitlines()) == 1


@pytest.mark.parametrize('kind', ['container', 'ssh'])
@pytest.mark.parametrize('command', ['dut', 'dut {debug:--trace __TRACEFILE__ --summary __SUMMARYFILE__}'])
def test_unused_remote_output_paths_do_not_require_mounts(tmp_path, kind, command):
    workspace = tmp_path / 'workspace'
    workspace.mkdir()
    execution = {'kind': kind, 'mounts': [{'local': str(workspace), 'remote': '/workspace'}]}
    execution.update({'image': 'sha256:' + 'b' * 64} if kind == 'container' else {'host': 'clear'})
    settings = {'command': command, 'elf_dir': str(workspace), 'execution': execution, 'debug': False}
    args, env, cwd, _, replacements = _dut_command(
        settings, workspace / 'test.elf', tmp_path / 'local-results' / 'trace', tmp_path / 'local-results' / 'summary')
    assert replacements == {}
    placed = command_for(execution, args, cwd=cwd, env=env, path_replacements=replacements)
    assert placed.kind == kind


def test_explicit_python3_override_is_preserved_in_managed_container(tmp_path, monkeypatch):
    (tmp_path / 'framework').mkdir()
    calls = []
    monkeypatch.setattr('execution.process.run_command', lambda argv, **kw: calls.append(argv))
    execution = {'kind': 'container', 'image': 'sha256:' + 'a' * 64, 'tool_environment': 'mise',
                 'mounts': [{'local': str(tmp_path), 'remote': '/workspace'}]}
    passthrough('run-tests', ['--help'], root=tmp_path, python='python3', execution=execution)
    tail = calls[0][calls[0].index(execution['image']) + 1:]
    assert tail == ['mise', 'exec', '--', 'python3', '/workspace/run_tests.py', '--help']


def test_native_semantic_argument_is_not_rewritten_when_matching_file_exists(tmp_path):
    (tmp_path / 'fast').write_text('unrelated file with same name as an enum value')
    (tmp_path / 'dut.py').write_text('import sys\nassert sys.argv[1] == "--mode=fast"\n'
                                   'print(\'RVCP-SUMMARY: TEST PASSED - Test File "fixture"\')\n')
    plan, context = _batch(tmp_path, shlex.join([sys.executable, 'dut.py', '--mode=fast']))
    assert Backend().execute(plan, context).status == 'PASS'


@pytest.mark.parametrize('kind', ['container', 'ssh'])
def test_remote_placeholder_in_environment_value_is_mapped(tmp_path, kind):
    execution = {'kind': kind, 'mounts': [{'local': str(tmp_path), 'remote': '/workspace with spaces'}]}
    execution.update({'image': 'sha256:' + 'b' * 64} if kind == 'container' else {'host': 'clear'})
    settings = {'command': 'SUMMARY=__SUMMARYFILE__ dut', 'elf_dir': str(tmp_path), 'execution': execution}
    args, env, cwd, _, replacements = _dut_command(
        settings, tmp_path / 'test.elf', tmp_path.parent / 'unmapped-trace', tmp_path / 'summary')
    assert set(replacements) == {'__RISCV_MAPPED_SUMMARY__'}
    placed = command_for(execution, args, cwd=cwd, env=env, path_replacements=replacements)
    if kind == 'container':
        assert 'SUMMARY=/workspace with spaces/summary' in placed.argv
    else:
        assert 'SUMMARY=/workspace with spaces/summary' in shlex.split(placed.argv[-1])


def test_interrupt_during_submission_stops_already_launched_work(tmp_path, monkeypatch):
    import backends.upstream as upstream
    original_pool = upstream.ThreadPoolExecutor
    starts = tmp_path / 'started.txt'
    script = tmp_path / 'dut.py'
    script.write_text('import sys, time\nfrom pathlib import Path\n'
                      f'with Path({str(starts)!r}).open("a") as stream: stream.write(sys.argv[1]+"\\n")\n'
                      'time.sleep(20)\n')
    plan, context = _batch(tmp_path, shlex.join([sys.executable, str(script)]), count=4, jobs=1)
    class InterruptedSubmission(original_pool):
        submissions = 0
        def submit(self, *args, **kwargs):
            self.submissions += 1
            if self.submissions == 2:
                deadline = time.monotonic() + 5
                while not starts.exists():
                    assert time.monotonic() < deadline, 'DUT fixture did not start'
                    time.sleep(.01)
                raise KeyboardInterrupt
            return super().submit(*args, **kwargs)
    monkeypatch.setattr(upstream, 'ThreadPoolExecutor', InterruptedSubmission)
    outcome = Backend().execute(plan, context)
    assert outcome.status == 'CANCELLED'
    assert len(outcome.cases) == 4
    assert all(row['status'] == 'CANCELLED' for row in outcome.cases)
    assert len(starts.read_text().splitlines()) == 1
    assert context.cancel_path.exists()
