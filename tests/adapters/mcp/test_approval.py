"""Controlled-terminal tests for the trusted MCP review approval command."""

from __future__ import annotations

import contextlib
import os
import pty
import select
import signal
import subprocess
import sys
import termios
import time
from pathlib import Path

import pytest
from typer.testing import CliRunner

from lean_weave.adapters.mcp import approval
from lean_weave.adapters.mcp.approval import ApprovalError
from lean_weave.cli.app import app
from lean_weave.integration import FeatureService, WorkspaceScope
from lean_weave.providers.mock import MockLLMProvider
from lean_weave.workflow.session import FeatureSession
from lean_weave.workflow.state import JsonCheckpointStore

from tests.integration.support import (
    final_response,
    make_config,
    make_parser,
    make_repo,
    plan_response,
)

REPO_ROOT = Path(__file__).parents[3]
CHILD = Path(__file__).with_name("_approval_child.py")
ALL = frozenset(
    {"read", "start_auto", "start_review", "resume", "approve", "cancel"}
)
KEY = "k" * 16
FEATURE_ID = "api-" + "a" * 64


def _config(tmp_path: Path) -> Path:
    return make_config(tmp_path, make_parser(tmp_path))


def _review_feature(repo: Path, config: Path, response=None) -> str:
    service = FeatureService(
        WorkspaceScope(repo, ALL, config),
        llm_provider=MockLLMProvider([response or plan_response()]),
    )
    result = service.start(
        {"description": "edit a", "mode": "review", "idempotency_key": KEY}
    )
    assert result.feature.status == "interrupted"
    return result.feature.feature_id


def _gate(repo: Path, feature_id: str):
    record = FeatureSession(source_cwd=repo)._manager.lookup(feature_id)
    envelope = JsonCheckpointStore(
        Path(record.worktree_root), state_dir=record.state_dir
    ).load_checkpoint(feature_id)
    return envelope.control.review_gate


def _checkpoint_path(repo: Path, feature_id: str) -> Path:
    record = FeatureSession(source_cwd=repo)._manager.lookup(feature_id)
    return (
        Path(record.worktree_root)
        / record.state_dir
        / "workflow"
        / f"{feature_id}.json"
    )


def _accepted(repo: Path, feature_id: str) -> bool:
    gate = _gate(repo, feature_id)
    return bool(gate is not None and gate.accepted)


def _env(repo: Path, config: Path, feature_id: str) -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join(
        value
        for value in (
            str(REPO_ROOT),
            str(REPO_ROOT / "src"),
            os.environ.get("PYTHONPATH", ""),
        )
        if value
    )
    env.update(
        {
            "LW_TEST_WORKSPACE": str(repo),
            "LW_TEST_CONFIG": str(config),
            "LW_TEST_FEATURE_ID": feature_id,
            "DEEPSEEK_API_KEY": "",
        }
    )
    return env


def _spawn(env: dict[str, str]) -> tuple[int, int]:
    pid, master = pty.fork()
    if pid == 0:  # pragma: no cover - child branch
        try:
            os.execvpe(sys.executable, [sys.executable, str(CHILD)], env)
        finally:
            os._exit(127)
    return pid, master


def _read_until(master: int, marker: bytes, timeout: float = 5.0) -> bytes:
    deadline = time.monotonic() + timeout
    data = bytearray()
    while marker not in data:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise AssertionError(f"timeout waiting for {marker!r}: {bytes(data)!r}")
        ready, _, _ = select.select([master], [], [], remaining)
        if not ready:
            raise AssertionError(f"timeout waiting for {marker!r}: {bytes(data)!r}")
        try:
            chunk = os.read(master, 4096)
        except OSError:
            break
        if not chunk:
            break
        data.extend(chunk)
    return bytes(data)


def _quiet(master: int, seconds: float = 0.3) -> bytes:
    ready, _, _ = select.select([master], [], [], seconds)
    if not ready:
        return b""
    try:
        return os.read(master, 4096)
    except OSError:
        return b""


