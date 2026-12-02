"""Plan, provision and verify isolated tool environments without shell profiles."""
from __future__ import annotations
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tomllib
from datetime import datetime, timezone

from common.subprocesses import background_creation_flags, background_python_options
from toolchains.downloads import acquire, extract_archive, sha256
from toolchains.diagnostics import diagnostic_logs, record_subprocess, redact, redact_argv

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = Path(__file__).with_name("manifest.json")
LOCK = Path(__file__).with_name("requirements-core.lock")
PACKAGES = {"PyYAML": "6.0.3", "pyserial": "3.5", "reportlab": "4.5.1", "pillow": "13.0.0", "charset-normalizer": "3.5.2"}
_KEYS = {"schema_version", "uv_path", "offline", "mirror", "idf_path", "idf_python", "idf_tools_path", "idf_version", "eim_path", "eim_config", "eim_local_archive", "eim_local_archive_sha256", "image", "container_platform", "container_engine", "build_source", "image_tag", "upstream_source", "env"}


def _config(config: dict | None) -> dict:
    value = dict(config or {})
    unknown = value.keys() - _KEYS
    if unknown:
        raise ValueError("Unknown environment fields: " + ", ".join(sorted(unknown)))
    if value.get("schema_version", "1.0") != "1.0":
        raise ValueError("Unsupported environment schema version")
    for key in ("offline", "build_source"):
        if key in value and type(value[key]) is not bool:
            raise ValueError(key + " must be a boolean")
    if not isinstance(value.get("env", {}), dict):
        raise ValueError("Environment overrides must be a mapping")
    for key, item in value.get("env", {}).items():
        if not isinstance(key, str) or not isinstance(item, str) or "\x00" in key + item:
            raise ValueError("Environment overrides must be strings without NUL")
    return value


def platform_key() -> str:
    machine = platform.machine().lower()
    machine = {"amd64": "x86_64", "arm64": "aarch64"}.get(machine, machine)
    return platform.system().lower() + "-" + machine


def _manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def _python(venv: Path) -> Path:
    return venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def _uv(root: Path, config: dict) -> str:
    return str(config.get("uv_path") or root / ".toolchains" / "bin" / ("uv.exe" if os.name == "nt" else "uv"))


def _text(value):
    return value.decode("utf-8", errors="replace") if isinstance(value, bytes) else (value or "")


def _run(argv, *, env=None, cwd=None, timeout=30):
    try:
        result = subprocess.run(argv, **background_python_options(argv, env={**os.environ, **(env or {})}), cwd=cwd, text=True, encoding="utf-8", errors="replace",
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                timeout=timeout, check=False, creationflags=background_creation_flags())
    except (OSError, subprocess.TimeoutExpired) as error:
        record_subprocess(argv, stdout=_text(getattr(error, "stdout", "")),
                          stderr=_text(getattr(error, "stderr", "")),
                          timeout=isinstance(error, subprocess.TimeoutExpired), error=error, cwd=cwd)
        if isinstance(error, subprocess.TimeoutExpired):
            # The worker may stringify this exception outside the log context.
            # Never propagate its raw credential-bearing command list.
            raise subprocess.TimeoutExpired(redact_argv(argv), error.timeout,
                                            output=redact(_text(error.stdout)),
                                            stderr=redact(_text(error.stderr))) from None
        raise
    record_subprocess(argv, stdout=_text(result.stdout), stderr=_text(result.stderr),
                      returncode=result.returncode, cwd=cwd)
    return result


def probe(argv: list[str], env: dict | None = None) -> dict:
    """Read executable identity; never infer readiness from installation metadata alone."""
    try:
        result = _run(argv, env=env)
        return {"argv": redact_argv(argv), "ok": result.returncode == 0, "returncode": result.returncode,
                "stdout": redact(_text(result.stdout)), "stderr": redact(_text(result.stderr)),
                "timeout": False, "output": redact((_text(result.stdout) + "\n" + _text(result.stderr)).strip())}
    except (OSError, subprocess.TimeoutExpired) as error:
        stdout, stderr = _text(getattr(error, "stdout", "")), _text(getattr(error, "stderr", ""))
        return {"argv": redact_argv(argv), "ok": False, "returncode": None, "stdout": redact(stdout),
                "stderr": redact(stderr), "timeout": isinstance(error, subprocess.TimeoutExpired),
                "output": redact((stdout + "\n" + stderr + "\n" + str(error)).strip())}


def parse_idf_exports(text: str, inherited: dict) -> dict:
    """Parse key-value output as data, with only known environment references expanded."""
    result = dict(inherited)
    for line in text.splitlines():
        if not line.strip():
            continue
        if "=" not in line:
            raise ValueError("Unexpected ESP-IDF environment export output")
        key, value = line.split("=", 1)
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            raise ValueError("Invalid exported environment variable")
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        for name in sorted(result, key=len, reverse=True):
            for marker in ("${" + name + "}", "$env:" + name, "$" + name, "%" + name + "%"):
                value = value.replace(marker, result[name])
        result[key] = value
    return result


