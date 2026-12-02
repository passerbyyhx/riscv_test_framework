"""ACT command compatibility and evidence-checked ELF batch execution."""
from __future__ import annotations

import math
import os
import re
import shlex
import shutil
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from common.models import BackendResult, RunContext, RunPlan
from providers.upstream import materialize, sha256

_SUMMARY = re.compile(r'RVCP-SUMMARY: TEST (PASSED|FAILED|SIGRUN) - Test File "[^"\r\n]*"')
_MODULES = {'act': ('act', 'act.act'), 'testgen': ('testgen', 'testgen.cli'),
            'covergroupgen': ('covergroupgen', 'covergroupgen.cli')}
_SCRIPTS = {'run-tests': 'run_tests.py', 'vector-testgen': 'generators/testgen/scripts/vector-testgen-priv.py',
            'ci-config': '.github/scripts/ci_config.py'}


def operation_command(operation: str, args: list[str], root: Path, python: str | None = None) -> list[str]:
    """Build a native argv without dropping, interpreting, or rewriting native flags."""
    if not isinstance(args, list) or any(not isinstance(x, str) or '\x00' in x for x in args):
        raise ValueError('Upstream arguments must be a list of strings')
    if operation == 'make':
        return ['make', *args]
    if operation in _MODULES:
        package, module = _MODULES[operation]
        return [python, '-m', module, *args] if python else ['uv', 'run', '--frozen', '--package', package, package, *args]
    if operation in _SCRIPTS:
        return [python or sys.executable, str(root / _SCRIPTS[operation]), *args]
    raise ValueError(f'Unknown upstream operation: {operation}; choose {", ".join([*_MODULES, *_SCRIPTS, "make"])}')


def passthrough(operation: str, args: list[str], *, root=None, python=None, env=None,
                log_path=None, timeout=None, emit=None, cancel_path=None, execution=None):
    """Run an unmodified upstream entry point and return its process result.

    The caller supplies an explicit working checkout, or a new extraction is
    created next to the output log. Commands may generate/build/install exactly
    as their native implementations do; this is not a planning operation.
    """
    from execution.process import run_command
    from execution.placement import command_for
    explicit_python = python is not None
    if root is None:
        if log_path is None:
            raise ValueError('Provide an upstream root or a log path for isolated snapshot extraction')
        root = materialize(Path(log_path).resolve().parent / 'upstream-source')
    root = Path(root).expanduser().resolve()
    if not (root / 'framework').is_dir():
        raise ValueError(f'Not an upstream ACT checkout: {root}')
    if os.name == 'nt' and (execution or {}).get('kind', 'native') == 'native' and operation not in _MODULES:
        if not any(x in args for x in ('-h', '--help')):
            raise ValueError('The upstream POSIX workflow requires a Linux execution provider on Windows')
    overrides = dict(env or {})
    if python and (execution or {}).get('kind', 'native') == 'native':
        source_paths = [root / 'framework/src', root / 'generators/testgen/src', root / 'generators/coverage/src']
        overrides['PYTHONPATH'] = os.pathsep.join(map(str, source_paths)) + (os.pathsep + overrides['PYTHONPATH'] if overrides.get('PYTHONPATH') else '')
    if python is None and operation in _SCRIPTS and (execution or {}).get('kind', 'native') != 'native':
        python = 'python3'
    arguments = operation_command(operation, args, root, python)
    if (execution or {}).get('tool_environment') == 'mise':
        if operation in _SCRIPTS and not explicit_python:
            arguments = ['uv', 'run', '--frozen', '--all-packages', 'python', *arguments[1:]]
    placed = command_for(execution, arguments, cwd=root, env=overrides)
    return run_command(placed.argv, cwd=placed.cwd, env=placed.env, timeout=timeout,
                       log_path=log_path, emit=emit, cancel_path=cancel_path)


def classify_summary(text: str, returncode: int | None, *, timed_out=False, cancelled=False) -> dict[str, Any]:
    """Normalize evidence while retaining the stricter upstream failure verdict."""
    summaries = _SUMMARY.findall(text)
    return _classify_tokens(summaries, returncode, timed_out=timed_out, cancelled=cancelled)


