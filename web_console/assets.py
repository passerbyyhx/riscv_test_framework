"""Versioned local test assets and non-executing availability checks."""
from __future__ import annotations

import ast
from datetime import datetime, timezone
import hashlib
from common.hashing import sha256_file
from common.subprocesses import background_creation_flags, background_python_options
import importlib.util
import io
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import signal
import stat
import subprocess
import sys
import threading
import uuid
import zipfile

MAX_UPLOAD = 16 * 1024 * 1024
MAX_EXPANDED = 32 * 1024 * 1024
MAX_MEMBERS = 128
ALLOWED_SUFFIXES = {'.py', '.c', '.h', '.s', '.json', '.yaml', '.yml', '.txt', '.md', '.ld'}
EXECUTABLE_SUFFIXES = {'.py': 'python', '.c': 'c', '.s': 'assembly'}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_name(path.name + '.pending-' + uuid.uuid4().hex)
    pending.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    pending.replace(path)


def _read_mapping(path):
    text = Path(path).read_text(encoding='utf-8-sig')
    if Path(path).suffix.lower() in {'.yaml', '.yml'}:
        import yaml
        value = yaml.safe_load(text)
    else:
        value = json.loads(text, parse_constant=lambda value: (_ for _ in ()).throw(ValueError(f'Invalid number: {value}')))
    json.dumps(value, allow_nan=False)
    return value


def _relative(name):
    if not isinstance(name, str) or not name or '\\' in name or any(ord(c) < 32 or ord(c) == 127 for c in name):
        raise ValueError('Asset paths must be non-empty relative POSIX paths')
    path = PurePosixPath(name)
    if not path.parts or path.is_absolute() or any(part in {'', '.', '..'} or ':' in part for part in name.split('/')):
        raise ValueError(f'Unsafe asset path: {name}')
    if len(name) > 240 or not path.parts:
        raise ValueError('Asset path is too long')
    return path.as_posix()


def _asset_file(root, name):
    name = _relative(name)
    path = (Path(root) / name).resolve()
    if not path.is_relative_to(Path(root).resolve()) or not path.is_file() or path.is_symlink():
        raise ValueError(f'Asset file is missing or outside its bundle: {name}')
    return path


def load_cases(root, manifest):
    """Read independent expected values; the executed program receives inputs only."""
    name = manifest.get('data')
    if not name:
        raise ValueError('A dataset with independent expected values is required; upload a bundle with manifest.json and data')
    data = _read_mapping(_asset_file(root, name))
    rows = data.get('cases') if isinstance(data, dict) else data
    if not isinstance(rows, list) or not rows or len(rows) > 100000:
        raise ValueError('Dataset must contain 1 to 100000 case records')
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get('id'), str) or not row['id'].strip():
            raise ValueError('Each case requires a non-empty string id')
        identity = row['id']
        if identity in seen or len(identity) > 200 or any(ord(c) < 32 for c in identity):
            raise ValueError('Case IDs must be unique and contain no control characters')
        seen.add(identity)
        if 'expected' not in row:
            raise ValueError(f'{identity}: independent expected value is required')
        if 'input' in row and not isinstance(row['input'], dict):
            raise ValueError(f'{identity}: input must be an object')
    json.dumps(rows, allow_nan=False)
    return rows


def clean_environment(work_dir):
    """Avoid passing database tokens and unrelated environment secrets to test code."""
    allowed = {'PATH', 'SYSTEMROOT', 'SystemRoot', 'WINDIR', 'COMSPEC', 'PATHEXT', 'LANG', 'LC_ALL'}
    environment = {key: value for key, value in os.environ.items() if key in allowed}
    work_dir = Path(work_dir)
    for name in ('home', 'tmp'):
        (work_dir / name).mkdir(parents=True, exist_ok=True)
    environment.update(HOME=str(work_dir / 'home'), USERPROFILE=str(work_dir / 'home'),
                       TMPDIR=str(work_dir / 'tmp'), TEMP=str(work_dir / 'tmp'), TMP=str(work_dir / 'tmp'),
                       PYTHONUNBUFFERED='1', PYTHONDONTWRITEBYTECODE='1')
    return environment


