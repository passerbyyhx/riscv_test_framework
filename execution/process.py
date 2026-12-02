"""Stream child output while enforcing wall limits and process-tree cleanup."""
from __future__ import annotations

import codecs
from collections import deque
import errno
import math
import os
from pathlib import Path
import queue
import signal
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from typing import Callable, Mapping, Sequence

from common.subprocesses import background_creation_flags, background_python_options


@dataclass(frozen=True)
class ProcessResult:
    returncode: int | None
    elapsed_s: float
    timed_out: bool = False
    cancelled: bool = False
    output: str = ""


class ProcessCleanupError(RuntimeError):
    """A process owner cannot prove that its dependent commands have stopped."""


def _signal_group(pgid: int, signum: int) -> bool:
    """Send a signal and report whether the group could still exist."""
    try:
        os.killpg(pgid, signum)
    except ProcessLookupError:
        return False
    except OSError as error:
        if sys.platform != "darwin":
            raise
        if error.errno != errno.EPERM:
            raise ProcessCleanupError(f"Cannot confirm signal {signum} for process group {pgid}") from error
        # XNU excludes zombies from group signals. EPERM cannot distinguish
        # an all-zombie group from live members we cannot signal.
    return True


def _darwin_group_only_zombies(pgid: int) -> bool:
    try:
        result = subprocess.run(["/bin/ps", "-ax", "-o", "pgid=", "-o", "state="],
                                stdin=subprocess.DEVNULL, capture_output=True, encoding="ascii",
                                check=True, timeout=1)
        if result.stderr:
            raise ValueError("ps returned diagnostics")
        states = []
        for line in result.stdout.splitlines():
            group, state = line.split()
            if int(group) == pgid:
                states.append(state)
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        raise ProcessCleanupError(f"Cannot inspect process group {pgid}") from error
    # A missing row is not positive evidence while the kernel still reports
    # a group. The next signal-0 probe can confirm that it disappeared.
    return bool(states) and all(state.startswith("Z") for state in states)


def _wait_for_darwin_group_exit(pgid: int) -> None:
    deadline = time.monotonic() + 2
    while _signal_group(pgid, 0):
        if _darwin_group_only_zombies(pgid):
            return
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise ProcessCleanupError(f"Termination of process group {pgid} could not be confirmed")
        time.sleep(min(0.05, remaining))


def _terminate(process: subprocess.Popen, *, interrupt_before_terminate=False,
               interrupt_grace_s=5.0) -> None:
    """Stop the owned process group, including children that retain stdout."""
    verify_group = False
    if os.name == "nt":
        completed = subprocess.run(
            ["taskkill", "/PID", str(process.pid), "/T", "/F"],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, timeout=10, check=False,
            creationflags=background_creation_flags(),
        )
        if completed.returncode:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=10)
            raise ProcessCleanupError('taskkill could not confirm termination of the owned process tree')
    else:
        # A cooperating supervisor may own children in separate sessions. Give
        # its KeyboardInterrupt handler a chance to stop those children first.
        # The caller must independently verify that supervisor's cleanup journal.
        if interrupt_before_terminate and process.poll() is None:
            try:
                os.kill(process.pid, signal.SIGINT)
            except ProcessLookupError:
                pass
            try:
                process.wait(timeout=interrupt_grace_s)
            except subprocess.TimeoutExpired:
                pass
        group_may_exist = _signal_group(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=1)
        except subprocess.TimeoutExpired:
            pass
        # The group can outlive its initial leader. Signal it unless Darwin
        # already confirmed that the PGID no longer exists.
        if group_may_exist or sys.platform != "darwin":
            verify_group = _signal_group(process.pid, signal.SIGKILL) and sys.platform == "darwin"
    process.wait(timeout=10)
    if verify_group:
        _wait_for_darwin_group_exit(process.pid)


