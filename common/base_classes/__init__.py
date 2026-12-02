"""Small extension contracts; implementations are registered, never eagerly loaded."""
from typing import Protocol
from common.models import BackendResult, RunContext, RunPlan, TargetProfile, TestItem

class TestProvider(Protocol):
    def discover(self, options: dict) -> list[TestItem]: ...

class TargetBackend(Protocol):
    def execute(self, plan: RunPlan, context: RunContext) -> BackendResult: ...