class NativeEnvironmentError(RuntimeError, ValueError):
    def __init__(self, code, message, *, selection=None, checks=None, **evidence):
        super().__init__(message)
        self.details = {"code": code, "message": message, "selection": selection or {},
                        "checks": checks or [], **evidence}


class NativeEnvironment(dict):
    """An ordinary subprocess environment with inspectable selection diagnostics."""
    def __init__(self, environment, diagnostics):
        super().__init__(environment)
        self.diagnostics = diagnostics


def _selected_path(value):
    # Keep the executable's virtualenv identity when it is a symlink.
    return str(Path(value).expanduser().absolute()) if value else None


def _tool_requirements(sdk, tools, selection, *, strict_managed_layout=False):
    """Observe SDK tool layout; export/check decide adopted-tool readiness.

    Supported tools may come from PATH or use a supported non-recommended
    release. Strict directory evidence is only for identifying EIM output.
    """
    manifest = sdk / "tools/tools.json"
    if not manifest.is_file():
        raise NativeEnvironmentError("MISSING_SDK", "The selected SDK has no tools/tools.json manifest.", selection=selection)
    try:
        definitions = json.loads(manifest.read_text(encoding="utf-8"))["tools"]
        if not isinstance(definitions, list) or not all(isinstance(tool, dict) and isinstance(tool.get("name"), str)
                                                       and re.fullmatch(r"[A-Za-z0-9_.+-]+", tool["name"])
                                                       for tool in definitions):
            raise ValueError("tools must contain named tool definitions")
    except (OSError, ValueError, KeyError) as error:
        raise NativeEnvironmentError("SDK_PROBE_FAILURE", "The selected SDK tools manifest is invalid.", selection=selection) from error
    target_tools = [tool for tool in definitions if tool.get("supported_targets")]
    if target_tools and not any("esp32c6" in tool["supported_targets"] for tool in target_tools):
        raise NativeEnvironmentError("TARGET_VERSION_MISMATCH", "The SDK manifest does not support esp32c6.", selection=selection)
    required = [tool for tool in definitions if tool.get("install") == "always"
                and (not tool.get("supported_targets") or "esp32c6" in tool["supported_targets"])]
    if not required:
        raise NativeEnvironmentError("TARGET_VERSION_MISMATCH", "The SDK manifest has no required tools supporting esp32c6.", selection=selection)
    if tools is None or not tools.is_dir():
        raise NativeEnvironmentError("MISSING_TOOLS", "Select an existing IDF_TOOLS_PATH root.", selection=selection)
    if not (tools / "tools").is_dir():
        nested_layout = any((tools / item["name"]).is_dir() for item in required)
        if strict_managed_layout or nested_layout:
            code = "TOOLS_LAYOUT_CONFLICT" if nested_layout else "MISSING_TOOLS"
            raise NativeEnvironmentError(code, "IDF_TOOLS_PATH must be the root above tools/<name>/<version>; no layout is adopted automatically.", selection=selection)
    checks = []
    for tool in required:
        versions = [item["name"] for item in tool.get("versions", []) if item.get("status") == "recommended"]
        if strict_managed_layout and len(versions) != 1:
            raise NativeEnvironmentError("TOOL_VERSION_MISMATCH", "The SDK manifest does not identify one recommended version for " + tool["name"], selection=selection)
        area = tools / "tools" / tool["name"]
        expected = area / versions[0] if len(versions) == 1 else None
        found = sorted(item.name for item in area.iterdir() if item.is_dir()) if area.is_dir() else []
        recommended_present = any((area / version).is_dir() for version in versions)
        if strict_managed_layout and not recommended_present:
            raise NativeEnvironmentError("TOOL_VERSION_MISMATCH" if found else "MISSING_TOOLS",
                                         "The required SDK tool is unavailable: " + tool["name"] + " " + versions[0],
                                         selection=selection, tool=tool["name"], expected_version=versions[0], installed_versions=found)
        checks.append({"ok": True, "code": "TOOL_LAYOUT", "tool": tool["name"],
                       "expected_version": versions[0] if len(versions) == 1 else None,
                       "path": str(expected) if expected else None,
                       "installed_versions": found, "recommended_present": recommended_present,
                       "readiness_verified": False, "verification": "SDK export/check required"})
    return checks


