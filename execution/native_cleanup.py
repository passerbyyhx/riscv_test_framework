"""Prune disposable compiler output only in a freshly owned Native batch."""
from __future__ import annotations

import json
import os
from pathlib import Path
import stat

from execution.workspace import anchored_path


class UnsafeNativePath(ValueError):
    """Ownership or path containment can no longer be established."""


def _plain_path(path: Path, base: Path) -> None:
    """Reject links and Windows reparse points before resolving or traversing."""
    path.relative_to(base)
    for entry in reversed((path, *path.parents)):
        if not entry.is_relative_to(base):
            continue
        try:
            info = entry.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise UnsafeNativePath(f'Linked Native cleanup path: {entry}')


def _identity(path: Path) -> tuple[int, int]:
    info = path.lstat()
    return info.st_dev, info.st_ino


def _temporary(path: Path, build: Path) -> bool:
    relative = path.relative_to(build)
    # Compiler output logs, generated source, metadata and unknown files remain
    # evidence. In particular .ninja_log is a useful original build log.
    if any(part.casefold() in {'log', 'logs'} for part in relative.parts[:-1]):
        return False
    return (path.name in {'CMakeCache.txt', 'build.ninja', 'rules.ninja', '.ninja_deps',
                          'cmake_install.cmake', 'cmake.check_cache', 'cmake.verify_globs'}
            or path.suffix.casefold() in {'.o', '.obj', '.a', '.d', '.pch', '.gch', '.tmp', '.rsp'})


class NativeBuildCleanup:
    """An exclusive directory creation is the only way to claim cleanup rights."""

    def __init__(self, run_root: Path, destination: Path, *, trusted_root=None):
        input_root = Path(os.path.abspath(run_root))
        original_destination = Path(os.path.abspath(destination))
        if (original_destination == input_root
                or not original_destination.is_relative_to(input_root)):
            raise UnsafeNativePath('Native batch must be contained in its attempt directory')
        self.run_root, self._base = anchored_path(input_root, trusted_root)
        self._configured_base = Path(os.path.abspath(trusted_root)) if trusted_root is not None else self._base
        self.destination = self.run_root / original_destination.relative_to(input_root)
        _plain_path(self.destination, self._base)
        self.destination.parent.mkdir(parents=True, exist_ok=True)
        _plain_path(self.destination, self._base)
        self.destination.mkdir()  # Never adopt a pre-existing run or raced creation.
        self._owned_identity = _identity(self.destination)

    def _check_owner(self):
        _plain_path(self.destination, self._base)
        if _identity(self.destination) != self._owned_identity:
            raise UnsafeNativePath('Native batch directory was replaced after creation')

    def _inventory(self) -> tuple[list[Path], list[Path]]:
        files, directories, pending = [], [], [self.destination]
        while pending:
            directory = pending.pop()
            _plain_path(directory, self._base)
            for path in directory.iterdir():
                _plain_path(path, self._base)
                info = path.lstat()
                if stat.S_ISDIR(info.st_mode):
                    directories.append(path)
                    pending.append(path)
                elif stat.S_ISREG(info.st_mode):
                    files.append(path)
                else:
                    raise UnsafeNativePath(f'Non-regular Native cleanup entry: {path}')
        return files, directories

    def _references(self, files: list[Path], artifacts: list[dict]) -> set[Path]:
        protected = set()

        def normalize_reference(path):
            candidate = Path(os.path.abspath(path))
            if candidate.is_relative_to(self._configured_base):
                return self._base / candidate.relative_to(self._configured_base)
            return candidate

        for artifact in artifacts:
            value = artifact.get('path')
            if isinstance(value, str):
                protected.add(normalize_reference(self.run_root / value))

        def retain(value, base):
            if isinstance(value, dict):
                for key, child in value.items():
                    retain(key, base)  # Source-hash maps use relative path keys.
                    retain(child, base)
            elif isinstance(value, list):
                for child in value:
                    retain(child, base)
            elif isinstance(value, str) and '\0' not in value:
                candidate = normalize_reference(base / value)
                if candidate.is_relative_to(self.destination):
                    protected.add(candidate)

        for report in files:
            if report.name == 'report.json':
                try:
                    retain(json.loads(report.read_text(encoding='utf-8')), report.parent)
                except (OSError, ValueError) as exc:
                    raise UnsafeNativePath(f'Cannot retain references from {report}: {exc}') from exc
        return protected

    def finish(self, *, allowed: bool, reason: str, artifacts: list[dict] = ()) -> dict:
        """Keep cleanup failure diagnostic; never replace the execution outcome."""
        record = {'status': 'DEFERRED', 'reason': reason,
                  'scope': 'owned_native_build_intermediates',
                  'path': str(self.destination.relative_to(self.run_root) / 'cleanup.json'),
                  'removed_files': [], 'removed_bytes': 0}
        try:
            self._check_owner()
            if allowed:
                files, directories = self._inventory()
                protected = self._references(files, artifacts)
                builds = [p for p in directories if p.name == 'build'
                          and ((p.parent.name == 'idf_project' and p.parent.parent.parent == self.destination)
                               or (p.parent.parent.name == 'idf_project'
                                   and p.parent.parent.parent.parent == self.destination))]
                for build in builds:
                    for path in files:
                        if path.is_relative_to(build) and path not in protected and _temporary(path, build):
                            self._check_owner()
                            _plain_path(path, self._base)
                            size = path.stat().st_size
                            path.unlink()
                            record['removed_files'].append(str(path.relative_to(self.destination)))
                            record['removed_bytes'] += size
                    # Remove only empty subdirectories; evidence-bearing parents survive.
                    for directory in sorted(directories, key=lambda p: len(p.parts), reverse=True):
                        if directory != build and directory.is_relative_to(build):
                            self._check_owner()
                            _plain_path(directory, self._base)
                            if not any(directory.iterdir()):
                                directory.rmdir()
                record['status'] = 'CLEANED'
        except UnsafeNativePath as exc:
            record.update(status='DEFERRED', reason=str(exc))
        except Exception as exc:
            record.update(status='ERROR', reason=f'{type(exc).__name__}: {exc}')
        try:
            self._check_owner()
            path = self.destination / 'cleanup.json'
            _plain_path(path, self._base)
            with path.open('x', encoding='utf-8') as stream:
                json.dump(record, stream, indent=2)
                stream.write('\n')
        except Exception as exc:
            record.update(status='ERROR', record_error=f'{type(exc).__name__}: {exc}')
        return record
