"""Deterministic source identity, independent of Git or private runtime files."""
from __future__ import annotations

import hashlib
from pathlib import Path


_DIRECTORIES = ("common", "backends", "execution", "providers", "reporters",
                "test_objects", "toolchains", "web_console", "vendor/native")
_SUFFIXES = {".py", ".html", ".css", ".js", ".json", ".c", ".h", ".cpp", ".S", ".s"}
_ROOT_FILES = ("launch_ui.py", "riscv_test.py", "native_compat.py",
               "requirements-web.txt", "requirements.txt", "pyproject.toml")
_PRIVATE_PARTS = {"__pycache__", "private", "results", "logs", "state", "cache", "uploads"}


def source_revision(project: Path) -> str:
    """Hash published runtime source names and bytes, never timestamps or state."""
    root = Path(project).resolve()
    paths = {root / name for name in _ROOT_FILES if (root / name).is_file()}
    for name in _DIRECTORIES:
        directory = root / name
        if directory.is_dir() and not directory.is_symlink():
            for path in directory.rglob("*"):
                relative = path.relative_to(root)
                if any(part.startswith(".") or part in _PRIVATE_PARTS for part in relative.parts):
                    continue
                if path.suffix == ".json" and not (relative.as_posix().startswith("web_console/catalog/")
                                                  or relative.as_posix() == "toolchains/manifest.json"):
                    continue
                if (path.is_file() and path.suffix in _SUFFIXES
                        and not path.is_symlink()
                        and path.resolve().is_relative_to(root)):
                    paths.add(path)
    digest = hashlib.sha256()
    for path in sorted(paths, key=lambda item: item.relative_to(root).as_posix()):
        name = path.relative_to(root).as_posix().encode("utf-8")
        content = path.read_bytes()
        digest.update(len(name).to_bytes(4, "big"))
        digest.update(name)
        digest.update(len(content).to_bytes(8, "big"))
        digest.update(content)
    return digest.hexdigest()
