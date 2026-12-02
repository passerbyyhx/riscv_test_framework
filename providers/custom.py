"""Discover portable data tests without importing or evaluating user code."""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

from common.models import TestItem

_IDENTIFIER = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_.-]*$')
_MANIFEST_FIELDS = {'schema_version', 'suite', 'description', 'tests'}
_CASE_FIELDS = {'id', 'name', 'description', 'input', 'expected', 'requirements', 'measurement', 'tags'}


def _json_value(value: Any, location: str) -> None:
    """Reject YAML-specific values and non-finite numbers before persistence."""
    if value is None or isinstance(value, (str, bool, int)):
        return
    if isinstance(value, float) and math.isfinite(value):
        return
    if isinstance(value, list):
        for child in value:
            _json_value(child, location)
        return
    if isinstance(value, dict) and all(isinstance(key, str) for key in value):
        for child in value.values():
            _json_value(child, location)
        return
    raise ValueError(f'{location}: values must be finite JSON-compatible data')


def _identifier(value: Any, location: str) -> str:
    if not isinstance(value, str) or not _IDENTIFIER.fullmatch(value):
        raise ValueError(f'{location}: use letters, digits, dots, underscores, or hyphens')
    return value


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if not isinstance(key, str):
            raise ValueError('Mapping keys must be strings')
        if key in result:
            raise ValueError(f'Duplicate mapping key: {key}')
        result[key] = value
    return result


def _load(path: Path) -> tuple[dict[str, Any], str]:
    raw = path.read_bytes()
    try:
        if path.suffix.lower() == '.json':
            data = json.loads(raw, object_pairs_hook=_unique_pairs)
        else:
            try:
                import yaml
            except ImportError as exc:
                raise ValueError('YAML test manifests require PyYAML; run the project setup launcher') from exc
            class UniqueLoader(yaml.SafeLoader):
                pass

            def mapping(loader, node):
                return _unique_pairs((loader.construct_object(key, deep=True),
                                      loader.construct_object(value, deep=True)) for key, value in node.value)

            UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, mapping)
            try:
                data = yaml.load(raw, Loader=UniqueLoader)
            except yaml.YAMLError as exc:
                raise ValueError(f'{path}: invalid YAML test manifest: {exc}') from exc
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f'{path}: invalid test manifest: {exc}') from exc
    if not isinstance(data, dict):
        raise ValueError(f'{path}: manifest must be a mapping')
    _json_value(data, str(path))
    unknown = set(data) - _MANIFEST_FIELDS
    if unknown:
        raise ValueError(f'{path}: unknown manifest fields: {sorted(unknown)}')
    if 'description' in data and not isinstance(data['description'], str):
        raise ValueError(f'{path}: description must be a string')
    if data.get('schema_version') != '1.0':
        raise ValueError(f'{path}: unsupported test manifest schema_version; expected "1.0"')
    return data, hashlib.sha256(raw).hexdigest()


class CustomProvider:
    """Collect stable logical cases; source digests remain separate identities."""

    def discover(self, options: dict) -> list[TestItem]:
        unknown = set(options) - {'root'}
        if unknown:
            raise ValueError(f'Unknown custom provider options: {sorted(unknown)}')
        root = Path(options.get('root', Path(__file__).resolve().parents[1] / 'test_data')).expanduser().resolve()
        if not root.is_dir():
            raise ValueError(f'Test data directory does not exist: {root}')
        items: list[TestItem] = []
        seen: set[str] = set()
        for path in sorted(root.rglob('*')):
            if not path.is_file() or path.suffix.lower() not in {'.json', '.yaml', '.yml'}:
                continue
            if not path.resolve().is_relative_to(root):
                raise ValueError(f'Test data link leaves the selected directory: {path}')
            data, digest = _load(path)
            suite = _identifier(data.get('suite'), f'{path}: suite')
            rows = data.get('tests')
            if not isinstance(rows, list):
                raise ValueError(f'{path}: tests must be a list')
            for row in rows:
                if not isinstance(row, dict):
                    raise ValueError(f'{path}: every test must be a mapping')
                extra = set(row) - _CASE_FIELDS
                if extra:
                    raise ValueError(f'{path}: unknown test fields: {sorted(extra)}')
                logical_id = _identifier(row.get('id'), f'{path}: test id')
                identity = f'custom:{suite}:{logical_id}'
                if identity in seen:
                    raise ValueError(f'Duplicate case identity: {identity}')
                if 'expected' not in row:
                    raise ValueError(f'{identity}: expected is required and must be independent of DUT output')
                requirements = row.get('requirements', [])
                if not isinstance(requirements, list) or not all(isinstance(x, str) and x for x in requirements):
                    raise ValueError(f'{identity}: requirements must be a list of nonempty strings')
                if 'measurement' in row and not isinstance(row['measurement'], dict):
                    raise ValueError(f'{identity}: measurement must be a mapping')
                for key in ('name', 'description'):
                    if key in row and not isinstance(row[key], str):
                        raise ValueError(f'{identity}: {key} must be a string')
                tags = row.get('tags', [])
                if not isinstance(tags, list) or not all(isinstance(x, str) for x in tags):
                    raise ValueError(f'{identity}: tags must be a list of strings')
                seen.add(identity)
                metadata = dict(row)
                metadata.update(suite=suite, logical_id=logical_id, manifest=str(path.relative_to(root)),
                                description=row.get('description', data.get('description', '')),
                                input=row.get('input', {}), expected=row['expected'])
                items.append(TestItem(id=identity, provider='custom', name=row.get('name', logical_id),
                                      source=str(path.resolve()), unit='case', source_sha256=digest,
                                      requirements=tuple(requirements), metadata=metadata))
        return items


Provider = CustomProvider
