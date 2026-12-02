"""Offline SDK selection and complete subprocess evidence regressions."""
import json
import io
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout, redirect_stderr

from toolchains import manager
from toolchains.diagnostics import redact_text


class SdkDiagnosticsTests(unittest.TestCase):
    def log_records(self, path):
        """Reconstruct complete subprocess evidence from bounded JSONL fields."""
        records, by_process = [], {}
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            value = json.loads(line)
            if value["kind"] == "subprocess":
                value.update(stdout="", stderr="", argv=[])
                records.append(value)
                by_process[value["process"]] = value
            else:
                record = by_process[value["process"]]
                field = value["field"]
                if field == "argv":
                    while len(record["argv"]) <= value["index"]:
                        record["argv"].append("")
                    record["argv"][value["index"]] += value["text"]
                else:
                    record[field] = record.get(field, "") + value["text"]
        return records

    def setUp(self):
        # platform.machine on Windows may itself use subprocess on a cache
        # miss; keep that separate from the subprocess fixtures under test.
        platform = patch.object(manager, "platform_key", return_value="windows-x86_64" if os.name == "nt" else "linux-x86_64")
        platform.start()
        self.addCleanup(platform.stop)

    def fixture(self, directory):
        root = Path(directory)
        sdk = root / "sdk"
        (sdk / "tools").mkdir(parents=True)
        (sdk / "tools/idf_tools.py").write_text("")
        (sdk / "tools/idf.py").write_text("")
        (sdk / "tools/tools.json").write_text(json.dumps({"tools": [
            {"name": "riscv32-esp-elf", "install": "always", "supported_targets": ["esp32c6"],
             "versions": [{"name": "esp-fixture", "status": "recommended"}]}
        ]}))
        tools = root / "esp"
        (tools / "tools/riscv32-esp-elf/esp-fixture/bin").mkdir(parents=True)
        python = manager._python(tools / "python_env/idf6.1_py3.12_env")
        python.parent.mkdir(parents=True)
        python.write_text("")
        (python.parent.parent / "pyvenv.cfg").write_text("home = fixture\n")
        cfg = {"idf_path": str(sdk), "idf_tools_path": str(tools), "idf_python": str(python)}
        return root, sdk, tools, python, cfg

    def run_ok(self, argv, **kwargs):
        stdout = "ESP-IDF v6.1\n" if "--version" in argv else ""
        if "-c" in argv:
            stdout = json.dumps({"executable": argv[0], "prefix": str(Path(argv[0]).parent.parent)})
        return subprocess.CompletedProcess(argv, 0, stdout, "")

    def test_missing_sdk_and_tools_are_distinct(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            root = Path(directory)
            result = manager.doctor("native", root=root)
            self.assertEqual(result["checks"][0]["code"], "MISSING_SDK")
            root, sdk, tools, python, cfg = self.fixture(directory)
            cfg["idf_tools_path"] = str(root / "missing")
            with patch.object(manager.subprocess, "run") as run:
                result = manager.doctor("native", root=root, config=cfg)
            self.assertEqual(result["checks"][0]["code"], "MISSING_TOOLS")
            run.assert_not_called()

    def test_tools_directory_cannot_be_mistaken_for_tools_root(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            root, sdk, tools, python, cfg = self.fixture(directory)
            cfg["idf_tools_path"] = str(tools / "tools")
            with patch.object(manager.subprocess, "run") as run:
                result = manager.doctor("native", root=root, config=cfg)
            self.assertEqual(result["checks"][0]["code"], "TOOLS_LAYOUT_CONFLICT")
            self.assertTrue(Path(result["selection"]["tools"]["path"]).samefile(tools / "tools"))
            run.assert_not_called()

    def test_wrong_installed_tool_version_is_not_ready(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            root, sdk, tools, python, cfg = self.fixture(directory)
            expected = tools / "tools/riscv32-esp-elf/esp-fixture"
            expected.rename(expected.with_name("wrong-version"))
            def reject_unsupported_version(argv, **kwargs):
                if argv[-1] == "check":
                    return subprocess.CompletedProcess(argv, 1, "", "ERROR: tool riscv32-esp-elf version wrong-version is not supported")
                return self.run_ok(argv, **kwargs)
            with patch.object(manager.subprocess, "run", side_effect=reject_unsupported_version):
                result = manager.doctor("native", root=root, config=cfg)
            self.assertEqual(result["checks"][0]["code"], "TOOL_VERSION_MISMATCH")

    def test_adopted_sdk_accepts_path_tool_only_after_sdk_check_succeeds(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            root, sdk, tools, python, cfg = self.fixture(directory)
            manifest = sdk / "tools/tools.json"
            data = json.loads(manifest.read_text())
            data["tools"].append({"name": "cmake", "install": "always", "versions": [
                {"name": "recommended-fixture", "status": "recommended"}]})
            manifest.write_text(json.dumps(data))
            cfg["env"] = {"PATH": str(root / "os-package-bin")}
            with patch.object(manager.subprocess, "run", side_effect=self.run_ok) as run:
                env = manager.native_environment(cfg, root=root)
            checks = [call for call in run.call_args_list if call.args[0][-1] == "check"]
            self.assertEqual(len(checks), 1)
            self.assertEqual(checks[0].kwargs["env"]["PATH"], cfg["env"]["PATH"])
            cmake = next(check for check in env.diagnostics["checks"] if check.get("tool") == "cmake")
            self.assertFalse(cmake["recommended_present"])

    def test_adopted_sdk_accepts_supported_nonrecommended_version_after_sdk_check(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            root, sdk, tools, python, cfg = self.fixture(directory)
            expected = tools / "tools/riscv32-esp-elf/esp-fixture"
            expected.rename(expected.with_name("supported-fixture"))
            manifest = sdk / "tools/tools.json"
            data = json.loads(manifest.read_text())
            data["tools"][0]["versions"].append({"name": "supported-fixture", "status": "supported"})
            manifest.write_text(json.dumps(data))
            with patch.object(manager.subprocess, "run", side_effect=self.run_ok) as run:
                env = manager.native_environment(cfg, root=root)
            self.assertTrue(any(call.args[0][-1] == "check" for call in run.call_args_list))
            layout = env.diagnostics["checks"][0]
            self.assertIn("supported-fixture", layout["installed_versions"])
            self.assertFalse(layout["recommended_present"])

    def test_path_tools_without_managed_tool_subdirectory_still_require_sdk_check(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            root, sdk, tools, python, cfg = self.fixture(directory)
            (tools / "tools").rename(root / "unused-fixture-tools")
            with patch.object(manager.subprocess, "run", side_effect=self.run_ok) as run:
                manager.native_environment(cfg, root=root)
            self.assertTrue(any(call.args[0][-1] == "check" for call in run.call_args_list))
            with self.assertRaises(manager.NativeEnvironmentError):
                manager._eim_tools_root(sdk, tools)

    def test_sdk_check_classifies_missing_path_tool_after_export(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            root, sdk, tools, python, cfg = self.fixture(directory)
            def missing_tool(argv, **kwargs):
                if argv[-1] == "check":
                    return subprocess.CompletedProcess(argv, 1, "", "ERROR: tool cmake has no installed versions")
                return self.run_ok(argv, **kwargs)
            with patch.object(manager.subprocess, "run", side_effect=missing_tool):
                result = manager.doctor("native", root=root, config=cfg)
            self.assertEqual(result["checks"][0]["code"], "MISSING_TOOLS")

    def test_adopted_sdk_resolves_and_reports_documented_default_tools_root(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            root, sdk, tools, python, cfg = self.fixture(directory)
            home = root / "fixture-home"
            home.mkdir()
            default_tools = home / ".espressif"
            relative_python = python.relative_to(tools)
            tools.rename(default_tools)
            cfg.pop("idf_tools_path")
            cfg["idf_python"] = str(default_tools / relative_python)
            with patch.object(manager.Path, "home", return_value=home), patch.object(manager.subprocess, "run", side_effect=self.run_ok):
                env = manager.native_environment(cfg, root=root)
            self.assertTrue(Path(env["IDF_TOOLS_PATH"]).samefile(default_tools))
            self.assertEqual(env.diagnostics["selection"]["tools"]["source"], "SDK default ~/.espressif")

    def test_absent_default_tools_root_is_structured_without_export(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            root, sdk, tools, python, cfg = self.fixture(directory)
            cfg.pop("idf_tools_path")
            home = root / "fixture-home"
            with patch.object(manager.Path, "home", return_value=home), patch.object(manager.subprocess, "run") as run:
                result = manager.doctor("native", root=root, config=cfg)
            self.assertEqual(result["checks"][0]["code"], "MISSING_TOOLS")
            self.assertEqual(Path(result["selection"]["tools"]["path"]), (home / ".espressif").resolve())
            run.assert_not_called()

    def test_sdk_python_is_required_without_global_fallback(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            root, sdk, tools, python, cfg = self.fixture(directory)
            python.unlink()
            cfg.pop("idf_python")
            with patch.object(manager.subprocess, "run") as run:
                result = manager.doctor("native", root=root, config=cfg)
            self.assertEqual(result["checks"][0]["code"], "MISSING_SDK_PYTHON")
            run.assert_not_called()

    def test_export_uses_selected_python_and_reports_sources(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            root, sdk, tools, python, cfg = self.fixture(directory)
            with patch.object(manager.subprocess, "run", side_effect=self.run_ok) as run:
                env = manager.native_environment(cfg, root=root)
            export = next(call for call in run.call_args_list if "export" in call.args[0])
            self.assertTrue(Path(export.args[0][0]).samefile(python))
            self.assertTrue(Path(env["IDF_TOOLS_PATH"]).samefile(tools))
            self.assertEqual(env.diagnostics["selection"]["python"]["source"], "config.idf_python")

    def test_export_cannot_switch_sdk_root_or_tools_root(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            root, sdk, tools, python, cfg = self.fixture(directory)
            def export_conflict(argv, **kwargs):
                if "export" in argv:
                    return subprocess.CompletedProcess(argv, 0, "IDF_TOOLS_PATH=" + str(root / "elsewhere"), "")
                return self.run_ok(argv, **kwargs)
            with patch.object(manager.subprocess, "run", side_effect=export_conflict):
                result = manager.doctor("native", root=root, config=cfg)
            self.assertEqual(result["checks"][0]["code"], "TOOLS_LAYOUT_CONFLICT")

    def test_diagnostics_keep_complete_separate_streams_and_redact_credentials(self):
        with tempfile.TemporaryDirectory() as directory:
            first = "FIRST-REASON password=private-value https://user:pass@example.com\n"
            stdout = first + "x" * 10000 + "\nLAST-LINE"
            stderr = "EARLY-STDERR\n" + "y" * 9000
            with manager.diagnostic_logs(Path(directory)), patch.object(manager.subprocess, "run", return_value=subprocess.CompletedProcess([], 7, stdout, stderr)):
                result = manager.probe(["fixture", "--token", "private-token"])
            self.assertIn("FIRST-REASON", result["output"])
            records = self.log_records(Path(directory) / "diagnostics.log")
            record = records[-1]
            self.assertIn("FIRST-REASON", record["stdout"])
            self.assertIn("LAST-LINE", record["stdout"])
            self.assertIn("EARLY-STDERR", record["stderr"])
            self.assertEqual(record["returncode"], 7)
            self.assertFalse(record["timeout"])
            text = json.dumps(record)
            for secret in ("private-value", "private-token", "user:pass"):
                self.assertNotIn(secret, text)

    def test_timeout_keeps_partial_stdout_and_stderr(self):
        with tempfile.TemporaryDirectory() as directory:
            error = subprocess.TimeoutExpired(["fixture"], 30, output=b"early reason", stderr=b"timeout evidence")
            with manager.diagnostic_logs(Path(directory)), patch.object(manager.subprocess, "run", side_effect=error):
                result = manager.probe(["fixture"])
            self.assertFalse(result["ok"])
            record = self.log_records(Path(directory) / "diagnostics.log")[-1]
            self.assertTrue(record["timeout"])
            self.assertEqual(record["stdout"], "early reason")
            self.assertEqual(record["stderr"], "timeout evidence")

    def test_checked_failure_keeps_full_output(self):
        with tempfile.TemporaryDirectory() as directory:
            output = "ROOT-CAUSE\n" + "x" * 10000
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), manager.diagnostic_logs(Path(directory)), patch.object(manager.subprocess, "run", return_value=subprocess.CompletedProcess([], 2, output, "failure")):
                with self.assertRaises(subprocess.CalledProcessError):
                    manager._checked(["fixture-eim", "install"])
            record = self.log_records(Path(directory) / "diagnostics.log")[-1]
            self.assertEqual(record["stdout"], output)

    def test_eim_tools_root_is_derived_from_installed_manifest_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root, sdk, tools, python, cfg = self.fixture(directory)
            # EIM config/output may name its installation folder. Only the
            # actual root/tools/name/version evidence selects the IDF root.
            self.assertEqual(manager._eim_tools_root(sdk, tools / "tools"), tools)
            self.assertEqual(manager._eim_tools_root(sdk, tools), tools)

    def test_export_failure_preserves_first_reason_beyond_tail_in_log(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            root, sdk, tools, python, cfg = self.fixture(directory)
            error_text = "INITIAL-EXPORT-FAILURE\n" + "z" * 10000
            def fail_export(argv, **kwargs):
                if "export" in argv:
                    return subprocess.CompletedProcess(argv, 1, "EIM/native evidence", error_text)
                return self.run_ok(argv, **kwargs)
            with manager.diagnostic_logs(root / "logs"), patch.object(manager.subprocess, "run", side_effect=fail_export):
                result = manager.doctor("native", root=root, config=cfg)
            self.assertEqual(result["checks"][0]["code"], "SDK_PROBE_FAILURE")
            self.assertLess(len(result["checks"][0]["message"]), 200)
            record = self.log_records(root / "logs/diagnostics.log")[-1]
            self.assertEqual(record["stderr"], error_text)
            self.assertIn("INITIAL-EXPORT-FAILURE", record["stderr"])

    def test_mismatched_target_is_distinguished_before_execution(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            root, sdk, tools, python, cfg = self.fixture(directory)
            file = sdk / "tools/tools.json"
            data = json.loads(file.read_text())
            data["tools"][0]["supported_targets"] = ["esp32"]
            file.write_text(json.dumps(data))
            with patch.object(manager.subprocess, "run") as run:
                result = manager.doctor("native", root=root, config=cfg)
            self.assertEqual(result["checks"][0]["code"], "TARGET_VERSION_MISMATCH")
            run.assert_not_called()

    def test_python_identity_cannot_fall_back_to_global_prefix(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            root, sdk, tools, python, cfg = self.fixture(directory)
            identity = json.dumps({"executable": "/global/python", "prefix": "/global"})
            with patch.object(manager.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, identity, "")) as run:
                result = manager.doctor("native", root=root, config=cfg)
            self.assertEqual(result["checks"][0]["code"], "SDK_PYTHON_MISMATCH")
            self.assertEqual(run.call_count, 1)

    def test_setup_does_not_install_when_selected_sdk_python_is_missing(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            root, sdk, tools, python, cfg = self.fixture(directory)
            python.unlink()
            with patch.object(manager, "probe", return_value={"ok": True, "output": "uv 0.13.7"}), patch.object(manager, "_checked") as install:
                with self.assertRaises(manager.NativeEnvironmentError) as failure:
                    manager.setup("native", root=root, config=cfg)
            self.assertEqual(failure.exception.details["code"], "MISSING_SDK_PYTHON")
            install.assert_not_called()

    def test_environment_python_selection_precedes_saved_interpreter(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            root, sdk, tools, python, cfg = self.fixture(directory)
            saved = root / ".toolchains/native-paths.json"
            saved.parent.mkdir()
            saved.write_text(json.dumps({**cfg, "idf_python": str(root / "old/python")}))
            cfg.pop("idf_python")
            cfg["env"] = {"IDF_PYTHON_ENV_PATH": str(python.parent.parent)}
            with patch.object(manager.subprocess, "run", side_effect=self.run_ok):
                env = manager.native_environment(cfg, root=root)
            self.assertEqual(env.diagnostics["selection"]["python"]["source"], "config.env.IDF_PYTHON_ENV_PATH")

    def test_common_tools_cannot_hide_unsupported_target(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            root, sdk, tools, python, cfg = self.fixture(directory)
            file = sdk / "tools/tools.json"
            data = json.loads(file.read_text())
            data["tools"][0]["supported_targets"] = ["esp32"]
            data["tools"].append({"name": "common", "install": "always", "versions": [{"name": "one", "status": "recommended"}]})
            (tools / "tools/common/one").mkdir(parents=True)
            file.write_text(json.dumps(data))
            with patch.object(manager.subprocess, "run") as run:
                result = manager.doctor("native", root=root, config=cfg)
            self.assertEqual(result["checks"][0]["code"], "TARGET_VERSION_MISMATCH")
            run.assert_not_called()

    def test_large_output_is_reconstructable_from_bounded_redacted_records(self):
        with tempfile.TemporaryDirectory() as directory:
            stdout = "FIRST\n" + ("prefix 🧪\x00\t" * 10000) + "\npassword=complete-private-value\nLAST"
            stderr = "FIRST-ERROR\n" + "e" * 70000 + "\nLAST-ERROR"
            argv = ["fixture-eim", "--token", "private-token", "x" * 70000]
            with manager.diagnostic_logs(Path(directory)), patch.object(manager.subprocess, "run", return_value=subprocess.CompletedProcess([], 9, stdout, stderr)):
                manager.probe(argv)
            path = Path(directory) / "diagnostics.log"
            lines = path.read_bytes().splitlines()
            self.assertTrue(lines)
            self.assertLessEqual(max(len(line) for line in lines), 1024)
            record = self.log_records(path)[0]
            self.assertEqual(record["stdout"], stdout.replace("complete-private-value", "[REDACTED]"))
            self.assertEqual(record["stderr"], stderr)
            self.assertEqual(record["argv"], ["fixture-eim", "--token", "[REDACTED]", "x" * 70000])
            self.assertEqual(record["returncode"], 9)
            self.assertFalse(record["timeout"])
            self.assertNotIn(b"complete-private-value", path.read_bytes())
            self.assertNotIn(b"private-token", path.read_bytes())

    def test_timeout_exception_argv_secrets_are_redacted_everywhere(self):
        with tempfile.TemporaryDirectory() as directory:
            argv = ["fixture", "--token", "timeout-private-token", "--password", "timeout private password"]
            error = subprocess.TimeoutExpired(argv, 30, output="partial", stderr="evidence")
            with manager.diagnostic_logs(Path(directory)), patch.object(manager.subprocess, "run", side_effect=error):
                result = manager.probe(argv)
            evidence = json.dumps(result) + (Path(directory) / "diagnostics.log").read_text()
            self.assertNotIn("timeout-private-token", evidence)
            self.assertNotIn("timeout private password", evidence)
            self.assertNotIn("timeout-private-token", redact_text(str(error)))
            self.assertNotIn("timeout private password", redact_text(str(error)))
            with redirect_stdout(io.StringIO()), patch.object(manager.subprocess, "run", side_effect=error):
                with self.assertRaises(subprocess.TimeoutExpired) as failure:
                    manager._checked(argv)
            self.assertNotIn("timeout-private-token", str(failure.exception))
            self.assertNotIn("timeout private password", str(failure.exception))

    def test_authorization_schemes_are_redacted_before_generic_key_values(self):
        with tempfile.TemporaryDirectory() as directory:
            stdout = "Authorization: Bearer bearer-private-token\nProxy-Authorization: Basic YmFzaWMtcHJpdmF0ZQ==\n"
            stderr = '{"Authorization": "Basic api-private-basic", "error": "Bearer api-private-bearer"}'
            with manager.diagnostic_logs(Path(directory)), patch.object(manager.subprocess, "run", return_value=subprocess.CompletedProcess([], 1, stdout, stderr)):
                result = manager.probe(["fixture"])
            evidence = json.dumps(result) + (Path(directory) / "diagnostics.log").read_text() + redact_text(stdout + stderr)
            for secret in ("bearer-private-token", "YmFzaWMtcHJpdmF0ZQ==", "api-private-basic", "api-private-bearer"):
                self.assertNotIn(secret, evidence)

    def test_checked_failure_exception_string_redacts_credential_argv(self):
        argv = ["fixture", "--password", "called-process-private"]
        with redirect_stdout(io.StringIO()), patch.object(manager.subprocess, "run", return_value=subprocess.CompletedProcess([], 1, "", "")):
            with self.assertRaises(subprocess.CalledProcessError) as failure:
                manager._checked(argv)
        self.assertNotIn("called-process-private", str(failure.exception))


if __name__ == "__main__":
    unittest.main()
