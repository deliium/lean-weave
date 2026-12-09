"""Local, client-neutral feature service over the existing workflow session.

The service is a thin contract and authorization layer: it does not own a
second orchestrator, state store, ledger, or LLM loop. A trusted Python host
constructs a :class:`WorkspaceScope`; the service revalidates that scope before
every operation and delegates lifecycle work to ``FeatureSession``.

All queries are read-only. ``status`` performs zero LLM calls, never runs a
repository status scan, and never initializes routing or state directories.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from lean_weave.errors import (
    ConfigError,
    KeyedAllocationBusy,
    LeanWeaveError,
    ReviewRefusal,
    StateCorrupt,
    StateError,
    StateMissing,
    WorktreeBusy,
    WorktreeConflict,
    WorktreeError,
)
from lean_weave.integration.contracts import (
    API_VERSION,
    Capabilities,
    DiffEntry,
    DiffRequest,
    FeatureDiff,
    FeatureRequest,
    FeatureResult,
    FeatureStatus,
    ResultRequest,
    ResultTask,
    ReviewChallenge,
    ReviewDecisionRequest,
    ReviewRequest,
    ReviewTask,
    ServiceError,
    StartRequest,
    StartResult,
    UsageSummary,
    VerificationSummary,
    compact_json_bytes,
    require_exact,
)
from lean_weave.executor.models import normalize_tool_path
from lean_weave.context.policy import contains_secret, is_hard_denied
from lean_weave.logging_setup import configured_secret_values, get_logger
from lean_weave.schemas import Stage
from lean_weave.workflow.lifecycle import (
    ExecutionMode,
    plan_digest,
    review_token_is_fresh,
)
from lean_weave.workflow.results import WorkflowStatus, project_result
from lean_weave.workflow.session import FeatureSession, KeyedStartDuplicate
from lean_weave.workflow.state import JsonCheckpointStore, workspace_identity
from lean_weave.worktree.git import (
    GitIdentity,
    preflight_repository,
    read_status,
)
from lean_weave.worktree.manager import WorktreeManager
from lean_weave.worktree.registry import (
    ProvisioningPhase,
    RoutingRecord,
    read_cancel_marker_scoped,
)

log = get_logger("integration.service")

MAX_PUBLIC_BYTES = 65_536
MAX_PUBLIC_PATH_BYTES = 1_024
_SAFE_PUBLIC_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_BIDI_CONTROLS = frozenset(
    {0x061C, 0x200E, 0x200F, *range(0x202A, 0x202F), *range(0x2066, 0x206A)}
)

ALLOWED_PERMISSIONS = frozenset(
    {"read", "start_auto", "start_review", "resume", "approve", "cancel"}
)

_UNSAFE_REASONS = frozenset(
    {
        "unresolved_effect",
        "committed_unconfirmed",
        "manual_inspection",
        "ambiguous_continuation",
        "authority_drift",
        "stale_binding",
        "stale_plan",
        "stale_baseline",
    }
)

_INSPECTION_REASONS = frozenset(
    {
        "unresolved_effect",
        "committed_unconfirmed",
        "manual_inspection",
        "ambiguous_continuation",
        "authority_drift",
        "stale_binding",
        "stale_plan",
        "stale_baseline",
    }
)

_TERMINAL_STATUS: dict[WorkflowStatus, tuple[str, str]] = {
    WorkflowStatus.SUCCESS: ("success", "completed"),
    WorkflowStatus.FAILED: ("failed", "failed"),
    WorkflowStatus.BUDGET_EXHAUSTED: ("budget_exhausted", "budget_exhausted"),
    WorkflowStatus.CANCELLED: ("cancelled", "cancelled"),
}


@dataclass(frozen=True)
class WorkspaceScope:
    """Host-issued authority for one checkout.

    ``permissions`` is an allowlist of verbs; omitted verbs are denied. The
    host authenticates the principal and constructs this object. No request
    DTO can supply, widen, or override scope or permissions.
    """

    root: Path
    permissions: frozenset[str]
    operator_config: Path | None = None


@dataclass(frozen=True)
class _Witness:
    root: Path
    git_dir: Path
    common_dir: Path
    root_stat: tuple[int, int]
    git_stat: tuple[int, int]
    common_stat: tuple[int, int]


def _stat_pair(path: Path) -> tuple[int, int]:
    info = os.stat(path)
    return (info.st_dev, info.st_ino)


def _compact_digest(material: list[str]) -> str:
    payload = json.dumps(
        material,
        ensure_ascii=True,
        separators=(",", ":"),
    ).encode("ascii")
    return hashlib.sha256(payload).hexdigest()


def candidate_feature_id(root: Path, idempotency_key: str) -> str:
    """Deterministic reserved feature ID for one host checkout and start key."""

    return "api-" + _compact_digest(
        ["lean-weave.integration.start.v1", str(root), idempotency_key]
    )


def request_digest(mode: str, description: str) -> str:
    """Semantic digest of the client operation, independent of config/HEAD."""

    return _compact_digest(
        ["lean-weave.integration.request.v1", mode, description]
    )


class FeatureService:
    """Synchronous, scope-bound application service for existing features."""

    def __init__(
        self,
        scope: WorkspaceScope,
        *,
        llm_provider: Any | None = None,
        backend: Any | None = None,
        secret_env_names: tuple[str, ...] = (),
    ) -> None:
        self._scope = self._validate_scope(scope)
        self._llm_provider = llm_provider
        self._backend = backend
        names = tuple(secret_env_names)
        self._secret_env_names = (
            names if "DEEPSEEK_API_KEY" in names else (*names, "DEEPSEEK_API_KEY")
        )
        try:
            identity = preflight_repository(self._scope.root)
        except LeanWeaveError:
            raise ServiceError("invalid_scope") from None
        if identity.root != self._scope.root:
            # The scope must be the Git top level, not a subdirectory.
            raise ServiceError("invalid_scope")
        self._witness = _Witness(
            root=identity.root,
            git_dir=identity.git_dir,
            common_dir=identity.common_dir,
            root_stat=_stat_pair(identity.root),
            git_stat=_stat_pair(identity.git_dir),
            common_stat=_stat_pair(identity.common_dir),
        )
        self._manager = self._build_manager(identity)
        log.debug("[Integration.service] op=init")

    # ------------------------------------------------------------------
    # Scope and authority
    # ------------------------------------------------------------------
    @staticmethod
    def _validate_scope(scope: WorkspaceScope) -> WorkspaceScope:
        if not isinstance(scope.root, Path) or not scope.root.is_absolute():
            raise ServiceError("invalid_scope")
        try:
            resolved = scope.root.resolve(strict=True)
        except (OSError, RuntimeError):
            raise ServiceError("invalid_scope") from None
        if resolved != scope.root:
            # Reject symlink aliases and non-canonical spellings.
            raise ServiceError("invalid_scope")
        if not resolved.is_dir():
            raise ServiceError("invalid_scope")
        if not isinstance(scope.permissions, frozenset):
            raise ServiceError("invalid_scope")
        if not scope.permissions.issubset(ALLOWED_PERMISSIONS):
            raise ServiceError("invalid_scope")
        if scope.operator_config is not None:
            config = scope.operator_config
            if not isinstance(config, Path) or not config.is_absolute():
                raise ServiceError("invalid_scope")
            try:
                config_resolved = config.resolve(strict=True)
            except (OSError, RuntimeError):
                raise ServiceError("invalid_scope") from None
            if config_resolved != config or not config_resolved.is_file():
                raise ServiceError("invalid_scope")
            if config_resolved.is_symlink():
                raise ServiceError("invalid_scope")
            try:
                known = preflight_repository(resolved)
            except LeanWeaveError:
                raise ServiceError("invalid_scope") from None
            forbidden = (known.root, known.common_dir, known.git_dir)
            if any(config_resolved.is_relative_to(item) for item in forbidden):
                raise ServiceError("invalid_scope")
        return scope

    def _build_manager(self, identity: GitIdentity) -> WorktreeManager:
        try:
            manager = WorktreeManager(identity.root, scoped=True)
        except LeanWeaveError:
            raise ServiceError("invalid_scope") from None
        if (
            manager.source.root != identity.root
            or manager.source.common_dir != identity.common_dir
        ):
            raise ServiceError("invalid_scope")
        return manager

    def _revalidate_scope(self) -> None:
        witness = self._witness
        for path, expected, stored in (
            (witness.root, witness.root, witness.root_stat),
            (witness.git_dir, witness.git_dir, witness.git_stat),
            (witness.common_dir, witness.common_dir, witness.common_stat),
        ):
            try:
                if path.resolve(strict=True) != expected:
                    raise ServiceError("invalid_scope")
                if _stat_pair(path) != stored:
                    raise ServiceError("invalid_scope")
            except (OSError, RuntimeError):
                raise ServiceError("invalid_scope") from None

    def _require_permission(self, verb: str) -> None:
        if verb not in self._scope.permissions:
            raise ServiceError("forbidden")

    def _validate_version(self, value: Any) -> None:
        raw = value.get("api_version") if isinstance(value, dict) else getattr(value, "api_version", None)
        if raw is None:
            return
        if type(raw) is not int:
            raise ServiceError("invalid_request")
        if raw != API_VERSION:
            raise ServiceError("unsupported_version")

    def _request(self, model_type: type, value: Any) -> Any:
        self._validate_version(value)
        return require_exact(model_type, value)

    def _sensitive_text(self, value: str) -> bool:
        if contains_secret(value):
            return True
        return any(
            secret in value
            for secret in configured_secret_values(self._secret_env_names)
        )

    # ------------------------------------------------------------------
    # Capability discovery
    # ------------------------------------------------------------------
    def capabilities(self) -> Capabilities:
        """Describe implemented operations this host may invoke.

        Discovery never probes routes, execution config contents, providers,
        model availability, or the network.
        """

        self._revalidate_scope()
        operations = ["capabilities"]
        start_modes: list[str] = []
        if "read" in self._scope.permissions:
            operations.extend(["diff", "result", "status"])
        if "start_auto" in self._scope.permissions:
            operations.append("start")
            start_modes.append("auto")
        if "start_review" in self._scope.permissions:
            operations.append("start")
            start_modes.append("review")
        if "approve" in self._scope.permissions:
            operations.append("review_challenge")
        if "approve" in self._scope.permissions and "resume" in self._scope.permissions:
            operations.append("decide_review")
        if "resume" in self._scope.permissions:
            operations.append("resume")
        if "cancel" in self._scope.permissions:
            operations.append("cancel")
        return Capabilities(
            execution="synchronous",
            operations=sorted(set(operations)),
            start_modes=sorted(set(start_modes)),
            new_start_requires_config=True,
            execution_config_bound=self._scope.operator_config is not None,
            diff_kind="path_metadata",
            deadline="operation_limits",
            durable_jobs=False,
        )

    # ------------------------------------------------------------------
    # Start
    # ------------------------------------------------------------------
    def start(self, request: StartRequest | dict[str, Any]) -> StartResult:
        self._revalidate_scope()
        parsed = self._request(StartRequest, request)
        verb = "start_auto" if parsed.mode == "auto" else "start_review"
        self._require_permission(verb)
        candidate = candidate_feature_id(
            self._witness.root, parsed.idempotency_key
        )
        digest = request_digest(parsed.mode, parsed.description)
        existing = self._keyed_record(candidate)
        if existing is not None:
            return self._duplicate(existing, digest, feature_id=candidate)
        if self._sensitive_text(parsed.description):
            log.warning("[Integration.service] op=start outcome=sensitive_request")
            raise ServiceError("invalid_request")
        if self._scope.operator_config is None:
            raise ServiceError("configuration_required")

        session = FeatureSession(
            source_cwd=self._witness.root,
            llm_provider=self._llm_provider,
            backend=self._backend,
            scoped_manager=self._manager,
        )
        try:
            session.start(
                parsed.description,
                mode=parsed.mode,
                config_path=self._scope.operator_config,
                keyed_feature_id=candidate,
                submission_digest=digest,
            )
        except KeyedStartDuplicate:
            existing = self._keyed_record(candidate)
            if existing is None:
                raise ServiceError("operation_uncertain", feature_id=candidate) from None
            return self._duplicate(existing, digest, feature_id=candidate)
        except LeanWeaveError as exc:
            if isinstance(exc, ConfigError):
                raise ServiceError("configuration_rejected") from None
            if isinstance(exc, KeyedAllocationBusy):
                log.debug("[Integration.service] op=start outcome=allocation_busy")
                raise ServiceError("busy") from None
            if isinstance(exc, WorktreeConflict) and str(exc) == "idempotency_conflict":
                log.warning("[Integration.service] op=start outcome=conflict")
                raise ServiceError("idempotency_conflict") from None
            recovery, _record = self._keyed_recovery(candidate, digest)
            if recovery == "matched":
                log.warning("[Integration.service] op=start outcome=uncertain")
                raise ServiceError("operation_uncertain", feature_id=candidate) from None
            if recovery == "unreadable":
                log.warning("[Integration.service] op=start outcome=uncertain")
                raise ServiceError("operation_uncertain") from None
            if recovery == "conflict":
                log.warning("[Integration.service] op=start outcome=conflict")
                raise ServiceError("idempotency_conflict") from None
            if isinstance(exc, WorktreeBusy):
                raise ServiceError("busy") from None
            if isinstance(exc, WorktreeConflict):
                raise ServiceError("operation_failed") from None
            raise ServiceError("operation_failed") from None

        try:
            record = self._keyed_record(candidate)
        except ServiceError:
            raise ServiceError("operation_uncertain", feature_id=candidate) from None
        if record is None:
            raise ServiceError("operation_uncertain", feature_id=candidate)
        try:
            projected = self._project_record(record)
        except ServiceError:
            raise ServiceError("operation_uncertain", feature_id=candidate) from None
        log.debug("[Integration.service] op=start outcome=started")
        return StartResult(feature=projected, disposition="started")

    def _duplicate(
        self, record: RoutingRecord, digest: str, *, feature_id: str | None = None
    ) -> StartResult:
        if record.submission_digest != digest:
            log.warning("[Integration.service] op=start outcome=conflict")
            raise ServiceError("idempotency_conflict")
        log.debug("[Integration.service] op=start outcome=duplicate")
        try:
            projected = self._project_record(record)
        except ServiceError:
            raise ServiceError("operation_uncertain", feature_id=feature_id) from None
        return StartResult(feature=projected, disposition="duplicate")

    def _keyed_record(self, feature_id: str) -> RoutingRecord | None:
        try:
            return self._manager.lookup_scoped(feature_id)
        except WorktreeError as exc:
            code = str(exc)
            if code == "routing_missing":
                return None
            log.warning("[Integration.service] op=start outcome=state_unavailable")
            raise ServiceError("state_unavailable") from None

    def _keyed_recovery(
        self, feature_id: str, digest: str
    ) -> tuple[str, RoutingRecord | None]:
        """Classify a checked recovery read after an attempted admission."""

        try:
            record = self._keyed_record(feature_id)
        except ServiceError:
            return "unreadable", None
        if record is None:
            return "missing", None
        if record.submission_digest != digest:
            return "conflict", record
        return "matched", record

    # ------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------
    def status(self, request: FeatureRequest | dict[str, Any]) -> FeatureStatus:
        self._revalidate_scope()
        self._require_permission("read")
        parsed = self._request(FeatureRequest, request)
        return self._status(parsed.feature_id)

    def _status(self, feature_id: str) -> FeatureStatus:
        record = self._lookup(feature_id)
        return self._project_record(record)

    def _lookup(self, feature_id: str) -> RoutingRecord:
        try:
            return self._manager.lookup_scoped(feature_id)
        except WorktreeError as exc:
            raise self._map_worktree_error(exc) from None

    def _map_worktree_error(self, exc: WorktreeError) -> ServiceError:
        code = str(exc)
        if code in {"routing_missing", "routing_foreign"}:
            log.debug("[Integration.service] op=lookup outcome=not_found")
            return ServiceError("not_found")
        log.warning("[Integration.service] op=lookup outcome=state_unavailable")
        return ServiceError("state_unavailable")

    def _marker(self, record: RoutingRecord) -> bool:
        try:
            marker = read_cancel_marker_scoped(
                self._witness.common_dir,
                record.feature_id,
                expected_worktree_root=Path(record.worktree_root),
            )
        except WorktreeError:
            raise ServiceError("state_unavailable") from None
        return marker is not None

    def _project_record(self, record: RoutingRecord) -> FeatureStatus:
        status, _envelope = self._snapshot(record)
        return status

    def _snapshot(self, record: RoutingRecord) -> tuple[FeatureStatus, Any | None]:
        archived = record.phase in {
            ProvisioningPhase.ARCHIVED,
            ProvisioningPhase.TOMBSTONE,
        }
        if record.phase == ProvisioningPhase.READY:
            try:
                ready = self._manager.revalidate_scoped(record.feature_id)
            except LeanWeaveError:
                log.warning("[Integration.service] op=status outcome=identity_unavailable")
                raise ServiceError("state_unavailable") from None
            if (
                ready.record.worktree_root != record.worktree_root
                or ready.record.state_dir != record.state_dir
            ):
                log.warning("[Integration.service] op=status outcome=route_changed")
                raise ServiceError("state_unavailable")
            record = ready.record
        marker = self._marker(record)
        if record.phase in {
            ProvisioningPhase.RESERVED,
            ProvisioningPhase.PROVISIONING,
        }:
            return (
                FeatureStatus(
                    feature_id=record.feature_id,
                    status="not_started",
                    stage="unknown",
                    reason="provisioning",
                    next_action="status",
                    cancel_requested=marker,
                    archived=False,
                ),
                None,
            )
        if record.phase == ProvisioningPhase.FAILED:
            return (
                FeatureStatus(
                    feature_id=record.feature_id,
                    status="unavailable",
                    stage="unknown",
                    reason="state_unavailable",
                    next_action="inspect",
                    cancel_requested=marker,
                    archived=False,
                ),
                None,
            )
        root = Path(record.archive_root) if archived and record.archive_root else Path(record.worktree_root)
        if root.is_symlink():
            raise ServiceError("state_unavailable")
        expected = workspace_identity(Path(record.worktree_root)) if archived else None
        try:
            store = JsonCheckpointStore(
                root,
                state_dir=record.state_dir,
                expected_workspace=expected,
            )
            envelope = store.load_checkpoint_scoped(record.feature_id)
        except StateMissing:
            return (
                FeatureStatus(
                    feature_id=record.feature_id,
                    status="unavailable",
                    stage="unknown",
                    reason="state_unavailable",
                    next_action="inspect",
                    cancel_requested=marker,
                    archived=archived,
                ),
                None,
            )
        except (StateCorrupt, StateError):
            log.warning("[Integration.service] op=status outcome=state_unavailable")
            raise ServiceError("state_unavailable") from None
        status = self._status_from_envelope(
            record,
            envelope.state,
            envelope.control,
            archived=archived,
            marker=marker,
        )
        return status, envelope

    # ------------------------------------------------------------------
    # Result and diff
    # ------------------------------------------------------------------
    def result(self, request: ResultRequest | dict[str, Any]) -> FeatureResult:
        self._revalidate_scope()
        self._require_permission("read")
        parsed = self._request(ResultRequest, request)
        record = self._lookup(parsed.feature_id)
        status, envelope = self._snapshot(record)
        if envelope is None:
            return FeatureResult(
                feature=status,
                usage=None,
                usage_source="unavailable",
                verification=None,
                tasks=[],
                truncated=False,
            )
        state = envelope.state
        counters = state.metrics
        usage = None
        usage_source: Literal["checkpoint_observed", "unavailable"] = "unavailable"
        values = (
            counters.prompt_tokens,
            counters.completion_tokens,
            counters.reasoning_tokens,
            counters.llm_calls,
        )
        if all(isinstance(value, int) and value >= 0 for value in values) and any(
            value > 0 for value in values
        ):
            usage = UsageSummary(
                prompt_tokens=counters.prompt_tokens,
                completion_tokens=counters.completion_tokens,
                reasoning_tokens=counters.reasoning_tokens,
                llm_calls=counters.llm_calls,
                total=counters.prompt_tokens + counters.completion_tokens,
            )
            usage_source = "checkpoint_observed"
        verification = None
        if state.verification is not None:
            verification = VerificationSummary(
                status=state.verification.status.value,
                blockers=len(state.verification.blockers),
            )
        tasks: list[ResultTask] = []
        total_tasks = 0
        if state.plan is not None:
            total_tasks = len(state.plan.tasks)
            for task in state.plan.tasks:
                if len(tasks) >= parsed.limit:
                    break
                if _SAFE_PUBLIC_ID.fullmatch(task.id) is None:
                    continue
                if self._sensitive_text(task.id):
                    continue
                tasks.append(ResultTask(id=task.id, status=task.status.value))
        result = FeatureResult(
            feature=status,
            usage=usage,
            usage_source=usage_source,
            verification=verification,
            tasks=tasks,
            truncated=len(tasks) < total_tasks,
        )
        return _fit_result(result)

    def diff(self, request: DiffRequest | dict[str, Any]) -> FeatureDiff:
        self._revalidate_scope()
        self._require_permission("read")
        parsed = self._request(DiffRequest, request)
        record = self._lookup(parsed.feature_id)
        archived = record.phase in {
            ProvisioningPhase.ARCHIVED,
            ProvisioningPhase.TOMBSTONE,
        }
        if archived:
            return FeatureDiff(
                feature_id=record.feature_id,
                availability="archived",
                entries=[],
                truncated=False,
            )
        if record.phase != ProvisioningPhase.READY:
            return FeatureDiff(
                feature_id=record.feature_id,
                availability="unavailable",
                entries=[],
                truncated=False,
            )
        try:
            before = self._manager.revalidate_scoped(record.feature_id)
            observed = read_status(before.identity, include_ignored=False)
            after = self._manager.revalidate_scoped(record.feature_id)
        except LeanWeaveError:
            log.warning("[Integration.service] op=diff outcome=unavailable")
            return FeatureDiff(
                feature_id=record.feature_id,
                availability="unavailable",
                entries=[],
                truncated=False,
            )
        if (
            after.record.worktree_root != before.record.worktree_root
            or after.record.state_dir != before.record.state_dir
        ):
            log.warning("[Integration.service] op=diff outcome=route_changed")
            return FeatureDiff(
                feature_id=record.feature_id,
                availability="unavailable",
                entries=[],
                truncated=False,
            )

        config_name = (
            self._scope.operator_config.name
            if self._scope.operator_config is not None
            else None
        )
        entries: list[DiffEntry] = []
        withheld = False
        for entry in observed.entries:
            candidate = (
                entry.path[:-1]
                if entry.path.endswith("/")
                else entry.path
            )
            try:
                path = normalize_tool_path(candidate)
                if path != candidate:
                    raise ValueError("noncanonical path")
                for char in path:
                    code = ord(char)
                    if 0x80 <= code <= 0x9F or code in _BIDI_CONTROLS:
                        raise ValueError("control character")
                if len(path.encode("utf-8")) > MAX_PUBLIC_PATH_BYTES:
                    raise ValueError("long path")
            except ValueError:
                withheld = True
                continue
            if is_hard_denied(path, state_dir=record.state_dir):
                withheld = True
                continue
            if config_name is not None and Path(path).name == config_name:
                withheld = True
                continue
            if self._sensitive_text(path):
                withheld = True
                continue
            entries.append(
                DiffEntry(
                    path=path,
                    index=entry.xy[0],
                    worktree=entry.xy[1],
                )
            )
        entries.sort(key=lambda item: item.path)
        if not observed.entries:
            availability: Literal["clean", "changes", "filtered"] = "clean"
        elif entries:
            availability = "changes"
        else:
            availability = "filtered"
        truncated = len(entries) > parsed.limit
        entries = entries[: parsed.limit]
        result = FeatureDiff(
            feature_id=record.feature_id,
            availability=availability,
            entries=entries,
            truncated=truncated,
        )
        return _fit_diff(result)

    # ------------------------------------------------------------------
    # Review and control
    # ------------------------------------------------------------------
    def review_challenge(
        self, request: ReviewRequest | dict[str, Any]
    ) -> ReviewChallenge:
        self._revalidate_scope()
        self._require_permission("approve")
        parsed = self._request(ReviewRequest, request)
        record = self._lookup(parsed.feature_id)
        if record.phase in {
            ProvisioningPhase.ARCHIVED,
            ProvisioningPhase.TOMBSTONE,
        }:
            raise ServiceError("review_unavailable")
        if record.phase == ProvisioningPhase.READY:
            try:
                self._marker(record)
            except ServiceError:
                raise ServiceError("inspection_required") from None
        status, envelope = self._snapshot(record)
        if status.reason == "inspection_required":
            raise ServiceError("inspection_required")
        if status.cancel_requested:
            raise ServiceError("approval_conflict")
        if envelope is None:
            raise ServiceError("review_unavailable")
        return self._challenge_from_envelope(record, envelope.state, envelope.control)

    def decide_review(
        self, request: ReviewDecisionRequest | dict[str, Any]
    ) -> FeatureStatus:
        self._revalidate_scope()
        self._require_permission("approve")
        self._require_permission("resume")
        parsed = self._request(ReviewDecisionRequest, request)

        def guard(state: Any, control: Any, record: RoutingRecord) -> None:
            if state.stage in {Stage.DONE, Stage.FAILED}:
                raise ReviewRefusal("approval_conflict")
            gate = getattr(control, "review_gate", None)
            if gate is None or gate.accepted or gate.token is None:
                raise ReviewRefusal("approval_conflict")
            if state.plan is None or plan_digest(state.plan) != parsed.plan_digest:
                raise ReviewRefusal("approval_conflict")
            self._challenge_from_envelope(record, state, control, strict=True)

        session = FeatureSession(
            source_cwd=self._witness.root,
            llm_provider=self._llm_provider,
            backend=self._backend,
            scoped_manager=self._manager,
        )
        try:
            session.resume(
                parsed.feature_id,
                config_path=self._scope.operator_config,
                approve_token=parsed.token,
                expected_plan_digest=parsed.plan_digest,
                strict_guard=guard,
            )
        except ReviewRefusal as exc:
            raise ServiceError(exc.category) from None
        except ConfigError as exc:
            if str(exc) == "operator_config_required":
                raise ServiceError("configuration_required") from None
            raise ServiceError("configuration_rejected") from None
        except WorktreeBusy:
            raise ServiceError("busy") from None
        except WorktreeError as exc:
            raise self._map_control_error(exc) from None
        except LeanWeaveError:
            raise ServiceError("operation_failed") from None
        return self._status(parsed.feature_id)

    def resume(self, request: FeatureRequest | dict[str, Any]) -> FeatureStatus:
        self._revalidate_scope()
        self._require_permission("resume")
        parsed = self._request(FeatureRequest, request)
        record = self._lookup(parsed.feature_id)
        status, envelope = self._snapshot(record)
        read_only = (
            status.archived
            or status.status
            in {
                "success",
                "failed",
                "budget_exhausted",
                "unavailable",
            }
            or envelope is None
        )
        if read_only:
            return status
        if status.reason in {"review_pending", "inspection_required"} and not status.cancel_requested:
            return status
        if self._scope.operator_config is None and not status.cancel_requested:
            raise ServiceError("configuration_required")
        session = FeatureSession(
            source_cwd=self._witness.root,
            llm_provider=self._llm_provider,
            backend=self._backend,
            scoped_manager=self._manager,
        )
        try:
            session.resume(
                parsed.feature_id,
                config_path=self._scope.operator_config,
            )
        except ConfigError:
            raise ServiceError("configuration_rejected") from None
        except WorktreeBusy:
            raise ServiceError("busy") from None
        except WorktreeError as exc:
            raise self._map_control_error(exc) from None
        except LeanWeaveError:
            raise ServiceError("operation_failed") from None
        return self._status(parsed.feature_id)

    def cancel(self, request: FeatureRequest | dict[str, Any]) -> FeatureStatus:
        self._revalidate_scope()
        self._require_permission("cancel")
        parsed = self._request(FeatureRequest, request)
        record = self._lookup(parsed.feature_id)
        status, envelope = self._snapshot(record)
        if status.archived or status.status in {
            "success",
            "failed",
            "budget_exhausted",
            "cancelled",
        }:
            return status
        session = FeatureSession(
            source_cwd=self._witness.root,
            llm_provider=self._llm_provider,
            backend=self._backend,
            scoped_manager=self._manager,
        )
        try:
            session.cancel(parsed.feature_id)
        except WorktreeBusy:
            raise ServiceError("busy") from None
        except WorktreeError as exc:
            raise self._map_control_error(exc) from None
        return self._status(parsed.feature_id)

    def _challenge_from_envelope(
        self,
        record: RoutingRecord,
        state: Any,
        control: Any,
        *,
        strict: bool = False,
    ) -> ReviewChallenge:
        eligibility_refusal = "approval_conflict" if strict else "review_unavailable"
        if record.phase != ProvisioningPhase.READY:
            raise ServiceError(eligibility_refusal)
        if getattr(control, "mode", None) is not ExecutionMode.REVIEW:
            raise ServiceError(eligibility_refusal)
        if state.stage in {Stage.DONE, Stage.FAILED}:
            raise ServiceError(eligibility_refusal)
        gate = getattr(control, "review_gate", None)
        if gate is None or gate.accepted or gate.token is None:
            raise ServiceError(eligibility_refusal)
        if state.plan is None:
            raise ServiceError(eligibility_refusal)
        if plan_digest(state.plan) != gate.plan_digest:
            raise ServiceError("review_unavailable")
        if any(
            getattr(control, name, None) is not None
            for name in (
                "pending_effect",
                "applied_effect",
                "inflight_stage",
                "open_attempt",
            )
        ):
            raise ServiceError("inspection_required")
        if not review_token_is_fresh(gate.token):
            raise ServiceError(eligibility_refusal)
        plan = state.plan
        if len(plan.tasks) > 32:
            raise ServiceError("review_unavailable")
        try:
            goal = _public_text(
                plan.goal,
                MAX_PUBLIC_PATH_BYTES,
                newlines=False,
                sensitive=self._sensitive_text,
            )
            tasks: list[ReviewTask] = []
            for task in plan.tasks:
                if _SAFE_PUBLIC_ID.fullmatch(task.id) is None:
                    raise ValueError("unsafe id")
                if self._sensitive_text(task.id):
                    raise ValueError("secret id")
                if len(task.files) > 32 or len(task.depends_on) > 32:
                    raise ValueError("too many entries")
                title = _public_text(
                    task.title,
                    MAX_PUBLIC_PATH_BYTES,
                    newlines=False,
                    sensitive=self._sensitive_text,
                )
                description = _public_text(
                    task.description,
                    8_192,
                    newlines=True,
                    sensitive=self._sensitive_text,
                )
                files: list[str] = []
                for raw in task.files:
                    path = normalize_tool_path(raw)
                    if is_hard_denied(path, state_dir=record.state_dir):
                        raise ValueError("denied path")
                    if len(path.encode("utf-8")) > MAX_PUBLIC_PATH_BYTES:
                        raise ValueError("long path")
                    if self._sensitive_text(path):
                        raise ValueError("secret path")
                    files.append(path)
                depends_on: list[str] = []
                for dependency in task.depends_on:
                    if _SAFE_PUBLIC_ID.fullmatch(dependency) is None:
                        raise ValueError("unsafe dependency")
                    if self._sensitive_text(dependency):
                        raise ValueError("secret dependency")
                    depends_on.append(dependency)
                tasks.append(
                    ReviewTask(
                        id=task.id,
                        title=title,
                        description=description,
                        files=files,
                        depends_on=depends_on,
                    )
                )
        except (ValueError, TypeError):
            raise ServiceError("review_unavailable") from None
        challenge = ReviewChallenge(
            feature_id=record.feature_id,
            plan_digest=gate.plan_digest,
            token=gate.token,
            goal=goal,
            testing=plan.settings.get("testing") is True,
            tasks=tasks,
        )
        if len(compact_json_bytes(challenge)) > MAX_PUBLIC_BYTES:
            raise ServiceError("review_unavailable")
        return challenge

    def _map_control_error(self, exc: WorktreeError) -> ServiceError:
        code = str(exc)
        if code in {"cancel_requires_inspection", "cancel_state_unavailable"}:
            return ServiceError("inspection_required")
        if code in {"cancel_marker_failed"}:
            return ServiceError("operation_uncertain")
        if code in {
            "head_mismatch",
            "worktree_root_mismatch",
            "common_dir_mismatch",
            "git_dir_mismatch",
            "branch_mismatch",
            "review_already_accepted",
            "stale_plan",
            "stale_baseline",
            "stale_binding",
            "invalid_review_token",
        }:
            return ServiceError("approval_conflict")
        if code in {"routing_missing", "routing_foreign"}:
            return ServiceError("not_found")
        if code in {"lease_busy"}:
            return ServiceError("busy")
        return ServiceError("state_unavailable")

    def _status_from_envelope(
        self,
        record: RoutingRecord,
        state: Any,
        control: Any,
        *,
        archived: bool,
        marker: bool,
    ) -> FeatureStatus:
        workflow = project_result(state, control)
        unsafe = self._unsafe_effect(control, include_open=False)
        gate = getattr(control, "review_gate", None)
        unaccepted_gate = gate is not None and not gate.accepted
        review_eligible = not self._unsafe_effect(control, include_open=True)
        if (
            unaccepted_gate
            and review_eligible
            and not marker
            and state.stage not in {Stage.DONE, Stage.FAILED}
        ):
            # Covers the window before the pause checkpoint lands, not only an
            # explicit interrupted stage.
            fresh = gate.token is not None and review_token_is_fresh(gate.token)
            return FeatureStatus(
                feature_id=record.feature_id,
                status="interrupted",
                stage=state.stage.value,
                reason="review_pending",
                next_action=(
                    "none" if archived else ("review" if fresh else "inspect")
                ),
                cancel_requested=marker,
                archived=archived,
            )
        if workflow.status is WorkflowStatus.INTERRUPTED:
            reason = workflow.reason
            if unsafe or reason in _INSPECTION_REASONS:
                return self._inspection(record, state, marker, archived)
            if reason in {"context_insufficient", "context_stale"}:
                return FeatureStatus(
                    feature_id=record.feature_id,
                    status="interrupted",
                    stage=state.stage.value,
                    reason="context_refused",
                    next_action="none" if archived else "resume",
                    cancel_requested=marker,
                    archived=archived,
                )
            if reason == "run_in_progress":
                return FeatureStatus(
                    feature_id=record.feature_id,
                    status="in_progress",
                    stage=state.stage.value,
                    reason="run_in_progress",
                    next_action="status",
                    cancel_requested=marker,
                    archived=archived,
                )
            if reason == "review_pending":
                return FeatureStatus(
                    feature_id=record.feature_id,
                    status="interrupted",
                    stage=state.stage.value,
                    reason="review_pending",
                    next_action="none" if archived else "review",
                    cancel_requested=marker,
                    archived=archived,
                )
            if reason == "provider_error":
                return FeatureStatus(
                    feature_id=record.feature_id,
                    status="interrupted",
                    stage=state.stage.value,
                    reason="provider_error",
                    next_action="none" if archived else "resume",
                    cancel_requested=marker,
                    archived=archived,
                )
            return FeatureStatus(
                feature_id=record.feature_id,
                status="interrupted",
                stage=state.stage.value,
                reason="interrupted",
                next_action="none" if archived else "resume",
                cancel_requested=marker,
                archived=archived,
            )
        mapped = _TERMINAL_STATUS.get(workflow.status)
        if mapped is None:
            return self._inspection(record, state, marker, archived)
        status, reason = mapped
        if workflow.reason in _INSPECTION_REASONS:
            return self._inspection(record, state, marker, archived)
        return FeatureStatus(
            feature_id=record.feature_id,
            status=status,
            stage=state.stage.value,
            reason=reason,
            next_action="none" if archived else "result",
            cancel_requested=marker,
            archived=archived,
        )

    def _inspection(
        self,
        record: RoutingRecord,
        state: Any,
        marker: bool,
        archived: bool,
    ) -> FeatureStatus:
        return FeatureStatus(
            feature_id=record.feature_id,
            status=(
                "success"
                if state.stage is Stage.DONE
                else "failed"
                if state.stage is Stage.FAILED
                else "interrupted"
            ),
            stage=state.stage.value,
            reason="inspection_required",
            next_action="inspect",
            cancel_requested=marker,
            archived=archived,
        )

    @staticmethod
    def _unsafe_effect(control: Any, *, include_open: bool = False) -> bool:
        # ``inflight_stage`` and ``open_attempt`` are point-in-time markers of a
        # possibly live run; status reports ``in_progress`` rather than claiming
        # the process is dead. Resume/cancel apply their own stricter rules.
        names = ["pending_effect", "applied_effect"]
        if include_open:
            names.extend(["inflight_stage", "open_attempt"])
        return any(getattr(control, name, None) is not None for name in names)


def _public_text(
    value: Any,
    maximum: int,
    *,
    newlines: bool,
    sensitive: Any = None,
) -> str:
    if not isinstance(value, str):
        raise ValueError("text required")
    try:
        encoded = value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError("invalid unicode") from exc
    if len(encoded) > maximum:
        raise ValueError("text too large")
    for char in value:
        code = ord(char)
        if code < 32:
            if newlines and char in {"\n", "\t"}:
                continue
            raise ValueError("control character")
        if code == 127:
            raise ValueError("control character")
    if sensitive is not None:
        if sensitive(value):
            raise ValueError("credential-like text")
    elif contains_secret(value):
        raise ValueError("credential-like text")
    return value


def _fit_result(result: FeatureResult) -> FeatureResult:
    while (
        result.tasks
        and len(compact_json_bytes(result)) > MAX_PUBLIC_BYTES
    ):
        result = result.model_copy(
            update={"tasks": result.tasks[:-1], "truncated": True}
        )
    return result


def _fit_diff(result: FeatureDiff) -> FeatureDiff:
    while (
        result.entries
        and len(compact_json_bytes(result)) > MAX_PUBLIC_BYTES
    ):
        result = result.model_copy(
            update={"entries": result.entries[:-1], "truncated": True}
        )
    return result
