"""Cross-layer retry, budget, cancel, and recovery evidence through the public CLI."""

from __future__ import annotations

import json
import os
import select
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
import yaml

import lean_weave.workflow.tools as tools_module
from benchmarks.fixtures import intended_edit_files, load_manifest, run_oracle
from benchmarks.offline import (
    ContentShadow,
    ScriptedTransport,
    approval_token,
    assert_shared_journal,
    bind_feature_session,
    capture_orchestrators,
    chat_completion,
    final_completion,
    install_gateway_transport,
    invoke_cli,
    journal_for,
    out_of_policy_plan_script,
    parse_view,
    plan_completion,
    prepare_case,
    review_plan_only_script,
    success_script,
    tool_completion,
    worktree_for,
    write_operator_config,
)
from lean_weave.errors import StateError
from lean_weave.integration import FeatureService, ServiceError, WorkspaceScope
from lean_weave.providers.mock import MockLLMProvider
from lean_weave.workflow.context_lifecycle import WorkflowContextAdapter
from lean_weave.workflow.state import EffectKind, JsonCheckpointStore
from lean_weave.worktree.git import preflight_repository
from lean_weave.worktree.registry import feature_routing_path, list_routing_ids, routing_root


def _broken_marker() -> str:
    return "VALUE =\n"


def _fixed_marker() -> str:
    return "VALUE = 2\n"


def test_repair_after_recognized_diagnostic_then_pass(tmp_path: Path, monkeypatch):
    case = prepare_case("verify_then_repair", tmp_path)
    shadow = case.shadow
    transport = ScriptedTransport(
        [
            plan_completion(case.manifest),
            tool_completion(shadow, "src/marker.py", _broken_marker(), call_id="c1"),
            final_completion("broke"),
            tool_completion(shadow, "src/marker.py", _fixed_marker(), call_id="c2"),
            final_completion("repaired"),
        ]
    )
    install_gateway_transport(monkeypatch, transport)
    bind_feature_session(monkeypatch, case.origin)

    result = invoke_cli(
        "--config",
        str(case.config_path),
        "feature",
        case.manifest.request,
        "--auto",
    )
    assert result.exit_code == 0, result.stdout + result.stderr
    view = parse_view(result.stdout)
    assert view["status"] == "success"
    worktree = worktree_for(case.origin, view["feature_id"])
    assert (worktree / "src" / "marker.py").read_text(encoding="utf-8") == _fixed_marker()
    assert run_oracle(case.manifest, worktree, "assert_marker").ok
    # plan + bad implement(tool,final) + retry(tool,final) = 5 sends; verify is local
    assert transport.send_count == 5


def test_generic_check_failure_does_not_retry(tmp_path: Path, monkeypatch):
    case = prepare_case("bug_fix", tmp_path)
    generic = tmp_path / "generic_fail.py"
    generic.write_text(
        "import sys\nprint('boom')\nraise SystemExit(1)\n",
        encoding="utf-8",
    )
    # Rewrite operator config with a non-attributable failing check.
    manifest = load_manifest("bug_fix")
    config = write_operator_config(tmp_path / "generic.yaml", manifest)
    payload = yaml.safe_load(config.read_text(encoding="utf-8"))
    payload["tools"]["checks"] = [
        {
            "id": "assert_add",
            "executable": sys.executable,
            "argv": [sys.executable, str(generic)],
            "timeout_s": 5,
            "output_bytes_max": 65536,
            "runs_workspace_code": False,
        }
    ]
    config.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")

    shadow = ContentShadow.from_tree(case.origin)
    # Apply a "successful" edit so the model thinks it is done; check still fails generically.
    transport = ScriptedTransport(
        [
            plan_completion(manifest),
            tool_completion(
                shadow,
                "src/calc.py",
                intended_edit_files("bug_fix")["src/calc.py"],
            ),
            final_completion("done"),
            # No retry responses — a retry would exhaust the script.
        ]
    )
    install_gateway_transport(monkeypatch, transport)
    bind_feature_session(monkeypatch, case.origin)
    result = invoke_cli(
        "--config",
        str(config),
        "feature",
        manifest.request,
        "--auto",
    )
    assert result.exit_code == 0, result.stdout + result.stderr
    view = parse_view(result.stdout)
    assert view["status"] == "failed"
    assert view["reason"] in {"verification_failed", "ambiguous_diagnostics"}
    assert transport.send_count == 3


def test_retry_limit_zero_and_exhausted(tmp_path: Path, monkeypatch):
    case = prepare_case(
        "verify_then_repair",
        tmp_path / "zero",
        extra_workflow={"max_retries": 0},
    )
    shadow = case.shadow
    transport = ScriptedTransport(
        [
            plan_completion(case.manifest),
            tool_completion(shadow, "src/marker.py", _broken_marker()),
            final_completion("broke"),
        ]
    )
    install_gateway_transport(monkeypatch, transport)
    bind_feature_session(monkeypatch, case.origin)
    zero = invoke_cli(
        "--config",
        str(case.config_path),
        "feature",
        case.manifest.request,
        "--auto",
    )
    assert zero.exit_code == 0, zero.stdout + zero.stderr
    assert parse_view(zero.stdout)["reason"] == "retry_exhausted"

    case2 = prepare_case(
        "verify_then_repair",
        tmp_path / "one",
        extra_workflow={"max_retries": 1},
    )
    shadow2 = case2.shadow
    transport2 = ScriptedTransport(
        [
            plan_completion(case2.manifest),
            tool_completion(shadow2, "src/marker.py", _broken_marker(), call_id="c1"),
            final_completion("broke"),
            final_completion("still broken"),  # retry without a fixing patch
        ]
    )
    install_gateway_transport(monkeypatch, transport2)
    bind_feature_session(monkeypatch, case2.origin)
    exhausted = invoke_cli(
        "--config",
        str(case2.config_path),
        "feature",
        case2.manifest.request,
        "--auto",
    )
    assert exhausted.exit_code == 0, exhausted.stdout + exhausted.stderr
    view = parse_view(exhausted.stdout)
    assert view["status"] == "failed"
    assert view["reason"] == "retry_exhausted"


