"""Detached execution process for durable console jobs.

The HTTP service never imports uploaded test modules. This worker is process
isolation for reliability, not a security sandbox for untrusted programs.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import queue
import re
import subprocess
import threading
import time

from common.services.runs import write_json
from execution.lock import LockBusy, ResourceLock
from execution.process import ProcessCleanupError
from common.subprocesses import background_creation_flags, background_python_options
from web_console.jobs import JobManager, utc_now


class JobBlocked(RuntimeError):
    pass


class JobCancelled(RuntimeError):
    pass


class Journal:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.path = self.directory / "state.json"
        self.state = json.loads(self.path.read_text(encoding="utf-8"))
        self.lock = threading.RLock()
        self.sequence = 0
        self.stop = threading.Event()

    @property
    def cancelled(self):
        return (self.directory / "cancel.request").exists()

    def save(self, **updates):
        with self.lock:
            self.state.update(updates)
            self.state["heartbeat_unix_s"] = time.time()
            write_json(self.path, self.state)

    def emit(self, kind, phase="execution", **payload):
        with self.lock:
            self.sequence += 1
            row = {"sequence": self.sequence, "kind": kind, "phase": phase, "timestamp": utc_now(), **payload}
            with (self.directory / "events.jsonl").open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(row, ensure_ascii=True, allow_nan=False) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
            return row

    def stage(self, phase, *, board_id=None, current=0, total=None, unit="operation", status="RUNNING"):
        with self.lock:
            key = (phase, board_id)
            for existing in self.state["stages"]:
                if existing.get("board_id") == board_id and existing["status"] in {"RUNNING", "WAITING_RESOURCES"} and existing["phase"] != phase:
                    existing["status"] = "COMPLETED"
            row = next((s for s in self.state["stages"] if (s["phase"], s.get("board_id")) == key), None)
            if row is None:
                row = {"phase": phase, "board_id": board_id, "started_at": utc_now()}
                self.state["stages"].append(row)
            row.update(status=status, current=current, total=total, unit=unit,
                       indeterminate=not (isinstance(total, (int, float)) and total > 0))
            self.save(phase=phase, progress={"current": current, "total": total, "unit": unit,
                                           "indeterminate": row["indeterminate"]})
            self.emit("stage_progress", phase=phase, board_id=board_id, current=current, total=total, unit=unit,
                      status=status, indeterminate=row["indeterminate"])

    def heartbeat(self):
        while not self.stop.wait(2):
            self.save()
            if self.cancelled:
                # Core native cancellation is acknowledged only after its current
                # native invocation has cleaned up. Do not hard-kill a flash/build.
                for path in (self.directory / "native-runs").glob("**/state.json"):
                    try:
                        if json.loads(path.read_text()).get("status") == "RUNNING":
                            (path.parent / "cancel.request").touch(exist_ok=True)
                    except (OSError, ValueError):
                        pass

    def finish(self, status, *, result=None, error=None, reconciliation_required=False):
        with self.lock:
            if result is not None:
                write_json(self.directory / "report.json", result)
                self.state["report_id"] = result.get("run_id", self.state["id"])
                self.state["report_path"] = str(self.directory / "report.json")
            for stage in self.state["stages"]:
                if stage["status"] == "RUNNING":
                    stage["status"] = "COMPLETED" if status in {"PASS", "COMPLETED"} else status
            self.save(status=status, phase="complete", finished_at=utc_now(), error=error,
                      reconciliation_required=reconciliation_required,
                      cancellation_acknowledged=status == "CANCELLED")
            self.emit("job_finished", phase="complete", status=status, error=error)


def _read_serial_identity(port):
    try:
        from serial.tools import list_ports
        matches = [item for item in list_ports.comports() if item.device.casefold() == port.casefold()]
        if len(matches) == 1:
            item = matches[0]
            # These native ESP USB serial numbers identify the chip. Generic
            # USB-UART serials may identify only a detachable bridge.
            if (item.vid, item.pid) == (0x303A, 0x1001):
                return {"serial_number": item.serial_number, "vid": item.vid, "pid": item.pid}
    except (ImportError, OSError):
        pass
    return {}


def _native_adapter(board, state_dir, project_dir):
    snapshot = board.get("snapshot")
    if isinstance(snapshot, dict) and snapshot.get("id") == board.get("profile_id"):
        adapter = snapshot.get("runtime_adapter", {})
        if adapter.get("backend") != "native" or adapter.get("board_type") not in {"xiao", "waveshare"}:
            raise JobBlocked("The pinned model has no supported ESP32-C6 native runtime adapter")
        return dict(adapter)
    aliases = {"xiao": {"backend": "native", "board_type": "xiao", "lcd": False},
               "xiao-esp32c6": {"backend": "native", "board_type": "xiao", "lcd": False},
               "waveshare": {"backend": "native", "board_type": "waveshare", "lcd": True},
               "waveshare-esp32-c6-lcd-1.47": {"backend": "native", "board_type": "waveshare", "lcd": True}}
    try:
        from web_console.devices import DeviceRegistry
        profiles = DeviceRegistry(state_dir, project_dir).list_profiles()
        if isinstance(profiles, dict):
            profiles = profiles.get("profiles", [])
        profile = next((item for item in profiles if item["id"] == board["profile_id"]), None)
        adapter = profile.get("runtime_adapter", {}) if profile else aliases.get(board["profile_id"], {})
    except ImportError:
        adapter = aliases.get(board["profile_id"], {})
    if adapter.get("backend") != "native" or adapter.get("board_type") not in {"xiao", "waveshare"}:
        raise JobBlocked("The selected model has no supported ESP32-C6 native runtime adapter")
    return adapter


def _native_progress(journal, board_id):
    def receive(event):
        kind, phase = event.get("kind", "progress"), event.get("phase", "execution")
        if kind == "log":
            text = event.get("text", event.get("message", ""))
            if not text:
                return
            journal.emit("log", phase=phase, board_id=board_id, text=text[-8000:])
            lowered = text.lower()
            if "source generation" in lowered:
                phase = "generate"
            elif "/configure:" in lowered or "set-target" in lowered:
                phase = "configure"
            elif "firmware build" in lowered or "/build:" in lowered or "ninja" in lowered or "idf.py" in lowered and "build" in lowered:
                phase = "compile"
            elif "flashing test firmware" in lowered or "/flash:" in lowered or "writing at" in lowered:
                phase = "flash"
            elif "reconnect" in lowered:
                phase = "reconnect"
            elif "firmware handshake" in lowered:
                phase = "handshake"
            elif "cases checked" in lowered or "repeats per case" in lowered:
                phase = "execution"
            else:
                return
            matches = re.findall(r"([0-9][0-9,]*)/([0-9][0-9,]*)", text)
            if matches and any(marker in lowered for marker in ("ninja", "cases checked", "repeats per case")):
                current, total = (int(value.replace(",", "")) for value in matches[-1])
                if 0 <= current <= total and total > 0:
                    journal.stage(phase, board_id=board_id, current=current, total=total,
                                  unit="build_step" if phase == "compile" else "sample" if "repeats per case" in lowered else "case")
                    return
            journal.stage(phase, board_id=board_id)
        else:
            payload = {key: value for key, value in event.items()
                       if key not in {"kind", "phase", "sequence", "timestamp", "schema_version"}}
            journal.emit(kind, phase=phase, board_id=board_id, **payload)
            if "current" in event:
                journal.stage(phase, board_id=board_id, current=event["current"], total=event.get("total"), unit=event.get("unit", "operation"))
            elif kind in {"run_started", "native_started", "report_started"}:
                journal.stage(phase, board_id=board_id)
    return receive


def _recover_native(journal, board, identity, result, repeats):
    from web_console.job_recovery import passive_reconnect
    summaries = [entry.get("native_summary", {}) for entry in result.get("details", {}).get("native_runs", [])]
    summary = next((summary for summary in summaries if summary.get("boards")), {})
    physical = next(iter(summary.get("boards", [])), {})
    if not physical.get("active_port") or not physical.get("build_token"):
        return {"status": "NOT_APPLICABLE", "requested_attempts": journal.state["request"]["reconnect_attempts"], "attempts": [],
                "reason": "No completed native flash and pinned firmware session is available for passive recovery."}
    groups = summary.get("manifest", {}).get("groups", [])
    expected = f"ACT4_READY {physical['build_token']} {len(groups)} {summary.get('manifest', {}).get('total_vectors_per_board', 0)}"
    if repeats:
        if not physical.get("timing_cpu_hz"):
            return {"status": "UNSUPPORTED", "requested_attempts": journal.state["request"]["reconnect_attempts"], "attempts": [],
                    "reason": "No verified timing handshake exists; the device will not be guessed or reset."}
        expected += f" {repeats} {physical['timing_cpu_hz']}"
    journal.stage("recovery", board_id=board["port"])
    recovery = passive_reconnect(identity, expected,
                                 attempts=journal.state["request"]["reconnect_attempts"], emit=journal.emit)
    recovery["continuation_status"] = "UNSUPPORTED"
    recovery["continuation_reason"] = "The preserved native invocation has no no-flash resume entrypoint. Original failed/not-run groups remain unchanged."
    return recovery


def _one_native(board, index, request, journal, project_dir, state_dir):
    from common.models import TargetProfile
    from common.services.planning import create_plan
    from common.services.runs import run_plan
    from web_console.device_guard import verify_board
    adapter = _native_adapter(board, state_dir, project_dir)
    label = f"board_{index + 1}"
    config = {"port": board["port"].strip(), "type": adapter["board_type"],
              "lcd": board.get("lcd", adapter.get("lcd", False)), "console_device_guard": {
                  "port": board["port"], "identity_id": board.get("identity_id"),
                  "device_snapshot": board.get("device_snapshot")}}
    target = TargetProfile(label, "native", config, {"xlen": 32})
    allowed = {"build_timeout", "flash_timeout", "group_timeout", "group_idle_timeout", "process_timeout"}
    if set(request.get("options", {})) - allowed:
        raise ValueError("Unknown native execution option")
    options = {**request.get("options", {}), "timing_repeats": request["timing_repeats"]}
    journal.stage("preparation", board_id=label)
    plan = create_plan("native", target, {"tests": request["groups"]}, options=options)
    output = journal.directory / "native-runs" / label
    if any(char.isspace() for char in str(output)):
        raise JobBlocked("The current ESP-IDF native engine requires a local state path without spaces. Set RISCV_UI_HOME to a suitable private path.")
    lock_name = hashlib.sha256(board["port"].strip().casefold().encode()).hexdigest()
    while True:
        if journal.cancelled:
            raise JobCancelled()
        try:
            ownership = ResourceLock(state_dir / "locks" / ("console-port-" + lock_name + ".lock"),
                                     metadata={"port": board["port"], "job_id": journal.state["id"]})
            ownership.__enter__()
            break
        except LockBusy:
            journal.stage("waiting_resources", board_id=label, status="WAITING_RESOURCES")
            time.sleep(0.5)
    try:
        identity = verify_board(board)
        journal.save(status="RUNNING")
        result = run_plan(plan, output, subscriber=_native_progress(journal, label))
        result["board_snapshot"] = board
        if result["status"] in {"ERROR", "TIMEOUT"} and request["reconnect_attempts"] and not journal.cancelled:
            try:
                result["recovery"] = _recover_native(journal, board, identity, result, request["timing_repeats"])
            except Exception as error:
                # Preserve the original observations even when recovery itself fails.
                result["recovery"] = {"status": "ERROR", "error": str(error),
                                      "requested_attempts": request["reconnect_attempts"], "auto_reset": False}
        if result["status"] == "UNKNOWN":
            ownership.retain("Native child termination is unconfirmed; inspect job evidence before releasing this port")
        journal.stage("board_complete", board_id=label, current=1, total=1, unit="board_attempt", status=result["status"])
        return result
    finally:
        ownership.__exit__(None, None, None)


def _signed(value):
    return value - (1 << 32) if value & (1 << 31) else value


def _alu(operation, a, b):
    base = {"ADDI": "ADD", "ANDI": "AND", "ORI": "OR", "XORI": "XOR", "SLLI": "SLL", "SRLI": "SRL", "SRAI": "SRA", "SLTI": "SLT", "SLTIU": "SLTU"}.get(operation, operation)
    operators = {"ADD": lambda: a + b, "SUB": lambda: a - b, "AND": lambda: a & b,
                 "OR": lambda: a | b, "XOR": lambda: a ^ b, "SLL": lambda: a << (b & 31),
                 "SRL": lambda: a >> (b & 31), "SRA": lambda: _signed(a) >> (b & 31),
                 "SLT": lambda: int(_signed(a) < _signed(b)), "SLTU": lambda: int(a < b)}
    return operators[base]() & 0xFFFFFFFF


def _demo(request, journal):
    from providers.native import NativeProvider
    items = NativeProvider().discover({"tests": request["groups"]})
    rows = []
    journal.stage("offline_model", current=0, total=len(items), unit="case")
    for index, item in enumerate(items):
        if journal.cancelled:
            break
        metadata = item.metadata
        actual = _alu(metadata["operation"], metadata["a"], metadata["b"]) if metadata["rd"] else 0
        if index == 0 and request.get("demo_fail"):
            actual ^= 1
        rows.append({"case_id": item.id, "name": item.name, "group": metadata["operation"],
                     "target_id": "offline-python-model", "expected": metadata["expected"], "actual": actual,
                     "status": "PASS" if actual == metadata["expected"] else "FAIL",
                     "source_sha256": item.source_sha256, "input": {"a": metadata["a"], "b": metadata["b"]}})
        if index % 50 == 0 or index + 1 == len(items):
            journal.stage("offline_model", current=index + 1, total=len(items), unit="case")
    counts = {"unit": "case", "scheduled": len(items), "executed": len(rows),
              "passed": sum(row["status"] == "PASS" for row in rows),
              "failed": sum(row["status"] == "FAIL" for row in rows), "error": 0,
              "not_run": len(items) - len(rows)}
    return {"schema_version": "1.0", "run_id": journal.state["id"], "provider": "offline-self-test",
            "status": "CANCELLED" if journal.cancelled else "FAIL" if counts["failed"] else "PASS",
            "cases": rows, "counts": counts, "hardware_verified": False, "hardware_tested": False,
            "verification_scope": "offline_fixture", "measurement": {"hardware_timing_available": False},
            "details": {"description": "Python RV32 arithmetic model compared with pinned source-derived expected values; no board was accessed."}}


def _stop_child(process):
    try:
        from execution.process import _terminate
        _terminate(process, interrupt_before_terminate=True)
        return True
    except (OSError, subprocess.TimeoutExpired, ProcessCleanupError):
        return False


def _asset_process(board, index, request, journal, project_dir, state_dir):
    from web_console.assets import AssetStore, finalize_execution_workspace
    options = {**request.get("options", {}), "output_dir": str(journal.directory / "asset-output" / str(index + 1))}
    if board:
        options.update(board=board, port=board.get("port"))
    report_path = Path(options["output_dir"]) / "report.json"
    ownership = {"started": False, "stopped": False, "uncertain": None}
    report = failure = None
    try:
        spec = AssetStore(state_dir, project_dir).execution_spec(request["asset_id"], options)
        report_path = Path(spec["report_path"])
        report = _run_asset_process(board, index, spec, journal, project_dir, ownership)
        return report
    except BaseException as error:
        failure = error
        if isinstance(error, ProcessCleanupError):
            ownership["uncertain"] = str(error) or "Asset child termination is unconfirmed"
        raise
    finally:
        # This parent owns cleanup even when allocation, startup, output handling
        # or report decoding fails. A malformed report remains diagnostic evidence.
        if report is None:
            try:
                candidate = json.loads(report_path.read_text(encoding="utf-8"))
                if isinstance(candidate, dict):
                    report = candidate
            except (OSError, ValueError):
                pass
        if _asset_report_uncertain(report):
            ownership["uncertain"] = ownership["uncertain"] or "Asset worker reported unconfirmed child termination"
        deferred_reason = ownership["uncertain"]
        details = report.get("details", {}) if isinstance(report, dict) else {}
        if isinstance(details, dict) and details.get("cleanup_deferred"):
            deferred_reason = deferred_reason or "Asset worker has not preserved all durable evidence"
        cleanup = None
        try:
            cleanup = finalize_execution_workspace(report_path.parent,
                processes_stopped=not deferred_reason and (not ownership["started"] or ownership["stopped"]),
                reason=deferred_reason or "")
        except Exception as error:
            cleanup = {"status": "ERROR", "reason": str(error),
                       "receipt_path": str(report_path.parent / "workspace.json")}
        if cleanup is not None:
            if failure is not None:
                failure.cleanup = cleanup
            if isinstance(report, dict):
                report["cleanup"] = cleanup
                if ownership["uncertain"]:
                    report["status"] = "UNKNOWN"
                try:
                    if report_path.exists():
                        write_json(report_path, report)
                except (OSError, ValueError, TypeError) as error:
                    # Cleanup evidence must not replace the original test verdict
                    # or exception if writing the durable report also fails.
                    cleanup["report_error"] = str(error)


def _asset_report_uncertain(report):
    if not isinstance(report, dict):
        return False
    details = report.get("details", {})
    return (report.get("status") == "UNKNOWN"
            or isinstance(details, dict) and details.get("error_type") == "ProcessCleanupError")


def _run_asset_process(board, index, spec, journal, project_dir, ownership):
    journal.stage("asset_execution", board_id=str(index + 1))
    options_process = {"cwd": spec.get("cwd", str(project_dir)), "env": spec.get("env", {}),
                       "stdin": subprocess.DEVNULL, "stdout": subprocess.PIPE, "stderr": subprocess.STDOUT,
                       "text": True, "encoding": "utf-8", "errors": "replace", "bufsize": 1}
    if os.name == "nt":
        options_process["creationflags"] = background_creation_flags(new_process_group=True)
    else:
        options_process["start_new_session"] = True
    options_process.update(background_python_options(spec["argv"], env=options_process["env"]))
    lines = queue.Queue(maxsize=256)
    reader_stop = threading.Event()
    def drain():
        try:
            for line in process.stdout:
                while not reader_stop.is_set():
                    try:
                        lines.put(line, timeout=0.1)
                        break
                    except queue.Full:
                        continue
                if reader_stop.is_set():
                    break
        finally:
            process.stdout.close()
            while not reader_stop.is_set():
                try:
                    lines.put(None, timeout=0.1)
                    break
                except queue.Full:
                    continue
    reader = threading.Thread(target=drain, daemon=True)
    deadline = time.monotonic() + float(spec.get("timeout_s", 300))
    stopped, reason, drained = False, None, False
    log = journal.directory / f"asset-worker-{index + 1}.log"
    from backends.native import verify_command_cleanup
    process = subprocess.Popen(spec["argv"], **options_process)
    ownership["started"] = True
    try:
        reader.start()
        with log.open("w", encoding="utf-8") as output:
            while not drained or process.poll() is None:
                if not stopped and (journal.cancelled or time.monotonic() >= deadline):
                    reason = "CANCELLED" if journal.cancelled else "TIMEOUT"
                    stopped = _stop_child(process)
                    if not stopped:
                        raise ProcessCleanupError("Asset child termination is unconfirmed")
                try:
                    line = lines.get(timeout=0.1)
                except queue.Empty:
                    if stopped and not reader.is_alive():
                        break
                    continue
                if line is None:
                    drained = True
                    continue
                output.write(line)
                output.flush()
                try:
                    event = json.loads(line)
                    if not isinstance(event, dict):
                        raise ValueError()
                    # Python's parser accepts NaN, Infinity and overflowing
                    # exponents; these are logs, not valid journal events.
                    json.dumps(event, allow_nan=False)
                    if not isinstance(event.get("kind", "progress"), str) or not isinstance(event.get("phase", "execution"), str):
                        raise ValueError()
                except ValueError:
                    journal.emit("log", phase="asset_execution", board_id=str(index + 1), text=line[-8000:])
                    continue
                kind, phase = event.get("kind", "progress"), event.get("phase", "execution")
                journal.emit(kind, phase=phase, board_id=str(index + 1), **{key: value for key, value in event.items() if key not in {"kind", "phase", "sequence", "timestamp", "board_id"}})
                if "current" in event:
                    journal.stage(phase, board_id=str(index + 1), current=event["current"], total=event.get("total"), unit=event.get("unit", "case"))
        process.wait(timeout=2)
        verify_command_cleanup(Path(spec["report_path"]).parent)
        ownership["stopped"] = True
    except BaseException as error:
        if isinstance(error, ProcessCleanupError):
            # A later successful stop cannot erase an earlier ownership failure.
            ownership["uncertain"] = str(error) or "Asset child termination is unconfirmed"
        if not stopped and not _stop_child(process):
            raise ProcessCleanupError("Asset child termination is unconfirmed after output handling failed")
        verify_command_cleanup(Path(spec["report_path"]).parent)
        ownership["stopped"] = True
        raise
    finally:
        reader_stop.set()
        if reader.ident is not None:
            reader.join(timeout=2)
        else:
            process.stdout.close()
    report_path = Path(spec["report_path"])
    if report_path.exists():
        report = json.loads(report_path.read_text(encoding="utf-8"))
    else:
        report = {"status": "ERROR", "cases": [], "counts": {},
                  "details": {"error": "Asset worker did not produce a report", "returncode": process.returncode}}
    if _asset_report_uncertain(report):
        report["status"] = "UNKNOWN"
    elif reason:
        report["status"] = reason
    elif process.returncode and report.get("status") in {"PASS", "COMPLETED"}:
        report.update(status="ERROR", details={**report.get("details", {}), "error": "Worker exited unsuccessfully despite a successful report"})
    if board:
        report["board_snapshot"] = board
    return report


def _one_asset(board, index, request, journal, project_dir, state_dir):
    ownership = None
    if board and board.get("port"):
        lock_name = hashlib.sha256(board["port"].strip().casefold().encode()).hexdigest()
        while True:
            if journal.cancelled:
                raise JobCancelled()
            try:
                ownership = ResourceLock(state_dir / "locks" / ("console-port-" + lock_name + ".lock"),
                                         metadata={"port": board["port"], "job_id": journal.state["id"]})
                ownership.__enter__()
                break
            except LockBusy:
                journal.stage("waiting_resources", board_id=str(index + 1), status="WAITING_RESOURCES")
                time.sleep(0.5)
    try:
        outcome = _asset_process(board, index, request, journal, project_dir, state_dir)
        if ownership and outcome["status"] == "UNKNOWN":
            ownership.retain("Asset child termination is unconfirmed; inspect its command journals")
        return outcome
    except ProcessCleanupError:
        if ownership:
            ownership.retain("Asset child termination is unconfirmed; inspect its command journals")
        raise
    finally:
        if ownership:
            ownership.__exit__(None, None, None)


def _aggregate(reports, journal, request):
    priority = {"PASS": 0, "COMPLETED": 0, "NO_TESTS": 1, "FAIL": 2, "BLOCKED": 3,
                "ERROR": 4, "TIMEOUT": 5, "CANCELLED": 6, "UNKNOWN": 7}
    status = max((row.get("status", "ERROR") for row in reports), key=lambda status: priority.get(status, 4), default="NO_TESTS")
    counts = {"unit": "case", "scheduled": 0, "executed": 0, "passed": 0, "failed": 0, "error": 0, "not_run": 0}
    cases, children = [], []
    for report in reports:
        cases.extend(report.get("cases", []))
        for key, value in report.get("counts", {}).items():
            if key != "unit" and type(value) is int:
                counts[key] = counts.get(key, 0) + value
        children.append({key: report[key] for key in ("run_id", "status", "counts", "details", "board_snapshot", "recovery",
                        "target", "attempt_id", "validation", "verification_scope", "hardware_tested",
                        "hardware_execution_attempted", "artifacts", "asset_id", "asset_version", "asset_sha256", "cleanup") if key in report})
    if request["mode"] == "native":
        from providers.native import NativeProvider
        items = NativeProvider().discover({"tests": request["groups"]})
        seen = {(row.get("target_id"), row.get("case_id")) for row in cases}
        for index, board in enumerate(request["boards"]):
            target_id = f"board_{index + 1}"
            for item in items:
                if (target_id, item.id) not in seen:
                    cases.append({"target_id": target_id, "case_id": item.id, "group": item.metadata["operation"],
                                  "status": "NOT_RUN", "expected": f"0x{item.metadata['expected']:08x}", "actual": None,
                                  "reason": "No verified observation was produced for this scheduled case"})
        counts["scheduled"] = len(items) * len(request["boards"])
        counts["not_run"] = sum(row.get("status") == "NOT_RUN" for row in cases)
    return {"schema_version": "1.0", "run_id": journal.state["id"], "provider": request["mode"],
            "status": status, "counts": counts, "cases": cases, "children": children,
            "hardware_verified": False, "verification_scope": "native_board" if request["mode"] == "native" else "uploaded_program",
            "configuration": {key: value for key, value in request.items() if key != "request_key"}}


def execute_job(project_dir, state_dir, job_id):
    project_dir, state_dir = Path(project_dir).resolve(), Path(state_dir).resolve()
    manager = JobManager(project_dir, state_dir, launch_workers=False)
    directory = manager._directory(job_id)
    journal = Journal(directory)
    with ResourceLock(directory / "worker.lock", metadata={"job_id": job_id}):
        if journal.state["status"] not in {"QUEUED", "CANCELLATION_REQUESTED"}:
            raise RuntimeError("This job has already started; it will not be executed twice")
        journal.save(status="RUNNING", worker_pid=os.getpid(), started_at=utc_now())
        heartbeat = threading.Thread(target=journal.heartbeat, daemon=True)
        heartbeat.start()
        journal.emit("job_started", phase="preparation", mode=journal.state["request"].get("mode"))
        started = time.monotonic()
        request = journal.state["request"]
        try:
            aggregate_maintenance = journal.state["kind"] == "maintenance" and request.get("profile") == "all"
            if journal.cancelled and not aggregate_maintenance:
                raise JobCancelled()
            if journal.state["kind"] == "maintenance":
                from web_console.dependencies import DependencyManager
                from toolchains.manager import diagnostic_logs
                action = request["action"]
                journal.stage("dependency_" + action)
                def profile_progress(profile, current, total, row):
                    operation = row.get("operation", {}).get("status") if row else None
                    stage_status = "RUNNING" if row is None else operation if operation in {"ERROR", "BLOCKED", "NOT_RUN", "SKIPPED"} else "COMPLETED"
                    journal.stage(f"dependency_{action}_{profile}", current=current, total=total,
                                  unit="profile", status=stage_status)
                with diagnostic_logs(directory):
                    method = getattr(DependencyManager(project_dir, state_dir), action)
                    outcome = method(request["profile"], cancelled=lambda: journal.cancelled, progress=profile_progress) if request["profile"] == "all" else method(request["profile"])
                operation_status = outcome.get("operation_status")
                status = "CANCELLED" if operation_status == "CANCELLED" else "ERROR" if operation_status == "ERROR" or outcome.get("status") == "ERROR" else "BLOCKED" if operation_status == "BLOCKED" or outcome.get("status") in {"BLOCKED", "NOT_READY", "UNSUPPORTED"} else "COMPLETED"
                journal.save(maintenance_result=outcome)
                journal.finish("CANCELLED" if journal.cancelled else status)
                return journal.state
            if request["mode"] == "demo":
                report = _demo(request, journal)
                report["configuration"] = {key: value for key, value in request.items() if key != "request_key"}
            else:
                boards = request.get("boards") or [None]
                if request["mode"] == "native":
                    from toolchains import manager as tool_manager
                    journal.stage("check_environment")
                    readiness = tool_manager.doctor("native", root=project_dir)
                    if readiness["status"] != "READY":
                        journal.save(environment_check=readiness)
                        raise JobBlocked("The native toolchain is not ready. Check dependencies before running hardware.")
                    # Global preflight ends before entering board-scoped stages.
                    journal.stage("check_environment", status="COMPLETED")
                run_one = _one_native if request["mode"] == "native" else _one_asset
                results = []
                def invoke(index, board):
                    try:
                        if journal.cancelled:
                            raise JobCancelled()
                        return run_one(board, index, request, journal, project_dir, state_dir)
                    except JobCancelled:
                        return {"status": "CANCELLED", "cases": [], "counts": {"unit": "case"}}
                    except JobBlocked as error:
                        return {"status": "BLOCKED", "cases": [], "counts": {"unit": "case"}, "details": {"error": str(error)}}
                    except ProcessCleanupError as error:
                        return {"status": "UNKNOWN", "cases": [], "counts": {"unit": "case"},
                                "details": {"error": str(error), "reconciliation_required": True},
                                **({"cleanup": error.cleanup} if hasattr(error, "cleanup") else {})}
                    except Exception as error:
                        journal.emit("error", phase="execution", board_id=str(index + 1), error_type=type(error).__name__, message=str(error), fault_origin="UNKNOWN")
                        return {"status": "ERROR", "cases": [], "counts": {"unit": "case"},
                                "details": {"error": str(error), "error_type": type(error).__name__, "fault_origin": "UNKNOWN"},
                                **({"cleanup": error.cleanup} if hasattr(error, "cleanup") else {})}
                if request.get("parallel") and len(boards) > 1:
                    with ThreadPoolExecutor(max_workers=min(4, len(boards))) as pool:
                        futures = [pool.submit(invoke, index, board) for index, board in enumerate(boards)]
                        for future in as_completed(futures):
                            results.append(future.result())
                else:
                    for index, board in enumerate(boards):
                        outcome = invoke(index, board)
                        results.append(outcome)
                        if journal.cancelled or outcome["status"] == "UNKNOWN":
                            break
                report = _aggregate(results, journal, request)
                if journal.cancelled and report["status"] != "UNKNOWN":
                    report["status"] = "CANCELLED"
            report.update(started_at=journal.state["started_at"], finished_at=utc_now(),
                          end_to_end_elapsed_s=time.monotonic() - started)
            journal.stage("reporting")
            journal.finish(report["status"], result=report,
                           reconciliation_required=report["status"] == "UNKNOWN")
        except JobCancelled:
            journal.emit("cancellation_acknowledged", phase="complete")
            report = {"schema_version": "1.0", "run_id": job_id, "status": "CANCELLED", "cases": [],
                      "counts": {"unit": "case", "executed": 0, "passed": 0, "failed": 0},
                      "configuration": request, "hardware_verified": False,
                      "details": {"reason": "Cancelled before an executable attempt started"}}
            journal.finish("CANCELLED", result=report)
        except JobBlocked as error:
            journal.finish("BLOCKED", error=str(error))
        except Exception as error:
            from toolchains.diagnostics import redact_text, redact_value
            message = redact_text(str(error))
            if journal.state["kind"] == "maintenance":
                details = getattr(error, "details", {})
                evidence = redact_value(details) if isinstance(details, dict) else {}
                journal.save(maintenance_result={"profile": request["profile"], "action": request["action"],
                                                 **evidence, "status": "ERROR", "reason": message})
            journal.emit("error", phase=journal.state.get("phase", "execution"), error_type=type(error).__name__, message=message, fault_origin="UNKNOWN")
            journal.finish("ERROR", error=f"{type(error).__name__}: {message}")
        finally:
            journal.stop.set()
            heartbeat.join(timeout=3)
    return journal.state


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", type=Path, required=True)
    parser.add_argument("--state-dir", type=Path, required=True)
    parser.add_argument("--job-id", required=True)
    args = parser.parse_args()
    execute_job(args.project_dir, args.state_dir, args.job_id)


if __name__ == "__main__":
    main()
