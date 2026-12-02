"""Profile discovery without acquiring hardware in constructors."""
from pathlib import Path
from common.configuration import load_target
from common.registry import resolve

class TargetManager:
    def __init__(self, directory):
        self.directory = Path(directory)

    def profiles(self):
        return [load_target(path) for path in sorted(self.directory.glob("*.yaml")) if not path.name.endswith(".local.yaml")]

    def backend(self, profile):
        return resolve("backend", profile.backend)
