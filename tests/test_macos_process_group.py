"""Darwin process-group cleanup with deterministic kernel and ps results."""
import errno
import select
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest

from execution import process


PGID = 1234
SIGTERM, SIGKILL = 15, 9


@pytest.fixture
def darwin_group(monkeypatch):
    leader = SimpleNamespace(pid=PGID, wait=Mock(return_value=0), poll=lambda: 0)
    killpg = Mock(return_value=None)
    ps = Mock(return_value=subprocess.CompletedProcess([], 0, "", ""))
    clock = 0.0

    def advance(seconds):
        nonlocal clock
        clock += seconds

    monkeypatch.setattr(process, "os", SimpleNamespace(name="posix", killpg=killpg))
    monkeypatch.setattr(process, "sys", SimpleNamespace(platform="darwin"), raising=False)
    monkeypatch.setattr(process, "signal", SimpleNamespace(SIGTERM=SIGTERM, SIGKILL=SIGKILL))
    monkeypatch.setattr(process, "time", SimpleNamespace(monotonic=lambda: clock, sleep=advance))
    monkeypatch.setattr(process.subprocess, "run", ps)
    return leader, killpg, ps


@pytest.mark.parametrize("term_delivered", [True, False])
def test_eperm_with_only_zombies_confirms_exit(darwin_group, term_delivered):
    leader, killpg, ps = darwin_group
    denied = PermissionError(errno.EPERM, "operation not permitted")
    killpg.side_effect = [None if term_delivered else denied, denied, denied]
    ps.return_value.stdout = f"{PGID} Z+\n537 R\n{PGID} Z\n"

    process._terminate(leader)

    assert leader.wait.called
    assert call(PGID, SIGKILL) in killpg.call_args_list


@pytest.mark.parametrize("snapshot", [f"{PGID} Z\n{PGID} S\n", "537 R\n", "bad row\n"])
def test_eperm_without_exit_evidence_is_uncertain(darwin_group, snapshot):
    leader, killpg, ps = darwin_group
    killpg.side_effect = PermissionError(errno.EPERM, "operation not permitted")
    ps.return_value.stdout = snapshot

    with pytest.raises(process.ProcessCleanupError):
        process._terminate(leader)


@pytest.mark.parametrize("diagnostics_only", [False, True])
def test_denied_process_listing_is_uncertain(darwin_group, diagnostics_only):
    leader, killpg, ps = darwin_group
    killpg.side_effect = PermissionError(errno.EPERM, "operation not permitted")
    if diagnostics_only:
        ps.return_value = subprocess.CompletedProcess([], 0, f"{PGID} Z\n", "permission denied")
    else:
        ps.side_effect = subprocess.CalledProcessError(1, "/bin/ps", stderr="permission denied")

    with pytest.raises(process.ProcessCleanupError):
        process._terminate(leader)


def test_other_permission_errno_cannot_confirm_exit(darwin_group):
    leader, killpg, ps = darwin_group
    killpg.side_effect = PermissionError(errno.EACCES, "permission denied")
    ps.return_value.stdout = f"{PGID} Z\n"

    with pytest.raises(process.ProcessCleanupError) as error:
        process._terminate(leader)

    assert error.value.__cause__.errno == errno.EACCES


def test_sigterm_resistant_member_is_killed_and_group_disappears(darwin_group):
    leader, killpg, ps = darwin_group
    killpg.side_effect = [None, None, None, ProcessLookupError(errno.ESRCH, "no such group")]
    ps.return_value.stdout = f"{PGID} R\n"

    process._terminate(leader)

    assert killpg.call_args_list == [call(PGID, SIGTERM), call(PGID, SIGKILL), call(PGID, 0), call(PGID, 0)]


def test_delivered_sigkill_with_a_remaining_live_member_is_uncertain(darwin_group):
    leader, _, ps = darwin_group
    ps.return_value.stdout = f"{PGID} U\n"

    with pytest.raises(process.ProcessCleanupError):
        process._terminate(leader)


def test_missing_group_needs_no_process_listing(darwin_group):
    leader, killpg, ps = darwin_group
    killpg.side_effect = [None, ProcessLookupError(errno.ESRCH, "no such group")]

    process._terminate(leader)

    ps.assert_not_called()


@pytest.mark.skipif(sys.platform != "darwin", reason="Uses a real Darwin process group")
def test_darwin_group_with_reaped_leader_and_term_resistant_member():
    leader_command = [sys.executable, "-c", "import sys; sys.stdin.read()"]
    member_command = [sys.executable, "-c", "import signal, time\n"
                      "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
                      "print('ready', flush=True)\n"
                      "time.sleep(30)"]

    with subprocess.Popen(leader_command, stdin=subprocess.PIPE, process_group=0) as leader:
        with subprocess.Popen(member_command, stdout=subprocess.PIPE, process_group=leader.pid) as member:
            try:
                ready, _, _ = select.select([member.stdout], [], [], 5)
                assert ready and member.stdout.readline() == b"ready\n"
                leader.stdin.close()
                assert leader.wait(timeout=5) == 0
                assert member.poll() is None

                process._terminate(leader)

                assert member.wait(timeout=5) == -SIGKILL
            finally:
                if member.poll() is None:
                    member.kill()