def run_command(argv: Sequence[str], *, cwd=None, env: Mapping[str, str] | None = None,
                timeout: float | None = None, log_path=None, emit: Callable | None = None,
                cancel_path=None, interrupt_before_terminate=False,
                interrupt_grace_s=5.0, stdin_path=None, stderr_path=None,
                inherit_env=True) -> ProcessResult:
    """Run an argument vector without a shell and retain a bounded output tail.

    ``env`` overlays the inherited environment without changing the caller, unless
    ``inherit_env`` is false. Optional file-backed stdin/stderr preserve structured
    stdout protocols without buffering program input or diagnostics in memory.
    Full combined stdout/stderr is written to ``log_path`` when provided.
    No percentage is inferred from output volume. Cancellation is an observed
    local process outcome; remote callers must separately reconcile their job.
    """
    if not isinstance(argv, (list, tuple)) or not argv or not argv[0]:
        raise ValueError("Command must be a nonempty argument list")
    if any(not isinstance(arg, str) or "\0" in arg for arg in argv):
        raise ValueError("Command arguments must be strings without NUL bytes")
    if timeout is not None and (not math.isfinite(timeout) or timeout <= 0):
        raise ValueError("Process timeout must be a positive finite number")
    if not math.isfinite(interrupt_grace_s) or interrupt_grace_s <= 0:
        raise ValueError('Interrupt grace period must be a positive finite number')
    overrides = dict(env or {})
    if any(not isinstance(k, str) or not isinstance(v, str) or "\0" in k + v or "=" in k for k, v in overrides.items()):
        raise ValueError("Environment overrides must contain valid string pairs")
    started = time.monotonic()
    cancel = Path(cancel_path) if cancel_path is not None else None
    if cancel is not None and cancel.exists():
        return ProcessResult(None, time.monotonic() - started, cancelled=True)
    log = None
    if log_path is not None:
        path = Path(log_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        log = path.open("wb")
    process = None
    input_stream = error_stream = None
    stopped = threading.Event()
    output_queue: queue.Queue[bytes | None] = queue.Queue(maxsize=256)
    decoder = codecs.getincrementaldecoder("utf-8")("replace")
    tail_chunks = deque()
    tail_size = 0

    def append_tail(text):
        nonlocal tail_size
        if text:
            tail_chunks.append(text)
            tail_size += len(text)
        while tail_size > 1_048_576:
            excess = tail_size - 1_048_576
            oldest = tail_chunks.popleft()
            if len(oldest) > excess:
                tail_chunks.appendleft(oldest[excess:])
                tail_size -= excess
            else:
                tail_size -= len(oldest)
    timed_out = cancelled = False

    def terminate_owned():
        try:
            _terminate(process, interrupt_before_terminate=interrupt_before_terminate,
                       interrupt_grace_s=interrupt_grace_s)
        except (OSError, subprocess.TimeoutExpired) as error:
            # Callers must never record a failed stop as confirmed cleanup just
            # because the OS failed with a different exception class.
            raise ProcessCleanupError('Owned process tree termination could not be confirmed') from error

    try:
        if stdin_path is not None:
            input_stream = Path(stdin_path).open('rb')
        if stderr_path is not None:
            error_stream = Path(stderr_path).open('wb')
        process = subprocess.Popen(
            list(argv), cwd=cwd, **background_python_options(argv, env={**(os.environ if inherit_env else {}), **overrides}),
            stdin=input_stream if input_stream is not None else subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=error_stream if error_stream is not None else subprocess.STDOUT,
            start_new_session=os.name != "nt",
            creationflags=background_creation_flags(new_process_group=True),
        )
        if emit:
            emit("process_started", phase="execution", pid=process.pid)

        def read_output():
            try:
                while not stopped.is_set():
                    data = os.read(process.stdout.fileno(), 4096)
                    if not data:
                        break
                    while not stopped.is_set():
                        try:
                            output_queue.put(data, timeout=0.1)
                            break
                        except queue.Full:
                            continue
            except (OSError, ValueError):
                pass
            finally:
                while not stopped.is_set():
                    try:
                        output_queue.put(None, timeout=0.1)
                        break
                    except queue.Full:
                        continue

        reader = threading.Thread(target=read_output, name="riscv-process-output", daemon=True)
        reader.start()
        eof = False
        exited_at = None
        while not eof or process.poll() is None:
            elapsed = time.monotonic() - started
            if not timed_out and not cancelled:
                timed_out = timeout is not None and elapsed >= timeout
                cancelled = cancel is not None and cancel.exists()
                if timed_out or cancelled:
                    terminate_owned()
            try:
                data = output_queue.get(timeout=0.05)
                if data is None:
                    eof = True
                else:
                    if log:
                        log.write(data)
                        log.flush()
                    chunk = decoder.decode(data)
                    append_tail(chunk)
                    if emit and chunk:
                        emit("log", phase="execution", text=chunk)
            except queue.Empty:
                pass
            if process.poll() is not None:
                exited_at = exited_at or time.monotonic()
                if not eof and time.monotonic() - exited_at > 1:
                    # An orphaned child must not hold the output reader forever.
                    terminate_owned()
                    if time.monotonic() - exited_at > 2:
                        raise RuntimeError("Child output remained open after process-tree termination")
        append_tail(decoder.decode(b"", final=True))
        tail = "".join(tail_chunks)
        result = ProcessResult(process.wait(), time.monotonic() - started, timed_out, cancelled, tail)
        if emit:
            emit("process_finished", phase="execution", returncode=result.returncode,
                 elapsed_s=result.elapsed_s, timed_out=timed_out, cancelled=cancelled)
        return result
    except ProcessCleanupError:
        raise
    except BaseException:
        if process is not None:
            terminate_owned()
        raise
    finally:
        stopped.set()
        if process is not None and process.stdout is not None:
            process.stdout.close()
        if log is not None:
            log.close()
        if input_stream is not None:
            input_stream.close()
        if error_stream is not None:
            error_stream.close()
