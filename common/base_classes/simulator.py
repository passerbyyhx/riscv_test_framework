"""Optional simulator-facing data contracts; batch execution needs no debug server."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class DebugCommand:
    session_id: str
    generation: int
    command_id: str
    operation: str
    arguments: dict[str, Any]


class DebugSession(Protocol):
    """Optional plugin contract, not a provided interactive-debug implementation.

    Implementations must deduplicate command IDs within a session generation.
    Unknown replies must be reconciled before retrying a state-changing command.
    """
    def capabilities(self) -> set[str]: ...
    def execute(self, command: DebugCommand) -> dict[str, Any]: ...
    def close(self) -> None: ...
