"""Explicit command placement with declared shared workspace mappings."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import shlex


@dataclass(frozen=True)
class PlacedCommand:
    argv: list[str]
    cwd: str | None
    env: dict[str, str]
    remote: bool = False
    kind: str = "native"


def _mapped(value: str, mounts: list[dict], *, required=False) -> str:
    windows = bool(PureWindowsPath(value).drive)
    for mount in sorted(mounts, key=lambda item: len(item["local"]), reverse=True):
        local = mount["local"]
        if windows:
            source, root = PureWindowsPath(value), PureWindowsPath(local)
        else:
            source, root = Path(value), Path(local)
        try:
            suffix = source.relative_to(root)
        except ValueError:
            continue
        return str(PurePosixPath(mount["remote"]).joinpath(*suffix.parts))
    if required:
        raise ValueError(f"No execution workspace mapping for: {value}")
    return value


def command_for(profile: dict | None, argv: list[str], *, cwd=None, env=None,
                path_replacements: dict[str, str] | None = None) -> PlacedCommand:
    """Construct a command only; do not install tools or submit jobs.

    Container mounts provide filesystem sharing. SSH mappings describe already
    synchronized locations: this function intentionally performs no upload.
    Remote argv is shell-quoted because OpenSSH accepts a remote command string.
    Credentials remain in the operating system's SSH configuration/agent.
    """
    profile = dict(profile or {"kind": "native"})
    kind = profile.get("kind", "native")
    allowed = {"kind", "mounts", "image", "runtime", "platform", "user", "host", "ssh", "port", "identity_file", "tool_environment"}
    unknown = set(profile) - allowed
    if unknown:
        raise ValueError(f"Unknown execution settings: {', '.join(sorted(unknown))}")
    if "tool_environment" in profile and profile["tool_environment"] != "mise":
        raise ValueError("The only supported upstream tool environment is mise")
    if not argv or any(not isinstance(x, str) or "\0" in x for x in argv):
        raise ValueError("Execution command must contain valid string arguments")
    replacements = dict(path_replacements or {})
    if any(not isinstance(key, str) or not key or not isinstance(value, str) or "\0" in key + value
           for key, value in replacements.items()):
        raise ValueError("Path replacements require nonempty string tokens and valid string paths")
    def replace_paths(argument):
        for token, path in replacements.items():
            argument = argument.replace(token, path)
        return argument
    environment = {key: replace_paths(value) if isinstance(value, str) else value
                   for key, value in dict(env or {}).items()}
    if kind == "native":
        if set(profile) - {"kind"}:
            raise ValueError("Native execution does not accept container or SSH fields")
        return PlacedCommand([replace_paths(argument) for argument in argv], str(cwd) if cwd is not None else None, environment)
    if kind not in {"container", "ssh"}:
        raise ValueError(f"Unsupported execution provider: {kind}")
    mounts = profile.get("mounts", [])
    if not isinstance(mounts, list):
        raise ValueError("Execution mounts must be a list")
    for mount in mounts:
        if not isinstance(mount, dict) or set(mount) - {"local", "remote", "read_only"} or not {"local", "remote"} <= set(mount):
            raise ValueError("Each mount requires local and remote paths")
        local, remote = mount["local"], mount["remote"]
        if not isinstance(local, str) or not isinstance(remote, str) or not (Path(local).is_absolute() or PureWindowsPath(local).is_absolute()) or not PurePosixPath(remote).is_absolute() or ".." in PurePosixPath(remote).parts:
            raise ValueError("Execution mappings require absolute host and POSIX remote paths")
        if any(c in local + remote for c in ("\0", "\n", ",")):
            raise ValueError("Execution mapping contains an unsupported path character")
    mapped_cwd = _mapped(str(cwd), mounts, required=True) if cwd is not None else None
    mapped_argv = []
    for index, argument in enumerate(argv):
        absolute = Path(argument).is_absolute() or PureWindowsPath(argument).is_absolute()
        # The executable names the destination runtime; data paths name the host.
        if index > 0 and "=" in argument and (argument.startswith("-") or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", argument)):
            option, value = argument.split("=", 1)
            value_absolute = Path(value).is_absolute() or PureWindowsPath(value).is_absolute()
            mapped_argv.append(option + "=" + _mapped(value, mounts, required=value_absolute))
        else:
            mapped_argv.append(_mapped(argument, mounts, required=absolute and index > 0))
    # Embedded command-template paths are replaced only after ordinary host-path
    # mapping and before SSH quoting; combined plusargs retain their argv identity.
    mapped_argv = [replace_paths(argument) for argument in mapped_argv]
    if profile.get("tool_environment") == "mise":
        mapped_argv = ["mise", "exec", "--", *mapped_argv]
    if any(not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key) or not isinstance(value, str) or "\0" in value for key, value in environment.items()):
        raise ValueError("Execution environment requires valid variable names and string values")
    if kind == "container":
        if set(profile) & {"host", "ssh", "port", "identity_file"}:
            raise ValueError("Container execution cannot contain SSH settings")
        image = profile.get("image", "")
        if not isinstance(image, str) or not re.fullmatch(r"(?:[^\s]+@)?sha256:[a-fA-F0-9]{64}", image):
            raise ValueError("Container images must be pinned by SHA-256 digest")
        result = [profile.get("runtime", "docker"), "run", "--rm", "--init"]
        for field in ("platform", "user"):
            if field in profile:
                result += [f"--{field}", str(profile[field])]
        for mount in mounts:
            specification = f"type=bind,source={mount['local']},target={mount['remote']}"
            if mount.get("read_only", False):
                specification += ",readonly"
            result += ["--mount", specification]
        if mapped_cwd:
            result += ["--workdir", mapped_cwd]
        for key, value in environment.items():
            result += ["--env", f"{key}={value}"]
        result += [image, *mapped_argv]
        return PlacedCommand(result, None, {}, False, kind)
    if set(profile) & {"image", "runtime", "platform", "user"}:
        raise ValueError("SSH execution cannot contain container settings")
    host = profile.get("host", "")
    if not isinstance(host, str) or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.@:\[\]-]*", host):
        raise ValueError("SSH host must be a valid alias or user@host")
    result = [profile.get("ssh", "ssh"), "-T", "-o", "BatchMode=yes"]
    if "port" in profile:
        port = profile["port"]
        if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
            raise ValueError("SSH port must be between 1 and 65535")
        result += ["-p", str(port)]
    if "identity_file" in profile:
        result += ["-i", str(profile["identity_file"])]
    remote_command = "exec " + shlex.join(["env", *[f"{k}={v}" for k, v in environment.items()], *mapped_argv])
    if mapped_cwd:
        remote_command = f"cd -- {shlex.quote(mapped_cwd)} && {remote_command}"
    result += [host, remote_command]
    return PlacedCommand(result, None, {}, True, kind)


def operational_status(command: PlacedCommand, result) -> str:
    """Classify transport outcome without claiming architectural correctness."""
    if command.remote and (result.cancelled or result.timed_out or result.returncode == 255):
        return "UNKNOWN"
    if result.cancelled:
        return "CANCELLED"
    if result.timed_out:
        return "TIMEOUT"
    return "COMPLETED" if result.returncode == 0 else "ERROR"


def map_workspace_path(profile: dict | None, path) -> str:
    """Map a path embedded in a request document to the destination workspace."""
    profile = profile or {"kind": "native"}
    if profile.get("kind", "native") == "native":
        return str(Path(path).resolve())
    return _mapped(str(Path(path).resolve()), profile.get("mounts", []), required=True)
