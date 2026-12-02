"""Validated YAML profiles with explicit replacement and provenance rules."""
from pathlib import Path
import copy
import os
import yaml
from common.models import TargetProfile
from common.version import CONFIG_SCHEMA_VERSION

def read_mapping(path):
    path = Path(path).resolve()
    with path.open(encoding="utf-8") as stream:
        value = yaml.safe_load(stream)
    if not isinstance(value, dict):
        raise ValueError(f"Expected a mapping in {path}")
    return value

def load_target(path):
    path = Path(path).resolve()
    data = read_mapping(path)
    allowed = {"schema_version", "id", "backend", "config", "capabilities"}
    unknown = set(data) - allowed
    if unknown:
        raise ValueError(f"Unknown target fields: {sorted(unknown)}")
    if data.get("schema_version") != CONFIG_SCHEMA_VERSION:
        raise ValueError("Target schema_version must be 1.0")
    for key in ("id", "backend"):
        if not isinstance(data.get(key), str) or not data[key]:
            raise ValueError(f"Target {key} must be a nonempty string")
    for key in ("config", "capabilities"):
        if not isinstance(data.get(key, {}), dict):
            raise ValueError(f"Target {key} must be a mapping")
    # Resolve only path-bearing fields. Commands and environment values are data.
    config = copy.deepcopy(data.get("config", {}))
    for key in ("root", "cwd", "bundle", "elf_dir"):
        if config.get(key):
            config[key] = str((path.parent / os.path.expanduser(config[key])).resolve())
    return TargetProfile(data["id"], data["backend"], config, data.get("capabilities", {}))

def resolve_layers(*layers):
    """Replace whole field values in increasing precedence; record their origin."""
    resolved, origins = {}, {}
    for origin, mapping in layers:
        for key, value in mapping.items():
            resolved[key] = copy.deepcopy(value)
            origins[key] = origin
    return resolved, origins
