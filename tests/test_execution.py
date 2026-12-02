"""Behavior tests for isolated processes, locks, and immutable build products."""
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

from execution.process import run_command
from execution.lock import ResourceLock, LockBusy
from execution.cache import BuildCache
from execution.placement import command_for


class ExecutionTests(unittest.TestCase):
    def test_process_preserves_argv_and_environment(self):
        with tempfile.TemporaryDirectory(prefix="riscv space ") as td:
            log = Path(td) / "run.log"
            events = []
            result = run_command([sys.executable, "-c", "import os,sys;print(sys.argv[1]);print(os.environ['FRAMEWORK_TEST'])", "a b;$HOME"], env={"FRAMEWORK_TEST": "literal value"}, log_path=log, emit=lambda kind, **kw: events.append((kind, kw)))
            self.assertEqual(result.returncode, 0)
            self.assertIn("a b;$HOME", log.read_text())
            self.assertIn("literal value", log.read_text())
            self.assertTrue(events)

    def test_timeout_terminates_process(self):
        result = run_command([sys.executable, "-c", "import time;time.sleep(30)"], timeout=0.15)
        self.assertTrue(result.timed_out)
        self.assertLess(result.elapsed_s, 5)

    @unittest.skipIf(os.name == 'nt', 'POSIX detached-session regression')
    def test_native_interruption_stops_detached_child_before_returning(self):
        from backends.native import verify_command_cleanup
        from providers.native import VENDOR_ROOT
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            ready = root / 'ready'
            late = root / 'late'
            child = ('from pathlib import Path;import time;'
                     f'Path({str(ready)!r}).touch();time.sleep(0.8);Path({str(late)!r}).touch()')
            supervisor = ('import sys;from pathlib import Path;'
                          f'sys.path.insert(0,{str(VENDOR_ROOT)!r});'
                          'from act4_dualboard import command;'
                          f'command([sys.executable,"-c",{child!r}],Path({str(root)!r}),'
                          f'Path({str(root / "build.log")!r}),30)')
            cancel = root / 'cancel'

            def cancel_after_child_started():
                deadline = time.monotonic() + 5
                while not ready.exists() and time.monotonic() < deadline:
                    time.sleep(0.01)
                cancel.touch()

            trigger = threading.Thread(target=cancel_after_child_started)
            trigger.start()
            try:
                result = run_command([sys.executable, '-c', supervisor],
                                     cancel_path=cancel, timeout=8,
                                     interrupt_before_terminate=True,
                                     log_path=root / 'supervisor.log')
            finally:
                trigger.join(timeout=6)
            self.assertTrue(ready.exists(), (root / 'supervisor.log').read_text())
            self.assertTrue(result.cancelled)
            verify_command_cleanup(root)
            record = json.loads((root / 'build.log.command.json').read_text())
            self.assertTrue(record['stopped_process_tree'])
            time.sleep(0.9)
            self.assertFalse(late.exists(), 'A detached child continued after its supervisor returned')

    @unittest.skipIf(os.name == 'nt', 'POSIX detached-session regression')
    def test_native_hard_timeout_and_keyboard_interrupt_confirm_cleanup(self):
        from backends.native import verify_command_cleanup
        from providers.native import VENDOR_ROOT
        for cause in ('timeout', 'keyboard'):
            with self.subTest(cause=cause), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                ready = root / 'ready'
                child = ('from pathlib import Path;import time;'
                         f'Path({str(ready)!r}).touch();time.sleep(30)')
                supervisor = ('import sys;from pathlib import Path;'
                              f'sys.path.insert(0,{str(VENDOR_ROOT)!r});'
                              'from act4_dualboard import command;'
                              f'command([sys.executable,"-c",{child!r}],Path({str(root)!r}),'
                              f'Path({str(root / "build.log")!r}),40)')

                def interrupt_when_running(kind, **payload):
                    if kind != 'process_started':
                        return
                    deadline = time.monotonic() + 5
                    while not ready.exists() and time.monotonic() < deadline:
                        time.sleep(0.01)
                    self.assertTrue(ready.exists())
                    if cause == 'keyboard':
                        raise KeyboardInterrupt
                    # run_command's timeout starts before process creation, so
                    # it expires after this callback without a startup race.
                    time.sleep(0.12)

                options = dict(interrupt_before_terminate=True, emit=interrupt_when_running)
                if cause == 'keyboard':
                    with self.assertRaises(KeyboardInterrupt):
                        run_command([sys.executable, '-c', supervisor], **options)
                else:
                    result = run_command([sys.executable, '-c', supervisor], timeout=0.1, **options)
                    self.assertTrue(result.timed_out)
                verify_command_cleanup(root)
                record = json.loads((root / 'build.log.command.json').read_text())
                self.assertTrue(record['stopped_process_tree'])
                self.assertIsInstance(record['returncode'], int)

    def test_cancellation_before_spawn(self):
        with tempfile.TemporaryDirectory() as td:
            cancel = Path(td) / "cancel"
            cancel.touch()
            result = run_command(["missing-program"], cancel_path=cancel)
            self.assertTrue(result.cancelled)
            self.assertIsNone(result.returncode)

    def test_cancellation_during_execution(self):
        with tempfile.TemporaryDirectory() as td:
            cancel = Path(td) / "cancel"
            trigger = threading.Timer(0.15, cancel.touch)
            trigger.start()
            try:
                result = run_command([sys.executable, "-c", "import time;time.sleep(30)"], cancel_path=cancel)
            finally:
                trigger.cancel()
            self.assertTrue(result.cancelled)
            self.assertFalse(result.timed_out)
            self.assertLess(result.elapsed_s, 5)

    def test_nonzero_exit_is_preserved(self):
        result = run_command([sys.executable, "-c", "print('diagnostic');raise SystemExit(7)"])
        self.assertEqual(result.returncode, 7)
        self.assertIn("diagnostic", result.output)

    def test_lock_exclusion_and_owner_cleanup(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "board.lock"
            with ResourceLock(path):
                with self.assertRaises(LockBusy):
                    with ResourceLock(path):
                        self.fail("A second owner acquired an active lock")
            self.assertFalse(path.exists())

    def test_cache_detects_tamper_and_input_change(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            inputs = {k: {"revision": "example"} for k in BuildCache.REQUIRED_INPUTS}
            source = root / "firmware.bin"
            source.write_bytes(b"firmware")
            cache = BuildCache(root / "cache")
            stored = cache.publish(inputs, {"firmware.bin": source})
            self.assertEqual(cache.lookup(inputs), stored)
            (stored / "firmware.bin").write_bytes(b"tampered")
            self.assertIsNone(cache.lookup(inputs))
            changed = dict(inputs, flags={"opt": "O2"})
            self.assertNotEqual(cache.key(inputs), cache.key(changed))
            with self.assertRaises(ValueError):
                cache.publish(inputs, {"../escape": source})

    def test_container_requires_digest_and_maps_paths(self):
        host = Path(tempfile.gettempdir()) / "work"
        profile = {"kind": "container", "image": "tools@sha256:" + "a" * 64, "mounts": [{"local": str(host), "remote": "/work"}]}
        placed = command_for(profile, ["python", str(host / "job.py"), "--name", "a b"], cwd=str(host))
        self.assertIn("/work/job.py", placed.argv)
        self.assertIn("a b", placed.argv)
        options = command_for(profile, ["simulator", "--uart=" + str(host / "log with spaces.txt"), "--count=10"])
        self.assertIn("--uart=/work/log with spaces.txt", options.argv)
        self.assertIn("--count=10", options.argv)
        with self.assertRaises(ValueError):
            command_for({"kind": "container", "image": "tools:latest"}, ["true"])

    def test_ssh_quotes_remote_arguments_and_rejects_missing_mapping(self):
        host = Path(tempfile.gettempdir()) / "work"
        profile = {"kind": "ssh", "host": "amber", "mounts": [{"local": str(host), "remote": "/home/u/work"}]}
        placed = command_for(profile, ["python", str(host / "job.py"), "x;touch y"], cwd=str(host))
        self.assertTrue(placed.remote)
        self.assertIn("'x;touch y'", placed.argv[-1])
        with self.assertRaises(ValueError):
            command_for(profile, ["python", str(host.parent / "outside" / "job.py")], cwd=str(host.parent / "outside"))


if __name__ == "__main__":
    unittest.main()
