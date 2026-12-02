"""Local console paths and serialization boundaries."""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import os
from pathlib import Path
import secrets
import sys


DATABASE_FEATURE_ENABLED = False


def user_state_dir() -> Path:
    """Keep private runtime data outside the source checkout by default."""
    configured = os.environ.get("RISCV_UI_HOME")
    if configured:
        return Path(configured).expanduser().resolve()
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    elif sys.platform == "darwin":
        # ESP-IDF's preserved native runner requires a whitespace-free path.
        # This is the first released console state location; keep it persistent
        # without introducing a mandatory space in every macOS native run.
        base = Path.home() / "Library"
    else:
        base = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state"))
    return base / "riscv-test-framework"


def project_fingerprint(project: Path) -> str:
    return hashlib.sha256(str(project.resolve()).encode()).hexdigest()[:20]


@dataclass(frozen=True)
class ConsoleSettings:
    project_dir: Path
    state_dir: Path
    token: str = field(default_factory=lambda: secrets.token_urlsafe(32))
    max_upload_bytes: int = 32 * 1024 * 1024
    max_report_bytes: int = 64 * 1024 * 1024
    database_enabled: bool = DATABASE_FEATURE_ENABLED

    @property
    def project_fingerprint(self) -> str:
        return project_fingerprint(self.project_dir)


def json_safe(value):
    """Preserve integers that a browser Number cannot represent exactly."""
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, int):
        return str(value) if abs(value) > 2**53 - 1 else value
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {str(k): json_safe(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [json_safe(v) for v in value]
    return value