def _classify_tokens(summaries, returncode, *, timed_out=False, cancelled=False):
    if cancelled:
        status, reason = 'CANCELLED', 'Execution was cancelled'
    elif timed_out:
        status, reason = 'TIMEOUT', 'Execution exceeded its wall-time limit'
    elif 'FAILED' in summaries:
        status, reason = 'FAIL', 'The DUT reported an architectural test failure'
    elif 'SIGRUN' in summaries:
        status, reason = 'ERROR', 'The ELF reports SIGRUN and is not self-checking'
    elif returncode != 0:
        status, reason = 'ERROR', f'The process exited with status {returncode}'
    elif 'PASSED' not in summaries:
        status, reason = 'ERROR', 'No recognized self-checking PASS summary was received'
    else:
        status, reason = 'PASS', 'Exit zero and PASS summary with no FAILED or SIGRUN summary'
    return {'status': status, 'reason': reason, 'returncode': returncode,
            'summaries': summaries, 'native_verdict': 'PASS' if status == 'PASS' else 'FAIL'}


def expand_command(command: str, elf: Path, trace: Path, summary: Path, *, debug=False) -> tuple[list[str], dict[str, str]]:
    """Preserve upstream debug/token and leading environment-assignment semantics."""
    if not isinstance(command, str) or '\x00' in command:
        raise ValueError('The DUT command must be a string without NUL bytes')
    expanded = re.sub(r'\{debug:([^}]*)\}', lambda m: m[1] if debug else '', command)
    # Upstream collapses whitespace before shlex; retain that compatibility.
    tokens = shlex.split(' '.join(expanded.split()))
    tokens = [token.replace('__TRACEFILE__', str(trace)).replace('__SUMMARYFILE__', str(summary)) for token in tokens]
    environment = {}
    while tokens and '=' in tokens[0] and not tokens[0].startswith('-'):
        key, _, value = tokens.pop(0).partition('=')
        if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', key):
            raise ValueError(f'Invalid environment variable name: {key}')
        environment[key] = value
    if not tokens:
        raise ValueError('The DUT command does not contain an executable')
    return [*tokens, str(elf)], environment


def _artifact(path: Path, root: Path, role: str) -> dict:
    return {'path': str(path.relative_to(root)), 'role': role, 'sha256': sha256(path), 'size_bytes': path.stat().st_size}


def _dut_command(settings, elf, trace, summary):
    """Resolve the same executable, cwd, debug options and input files in both phases."""
    from execution.placement import map_workspace_path
    root = Path(settings.get('root') or settings['elf_dir']).expanduser().resolve()
    execution = settings.get('execution') or {'kind': 'native'}
    # Keep template paths as tokens until placement: CVW keeps multiple plusargs
    # in one argument. Disabled debug paths do not require remote output mounts.
    replacements = {}
    if execution.get('kind', 'native') == 'native':
        trace_token, summary_token = trace, summary
    else:
        trace_token, summary_token = '__RISCV_MAPPED_TRACE__', '__RISCV_MAPPED_SUMMARY__'
    arguments, command_env = expand_command(settings['command'], elf, Path(trace_token), Path(summary_token),
                                           debug=settings.get('debug', False) or settings.get('verbose', False))
    overrides = {**settings.get('env', {}), **command_env}
    if execution.get('kind', 'native') != 'native':
        active_values = [*arguments, *overrides.values()]
        for token, path in ((trace_token, trace), (summary_token, summary)):
            if any(token in value for value in active_values):
                replacements[token] = map_workspace_path(execution, path)
    inputs = {}
    if execution.get('kind', 'native') == 'native':
        executable = arguments[0]
        if Path(executable).is_absolute() or os.path.dirname(executable):
            candidate = Path(os.path.abspath(root / executable))
            executable = shutil.which(str(candidate))
        else:
            search = overrides.get('PATH', os.environ.get('PATH', os.defpath))
            search = os.pathsep.join(str(Path(os.path.abspath(root / entry))) for entry in search.split(os.pathsep))
            executable = shutil.which(executable, path=search)
        if not executable:
            raise ValueError(f'Native DUT executable could not be resolved from {root}: {arguments[0]}')
        # Keep a virtual environment's symlink path for execution; hash its bytes
        # under the resolved path used by the immutable plan contract.
        arguments[0] = os.path.abspath(executable)
        inputs[str(Path(executable).resolve())] = sha256(executable)
        outputs = {str(Path(trace).resolve()), str(Path(summary).resolve()), str(Path(elf).resolve())}
        for argument in arguments[1:]:
            value = argument
            if argument.startswith('-') and '=' in argument:
                _, value = argument.split('=', 1)
            elif argument.startswith('-'):
                continue
            candidate = Path(os.path.abspath(root / value))
            if candidate.is_file() and str(candidate.resolve()) not in outputs:
                inputs[str(candidate.resolve())] = sha256(candidate)
    return arguments, overrides, root, inputs, replacements


