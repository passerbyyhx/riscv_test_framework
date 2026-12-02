#!/usr/bin/env python3
"""Exercise framework plumbing with a Python arithmetic fixture, not a RISC-V DUT."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def fixture(request_file, result_file):
    """Return independently computed observations without receiving expected values."""
    request_path = Path(request_file)
    request = json.loads(request_path.read_text())
    response = {key: request[key] for key in ('run_id', 'attempt_id', 'plan_id', 'target_id')}
    observations = []
    for case in request['cases']:
        operands = case['input']
        if operands['instruction'] != 'ADD' or operands['xlen'] != 32:
            raise ValueError('This protocol fixture only demonstrates RV32-style addition')
        actual = (operands['lhs'] + operands['rhs']) & 0xffffffff
        observations.append({'id': case['id'], 'actual': actual})
    response.update(schema_version='1.0', completion='completed', cases=observations,
                    request_sha256=hashlib.sha256(request_path.read_bytes()).hexdigest())
    Path(result_file).write_text(json.dumps(response))


def main():
    if sys.argv[1:2] == ['--dut']:
        fixture(sys.argv[2], sys.argv[3])
        return 0
    from common.models import TargetProfile
    from common.riscv_auto import RiscvAuto
    target = TargetProfile('python-protocol-fixture', 'simulator',
        {'command': [sys.executable, str(Path(__file__).resolve()), '--dut', '{request}', '{result}']},
        {'kind': 'protocol_fixture', 'xlen': 32, 'extensions': ['I'], 'requirements': ['RV32I']})
    auto = RiscvAuto(target, ROOT / 'results' / 'protocol-demo')
    plan = auto.plan('custom', provider_options={'root': str(ROOT / 'test_data')})
    result = auto.run(plan)
    print('Protocol fixture only: no RISC-V instructions or hardware were executed.')
    print('Status:', result['status'])
    print('Reports:', result['run_dir'])
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
