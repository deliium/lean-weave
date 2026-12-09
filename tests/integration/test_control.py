"""Strict review, resume, and cancellation tests for the integration service."""

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from lean_weave.errors import StateError
from lean_weave.integration import FeatureService, ReviewDecisionRequest, ServiceError, WorkspaceScope
from lean_weave.integration.service import candidate_feature_id, request_digest
from lean_weave.providers.mock import MockLLMProvider
from lean_weave.schemas import (
    FeaturePlan,
    FeatureState,
    ImplementationTask,
    Stage,
    TokenCounters,
)
from lean_weave.workflow.lifecycle import plan_digest
from lean_weave.workflow.session import FeatureSession
from lean_weave.workflow.state import (
    ControlRecord,
    EffectKind,
    JsonCheckpointStore,
    PendingEffect,
    StageAttemptObservation,
)
from lean_weave.worktree import registry
from lean_weave.worktree.manager import WorktreeManager

from .support import final_response, make_config, make_parser, make_repo, plan_response

ALL = frozenset({"read", "start_auto", "start_review", "resume", "approve", "cancel"})
KEY = "k" * 16


def _config(tmp_path: Path) -> Path:
    return make_config(tmp_path, make_parser(tmp_path))


def _service(repo: Path, config: Path | None, provider=None, perms=ALL) -> FeatureService:
    return FeatureService(
        WorkspaceScope(repo, frozenset(perms), config), llm_provider=provider
    )


def _start_review(repo: Path, config: Path, *, plan=None):
    provider = MockLLMProvider([plan or plan_response()])
    result = _service(repo, config, provider).start(
        {"description": "edit a", "mode": "review", "idempotency_key": KEY}
    )
    assert result.feature.status == "interrupted"
    return result.feature, provider, result.feature.feature_id


def _checkpoint_path(repo: Path, feature_id: str) -> Path:
    record = FeatureSession(source_cwd=repo)._manager.lookup(feature_id)
    return (
        Path(record.worktree_root)
        / record.state_dir
        / "workflow"
        / f"{feature_id}.json"
    )


def _gate_token(repo: Path, feature_id: str) -> str:
    record = FeatureSession(source_cwd=repo)._manager.lookup(feature_id)
    envelope = JsonCheckpointStore(
        Path(record.worktree_root), state_dir=record.state_dir
    ).load_checkpoint(feature_id)
    gate = envelope.control.review_gate
    assert gate is not None and gate.token is not None
    return gate.token


