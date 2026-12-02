"""Content-addressed immutable build artifacts; execution observations are excluded."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import tempfile

from execution.lock import ResourceLock


from common.hashing import sha256_file


class BuildCache:
    """Cache deterministic build products only after validating their provenance.

    The caller owns complete tool/dependency identity. Empty values are allowed
    only when they explicitly represent an inapplicable dimension. Unknown
    tool identities should not be represented as verified fingerprints.
    """
    REQUIRED_INPUTS = frozenset({"sources", "generator", "target", "toolchain", "flags", "measurement", "display"})

    def __init__(self, root):
        self.root = Path(root)

    def key(self, inputs: dict) -> str:
        missing = self.REQUIRED_INPUTS - inputs.keys()
        if missing:
            raise ValueError(f"Incomplete build fingerprint: {', '.join(sorted(missing))}")
        raw = json.dumps(inputs, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
        return hashlib.sha256(raw).hexdigest()

    def lookup(self, inputs: dict) -> Path | None:
        key = self.key(inputs)
        directory = self.root / key
        try:
            manifest = json.loads((directory / "build-manifest.json").read_text())
            if manifest.get("schema_version") != "1.0" or manifest.get("key") != key or manifest.get("inputs") != inputs:
                return None
            files = manifest["outputs"]
            if not isinstance(files, dict) or not files:
                return None
            for name, expected in files.items():
                path = self._output(directory, name)
                if path.is_symlink() or not path.is_file() or path.stat().st_size != expected["bytes"] or sha256_file(path) != expected["sha256"]:
                    return None
            return directory
        except (OSError, ValueError, KeyError, TypeError):
            return None

    @staticmethod
    def _output(root: Path, name: str) -> Path:
        path = PurePosixPath(name)
        if not name or "\\" in name or path.is_absolute() or ".." in path.parts or name == "build-manifest.json" or ":" in name:
            raise ValueError("Cache output names must be safe relative paths")
        result = root.joinpath(*path.parts)
        if not result.resolve().is_relative_to(root.resolve()):
            raise ValueError("Cache output escapes its entry directory")
        return result

    def publish(self, inputs: dict, outputs: dict[str, Path]) -> Path:
        if not outputs:
            raise ValueError("At least one build artifact is required")
        key = self.key(inputs)
        self.root.mkdir(parents=True, exist_ok=True)
        for name in outputs:
            self._output(self.root / key, name)
        with ResourceLock(self.root / "locks" / f"{key}.lock", {"kind": "build-cache"}):
            existing = self.lookup(inputs)
            if existing is not None:
                return existing
            destination = self.root / key
            if destination.exists():
                # Preserve corrupted evidence for diagnosis; never overwrite it.
                raise ValueError(f"Corrupt cache entry requires explicit removal or relocation: {destination}")
            temporary = Path(tempfile.mkdtemp(prefix=f".{key}-", dir=self.root))
            try:
                recorded = {}
                for name, source in outputs.items():
                    source = Path(source)
                    if not source.is_file() or source.is_symlink():
                        raise ValueError(f"Build artifact is not a regular file: {source}")
                    target = self._output(temporary, name)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, target)
                    recorded[name] = {"sha256": sha256_file(target), "bytes": target.stat().st_size}
                manifest = {"schema_version": "1.0", "key": key, "inputs": inputs, "outputs": recorded}
                (temporary / "build-manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
                temporary.rename(destination)
            finally:
                if temporary.exists():
                    shutil.rmtree(temporary)
            return destination