def test_budget_exhaustion_before_dispatch_and_across_resume(tmp_path: Path, monkeypatch):
    case = prepare_case(
        "budget_exhaustion",
        tmp_path,
        extra_workflow={"max_task_tokens": 1, "feature_token_budget": 1},
    )
    transport = ScriptedTransport([plan_completion(case.manifest)])
    install_gateway_transport(monkeypatch, transport)
    bind_feature_session(monkeypatch, case.origin)
    result = invoke_cli(
        "--config",
        str(case.config_path),
        "feature",
        case.manifest.request,
        "--auto",
    )
    assert result.exit_code == 0, result.stdout + result.stderr
    view = parse_view(result.stdout)
    assert view["status"] == "budget_exhausted"
    # Plan may be denied before any send when reservation cannot fit.
    feature_id = view["feature_id"]
    worktree = worktree_for(case.origin, feature_id)
    assert (worktree / "src" / "small.py").read_text(encoding="utf-8") == (
        case.origin / "src" / "small.py"
    ).read_text(encoding="utf-8")

    resumed = invoke_cli("--config", str(case.config_path), "resume", feature_id)
    assert resumed.exit_code == 0, resumed.stdout + resumed.stderr
    assert parse_view(resumed.stdout)["status"] == "budget_exhausted"
    assert transport.send_count <= 1


def test_context_insufficient_plan_rejection_no_widen(tmp_path: Path, monkeypatch):
    case = prepare_case("insufficient_context", tmp_path)
    transport = ScriptedTransport(out_of_policy_plan_script(case.manifest))
    install_gateway_transport(monkeypatch, transport)
    bind_feature_session(monkeypatch, case.origin)
    result = invoke_cli(
        "--config",
        str(case.config_path),
        "feature",
        case.manifest.request,
        "--auto",
    )
    view = parse_view(result.stdout)
    assert view["status"] == "failed"
    worktree = worktree_for(case.origin, view["feature_id"])
    assert (worktree / "private" / "needed.py").read_text(encoding="utf-8") == (
        case.origin / "private" / "needed.py"
    ).read_text(encoding="utf-8")
    assert 'FLAG = "unset"' in (worktree / "src" / "visible.py").read_text(encoding="utf-8")


def test_resume_retains_spend_after_provider_interrupt(tmp_path: Path, monkeypatch):
    case = prepare_case("bug_fix", tmp_path)
    shadow = case.shadow

    # Plan succeeds, implement fails once, resume patches.
    class FlakyTransport(ScriptedTransport):
        def handler(self, request):
            if len(self.requests) == 1:
                # Second logical call: fail closed at HTTP layer.
                body = __import__("json").loads(request.content.decode("utf-8"))
                self.requests.append(body)
                return __import__("httpx2").Response(
                    500, json={"error": {"message": "transient"}}
                )
            return super().handler(request)

    steps = [
        plan_completion(case.manifest),
        # placeholder never used due to 500 on second send
        final_completion("unused"),
    ]
    transport = FlakyTransport(steps)
    providers = install_gateway_transport(monkeypatch, transport)
    orchestrators = capture_orchestrators(monkeypatch)
    bind_feature_session(monkeypatch, case.origin)
    started = invoke_cli(
        "--config",
        str(case.config_path),
        "feature",
        case.manifest.request,
        "--auto",
    )
    assert started.exit_code == 0, started.stdout + started.stderr
    view = parse_view(started.stdout)
    assert view["status"] in {"interrupted", "failed"}
    feature_id = view["feature_id"]
    worktree = worktree_for(case.origin, feature_id)
    live = assert_shared_journal(providers, orchestrators)
    spent_before = live.spent(feature_id)
    assert spent_before > 0

    resume_shadow = ContentShadow.from_tree(worktree)
    resume_transport = ScriptedTransport(
        [
            tool_completion(
                resume_shadow,
                "src/calc.py",
                intended_edit_files("bug_fix")["src/calc.py"],
            ),
            final_completion("done"),
        ]
    )
    install_gateway_transport(monkeypatch, resume_transport)
    resumed = invoke_cli("--config", str(case.config_path), "resume", feature_id)
    assert resumed.exit_code == 0, resumed.stdout + resumed.stderr
    assert parse_view(resumed.stdout)["status"] == "success"
    reopened = journal_for(worktree)
    assert reopened.spent(feature_id) >= spent_before


def test_committed_unconfirmed_requires_manual_inspection(tmp_path: Path, monkeypatch):
    case = prepare_case("bug_fix", tmp_path)
    shadow = case.shadow

    transport = ScriptedTransport(
        [
            plan_completion(case.manifest),
            tool_completion(
                shadow,
                "src/calc.py",
                intended_edit_files("bug_fix")["src/calc.py"],
            ),
        ]
    )
    original = tools_module.apply_patch

    def unconfirmed(approval, request):
        result = original(approval, request)
        if hasattr(result, "durability"):
            return result.model_copy(update={"durability": "unconfirmed"})
        return result

    monkeypatch.setattr(tools_module, "apply_patch", unconfirmed)
    install_gateway_transport(monkeypatch, transport)
    bind_feature_session(monkeypatch, case.origin)
    started = invoke_cli(
        "--config",
        str(case.config_path),
        "feature",
        case.manifest.request,
        "--auto",
    )
    assert started.exit_code == 0, started.stdout + started.stderr
    view = parse_view(started.stdout)
    assert view["status"] == "interrupted"
    assert "unconfirmed" in view["reason"] or "unresolved" in view.get("reason", "")
    feature_id = view["feature_id"]
    worktree = worktree_for(case.origin, feature_id)
    assert "return a + b" in (worktree / "src" / "calc.py").read_text(encoding="utf-8")

    resume_transport = ScriptedTransport([])
    install_gateway_transport(monkeypatch, resume_transport)
    again = invoke_cli("--config", str(case.config_path), "resume", feature_id)
    assert again.exit_code == 0, again.stdout + again.stderr
    again_view = parse_view(again.stdout)
    assert again_view["status"] in {"interrupted", "failed"}
    assert resume_transport.send_count == 0
    assert "return a + b" in (worktree / "src" / "calc.py").read_text(encoding="utf-8")


