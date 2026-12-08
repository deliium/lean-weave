"""SDK-light tool registry for the optional MCP adapter.

The registry is built once per launch from the host grants and the public
``FeatureService`` capability projection. It imports no MCP SDK: the stdio
layer maps these plain descriptors and outcomes onto the protocol.

Authority never comes from tool arguments. Every delegate is a single public
service call, and argument validation stays in the service except for the
adapter-only checks documented here.
"""

from __future__ import annotations

import copy
import json
import re
import time
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ConfigDict

from lean_weave.integration.contracts import (
    API_VERSION,
    SERVICE_MESSAGES,
    Capabilities,
    DiffRequest,
    FeatureDiff,
    FeatureRequest,
    FeatureResult,
    FeatureStatus,
    ResultRequest,
    ServiceError,
    StartRequest,
    StartResult,
)
from lean_weave.logging_setup import get_logger

log = get_logger("adapters.mcp.tools")

MAX_ARGUMENT_BYTES = 32 * 1024
MAX_RESULT_BYTES = 65_536
_CONTINUATION_FIELDS = ("inputResponses", "requestState")
_FEATURE_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


class ToolListError(Exception):
    """Discovery failure mapped to a fixed JSON-RPC invalid-params error."""

    code = "invalid_params"


class ApprovalStatus(BaseModel):
    """Redacted approval inspection projection.

    This is a snapshot only. It never carries a challenge, token, draft plan or
    approval material, and it does not mean approval is currently available.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    api_version: int = API_VERSION
    feature_id: str
    status: str
    reason: str
    next_action: str
    cancel_requested: bool
    archived: bool


@dataclass(frozen=True)
class ToolCallResult:
    """Transport-neutral success or fixed error payload."""

    structured_content: dict[str, Any]
    is_error: bool = False


def error_result(code: str, *, feature_id: str | None = None) -> ToolCallResult:
    """Build a fixed, allowlisted tool error without raw details."""

    safe = code if code in SERVICE_MESSAGES else "operation_failed"
    payload: dict[str, Any] = {
        "code": safe,
        "message": SERVICE_MESSAGES[safe],
        "retryable": safe == "busy",
    }
    if feature_id is not None and _FEATURE_ID_PATTERN.fullmatch(feature_id):
        payload["feature_id"] = feature_id
    return ToolCallResult(structured_content=payload, is_error=True)


@dataclass(frozen=True)
class ToolSpec:
    name: str
    grant: str
    operation: str
    input_model: type[BaseModel]
    output_model: type[BaseModel] | None
    description: str


_SPECS: tuple[ToolSpec, ...] = (
    ToolSpec(
        name="start",
        grant="start_review",
        operation="start",
        input_model=StartRequest,
        output_model=StartResult,
        description="Start a new feature in review mode.",
    ),
    ToolSpec(
        name="status",
        grant="read",
        operation="status",
        input_model=FeatureRequest,
        output_model=FeatureStatus,
        description="Read the bounded feature status projection.",
    ),
    ToolSpec(
        name="result",
        grant="read",
        operation="result",
        input_model=ResultRequest,
        output_model=FeatureResult,
        description="Read the bounded feature result projection.",
    ),
    ToolSpec(
        name="diff",
        grant="read",
        operation="diff",
        input_model=DiffRequest,
        output_model=FeatureDiff,
        description="Read relative-path metadata for worktree changes.",
    ),
    ToolSpec(
        name="resume",
        grant="resume",
        operation="resume",
        input_model=FeatureRequest,
        output_model=FeatureStatus,
        description="Resume previously authorized work.",
    ),
    ToolSpec(
        name="cancel",
        grant="cancel",
        operation="cancel",
        input_model=FeatureRequest,
        output_model=FeatureStatus,
        description="Request cooperative cancellation.",
    ),
    ToolSpec(
        name="approval_status",
        grant="read",
        operation="status",
        input_model=FeatureRequest,
        output_model=ApprovalStatus,
        description="Inspect a redacted approval status snapshot.",
    ),
)


@dataclass(frozen=True)
class ToolRegistry:
    """Immutable launch-time view of the tools this host may invoke."""

    service: Any
    specs: tuple[ToolSpec, ...]

    @classmethod
    def from_service(
        cls, service: Any, grants: Iterable[str]
    ) -> "ToolRegistry":
        capabilities = service.capabilities()
        if not isinstance(capabilities, Capabilities):
            raise ServiceError("operation_failed")
        operations = frozenset(capabilities.operations)
        start_modes = frozenset(capabilities.start_modes)
        granted = frozenset(grants)
        selected: list[ToolSpec] = []
        for spec in _SPECS:
            if spec.name == "start":
                if (
                    "start" not in operations
                    or "review" not in start_modes
                    or "start_review" not in granted
                ):
                    continue
            elif spec.operation not in operations or spec.grant not in granted:
                continue
            selected.append(spec)
        log.info(
            "[Mcp.tools] op=registry outcome=ready tools=%s", len(selected)
        )
        return cls(service=service, specs=tuple(selected))

    def descriptors(self, *, cursor: str | None = None) -> tuple[dict[str, Any], ...]:
        if cursor is not None:
            raise ToolListError("invalid_params")
        return tuple(self._descriptor(spec) for spec in self.specs)

    def dispatch(self, name: str, arguments: Mapping[str, Any] | None) -> ToolCallResult:
        started = time.perf_counter()
        spec = next((item for item in self.specs if item.name == name), None)
        if spec is None:
            return self._error("forbidden", started)
        if arguments is None:
            arguments = {}
        if not isinstance(arguments, Mapping) or isinstance(arguments, (str, bytes)):
            return self._error("invalid_request", started)
        payload = dict(arguments)
        if any(field in payload for field in _CONTINUATION_FIELDS):
            return self._error("invalid_request", started)
        try:
            encoded = json.dumps(
                payload,
                ensure_ascii=True,
                separators=(",", ":"),
                allow_nan=False,
            ).encode("ascii")
        except (TypeError, ValueError):
            return self._error("invalid_request", started)
        if len(encoded) > MAX_ARGUMENT_BYTES:
            return self._error("invalid_request", started)
        if spec.name == "start" and payload.get("mode") == "auto":
            return self._error("forbidden", started)
        try:
            model = self._invoke(spec, payload)
        except ServiceError as exc:
            return self._error(exc.code, started, feature_id=exc.feature_id)
        except Exception:  # noqa: BLE001 - fixed failure, never raw details
            log.warning("[Mcp.tools] op=%s outcome=unexpected_failure", spec.name)
            return self._error("operation_failed", started)
        try:
            structured = model.model_dump(mode="json")
            result_bytes = json.dumps(
                structured,
                ensure_ascii=True,
                separators=(",", ":"),
                allow_nan=False,
            ).encode("ascii")
        except (AttributeError, TypeError, ValueError):
            log.warning("[Mcp.tools] op=%s outcome=projection_failed", spec.name)
            return self._error("operation_failed", started)
        if len(result_bytes) > MAX_RESULT_BYTES:
            log.warning("[Mcp.tools] op=%s outcome=result_too_large", spec.name)
            return self._error("operation_failed", started)
        log.info(
            "[Mcp.tools] op=%s outcome=ok result_bytes=%s duration_ms=%s",
            spec.name,
            len(result_bytes),
            int((time.perf_counter() - started) * 1000),
        )
        return ToolCallResult(structured_content=structured, is_error=False)

    def _invoke(self, spec: ToolSpec, arguments: dict[str, Any]) -> BaseModel:
        if spec.name == "start":
            return self.service.start(arguments)
        if spec.name == "status":
            return self.service.status(arguments)
        if spec.name == "result":
            return self.service.result(arguments)
        if spec.name == "diff":
            return self.service.diff(arguments)
        if spec.name == "resume":
            return self.service.resume(arguments)
        if spec.name == "cancel":
            return self.service.cancel(arguments)
        if spec.name == "approval_status":
            status = self.service.status(arguments)
            return ApprovalStatus(
                api_version=status.api_version,
                feature_id=status.feature_id,
                status=status.status,
                reason=status.reason,
                next_action=status.next_action,
                cancel_requested=status.cancel_requested,
                archived=status.archived,
            )
        raise ServiceError("forbidden")

    def _descriptor(self, spec: ToolSpec) -> dict[str, Any]:
        schema = copy.deepcopy(spec.input_model.model_json_schema())
        properties = schema.get("properties")
        if isinstance(properties, dict):
            mode = properties.get("mode")
            if isinstance(mode, dict):
                mode["enum"] = ["review"]
        schema["additionalProperties"] = False
        descriptor: dict[str, Any] = {
            "name": spec.name,
            "description": spec.description,
            "inputSchema": schema,
        }
        if spec.output_model is not None:
            descriptor["outputSchema"] = copy.deepcopy(
                spec.output_model.model_json_schema()
            )
        return descriptor

    def _error(
        self,
        code: str,
        started: float,
        *,
        feature_id: str | None = None,
    ) -> ToolCallResult:
        result = error_result(code, feature_id=feature_id)
        log.warning(
            "[Mcp.tools] outcome=error code=%s duration_ms=%s",
            result.structured_content["code"],
            int((time.perf_counter() - started) * 1000),
        )
        return result


__all__ = [
    "ApprovalStatus",
    "MAX_ARGUMENT_BYTES",
    "MAX_RESULT_BYTES",
    "ToolCallResult",
    "ToolListError",
    "ToolRegistry",
    "ToolSpec",
    "error_result",
]
