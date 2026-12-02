"""Explicitly opted-in hardware scenario; never flashes boards during ordinary CI."""
import os
import pytest
from common.riscv_auto import RiscvAuto
from test_objects.suite import TestSuite as Suite

@pytest.mark.skipif(not os.environ.get('RISCV_HARDWARE_PROFILE'), reason='Set RISCV_HARDWARE_PROFILE to opt in to firmware flashing')
def test_native_full_suite():
    auto = RiscvAuto(os.environ['RISCV_HARDWARE_PROFILE'])
    suite = Suite('native')
    plan = suite.plan(auto, timing_repeats=10000)
    result = auto.run(plan)
    assert result['status'] == 'PASS', result['run_dir']
