"""Owned-provider lifetime and synchronous interruption tests."""

from __future__ import annotations

import threading
from pathlib import Path

import pytest

from lean_weave.errors import ProviderError
from lean_weave.integration import FeatureService, ServiceError, WorkspaceScope
from lean_weave.providers.mock import MockLLMProvider
from lean_weave.workflow.session import FeatureSession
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
