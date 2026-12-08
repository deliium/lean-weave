"""Cross-client parity on installed offline fixtures."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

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
    success_script,
    worktree_for,
)
from lean_weave.integration import FeatureService, WorkspaceScope
from lean_weave.worktree.git import preflight_repository

CASE = "multi_file_feature"
ALL = frozenset({"read", "start_auto", "start_review", "resume", "approve", "cancel"})


def _config(case_dir: Path, *, mode: str | None, dependencies: bool):
    case_dir.mkdir(parents=True, exist_ok=True)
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
    return prepare_case(CASE, case_dir, context_mode=mode, context_extra=extra)


def _service(case, transport, monkeypatch):
    install_gateway_transport(monkeypatch, transport)
    return FeatureService(
        WorkspaceScope(case.origin, ALL, case.config_path)
    ).start(
        {
            "description": case.manifest.request,
            "mode": "auto",
            "idempotency_key": "k" * 16,
        }
    ).feature


def _cli(case, transport, monkeypatch):
    install_gateway_transport(monkeypatch, transport)
    bind_feature_session(monkeypatch, case.origin)
    result = invoke_cli(
        "--config", str(case.config_path), "feature", case.manifest.request, "--auto"
    )
    assert result.exit_code == 0, result.stdout + result.stderr
    return parse_view(result.stdout)


def _evidence(origin: Path, feature_id: str):
    worktree = worktree_for(origin, feature_id)
    snapshot = journal_for(worktree).reporting_snapshot(feature_id)
    assert snapshot.available is True
    assert snapshot.unresolved_charge == 0
    return {
        "worktree": worktree,
        "stages": [attempt.stage for attempt in snapshot.attempts],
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


def _delivered_strings(value):
    if isinstance(value, str):
        yield value
        yield value.replace('\\"', '"')
        try:
            parsed = json.loads(value)
        except (TypeError, ValueError):
            return
        if isinstance(parsed, (dict, list)):
            yield from _delivered_strings(parsed)
    elif isinstance(value, dict):
        for item in value.values():
            yield from _delivered_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _delivered_strings(item)


def _assert_required_context(transport):
    delivered = list(_delivered_strings(transport.requests))
    for text in ('VERSION = "0.0.0"', "def banner():"):
        assert any(text in item for item in delivered), text


@pytest.mark.parametrize(
    "mode,dependencies",
    [(None, False), ("v2", False), ("v2", True)],
)
def test_cli_and_service_are_the_same_workflow_per_context_mode(
    tmp_path: Path, monkeypatch, mode, dependencies
):
    cli_case = _config(tmp_path / "cli", mode=mode, dependencies=dependencies)
    service_case = _config(tmp_path / "service", mode=mode, dependencies=dependencies)
    cli_transport = ScriptedTransport(success_script(cli_case.manifest, cli_case.shadow))
    service_transport = ScriptedTransport(
        success_script(service_case.manifest, service_case.shadow)
    )

    head = preflight_repository(cli_case.origin).head
    source_before = {
        relative: (cli_case.origin / relative).read_bytes()
        for relative in cli_case.manifest.write_paths
    }

    cli_view = _cli(cli_case, cli_transport, monkeypatch)
    service_view = _service(service_case, service_transport, monkeypatch)
    assert cli_view["status"] == "success"
    assert service_view.status == "success"
    assert service_view.next_action == "result"
    assert cli_transport.send_count == service_transport.send_count

    cli_evidence = _evidence(cli_case.origin, cli_view["feature_id"])
    service_evidence = _evidence(service_case.origin, service_view.feature_id)
    for key in ("stages", "prompt", "completion", "reasoning", "charge", "estimated", "attempts"):
        assert cli_evidence[key] == service_evidence[key], key

    for evidence in (cli_evidence, service_evidence):
        worktree = evidence["worktree"]
        assert run_oracle(
            cli_case.manifest, worktree, cli_case.manifest.check_ids[0]
        ).ok
        edits = intended_edit_files(cli_case.manifest.id)
        for relative, expected in edits.items():
            assert (worktree / relative).read_text(encoding="utf-8") == expected

    # Both modes must deliver the source text for every declared edit target.
    _assert_required_context(cli_transport)
    _assert_required_context(service_transport)

    assert preflight_repository(cli_case.origin).head == head
    for relative, payload_bytes in source_before.items():
        assert (cli_case.origin / relative).read_bytes() == payload_bytes

    service = FeatureService(
        WorkspaceScope(service_case.origin, frozenset({"read"}))
    )
    observed = service.result({"feature_id": service_view.feature_id})
    assert observed.usage is not None
    assert observed.usage.total == (
        observed.usage.prompt_tokens + observed.usage.completion_tokens
    )
    assert service.diff({"feature_id": service_view.feature_id}).availability == "changes"


def test_cli_start_then_service_review_decision(tmp_path: Path, monkeypatch):
    case = prepare_case(CASE, tmp_path)
    script = success_script(case.manifest, case.shadow)
    plan = ScriptedTransport([script[0]])
    install_gateway_transport(monkeypatch, plan)
    bind_feature_session(monkeypatch, case.origin)
    paused = invoke_cli(
        "--config", str(case.config_path), "feature", case.manifest.request, "--review"
    )
    assert paused.exit_code == 0, paused.stdout + paused.stderr
    view = parse_view(paused.stdout)
    feature_id = view["feature_id"]
    assert view["reason"] == "review_pending"

    service = FeatureService(WorkspaceScope(case.origin, ALL, case.config_path))
    challenge = service.review_challenge({"feature_id": feature_id})
    continuation = ScriptedTransport(script[1:])
    install_gateway_transport(monkeypatch, continuation)
    status = service.decide_review(
        {
            "feature_id": feature_id,
            "decision": "approve",
            "plan_digest": challenge.plan_digest,
            "token": challenge.token,
        }
    )
    assert status.status == "success"
    assert continuation.send_count == len(script) - 1


def test_service_start_then_cli_review_decision(tmp_path: Path, monkeypatch):
    case = prepare_case(CASE, tmp_path)
    script = success_script(case.manifest, case.shadow)
    plan = ScriptedTransport([script[0]])
    install_gateway_transport(monkeypatch, plan)
    service = FeatureService(WorkspaceScope(case.origin, ALL, case.config_path))
    started = service.start(
        {
            "description": case.manifest.request,
            "mode": "review",
            "idempotency_key": "k" * 16,
        }
    ).feature
    assert started.reason == "review_pending"
    challenge = service.review_challenge({"feature_id": started.feature_id})

    continuation = ScriptedTransport(script[1:])
    install_gateway_transport(monkeypatch, continuation)
    bind_feature_session(monkeypatch, case.origin)
    resumed = invoke_cli(
        "--config",
        str(case.config_path),
        "resume",
        started.feature_id,
        "--approve",
        challenge.token,
    )
    assert resumed.exit_code == 0, resumed.stdout + resumed.stderr
    assert parse_view(resumed.stdout)["status"] == "success"
    assert continuation.send_count == len(script) - 1
    assert service.status({"feature_id": started.feature_id}).status == "success"


def test_matched_verify_then_repair_parity(tmp_path: Path, monkeypatch):
    from benchmarks.offline import final_completion, plan_completion, tool_completion

    cli_case = prepare_case("verify_then_repair", tmp_path / "cli")
    service_case = prepare_case("verify_then_repair", tmp_path / "service")

    def script(case):
        return [
            plan_completion(case.manifest),
            tool_completion(
                case.shadow, "src/marker.py", "VALUE =\n", call_id="c1"
            ),
            final_completion("broke"),
            tool_completion(
                case.shadow, "src/marker.py", "VALUE = 2\n", call_id="c2"
            ),
            final_completion("repaired"),
        ]

    cli_transport = ScriptedTransport(script(cli_case))
    service_transport = ScriptedTransport(script(service_case))

    cli_view = _cli(cli_case, cli_transport, monkeypatch)
    service_view = _service(service_case, service_transport, monkeypatch)
    assert cli_view["status"] == "success"
    assert service_view.status == "success"
    assert cli_transport.send_count == service_transport.send_count == 5

    cli_evidence = _evidence(cli_case.origin, cli_view["feature_id"])
    service_evidence = _evidence(service_case.origin, service_view.feature_id)
    for key in ("stages", "prompt", "completion", "reasoning", "charge", "estimated", "attempts"):
        assert cli_evidence[key] == service_evidence[key], key
    assert "retry" in cli_evidence["stages"]
    for evidence in (cli_evidence, service_evidence):
        worktree = evidence["worktree"]
        assert (worktree / "src/marker.py").read_text(encoding="utf-8") == "VALUE = 2\n"
        assert run_oracle(
            cli_case.manifest, worktree, cli_case.manifest.check_ids[0]
        ).ok


def test_cli_and_service_cancel_do_not_dispatch(tmp_path: Path, monkeypatch):
    cli_case = prepare_case(CASE, tmp_path / "cli")
    service_case = prepare_case(CASE, tmp_path / "service")
    script = success_script(cli_case.manifest, cli_case.shadow)
    cli_transport = ScriptedTransport([script[0]])
    bind_feature_session(monkeypatch, cli_case.origin)
    install_gateway_transport(monkeypatch, cli_transport)
    paused = invoke_cli(
        "--config",
        str(cli_case.config_path),
        "feature",
        cli_case.manifest.request,
        "--review",
    )
    cli_id = parse_view(paused.stdout)["feature_id"]
    before_cli = cli_transport.send_count

    service_transport = ScriptedTransport([script[0]])
    install_gateway_transport(monkeypatch, service_transport)
    service = FeatureService(
        WorkspaceScope(service_case.origin, ALL, service_case.config_path)
    )
    started = service.start(
        {
            "description": service_case.manifest.request,
            "mode": "review",
            "idempotency_key": "k" * 16,
        }
    ).feature
    before_service = service_transport.send_count

    cli_cancelled = invoke_cli("cancel", cli_id)
    assert cli_cancelled.exit_code == 0, cli_cancelled.stdout + cli_cancelled.stderr
    cancelled = service.cancel({"feature_id": started.feature_id})
    assert cancelled.status == "cancelled"
    assert cli_transport.send_count == before_cli
    assert service_transport.send_count == before_service
    assert parse_view(cli_cancelled.stdout)["status"] == "cancelled"
