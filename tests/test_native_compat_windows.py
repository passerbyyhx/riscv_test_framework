"""Windows compatibility forwarding retains vendor cancellation ownership."""
import unittest
from unittest.mock import patch

import native_compat


class NativeCompatibilityWindowsTests(unittest.TestCase):
    def test_parent_interrupts_allow_vendor_cleanup_and_preserve_exit_code(self):
        class Child:
            def __init__(self):
                self.waits = 0
                self.killed = False
            def __enter__(self):
                return self
            def __exit__(self, *_args):
                return False
            def wait(self, *args, **kwargs):
                self.waits += 1
                if self.waits <= 2:
                    raise KeyboardInterrupt()
                return 23
            def kill(self):
                self.killed = True

        child = Child()
        with patch.object(native_compat.os, "name", "nt"), \
             patch.object(native_compat, "verify_vendor"), \
             patch.object(native_compat.subprocess, "Popen", return_value=child) as spawn:
            try:
                result = native_compat.main(["prepare", "--tests", "ADD"])
            except KeyboardInterrupt:
                self.fail("The wrapper must wait for vendor cleanup instead of killing its supervisor")
        self.assertEqual(result, 23)
        self.assertFalse(child.killed)
        self.assertEqual(child.waits, 3)
        self.assertEqual(spawn.call_args.args[0][-3:], ["prepare", "--tests", "ADD"])
        self.assertNotIn("stdout", spawn.call_args.kwargs)
        self.assertNotIn("stderr", spawn.call_args.kwargs)


if __name__ == "__main__":
    unittest.main()