@pytest.mark.parametrize("context_mode", ["v1", "v2"])
def test_post_edit_failure_blocks_cli_to_service_recovery(
    tmp_path: Path, monkeypatch, context_mode: str
):
    case = prepare_case(
        "multi_file_feature", tmp_path / context_mode, context_mode=context_mode
    )
    script = success_script(case.manifest, case.shadow)
    expected_spend = sum(int(step["usage"]["total_tokens"]) for step in script[:2])
    first_path = case.manifest.task_plan[0]["files"][0]
    expected_first = intended_edit_files(case.manifest.id)[first_path]
    baseline = {
        path: (case.origin / path).read_bytes()
        for path in case.manifest.write_paths
        if path != first_path
    }
    transport = ScriptedTransport(script)
    install_gateway_transport(monkeypatch, transport)
    bind_feature_session(monkeypatch, case.origin)
    fired = {"value": False}

    if context_mode == "v1":
        original_save = JsonCheckpointStore.save_checkpoint

        def save(self, state, control):
            applied = control.applied_effect
            if (
                not fired["value"]
                and applied is not None
                and applied.confirmed
                and applied.kind is EffectKind.PATCH
                and control.pending_effect is None
            ):
                fired["value"] = True
                raise StateError("injected post-edit confirmation fault")
            return original_save(self, state, control)

        monkeypatch.setattr(JsonCheckpointStore, "save_checkpoint", save)
    else:
        original_note = WorkflowContextAdapter.note_patch

        def note_patch(self, paths, revision=None):
            if not fired["value"]:
                fired["value"] = True
                raise StateError("injected post-edit context fault")
            return original_note(self, paths, revision)

        monkeypatch.setattr(WorkflowContextAdapter, "note_patch", note_patch)

    started = invoke_cli(
        "--config",
        str(case.config_path),
        "feature",
        case.manifest.request,
        "--auto",
    )
    assert started.exit_code == 0, started.stdout + started.stderr
    view = parse_view(started.stdout)
    assert view["status"] == "interrupted"
    assert fired["value"] is True
    # Plan and the first patch turn only. The spare final response stays unused.
    assert transport.send_count == 2

    feature_id = view["feature_id"]
    worktree = worktree_for(case.origin, feature_id)
    assert (worktree / first_path).read_text(encoding="utf-8") == expected_first
    for path, payload in baseline.items():
        assert (worktree / path).read_bytes() == payload

    journal = journal_for(worktree)
    snapshot = journal.reporting_snapshot(feature_id)
    assert snapshot.available is True
    assert len(snapshot.attempts) == 2
    assert snapshot.unresolved_charge == 0
    assert journal.spent(feature_id) == expected_spend
    journal_path = worktree / ".lean-weave" / "metrics" / "llm-usage.jsonl"
    journal_bytes = journal_path.read_bytes()
    fixture_bytes = {
        path: (worktree / path).read_bytes() for path in case.manifest.write_paths
    }

    service = FeatureService(
        WorkspaceScope(case.origin, frozenset({"read", "resume"}))
    )
    status = service.status({"feature_id": feature_id})
    assert (status.status, status.reason, status.next_action) == (
        "interrupted",
        "inspection_required",
        "inspect",
    )
    result = service.result({"feature_id": feature_id})
    assert (result.feature.status, result.feature.reason, result.feature.next_action) == (
        "interrupted",
        "inspection_required",
        "inspect",
    )
    assert result.verification is None
    resumed_status = service.resume({"feature_id": feature_id})
    assert (
        resumed_status.status,
        resumed_status.reason,
        resumed_status.next_action,
    ) == ("interrupted", "inspection_required", "inspect")
    assert transport.send_count == 2

    resume_transport = ScriptedTransport([])
    install_gateway_transport(monkeypatch, resume_transport)
    resumed = invoke_cli("--config", str(case.config_path), "resume", feature_id)
    assert resumed.exit_code == 0, resumed.stdout + resumed.stderr
    resumed_view = parse_view(resumed.stdout)
    assert resumed_view["status"] in {"interrupted", "failed"}
    assert resumed_view["reason"] in {
        "unresolved_effect",
        "manual_inspection",
        "inspection_required",
    }
    assert resume_transport.send_count == 0
    assert journal_path.read_bytes() == journal_bytes
    assert {
        path: (worktree / path).read_bytes() for path in case.manifest.write_paths
    } == fixture_bytes


def test_idle_cancel_and_active_cooperative_cancel(tmp_path: Path, monkeypatch):
    case = prepare_case("single_file_feature", tmp_path)

    transport = ScriptedTransport(review_plan_only_script(case.manifest))
    install_gateway_transport(monkeypatch, transport)
    bind_feature_session(monkeypatch, case.origin)
    paused = invoke_cli(
        "--config",
        str(case.config_path),
        "feature",
        case.manifest.request,
        "--review",
    )
    feature_id = parse_view(paused.stdout)["feature_id"]
    cancelled = invoke_cli("cancel", feature_id)
    assert cancelled.exit_code == 0, cancelled.stdout + cancelled.stderr
    assert parse_view(cancelled.stdout)["status"] == "cancelled"
    terminal = invoke_cli("resume", feature_id)
    assert parse_view(terminal.stdout)["status"] == "cancelled"

    # Active cooperative cancel: block inside implement, cancel from another thread.
    case2 = prepare_case("bug_fix", tmp_path / "active")
    entered = threading.Event()
    release = threading.Event()
    shadow = case2.shadow

    def blocking_tool(body):
        del body
        entered.set()
        assert release.wait(timeout=5)
        return tool_completion(
            shadow,
            "src/calc.py",
            intended_edit_files("bug_fix")["src/calc.py"],
        )

    active_transport = ScriptedTransport(
        [plan_completion(case2.manifest), blocking_tool, final_completion("done")]
    )
    install_gateway_transport(monkeypatch, active_transport)
    bind_feature_session(monkeypatch, case2.origin)
    outcome: dict[str, object] = {}

    def run_feature():
        outcome["result"] = invoke_cli(
            "--config",
            str(case2.config_path),
            "feature",
            case2.manifest.request,
            "--auto",
        )

    worker = threading.Thread(target=run_feature, daemon=True)
    worker.start()
    assert entered.wait(timeout=5)

    identity = preflight_repository(case2.origin)
    features_dir = routing_root(identity.common_dir) / "features"
    feature_ids = sorted(path.stem for path in features_dir.glob("*.json"))
    assert feature_ids, list(features_dir.iterdir()) if features_dir.exists() else features_dir
    active_id = feature_ids[-1]
    assert feature_routing_path(identity.common_dir, active_id).is_file()
    cancel_view = invoke_cli("cancel", active_id)
    assert cancel_view.exit_code == 0, cancel_view.stdout + cancel_view.stderr
    release.set()
    worker.join(timeout=10)
    assert not worker.is_alive()
    result = outcome["result"]
    assert result.exit_code == 0, result.stdout + result.stderr
    status = parse_view(result.stdout)["status"]
    # Cancel wins when honored before further effects; otherwise the scripted
    # patch may still finish after the marker is observed on a later round.
    assert status in {"cancelled", "success"}