def _wait(pid: int, timeout: float = 5.0) -> int:
    deadline = time.monotonic() + timeout
    while True:
        done, status = os.waitpid(pid, os.WNOHANG)
        if done:
            return status
        if time.monotonic() > deadline:
            raise AssertionError("approval child did not exit")
        time.sleep(0.01)


def _kill(pid: int) -> None:
    with contextlib.suppress(ProcessLookupError, ChildProcessError):
        os.kill(pid, signal.SIGKILL)
    with contextlib.suppress(ChildProcessError):
        os.waitpid(pid, 0)


@pytest.mark.parametrize("width", [80])
def test_pty_queued_input_is_flushed_then_fresh_line_decides_once(
    tmp_path: Path, width: int
):
    import struct
    import fcntl

    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    feature_id = _review_feature(repo, config)
    pid, master = _spawn(_env(repo, config, feature_id))
    try:
        fcntl.ioctl(master, termios.TIOCSWINSZ, struct.pack("HHHH", 24, width, 0, 0))
        os.write(master, f"approve {feature_id}\n".encode())
        displayed = _read_until(master, b"to accept:")
        quiet = _quiet(master, 0.3)
        assert b"APPROVAL_OK" not in displayed + quiet
        assert b"APPROVAL_ERROR" not in displayed + quiet
        assert _accepted(repo, feature_id) is False

        os.write(master, f"approve {feature_id}\n".encode())
        _read_until(master, b"APPROVAL_OK")
        status = _wait(pid)
        assert os.WIFEXITED(status) and os.WEXITSTATUS(status) == 0
        assert _accepted(repo, feature_id) is True
    finally:
        _kill(pid)


