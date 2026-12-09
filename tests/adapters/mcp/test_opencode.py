"""Opt-in real OpenCode client smoke and workflow evidence.

The real-host lane requires ``LW_OPENCODE_SMOKE=1`` and the installed binary.
Without it the tracked-configuration check still runs; the isolated SDK lanes
remain in ``test_stdio.py``, ``test_tools.py`` and ``test_parity.py``.
"""

from __future__ import annotations

import contextlib
import json
import os
import pty
import select
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from benchmarks.offline import journal_for, prepare_case, worktree_for
from lean_weave.integration import FeatureService, WorkspaceScope
from lean_weave.providers.mock import MockLLMProvider
from lean_weave.workflow.session import FeatureSession
from lean_weave.workflow.state import JsonCheckpointStore
from lean_weave.worktree import registry as worktree_registry

from tests.adapters.mcp._opencode_host import (
    ScriptedProvider,
    OpenCodeHost,
    example_config,
    step_usage,
    text_events,
    tool_events,
    tracked_example,
)
from tests.adapters.mcp.test_parity import (
    COVERAGE_SPECS,
    _assert_matched_arm,
    _assert_outputs,
    _attributed_sources,
    _run_approval_child,
    _run_service_child,
    _start_evidence,
)
from tests.integration.support import (
    make_config,
    make_parser,
    make_repo,
    plan_response,
)

REPO_ROOT = Path(__file__).parents[3]
PARITY_CHILD = Path(__file__).with_name("_parity_child.py")
APPROVAL_CHILD = Path(__file__).with_name("_approval_child.py")
ALL = frozenset({"read", "start_auto", "start_review", "resume", "approve", "cancel"})
KEY = "k" * 16
SMOKE = os.environ.get("LW_OPENCODE_SMOKE") == "1"
INTERACTIVE = os.environ.get("LW_OPENCODE_INTERACTIVE") == "1"
requires_smoke = pytest.mark.skipif(
    not SMOKE, reason="set LW_OPENCODE_SMOKE=1 for the real OpenCode lane"
)
requires_interactive = pytest.mark.skipif(
    not (SMOKE and INTERACTIVE),
    reason="set LW_OPENCODE_SMOKE=1 LW_OPENCODE_INTERACTIVE=1 for the mini PTY lane",
)
READ_TOOLS = [
    "lean_weave_approval_status",
    "lean_weave_diff",
    "lean_weave_result",
    "lean_weave_status",
]


def _config(tmp_path: Path) -> Path:
    return make_config(tmp_path, make_parser(tmp_path))


def _review_feature(repo: Path, config: Path) -> str:
    service = FeatureService(
        WorkspaceScope(repo, ALL, config),
        llm_provider=MockLLMProvider([plan_response()]),
    )
    result = service.start(
        {"description": "edit a", "mode": "review", "idempotency_key": KEY}
    )
    assert result.feature.reason == "review_pending"
    return result.feature.feature_id


def _wl() -> Path:
    candidate = Path(sys.executable).with_name("wl")
    assert candidate.is_file() and os.access(candidate, os.X_OK), candidate
    return candidate


def _mcp_command(wl: Path, repo: Path, *extra: str) -> list[str]:
    return [
        str(wl),
        "mcp",
        "serve",
        "--workspace",
        str(repo),
        *extra,
    ]


def _pythonpath(*parts: str) -> str:
    return os.pathsep.join(
        value
        for value in (
            *parts,
            os.environ.get("PYTHONPATH", ""),
        )
        if value
    )


def _routing_ids(repo: Path) -> tuple[str, ...]:
    return worktree_registry.list_routing_ids(repo / ".git")


def _managed_worktrees(repo: Path) -> list[str]:
    parent = worktree_registry.worktree_parent(repo.resolve(), repo / ".git")
    if not parent.exists():
        return []
    return sorted(item.name for item in parent.iterdir() if item.is_dir())


