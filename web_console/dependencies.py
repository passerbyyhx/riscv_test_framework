"""Provision and clear only explicitly owned, exclusive framework environments."""
from __future__ import annotations

from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import uuid

from common.services.runs import write_json
from execution.lock import ResourceLock


PROFILES = {"core", "native", "upstream", "ui"}
ALL_PROFILES = ("core", "native", "upstream", "ui")
MARKER = ".riscv-console-owned.json"


class DependencyManager:
    def __init__(self, project_dir, state_dir):
        self.project_dir = Path(project_dir).resolve()
        self.state_dir = Path(state_dir).resolve()
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.receipt = self.state_dir / "dependency-ownership.json"

    @staticmethod
    def _profile(profile):
        if profile not in PROFILES:
            raise ValueError("Unknown dependency profile")
        return profile

    def _candidate(self, profile):
        return {"core": self.project_dir / ".venv",
                "native": self.project_dir / ".toolchains" / "esp"}.get(profile)

    def _receipts(self):
        if not self.receipt.exists():
            return {}
        data = json.loads(self.receipt.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Dependency ownership receipt is invalid")
        return data

    def _owned(self, profile):
        candidate = self._candidate(profile)
        record = self._receipts().get(profile)
        if candidate is None or not record or candidate.is_symlink():
            return False
        if candidate.resolve() != candidate.absolute() or record.get("path") != str(candidate):
            return False
        marker = candidate / MARKER
        try:
            return (json.loads(marker.read_text()) == record
                    and record.get("project") == str(self.project_dir)
                    and record.get("exclusive") is True)
        except (OSError, ValueError):
            return False

    def _external_native(self):
        # SDK, tools and Python form one selection. An in-tree SDK must never
        # make an external Python or tools installation writable from the UI.
        configured = [(os.environ.get(name), name == "IDF_PYTHON") for name in
                      ("IDF_PATH", "IDF_TOOLS_PATH", "IDF_PYTHON", "IDF_PYTHON_ENV_PATH")]
        paths = self.project_dir / ".toolchains" / "native-paths.json"
        if paths.exists():
            try:
                saved = json.loads(paths.read_text())
                if not isinstance(saved, dict):
                    return True
            except (OSError, ValueError):
                # A damaged receipt cannot authorize modifying dependencies.
                return True
            configured += [(saved.get(name), name == "idf_python") for name in ("idf_path", "idf_tools_path", "idf_python")]
        candidate = self._candidate("native").resolve()
        for value, interpreter in configured:
            if not value:
                continue
            path = Path(value).expanduser()
            # POSIX venv interpreters normally symlink to a shared base Python;
            # ownership belongs to their virtualenv directory, not the target.
            if interpreter:
                path = path.parent.parent
            if not path.resolve().is_relative_to(candidate):
                return True
        return False

    def check(self, profile="core", *, cancelled=None, progress=None):
        if profile == "all":
            return self._all("check", cancelled=cancelled, progress=progress)
        self._profile(profile)
        if profile == "ui":
            modules = ["fastapi", "uvicorn", "multipart"]
            missing = [name for name in modules if importlib.util.find_spec(name) is None]
            return {"profile": profile, "status": "NOT_READY" if missing else "READY",
                    "missing": missing, "can_clear": False, "can_install": False,
                    "reason": "The running UI environment is maintained by the root launcher."}
        from toolchains import manager
        result = manager.doctor(profile, root=self.project_dir)
        candidate = self._candidate(profile)
        owned = self._owned(profile)
        result.update(owned=owned,
                      can_clear=bool(owned and candidate and not self._runtime_uses(candidate)),
                      can_install=not (candidate and candidate.exists() and not owned)
                      and not (profile == "native" and self._external_native()))
        if profile == "upstream":
            result["can_clear"] = False
            result["reason"] = "Shared container engines and images are never claimed as exclusive dependencies."
        # The confirmation must name the actual removal root, not a guessed SDK path.
        result["clear_target"] = str(candidate) if result["can_clear"] else None
        return result

    @staticmethod
    def _runtime_uses(candidate):
        prefix = Path(sys.prefix).resolve()
        candidate = candidate.resolve()
        return prefix == candidate or prefix.is_relative_to(candidate)

    def install(self, profile="core", *, cancelled=None, progress=None):
        if profile == "all":
            return self._all("install", cancelled=cancelled, progress=progress)
        self._profile(profile)
        if profile == "ui":
            return {"status": "BLOCKED", "profile": profile,
                    "reason": "Stop the UI and use the root launcher to provision its runtime."}
        candidate = self._candidate(profile)
        if profile == "native" and self._external_native():
            return {"status": "BLOCKED", "profile": profile,
                    "reason": "An adopted ESP-IDF environment is read-only in the UI. Its Python dependencies will not be modified."}
        if candidate and candidate.exists() and not self._owned(profile):
            return {"status": "BLOCKED", "profile": profile,
                    "reason": "The existing environment has no exclusive console ownership receipt. It will not be modified."}
        existed = bool(candidate and candidate.exists())
        with ResourceLock(self.state_dir / "locks" / "dependency-operation.lock"):
            if candidate and candidate.exists() and not self._owned(profile):
                return {"status": "BLOCKED", "profile": profile,
                        "reason": "The existing environment has no exclusive console ownership receipt. It will not be modified."}
            if profile == "native" and self._external_native():
                return {"status": "BLOCKED", "profile": profile,
                        "reason": "The selected SDK, tools or Python is external and read-only in the UI."}
            existed = bool(candidate and candidate.exists())
            try:
                from toolchains import manager
                self._ensure_uv()
                return manager.setup(profile, root=self.project_dir)
            finally:
                # Even a partial first-time installation must be clearable. A directory
                # that predated this operation is never silently adopted.
                if candidate and not existed and candidate.is_dir() and not candidate.is_symlink():
                    record = {"path": str(candidate), "project": str(self.project_dir),
                              "profile": profile, "exclusive": True, "token": uuid.uuid4().hex,
                              "created_at": datetime.now(timezone.utc).isoformat()}
                    write_json(candidate / MARKER, record)
                    receipts = self._receipts()
                    receipts[profile] = record
                    write_json(self.receipt, receipts)

    @staticmethod
    def _result_row(profile, result=None):
        row = {"status": "UNKNOWN", "checks": [], "owned": None, "can_install": False,
               "can_clear": False, "clear_target": None, **(result or {}), "profile": profile}
        row["checks"] = row["checks"] if isinstance(row["checks"], list) else []
        row["can_install"] = row["can_install"] is True
        row["can_clear"] = row["can_clear"] is True
        if not row["can_clear"]:
            row["clear_target"] = None
        return row

    @staticmethod
    def _failure(error):
        from toolchains.diagnostics import redact_text, redact_value
        evidence = getattr(error, "details", {})
        return {**(redact_value(evidence) if isinstance(evidence, dict) else {}), "status": "ERROR",
                "reason": redact_text(str(error)), "error_type": type(error).__name__}

    def _observe(self, profile):
        try:
            result = self.check(profile)
            if not isinstance(result, dict):
                raise ValueError("Dependency check returned no structured readiness result")
            return self._result_row(profile, result)
        except Exception as error:
            return self._result_row(profile, self._failure(error))

    @staticmethod
    def _install_block_reason(row):
        if row["profile"] == "ui":
            return "The console environment is managed by the root launcher and is never installed here."
        if row["status"] != "NOT_READY":
            return "Installation requires a recorded NOT_READY check for this profile."
        if row["can_install"] is not True:
            return "Installation is not permitted; external or unowned environments are preserved."
        if row["profile"] == "upstream":
            engine = any(isinstance(check, dict) and check.get("ok") is True
                         and isinstance(check.get("argv"), list) and len(check["argv"]) > 1
                         and check["argv"][1] == "info" and str(check.get("output", "")).strip() == "linux"
                         for check in row["checks"])
            if not engine:
                return "A working Linux container engine is required. Install or configure Docker/WSL outside this framework."
        return None

    def _all(self, action, *, cancelled=None, progress=None):
        results, stopped = [], False
        for index, profile in enumerate(ALL_PROFILES):
            if stopped or cancelled and cancelled():
                stopped = True
                row = self._result_row(profile, {"status": "NOT_RUN"})
                row["operation"] = {"action": action, "status": "NOT_RUN", "reason": "Cancelled before this profile was processed."}
                results.append(row)
                continue
            if progress:
                progress(profile, index, len(ALL_PROFILES), None)
            row = self._observe(profile)
            operation = {"action": action, "status": "COMPLETED"}
            if row["status"] == "ERROR":
                operation.update(status="ERROR", reason=row.get("reason", "The dependency check failed."))
            elif action == "install":
                if profile == "ui":
                    operation.update(status="SKIPPED", reason=self._install_block_reason(row))
                elif row["status"] == "READY":
                    operation.update(status="SKIPPED", reason="Already ready; no installation was needed.")
                elif cancelled and cancelled():
                    stopped = True
                    operation.update(status="NOT_RUN", reason="Cancelled before installation; check evidence is retained.")
                elif (reason := self._install_block_reason(row)) is not None:
                    operation.update(status="BLOCKED", reason=reason)
                else:
                    try:
                        outcome = self.install(profile)
                        if not isinstance(outcome, dict) or not outcome.get("status"):
                            raise ValueError("Installer returned no structured operation result")
                        operation["result"] = outcome
                        if outcome["status"] in {"BLOCKED", "UNSUPPORTED"}:
                            operation.update(status="BLOCKED", reason=outcome.get("reason", "Installation was blocked."))
                        elif outcome["status"] == "ERROR":
                            operation.update(status="ERROR", reason=outcome.get("reason", "Installation failed."))
                    except Exception as error:
                        operation.update(status="ERROR", **{key: value for key, value in self._failure(error).items() if key != "status"})
                    # Even an installer error may have changed part of an owned
                    # environment. Retain the error and observe its actual state.
                    row = self._observe(profile)
                    if row["status"] == "ERROR" and operation["status"] == "COMPLETED":
                        operation.update(status="ERROR", reason=row.get("reason", "The post-install check failed."))
            row["operation"] = operation
            results.append(row)
            if progress:
                progress(profile, index + 1, len(ALL_PROFILES), row)
        stopped = stopped or bool(cancelled and cancelled())
        status = "CANCELLED" if stopped else "READY" if all(row["status"] == "READY" for row in results) else "ERROR" if any(row["status"] == "ERROR" for row in results) else "NOT_READY"
        operations = {row["operation"]["status"] for row in results}
        operation_status = "CANCELLED" if stopped else "ERROR" if "ERROR" in operations else "BLOCKED" if "BLOCKED" in operations else "COMPLETED"
        return {"schema_version": "1.0", "profile": "all", "action": action, "status": status,
                "operation_status": operation_status, "results": results, "owned": None,
                "can_install": not stopped and any(self._install_block_reason(row) is None for row in results),
                "can_clear": False, "clear_target": None}

    def _ensure_uv(self):
        """Bootstrap the same checksum-pinned uv artifact as the OS launchers."""
        from toolchains import manager
        from toolchains.downloads import acquire, extract_archive
        manifest = json.loads((self.project_dir / "toolchains" / "manifest.json").read_text())
        managed = self.project_dir / ".toolchains"
        binary = managed / "bin" / ("uv.exe" if os.name == "nt" else "uv")
        if binary.exists():
            return binary
        rows = [line.split("\t") for line in (self.project_dir / "toolchains" / "bootstrap-lock.tsv").read_text().splitlines()[1:]]
        row = next((row for row in rows if row[0] == manager.platform_key()), None)
        if row is None or len(row) != 3:
            raise RuntimeError("No checksum-pinned uv bootstrap exists for this platform")
        filename, digest = row[1:]
        spec = {"filename": filename, "sha256": digest,
                "url": f"https://github.com/astral-sh/uv/releases/download/{manifest['uv_version']}/{filename}"}
        print("Downloading the pinned uv bootstrap artifact", flush=True)
        archive = acquire(spec, managed / "downloads")
        with tempfile.TemporaryDirectory(prefix="console-uv-", dir=managed) as staging:
            extract_archive(archive, Path(staging))
            matches = [path for path in Path(staging).rglob(binary.name) if path.is_file()]
            if len(matches) != 1:
                raise RuntimeError("The verified uv archive must contain exactly one uv executable")
            binary.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(matches[0], binary)
            if os.name != "nt":
                binary.chmod(0o755)
        return binary

    def clear(self, profile="core"):
        self._profile(profile)
        candidate = self._candidate(profile)
        if profile == "ui":
            return {"status": "BLOCKED", "profile": profile, "removed": [],
                    "reason": "The running UI environment cannot be removed online."}
        if candidate is None or not self._owned(profile):
            return {"status": "NO_CHANGE", "profile": profile, "removed": [],
                    "reason": "No exclusive owned environment was found. External environments and shared tools are preserved."}
        if self._runtime_uses(candidate):
            return {"status": "BLOCKED", "profile": profile, "removed": [],
                    "reason": "This environment is currently executing the UI worker; stop the service before clearing it."}
        with ResourceLock(self.state_dir / "locks" / "dependency-operation.lock"):
            if not self._owned(profile):
                raise RuntimeError("Dependency ownership changed before cleanup")
            shutil.rmtree(candidate)
            receipts = self._receipts()
            receipts.pop(profile, None)
            write_json(self.receipt, receipts)
        return {"status": "COMPLETED", "profile": profile, "removed": [str(candidate)],
                "preserved": ["External SDKs", "Shared downloads and tools", "Reports", "Credentials", "Device registrations"]}
