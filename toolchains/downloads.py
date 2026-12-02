"""Content-verified downloads and conservative executable archive extraction."""
from __future__ import annotations
import hashlib
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import tarfile
import urllib.request
import urllib.error
import zipfile


def sha256(path: Path) -> str:
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def acquire(spec: dict, cache: Path, *, offline: bool = False, mirror: str | None = None) -> Path:
    """Fetch one pinned artifact; a partial download is never returned as complete."""
    digest = str(spec["sha256"]).lower()
    if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        raise ValueError("An artifact requires a complete SHA-256 pin")
    name = spec["filename"]
    if Path(name).name != name or name in {"", ".", ".."}:
        raise ValueError("Artifact filename must be a single safe path component")
    target = Path(cache) / digest / name
    if target.is_file() and sha256(target) == digest:
        return target
    if offline:
        raise FileNotFoundError(f"Verified offline artifact is missing: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".partial")
    url = mirror.rstrip("/") + "/" + name if mirror else spec["url"]
    if not url.startswith(("https://", "file://")):
        raise ValueError("Downloads require HTTPS; file URLs are allowed for offline fixtures")
    offset = partial.stat().st_size if partial.exists() else 0
    request = urllib.request.Request(url, headers={"Range": f"bytes={offset}-"} if offset else {})
    try:
        response = urllib.request.urlopen(request, timeout=60)
    except urllib.error.HTTPError as error:
        if error.code != 416:
            raise
        partial.unlink(missing_ok=True)
        response = urllib.request.urlopen(url, timeout=60)
        offset = 0
    with response:
        append = offset > 0 and getattr(response, "status", None) == 206
        if append and not str(response.headers.get("Content-Range", "")).startswith(f"bytes {offset}-"):
            raise ValueError("Unexpected resumed download range")
        with partial.open("ab" if append else "wb") as output:
            shutil.copyfileobj(response, output, 1024 * 1024)
            output.flush()
            os.fsync(output.fileno())
    if sha256(partial) != digest:
        partial.unlink(missing_ok=True)
        raise ValueError(f"SHA-256 mismatch for {name}; no executable was installed")
    os.replace(partial, target)
    return target


def _safe_member(name: str) -> Path:
    normalized = name.replace("\\", "/")
    value = PurePosixPath(normalized)
    if value.is_absolute() or ".." in value.parts or ":" in normalized:
        raise ValueError(f"Unsafe archive member: {name}")
    return Path(*value.parts)


def extract_archive(archive: Path, destination: Path) -> None:
    """Extract regular files only; installer archives do not require symlinks."""
    destination = Path(destination)
    if destination.exists() and any(destination.iterdir()):
        raise ValueError("Extraction requires an empty destination")
    if zipfile.is_zipfile(archive):
        with zipfile.ZipFile(archive) as source:
            entries = [(item, _safe_member(item.filename)) for item in source.infolist()]
            if len({str(path).casefold() for _, path in entries}) != len(entries):
                raise ValueError("Duplicate archive members")
            for item, _ in entries:
                if stat.S_ISLNK(item.external_attr >> 16):
                    raise ValueError("Executable archives must not contain symbolic links")
            for item, relative in entries:
                path = destination / relative
                if item.is_dir():
                    path.mkdir(parents=True, exist_ok=True)
                else:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with source.open(item) as inp, path.open("wb") as out:
                        shutil.copyfileobj(inp, out)
                    if item.external_attr >> 16 & 0o111:
                        path.chmod(0o755)
    else:
        with tarfile.open(archive) as source:
            entries = [(item, _safe_member(item.name)) for item in source.getmembers()]
            if len({str(path).casefold() for _, path in entries}) != len(entries):
                raise ValueError("Duplicate archive members")
            if any(not item.isfile() and not item.isdir() for item, _ in entries):
                raise ValueError("Executable archives must contain only regular files/directories")
            for item, relative in entries:
                path = destination / relative
                if item.isdir():
                    path.mkdir(parents=True, exist_ok=True)
                else:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with source.extractfile(item) as inp, path.open("wb") as out:
                        shutil.copyfileobj(inp, out)
                    path.chmod(0o755 if item.mode & 0o111 else 0o644)