class Backend:
    """Execute selected self-checking ELFs, or explicitly delegate an upstream operation."""
    def planning_inputs(self, target, items, options) -> dict[str, str]:
        """Bind selected executable bytes and explicit source configuration before execution."""
        settings = {**target.config, **{k: v for k, v in options.items() if k != 'provider_options'}}
        result = {}
        operation = settings.get('operation', 'run-tests')
        if operation == 'run-tests' and settings.get('elf_dir'):
            elf_dir = Path(settings['elf_dir']).expanduser().resolve()
            for item in items:
                relative = Path(item.metadata['relative_path']).with_suffix('.elf')
                if relative.is_absolute() or '..' in relative.parts:
                    raise ValueError('Unsafe upstream program identity')
                path = (elf_dir / relative).resolve()
                if not path.is_relative_to(elf_dir):
                    raise ValueError('ELF path escapes the configured directory')
                if path.is_file():
                    result[str(path)] = sha256(path)
        elif settings.get('root'):
            root = Path(settings['root']).expanduser().resolve()
            ignored = {'work', '.venv', '.git', '__pycache__', '.cache'}
            paths = []
            for directory, subdirectories, filenames in os.walk(root, followlinks=False):
                subdirectories[:] = [name for name in subdirectories if name not in ignored]
                paths.extend(Path(directory) / name for name in filenames if name not in ignored)
            for path in sorted(paths):
                if not path.is_file():
                    continue
                if not path.resolve().is_relative_to(root):
                    raise ValueError(f'Upstream source escapes its configured tree: {path}')
                result[str(path.resolve())] = sha256(path)
        if settings.get('command') and operation == 'run-tests' and settings.get('elf_dir'):
            root = Path(settings.get('root') or settings['elf_dir']).expanduser().resolve()
            placeholder = root / '.framework-planning'
            _, _, _, command_inputs, _ = _dut_command(settings, placeholder / 'unused.elf',
                                                   placeholder / 'unused.trace', placeholder / 'unused.summary')
            result.update(command_inputs)
        return result

    def execute(self, plan: RunPlan, context: RunContext) -> BackendResult:
        from execution.process import run_command
        from execution.placement import command_for
        settings = dict(plan.target.config)
        options = {k: v for k, v in plan.options.items() if k != 'provider_options'}
        allowed = {'root', 'python', 'env', 'operation', 'args', 'command', 'elf_dir', 'timeout', 'jobs', 'debug', 'verbose', 'execution'}
        if (set(settings) | set(options)) - allowed:
            raise ValueError(f'Unknown upstream settings: {sorted((set(settings) | set(options)) - allowed)}')
        settings.update(options)
        operation = settings.get('operation', 'run-tests')
        timeout = settings.get('timeout', 300)
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or timeout <= 0:
            raise ValueError('Upstream timeout must be a positive finite number')
        if operation != 'run-tests':
            ignored = set(settings) & {'command', 'elf_dir', 'jobs', 'debug', 'verbose'}
            if ignored:
                raise ValueError(f'Use native args for {operation}; typed batch-only settings are invalid: {sorted(ignored)}')
            log = context.run_dir / 'upstream.log'
            result = passthrough(operation, settings.get('args', []), root=settings.get('root'), python=settings.get('python'),
                                 env=settings.get('env'), log_path=log, timeout=timeout, emit=context.emit,
                                 cancel_path=context.cancel_path, execution=settings.get('execution'))
            status = 'CANCELLED' if result.cancelled else 'TIMEOUT' if result.timed_out else 'COMPLETED' if result.returncode == 0 else 'ERROR'
            remote = (settings.get('execution') or {}).get('kind') == 'ssh'
            if remote and (result.cancelled or result.timed_out or result.returncode == 255):
                status = 'UNKNOWN'
            return BackendResult(status=status, counts={'unit': 'operation', 'executed': 1, 'passed': 0},
                                 artifacts=[_artifact(log, context.run_dir, 'upstream-operation-log')] if log.exists() else [],
                                 details={'operation': operation, 'returncode': result.returncode, 'elapsed_s': result.elapsed_s,
                                          'architectural_verdict': 'NOT_EVALUATED',
                                          'note': 'A completed build/generation/coverage/passthrough operation is not an architectural PASS.'})
        if {'args', 'python'} & set(settings):
            raise ValueError('Typed run-tests uses command/elf_dir/jobs/debug/verbose; args/python belong to passthrough or other operations')
        jobs = settings.get('jobs', 1)
        if type(jobs) is not int or jobs < 1:
            raise ValueError('Upstream jobs must be a positive integer')
        for field in ('debug', 'verbose'):
            if field in settings and type(settings[field]) is not bool:
                raise ValueError(f'{field} must be Boolean')
        if settings.get('verbose'):
            jobs = 1
        command = settings.get('command')
        if not command:
            return BackendResult('MISSING_BACKEND', details={'reason': 'Set target.config.command to the DUT invocation template'})
        if not settings.get('elf_dir'):
            return BackendResult('ERROR', details={'reason': 'Set elf_dir to self-checking ELFs produced by upstream act'})
        elf_dir = Path(settings['elf_dir']).expanduser().resolve()
        if not elf_dir.is_dir():
            return BackendResult('ERROR', details={'reason': f'ELF directory does not exist: {elf_dir}'})
        root = Path(settings.get('root') or elf_dir).expanduser().resolve()
        rows = []
        jobs_to_run = []
        for item in plan.items:
            relative = item.metadata.get('relative_path')
            if not relative:
                raise ValueError(f'Upstream program lacks relative_path metadata: {item.id}')
            path = Path(relative)
            if path.is_absolute() or '..' in path.parts:
                raise ValueError('Unsafe upstream program identity')
            if 'NORUN' in item.requirements:
                rows.append({'case_id': item.id, 'status': 'EXCLUDED', 'reason': 'Upstream NORUN requirement', 'unit': 'program'})
                continue
            elf = (elf_dir / path.with_suffix('.elf')).resolve()
            if not elf.is_relative_to(elf_dir):
                raise ValueError('ELF path escapes the configured directory')
            if not elf.is_file():
                rows.append({'case_id': item.id, 'status': 'ERROR', 'reason': 'Selected program has no built ELF; eligibility is not inferred from absence', 'unit': 'program'})
                continue
            expected = plan.inputs.get(str(elf))
            if expected is None or sha256(elf) != expected:
                rows.append({'case_id': item.id, 'status': 'ERROR', 'reason': 'ELF is unbound or changed since planning; create a new plan', 'unit': 'program'})
                continue
            jobs_to_run.append((item, elf, path.with_suffix('.elf')))
        if not plan.items:
            return BackendResult('NO_TESTS', counts={'unit': 'program', 'requested': 0, 'executed': 0, 'passed': 0})
        emit_lock = threading.Lock()
        def emit(kind, **payload):
            with emit_lock:
                return context.emit(kind, **payload)
        def execute_one(entry):
            item, elf, relative = entry
            log = context.run_dir / 'logs' / relative.with_suffix('.log')
            trace = log.with_suffix('.trace.log')
            summary = log.with_suffix('.summary.log')
            before = sha256(elf)
            if before != plan.inputs.get(str(elf)):
                return ({'case_id': item.id, 'name': item.name, 'status': 'ERROR', 'unit': 'program',
                         'reason': 'ELF changed before process launch', 'executed': False}, [])
            arguments, overrides, _, command_inputs, replacements = _dut_command(settings, elf, trace, summary)
            if any(plan.inputs.get(path) != digest for path, digest in command_inputs.items()):
                return ({'case_id': item.id, 'name': item.name, 'status': 'ERROR', 'unit': 'program',
                         'reason': 'DUT command input changed or is unbound; create a new plan', 'executed': False}, [])
            placed = command_for(settings.get('execution'), arguments, cwd=root, env=overrides,
                                 path_replacements=replacements)
            try:
                result = run_command(placed.argv, cwd=placed.cwd, env=placed.env, timeout=timeout,
                                     log_path=log, emit=emit, cancel_path=context.cancel_path)
                output = summary if '__SUMMARYFILE__' in command and summary.exists() else log
                tokens = []
                if output.exists():
                    with output.open(encoding='utf-8', errors='replace') as stream:
                        for line in stream:
                            tokens.extend(_SUMMARY.findall(line))
                outcome = _classify_tokens(tokens, result.returncode, timed_out=result.timed_out, cancelled=result.cancelled)
                if placed.remote and (result.timed_out or result.cancelled or result.returncode == 255):
                    outcome.update(status='UNKNOWN', reason='SSH connection ended; reconcile remote job state before retrying')
                if not elf.is_file() or sha256(elf) != before:
                    outcome.update(status='ERROR', reason='The executable changed during execution')
                outcome['host_elapsed_s'] = result.elapsed_s
                outcome['executed'] = result.returncode is not None and outcome['status'] != 'UNKNOWN'
            except OSError as exc:
                outcome = {'status': 'ERROR', 'reason': str(exc), 'native_verdict': 'FAIL', 'executed': False}
            outcome.update(case_id=item.id, name=item.name, unit='program', target_id=plan.target.id,
                           attempt_id=context.attempt_id, case_result_id=context.attempt_id + ':' + item.id,
                           elf_sha256=before, measurement_domain=None)
            artifacts = [_artifact(p, context.run_dir, role) for p, role in ((log, 'dut-log'), (trace, 'dut-trace'), (summary, 'dut-summary')) if p.is_file()]
            emit('program_completed', phase='execution', case_id=item.id, status=outcome['status'], unit='program')
            return outcome, artifacts
        artifacts = []
        completed = 0
        pool = ThreadPoolExecutor(max_workers=jobs)
        futures = {}
        collected = set()
        try:
            for entry in jobs_to_run:
                futures[pool.submit(execute_one, entry)] = entry
            for future in as_completed(futures):
                row, files = future.result(); rows.append(row); artifacts.extend(files)
                collected.add(future)
                completed += int('elf_sha256' in row)
                emit('progress', phase='execution', current=completed, total=len(jobs_to_run), unit='program')
        except KeyboardInterrupt:
            context.cancel_path.touch(exist_ok=True)
            for future in futures:
                future.cancel()
            # Stop active subprocesses through their shared cancellation marker,
            # then join only after queued work has been cancelled.
            pool.shutdown(wait=True, cancel_futures=True)
            for future, (item, _, _) in futures.items():
                if future in collected:
                    continue
                if future.cancelled():
                    rows.append({'case_id': item.id, 'name': item.name, 'status': 'CANCELLED',
                                 'reason': 'Cancelled before process launch', 'unit': 'program', 'executed': False})
                else:
                    row, files = future.result(); rows.append(row); artifacts.extend(files)
            submitted = {entry[0].id for entry in futures.values()}
            for item, _, _ in jobs_to_run:
                if item.id not in submitted:
                    rows.append({'case_id': item.id, 'name': item.name, 'status': 'CANCELLED',
                                 'reason': 'Cancelled before task submission', 'unit': 'program', 'executed': False})
        finally:
            pool.shutdown(wait=True, cancel_futures=True)
        for row in rows:
            row.setdefault('target_id', plan.target.id)
            row.setdefault('attempt_id', context.attempt_id)
            row.setdefault('case_result_id', context.attempt_id + ':' + row['case_id'])
        rows.sort(key=lambda row: row['case_id'])
        counts = {'unit': 'program', 'requested': len(plan.items), 'scheduled': len(jobs_to_run),
                  'executed': sum(bool(row.get('executed')) for row in rows), 'passed': 0}
        for row in rows:
            key = 'passed' if row['status'] == 'PASS' else row['status'].lower()
            counts[key] = counts.get(key, 0) + 1
        priority = ('UNKNOWN', 'CANCELLED', 'TIMEOUT', 'ERROR', 'FAIL')
        status = next((x for x in priority if any(row['status'] == x for row in rows)), 'PASS' if counts['passed'] else 'NO_TESTS')
        return BackendResult(status, counts, rows, artifacts, {'operation': 'run-tests', 'summary_contract': 'rvcp-selfcheck-v1',
                                                               'timing_note': 'Host program duration is not instruction latency.'})
