"""Owned Native build pruning without an SDK, subprocess, serial port, or flash."""
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

import backends.native as native
from common.models import RunContext, RunPlan, TargetProfile, TestItem
from execution.process import ProcessCleanupError, ProcessResult


def _write(path, data='retained evidence'):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data, encoding='utf-8')
    return path


def _fixture(destination, *, journal=True, complete=True, variant=False, verdict='PASS'):
    run = destination / 'generated-run'
    project = run / 'idf_project'
    if variant:
        project /= 'serial'
    build = project / 'build'
    for name in ('CMakeFiles/compiler.o', 'esp-idf/main/libmain.a', 'CMakeCache.txt',
                 'build.ninja', '.ninja_deps', '.ninja_log', 'scratch.tmp'):
        _write(build / name, 'temporary compiler data')
    for name in ('firmware.elf', 'firmware.bin', 'firmware.map', 'flash_args',
                 'flash_project_args', 'flasher_args.json', 'bootloader/bootloader.bin',
                 'partition_table/partition-table.bin', 'config/sdkconfig.h',
                 'generated/source.c', 'log/idf_py_stdout_output_1', 'CMakeFiles/CMakeOutput.log',
                 'retained-diagnostic.o', 'unknown-evidence.data'):
        _write(build / name)
    _write(project / 'main/main.c')
    _write(project / 'sdkconfig')
    _write(project / 'source_manifest.json', '{}')
    _write(run / 'serial/raw.log')
    _write(run / 'report.html')
    if journal:
        _write(project / 'logs/build.log.command.json', json.dumps(
            {'returncode': 0} if complete else {'argv': ['compiler']}))
    summary = {
        'runner_version': '3.1.0', 'status': 'PASS' if verdict == 'PASS' else 'FAIL_OR_ERROR',
        'manifest': {'groups': [{'operation': 'ADD', 'count': 1, 'sha256': 'source-hash'}],
                     'total_vectors_per_board': 1},
        'timing': {'repeats': 0},
        'boards': [{'board': 'serial', 'groups': [{'operation': 'ADD', 'status': verdict,
                    'total': 1, 'received': 1, 'nonce': 'fixture'}]}],
        'diagnostic_path': str((build / 'retained-diagnostic.o').relative_to(run)),
        'binaries': [{'path': str((build / 'firmware.bin').relative_to(run)),
                      'sha256': hashlib.sha256(b'retained evidence').hexdigest()}],
    }
    _write(run / 'report.json', json.dumps(summary))
    _write(run / 'serial/vectors.jsonl', json.dumps({
        'operation': 'ADD', 'case_id': 'case', 'index': 0, 'board': 'serial',
        'expected': '0x00000003', 'actual': '0x00000003' if verdict == 'PASS' else '0x00000004',
        'status': verdict, 'nonce': 'fixture'}) + '\n')
    return run, build


@pytest.fixture
def native_run(tmp_path, monkeypatch):
    item = TestItem('native:ADD:case', 'native', 'ADD case', 'source.S', source_sha256='source-hash',
                    metadata={'operation': 'ADD', 'index': 0, 'expected': 3, 'a': 1, 'b': 2,
                              'rd': 'x1', 'rs1': 'x2', 'rs2': 'x3', 'immediate': None})
    plan = RunPlan('plan', 'native', TargetProfile('serial', 'native', {}), (item,),
                   {'timing_repeats': 0}, {}, ())
    context = RunContext('run', 'attempt', tmp_path, lambda *a, **kw: {}, tmp_path / 'cancel')
    backend = native.NativeBackend()
    monkeypatch.setattr(native, 'verify_vendor', lambda: None)
    monkeypatch.setattr(native, 'resolve_runtime', lambda _: ('inert-python', {}))
    monkeypatch.setattr(backend, 'commands', lambda p, out: [
        (['inert-python', '--output', str(out / 'batch-1')], {'serial': 'serial'})])
    destination = tmp_path / 'native/batch-1'
    return backend, plan, context, destination


def _record(destination):
    return json.loads((destination / 'cleanup.json').read_text(encoding='utf-8'))


@pytest.mark.parametrize('verdict,code,timed_out,expected,variant', [
    ('PASS', 0, False, 'PASS', False), ('FAIL', 1, False, 'FAIL', True),
    ('PASS', -2, True, 'TIMEOUT', False)])
