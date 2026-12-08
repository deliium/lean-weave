"""Owned-provider lifetime and synchronous interruption tests."""

from __future__ import annotations

import threading
from pathlib import Path

import pytest

from lean_weave.errors import ProviderError, WorktreeError
from lean_weave.integration import FeatureService, ServiceError, WorkspaceScope
from lean_weave.providers.mock import MockLLMProvider
from lean_weave.schemas import Stage
from lean_weave.workflow.session import FeatureSession
from lean_weave.workflow.state import JsonCheckpointStore
from lean_weave.worktree import registry

from .support import final_response, make_config, make_parser, make_repo, plan_response

ALL = frozenset({"read", "start_auto", "start_review", "resume", "approve", "cancel"})
KEY = "k" * 16


def _config(tmp_path: Path) -> Path:
    return make_config(tmp_path, make_parser(tmp_path))


def _service(repo: Path, config: Path | None, provider=None) -> FeatureService:
    return FeatureService(
        WorkspaceScope(repo, ALL, config), llm_provider=provider
    )


class _OwnedProvider(MockLLMProvider):
    def __init__(self, script, *, close_error: bool = False):
        super().__init__(script)
        self.closed = False
        self.close_error = close_error

    def close(self) -> None:
        self.closed = True
        if self.close_error:
            raise RuntimeError("close failed")


class _BlockingProvider(MockLLMProvider):
    def __init__(self, script, entered: threading.Event, release: threading.Event):
        super().__init__(script)
        self._entered = entered
        self._release = release
        self._blocked = False

    def complete(self, request):
        if not self._blocked:
            self._blocked = True
            self._entered.set()
            if not self._release.wait(timeout=10):
                raise ProviderError("blocked_timeout")
        return super().complete(request)


def test_owned_provider_is_closed_and_injected_provider_is_not(
    tmp_path: Path, monkeypatch
):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    created: list[_OwnedProvider] = []

    def factory(context, **kwargs):
        provider = _OwnedProvider([plan_response(), final_response()])
        created.append(provider)
        return provider

    monkeypatch.setattr("lean_weave.app.create_llm_provider", factory)
    result = _service(repo, config).start(
        {"description": "edit a", "mode": "auto", "idempotency_key": KEY}
    )
    assert result.feature.status == "success"
    assert created and created[0].closed is True

    injected = _OwnedProvider([plan_response(), final_response()])
    FeatureService(
        WorkspaceScope(repo, ALL, config), llm_provider=injected
    ).start(
        {"description": "edit a", "mode": "auto", "idempotency_key": "j" * 16}
    )
    assert injected.closed is False


def test_provider_close_failure_does_not_overwrite_the_outcome(tmp_path: Path, monkeypatch):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    created: list[_OwnedProvider] = []

    def factory(context, **kwargs):
        provider = _OwnedProvider(
            [plan_response(), final_response()], close_error=True
        )
        created.append(provider)
        return provider

    monkeypatch.setattr("lean_weave.app.create_llm_provider", factory)
    result = _service(repo, config).start(
        {"description": "edit a", "mode": "auto", "idempotency_key": KEY}
    )
    assert result.feature.status == "success"
    assert created[0].closed is True


