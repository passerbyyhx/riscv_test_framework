"""Append-only events persisted before any console or future SSE publication."""
from datetime import datetime, timezone
from pathlib import Path
import json
import os
import threading
from common.version import EVENT_SCHEMA_VERSION

class EventStore:
    def __init__(self, path, run_id, attempt_id, subscriber=None):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.run_id, self.attempt_id = run_id, attempt_id
        self.subscriber = subscriber
        self.subscriber_error = None
        self._lock = threading.Lock()
        self._sequence = max((row["sequence"] for row in self.replay()), default=0)

    def emit(self, kind, phase="execution", **payload):
        reserved = {"schema_version", "run_id", "attempt_id", "sequence", "timestamp", "kind", "phase"}
        if reserved.intersection(payload):
            raise ValueError("Event payload overrides a reserved field")
        with self._lock:
            self._sequence += 1
            event = {"schema_version": EVENT_SCHEMA_VERSION, "run_id": self.run_id, "attempt_id": self.attempt_id,
                     "sequence": self._sequence, "timestamp": datetime.now(timezone.utc).isoformat(), "kind": kind, "phase": phase, **payload}
            encoded = json.dumps(event, ensure_ascii=True, allow_nan=False)
            with self.path.open("a", encoding="utf-8") as stream:
                stream.write(encoded + "\n")
                stream.flush()
                os.fsync(stream.fileno())
            if self.subscriber:
                try:
                    self.subscriber(event)
                except Exception as error:
                    # A broken console/UI consumer must not interrupt the worker.
                    self.subscriber_error = f"{type(error).__name__}: {error}"
                    self.subscriber = None
            return event

    def replay(self, after=0):
        if self.path.exists():
            with self.path.open(encoding="utf-8") as stream:
                for line in stream:
                    try:
                        event = json.loads(line)
                    except json.JSONDecodeError:
                        raise ValueError("Event log contains an incomplete record; no automatic replay repair")
                    if event["sequence"] > after:
                        yield event
