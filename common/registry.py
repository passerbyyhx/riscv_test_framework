"""Lazy plugin registration with an explicit compatibility boundary."""
from importlib import import_module
from importlib.metadata import entry_points
from common.version import PLUGIN_API_VERSION

_BUILTINS = {
    "provider": {"native": "providers.native:NativeProvider", "upstream": "providers.upstream:Provider", "custom": "providers.custom:CustomProvider"},
    "backend": {"native": "backends.native:NativeBackend", "upstream": "backends.upstream:Backend", "simulator": "backends.simulator:Backend"},
}
_REGISTERED = {}

def register(kind, name, implementation):
    """Register an explicit application-local plugin, usually in a scenario fixture."""
    if not name or kind not in {"provider", "backend", "reporter", "oracle", "build"}:
        raise ValueError("Invalid plugin kind or name")
    _REGISTERED[kind, name] = implementation

def resolve(kind, name):
    factory = _REGISTERED.get((kind, name))
    if factory is None:
        spec = _BUILTINS.get(kind, {}).get(name)
        if spec:
            module, symbol = spec.split(":")
            factory = getattr(import_module(module), symbol)
        else:
            matches = list(entry_points(group=f"riscv_test_framework.{kind}s", name=name))
            if len(matches) != 1:
                raise ValueError(f"Expected one {kind} plugin named {name!r}; found {len(matches)}")
            factory = matches[0].load()
    api = getattr(factory, "api_version", PLUGIN_API_VERSION)
    if api.split(".")[0] != PLUGIN_API_VERSION.split(".")[0]:
        raise ValueError(f"Unsupported plugin API version: {api}")
    return factory()

def available(kind):
    return sorted(set(_BUILTINS.get(kind, {})) | {name for k, name in _REGISTERED if k == kind} | {ep.name for ep in entry_points(group=f"riscv_test_framework.{kind}s")})