def test_provider_error_is_a_business_status_not_a_service_error(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = make_config(
        tmp_path,
        make_parser(tmp_path),
        extra=("workflow:", "  max_plan_calls: 4"),
    )
    failing = MockLLMProvider([ProviderError("provider_timeout")])
    result = _service(repo, config, failing).start(
        {"description": "edit a", "mode": "auto", "idempotency_key": KEY}
    )
    assert result.feature.status == "interrupted"
    assert result.feature.reason == "provider_error"
    assert result.feature.next_action == "resume"
    assert len(failing.requests) == 1

    resumed = _service(
        repo, config, MockLLMProvider([plan_response(), final_response()])
    ).resume({"feature_id": result.feature.feature_id})
    assert resumed.status == "success"


def test_blocked_provider_leaves_lease_held_and_cancel_publishes_intent(
    tmp_path: Path,
):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    entered = threading.Event()
    release = threading.Event()
    provider = _BlockingProvider(
        [plan_response(), final_response()], entered, release
    )
    result: dict[str, object] = {}

    def run_start():
        try:
            result["status"] = _service(repo, config, provider).start(
                {"description": "edit a", "mode": "auto", "idempotency_key": KEY}
            )
        except BaseException as exc:  # pragma: no cover - surfaced below
            result["error"] = exc

    thread = threading.Thread(target=run_start)
    thread.start()
    try:
        assert entered.wait(timeout=10)
        # The feature ID is only known after start; discover it from routing.
        common = repo / ".git"
        ids = registry.list_routing_ids(common)
        assert len(ids) == 1
        pending = _service(repo, None).cancel({"feature_id": ids[0]})
        assert pending.cancel_requested is True
        assert pending.status in {"in_progress", "interrupted"}
        assert pending.status != "cancelled"
        assert registry.read_cancel_marker(common, ids[0]) is not None
    finally:
        release.set()
        thread.join(timeout=20)
    assert "error" not in result, result.get("error")
    started = result["status"]
    assert started.feature.status == "cancelled"
    assert len(provider.requests) == 1
    final = _service(repo, None).status(
        {"feature_id": started.feature.feature_id}
    )
    assert final.status == "cancelled"
    assert final.cancel_requested is False


def test_keyboard_interrupt_propagates_and_releases_leases(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)

    class Interrupting(MockLLMProvider):
        def complete(self, request):
            raise KeyboardInterrupt()

    with pytest.raises(KeyboardInterrupt):
        _service(repo, config, Interrupting([])).start(
            {"description": "edit a", "mode": "auto", "idempotency_key": KEY}
        )
    common = repo / ".git"
    ids = registry.list_routing_ids(common)
    assert len(ids) == 1
    manager = FeatureSession(source_cwd=repo)._manager
    with manager.lease(ids[0]):
        pass
    status = _service(repo, None).status({"feature_id": ids[0]})
    assert status.status in {"interrupted", "in_progress", "unavailable"}


def _interrupted_at_implement(repo: Path, config: Path) -> str:
    """Start auto, succeed at planning, then interrupt at the implement send."""

    result = _service(
        repo,
        config,
        MockLLMProvider([plan_response(), ProviderError("boom")]),
    ).start({"description": "edit a", "mode": "auto", "idempotency_key": KEY})
    assert result.feature.status == "interrupted"
    return result.feature.feature_id


def _envelope(repo: Path, feature_id: str):
    record = FeatureSession(source_cwd=repo)._manager.lookup(feature_id)
    store = JsonCheckpointStore(Path(record.worktree_root), state_dir=record.state_dir)
    return record, store.load_checkpoint(feature_id)


def _write_marker(common: Path, feature_id: str, payload: str) -> None:
    path = registry.cancel_marker_path(common, feature_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(payload, encoding="utf-8")


def _resume_in_thread(repo: Path, config: Path, feature_id: str, provider):
    outcome: dict[str, object] = {}

    def run():
        try:
            outcome["status"] = _service(repo, config, provider).resume(
                {"feature_id": feature_id}
            )
        except ServiceError as exc:
            outcome["error"] = exc

    thread = threading.Thread(target=run)
    thread.start()
    return outcome, thread


def test_active_resume_malformed_marker_stops_for_inspection(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    feature_id = _interrupted_at_implement(repo, config)
    entered = threading.Event()
    release = threading.Event()
    provider = _BlockingProvider([final_response()], entered, release)
    outcome, thread = _resume_in_thread(repo, config, feature_id, provider)
    try:
        assert entered.wait(timeout=10)
        _write_marker(repo / ".git", feature_id, "{not json")
    finally:
        release.set()
        thread.join(timeout=20)
    assert not thread.is_alive()

    error = outcome.get("error")
    assert isinstance(error, ServiceError)
    assert error.code == "state_unavailable"
    assert len(provider.requests) == 1
    _record, envelope = _envelope(repo, feature_id)
    assert envelope.state.stage is Stage.INTERRUPTED
    assert envelope.control.terminal_status.value == "interrupted"
    with pytest.raises(WorktreeError):
        registry.read_cancel_marker(repo / ".git", feature_id)


def test_active_resume_wrong_worktree_marker_stops_for_inspection(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    feature_id = _interrupted_at_implement(repo, config)
    record, _envelope_before = _envelope(repo, feature_id)
    entered = threading.Event()
    release = threading.Event()
    provider = _BlockingProvider([final_response()], entered, release)
    outcome, thread = _resume_in_thread(repo, config, feature_id, provider)
    try:
        assert entered.wait(timeout=10)
        _write_marker(
            repo / ".git",
            feature_id,
            '{"version": 1, "feature_id": "'
            + feature_id
            + '", "worktree_root": "/somewhere/else"}',
        )
    finally:
        release.set()
        thread.join(timeout=20)
    assert not thread.is_alive()

    error = outcome.get("error")
    assert isinstance(error, ServiceError)
    assert error.code == "state_unavailable"
    assert len(provider.requests) == 1
    _record, envelope = _envelope(repo, feature_id)
    assert envelope.state.stage is Stage.INTERRUPTED
    assert envelope.control.terminal_status.value == "interrupted"
    marker = registry.read_cancel_marker(repo / ".git", feature_id)
    assert marker is not None
    assert marker["worktree_root"] == "/somewhere/else"
    assert Path(record.worktree_root).resolve() != Path("/somewhere/else")


def test_active_resume_valid_marker_still_cancels(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    feature_id = _interrupted_at_implement(repo, config)
    record, _envelope_before = _envelope(repo, feature_id)
    entered = threading.Event()
    release = threading.Event()
    provider = _BlockingProvider([final_response()], entered, release)
    outcome, thread = _resume_in_thread(repo, config, feature_id, provider)
    try:
        assert entered.wait(timeout=10)
        registry.publish_cancel_marker(
            repo / ".git", feature_id, worktree_root=record.worktree_root
        )
    finally:
        release.set()
        thread.join(timeout=20)
    assert not thread.is_alive()

    assert "error" not in outcome, outcome.get("error")
    status = outcome["status"]
    assert status.status == "cancelled"
    assert status.cancel_requested is False
    assert len(provider.requests) == 1
    assert registry.read_cancel_marker(repo / ".git", feature_id) is None


def test_active_resume_without_marker_completes(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    feature_id = _interrupted_at_implement(repo, config)
    provider = MockLLMProvider([final_response()])
    status = _service(repo, config, provider).resume({"feature_id": feature_id})
    assert status.status == "success"
    assert len(provider.requests) == 1


class _BlockAtProvider(MockLLMProvider):
    def __init__(self, script, *, block_at: int, entered, release):
        super().__init__(script)
        self._block_at = block_at
        self._entered = entered
        self._release = release
        self._calls = 0

    def complete(self, request):
        self._calls += 1
        if self._calls == self._block_at:
            self._entered.set()
            if not self._release.wait(timeout=10):
                raise ProviderError("blocked_timeout")
        return super().complete(request)


def test_active_start_malformed_marker_stops_after_plan_boundary(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    entered = threading.Event()
    release = threading.Event()
    provider = _BlockAtProvider(
        [plan_response(), final_response()],
        block_at=2,
        entered=entered,
        release=release,
    )
    outcome: dict[str, object] = {}

    def run():
        try:
            outcome["res"] = _service(repo, config, provider).start(
                {"description": "edit a", "mode": "auto", "idempotency_key": KEY}
            )
        except ServiceError as exc:
            outcome["error"] = exc

    thread = threading.Thread(target=run)
    thread.start()
    try:
        assert entered.wait(timeout=10)
        common = repo / ".git"
        ids = registry.list_routing_ids(common)
        assert len(ids) == 1
        feature_id = ids[0]
        _write_marker(common, feature_id, "{not json")
    finally:
        release.set()
        thread.join(timeout=20)
    assert not thread.is_alive()

    assert isinstance(outcome.get("error"), ServiceError)
    assert len(provider.requests) == 2
    _record, envelope = _envelope(repo, feature_id)
    assert envelope.state.stage is Stage.INTERRUPTED
    assert envelope.control.terminal_status.value == "interrupted"
    with pytest.raises(WorktreeError):
        registry.read_cancel_marker(common, feature_id)
