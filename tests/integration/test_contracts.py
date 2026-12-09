"""Boundary tests for the versioned integration contracts."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from lean_weave.integration import (
    API_VERSION,
    DiffRequest,
    FeatureRequest,
    FeatureStatus,
    ResultRequest,
    ReviewDecisionRequest,
    ServiceError,
    StartRequest,
)
from lean_weave.integration.contracts import compact_json_bytes, require_exact
from lean_weave.integration.service import FeatureService, WorkspaceScope

from .support import make_repo

DIGEST = "sha256:" + "a" * 64


def _start(**overrides):
    values = {
        "description": "edit a",
        "mode": "auto",
        "idempotency_key": "k" * 16,
    }
    values.update(overrides)
    return StartRequest(**values)


def test_valid_requests_round_trip_through_json_mappings():
    start = _start()
    payload = start.model_dump(mode="json")
    assert payload == {
        "api_version": 1,
        "description": "edit a",
        "mode": "auto",
        "idempotency_key": "k" * 16,
    }
    assert StartRequest.model_validate(payload) == start
    assert json.loads(json.dumps(payload))["api_version"] == API_VERSION

    feature = FeatureRequest(feature_id="abc-123")
    assert feature.model_dump(mode="json") == {"api_version": 1, "feature_id": "abc-123"}
    assert ResultRequest(feature_id="abc").model_dump(mode="json")["limit"] == 32
    assert DiffRequest(feature_id="abc", limit=3).limit == 3

    decision = ReviewDecisionRequest(
        feature_id="abc", decision="approve", plan_digest=DIGEST, token="t" * 16
    )
    assert decision.decision == "approve"
    assert decision.model_dump(mode="json")["plan_digest"] == DIGEST
    assert "t" * 16 not in repr(decision)
    assert decision.model_dump(mode="json")["token"] == "t" * 16


def test_omitted_version_defaults_to_one():
    assert FeatureRequest(feature_id="abc").api_version == 1
    assert FeatureRequest.model_validate({"feature_id": "abc"}).api_version == 1


@pytest.mark.parametrize("value", [True, False, 1.0, "1", None])
def test_ill_typed_or_unsupported_api_version_is_rejected_at_construction(value):
    with pytest.raises(ValidationError):
        FeatureRequest.model_validate({"feature_id": "abc", "api_version": value})


def test_unsupported_integer_version_is_rejected_at_construction():
    with pytest.raises(ValidationError):
        FeatureRequest.model_validate({"feature_id": "abc", "api_version": 2})


def test_extra_and_missing_fields_are_rejected():
    with pytest.raises(ValidationError):
        StartRequest.model_validate(
            {
                "description": "x",
                "mode": "auto",
                "idempotency_key": "k" * 16,
                "authority": "root",
            }
        )
    with pytest.raises(ValidationError):
        FeatureRequest.model_validate({"feature_id": "abc", "path": "/tmp"})
    with pytest.raises(ValidationError):
        FeatureRequest.model_validate({})
    with pytest.raises(ValidationError):
        StartRequest.model_validate(
            {"description": "x", "mode": "auto"}
        )


@pytest.mark.parametrize(
    "description",
    ["", "   ", "x\x00y", "\ud800"],
)
def test_invalid_descriptions_are_rejected(description):
    with pytest.raises(ValidationError):
        _start(description=description)


def test_description_is_trimmed_and_byte_bounded():
    trimmed = _start(description="  edit a  ")
    assert trimmed.description == "edit a"
    # 2048 two-byte characters fit exactly; one more does not.
    _start(description="é" * 2048)
    with pytest.raises(ValidationError):
        _start(description="é" * 2049)


@pytest.mark.parametrize(
    "key",
    ["short", "k" * 15, "k" * 129, "bad key!", "key/with/slash"],
)
def test_idempotency_key_shape_is_enforced(key):
    with pytest.raises(ValidationError):
        _start(idempotency_key=key)


def test_idempotency_key_accepts_safe_high_entropy_shape():
    assert _start(idempotency_key="A-z_0" + "x" * 11).idempotency_key


@pytest.mark.parametrize(
    "feature_id",
    ["", " ", "../escape", "a/b", "a\\b", "__llm_probe__", "a" * 129, "a\x00b"],
)
def test_feature_ids_use_the_existing_safe_contract(feature_id):
    with pytest.raises(ValidationError):
        FeatureRequest(feature_id=feature_id)


@pytest.mark.parametrize("mode", ["manual", "AUTO", "", None])
def test_mode_is_a_required_closed_literal(mode):
    with pytest.raises(ValidationError):
        _start(mode=mode)


def test_review_decision_rejects_raw_authority_and_non_approval():
    with pytest.raises(ValidationError):
        ReviewDecisionRequest(
            feature_id="abc",
            decision="reject",
            plan_digest=DIGEST,
            token="t" * 16,
        )
    with pytest.raises(ValidationError):
        ReviewDecisionRequest.model_validate(
            {
                "feature_id": "abc",
                "decision": "approve",
                "plan_digest": DIGEST,
                "token": "t" * 16,
                "authority": "admin",
            }
        )
    with pytest.raises(ValidationError):
        ReviewDecisionRequest(
            feature_id="abc",
            decision="approve",
            plan_digest="sha256:not-hex",
            token="t" * 16,
        )


def test_limit_is_strict_and_bounded():
    for value in (0, 33, True, 1.0, "3"):
        with pytest.raises(ValidationError):
            ResultRequest.model_validate({"feature_id": "abc", "limit": value})


def test_require_exact_rejects_siblings_subclasses_and_tampered_instances():
    class Sibling(FeatureRequest):
        pass

    with pytest.raises(ServiceError) as sibling:
        require_exact(FeatureRequest, Sibling(feature_id="abc"))
    assert sibling.value.code == "invalid_request"

    with pytest.raises(ServiceError):
        require_exact(FeatureRequest, DiffRequest(feature_id="abc"))

    constructed = FeatureRequest.model_construct(api_version=True, feature_id="abc")
    with pytest.raises(ServiceError) as constructed_error:
        require_exact(FeatureRequest, constructed)
    assert constructed_error.value.code == "invalid_request"

    copied = FeatureRequest(feature_id="abc").model_copy(
        update={"feature_id": "../escape"}
    )
    with pytest.raises(ServiceError):
        require_exact(FeatureRequest, copied)

    mapping = {"feature_id": "abc", "api_version": 1}
    assert require_exact(FeatureRequest, mapping).feature_id == "abc"


def test_service_error_messages_are_fixed_and_do_not_echo_canaries():
    canary = "SECRET-CANARY-/tmp/path"
    for code in ("invalid_request", "not_found", "forbidden", "busy"):
        error = ServiceError(code, feature_id=canary)
        assert canary not in str(error)
        assert error.feature_id == canary
        assert error.retryable is (code == "busy")


def test_service_boundary_rejects_versions_before_any_feature_lookup(tmp_path: Path):
    repo = make_repo(tmp_path)
    service = FeatureService(WorkspaceScope(repo, frozenset({"read"})))
    calls: list[str] = []

    def fail_lookup(feature_id: str):
        calls.append(feature_id)
        raise AssertionError("lookup must not run for invalid requests")

    service._lookup = fail_lookup  # type: ignore[method-assign]

    with pytest.raises(ServiceError) as unsupported:
        service.status({"feature_id": "abc", "api_version": 2})
    assert unsupported.value.code == "unsupported_version"

    for value in (True, 1.0, "1"):
        with pytest.raises(ServiceError) as invalid:
            service.status({"feature_id": "abc", "api_version": value})
        assert invalid.value.code == "invalid_request"

    with pytest.raises(ServiceError) as malformed:
        service.status({"feature_id": "../escape"})
    assert malformed.value.code == "invalid_request"
    assert calls == []


def test_capabilities_are_bounded_and_sorted(tmp_path: Path):
    repo = make_repo(tmp_path)
    service = FeatureService(WorkspaceScope(repo, frozenset({"read"})))
    caps = service.capabilities()
    assert caps.operations == ["capabilities", "diff", "result", "status"]
    assert caps.execution == "synchronous"
    assert caps.durable_jobs is False
    assert caps.deadline == "operation_limits"
    assert caps.start_modes == []
    assert compact_json_bytes(caps)


def test_integration_sources_do_not_import_transport_or_graph_sdks():
    import lean_weave.integration as package

    root = Path(package.__file__).parent
    forbidden = ("import typer", "import click", "import mcp", "import langgraph", "import httpx", "import openai")
    for path in sorted(root.glob("*.py")):
        source = path.read_text(encoding="utf-8")
        for token in forbidden:
            assert token not in source, (path.name, token)


def test_status_response_uses_only_allowlisted_codes():
    status = FeatureStatus(
        feature_id="abc",
        status="interrupted",
        stage="implement",
        reason="review_pending",
        next_action="review",
        cancel_requested=False,
        archived=False,
    )
    assert status.model_dump(mode="json")["reason"] == "review_pending"
    with pytest.raises(ValidationError):
        FeatureStatus(
            feature_id="abc",
            status="running",
            stage="implement",
            reason="review_pending",
            next_action="review",
            cancel_requested=False,
            archived=False,
        )
    with pytest.raises(ValidationError):
        FeatureStatus(
            feature_id="abc",
            status="interrupted",
            stage="implement",
            reason="raw error text",
            next_action="review",
            cancel_requested=False,
            archived=False,
        )
