#!/usr/bin/env python3
"""Verify and package a clean, versioned source checkout without publishing it."""
from __future__ import annotations
import argparse
import ast
import hashlib
import json
import fnmatch
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from common.version import __version__


def allowed_release_member(path):
    """Defense in depth: local runtime data stays out even if forcibly tracked."""
    path = Path(path)
    if path.is_absolute() or '..' in path.parts or path.as_posix() == 'RELEASE_MANIFEST.json':
        return False
    private = {'.git', '.venv', '.dev-venv', '.web-venv', '.validation-deps', '.validation-venv',
               '.local-state', '.console-state', '.toolchains', '.cache', 'private',
               'local', 'uploads', 'logs', 'results', 'build', 'dist', '__pycache__'}
    if private.intersection(path.parts):
        return False
    name = path.name.casefold()
    if name == '.env' or (name.startswith('.env.') and name != '.env.example'):
        return False
    return not any(fnmatch.fnmatchcase(name, pattern) for pattern in (
        '*.local.json', '*.local.yaml', '*.sqlite', '*.sqlite3', '*.db', '*.db-*',
        '*.pem', '*.key', 'credentials*.json', 'connections*.json', 'device-registrations*.json'))


def tracked_files():
    output = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT)
    return [Path(name.decode()) for name in output.split(b'\0')
            if name and allowed_release_member(Path(name.decode()))]


def check_upstream_snapshot(vendor=None):
    """Verify every bundled snapshot component against its existing lock."""
    from common.hashing import sha256_file
    vendor = Path(vendor) if vendor is not None else ROOT / 'vendor' / 'upstream'
    manifest = json.loads((vendor / 'snapshot.json').read_text(encoding='utf-8'))
    for name, key in [('source.zip', 'archive_sha256'), ('catalog.json', 'catalog_sha256'),
                      ('members.json', 'members_sha256')]:
        path = vendor / name
        if sha256_file(path) != manifest[key]:
            raise ValueError(f'Upstream snapshot digest mismatch: {name}')
    if (vendor / 'source.zip').stat().st_size != manifest['archive_bytes']:
        raise ValueError('Upstream snapshot archive size mismatch')


def check():
    if f'## {__version__} - ' not in (ROOT / 'CHANGELOG.md').read_text():
        raise ValueError('The changelog does not contain the current version')
    from providers.native import verify_vendor
    verify_vendor()
    check_upstream_snapshot()
    for path in tracked_files():
        if path.suffix == '.py' and 'vendor' not in path.parts:
            ast.parse((ROOT / path).read_text(encoding='utf-8'), filename=str(path))
    print(f'Release checks passed for {__version__}')


def package(output):
    check()
    if subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT).strip():
        raise ValueError('Commit or otherwise resolve working-tree changes before release packaging')
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    manifest = {'schema_version': '1.0', 'framework_version': __version__, 'git_commit': commit, 'files': []}
    prefix = f'riscv_test_framework-{__version__}'
    output.mkdir(parents=True, exist_ok=True)
    path = output / (prefix + '.zip')
    with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for relative in sorted(tracked_files()):
            file = ROOT / relative
            if not file.is_file() or file.is_symlink():
                raise ValueError(f'Release member is not a regular file: {relative}')
            data = file.read_bytes()
            manifest['files'].append({'path':relative.as_posix(),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
            info = zipfile.ZipInfo(prefix + '/' + relative.as_posix())
            info.create_system = 3
            info.external_attr = (file.stat().st_mode & 0xffff) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)
        archive.writestr(prefix + '/RELEASE_MANIFEST.json', json.dumps(manifest, indent=2) + '\n')
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None:
            raise ValueError('ZIP integrity check failed')
        for entry in manifest['files']:
            data = archive.read(prefix + '/' + entry['path'])
            if len(data) != entry['bytes'] or hashlib.sha256(data).hexdigest() != entry['sha256']:
                raise ValueError('Release readback mismatch: ' + entry['path'])
    checksum = hashlib.sha256(path.read_bytes()).hexdigest()
    path.with_suffix('.zip.sha256').write_text(f'{checksum}  {path.name}\n')
    print(path)
    print(checksum)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--output', type=Path, default=ROOT / 'dist')
    args = parser.parse_args()
    try:
        if args.check:
            check()
        else:
            package(args.output.resolve())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'ERROR: {error}\n')


if __name__ == '__main__':
    main()
