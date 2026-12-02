"""Read-only ACT catalog and verified, portable snapshot materialization."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

from common.models import TestItem

VENDOR = Path(__file__).resolve().parents[1] / 'vendor' / 'upstream'
HEADER_KEYS = {'REQUIRED_EXTENSIONS', 'FORBIDDEN_EXTENSIONS', 'MARCH', 'NEEDS_SIGNATURE', 'MIN_HARTS', 'params'}


from common.hashing import sha256_file as sha256

def parse_metadata(content: str) -> dict[str, Any]:
    """Parse the upstream header contract without importing its build environment."""
    import yaml
    start = content.find('START_TEST_CONFIG')
    stop = content.find('END_TEST_CONFIG')
    if start < 0 or stop < start:
        raise ValueError('Missing START_TEST_CONFIG/END_TEST_CONFIG metadata markers')
    section = content[content.find('\n', start) + 1:content.rfind('\n', 0, stop)]
    lines = []
    for line in section.splitlines():
        stripped = line.lstrip()
        for prefix in ('//', '#', '*'):
            if stripped.startswith(prefix):
                line = stripped[len(prefix):]
                break
        lines.append(line)
    class UniqueLoader(yaml.SafeLoader):
        pass
    def unique_mapping(loader, node, deep=False):
        mapping = {}
        for key_node, value_node in node.value:
            key = loader.construct_object(key_node, deep=deep)
            if key in mapping:
                raise ValueError(f'Duplicate upstream metadata key: {key}')
            mapping[key] = loader.construct_object(value_node, deep=deep)
        return mapping
    UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)
    data = yaml.load('\n'.join(lines), Loader=UniqueLoader)
    if not isinstance(data, dict) or set(data) - HEADER_KEYS:
        raise ValueError('Invalid or unknown upstream test metadata keys')
    required = data.get('REQUIRED_EXTENSIONS')
    if not isinstance(required, list) or not required:
        raise ValueError('REQUIRED_EXTENSIONS must be a nonempty list')
    for value in required:
        if isinstance(value, str) and value:
            continue
        if isinstance(value, list) and value and all(isinstance(x, str) and x for x in value):
            continue
        raise ValueError('Required extension must be a name or a nonempty list of alternatives')
    if not isinstance(data.get('MARCH'), str) or not re.fullmatch(r'rv(?:32|64|\$\{XLEN\})[ieg].*', data['MARCH']):
        raise ValueError('Invalid or missing MARCH')
    forbidden = data.get('FORBIDDEN_EXTENSIONS', [])
    if not isinstance(forbidden, list) or not all(isinstance(x, str) for x in forbidden):
        raise ValueError('FORBIDDEN_EXTENSIONS must be a list of names')
    harts = data.get('MIN_HARTS', 1)
    if type(harts) is not int or harts < 1:
        raise ValueError('MIN_HARTS must be a positive integer')
    if type(data.get('NEEDS_SIGNATURE', True)) is not bool:
        raise ValueError('NEEDS_SIGNATURE must be Boolean')
    params = data.get('params', {})
    if not isinstance(params, dict) or not all(isinstance(k, str) and type(v) in (str, bool, int) for k, v in params.items()):
        raise ValueError('params must map names to integer, Boolean, or string values')
    return data


def _safe_name(name: str) -> PurePosixPath:
    if not name or '\\' in name or '\x00' in name or ':' in name:
        raise ValueError(f'Unsafe archive member: {name!r}')
    path = PurePosixPath(name)
    if path.is_absolute() or '..' in path.parts or not path.parts:
        raise ValueError(f'Unsafe archive member: {name!r}')
    return path


def _link_target(member: str, value: str, root: str) -> str:
    if not value or value.startswith('/') or '\\' in value or ':' in value or '\x00' in value:
        raise ValueError(f'Unsafe link target for {member}')
    parts = list(PurePosixPath(member).parent.parts)
    for piece in PurePosixPath(value).parts:
        if piece == '..':
            if len(parts) <= 1:
                raise ValueError(f'Link escapes the snapshot: {member}')
            parts.pop()
        elif piece != '.':
            parts.append(piece)
    if not parts or parts[0] != root:
        raise ValueError(f'Link escapes the snapshot: {member}')
    return '/'.join(parts)


def extract_snapshot(archive: Path, destination: Path) -> Path:
    """Extract into a new directory; resolve internal links as equivalent file copies.

    Validate the entire namespace and link graph before writing. This works on
    Windows without elevated symlink privileges. The original ZIP stays intact.
    """
    archive, destination = Path(archive), Path(destination)
    if destination.exists():
        raise FileExistsError(f'Refusing to overwrite an existing snapshot: {destination}')
    with zipfile.ZipFile(archive) as source:
        infos = source.infolist()
        if len(infos) > 100000 or sum(x.file_size for x in infos) > 2 * 1024**3:
            raise ValueError('Archive exceeds the snapshot extraction limits')
        paths: dict[str, zipfile.ZipInfo] = {}
        roots = set()
        aliases = set()
        links: dict[str, str] = {}
        for info in infos:
            path = _safe_name(info.filename)
            roots.add(path.parts[0])
            name = str(path)
            folded = name.casefold()
            if folded in aliases:
                raise ValueError(f'Duplicate or case-colliding archive member: {name}')
            aliases.add(folded)
            paths[name] = info
            mode = info.external_attr >> 16
            if not info.is_dir() and stat.S_IFMT(mode) not in (0, stat.S_IFREG, stat.S_IFLNK):
                raise ValueError(f'Unsupported special file: {name}')
        if len(roots) != 1:
            raise ValueError('Snapshot archive must have exactly one root directory')
        root = next(iter(roots))
        for name, info in paths.items():
            for parent in PurePosixPath(name).parents:
                if str(parent) in paths and not paths[str(parent)].is_dir():
                    raise ValueError(f'Archive parent is not a directory: {name}')
            if stat.S_ISLNK(info.external_attr >> 16):
                links[name] = _link_target(name, source.read(info).decode('utf-8'), root)
        resolved: dict[str, str] = {}
        def resolve(name: str, seen: set[str]) -> str:
            if name in seen:
                raise ValueError(f'Cyclic archive link: {name}')
            if name not in paths or paths[name].is_dir():
                raise ValueError(f'Link target is absent or not a file: {name}')
            if name in links:
                return resolve(links[name], seen | {name})
            return name
        for name in links:
            resolved[name] = resolve(name, set())
        destination.parent.mkdir(parents=True, exist_ok=True)
        staging = Path(tempfile.mkdtemp(prefix='.extract-', dir=destination.parent))
        try:
            for name, info in paths.items():
                target = staging.joinpath(*PurePosixPath(name).parts)
                if info.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                elif name not in links:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with source.open(info) as src, target.open('xb') as dst:
                        shutil.copyfileobj(src, dst)
                    target.chmod((info.external_attr >> 16) & 0o777 or 0o644)
            for name, target_name in resolved.items():
                target = staging.joinpath(*PurePosixPath(name).parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(staging.joinpath(*PurePosixPath(target_name).parts), target)
            os.rename(staging, destination)
        except BaseException:
            shutil.rmtree(staging, ignore_errors=True)
            raise
    return destination / root


def snapshot_manifest() -> dict[str, Any]:
    return json.loads((VENDOR / 'snapshot.json').read_text(encoding='utf-8'))


def materialize(destination: Path) -> Path:
    """Materialize the pinned source once; existing directories are never overwritten."""
    manifest = snapshot_manifest()
    archive = VENDOR / 'source.zip'
    if sha256(archive) != manifest['archive_sha256']:
        raise ValueError('Bundled upstream source archive failed SHA-256 verification')
    return extract_snapshot(archive, Path(destination))


def inventory() -> dict[str, Any]:
    """Return provided and generatable asset inventories without running generators."""
    manifest = snapshot_manifest()
    return {key: manifest[key] for key in ('archive_sha256', 'versions', 'counts', 'generation', 'target_profiles')}


class Provider:
    """Catalog the complete snapshot or discover new upstream-compatible sources."""
    def discover(self, options: dict) -> list[TestItem]:
        unknown = set(options) - {'root', 'elf_dir'}
        if unknown:
            raise ValueError(f'Unknown upstream provider options: {sorted(unknown)}')
        if options.get('root'):
            root = Path(options['root']).expanduser().resolve()
            tests = root / 'tests'
            if not tests.is_dir():
                raise ValueError(f'Upstream tests directory does not exist: {tests}')
            records = []
            for path in sorted(tests.rglob('*')):
                if path.suffix not in ('.S', '.c') or not path.is_file() or path.parent.name == 'env':
                    continue
                real = path.resolve()
                if not real.is_relative_to(root):
                    raise ValueError(f'Test source escapes its configured tree: {path}')
                metadata = parse_metadata(path.read_text(encoding='utf-8'))
                records.append({'relative_path': path.relative_to(tests).as_posix(), 'metadata': metadata,
                                'sha256': sha256(path), 'source': str(real)})
            archive_hash = None
        else:
            manifest = snapshot_manifest()
            archive = VENDOR / 'source.zip'
            archive_hash = sha256(archive)
            if archive_hash != manifest['archive_sha256'] or sha256(VENDOR / 'catalog.json') != manifest['catalog_sha256']:
                raise ValueError('Bundled upstream source/catalog digest mismatch')
            records = json.loads((VENDOR / 'catalog.json').read_text(encoding='utf-8'))
        built = None
        if options.get('elf_dir'):
            elf_dir = Path(options['elf_dir']).expanduser().resolve()
            if not elf_dir.is_dir():
                raise ValueError(f'ELF directory does not exist: {elf_dir}')
            built = {p.relative_to(elf_dir).with_suffix('').as_posix() for p in elf_dir.rglob('*.elf') if p.is_file()}
        result = []
        omitted = []
        for row in records:
            rel = row['relative_path']
            if built is not None and PurePosixPath(rel).with_suffix('').as_posix() not in built:
                omitted.append({'id': 'upstream:' + rel, 'reason': 'No ELF matched the explicitly requested built-artifact filter'})
                continue
            header = row['metadata']
            reqs = tuple(x if isinstance(x, str) else '(' + '|'.join(x) + ')' for x in header['REQUIRED_EXTENSIONS'])
            metadata = {'relative_path': rel, 'header': header, 'member_sha256': row['sha256'],
                        'member': 'tests/' + rel, 'availability': 'provided', 'norun': 'NORUN' in reqs,
                        'eligibility': 'UPSTREAM_EXCLUDED' if 'NORUN' in reqs else 'REQUIRES_UDB_SELECTION',
                        'excluded_reason': 'UPSTREAM_NORUN' if 'NORUN' in reqs else None,
                        'eligibility_reason': 'NORUN requirement' if 'NORUN' in reqs else 'Target eligibility is evaluated by the upstream UDB pipeline'}
            result.append(TestItem(id='upstream:' + rel, provider='upstream', name=PurePosixPath(rel).stem,
                                   source=str(VENDOR / 'source.zip') if archive_hash else row['source'],
                                   source_sha256=archive_hash or row['sha256'], requirements=reqs, metadata=metadata))
        self.last_discovery = {'unit': 'program', 'discovered': len(records), 'returned': len(result),
                               'filter': 'built-artifacts' if built is not None else 'none',
                               'omitted': omitted, 'target_eligibility': 'Not inferred by the catalog'}
        return result


def verify_materialized(root: Path) -> dict[str, Any]:
    """Verify every materialized source against the preserved snapshot, including links.

    Unexpected files are rejected. Run/build products belong in an external
    work directory when this immutable snapshot is reused for provisioning.
    """
    root = Path(root).resolve()
    manifest = snapshot_manifest()
    path = VENDOR / 'members.json'
    if sha256(path) != manifest['members_sha256']:
        raise ValueError('Upstream member manifest digest mismatch')
    members = json.loads(path.read_text(encoding='utf-8'))
    expected = {x['path'] for x in members}
    actual = {x.relative_to(root).as_posix() for x in root.rglob('*') if x.is_file() or x.is_symlink()}
    if actual != expected:
        raise ValueError(f'Materialized source member mismatch: missing={len(expected-actual)}, unexpected={len(actual-expected)}')
    for row in members:
        source = root / row['path']
        if not source.resolve().is_relative_to(root) or sha256(source) != row['materialized_sha256']:
            raise ValueError(f'Materialized upstream source digest mismatch: {row["path"]}')
    return {'status': 'VERIFIED', 'files': len(members), 'archive_sha256': manifest['archive_sha256'],
            'link_policy': 'equivalent-file-copies'}
