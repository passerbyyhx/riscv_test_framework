"""Provisioning tests do not download compilers or run hardware."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from toolchains import manager
from toolchains.downloads import acquire, extract_archive


class BootstrapTests(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "POSIX virtual environments use interpreter symlinks")
    def test_native_environment_preserves_explicit_virtualenv_symlink(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sdk = root / "sdk"
            (sdk / "tools").mkdir(parents=True)
            (sdk / "tools/idf_tools.py").write_text("")
            (sdk / "tools/tools.json").write_text(json.dumps({"tools": [{"name": "fixture", "install": "always", "versions": [{"name": "one", "status": "recommended"}]}]}))
            tools = root / "sdk-tools"
            (tools / "tools/fixture/one").mkdir(parents=True)
            venv = root / "sdk venv"
            (venv / "bin").mkdir(parents=True)
            python = venv / "bin/python"
            python.symlink_to(sys.executable)
            (venv / "pyvenv.cfg").write_text("home = /fixture\n")
            def result(argv, **kwargs):
                output = json.dumps({"executable": str(python), "prefix": str(venv)}) if "-c" in argv else ("ESP-IDF v6.1" if "--version" in argv else "")
                return subprocess.CompletedProcess(argv, 0, output, "")
            with patch.dict(os.environ, {}, clear=True), patch.object(manager.subprocess, "run", side_effect=result) as export:
                environment = manager.native_environment({"idf_path": str(sdk), "idf_python": str(python), "idf_tools_path": str(tools)}, root=root)
            self.assertEqual(export.call_args_list[0].kwargs["env"]["IDF_PYTHON_ENV_PATH"], str(venv))
            self.assertEqual(environment["IDF_PYTHON_ENV_PATH"], str(venv))

    @unittest.skipIf(os.name == "nt", "POSIX virtual environments use interpreter symlinks")
    def test_native_discovery_keeps_distinct_virtualenvs_with_same_base_python(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sdk = root / "sdk"
            (sdk / "tools").mkdir(parents=True)
            (sdk / "tools/idf_tools.py").write_text("")
            (sdk / "tools/tools.json").write_text(json.dumps({"tools": [{"name": "fixture", "install": "always", "versions": [{"name": "one", "status": "recommended"}]}]}))
            tools = root / "tools"
            (tools / "tools/fixture/one").mkdir(parents=True)
            for name in ("v6.1-first", "v6.1-second"):
                venv = tools / "python_env" / name
                (venv / "bin").mkdir(parents=True)
                (venv / "pyvenv.cfg").write_text("home = /fixture\n")
                (venv / "bin/python").symlink_to(sys.executable)
            with patch.dict(os.environ, {}, clear=True), self.assertRaisesRegex(ValueError, "Multiple SDK Python"):
                manager.native_environment({"idf_path": str(sdk), "idf_tools_path": str(tools)}, root=root)

    def test_download_cache_repairs_bad_bytes_and_reuses_verified_file(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            source = root / "source.bin"
            source.write_bytes(b"known release")
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            spec = {"url": source.as_uri(), "sha256": digest, "filename": "tool.bin"}
            cached = acquire(spec, root / "cache")
            cached.write_bytes(b"damaged")
            self.assertEqual(acquire(spec, root / "cache").read_bytes(), b"known release")
            source.unlink()
            self.assertEqual(acquire(spec, root / "cache", offline=True).read_bytes(), b"known release")

    def test_wrong_hash_is_never_published(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            source = root / "source.bin"
            source.write_bytes(b"wrong bytes")
            with self.assertRaises(ValueError):
                acquire({"url": source.as_uri(), "sha256": "0" * 64, "filename": "tool"}, root / "cache")
            self.assertFalse((root / "cache" / ("0" * 64) / "tool").exists())

    def test_archive_traversal_and_links_rejected(self):
        import zipfile
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            with zipfile.ZipFile(root / "bad.zip", "w") as z:
                z.writestr("../escape", "bad")
            with self.assertRaises(ValueError):
                extract_archive(root / "bad.zip", root / "out")
            self.assertFalse((root / "escape").exists())

    def test_plan_does_not_create_directories(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "uncreated"
            value = manager.plan("core", root=root)
            self.assertEqual(value["status"], "PLANNED")
            self.assertFalse(root.exists())

    def test_no_venv_planning_launcher_branch_precedes_all_bootstrap_calls(self):
        # Static wrapper regression: execution is intentionally forbidden in
        # these offline tests, since normal launcher paths can bootstrap.
        powershell = (manager.ROOT / "run.ps1").read_text()
        shell = (manager.ROOT / "run.sh").read_text()
        self.assertLess(powershell.index("$args -contains 'setup-plan'"), powershell.index("'setup.ps1'"))
        self.assertLess(powershell.index("exit $LASTEXITCODE"), powershell.index("'setup.ps1'"))
        self.assertIn(".web-venv/Scripts/python.exe", powershell)
        self.assertIn("-B -S -c", powershell)
        self.assertLess(shell.index('if [ "$planning" = true ]'), shell.index('sh "$project_root/setup.sh"'))
        self.assertLess(shell.index('exec "$python" -B'), shell.index('sh "$project_root/setup.sh"'))
        self.assertIn(".web-venv/bin/python", shell)
        self.assertIn("-B -S -c", shell)

    def test_unknown_configuration_is_rejected(self):
        with self.assertRaises(ValueError):
            manager.plan("native", config={"idf_versoin": "6.1"})

    def test_image_digest_required(self):
        with self.assertRaises(ValueError):
            manager.plan("upstream", config={"image": "example/latest"})
        value = manager.plan("upstream", config={"image": "example@sha256:" + "f" * 64})
        self.assertIn("--platform", value["actions"][0]["argv"])

    def test_bootstrap_pins_match_launchers(self):
        manifest = json.loads(manager.MANIFEST.read_text())
        root = manager.ROOT
        for name in ("setup.sh", "setup.ps1"):
            contents = (root / name).read_text()
            self.assertIn(manifest["uv_version"], contents)
            self.assertIn(manifest["python_version"], contents)
        rows = (root / "toolchains/bootstrap-lock.tsv").read_text().splitlines()[1:]
        for row in rows:
            platform, filename, digest = row.split("\t")
            self.assertEqual(manifest["uv"][platform]["filename"], filename)
            self.assertEqual(manifest["uv"][platform]["sha256"], digest)

    def test_upstream_without_an_install_strategy_rejected(self):
        with self.assertRaises(ValueError):
            manager.plan("upstream", config={"build_source": False})

    def test_environment_export_expands_path_without_evaluation(self):
        env = manager.parse_idf_exports('PATH=/tools with spaces/bin:$PATH\nIDF_VERSION=6.1\n', {"PATH": "/bin"})
        self.assertEqual(env["PATH"], "/tools with spaces/bin:/bin")
        self.assertEqual(env["IDF_VERSION"], "6.1")
        with self.assertRaises(ValueError):
            manager.parse_idf_exports('not an assignment', {})

    def test_idf_version_mismatch_does_not_report_ready(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "tools").mkdir()
            (root / "tools/idf.py").write_text('')
            fake = {"IDF_PATH": str(root), "IDF_PYTHON_ENV_PATH": str(root / "venv"), "PATH": "/bin"}
            with patch.object(manager, "native_environment", return_value=fake), patch.object(manager, "probe", return_value={"ok": True, "output": "ESP-IDF v5.4", "argv": [], "returncode": 0}):
                value = manager.doctor("native", root=root, config={"idf_path": str(root), "idf_python": "/fake python", "idf_version": "v6.1"})
            self.assertEqual(value["status"], "NOT_READY")
            self.assertFalse(value["checks"][0]["ok"])


if __name__ == "__main__":
    unittest.main()
