"""Exercise user-visible entry points without compiling or touching devices."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def cli(*arguments):
    return subprocess.run([sys.executable, str(ROOT / 'riscv_test.py'), *map(str, arguments)],
                          cwd=ROOT, capture_output=True, text=True, timeout=30)


def test_cli_group_selection_and_repeat_override(tmp_path):
    path = tmp_path / 'plan.json'
    result = cli('plan', '--provider', 'native', '--target', ROOT / 'configs/targets/dualboard.yaml',
                 '--select', 'ADD', '--timing-repeats', '100', '--output', path)
    assert result.returncode == 0, result.stderr
    plan = json.loads(path.read_text())
    assert len(plan['items']) == 392
    assert plan['options']['timing_repeats'] == 100
    assert all(item['metadata']['operation'] == 'ADD' for item in plan['items'])


def test_cli_partial_native_selection_rejected_before_run(tmp_path):
    path = tmp_path / 'plan.json'
    result = cli('plan', '--provider', 'native', '--target', ROOT / 'configs/targets/xiao.yaml',
                 '--select', 'native:ADD:I_add_cg_cp_rs1_b0', '--output', path)
    assert result.returncode == 2
    assert 'complete ordered instruction groups' in result.stderr
    assert not path.exists()


def test_setup_plan_does_not_claim_ready():
    result = cli('setup-plan', '--profile', 'native')
    assert result.returncode == 0
    assert json.loads(result.stdout)['status'] == 'PLANNED'


def test_local_container_image_identity_is_accepted():
    from execution.placement import command_for
    image = 'sha256:' + 'a' * 64
    command = command_for({'kind':'container','image':image}, ['python3','--version'])
    assert image in command.argv
