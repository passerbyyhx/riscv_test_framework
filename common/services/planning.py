"""Read-only discovery and content-addressed plans."""
from fnmatch import fnmatchcase
from pathlib import Path
import hashlib
import json
from common.models import RunPlan
from common.registry import resolve
from common.version import PLAN_SCHEMA_VERSION

from common.hashing import sha256_file as digest_file

def plan_digest(data):
    content = {k: v for k, v in data.items() if k != "plan_id"}
    return hashlib.sha256(json.dumps(content, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()

def create_plan(provider, target, provider_options=None, select=None, options=None, strict=False, extra_inputs=None):
    provider_options = dict(provider_options or {})
    source_provider = resolve("provider", provider)
    items = source_provider.discover(provider_options)
    if len({item.id for item in items}) != len(items):
        raise ValueError("Provider returned duplicate logical test IDs")
    patterns = select or ["*"]
    decisions, scheduled, inputs = [], [], dict(extra_inputs or {})
    incompatible = (target.backend == "native" and provider != "native") or (provider == "native" and target.backend != "native")
    for item in items:
        matched = any(fnmatchcase(item.id, p) or fnmatchcase(item.name, p) or fnmatchcase(str(item.metadata.get("group", item.metadata.get("operation", ""))), p) for p in patterns)
        reason = "NOT_SELECTED" if not matched else "UNSUPPORTED" if incompatible else None
        if matched and reason is None and provider == "custom":
            declared = target.capabilities.get("requirements", [])
            if not isinstance(declared, list) or not all(isinstance(x, str) for x in declared):
                raise ValueError("Custom target capabilities.requirements must be a string list")
            if set(item.requirements) - set(declared):
                reason = "UNSUPPORTED_REQUIREMENT"
        # Upstream UDB remains authoritative; this layer only honors explicit exclusions.
        excluded = item.metadata.get("excluded_reason") or ("NORUN" if item.metadata.get("norun") else None)
        if matched and excluded:
            reason = str(excluded)
        decisions.append({"id": item.id, "unit": item.unit, "decision": reason or "SCHEDULED",
                          "requirements": list(item.requirements)})
        if reason is None:
            scheduled.append(item)
        if matched:
            source = str(Path(item.source).resolve())
            actual = inputs.get(source) or digest_file(source)
            if item.source_sha256 and item.source_sha256 != actual:
                raise ValueError(f"Source hash mismatch: {item.source}")
            inputs[source] = actual
    if strict and any(d["decision"] not in {"SCHEDULED", "NOT_SELECTED"} for d in decisions):
        raise ValueError("Strict plan contains excluded or unsupported requested tests")
    resolved_options = dict(options or {})
    resolved_options["provider_options"] = provider_options
    backend = resolve("backend", target.backend)
    if hasattr(backend, "planning_inputs"):
        for name, expected in backend.planning_inputs(target, scheduled, resolved_options).items():
            actual = digest_file(name)
            if expected != actual:
                raise ValueError(f"Backend planning input changed: {name}")
            inputs[str(Path(name).resolve())] = actual
    plan = RunPlan("", provider, target, tuple(scheduled), resolved_options, inputs, tuple(decisions),
                   discovery=getattr(source_provider, "last_discovery", {}))
    if hasattr(backend, "validate_plan") and scheduled:
        backend.validate_plan(plan)
    data = plan.to_dict()
    data["plan_id"] = plan_digest(data)
    return RunPlan.from_dict(json.loads(json.dumps(data, allow_nan=False)))

def verify_plan(plan, *, verify_inputs=True):
    if plan.schema_version != PLAN_SCHEMA_VERSION or plan_digest(plan.to_dict()) != plan.plan_id:
        raise ValueError("Plan digest or schema mismatch; create a new plan")
    if verify_inputs:
        for source, expected in plan.inputs.items():
            if not Path(source).is_file() or digest_file(source) != expected:
                raise ValueError(f"Planned input changed: {source}; create a new plan")
