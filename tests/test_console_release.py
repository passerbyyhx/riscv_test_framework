import unittest
from pathlib import Path
from scripts.release import allowed_release_member


class ReleasePrivacyTests(unittest.TestCase):
    def test_public_catalog_and_examples_are_publishable(self):
        self.assertTrue(allowed_release_member(Path('web_console/catalog/builtin.json')))
        self.assertTrue(allowed_release_member(Path('examples/web_assets/python/manifest.json')))
    def test_private_runtime_and_self_manifest_are_excluded(self):
        for path in ['.web-venv/bin/python', '.dev-venv/Scripts/python.exe', 'private/connections.json', '.local-state/jobs/a/state.json',
                     '.env', 'configs/environment.local.json', 'reports/history.sqlite', 'credentials.json',
                     'RELEASE_MANIFEST.json', '.validation-deps/pytest/__init__.py']:
            with self.subTest(path=path):
                self.assertFalse(allowed_release_member(Path(path)))


if __name__ == '__main__': unittest.main()
