"""Lossless, versioned CSV exchange and offline report rendering."""
from __future__ import annotations

import csv
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import re
import tempfile
import threading
from web_console.settings import json_safe

FORMAT = 'riscv-test-report'
FORMAT_VERSION = '1'
MAX_BYTES = 64 * 1024 * 1024
MAX_CASES = 200000
_CSV_LOCK = threading.Lock()
_FIELDS = ['format', 'version', 'record_type', 'index', 'case_id', 'target_id',
           'status', 'sample_count', 'mean_cycles', 'payload_sha256', 'payload_json']
_SECRET_KEYS = {'password', 'passwd', 'access_token', 'refresh_token', 'api_key',
                'private_key', 'connection_string'}
_CREDENTIAL_URI = re.compile(r'\b(?:mysql|mssql|postgresql)(?:\+[\w]+)?://[^\s/:@]+:[^\s@]+@', re.I)


def validate_report(report):
    """Reject malformed evidence and credential-bearing fields before persistence."""
    if not isinstance(report, dict):
        raise ValueError('A report must be a JSON object')
    cases = report.get('cases', [])
    if not isinstance(cases, list) or len(cases) > MAX_CASES or not all(isinstance(row, dict) for row in cases):
        raise ValueError('Report cases must be a bounded list of objects')
    stack = [(report, 0)]
    while stack:
        value, depth = stack.pop()
        if depth > 80:
            raise ValueError('Report nesting is too deep')
        if isinstance(value, dict):
            for key, child in value.items():
                if not isinstance(key, str):
                    raise ValueError('Report object keys must be strings')
                if key.casefold() in _SECRET_KEYS:
                    raise ValueError('Report contains a credential field; remove secrets before saving or exporting')
                stack.append((child, depth + 1))
        elif isinstance(value, list):
            stack.extend((child, depth + 1) for child in value)
        elif isinstance(value, float) and not math.isfinite(value):
            raise ValueError('Report contains a nonfinite number')
        elif isinstance(value, str) and _CREDENTIAL_URI.search(value):
            raise ValueError('Report contains a credential-bearing connection URI')
        elif not isinstance(value, (str, int, float, bool, type(None))):
            raise ValueError('Report contains a non-JSON value')
    encoded = json.dumps(report, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(',', ':'))
    if len(encoded.encode('utf-8')) > MAX_BYTES:
        raise ValueError('Report exceeds the 64 MiB size limit')
    return encoded


def _safe_cell(value):
    value = '' if value is None else str(value)
    return "'" + value if (value.startswith(('\t', '\r', '\n')) or
                           value.lstrip(' \t\r\n').startswith(('=', '+', '-', '@'))) else value