def test_cleanup_refuses_edited_worktree(tmp_path: Path, monkeypatch):
    case = prepare_case("bug_fix", tmp_path)
    transport = ScriptedTransport(success_script(case.manifest, case.shadow))
    install_gateway_transport(monkeypatch, transport)
    bind_feature_session(monkeypatch, case.origin)
    done = invoke_cli(
        "--config",
        str(case.config_path),
        "feature",
        case.manifest.request,
        "--auto",
    )
    feature_id = parse_view(done.stdout)["feature_id"]
    worktree = worktree_for(case.origin, feature_id)
    before = (worktree / "src" / "calc.py").read_bytes()
    cleaned = invoke_cli("worktree", "cleanup", feature_id, "--confirm")
    assert cleaned.exit_code != 0
    assert "cleanup_dirty" in cleaned.stdout + cleaned.stderr or cleaned.exit_code == 1
    assert (worktree / "src" / "calc.py").read_bytes() == before


def test_terminal_resume_is_idempotent(tmp_path: Path, monkeypatch):
    case = prepare_case("bug_fix", tmp_path)
    transport = ScriptedTransport(success_script(case.manifest, case.shadow))
    install_gateway_transport(monkeypatch, transport)
    bind_feature_session(monkeypatch, case.origin)
    first = invoke_cli(
        "--config",
        str(case.config_path),
        "feature",
        case.manifest.request,
        "--auto",
    )
    feature_id = parse_view(first.stdout)["feature_id"]
    worktree = worktree_for(case.origin, feature_id)
    journal_bytes = journal_for(worktree).journal_path.read_bytes()
    empty = ScriptedTransport([])
    install_gateway_transport(monkeypatch, empty)
    second = invoke_cli("resume", feature_id)
    third = invoke_cli("resume", feature_id)
    assert parse_view(second.stdout)["status"] == "success"
    assert parse_view(third.stdout)["status"] == "success"
    assert empty.send_count == 0
    assert journal_for(worktree).journal_path.read_bytes() == journal_bytes


@pytest.mark.parametrize("context_mode", [None, "v2"])
def test_start_refuses_sensitive_request_before_allocation(
    tmp_path: Path, monkeypatch, context_mode: str | None
):
    case = prepare_case(
        "bug_fix", tmp_path / (context_mode or "v1"), context_mode=context_mode
    )
    transport = ScriptedTransport([])
    install_gateway_transport(monkeypatch, transport)
    bind_feature_session(monkeypatch, case.origin)
    canary = "sk-" + "G" * 24

    result = invoke_cli(
        "--config",
        str(case.config_path),
        "feature",
        f"fix the bug {canary}",
        "--review",
    )

    assert result.exit_code != 0
    assert "sensitive_request" in result.stderr
    assert transport.send_count == 0
    assert not list_routing_ids(preflight_repository(case.origin).common_dir)
    assert not (case.origin / ".lean-weave").exists()


def test_start_refuses_exact_configured_secret_environment_value(
    tmp_path: Path, monkeypatch
):
    case = prepare_case("bug_fix", tmp_path)
    payload = yaml.safe_load(case.config_path.read_text(encoding="utf-8"))
    payload["llm"]["api_key_env"] = "FIXTURE_CANARY"
    case.config_path.write_text(
        yaml.safe_dump(payload, sort_keys=False), encoding="utf-8"
    )
    transport = ScriptedTransport([])
    install_gateway_transport(monkeypatch, transport)
    bind_feature_session(monkeypatch, case.origin)

    result = invoke_cli(
        "--config",
        str(case.config_path),
        "feature",
        "fix the bug with plain-exact-canary-value",
        "--review",
        env={"FIXTURE_CANARY": "plain-exact-canary-value"},
    )

    assert result.exit_code != 0
    assert "sensitive_request" in result.stderr
    assert transport.send_count == 0
    assert not list_routing_ids(preflight_repository(case.origin).common_dir)


@pytest.mark.parametrize("context_mode", [None, "v2"])
def test_plan_refusal_keeps_single_plan_send_without_gate(
    tmp_path: Path, monkeypatch, context_mode: str | None
):
    case = prepare_case(
        "bug_fix", tmp_path / (context_mode or "v1"), context_mode=context_mode
    )
    canary = "sk-" + "H" * 24
    transport = ScriptedTransport([plan_completion(case.manifest, goal=canary)])
    install_gateway_transport(monkeypatch, transport)
    bind_feature_session(monkeypatch, case.origin)

    result = invoke_cli(
        "--config",
        str(case.config_path),
        "feature",
        case.manifest.request,
        "--review",
    )

    assert result.exit_code == 0, result.stdout + result.stderr
    view = parse_view(result.stdout)
    assert (view["status"], view["reason"]) == ("failed", "invalid_plan")
    assert view["llm_calls"] == "1"
    assert "approve" not in view and "approval_token" not in view
    assert transport.send_count == 1

    worktree = worktree_for(case.origin, view["feature_id"])
    envelope = JsonCheckpointStore(worktree).load_checkpoint(view["feature_id"])
    assert envelope.state.plan is None
    assert envelope.state.request == case.manifest.request
    assert envelope.state.metrics.llm_calls == 1
    assert envelope.control.review_gate is None
    checkpoint = (
        worktree / ".lean-weave" / "workflow" / f"{view['feature_id']}.json"
    )
    assert canary not in checkpoint.read_text(encoding="utf-8")


