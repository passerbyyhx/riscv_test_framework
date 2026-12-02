"""Durable local runs, source revalidation, resource exclusion, and evidence."""
from contextlib import ExitStack
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import os
import time
import uuid
from common.models import BackendResult, RunContext
from common.registry import resolve
from common.riscv_project_path import cache_root
from common.services.events import EventStore
from common.services.planning import verify_plan
from common.version import __version__, RESULT_SCHEMA_VERSION
from execution.lock import ResourceLock
from execution.process import ProcessCleanupError

def write_json(path, value):
    """Publish JSON atomically, allowing brief Windows read-sharing conflicts."""
    path = Path(path)
    temporary = path.with_name(path.name + ".pending-" + uuid.uuid4().hex)
    # Acquire ownership before the cleanup boundary: a name collision belongs
    # to another writer and must not be removed by this call.
    stream = temporary.open("x", encoding="utf-8")
    try:
        with stream:
            json.dump(value, stream, indent=2, ensure_ascii=True, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        for attempt in range(10):
            try:
                temporary.replace(path)
                return
            except OSError as error:
                # Windows readers can briefly deny replacement of state.json.
                if getattr(error, "winerror", None) not in (5, 32, 33) or attempt == 9:
                    raise
                time.sleep(0.01)
    finally:
        temporary.unlink(missing_ok=True)

def _resources(target):
    boards = target.config.get("boards") or ([target.config] if target.config.get("port") else [])
    if boards:
        return sorted({"serial:" + str(board["port"]).strip().casefold() for board in boards})
    return ["target:" + target.id]

def run_plan(plan, output_root, *, idempotency_key=None, subscriber=None):
    """Run once. An existing idempotency key returns its durable record, never reruns."""
    verify_plan(plan, verify_inputs=False)
    output_root = Path(output_root).resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    locks = cache_root() / "locks"
    locks.mkdir(parents=True, exist_ok=True)
    requests = output_root / ".requests"
    requests.mkdir(exist_ok=True)
    with ExitStack() as ownership:
        request_path = None
        if idempotency_key:
            key_hash = hashlib.sha256(idempotency_key.encode()).hexdigest()
            ownership.enter_context(ResourceLock(locks / ("request-" + key_hash + ".lock")))
            request_path = requests / (key_hash + ".json")
            if request_path.exists():
                record = json.loads(request_path.read_text())
                if record["plan_id"] != plan.plan_id:
                    raise ValueError("Idempotency key was already used for a different plan")
                return json.loads((Path(record["run_dir"]) / "state.json").read_text())
        resource_locks = []
        for resource in _resources(plan.target):
            name = hashlib.sha256(resource.encode()).hexdigest()
            resource_locks.append(ownership.enter_context(ResourceLock(locks / (name + ".lock"), metadata={"resource": resource})))
        verify_plan(plan)
        run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid.uuid4().hex[:12]
        run_dir = output_root / run_id
        run_dir.mkdir()
        attempt_id = uuid.uuid4().hex
        events = EventStore(run_dir / "events.jsonl", run_id, attempt_id, subscriber)
        context = RunContext(run_id, attempt_id, run_dir, events.emit, run_dir / "cancel.request")
        result = {"schema_version": RESULT_SCHEMA_VERSION, "framework_version": __version__,
                  "run_id": run_id, "attempt_id": attempt_id, "run_dir": str(run_dir), "plan_id": plan.plan_id,
                  "target": asdict(plan.target), "provider": plan.provider, "status": "RUNNING", "counts": {},
                  "cases": [], "artifacts": [], "details": {}, "started_at": datetime.now(timezone.utc).isoformat()}
        write_json(run_dir / "plan.json", plan.to_dict())
        write_json(run_dir / "state.json", result)
        if request_path:
            write_json(request_path, {"plan_id": plan.plan_id, "run_dir": str(run_dir)})
        started = time.monotonic()
        events.emit("run_started", phase="preparation", total=len(plan.items), unit="catalog_entry")
        try:
            outcome = resolve("backend", plan.target.backend).execute(plan, context) if plan.items else BackendResult("NO_TESTS", details={"reason": "No scheduled test entries"})
            if not isinstance(outcome, BackendResult):
                raise TypeError("Backend did not return BackendResult")
            outcome_data = asdict(outcome)
            # Reject invalid plugin evidence while still inside the error boundary.
            json.dumps(outcome_data, allow_nan=False)
            result.update(outcome_data)
            for index, row in enumerate(result["cases"]):
                row.setdefault("target_id", plan.target.id)
                row.setdefault("attempt_id", attempt_id)
                row.setdefault("case_result_id", hashlib.sha256(f"{run_id}/{attempt_id}/{row['target_id']}/{row.get('case_id', row.get('id', index))}/{index}".encode()).hexdigest()[:24])
        except ProcessCleanupError as error:
            result["status"] = "UNKNOWN"
            result["details"] = {"error_type": type(error).__name__, "reason": str(error),
                                 "retained_resource_locks": [str(lock.path) for lock in resource_locks]}
            for lock in resource_locks:
                lock.retain(str(error))
            events.emit("error", phase="execution", error_type=type(error).__name__, message=str(error))
        except KeyboardInterrupt:
            result["status"] = "INTERRUPTED"
            result["details"] = {"reason": "Worker interrupted; inspect retained child-process evidence before retrying"}
        except Exception as error:
            result["status"] = "ERROR"
            result["details"] = {"error_type": type(error).__name__, "reason": str(error)}
            events.emit("error", phase="execution", error_type=type(error).__name__, message=str(error))
        result["execution_elapsed_s"] = time.monotonic() - started
        if events.subscriber_error:
            result["event_delivery_warning"] = events.subscriber_error
        result["selection_counts"] = {}
        for decision in plan.decisions:
            key = decision["unit"] + ":" + decision["decision"]
            result["selection_counts"][key] = result["selection_counts"].get(key, 0) + 1
        events.emit("report_started", phase="reporting", status=result["status"])
        write_json(run_dir / "state.json", result)
        from reporters import generate
        try:
            paths = generate(result, run_dir)
            result["reports"] = [str(path.relative_to(run_dir)) for path in paths]
        except Exception as error:
            result["report_error"] = str(error)
            events.emit("error", phase="reporting", message=str(error))
        result["end_to_end_elapsed_s"] = time.monotonic() - started
        result["finished_at"] = datetime.now(timezone.utc).isoformat()
        write_json(run_dir / "state.json", result)
        # Authoritative result includes rendering duration; no second expensive rendering pass.
        write_json(run_dir / "report.json", result)
        events.emit("run_finished", phase="complete", status=result["status"], elapsed_s=result["end_to_end_elapsed_s"])
        return result

def request_cancel(run_dir):
    run_dir = Path(run_dir)
    state = json.loads((run_dir / "state.json").read_text())
    if state["status"] != "RUNNING":
        return {"status": state["status"], "requested": False}
    (run_dir / "cancel.request").touch(exist_ok=True)
    return {"status": "CANCELLATION_REQUESTED", "requested": True}