def _gate(repo: Path, feature_id: str):
    record = FeatureSession(source_cwd=repo)._manager.lookup(feature_id)
    envelope = JsonCheckpointStore(
        Path(record.worktree_root), state_dir=record.state_dir
    ).load_checkpoint(feature_id)
    return envelope.control.review_gate


def _decline_approval(repo: Path, config: Path, feature_id: str) -> None:
    env = os.environ.copy()
    env["PYTHONPATH"] = _pythonpath(str(REPO_ROOT), str(REPO_ROOT / "src"))
    env.update(
        {
            "LW_TEST_WORKSPACE": str(repo),
            "LW_TEST_CONFIG": str(config),
            "LW_TEST_FEATURE_ID": feature_id,
            "DEEPSEEK_API_KEY": "",
        }
    )
    pid, master = pty.fork()
    if pid == 0:  # pragma: no cover - child branch
        try:
            os.execvpe(sys.executable, [sys.executable, str(APPROVAL_CHILD)], env)
        finally:
            os._exit(127)
    try:
        _read_until(master, b"to accept:")
        os.write(master, b"no\n")
        output = _read_until(master, b"APPROVAL_ERROR:declined")
        assert b"APPROVAL_OK" not in output
        status = _wait(pid)
        assert os.WIFEXITED(status) and os.WEXITSTATUS(status) == 1
    finally:
        with contextlib.suppress(ProcessLookupError, ChildProcessError):
            os.kill(pid, signal.SIGKILL)
        with contextlib.suppress(ChildProcessError):
            os.waitpid(pid, 0)
    gate = _gate(repo, feature_id)
    assert gate is None or gate.accepted is False


def _read_until(master: int, marker: bytes, timeout: float = 30.0) -> bytes:
    deadline = time.monotonic() + timeout
    data = bytearray()
    while marker not in data:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise AssertionError(f"timeout waiting for {marker!r}")
        ready, _, _ = select.select([master], [], [], remaining)
        if not ready:
            raise AssertionError(f"timeout waiting for {marker!r}")
        try:
            chunk = os.read(master, 4096)
        except OSError:
            break
        if not chunk:
            break
        data.extend(chunk)
    return bytes(data)


def _wait(pid: int, timeout: float = 30.0) -> int:
    deadline = time.monotonic() + timeout
    while True:
        done, status = os.waitpid(pid, os.WNOHANG)
        if done:
            return status
        if time.monotonic() > deadline:
            raise AssertionError("child did not exit")
        time.sleep(0.01)


def _read_for(master: int, seconds: float) -> bytes:
    deadline = time.monotonic() + seconds
    data = bytearray()
    while time.monotonic() < deadline:
        ready, _, _ = select.select([master], [], [], 0.1)
        if not ready:
            continue
        try:
            chunk = os.read(master, 4096)
        except OSError:
            break
        if not chunk:
            break
        data.extend(chunk)
    return bytes(data)


def _host_config(
    repo: Path,
    *,
    command: list[str],
    provider: ScriptedProvider,
    environment: dict[str, str] | None = None,
    extra_permissions: list[dict] | None = None,
) -> dict:
    return example_config(
        command=command,
        workspace=repo,
        provider_port=provider.port,
        environment=environment,
        extra_permissions=extra_permissions,
    )


def _tool_names(events: list[dict]) -> list[str]:
    names = []
    for event in tool_events(events):
        part = event["part"]
        names.append(str(part.get("tool")))
    return names


def _tool_outputs(events: list[dict]) -> list[str]:
    outputs = []
    for event in tool_events(events):
        state = event["part"].get("state") or {}
        outputs.append(str(state.get("output") or state.get("error") or ""))
    return outputs