def test_contaminated_checkpoint_resume_refuses_and_cancel_preserves_bytes(
    tmp_path: Path, monkeypatch
):
    case = prepare_case("bug_fix", tmp_path, context_mode="v2")
    transport = ScriptedTransport([plan_completion(case.manifest)])
    install_gateway_transport(monkeypatch, transport)
    bind_feature_session(monkeypatch, case.origin)

    paused = invoke_cli(
        "--config",
        str(case.config_path),
        "feature",
        case.manifest.request,
        "--review",
    )
    assert paused.exit_code == 0, paused.stdout + paused.stderr
    view = parse_view(paused.stdout)
    assert (view["status"], view["reason"]) == ("interrupted", "review_pending")
    assert transport.send_count == 1

    feature_id = view["feature_id"]
    token = approval_token(paused.stdout)
    worktree = worktree_for(case.origin, feature_id)
    store = JsonCheckpointStore(worktree)
    envelope = store.load_checkpoint(feature_id)
    canary = "sk-" + "I" * 24
    envelope.state.request = f"fix the bug {canary}"
    store.save_checkpoint(envelope.state, envelope.control)
    checkpoint = worktree / ".lean-weave" / "workflow" / f"{feature_id}.json"
    before = checkpoint.read_bytes()

    resumed = invoke_cli("--config", str(case.config_path), "resume", feature_id)
    assert resumed.exit_code != 0
    assert "sensitive_checkpoint" in resumed.stderr
    assert transport.send_count == 1
    assert checkpoint.read_bytes() == before

    service = FeatureService(
        WorkspaceScope(
            case.origin, frozenset({"read", "approve", "resume"}), case.config_path
        ),
        llm_provider=MockLLMProvider([]),
    )
    with pytest.raises(ServiceError) as refused:
        service.decide_review(
            {
                "feature_id": feature_id,
                "decision": "approve",
                "plan_digest": view["plan_digest"],
                "token": token,
            }
        )
    assert refused.value.code == "configuration_rejected"
    assert checkpoint.read_bytes() == before

    cancelled = invoke_cli("cancel", feature_id)
    assert cancelled.exit_code == 0, cancelled.stdout + cancelled.stderr
    assert parse_view(cancelled.stdout)["status"] == "cancelled"
    assert canary.encode() in checkpoint.read_bytes()


REPO_ROOT = Path(__file__).resolve().parents[2]

