"""SDK-free tests for the MCP tool registry and public service translation."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import pytest

from lean_weave.adapters.mcp.tools import (
    ApprovalStatus,
    ToolListError,
    ToolRegistry,
)
from lean_weave.integration import FeatureService, ServiceError, WorkspaceScope
from lean_weave.integration.contracts import (
    Capabilities,
    FeatureDiff,
    FeatureResult,
    FeatureStatus,
    StartResult,
)
from lean_weave.providers.mock import MockLLMProvider
from lean_weave.workflow.session import FeatureSession
from lean_weave.worktree import registry as worktree_registry

from tests.integration.support import (
    final_response,
    make_config,
    make_parser,
    make_repo,
    plan_response,
)

ALL = frozenset(
    {"read", "start_auto", "start_review", "resume", "approve", "cancel"}
)
FULL_GRANTS = frozenset({"read", "start_review", "resume", "cancel"})
FEATURE_ID = "api-" + "a" * 64
KEY = "k" * 16


def _status(**overrides) -> FeatureStatus:
    values = {
        "api_version": 1,
        "feature_id": FEATURE_ID,
        "status": "in_progress",
        "stage": "implement",
        "reason": "run_in_progress",
        "next_action": "status",
        "cancel_requested": False,
        "archived": False,
    }
    values.update(overrides)
    return FeatureStatus(**values)


def _capabilities(
    *,
    operations: list[str] | None = None,
    start_modes: list[str] | None = None,
) -> Capabilities:
    return Capabilities(
        execution="synchronous",
        operations=operations
        or ["capabilities", "diff", "result", "status", "start", "resume", "cancel"],
        start_modes=start_modes if start_modes is not None else ["auto", "review"],
        new_start_requires_config=True,
        execution_config_bound=True,
        diff_kind="path_metadata",
        deadline="operation_limits",
        durable_jobs=False,
    )


class RecordingService:
    def __init__(self, *, caps=None, results=None, errors=None):
        self.calls: list[tuple[str, dict]] = []
        self.caps = caps or _capabilities()
        self.results = results or {}
        self.errors = errors or {}

    def capabilities(self):
        return self.caps

    def _record(self, name: str, request):
        self.calls.append((name, dict(request)))
        if name in self.errors:
            raise self.errors[name]
        if name in self.results:
            return self.results[name]
        if name == "start":
            return StartResult(feature=_status(), disposition="started")
        if name == "status":
            return _status()
        if name in {"resume", "cancel"}:
            return _status()
        if name == "result":
            return FeatureResult(
                feature=_status(),
                usage=None,
                usage_source="unavailable",
                verification=None,
                tasks=[],
                truncated=False,
            )
        if name == "diff":
            return FeatureDiff(
                feature_id=FEATURE_ID, availability="clean", entries=[], truncated=False
            )
        raise AssertionError(name)

    def start(self, request):
        return self._record("start", request)

    def status(self, request):
        return self._record("status", request)

    def result(self, request):
        return self._record("result", request)

    def diff(self, request):
        return self._record("diff", request)

    def resume(self, request):
        return self._record("resume", request)

    def cancel(self, request):
        return self._record("cancel", request)


def _registry(service, grants=FULL_GRANTS) -> ToolRegistry:
    return ToolRegistry.from_service(service, grants)


def test_registry_intersects_grants_with_capabilities():
    service = RecordingService()
    full = _registry(service)
    assert [tool["name"] for tool in full.descriptors()] == [
        "start",
        "status",
        "result",
        "diff",
        "resume",
        "cancel",
        "approval_status",
    ]
    read_only = _registry(service, {"read"})
    assert [tool["name"] for tool in read_only.descriptors()] == [
        "status",
        "result",
        "diff",
        "approval_status",
    ]
    review_only = RecordingService(caps=_capabilities(start_modes=["auto"]))
    names = [tool["name"] for tool in _registry(review_only).descriptors()]
    assert "start" not in names
    assert "status" in names


def test_descriptors_narrow_start_mode_and_keep_strictness():
    service = RecordingService()
    descriptors = {tool["name"]: tool for tool in _registry(service).descriptors()}
    start = descriptors["start"]
    assert start["inputSchema"]["additionalProperties"] is False
    assert start["inputSchema"]["properties"]["mode"]["enum"] == ["review"]
    assert start["outputSchema"]["title"] == "StartResult"
    for name in ("status", "result", "diff", "resume", "cancel", "approval_status"):
        assert descriptors[name]["inputSchema"]["additionalProperties"] is False
    approval_schema = descriptors["approval_status"]["outputSchema"]
    assert set(approval_schema["properties"]) == {
        "api_version",
        "feature_id",
        "status",
        "reason",
        "next_action",
        "cancel_requested",
        "archived",
    }


def test_each_granted_tool_delegates_exactly_once():
    service = RecordingService()
    registry = _registry(service)
    requests = {
        "start": {
            "api_version": 1,
            "description": "edit a",
            "mode": "review",
            "idempotency_key": KEY,
        },
        "status": {"api_version": 1, "feature_id": FEATURE_ID},
        "result": {"api_version": 1, "feature_id": FEATURE_ID, "limit": 7},
        "diff": {"api_version": 1, "feature_id": FEATURE_ID, "limit": 9},
        "resume": {"api_version": 1, "feature_id": FEATURE_ID},
        "cancel": {"api_version": 1, "feature_id": FEATURE_ID},
        "approval_status": {"api_version": 1, "feature_id": FEATURE_ID},
    }
    expected = {
        "start": "start",
        "status": "status",
        "result": "result",
        "diff": "diff",
        "resume": "resume",
        "cancel": "cancel",
        "approval_status": "status",
    }
    for name, request in requests.items():
        service.calls.clear()
        result = registry.dispatch(name, request)
        assert result.is_error is False, (name, result)
        assert service.calls == [(expected[name], request)]
    assert service.calls == [("status", requests["approval_status"])]


def test_unknown_ungranted_and_review_decision_tools_are_forbidden():
    service = RecordingService()
    registry = _registry(service, {"read"})
    for name in ("approve", "decide_review", "review_challenge", "start", "resume"):
        result = registry.dispatch(name, {"feature_id": FEATURE_ID})
        assert result.is_error is True
        assert result.structured_content["code"] == "forbidden"
    assert service.calls == []


def test_explicit_auto_mode_is_refused_before_dispatch():
    service = RecordingService(caps=_capabilities(start_modes=["auto"]))
    registry = _registry(service)
    result = registry.dispatch(
        "start",
        {
            "description": "edit a",
            "mode": "auto",
            "idempotency_key": KEY,
        },
    )
    assert result.is_error is True
    assert result.structured_content["code"] == "forbidden"
    assert service.calls == []


def test_invalid_envelopes_and_continuations_do_not_reach_service():
    service = RecordingService()
    registry = _registry(service)
    for arguments in ([], "payload", 1, {"inputResponses": []}, {"requestState": "x"}):
        result = registry.dispatch("status", arguments)
        assert result.is_error is True
        assert result.structured_content["code"] == "invalid_request"
    assert service.calls == []


def test_oversize_arguments_do_not_reach_service():
    service = RecordingService()
    registry = _registry(service)
    result = registry.dispatch("status", {"feature_id": "x" * 40_000})
    assert result.is_error is True
    assert result.structured_content["code"] == "invalid_request"
    assert service.calls == []


def test_discovery_rejects_cursor():
    registry = _registry(RecordingService())
    with pytest.raises(ToolListError) as rejected:
        registry.descriptors(cursor="next-page")
    assert rejected.value.code == "invalid_params"


def test_service_errors_are_fixed_and_safe():
    busy = RecordingService(errors={"cancel": ServiceError("busy")})
    result = _registry(busy).dispatch("cancel", {"feature_id": FEATURE_ID})
    assert result.is_error is True
    assert result.structured_content == {
        "code": "busy",
        "message": "Feature is busy",
        "retryable": True,
    }

    uncertain = RecordingService(
        errors={"start": ServiceError("operation_uncertain", feature_id=FEATURE_ID)}
    )
    started = _registry(uncertain).dispatch(
        "start",
        {"description": "edit a", "mode": "review", "idempotency_key": KEY},
    )
    assert started.structured_content["code"] == "operation_uncertain"
    assert started.structured_content["feature_id"] == FEATURE_ID
    assert started.structured_content["retryable"] is False

    leaked = RecordingService(errors={"status": RuntimeError("SECRET_CANARY")})
    failed = _registry(leaked).dispatch("status", {"feature_id": FEATURE_ID})
    assert failed.structured_content["code"] == "operation_failed"
    assert "SECRET_CANARY" not in json.dumps(failed.structured_content)


def test_changed_refusal_codes_are_fixed_and_not_retryable():
    for code in (
        "approval_conflict",
        "review_unavailable",
        "inspection_required",
    ):
        service = RecordingService(errors={"cancel": ServiceError(code)})
        result = _registry(service).dispatch("cancel", {"feature_id": FEATURE_ID})
        assert result.is_error is True
        assert result.structured_content["code"] == code
        assert result.structured_content["message"]
        assert result.structured_content["retryable"] is False


def test_status_with_cancel_requested_stays_a_business_outcome():
    service = RecordingService(
        results={"status": _status(cancel_requested=True)}
    )
    result = _registry(service).dispatch("status", {"feature_id": FEATURE_ID})
    assert result.is_error is False
    assert result.structured_content["cancel_requested"] is True


def test_oversize_or_broken_projection_is_a_fixed_failure():
    class Fake:
        def __init__(self, payload):
            self.payload = payload

        def model_dump(self, *, mode):
            return self.payload

    oversize = RecordingService(results={"status": Fake({"data": "x" * 70_000})})
    result = _registry(oversize).dispatch("status", {"feature_id": FEATURE_ID})
    assert result.is_error is True
    assert result.structured_content["code"] == "operation_failed"

    broken = RecordingService(results={"status": object()})
    failed = _registry(broken).dispatch("status", {"feature_id": FEATURE_ID})
    assert failed.structured_content["code"] == "operation_failed"


def test_business_failure_status_is_a_successful_tool_result():
    failed_status = _status(
        status="failed", reason="inspection_required", next_action="inspect"
    )
    service = RecordingService(results={"status": failed_status})
    result = _registry(service).dispatch("status", {"feature_id": FEATURE_ID})
    assert result.is_error is False
    assert result.structured_content["status"] == "failed"
    assert result.structured_content["reason"] == "inspection_required"


def test_approval_status_projection_omits_stage_and_secrets():
    status = _status(
        status="interrupted",
        stage="plan",
        reason="review_pending",
        next_action="review",
        cancel_requested=True,
    )
    service = RecordingService(results={"status": status})
    result = _registry(service).dispatch(
        "approval_status", {"feature_id": FEATURE_ID}
    )
    assert result.is_error is False
    assert set(result.structured_content) == {
        "api_version",
        "feature_id",
        "status",
        "reason",
        "next_action",
        "cancel_requested",
        "archived",
    }
    assert "stage" not in result.structured_content
    assert result.structured_content["cancel_requested"] is True


# ---------------------------------------------------------------------------
# Real service integration
# ---------------------------------------------------------------------------


def _config(tmp_path: Path) -> Path:
    return make_config(tmp_path, make_parser(tmp_path))


def _service(repo: Path, config: Path | None, provider=None, perms=ALL) -> FeatureService:
    return FeatureService(
        WorkspaceScope(repo, frozenset(perms), config), llm_provider=provider
    )


def _real_registry(repo: Path, config: Path | None, provider=None, perms=ALL):
    service = _service(repo, config, provider, perms)
    return service, ToolRegistry.from_service(service, perms & FULL_GRANTS)


def _start_review(repo: Path, config: Path):
    provider = MockLLMProvider([plan_response()])
    service, registry = _real_registry(repo, config, provider)
    result = registry.dispatch(
        "start",
        {"description": "edit a", "mode": "review", "idempotency_key": KEY},
    )
    assert result.is_error is False, result
    feature_id = result.structured_content["feature"]["feature_id"]
    return feature_id, provider, service, registry


def test_real_start_status_result_diff_and_approval(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    feature_id, provider, _service_, registry = _start_review(repo, config)
    assert len(provider.requests) == 1
    started = registry.dispatch("status", {"feature_id": feature_id})
    assert started.is_error is False
    assert started.structured_content["reason"] == "review_pending"

    result = registry.dispatch("result", {"feature_id": feature_id, "limit": 2})
    assert result.is_error is False
    assert result.structured_content["feature"]["feature_id"] == feature_id

    diff = registry.dispatch("diff", {"feature_id": feature_id})
    assert diff.is_error is False
    assert diff.structured_content["entries"] == []

    approval = registry.dispatch("approval_status", {"feature_id": feature_id})
    assert approval.is_error is False
    assert set(approval.structured_content) == set(
        ApprovalStatus.model_json_schema()["properties"]
    )
    assert approval.structured_content["reason"] == "review_pending"
    assert len(provider.requests) == 1


def test_real_foreign_workspace_and_invalid_identity_refuse(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    feature_id, provider, _service_, _registry_ = _start_review(repo, config)
    other = make_repo(tmp_path, name="other")
    _other_service, other_registry = _real_registry(other, None, perms={"read"})
    refused = other_registry.dispatch("status", {"feature_id": feature_id})
    assert refused.is_error is True
    assert refused.structured_content["code"] == "not_found"
    assert len(provider.requests) == 1


def test_real_version_limit_and_authority_validation(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    feature_id, provider, _service_, registry = _start_review(repo, config)

    unsupported = registry.dispatch(
        "status", {"feature_id": feature_id, "api_version": 999}
    )
    assert unsupported.structured_content["code"] == "unsupported_version"
    for bad_version in (True, 1.0, "1", None):
        invalid = registry.dispatch(
            "status", {"feature_id": feature_id, "api_version": bad_version}
        )
        assert invalid.structured_content["code"] == "invalid_request", bad_version
    for bad_limit in (0, 33, True, "32"):
        invalid = registry.dispatch(
            "result", {"feature_id": feature_id, "limit": bad_limit}
        )
        assert invalid.structured_content["code"] == "invalid_request", bad_limit
    bad_id = registry.dispatch("status", {"feature_id": "../../etc/passwd"})
    assert bad_id.structured_content["code"] == "invalid_request"
    authority = registry.dispatch(
        "status", {"feature_id": feature_id, "permissions": ["read"]}
    )
    assert authority.structured_content["code"] == "invalid_request"
    assert len(provider.requests) == 1


def test_real_start_keyed_duplicate_and_conflict(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    _feature_id, provider, _service_, registry = _start_review(repo, config)
    same = registry.dispatch(
        "start",
        {"description": "edit a", "mode": "review", "idempotency_key": KEY},
    )
    assert same.is_error is False
    assert same.structured_content["disposition"] == "duplicate"
    conflict = registry.dispatch(
        "start",
        {"description": "edit b", "mode": "review", "idempotency_key": KEY},
    )
    assert conflict.structured_content["code"] == "idempotency_conflict"
    assert len(provider.requests) == 1


def test_real_pending_resume_and_marker_snapshot_have_zero_new_sends(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    feature_id, provider, _service_, registry = _start_review(repo, config)
    resumed = registry.dispatch("resume", {"feature_id": feature_id})
    assert resumed.is_error is False
    assert resumed.structured_content["reason"] == "review_pending"
    assert len(provider.requests) == 1

    record = FeatureSession(source_cwd=repo)._manager.lookup(feature_id)
    worktree_registry.publish_cancel_marker(
        repo / ".git", feature_id, worktree_root=record.worktree_root
    )
    approval = registry.dispatch("approval_status", {"feature_id": feature_id})
    assert approval.is_error is False
    assert approval.structured_content["cancel_requested"] is True
    assert approval.structured_content["reason"] == "review_pending"
    assert len(provider.requests) == 1


def test_real_archived_approval_is_read_only(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    provider = MockLLMProvider([plan_response(), final_response()])
    service = _service(repo, config, provider)
    started = service.start(
        {"description": "edit a", "mode": "auto", "idempotency_key": KEY}
    )
    feature_id = started.feature.feature_id
    FeatureSession(source_cwd=repo).cleanup_worktree(feature_id, confirm=True)

    read_service = _service(repo, None, perms={"read"})
    registry = ToolRegistry.from_service(read_service, {"read"})
    approval = registry.dispatch("approval_status", {"feature_id": feature_id})
    assert approval.is_error is False
    assert approval.structured_content["archived"] is True
    assert approval.structured_content["next_action"] == "none"


def test_real_output_and_adapter_logs_have_no_canaries(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    canary = "SECRET_CANARY_abc123"
    path_canary = "/home/deliium/private/source.py"
    provider = MockLLMProvider([plan_response()])
    service, registry = _real_registry(repo, config, provider)
    with caplog.at_level(logging.DEBUG, logger="adapters.mcp.tools"):
        started = registry.dispatch(
            "start",
            {
                "description": f"edit a {canary} {path_canary}",
                "mode": "review",
                "idempotency_key": KEY,
            },
        )
        assert started.is_error is False
        feature_id = started.structured_content["feature"]["feature_id"]
        payloads = [
            started.structured_content,
            registry.dispatch("status", {"feature_id": feature_id}).structured_content,
            registry.dispatch("result", {"feature_id": feature_id}).structured_content,
            registry.dispatch("diff", {"feature_id": feature_id}).structured_content,
            registry.dispatch(
                "approval_status", {"feature_id": feature_id}
            ).structured_content,
        ]
    serialized = json.dumps(payloads)
    assert canary not in serialized
    assert path_canary not in serialized
    adapter_logs = "\n".join(
        record.getMessage()
        for record in caplog.records
        if record.name == "adapters.mcp.tools"
    )
    assert canary not in adapter_logs
    assert path_canary not in adapter_logs


def test_real_description_byte_boundary(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    provider = MockLLMProvider([plan_response()])
    service, registry = _real_registry(repo, config, provider)
    exact = "x" * 4_096
    started = registry.dispatch(
        "start", {"description": exact, "mode": "review", "idempotency_key": KEY}
    )
    assert started.is_error is False, started
    assert len(provider.requests) == 1

    too_large = registry.dispatch(
        "start",
        {
            "description": "x" * 4_097,
            "mode": "review",
            "idempotency_key": "j" * 16,
        },
    )
    assert too_large.structured_content["code"] == "invalid_request"
    assert len(worktree_registry.list_routing_ids(repo / ".git")) == 1
    assert len(provider.requests) == 1
