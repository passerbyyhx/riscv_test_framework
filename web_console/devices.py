"""Passive device discovery and separate public/private recognition records.

A matched model rule is evidence for a candidate, never proof of a commercial
board model. A user-confirmed physical registration does not promote that rule's
validation state. This module performs no flash, reset, serial-open or import of
catalog-supplied executable content.
"""
from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import threading
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener
import uuid

_MAX_BYTES = 2 * 1024 * 1024
_MAX_PROFILES = 10000
_MAX_DISCOVERY_DIAGNOSTICS = 20
_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{0,79}$")
_VERSION = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
_TRUSTED_UPDATE_HOSTS = frozenset({'raw.githubusercontent.com', 'github.com'})
_PROFILE_FIELDS = {
    'id', 'name', 'manufacturer', 'model', 'chip', 'architecture',
    'hardware_revision', 'parameters', 'parameter_sources', 'match',
    'identity_scope', 'runtime_adapter', 'validation', 'sources', 'notes',
    'profile_version', 'source', 'catalog_version', 'catalog_id',
}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(',', ':'), allow_nan=False).encode('utf-8')


def _digest(value):
    return hashlib.sha256(_encoded(value)).hexdigest()


def _read_json(path, default=None):
    path = Path(path)
    if not path.exists():
        return deepcopy(default)
    if path.stat().st_size > _MAX_BYTES:
        raise ValueError(f'{path.name} exceeds the catalog size limit')
    try:
        value = json.loads(path.read_text(encoding='utf-8'))
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ValueError(f'{path.name} is not valid UTF-8 JSON') from error
    return value


def _write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    content = _encoded(value) + b'\n'
    if len(content) > _MAX_BYTES:
        raise ValueError('Saved recognition data exceeds the size limit')
    temporary = path.with_name(path.name + '.pending-' + uuid.uuid4().hex)
    try:
        with os.fdopen(os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'wb') as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(path)
    finally:
        if temporary.exists():
            temporary.unlink()


def _string(value, name, *, limit=256, empty=True):
    if not isinstance(value, str) or len(value) > limit or (not empty and not value.strip()):
        raise ValueError(f'{name} must be a string of at most {limit} characters')
    return value.strip()


def _json_value(value, depth=0):
    if depth > 8:
        raise ValueError('Profile data is nested too deeply')
    if value is None or isinstance(value, (str, bool, int)):
        if isinstance(value, str) and len(value) > 4096:
            raise ValueError('Profile string is too long')
        return
    if isinstance(value, float) and math.isfinite(value):
        return
    if isinstance(value, list) and len(value) <= 1000:
        for entry in value:
            _json_value(entry, depth + 1)
        return
    if isinstance(value, dict) and len(value) <= 1000:
        for key, entry in value.items():
            _string(key, 'Profile key', limit=128)
            _json_value(entry, depth + 1)
        return
    raise ValueError('Profile data must contain bounded finite JSON values')


