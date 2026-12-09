"""Keyed, idempotent start tests for the integration service."""

from __future__ import annotations

import json
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from lean_weave.errors import WorktreeError
from lean_weave.integration import FeatureService, ServiceError, StartRequest, WorkspaceScope
from lean_weave.integration.service import candidate_feature_id
from lean_weave.providers.mock import MockLLMProvider
from lean_weave.workflow.session import FeatureSession
from lean_weave.worktree import registry

from .support import final_response, git, make_config, make_parser, make_repo, plan_response

PERMS = frozenset({"read", "start_auto", "start_review"})
KEY = "k" * 16


def _start_request(**overrides) -> dict:
    values = {"description": "edit a", "mode": "auto", "idempotency_key": KEY}
    values.update(overrides)
    return values


def _service(repo: Path, config: Path | None, provider=None) -> FeatureService:
    return FeatureService(
        WorkspaceScope(repo, PERMS, config), llm_provider=provider
    )


def _config(tmp_path: Path) -> Path:
    return make_config(tmp_path, make_parser(tmp_path))


def _feature_id(repo: Path) -> str:
    return candidate_feature_id(repo.resolve(), KEY)


def _route(repo: Path, feature_id: str) -> Path:
    return repo / ".git" / "lean-weave" / "features" / f"{feature_id}.json"


def _worktree_paths(repo: Path) -> list[str]:
    common = repo / ".git"
    parent = registry.worktree_parent(repo.resolve(), common)
    if not parent.exists():
        return []
    return sorted(item.name for item in parent.iterdir() if item.is_dir())


def test_matched_replay_returns_the_original_start_without_config_or_provider(
    tmp_path: Path,
):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    provider = MockLLMProvider([plan_response(), final_response()])
    first = _service(repo, config, provider).start(_start_request())
    assert first.disposition == "started"
    assert first.feature.status == "success"
    assert len(provider.requests) == 2

    replay_provider = MockLLMProvider([])
    replay = _service(repo, None, replay_provider).start(
        StartRequest(**_start_request())
    )
    assert replay.disposition == "duplicate"
    assert replay.feature.feature_id == first.feature.feature_id
    assert replay.feature.status == "success"
    assert replay_provider.requests == []
    assert len(_worktree_paths(repo)) == 1