_CHILD_DRIVER = r'''
from __future__ import annotations

import importlib
import json
import sys
import time
from pathlib import Path

from benchmarks.fixtures import load_manifest
from benchmarks.offline import (
    ContentShadow,
    ScriptedTransport,
    bind_feature_session,
    final_completion,
    install_gateway_transport,
    invoke_cli,
    parse_view,
    plan_completion,
    tool_completion,
    worktree_for,
)
from lean_weave.metrics.budget import estimate_tokens
from lean_weave.workflow.state import JsonCheckpointStore
from lean_weave.worktree.git import preflight_repository
from lean_weave.worktree.registry import list_routing_ids


class _Patch:
    def __init__(self):
        self._undo = []

    def setattr(self, target, value):
        module_name, attribute = target.rsplit(".", 1)
        module = importlib.import_module(module_name)
        self._undo.append((module, attribute, getattr(module, attribute)))
        setattr(module, attribute, value)


def _build(spec, manifest, shadow):
    steps = []
    for item in spec:
        kind = item["kind"]
        if kind == "plan":
            steps.append(plan_completion(manifest))
        elif kind == "patch":
            steps.append(
                tool_completion(
                    shadow,
                    item["path"],
                    item["text"],
                    call_id=item.get("call_id", "c1"),
                )
            )
        elif kind == "final":
            steps.append(final_completion(item.get("content", "done")))
        else:
            raise SystemExit("bad_step")
    return steps


def _transport(spec, manifest, shadow):
    transport = ScriptedTransport(_build(spec, manifest, shadow))
    first = {"at": None}
    inner = transport.handler

    def handler(request):
        if first["at"] is None:
            first["at"] = time.monotonic()
        return inner(request)

    transport.handler = handler
    return transport, first


def _rows(requests):
    rows = []
    for request in requests:
        encoded = json.dumps(request, separators=(",", ":"), default=str).encode("utf-8")
        rows.append({"bytes": len(encoded), "estimate": estimate_tokens(request)})
    return rows


def _clean_view(result):
    view = parse_view(result.stdout)
    view.pop("approve", None)
    view.pop("approval_token", None)
    return view


def _start(payload, manifest, shadow):
    transport, first = _transport(payload["start_steps"], manifest, shadow)
    install_gateway_transport(_Patch(), transport, api_key="sk-offline-test")
    bind_feature_session(_Patch(), Path(payload["origin"]))
    begin = time.monotonic()
    result = invoke_cli(
        "--config",
        payload["config"],
        "feature",
        manifest.request,
        "--review",
    )
    view = _clean_view(result)
    token = None
    for line in result.stdout.splitlines():
        if line.startswith("approve=") and "--approve " in line:
            token = line.split("--approve ", 1)[1].strip()
    worktree = None
    checkpoint_bytes = 0
    if view.get("feature_id"):
        worktree = worktree_for(Path(payload["origin"]), view["feature_id"])
        checkpoint = worktree / ".lean-weave" / "workflow" / f"{view['feature_id']}.json"
        checkpoint_bytes = len(checkpoint.read_bytes()) if checkpoint.is_file() else 0
    rows = _rows(transport.requests)
    return {
        "exit": result.exit_code,
        "view": view,
        "token": token,
        "worktree": str(worktree) if worktree is not None else None,
        "sends": transport.send_count,
        "pause_checkpoint_bytes": checkpoint_bytes,
        "start_to_first_send_ms": (
            None if first["at"] is None else round((first["at"] - begin) * 1000, 3)
        ),
        "invoke_ms": round((time.monotonic() - begin) * 1000, 3),
        "requests": rows,
        "total_estimated_input": sum(row["estimate"] for row in rows),
    }


def _resume(payload, manifest, shadow):
    transport, first = _transport(payload["resume_steps"], manifest, shadow)
    install_gateway_transport(_Patch(), transport)
    bind_feature_session(_Patch(), Path(payload["origin"]))
    begin = time.monotonic()
    args = ["--config", payload["config"], "resume", payload["feature_id"]]
    if payload.get("approve"):
        args += ["--approve", payload["approve"]]
    result = invoke_cli(*args)
    rows = _rows(transport.requests)
    return {
        "exit": result.exit_code,
        "view": _clean_view(result),
        "sends": transport.send_count,
        "first_request_bytes": rows[0]["bytes"] if rows else None,
        "first_request_estimate": rows[0]["estimate"] if rows else None,
        "start_to_first_send_ms": (
            None if first["at"] is None else round((first["at"] - begin) * 1000, 3)
        ),
        "invoke_ms": round((time.monotonic() - begin) * 1000, 3),
        "requests": rows,
        "total_estimated_input": sum(row["estimate"] for row in rows),
    }


def _start_auto_block(payload, manifest, shadow):
    origin = Path(payload["origin"])
    transport = ScriptedTransport(_build(payload["start_steps"], manifest, shadow))
    block_on = int(payload["block_on_send"])
    inner = transport.handler

    def handler(request):
        if transport.send_count + 1 == block_on:
            ids = list_routing_ids(preflight_repository(origin).common_dir)
            feature_id = ids[0] if ids else None
            observed = {"feature_id": feature_id, "open_attempt": False, "inflight_stage": None}
            if feature_id is not None:
                worktree = worktree_for(origin, feature_id)
                deadline = time.monotonic() + 2
                while time.monotonic() < deadline:
                    envelope = JsonCheckpointStore(worktree).load_checkpoint(feature_id)
                    observed = {
                        "feature_id": feature_id,
                        "open_attempt": envelope.control.open_attempt is not None,
                        "inflight_stage": envelope.control.inflight_stage,
                    }
                    if observed["open_attempt"] and observed["inflight_stage"]:
                        break
                    time.sleep(0.02)
            print("CHILD_BARRIER " + json.dumps(observed, sort_keys=True), file=sys.__stdout__, flush=True)
            while True:
                time.sleep(1)
        return inner(request)

    transport.handler = handler
    install_gateway_transport(_Patch(), transport)
    bind_feature_session(_Patch(), origin)
    result = invoke_cli(
        "--config",
        payload["config"],
        "feature",
        manifest.request,
        "--auto",
    )
    return {"exit": result.exit_code, "sends": transport.send_count, "view": _clean_view(result)}


def main():
    payload = json.loads(sys.argv[1])
    manifest = load_manifest(payload["case_id"])
    mode = payload["mode"]
    if mode == "continuous_review":
        shadow = ContentShadow.from_tree(Path(payload["origin"]))
        started = _start(payload, manifest, shadow)
        resume_shadow = ContentShadow.from_tree(Path(started["worktree"]))
        resumed = _resume(
            {
                **payload,
                "feature_id": started["view"]["feature_id"],
                "approve": started["token"],
            },
            manifest,
            resume_shadow,
        )
        started.pop("token", None)
        result = {
            "mode": mode,
            "start": started,
            "resume": resumed,
            "sends": started["sends"] + resumed["sends"],
        }
    elif mode == "start_review":
        shadow = ContentShadow.from_tree(Path(payload["origin"]))
        result = {"mode": mode, "start": _start(payload, manifest, shadow)}
    elif mode == "start_auto_block":
        shadow = ContentShadow.from_tree(Path(payload["origin"]))
        result = {"mode": mode, "start": _start_auto_block(payload, manifest, shadow)}
    elif mode == "resume":
        shadow = ContentShadow.from_tree(Path(payload["worktree"]))
        result = {"mode": mode, "resume": _resume(payload, manifest, shadow)}
    else:
        raise SystemExit("bad_mode")
    print("CHILD_RESULT " + json.dumps(result, sort_keys=True), file=sys.__stdout__, flush=True)


if __name__ == "__main__":
    main()
'''


def _child_env(tmp_path: Path) -> dict[str, str]:
    home = tmp_path / "home"
    xdg = tmp_path / "xdg"
    home.mkdir(parents=True, exist_ok=True)
    xdg.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.update(
        {
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONPATH": str(REPO_ROOT),
            "HOME": str(home),
            "XDG_CACHE_HOME": str(xdg),
            "LEAN_WEAVE_LOG_LEVEL": "ERROR",
            "DEEPSEEK_API_KEY": "",
        }
    )
    return env


def _run_child(tmp_path: Path, payload: dict) -> dict:
    driver = tmp_path / "v6_child_driver.py"
    if not driver.is_file():
        driver.write_text(_CHILD_DRIVER, encoding="utf-8")
    completed = subprocess.run(
        [sys.executable, str(driver), json.dumps(payload)],
        cwd=str(REPO_ROOT),
        env=_child_env(tmp_path),
        capture_output=True,
        text=True,
        timeout=15,
    )
    if completed.returncode != 0:
        raise AssertionError(
            f"child failed rc={completed.returncode} "
            f"stdout={completed.stdout[-400:]} stderr={completed.stderr[-400:]}"
        )
    for line in reversed(completed.stdout.splitlines()):
        if line.startswith("CHILD_RESULT "):
            return json.loads(line[len("CHILD_RESULT ") :])
    raise AssertionError(f"child result missing: {completed.stdout[-400:]}")


def _lane_case(root: Path, case_id: str, context_mode: str | None):
    extra = None
    if context_mode is not None:
        extra = {
            "dependency_coverage": {
                "enabled": True,
                "max_depth": 1,
                "max_definitions": 8,
                "max_tokens": 512,
            }
        }
    return prepare_case(case_id, root, context_mode=context_mode, context_extra=extra)