def test_completed_native_run_prunes_build_and_preserves_hashed_artifacts(
        native_run, monkeypatch, verdict, code, timed_out, expected, variant):
    backend, plan, context, destination = native_run
    neighbor = _write(context.run_dir / 'native/other-attempt/idf_project/build/neighbor.o')
    sdk = _write(context.run_dir / 'sdk-cache/CMakeFiles/cached.o')
    before = {}

    def command(argv, **kwargs):
        run, build = _fixture(destination, variant=variant, verdict=verdict)
        before.update({str(p): p.read_bytes() for p in run.rglob('*') if p.is_file()})
        return ProcessResult(code, 1, timed_out=timed_out)

    monkeypatch.setattr('execution.process.run_command', command)
    result = backend.execute(plan, context)
    assert result.status == expected
    build = destination / 'generated-run/idf_project'
    if variant:
        build /= 'serial'
    build /= 'build'
    assert not (build / 'esp-idf/main/libmain.a').exists()
    assert not (build / 'CMakeFiles/compiler.o').exists()
    assert not (build / 'CMakeCache.txt').exists()
    assert not (build / 'build.ninja').exists()
    assert not (build / '.ninja_deps').exists()
    assert not (build / 'scratch.tmp').exists()
    assert (build / '.ninja_log').is_file()
    for artifact in result.artifacts:
        path = context.run_dir / artifact['path']
        assert path.is_file(), artifact
        assert hashlib.sha256(path.read_bytes()).hexdigest() == artifact['sha256']
    for name in ('firmware.elf', 'firmware.bin', 'firmware.map', 'flash_args', 'flash_project_args',
                 'flasher_args.json', 'bootloader/bootloader.bin', 'partition_table/partition-table.bin',
                 'config/sdkconfig.h', 'generated/source.c', 'log/idf_py_stdout_output_1',
                 'CMakeFiles/CMakeOutput.log', 'retained-diagnostic.o', 'unknown-evidence.data'):
        assert (build / name).read_bytes() == before[str(build / name)]
    assert neighbor.is_file() and sdk.is_file()
    assert _record(destination)['status'] == 'CLEANED'
    assert result.details['native_runs'][0]['cleanup']['status'] == 'CLEANED'


def test_report_import_failure_still_cleans_confirmed_build(native_run, monkeypatch):
    backend, plan, context, destination = native_run
    def command(*args, **kwargs):
        _fixture(destination)
        return ProcessResult(0, 1)
    monkeypatch.setattr('execution.process.run_command', command)
    monkeypatch.setattr(native, 'import_native_result', lambda *a: (_ for _ in ()).throw(ValueError('bad report')))
    with pytest.raises(ValueError, match='bad report'):
        backend.execute(plan, context)
    assert not (destination / 'generated-run/idf_project/build/esp-idf/main/libmain.a').exists()
    assert _record(destination)['status'] == 'CLEANED'


@pytest.mark.parametrize('kind', ['unfinished', 'no-journal-error', 'no-journal-timeout', 'unknown-return',
                                  'cleanup-exception', 'unknown-exception'])
def test_unconfirmed_exit_retains_build(native_run, monkeypatch, kind):
    backend, plan, context, destination = native_run
    def command(*args, **kwargs):
        _fixture(destination, journal=kind not in {'no-journal-error', 'no-journal-timeout'},
                 complete=kind != 'unfinished')
        if kind == 'cleanup-exception':
            raise ProcessCleanupError('cannot confirm child exit')
        if kind == 'unknown-exception':
            raise RuntimeError('unexpected command error')
        code = None if kind == 'unknown-return' else (1 if kind == 'no-journal-error' else 0)
        return ProcessResult(code, 1, timed_out=kind == 'no-journal-timeout')
    monkeypatch.setattr('execution.process.run_command', command)
    try:
        backend.execute(plan, context)
    except (ProcessCleanupError, RuntimeError):
        pass
    assert (destination / 'generated-run/idf_project/build/esp-idf/main/libmain.a').is_file()
    assert _record(destination)['status'] == 'DEFERRED'


def test_finished_event_allows_cleanup_after_command_callback_exception(native_run, monkeypatch):
    backend, plan, context, destination = native_run
    def command(*args, **kwargs):
        _fixture(destination)
        kwargs['emit']('process_finished', returncode=0, timed_out=False, cancelled=False)
        raise RuntimeError('callback failure after exit')
    monkeypatch.setattr('execution.process.run_command', command)
    with pytest.raises(RuntimeError, match='callback failure'):
        backend.execute(plan, context)
    assert not (destination / 'generated-run/idf_project/build/esp-idf/main/libmain.a').exists()
    assert _record(destination)['status'] == 'CLEANED'