def _tool_failure_code(output):
    """Classify a failed SDK check using its evidence, not directory names."""
    text = output.lower()
    if "version" in text and re.search(r"not supported|unsupported|incompatible|not compatible|mismatch|does not match", text):
        return "TOOL_VERSION_MISMATCH"
    if re.search(r"not installed|no installed versions|tool[^\n]*(?:not found|missing|could not be found)", text):
        return "MISSING_TOOLS"
    return "SDK_PROBE_FAILURE"


def _eim_tools_root(sdk: Path, configured_folder: Path) -> Path:
    """Identify EIM's output using the SDK manifest, without assuming its layout.

    EIM's configuration names an installation folder; it does not establish
    that this folder is IDF_TOOLS_PATH. Accept only one observed root whose
    tools/name/recommended-version directories satisfy the selected SDK.
    """
    candidates, failures = [], []
    for candidate in dict.fromkeys((configured_folder, configured_folder.parent)):
        selection = {"sdk": {"path": str(sdk), "source": "EIM config.idf_path"},
                     "tools": {"path": str(candidate), "source": "EIM output manifest evidence"}}
        try:
            _tool_requirements(sdk, candidate, selection, strict_managed_layout=True)
        except NativeEnvironmentError as error:
            failures.append(error)
        else:
            candidates.append(candidate)
    if len(candidates) == 1:
        return candidates[0]
    if not candidates:
        # Preserve the specific version/layout evidence from the requested
        # installation folder instead of substituting a global installation.
        raise failures[0]
    raise NativeEnvironmentError("TOOLS_LAYOUT_CONFLICT", "Multiple EIM output roots satisfy the SDK manifest; select idf_tools_path explicitly.",
                                 selection={"tools": {"path": str(configured_folder), "source": "EIM config.tool_install_folder_name"}},
                                 candidates=[str(path) for path in candidates])