def test_decline_leaves_the_pending_gate(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    feature_id = _review_feature(repo, config)
    pid, master = _spawn(_env(repo, config, feature_id))
    try:
        _read_until(master, b"to accept:")
        os.write(master, b"no\n")
        _read_until(master, b"APPROVAL_ERROR:declined")
        status = _wait(pid)
        assert os.WIFEXITED(status) and os.WEXITSTATUS(status) == 1
        assert _accepted(repo, feature_id) is False
    finally:
        _kill(pid)


def test_oversized_confirmation_is_refused(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    feature_id = _review_feature(repo, config)
    pid, master = _spawn(_env(repo, config, feature_id))
    try:
        _read_until(master, b"to accept:")
        os.write(master, b"x" * 300 + b"\n")
        _read_until(master, b"APPROVAL_ERROR:input_too_large")
        _wait(pid)
        assert _accepted(repo, feature_id) is False
    finally:
        _kill(pid)


def test_terminal_eof_sends_no_decision(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    feature_id = _review_feature(repo, config)
    pid, master = _spawn(_env(repo, config, feature_id))
    try:
        _read_until(master, b"to accept:")
        os.write(master, b"\x04")
        _read_until(master, b"APPROVAL_ERROR:input_eof")
        _wait(pid)
        assert _accepted(repo, feature_id) is False
    finally:
        _kill(pid)


def test_no_controlling_terminal_is_refused(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    feature_id = _review_feature(repo, config)
    result = subprocess.run(
        [sys.executable, str(CHILD)],
        env=_env(repo, config, feature_id),
        capture_output=True,
        text=True,
        start_new_session=True,
    )
    assert result.returncode == 1
    assert "APPROVAL_ERROR:tty_unavailable" in result.stderr
    assert _accepted(repo, feature_id) is False


def test_control_and_bidi_canaries_are_ascii_escaped():
    class Task:
        id = "1"
        title = "edit"
        description = "desc \u202e \x1b]0;title\x07"
        files = ("src/a.py",)
        depends_on = ()

    class Challenge:
        feature_id = FEATURE_ID
        goal = "goal \u202e \x1b[31m canary"
        testing = True
        tasks = (Task(),)

    displayed = approval.render_challenge(Challenge())
    assert "\x1b" not in displayed
    assert "\u202e" not in displayed
    assert "\\u001b" in displayed
    assert "\\u202e" in displayed
    assert "token" not in displayed
    assert "plan_digest" not in displayed


def test_stale_plan_binding_after_display_fails_closed(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    feature_id = _review_feature(repo, config)
    pid, master = _spawn(_env(repo, config, feature_id))
    try:
        _read_until(master, b"to accept:")
        record = FeatureSession(source_cwd=repo)._manager.lookup(feature_id)
        store = JsonCheckpointStore(
            Path(record.worktree_root), state_dir=record.state_dir
        )
        envelope = store.load_checkpoint(feature_id)
        assert envelope.control.review_gate is not None
        envelope.control.review_gate.plan_digest = "sha256:" + "0" * 64
        store.save_checkpoint(envelope.state, envelope.control)

        os.write(master, f"approve {feature_id}\n".encode())
        _read_until(
            master, b"APPROVAL_ERROR:service_approval_conflict"
        )
        status = _wait(pid)
        assert os.WIFEXITED(status) and os.WEXITSTATUS(status) == 1
        assert _accepted(repo, feature_id) is False
    finally:
        _kill(pid)


def test_pty_expired_decision_is_refused_before_dispatch(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    feature_id = _review_feature(repo, config)
    env = _env(repo, config, feature_id)
    env["LW_TEST_APPROVAL_EXPIRE_AFTER_CONFIRM"] = "1"
    pid, master = _spawn(env)
    try:
        _read_until(master, b"to accept:")
        checkpoint = _checkpoint_path(repo, feature_id)
        before = checkpoint.read_bytes()
        os.write(master, f"approve {feature_id}\n".encode())
        output = _read_until(
            master, b"APPROVAL_ERROR:service_approval_conflict"
        )
        status = _wait(pid)
        assert os.WIFEXITED(status) and os.WEXITSTATUS(status) == 1
        assert b"APPROVAL_OK" not in output
        assert _accepted(repo, feature_id) is False
        gate = _gate(repo, feature_id)
        assert gate is not None and gate.token
        assert checkpoint.read_bytes() == before
    finally:
        _kill(pid)


class _CountingService:
    def __init__(self, inner: FeatureService) -> None:
        self._inner = inner
        self.decisions = 0

    def review_challenge(self, request):
        return self._inner.review_challenge(request)

    def decide_review(self, request):
        self.decisions += 1
        return self._inner.decide_review(request)


def _trusted_path(monkeypatch, writes, *, fail_at: int | None = None):
    descriptor = {"fd": -1}

    def fake_open() -> int:
        descriptor["fd"] = os.open(os.devnull, os.O_RDWR)
        return descriptor["fd"]

    def fake_write(fd: int, text: str) -> None:
        writes["count"] += 1
        if fail_at is not None and writes["count"] == fail_at:
            raise ApprovalError("display_failed")

    monkeypatch.setattr(approval, "_open_tty", fake_open)
    monkeypatch.setattr(approval, "_require_foreground", lambda fd: None)
    monkeypatch.setattr(approval, "_flush_input", lambda fd: None)
    monkeypatch.setattr(approval, "_write_all", fake_write)
    monkeypatch.setattr(
        approval, "read_confirmation", lambda fd, feature_id: True
    )


def test_final_receipt_display_failure_consumes_once(
    tmp_path: Path, monkeypatch
):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    feature_id = _review_feature(repo, config)
    inner = FeatureService(
        WorkspaceScope(repo, ALL, config),
        llm_provider=MockLLMProvider([final_response()]),
    )
    service = _CountingService(inner)
    writes = {"count": 0}
    _trusted_path(monkeypatch, writes, fail_at=3)

    with pytest.raises(ApprovalError) as failed:
        approval.run_approval(service, feature_id)
    assert failed.value.code == "decision_result_display_failed"
    assert service.decisions == 1
    assert writes["count"] == 3
    assert _accepted(repo, feature_id) is True


def test_pre_decision_display_failure_sends_no_decision(
    tmp_path: Path, monkeypatch
):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    feature_id = _review_feature(repo, config)
    inner = FeatureService(
        WorkspaceScope(repo, ALL, config),
        llm_provider=MockLLMProvider([final_response()]),
    )
    service = _CountingService(inner)
    writes = {"count": 0}
    _trusted_path(monkeypatch, writes, fail_at=1)

    with pytest.raises(ApprovalError) as failed:
        approval.run_approval(service, feature_id)
    assert failed.value.code == "display_failed"
    assert service.decisions == 0
    assert _accepted(repo, feature_id) is False


def test_approve_cli_reports_receipt_failure_for_inspection(
    tmp_path: Path, monkeypatch
):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)

    def fail(service, feature_id):
        raise ApprovalError("decision_result_display_failed")

    monkeypatch.setattr(approval, "run_approval", fail)
    result = CliRunner().invoke(
        app,
        [
            "mcp",
            "approve",
            FEATURE_ID,
            "--workspace",
            str(repo),
            "--operator-config",
            str(config),
        ],
    )
    combined = result.stdout + result.stderr
    assert result.exit_code == 1
    assert "refused" not in combined.lower()
    assert "could not be displayed" in combined
    assert "inspect the feature status" in combined


def test_approve_cli_reports_unconfirmed_outcome(
    tmp_path: Path, monkeypatch
):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)

    def fail(service, feature_id):
        raise ApprovalError("service_operation_uncertain")

    monkeypatch.setattr(approval, "run_approval", fail)
    result = CliRunner().invoke(
        app,
        [
            "mcp",
            "approve",
            FEATURE_ID,
            "--workspace",
            str(repo),
            "--operator-config",
            str(config),
        ],
    )
    combined = result.stdout + result.stderr
    assert result.exit_code == 1
    assert "could not be confirmed (operation_uncertain)" in combined
    assert "inspect the feature status" in combined


def test_foreground_and_flush_helpers_fail_closed(monkeypatch):
    monkeypatch.setattr(os, "getpgrp", lambda: 10)
    monkeypatch.setattr(os, "tcgetpgrp", lambda fd: 11)
    with pytest.raises(ApprovalError) as foreground:
        approval._require_foreground(0)
    assert foreground.value.code == "foreground_required"

    def boom(*args):
        raise termios.error(1)

    monkeypatch.setattr(termios, "tcflush", boom)
    with pytest.raises(ApprovalError) as flush:
        approval._flush_input(0)
    assert flush.value.code == "flush_failed"


def _confirm(payload: bytes | None):
    read_fd, write_fd = os.pipe()
    try:
        if payload is not None:
            os.write(write_fd, payload)
        os.close(write_fd)
        write_fd = -1
        return approval.read_confirmation(read_fd, FEATURE_ID)
    finally:
        with contextlib.suppress(OSError):
            os.close(read_fd)
        if write_fd >= 0:
            with contextlib.suppress(OSError):
                os.close(write_fd)


def test_confirmation_reader_exact_wrong_eof_and_oversize():
    assert _confirm(f"approve {FEATURE_ID}\n".encode("ascii")) is True
    assert _confirm(f"approve {FEATURE_ID} \n".encode("ascii")) is False
    with pytest.raises(ApprovalError) as oversized:
        _confirm(b"x" * 300 + b"\n")
    assert oversized.value.code == "input_too_large"
    with pytest.raises(ApprovalError) as eof:
        _confirm(None)
    assert eof.value.code == "input_eof"


def test_server_dispatch_has_no_approval_link():
    source = (REPO_ROOT / "src/lean_weave/adapters/mcp/server.py").read_text(
        encoding="utf-8"
    )
    assert "adapters.mcp.approval" not in source
    assert "run_approval" not in source
