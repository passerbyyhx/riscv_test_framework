"""Durable job admission and read APIs; execution lives in detached workers."""
from __future__ import annotations

from datetime import datetime, timezone
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import time
import uuid

from common.services.runs import write_json
from common.subprocesses import background_creation_flags, background_python_options
from execution.lock import ResourceLock


TERMINAL = {"PASS", "FAIL", "ERROR", "CANCELLED", "BLOCKED", "COMPLETED", "UNKNOWN", "NO_TESTS"}
ACTIVE = {"QUEUED", "RUNNING", "WAITING_RESOURCES", "CANCELLATION_REQUESTED"}
JOB_ID = re.compile(r"^[a-f0-9]{32}$")
RUN_KEYS = {"mode", "groups", "boards", "parallel", "timing_repeats", "asset_id", "options",
            "request_key", "catalog_id", "catalog_version", "device_snapshots", "demo_fail",
            "reconnect_attempts", "auto_reset", "catalog_snapshot", "board_snapshots"}


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def validate_run_request(request):
    if not isinstance(request, dict) or set(request) - RUN_KEYS:
        raise ValueError("Run request contains unsupported fields")
    value = dict(request)
    mode = value.setdefault("mode", "native")
    if mode not in {"native", "asset", "demo"}:
        raise ValueError("Run mode must be native, asset or demo")
    for key in ("parallel", "demo_fail"):
        if key in value and type(value[key]) is not bool:
            raise ValueError(key + " must be a boolean")
    value.setdefault("parallel", False)
    attempts = value.setdefault("reconnect_attempts", 3)
    if type(attempts) is not int or not 0 <= attempts <= 10:
        raise ValueError("Reconnect attempts must be an integer from 0 through 10")
    if value.setdefault("auto_reset", False) is not False:
        raise ValueError("Automatic hardware reset is disabled for this release")
    repeats = value.setdefault("timing_repeats", 100)
    if type(repeats) is not int or not 1 <= repeats <= 10000:
        raise ValueError("Per-case timing samples must be an integer from 1 through 10000")
    if not isinstance(value.get("options", {}), dict):
        raise ValueError("Run options must be a mapping")
    if mode in {"native", "demo"}:
        from providers.native import operations
        selected = value.get("groups", "all" if mode == "native" else ["ADD", "SUB"])
        value["groups"] = list(operations(selected))
    if mode == "native" or value.get("boards"):
        boards = value.get("boards")
        if not isinstance(boards, list) or not boards:
            raise ValueError("Select at least one board")
        ports = []
        for board in boards:
            if not isinstance(board, dict) or set(board) - {"profile_id", "port", "identity_id", "lcd", "alias", "snapshot", "device_snapshot"}:
                raise ValueError("Invalid native board record")
            for field in ("profile_id", "port"):
                if not isinstance(board.get(field), str) or not board[field].strip() or "\x00" in board[field]:
                    raise ValueError("Every board requires a profile and serial port")
            if "lcd" in board and type(board["lcd"]) is not bool:
                raise ValueError("LCD setting must be a boolean")
            ports.append(board["port"].strip().casefold())
        if len(ports) != len(set(ports)):
            raise ValueError("The same physical serial port cannot be selected twice")
    if mode == "asset":
        if not isinstance(value.get("asset_id"), str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", value["asset_id"]):
            raise ValueError("Select a valid uploaded asset")
    if "request_key" in value and (not isinstance(value["request_key"], str) or not 1 <= len(value["request_key"]) <= 128):
        raise ValueError("request_key must contain 1 through 128 characters")
    # Round-trip both freezes the caller's nested data and rejects NaN/Infinity.
    return json.loads(json.dumps(value, allow_nan=False))


def read_job_state(path):
    """Read a complete job snapshot through brief Windows sharing conflicts."""
    for attempt in range(10):
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except PermissionError as error:
            winerror = getattr(error, "winerror", None)
            # CPython's file open can report only the CRT's EACCES.
            retryable = winerror in (5, 32, 33) or (winerror is None and error.errno == errno.EACCES)
            if os.name != "nt" or not retryable or attempt == 9:
                raise
            time.sleep(0.01)


class JobManager:
    def __init__(self, project_dir, state_dir, *, launch_workers=True):
        self.project_dir = Path(project_dir).resolve()
        self.state_dir = Path(state_dir).resolve()
        self.jobs_dir = self.state_dir / "jobs"
        self.jobs_dir.mkdir(parents=True, exist_ok=True)
        self.launch_workers = launch_workers

    def _directory(self, job_id):
        if not isinstance(job_id, str) or JOB_ID.fullmatch(job_id) is None:
            raise ValueError("Invalid job ID")
        directory = self.jobs_dir / job_id
        if not (directory / "state.json").is_file():
            raise FileNotFoundError("Job was not found")
        return directory

    def list_jobs(self):
        rows = []
        for directory in self.jobs_dir.iterdir():
            if directory.is_dir() and JOB_ID.fullmatch(directory.name):
                try:
                    row = read_job_state(directory / "state.json")
                    rows.append(row)
                except (OSError, ValueError):
                    continue
        return sorted(rows, key=lambda row: row["created_at"], reverse=True)

    def get_job(self, job_id, include_result=True):
        directory = self._directory(job_id)
        row = read_job_state(directory / "state.json")
        result_file = directory / "report.json"
        if result_file.is_file():
            if include_result:
                row["result"] = json.loads(result_file.read_text(encoding="utf-8"))
            row["report_path"] = str(result_file)
            row["report_available"] = True
        if (directory / "cancel.request").exists() and row["status"] in ACTIVE:
            row["cancellation_requested"] = True
        heartbeat = row.get("heartbeat_unix_s")
        if row["status"] in ACTIVE and heartbeat and time.time() - heartbeat > 30:
            row["worker_warning"] = "Worker heartbeat is stale. Inspect the worker and child-process evidence before retrying."
        return row

    def events(self, job_id, after=0):
        if type(after) is not int or after < 0:
            raise ValueError("Event sequence must be a nonnegative integer")
        path = self._directory(job_id) / "events.jsonl"
        if not path.exists():
            return []
        rows = []
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    # An append in progress is retried by the next poll, never repaired.
                    break
                if row["sequence"] > after:
                    rows.append(row)
                    if len(rows) >= 500:
                        break
        return rows

    def get_log(self, job_id, *, source="diagnostics", after=0, limit=16384):
        """Read bounded, complete log lines; never reveal a partial secret value."""
        from toolchains.diagnostics import redact_text
        if source not in {"diagnostics", "worker"}:
            raise ValueError("Unknown job log source")
        if type(after) is not int or after < 0 or type(limit) is not int or not 256 <= limit <= 65536:
            raise ValueError("Choose a nonnegative log cursor and a limit from 256 through 65536")
        directory = self._directory(job_id)
        if directory.resolve() != directory.absolute():
            raise ValueError("Linked job directories cannot be read")
        path = directory / (source + ".log")
        result = {"source": source, "after": after, "next_after": after,
                  "text": "", "has_more": False, "available": False}
        if not path.exists():
            return result
        if path.is_symlink() or path.resolve() != path.absolute() or not path.is_file():
            raise ValueError("Linked or non-file job logs cannot be read")
        terminal = self.get_job(job_id, include_result=False)["status"] in TERMINAL
        with path.open("rb") as stream:
            size = os.fstat(stream.fileno()).st_size
            if after > size:
                # The UI can restart its own cursor after a log was replaced.
                result.update(next_after=0, has_more=bool(size), available=True, reset=True)
                return result
            stream.seek(max(0, after - 1))
            partial = after > 0 and stream.read(1) != b"\n"
            stream.seek(after)
            chunks = []
            remaining = limit
            while remaining > 0:
                start = stream.tell()
                raw = stream.readline(remaining + 1)
                if not raw:
                    break
                if partial or len(raw) > remaining:
                    if chunks:
                        stream.seek(start)
                        break
                    chunks.append("[A partial or oversized log line was omitted; continuing at the next safe boundary.]\n")
                    break
                if not raw.endswith(b"\n") and not terminal:
                    # A writer can still append a credential to this line.
                    stream.seek(start)
                    break
                chunks.append(redact_text(raw.decode("utf-8", errors="replace")))
                remaining -= len(raw)
            result.update(available=True, next_after=stream.tell(), text="".join(chunks),
                          has_more=stream.tell() < size)
        return result

    def submit_run(self, request):
        return self._submit("run", validate_run_request(request))

    def submit_maintenance(self, action, profile="core"):
        if action not in {"check", "install", "clear"} or profile not in {"core", "native", "upstream", "ui", "all"}:
            raise ValueError("Unknown dependency action or profile")
        if profile == "all" and action == "clear":
            raise ValueError("Select one dependency profile to clear; All dependencies supports check and install only")
        return self._submit("maintenance", {"action": action, "profile": profile})

    def _submit(self, kind, request):
        with ResourceLock(self.state_dir / "locks" / "job-admission.lock", timeout_s=2):
            fingerprint = hashlib.sha256(json.dumps({k: v for k, v in request.items() if k != "request_key"}, sort_keys=True).encode()).hexdigest()
            request_key = request.get("request_key")
            index_file = None
            if request_key:
                index_dir = self.state_dir / "job-requests"
                index_dir.mkdir(exist_ok=True)
                index_file = index_dir / (hashlib.sha256(request_key.encode()).hexdigest() + ".json")
                if index_file.exists():
                    previous = json.loads(index_file.read_text())
                    if previous["fingerprint"] != fingerprint:
                        raise ValueError("The request key was already used for different inputs")
                    return self.get_job(previous["id"])
            active = [row for row in self.list_jobs() if row["status"] in ACTIVE or row.get("reconciliation_required")]
            changing = kind == "maintenance" and request["action"] != "check"
            if (changing and active) or any(row["kind"] == "maintenance" and row.get("request", {}).get("action") != "check" for row in active):
                raise RuntimeError("Dependency changes require an idle framework. Wait for active jobs to finish.")
            job_id = uuid.uuid4().hex
            directory = self.jobs_dir / job_id
            directory.mkdir()
            snapshot = {"id": job_id, "kind": kind, "status": "QUEUED", "phase": "queued",
                        "created_at": utc_now(), "request": request, "request_fingerprint": fingerprint,
                        "progress": {"current": 0, "total": None, "unit": "operation", "indeterminate": True},
                        "stages": [], "error": None, "worker_pid": None,
                        "hardware_verified": False, "recovery_policy": {"reconnect_only": True, "reconnect_attempts": request.get("reconnect_attempts", 3), "automatic_reset": False, "automatic_reflash": False}}
            write_json(directory / "state.json", snapshot)
            if index_file:
                write_json(index_file, {"id": job_id, "fingerprint": fingerprint})
            if self.launch_workers:
                log = (directory / "worker.log").open("ab", buffering=0)
                options = {"cwd": str(self.project_dir), "stdin": subprocess.DEVNULL,
                           "stdout": log, "stderr": subprocess.STDOUT, "close_fds": True,
                           "env": {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUNBUFFERED": "1"}}
                if os.name == "nt":
                    options["creationflags"] = background_creation_flags(new_process_group=True, detached=True)
                else:
                    options["start_new_session"] = True
                command = [sys.executable, "-B", "-m", "web_console.job_worker", "--project-dir", str(self.project_dir),
                           "--state-dir", str(self.state_dir), "--job-id", job_id]
                options.update(background_python_options(command, env=options["env"]))
                try:
                    process = subprocess.Popen(command, **options)
                    snapshot["worker_pid"] = process.pid
                    # Worker owns state after launch; never overwrite its first update.
                    write_json(directory / "worker.json", {"pid": process.pid, "started_at": utc_now()})
                    threading.Thread(target=self._reap, args=(process, directory), daemon=True).start()
                except OSError as error:
                    snapshot.update(status="ERROR", error=str(error), phase="launch", finished_at=utc_now())
                    write_json(directory / "state.json", snapshot)
                finally:
                    log.close()
            return self.get_job(job_id)

    @staticmethod
    def _reap(process, directory):
        process.wait()
        path = directory / "state.json"
        try:
            state = read_job_state(path)
            if state["status"] in ACTIVE:
                state.update(status="UNKNOWN", phase="interrupted", finished_at=utc_now(),
                             reconciliation_required=True,
                             error="The worker exited without a terminal record. Inspect child-process evidence before retrying.")
                write_json(path, state)
        except (OSError, ValueError):
            # Do not replace an unreadable evidence record with a guessed result.
            pass

    def cancel(self, job_id):
        directory = self._directory(job_id)
        row = self.get_job(job_id)
        if row["status"] in TERMINAL:
            return {"id": job_id, "status": row["status"], "requested": False, "acknowledged": True}
        (directory / "cancel.request").touch(exist_ok=True)
        # Only the worker can acknowledge that a safe execution boundary was reached.
        return {"id": job_id, "status": "CANCELLATION_REQUESTED", "requested": True, "acknowledged": False}
