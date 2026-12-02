"""Small test-authoring facade shared by pytest and simulator clients."""
from common.configuration import load_target
from common.registry import resolve
from common.riscv_project_path import results_root
from common.services.planning import create_plan
from common.services.runs import run_plan

class RiscvAuto:
    def __init__(self, target, output_root=None):
        self.target = load_target(target) if isinstance(target, (str, bytes)) or hasattr(target, "__fspath__") else target
        self.output_root = output_root or results_root()

    def catalog(self, provider, **provider_options):
        return resolve("provider", provider).discover(provider_options)

    def plan(self, provider, *, provider_options=None, select=None, options=None, strict=False):
        return create_plan(provider, self.target, provider_options, select, options, strict)

    def run(self, plan, *, idempotency_key=None, subscriber=None):
        return run_plan(plan, self.output_root, idempotency_key=idempotency_key, subscriber=subscriber)