def _spec_for(case_id: str, manifest) -> list[dict]:
    if case_id == "verify_then_repair":
        return [
            {"kind": "plan"},
            {"kind": "patch", "path": "src/marker.py", "text": "VALUE =\n", "call_id": "c1"},
            {"kind": "final", "content": "broke"},
            {"kind": "patch", "path": "src/marker.py", "text": "VALUE = 2\n", "call_id": "c2"},
            {"kind": "final", "content": "repaired"},
        ]
    edits = intended_edit_files(case_id)
    spec: list[dict] = [{"kind": "plan"}]
    index = 0
    for task in manifest.task_plan:
        for relative in task["files"]:
            if relative not in edits:
                continue
            index += 1
            spec.append(
                {
                    "kind": "patch",
                    "path": relative,
                    "text": edits[relative],
                    "call_id": f"c{index}",
                }
            )
            spec.append({"kind": "final", "content": f"done-{task['id']}"})
    return spec


def _lane_evidence(case, result: dict, label: str) -> dict:
    started = result.get("start") or {}
    resumed = result.get("resume") or {}
    view = started.get("view") or resumed.get("view") or {}
    feature_id = view.get("feature_id")
    worktree = Path(started["worktree"]) if started.get("worktree") else worktree_for(
        case.origin, feature_id
    )
    envelope = JsonCheckpointStore(worktree).load_checkpoint(feature_id)
    stages = [attempt.stage for attempt in envelope.control.closed_attempts]
    checkpoint_text = (
        worktree / ".lean-weave" / "workflow" / f"{feature_id}.json"
    ).read_text(encoding="utf-8")
    snapshot = journal_for(worktree).reporting_snapshot(feature_id)
    return {
        "label": label,
        "feature_id": feature_id,
        "worktree": worktree,
        "view": resumed.get("view") or view,
        "stages": stages,
        "verification": [
            {
                "stage": attempt.stage,
                "status": attempt.verification_status,
                "blocking": attempt.verification_blocking,
            }
            for attempt in envelope.control.closed_attempts
            if attempt.stage == "verify"
        ],
        "files": {
            path: (worktree / path).read_bytes() for path in case.manifest.write_paths
        },
        "checkpoint_bytes": (worktree / ".lean-weave" / "workflow" / f"{feature_id}.json").stat().st_size,
        "checkpoint_has_tool_turns": '"tool_calls"' in checkpoint_text,
        "journal_available": snapshot.available,
        "unresolved_charge": snapshot.unresolved_charge,
        "budget_charge": snapshot.budget_charge,
        "attempts": len(snapshot.attempts),
        "start_to_first_send_ms": (started or resumed).get("start_to_first_send_ms"),
        "pause_checkpoint_bytes": started.get("pause_checkpoint_bytes"),
        "first_request_bytes": resumed.get("first_request_bytes"),
        "first_request_estimate": resumed.get("first_request_estimate"),
        "resume_process_ms": resumed.get("process_ms"),
        "resume_invoke_ms": resumed.get("invoke_ms"),
        "total_estimated_input": (started.get("total_estimated_input") or 0)
        + (resumed.get("total_estimated_input") or 0),
        "sends": (started.get("sends") or 0) + (resumed.get("sends") or 0),
    }


@pytest.mark.parametrize("case_id", ["multi_file_feature", "verify_then_repair"])
@pytest.mark.parametrize("context_mode", [None, "v2"])
def test_independent_process_resume_parity_and_cost(
    tmp_path: Path, case_id: str, context_mode: str | None
):
    label = context_mode or "v1"
    lanes: list[dict] = []
    cases = []
    for name in ("continuous-a", "independent-a", "independent-b", "continuous-b"):
        case = _lane_case(tmp_path / f"{label}-{name}", case_id, context_mode)
        cases.append(case)
        spec = _spec_for(case_id, case.manifest)
        payload = {
            "case_id": case_id,
            "origin": str(case.origin),
            "config": str(case.config_path),
            "start_steps": [spec[0]],
            "resume_steps": spec[1:],
        }
        if name.startswith("continuous"):
            payload["mode"] = "continuous_review"
            lanes.append(_run_child(tmp_path / f"{label}-{name}", payload))
            continue
        payload["mode"] = "start_review"
        start = _run_child(tmp_path / f"{label}-{name}", payload)
        assert start["start"]["exit"] == 0, start
        assert start["start"]["view"]["status"] == "interrupted"
        assert start["start"]["sends"] == 1
        assert set(start["start"]["view"]) & {"approve", "approval_token"} == set()

        service = FeatureService(
            WorkspaceScope(
                case.origin,
                frozenset({"read", "approve", "resume"}),
                case.config_path,
            ),
            llm_provider=MockLLMProvider([]),
        )
        feature_id = start["start"]["view"]["feature_id"]
        waited = service.resume({"feature_id": feature_id})
        assert (waited.status, waited.reason) == ("interrupted", "review_pending")
        first = service.review_challenge({"feature_id": feature_id})
        second = service.review_challenge({"feature_id": feature_id})
        assert first.token == second.token

        resume_payload = {
            "case_id": case_id,
            "mode": "resume",
            "origin": str(case.origin),
            "config": str(case.config_path),
            "worktree": start["start"]["worktree"],
            "feature_id": feature_id,
            "approve": start["start"]["token"],
            "resume_steps": spec[1:],
        }
        began = time.monotonic()
        resumed = _run_child(tmp_path / f"{label}-{name}", resume_payload)
        resumed["resume"]["process_ms"] = round((time.monotonic() - began) * 1000, 3)
        lanes.append({"mode": "independent", "start": start["start"], "resume": resumed["resume"]})

    evidence = [
        _lane_evidence(case, result, name)
        for case, result, name in zip(
            cases, lanes, ("continuous-a", "independent-a", "independent-b", "continuous-b")
        )
    ]
    continuous = [evidence[0], evidence[3]]
    independent = [evidence[1], evidence[2]]
    strict_repair_refusal = context_mode == "v2" and case_id == "verify_then_repair"
    print(
        "V6_02_INDEPENDENT="
        + json.dumps(
            {
                "case": case_id,
                "mode": label,
                "parity": not strict_repair_refusal,
                "lanes": [
                    {
                        key: lane[key]
                        for key in (
                            "label",
                            "stages",
                            "sends",
                            "checkpoint_bytes",
                            "pause_checkpoint_bytes",
                            "start_to_first_send_ms",
                            "first_request_bytes",
                            "first_request_estimate",
                            "resume_process_ms",
                            "resume_invoke_ms",
                            "total_estimated_input",
                            "budget_charge",
                            "attempts",
                        )
                    }
                    for lane in evidence
                ],
            },
            sort_keys=True,
        )
    )

    if strict_repair_refusal:
        for lane in evidence:
            assert lane["view"]["status"] == "failed"
            assert lane["view"]["reason"] == "context_insufficient"
            assert lane["journal_available"] is True
            assert lane["unresolved_charge"] == 0
            assert lane["stages"] == ["plan", "implement"]
            assert lane["sends"] == 2
            assert lane["verification"] == []
            assert lane["checkpoint_has_tool_turns"] is False
            assert lane["pause_checkpoint_bytes"] is not None
            assert lane["first_request_bytes"]
            assert lane["first_request_estimate"]
        for alt in continuous + independent:
            assert alt["files"] == evidence[0]["files"]
            assert alt["view"]["reason"] == "context_insufficient"
            assert alt["sends"] == 2
        for lane in independent:
            assert lane["sends"] == continuous[0]["sends"]
            assert lane["first_request_bytes"] == continuous[0]["first_request_bytes"]
            assert lane["first_request_estimate"] == continuous[0]["first_request_estimate"]
        return

    for lane in evidence:
        assert lane["view"]["status"] == "success", lane
        assert lane["journal_available"] is True
        assert lane["unresolved_charge"] == 0
        assert lane["stages"].count("plan") == 1
        assert lane["checkpoint_has_tool_turns"] is False
        assert run_oracle(
            cases[0].manifest, lane["worktree"], cases[0].manifest.check_ids[0]
        ).ok
        assert lane["pause_checkpoint_bytes"] is not None
        assert lane["start_to_first_send_ms"] is not None
        assert lane["first_request_bytes"]
        assert lane["first_request_estimate"]

    for alt in continuous + independent:
        assert alt["files"] == evidence[0]["files"]
        assert alt["view"]["reason"] == evidence[0]["view"]["reason"]
        assert alt["sends"] == len(_spec_for(case_id, cases[0].manifest))
    for lane in independent:
        assert lane["sends"] == continuous[0]["sends"]
        assert lane["first_request_bytes"] == continuous[0]["first_request_bytes"]
        assert lane["first_request_estimate"] == continuous[0]["first_request_estimate"]

    if case_id == "verify_then_repair":
        for lane in evidence:
            assert "retry" in lane["stages"]
            assert any(item["blocking"] for item in lane["verification"])
    else:
        for lane in evidence:
            assert "retry" not in lane["stages"]