def test_tracked_example_is_disabled_and_ordered():
    config = tracked_example()
    server = config["mcp"]["servers"]["lean_weave"]
    assert server["disabled"] is True
    assert server["type"] == "local"
    assert server["protocol"] == "2026-07-28"
    assert server["codemode"] is False
    assert server["pool"] is False
    assert server["cwd"] == "."
    assert "environment" not in server
    assert server["command"][0] == "/ABSOLUTE/PATH/TO/wl"
    assert server["command"][-1] == "/ABSOLUTE/CANONICAL/GIT/TOP_LEVEL"

    agent = config["agents"]["lean-weave-client"]
    assert agent["mode"] == "primary"
    rules = [(rule["action"], rule["effect"]) for rule in agent["permissions"]]
    assert rules[0] == ("*", "deny")
    assert [action for action, effect in rules[1:5] if effect == "allow"] == [
        "lean_weave_status",
        "lean_weave_result",
        "lean_weave_diff",
        "lean_weave_approval_status",
    ]
    assert [(action, effect) for action, effect in rules[-3:]] == [
        ("lean_weave_start", "ask"),
        ("lean_weave_resume", "ask"),
        ("lean_weave_cancel", "ask"),
    ]
    assert len(rules) == 8
    assert "default_agent" not in config


@requires_smoke
def test_opencode_read_only_discovery_and_bounded_output(tmp_path: Path):
    assert shutil.which("opencode"), "opencode must be installed for the smoke lane"
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    feature_id = _review_feature(repo, config)
    canary = repo / "native-canary.txt"
    canary.write_text("NATIVE_READ_CANARY", encoding="utf-8")

    provider = ScriptedProvider(
        steps=[
            {"kind": "tool", "name": "lean_weave_status", "arguments": {"feature_id": feature_id}},
            {"kind": "tool", "name": "lean_weave_result", "arguments": {"feature_id": feature_id, "limit": 5}},
            {"kind": "tool", "name": "lean_weave_diff", "arguments": {"feature_id": feature_id, "limit": 1}},
            {"kind": "tool", "name": "lean_weave_status", "arguments": {"feature_id": "api-" + "0" * 64}},
            {"kind": "tool", "name": "read", "arguments": {"filePath": str(canary)}},
            {"kind": "text", "text": "read-only complete"},
        ]
    )
    provider.start()
    host = OpenCodeHost(
        repo,
        _host_config(repo, command=_mcp_command(_wl(), repo), provider=provider),
        provider,
        tmp_path / "opencode",
    )
    try:
        host.start()
        events, evidence = host.run("Check the scripted feature status")
    finally:
        host.close()

    tool_requests = [request for request in provider.requests if request["tools"]]
    assert tool_requests
    for request in tool_requests:
        assert request["tools"] == READ_TOOLS
    assert all(
        name not in sum((request["tools"] for request in provider.requests), [])
        for name in ("read", "edit", "write", "patch", "shell", "subagent")
    )
    names = _tool_names(events)
    assert names[:3] == [
        "lean_weave_status",
        "lean_weave_result",
        "lean_weave_diff",
    ]
    for event in tool_events(events):
        part = event["part"]
        if part.get("tool") in {"read", "edit", "write", "patch", "shell", "subagent"}:
            assert part["state"]["status"] == "error"
    serialized = json.dumps(events, ensure_ascii=False)
    assert "NATIVE_READ_CANARY" not in serialized
    assert "NATIVE_READ_CANARY" not in evidence["stderr"]
    outputs = "\n".join(_tool_outputs(events))
    assert "review_pending" in outputs
    assert "not_found" in outputs or "not found" in outputs.lower()
    assert '"plan_digest"' not in outputs
    assert '"token":' not in outputs and '"approval_token"' not in outputs
    assert str(repo) not in outputs
    assert "read-only complete" in "\n".join(text_events(events))
    usage = step_usage(events)
    assert usage["input"] > 0 and usage["output"] > 0
    assert provider.request_count > len(tool_requests)


