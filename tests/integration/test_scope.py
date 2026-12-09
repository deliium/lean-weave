"""Workspace-scope and bounded-read tests for the integration service."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from lean_weave.errors import WorktreeError
from lean_weave.integration import FeatureService, ServiceError, WorkspaceScope
from lean_weave.providers.mock import MockLLMProvider
from lean_weave.workflow.session import FeatureSession
from lean_weave.workflow.state import JsonCheckpointStore
from lean_weave.worktree import registry
from lean_weave.worktree.manager import WorktreeManager

from .support import final_response, git, make_config, make_parser, make_repo, plan_response


def _start_feature(repo: Path, tmp_path: Path, *, mode: str = "auto"):
    parser = make_parser(tmp_path)
    config = make_config(tmp_path, parser)
    provider = MockLLMProvider(
        [plan_response()] + ([final_response()] if mode == "auto" else [])
    )
    session = FeatureSession(source_cwd=repo, llm_provider=provider)
    view = session.start("edit a", mode=mode, config_path=config)
    return session, config, provider, view


def _service(repo: Path, permissions=("read",)) -> FeatureService:
    return FeatureService(WorkspaceScope(repo, frozenset(permissions)))


def _routing_path(repo: Path, feature_id: str) -> Path:
    return registry.feature_routing_path(repo / ".git", feature_id)


def test_status_reads_one_managed_route_in_the_bound_checkout(tmp_path: Path):
    repo = make_repo(tmp_path)
    session, _config, provider, view = _start_feature(repo, tmp_path)
    service = _service(repo)
    status = service.status({"feature_id": view.feature_id})
    assert status.status == "success"
    assert status.stage == "done"
    assert status.reason == "completed"
    assert status.next_action == "result"
    assert status.archived is False
    assert len(provider.requests) == 2


def test_sibling_worktree_with_same_common_dir_cannot_read_the_feature(tmp_path: Path):
    repo = make_repo(tmp_path)
    _session, _config, _provider, view = _start_feature(repo, tmp_path)
    sibling = tmp_path / "sibling"
    git(repo, "worktree", "add", "-q", "-b", "sibling", str(sibling))
    sibling_service = _service(sibling)
    with pytest.raises(ServiceError) as missing:
        sibling_service.status({"feature_id": view.feature_id})
    assert missing.value.code == "not_found"

    own_service = _service(repo)
    assert own_service.status({"feature_id": view.feature_id}).status == "success"


def test_foreign_repository_and_missing_feature_are_not_found(tmp_path: Path):
    repo = make_repo(tmp_path)
    foreign = make_repo(tmp_path, name="foreign")
    service = _service(repo)
    with pytest.raises(ServiceError) as missing:
        service.status({"feature_id": "abc123"})
    assert missing.value.code == "not_found"
    with pytest.raises(ServiceError) as foreign_missing:
        _service(foreign).status({"feature_id": "abc123"})
    assert foreign_missing.value.code == "not_found"


def test_subdirectory_symlink_alias_and_replaced_root_are_invalid_scopes(tmp_path: Path):
    repo = make_repo(tmp_path)
    with pytest.raises(ServiceError) as subdir:
        _service(repo / "src")
    assert subdir.value.code == "invalid_scope"

    alias = tmp_path / "alias"
    alias.symlink_to(repo, target_is_directory=True)
    with pytest.raises(ServiceError) as symlinked:
        _service(alias)
    assert symlinked.value.code == "invalid_scope"

    service = _service(repo)
    moved = tmp_path / "moved"
    os.rename(repo, moved)
    repo.mkdir()
    with pytest.raises(ServiceError) as replaced:
        service.status({"feature_id": "abc123"})
    assert replaced.value.code == "invalid_scope"


def test_permissions_default_deny_and_match_capabilities(tmp_path: Path):
    repo = make_repo(tmp_path)
    service = _service(repo, permissions=("start_auto",))
    caps = service.capabilities()
    assert caps.operations == ["capabilities", "start"]
    assert caps.start_modes == ["auto"]
    with pytest.raises(ServiceError) as forbidden:
        service.status({"feature_id": "abc"})
    assert forbidden.value.code == "forbidden"

    read_service = _service(repo)
    assert read_service.capabilities().operations == [
        "capabilities",
        "diff",
        "result",
        "status",
    ]
    with pytest.raises(ServiceError) as unknown:
        FeatureService(WorkspaceScope(repo, frozenset({"admin"})))
    assert unknown.value.code == "invalid_scope"


def test_fresh_capabilities_and_missing_status_do_not_create_layout(tmp_path: Path):
    repo = make_repo(tmp_path)
    service = _service(repo)
    caps = service.capabilities()
    assert caps.start_modes == []
    with pytest.raises(ServiceError):
        service.status({"feature_id": "abc"})
    assert not (repo / ".git" / "lean-weave").exists()
    assert not (repo / ".lean-weave").exists()


def test_read_queries_never_scan_git_or_write_checkpoints(tmp_path: Path, monkeypatch):
    repo = make_repo(tmp_path)
    _session, _config, _provider, view = _start_feature(repo, tmp_path)
    service = _service(repo)

    import lean_weave.worktree.manager as manager_module

    def fail_status(*_args, **_kwargs):
        raise AssertionError("status must not scan the worktree")

    monkeypatch.setattr(manager_module, "read_status", fail_status)
    monkeypatch.setattr(
        JsonCheckpointStore,
        "save_checkpoint",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("no write")),
    )
    monkeypatch.setattr(
        JsonCheckpointStore,
        "create_checkpoint",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("no write")),
    )
    assert service.status({"feature_id": view.feature_id}).status == "success"


def test_unsafe_route_leaves_are_not_treated_as_absence(tmp_path: Path):
    repo = make_repo(tmp_path)
    _session, _config, _provider, view = _start_feature(repo, tmp_path)
    route = _routing_path(repo, view.feature_id)
    original = route.read_bytes()

    route.unlink()
    route.symlink_to(tmp_path / "canary.json")
    service = _service(repo)
    with pytest.raises(ServiceError) as linked:
        service.status({"feature_id": view.feature_id})
    assert linked.value.code == "state_unavailable"

    route.unlink()
    route.write_bytes(original + b" " * registry.MAX_ROUTING_BYTES)
    with pytest.raises(ServiceError) as oversized:
        service.status({"feature_id": view.feature_id})
    assert oversized.value.code == "state_unavailable"

    route.unlink()
    os.mkfifo(route)
    with pytest.raises(ServiceError) as fifo:
        service.status({"feature_id": view.feature_id})
    assert fifo.value.code == "state_unavailable"


def test_mismatched_cancel_marker_is_not_reported_as_absence(tmp_path: Path):
    repo = make_repo(tmp_path)
    _session, _config, _provider, view = _start_feature(repo, tmp_path)
    registry.publish_cancel_marker(
        repo / ".git", view.feature_id, worktree_root="/somewhere/else"
    )
    service = _service(repo)
    with pytest.raises(ServiceError) as corrupt:
        service.status({"feature_id": view.feature_id})
    assert corrupt.value.code == "state_unavailable"


def test_state_directory_symlink_is_refused(tmp_path: Path):
    repo = make_repo(tmp_path)
    _session, _config, _provider, view = _start_feature(repo, tmp_path)
    record = _session._manager.lookup(view.feature_id)
    worktree = Path(record.worktree_root)
    state = worktree / record.state_dir
    canary = tmp_path / "canary-state"
    canary.mkdir()
    os.rename(state, tmp_path / "real-state")
    state.symlink_to(canary, target_is_directory=True)

    service = _service(repo)
    with pytest.raises(ServiceError) as unsafe:
        service.status({"feature_id": view.feature_id})
    assert unsafe.value.code == "state_unavailable"
    assert list(canary.iterdir()) == []


def test_archived_terminal_record_stays_readable_after_cleanup(tmp_path: Path):
    repo = make_repo(tmp_path)
    session, _config, _provider, view = _start_feature(repo, tmp_path)
    assert view.status == "success"
    session.cleanup_worktree(view.feature_id, confirm=True)

    service = _service(repo)
    status = service.status({"feature_id": view.feature_id})
    assert status.status == "success"
    assert status.archived is True
    assert status.reason == "completed"
    assert status.next_action == "none"


def test_archive_parent_swap_is_refused_without_following_the_canary(tmp_path: Path):
    repo = make_repo(tmp_path)
    session, _config, _provider, view = _start_feature(repo, tmp_path)
    session.cleanup_worktree(view.feature_id, confirm=True)
    record = session._manager.lookup(view.feature_id)
    archive_root = Path(record.archive_root or "")
    archive_parent = archive_root.parent
    canary = tmp_path / "canary-archive"
    canary.mkdir()
    (canary / "marker.txt").write_text("do not read\n", encoding="utf-8")
    os.rename(archive_parent, tmp_path / "real-archive")
    archive_parent.symlink_to(canary, target_is_directory=True)

    service = _service(repo)
    with pytest.raises(ServiceError) as unsafe:
        service.status({"feature_id": view.feature_id})
    assert unsafe.value.code == "state_unavailable"
    assert (canary / "marker.txt").read_text(encoding="utf-8") == "do not read\n"


def test_review_pause_reports_review_before_pause_checkpoint(tmp_path: Path):
    repo = make_repo(tmp_path)
    _session, _config, _provider, view = _start_feature(repo, tmp_path, mode="review")
    assert view.status == "interrupted"
    service = _service(repo, permissions=("read", "approve"))
    status = service.status({"feature_id": view.feature_id})
    assert status.status == "interrupted"
    assert status.reason == "review_pending"
    assert status.next_action == "review"
    assert status.archived is False
    # The gate published just before the pause stays presentable.
    challenge = service.review_challenge({"feature_id": view.feature_id})
    assert challenge.token
    assert challenge.plan_digest.startswith("sha256:")


def test_publication_before_pause_checkpoint_projects_expiry(
    tmp_path: Path, monkeypatch
):
    import lean_weave.workflow.lifecycle as lifecycle
    from lean_weave.workflow.orchestrator import MinimalWorkflowOrchestrator
    from lean_weave.workflow.state import EffectKind, PendingEffect

    repo = make_repo(tmp_path)
    parser = make_parser(tmp_path)
    config = make_config(tmp_path, parser)
    clock = {"now": 1_700_000_000}
    monkeypatch.setattr(lifecycle, "_review_now_seconds", lambda: clock["now"])
    provider = MockLLMProvider([plan_response()])
    session = FeatureSession(source_cwd=repo, llm_provider=provider)

    class StopAfterPause(RuntimeError):
        pass

    original = MinimalWorkflowOrchestrator._interrupt

    def stop(self, reason: str, *, effect=None):
        if reason == "review_pending":
            raise StopAfterPause()
        return original(self, reason, effect=effect)

    monkeypatch.setattr(MinimalWorkflowOrchestrator, "_interrupt", stop)
    with pytest.raises(StopAfterPause):
        session.start("edit a", mode="review", config_path=config)
    monkeypatch.setattr(MinimalWorkflowOrchestrator, "_interrupt", original)

    ids = registry.list_routing_ids(repo / ".git")
    assert len(ids) == 1
    feature_id = ids[0]
    service = _service(repo, permissions=("read", "approve"))
    fresh = service.status({"feature_id": feature_id})
    assert fresh.reason == "review_pending"
    assert fresh.next_action == "review"
    assert service.review_challenge({"feature_id": feature_id}).token

    clock["now"] += lifecycle.REVIEW_TOKEN_LIFETIME_SECONDS
    expired = service.status({"feature_id": feature_id})
    assert expired.reason == "review_pending"
    assert expired.next_action == "inspect"
    with pytest.raises(ServiceError) as refused:
        service.review_challenge({"feature_id": feature_id})
    assert refused.value.code == "review_unavailable"

    record = session._manager.lookup(feature_id)
    store = JsonCheckpointStore(
        Path(record.worktree_root), state_dir=record.state_dir
    )
    envelope = store.load_checkpoint(feature_id)
    envelope.control.pending_effect = PendingEffect(
        kind=EffectKind.PATCH, operation_id="op-1"
    )
    store.save_checkpoint(envelope.state, envelope.control)
    unsafe = service.status({"feature_id": feature_id})
    assert unsafe.reason == "inspection_required"
    assert unsafe.next_action == "inspect"
    with pytest.raises(ServiceError) as inspection:
        service.review_challenge({"feature_id": feature_id})
    assert inspection.value.code == "inspection_required"
    assert len(provider.requests) == 1


def test_sibling_checkout_cannot_invoke_read_control_or_review_operations(
    tmp_path: Path,
):
    repo = make_repo(tmp_path)
    session, _config, provider, view = _start_feature(repo, tmp_path)
    sibling = tmp_path / "sibling"
    git(repo, "worktree", "add", "-q", "-b", "sibling", str(sibling))
    service = _service(
        sibling,
        permissions=("read", "resume", "approve", "cancel"),
    )
    record = session._manager.lookup(view.feature_id)
    checkpoint = (
        Path(record.worktree_root)
        / record.state_dir
        / "workflow"
        / f"{view.feature_id}.json"
    )
    before = checkpoint.read_bytes()

    operations = (
        lambda: service.status({"feature_id": view.feature_id}),
        lambda: service.result({"feature_id": view.feature_id}),
        lambda: service.diff({"feature_id": view.feature_id}),
        lambda: service.review_challenge({"feature_id": view.feature_id}),
        lambda: service.resume({"feature_id": view.feature_id}),
        lambda: service.cancel({"feature_id": view.feature_id}),
        lambda: service.decide_review(
            {
                "feature_id": view.feature_id,
                "decision": "approve",
                "plan_digest": "sha256:" + "a" * 64,
                "token": "t" * 16,
            }
        ),
    )
    for operation in operations:
        with pytest.raises(ServiceError) as refused:
            operation()
        assert refused.value.code == "not_found"
    assert checkpoint.read_bytes() == before
    assert len(provider.requests) == 2
    assert registry.read_cancel_marker(repo / ".git", view.feature_id) is None


def test_session_refuses_an_unbound_scoped_manager(tmp_path: Path):
    repo = make_repo(tmp_path)
    sibling = tmp_path / "sibling"
    git(repo, "worktree", "add", "-q", "-b", "sibling", str(sibling))
    with pytest.raises(WorktreeError, match="invalid_scoped_manager"):
        FeatureSession(
            source_cwd=repo,
            scoped_manager=WorktreeManager(sibling, scoped=True),
        )
    with pytest.raises(WorktreeError, match="invalid_scoped_manager"):
        FeatureSession(
            source_cwd=repo,
            scoped_manager=WorktreeManager(repo),
        )
