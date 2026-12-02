"""Owned scratch cleanup must preserve everything outside its verified boundary."""
import json
import os
from pathlib import Path

import pytest


def workspace_class():
    from execution.workspace import RunWorkspace
    return RunWorkspace


def test_cleanup_removes_only_owned_scratch_and_keeps_receipt(tmp_path):
    output = tmp_path / "run"
    output.mkdir()
    retained = [output / name for name in ("report.json", "run.log", "firmware.bin")]
    for path in retained:
        path.write_text("keep")
    unrelated = output / ".work-preexisting"
    unrelated.mkdir()
    (unrelated / "keep").write_text("keep")
    workspace = workspace_class().create(output)
    (workspace.path / "build" / "nested").mkdir(parents=True)
    (workspace.path / "build" / "nested" / "object.o").write_text("temporary")

    result = workspace.cleanup(processes_stopped=True)

    assert result["status"] == "CLEANED"
    assert not workspace.path.exists()
    assert output.is_dir()
    assert all(path.read_text() == "keep" for path in retained)
    assert (unrelated / "keep").read_text() == "keep"
    assert json.loads(workspace.receipt_path.read_text())["status"] == "CLEANED"
    json.dumps(result)


def test_other_active_runs_and_shared_resources_survive_cleanup(tmp_path):
    first = workspace_class().create(tmp_path / "first")
    second = workspace_class().create(tmp_path / "second")
    (second.path / "active.o").write_text("active")
    for name in ("sdk", "cache", "uploads"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "keep").write_text(name)

    assert first.cleanup(processes_stopped=True)["status"] == "CLEANED"
    assert (second.path / "active.o").read_text() == "active"
    assert all((tmp_path / name / "keep").read_text() == name for name in ("sdk", "cache", "uploads"))


@pytest.mark.parametrize("stopped", [False, None, 1, "true"])
def test_uncertain_process_state_retains_scratch_and_can_retry(tmp_path, stopped):
    workspace = workspace_class().create(tmp_path / "run")
    work_file = workspace.path / "active.o"
    work_file.write_text("active")

    deferred = workspace.cleanup(processes_stopped=stopped, reason="process state uncertain")

    assert deferred["status"] == "DEFERRED"
    assert deferred["reason"] == "process state uncertain"
    assert work_file.read_text() == "active"
    assert json.loads(workspace.receipt_path.read_text())["status"] == "DEFERRED"
    assert workspace.cleanup(processes_stopped=True)["status"] == "CLEANED"


def test_load_is_read_only_and_completed_cleanup_is_idempotent(tmp_path):
    cls = workspace_class()
    absent = tmp_path / "absent"
    assert cls.load(absent) is None
    assert not absent.exists()
    original = cls.create(tmp_path / "run")
    receipt_before = original.receipt_path.read_bytes()
    loaded = cls.load(tmp_path / "run")
    assert loaded.path == original.path
    assert loaded.receipt_path.read_bytes() == receipt_before
    assert loaded.cleanup(processes_stopped=True)["status"] == "CLEANED"
    assert original.cleanup(processes_stopped=True)["status"] == "CLEANED"
    assert cls.load(tmp_path / "run").cleanup(processes_stopped=True)["status"] == "CLEANED"


def test_create_refuses_to_replace_existing_ownership(tmp_path):
    workspace = workspace_class().create(tmp_path / "run")
    before = workspace.receipt_path.read_bytes()
    with pytest.raises((FileExistsError, ValueError)):
        workspace_class().create(tmp_path / "run")
    assert workspace.path.is_dir()
    assert workspace.receipt_path.read_bytes() == before


def test_invalid_existing_receipt_is_reported_without_mutation(tmp_path):
    output = tmp_path / "run"
    output.mkdir()
    receipt = output / "workspace.json"
    receipt.write_text("invalid json")
    with pytest.raises(ValueError):
        workspace_class().load(output)
    assert receipt.read_text() == "invalid json"


def test_marker_tampering_prevents_all_deletion(tmp_path):
    workspace = workspace_class().create(tmp_path / "run")
    marker = workspace.path / ".workspace-owner.json"
    marker.write_text('{"token": "unowned"}')
    (workspace.path / "keep").write_text("untouched")

    assert workspace.cleanup(processes_stopped=True)["status"] == "ERROR"
    assert (workspace.path / "keep").read_text() == "untouched"
    assert marker.read_text() == '{"token": "unowned"}'


