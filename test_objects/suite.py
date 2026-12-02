"""Readable domain object for reusable scenarios."""
from dataclasses import dataclass, field

@dataclass(frozen=True)
class TestSuite:
    provider: str
    provider_options: dict = field(default_factory=dict)
    selection: tuple = ("*",)

    def plan(self, auto, **options):
        return auto.plan(self.provider, provider_options=self.provider_options,
                         select=list(self.selection), options=options)
