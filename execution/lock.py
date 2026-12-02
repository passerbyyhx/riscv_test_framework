"""Process-safe local ownership with explicit, inspectable stale-lock handling."""
from __future__ import annotations

import json
import os
from pathlib import Path
import socket
import time
import uuid


class LockBusy(RuntimeError):
    """The resource is already owned or needs manual stale-owner reconciliation."""


class ResourceLock:
    """Own a lock file atomically; never guess that an old owner is dead.

    Lock files deliberately survive an unclean process death. Inspect the PID,
    host, token, and dependent hardware/build state before an operator removes
    a stale file. PID age alone is not sufficient evidence of safe recovery.
    """
    def __init__(self, path, metadata=None, *, timeout_s=0):
        self.path = Path(path)
        self.metadata = dict(metadata or {})
        self.timeout_s = float(timeout_s)
        if self.timeout_s < 0:
            raise ValueError("Lock wait timeout cannot be negative")
        self.token = uuid.uuid4().hex
        self.acquired = False
        self.retained = False

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        deadline = time.monotonic() + self.timeout_s
        record = {"schema_version": "1.0", "token": self.token, "pid": os.getpid(),
                  "host": socket.gethostname(), "created_unix_s": time.time(),
                  "metadata": self.metadata}
        while True:
            try:
                fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                break
            except FileExistsError as exc:
                if time.monotonic() >= deadline:
                    raise LockBusy(f"Resource lock is held: {self.path}") from exc
                time.sleep(min(0.05, max(0, deadline - time.monotonic())))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(record, handle, sort_keys=True)
                handle.flush()
                os.fsync(handle.fileno())
            self.acquired = True
        except BaseException:
            self.path.unlink(missing_ok=True)
            raise
        return self

    def retain(self, reason):
        """Keep ownership evidence until an operator reconciles an uncertain child."""
        if not self.acquired:
            raise RuntimeError('Cannot retain a lock that is not acquired')
        self.retained = True
        record = json.loads(self.path.read_text(encoding='utf-8'))
        if record.get('token') != self.token:
            raise RuntimeError(f'Lock ownership changed: {self.path}')
        record['reconciliation_required'] = str(reason)
        temporary = self.path.with_name(self.path.name + '.pending-' + self.token)
        with temporary.open('x', encoding='utf-8') as handle:
            json.dump(record, handle, sort_keys=True)
            handle.flush()
            os.fsync(handle.fileno())
        temporary.replace(self.path)

    def __exit__(self, *exc):
        if self.retained:
            return
        if self.acquired:
            try:
                record = json.loads(self.path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as error:
                raise RuntimeError(f"Cannot verify lock ownership: {self.path}") from error
            if record.get("token") != self.token:
                raise RuntimeError(f"Lock ownership changed: {self.path}")
            self.path.unlink()
            self.acquired = False