def _payload(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


def export_csv(report):
    """Keep readable case columns and a checksummed canonical JSON payload per row."""
    validate_report(report)
    output = io.StringIO(newline='')
    writer = csv.DictWriter(output, fieldnames=_FIELDS, lineterminator='\n')
    writer.writeheader()
    cases = report.get('cases', [])
    meta = {key: value for key, value in report.items() if key != 'cases'}
    records = [('run', 0, {'report': meta, 'cases_present': 'cases' in report,
                           'case_count': len(cases)})]
    records.extend(('case', index, case) for index, case in enumerate(cases))
    for kind, index, value in records:
        encoded = _payload(value)
        measurement = value.get('measurement') or value.get('timing') or {}
        if not isinstance(measurement, dict):
            measurement = {}
        writer.writerow({'format': FORMAT, 'version': FORMAT_VERSION, 'record_type': kind,
                         'index': index, 'case_id': _safe_cell(value.get('case_id', value.get('id', ''))),
                         'target_id': _safe_cell(value.get('target_id', '')),
                         'status': _safe_cell(value.get('status', '')),
                         'sample_count': _safe_cell(measurement.get('sample_count', '')),
                         'mean_cycles': _safe_cell(measurement.get('mean_cycles', '')),
                         'payload_sha256': sha256(encoded.encode()).hexdigest(), 'payload_json': encoded})
    result = output.getvalue().encode('utf-8-sig')
    if len(result) > MAX_BYTES:
        raise ValueError('Exported CSV exceeds the 64 MiB size limit')
    return result


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON field in report CSV')
        result[key] = value
    return result


def _json(text):
    def reject(value):
        raise ValueError('Nonfinite JSON value in report CSV')
    try:
        return json.loads(text, parse_constant=reject, object_pairs_hook=_unique_object)
    except (json.JSONDecodeError, RecursionError) as error:
        raise ValueError('Invalid JSON payload in report CSV') from error


def import_csv(content):
    """Restore v1 evidence exactly; older flat CSV remains explicitly partial."""
    if not isinstance(content, bytes) or not content or len(content) > MAX_BYTES:
        raise ValueError('CSV must be nonempty bytes smaller than 64 MiB')
    try:
        text = content.decode('utf-8-sig')
    except UnicodeDecodeError as error:
        raise ValueError('CSV must be UTF-8 encoded') from error
    if '\x00' in text:
        raise ValueError('CSV contains a NUL byte')
    try:
        with _CSV_LOCK:
            previous = csv.field_size_limit()
            try:
                csv.field_size_limit(MAX_BYTES)
                reader = csv.DictReader(io.StringIO(text, newline=''), strict=True)
                fields = reader.fieldnames
                if not fields or len(fields) != len(set(fields)):
                    raise ValueError('CSV has a missing or duplicate header')
                rows = []
                for row in reader:
                    if None in row or any(value is None for value in row.values()):
                        raise ValueError('CSV row width differs from its header')
                    rows.append(row)
                    if len(rows) > MAX_CASES + 1:
                        raise ValueError('CSV contains too many observations')
            finally:
                csv.field_size_limit(previous)
    except csv.Error as error:
        raise ValueError('Malformed report CSV') from error
    if 'payload_json' not in fields:
        return _import_legacy(content, fields, rows)
    if fields != _FIELDS or not rows:
        raise ValueError('Unsupported versioned report CSV header')
    metadata, cases = None, []
    for position, row in enumerate(rows):
        if row['format'] != FORMAT or row['version'] != FORMAT_VERSION:
            raise ValueError('Unsupported report CSV format or version')
        if sha256(row['payload_json'].encode()).hexdigest() != row['payload_sha256']:
            raise ValueError('Report CSV payload checksum mismatch')
        value = _json(row['payload_json'])
        if not isinstance(value, dict):
            raise ValueError('Report CSV records must contain objects')
        if position == 0:
            if row['record_type'] != 'run' or row['index'] != '0':
                raise ValueError('Report CSV must begin with one run record')
            metadata = value
        else:
            if row['record_type'] != 'case' or row['index'] != str(position - 1):
                raise ValueError('Report CSV case order is incomplete or duplicated')
            cases.append(value)
    if (not isinstance(metadata.get('report'), dict) or type(metadata.get('case_count')) is not int or
            type(metadata.get('cases_present')) is not bool or metadata['case_count'] != len(cases)):
        raise ValueError('Report CSV metadata or case count is invalid')
    report = metadata['report']
    if 'cases' in report or (not metadata['cases_present'] and cases):
        raise ValueError('Report CSV has conflicting case metadata')
    if metadata['cases_present']:
        report['cases'] = cases
    validate_report(report)
    return report


def _import_legacy(content, fields, rows):
    if 'status' not in fields or not ({'case_id', 'id', 'case_result_id'} & set(fields)):
        raise ValueError('Unrecognized legacy report CSV; case identity and status are required')
    cases, counts = [], {}
    measurement_fields = {'sample_count', 'mean_cycles', 'sample_sd_cycles', 'min_cycles',
                          'max_cycles', 'mean_ns', 'sample_sd_ns', 'sum', 'sum_sq'}
    for row in rows:
        case = dict(row)
        # Old exports escaped formulas inconsistently; preserve their spelling verbatim.
        for key in ('input', 'expected', 'actual'):
            if row.get(key):
                try:
                    case[key] = _json(row[key])
                except ValueError:
                    pass
        measurement = {}
        for key in measurement_fields:
            value = row.get(key, '')
            if value:
                try:
                    measurement[key] = _json(value)
                except ValueError:
                    measurement[key] = value
        if measurement:
            case['measurement'] = measurement
        cases.append(case)
        status = str(case.get('status', 'UNKNOWN')).upper()
        counts[status] = counts.get(status, 0) + 1
    report = {'schema_version': '1.0', 'run_id': 'legacy-' + sha256(content).hexdigest()[:20],
              'status': 'IMPORTED_PARTIAL', 'cases': cases, 'counts': counts,
              'import_metadata': {'format': 'legacy_csv', 'partial': True,
                                  'missing': ['Original run configuration', 'Framework and toolchain versions',
                                              'Complete phase and raw evidence metadata'],
                                  'formula_escaping': 'Preserved; no apostrophes removed'}}
    validate_report(report)
    return report


def render_report_html(report):
    validate_report(report)
    from reporters import normalize_case
    from reporters.html import render_html
    displayed = json_safe(report)
    return render_html(displayed, [normalize_case(row, index) for index, row in enumerate(displayed.get('cases', []))])


def export_pdf(report):
    validate_report(report)
    from reporters.pdf import render_pdf
    with tempfile.TemporaryDirectory(prefix='riscv-report-') as temporary:
        path = Path(temporary) / 'summary.pdf'
        render_pdf(report, path)
        return path.read_bytes()
