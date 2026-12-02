#!/usr/bin/env python3
"""Double-click friendly, local-only console launcher."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
import venv
import webbrowser
from common.subprocesses import background_creation_flags, background_python_options
from web_console.settings import project_fingerprint, user_state_dir
from web_console.revision import source_revision

PROJECT = Path(__file__).resolve().parent


def candidate_ports(first: int):
    if not 1 <= first <= 65515:
        raise ValueError("Choose a port between 1 and 65515")
    return range(first, first + 20)


def is_same_project(health: dict, fingerprint: str, revision: str | None = None) -> bool:
    return (isinstance(health, dict) and health.get("status") == "ready" and health.get("access_scope") == "local"
            and health.get("project_fingerprint") == fingerprint
            and (revision is None or health.get("source_revision") == revision))


def read_health(port: int):
    try:
        # Do not forward localhost discovery through a configured network proxy.
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(f"http://127.0.0.1:{port}/api/health", timeout=0.4) as stream:
            return json.loads(stream.read(8192))
    except (OSError, ValueError, urllib.error.URLError):
        return None


def select_port(first: int):
    fingerprint = project_fingerprint(PROJECT)
    revision = source_revision(PROJECT)
    free = None
    # Find an existing project instance before selecting a free port.
    for port in candidate_ports(first):
        health = read_health(port)
        if health and is_same_project(health, fingerprint):
            if not is_same_project(health, fingerprint, revision):
                raise RuntimeError("This project's console is running a different or unverified source revision. "
                                   "Stop its service before restarting; active workers are not stopped automatically.")
            return port, True
        if free is None:
            try:
                with socket.socket() as probe:
                    probe.bind(("127.0.0.1", port))
                free = port
            except OSError:
                pass
    if free is None:
        raise RuntimeError("All console ports are occupied; choose another --port")
    return free, False


def bootstrap():
    print("Preparing the framework-owned web environment...", flush=True)
    managed = PROJECT / ".web-venv"
    ownership = managed / "riscv-console-owned.json"
    expected = {"owner": "riscv-test-framework-web", "project": str(PROJECT), "exclusive": True}
    if managed.is_symlink():
        raise RuntimeError("The managed web environment must not be a symbolic link")
    if managed.exists():
        try:
            existing = json.loads(ownership.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise RuntimeError("The existing .web-venv is not registered as exclusively owned by this project") from error
        if existing != expected:
            raise RuntimeError("The existing web environment belongs to another installation")
    else:
        managed.mkdir(mode=0o700)
        ownership.write_text(json.dumps(expected) + "\n", encoding="utf-8")
    executable = managed / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not executable.is_file():
        print("Creating the framework-owned web environment...", flush=True)
        venv.EnvBuilder(with_pip=True).create(managed)
    else:
        print("Reusing the framework-owned web environment: " + str(executable), flush=True)
    requirements = PROJECT / "requirements-web.txt"
    requirement_hash = hashlib.sha256(requirements.read_bytes()).hexdigest()
    marker = managed / "requirements.sha256"
    print("Checking web-console requirements...", flush=True)
    if not marker.exists() or marker.read_text().strip() != requirement_hash:
        print("Installing web-console dependencies into its own environment...", flush=True)
        subprocess.run([str(executable), "-m", "pip", "install", "-r", str(requirements)], check=True, cwd=PROJECT)
        marker.write_text(requirement_hash + "\n", encoding="utf-8")
    print("Web environment preparation is complete; checking service imports next.", flush=True)
    return executable


def stop_startup_child(child):
    """Bound startup cleanup to the process handle created by this launcher."""
    if child.poll() is not None:
        return
    child.terminate()
    try:
        child.wait(timeout=3)
    except subprocess.TimeoutExpired:
        child.kill()
        child.wait(timeout=3)


def start_background(port, *, state_dir=None, no_browser=False, timeout=30):
    """Detach one server and wait for its actual project/source health identity."""
    fingerprint, revision = project_fingerprint(PROJECT), source_revision(PROJECT)
    state_dir = Path(state_dir or user_state_dir()).expanduser().resolve()
    log_dir = state_dir / "service-logs" / fingerprint
    log_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    if log_dir.is_symlink():
        raise RuntimeError("The private service-log directory must not be a symbolic link")
    log_path = log_dir / ("console-" + uuid.uuid4().hex + ".log")
    descriptor = os.open(log_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    command = [sys.executable, "-B", "-u", str(Path(__file__).resolve()), "--no-bootstrap", "--no-browser",
               "--_serve", "--port", str(port), "--state-dir", str(state_dir)]
    options = {"cwd": str(PROJECT), "stdin": subprocess.DEVNULL, "stderr": subprocess.STDOUT,
               "close_fds": True, "env": {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUNBUFFERED": "1",
                                           "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8:backslashreplace"}}
    if os.name == "nt":
        options["creationflags"] = background_creation_flags(new_process_group=True, detached=True)
    else:
        options["start_new_session"] = True
    options.update(background_python_options(command, env=options["env"]))
    print(f"Starting the background console. Startup log: {log_path}", flush=True)
    child = None
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", errors="backslashreplace") as log:
            child = subprocess.Popen(command, stdout=log, **options)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            code = child.poll()
            if code is not None:
                raise RuntimeError(f"Background console exited with code {code} before becoming ready")
            if is_same_project(read_health(port), fingerprint, revision):
                break
            time.sleep(0.1)
        else:
            raise RuntimeError("Background console did not become ready with the expected project/source revision")
    except (Exception, KeyboardInterrupt) as error:
        cleanup = ""
        if child is not None:
            try:
                stop_startup_child(child)
            except (OSError, subprocess.TimeoutExpired):
                cleanup = " Child termination could not be confirmed."
        if isinstance(error, KeyboardInterrupt):
            print(f"Startup interrupted.{cleanup} Startup log: {log_path}", file=sys.stderr, flush=True)
            raise
        raise RuntimeError(f"{error}.{cleanup} Startup log: {log_path}") from error
    url = f"http://127.0.0.1:{port}"
    print(f"Console ready: {url}\nStartup log: {log_path}", flush=True)
    if not no_browser:
        webbrowser.open(url)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--no-bootstrap", action="store_true", help="Use the current Python environment")
    parser.add_argument("--state-dir", type=Path)
    parser.add_argument("--background", action="store_true", help="Start a detached console and return after verified readiness")
    parser.add_argument("--_serve", action="store_true", help=argparse.SUPPRESS)
    original_arguments = list(sys.argv[1:] if argv is None else argv)
    args = parser.parse_args(original_arguments)
    if args._serve and (args.background or not args.no_bootstrap):
        parser.error("The internal server mode requires --no-bootstrap and cannot use --background")
    print("Starting the RISC-V Test Framework console. Please wait...", flush=True)
    print(f"Checking Python {sys.version.split()[0]}: {sys.executable}", flush=True)
    if sys.version_info < (3, 11):
        raise RuntimeError("Python 3.11 or later is required")
    print("Checking the local service, source revision and available ports...", flush=True)
    port, existing = (next(iter(candidate_ports(args.port))), False) if args._serve else select_port(args.port)
    url = f"http://127.0.0.1:{port}"
    if existing:
        print(f"Opening the existing project console: {url}", flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        return 0
    print(f"Local port {port} is available.", flush=True)
    if not args.no_bootstrap:
        executable = bootstrap()
        command = [str(executable), "-u", str(Path(__file__).resolve()), *original_arguments, "--no-bootstrap", "--port", str(port)]
        print("Starting the service with the prepared environment...", flush=True)
        return subprocess.call(command, cwd=PROJECT)
    print("Checking service dependencies...", flush=True)
    missing = [name for name in ("fastapi", "uvicorn", "multipart", "yaml") if importlib.util.find_spec(name) is None]
    if missing:
        raise RuntimeError("Missing console dependencies: " + ", ".join(missing) + ". Run the launcher without --no-bootstrap.")
    if args.background:
        return start_background(port, state_dir=args.state_dir, no_browser=args.no_browser)
    import uvicorn
    from web_console.app import create_app
    holder = {}
    def shutdown():
        holder["server"].should_exit = True
    app = create_app(project_dir=PROJECT, state_dir=args.state_dir, shutdown_callback=shutdown)
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="info", proxy_headers=False)
    server = uvicorn.Server(config)
    holder["server"] = server
    def when_ready():
        for _ in range(100):
            if server.should_exit:
                return
            health = read_health(port)
            if health and is_same_project(health, project_fingerprint(PROJECT), source_revision(PROJECT)):
                print(f"Console ready: {url}", flush=True)
                if not args.no_browser:
                    print("Opening the console in your browser...", flush=True)
                    webbrowser.open(url)
                return
            time.sleep(0.1)
    threading.Thread(target=when_ready, daemon=True).start()
    print(f"Starting the local console at {url}." + ("" if args._serve else " Keep this terminal open."), flush=True)
    server.run()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"Console startup failed: {error}", file=sys.stderr)
        raise SystemExit(1)
