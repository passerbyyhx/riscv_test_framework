"""Run the preserved ESP32-C6 engine and normalize its independently checked evidence."""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
from typing import Any

from common.hashing import sha256_file
from common.models import BackendResult, RunContext, RunPlan, TestItem
from providers.native import NativeProvider, VENDOR_ROOT, verify_vendor

_RUN_OPTIONS = {'timing_repeats', 'build_timeout', 'flash_timeout', 'group_timeout',
                'group_idle_timeout', 'process_timeout', 'provider_options'}
_CONFIG_KEYS = {'boards', 'port', 'type', 'lcd', 'python', 'idf_python', 'env', 'toolchain', 'console_device_guard'}
_LABEL = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,39}\Z')


def resolve_runtime(config: dict) -> tuple[str, dict]:
    """Select the managed ESP-IDF interpreter without activating a shell profile."""
    root = Path(__file__).resolve().parents[1]
    overrides = dict(config.get('env', {}))
    toolchain = dict(config.get('toolchain', {}))
    explicit_python = config.get('idf_python', config.get('python'))
    configured_idf = overrides.get('IDF_PATH', os.environ.get('IDF_PATH'))
    managed = root / '.toolchains/native-paths.json'
    if toolchain or managed.is_file() or configured_idf:
        from toolchains.manager import native_environment
        if configured_idf and 'idf_path' not in toolchain:
            toolchain['idf_path'] = configured_idf
        if explicit_python:
            toolchain['idf_python'] = explicit_python
        if overrides:
            toolchain['env'] = {**toolchain.get('env', {}), **overrides}
        environment = native_environment(toolchain, root=root)
        venv = environment.get('IDF_PYTHON_ENV_PATH')
        python = explicit_python or (str(Path(venv) / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')) if venv else sys.executable)
        return python, environment
    return explicit_python or sys.executable, overrides


def verify_command_cleanup(destination: Path) -> int:
    """Require final evidence for each native child that can start a new session.

    The preserved engine writes a command journal before spawning each build or
    flash child, then records its return code after waiting for termination. A
    forced supervisor exit cannot turn an unfinished command into safe ownership
    release merely because the supervisor process itself is gone.
    """
    from execution.process import ProcessCleanupError
    journals = sorted(destination.rglob('*.command.json'))
    for path in journals:
        try:
            record = json.loads(path.read_text(encoding='utf-8'))
            confirmed = (isinstance(record, dict)
                         and type(record.get('returncode')) is int
                         and record.get('stopped_process_tree') is not False)
        except (OSError, ValueError):
            confirmed = False
        if not confirmed:
            raise ProcessCleanupError(
                f'Native child termination is unconfirmed; inspect the command and hardware before retrying: {path}')
    return len(journals)


def _label(value: Any) -> str:
    if not isinstance(value, str) or not _LABEL.fullmatch(value):
        raise ValueError('Board labels must contain 1-40 ASCII letters, numbers, underscores or hyphens')
    if value.casefold() == 'idf_project' or re.fullmatch(r'(?i)(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])', value):
        raise ValueError(f'Reserved native board label: {value}')
    return value


def _positive(value: Any, name: str) -> int:
    if type(value) is not int or value <= 0:
        raise ValueError(f'{name} must be a positive integer')
    return value


def _planned_groups(items: tuple[TestItem, ...] | list[TestItem]) -> tuple[list[str], Path]:
    if not items:
        raise ValueError('No native cases were selected')
    if any(x.provider != 'native' for x in items):
        raise ValueError('The native backend only executes native provider cases')
    groups = list(dict.fromkeys(x.metadata['operation'] for x in items))
    roots = {x.metadata['source_root'] for x in items}
    if len(roots) != 1:
        raise ValueError('All native groups must use one pinned source checkout')
    source_root = Path(next(iter(roots)))
    expected = NativeProvider().discover({'source': str(source_root), 'tests': groups})
    if [(x.id, x.source_sha256, x.metadata) for x in items] != [(x.id, x.source_sha256, x.metadata) for x in expected]:
        raise ValueError('The native backend executes complete ordered instruction groups; select full groups')
    return groups, source_root


def _bounds(n: int, total: int, squares: int, lo: int, hi: int) -> bool:
    return (n * lo <= total <= n * hi and n * lo**2 <= squares <= n * hi**2
            and (squares - total) % 2 == 0
            and lo * total <= squares <= (lo + hi) * total - n * lo * hi
            and n * squares >= total**2)


def _statistics(n: int, total: int, squares: int, frequency: int | None) -> dict:
    mean = total / n if n else None
    sd = math.sqrt((n * squares - total**2) / (n * (n - 1))) if n > 1 else None
    scale = 1_000_000_000 / frequency if frequency else None
    return {'sample_count': n, 'mean_cycles': mean, 'sample_sd_cycles': sd,
            'mean_ns': mean * scale if mean is not None and scale else None,
            'sample_sd_ns': sd * scale if sd is not None and scale else None}


def _measurement(row: dict, repeats: int, frequency: int | None) -> dict | None:
    if repeats == 0:
        if row.get('timing_samples'):
            raise ValueError('Timing samples were received for a correctness-only run')
        return None
    names = ['samples', 'sum_cycles', 'sum_sq_cycles', 'min_cycles', 'max_cycles', 'changed_results']
    values = [row.get('timing_' + name) for name in names]
    if any(type(x) is not int for x in values):
        raise ValueError('Native timing moments must be integers')
    n, total, squares, lo, hi, changed = values
    if (n != repeats or not 0 < lo <= hi < 2**32 or not 0 <= total < 2**64
            or not 0 <= squares < 2**64 or not 0 <= changed < n
            or not (n - 1) * lo + hi <= total <= lo + (n - 1) * hi
            or not (n - 1) * lo**2 + hi**2 <= squares <= lo**2 + (n - 1) * hi**2
            or not _bounds(n, total, squares, lo, hi)):
        raise ValueError('Invalid native sample count or cycle moments')
    result = {**_statistics(n, total, squares, frequency), 'domain': 'hardware_counter',
              'requested_samples': repeats, 'min_cycles': lo, 'max_cycles': hi,
              'sum_cycles': total, 'sum_sq_cycles': squares, 'changed_results': changed,
              'clock_hz': frequency, 'retention': 'moments',
              'scope': 'One exact case on one board; instrumentation and fetch effects are included',
              'schedule': 'group-round', 'first_cycles': None, 'subsequent': None}
    first = row.get('timing_first_cycles')
    if first is not None:
        if type(first) is not int or not lo <= first <= hi:
            raise ValueError('Invalid native first sample')
        rest_count, rest_sum, rest_squares = n - 1, total - first, squares - first**2
        bounds = [x for x in sorted({lo, hi}) if x != first]
        if rest_count < len(bounds) or not _bounds(rest_count - len(bounds), rest_sum - sum(bounds),
                                                   rest_squares - sum(x**2 for x in bounds), lo, hi):
            raise ValueError('Invalid native subsequent sample moments')
        result.update(first_cycles=first, subsequent=_statistics(rest_count, rest_sum, rest_squares, frequency))
    return result


def _artifact(path: Path, root: Path) -> dict:
    return {'path': str(path.relative_to(root)), 'sha256': sha256_file(path),
            'bytes': path.stat().st_size, 'kind': 'native_evidence'}


def import_native_result(directory: Path, items: tuple[TestItem, ...] | list[TestItem],
                         aliases: dict[str, str], run_id: str, attempt_id: str) -> BackendResult:
    """Import saved v3.0/v3.1 rows, recomputing correctness and exact per-case statistics.

    This does not establish authenticity of externally edited reports or execute hardware.
    Missing END/group completion remains an error even if partial rows compare equal.
    """
    directory = Path(directory).resolve()
    summary = json.loads((directory / 'report.json').read_text(encoding='utf-8'))
    if summary.get('runner_version') not in {'3.0.0', '3.0.1', '3.1.0'}:
        raise ValueError('Unsupported native report version')
    selected = {item.id: item for item in items}
    by_operation = {}
    for item in items:
        by_operation.setdefault(item.metadata['operation'], []).append(item)
    manifest = summary.get('manifest', {})
    groups = manifest.get('groups', [])
    expected_manifest = [(op, len(cases), cases[0].source_sha256) for op, cases in by_operation.items()]
    actual_manifest = [(x.get('operation'), x.get('count'), x.get('sha256')) for x in groups]
    if actual_manifest != expected_manifest:
        raise ValueError('Native report source manifest does not match the requested plan')
    if manifest.get('total_vectors_per_board') != len(items):
        raise ValueError('Native report case total does not match the plan')
    boards = summary.get('boards', [])
    if len(boards) != len(aliases) or {b.get('board') for b in boards} != set(aliases):
        raise ValueError('Native report board identities do not match the requested targets')
    repeats = summary.get('timing', {}).get('repeats', 0)
    if type(repeats) is not int or not 0 <= repeats <= 1_000_000:
        raise ValueError('Invalid native report repetition count')
    cases, errors, received = [], [], 0
    for board in boards:
        legacy_label = _label(board['board'])
        label = aliases[legacy_label]
        frequency = board.get('timing_cpu_hz')
        if frequency is not None and (type(frequency) is not int or frequency <= 0):
            raise ValueError('Invalid native clock frequency')
        rows_file = directory / legacy_label / 'vectors.jsonl'
        rows = [json.loads(line) for line in rows_file.read_text(encoding='utf-8').splitlines() if line.strip()] if rows_file.exists() else []
        received += len(rows)
        row_map, rows_by_operation = {}, {}
        for row in rows:
            key = f"native:{row.get('operation')}:{row.get('case_id')}"
            if key not in selected or key in row_map or row.get('board') != legacy_label:
                raise ValueError('Duplicate, unknown, or incorrectly attributed native case row')
            row_map[key] = row
            rows_by_operation.setdefault(row['operation'], []).append(row)
        raw_groups = board.get('groups', [])
        group_map = {g.get('operation'): g for g in raw_groups}
        if len(group_map) != len(raw_groups) or set(group_map) != set(by_operation):
            raise ValueError('Native group inventory does not match the planned groups')
        complete_by_operation = {}
        for operation, planned_cases in by_operation.items():
            group = group_map[operation]
            group_rows = rows_by_operation.get(operation, [])
            complete_by_operation[operation] = (
                group.get('status') in {'PASS', 'FAIL'}
                and group.get('total') == len(planned_cases)
                and group.get('received') == len(planned_cases)
                and len(group_rows) == len(planned_cases)
                and [r.get('index') for r in group_rows] == list(range(len(group_rows))))
        for item in items:
            m, row = item.metadata, row_map.get(item.id)
            group = group_map[m['operation']]
            complete = complete_by_operation[m['operation']]
            result_id = hashlib.sha256(f'{run_id}\0{attempt_id}\0{label}\0{item.id}'.encode()).hexdigest()[:32]
            record = {'case_result_id': result_id, 'case_id': item.id, 'name': item.name,
                      'instruction': m['operation'], 'target_id': label, 'run_id': run_id,
                      'attempt_id': attempt_id, 'status': 'ERROR', 'unit': 'case',
                      'source': item.source, 'source_sha256': item.source_sha256,
                      'input': {k: m[k] for k in ['a', 'b', 'rd', 'rs1', 'rs2', 'immediate']},
                      'expected': f"0x{m['expected']:08x}", 'actual': row.get('actual') if row else None,
                      'native_group_status': group.get('status'), 'measurement': None,
                      'timing': None, 'raw': row}
            if row is None:
                record['status'] = 'NOT_RUN' if group.get('status') == 'NOT_RUN' else 'ERROR'
                record['error'] = 'No result row was received'
            else:
                try:
                    if row.get('index') != m['index'] or row.get('expected') != record['expected']:
                        raise ValueError('Native case identity or expected value differs from the source oracle')
                    if not isinstance(row.get('actual'), str) or not re.fullmatch(r'0x[0-9a-fA-F]{8}', row['actual']):
                        raise ValueError('Native actual value is not an RV32 word')
                    if row.get('nonce') != group.get('nonce'):
                        raise ValueError('Native case nonce does not match the completed group')
                    measurement = _measurement(row, repeats, frequency)
                    record.update(measurement=measurement, timing=measurement)
                    changed = measurement['changed_results'] if measurement else 0
                    record['status'] = 'FAIL' if int(row['actual'], 16) != m['expected'] or changed else 'PASS'
                    if row.get('status') not in {'PASS', 'FAIL'}:
                        raise ValueError('Native row was not marked verified by its original collector')
                    if row.get('status') == 'FAIL' and record['status'] == 'PASS':
                        raise ValueError('Native row verdict conflicts with its retained observations')
                    if not complete:
                        raise ValueError('Native group did not complete; partial rows are not verified results')
                except (TypeError, ValueError, KeyError) as exc:
                    record.update(status='ERROR', error=str(exc))
            cases.append(record)
            if record['status'] in {'ERROR', 'NOT_RUN'}:
                errors.append(record.get('error', record['status']))
    counts = Counter(x['status'] for x in cases)
    status = 'ERROR' if errors or summary.get('error') else ('FAIL' if counts['FAIL'] else 'PASS')
    if summary.get('status') not in {'PASS', 'FAIL_OR_ERROR'}:
        status = 'ERROR'
    if summary.get('timing', {}).get('report_error'):
        status = 'ERROR'
    artifacts = [_artifact(path, directory) for path in sorted(directory.rglob('*'))
                 if path.is_file() and ('build' not in path.relative_to(directory).parts
                                       or path.suffix in {'.elf', '.bin'})]
    return BackendResult(status=status,
                         counts={'unit': 'case', 'scheduled': len(items) * len(boards), 'received': received,
                                 'executed': counts['PASS'] + counts['FAIL'], 'passed': counts['PASS'],
                                 'failed': counts['FAIL'], 'error': counts['ERROR'], 'not_run': counts['NOT_RUN'],
                                 'timing_samples': sum((x['measurement'] or {}).get('sample_count', 0) for x in cases)},
                         cases=cases, artifacts=artifacts,
                         details={'native_summary': summary, 'native_run_dir': str(directory),
                                  'target_aliases': aliases, 'errors': sorted(set(errors)),
                                  'build_reuse': 'disabled: preserved v3.1 engine creates fresh firmware builds'})


class NativeBackend:
    """Subprocess adapter; source, firmware, LCD, serial, and native reports stay intact."""

    def validate_plan(self, plan):
        if plan.target.capabilities.get('xlen', 32) != 32:
            raise ValueError('The preserved ESP32-C6 backend requires XLEN 32')
        self.commands(plan, Path("planned-native-output"))

    def planning_inputs(self, target, items, options):
        if not target.config.get('console_device_guard'):
            return {}
        root = Path(__file__).resolve().parents[1]
        return {str(path): sha256_file(path) for path in (
            root / 'web_console/native_guard.py', root / 'web_console/device_guard.py',
            root / 'web_console/devices.py')}

    def commands(self, plan: RunPlan, output: Path) -> list[tuple[list[str], dict[str, str]]]:
        unknown = set(plan.options) - _RUN_OPTIONS
        if unknown:
            raise ValueError(f'Unknown native run options: {sorted(unknown)}')
        config = plan.target.config
        if set(config) - _CONFIG_KEYS:
            raise ValueError(f'Unknown native target fields: {sorted(set(config) - _CONFIG_KEYS)}')
        if 'toolchain' in config and not isinstance(config['toolchain'], dict):
            raise ValueError('Native toolchain configuration must be a mapping')
        if 'python' in config and 'idf_python' in config:
            raise ValueError('Use only one of python or idf_python')
        if 'env' in config and (not isinstance(config['env'], dict)
                or any(not isinstance(k, str) or not isinstance(v, str) for k, v in config['env'].items())):
            raise ValueError('Native environment overrides must map strings to strings')
        repeats = plan.options.get('timing_repeats', 10000)
        if type(repeats) is not int or not 0 <= repeats <= 1_000_000:
            raise ValueError('timing_repeats must be an integer from 0 through 1000000')
        groups, source_root = _planned_groups(plan.items)
        board_specs = config.get('boards')
        if board_specs is None:
            board_specs = [{'label': plan.target.id, 'port': config.get('port'),
                            'type': config.get('type'), **({'lcd': config['lcd']} if 'lcd' in config else {})}]
        elif any(k in config for k in ('port', 'type', 'lcd')):
            raise ValueError('Do not mix boards with single-board fields')
        if not isinstance(board_specs, list) or not board_specs:
            raise ValueError('Provide one or more native board profiles')
        normalized = []
        for board in board_specs:
            if not isinstance(board, dict) or set(board) - {'label', 'port', 'type', 'lcd'}:
                raise ValueError('Unknown native board field')
            label, port, board_type = _label(board.get('label')), board.get('port'), board.get('type')
            if not isinstance(port, str) or not port.strip() or '\x00' in port:
                raise ValueError('Every board needs a nonempty serial port')
            if board_type not in {'xiao', 'waveshare'}:
                raise ValueError('Native board type must be xiao or waveshare')
            lcd = board.get('lcd', board_type == 'waveshare')
            if type(lcd) is not bool or (lcd and board_type != 'waveshare'):
                raise ValueError('LCD support requires a Waveshare board profile')
            normalized.append({'label': label, 'port': port.strip(), 'lcd': lcd})
        for key in ('label', 'port'):
            values = [board[key].casefold() for board in normalized]
            if len(set(values)) != len(values):
                raise ValueError(f'Each native board {key} must be unique')
        python = config.get('idf_python', config.get('python', sys.executable))
        if not isinstance(python, str) or not python:
            raise ValueError('Native Python executable must be a nonempty path or command')
        entry = [str(VENDOR_ROOT / 'act4_dualboard.py')]
        guard = config.get('console_device_guard')
        if guard is not None:
            if not isinstance(guard, dict) or config.get('boards') or guard.get('port') != config.get('port'):
                raise ValueError('Console identity guard requires one pinned serial board')
            entry = [str(Path(__file__).resolve().parents[1] / 'web_console/native_guard.py'),
                     '--board-json', json.dumps(guard, allow_nan=False), '--']
        base = [python, '-u', *entry, 'run',
                '--source', str(source_root), '--tests', ','.join(groups), '--timing-repeats', str(repeats)]
        for option in ('build_timeout', 'flash_timeout', 'group_timeout', 'group_idle_timeout'):
            if option in plan.options:
                base += ['--' + option.replace('_', '-'), str(_positive(plan.options[option], option))]
        if 'process_timeout' in plan.options:
            _positive(plan.options['process_timeout'], 'process_timeout')
        # The preserved engine assigns its LCD variant to one reserved alias.
        # More than one LCD board therefore gets a separate native invocation.
        batches = [normalized] if sum(b['lcd'] for b in normalized) <= 1 else [[b] for b in normalized]
        commands = []
        for index, batch in enumerate(batches):
            destination = output / f'batch-{index + 1}'
            argv, aliases = base + ['--output', str(destination)], {}
            for board_index, board in enumerate(batch):
                alias = 'waveshare' if board['lcd'] else board['label']
                if not board['lcd'] and alias.casefold() == 'waveshare':
                    alias = f'board_{board_index + 1}'
                while alias in aliases:
                    alias += '_1'
                aliases[alias] = board['label']
                argv += ['--board', f"{alias}={board['port']}"]
            if not any(b['lcd'] for b in batch):
                argv.append('--no-waveshare-lcd')
            commands.append((argv, aliases))
        return commands

    def execute(self, plan: RunPlan, context: RunContext) -> BackendResult:
        from execution.native_cleanup import NativeBuildCleanup
        from execution.process import ProcessCleanupError, run_command
        verify_vendor()
        output = context.run_dir / 'native'
        if any(char.isspace() for char in str(output.resolve())):
            raise ValueError('The preserved ESP-IDF backend requires a result path without spaces')
        commands = self.commands(plan, output)
        python, environment = resolve_runtime(plan.target.config)
        environment = {**environment, 'PYTHONDONTWRITEBYTECODE': '1'}
        aggregate = BackendResult(status='PASS',
                                  counts={'unit': 'case', 'scheduled': sum(len(plan.items) * len(aliases) for _, aliases in commands),
                                          'received': 0, 'executed': 0, 'passed': 0, 'failed': 0,
                                          'error': 0, 'not_run': 0, 'timing_samples': 0},
                                  details={'native_runs': []})
        for index, (argv, aliases) in enumerate(commands):
            argv[0] = python
            if context.cancel_path.exists():
                aggregate.status = 'CANCELLED'
                break
            destination = output / f'batch-{index + 1}'
            cleanup = NativeBuildCleanup(context.run_dir, destination)
            invoked = child_verified = supervisor_stopped = False
            journal_count = 0
            abnormal_exit = True
            cleanup_reason = 'Native invocation has not started'
            result = None

            def emit_process(kind, **payload):
                nonlocal supervisor_stopped, abnormal_exit
                if kind == 'process_finished':
                    supervisor_stopped = type(payload.get('returncode')) is int
                    abnormal_exit = (payload.get('returncode') != 0 or payload.get('timed_out')
                                     or payload.get('cancelled'))
                return context.emit(kind, **payload)

            try:
                context.emit('native_started', phase='execution', targets=list(aliases.values()),
                             scheduled=len(plan.items) * len(aliases), unit='case',
                             cancellation_boundary='after current native invocation')
                invoked = True
                cleanup_reason = 'Native supervisor termination is unconfirmed'
                try:
                    process = run_command(argv, cwd=VENDOR_ROOT, env=environment,
                                          timeout=plan.options.get('process_timeout'),
                                          log_path=context.run_dir / f'native-batch-{index + 1}.log',
                                          emit=emit_process, cancel_path=None,
                                          interrupt_before_terminate=True)
                    supervisor_stopped = type(process.returncode) is int
                    abnormal_exit = process.returncode != 0 or process.timed_out or process.cancelled
                except BaseException as exc:
                    if isinstance(exc, ProcessCleanupError):
                        supervisor_stopped = False
                    journal_count = verify_command_cleanup(destination)
                    child_verified = True
                    raise
                journal_count = verify_command_cleanup(destination)
                child_verified = True
                summaries = list(destination.glob('*/report.json'))
                if len(summaries) != 1:
                    result = BackendResult('ERROR', counts={'unit': 'case'},
                                           details={'error': 'Native runner did not produce exactly one report.json',
                                                    'returncode': process.returncode})
                else:
                    result = import_native_result(summaries[0].parent, plan.items, aliases,
                                                  context.run_id, context.attempt_id)
                    received_repeats = result.details['native_summary'].get('timing', {}).get('repeats', 0)
                    if received_repeats != plan.options.get('timing_repeats', 10000):
                        result.status = 'ERROR'
                        result.details['error'] = 'Native report repetition count differs from the requested plan'
                    prefix = summaries[0].parent.relative_to(context.run_dir)
                    for artifact in result.artifacts:
                        artifact['path'] = str(prefix / artifact['path'])
                    if process.returncode != 0 and result.status == 'PASS':
                        result.status = 'ERROR'
                        result.details['error'] = 'Native process exited unsuccessfully despite passing case data'
            finally:
                allowed = not invoked or (supervisor_stopped and child_verified)
                if invoked and not child_verified:
                    cleanup_reason = 'Native child termination is unconfirmed'
                if allowed and invoked and abnormal_exit and not journal_count:
                    allowed = False
                    cleanup_reason = 'Abnormal Native exit without child command journals'
                if allowed:
                    cleanup_reason = ('Native supervisor and child termination confirmed' if invoked
                                      else 'Setup failed before Native invocation')
                record = cleanup.finish(allowed=allowed, reason=cleanup_reason,
                                        artifacts=result.artifacts if result is not None else ())
                if result is not None:
                    result.details['cleanup'] = record
            if process.timed_out:
                result.status = 'TIMEOUT'
            elif process.cancelled:
                result.status = 'CANCELLED'
            aggregate.cases.extend(result.cases)
            aggregate.artifacts.extend(result.artifacts)
            aggregate.details['native_runs'].append(result.details)
            for key, value in result.counts.items():
                if key not in {'unit', 'scheduled'}:
                    aggregate.counts[key] = aggregate.counts.get(key, 0) + value
            priority = {'PASS': 0, 'FAIL': 1, 'ERROR': 2, 'TIMEOUT': 3, 'CANCELLED': 4}
            if priority[result.status] > priority[aggregate.status]:
                aggregate.status = result.status
            context.emit('native_finished', phase='collection', status=result.status,
                         targets=list(aliases.values()), counts=result.counts)
            if process.cancelled or process.timed_out:
                break
            if context.cancel_path.exists():
                context.emit('cancellation_acknowledged', phase='execution',
                             boundary='native invocation completed', status='CANCELLED')
                aggregate.status = 'CANCELLED'
                break
        accounted = sum(aggregate.counts[key] for key in ('passed', 'failed', 'error', 'not_run'))
        aggregate.counts['not_run'] += max(0, aggregate.counts['scheduled'] - accounted)
        return aggregate
