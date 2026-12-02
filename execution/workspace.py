"""Per-run scratch ownership with conservative, repeatable cleanup.

Only the unique directory created here is disposable. The sibling receipt stays
with reports and logs, and an uncertain process owner must defer deletion.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import stat
import uuid


RECEIPT_NAME = "workspace.json"
MARKER_NAME = ".workspace-owner.json"
_IDENTITY_FIELDS = ("schema_version", "token", "output_dir", "scratch_path",
                    "output_identity", "scratch_identity")


def _absolute(path) -> Path:
    # abspath normalizes lexical components without following links.
    return Path(os.path.abspath(path))


def anchored_path(path, trusted_root=None) -> tuple[Path, Path]:
    """Resolve only a caller-selected base, leaving descendants for lstat checks."""
    path = _absolute(path)
    if trusted_root is None:
        return path, Path(path.anchor)
    root = _absolute(trusted_root)
    base = root.resolve(strict=True)
    if path.is_relative_to(root):
        return base / path.relative_to(root), base
    if path.is_relative_to(base):
        return path, base
    raise ValueError("Workspace path must be contained in its trusted root")


def is_link(path) -> bool:
    """Recognize symbolic links and all Windows reparse points without following them."""
    metadata = Path(path).lstat()
    return stat.S_ISLNK(metadata.st_mode) or bool(getattr(metadata, "st_file_attributes", 0) & 0x400)


def _metadata(path: Path):
    metadata = path.lstat()
    if stat.S_ISLNK(metadata.st_mode) or getattr(metadata, "st_file_attributes", 0) & 0x400:
        raise ValueError(f"Workspace path contains a link or reparse point: {path}")
    if not (stat.S_ISREG(metadata.st_mode) or stat.S_ISDIR(metadata.st_mode)):
        raise ValueError(f"Workspace path is not a regular file or directory: {path}")
    return metadata


def _ancestors(path: Path, base: Path, *, allow_missing=False) -> None:
    path.relative_to(base)
    for ancestor in (*reversed(path.parents), path):
        if not ancestor.is_relative_to(base):
            continue
        try:
            metadata = _metadata(ancestor)
        except FileNotFoundError:
            if allow_missing:
                continue
            raise
        if not stat.S_ISDIR(metadata.st_mode):
            raise ValueError(f"Workspace ancestor is not a directory: {ancestor}")


def _file_identity(metadata) -> list[int]:
    return [metadata.st_dev, metadata.st_ino]


def _read_json(path: Path) -> dict:
    if not stat.S_ISREG(_metadata(path).st_mode):
        raise ValueError(f"Workspace ownership record is not a regular file: {path}")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(record, dict):
        raise ValueError(f"Workspace ownership record is not an object: {path}")
    return record


class RunWorkspace:
    """A single scratch directory bound to an immutable ownership record.

    ``create`` requires an unused receipt path. ``load`` never creates anything:
    it returns None when there is no receipt and raises ValueError when an
    existing receipt cannot be trusted. ``cleanup`` returns an error record
    instead of raising for ordinary filesystem failures, including receipt I/O.
    """

    def __init__(self, output_dir: Path, identity: dict, base: Path):
        self._output = output_dir
        self._base = base
        self._identity = identity
        self._path = output_dir / (".work-" + identity["token"])

    @property
    def path(self) -> Path:
        return self._path

    @property
    def receipt_path(self) -> Path:
        return self._output / RECEIPT_NAME

    @classmethod
    def create(cls, output_dir, *, trusted_root=None) -> RunWorkspace:
        output, base = anchored_path(output_dir, trusted_root)
        _ancestors(output, base, allow_missing=True)
        output.mkdir(parents=True, exist_ok=True)
        _ancestors(output, base)
        token = uuid.uuid4().hex
        scratch = output / (".work-" + token)
        # Reserve ownership before creating scratch. A competing create never
        # replaces the first run's receipt or leaves another untracked tree.
        workspace = receipt_identity = None
        try:
            with (output / RECEIPT_NAME).open("x", encoding="utf-8") as receipt:
                receipt_identity = _file_identity(_metadata(output / RECEIPT_NAME))
                scratch.mkdir()
                identity = {
                    "schema_version": "1.0", "token": token,
                    "output_dir": str(output), "scratch_path": str(scratch),
                    "output_identity": _file_identity(_metadata(output)),
                    "scratch_identity": _file_identity(_metadata(scratch)),
                }
                workspace = cls(output, identity, base)
                workspace._write_marker()
                json.dump({**identity, "status": "ACTIVE", "reason": ""}, receipt,
                          indent=2, sort_keys=True)
                receipt.write("\n")
        except BaseException:
            # No child has been given this directory yet. Roll back only the
            # exclusive empty allocation and its own marker/receipt, never a
            # replaced directory or data concurrently added by another owner.
            try:
                _ancestors(output, base)
                if workspace is not None:
                    workspace._verify_scratch(marker=False)
                    entries = list(scratch.iterdir())
                    if any(path.name != MARKER_NAME for path in entries):
                        raise ValueError('Unexpected files in failed workspace allocation')
                    for path in entries:
                        if not stat.S_ISREG(_metadata(path).st_mode):
                            raise ValueError('Unexpected workspace marker type')
                        path.unlink()
                    scratch.rmdir()
                if receipt_identity is not None and _file_identity(_metadata(output / RECEIPT_NAME)) == receipt_identity:
                    (output / RECEIPT_NAME).unlink()
            except (OSError, ValueError):
                pass  # Keep uncertain ownership evidence without masking the cause.
            raise
        return workspace

    @classmethod
    def load(cls, output_dir, *, trusted_root=None) -> RunWorkspace | None:
        try:
            output, base = anchored_path(output_dir, trusted_root)
            _ancestors(output, base, allow_missing=True)
            try:
                record = _read_json(output / RECEIPT_NAME)
            except FileNotFoundError:
                return None
            token = record.get("token")
            if not isinstance(token, str) or re.fullmatch(r"[0-9a-f]{32}", token) is None:
                raise ValueError("Invalid workspace ownership token")
            if record.get("schema_version") != "1.0":
                raise ValueError("Unsupported workspace ownership record")
            if record.get("output_dir") != str(output) or record.get("scratch_path") != str(output / (".work-" + token)):
                raise ValueError("Workspace ownership paths do not match their output directory")
            for field in ("output_identity", "scratch_identity"):
                value = record.get(field)
                if not isinstance(value, list) or len(value) != 2 or any(type(item) is not int or item < 0 for item in value):
                    raise ValueError("Invalid workspace directory identity")
            workspace = cls(output, {field: record[field] for field in _IDENTITY_FIELDS}, base)
            workspace._verify_root()
            return workspace
        except (OSError, ValueError, TypeError, KeyError) as error:
            raise ValueError(f"Cannot load workspace ownership: {error}") from error

    def _verify_root(self) -> None:
        _ancestors(self._output, self._base)
        if _file_identity(_metadata(self._output)) != self._identity["output_identity"]:
            raise ValueError("Workspace output directory was replaced")
        if self.path.parent != self._output or self.path.name != ".work-" + self._identity["token"]:
            raise ValueError("Workspace scratch path is not its owned direct child")
        # Reject a link before resolve: older Python versions raise RuntimeError
        # for a self-referential link, which must not mask the operation failure.
        try:
            _metadata(self.path)
        except FileNotFoundError:
            pass
        resolved_output = self._output.resolve(strict=True)
        resolved_scratch = self.path.resolve()
        if resolved_scratch == resolved_output or resolved_scratch.parent != resolved_output:
            raise ValueError("Workspace scratch path escapes its output directory")

    def _verify_receipt(self) -> None:
        self._verify_root()
        record = _read_json(self.receipt_path)
        if any(record.get(field) != self._identity[field] for field in _IDENTITY_FIELDS):
            raise ValueError("Workspace ownership receipt was changed")

    def verify(self) -> None:
        """Validate ownership before a caller reads or preserves scratch evidence."""
        self._verify_receipt()
        self._verify_scratch()

    def _verify_scratch(self, *, marker=True) -> None:
        self._verify_root()
        metadata = _metadata(self.path)
        if not stat.S_ISDIR(metadata.st_mode) or _file_identity(metadata) != self._identity["scratch_identity"]:
            raise ValueError("Workspace scratch directory was replaced")
        if marker and _read_json(self.path / MARKER_NAME) != self._identity:
            raise ValueError("Workspace ownership marker was changed")

    def _write_marker(self) -> None:
        self._verify_scratch(marker=False)
        with (self.path / MARKER_NAME).open("x", encoding="utf-8") as marker:
            json.dump(self._identity, marker, indent=2, sort_keys=True)
            marker.write("\n")

    def _tree_entries(self) -> tuple[list[Path], list[Path]]:
        """Preflight the whole tree before removing even one ordinary file."""
        files, directories = [], []
        pending = [self.path]
        while pending:
            parent = pending.pop()
            _ancestors(parent, self._base)
            with os.scandir(parent) as entries:
                for entry in entries:
                    child = Path(entry.path)
                    metadata = _metadata(child)
                    if stat.S_ISDIR(metadata.st_mode):
                        directories.append(child)
                        pending.append(child)
                    elif child != self.path / MARKER_NAME:
                        files.append(child)
        return files, directories

    def _remove_scratch(self) -> None:
        self._verify_scratch()
        files, directories = self._tree_entries()
        for path in files:
            self._verify_scratch()
            _ancestors(path.parent, self._base)
            if not stat.S_ISREG(_metadata(path).st_mode):
                raise ValueError(f"Workspace file was replaced: {path}")
            path.unlink()
        for path in sorted(directories, key=lambda item: len(item.parts), reverse=True):
            self._verify_scratch()
            _ancestors(path, self._base)
            path.rmdir()
        self._verify_scratch()
        (self.path / MARKER_NAME).unlink()
        try:
            self.path.rmdir()
        except OSError:
            # The last directory may remain locked. Restore the marker only if
            # the original owned directory still exists, so a later retry works.
            try:
                self._write_marker()
            except (OSError, ValueError):
                pass
            raise

    def _save_record(self, result: dict) -> None:
        self._verify_receipt()
        temporary = self._output / (".workspace-receipt-" + uuid.uuid4().hex + ".tmp")
        try:
            with temporary.open("x", encoding="utf-8") as stream:
                json.dump(result, stream, indent=2, sort_keys=True)
                stream.write("\n")
            self._verify_receipt()
            os.replace(temporary, self.receipt_path)
        finally:
            # Never follow a replaced ancestor even for this small temporary.
            try:
                self._verify_root()
                if stat.S_ISREG(_metadata(temporary).st_mode):
                    temporary.unlink()
            except (OSError, ValueError):
                pass

    def cleanup(self, processes_stopped: bool, reason: str = "") -> dict:
        """Delete verified owned scratch only after all dependents have stopped."""
        result = {**self._identity, "status": "DEFERRED", "reason": str(reason),
                  "processes_stopped": processes_stopped is True}
        try:
            self._verify_receipt()
            if processes_stopped is True:
                try:
                    _metadata(self.path)
                except FileNotFoundError:
                    pass
                else:
                    self._remove_scratch()
                result["status"] = "CLEANED"
        except (OSError, ValueError, TypeError) as error:
            result.update(status="ERROR", error=str(error))
        try:
            self._save_record(result)
        except (OSError, ValueError, TypeError) as error:
            previous = result.get("error")
            result.update(status="ERROR", error=(previous + "; " if previous else "") + f"Receipt update failed: {error}")
        return result
