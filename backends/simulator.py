"""External simulator protocol with independent expected-value verification."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import shutil
import struct
from typing import Any

from common.version import BUNDLE_SCHEMA_VERSION
from common.models import BackendResult, RunContext, RunPlan
from execution.cache import sha256_file
from execution.placement import command_for, operational_status, map_workspace_path
from execution.process import run_command


def _json_bytes(value) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")


def _exact(expected, actual) -> bool:
    if type(expected) is not type(actual):
        return False
    if isinstance(expected, dict):
        return expected.keys() == actual.keys() and all(_exact(value, actual[key]) for key, value in expected.items())
    if isinstance(expected, list):
        return len(expected) == len(actual) and all(_exact(left, right) for left, right in zip(expected, actual))
    return expected == actual


def compare_observation(expected: Any, actual: Any) -> bool:
    """Compare independent expected data using an explicit, bounded policy.

    Raw JSON means type-preserving exact equality. Comparator dictionaries use
    ``kind`` and are never evaluated as code. Masks and allowed alternatives
    belong to the independent test definition, never to the DUT response.
    """
    if not isinstance(expected, dict) or "kind" not in expected:
        return _exact(expected, actual)
    kind = expected["kind"]
    if kind == "exact" and set(expected) == {"kind", "value"}:
        return _exact(expected["value"], actual)
    if kind == "masked" and set(expected) == {"kind", "value", "mask"}:
        if type(expected["mask"]) is not int or type(expected["value"]) is not int or expected["mask"] < 0 or expected["value"] < 0:
            raise ValueError("Masked comparisons require nonnegative integer masks and values")
        return type(actual) is int and actual >= 0 and (expected["value"] & expected["mask"]) == (actual & expected["mask"])
    if kind == "one_of" and set(expected) == {"kind", "values"}:
        values = expected["values"]
        if not isinstance(values, list) or not values:
            raise ValueError("Alternative comparison values must be a nonempty list")
        return any(_exact(value, actual) for value in values)
    raise ValueError("Invalid expected-value comparison policy")


def _elf_metadata(data: bytes) -> dict:
    if len(data) < 16 or data[:4] != b"\x7fELF" or data[6] != 1:
        raise ValueError("Image is not a supported ELF file")
    elf_class, byte_order = data[4], data[5]
    if elf_class not in (1, 2) or byte_order not in (1, 2):
        raise ValueError("ELF class or byte order is unsupported")
    endian = "<" if byte_order == 1 else ">"
    header_format = endian + ("HHIIIIIHHHHHH" if elf_class == 1 else "HHIQQQIHHHHHH")
    header_size = struct.calcsize(header_format)
    if len(data) < 16 + header_size:
        raise ValueError("ELF header is truncated")
    header = struct.unpack_from(header_format, data, 16)
    kind, machine, version, entry, phoff, _, flags, ehsize, phentsize, phnum, *_ = header
    if machine != 243 or version != 1 or kind not in (2, 3):
        raise ValueError("Image must be a RISC-V executable or shared-object ELF")
    expected_phsize = 32 if elf_class == 1 else 56
    if phnum == 0 or phnum == 65535 or phentsize < expected_phsize or phoff + phentsize * phnum > len(data):
        raise ValueError("ELF program-header table is missing, truncated, or unsupported")
    segments = []
    for index in range(phnum):
        offset = phoff + phentsize * index
        if elf_class == 1:
            ptype, file_offset, virtual, physical, filesz, memsz, permissions, alignment = struct.unpack_from(endian + "IIIIIIII", data, offset)
        else:
            ptype, permissions, file_offset, virtual, physical, filesz, memsz, alignment = struct.unpack_from(endian + "IIQQQQQQ", data, offset)
        if ptype != 1:
            continue
        if filesz > memsz or file_offset + filesz > len(data):
            raise ValueError("ELF load segment exceeds its image or memory size")
        segments.append({"offset": file_offset, "virtual_address": virtual, "physical_address": physical,
                         "file_size": filesz, "memory_size": memsz, "flags": permissions, "alignment": alignment})
    if not segments:
        raise ValueError("ELF image has no loadable segments")
    return {"format": "ELF", "machine": "RISC-V", "xlen": 32 if elf_class == 1 else 64,
            "endianness": "little" if byte_order == 1 else "big", "entry_point": entry,
            "elf_type": kind, "flags": flags, "segments": segments}


def export_bundle(elf_path, output_dir, *, target: dict, case_ids: list[str], oracle: dict,
                  termination: dict, source_ids: list[str] | None = None) -> Path:
    """Export a portable image plus load metadata and explicit origin contracts.

    This operation exports an already-built image; it does not certify that the
    image obeys the declared target's boot, ABI, linker, or termination contract.
    Include those contracts in ``target``, ``oracle``, and ``termination``.
    """
    image = Path(elf_path).read_bytes()
    metadata = _elf_metadata(image)
    if target.get("xlen", metadata["xlen"]) != metadata["xlen"]:
        raise ValueError("ELF class does not match the declared target XLEN")
    if not case_ids or len(set(case_ids)) != len(case_ids) or not all(isinstance(x, str) and x for x in case_ids):
        raise ValueError("Bundle case IDs must be unique nonempty strings")
    if not oracle or not termination:
        raise ValueError("Bundle requires explicit oracle and termination contracts")
    manifest = {"schema_version": BUNDLE_SCHEMA_VERSION, "case_ids": case_ids, "source_ids": source_ids or [],
                "target": target, "oracle": oracle, "termination": termination,
                "image": {**metadata, "path": "image.elf", "sha256": hashlib.sha256(image).hexdigest(), "bytes": len(image)}}
    manifest["bundle_id"] = hashlib.sha256(_json_bytes(manifest)).hexdigest()
    encoded = _json_bytes(manifest)
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=False)
    try:
        (output / "image.elf").write_bytes(image)
        path = output / "bundle.json"
        path.write_bytes(encoded)
        return path
    except BaseException:
        shutil.rmtree(output)
        raise


def validate_bundle(path) -> dict:
    """Verify a bundle manifest and image before sending it to a DUT."""
    path = Path(path).resolve()
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest.get("schema_version") != BUNDLE_SCHEMA_VERSION:
        raise ValueError("Unsupported simulator bundle schema")
    claimed = manifest.get("bundle_id")
    payload = {k: v for k, v in manifest.items() if k != "bundle_id"}
    if hashlib.sha256(_json_bytes(payload)).hexdigest() != claimed:
        raise ValueError("Simulator bundle identity does not match its content")
    image_meta = manifest["image"]
    image_path = path.parent / image_meta["path"]
    if not image_path.resolve().is_relative_to(path.parent) or image_path.is_symlink():
        raise ValueError("Simulator image escapes the bundle directory")
    data = image_path.read_bytes()
    if hashlib.sha256(data).hexdigest() != image_meta["sha256"] or len(data) != image_meta["bytes"]:
        raise ValueError("Simulator bundle image hash or size mismatch")
    parsed = _elf_metadata(data)
    if any(image_meta.get(key) != value for key, value in parsed.items()):
        raise ValueError("Simulator bundle load metadata differs from the ELF")
    return manifest


def first_trace_divergence(reference: list[dict], dut: list[dict]) -> dict | None:
    """Find the first mismatch in reference order using per-hart/slot identity.

    Cross-hart interleaving is not compared. Missing fields are unavailable,
    never zero. Each reference valid field can use the comparison policies
    accepted by ``compare_observation``. Callers must establish that both
    traces describe the same ordering domain and asynchronous input policy.
    """
    def index_trace(events):
        indexed = {}
        for event in events:
            identity = tuple(event[name] for name in ("hart", "sequence", "slot"))
            if any(type(v) is not int or v < 0 for v in identity) or identity in indexed:
                raise ValueError("Trace identity must contain unique nonnegative hart, sequence, and slot values")
            fields = event.get("valid_fields")
            if not isinstance(fields, list) or not all(isinstance(field, str) for field in fields) or len(set(fields)) != len(fields):
                raise ValueError("Trace valid_fields must be unique field names")
            if any(field not in event for field in fields):
                raise ValueError("A valid trace field is absent from its event")
            indexed[identity] = event
        return indexed
    expected_events, actual_events = index_trace(reference), index_trace(dut)
    for identity, expected in expected_events.items():
        actual = actual_events.get(identity)
        if actual is None:
            return {"reason": "identity_mismatch", "identity": list(identity), "expected": expected, "actual": None}
        for field in expected["valid_fields"]:
            if field not in actual["valid_fields"]:
                return {"reason": "missing_valid_field", "identity": list(identity), "field": field}
            if not compare_observation(expected[field], actual[field]):
                return {"reason": "value_mismatch", "identity": list(identity), "field": field,
                        "expected": expected[field], "actual": actual[field]}
    extras = actual_events.keys() - expected_events.keys()
    if extras:
        return {"reason": "unexpected_event", "identity": list(sorted(extras)[0])}
    return None


def _reject_json_constant(value):
    raise ValueError(f"Invalid JSON number: {value}")


def _finite_json_float(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"Invalid JSON number: {value}")
    return number


class Backend:
    """Run a configured simulator and check each declared case independently."""
    CONFIG_FIELDS = {"command", "cwd", "env", "timeout_s", "execution", "bundle", "max_result_bytes"}
    OPTION_FIELDS = {"provider_options", "timeout_s", "seed", "instruction_limit", "cycle_limit"}

    def planning_inputs(self, target, items, options):
        inputs = {}
        if target.config.get('bundle'):
            path = Path(target.config['bundle']).resolve()
            bundle = validate_bundle(path)
            inputs[str(path)] = sha256_file(path)
            image = (path.parent / bundle['image']['path']).resolve()
            inputs[str(image)] = sha256_file(image)
        if (target.config.get('execution') or {}).get('kind', 'native') == 'native':
            for argument in target.config.get('command', []):
                if '{' not in argument and Path(argument).is_absolute() and Path(argument).is_file():
                    path = Path(argument).resolve()
                    inputs[str(path)] = sha256_file(path)
        return inputs

    def execute(self, plan: RunPlan, context: RunContext) -> BackendResult:
        config = dict(plan.target.config)
        unknown = set(config) - self.CONFIG_FIELDS
        unknown_options = set(plan.options) - self.OPTION_FIELDS
        if unknown or unknown_options:
            raise ValueError(f"Unknown simulator settings: {sorted(unknown | unknown_options)}")
        command = config.get("command")
        if not isinstance(command, list) or not command or not all(isinstance(x, str) for x in command):
            raise ValueError("Simulator command must be an argument list")
        if not any("{request}" in x for x in command) or not any("{result}" in x for x in command):
            raise ValueError("Simulator command requires {request} and {result} placeholders")
        if not plan.items:
            return BackendResult("NO_TESTS", {"unit": "case", "requested": 0, "executed": 0})
        if len({item.id for item in plan.items}) != len(plan.items):
            raise ValueError("Simulator plan contains duplicate case IDs")
        if any("expected" not in item.metadata for item in plan.items):
            raise ValueError("Simulator cases require independent expected observations")
        for item in plan.items:
            # Validate the comparator before executing any DUT command.
            compare_observation(item.metadata["expected"], None)
        for field in ("instruction_limit", "cycle_limit"):
            if field in plan.options and (type(plan.options[field]) is not int or plan.options[field] <= 0):
                raise ValueError(f"{field} must be a positive integer")
        if "seed" in plan.options and type(plan.options["seed"]) is not int:
            raise ValueError("Simulator seed must be an integer")
        max_bytes = config.get("max_result_bytes", 16 * 1024 * 1024)
        if type(max_bytes) is not int or max_bytes <= 0:
            raise ValueError("max_result_bytes must be a positive integer")
        context.run_dir.mkdir(parents=True, exist_ok=True)
        request_path = context.run_dir / "simulator-request.json"
        result_path = context.run_dir / "simulator-result.json"
        if request_path.exists() or result_path.exists():
            raise ValueError("Simulator attempt files already exist; create a new attempt")
        request = {"schema_version": "1.0", "run_id": context.run_id, "attempt_id": context.attempt_id,
                   "plan_id": plan.plan_id, "target_id": plan.target.id,
                   "target_capabilities": plan.target.capabilities,
                   "limits": {key: plan.options[key] for key in ("instruction_limit", "cycle_limit") if key in plan.options},
                   "seed": plan.options.get("seed"), "reset_policy": "fresh-process-per-attempt",
                   "measurement_mode": "architectural-observation",
                   "cases": [{"id": item.id, "source_sha256": item.source_sha256,
                              "input": item.metadata.get("input"), "requirements": list(item.requirements)} for item in plan.items]}
        if config.get("bundle"):
            bundle_path = Path(config["bundle"]).resolve()
            bundle = validate_bundle(bundle_path)
            if set(bundle["case_ids"]) != {item.id for item in plan.items}:
                raise ValueError("Bundle case identities differ from the selected plan")
            request["bundle"] = {"path": map_workspace_path(config.get("execution"), bundle_path), "bundle_id": bundle["bundle_id"], "sha256": sha256_file(bundle_path)}
        request_path.write_bytes(_json_bytes(request))
        request_hash = sha256_file(request_path)
        argv = [arg.replace("{request}", str(request_path.resolve())).replace("{result}", str(result_path.resolve())) for arg in command]
        placement = command_for(config.get("execution"), argv, cwd=config.get("cwd"), env=config.get("env"))
        process = run_command(placement.argv, cwd=placement.cwd, env=placement.env,
                              timeout=plan.options.get("timeout_s", config.get("timeout_s", 300)),
                              log_path=context.run_dir / "simulator.log", emit=context.emit,
                              cancel_path=context.cancel_path)
        artifacts = [{"path": str(request_path), "sha256": request_hash, "kind": "simulator-request"}]
        log_path = context.run_dir / "simulator.log"
        if log_path.is_file():
            artifacts.append({"path": str(log_path), "sha256": sha256_file(log_path), "kind": "process-log"})
        status = operational_status(placement, process)
        details = {"returncode": process.returncode, "elapsed_s": process.elapsed_s,
                   "execution_provider": placement.kind, "raw_response_trusted": False}
        if status != "COMPLETED":
            if status == "UNKNOWN":
                details["reason"] = "Remote completion is uncertain; reconcile the remote job before retrying"
            return BackendResult(status, {"unit": "case", "requested": len(plan.items), "executed": 0}, artifacts=artifacts, details=details)
        try:
            if sha256_file(request_path) != request_hash:
                raise ValueError("Simulator changed its immutable request document")
            if result_path.is_symlink() or not result_path.resolve().is_relative_to(context.run_dir.resolve()):
                raise ValueError("Simulator result escapes its attempt directory")
            if result_path.stat().st_size > max_bytes:
                raise ValueError("Simulator result exceeds the configured size limit")
            raw = json.loads(result_path.read_text(encoding="utf-8"), parse_constant=_reject_json_constant,
                             parse_float=_finite_json_float)
            for key, value in {"schema_version": "1.0", "run_id": context.run_id, "attempt_id": context.attempt_id,
                               "plan_id": plan.plan_id, "target_id": plan.target.id, "request_sha256": request_hash}.items():
                if raw.get(key) != value:
                    raise ValueError(f"Simulator result identity mismatch: {key}")
            if raw.get("completion") != "completed":
                raise ValueError("Simulator did not report completed execution")
            received = raw.get("cases")
            if not isinstance(received, list) or any(not isinstance(row, dict) or not isinstance(row.get("id"), str) or "actual" not in row for row in received):
                raise ValueError("Simulator response cases are malformed")
            by_id = {row["id"]: row for row in received}
            if len(by_id) != len(received) or set(by_id) != {item.id for item in plan.items}:
                raise ValueError("Simulator returned duplicate, missing, or unexpected case IDs")
            rows = []
            for item in plan.items:
                actual = by_id[item.id]["actual"]
                expected = item.metadata["expected"]
                passed = compare_observation(expected, actual)
                result_id = hashlib.sha256(_json_bytes([context.run_id, context.attempt_id, plan.target.id, item.id])).hexdigest()
                rows.append({"case_result_id": result_id, "case_id": item.id, "id": item.id, "name": item.name,
                             "target_id": plan.target.id, "attempt_id": context.attempt_id,
                             "unit": item.unit, "status": "PASS" if passed else "FAIL",
                             "input": item.metadata.get("input"), "expected": expected, "actual": actual,
                             "measurement_domain": "architectural-observation", "timing": None})
            passed_count = sum(row["status"] == "PASS" for row in rows)
            artifacts.append({"path": str(result_path), "sha256": sha256_file(result_path), "kind": "simulator-response"})
            return BackendResult("PASS" if passed_count == len(rows) else "FAIL",
                                 {"unit": "case", "requested": len(rows), "executed": len(rows),
                                  "passed": passed_count, "failed": len(rows) - passed_count}, rows, artifacts, details)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            details["reason"] = str(error)
            if result_path.is_file() and not result_path.is_symlink() and result_path.resolve().is_relative_to(context.run_dir.resolve()):
                artifacts.append({"path": str(result_path), "sha256": sha256_file(result_path), "kind": "invalid-simulator-response"})
            return BackendResult("ERROR", {"unit": "case", "requested": len(plan.items), "executed": 0}, artifacts=artifacts, details=details)
