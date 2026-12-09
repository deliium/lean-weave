"""Versioned, transport-neutral contracts for the local feature service.

These models are intentionally small and stable. They expose no prompts,
transcripts, checkpoint payloads, patch bodies, or workflow internals. Every
request and response carries an explicit ``api_version``; unknown fields and
unknown versions are rejected at the service boundary.

The integration contract version is independent of package, routing,
checkpoint, and workflow schema versions.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from lean_weave.errors import StateError
from lean_weave.workflow.state import normalize_feature_id

API_VERSION = 1

MAX_DESCRIPTION_BYTES = 4_096
MAX_START_KEY_CHARS = 128
MIN_START_KEY_CHARS = 16
MAX_DIGEST_CHARS = 71  # "sha256:" + 64 lowercase hex
MAX_REVIEW_TOKEN_CHARS = 128
MIN_REVIEW_TOKEN_CHARS = 8

STATUS_CODES = frozenset(
    {
        "not_started",
        "in_progress",
        "interrupted",
        "success",
        "failed",
        "budget_exhausted",
        "cancelled",
        "unavailable",
    }
)

REASON_CODES = frozenset(
    {
        "provisioning",
        "run_in_progress",
        "review_pending",
        "provider_error",
        "interrupted",
        "inspection_required",
        "context_refused",
        "budget_exhausted",
        "cancelled",
        "completed",
        "failed",
        "state_unavailable",
        "none",
    }
)

NEXT_ACTIONS = frozenset({"inspect", "status", "resume", "review", "result", "none"})

SERVICE_MESSAGES = {
    "unsupported_version": "Integration API version is not supported",
    "invalid_request": "Integration request is invalid",
    "invalid_scope": "Workspace scope is invalid",
    "forbidden": "Operation is not permitted for this scope",
    "not_found": "Feature was not found in this workspace",
    "busy": "Feature is busy",
    "state_unavailable": "Feature state is unavailable",
    "operation_failed": "Feature operation failed",
    "configuration_required": "Execution configuration is required",
    "configuration_rejected": "Execution configuration was rejected",
    "idempotency_conflict": "Idempotency key was already used for a different request",
    "operation_uncertain": "Feature operation outcome is uncertain",
    "approval_conflict": "Review approval is no longer valid",
    "review_unavailable": "Review challenge is unavailable",
    "inspection_required": "Feature requires local inspection",
}


class ServiceError(Exception):
    """Stable public service failure.

    ``code`` is one of the fixed integration codes. Messages are fixed per
    code and never echo request values, paths, tokens, or exception text.
    """

    def __init__(self, code: str, *, feature_id: str | None = None) -> None:
        resolved = code if code in SERVICE_MESSAGES else "operation_failed"
        self.code = resolved
        self.retryable = resolved == "busy"
        self.feature_id = feature_id
        super().__init__(SERVICE_MESSAGES[resolved])


class _Contract(BaseModel):
    """Strict, immutable transport model with a versioned envelope."""

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        strict=True,
        hide_input_in_errors=True,
    )

    api_version: int = API_VERSION

    @field_validator("api_version", mode="before")
    @classmethod
    def _validate_api_version(cls, value: Any) -> int:
        if type(value) is not int:
            raise ValueError("api_version_must_be_integer")
        if value != API_VERSION:
            raise ValueError("api_version_unsupported")
        return value


def _bounded_text(
    value: str,
    *,
    maximum: int,
    allow_newlines: bool = True,
    allow_tabs: bool = True,
) -> str:
    if not isinstance(value, str):
        raise ValueError("text_required")
    try:
        encoded = value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError("text_invalid_unicode") from exc
    if not encoded or b"\x00" in encoded:
        raise ValueError("text_invalid")
    if len(encoded) > maximum:
        raise ValueError("text_too_large")
    for char in value:
        code = ord(char)
        if code < 32:
            if char == "\n" and allow_newlines:
                continue
            if char == "\t" and allow_tabs:
                continue
            raise ValueError("text_control_character")
    return value


def _feature_id(value: str) -> str:
    try:
        return normalize_feature_id(value)
    except StateError as exc:
        raise ValueError("invalid_feature_id") from exc


class StartRequest(_Contract):
    description: str
    mode: Literal["auto", "review"]
    idempotency_key: str = Field(
        min_length=MIN_START_KEY_CHARS,
        max_length=MAX_START_KEY_CHARS,
        pattern=r"^[A-Za-z0-9_-]+$",
    )

    @field_validator("description")
    @classmethod
    def _validate_description(cls, value: str) -> str:
        trimmed = value.strip() if isinstance(value, str) else value
        return _bounded_text(
            trimmed,
            maximum=MAX_DESCRIPTION_BYTES,
            allow_newlines=True,
            allow_tabs=True,
        )


class FeatureRequest(_Contract):
    feature_id: str

    @field_validator("feature_id")
    @classmethod
    def _validate_feature_id(cls, value: str) -> str:
        return _feature_id(value)


class _BoundedFeatureRequest(FeatureRequest):
    limit: int = Field(default=32, ge=1, le=32)


class ResultRequest(_BoundedFeatureRequest):
    pass


class DiffRequest(_BoundedFeatureRequest):
    pass


class ReviewRequest(FeatureRequest):
    pass


class ReviewDecisionRequest(FeatureRequest):
    decision: Literal["approve"]
    plan_digest: str = Field(
        pattern=r"^sha256:[0-9a-f]{64}$",
        min_length=MAX_DIGEST_CHARS,
        max_length=MAX_DIGEST_CHARS,
    )
    token: str = Field(
        min_length=MIN_REVIEW_TOKEN_CHARS,
        max_length=MAX_REVIEW_TOKEN_CHARS,
        repr=False,
    )


class FeatureStatus(_Contract):
    feature_id: str
    status: str
    stage: str
    reason: str
    next_action: str
    cancel_requested: bool
    archived: bool

    @field_validator("feature_id")
    @classmethod
    def _validate_feature_id(cls, value: str) -> str:
        return _feature_id(value)

    @field_validator("status")
    @classmethod
    def _validate_status(cls, value: str) -> str:
        if value not in STATUS_CODES:
            raise ValueError("invalid_status")
        return value

    @field_validator("stage")
    @classmethod
    def _validate_stage(cls, value: str) -> str:
        allowed = {"plan", "implement", "verify", "retry", "done", "failed", "interrupted", "unknown"}
        if value not in allowed:
            raise ValueError("invalid_stage")
        return value

    @field_validator("reason")
    @classmethod
    def _validate_reason(cls, value: str) -> str:
        if value not in REASON_CODES:
            raise ValueError("invalid_reason")
        return value

    @field_validator("next_action")
    @classmethod
    def _validate_next_action(cls, value: str) -> str:
        if value not in NEXT_ACTIONS:
            raise ValueError("invalid_next_action")
        return value


class StartResult(_Contract):
    feature: FeatureStatus
    disposition: Literal["started", "duplicate"]


class UsageSummary(_Contract):
    prompt_tokens: int = Field(ge=0)
    completion_tokens: int = Field(ge=0)
    reasoning_tokens: int = Field(ge=0)
    llm_calls: int = Field(ge=0)
    total: int = Field(ge=0)


class ResultTask(_Contract):
    id: str = Field(min_length=1, max_length=128)
    status: Literal["pending", "in_progress", "done", "failed", "skipped"]


class VerificationSummary(_Contract):
    status: Literal["pass", "warn", "fail"]
    blockers: int = Field(ge=0)


class FeatureResult(_Contract):
    feature: FeatureStatus
    usage: UsageSummary | None = None
    usage_source: Literal["checkpoint_observed", "unavailable"]
    verification: VerificationSummary | None = None
    tasks: list[ResultTask] = Field(default_factory=list)
    truncated: bool = False


class DiffEntry(_Contract):
    path: str
    index: str = Field(min_length=1, max_length=2)
    worktree: str = Field(min_length=1, max_length=2)


class FeatureDiff(_Contract):
    feature_id: str
    availability: Literal["clean", "changes", "filtered", "archived", "unavailable"]
    entries: list[DiffEntry] = Field(default_factory=list)
    truncated: bool = False

    @field_validator("feature_id")
    @classmethod
    def _validate_feature_id(cls, value: str) -> str:
        return _feature_id(value)


class ReviewTask(_Contract):
    id: str = Field(min_length=1, max_length=128)
    title: str
    description: str
    files: list[str] = Field(default_factory=list)
    depends_on: list[str] = Field(default_factory=list)


class ReviewChallenge(_Contract):
    feature_id: str
    plan_digest: str
    token: str = Field(repr=False)
    goal: str
    testing: bool
    tasks: list[ReviewTask] = Field(default_factory=list)

    @field_validator("feature_id")
    @classmethod
    def _validate_feature_id(cls, value: str) -> str:
        return _feature_id(value)


class Capabilities(_Contract):
    execution: Literal["synchronous"]
    operations: list[str]
    start_modes: list[str]
    new_start_requires_config: bool
    execution_config_bound: bool
    diff_kind: Literal["path_metadata"]
    deadline: Literal["operation_limits"]
    durable_jobs: Literal[False]


def compact_json_bytes(model: BaseModel) -> bytes:
    """Canonical compact transport bytes used for public size caps."""

    return json.dumps(
        model.model_dump(mode="json"),
        ensure_ascii=True,
        separators=(",", ":"),
    ).encode("ascii")


def require_exact(model_type: type[BaseModel], value: Any) -> Any:
    """Return a validated instance of exactly ``model_type``.

    A mapping of the method shape is accepted. Subclasses and sibling DTOs are
    rejected rather than recast. Existing DTO instances are revalidated so
    ``model_construct`` or ``model_copy(update=...)`` cannot smuggle invalid
    values through the boundary.
    """

    if isinstance(value, Mapping):
        try:
            return model_type.model_validate(dict(value))
        except Exception:
            raise ServiceError("invalid_request") from None
    if type(value) is not model_type:
        raise ServiceError("invalid_request")
    try:
        dumped = value.model_dump(mode="python")
        return model_type.model_validate(dumped)
    except Exception:
        raise ServiceError("invalid_request") from None
