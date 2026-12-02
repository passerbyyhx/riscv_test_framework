"""Complete, redacted subprocess evidence scoped to a maintenance operation."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import uuid


_destination = ContextVar("toolchain_diagnostic_destination", default=None)
_CREDENTIAL = r"(?:[A-Za-z0-9_-]*(?:password|passwd|token|secret|api[_-]?key|authorization|credential)[A-Za-z0-9_-]*)"


def redact(value):
    text = str(value)
    text = re.sub(r"(?i)(\b[a-z][a-z0-9+.-]*://)[^\s/@]+(?::[^\s/@]*)?@", r"\1[REDACTED]@", text)
    quoted = r'''(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')'''
    # Handle complete auth payloads before generic assignment redaction can
    # remove only the scheme and strand its credential in the text.
    text = re.sub(r"(?i)(\b(?:Bearer|Basic)\s+)[A-Za-z0-9._~+/=-]+", r"\1[REDACTED]", text)
    # subprocess exception strings use a Python list repr, where whitespace
    # flag parsing alone cannot match '--token', 'credential with spaces'.
    text = re.sub(r"(?i)([\"']--?" + _CREDENTIAL + r"[\"']\s*,\s*)" + quoted,
                  r"\1'[REDACTED]'", text)
    text = re.sub(r"(?i)(\b" + _CREDENTIAL + r"\b[\"']?\s*[:=]\s*)(?:" + quoted + r"|[^\s\"'&,;]+)", r"\1[REDACTED]", text)
    text = re.sub(r"(?i)((?<![\w-])--?" + _CREDENTIAL + r"\s+)(?:" + quoted + r"|\S+)", r"\1[REDACTED]", text)
    for key, secret in os.environ.items():
        if re.search(_CREDENTIAL, key, re.I) and secret:
            text = text.replace(secret, "[REDACTED]")
    return text


def redact_text(text: str) -> str:
    """Redact complete text before persisting or exposing diagnostic evidence."""
    return redact(text)


def redact_value(value):
    """Redact structured evidence before encoding it, preserving JSON types."""
    if isinstance(value, dict):
        return {str(key): ("[REDACTED]" if re.search(_CREDENTIAL, str(key), re.I)
                           else redact_value(item)) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        if all(isinstance(item, str) for item in value):
            return redact_argv(value)
        return [redact_value(item) for item in value]
    if isinstance(value, str):
        return redact_text(value)
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return redact_text(str(value))


def redact_argv(argv):
    result, hide_next = [], False
    for argument in argv:
        argument = str(argument)
        result.append("[REDACTED]" if hide_next else redact(argument))
        hide_next = bool(re.fullmatch(r"--?" + _CREDENTIAL, argument, re.I))
    return result


def record_subprocess(argv, *, stdout="", stderr="", returncode=None, timeout=False, error=None, cwd=None):
    destination = _destination.get()
    if destination is None:
        return
    process = uuid.uuid4().hex
    item = {"kind": "subprocess", "process": process,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "returncode": returncode, "timeout": bool(timeout)}
    with destination.open("a", encoding="utf-8") as output:
        output.write(json.dumps(item, ensure_ascii=False) + "\n")
        sequence = 0
        def field(name, value, index=None):
            nonlocal sequence
            # Redact the complete value before splitting: credentials may span
            # any future page boundary. 128 code points also bound escaped
            # control characters to <1 KiB per persisted UTF-8 JSONL record.
            value = redact(value)
            for start in range(0, max(1, len(value)), 128):
                record = {"kind": "subprocess_field", "process": process,
                          "field": name, "sequence": sequence, "text": value[start:start + 128]}
                if index is not None:
                    record["index"] = index
                output.write(json.dumps(record, ensure_ascii=False) + "\n")
                sequence += 1
        for index, argument in enumerate(redact_argv(argv)):
            field("argv", argument, index)
        if cwd is not None:
            field("cwd", str(cwd))
        if error:
            field("error", str(error))
        # subprocess.run captures these streams separately. Preserve each
        # stream's exact order; no cross-stream timestamp order is inferred.
        field("stdout", stdout)
        field("stderr", stderr)


@contextmanager
def diagnostic_logs(directory):
    """Use an internally selected maintenance directory, with a fixed log filename.

    Callers select this directory from their own maintenance storage; no API
    request path is accepted here. Nested and concurrent contexts stay isolated.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / "diagnostics.log"
    if destination.is_symlink():
        raise ValueError("The diagnostic log must not be a symbolic link")
    destination.touch(exist_ok=True)
    token = _destination.set(destination)
    try:
        yield destination
    finally:
        _destination.reset(token)