def native_environment(config: dict | None = None, *, root: Path | None = None) -> dict:
    cfg = _config(config)
    root = Path(root or ROOT).resolve()
    saved = root / ".toolchains" / "native-paths.json"
    try:
        paths = json.loads(saved.read_text(encoding="utf-8")) if saved.exists() else {}
        if not isinstance(paths, dict) or any(paths.get(key) is not None and not isinstance(paths[key], str)
                                              for key in ("idf_path", "idf_tools_path", "idf_python")):
            raise ValueError("Saved SDK paths must be strings")
    except (OSError, ValueError) as error:
        raise NativeEnvironmentError("TOOLS_LAYOUT_CONFLICT", "The saved SDK path receipt is unreadable.") from error
    inherited = {**os.environ, **cfg.get("env", {})}
    selection = {}
    def select(name, env_name, *, saved_allowed=True):
        candidates = [(cfg.get(name), "config." + name), (cfg.get("env", {}).get(env_name), "config.env." + env_name),
                      (os.environ.get(env_name), "environment." + env_name)]
        if name == "idf_python":
            for index, mapping, source in ((2, cfg.get("env", {}), "config.env.IDF_PYTHON_ENV_PATH"),
                                           (4, os.environ, "environment.IDF_PYTHON_ENV_PATH")):
                if mapping.get("IDF_PYTHON_ENV_PATH"):
                    candidates.insert(index, (str(_python(Path(mapping["IDF_PYTHON_ENV_PATH"]))), source))
        if saved_allowed:
            candidates.append((paths.get(name), "native-paths.json." + name))
        value, source = next(((value, source) for value, source in candidates if value), (None, "unavailable"))
        key = {"idf_path": "sdk", "idf_tools_path": "tools", "idf_python": "python"}[name]
        selection[key] = {"path": _selected_path(value), "source": source}
        return selection[key]["path"]
    idf_path = select("idf_path", "IDF_PATH")
    coherent_saved = bool(idf_path and paths.get("idf_path") and Path(idf_path).resolve() == Path(paths["idf_path"]).resolve())
    tools_path = select("idf_tools_path", "IDF_TOOLS_PATH", saved_allowed=coherent_saved)
    idf_python = select("idf_python", "IDF_PYTHON", saved_allowed=coherent_saved)
    for key in ("sdk", "tools"):
        if selection[key]["path"]:
            selection[key]["path"] = str(Path(selection[key]["path"]).resolve())
    idf_path, tools_path = selection["sdk"]["path"], selection["tools"]["path"]
    if not idf_path or not (Path(idf_path) / "tools/idf_tools.py").is_file():
        raise NativeEnvironmentError("MISSING_SDK", "ESP-IDF is unavailable. Select an installed SDK with idf_path.", selection=selection)
    if not tools_path:
        # ESP-IDF's documented default is a tools root, not its tools/ child.
        # Resolve and report it explicitly so export consistency never sees
        # an absent path. Tests replace Path.home; no home-tree scan is used.
        tools_path = str((Path.home() / ".espressif").resolve())
        selection["tools"] = {"path": tools_path, "source": "SDK default ~/.espressif"}
    env = {**inherited, "IDF_PATH": str(Path(idf_path).resolve()), "PYTHONDONTWRITEBYTECODE": "1"}
    if tools_path:
        env["IDF_TOOLS_PATH"] = str(Path(tools_path).resolve())
    checks = _tool_requirements(Path(idf_path), Path(tools_path) if tools_path else None, selection)
    if not idf_python and env.get("IDF_PYTHON_ENV_PATH"):
        idf_python = str(_python(Path(env["IDF_PYTHON_ENV_PATH"])).absolute())
        source = "config.env.IDF_PYTHON_ENV_PATH" if cfg.get("env", {}).get("IDF_PYTHON_ENV_PATH") else "environment.IDF_PYTHON_ENV_PATH"
        selection["python"] = {"path": idf_python, "source": source}
    if not idf_python and tools_path:
        version = ".".join(cfg.get("idf_version", _manifest()["idf_version"]).removeprefix("v").split(".")[:2])
        bases = [Path(tools_path)]
        candidates = set()
        for base in bases:
            for name in ("python", "python_env"):
                area = base / name
                if area.is_dir():
                    for marker in area.rglob("pyvenv.cfg"):
                        if re.search(r"(?:v|idf)?" + re.escape(version) + r"(?:[^0-9.]|$)", str(marker.parent)):
                            candidate = _python(marker.parent)
                            if candidate.is_file():
                                # The executable symlink identifies its virtual environment.
                                # Resolving it would collapse distinct environments onto the base Python.
                                candidates.add(candidate.absolute())
        if len(candidates) == 1:
            idf_python = str(next(iter(candidates)))
            selection["python"] = {"path": idf_python, "source": "tools-root discovery"}
        elif len(candidates) > 1:
            raise NativeEnvironmentError("TOOLS_LAYOUT_CONFLICT", "Multiple SDK Python environments match; select idf_python explicitly", selection=selection)
    if not idf_python or not Path(idf_python).is_file():
        raise NativeEnvironmentError("MISSING_SDK_PYTHON", "An existing SDK Python interpreter is required; global Python is never used as an installation fallback.", selection=selection)
    idf_python = Path(idf_python).expanduser().absolute()
    if not (idf_python.parent.parent / "pyvenv.cfg").is_file():
        raise NativeEnvironmentError("SDK_PYTHON_MISMATCH", "The selected SDK Python must belong to a virtual environment (pyvenv.cfg is missing).", selection=selection)
    env["IDF_PYTHON_ENV_PATH"] = str(idf_python.parent.parent)
    identity = probe([str(idf_python), "-c", "import json,sys; print(json.dumps({'executable':sys.executable,'prefix':sys.prefix}))"], env)
    identity.update(code="SDK_PYTHON_PROBE")
    checks.append(identity)
    if not identity["ok"]:
        raise NativeEnvironmentError("SDK_PROBE_FAILURE", "The selected SDK Python could not run.", selection=selection, checks=checks)
    try:
        python_identity = json.loads(identity["stdout"] if "stdout" in identity else identity["output"])
        if Path(python_identity["prefix"]).resolve() != idf_python.parent.parent.resolve():
            raise NativeEnvironmentError("SDK_PYTHON_MISMATCH", "The selected interpreter executes outside its SDK virtual environment.", selection=selection, checks=checks)
    except (ValueError, TypeError, KeyError) as error:
        if isinstance(error, NativeEnvironmentError):
            raise
        raise NativeEnvironmentError("SDK_PROBE_FAILURE", "The selected SDK Python returned an invalid identity.", selection=selection, checks=checks) from error
    try:
        proc = _run([str(idf_python), str(Path(idf_path) / "tools/idf_tools.py"), "export", "--format=key-value"], env=env, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise NativeEnvironmentError("SDK_PROBE_FAILURE", "ESP-IDF environment export could not complete; inspect diagnostics.log.", selection=selection, checks=checks) from error
    if proc.returncode:
        code = _tool_failure_code(_text(proc.stdout) + "\n" + _text(proc.stderr))
        raise NativeEnvironmentError(code, "ESP-IDF environment export failed; inspect diagnostics.log.", selection=selection, checks=checks, returncode=proc.returncode)
    try:
        exported = parse_idf_exports(proc.stdout, env)
    except ValueError as error:
        raise NativeEnvironmentError("SDK_PROBE_FAILURE", str(error), selection=selection, checks=checks) from error
    for key, expected in (("IDF_PATH", idf_path), ("IDF_TOOLS_PATH", tools_path), ("IDF_PYTHON_ENV_PATH", idf_python.parent.parent)):
        if not exported.get(key) or Path(exported[key]).resolve() != Path(expected).resolve():
            raise NativeEnvironmentError("TOOLS_LAYOUT_CONFLICT", "ESP-IDF export conflicts with the selected " + key + ".", selection=selection, checks=checks, exported_path=exported.get(key))
    version = probe([str(idf_python), str(Path(idf_path) / "tools/idf.py"), "--version"], exported)
    expected = cfg.get("idf_version", _manifest()["idf_version"]).removeprefix("v")
    found = re.search(r"ESP-IDF\s+v?(\d+\.\d+(?:\.\d+)?)", version["output"])
    version.update(code="SDK_VERSION", expected_version=expected)
    checks.append(version)
    if not version["ok"] or found is None:
        raise NativeEnvironmentError("SDK_PROBE_FAILURE", "The selected SDK version could not be read.", selection=selection, checks=checks)
    if found.group(1) != expected:
        raise NativeEnvironmentError("SDK_VERSION_MISMATCH", "The selected SDK version differs from the requested release.", selection=selection, checks=checks, expected_version=expected, actual_version=found.group(1))
    installed = probe([str(idf_python), str(Path(idf_path) / "tools/idf_tools.py"), "check"], exported)
    installed["code"] = "SDK_TOOLS_CHECK" if installed["ok"] else _tool_failure_code(installed["output"])
    checks.append(installed)
    if not installed["ok"]:
        raise NativeEnvironmentError(installed["code"], "ESP-IDF tool readiness check failed; inspect diagnostics.log.", selection=selection, checks=checks)
    return NativeEnvironment(exported, {"selection": selection, "checks": checks, "target": "esp32c6"})


def _image(config: dict) -> str:
    image = str(config.get("image", ""))
    if image and not re.fullmatch(r"[^\s]+@sha256:[0-9a-f]{64}", image):
        raise ValueError("A prebuilt upstream image must use an immutable @sha256 digest")
    return image


def plan(profile: str = "core", *, root: Path | None = None, config: dict | None = None) -> dict:
    """Return commands and requirements without downloads, directory writes or tool execution."""
    cfg = _config(config)
    root = Path(root or ROOT).resolve()
    manifest = _manifest()
    if profile not in {"core", "native", "upstream"}:
        raise ValueError("Environment profile must be core, native or upstream")
    actions, requirements = [], []
    if profile == "core":
        uv = _uv(root, cfg)
        actions = [
            {"kind": "create_environment", "argv": [uv, "venv", "--python", manifest["python_version"], str(root / ".venv")]},
            {"kind": "install_dependencies", "argv": [uv, "pip", "install", "--python", str(_python(root / ".venv")), "--require-hashes", "-r", str(LOCK)]},
        ]
    elif profile == "native":
        version = cfg.get("idf_version", manifest["idf_version"])
        if not re.fullmatch(r"v?\d+\.\d+(?:\.\d+)?", version):
            raise ValueError("idf_version must be an explicit release version")
        if cfg.get("idf_path") or os.environ.get("IDF_PATH"):
            actions.append({"kind": "adopt_and_verify", "description": "Verify the existing SDK and install pinned report/serial dependencies in its Python environment."})
        else:
            actions.append({"kind": "install_sdk", "argv": [cfg.get("eim_path", "<verified EIM executable>"), "install", "--config", str(root / ".toolchains/eim.toml")]})
        if os.name != "nt":
            requirements.append("EIM checks macOS/Linux OS prerequisites; missing packages require the platform package manager before setup can finish.")
    else:
        image = _image(cfg)
        engine = cfg.get("container_engine", "docker")
        arch = cfg.get("container_platform", "linux/arm64" if platform_key().endswith("aarch64") else "linux/amd64")
        if arch not in {"linux/amd64", "linux/arm64"}:
            raise ValueError("container_platform must be linux/amd64 or linux/arm64")
        if image:
            actions.append({"kind": "pull_image", "argv": [engine, "pull", "--platform", arch, image]})
        elif cfg.get("build_source", True):
            actions.append({"kind": "build_image", "argv": [engine, "build", "--platform", arch, "--iidfile", str(root / ".toolchains/upstream-image.txt"), "-t", cfg.get("image_tag", "riscv-framework-upstream:local"), "<materialized pinned upstream source>"]})
            requirements.append("The supplied Dockerfile pins major source versions, but apt and mise bootstrap layers are not fully hermetic. Record the resulting image ID; do not claim a reproducible published digest.")
        if not actions:
            raise ValueError("Select a digest-pinned image or enable build_source")
        requirements.append("A working Linux Docker engine is required. Docker Desktop/WSL installation and OS restarts are outside this process.")
    return {"schema_version": "1.0", "profile": profile, "status": "PLANNED", "platform": platform_key(),
            "actions": actions, "requirements": requirements, "actual_installation_tested": False}


def doctor(profile: str = "core", *, root: Path | None = None, config: dict | None = None) -> dict:
    cfg = _config(config)
    root = Path(root or ROOT).resolve()
    checks = []
    if profile == "core":
        code = "import importlib.metadata,json;print(json.dumps({n:importlib.metadata.version(n) for n in " + repr(list(PACKAGES)) + "}))"
        check = probe([str(_python(root / ".venv")), "-c", code])
        if check["ok"]:
            try:
                versions = json.loads(check["output"])
                check["ok"] = versions == PACKAGES
                check["versions"] = versions
            except (ValueError, TypeError):
                check["ok"] = False
        checks.append(check)
        version_check = probe([str(_python(root / ".venv")), "-c", "import platform; print(platform.python_version())"])
        version_check["expected_version"] = _manifest()["python_version"]
        version_check["ok"] = version_check["ok"] and version_check["output"] == version_check["expected_version"]
        checks.append(version_check)
    elif profile == "native":
        try:
            env = native_environment(cfg, root=root)
            selection = getattr(env, "diagnostics", {}).get("selection", {})
            python = cfg.get("idf_python") or str(_python(Path(env["IDF_PYTHON_ENV_PATH"])))
            check = probe([python, str(Path(env["IDF_PATH"]) / "tools/idf.py"), "--version"], env)
            expected = cfg.get("idf_version", _manifest()["idf_version"]).removeprefix("v")
            found = re.search(r"ESP-IDF\s+v?(\d+\.\d+(?:\.\d+)?)", check["output"])
            check["ok"] = check["ok"] and found is not None and found.group(1) == expected
            check["expected_version"] = expected
            check["code"] = "SDK_VERSION" if check["ok"] else ("SDK_VERSION_MISMATCH" if found else "SDK_PROBE_FAILURE")
            checks.append(check)
            installed = probe([python, str(Path(env["IDF_PATH"]) / "tools/idf_tools.py"), "check"], env)
            installed["code"] = "SDK_TOOLS_CHECK" if installed["ok"] else _tool_failure_code(installed["output"])
            checks.append(installed)
            for command in ([python, "-m", "esptool", "version"], ["cmake", "--version"], ["ninja", "--version"], ["riscv32-esp-elf-gcc", "--version"]):
                check = probe(command, env)
                check["code"] = "TOOL_PROBE" if check["ok"] else "SDK_PROBE_FAILURE"
                checks.append(check)
            checks.append(probe([python, "-c", "import serial,reportlab; print(serial.VERSION, reportlab.Version)"], env))
        except NativeEnvironmentError as error:
            selection = error.details["selection"]
            checks.append({"ok": False, "output": str(error), **error.details})
        except (OSError, RuntimeError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
            checks.append({"ok": False, "code": "SDK_PROBE_FAILURE", "output": redact(error)})
    elif profile == "upstream":
        engine = cfg.get("container_engine", "docker")
        check = probe([engine, "info", "--format", "{{.OSType}}"])
        check["ok"] = check["ok"] and check["output"] == "linux"
        checks.append(check)
        image = _image(cfg)
        imagefile = root / ".toolchains/upstream-image.txt"
        image = image or (imagefile.read_text().strip() if imagefile.exists() else "")
        if image:
            commands = [
                (["riscv64-unknown-elf-gcc", "--version"], "gcc"),
                (["sail_riscv_sim", "--version"], "sail"),
                (["mise", "--version"], None),
                (["mise", "exec", "--", "uv", "--version"], "0.13.7"),
                (["mise", "exec", "--", "ruby", "--version"], "3.4.12"),
                (["mise", "exec", "--", "bundle", "--version"], "4.0.23"),
            ]
            for command, expected in commands:
                check = probe([engine, "run", "--rm", "--pull=never", "--platform", cfg.get("container_platform", "linux/arm64" if platform_key().endswith("aarch64") else "linux/amd64"), image, *command])
                if expected == "gcc":
                    found = re.search(r"(?:^|\s)(\d{2})\.\d+(?:\.\d+)?", check["output"])
                    check["ok"] = check["ok"] and found is not None and int(found.group(1)) >= 15
                    check["expected_version"] = ">=15"
                elif expected:
                    expected = "0.16" if expected == "sail" else expected
                    check["ok"] = check["ok"] and re.search(r"(?<!\d)" + re.escape(expected) + r"(?![\d.])", check["output"]) is not None
                    check["expected_version"] = expected
                checks.append(check)
        else:
            checks.append({"ok": False, "output": "No installed upstream image is recorded"})
    else:
        raise ValueError("Unknown environment profile")
    result = {"schema_version": "1.0", "profile": profile, "status": "READY" if checks and all(x["ok"] for x in checks) else "NOT_READY", "platform": platform_key(), "checks": checks}
    if profile == "native":
        result["selection"] = locals().get("selection", {})
        result["target"] = "esp32c6"
    return result


def _checked(argv: list[str], *, env: dict | None = None, cwd: Path | None = None) -> None:
    print("Running: " + redact(subprocess.list2cmdline(argv)), flush=True)
    result = _run(argv, env=env, cwd=cwd, timeout=None)
    if result.stdout:
        print(redact(result.stdout), end="" if result.stdout.endswith("\n") else "\n", flush=True)
    if result.stderr:
        print(redact(result.stderr), end="" if result.stderr.endswith("\n") else "\n", file=sys.stderr, flush=True)
    if result.returncode:
        raise subprocess.CalledProcessError(result.returncode, redact_argv(argv), output=redact(result.stdout), stderr=redact(result.stderr))


def _eim(root: Path, cfg: dict) -> str:
    if cfg.get("eim_path"):
        candidate = str(cfg["eim_path"])
    else:
        spec = _manifest()["eim"].get(platform_key())
        if spec is None:
            raise RuntimeError("No EIM artifact is pinned for this OS/CPU")
        archive = acquire(spec, root / ".toolchains/downloads", offline=cfg.get("offline", False), mirror=cfg.get("mirror"))
        install = root / ".toolchains/eim" / spec["sha256"]
        if archive.suffix == ".exe":
            candidate = str(archive)
        else:
            receipt = install / "installed.json"
            if not receipt.exists():
                if install.exists():
                    shutil.rmtree(install)
                extract_archive(archive, install)
                files = [p for p in install.rglob("*") if p.is_file()]
                receipt.write_text(json.dumps({str(p.relative_to(install)): sha256(p) for p in files}))
            for relative, digest in json.loads(receipt.read_text()).items():
                if sha256(install / relative) != digest:
                    raise RuntimeError("EIM installation was modified; remove its managed digest directory and rerun setup")
            names = [p for p in install.rglob("*") if p.is_file() and p.name in {"eim", "eim-cli"}]
            if len(names) != 1:
                raise RuntimeError("The EIM archive does not contain exactly one recognized executable")
            names[0].chmod(0o755)
            candidate = str(names[0])
    result = probe([candidate, "--version"])
    if not result["ok"] or not re.search(r"(?<!\d)" + re.escape(_manifest()["eim_version"]) + r"(?!\d)", result["output"]):
        raise RuntimeError("EIM executable does not match the pinned release: " + result["output"])
    return candidate


def setup(profile: str = "core", *, root: Path | None = None, config: dict | None = None) -> dict:
    cfg = _config(config)
    root = Path(root or ROOT).resolve()
    planned = plan(profile, root=root, config=cfg)
    managed = root / ".toolchains"
    managed.mkdir(parents=True, exist_ok=True)
    lock = managed / "setup.lock"
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as error:
        raise RuntimeError("Another setup owns setup.lock; reconcile an interrupted setup before removing the lock") from error
    os.write(fd, str(os.getpid()).encode()); os.close(fd)
    try:
        uv = _uv(root, cfg)
        uv_identity = probe([uv, "--version"])
        if not uv_identity["ok"] or not re.search(r"^uv " + re.escape(_manifest()["uv_version"]) + r"(?:\s|$)", uv_identity["output"]):
            raise RuntimeError("The selected uv executable does not match the pinned version; run the OS setup launcher")
        env = {"UV_PYTHON_INSTALL_DIR": str(managed / "python"), "UV_CACHE_DIR": str(managed / "uv-cache"), "UV_PYTHON_PREFERENCE": "only-managed"}
        if cfg.get("offline"):
            env["UV_OFFLINE"] = "1"
        if profile == "core":
            current = probe([str(_python(root / ".venv")), "-c", "import platform; print(platform.python_version())"])
            if not current["ok"] or current["output"] != _manifest()["python_version"]:
                command = list(planned["actions"][0]["argv"])
                if (root / ".venv").exists():
                    previous = managed / "previous-core" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
                    previous.parent.mkdir(parents=True, exist_ok=True)
                    (root / ".venv").rename(previous)
                    print("Preserved the previous managed environment at " + str(previous), flush=True)
                _checked(command, env=env)
            _checked(planned["actions"][1]["argv"], env=env)
        elif profile == "native":
            native_cfg = dict(cfg)
            existing = cfg.get("idf_path") or os.environ.get("IDF_PATH")
            if not existing:
                version = cfg.get("idf_version", _manifest()["idf_version"])
                base = managed / "esp"
                idf = base / version / "esp-idf"
                tools = base / "tools"
                settings = {"path": str(base), "idf_path": str(idf), "esp_idf_json_path": str(tools), "tool_install_folder_name": str(tools), "tool_download_folder_name": str(base / "dist"), "activation_script_path_override": str(tools), "idf_versions": [version], "target": ["esp32c6"], "non_interactive": True, "install_all_prerequisites": os.name == "nt"}
                toml = Path(cfg["eim_config"]) if cfg.get("eim_config") else managed / "eim.toml"
                if not cfg.get("eim_config"):
                    toml.write_text("\n".join(k + " = " + json.dumps(v) for k, v in settings.items()) + "\n")
                else:
                    custom = tomllib.loads(toml.read_text(encoding="utf-8"))
                    if "idf_path" not in custom or "tool_install_folder_name" not in custom:
                        raise ValueError("Custom EIM config must define idf_path and tool_install_folder_name")
                    idf = Path(custom["idf_path"]).expanduser().resolve()
                    tools = Path(custom["tool_install_folder_name"]).expanduser().resolve()
                argv = [_eim(root, cfg), "install", "--config", str(toml)]
                if cfg.get("eim_local_archive"):
                    offline_archive = Path(cfg["eim_local_archive"])
                    if sha256(offline_archive) != cfg.get("eim_local_archive_sha256"):
                        raise ValueError("EIM offline archive SHA-256 is missing or does not match")
                    argv += ["--use-local-archive", str(offline_archive)]
                elif cfg.get("offline"):
                    raise ValueError("Offline SDK installation requires eim_local_archive and its SHA-256")
                _checked(argv, env={"IDF_TOOLS_PATH": str(tools)})
                if cfg.get("idf_tools_path"):
                    tools = Path(cfg["idf_tools_path"]).expanduser().resolve()
                    _tool_requirements(idf, tools, {"sdk": {"path": str(idf), "source": "EIM config.idf_path"},
                                                     "tools": {"path": str(tools), "source": "config.idf_tools_path"}},
                                       strict_managed_layout=True)
                else:
                    tools = _eim_tools_root(idf, tools)
                native_cfg.update(idf_path=str(idf), idf_tools_path=str(tools))
            native_env = native_environment(native_cfg, root=root)
            idf_python = native_cfg.get("idf_python") or str(_python(Path(native_env["IDF_PYTHON_ENV_PATH"])))
            _checked([uv, "pip", "install", "--python", idf_python, "--require-hashes", "-r", str(LOCK)], env=env)
            paths = {"idf_path": native_env["IDF_PATH"], "idf_tools_path": native_env.get("IDF_TOOLS_PATH"), "idf_python": idf_python}
            (managed / "native-paths.json").write_text(json.dumps(paths, indent=2) + "\n")
            cfg = native_cfg
        else:
            engine = cfg.get("container_engine", "docker")
            action = planned["actions"][0]
            if cfg.get("offline") and action["kind"] == "pull_image":
                result = probe([engine, "image", "inspect", cfg["image"]])
                if not result["ok"]:
                    raise RuntimeError("Digest-pinned image is not available offline")
            elif action["kind"] == "pull_image":
                _checked(action["argv"])
            else:
                if cfg.get("offline"):
                    raise ValueError("Upstream source Docker builds require network access; use an existing digest-pinned image offline")
                from providers.upstream import materialize, verify_materialized
                destination = root / ".cache/upstream-source"
                if cfg.get("upstream_source"):
                    source = Path(cfg["upstream_source"])
                    verify_materialized(source)
                elif destination.exists():
                    source = destination / "riscv-arch-test-act4"
                    verify_materialized(source)
                else:
                    source = materialize(destination)
                argv = action["argv"][:-1] + [str(source)]
                _checked(argv)
            image_file = managed / "upstream-image.txt"
            image = cfg.get("image") or (image_file.read_text().strip() if image_file.exists() else "")
            if image:
                placement = {"kind": "container", "image": image, "runtime": engine, "tool_environment": "mise",
                             "platform": cfg.get("container_platform", "linux/arm64" if platform_key().endswith("aarch64") else "linux/amd64"),
                             "mounts": [{"local": str(root), "remote": "/workspace"}]}
                (managed / "upstream-execution.json").write_text(json.dumps(placement, indent=2) + "\n")
        result = doctor(profile, root=root, config=cfg)
        if profile == "native" and not existing:
            result.get("selection", {}).get("sdk", {}).update(source="EIM config.idf_path")
            result.get("selection", {}).get("tools", {}).update(source="EIM output manifest evidence")
        result["checked_at"] = datetime.now(timezone.utc).isoformat()
        result["manifest_sha256"] = sha256(MANIFEST)
        result["dependency_lock_sha256"] = sha256(LOCK)
        (managed / (profile + "-environment.json")).write_text(json.dumps(result, indent=2) + "\n")
        return result
    finally:
        lock.unlink(missing_ok=True)