def test_setup_failure_after_owned_creation_gets_cleanup_record(native_run):
    backend, plan, context, destination = native_run
    def emit(kind, **kwargs):
        if kind == 'native_started':
            _fixture(destination, journal=False)
            raise ValueError('setup event failure')
    context.emit = emit
    with pytest.raises(ValueError, match='setup event failure'):
        backend.execute(plan, context)
    assert not (destination / 'generated-run/idf_project/build/esp-idf/main/libmain.a').exists()
    assert _record(destination)['status'] == 'CLEANED'


def test_existing_destination_is_never_adopted(native_run):
    backend, plan, context, destination = native_run
    _fixture(destination)
    with pytest.raises((ValueError, FileExistsError)):
        backend.execute(plan, context)
    assert (destination / 'generated-run/idf_project/build/esp-idf/main/libmain.a').is_file()
    assert not (destination / 'cleanup.json').exists()


def test_cleanup_error_does_not_change_native_verdict(native_run, monkeypatch):
    backend, plan, context, destination = native_run
    def command(*args, **kwargs):
        _fixture(destination)
        return ProcessResult(0, 1)
    original_unlink = Path.unlink
    def unlink(path, *args, **kwargs):
        if path.name == 'libmain.a':
            raise PermissionError('locked intermediate')
        return original_unlink(path, *args, **kwargs)
    monkeypatch.setattr('execution.process.run_command', command)
    monkeypatch.setattr(Path, 'unlink', unlink)
    result = backend.execute(plan, context)
    assert result.status == 'PASS'
    assert _record(destination)['status'] == 'ERROR'
    assert (destination / 'generated-run/idf_project/build/esp-idf/main/libmain.a').exists()


def test_linked_build_tree_is_retained_without_touching_target(native_run, monkeypatch, tmp_path):
    backend, plan, context, destination = native_run
    target = tmp_path / 'external-build'
    _write(target / 'external.o')
    try:
        (tmp_path / 'probe').symlink_to(target, target_is_directory=True)
    except OSError:
        pytest.skip('Creating symlinks is unavailable on this host')
    def command(*args, **kwargs):
        run, build = _fixture(destination)
        (build / 'linked').symlink_to(target, target_is_directory=True)
        return ProcessResult(0, 1)
    monkeypatch.setattr('execution.process.run_command', command)
    result = backend.execute(plan, context)
    assert (target / 'external.o').is_file()
    assert (destination / 'generated-run/idf_project/build/esp-idf/main/libmain.a').is_file()
    assert _record(destination)['status'] == 'DEFERRED'


def test_windows_reparse_build_directory_defers_before_any_deletion(native_run, monkeypatch):
    backend, plan, context, destination = native_run
    marked = destination / 'generated-run/idf_project/build/esp-idf'
    original_lstat = Path.lstat
    def lstat(path, *args, **kwargs):
        info = original_lstat(path, *args, **kwargs)
        if path == marked:
            return SimpleNamespace(st_mode=info.st_mode, st_file_attributes=0x400)
        return info
    def command(*args, **kwargs):
        _fixture(destination)
        monkeypatch.setattr(Path, 'lstat', lstat)
        return ProcessResult(0, 1)
    monkeypatch.setattr('execution.process.run_command', command)
    backend.execute(plan, context)
    assert (marked / 'main/libmain.a').is_file()
    assert (marked.parent / 'CMakeCache.txt').is_file()
    assert _record(destination)['status'] == 'DEFERRED'


def test_returned_artifact_reference_protects_an_intermediate(native_run, monkeypatch):
    backend, plan, context, destination = native_run
    real_import = native.import_native_result
    def command(*args, **kwargs):
        _, build = _fixture(destination)
        _write(build / 'requested-debug.o', 'diagnostic artifact')
        return ProcessResult(0, 1)
    def collect(directory, *args):
        result = real_import(directory, *args)
        result.artifacts.append(native._artifact(directory / 'idf_project/build/requested-debug.o', directory))
        return result
    monkeypatch.setattr('execution.process.run_command', command)
    monkeypatch.setattr(native, 'import_native_result', collect)
    result = backend.execute(plan, context)
    artifact = next(a for a in result.artifacts if a['path'].endswith('requested-debug.o'))
    assert hashlib.sha256((context.run_dir / artifact['path']).read_bytes()).hexdigest() == artifact['sha256']
    assert not (destination / 'generated-run/idf_project/build/esp-idf/main/libmain.a').exists()


