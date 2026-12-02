"""Serializable contracts shared by CLI, SDK, providers, and backends."""
from __future__ import annotations
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable
from common.version import CONFIG_SCHEMA_VERSION, PLAN_SCHEMA_VERSION

@dataclass(frozen=True)
class TestItem:
    __test__ = False
    id: str
    provider: str
    name: str
    source: str
    unit: str = "program"
    source_sha256: str = ""
    requirements: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

@dataclass(frozen=True)
class TargetProfile:
    id: str
    backend: str
    config: dict[str, Any] = field(default_factory=dict)
    capabilities: dict[str, Any] = field(default_factory=dict)
    schema_version: str = CONFIG_SCHEMA_VERSION

@dataclass(frozen=True)
class RunPlan:
    plan_id: str
    provider: str
    target: TargetProfile
    items: tuple[TestItem, ...]
    options: dict[str, Any]
    inputs: dict[str, str]
    decisions: tuple[dict[str, Any], ...]
    schema_version: str = PLAN_SCHEMA_VERSION
    discovery: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RunPlan:
        if data.get("schema_version") != PLAN_SCHEMA_VERSION:
            raise ValueError("Unsupported plan schema version")
        return cls(plan_id=data["plan_id"], provider=data["provider"],
                   target=TargetProfile(**data["target"]),
                   items=tuple(TestItem(**{**x, "requirements": tuple(x.get("requirements", ()))}) for x in data["items"]),
                   options=data["options"], inputs=data["inputs"], decisions=tuple(data["decisions"]),
                   discovery=data.get("discovery", {}))

@dataclass
class RunContext:
    run_id: str
    attempt_id: str
    run_dir: Path
    emit: Callable[..., dict[str, Any]]
    cancel_path: Path

@dataclass
class BackendResult:
    status: str
    counts: dict[str, Any] = field(default_factory=dict)
    cases: list[dict[str, Any]] = field(default_factory=list)
    artifacts: list[dict[str, Any]] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)
