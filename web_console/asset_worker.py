"""Explicit child-process execution for trusted local uploaded test programs.

This process separates imports from the web service. It is not a security sandbox.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
from common.hashing import sha256_file
import importlib.util
import json
import os
from pathlib import Path
import platform
import re
import signal
import shutil
import subprocess
import sys
import time
import uuid

from web_console.assets import _asset_file, _write, clean_environment, compiler_spec, load_cases


def _timestamp():
    return datetime.now(timezone.utc).isoformat()


def _emit(kind, phase='execution', **fields):
    print(json.dumps({'kind': kind, 'phase': phase, **fields}, allow_nan=False), flush=True)


def _json_key(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(',', ':'), allow_nan=False)


def _bounded_text(path, maximum=128 * 1024):
    with Path(path).open('rb') as stream:
        return stream.read(maximum).decode('utf-8', errors='replace')


def _idf_project(root, manifest, rows, output_dir, token, asset_id):
    """Generate owned glue containing inputs only, never the independent oracle."""
    project = Path(output_dir) / 'idf_project'
    component = project / 'main'
    component.mkdir(parents=True, exist_ok=True)
    sources = manifest.get('build', {}).get('sources', [manifest['entry']])
    if not isinstance(sources, list) or not sources or len(sources) > 32:
        raise ValueError('ESP-IDF build.sources must contain 1 to 32 C/assembly files')
    reserved = {'console_adapter_main.c', 'asset_adapter.h', 'asset_vectors.h'}
    for source in sources:
        if not isinstance(source, str) or not re.fullmatch(r'[A-Za-z0-9_./+\-]+', source) or Path(source).name in reserved:
            raise ValueError('ESP-IDF source paths must use simple relative names and avoid reserved adapter files')
        path = _asset_file(root, source)
        if path.suffix.lower() not in {'.c', '.s'}:
            raise ValueError('ESP-IDF build sources must be C or assembly')
    for source in root.rglob('*'):
        if source.is_file() and source.suffix.lower() in {'.c', '.s', '.h'}:
            relative = source.relative_to(root)
            if source.name in reserved:
                raise ValueError('Bundle uses a reserved adapter filename')
            destination = component / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
    quoted = ' '.join('"' + name + '"' for name in sources)
    (project / 'CMakeLists.txt').write_text('cmake_minimum_required(VERSION 3.16)\ninclude("$ENV{IDF_PATH}/tools/cmake/project.cmake")\nproject(uploaded_console_test)\n')
    (component / 'CMakeLists.txt').write_text(f'idf_component_register(SRCS {quoted} "console_adapter_main.c" INCLUDE_DIRS "." REQUIRES freertos json)\n')
    (project / 'sdkconfig.defaults').write_text('CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG=y\nCONFIG_ESP_CONSOLE_SECONDARY_NONE=y\n')
    (component / 'asset_adapter.h').write_text('#pragma once\n#include <stddef.h>\nint asset_evaluate(const char *case_id, const char *input_json, char *actual_json, size_t capacity);\n')
    vectors = []
    for row in rows:
        prefix = '{"id":' + json.dumps(row['id'], ensure_ascii=True) + ',"actual":'
        vectors.append('{' + ','.join(json.dumps(value, ensure_ascii=True) for value in
                      (row['id'], json.dumps(row.get('input', {}), separators=(',', ':'), ensure_ascii=True), prefix)) + '}')
    (component / 'asset_vectors.h').write_text('typedef struct { const char *id; const char *input_json; const char *prefix; } asset_vector_t;\nstatic const asset_vector_t vectors[] = {\n' + ',\n'.join(vectors) + '\n};\n')
    begin = json.dumps({'kind': 'asset_begin', 'token': token, 'asset_id': asset_id}, separators=(',', ':'))
    end = json.dumps({'kind': 'asset_end', 'token': token, 'count': len(rows)}, separators=(',', ':'))
    ready = json.dumps({'kind': 'asset_ready', 'token': token}, separators=(',', ':'))
    code = '''#include <stdio.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "asset_adapter.h"
#include "asset_vectors.h"
void app_main(void) {
    char request[128];
    size_t used = 0;
    int discard = 0;
    int executed = 0;
    setvbuf(stdout, NULL, _IONBF, 0);
    while (1) {
        int next = fgetc(stdin);
        if (next == EOF) {
            clearerr(stdin);
            vTaskDelay(pdMS_TO_TICKS(10));
            continue;
        }
        if (next == '\\r') continue;
        if (next != '\\n') {
            if (used < sizeof(request)-2 && !discard) request[used++] = (char)next;
            else discard = 1;
            continue;
        }
        if (!discard) {
            request[used++] = '\\n';
            request[used] = 0;
            if (!strcmp(request, REQUEST) && !executed) {
                executed = 1;
                puts(BEGIN);
                for (size_t i = 0; i < sizeof(vectors)/sizeof(vectors[0]); ++i) {
                    char actual[1024] = {0};
                    int result = asset_evaluate(vectors[i].id, vectors[i].input_json, actual, sizeof(actual));
                    if (!result && actual[0] && memchr(actual, 0, sizeof(actual))) {
                        printf("%s%s}\\n", vectors[i].prefix, actual);
                    } else {
                        printf("%snull,\\"error\\":\\"asset_evaluate failed\\"}\\n", vectors[i].prefix);
                    }
                }
                puts(END);
            } else if (!strcmp(request, STATUS)) {
                puts(READY);
            }
        }
        used = 0;
        discard = 0;
        vTaskDelay(pdMS_TO_TICKS(10));
    }
}
'''
    definitions = ''.join(f'#define {key} {json.dumps(value)}\n' for key, value in {
        'REQUEST': 'RUN:' + token + '\n', 'STATUS': 'STATUS:' + token + '\n',
        'BEGIN': begin, 'END': end, 'READY': ready}.items())
    (component / 'console_adapter_main.c').write_text(definitions + code)
    return project


def _idf_runtime(project_dir):
    from toolchains.manager import native_environment
    environment = native_environment(root=project_dir)
    venv = environment.get('IDF_PYTHON_ENV_PATH')
    python = str(Path(venv) / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')) if venv else sys.executable
    return python, environment, Path(environment['IDF_PATH']) / 'tools' / 'idf.py'


def _idf_command(argv, project, environment, output_dir, stage, timeout):
    from execution.process import ProcessCleanupError, run_command
    journal = Path(output_dir) / (stage + '.command.json')
    _write(journal, {'argv': argv, 'stage': stage, 'returncode': None, 'stopped_process_tree': None})
    try:
        result = run_command(argv, cwd=project, env=environment, timeout=timeout,
                             log_path=Path(output_dir) / (stage + '.log'), emit=_emit)
    except BaseException as error:
        _write(journal, {'argv': argv, 'stage': stage, 'returncode': None if isinstance(error, ProcessCleanupError) else -1,
                         'stopped_process_tree': not isinstance(error, ProcessCleanupError), 'error_type': type(error).__name__})
        raise
    _write(journal, {'argv': argv, 'stage': stage, 'returncode': result.returncode,
                     'stopped_process_tree': True, 'timed_out': result.timed_out})
    if result.timed_out:
        raise TimeoutError(f'ESP-IDF {stage} timed out')
    if result.returncode:
        raise ValueError(f'ESP-IDF {stage} failed with exit code {result.returncode}; inspect {stage}.log')


def _host_command(argv, root, output_dir, stage, timeout, *, input_text=None, workspace_dir=None):
    """Own the complete compiler/program process tree and retain cleanup evidence."""
    from execution.process import ProcessCleanupError, run_command
    output_dir = Path(output_dir)
    journal = output_dir / (stage + '.command.json')
    stdin_path = None
    if input_text is not None:
        stdin_path = output_dir / 'program.input.jsonl'
        stdin_path.write_text(input_text, encoding='utf-8')
    stdout = output_dir / ('program.stdout.jsonl' if stage == 'program' else 'compile.log')
    stderr = output_dir / 'program.stderr.log' if stage == 'program' else None
    _write(journal, {'argv': argv, 'stage': stage, 'returncode': None, 'stopped_process_tree': None})
    try:
        result = run_command(argv, cwd=root, env=clean_environment(workspace_dir or output_dir), inherit_env=False,
                             timeout=timeout, log_path=stdout, stdin_path=stdin_path,
                             stderr_path=stderr, emit=_emit)
    except BaseException as error:
        _write(journal, {'argv': argv, 'stage': stage,
                         'returncode': None if isinstance(error, ProcessCleanupError) else -1,
                         'stopped_process_tree': not isinstance(error, ProcessCleanupError),
                         'error_type': type(error).__name__})
        raise
    _write(journal, {'argv': argv, 'stage': stage, 'returncode': result.returncode,
                     'stopped_process_tree': True, 'timed_out': result.timed_out})
    if result.timed_out:
        raise TimeoutError(f'Host {stage} exceeded the configured timeout')
    return result


def _serial_collect(port, token, count, accept, output_dir, timeout, serial_factory=None, ports_provider=None,
                    reconnect_attempts=3, expected_identity=None):
    if serial_factory is None or ports_provider is None:
        import serial
        from serial.tools import list_ports
        serial_factory = serial_factory or serial.Serial
        ports_provider = ports_provider or list_ports.comports
    def snapshot():
        return [item for item in ports_provider() if str(item.device) == port]
    def open_without_reset(selected_port):
        # Set line states before opening; no deliberate DTR/RTS reset sequence.
        connection = serial_factory(port=None, baudrate=115200, timeout=0.25, write_timeout=2,
                                    dsrdtr=False, rtscts=False)
        connection.dtr = False
        connection.rts = False
        connection.port = selected_port
        try:
            connection.open()
        except BaseException:
            connection.close()
            raise
        return connection
    initial = snapshot()
    identity = expected_identity or ((initial[0].serial_number, initial[0].vid, initial[0].pid) if len(initial) == 1 and initial[0].serial_number else None)
    connection = None
    started, finished = False, False
    attempts = 0
    recovery_events = []
    log_path = Path(output_dir) / 'serial.log'
    deadline = time.monotonic() + timeout
    last_request = 0.0
    current_port = port
    with log_path.open('wb') as log:
        try:
            while time.monotonic() < deadline:
                try:
                    if connection is None:
                        connection = open_without_reset(current_port)
                    if not started and time.monotonic() - last_request > 0.5:
                        connection.write(('RUN:' + token + '\n').encode())
                        last_request = time.monotonic()
                    raw = connection.readline(65536)
                    if not raw:
                        continue
                    if len(raw) >= 65536:
                        raise ValueError('Serial output line exceeds 64 KiB')
                    log.write(raw)
                    log.flush()
                    line = raw.decode('utf-8', errors='replace').strip()
                    if not line.startswith('{'):
                        continue
                    record = json.loads(line)
                    if not isinstance(record, dict):
                        raise ValueError('Serial JSON output must contain objects')
                    if record.get('kind') == 'asset_begin':
                        if record.get('token') != token:
                            raise ValueError('Firmware run token mismatch')
                        if started:
                            raise ValueError('Repeated BEGIN indicates an interrupted/restarted firmware attempt')
                        started = True
                    elif record.get('kind') == 'asset_end':
                        if not started or record.get('token') != token or record.get('count') != count:
                            raise ValueError('Serial completion token/count mismatch')
                        finished = True
                        break
                    elif started and ('id' in record or 'case_id' in record):
                        accept(record)
                except (OSError, IOError) as error:
                    if connection is not None:
                        try:
                            connection.close()
                        except OSError:
                            pass
                    connection = None
                    if identity is None:
                        raise ValueError('Serial connection lost; no stable interface identity is available for automatic reconnect') from error
                    while attempts < reconnect_attempts and time.monotonic() < deadline:
                        attempts += 1
                        recovery_events.append({'attempt': attempts, 'timestamp': _timestamp(), 'operation': 'reconnect',
                                                'auto_reset': False, 'error': type(error).__name__})
                        _emit('recovery', attempt=attempts, maximum=reconnect_attempts, operation='reconnect', auto_reset=False)
                        time.sleep(0.5)
                        matching = [item for item in ports_provider()
                                    if (item.serial_number, item.vid, item.pid) == identity]
                        if len(matching) > 1:
                            raise ValueError('Stable serial identity matched multiple interfaces; automatic reconnect blocked')
                        if not matching:
                            continue
                        current_port = str(matching[0].device)
                        try:
                            connection = open_without_reset(current_port)
                            break
                        except OSError:
                            continue
                    if connection is None:
                        raise ValueError('Serial reconnect attempts exhausted') from error
            if not finished:
                raise TimeoutError('Serial run did not provide a complete matching END record before timeout')
        finally:
            try:
                if connection is not None:
                    connection.close()
            finally:
                _write(Path(output_dir) / 'recovery.json', {'reconnect_attempts': attempts, 'auto_reset': False,
                                                           'events': recovery_events, 'started': started, 'completed': finished})
    return {'reconnect_attempts': attempts, 'events': recovery_events, 'completed': finished}


def _preserve_firmware(project, output_dir):
    """Copy generated sources and usable firmware before reclaiming build scratch."""
    from execution.workspace import is_link
    artifacts = []
    project, output_dir = Path(project), Path(output_dir)
    pending, files = [project], []
    while pending:
        directory = pending.pop()
        if is_link(directory):
            raise ValueError('Generated firmware contains a linked path; retain its workspace')
        for path in directory.iterdir():
            if is_link(path):
                raise ValueError('Generated firmware contains a linked path; retain its workspace')
            if path.is_dir():
                pending.append(path)
            elif path.is_file():
                files.append(path)
            else:
                raise ValueError('Generated firmware contains a non-regular file')
    for path in sorted(files):
        relative = path.relative_to(project)
        in_build = relative.parts[0] == 'build'
        in_logs = any(part.casefold() in {'log', 'logs'} for part in relative.parts[:-1])
        if (in_build and path.suffix.lower() not in {'.elf', '.bin', '.map', '.log', '.json'}
                and not in_logs and not path.name.startswith('flash') and path.name != '.ninja_log'):
            continue
        destination = output_dir / 'firmware' / relative
        for entry in reversed((destination, *destination.parents)):
            try:
                if is_link(entry):
                    raise ValueError('Firmware evidence destination contains a linked path')
            except FileNotFoundError:
                pass
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, destination)
        artifacts.append({'kind': 'firmware-evidence', 'path': str(destination),
                          'bytes': destination.stat().st_size, 'sha256': sha256_file(destination)})
    return artifacts


def execute(asset_dir, project_dir, output, timeout=30, target_override=None, board=None, *, trusted_root=None):
    """Execute in a disposable source copy; the supervising parent owns cleanup."""
    from execution.workspace import RunWorkspace
    output = Path(output).absolute()
    workspace = (RunWorkspace.load(output.parent, trusted_root=trusted_root)
                 or RunWorkspace.create(output.parent, trusted_root=trusted_root))
    output = workspace.receipt_path.parent / output.name
    if not workspace.path.is_dir():
        raise ValueError('Execution workspace has already been reclaimed; create a new attempt')
    workspace.verify()
    previous_cwd, previous_path = Path.cwd(), list(sys.path)
    try:
        return _execute(asset_dir, project_dir, output, timeout, target_override, board, workspace)
    finally:
        os.chdir(previous_cwd)
        sys.path[:] = previous_path


def _execute(asset_dir, project_dir, output, timeout, target_override, board, workspace):
    start = time.monotonic()
    started_at = _timestamp()
    asset_dir, output = Path(asset_dir).resolve(), Path(output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    metadata = json.loads((asset_dir / 'metadata.json').read_text(encoding='utf-8'))
    manifest = dict(metadata['manifest'])
    if target_override is not None:
        manifest['target'] = target_override
    root = asset_dir / 'files'
    target = manifest.get('target', {'backend': 'host'})
    board_backend = target.get('backend') == 'esp-idf-serial'
    if target.get('backend', 'host') not in {'host', 'compile-only', 'esp-idf-serial'}:
        raise ValueError('No uploaded-program hardware execution adapter is configured')
    if board_backend and (manifest['kind'] not in {'c', 'assembly'} or target.get('chip', 'esp32c6') != 'esp32c6'):
        raise ValueError('ESP-IDF serial execution supports C/assembly on esp32c6 only')
    architecture = target.get('architecture')
    if target.get('backend', 'host') == 'host' and architecture and architecture.casefold() != platform.machine().casefold():
        raise ValueError('Uploaded program target architecture does not match this host')
    rows = load_cases(root, manifest)
    attempt = uuid.uuid4().hex
    report = {'schema_version': '1.0', 'framework_version': '0.2.0',
              'run_id': f'asset-{metadata["id"][:12]}-{attempt[:12]}', 'attempt_id': attempt,
              'provider': 'uploaded', 'asset_id': metadata['id'], 'asset_version': metadata['version'],
              'asset_sha256': metadata['sha256'], 'target': {'id': 'host', 'backend': 'uploaded-process',
              'architecture': platform.machine(), 'config': target}, 'status': 'RUNNING', 'cases': [],
              'started_at': started_at, 'hardware_tested': False, 'verification_scope': 'host-process',
              'validation': {'compile': {'status': 'NOT_RUN'}}, 'details': {}, 'artifacts': []}
    if board_backend:
        report['verification_scope'] = 'board-build'
        report['hardware_execution_attempted'] = False
        report['target'] = {'id': (board or {}).get('identity_id') or (board or {}).get('port', 'selected-board'),
                            'backend': 'esp-idf-serial', 'architecture': 'riscv32', 'config': target}
    actuals, case_errors, errors = {}, {}, []
    project = None
    expected_ids = {row['id'] for row in rows}

    def accept(record):
        if not isinstance(record, dict):
            raise ValueError('Program output records must be objects')
        identity = record.get('id', record.get('case_id'))
        if identity not in expected_ids:
            raise ValueError(f'Program emitted an unknown case ID: {identity!r}')
        if identity in actuals or identity in case_errors:
            raise ValueError(f'Program emitted duplicate actual values: {identity}')
        if record.get('error'):
            case_errors[identity] = str(record['error'])[:2000]
            _emit('progress', current=len(actuals) + len(case_errors), total=len(rows), unit='case')
            return
        if 'actual' not in record:
            raise ValueError(f'{identity}: program did not provide actual')
        _json_key(record['actual'])
        actuals[identity] = record['actual']
        _emit('progress', current=len(actuals) + len(case_errors), total=len(rows), unit='case')

    try:
        _emit('stage_started', phase='preparation', message='Loading stored independent input/expected dataset')
        for name, expected_hash in metadata.get('file_sha256', {}).items():
            if sha256_file(_asset_file(root, name)) != expected_hash:
                raise ValueError('Stored asset changed; upload a new version before execution')
        # Relative paths and __file__ writes must never modify the uploaded original.
        from execution.workspace import is_link
        if any(is_link(path) for path in root.rglob('*')):
            raise ValueError('Stored asset contains a linked path')
        copied_root = workspace.path / 'sources'
        shutil.copytree(root, copied_root)
        root = copied_root
        os.chdir(root)
        inputs = {'cases': [{'id': row['id'], 'input': row.get('input', {})} for row in rows]}
        if board_backend:
            from serial.tools import list_ports
            from web_console.device_guard import verify_board
            board = dict(board or {})
            port = board.get('port')
            if not isinstance(port, str) or not port.strip():
                raise ValueError('A selected serial board port is required for explicit ESP-IDF execution')
            verify_board(board)
            original = [item for item in list_ports.comports() if str(item.device) == port]
            interface_identity = (original[0].serial_number, original[0].vid, original[0].pid) if len(original) == 1 and original[0].serial_number else None
            token = uuid.uuid4().hex
            project = _idf_project(root, manifest, rows, workspace.path, token, metadata['id'])
            python, environment, entrypoint = _idf_runtime(project_dir)
            environment = {**environment, **{key: value for key, value in clean_environment(workspace.path).items()
                           if key in {'HOME', 'USERPROFILE', 'TMP', 'TEMP', 'TMPDIR', 'PYTHONDONTWRITEBYTECODE'}}}
            run_options = manifest.get('run', {})
            phase_limits = {'set-target': 60, 'build': 600, 'flash': 120, 'serial': 60}
            for name, default in phase_limits.items():
                value = run_options.get(name.replace('-', '_') + '_timeout_s', default)
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not 1 <= value <= 1200:
                    raise ValueError('ESP-IDF phase timeouts must be between 1 and 1200 seconds')
                phase_limits[name] = value
            def remaining(name):
                value = min(phase_limits[name], timeout - (time.monotonic() - start))
                if value <= 0:
                    raise TimeoutError('Asset execution time budget exhausted')
                return value
            common = [python, str(entrypoint), '-C', str(project)]
            _emit('stage_started', phase='compilation', message='Configuring an owned ESP-IDF project')
            _idf_command([*common, 'set-target', 'esp32c6'], project, environment, output.parent, 'set-target', remaining('set-target'))
            try:
                _idf_command([*common, 'build'], project, environment, output.parent, 'build', remaining('build'))
            except Exception:
                report['validation']['compile'] = {'status': 'FAIL', 'message': 'ESP-IDF build failed; inspect build.log'}
                raise
            report['validation']['compile'] = {'status': 'PASS', 'message': 'ESP-IDF project compiled and linked'}
            _emit('stage_started', phase='flash', message='Explicit Run: flashing the selected ESP32-C6')
            verify_board(board)
            _idf_command([*common, '-p', port, 'flash'], project, environment, output.parent, 'flash', remaining('flash'))
            report['hardware_execution_attempted'] = True
            report['verification_scope'] = 'board-serial'
            report['target'] = {'id': board.get('identity_id') or port, 'backend': 'esp-idf-serial',
                                'architecture': 'riscv32', 'config': {'chip': 'esp32c6', 'port': port,
                                'auto_reset_recovery': False, 'reconnect_attempts': 3}}
            _emit('stage_started', phase='execution', message='Reading token-bound JSON results; recovery never resets or reflashes')
            report['details']['recovery'] = _serial_collect(port, token, len(rows), accept, output.parent,
                remaining('serial'), reconnect_attempts=3, expected_identity=interface_identity)
            report['hardware_tested'] = True
        elif manifest['kind'] == 'python':
            if target.get('backend', 'host') != 'host':
                raise ValueError('Python structured assets support host execution only')
            _emit('stage_started', phase='execution', message='Importing program in child worker')
            sys.path.insert(0, str(root))
            entry = _asset_file(root, manifest['entry'])
            specification = importlib.util.spec_from_file_location('uploaded_test_' + attempt, entry)
            module = importlib.util.module_from_spec(specification)
            previous_handler = None
            if hasattr(signal, 'setitimer'):
                def timed_out(signum, frame):
                    raise TimeoutError('Python program exceeded the configured timeout')
                previous_handler = signal.signal(signal.SIGALRM, timed_out)
                signal.setitimer(signal.ITIMER_REAL, timeout)
            try:
                specification.loader.exec_module(module)
                function = getattr(module, 'run_tests', None)
                if not callable(function):
                    raise ValueError('Program does not expose run_tests(data, context)')
                context = {'emit': _emit, 'target': target, 'timeout_s': timeout, 'output_dir': str(output.parent)}
                returned = function(inputs, context)
                if returned is None or isinstance(returned, (str, bytes, dict)):
                    raise ValueError('run_tests must return or yield actual-value records')
                for index, record in enumerate(returned):
                    if index >= len(rows):
                        raise ValueError('Program returned more output records than the dataset contains')
                    accept(record)
            finally:
                if previous_handler is not None:
                    signal.setitimer(signal.ITIMER_REAL, 0)
                    signal.signal(signal.SIGALRM, previous_handler)
        else:
            _emit('stage_started', phase='compilation', message='Compiling uploaded source')
            compiled_output = output.parent if target.get('backend', 'host') == 'compile-only' else workspace.path
            argv, binary = compiler_spec(root, manifest, compiled_output)
            compile_log = output.parent / 'compile.log'
            compiled = _host_command(argv, root, output.parent, 'compile', timeout, workspace_dir=workspace.path)
            report['artifacts'].append({'kind': 'compile-log', 'path': str(compile_log)})
            if compiled.returncode:
                report['validation']['compile'] = {'status': 'FAIL', 'message': _bounded_text(compile_log)}
                raise ValueError(f'Compiler exited with status {compiled.returncode}; inspect compile.log')
            report['validation']['compile'] = {'status': 'PASS', 'message': 'Declared compiler produced an output file'}
            if target.get('backend', 'host') == 'compile-only':
                report['verification_scope'] = 'compile-only'
                report['status'] = 'COMPLETED'
                report['details']['note'] = 'Compilation only. No architectural or hardware verdict was established.'
                report['artifacts'].append({'kind': 'object-file', 'path': str(binary)})
            else:
                _emit('stage_started', phase='execution', message='Running host program; no board is involved')
                stdout, stderr = output.parent / 'program.stdout.jsonl', output.parent / 'program.stderr.log'
                input_text = ''.join(json.dumps(row, separators=(',', ':'), allow_nan=False) + '\n' for row in inputs['cases'])
                executed = _host_command([str(binary)], root, output.parent, 'program', timeout,
                                         input_text=input_text, workspace_dir=workspace.path)
                report['artifacts'].extend([{'kind': 'program-output', 'path': str(stdout)}, {'kind': 'program-stderr', 'path': str(stderr)}])
                if stdout.stat().st_size > 16 * 1024 * 1024:
                    raise ValueError('Program output exceeds 16 MiB parsing limit')
                with stdout.open(encoding='utf-8') as stream:
                    for line in stream:
                        if line.strip():
                            accept(json.loads(line, parse_constant=lambda x: (_ for _ in ()).throw(ValueError('Invalid numeric output'))))
                if executed.returncode:
                    raise ValueError(f'Program exited with status {executed.returncode}')
    except (subprocess.TimeoutExpired, TimeoutError):
        errors.append('Compiler or program exceeded the configured timeout')
        report['details']['error_type'] = 'TIMEOUT'
    except Exception as error:
        errors.append(f'{type(error).__name__}: {error}')
        report['details']['error_type'] = type(error).__name__

    if project is not None:
        try:
            report['artifacts'].extend(_preserve_firmware(project, output.parent))
        except (OSError, ValueError) as error:
            report['details'].update(cleanup_deferred=True, cleanup_reason=f'Firmware preservation failed: {error}')

    if report['status'] != 'COMPLETED':
        for row in rows:
            identity = row['id']
            case = {'case_id': identity, 'name': row.get('name', identity), 'target_id': report['target']['id'], 'attempt_id': attempt,
                    'case_result_id': f'{attempt}:{identity}', 'unit': 'case', 'input': row.get('input', {}),
                    'expected': row['expected'], 'actual': actuals.get(identity), 'status': 'ERROR'}
            if identity in case_errors:
                case['error'] = case_errors[identity]
            elif identity in actuals:
                case['status'] = 'PASS' if _json_key(row['expected']) == _json_key(actuals[identity]) else 'FAIL'
                if board_backend and not report['details'].get('recovery', {}).get('completed'):
                    case['comparison_status'] = case['status']
                    case['status'] = 'ERROR'
                    case['error'] = 'Board output is diagnostic only because complete token-bound END evidence is missing'
            else:
                case['error'] = 'No actual output was produced for this expected case'
            report['cases'].append(case)
        report['status'] = 'ERROR' if errors or any(row['status'] == 'ERROR' for row in report['cases']) else (
            'FAIL' if any(row['status'] == 'FAIL' for row in report['cases']) else 'PASS')
    if report['details'].get('error_type') == 'ProcessCleanupError':
        report['status'] = 'UNKNOWN'
        report['details']['reconciliation_required'] = True
    report['counts'] = {'unit': 'case', 'total': len(report['cases']),
                        'passed': sum(row['status'] == 'PASS' for row in report['cases']),
                        'failed': sum(row['status'] == 'FAIL' for row in report['cases']),
                        'error': sum(row['status'] == 'ERROR' for row in report['cases']), 'not_run': 0}
    if errors:
        report['details']['errors'] = errors
    if board_backend:
        report['hardware_tested'] = report['hardware_tested'] or bool(actuals or case_errors)
        report['validation']['hardware'] = {'status': report['status'] if report['hardware_execution_attempted'] else 'NOT_RUN',
                                           'message': 'Explicit board run evidence; hardware success requires complete token-bound output'}
        for name in ('set-target.log', 'build.log', 'flash.log', 'serial.log', 'recovery.json'):
            if (output.parent / name).exists():
                report['artifacts'].append({'kind': 'hardware-evidence', 'path': str(output.parent / name)})
    report['execution_elapsed_s'] = time.monotonic() - start
    report['end_to_end_elapsed_s'] = report['execution_elapsed_s']
    report['finished_at'] = _timestamp()
    _write(output, report)
    _emit('run_finished', phase='complete', status=report['status'], report_path=str(output))
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--asset-dir', type=Path, required=True)
    parser.add_argument('--project-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--timeout', type=float, default=30)
    parser.add_argument('--target', type=json.loads)
    parser.add_argument('--board', type=json.loads)
    args = parser.parse_args(argv)
    try:
        report = execute(args.asset_dir, args.project_dir, args.output, args.timeout, args.target, args.board)
        return 0 if report['status'] in {'PASS', 'COMPLETED'} else 1 if report['status'] == 'FAIL' else 2
    except Exception as error:
        _emit('error', message=f'{type(error).__name__}: {error}')
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