def test_malformed_report_retains_build_when_references_cannot_be_read(native_run, monkeypatch):
    backend, plan, context, destination = native_run
    def command(*args, **kwargs):
        run, _ = _fixture(destination)
        (run / 'report.json').write_text('{incomplete', encoding='utf-8')
        return ProcessResult(0, 1)
    monkeypatch.setattr('execution.process.run_command', command)
    with pytest.raises(ValueError):
        backend.execute(plan, context)
    assert (destination / 'generated-run/idf_project/build/esp-idf/main/libmain.a').is_file()
    assert _record(destination)['status'] == 'DEFERRED'


def test_missing_report_does_not_prevent_confirmed_cleanup(native_run, monkeypatch):
    backend, plan, context, destination = native_run
    def command(*args, **kwargs):
        run, _ = _fixture(destination)
        (run / 'report.json').unlink()
        return ProcessResult(1, 1)
    monkeypatch.setattr('execution.process.run_command', command)
    result = backend.execute(plan, context)
    assert result.status == 'ERROR'
    assert not (destination / 'generated-run/idf_project/build/esp-idf/main/libmain.a').exists()
    assert _record(destination)['status'] == 'CLEANED'


def test_cleanup_failure_does_not_mask_report_import_exception(native_run, monkeypatch):
    backend, plan, context, destination = native_run
    def command(*args, **kwargs):
        _fixture(destination)
        return ProcessResult(0, 1)
    monkeypatch.setattr('execution.process.run_command', command)
    monkeypatch.setattr(native, 'import_native_result', lambda *a: (_ for _ in ()).throw(ValueError('report failure')))
    def unlink(*args, **kwargs):
        raise PermissionError('cleanup denied')
    monkeypatch.setattr(Path, 'unlink', unlink)
    with pytest.raises(ValueError, match='report failure'):
        backend.execute(plan, context)
    assert _record(destination)['status'] == 'ERROR'


def test_owned_batch_cannot_escape_attempt_root(tmp_path):
    from execution.native_cleanup import NativeBuildCleanup
    attempt = tmp_path / 'attempt'
    attempt.mkdir()
    escaped = tmp_path / 'outside'
    with pytest.raises(ValueError, match='contained'):
        NativeBuildCleanup(attempt, escaped)
    assert not escaped.exists()


@pytest.mark.parametrize("outside_root", [False, True], ids=["in-root", "outside-root"])
def test_trusted_base_alias_preserves_native_cleanup_boundary(tmp_path, outside_root):
    import os

    from execution.native_cleanup import NativeBuildCleanup

    def link_directory(link, target):
        if os.name == "nt":
            import _winapi
            _winapi.CreateJunction(str(target), str(link))
        else:
            link.symlink_to(target, target_is_directory=True)

    physical_root = tmp_path / "physical-root"
    physical_root.mkdir()
    alias = tmp_path / "trusted-configured-root"
    link_directory(alias, physical_root)

    attempt = alias / "attempt"
    destination = attempt / "native/batch"
    # A report may spell an absolute artifact path using the configured alias
    # even when the caller already canonicalized its attempt directory.
    cleanup = NativeBuildCleanup(physical_root / "attempt",
                                 physical_root / "attempt/native/batch", trusted_root=alias)
    _, build = _fixture(destination)
    retained = _write(build / "requested-retained.o")
    result = cleanup.finish(allowed=True, reason="", artifacts=[{"path": str(retained)}])
    assert result["status"] == "CLEANED"
    assert retained.is_file()
    assert not (build / "CMakeFiles/compiler.o").exists()

    target = (tmp_path if outside_root else physical_root) / "link-target"
    target.mkdir()
    sentinel = target / "keep.txt"
    sentinel.write_bytes(b"preserve")
    linked = attempt / "linked"
    link_directory(linked, target)
    for unsafe_batch in (linked, linked / "batch"):
        with pytest.raises(ValueError, match="Linked Native cleanup path"):
            NativeBuildCleanup(attempt, unsafe_batch, trusted_root=alias)
    assert list(target.iterdir()) == [sentinel]
    assert sentinel.read_bytes() == b"preserve"