def _validate_profile(data, *, private=False):
    if not isinstance(data, dict):
        raise ValueError('A model profile must be an object')
    unknown = set(data) - _PROFILE_FIELDS
    if unknown:
        raise ValueError('Unsupported profile fields: ' + ', '.join(sorted(unknown)))
    identity = data.get('id')
    if not isinstance(identity, str) or not _ID.fullmatch(identity):
        raise ValueError('Profile id must use lowercase letters, numbers, dot, underscore or hyphen')
    profile = {'id': identity, 'name': _string(data.get('name'), 'Profile name', empty=False)}
    for key in ('manufacturer', 'model', 'chip', 'architecture', 'notes'):
        profile[key] = _string(data.get(key, ''), key, limit=4096 if key == 'notes' else 256)
    revision = data.get('hardware_revision')
    profile['hardware_revision'] = None if revision is None else _string(revision, 'hardware_revision')
    for key in ('parameters', 'parameter_sources'):
        value = data.get(key, {})
        if not isinstance(value, dict):
            raise ValueError(f'{key} must be an object')
        _json_value(value)
        if len(_encoded(value)) > 65536:
            raise ValueError(f'{key} exceeds its size limit')
        profile[key] = deepcopy(value)
    match = data.get('match', {})
    if not isinstance(match, dict) or set(match) - {'vid', 'pid', 'manufacturer', 'product'}:
        raise ValueError('match supports only vid, pid, manufacturer and product literals')
    profile['match'] = {}
    for key, value in match.items():
        if key in {'vid', 'pid'}:
            if isinstance(value, str):
                try:
                    value = int(value, 0)
                except ValueError as error:
                    raise ValueError(f'{key} must be an integer USB identifier') from error
            if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value <= 65535:
                raise ValueError(f'{key} is outside the USB identifier range')
        else:
            value = _string(value, key, empty=False)
        profile['match'][key] = value
    scope = data.get('identity_scope', 'usb_interface')
    if scope not in {'chip', 'board', 'usb_interface'}:
        raise ValueError('identity_scope must be chip, board or usb_interface')
    profile['identity_scope'] = scope
    adapter = data.get('runtime_adapter', {})
    if not isinstance(adapter, dict) or set(adapter) - {'backend', 'board_type', 'lcd'}:
        raise ValueError('runtime_adapter contains unsupported fields')
    if adapter:
        backend = adapter.get('backend')
        if backend not in {'native', 'host', 'simulator', 'upstream'}:
            raise ValueError('runtime_adapter backend is unsupported')
        if backend == 'native' and adapter.get('board_type') not in {'xiao', 'waveshare'}:
            raise ValueError('Native runtime adapters require an explicitly supported board_type')
        if 'lcd' in adapter and not isinstance(adapter['lcd'], bool):
            raise ValueError('runtime_adapter.lcd must be boolean')
    profile['runtime_adapter'] = deepcopy(adapter)
    validation = data.get('validation', {'status': 'UNVERIFIED', 'scope': []})
    if not isinstance(validation, dict) or set(validation) - {'status', 'scope', 'evidence'}:
        raise ValueError('validation contains unsupported fields')
    status = validation.get('status', 'UNVERIFIED')
    if status not in {'UNVERIFIED', 'SOFTWARE_TESTED', 'HARDWARE_TESTED'}:
        raise ValueError('Unsupported model validation status')
    _json_value(validation)
    if not isinstance(validation.get('scope', []), list):
        raise ValueError('Validation scope must be a list')
    if status != 'UNVERIFIED' and (not validation.get('evidence') or not validation.get('scope')):
        raise ValueError('A tested model statement requires evidence and an explicit scope')
    profile['validation'] = ({'status': 'UNVERIFIED', 'scope': []} if private else deepcopy(validation))
    profile['validation'].setdefault('scope', [])
    sources = data.get('sources', [])
    if not isinstance(sources, list) or len(sources) > 30:
        raise ValueError('sources must be a bounded list')
    for url in sources:
        _string(url, 'source URL', limit=2048, empty=False)
        if urlparse(url).scheme != 'https':
            raise ValueError('Source references must be HTTPS URLs')
    profile['sources'] = list(sources)
    version = data.get('profile_version', 1)
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        raise ValueError('profile_version must be a positive integer')
    profile['profile_version'] = version
    return profile


def _version(value):
    if not isinstance(value, str) or not _VERSION.fullmatch(value):
        raise ValueError('Catalog version must use numeric major.minor.patch format')
    return tuple(int(part) for part in value.split('.'))


def _validate_catalog(data):
    if not isinstance(data, dict) or set(data) - {'schema_version', 'version', 'profiles'}:
        raise ValueError('A catalog must contain only schema_version, version and profiles')
    if type(data.get('schema_version')) is not int or data.get('schema_version') != 1:
        raise ValueError('Unsupported board catalog schema_version')
    _version(data.get('version'))
    rows = data.get('profiles')
    if not isinstance(rows, list) or not 0 < len(rows) <= _MAX_PROFILES:
        raise ValueError('A catalog requires a bounded, nonempty profiles list')
    profiles = [_validate_profile(row) for row in rows]
    if len({row['id'] for row in profiles}) != len(profiles):
        raise ValueError('Catalog contains duplicate profile IDs')
    result = {'schema_version': 1, 'version': data['version'], 'profiles': profiles}
    if len(_encoded(result)) > _MAX_BYTES:
        raise ValueError('Catalog exceeds the size limit')
    return result


def _read_ports():
    from serial.tools import list_ports
    return list(list_ports.comports())