@pytest.mark.parametrize("target", ["outside", "output"])
def test_receipt_path_tampering_never_deletes_target(tmp_path, target):
    workspace = workspace_class().create(tmp_path / "run")
    unrelated = tmp_path / "outside"
    unrelated.mkdir()
    (unrelated / "keep").write_text("untouched")
    record = json.loads(workspace.receipt_path.read_text())
    record["scratch_path"] = str(unrelated if target == "outside" else tmp_path / "run")
    workspace.receipt_path.write_text(json.dumps(record))
    before = workspace.receipt_path.read_bytes()

    assert workspace.cleanup(processes_stopped=True)["status"] == "ERROR"
    assert (unrelated / "keep").read_text() == "untouched"
    assert workspace.path.is_dir()
    assert workspace.receipt_path.read_bytes() == before
    with pytest.raises(ValueError):
        workspace_class().load(tmp_path / "run")


def test_partial_delete_failure_keeps_marker_and_supports_retry(tmp_path, monkeypatch):
    workspace = workspace_class().create(tmp_path / "run")
    (workspace.path / "first.o").write_text("one")
    blocked = workspace.path / "second.o"
    blocked.write_text("two")
    real_unlink = Path.unlink

    def fail_blocked(path, *args, **kwargs):
        if path == blocked:
            raise PermissionError("object still open")
        return real_unlink(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "unlink", fail_blocked)
        result = workspace.cleanup(processes_stopped=True)
    assert result["status"] == "ERROR"
    assert "object still open" in result["error"]
    assert blocked.read_text() == "two"
    assert (workspace.path / ".workspace-owner.json").is_file()
    assert workspace_class().load(tmp_path / "run").cleanup(processes_stopped=True)["status"] == "CLEANED"


def test_receipt_write_failure_does_not_mask_operation_exception(tmp_path, monkeypatch):
    from execution import workspace as module
    workspace = module.RunWorkspace.create(tmp_path / "run")

    def fail_replace(*args, **kwargs):
        raise PermissionError("receipt locked")

    monkeypatch.setattr(module.os, "replace", fail_replace)
    result = None
    with pytest.raises(RuntimeError, match="original operation failure"):
        try:
            raise RuntimeError("original operation failure")
        finally:
            result = workspace.cleanup(processes_stopped=False)
    assert result["status"] == "ERROR"
    assert "receipt locked" in result["error"]
    assert workspace.path.is_dir()


def directory_link(link, target):
    if os.name == "nt":
        import _winapi
        _winapi.CreateJunction(str(target), str(link))
    else:
        link.symlink_to(target, target_is_directory=True)


@pytest.mark.parametrize("trusted", [False, True], ids=["default", "trusted-root"])
def test_linked_scratch_entry_blocks_deletion_before_any_file_is_removed(tmp_path, trusted):
    root = tmp_path / "workspace-root"
    root.mkdir()
    workspace = workspace_class().create(root / "run", trusted_root=root if trusted else None)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "keep").write_text("unowned")
    (workspace.path / "first.o").write_text("owned")
    link = workspace.path / "linked"
    directory_link(link, outside)

    result = workspace.cleanup(processes_stopped=True)

    assert result["status"] == "ERROR"
    assert (workspace.path / "first.o").read_text() == "owned"
    assert (outside / "keep").read_text() == "unowned"
    assert link.exists()


def test_linked_output_ancestor_is_refused_without_creating_files(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    link = tmp_path / "linked"
    directory_link(link, outside)

    with pytest.raises(ValueError):
        workspace_class().create(link / "run")
    assert list(outside.iterdir()) == []


def test_replaced_output_ancestor_is_not_followed_or_written(tmp_path):
    output = tmp_path / "run"
    workspace = workspace_class().create(output)
    moved = tmp_path / "moved"
    output.rename(moved)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "workspace.json").write_text("unowned receipt")
    directory_link(output, outside)

    result = workspace.cleanup(processes_stopped=True)

    assert result["status"] == "ERROR"
    assert (outside / "workspace.json").read_text() == "unowned receipt"
    assert (moved / workspace.path.name).is_dir()