def test_review_challenge_exposes_only_execution_relevant_plan_fields(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    feature, provider, feature_id = _start_review(repo, config)
    challenge = _service(repo, config).review_challenge({"feature_id": feature_id})
    assert challenge.token
    assert challenge.goal == "edit one file"
    assert challenge.testing is True
    assert [task.id for task in challenge.tasks] == ["1"]
    assert challenge.tasks[0].description == "change a"
    assert challenge.tasks[0].files == ["src/a.py"]
    serialized = challenge.model_dump(mode="json")
    assert set(serialized) == {
        "api_version",
        "feature_id",
        "plan_digest",
        "token",
        "goal",
        "testing",
        "tasks",
    }
    assert "request" not in serialized
    assert len(provider.requests) == 1


def test_valid_approval_is_consumed_once_before_implementation(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    _feature, provider, feature_id = _start_review(repo, config)
    service = _service(repo, config, MockLLMProvider([final_response()]))
    challenge = service.review_challenge({"feature_id": feature_id})
    status = service.decide_review(
        {
            "feature_id": feature_id,
            "decision": "approve",
            "plan_digest": challenge.plan_digest,
            "token": challenge.token,
        }
    )
    assert status.status == "success"

    checkpoint = _checkpoint_path(repo, feature_id)
    consumed = checkpoint.read_bytes()
    with pytest.raises(ServiceError) as replay:
        service.decide_review(
            {
                "feature_id": feature_id,
                "decision": "approve",
                "plan_digest": challenge.plan_digest,
                "token": challenge.token,
            }
        )
    assert replay.value.code == "approval_conflict"
    assert checkpoint.read_bytes() == consumed
    assert len(provider.requests) == 1


def test_stale_digest_wrong_token_and_tampering_never_continue(
    tmp_path: Path,
):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    _feature, provider, feature_id = _start_review(repo, config)
    challenge = _service(repo, config).review_challenge({"feature_id": feature_id})
    checkpoint = _checkpoint_path(repo, feature_id)
    before = checkpoint.read_bytes()

    stale = "sha256:" + "b" * 64
    for digest, token in (
        (stale, challenge.token),
        (challenge.plan_digest, "wrong-token-1234"),
    ):
        with pytest.raises(ServiceError) as refused:
            _service(repo, config).decide_review(
                {
                    "feature_id": feature_id,
                    "decision": "approve",
                    "plan_digest": digest,
                    "token": token,
                }
            )
        assert refused.value.code == "approval_conflict"
        assert checkpoint.read_bytes() == before

    record = FeatureSession(source_cwd=repo)._manager.lookup(feature_id)
    (Path(record.worktree_root) / "src" / "a.py").write_text(
        "TAMPERED\n", encoding="utf-8"
    )
    with pytest.raises(ServiceError) as tampered:
        _service(repo, config).decide_review(
            {
                "feature_id": feature_id,
                "decision": "approve",
                "plan_digest": challenge.plan_digest,
                "token": challenge.token,
            }
        )
    assert tampered.value.code == "approval_conflict"
    assert len(provider.requests) == 1


def test_challenge_tracks_task_description_and_effective_testing(tmp_path: Path):
    repo_a = make_repo(tmp_path, name="a")
    repo_b = make_repo(tmp_path, name="b")
    config = _config(tmp_path)
    base = plan_response(description="change a")
    first = _start_review(repo_a, config, plan=base)[0]
    changed = plan_response(description="covered by tests")
    changed["structured"]["settings"]["testing"] = False
    second = _start_review(repo_b, config, plan=changed)[0]

    challenge_a = _service(repo_a, config).review_challenge(
        {"feature_id": first.feature_id}
    )
    challenge_b = _service(repo_b, config).review_challenge(
        {"feature_id": second.feature_id}
    )
    assert challenge_a.tasks[0].description != challenge_b.tasks[0].description
    assert challenge_a.testing is True
    assert challenge_b.testing is False
    assert challenge_a.plan_digest != challenge_b.plan_digest

    with pytest.raises(ServiceError) as stale:
        _service(repo_b, config).decide_review(
            {
                "feature_id": second.feature_id,
                "decision": "approve",
                "plan_digest": challenge_a.plan_digest,
                "token": challenge_b.token,
            }
        )
    assert stale.value.code == "approval_conflict"


def test_unpresentable_or_credential_like_plan_is_review_unavailable(
    tmp_path: Path,
):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    secret_plan = plan_response(description="api_key=" + "Abcdefghij0123456789xyz")
    _feature, _provider, feature_id = _start_review(repo, config, plan=secret_plan)
    service = _service(repo, config)
    with pytest.raises(ServiceError) as hidden:
        service.review_challenge({"feature_id": feature_id})
    assert hidden.value.code == "review_unavailable"

    token = _gate_token(repo, feature_id)
    record = FeatureSession(source_cwd=repo)._manager.lookup(feature_id)
    envelope = JsonCheckpointStore(
        Path(record.worktree_root), state_dir=record.state_dir
    ).load_checkpoint(feature_id)
    with pytest.raises(ServiceError) as refused:
        service.decide_review(
            {
                "feature_id": feature_id,
                "decision": "approve",
                "plan_digest": envelope.control.review_gate.plan_digest,
                "token": token,
            }
        )
    assert refused.value.code == "review_unavailable"

    oversized = plan_response(description="x" * 8_193)
    other_repo = make_repo(tmp_path, name="oversized")
    other = _start_review(other_repo, config)[0]
    record = FeatureSession(source_cwd=other_repo)._manager.lookup(other.feature_id)
    root = Path(record.worktree_root)
    store = JsonCheckpointStore(root, state_dir=record.state_dir)
    envelope = store.load_checkpoint(other.feature_id)
    envelope.state.plan.tasks[0].description = "x" * 8_193
    store.save_checkpoint(envelope.state, envelope.control)
    with pytest.raises(ServiceError) as too_large:
        _service(other_repo, config).review_challenge(
            {"feature_id": other.feature_id}
        )
    assert too_large.value.code == "review_unavailable"


def test_no_gate_terminal_and_permission_refusals(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    provider = MockLLMProvider([plan_response(), final_response()])
    auto = _service(repo, config, provider).start(
        {"description": "edit a", "mode": "auto", "idempotency_key": KEY}
    ).feature
    with pytest.raises(ServiceError) as no_gate:
        _service(repo, config).review_challenge({"feature_id": auto.feature_id})
    assert no_gate.value.code == "review_unavailable"
    with pytest.raises(ServiceError) as terminal:
        _service(repo, config).decide_review(
            {
                "feature_id": auto.feature_id,
                "decision": "approve",
                "plan_digest": "sha256:" + "a" * 64,
                "token": "t" * 16,
            }
        )
    assert terminal.value.code == "approval_conflict"

    with pytest.raises(ServiceError) as challenge_permission:
        _service(repo, config, perms=("read", "resume")).review_challenge(
            {"feature_id": auto.feature_id}
        )
    assert challenge_permission.value.code == "forbidden"
    with pytest.raises(ServiceError) as decision_permission:
        _service(repo, config, perms=("read", "approve")).decide_review(
            {
                "feature_id": auto.feature_id,
                "decision": "approve",
                "plan_digest": "sha256:" + "a" * 64,
                "token": "t" * 16,
            }
        )
    assert decision_permission.value.code == "forbidden"


def test_concurrent_approvals_consume_the_gate_once(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    _feature, provider, feature_id = _start_review(repo, config)
    challenge = _service(repo, config).review_challenge({"feature_id": feature_id})
    providers = [MockLLMProvider([final_response()]), MockLLMProvider([final_response()])]
    barrier = threading.Barrier(2)

    def attempt(index: int):
        service = _service(repo, config, providers[index])
        barrier.wait(timeout=10)
        try:
            return service.decide_review(
                {
                    "feature_id": feature_id,
                    "decision": "approve",
                    "plan_digest": challenge.plan_digest,
                    "token": challenge.token,
                }
            ).status
        except ServiceError as exc:
            return exc.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(attempt, (0, 1)))
    assert outcomes.count("success") == 1
    assert all(item in {"success", "approval_conflict", "busy"} for item in outcomes)
    assert len(provider.requests) == 1
    assert sum(len(item.requests) for item in providers) == 1


def test_persistence_failure_during_acceptance_dispatches_no_implementation(
    tmp_path: Path, monkeypatch
):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    _feature, provider, feature_id = _start_review(repo, config)
    challenge = _service(repo, config).review_challenge({"feature_id": feature_id})
    checkpoint = _checkpoint_path(repo, feature_id)
    before = checkpoint.read_bytes()

    def fail_save(*_args, **_kwargs):
        raise StateError("save_failed")

    monkeypatch.setattr(JsonCheckpointStore, "save_checkpoint", fail_save)
    with pytest.raises(ServiceError) as failed:
        _service(repo, config, MockLLMProvider([final_response()])).decide_review(
            {
                "feature_id": feature_id,
                "decision": "approve",
                "plan_digest": challenge.plan_digest,
                "token": challenge.token,
            }
        )
    assert failed.value.code == "operation_failed"
    assert checkpoint.read_bytes() == before
    assert len(provider.requests) == 1


def test_resume_returns_review_status_without_dispatch_or_gate_mutation(
    tmp_path: Path,
):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    _feature, provider, feature_id = _start_review(repo, config)
    checkpoint = _checkpoint_path(repo, feature_id)
    before = checkpoint.read_bytes()
    status = _service(repo, config).resume({"feature_id": feature_id})
    assert status.status == "interrupted"
    assert status.reason == "review_pending"
    assert status.next_action == "review"
    assert checkpoint.read_bytes() == before
    assert len(provider.requests) == 1


def test_terminal_resume_needs_no_config_or_provider(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    provider = MockLLMProvider([plan_response(), final_response()])
    feature = _service(repo, config, provider).start(
        {"description": "edit a", "mode": "auto", "idempotency_key": KEY}
    ).feature
    service = _service(repo, None)
    status = service.resume({"feature_id": feature.feature_id})
    assert status.status == "success"
    assert len(provider.requests) == 2


def test_idle_cancel_finalizes_and_reports_terminal_status(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    _feature, provider, feature_id = _start_review(repo, config)
    status = _service(repo, None).cancel({"feature_id": feature_id})
    assert status.status == "cancelled"
    assert status.cancel_requested is False
    assert len(provider.requests) == 1
    assert registry.read_cancel_marker(repo / ".git", feature_id) is None


def test_pending_cancel_is_distinct_from_terminal_cancellation(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    _feature, provider, feature_id = _start_review(repo, config)
    session = FeatureSession(source_cwd=repo)
    with session._manager.lease(feature_id):
        pending = _service(repo, None).cancel({"feature_id": feature_id})
    assert pending.cancel_requested is True
    assert pending.status == "interrupted"

    cancelled = _service(repo, config).resume({"feature_id": feature_id})
    assert cancelled.status == "cancelled"
    assert cancelled.cancel_requested is False
    assert len(provider.requests) == 1
    assert registry.read_cancel_marker(repo / ".git", feature_id) is None


def test_cancel_of_ready_route_without_checkpoint_publishes_intent(tmp_path: Path):
    repo = make_repo(tmp_path)
    key = "z" * 16
    feature_id = candidate_feature_id(repo.resolve(), key)
    WorktreeManager(repo).create_keyed(feature_id, request_digest("auto", "edit a"))
    status = _service(repo, None).cancel({"feature_id": feature_id})
    assert status.status == "unavailable"
    assert status.cancel_requested is True
    marker = registry.read_cancel_marker(repo / ".git", feature_id)
    assert marker is not None
    assert marker["worktree_root"] == str(
        registry.worktree_parent(repo.resolve(), repo / ".git") / feature_id
    )


@pytest.mark.parametrize("field", ["pending_effect", "applied_effect", "inflight_stage", "open_attempt"])
def test_uncertain_idle_cancel_preserves_state_bytes_and_marker(
    tmp_path: Path, field: str
):
    repo = make_repo(tmp_path)
    manager = WorktreeManager(repo)
    provisioned = manager.create()
    feature_id = provisioned.feature_id
    root = Path(provisioned.record.worktree_root)
    store = JsonCheckpointStore(root)
    values = {
        "pending_effect": PendingEffect(
            kind=EffectKind.PATCH, operation_id="op", task_id="1"
        ),
        "applied_effect": PendingEffect(
            kind=EffectKind.PATCH, operation_id="op2", task_id="1"
        ),
        "inflight_stage": "implement",
        "open_attempt": StageAttemptObservation(ordinal=1, stage="implement"),
    }
    control = ControlRecord(
        feature_id=feature_id, workspace=store.identity, **{field: values[field]}
    )
    state = FeatureState(
        feature_id=feature_id,
        stage=Stage.IMPLEMENT,
        plan=FeaturePlan(goal="g", tasks=[ImplementationTask(id="1", title="t")]),
        metrics=TokenCounters(),
    )
    store.create_checkpoint(state, control)
    checkpoint = root / ".lean-weave" / "workflow" / f"{feature_id}.json"
    before = checkpoint.read_bytes()

    with pytest.raises(ServiceError) as refused:
        _service(repo, None).cancel({"feature_id": feature_id})
    assert refused.value.code == "inspection_required"
    assert checkpoint.read_bytes() == before
    assert registry.read_cancel_marker(repo / ".git", feature_id) is None


def test_malformed_marker_is_not_treated_as_absence(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    _feature, provider, feature_id = _start_review(repo, config)
    checkpoint = _checkpoint_path(repo, feature_id)
    before = checkpoint.read_bytes()
    registry.publish_cancel_marker(
        repo / ".git", feature_id, worktree_root="/somewhere/else"
    )
    for operation in (
        lambda service: service.cancel({"feature_id": feature_id}),
        lambda service: service.resume({"feature_id": feature_id}),
    ):
        with pytest.raises(ServiceError) as refused:
            operation(_service(repo, config))
        assert refused.value.code == "state_unavailable"
    assert checkpoint.read_bytes() == before
    assert len(provider.requests) == 1


def test_stale_gate_after_cancellation_or_archival_refuses_without_settling(
    tmp_path: Path,
):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    _feature, provider, feature_id = _start_review(repo, config)
    challenge = _service(repo, config).review_challenge({"feature_id": feature_id})
    cancelled = _service(repo, None).cancel({"feature_id": feature_id})
    assert cancelled.status == "cancelled"
    cancelled_bytes = _checkpoint_path(repo, feature_id).read_bytes()

    with pytest.raises(ServiceError) as challenge_refused:
        _service(repo, config).review_challenge({"feature_id": feature_id})
    assert challenge_refused.value.code == "review_unavailable"
    with pytest.raises(ServiceError) as decision_refused:
        _service(repo, None).decide_review(
            {
                "feature_id": feature_id,
                "decision": "approve",
                "plan_digest": challenge.plan_digest,
                "token": challenge.token,
            }
        )
    assert decision_refused.value.code == "approval_conflict"
    assert _checkpoint_path(repo, feature_id).read_bytes() == cancelled_bytes
    assert registry.read_cancel_marker(repo / ".git", feature_id) is None
    assert len(provider.requests) == 1

    session = FeatureSession(source_cwd=repo)
    session.cleanup_worktree(feature_id, confirm=True)
    with pytest.raises(ServiceError) as archived_challenge:
        _service(repo, config).review_challenge({"feature_id": feature_id})
    assert archived_challenge.value.code == "review_unavailable"
    with pytest.raises(ServiceError) as archived_decision:
        _service(repo, None).decide_review(
            {
                "feature_id": feature_id,
                "decision": "approve",
                "plan_digest": challenge.plan_digest,
                "token": challenge.token,
            }
        )
    assert archived_decision.value.code == "approval_conflict"
    assert len(provider.requests) == 1


def test_malformed_marker_with_actionable_gate_requires_inspection(
    tmp_path: Path,
):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    _feature, provider, feature_id = _start_review(repo, config)
    challenge = _service(repo, config).review_challenge({"feature_id": feature_id})
    checkpoint = _checkpoint_path(repo, feature_id)
    before = checkpoint.read_bytes()
    marker_path = registry.cancel_marker_path(repo / ".git", feature_id)
    marker_path.write_text("{not json", encoding="utf-8")

    for operation in (
        lambda: _service(repo, config).review_challenge(
            {"feature_id": feature_id}
        ),
        lambda: _service(repo, config).decide_review(
            {
                "feature_id": feature_id,
                "decision": "approve",
                "plan_digest": challenge.plan_digest,
                "token": challenge.token,
            }
        ),
    ):
        with pytest.raises(ServiceError) as refused:
            operation()
        assert refused.value.code == "inspection_required"
    assert checkpoint.read_bytes() == before
    assert marker_path.read_text(encoding="utf-8") == "{not json"
    assert len(provider.requests) == 1


def test_consumed_gate_is_unavailable_and_cannot_be_replayed(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    _feature, provider, feature_id = _start_review(repo, config)
    challenge = _service(repo, config).review_challenge({"feature_id": feature_id})
    done = _service(
        repo, config, MockLLMProvider([final_response()])
    ).decide_review(
        {
            "feature_id": feature_id,
            "decision": "approve",
            "plan_digest": challenge.plan_digest,
            "token": challenge.token,
        }
    )
    assert done.status == "success"
    with pytest.raises(ServiceError) as unavailable:
        _service(repo, config).review_challenge({"feature_id": feature_id})
    assert unavailable.value.code == "review_unavailable"
    with pytest.raises(ServiceError) as replay:
        _service(repo, config).decide_review(
            {
                "feature_id": feature_id,
                "decision": "approve",
                "plan_digest": challenge.plan_digest,
                "token": challenge.token,
            }
        )
    assert replay.value.code == "approval_conflict"
    assert len(provider.requests) == 1


def test_terminal_and_archived_cancel_do_not_restart_work(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    provider = MockLLMProvider([plan_response(), final_response()])
    feature = _service(repo, config, provider).start(
        {"description": "edit a", "mode": "auto", "idempotency_key": KEY}
    ).feature
    terminal = _service(repo, None).cancel({"feature_id": feature.feature_id})
    assert terminal.status == "success"
    session = FeatureSession(source_cwd=repo)
    session.cleanup_worktree(feature.feature_id, confirm=True)
    archived = _service(repo, None).cancel({"feature_id": feature.feature_id})
    assert archived.status == "success"
    assert archived.archived is True
    assert len(provider.requests) == 2