class _MissingPortError(ValueError):
    """An enumerated interface has no port and cannot identify a connection."""


def _port_metadata(port):
    """Read bounded interface metadata without assuming it is a serial port."""
    get = port.get if isinstance(port, dict) else lambda key, default=None: getattr(port, key, default)
    result = {}
    for key in ('device', 'description', 'vid', 'pid', 'serial_number', 'location',
                'manufacturer', 'product', 'interface'):
        value = get(key)
        if key in {'vid', 'pid'}:
            result[key] = value if isinstance(value, int) and not isinstance(value, bool) else None
        else:
            result[key] = str(value)[:4096] if value is not None else None
    return result


def _port_data(port):
    result = _port_metadata(port)
    if not result['device']:
        raise _MissingPortError('Serial enumeration returned an interface without a port')
    return result


def _physical_identity(observed):
    # ESP native USB Serial/JTAG exposes the chip's MAC, unlike a removable bridge.
    serial = observed.get('serial_number') or ''
    compact = re.sub('[:-]', '', serial).lower()
    if observed.get('vid') == 0x303A and observed.get('pid') == 0x1001 and re.fullmatch('[0-9a-f]{12}', compact):
        if compact not in {'000000000000', 'ffffffffffff'} and not (int(compact[:2], 16) & 1):
            return 'esp-native-mac:' + compact
    return None


def _location_base(location):
    return location.split(':', 1)[0] if location else None


def _matches(profile, observed):
    rule = profile['match']
    if not rule:
        return False
    for key, value in rule.items():
        actual = observed.get(key)
        if isinstance(value, str):
            if not isinstance(actual, str) or actual.casefold() != value.casefold():
                return False
        elif actual != value:
            return False
    return True


def _approved_url(url):
    if not isinstance(url, str) or len(url) > 2048:
        raise ValueError('Catalog update URL must be a bounded HTTPS URL')
    parsed = urlparse(url)
    if parsed.scheme != 'https' or parsed.hostname not in _TRUSTED_UPDATE_HOSTS or parsed.username or parsed.password:
        raise ValueError('Catalog update URL must be an approved public HTTPS GitHub URL')
    if parsed.port not in {None, 443}:
        raise ValueError('Catalog update URL must use the default HTTPS port')
    return url


class _CatalogRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _approved_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _fetch_json(url):
    request = Request(_approved_url(url), headers={'Accept': 'application/json', 'User-Agent': 'RiscvTestFramework-Catalog/1'})
    with build_opener(_CatalogRedirects()).open(request, timeout=5) as response:
        body = response.read(_MAX_BYTES + 1)
    if len(body) > _MAX_BYTES:
        raise ValueError('Downloaded catalog exceeds the size limit')
    try:
        return body, json.loads(body.decode('utf-8'))
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ValueError('Downloaded catalog is not UTF-8 JSON') from error


