"""Direct-service vs MCP/terminal parity over installed offline fixtures."""

from __future__ import annotations

import contextlib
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
from pathlib import Path

import anyio
import pytest
from mcp.client import Client
from mcp.client.stdio import StdioServerParameters

from benchmarks.fixtures import intended_edit_files, run_oracle
from benchmarks.offline import journal_for, prepare_case, worktree_for
from lean_weave.worktree.git import preflight_repository
from tests.adapters.mcp._parity_child import _coverage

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


def _config(case_id: str, root: Path, *, mode: str | None, dependencies: bool):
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
    return prepare_case(case_id, root, context_mode=mode, context_extra=extra)


def _env(case, mode: str, script_kind: str, evidence: Path, feature_id: str = ""):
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
    return env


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


def _run_serve_child(case, script_kind: str, tmp_path: Path):
    evidence = tmp_path / f"{case.origin.parent.name}-serve.fifo"
    captured, reader = _start_evidence(evidence)
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(CHILD)],
        env=_env(case, "serve", script_kind, evidence),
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
            feature_id = started.structured_content["feature"]["feature_id"]
            assert (
                started.structured_content["feature"]["reason"]
                == "review_pending"
            )
            status = await client.call_tool(
                "status", {"feature_id": feature_id}
            )
            assert status.is_error is False
            approval = await client.call_tool(
                "approval_status", {"feature_id": feature_id}
            )
            assert approval.is_error is False
            assert approval.structured_content["reason"] == "review_pending"
            return feature_id

    feature_id = anyio.run(scenario)
    reader.join(timeout=30)
    assert not reader.is_alive()
    serve = json.loads(captured["data"])
    assert serve["sends"] == 1, serve
    return feature_id, serve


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
    case, feature_id: str, tmp_path: Path, script_kind: str = "success"
) -> dict:
    evidence = tmp_path / f"{case.origin.parent.name}-approve.fifo"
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
    reader.join(timeout=30)
    assert not reader.is_alive()
    return json.loads(captured["data"])


def _journal_evidence(origin: Path, feature_id: str) -> dict:
    worktree = worktree_for(origin, feature_id)
    snapshot = journal_for(worktree).reporting_snapshot(feature_id)
    assert snapshot.available is True
    assert snapshot.unresolved_charge == 0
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
        "attempts_match_segments": len(segments) == len(snapshot.attempts),
        "prompt": sum(
            (attempt.counters.input_tokens or 0) for attempt in snapshot.attempts
        ),
        "completion": sum(
            (attempt.counters.output_tokens or 0) for attempt in snapshot.attempts
        ),
        "reasoning": sum(
            (attempt.counters.reasoning_tokens or 0) for attempt in snapshot.attempts
        ),
        "charge": snapshot.budget_charge,
        "estimated": sum(
            (attempt.estimated_input_tokens or 0) for attempt in snapshot.attempts
        ),
        "attempts": len(snapshot.attempts),
    }


def _attributed_sources(
    task_plan, coverage_spec, segments, coverage
):
    """First implement send per task that carries both path and source.

    The journal segments and transport sends are ordinal-aligned. A send with
    only the path (metadata-only), or only the source under another path, does
    not count. Earlier non-matching sends are ignored; later duplicates never
    replace the first match.
    """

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
                if entry.get("path") and entry.get("source") and entry.get("matched"):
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
    for evidence in (
        _journal_evidence(direct_case.origin, direct["feature_id"]),
        _journal_evidence(mcp_case.origin, feature_id),
    ):
        assert evidence["stages"], evidence
        assert evidence["attempts"] > 0
        assert evidence["attempts_match_segments"] is True
        assert sum(evidence["stage_sends"].values()) == evidence["attempts"]
        assert evidence["prompt"] >= 0
        assert evidence["completion"] >= 0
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
    ):
        assert direct_evidence[key] == mcp_evidence[key], key
    return direct_evidence, mcp_evidence


def _assert_outputs(case, manifest, evidence):
    worktree = evidence["worktree"]
    assert run_oracle(manifest, worktree, manifest.check_ids[0]).ok
    for relative, expected in intended_edit_files(manifest.id).items():
        assert (worktree / relative).read_text(encoding="utf-8") == expected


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
