"""Direct-service vs MCP/terminal parity over installed offline fixtures."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import pty
import select
import signal
import subprocess
import sys
import threading
import time
import warnings
from dataclasses import dataclass
from pathlib import Path

import anyio
import pytest
import yaml
from mcp.client import Client
from mcp.client.stdio import StdioServerParameters

from benchmarks.fixtures import intended_edit_files, run_oracle
from benchmarks.offline import (
    ContentShadow,
    ScriptedTransport,
    approval_token,
    bind_feature_session,
    install_gateway_transport,
    invoke_cli,
    journal_for,
    parse_view,
    prepare_case,
    run_installed,
    worktree_for,
)
from lean_weave.benchmark.offline import _stage_hint
from lean_weave.metrics.analytics import aggregate_usage
from lean_weave.worktree.git import preflight_repository
from lean_weave.worktree.registry import list_routing_ids
from tests.adapters.mcp._parity_child import (
    _coverage,
    _patch_targets,
    _read_frame_bytes,
    _script,
    _WireAccounting,
)

REPO_ROOT = Path(__file__).parents[3]
CHILD = Path(__file__).with_name("_parity_child.py")
CASE = "multi_file_feature"
KEY = "k" * 16
COVERAGE_SPECS = {
    "multi_file_feature": {
        "src/config.py": 'VERSION = "0.0.0"',
        "src/app.py": "def banner():",
    },
    "verify_then_repair": {
        "src/marker.py": "VALUE = 2",
    },
}
V1_COVERAGE_BASELINE = (
    "V1 source coverage baseline: multi_file_feature 1/2 "
    "(src/app.py only) and verify_then_repair 0/1. Symbol-less files are "
    "map/digest only; strict source delivery is required for the opt-in V2 arm."
)


def _config(
    case_id: str,
    root: Path,
    *,
    mode: str | None,
    dependencies: bool,
    extra_workflow: dict | None = None,
):
    root.mkdir(parents=True, exist_ok=True)
    extra = None
    if dependencies:
        extra = {
            "dependency_coverage": {
                "enabled": True,
                "max_depth": 1,
                "max_definitions": 8,
                "max_tokens": 512,
            }
        }
    return prepare_case(
        case_id,
        root,
        context_mode=mode,
        context_extra=extra,
        extra_workflow=extra_workflow,
    )


def _env(
    case,
    mode: str,
    script_kind: str,
    evidence: Path,
    feature_id: str = "",
    *,
    measure_wire: bool = False,
):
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
            "LW_PARITY_MODE": mode,
            "LW_PARITY_CASE": case.manifest.id,
            "LW_PARITY_ORIGIN": str(case.origin),
            "LW_PARITY_CONFIG": str(case.config_path),
            "LW_PARITY_SCRIPT": script_kind,
            "LW_PARITY_EVIDENCE": str(evidence),
            "LW_PARITY_FEATURE": feature_id,
            "LW_PARITY_COVERAGE": json.dumps(
                COVERAGE_SPECS.get(case.manifest.id, {}), sort_keys=True
            ),
            "DEEPSEEK_API_KEY": "",
        }
    )
    if measure_wire:
        env["LW_PARITY_MEASURE_WIRE"] = "1"
    return env


MAX_EVIDENCE_BYTES = 1024 * 1024


def _evidence_file(tmp_path: Path, label: str, suffix: str) -> Path:
    """Unique private regular evidence file for the matched matrix."""

    path = tmp_path / f"evidence-{label}-{suffix}.json"
    with contextlib.suppress(FileNotFoundError):
        path.unlink()
    return path


def _wait_evidence(path: Path, timeout: float = 60.0) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if path.is_file():
            data = path.read_bytes()
            if data:
                if len(data) > MAX_EVIDENCE_BYTES:
                    raise AssertionError("parity evidence exceeds the size bound")
                try:
                    return json.loads(data)
                except json.JSONDecodeError as exc:
                    raise AssertionError("parity evidence is malformed") from exc
        time.sleep(0.01)
    raise AssertionError(f"parity evidence missing: {path.name}")


def _git_status(origin: Path) -> bytes:
    env = {**os.environ, "GIT_OPTIONAL_LOCKS": "0"}
    result = subprocess.run(
        ["git", "status", "--porcelain=v1", "-uall"],
        cwd=str(origin),
        env=env,
        check=False,
        capture_output=True,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


def _origin_snapshot(origin: Path) -> dict:
    """Candidate origin HEAD, status, tracked bytes and index digest."""

    tracked = {}
    for path in sorted(origin.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(origin).as_posix()
        if ".git" in path.parts:
            continue
        tracked[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
    index = origin / ".git" / "index"
    return {
        "head": preflight_repository(origin).head,
        "status": _git_status(origin),
        "tracked": tracked,
        "index": hashlib.sha256(index.read_bytes()).hexdigest() if index.is_file() else None,
    }


def _state_snapshot(origin: Path, feature_id: str) -> dict:
    """Tracked worktree bytes, routing inventory, checkpoint and journal bytes."""

    worktree = worktree_for(origin, feature_id)
    tracked = {}
    for path in sorted(worktree.rglob("*")):
        if not path.is_file():
            continue
        parts = path.relative_to(worktree).parts
        if ".git" in parts or ".lean-weave" in parts:
            continue
        tracked[path.relative_to(worktree).as_posix()] = hashlib.sha256(
            path.read_bytes()
        ).hexdigest()
    state = {}
    state_dir = worktree / ".lean-weave"
    if state_dir.is_dir():
        for path in sorted(state_dir.rglob("*")):
            if not path.is_file():
                continue
            state[path.relative_to(state_dir).as_posix()] = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
    return {
        "tracked": tracked,
        "state": state,
        "routes": list_routing_ids(preflight_repository(origin).common_dir),
    }


def _config_payload(case) -> dict:
    return yaml.safe_load(case.config_path.read_text(encoding="utf-8"))


def _read_fifo(path: Path) -> bytes:
    try:
        with open(path, "rb") as stream:
            return stream.read()
    except OSError:
        return b""


def _start_evidence(path: Path):
    if path.exists():
        path.unlink()
    os.mkfifo(path)
    captured: dict[str, bytes] = {}

    def read():
        captured["data"] = _read_fifo(path)

    reader = threading.Thread(target=read)
    reader.start()
    return captured, reader


def _run_service_child(case, script_kind: str, tmp_path: Path) -> dict:
    evidence = tmp_path / f"{case.origin.parent.name}-service.fifo"
    captured, reader = _start_evidence(evidence)
    result = subprocess.run(
        [sys.executable, str(CHILD)],
        env=_env(case, "service", script_kind, evidence),
        cwd=str(case.origin.parent),
        capture_output=True,
        text=True,
        timeout=60,
    )
    reader.join(timeout=30)
    assert not reader.is_alive()
    assert result.returncode == 0, result.stdout + result.stderr
    return json.loads(captured["data"])


def _run_serve_child(
    case,
    script_kind: str,
    tmp_path: Path,
    *,
    expected_start: tuple[str, str] = ("interrupted", "review_pending"),
    on_pending=None,
    evidence_path: Path | None = None,
    feature_id_out: dict | None = None,
    measure_wire: bool = False,
):
    fifo = evidence_path is None
    evidence = (
        tmp_path / f"{case.origin.parent.name}-serve.fifo"
        if fifo
        else evidence_path
    )
    if fifo:
        captured, reader = _start_evidence(evidence)
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(CHILD)],
        env=_env(
            case,
            "serve",
            script_kind,
            evidence,
            measure_wire=measure_wire,
        ),
        cwd=str(case.origin.parent),
    )

    async def scenario():
        async with Client(params) as client:
            assert client.protocol_version == "2026-07-28"
            tools = await client.list_tools()
            assert [tool.name for tool in tools.tools] == [
                "start",
                "status",
                "result",
                "diff",
                "resume",
                "cancel",
                "approval_status",
            ]
            started = await client.call_tool(
                "start",
                {
                    "description": case.manifest.request,
                    "mode": "review",
                    "idempotency_key": KEY,
                },
            )
            assert started.is_error is False, started
            feature = started.structured_content["feature"]
            feature_id = feature["feature_id"]
            if feature_id_out is not None:
                feature_id_out["feature_id"] = feature_id
            assert (feature["status"], feature["reason"]) == expected_start, started
            if on_pending is not None:
                await on_pending(feature_id, client)
            status = await client.call_tool(
                "status", {"feature_id": feature_id}
            )
            assert status.is_error is False
            assert status.structured_content["reason"] == expected_start[1]
            approval = await client.call_tool(
                "approval_status", {"feature_id": feature_id}
            )
            assert approval.is_error is False
            assert approval.structured_content["reason"] == expected_start[1]
            return feature_id

    try:
        feature_id = anyio.run(scenario)
    finally:
        if not fifo:
            serve = _wait_evidence(evidence)
    if fifo:
        reader.join(timeout=30)
        assert not reader.is_alive()
        serve = json.loads(captured["data"])
    if expected_start[1] == "review_pending":
        assert serve["sends"] == 1, serve
    return feature_id, serve


def _run_inspect_child(
    case,
    feature_id: str,
    tmp_path: Path,
    *,
    expected_status: str,
    foreign_id: str = "",
    evidence_path: Path | None = None,
    measure_wire: bool = False,
) -> tuple[dict, dict]:
    fifo = evidence_path is None
    evidence = (
        tmp_path / f"{case.origin.parent.name}-inspect.fifo"
        if fifo
        else evidence_path
    )
    if fifo:
        captured, reader = _start_evidence(evidence)
    env = _env(
        case,
        "inspect",
        "success",
        evidence,
        feature_id,
        measure_wire=measure_wire,
    )
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(CHILD)],
        env=env,
        cwd=str(case.origin.parent),
    )

    async def scenario():
        async with Client(params) as client:
            assert client.protocol_version == "2026-07-28"
            status = await client.call_tool("status", {"feature_id": feature_id})
            assert status.is_error is False, status
            result = await client.call_tool(
                "result", {"feature_id": feature_id, "limit": 32}
            )
            assert result.is_error is False, result
            diff = await client.call_tool(
                "diff", {"feature_id": feature_id, "limit": 1}
            )
            assert diff.is_error is False, diff
            resumed = await client.call_tool(
                "resume", {"feature_id": feature_id}
            )
            assert resumed.is_error is False, resumed
            replay = await client.call_tool(
                "start",
                {
                    "description": case.manifest.request,
                    "mode": "review",
                    "idempotency_key": KEY,
                },
            )
            assert replay.is_error is False, replay
            conflict = await client.call_tool(
                "start",
                {
                    "description": case.manifest.request + " (different)",
                    "mode": "review",
                    "idempotency_key": KEY,
                },
            )
            missing = await client.call_tool(
                "status", {"feature_id": "abc123"}
            )
            foreign = None
            if foreign_id:
                foreign = await client.call_tool(
                    "status", {"feature_id": foreign_id}
                )
            return {
                "status": status.structured_content,
                "result": result.structured_content,
                "diff": diff.structured_content,
                "resume": resumed.structured_content,
                "replay": replay.structured_content,
                "conflict": conflict,
                "missing": missing,
                "foreign": foreign,
            }

    try:
        facts = anyio.run(scenario)
    finally:
        if not fifo:
            inspect = _wait_evidence(evidence)
    if fifo:
        reader.join(timeout=30)
        assert not reader.is_alive()
        inspect = json.loads(captured["data"])
    assert facts["status"]["status"] == expected_status, facts["status"]
    assert facts["result"]["feature"]["status"] == expected_status
    assert facts["resume"]["status"] == expected_status
    assert facts["replay"]["disposition"] == "duplicate", facts["replay"]
    assert facts["replay"]["feature"]["feature_id"] == feature_id
    assert facts["conflict"].is_error is True
    assert facts["conflict"].structured_content["code"] == "idempotency_conflict"
    assert facts["missing"].is_error is True
    assert facts["missing"].structured_content["code"] == "not_found"
    if facts["foreign"] is not None:
        assert facts["foreign"].is_error is True
        assert facts["foreign"].structured_content["code"] == "not_found"
    assert inspect["sends"] == 0, inspect
    return facts, inspect


def _read_until(master: int, marker: bytes, timeout: float = 60.0) -> bytes:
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
            chunk = os.read(master, 8192)
        except OSError:
            break
        if not chunk:
            break
        data.extend(chunk)
    return bytes(data)


def _wait(pid: int, timeout: float = 60.0) -> int:
    deadline = time.monotonic() + timeout
    while True:
        done, status = os.waitpid(pid, os.WNOHANG)
        if done:
            return status
        if time.monotonic() > deadline:
            raise AssertionError("parity approval child did not exit")
        time.sleep(0.01)


def _kill(pid: int) -> None:
    with contextlib.suppress(ProcessLookupError, ChildProcessError):
        os.kill(pid, signal.SIGKILL)
    with contextlib.suppress(ChildProcessError):
        os.waitpid(pid, 0)


def _run_approval_child(
    case,
    feature_id: str,
    tmp_path: Path,
    script_kind: str = "success",
    *,
    evidence_path: Path | None = None,
) -> dict:
    fifo = evidence_path is None
    evidence = (
        tmp_path / f"{case.origin.parent.name}-approve.fifo"
        if fifo
        else evidence_path
    )
    if fifo:
        captured, reader = _start_evidence(evidence)
    env = _env(case, "approve", script_kind, evidence, feature_id)
    pid, master = pty.fork()
    if pid == 0:  # pragma: no cover - child branch
        try:
            os.execvpe(sys.executable, [sys.executable, str(CHILD)], env)
        finally:
            os._exit(127)
    try:
        _read_until(master, b"to accept:")
        os.write(master, f"approve {feature_id}\n".encode())
        _read_until(master, b"status=")
        status = _wait(pid)
        assert os.WIFEXITED(status) and os.WEXITSTATUS(status) == 0
    finally:
        _kill(pid)
    if fifo:
        reader.join(timeout=30)
        assert not reader.is_alive()
        return json.loads(captured["data"])
    return _wait_evidence(evidence)


def _journal_evidence(origin: Path, feature_id: str) -> dict:
    worktree = worktree_for(origin, feature_id)
    snapshot = journal_for(worktree).reporting_snapshot(feature_id)
    assert snapshot.available is True
    assert snapshot.unresolved_charge == 0
    report = aggregate_usage(snapshot)
    totals = report.totals
    assert totals is not None
    segments = [
        {"stage": attempt.stage, "task_id": attempt.task_id}
        for attempt in snapshot.attempts
    ]
    stage_sends: dict[str, int] = {}
    for segment in segments:
        stage = str(segment["stage"])
        stage_sends[stage] = stage_sends.get(stage, 0) + 1
    return {
        "worktree": worktree,
        "stages": [attempt.stage for attempt in snapshot.attempts],
        "segments": segments,
        "stage_sends": stage_sends,
        "attempts_match_segments": len(segments) == totals.attempts,
        "prompt": totals.input_tokens,
        "completion": totals.output_tokens,
        "reasoning": totals.reasoning_tokens,
        "charge": totals.budget_charge,
        "estimated": totals.estimated_charge,
        "attempts": totals.attempts,
        "finalized": totals.finalized_attempts,
        "failed": totals.failed_attempts,
        "unresolved": totals.unresolved_attempts,
        "retry_attempts": totals.retry_attempts,
        "provider_retries": totals.retry_attempts,
        "workflow_retry_events": 1 if "retry" in stage_sends else 0,
        "reported_totals": totals.reported_totals,
        "derived_totals": totals.derived_totals,
        "contradictory_totals": totals.contradictory_totals,
        "usage": totals.to_dict(),
        "presence": report.presence,
        "coverage": {
            "attempts": totals.coverage.attempts,
            "input_tokens": totals.coverage.input_tokens,
            "output_tokens": totals.coverage.output_tokens,
            "total_tokens": totals.coverage.total_tokens,
        },
        "charge_fields": {
            "measured": snapshot.measured_charge,
            "estimated": snapshot.estimated_charge,
            "unresolved": snapshot.unresolved_charge,
            "budget": snapshot.budget_charge,
            "spent": snapshot.spent,
            "legacy": snapshot.legacy_charge,
        },
    }


def _assert_accounting(evidence: dict, sends: int, labels: list) -> None:
    """Reconcile planned, observed and finalized sends independently."""

    usage = evidence["usage"]
    assert usage["attempts"] == sends, usage
    assert usage["finalized_attempts"] == sends, usage
    assert usage["unresolved_attempts"] == 0, usage
    assert usage["contradictory_totals"] == 0, usage
    assert len(labels) == sends
    assert evidence["finalized"] == sends
    assert evidence["unresolved"] == 0
    assert evidence["contradictory_totals"] == 0
    assert evidence["attempts_match_segments"] is True
    assert sum(evidence["stage_sends"].values()) == sends
    assert evidence["stages"] == [segment["stage"] for segment in evidence["segments"]]
    assert evidence["provider_retries"] == 0
    assert evidence["workflow_retry_events"] == (
        1 if "retry" in evidence["stage_sends"] else 0
    )


def _first_patch_ordinals(patch_targets) -> dict[str, int]:
    first: dict[str, int] = {}
    if patch_targets is None:
        return first
    for item in patch_targets:
        path = item["path"]
        ordinal = item["ordinal"]
        if path not in first or ordinal < first[path]:
            first[path] = ordinal
    return first


def _attributed_sources(
    task_plan, coverage_spec, segments, coverage, patch_targets=None
):
    """First implement send per task that carries both path and source.

    The journal segments and transport sends are ordinal-aligned. A send with
    only the path (metadata-only), or only the source under another path, does
    not count. Earlier non-matching sends are ignored; later duplicates never
    replace the first match. When ``patch_targets`` is supplied, the qualifying
    block must be at or before the first patch response for that path (the same
    ordinal is valid because the request precedes the response).
    """

    first_patch = _first_patch_ordinals(patch_targets)
    selected = []
    for task in task_plan:
        task_id = str(task["id"])
        for path in task.get("files", []):
            if path not in coverage_spec:
                continue
            for index, (segment, cover) in enumerate(zip(segments, coverage)):
                if segment.get("stage") != "implement":
                    continue
                if str(segment.get("task_id")) != task_id:
                    continue
                entry = cover.get(path, {})
                if not (
                    entry.get("path")
                    and entry.get("source")
                    and entry.get("matched")
                ):
                    continue
                if path in first_patch and index + 1 > first_patch[path]:
                    continue
                selected.append((task_id, path, index))
                break
    return selected


def _assert_matched_arm(direct, mcp, direct_case, mcp_case, feature_id):
    assert direct["sends"] == mcp["sends"]
    assert direct["planned_sends"] == direct["sends"]
    assert mcp["planned_sends"] == mcp["sends"]
    assert sorted(
        (item["ordinal"], item["path"]) for item in direct["patch_targets"]
    ) == sorted((item["ordinal"], item["path"]) for item in mcp["patch_targets"])
    assert direct["coverage"] == mcp["coverage"]
    assert direct["send_labels"] == mcp["send_labels"]
    for evidence in (
        _journal_evidence(direct_case.origin, direct["feature_id"]),
        _journal_evidence(mcp_case.origin, feature_id),
    ):
        assert evidence["stages"], evidence
        assert evidence["attempts"] > 0
        assert evidence["attempts_match_segments"] is True
        assert sum(evidence["stage_sends"].values()) == evidence["attempts"]
        assert evidence["contradictory_totals"] == 0
        assert evidence["unresolved"] == 0
        assert evidence["charge"] is not None
    direct_evidence = _journal_evidence(direct_case.origin, direct["feature_id"])
    mcp_evidence = _journal_evidence(mcp_case.origin, feature_id)
    for key in (
        "stages",
        "segments",
        "stage_sends",
        "prompt",
        "completion",
        "reasoning",
        "charge",
        "estimated",
        "attempts",
        "finalized",
        "unresolved",
        "retry_attempts",
        "provider_retries",
        "workflow_retry_events",
        "reported_totals",
        "derived_totals",
        "contradictory_totals",
        "failed",
        "presence",
        "coverage",
        "charge_fields",
    ):
        assert direct_evidence[key] == mcp_evidence[key], key
    # ``duration_ms`` is wall-clock observation, not a scripted accounting field.
    assert direct_evidence["usage"]["total_tokens"] == mcp_evidence["usage"]["total_tokens"]
    assert direct_evidence["usage"]["input_tokens"] == mcp_evidence["usage"]["input_tokens"]
    assert direct_evidence["usage"]["output_tokens"] == mcp_evidence["usage"]["output_tokens"]
    return direct_evidence, mcp_evidence


def _assert_outputs(case, manifest, evidence):
    worktree = evidence["worktree"]
    assert run_oracle(manifest, worktree, manifest.check_ids[0]).ok
    for relative, expected in intended_edit_files(manifest.id).items():
        assert (worktree / relative).read_text(encoding="utf-8") == expected


@dataclass(frozen=True)
class MatchedProfile:
    id: str
    case_id: str
    script: str
    context_mode: str | None
    dependencies: bool
    extra_workflow: dict | None
    cli_start_reasons: frozenset[str]
    mcp_start: tuple[str, str]
    terminal: str
    terminal_reason: str | None
    sends: int
    patch_paths: tuple[str, ...]
    coverage: frozenset[tuple[str, str]]
    verification: str | None
    success: bool


_MULTI_V1 = frozenset({("2", "src/app.py")})
_MULTI_V2 = frozenset({("1", "src/config.py"), ("2", "src/app.py")})
_REVIEW_START = frozenset({"review_pending"})

MATCHED_PROFILES = (
    MatchedProfile(
        "multi-v1",
        "multi_file_feature",
        "success",
        None,
        False,
        None,
        _REVIEW_START,
        ("interrupted", "review_pending"),
        "success",
        "completed",
        5,
        ("src/config.py", "src/app.py"),
        _MULTI_V1,
        "pass",
        True,
    ),
    MatchedProfile(
        "multi-v2",
        "multi_file_feature",
        "success",
        "v2",
        False,
        None,
        _REVIEW_START,
        ("interrupted", "review_pending"),
        "success",
        "completed",
        5,
        ("src/config.py", "src/app.py"),
        _MULTI_V2,
        "pass",
        True,
    ),
    MatchedProfile(
        "multi-v2-dependencies",
        "multi_file_feature",
        "success",
        "v2",
        True,
        None,
        _REVIEW_START,
        ("interrupted", "review_pending"),
        "success",
        "completed",
        5,
        ("src/config.py", "src/app.py"),
        _MULTI_V2,
        "pass",
        True,
    ),
    MatchedProfile(
        "repair-v1",
        "verify_then_repair",
        "repair",
        None,
        False,
        None,
        _REVIEW_START,
        ("interrupted", "review_pending"),
        "success",
        "completed",
        5,
        ("src/marker.py", "src/marker.py"),
        frozenset(),
        "pass",
        True,
    ),
    MatchedProfile(
        "repair-exhausted-v1",
        "verify_then_repair",
        "repair_exhausted",
        None,
        False,
        {"max_retries": 1},
        _REVIEW_START,
        ("interrupted", "review_pending"),
        "failed",
        "retry_exhausted",
        4,
        ("src/marker.py",),
        frozenset(),
        "fail",
        False,
    ),
    MatchedProfile(
        "budget-v1",
        "budget_exhaustion",
        "plan",
        None,
        False,
        None,
        frozenset({"budget_exhausted", "feature_token_limit"}),
        ("budget_exhausted", "budget_exhausted"),
        "budget_exhausted",
        None,
        0,
        (),
        frozenset(),
        None,
        False,
    ),
)


def _observe_cli_pending(case, feature_id: str, monkeypatch) -> None:
    before = _state_snapshot(case.origin, feature_id)
    assert len(before["routes"]) == 1
    transport = ScriptedTransport([])
    with monkeypatch.context() as patch:
        install_gateway_transport(patch, transport)
        bind_feature_session(patch, case.origin)
        pending = invoke_cli(
            "--config", str(case.config_path), "resume", feature_id
        )
    assert pending.exit_code == 0, pending.stdout + pending.stderr
    view = parse_view(pending.stdout)
    assert view["reason"] == "review_pending"
    assert transport.send_count == 0
    after = _state_snapshot(case.origin, feature_id)
    assert before == after


def _mcp_pending_observer(case):
    async def observe(feature_id, client) -> None:
        before = _state_snapshot(case.origin, feature_id)
        assert len(before["routes"]) == 1
        pending = await client.call_tool("resume", {"feature_id": feature_id})
        assert pending.is_error is False, pending
        assert pending.structured_content["reason"] == "review_pending"
        replay = await client.call_tool(
            "start",
            {
                "description": case.manifest.request,
                "mode": "review",
                "idempotency_key": KEY,
            },
        )
        assert replay.is_error is False, replay
        assert replay.structured_content["disposition"] == "duplicate"
        assert replay.structured_content["feature"]["feature_id"] == feature_id
        after = _state_snapshot(case.origin, feature_id)
        assert before == after

    return observe


def _run_cli_arm(case, profile: MatchedProfile, tmp_path: Path, monkeypatch):
    snapshot = ContentShadow.from_tree(case.origin)
    spec = COVERAGE_SPECS.get(profile.case_id, {})
    snapshot_files = {
        path: snapshot.text(path) for path in spec if path in snapshot.files
    }
    script = _script(profile.script, case.manifest, case.shadow)
    start_transport = ScriptedTransport([script[0]])
    with monkeypatch.context() as patch:
        install_gateway_transport(patch, start_transport)
        bind_feature_session(patch, case.origin)
        started = invoke_cli(
            "--config",
            str(case.config_path),
            "feature",
            case.manifest.request,
            "--review",
        )
    assert started.exit_code == 0, started.stdout + started.stderr
    start_view = parse_view(started.stdout)
    feature_id = start_view["feature_id"]
    assert start_view["status"] == profile.mcp_start[0]
    assert start_view["reason"] in profile.cli_start_reasons
    if profile.mcp_start[1] == "review_pending":
        assert approval_token(started.stdout)
        _observe_cli_pending(case, feature_id, monkeypatch)
        continuation = ScriptedTransport(script[1:])
        token = approval_token(started.stdout)
        with monkeypatch.context() as patch:
            install_gateway_transport(patch, continuation)
            bind_feature_session(patch, case.origin)
            resumed = invoke_cli(
                "--config",
                str(case.config_path),
                "resume",
                feature_id,
                "--approve",
                token,
            )
        assert resumed.exit_code == 0, resumed.stdout + resumed.stderr
        resumed_view = parse_view(resumed.stdout)
        assert resumed_view["status"] == profile.terminal
        assert resumed_view["reason"]
        requests = start_transport.requests + continuation.requests
        sends = start_transport.send_count + continuation.send_count
    else:
        continuation = ScriptedTransport([])
        requests = list(start_transport.requests)
        sends = start_transport.send_count
    status = run_installed("status", feature_id, cwd=case.origin)
    assert status.returncode == 0, status.stdout + status.stderr
    view = parse_view(status.stdout)
    assert view["status"] == profile.terminal
    outcome = run_installed("result", feature_id, cwd=case.origin)
    assert outcome.returncode == 0, outcome.stdout + outcome.stderr
    assert parse_view(outcome.stdout)["status"] == profile.terminal
    terminal = run_installed("resume", feature_id, cwd=case.origin)
    assert terminal.returncode == 0, terminal.stdout + terminal.stderr
    assert parse_view(terminal.stdout)["status"] == profile.terminal
    return {
        "feature_id": feature_id,
        "sends": sends,
        "planned_sends": len(script),
        "patch_targets": _patch_targets(script, 0),
        "send_labels": [_stage_hint(body) for body in requests],
        "coverage": _coverage(requests, spec, snapshot_files),
    }


@pytest.mark.parametrize(
    "profile", MATCHED_PROFILES, ids=[item.id for item in MATCHED_PROFILES]
)
def test_cli_matches_mcp_review_workflow(
    tmp_path: Path, monkeypatch, profile: MatchedProfile
):
    _run_matched_profile(profile, tmp_path, monkeypatch)


def _run_matched_profile(
    profile: MatchedProfile, tmp_path: Path, monkeypatch
) -> None:
    receipt: dict = {
        "schema_version": 1,
        "profile": profile.id,
        "fixture": profile.case_id,
        "manifest_head": None,
        "last_completed_check": "started",
        "status": "FAIL",
    }
    try:
        _execute_matched_profile(profile, tmp_path, monkeypatch, receipt)
    finally:
        # The leading newline keeps the allowlisted receipt on its own line
        # when pytest's quiet progress dot is written to the same stream.
        print(
            "\nLW_V307_OFFLINE " + json.dumps(receipt, sort_keys=True),
            flush=True,
        )


def _execute_matched_profile(
    profile: MatchedProfile, tmp_path: Path, monkeypatch, receipt: dict
) -> None:
    cli_case = _config(
        profile.case_id,
        tmp_path / "cli",
        mode=profile.context_mode,
        dependencies=profile.dependencies,
        extra_workflow=profile.extra_workflow,
    )
    mcp_case = _config(
        profile.case_id,
        tmp_path / "mcp",
        mode=profile.context_mode,
        dependencies=profile.dependencies,
        extra_workflow=profile.extra_workflow,
    )

    assert cli_case.manifest.id == mcp_case.manifest.id == profile.case_id
    cli_origin = _origin_snapshot(cli_case.origin)
    mcp_origin = _origin_snapshot(mcp_case.origin)
    assert cli_origin["head"] == cli_case.manifest.expected_head
    assert mcp_origin["head"] == mcp_case.manifest.expected_head
    assert cli_origin["status"] == mcp_origin["status"] == b""
    cli_config = _config_payload(cli_case)
    mcp_config = _config_payload(mcp_case)
    for key in ("llm", "workflow", "tools"):
        assert cli_config[key] == mcp_config[key], key
    assert not cli_case.config_path.is_relative_to(cli_case.origin)
    assert not mcp_case.config_path.is_relative_to(mcp_case.origin)
    receipt["manifest_head"] = cli_origin["head"]
    receipt["last_completed_check"] = "origins-matched"

    cli_arm = _run_cli_arm(cli_case, profile, tmp_path, monkeypatch)
    receipt["cli"] = {
        "sends": cli_arm["sends"],
        "planned_sends": cli_arm["planned_sends"],
        "patch_targets": [item["path"] for item in cli_arm["patch_targets"]],
        "send_labels": cli_arm["send_labels"],
    }
    receipt["last_completed_check"] = "cli-arm"

    on_pending = (
        _mcp_pending_observer(mcp_case)
        if profile.mcp_start[1] == "review_pending"
        else None
    )
    feature_id, serve = _run_serve_child(
        mcp_case,
        profile.script,
        tmp_path,
        expected_start=profile.mcp_start,
        on_pending=on_pending,
        evidence_path=_evidence_file(tmp_path, profile.id, "serve"),
        measure_wire=True,
    )
    if profile.mcp_start[1] == "review_pending":
        approve = _run_approval_child(
            mcp_case,
            feature_id,
            tmp_path,
            profile.script,
            evidence_path=_evidence_file(tmp_path, profile.id, "approve"),
        )
        mcp_arm = {
            "sends": serve["sends"] + approve["sends"],
            "planned_sends": serve["planned_sends"] + approve["planned_sends"],
            "patch_targets": serve["patch_targets"] + approve["patch_targets"],
            "send_labels": serve["send_labels"] + approve["send_labels"],
            "coverage": serve["coverage"] + approve["coverage"],
        }
    else:
        mcp_arm = {
            "sends": serve["sends"],
            "planned_sends": serve["planned_sends"],
            "patch_targets": serve["patch_targets"],
            "send_labels": serve["send_labels"],
            "coverage": serve["coverage"],
        }

    receipt["mcp"] = {
        "sends": mcp_arm["sends"],
        "planned_sends": mcp_arm["planned_sends"],
        "patch_targets": [item["path"] for item in mcp_arm["patch_targets"]],
        "send_labels": mcp_arm["send_labels"],
    }
    receipt["last_completed_check"] = "mcp-arm"

    cli_state = _state_snapshot(cli_case.origin, cli_arm["feature_id"])
    mcp_state = _state_snapshot(mcp_case.origin, feature_id)
    facts, inspect = _run_inspect_child(
        mcp_case,
        feature_id,
        tmp_path,
        expected_status=profile.terminal,
        foreign_id=cli_arm["feature_id"],
        evidence_path=_evidence_file(tmp_path, profile.id, "inspect"),
        measure_wire=True,
    )
    assert inspect["sends"] == 0
    receipt["wire"] = {
        "start": serve.get("wire"),
        "inspect": inspect.get("wire"),
    }
    receipt["replay"] = {
        "pending": profile.mcp_start[1] == "review_pending",
        "terminal_duplicate": True,
        "changed_key_conflict": True,
        "missing_not_found": True,
        "foreign_not_found": True,
    }
    receipt["last_completed_check"] = "inspect"
    assert _state_snapshot(cli_case.origin, cli_arm["feature_id"]) == cli_state
    assert _state_snapshot(mcp_case.origin, feature_id) == mcp_state

    if profile.sends:
        assert cli_arm["sends"] == mcp_arm["sends"] == profile.sends
        assert [item["path"] for item in cli_arm["patch_targets"]] == list(
            profile.patch_paths
        )
        assert [item["path"] for item in mcp_arm["patch_targets"]] == list(
            profile.patch_paths
        )
        direct_evidence, mcp_evidence = _assert_matched_arm(
            cli_arm, mcp_arm, cli_case, mcp_case, feature_id
        )
        _assert_accounting(
            direct_evidence, cli_arm["sends"], cli_arm["send_labels"]
        )
        _assert_accounting(
            mcp_evidence, mcp_arm["sends"], mcp_arm["send_labels"]
        )
        receipt["usage"] = {
            "cli": direct_evidence["usage"],
            "mcp": mcp_evidence["usage"],
            "presence": mcp_evidence["presence"],
            "denominators": mcp_evidence["coverage"],
            "charge_fields": mcp_evidence["charge_fields"],
            "provider_retries": mcp_evidence["provider_retries"],
            "workflow_retry_events": mcp_evidence["workflow_retry_events"],
        }
        assert sum(
            1 for segment in direct_evidence["segments"] if segment["stage"] == "plan"
        ) == 1
        for evidence in (direct_evidence, mcp_evidence):
            if profile.script.startswith("repair"):
                assert "retry" in evidence["stages"], evidence
            else:
                assert "retry" not in evidence["stages"], evidence
        spec = COVERAGE_SPECS[profile.case_id]
        direct_selected = _attributed_sources(
            cli_case.manifest.task_plan,
            spec,
            direct_evidence["segments"],
            cli_arm["coverage"],
            cli_arm["patch_targets"],
        )
        mcp_selected = _attributed_sources(
            mcp_case.manifest.task_plan,
            spec,
            mcp_evidence["segments"],
            mcp_arm["coverage"],
            mcp_arm["patch_targets"],
        )
        assert direct_selected == mcp_selected
        assert {
            (task_id, path) for task_id, path, _ in direct_selected
        } == set(profile.coverage)
        receipt["source_coverage"] = {
            "expected": sorted([list(item) for item in profile.coverage]),
            "observed": sorted(
                [
                    [task_id, path]
                    for task_id, path, _ in direct_selected
                ]
            ),
            "first_matching_send_ordinals": sorted(
                index + 1 for _, _, index in direct_selected
            ),
            "first_patch_ordinals": sorted(
                _first_patch_ordinals(cli_arm["patch_targets"]).values()
            ),
        }
        if profile.case_id == "multi_file_feature":
            if profile.context_mode is None:
                warnings.warn(V1_COVERAGE_BASELINE, UserWarning, stacklevel=2)
        else:
            warnings.warn(V1_COVERAGE_BASELINE, UserWarning, stacklevel=2)
        if profile.verification is not None:
            assert (
                facts["result"]["verification"]["status"]
                == profile.verification
            ), facts["result"]
        if profile.success:
            _assert_outputs(cli_case, cli_case.manifest, direct_evidence)
            _assert_outputs(mcp_case, mcp_case.manifest, mcp_evidence)
            diff = facts["diff"]
            assert diff["availability"] == "changes", diff
            expected_entries = (
                1 if profile.case_id == "multi_file_feature" else 1
            )
            assert len(diff["entries"]) <= expected_entries
            if profile.case_id == "multi_file_feature":
                assert diff["truncated"] is True, diff
                assert len(diff["entries"]) == 1
        else:
            assert (
                (direct_evidence["worktree"] / "src/marker.py").read_text(
                    encoding="utf-8"
                )
                == "VALUE =\n"
            )
            assert (
                (mcp_evidence["worktree"] / "src/marker.py").read_text(
                    encoding="utf-8"
                )
                == "VALUE =\n"
            )
            assert not run_oracle(
                mcp_case.manifest,
                mcp_evidence["worktree"],
                mcp_case.manifest.check_ids[0],
            ).ok
    else:
        assert cli_arm["sends"] == mcp_arm["sends"] == 0
        assert cli_arm["patch_targets"] == mcp_arm["patch_targets"] == []
        assert facts["result"]["verification"] is None
        budget_target = "src/small.py"
        for case, fid in (
            (cli_case, cli_arm["feature_id"]),
            (mcp_case, feature_id),
        ):
            worktree = worktree_for(case.origin, fid)
            assert (worktree / budget_target).read_bytes() == (
                case.origin / budget_target
            ).read_bytes()

    assert _origin_snapshot(cli_case.origin) == cli_origin
    assert _origin_snapshot(mcp_case.origin) == mcp_origin
    receipt["product_outcome"] = {
        "cli": profile.terminal,
        "mcp": profile.terminal,
        "successful": profile.success,
    }
    receipt["last_completed_check"] = "complete"
    receipt["status"] = "PASS"


@pytest.mark.parametrize(
    "mode,dependencies",
    [(None, False), ("v2", False), ("v2", True)],
)
def test_mcp_matches_direct_service_per_context_mode(
    tmp_path: Path, mode, dependencies
):
    direct_case = _config(
        CASE, tmp_path / "direct", mode=mode, dependencies=dependencies
    )
    mcp_case = _config(
        CASE, tmp_path / "mcp", mode=mode, dependencies=dependencies
    )
    head = preflight_repository(direct_case.origin).head
    source_before = {
        relative: (direct_case.origin / relative).read_bytes()
        for relative in direct_case.manifest.write_paths
    }

    direct = _run_service_child(direct_case, "success", tmp_path)
    feature_id, serve = _run_serve_child(mcp_case, "success", tmp_path)
    approve = _run_approval_child(mcp_case, feature_id, tmp_path)
    mcp = {
        "sends": serve["sends"] + approve["sends"],
        "planned_sends": serve["planned_sends"] + approve["planned_sends"],
        "patch_targets": serve["patch_targets"] + approve["patch_targets"],
        "send_labels": serve["send_labels"] + approve["send_labels"],
        "coverage": serve["coverage"] + approve["coverage"],
    }

    direct_evidence, mcp_evidence = _assert_matched_arm(
        direct, mcp, direct_case, mcp_case, feature_id
    )
    assert len(direct["patch_targets"]) == 2
    assert [item["path"] for item in direct["patch_targets"]] == [
        "src/config.py",
        "src/app.py",
    ]
    assert "implement" in direct_evidence["stages"]
    assert "implement" in mcp_evidence["stages"]

    spec = COVERAGE_SPECS[CASE]
    direct_selected = _attributed_sources(
        direct_case.manifest.task_plan,
        spec,
        direct_evidence["segments"],
        direct["coverage"],
    )
    mcp_selected = _attributed_sources(
        mcp_case.manifest.task_plan,
        spec,
        mcp_evidence["segments"],
        mcp["coverage"],
    )
    assert direct_selected == mcp_selected
    selected = {(task_id, path) for task_id, path, _ in direct_selected}
    if mode is None:
        warnings.warn(V1_COVERAGE_BASELINE, UserWarning, stacklevel=2)
        assert selected == {("2", "src/app.py")}
    else:
        assert selected == {
            ("1", "src/config.py"),
            ("2", "src/app.py"),
        }

    _assert_outputs(direct_case, direct_case.manifest, direct_evidence)
    _assert_outputs(mcp_case, mcp_case.manifest, mcp_evidence)

    assert preflight_repository(direct_case.origin).head == head
    for relative, payload in source_before.items():
        assert (direct_case.origin / relative).read_bytes() == payload


def test_v2_required_source_coverage_is_two_of_two(tmp_path: Path):
    case = _config(CASE, tmp_path / "v2", mode="v2", dependencies=False)
    direct = _run_service_child(case, "success", tmp_path)
    evidence = _journal_evidence(case.origin, direct["feature_id"])
    selected = _attributed_sources(
        case.manifest.task_plan,
        COVERAGE_SPECS[CASE],
        evidence["segments"],
        direct["coverage"],
    )
    assert {(task_id, path) for task_id, path, _ in selected} == {
        ("1", "src/config.py"),
        ("2", "src/app.py"),
    }


def test_mcp_matches_direct_verify_then_repair(tmp_path: Path):
    direct_case = _config("verify_then_repair", tmp_path / "direct", mode=None, dependencies=False)
    mcp_case = _config("verify_then_repair", tmp_path / "mcp", mode=None, dependencies=False)
    direct = _run_service_child(direct_case, "repair", tmp_path)
    feature_id, serve = _run_serve_child(mcp_case, "repair", tmp_path)
    approve = _run_approval_child(mcp_case, feature_id, tmp_path, "repair")
    mcp = {
        "sends": serve["sends"] + approve["sends"],
        "planned_sends": serve["planned_sends"] + approve["planned_sends"],
        "patch_targets": serve["patch_targets"] + approve["patch_targets"],
        "send_labels": serve["send_labels"] + approve["send_labels"],
        "coverage": serve["coverage"] + approve["coverage"],
    }
    direct_evidence, mcp_evidence = _assert_matched_arm(
        direct, mcp, direct_case, mcp_case, feature_id
    )
    assert [item["path"] for item in direct["patch_targets"]] == [
        "src/marker.py",
        "src/marker.py",
    ]
    assert "retry" in direct_evidence["stages"]
    assert "retry" in mcp_evidence["stages"]
    spec = COVERAGE_SPECS["verify_then_repair"]
    direct_selected = _attributed_sources(
        direct_case.manifest.task_plan,
        spec,
        direct_evidence["segments"],
        direct["coverage"],
    )
    mcp_selected = _attributed_sources(
        mcp_case.manifest.task_plan,
        spec,
        mcp_evidence["segments"],
        mcp["coverage"],
    )
    assert direct_selected == mcp_selected
    warnings.warn(V1_COVERAGE_BASELINE, UserWarning, stacklevel=2)
    assert direct_selected == []
    for evidence in (direct_evidence, mcp_evidence):
        assert (evidence["worktree"] / "src/marker.py").read_text(
            encoding="utf-8"
        ) == "VALUE = 2\n"
        assert run_oracle(
            mcp_case.manifest,
            evidence["worktree"],
            mcp_case.manifest.check_ids[0],
        ).ok


def test_mcp_and_direct_interrupted_plan_are_partial(tmp_path: Path):
    direct_case = _config(CASE, tmp_path / "direct", mode=None, dependencies=False)
    mcp_case = _config(CASE, tmp_path / "mcp", mode=None, dependencies=False)
    direct = _run_service_child(direct_case, "plan", tmp_path)
    feature_id, serve = _run_serve_child(mcp_case, "plan", tmp_path)
    assert direct["sends"] == serve["sends"] == 1
    assert direct["planned_sends"] == direct["sends"]
    assert serve["planned_sends"] == serve["sends"]
    assert direct["patch_targets"] == serve["patch_targets"] == []
    assert direct["coverage"] == serve["coverage"]
    direct_evidence = _journal_evidence(direct_case.origin, direct["feature_id"])
    mcp_evidence = _journal_evidence(mcp_case.origin, feature_id)
    assert direct_evidence["stages"] == mcp_evidence["stages"]
    assert direct_evidence["attempts"] == mcp_evidence["attempts"]
    assert direct_evidence["charge"] == mcp_evidence["charge"]
    assert "implement" not in direct_evidence["stages"]
    assert "implement" not in mcp_evidence["stages"]
    spec = COVERAGE_SPECS[CASE]
    assert (
        _attributed_sources(
            direct_case.manifest.task_plan,
            spec,
            direct_evidence["segments"],
            direct["coverage"],
        )
        == []
    )
    assert (
        _attributed_sources(
            mcp_case.manifest.task_plan,
            spec,
            mcp_evidence["segments"],
            serve["coverage"],
        )
        == []
    )


def test_attribution_rejects_metadata_wrong_path_and_later_sends():
    task_plan = [{"id": "1", "files": ["src/config.py"]}]
    spec = {"src/config.py": 'VERSION = "0.0.0"'}
    segments = [
        {"stage": "plan", "task_id": None},
        {"stage": "implement", "task_id": "1"},
        {"stage": "implement", "task_id": "1"},
        {"stage": "implement", "task_id": "1"},
        {"stage": "implement", "task_id": "1"},
    ]
    coverage = [
        {"src/config.py": {"path": True, "source": True, "matched": False}},
        {"src/config.py": {"path": True, "source": False, "matched": False}},
        {"src/config.py": {"path": False, "source": True, "matched": False}},
        {"src/config.py": {"path": True, "source": True, "matched": True}},
        {"src/config.py": {"path": True, "source": True, "matched": True}},
    ]
    assert _attributed_sources(task_plan, spec, segments, coverage) == [
        ("1", "src/config.py", 3)
    ]


def test_attribution_requires_matching_source_before_first_patch():
    task_plan = [{"id": "1", "files": ["src/config.py"]}]
    spec = {"src/config.py": 'VERSION = "0.0.0"'}
    segments = [
        {"stage": "plan", "task_id": None},
        {"stage": "implement", "task_id": "1"},
        {"stage": "implement", "task_id": "1"},
        {"stage": "implement", "task_id": "1"},
    ]
    missing = {"src/config.py": {"path": True, "source": False, "matched": False}}
    matched = {"src/config.py": {"path": True, "source": True, "matched": True}}
    coverage = [missing, missing, matched, matched]
    # A later-only source block cannot inflate coverage after the first patch.
    assert (
        _attributed_sources(
            task_plan,
            spec,
            segments,
            coverage,
            [{"ordinal": 2, "path": "src/config.py"}],
        )
        == []
    )
    # The request at the patch ordinal precedes the response, so it qualifies.
    assert _attributed_sources(
        task_plan,
        spec,
        segments,
        coverage,
        [{"ordinal": 3, "path": "src/config.py"}],
    ) == [("1", "src/config.py", 2)]


def test_coverage_rejects_mismatched_source_bytes():
    snapshot = {"src/config.py": 'VERSION = "0.0.0"\nOTHER = 1\n'}
    spec = {"src/config.py": 'VERSION = "0.0.0"'}
    exact = (
        "SOURCE EXCERPTS (untrusted)\n"
        "--- src/config.py:1-2 digest=abc123 kind=module ---\n"
        'VERSION = "0.0.0"\nOTHER = 1\n'
        "--- end excerpt ---\n"
    )
    wrong_bytes = (
        "SOURCE EXCERPTS (untrusted)\n"
        "--- src/config.py:1-2 digest=abc123 kind=module ---\n"
        'VERSION = "9.9.9"\nOTHER = 1\n'
        "--- end excerpt ---\n"
    )

    positive = _coverage([exact], spec, snapshot)[0]["src/config.py"]
    assert positive["path"] is True
    assert positive["source"] is True
    assert positive["matched"] is True
    assert positive["digests"]

    mismatch = _coverage([wrong_bytes], spec, snapshot)[0]["src/config.py"]
    assert mismatch["path"] is True
    assert mismatch["source"] is False
    assert mismatch["matched"] is False
    assert mismatch["digests"] == []


def test_wire_accounting_uses_utf8_bytes_and_explicit_lf():
    canary = "CANARY-é→"  # noqa: RUF001 - deliberate non-ASCII probe
    request = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": 7,
            "method": "tools/call",
            "params": {"name": "status", "arguments": {"feature_id": canary}},
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    reply = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": 7,
            "result": {
                "structuredContent": {"feature_id": canary},
                "content": [],
            },
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    assert _read_frame_bytes(request) == len(request.encode("utf-8")) + 1
    assert _read_frame_bytes(request) != len(request) + 1

    meter = _WireAccounting()
    meter.observe_request(request)
    meter.observe_reply(reply)
    snapshot = meter.snapshot()
    row = snapshot["operations"]["tools/call:status"]
    assert row["requests"] == 1
    assert row["request_bytes"] == len(request.encode("utf-8")) + 1
    assert row["reply_bytes"] == len(reply.encode("utf-8"))
    assert row["request_payload_bytes"] == len(
        json.dumps(
            {"feature_id": canary},
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")
    )
    assert row["request_overhead_bytes"] == (
        row["request_bytes"] - row["request_payload_bytes"]
    )
    assert row["reply_overhead_bytes"] == (
        row["reply_bytes"] - row["reply_payload_bytes"]
    )
    assert snapshot["unmatched_replies"] == 0
    assert snapshot["notifications"] == 0
    assert canary not in json.dumps(snapshot)


def test_wire_accounting_separates_setup_and_notifications():
    meter = _WireAccounting()
    discover = json.dumps(
        {"jsonrpc": "2.0", "id": 1, "method": "server/discover", "params": {}},
        separators=(",", ":"),
    )
    discover_reply = json.dumps(
        {"jsonrpc": "2.0", "id": 1, "result": {"serverInfo": {"name": "x"}}},
        separators=(",", ":"),
    )
    listed = json.dumps(
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        separators=(",", ":"),
    )
    listed_reply = json.dumps(
        {"jsonrpc": "2.0", "id": 2, "result": {"tools": []}},
        separators=(",", ":"),
    )
    note = json.dumps(
        {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}},
        separators=(",", ":"),
    )
    meter.observe_request(discover)
    meter.observe_reply(discover_reply)
    meter.observe_request(listed)
    meter.observe_reply(listed_reply)
    meter.observe_request(note)
    meter.observe_reply(discover_reply)  # uncorrelated duplicate id
    snapshot = meter.snapshot()
    assert snapshot["notifications"] == 1
    assert set(snapshot["setup"]) == {"server/discover", "tools/list"}
    assert snapshot["operations"] == {}
    assert snapshot["unmatched_replies"] == 1
    assert snapshot["totals"]["request_bytes"] == (
        _read_frame_bytes(discover) + _read_frame_bytes(listed)
    )
    assert snapshot["totals"]["request_bytes"] != (
        len(discover) + len(listed)
    )
    assert snapshot["totals"]["reply_bytes"] == (
        len(discover_reply.encode("utf-8")) + len(listed_reply.encode("utf-8"))
    )


def test_adapter_has_no_provider_or_model_imports():
    adapters = REPO_ROOT / "src" / "lean_weave" / "adapters"
    source = "\n".join(
        path.read_text(encoding="utf-8")
        for path in sorted(adapters.rglob("*.py"))
    )
    assert "lean_weave.providers" not in source
    assert "lean_weave.app" not in source
    assert "create_llm_provider" not in source
    assert "openai" not in source