class DeviceRegistry:
    def __init__(self, state_dir, project_dir, *, port_provider=None, update_source=None):
        self.project_dir = Path(project_dir).resolve()
        self.root = Path(state_dir).resolve() / 'devices'
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        self._port_provider = port_provider
        self._update_source = update_source
        self._lock = threading.RLock()
        self._session_assignments = {}
        builtin = self.project_dir / 'web_console' / 'catalog' / 'builtin.json'
        self._builtin = _validate_catalog(_read_json(builtin))
        self._catalog()

    def _catalog(self):
        value = _read_json(self.root / 'catalog-active.json')
        return _validate_catalog(value) if value is not None else deepcopy(self._builtin)

    def _private_profiles(self):
        raw = _read_json(self.root / 'private-models.json', {})
        if not isinstance(raw, dict):
            raise ValueError('Private model storage must be an object')
        result = {key: _validate_profile(value, private=True) for key, value in raw.items()}
        if any(key != profile['id'] for key, profile in result.items()):
            raise ValueError('Private model storage keys must match profile IDs')
        return result

    def catalog_snapshot(self):
        with self._lock:
            catalog = self._catalog()
            return {**catalog, 'catalog_id': _digest(catalog)}

    def list_profiles(self):
        with self._lock:
            catalog = self._catalog()
            identity = _digest(catalog)
            profiles = [{**profile, 'source': 'public', 'catalog_version': catalog['version'], 'catalog_id': identity}
                        for profile in catalog['profiles']]
            local = self._private_profiles()
            public_ids = {profile['id'] for profile in profiles}
            if public_ids.intersection(local):
                raise ValueError('Public and private model IDs conflict; resolve the catalog before use')
            profiles.extend({**profile, 'source': 'local', 'catalog_version': None,
                             'catalog_id': 'local:' + _digest(profile)} for profile in local.values())
            return sorted(profiles, key=lambda profile: profile['name'].casefold())

    def save_profile(self, data):
        with self._lock:
            profile = _validate_profile(data, private=True)
            if profile['id'] in {row['id'] for row in self._catalog()['profiles']}:
                raise ValueError('A private model cannot silently override a public profile ID')
            local = self._private_profiles()
            previous = local.get(profile['id'])
            profile['profile_version'] = previous['profile_version'] + 1 if previous else 1
            local[profile['id']] = profile
            _write_json(self.root / 'private-models.json', local)
            return next(row for row in self.list_profiles() if row['id'] == profile['id'])

    def discover(self):
        with self._lock:
            profiles = self.list_profiles()
            catalog = self._catalog()
            try:
                # Finish enumeration before accepting any records. An iterator
                # failure leaves no trustworthy snapshot, even after valid rows.
                raw_ports = list(self._port_provider() if self._port_provider else _read_ports())
            except ImportError:
                return {'devices': [], 'status': 'DRIVER_UNAVAILABLE', 'catalog_version': catalog['version'],
                        'catalog_id': _digest(catalog), 'limitations': ['pyserial is not installed; passive serial discovery is unavailable.']}
            except (OSError, ValueError) as error:
                return {'devices': [], 'status': 'DISCOVERY_ERROR', 'catalog_version': catalog['version'],
                        'catalog_id': _digest(catalog), 'limitations': [str(error)]}
            ports, diagnostics, skipped_count = [], [], 0
            for index, port in enumerate(raw_ports):
                try:
                    ports.append(_port_data(port))
                except _MissingPortError:
                    skipped_count += 1
                    if len(diagnostics) < _MAX_DISCOVERY_DIAGNOSTICS:
                        diagnostics.append({'index': index, 'reason': 'MISSING_PORT'})
            by_identity = defaultdict(list)
            for observed in ports:
                identity = _physical_identity(observed)
                if identity:
                    by_identity[identity].append(observed)
            registrations = _read_json(self.root / 'registrations.json', {})
            if not isinstance(registrations, dict):
                raise ValueError('Physical registrations must be an object')
            devices, seen = [], set()
            for observed in sorted(ports, key=lambda row: row['device'].casefold()):
                identity = _physical_identity(observed)
                peers = by_identity.get(identity, []) if identity else []
                locations = {_location_base(peer.get('location')) for peer in peers}
                conflict = len(peers) > 1 and (len(locations) != 1 or None in locations)
                stable_id = hashlib.sha256(identity.encode()).hexdigest() if identity and not conflict else None
                if stable_id and stable_id in seen:
                    continue
                if stable_id:
                    seen.add(stable_id)
                interfaces = peers if stable_id else [observed]
                device_id = stable_id or 'interface-' + _digest({'port': observed['device'], 'location': observed['location']})[:24]
                candidates = []
                for profile in profiles:
                    if any(_matches(profile, interface) for interface in interfaces):
                        candidates.append({'profile_id': profile['id'], 'name': profile['name'], 'source': profile['source'],
                                           'chip': profile['chip'], 'validation': deepcopy(profile['validation']),
                                           'matched_fields': sorted(profile['match']), 'requires_confirmation': True})
                registration = registrations.get(stable_id) if stable_id else self._session_assignments.get(device_id)
                assigned = registration.get('profile_snapshot') if registration else None
                current_profile = next((profile for profile in profiles if registration and profile['id'] == registration['profile_id']), None)
                recognition = ('user_registered' if stable_id else 'session_assigned') if assigned else ('candidate' if candidates else 'unknown')
                device = {
                    'id': device_id, 'port': observed['device'], 'ports': sorted({entry['device'] for entry in interfaces}),
                    'description': observed['description'], 'vid': observed['vid'], 'pid': observed['pid'],
                    'serial_number': observed['serial_number'], 'location': observed['location'],
                    'manufacturer': observed['manufacturer'], 'product': observed['product'],
                    'interfaces': deepcopy(interfaces), 'identity_id': stable_id,
                    'identity_scope': 'chip' if stable_id else 'usb_interface', 'identity_conflict': conflict,
                    'identity_evidence': 'native USB MAC reported by device' if stable_id else 'interface only; physical board identity unconfirmed',
                    'recognition': recognition, 'profile_id': registration['profile_id'] if assigned else None,
                    'name': assigned['name'] if assigned else observed['description'] or observed['device'],
                    'model': assigned.get('model', '') if assigned else None,
                    'chip': assigned.get('chip', '') if assigned else None,
                    'alias': registration.get('alias', '') if registration else '',
                    'candidates': candidates, 'rule_conflict': len(candidates) > 1,
                    'parameters': deepcopy(assigned.get('parameters', {})) if assigned else {},
                    'parameter_sources': deepcopy(assigned.get('parameter_sources', {})) if assigned else {},
                    'model_validation': assigned['validation']['status'] if assigned else 'UNVERIFIED',
                    'recognition_source': 'user confirmation' if assigned else 'unconfirmed model rules',
                    'catalog_version': catalog['version'], 'catalog_id': _digest(catalog),
                    'registration': deepcopy(registration),
                    'profile_update_available': bool(assigned and current_profile and _digest(_validate_profile(current_profile)) != _digest(_validate_profile(assigned))),
                    'runtime_adapter': deepcopy(assigned.get('runtime_adapter', {})) if assigned else {},
                    'status': 'connected',
                }
                devices.append(device)
            result = {'devices': devices, 'status': 'OK', 'catalog_version': catalog['version'],
                      'catalog_id': _digest(catalog), 'limitations': [
                          'Passive USB metadata does not prove a commercial board model.',
                          'USB bridge identity and transient port/location are not physical board identities.',
                          'Hardware verification has not been performed by this console.']}
            if skipped_count:
                result.update(status='PARTIAL' if ports else 'DISCOVERY_ERROR',
                              skipped_count=skipped_count, diagnostics=diagnostics)
                result['limitations'].append(f'{skipped_count} serial interface(s) without a port were omitted from this snapshot.')
            return result

    def confirm(self, device_id, profile_id, alias=''):
        with self._lock:
            alias = _string(alias, 'alias')
            current = {row['id']: row for row in self.discover()['devices']}
            if device_id not in current:
                raise ValueError('Device is no longer connected; rediscover before confirming')
            device = current[device_id]
            profile = next((row for row in self.list_profiles() if row['id'] == profile_id), None)
            if profile is None:
                raise ValueError('Unknown model profile')
            registration = {'device_id': device_id, 'identity_id': device['identity_id'],
                            'identity_scope': device['identity_scope'], 'profile_id': profile_id,
                            'alias': alias, 'confirmed_at': _now(), 'source': 'user confirmation',
                            'profile_snapshot': deepcopy(profile), 'model_validation': profile['validation']['status'],
                            'persisted': bool(device['identity_id'])}
            if registration['persisted']:
                registrations = _read_json(self.root / 'registrations.json', {})
                registrations[device['identity_id']] = registration
                _write_json(self.root / 'registrations.json', registrations)
            else:
                self._session_assignments[device_id] = registration
            return deepcopy(registration)

    def check_updates(self):
        with self._lock:
            catalog = self._catalog()
            source = self._update_source or _read_json(self.root / 'update-source.json')
            if not source:
                return {'status': 'UNCONFIGURED', 'current_version': catalog['version'], 'update_available': False,
                        'message': 'No public catalog repository has been configured. Manual catalog import is available.'}
            if not isinstance(source, dict) or set(source) - {'manifest_url'}:
                raise ValueError('Update source configuration supports only manifest_url')
            try:
                body, downloaded = _fetch_json(source.get('manifest_url'))
                if isinstance(downloaded, dict) and 'catalog_url' in downloaded:
                    if set(downloaded) - {'version', 'catalog_url', 'sha256'}:
                        raise ValueError('Unsupported catalog update manifest fields')
                    _version(downloaded.get('version'))
                    expected = downloaded.get('sha256')
                    if not isinstance(expected, str) or not re.fullmatch('[0-9a-f]{64}', expected):
                        raise ValueError('A catalog download manifest requires a SHA-256 digest')
                    body, value = _fetch_json(downloaded['catalog_url'])
                    if hashlib.sha256(body).hexdigest() != expected:
                        raise ValueError('Catalog download digest does not match its manifest')
                    candidate = _validate_catalog(value)
                    if candidate['version'] != downloaded['version']:
                        raise ValueError('Catalog download version does not match its manifest')
                else:
                    candidate = _validate_catalog(downloaded)
                available = _version(candidate['version']) > _version(catalog['version'])
                if candidate['version'] == catalog['version'] and _digest(candidate) != _digest(catalog):
                    raise ValueError('Same catalog version has conflicting content')
                if available:
                    _write_json(self.root / 'catalog-downloaded.json', candidate)
                return {'status': 'UPDATE_AVAILABLE' if available else 'UP_TO_DATE',
                        'current_version': catalog['version'], 'available_version': candidate['version'],
                        'update_available': available, 'catalog_id': _digest(candidate),
                        'checked_at': _now(), 'manual_apply_required': True}
            except (OSError, ValueError) as error:
                return {'status': 'CHECK_FAILED', 'current_version': catalog['version'],
                        'update_available': False, 'message': str(error), 'offline_catalog_available': True}

    def apply_update(self, data):
        with self._lock:
            if not isinstance(data, dict):
                raise ValueError('Catalog update must be an object')
            current = self._catalog()
            expected = data.get('expected_version') if 'catalog' in data or 'use_downloaded' in data or 'rollback' in data else None
            if expected is not None and expected != current['version']:
                raise ValueError('Catalog changed; review its current version before applying the update')
            for flag in ('rollback', 'use_downloaded'):
                if flag in data and not isinstance(data[flag], bool):
                    raise ValueError(f'{flag} must be boolean')
            rollback = data.get('rollback', False)
            if rollback:
                if set(data) - {'rollback', 'expected_version', 'version'}:
                    raise ValueError('Unsupported rollback fields')
                snapshots = self.root / 'catalog-snapshots'
                candidates = []
                for path in snapshots.glob('*.json') if snapshots.exists() else []:
                    value = _validate_catalog(_read_json(path))
                    if data.get('version') is None or data['version'] == value['version']:
                        candidates.append((path.stat().st_mtime_ns, value))
                if not candidates:
                    raise ValueError('No matching previous catalog snapshot is available')
                candidate = max(candidates, key=lambda item: item[0])[1]
            elif data.get('use_downloaded'):
                if set(data) - {'use_downloaded', 'expected_version'}:
                    raise ValueError('Unsupported downloaded-update fields')
                candidate = _validate_catalog(_read_json(self.root / 'catalog-downloaded.json'))
            elif 'catalog' in data:
                if set(data) - {'catalog', 'expected_version'}:
                    raise ValueError('Unsupported catalog update fields')
                candidate = _validate_catalog(data['catalog'])
            else:
                candidate = _validate_catalog(data)
            private_ids = set(self._private_profiles())
            if private_ids.intersection(profile['id'] for profile in candidate['profiles']):
                raise ValueError('Incoming catalog conflicts with private model IDs; private profiles were preserved')
            if _digest(candidate) == _digest(current):
                return {'status': 'UNCHANGED', 'version': current['version'], 'catalog_id': _digest(current),
                        'rollback_available': (self.root / 'catalog-snapshots').exists()}
            if not rollback and _version(candidate['version']) <= _version(current['version']):
                raise ValueError('Updates require a newer version; use an explicit rollback to select an older snapshot')
            snapshot = self.root / 'catalog-snapshots' / (current['version'] + '-' + _digest(current)[:16] + '.json')
            if not snapshot.exists():
                _write_json(snapshot, current)
            _write_json(self.root / 'catalog-active.json', candidate)
            return {'status': 'APPLIED', 'version': candidate['version'], 'previous_version': current['version'],
                    'catalog_id': _digest(candidate), 'rollback_available': True,
                    'message': 'Public catalog updated; private models and unit registrations were preserved.'}