def test_cross_process_crash_refuses_without_replay(tmp_path: Path):
    case = prepare_case("bug_fix", tmp_path / "crash", context_mode="v2")
    spec = _spec_for("bug_fix", case.manifest)[:2]
    driver = tmp_path / "crash" / "v6_child_driver.py"
    driver.write_text(_CHILD_DRIVER, encoding="utf-8")
    payload = {
        "case_id": "bug_fix",
        "mode": "start_auto_block",
        "origin": str(case.origin),
        "config": str(case.config_path),
        "start_steps": spec,
        "block_on_send": 2,
    }
    process = subprocess.Popen(
        [sys.executable, str(driver), json.dumps(payload)],
        cwd=str(REPO_ROOT),
        env=_child_env(tmp_path / "crash"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    barrier = None
    try:
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            remaining = max(0.0, deadline - time.monotonic())
            ready, _, _ = select.select([process.stdout], [], [], remaining)
            if not ready:
                break
            line = process.stdout.readline()
            if not line:
                break
            if line.startswith("CHILD_BARRIER "):
                barrier = json.loads(line[len("CHILD_BARRIER ") :])
                break
        if barrier is None:
            process.kill()
            process.wait(timeout=5)
            raise AssertionError(
                "crash barrier missing: "
                f"stdout={process.stdout.read()[-400:]} "
                f"stderr={process.stderr.read()[-400:]}"
            )
        assert barrier["open_attempt"] is True, barrier
        assert barrier["inflight_stage"] == "implement", barrier
        feature_id = barrier["feature_id"]
        worktree = worktree_for(case.origin, feature_id)
        target = worktree / "src" / "calc.py"
        before = target.read_bytes()
        journal_before = journal_for(worktree).reporting_snapshot(feature_id)
        assert journal_before.available is True
        process.kill()
        process.wait(timeout=5)
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)

    killed = JsonCheckpointStore(worktree).load_checkpoint(feature_id)
    assert killed.control.open_attempt is not None
    assert killed.control.pending_effect is not None
    assert killed.control.applied_effect is None

    resumed = _run_child(
        tmp_path / "crash",
        {
            "case_id": "bug_fix",
            "mode": "resume",
            "origin": str(case.origin),
            "config": str(case.config_path),
            "worktree": str(worktree),
            "feature_id": feature_id,
            "approve": None,
            "resume_steps": [],
        },
    )
    view = resumed["resume"]["view"]
    assert resumed["resume"]["sends"] == 0
    assert view["status"] == "interrupted"
    assert view["reason"] == "unresolved_effect"
    assert target.read_bytes() == before
    after = JsonCheckpointStore(worktree).load_checkpoint(feature_id)
    assert after.control.open_attempt is None
    assert after.control.pending_effect is not None
    assert after.control.applied_effect is None
    assert after.control.closed_attempts[-1].status == "interrupted"
    journal_after = journal_for(worktree).reporting_snapshot(feature_id)
    assert journal_after.unresolved_charge == journal_before.unresolved_charge
    print(
        "V6_02_CRASH="
        + json.dumps(
            {
                "feature_id": feature_id,
                "reason": view["reason"],
                "sends_after_resume": resumed["resume"]["sends"],
                "unresolved_charge": journal_after.unresolved_charge,
                "target_unchanged": target.read_bytes() == before,
            },
            sort_keys=True,
        )
    )