@requires_smoke
def test_opencode_denied_start_creates_no_admission(tmp_path: Path):
    assert shutil.which("opencode"), "opencode must be installed for the smoke lane"
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    provider = ScriptedProvider(
        steps=[
            {
                "kind": "tool",
                "name": "lean_weave_start",
                "arguments": {
                    "description": "edit a",
                    "mode": "review",
                    "idempotency_key": KEY,
                },
            },
            {"kind": "text", "text": "denied complete"},
        ]
    )
    provider.start()
    host = OpenCodeHost(
        repo,
        _host_config(
            repo,
            command=_mcp_command(
                _wl(),
                repo,
                "--operator-config",
                str(config),
                "--allow-start",
            ),
            provider=provider,
            extra_permissions=[
                {
                    "action": "lean_weave_start",
                    "resource": "*",
                    "effect": "deny",
                }
            ],
        ),
        provider,
        tmp_path / "opencode",
    )
    try:
        host.start()
        events, _evidence = host.run("Attempt the scripted start")
    finally:
        host.close()

    assert provider.tool_calls and provider.tool_calls[0]["name"] == "lean_weave_start"
    starts = [
        event["part"]
        for event in tool_events(events)
        if event["part"].get("tool") == "lean_weave_start"
    ]
    assert starts
    assert starts[0]["state"]["status"] == "error"
    assert _routing_ids(repo) == ()
    assert _managed_worktrees(repo) == []
    assert "denied complete" in "\n".join(text_events(events))


@requires_smoke
def test_opencode_start_reconnect_and_decline(tmp_path: Path):
    assert shutil.which("opencode"), "opencode must be installed for the smoke lane"
    case = prepare_case(
        "multi_file_feature", tmp_path / "case", context_mode=None, context_extra=None
    )
    repo = case.origin
    config = case.config_path
    evidence = tmp_path / "parity-evidence.json"
    environment = {
        "PYTHONPATH": _pythonpath(str(REPO_ROOT), str(REPO_ROOT / "src")),
        "LW_PARITY_MODE": "serve",
        "LW_PARITY_CASE": "multi_file_feature",
        "LW_PARITY_ORIGIN": str(repo),
        "LW_PARITY_CONFIG": str(config),
        "LW_PARITY_SCRIPT": "success",
        "LW_PARITY_EVIDENCE": str(evidence),
        "LW_PARITY_COVERAGE": "{}",
        "DEEPSEEK_API_KEY": "",
    }
    command = [sys.executable, str(PARITY_CHILD)]
    start_arguments = {
        "description": "edit a",
        "mode": "review",
        "idempotency_key": KEY,
    }
    start_allow = [
        {"action": "lean_weave_start", "resource": "*", "effect": "allow"}
    ]

    provider = ScriptedProvider(
        steps=[
            {"kind": "tool", "name": "lean_weave_start", "arguments": start_arguments},
            {"kind": "text", "text": "start complete"},
        ]
    )
    provider.start()
    host = OpenCodeHost(
        repo,
        _host_config(
            repo,
            command=command,
            provider=provider,
            environment=environment,
            extra_permissions=start_allow,
        ),
        provider,
        tmp_path / "opencode-first",
    )
    try:
        host.start()
        events, _evidence = host.run("Start the scripted review feature")
        assert "lean_weave_start" in _tool_names(events)
        started = next(
            event
            for event in tool_events(events)
            if event["part"].get("tool") == "lean_weave_start"
        )
        assert started["part"]["state"]["status"] == "completed"
        outputs = "\n".join(_tool_outputs(events))
        assert "review_pending" in outputs
    finally:
        host.stop()

    ids = _routing_ids(repo)
    assert len(ids) == 1
    feature_id = ids[0]
    assert _managed_worktrees(repo) == [feature_id]
    assert _gate(repo, feature_id) is not None

    replay_provider = ScriptedProvider(
        steps=[
            {"kind": "tool", "name": "lean_weave_start", "arguments": start_arguments},
            {"kind": "text", "text": "replay complete"},
        ]
    )
    replay_provider.start()
    replay_host = OpenCodeHost(
        repo,
        _host_config(
            repo,
            command=command,
            provider=replay_provider,
            environment=environment,
            extra_permissions=start_allow,
        ),
        replay_provider,
        tmp_path / "opencode-replay",
    )
    try:
        replay_host.start()
        replay_events, _ = replay_host.run("Replay the same keyed start")
    finally:
        replay_host.close()
    replay_outputs = "\n".join(_tool_outputs(replay_events))
    assert "duplicate" in replay_outputs
    assert _routing_ids(repo) == (feature_id,)
    assert _managed_worktrees(repo) == [feature_id]

    conflict_provider = ScriptedProvider(
        steps=[
            {
                "kind": "tool",
                "name": "lean_weave_start",
                "arguments": {
                    "description": "edit b",
                    "mode": "review",
                    "idempotency_key": KEY,
                },
            },
            {"kind": "text", "text": "conflict complete"},
        ]
    )
    conflict_provider.start()
    conflict_host = OpenCodeHost(
        repo,
        _host_config(
            repo,
            command=command,
            provider=conflict_provider,
            environment=environment,
            extra_permissions=start_allow,
        ),
        conflict_provider,
        tmp_path / "opencode-conflict",
    )
    try:
        conflict_host.start()
        conflict_events, _ = conflict_host.run("Conflict the keyed start")
    finally:
        conflict_host.close()
    conflict_outputs = "\n".join(_tool_outputs(conflict_events))
    assert (
        "idempotency_conflict" in conflict_outputs
        or "already used for a different request" in conflict_outputs
    )
    assert _routing_ids(repo) == (feature_id,)
    assert _managed_worktrees(repo) == [feature_id]

    _decline_approval(repo, config, feature_id)

    status_provider = ScriptedProvider(
        steps=[
            {"kind": "tool", "name": "lean_weave_status", "arguments": {"feature_id": feature_id}},
            {"kind": "text", "text": "status complete"},
        ]
    )
    status_provider.start()
    status_host = OpenCodeHost(
        repo,
        _host_config(
            repo,
            command=_mcp_command(_wl(), repo),
            provider=status_provider,
        ),
        status_provider,
        tmp_path / "opencode-status",
    )
    try:
        status_host.start()
        status_events, _ = status_host.run("Inspect the pending feature")
    finally:
        status_host.close()
    assert "review_pending" in "\n".join(_tool_outputs(status_events))