def finalize_execution_workspace(output_dir, processes_stopped, reason=''):
    """Parent-owned preservation and cleanup, including workers killed mid-run."""
    from execution.workspace import RunWorkspace
    output_dir = Path(output_dir)
    workspace = RunWorkspace.load(output_dir)
    if workspace is None:
        return None
    try:
        report = json.loads((output_dir / 'report.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        report = None
    if isinstance(report, dict):
        details = report.get('details', {})
        if (report.get('status') == 'UNKNOWN' or isinstance(details, dict)
                and (details.get('error_type') == 'ProcessCleanupError' or details.get('cleanup_deferred'))):
            processes_stopped = False
            reason = 'Worker evidence requires reconciliation or preservation before cleanup'
    preserved = []
    if processes_stopped is True and workspace.path.exists():
        try:
            workspace.verify()
            project = workspace.path / 'idf_project'
            if project.exists():
                from web_console.asset_worker import _preserve_firmware
                preserved = _preserve_firmware(project, output_dir)
        except (OSError, ValueError) as error:
            processes_stopped = False
            reason = f'Cannot preserve owned firmware evidence: {error}'
    result = workspace.cleanup(processes_stopped, reason)
    if preserved:
        result['preserved_artifacts'] = preserved
    return result


def compiler_spec(root, manifest, output_dir):
    build = manifest.get('build', {})
    if not isinstance(build, dict):
        raise ValueError('build must be an object')
    compiler = build.get('compiler', 'cc')
    if not isinstance(compiler, str) or not re.fullmatch(r'(?:[A-Za-z0-9_.+\-]+-)?(?:gcc|g\+\+|clang|clang\+\+|cc|c\+\+)(?:-\d+)?(?:\.exe)?', Path(compiler).name):
        raise ValueError('A supported C compiler command is required')
    executable = shutil.which(compiler)
    if not executable:
        raise ValueError(f'Required compiler is unavailable: {compiler}')
    sources = build.get('sources', [manifest['entry']])
    if not isinstance(sources, list) or not sources or len(sources) > 32:
        raise ValueError('build.sources must contain 1 to 32 files')
    source_paths = []
    for source in sources:
        path = _asset_file(root, source)
        if path.suffix.lower() not in {'.c', '.s'}:
            raise ValueError('Build sources must be C or assembly files')
        source_paths.append(str(path))
    flags = build.get('flags', [])
    if not isinstance(flags, list) or len(flags) > 64:
        raise ValueError('build.flags must be a bounded list')
    flag_pattern = r'-(?:O[0-3sgz]|g\d?|W[A-Za-z0-9_\-]+|std=[A-Za-z0-9+]+|m[A-Za-z0-9_.=+\-]+|D[A-Za-z_][A-Za-z0-9_]*(?:=[A-Za-z0-9_+.\-]+)?|f(?:no-)?[A-Za-z0-9_\-]+)'
    if any(not isinstance(flag, str) or not re.fullmatch(flag_pattern, flag) or flag.startswith('-fplugin') for flag in flags):
        raise ValueError('Unsupported compiler flag; output paths, response files and compiler plugins are not accepted')
    target = manifest.get('target', {})
    if not isinstance(target, dict):
        raise ValueError('target must be an object')
    compile_only = target.get('backend', 'host') == 'compile-only'
    if compile_only and len(source_paths) != 1:
        raise ValueError('Compile-only mode currently accepts one translation unit')
    output = Path(output_dir) / ('program.o' if compile_only else ('program.exe' if os.name == 'nt' else 'program'))
    argv = [executable, *flags, '-I', str(root), *(['-c'] if compile_only else []), *source_paths, '-o', str(output)]
    return argv, output


def idf_dependency_status(project_dir):
    """Inspect configured SDK paths without executing uploaded code or installing tools."""
    saved = Path(project_dir) / '.toolchains' / 'native-paths.json'
    try:
        configured = json.loads(saved.read_text(encoding='utf-8')) if saved.is_file() else {}
        if not isinstance(configured, dict):
            raise ValueError('SDK path configuration is not an object')
    except (OSError, ValueError):
        return False, 'Native SDK path configuration is unreadable or invalid'
    sdk = configured.get('idf_path') or os.environ.get('IDF_PATH')
    if not sdk or not (Path(sdk) / 'tools' / 'idf.py').is_file():
        return False, 'ESP-IDF is unavailable; configure/install the native SDK before a board run'
    if importlib.util.find_spec('serial') is None:
        return False, 'pyserial is unavailable in the console Python environment'
    return True, 'Configured ESP-IDF entrypoint and pyserial are available; build/flash have not run'


class AssetStore:
    def __init__(self, state_dir, project_dir):
        self.state_dir = Path(state_dir).resolve()
        self.project_dir = Path(project_dir).resolve()
        self.root = self.state_dir / 'assets'
        self.root.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()

    def _directory(self, identity):
        if not isinstance(identity, str) or not re.fullmatch(r'[0-9a-f]{24}', identity):
            raise ValueError('Invalid asset identity')
        path = self.root / identity
        if not path.is_dir() or path.is_symlink():
            raise FileNotFoundError('Asset not found')
        return path

    def upload(self, filename, content):
        if not isinstance(filename, str) or len(filename) > 160 or filename != PurePosixPath(filename).name or '\\' in filename:
            raise ValueError('Upload filename must be a simple filename')
        _relative(filename)
        if not isinstance(content, bytes) or not content or len(content) > MAX_UPLOAD:
            raise ValueError('Upload must contain 1 byte to 16 MiB')
        suffix = Path(filename).suffix.lower()
        if suffix != '.zip' and suffix not in ALLOWED_SUFFIXES:
            raise ValueError('Supported uploads: Python, C, assembly, JSON/YAML data, or ZIP bundles')
        digest = hashlib.sha256(content).hexdigest()
        identity = hashlib.sha256(filename.encode() + b'\0' + content).hexdigest()[:24]
        with self._lock:
            destination = self.root / identity
            if (destination / 'metadata.json').exists():
                return {**self.get_asset(identity), 'deduplicated': True}
            staging = self.root / ('upload-' + uuid.uuid4().hex)
            files_root = staging / 'files'
            files_root.mkdir(parents=True)
            try:
                names = []
                if suffix == '.zip':
                    try:
                        archive = zipfile.ZipFile(io.BytesIO(content))
                    except zipfile.BadZipFile as error:
                        raise ValueError('Invalid ZIP archive') from error
                    with archive:
                        members = archive.infolist()
                        if len(members) > MAX_MEMBERS:
                            raise ValueError('ZIP has too many members')
                        total, folded = 0, set()
                        for member in members:
                            name = _relative(member.filename.rstrip('/'))
                            mode = member.external_attr >> 16
                            if stat.S_ISLNK(mode) or (mode and stat.S_IFMT(mode) not in {0, stat.S_IFREG, stat.S_IFDIR}):
                                raise ValueError('ZIP links and special files are not allowed')
                            if member.flag_bits & 1:
                                raise ValueError('Encrypted ZIP archives are not supported')
                            if name.casefold() in folded:
                                raise ValueError('ZIP contains duplicate or case-colliding paths')
                            folded.add(name.casefold())
                            if member.is_dir():
                                continue
                            if Path(name).suffix.lower() not in ALLOWED_SUFFIXES:
                                raise ValueError(f'Unsupported bundle member: {name}')
                            total += member.file_size
                            if total > MAX_EXPANDED or member.file_size > MAX_UPLOAD or member.file_size > max(member.compress_size, 1) * 250:
                                raise ValueError('ZIP expanded size or compression ratio exceeds limit')
                            target = files_root / name
                            target.parent.mkdir(parents=True, exist_ok=True)
                            target.write_bytes(archive.read(member))
                            names.append(name)
                else:
                    (files_root / filename).write_bytes(content)
                    names.append(filename)
                if not names:
                    raise ValueError('Archive contains no supported files')
                manifest_path = files_root / 'manifest.json'
                if manifest_path.exists():
                    manifest = _read_mapping(manifest_path)
                    if not isinstance(manifest, dict):
                        raise ValueError('manifest.json must contain an object')
                else:
                    entries = [name for name in names if Path(name).suffix.lower() in EXECUTABLE_SUFFIXES]
                    if len(entries) > 1:
                        raise ValueError('Bundles with multiple programs require manifest.json')
                    entry = entries[0] if entries else names[0]
                    datasets = [name for name in names if Path(name).suffix.lower() in {'.json', '.yaml', '.yml'} and name != 'manifest.json']
                    manifest = {'schema_version': '1.0', 'kind': EXECUTABLE_SUFFIXES.get(Path(entry).suffix.lower(), 'data'), 'entry': entry,
                                'target': {'backend': 'host'}}
                    if entries and len(datasets) == 1:
                        manifest['data'] = datasets[0]
                versions = [row['version'] for row in self.list_assets() if row.get('filename') == filename]
                metadata = {'id': identity, 'asset_id': identity, 'filename': filename, 'name': manifest.get('name', filename),
                            'sha256': digest, 'size_bytes': len(content), 'files': names, 'version': max(versions, default=0) + 1,
                            'kind': manifest.get('kind', 'unknown'), 'created_at': _now(), 'manifest': manifest,
                            'file_sha256': {name: sha256_file(files_root / name) for name in names},
                            'status': 'NOT_VALIDATED', 'hardware_tested': False}
                _write(staging / 'metadata.json', metadata)
                staging.rename(destination)
                return metadata
            except (zipfile.BadZipFile, RuntimeError, EOFError, NotADirectoryError, FileExistsError) as error:
                shutil.rmtree(staging, ignore_errors=True)
                raise ValueError('Invalid ZIP contents or conflicting member paths') from error
            except Exception:
                shutil.rmtree(staging, ignore_errors=True)
                raise

    def list_assets(self):
        assets = []
        for path in self.root.glob('*/metadata.json'):
            if not re.fullmatch(r'[0-9a-f]{24}', path.parent.name):
                continue
            try:
                assets.append(json.loads(path.read_text(encoding='utf-8')))
            except (OSError, ValueError):
                continue
        return sorted(assets, key=lambda row: row.get('created_at', ''), reverse=True)

    def get_asset(self, identity):
        directory = self._directory(identity)
        return json.loads((directory / 'metadata.json').read_text(encoding='utf-8'))

    def validate(self, identity, execute=False, target=None):
        directory = self._directory(identity)
        metadata = self.get_asset(identity)
        manifest, root = metadata['manifest'], directory / 'files'
        names = ('files', 'data', 'syntax', 'dependencies', 'contract', 'target', 'compile', 'offline', 'hardware')
        layers = {name: {'status': 'NOT_RUN'} for name in names}
        result = {'id': identity, 'asset_id': identity, 'status': 'NOT_READY', 'layers': layers,
                  'hardware_tested': False, 'validated_at': _now()}
        def set_layer(name, status, message):
            layers[name] = {'status': status, 'message': message}
        try:
            if manifest.get('schema_version') != '1.0':
                raise ValueError('Unsupported manifest schema_version; expected 1.0')
            if manifest.get('kind') not in {'python', 'c', 'assembly', 'data'}:
                raise ValueError('Unsupported asset kind')
            entry = _asset_file(root, manifest.get('entry', ''))
            kind = manifest['kind']
            if kind != 'data' and EXECUTABLE_SUFFIXES.get(entry.suffix.lower()) != kind:
                raise ValueError('Manifest kind does not match entry file type')
            for field in ('build', 'run'):
                if field in manifest and not isinstance(manifest[field], dict):
                    raise ValueError(f'{field} must be an object')
            for name, expected_hash in metadata.get('file_sha256', {}).items():
                if sha256_file(_asset_file(root, name)) != expected_hash:
                    raise ValueError('Stored asset changed; upload a new version before validation or execution')
            set_layer('files', 'PASS', f'{len(metadata["files"])} supported files are stored')
        except (ValueError, OSError) as error:
            set_layer('files', 'FAIL', str(error))
            return self._persist_validation(directory, metadata, result)
        if kind == 'data':
            try:
                rows = load_cases(root, {'data': manifest['entry']})
                set_layer('data', 'PASS', f'{len(rows)} unique cases with independent expected values')
                result['status'] = 'DATA_VALID'
            except (ValueError, OSError, TypeError) as error:
                set_layer('data', 'FAIL', str(error))
            return self._persist_validation(directory, metadata, result)
        try:
            rows = load_cases(root, manifest)
            set_layer('data', 'PASS', f'{len(rows)} unique cases with independent expected values')
        except (ValueError, OSError, TypeError) as error:
            set_layer('data', 'FAIL', str(error))
        if kind == 'python':
            try:
                tree = ast.parse(entry.read_text(encoding='utf-8-sig'), filename=entry.name)
                set_layer('syntax', 'PASS', 'Python source parsed without importing or executing it')
                functions = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'run_tests']
                if len(functions) != 1 or len(functions[0].args.args) != 2 or functions[0].args.vararg or functions[0].args.kwarg:
                    raise ValueError('Structured Python contract requires run_tests(data, context)')
                set_layer('contract', 'PASS', 'run_tests(data, context) is declared; its runtime output is not yet verified')
            except (SyntaxError, UnicodeError, ValueError, RecursionError) as error:
                if layers['syntax']['status'] != 'PASS':
                    set_layer('syntax', 'FAIL', str(error))
                else:
                    set_layer('contract', 'FAIL', str(error))
            set_layer('dependencies', 'UNVERIFIED', 'Python imports are resolved only during explicit worker execution; no dependencies are installed')
        else:
            set_layer('syntax', 'NOT_RUN', 'C/assembly syntax requires an explicit compiler invocation')
            requested_target = target if target is not None else manifest.get('target', {})
            if isinstance(requested_target, dict) and requested_target.get('backend') == 'esp-idf-serial':
                available, message = idf_dependency_status(self.project_dir)
                set_layer('dependencies', 'PASS' if available else 'BLOCKED', message)
                set_layer('contract', 'UNVERIFIED', 'ESP-IDF sources must expose asset_evaluate(id, input_json, actual_json, capacity); link and serial protocol remain unverified')
            else:
                try:
                    compiler_spec(root, manifest, directory / 'validation')
                    set_layer('dependencies', 'PASS', 'Declared compiler and source files are available; no compile has run')
                except ValueError as error:
                    set_layer('dependencies', 'BLOCKED', str(error))
                set_layer('contract', 'UNVERIFIED', 'Program must emit JSON-lines actual values; output remains unverified until execution')
        declared_target = target if target is not None else manifest.get('target', {'backend': 'host'})
        if not isinstance(declared_target, dict):
            set_layer('target', 'FAIL', 'target must be an object')
        else:
            backend = declared_target.get('backend', 'host')
            architecture = declared_target.get('architecture')
            if architecture is not None and not isinstance(architecture, str):
                set_layer('target', 'FAIL', 'target.architecture must be a string')
            elif backend == 'esp-idf-serial' and kind in {'c', 'assembly'}:
                if declared_target.get('chip', 'esp32c6') != 'esp32c6':
                    set_layer('target', 'UNSUPPORTED', 'The uploaded ESP-IDF adapter currently supports chip esp32c6 only')
                else:
                    set_layer('target', 'PASS', 'Explicit ESP32-C6 build/flash/serial adapter; no hardware operation has run')
            elif backend not in {'host', 'compile-only'}:
                set_layer('target', 'UNSUPPORTED', 'No uploaded-program board execution adapter is configured. Native ESP32 instruction-group replay does not execute arbitrary uploads.')
            elif kind == 'python' and backend != 'host':
                set_layer('target', 'UNSUPPORTED', 'Python structured assets support host execution only')
            elif architecture and architecture.casefold() != platform.machine().casefold() and backend == 'host':
                set_layer('target', 'UNSUPPORTED', f'Host architecture is {platform.machine()}; use compile-only for cross-compilation')
            else:
                set_layer('target', 'PASS', f'{backend} capability selected; hardware validation remains NOT_RUN')
        blocking = {'FAIL', 'BLOCKED', 'UNSUPPORTED'}
        result['status'] = 'READY_FOR_EXECUTION' if not any(layers[name]['status'] in blocking for name in names) else 'NOT_READY'
        result = self._persist_validation(directory, metadata, result)
        if execute:
            if isinstance(declared_target, dict) and declared_target.get('backend') == 'esp-idf-serial':
                raise ValueError('Hardware execution requires an explicit Run with a selected board; validation does not flash devices')
            spec = self.execution_spec(identity, {'target': declared_target})
            from backends.native import verify_command_cleanup
            from execution.process import ProcessCleanupError, _terminate
            from execution.workspace import RunWorkspace
            workspace = RunWorkspace.load(Path(spec['report_path']).parent)
            process, report = None, None
            processes_stopped = True  # No process exists until Popen succeeds.
            try:
                log_path = Path(spec['report_path']).parent / 'validation-worker.log'
                with log_path.open('wb') as log:
                    process = subprocess.Popen(spec['argv'], cwd=spec['cwd'], **background_python_options(spec['argv'], env=spec['env']), stdout=log,
                                               stderr=subprocess.STDOUT, start_new_session=os.name != 'nt',
                                               creationflags=background_creation_flags(new_process_group=True))
                    processes_stopped = False
                    try:
                        returncode = process.wait(timeout=spec['timeout_s'] + 5)
                    except subprocess.TimeoutExpired:
                        _terminate(process)
                        verify_command_cleanup(Path(spec['report_path']).parent)
                        processes_stopped = True
                        raise
                    if type(returncode) is not int:
                        raise ProcessCleanupError('Validation worker exit code is unconfirmed')
                    verify_command_cleanup(Path(spec['report_path']).parent)
                    processes_stopped = True
                report_path = Path(spec['report_path'])
                report = json.loads(report_path.read_text(encoding='utf-8')) if report_path.exists() else None
                if report is not None and not isinstance(report, dict):
                    report = None
                    raise ValueError('Validation worker report must be an object')
                if report is None:
                    set_layer('offline', 'ERROR', 'Worker exited without a report')
                    result['status'] = 'ERROR'
                else:
                    if (report.get('status') == 'UNKNOWN'
                            or report.get('details', {}).get('error_type') == 'ProcessCleanupError'
                            or report.get('details', {}).get('cleanup_deferred')):
                        processes_stopped = False
                    result['report'] = report
                    layers['compile'] = report.get('validation', {}).get('compile', layers['compile'])
                    layers['offline'] = {'status': report['status'], 'message': 'Explicit host worker execution; not a hardware validation'}
                    result['status'] = 'EXECUTED'
            except subprocess.TimeoutExpired:
                set_layer('offline', 'TIMEOUT', 'Validation worker exceeded its time limit')
                result['status'] = 'ERROR'
            except ProcessCleanupError:
                processes_stopped = False
                raise
            except BaseException:
                if process is not None and not processes_stopped:
                    try:
                        _terminate(process)
                        verify_command_cleanup(Path(spec['report_path']).parent)
                        processes_stopped = True
                    except (OSError, subprocess.TimeoutExpired, ProcessCleanupError):
                        raise ProcessCleanupError('Validation worker termination is unconfirmed')
                raise
            finally:
                if workspace is not None:
                    try:
                        cleanup = finalize_execution_workspace(Path(spec['report_path']).parent,
                            processes_stopped, 'Validation worker lifecycle finished')
                    except Exception as error:
                        cleanup = {'status': 'ERROR', 'reason': str(error),
                                   'receipt_path': str(workspace.receipt_path)}
                    result['cleanup'] = cleanup
                    if report is None:
                        try:
                            candidate = json.loads(Path(spec['report_path']).read_text(encoding='utf-8'))
                            if isinstance(candidate, dict):
                                report = candidate
                        except (OSError, ValueError):
                            pass
                    if report is not None:
                        report['cleanup'] = cleanup
                        result['report'] = report
                        try:
                            _write(Path(spec['report_path']), report)
                        except OSError as error:
                            cleanup['report_write_error'] = str(error)
            self._persist_validation(directory, metadata, result)
        return result

    def _persist_validation(self, directory, metadata, result):
        with self._lock:
            _write(directory / 'validation.json', result)
            metadata['status'] = result['status']
            metadata['validation'] = result
            _write(directory / 'metadata.json', metadata)
        return result

    def execution_spec(self, identity, options=None):
        options = dict(options or {})
        directory = self._directory(identity)
        validation = self.validate(identity, execute=False, target=options.get('target'))
        if validation['status'] != 'READY_FOR_EXECUTION':
            reasons = [f"{name}: {layer.get('message', layer['status'])}" for name, layer in validation['layers'].items()
                       if layer['status'] in {'FAIL', 'BLOCKED', 'UNSUPPORTED'}]
            raise ValueError('Asset is not executable: ' + '; '.join(reasons))
        metadata = self.get_asset(identity)
        manifest = metadata['manifest']
        target = options.get('target') or manifest.get('target', {'backend': 'host'})
        board_target = target.get('backend') == 'esp-idf-serial'
        requested = options.get('timeout_s', manifest.get('run', {}).get('timeout_s', 900 if board_target else 30))
        maximum = 1800 if board_target else 300
        if isinstance(requested, bool) or not isinstance(requested, (int, float)) or not 1 <= requested <= maximum:
            raise ValueError(f'Worker timeout must be between 1 and {maximum} seconds')
        board = None
        if board_target:
            board = dict(options.get('board') or {})
            port = options.get('port') or board.get('port')
            if not isinstance(port, str) or not port.strip() or len(port) > 200 or any(ord(c) < 32 for c in port):
                raise ValueError('Select a serial board/port for the explicit ESP-IDF run')
            board.update(port=port, reconnect_attempts=3, auto_reset=False)
        # Validate all request fields before allocating an owned scratch directory.
        output_dir = Path(options.get('output_dir', directory / 'executions' / uuid.uuid4().hex)).absolute()
        report_path = output_dir / 'report.json'
        argv = [sys.executable, '-m', 'web_console.asset_worker', '--asset-dir', str(directory),
                '--project-dir', str(self.project_dir), '--output', str(report_path), '--timeout', str(requested)]
        if options.get('target'):
            argv += ['--target', json.dumps(options['target'], allow_nan=False)]
        if board_target:
            argv += ['--board', json.dumps(board, allow_nan=False)]
        from execution.workspace import RunWorkspace
        workspace = RunWorkspace.create(output_dir)
        try:
            environment = clean_environment(workspace.path)
        except BaseException:
            workspace.cleanup(True, 'Execution preparation failed before starting a process')
            raise
        if board_target:
            environment.update({key: os.environ[key] for key in ('IDF_PATH', 'IDF_TOOLS_PATH', 'IDF_PYTHON_ENV_PATH') if key in os.environ})
            default_tools = Path.home() / '.espressif'
            if 'IDF_TOOLS_PATH' not in environment and default_tools.is_dir():
                environment['IDF_TOOLS_PATH'] = str(default_tools)
        return {'argv': argv, 'cwd': str(self.project_dir), 'env': environment,
                'timeout_s': requested + 5, 'report_path': str(report_path), 'asset_id': identity,
                'workspace_path': str(workspace.path),
                'verification_scope': 'board-serial' if board_target else 'host-process', 'hardware_tested': False}
