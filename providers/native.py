"""Catalog the immutable ACT4-derived native RV32I source subset."""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from types import ModuleType

from common.models import TestItem

VENDOR_ROOT = Path(__file__).resolve().parents[1] / 'vendor' / 'native'
DEFAULT_SOURCE = VENDOR_ROOT / 'sources' / 'act4'
NATIVE_VERSION = '3.1.0'
MANIFEST_SHA256 = '137b735f97e094e91bc5e8d271a1ba7f9fb31df373ae337ba06ddcad2f012120'


def verify_vendor() -> dict[str, dict]:
    """Verify every file in the original release manifest before using its code."""
    raw_manifest = (VENDOR_ROOT / 'PACKAGE_SHA256.json').read_bytes()
    if hashlib.sha256(raw_manifest).hexdigest() != MANIFEST_SHA256:
        raise ValueError('Native release manifest integrity check failed')
    manifest = json.loads(raw_manifest)
    if manifest.get('version') != NATIVE_VERSION:
        raise ValueError('Unsupported native vendor release')
    for relative, expected in manifest['files'].items():
        path = (VENDOR_ROOT / relative).resolve()
        if not path.is_relative_to(VENDOR_ROOT.resolve()):
            raise ValueError('Native manifest path escapes the vendor directory')
        raw = path.read_bytes()
        if len(raw) != expected['bytes'] or hashlib.sha256(raw).hexdigest() != expected['sha256']:
            raise ValueError(f'Native vendor integrity check failed: {relative}')
    return manifest['files']


def source_module() -> ModuleType:
    """Load the preserved, dependency-free translator without modifying sys.path."""
    name = '_riscv_native_source_vectors_3_1'
    if name not in sys.modules:
        verify_vendor()
        source_path = VENDOR_ROOT / 'source_vectors.py'
        spec = importlib.util.spec_from_file_location(name, source_path)
        if spec is None or spec.loader is None:
            raise ImportError('Could not load the native source translator')
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        # Compile verified source directly so catalog discovery creates no vendor bytecode.
        exec(compile(source_path.read_bytes(), str(source_path), 'exec'), module.__dict__)
    return sys.modules[name]


def operations(value: str | list[str] | tuple[str, ...] = 'all') -> tuple[str, ...]:
    """Validate native group selection without silently changing its order."""
    available = source_module().SOURCE_OPERATIONS
    if value == 'all':
        return available
    if isinstance(value, str):
        selected = tuple(x.strip().upper() for x in value.split(','))
    elif isinstance(value, (tuple, list)):
        selected = tuple(str(x).upper() for x in value)
    else:
        raise ValueError('Native tests must be all, a comma-separated string, or a list')
    if not selected or any(x not in available for x in selected) or len(set(selected)) != len(selected):
        raise ValueError('Select distinct supported native instruction groups')
    return selected


class NativeProvider:
    """Expose each source-derived case while retaining its original group semantics."""

    def discover(self, options: dict) -> list[TestItem]:
        unknown = set(options) - {'source', 'tests'}
        if unknown:
            raise ValueError(f'Unknown native provider options: {sorted(unknown)}')
        verify_vendor()
        module = source_module()
        root = Path(options.get('source', DEFAULT_SOURCE)).expanduser().resolve()
        items = []
        for operation in operations(options.get('tests', 'all')):
            source = module.load_source_vectors(root, operation)
            for index, vector in enumerate(source.vectors):
                metadata = {**asdict(vector), 'operation': operation, 'index': index,
                            'source_commit': module.SOURCE_COMMIT, 'native_version': NATIVE_VERSION,
                            'selection_unit': 'instruction_group', 'source_root': str(root)}
                items.append(TestItem(id=f'native:{operation}:{vector.label}', provider='native',
                                      name=f'{operation} case {index}: {vector.label}',
                                      source=str(source.source_path.resolve()), unit='case',
                                      source_sha256=source.source_sha256,
                                      requirements=('RV32I', 'ESP32-C6-native-harness'), metadata=metadata))
        return items