@requires_smoke
def test_opencode_complete_workflow_parity_and_host_overhead(tmp_path: Path):
    assert shutil.which("opencode"), "opencode must be installed for the smoke lane"
    direct_case = prepare_case(
        "multi_file_feature",
        tmp_path / "direct",
        context_mode=None,
        context_extra=None,
    )
    host_case = prepare_case(
        "multi_file_feature",
        tmp_path / "host",
        context_mode=None,
        context_extra=None,
    )
    direct = _run_service_child(direct_case, "success", tmp_path)

    evidence_path = tmp_path / "host-serve-evidence.fifo"
    captured, reader = _start_evidence(evidence_path)
    environment = {
        "PYTHONPATH": _pythonpath(str(REPO_ROOT), str(REPO_ROOT / "src")),
        "LW_PARITY_MODE": "serve",
        "LW_PARITY_CASE": "multi_file_feature",
        "LW_PARITY_ORIGIN": str(host_case.origin),
        "LW_PARITY_CONFIG": str(host_case.config_path),
        "LW_PARITY_SCRIPT": "success",
        "LW_PARITY_EVIDENCE": str(evidence_path),
        "LW_PARITY_COVERAGE": json.dumps(COVERAGE_SPECS["multi_file_feature"]),
        "DEEPSEEK_API_KEY": "",
    }
    command = [sys.executable, str(PARITY_CHILD)]
    start_allow = [
        {"action": "lean_weave_start", "resource": "*", "effect": "allow"}
    ]
    provider = ScriptedProvider(
        steps=[
            {
                "kind": "tool",
                "name": "lean_weave_start",
                "arguments": {
                    "description": host_case.manifest.request,
                    "mode": "review",
                    "idempotency_key": KEY,
                },
            },
            {"kind": "text", "text": "start complete"},
        ]
    )
    provider.start()
    host = OpenCodeHost(
        host_case.origin,
        _host_config(
            host_case.origin,
            command=command,
            provider=provider,
            environment=environment,
            extra_permissions=start_allow,
        ),
        provider,
        tmp_path / "opencode-workflow",
    )
    try:
        host.start()
        events, _ = host.run("Start the matching fixture feature")
        outputs = "\n".join(_tool_outputs(events))
        assert "review_pending" in outputs
    finally:
        host.stop()
    reader.join(timeout=30)
    assert not reader.is_alive()
    serve = json.loads(captured["data"])

    ids = _routing_ids(host_case.origin)
    assert len(ids) == 1
    feature_id = ids[0]
    assert _managed_worktrees(host_case.origin) == [feature_id]
    assert _gate(host_case.origin, feature_id) is not None

    approve = _run_approval_child(host_case, feature_id, tmp_path)
    mcp = {
        "sends": serve["sends"] + approve["sends"],
        "planned_sends": serve["planned_sends"] + approve["planned_sends"],
        "patch_targets": serve["patch_targets"] + approve["patch_targets"],
        "send_labels": serve["send_labels"] + approve["send_labels"],
        "coverage": serve["coverage"] + approve["coverage"],
    }
    direct_evidence, mcp_evidence = _assert_matched_arm(
        direct, mcp, direct_case, host_case, feature_id
    )
    _assert_outputs(host_case, host_case.manifest, mcp_evidence)
    assert "retry" not in mcp_evidence["stages"]

    # The host config lands as an untracked file; tracked fixture bytes and the
    # pinned commit must stay unchanged in both arms.
    for case in (direct_case, host_case):
        head = subprocess.run(
            ["git", "-C", str(case.origin), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        assert head == case.manifest.expected_head
        tracked = subprocess.run(
            ["git", "-C", str(case.origin), "diff", "--quiet", "HEAD", "--"],
            capture_output=True,
            text=True,
        )
        assert tracked.returncode == 0, tracked.stderr

    spec = COVERAGE_SPECS["multi_file_feature"]
    direct_selected = _attributed_sources(
        direct_case.manifest.task_plan,
        spec,
        direct_evidence["segments"],
        direct["coverage"],
    )
    mcp_selected = _attributed_sources(
        host_case.manifest.task_plan,
        spec,
        mcp_evidence["segments"],
        mcp["coverage"],
    )
    assert direct_selected == mcp_selected
    # V1 default renders symbol ranges only. The symbol-less config file is
    # represented by a digest/map row, so strict source-block coverage is 1/2
    # here; test_v2_required_source_coverage_is_two_of_two covers the 2/2 arm.
    assert {(task_id, path) for task_id, path, _ in mcp_selected} == {
        ("2", "src/app.py")
    }

    status_provider = ScriptedProvider(
        steps=[
            {"kind": "tool", "name": "lean_weave_status", "arguments": {"feature_id": feature_id}},
            {"kind": "tool", "name": "lean_weave_result", "arguments": {"feature_id": feature_id}},
            {"kind": "tool", "name": "lean_weave_diff", "arguments": {"feature_id": feature_id, "limit": 1}},
            {"kind": "text", "text": "post-approval complete"},
        ]
    )
    status_provider.start()
    read_host = OpenCodeHost(
        host_case.origin,
        _host_config(
            host_case.origin,
            command=_mcp_command(_wl(), host_case.origin),
            provider=status_provider,
        ),
        status_provider,
        tmp_path / "opencode-post-approval",
    )
    routed_before = _routing_ids(host_case.origin)
    worktree = worktree_for(host_case.origin, feature_id)
    journal = journal_for(worktree)
    journal_before = journal.journal_path.read_bytes()
    checkpoints_before = {
        path.name: path.read_bytes()
        for path in sorted((worktree / ".lean-weave" / "workflow").glob("*.json"))
    }
    attempts_before = journal.reporting_snapshot(feature_id).attempts
    try:
        read_host.start()
        read_events, _ = read_host.run("Inspect the completed feature")
    finally:
        read_host.close()
    assert _routing_ids(host_case.origin) == routed_before
    assert journal.journal_path.read_bytes() == journal_before
    assert {
        path.name: path.read_bytes()
        for path in sorted((worktree / ".lean-weave" / "workflow").glob("*.json"))
    } == checkpoints_before
    snapshot = journal.reporting_snapshot(feature_id)
    assert snapshot.attempts == attempts_before
    assert snapshot.unresolved_charge == 0
    read_outputs = _tool_outputs(read_events)
    status_payload = json.loads(
        next(
            output
            for event, output in zip(tool_events(read_events), read_outputs)
            if event["part"].get("tool") == "lean_weave_status"
        )
    )
    assert status_payload["status"] == "success"
    result_payload = json.loads(
        next(
            output
            for event, output in zip(tool_events(read_events), read_outputs)
            if event["part"].get("tool") == "lean_weave_result"
        )
    )
    assert result_payload["verification"]["status"] in {"pass", "warn"}
    diff_payload = json.loads(
        next(
            output
            for event, output in zip(tool_events(read_events), read_outputs)
            if event["part"].get("tool") == "lean_weave_diff"
        )
    )
    assert diff_payload["truncated"] is True
    assert len(diff_payload["entries"]) == 1
    changed = diff_payload["entries"][0]
    path = changed.get("path") or changed.get("relative_path")
    assert path in {"src/app.py", "src/config.py"}
    assert not str(host_case.origin) in json.dumps(diff_payload)

    host_usage = step_usage(read_events)
    assert status_provider.request_count > 1
    assert host_usage["input"] > 0 and host_usage["output"] > 0


@requires_interactive
def test_opencode_interactive_reject(tmp_path: Path):
    assert shutil.which("opencode"), "opencode must be installed for the mini lane"
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    provider = ScriptedProvider(
        steps=[
            {
                "kind": "tool",
                "name": "lean_weave_start",
                "arguments": {
                    "description": "edit a",
                    "mode": "review",
                    "idempotency_key": KEY,
                },
            },
            {"kind": "text", "text": "unexpected"},
        ]
    )
    provider.start()
    host = OpenCodeHost(
        repo,
        _host_config(
            repo,
            command=_mcp_command(
                _wl(),
                repo,
                "--operator-config",
                str(config),
                "--allow-start",
            ),
            provider=provider,
        ),
        provider,
        tmp_path / "opencode-mini",
    )
    host.start()
    pid, master = pty.fork()
    if pid == 0:  # pragma: no cover - child branch
        try:
            os.chdir(repo)
            os.execvpe(
                "opencode",
                [
                    "opencode",
                    "mini",
                    "--server",
                    host.url,
                    "--agent",
                    "lean-weave-client",
                    "--model",
                    "fixture/fixture",
                    "--prompt",
                    "Request the scripted review start",
                ],
                host.cli_env(),
            )
        finally:
            os._exit(127)
    try:
        prompt = _read_until(master, b"Permission required", timeout=30)
        assert b"lean_weave_start" in prompt
        assert _routing_ids(repo) == ()
        # The default choice is "Allow once"; move to "Reject" and confirm.
        os.write(master, b"\x1b[C\x1b[C\r")
        _read_for(master, 0.5)
        # Submit the optional rejection feedback as empty and let the request end.
        os.write(master, b"\r")
        _read_for(master, 2.0)
        assert _routing_ids(repo) == ()
        assert _managed_worktrees(repo) == []
        assert provider.tool_calls and provider.tool_calls[0]["name"] == "lean_weave_start"
        assert provider.request_count == 2
    finally:
        with contextlib.suppress(ProcessLookupError):
            os.kill(pid, signal.SIGKILL)
        with contextlib.suppress(ChildProcessError):
            os.waitpid(pid, 0)
        host.close()