def test_replaced_scratch_directory_is_not_owned_by_copied_marker(tmp_path):
    workspace = workspace_class().create(tmp_path / "run")
    original = workspace.path.parent / "original"
    workspace.path.rename(original)
    workspace.path.mkdir()
    (workspace.path / ".workspace-owner.json").write_bytes((original / ".workspace-owner.json").read_bytes())
    (workspace.path / "keep").write_text("unowned replacement")

    assert workspace.cleanup(processes_stopped=True)["status"] == "ERROR"
    assert (workspace.path / "keep").read_text() == "unowned replacement"
    assert original.is_dir()


def test_final_directory_removal_failure_preserves_marker_for_retry(tmp_path, monkeypatch):
    workspace = workspace_class().create(tmp_path / "run")
    real_rmdir = Path.rmdir

    def fail_root(path):
        if path == workspace.path:
            raise PermissionError("directory locked")
        return real_rmdir(path)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "rmdir", fail_root)
        result = workspace.cleanup(processes_stopped=True)
    assert result["status"] == "ERROR"
    assert (workspace.path / ".workspace-owner.json").is_file()
    assert workspace_class().load(tmp_path / "run").cleanup(processes_stopped=True)["status"] == "CLEANED"


def test_missing_scratch_after_receipt_write_failure_can_be_reconciled(tmp_path, monkeypatch):
    from execution import workspace as module
    workspace = module.RunWorkspace.create(tmp_path / "run")

    def fail_replace(*args, **kwargs):
        raise PermissionError("receipt locked")

    with monkeypatch.context() as patch:
        patch.setattr(module.os, "replace", fail_replace)
        result = workspace.cleanup(processes_stopped=True)
    assert result["status"] == "ERROR"
    assert not workspace.path.exists()
    assert module.RunWorkspace.load(tmp_path / "run").cleanup(processes_stopped=True)["status"] == "CLEANED"


def test_scratch_link_loop_returns_error_without_masking_operation_failure(tmp_path):
    workspace = workspace_class().create(tmp_path / "run")
    original = workspace.path.parent / "original"
    workspace.path.rename(original)
    # A junction target must already exist on Windows. Linking to the parent
    # creates a traversal cycle without requiring a nonexistent self-target.
    directory_link(workspace.path, workspace.path.parent)

    with pytest.raises(RuntimeError, match="original operation failure"):
        try:
            raise RuntimeError("original operation failure")
        finally:
            result = workspace.cleanup(processes_stopped=True)
    assert result["status"] == "ERROR"
    assert original.is_dir()


def test_creation_failure_reclaims_only_new_empty_scratch(tmp_path, monkeypatch):
    from execution import workspace as module
    output = tmp_path / 'attempt'
    output.mkdir()
    (output / 'keep.log').write_text('existing evidence')
    def fail_marker(self):
        raise OSError('fixture marker write failure')
    monkeypatch.setattr(module.RunWorkspace, '_write_marker', fail_marker)
    with pytest.raises(OSError, match='marker write failure'):
        module.RunWorkspace.create(output)
    assert not list(output.glob('.work-*'))
    assert not (output / 'workspace.json').exists()
    assert (output / 'keep.log').read_text() == 'existing evidence'


@pytest.mark.parametrize("outside_root", [False, True], ids=["in-root", "outside-root"])
def test_trusted_base_alias_does_not_hide_internal_path_links(tmp_path, outside_root):
    cls = workspace_class()
    physical_root = tmp_path / "physical-root"
    physical_root.mkdir()
    alias = tmp_path / "trusted-configured-root"
    directory_link(alias, physical_root)
    output = alias / "output"
    workspace = cls.create(output, trusted_root=alias)
    assert workspace.path.parent == physical_root / "output"
    (workspace.path / "temporary.o").write_text("temporary")
    assert cls.load(output, trusted_root=alias).cleanup(processes_stopped=True)["status"] == "CLEANED"

    target = (tmp_path if outside_root else physical_root) / "link-target"
    target.mkdir()
    sentinel = target / "keep.txt"
    sentinel.write_bytes(b"preserve")
    inner_alias = physical_root / "inner-alias"
    directory_link(inner_alias, target)
    for unsafe_output in (alias / inner_alias.name, alias / inner_alias.name / "child"):
        with pytest.raises(ValueError, match="link or reparse point"):
            cls.create(unsafe_output, trusted_root=alias)
        with pytest.raises(ValueError, match="link or reparse point"):
            cls.load(unsafe_output, trusted_root=alias)
    assert list(target.iterdir()) == [sentinel]
    assert sentinel.read_bytes() == b"preserve"