def test_conflicting_description_or_mode_is_an_idempotency_conflict(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    provider = MockLLMProvider([plan_response(), final_response()])
    service = _service(repo, config, provider)
    service.start(_start_request())

    with pytest.raises(ServiceError) as description:
        _service(repo, None).start(_start_request(description="edit b"))
    assert description.value.code == "idempotency_conflict"

    with pytest.raises(ServiceError) as mode:
        _service(repo, None).start(_start_request(mode="review"))
    assert mode.value.code == "idempotency_conflict"
    assert len(_worktree_paths(repo)) == 1


def test_same_key_in_another_checkout_is_an_independent_admission(tmp_path: Path):
    repo_a = make_repo(tmp_path, name="a")
    repo_b = make_repo(tmp_path, name="b")
    config = _config(tmp_path)
    provider_a = MockLLMProvider([plan_response(), final_response()])
    provider_b = MockLLMProvider([plan_response(), final_response()])

    first = _service(repo_a, config, provider_a).start(_start_request())
    second = _service(repo_b, config, provider_b).start(_start_request())
    assert first.feature.feature_id != second.feature.feature_id
    assert first.disposition == "started"
    assert second.disposition == "started"


def test_replay_survives_unrelated_head_and_config_drift(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    provider = MockLLMProvider([plan_response(), final_response()])
    first = _service(repo, config, provider).start(_start_request())

    (repo / "unrelated.txt").write_text("drift\n", encoding="utf-8")
    git(repo, "add", "unrelated.txt")
    git(repo, "commit", "-qm", "unrelated")
    config.write_text("version: 1\n", encoding="utf-8")

    replay = _service(repo, config).start(_start_request())
    assert replay.disposition == "duplicate"
    assert replay.feature.feature_id == first.feature.feature_id


def test_competing_starts_launch_at_most_one_workflow(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    providers = [
        MockLLMProvider([plan_response(), final_response()]),
        MockLLMProvider([plan_response(), final_response()]),
    ]
    barrier = threading.Barrier(2)

    def attempt(index: int):
        service = _service(repo, config, providers[index])
        barrier.wait(timeout=10)
        try:
            return service.start(_start_request()).disposition
        except ServiceError as exc:
            return exc.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(attempt, (0, 1)))

    assert outcomes.count("started") <= 1
    assert all(item in {"started", "duplicate", "busy"} for item in outcomes)
    if "busy" in outcomes:
        retried = _service(repo, None).start(_start_request())
        assert retried.disposition == "duplicate"
    assert len(_worktree_paths(repo)) == 1
    assert sum(len(provider.requests) for provider in providers) == 2


def test_allocation_contention_before_admission_is_busy(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    provider = MockLLMProvider([])
    lock = registry.allocation_lock_path(repo / ".git")
    with registry.exclusive_lease(lock):
        with pytest.raises(ServiceError) as busy:
            _service(repo, config, provider).start(_start_request())
    assert busy.value.code == "busy"
    assert busy.value.retryable is True
    assert busy.value.feature_id is None
    assert _worktree_paths(repo) == []
    assert provider.requests == []


def test_projection_failure_after_admission_is_uncertain_with_id(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    provider = MockLLMProvider([plan_response(), final_response()])

    def fail(_service, _record):
        raise ServiceError("state_unavailable")

    monkeypatch.setattr(FeatureService, "_project_record", fail)
    with pytest.raises(ServiceError) as uncertain:
        _service(repo, config, provider).start(_start_request())
    assert uncertain.value.code == "operation_uncertain"
    assert uncertain.value.feature_id == _feature_id(repo)
    assert len(provider.requests) == 2
    assert len(_worktree_paths(repo)) == 1


def test_route_reread_failure_after_admission_is_uncertain_with_id(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    provider = MockLLMProvider([plan_response(), final_response()])
    original = FeatureService._keyed_record
    calls = {"count": 0}

    def flaky(self, feature_id):
        calls["count"] += 1
        if calls["count"] == 1:
            return original(self, feature_id)
        raise ServiceError("state_unavailable")

    monkeypatch.setattr(FeatureService, "_keyed_record", flaky)
    with pytest.raises(ServiceError) as uncertain:
        _service(repo, config, provider).start(_start_request())
    assert uncertain.value.code == "operation_uncertain"
    assert uncertain.value.feature_id == _feature_id(repo)
    assert len(provider.requests) == 2


def test_crash_after_admission_reports_uncertainty_and_same_key_recovers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    provider = MockLLMProvider([plan_response(), final_response()])
    original = FeatureSession.start

    def crash_after_start(self, *args, **kwargs):
        original(self, *args, **kwargs)
        raise WorktreeError("simulated_crash")

    monkeypatch.setattr(FeatureSession, "start", crash_after_start)
    with pytest.raises(ServiceError) as uncertain:
        _service(repo, config, provider).start(_start_request())
    assert uncertain.value.code == "operation_uncertain"
    assert uncertain.value.feature_id == _feature_id(repo)

    monkeypatch.setattr(FeatureSession, "start", original)
    replay = _service(repo, None).start(_start_request())
    assert replay.disposition == "duplicate"
    assert replay.feature.status == "success"
    assert len(_worktree_paths(repo)) == 1


def test_ready_route_without_checkpoint_replays_as_unavailable(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    provider = MockLLMProvider([plan_response(), final_response()])
    first = _service(repo, config, provider).start(_start_request())
    record = FeatureSession(source_cwd=repo)._manager.lookup(first.feature.feature_id)
    checkpoint = (
        Path(record.worktree_root)
        / record.state_dir
        / "workflow"
        / f"{first.feature.feature_id}.json"
    )
    checkpoint.unlink()

    replay = _service(repo, None).start(_start_request())
    assert replay.disposition == "duplicate"
    assert replay.feature.status == "unavailable"
    assert replay.feature.reason == "state_unavailable"
    assert replay.feature.next_action == "inspect"


def test_corrupt_route_fails_closed_without_new_effects(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    provider = MockLLMProvider([plan_response(), final_response()])
    first = _service(repo, config, provider).start(_start_request())
    route = _route(repo, first.feature.feature_id)
    route.write_text("{not json", encoding="utf-8")

    with pytest.raises(ServiceError) as corrupt:
        _service(repo, None).start(_start_request())
    assert corrupt.value.code == "state_unavailable"
    assert len(_worktree_paths(repo)) == 1


def test_archived_replay_reports_archived_snapshot(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    provider = MockLLMProvider([plan_response(), final_response()])
    first = _service(repo, config, provider).start(_start_request())
    session = FeatureSession(source_cwd=repo)
    session.cleanup_worktree(first.feature.feature_id, confirm=True)

    replay = _service(repo, None).start(_start_request())
    assert replay.disposition == "duplicate"
    assert replay.feature.status == "success"
    assert replay.feature.archived is True
    assert replay.feature.next_action == "none"


def test_marker_published_before_first_checkpoint_cancels_without_sends(
    tmp_path: Path,
):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    feature_id = _feature_id(repo)
    common = repo / ".git"
    expected = registry.worktree_parent(repo.resolve(), common) / feature_id
    registry.publish_cancel_marker(common, feature_id, worktree_root=str(expected))

    provider = MockLLMProvider([plan_response(), final_response()])
    result = _service(repo, config, provider).start(_start_request())
    assert result.disposition == "started"
    assert result.feature.status == "cancelled"
    assert provider.requests == []
    assert registry.read_cancel_marker(common, feature_id) is None


def test_start_requires_scope_permission_and_config(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    with pytest.raises(ServiceError) as forbidden:
        FeatureService(
            WorkspaceScope(repo, frozenset({"read"}), config)
        ).start(_start_request())
    assert forbidden.value.code == "forbidden"

    with pytest.raises(ServiceError) as missing_config:
        FeatureService(WorkspaceScope(repo, PERMS)).start(_start_request())
    assert missing_config.value.code == "configuration_required"
    assert _worktree_paths(repo) == []


def test_start_rejects_unknown_fields_before_creating_anything(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    with pytest.raises(ServiceError) as invalid:
        _service(repo, config).start(
            {**_start_request(), "authority": "root"}
        )
    assert invalid.value.code == "invalid_request"
    assert _worktree_paths(repo) == []


def test_uncertain_route_publication_never_dispatches(tmp_path: Path, monkeypatch):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    provider = MockLLMProvider([plan_response(), final_response()])
    monkeypatch.setattr(
        "lean_weave.worktree.registry._sync_directory", lambda _path: False
    )
    with pytest.raises(ServiceError) as uncertain:
        _service(repo, config, provider).start(_start_request())
    assert uncertain.value.code == "operation_uncertain"
    assert uncertain.value.feature_id == _feature_id(repo)
    assert provider.requests == []
    assert _worktree_paths(repo) == []

    monkeypatch.setattr(
        "lean_weave.worktree.registry._sync_directory", lambda _path: True
    )
    replay = _service(repo, None).start(_start_request())
    assert replay.disposition == "duplicate"
    assert replay.feature.status == "not_started"
    assert replay.feature.reason == "provisioning"
    assert provider.requests == []


def test_replay_does_not_rewrite_the_routing_record(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    provider = MockLLMProvider([plan_response(), final_response()])
    first = _service(repo, config, provider).start(_start_request())
    route = _route(repo, first.feature.feature_id)
    before = route.read_bytes()
    _service(repo, None).start(_start_request())
    assert route.read_bytes() == before
    payload = json.loads(before)
    assert payload["version"] == 2
    assert len(payload["submission_digest"]) == 64
