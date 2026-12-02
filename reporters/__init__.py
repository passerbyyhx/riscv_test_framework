"""Offline canonical reports; hardware and compiler tools are never imported."""
from __future__ import annotations
from common.version import RESULT_SCHEMA_VERSION

import csv
import json
import warnings
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from reporters.html import render_html


def _dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, allow_nan=False)


def normalize_case(case: dict, index: int = 0) -> dict:
    """Expose a compact view while preserving the original record for Detail."""
    measurement = case.get('measurement') or case.get('timing') or {}
    if not isinstance(measurement, dict):
        measurement = {}
    identity = case.get('case_id', case.get('id', f'unknown-{index}'))
    return {
        'case_result_id': case.get('case_result_id', f"{case.get('target_id', '')}:{case.get('attempt_id', '')}:{identity}:{index}"),
        'case_id': identity,
        'name': case.get('name', identity),
        'target_id': case.get('target_id', case.get('target', '')),
        'attempt_id': case.get('attempt_id', ''),
        'instruction': case.get('instruction', ''),
        'unit': case.get('unit', 'case'),
        'status': str(case.get('status', 'UNKNOWN')).upper(),
        'expected': case.get('expected'),
        'actual': case.get('actual'),
        'input': case.get('input', {}),
        'measurement': measurement,
        'raw': case,
    }


def _junit(cases: list[dict], result: dict, path: Path) -> None:
    skipped = {'SKIP', 'SKIPPED', 'UNSUPPORTED', 'EXCLUDED', 'MISSING_BACKEND', 'NOT_RUN'}
    failures = sum(row['status'] == 'FAIL' for row in cases)
    errors = sum(row['status'] not in {'PASS', 'FAIL'} | skipped for row in cases)
    run_status = str(result.get('status', 'UNKNOWN')).upper()
    aggregate_failure = run_status == 'FAIL' and failures == 0
    aggregate_error = run_status not in {'PASS', 'FAIL', 'COMPLETED', 'NO_TESTS'} and errors == 0
    root = ET.Element('testsuite', name=str(result.get('provider', 'riscv')),
                      tests=str(len(cases) + int(aggregate_failure or aggregate_error)),
                      failures=str(failures + int(aggregate_failure)), errors=str(errors + int(aggregate_error)),
                      skipped=str(sum(row['status'] in skipped for row in cases)))
    properties = ET.SubElement(root, 'properties')
    for name, value in {'run_id': result.get('run_id', ''), 'status': result.get('status', 'UNKNOWN'),
                        'counting_note': 'Entries preserve their program or case unit; no timing pooling.'}.items():
        ET.SubElement(properties, 'property', name=name, value=str(value))
    for row in cases:
        node = ET.SubElement(root, 'testcase', name=str(row['name']),
                             classname=str(row['target_id']), id=str(row['case_result_id']))
        ET.SubElement(node, 'properties')
        status = row['status']
        if status == 'FAIL':
            detail = ET.SubElement(node, 'failure', type='ArchitecturalMismatch', message='Observed result differs from the expected result')
            detail.text = _dump({'expected': row['expected'], 'actual': row['actual']})
        elif status in skipped:
            ET.SubElement(node, 'skipped', message=status)
        elif status != 'PASS':
            detail = ET.SubElement(node, 'error', type=status, message='An architectural verdict could not be established')
            detail.text = _dump(row['raw'])
    if aggregate_failure or aggregate_error:
        node = ET.SubElement(root, 'testcase', name='Run execution outcome', classname='framework.run')
        detail = ET.SubElement(node, 'failure' if aggregate_failure else 'error', type=run_status,
                               message='The aggregate run did not complete successfully')
        detail.text = _dump(result.get('details', {}))
    ET.ElementTree(root).write(path, encoding='utf-8', xml_declaration=True)


def _csv(cases: list[dict], path: Path) -> None:
    columns = ['case_result_id', 'case_id', 'name', 'target_id', 'attempt_id', 'unit', 'instruction',
               'status', 'sample_count', 'mean_cycles', 'sample_sd_cycles', 'min_cycles', 'max_cycles',
               'mean_ns', 'sample_sd_ns', 'input', 'expected', 'actual']
    with path.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in cases:
            values = {key: row.get(key, '') for key in columns}
            values.update({key: row['measurement'].get(key, '') for key in columns if key in row['measurement']})
            for key in ('input', 'expected', 'actual'):
                values[key] = _dump(values[key])
            # A CSV opened as a spreadsheet must not interpret supplied names as formulas.
            for key, value in values.items():
                if isinstance(value, str) and value.startswith(('=', '+', '-', '@', '\t', '\r')):
                    values[key] = "'" + value
            writer.writerow(values)


def generate(result: dict, run_dir: Path) -> list[Path]:
    """Create reports from saved evidence. Missing optional PDF support is explicit."""
    if result.get('schema_version') != RESULT_SCHEMA_VERSION:
        raise ValueError('Unsupported result schema version; expected 1.0')
    raw_cases = result.get('cases', [])
    if not isinstance(raw_cases, list) or not all(isinstance(x, dict) for x in raw_cases):
        raise ValueError('Result cases must be a list of records')
    # Validate before writing so invalid floating-point evidence is not silently changed.
    encoded_result = _dump(result)
    cases = [normalize_case(row, index) for index, row in enumerate(raw_cases)]
    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    paths = [run_dir / name for name in ('report.json', 'report.csv', 'junit.xml', 'report.html')]
    paths[0].write_text(encoded_result + '\n', encoding='utf-8')
    _csv(cases, paths[1])
    _junit(cases, result, paths[2])
    paths[3].write_text(render_html(result, cases), encoding='utf-8')
    try:
        from reporters.pdf import render_pdf
        render_pdf(result, run_dir / 'summary.pdf')
        paths.append(run_dir / 'summary.pdf')
    except ImportError as exc:
        warning = ('PDF was not generated because the optional report dependency is unavailable. '
                   'Run the setup launcher with reporting dependencies, then regenerate this report. '
                   f'Missing dependency: {exc.name or "ReportLab"}.')
        warning_path = run_dir / 'report_warnings.json'
        warning_path.write_text(_dump({'warnings': [warning]}) + '\n', encoding='utf-8')
        paths.append(warning_path)
        warnings.warn(warning, RuntimeWarning, stacklevel=2)
    return paths
