"""Stage-scoped, revision-bound context package compiler.

This module is an explicit local API.  It composes existing V2 packing,
dependency proof, source admission and wire normalization into one reproducible
package.  It owns no retrieval, approval, provider, state, ledger or expansion
authority; the trusted caller supplies the approved scan universe, read filter
and configured packer.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Literal, Sequence

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from lean_weave.context.models import iter_lines, normalize_relative_path, validate_text
from lean_weave.context.packing_gateway import prepare_packed_request
from lean_weave.context.packing_models import (
    PackEnvelope,
    PackRequest,
    PackedContextV2,
    RequiredEdge,
    SymbolSelector,
    validate_task_id,
)
from lean_weave.context.packing_tokens import canonical_json
from lean_weave.context.packer import Composition, ContextPacker
from lean_weave.context.policy import contains_secret
from lean_weave.context.repository import Repository
from lean_weave.context.retrieval_models import validate_retrieval_query
from lean_weave.contracts._types import LLMRequest
from lean_weave.contracts.deepseek_request import (
    normalize_chat_request,
    project_wire,
    wire_fingerprint,
)
from lean_weave.errors import (
    ContextPreparationError,
    GitOperationError,
    InvalidContextRequest,
)
from lean_weave.knowledge.contracts import SourceSpan, span_sha256
from lean_weave.logging_setup import get_logger
from lean_weave.worktree.git import read_checkout_head

log = get_logger("context.stage_package")

STAGE_PACKAGE_VERSION = 1
MAX_REQUIREMENTS = 64
MAX_SOURCE_REFS = 16
MAX_REQUIRED_EDGES = 64
MAX_EVIDENCE = 64
MAX_TEXT_CHARS = 65536
MAX_QUERY_CHARS = 2000

RequirementKind = Literal[
    "acceptance",
    "plan_contract",
    "allowed_changes",
    "active_task",
    "resume_boundary",
    "prerequisites",
    "required_checks",
    "check_policy",
    "diagnostics",
    "constraint",
    "plan_context",
]
StageProfile = Literal["plan", "improve", "implement", "continue", "verify", "fix"]
GitMode = Literal["required", "none"]

_REQUIRED_KINDS: dict[str, frozenset[str]] = {
    "plan": frozenset({"acceptance", "plan_contract"}),
    "improve": frozenset({"acceptance", "allowed_changes"}),
    "implement": frozenset({"acceptance", "active_task", "prerequisites"}),
    "continue": frozenset(
        {"acceptance", "active_task", "resume_boundary", "prerequisites"}
    ),
    "verify": frozenset({"acceptance", "required_checks", "check_policy"}),
    "fix": frozenset(
        {"acceptance", "active_task", "diagnostics", "required_checks"}
    ),
}
_OPTIONAL_KINDS = frozenset({"constraint", "plan_context"})
_METADATA_STAGES = frozenset({"plan", "verify"})
_BOUNDED_STAGES = frozenset({"implement", "continue", "fix"})
_NATIVE_STAGE = {
    "plan": "plan",
    "improve": "implement",
    "implement": "implement",
    "continue": "implement",
    "verify": "verify",
    "fix": "retry",
}
_COUNTER_ID = "conservative_estimate"


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


def _canonical_sha(value: Any) -> str:
    return "sha256:" + hashlib.sha256(
        canonical_json(value).encode("utf-8")
    ).hexdigest()


def _text_sha(value: str) -> str:
    return "sha256:" + hashlib.sha256(value.encode("utf-8")).hexdigest()


def _refuse(category: str, reason: str) -> None:
    raise ContextPreparationError(category, reason)


class StageRequirement(_Model):
    id: str = Field(min_length=1, max_length=64)
    kind: RequirementKind
    text: str

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: str) -> str:
        if value != value.strip() or any(ord(char) < 32 or ord(char) == 127 for char in value):
            raise ValueError("requirement id must be canonical and printable")
        return value

    @field_validator("text")
    @classmethod
    def validate_requirement_text(cls, value: str) -> str:
        validate_text(value, what="requirement")
        if len(value) > MAX_TEXT_CHARS:
            raise ValueError("requirement text exceeds the mandatory bound")
        return value


class SourceRef(_Model):
    path: str
    qualified_name: str | None = None
    occurrence: int | None = Field(default=None, ge=0)

    @field_validator("path")
    @classmethod
    def validate_path(cls, value: str) -> str:
        return normalize_relative_path(value)

    @model_validator(mode="after")
    def validate_shape(self) -> "SourceRef":
        if self.occurrence is not None and self.qualified_name is None:
            raise ValueError("occurrence requires a qualified name")
        if self.qualified_name is not None and not self.qualified_name.strip():
            raise ValueError("qualified name must be non-empty")
        return self


class EvidenceWitness(_Model):
    """Optional reviewed V5 pointer; never prompt text or a fact-store claim."""

    path: str
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)
    source_digest: str
    raw_revision: str
    span_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")

    @field_validator("path")
    @classmethod
    def validate_path(cls, value: str) -> str:
        return normalize_relative_path(value)

    @field_validator("source_digest", "raw_revision")
    @classmethod
    def validate_digest(cls, value: str) -> str:
        if not value.startswith("sha256:") or len(value) <= 7:
            raise ValueError("digest must use the sha256: prefix")
        return value

    @model_validator(mode="after")
    def validate_span(self) -> "EvidenceWitness":
        if self.end_line < self.start_line:
            raise ValueError("end_line must be >= start_line")
        return self


class StageContextSpec(_Model):
    """One trusted stage descriptor.  No member grants filesystem permission."""

    version: Literal[1] = STAGE_PACKAGE_VERSION
    stage: StageProfile
    task_id: str
    objective: str
    requirements: tuple[StageRequirement, ...] = Field(min_length=1, max_length=MAX_REQUIREMENTS)
    source_refs: tuple[SourceRef, ...] = Field(default=(), max_length=MAX_SOURCE_REFS)
    required_edges: tuple[RequiredEdge, ...] = Field(default=(), max_length=MAX_REQUIRED_EDGES)
    evidence: tuple[EvidenceWitness, ...] = Field(default=(), max_length=MAX_EVIDENCE)
    check_ids: tuple[str, ...] = ()
    output_tokens: int = Field(gt=0)
    expansion: Literal["none", "bounded"] = "none"

    @field_validator("task_id")
    @classmethod
    def validate_task(cls, value: str) -> str:
        return validate_task_id(value)

    @field_validator("objective")
    @classmethod
    def validate_objective(cls, value: str) -> str:
        validate_text(value, what="objective")
        if len(value) > MAX_TEXT_CHARS:
            raise ValueError("objective exceeds the mandatory bound")
        return value

    @field_validator("check_ids")
    @classmethod
    def validate_checks(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        seen: set[str] = set()
        result: list[str] = []
        for item in value:
            if (
                not isinstance(item, str)
                or item != item.strip()
                or not item
                or len(item) > 128
                or any(ord(char) < 32 or ord(char) == 127 for char in item)
                or contains_secret(item)
            ):
                raise ValueError("check ids must be canonical printable identifiers")
            if item not in seen:
                seen.add(item)
                result.append(item)
        return tuple(result)

    @model_validator(mode="after")
    def validate_profile(self) -> "StageContextSpec":
        ids: set[str] = set()
        kinds = {item.kind for item in self.requirements}
        for item in self.requirements:
            if item.id in ids:
                raise ValueError("duplicate requirement id")
            ids.add(item.id)
        allowed = _REQUIRED_KINDS[self.stage] | _OPTIONAL_KINDS
        if not kinds <= allowed:
            raise ValueError("requirement kind is not valid for this stage")
        if not _REQUIRED_KINDS[self.stage] <= kinds:
            raise ValueError("mandatory requirement kinds are missing")
        if self.stage in _METADATA_STAGES:
            if self.required_edges or self.evidence:
                raise ValueError("metadata-only profiles cannot pin source evidence")
            if self.expansion != "none":
                raise ValueError("metadata-only profiles cannot expand")
        else:
            if not self.source_refs:
                raise ValueError("source-bearing profiles require at least one anchor")
        if self.stage in _BOUNDED_STAGES and self.expansion != "bounded":
            raise ValueError("this stage requires bounded expansion")
        if self.stage not in _BOUNDED_STAGES and self.expansion != "none":
            raise ValueError("this stage does not allow expansion")
        if self.stage in {"verify", "fix"} and not self.check_ids:
            raise ValueError("this stage requires selected check ids")
        shapes = {item.qualified_name is None for item in self.source_refs}
        if len(shapes) > 1:
            raise ValueError("source refs must use one shape per invocation")
        paths = [item.path for item in self.source_refs]
        if len(paths) != len(set(paths)):
            raise ValueError("source refs must be unique")
        for edge in self.required_edges:
            if edge.external and not any(
                item.path == edge.origin_path for item in self.source_refs
            ):
                raise ValueError("external edge origin must be an admitted source ref")
        return self

    @property
    def metadata_only(self) -> bool:
        return self.stage in _METADATA_STAGES

    @property
    def native_stage(self) -> str:
        return _NATIVE_STAGE[self.stage]


class RequirementRow(_Model):
    id: str
    kind: str
    text_sha256: str


class ScopeRow(_Model):
    path: str
    raw_revision: str


class SourceRevisionRow(_Model):
    path: str
    digest: str


class EvidenceRow(_Model):
    path: str
    start_line: int
    end_line: int
    source_digest: str
    raw_revision: str
    span_sha256: str


class StagePackageManifest(_Model):
    version: Literal[1] = STAGE_PACKAGE_VERSION
    stage: str
    native_stage: str
    task_id: str
    objective_sha256: str
    spec_sha256: str
    requirement_rows: tuple[RequirementRow, ...]
    requirement_set_sha256: str
    scope_witness: tuple[ScopeRow, ...]
    absent_paths: tuple[str, ...]
    source_revisions: tuple[SourceRevisionRow, ...]
    evidence: tuple[EvidenceRow, ...]
    git_head: str | None
    policy_sha256: str
    counter_id: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    messages_sha256: str
    wire_fingerprint: str
    model: str
    thinking: str
    tools_sha256: str | None
    response_format_sha256: str | None
    coverage_status: str
    coverage_complete: bool
    definitions_added: int
    imports_added: int


@dataclass(frozen=True)
class StageContextPackage:
    """In-process handle; imported manifests grant no access or authority."""

    manifest: StagePackageManifest
    manifest_bytes: bytes
    manifest_sha256: str
    spec: StageContextSpec = field(repr=False, compare=False)
    pack: PackedContextV2
    request: LLMRequest
    pack_request: PackRequest | None = field(default=None, repr=False, compare=False)
    composition: Composition | None = field(default=None, repr=False, compare=False)

    @property
    def messages(self) -> tuple[dict[str, Any], ...]:
        return tuple(dict(message) for message in self.pack.messages)

    @property
    def dispatchable(self) -> bool:
        return self.pack.dispatchable


def _policy_payload(
    packer: ContextPacker,
    *,
    scan_paths: frozenset[str],
    git_mode: str,
) -> dict[str, Any]:
    context = packer.repository.config
    return {
        "packing": context.packing.model_dump(mode="json"),
        "retrieval": context.retrieval.model_dump(mode="json"),
        "dependency": context.dependency_coverage.model_dump(mode="json"),
        "exclusions": sorted(context.exclusions),
        "protected": sorted(packer.repository.protected_paths),
        "limits": {
            "candidate_bytes_max": context.candidate_bytes_max,
            "scan_bytes_max": context.scan_bytes_max,
            "visited_entries_max": context.visited_entries_max,
            "per_file_chars_max": context.per_file_chars_max,
            "total_code_chars_max": context.total_code_chars_max,
            "digest_chars_max": context.digest_chars_max,
        },
        "scan_paths": sorted(scan_paths),
        "git_mode": git_mode,
        "counter": _COUNTER_ID,
    }


def _policy_sha(
    packer: ContextPacker, *, scan_paths: frozenset[str], git_mode: str
) -> str:
    return _canonical_sha(_policy_payload(packer, scan_paths=scan_paths, git_mode=git_mode))


def _render_task(spec: StageContextSpec) -> str:
    grouped: list[dict[str, Any]] = []
    index: dict[str, dict[str, Any]] = {}
    for item in spec.requirements:
        existing = index.get(item.text)
        if existing is None:
            row = {"text": item.text, "ids": [item.id], "kinds": [item.kind]}
            index[item.text] = row
            grouped.append(row)
        else:
            existing["ids"].append(item.id)
            if item.kind not in existing["kinds"]:
                existing["kinds"].append(item.kind)
    lines = ["OBJECTIVE", spec.objective, "", "REQUIREMENTS"]
    for row in grouped:
        ids = "/".join(row["ids"])
        kinds = "|".join(row["kinds"])
        lines.append(f"- [{ids}] ({kinds}) {row['text']}")
    return "\n".join(lines)


def _query_for(objective: str) -> str:
    folded = " ".join(objective.split())
    if len(folded) > MAX_QUERY_CHARS:
        folded = folded[:MAX_QUERY_CHARS]
    return validate_retrieval_query(folded)


def _head_for(root, git_mode: str) -> str | None:
    try:
        head = read_checkout_head(root)
    except GitOperationError as exc:
        _refuse("context_stale", f"git_{exc}")
    if git_mode == "required" and head is None:
        _refuse("context_stale", "git_required")
    if git_mode == "none" and head is not None:
        _refuse("context_insufficient", "git_present")
    return head


def _evidence_rows(
    spec: StageContextSpec,
    *,
    pack: PackedContextV2,
    scope_witness: Sequence[tuple[str, str]],
) -> tuple[EvidenceRow, ...]:
    raw_by_path = dict(scope_witness)
    rows: list[EvidenceRow] = []
    for item in spec.evidence:
        covering = [
            fragment
            for fragment in pack.fragments
            if fragment.path == item.path
            and fragment.start_line <= item.start_line
            and fragment.end_line >= item.end_line
        ]
        if not covering:
            _refuse("context_insufficient", "evidence_not_covered")
        fragment = covering[0]
        if fragment.digest != item.source_digest:
            _refuse("context_stale", "evidence_digest_mismatch")
        raw = raw_by_path.get(item.path)
        if raw is None or raw != item.raw_revision:
            _refuse("context_stale", "evidence_revision_mismatch")
        start = item.start_line - fragment.start_line + 1
        end = item.end_line - fragment.start_line + 1
        expected = span_sha256(fragment.text, SourceSpan(start_line=start, end_line=end))
        if expected != item.span_sha256:
            _refuse("context_stale", "evidence_span_mismatch")
        rows.append(
            EvidenceRow(
                path=item.path,
                start_line=item.start_line,
                end_line=item.end_line,
                source_digest=item.source_digest,
                raw_revision=item.raw_revision,
                span_sha256=item.span_sha256,
            )
        )
    return tuple(rows)


def compile_stage_package(
    spec: StageContextSpec,
    *,
    packer: ContextPacker,
    scan_paths: Iterable[str],
    read_filter: Callable[[str], bool],
    system_instructions: str,
    envelope: PackEnvelope,
    output_cap: int,
    git_mode: GitMode = "required",
    editable_revisions: Sequence[tuple[str, str]] = (),
) -> StageContextPackage:
    """Compile one revision-bound package without dispatch or persistence."""

    if not isinstance(spec, StageContextSpec):
        _refuse("context_insufficient", "invalid_stage_spec")
    if envelope.replay:
        _refuse("context_insufficient", "replay_forbidden")
    try:
        validate_text(system_instructions, what="system instructions")
    except (InvalidContextRequest, Exception) as exc:  # noqa: BLE001
        _refuse("context_insufficient", "invalid_system_instructions")
    if git_mode not in {"required", "none"}:
        _refuse("context_insufficient", "invalid_git_mode")
    if isinstance(output_cap, bool) or not isinstance(output_cap, int) or output_cap <= 0:
        _refuse("context_insufficient", "invalid_output_cap")

    universe: list[str] = []
    for item in scan_paths:
        try:
            universe.append(normalize_relative_path(item))
        except Exception:  # noqa: BLE001
            _refuse("context_insufficient", "invalid_scan_path")
    scan_universe = frozenset(universe)
    for ref in spec.source_refs:
        if ref.path not in scan_universe:
            _refuse("context_insufficient", "anchor_outside_scope")
    for edge in spec.required_edges:
        if edge.origin_path not in scan_universe or edge.import_path not in scan_universe:
            _refuse("context_insufficient", "edge_outside_scope")
        if edge.target_path is not None and edge.target_path not in scan_universe:
            _refuse("context_insufficient", "edge_target_outside_scope")

    head_before = _head_for(packer.repository.root, git_mode)
    task_specification = _render_task(spec)

    request = PackRequest(
        task_id=spec.task_id,
        query=_query_for(spec.objective),
        task_specification=task_specification,
        system_instructions=system_instructions,
        level="l0" if spec.metadata_only else "l1",
        required_paths=tuple(
            item.path
            for item in spec.source_refs
            if item.qualified_name is None and not spec.metadata_only
        ),
        required_symbols=tuple(
            SymbolSelector(
                path=item.path,
                qualified_name=item.qualified_name,
                occurrence=item.occurrence,
            )
            for item in spec.source_refs
            if item.qualified_name is not None and not spec.metadata_only
        ),
        output_paths=() if spec.metadata_only else tuple(sorted(scan_universe)),
        envelope=envelope,
        allow_empty_map=spec.metadata_only,
        output_tokens=output_cap,
        editable_revisions=tuple(editable_revisions),
    )

    packed_paths = frozenset() if spec.metadata_only else scan_universe
    try:
        result, composition = packer.compose_scoped(
            request,
            scan_paths=packed_paths,
            read_filter=read_filter,
            output_cap=output_cap,
            required_only=True,
            required_edges=spec.required_edges,
            include_scope_witness=True,
        )
    except (InvalidContextRequest, ValueError) as exc:  # noqa: BLE001
        _refuse("context_insufficient", f"compile_rejected:{type(exc).__name__}")

    if result.status != "ready" or result.pack is None or composition is None:
        reason = result.reason_codes[0] if result.reason_codes else "context_insufficient"
        category = "budget_exhausted" if "budget" in reason else "context_insufficient"
        _refuse(category, reason)

    head_after = _head_for(packer.repository.root, git_mode)
    if head_after != head_before:
        _refuse("context_stale", "git_head_changed")

    pack = result.pack
    witness = composition.scope_witness
    evidence = _evidence_rows(spec, pack=pack, scope_witness=witness)

    native_stage = spec.native_stage
    prepared = prepare_packed_request(
        pack,
        feature_id=spec.task_id,
        stage=native_stage,  # type: ignore[arg-type]
        outbound_paths=tuple(sorted(scan_universe)) if not spec.metadata_only else (),
    )
    wire = project_wire(
        normalize_chat_request(
            model=pack.model,
            messages=list(pack.messages),
            tools=list(pack.tools) or None,
            response_format=dict(pack.response_format) if pack.response_format else None,
            thinking=pack.thinking,  # type: ignore[arg-type]
            output_cap=pack.metrics.output_tokens,
            max_output_tokens=None,
        )
    )
    requirement_rows = tuple(
        RequirementRow(id=item.id, kind=item.kind, text_sha256=_text_sha(item.text))
        for item in spec.requirements
    )
    manifest = StagePackageManifest(
        stage=spec.stage,
        native_stage=native_stage,
        task_id=spec.task_id,
        objective_sha256=_text_sha(spec.objective),
        spec_sha256=_canonical_sha(spec.model_dump(mode="json")),
        requirement_rows=requirement_rows,
        requirement_set_sha256=_canonical_sha(
            [row.model_dump(mode="json") for row in requirement_rows]
        ),
        scope_witness=tuple(ScopeRow(path=path, raw_revision=revision) for path, revision in witness),
        absent_paths=composition.absent_paths,
        source_revisions=tuple(
            SourceRevisionRow(path=item.path, digest=item.digest)
            for item in pack.source_revisions
        ),
        evidence=evidence,
        git_head=head_before,
        policy_sha256=_policy_sha(packer, scan_paths=packed_paths, git_mode=git_mode),
        counter_id=_COUNTER_ID,
        input_tokens=pack.metrics.input_tokens,
        output_tokens=pack.metrics.output_tokens,
        total_tokens=pack.metrics.total_tokens,
        messages_sha256=_canonical_sha(list(pack.messages)),
        wire_fingerprint=wire_fingerprint(wire),
        model=pack.model,
        thinking=pack.thinking,
        tools_sha256=None if not pack.tools else _canonical_sha(list(pack.tools)),
        response_format_sha256=None
        if not pack.response_format
        else _canonical_sha(dict(pack.response_format)),
        coverage_status="disabled"
        if pack.dependency_coverage is None
        else pack.dependency_coverage.status,
        coverage_complete=True
        if pack.dependency_coverage is None
        else pack.dependency_coverage.coverage_complete,
        definitions_added=0
        if pack.dependency_coverage is None
        else pack.dependency_coverage.definitions_added,
        imports_added=0
        if pack.dependency_coverage is None
        else pack.dependency_coverage.imports_added,
    )
    manifest_bytes = canonical_json(manifest.model_dump(mode="json")).encode("utf-8")
    manifest_sha256 = "sha256:" + hashlib.sha256(manifest_bytes).hexdigest()
    log.debug(
        "[StagePackage] compiled stage=%s native=%s requirements=%s fragments=%s tokens=%s",
        spec.stage,
        native_stage,
        len(spec.requirements),
        len(pack.fragments),
        pack.metrics.input_tokens,
    )
    return StageContextPackage(
        manifest=manifest,
        manifest_bytes=manifest_bytes,
        manifest_sha256=manifest_sha256,
        spec=spec,
        pack=pack.model_copy(deep=True),
        request=prepared,
        pack_request=request,
        composition=composition,
    )


def require_current_stage_package(
    package: StageContextPackage,
    *,
    packer: ContextPacker,
    scan_paths: Iterable[str],
    read_filter: Callable[[str], bool],
    git_mode: GitMode = "required",
) -> PackedContextV2:
    """Re-prove one package against the current checkout without ranking or packing."""

    if not isinstance(package, StageContextPackage):
        _refuse("context_insufficient", "invalid_stage_package")
    spec = package.spec
    manifest = package.manifest
    if spec.native_stage != manifest.native_stage or spec.stage != manifest.stage:
        _refuse("context_stale", "package_stage_mismatch")

    universe: list[str] = []
    for item in scan_paths:
        try:
            universe.append(normalize_relative_path(item))
        except Exception:  # noqa: BLE001
            _refuse("context_insufficient", "invalid_scan_path")
    scan_universe = frozenset(universe)
    packed_paths = frozenset() if spec.metadata_only else scan_universe
    if _policy_sha(packer, scan_paths=packed_paths, git_mode=git_mode) != manifest.policy_sha256:
        _refuse("context_stale", "policy_changed")

    head_before = _head_for(packer.repository.root, git_mode)
    if head_before != manifest.git_head:
        _refuse("context_stale", "git_head_changed")

    expected = {row.path: row.raw_revision for row in manifest.scope_witness}
    repository: Repository = packer.repository
    try:
        with repository.scan_retrieval_sources(
            paths=packed_paths, read_filter=read_filter
        ) as scan:
            if not scan.complete or not scan.revalidate():
                _refuse("context_stale", "source_scan_incomplete")
            snapshots = {snapshot.path: snapshot for snapshot in scan.snapshots}
            current = {
                path: snapshot.raw_revision
                for path, snapshot in snapshots.items()
            }
    except ContextPreparationError:
        raise
    except Exception:  # noqa: BLE001
        _refuse("context_stale", "source_unavailable")

    if any(value is None for value in current.values()):
        _refuse("context_stale", "missing_raw_revision")
    if current != expected:
        _refuse("context_stale", "scope_changed")
    for absent in manifest.absent_paths:
        if absent in current:
            _refuse("context_stale", "absence_changed")
    for path in current:
        try:
            allowed = read_filter(path)
        except Exception:  # noqa: BLE001
            allowed = False
        if not allowed:
            _refuse("context_insufficient", "read_denied")

    revisions = {row.path: row.digest for row in manifest.source_revisions}
    for path, digest in revisions.items():
        snapshot = snapshots.get(path)
        if snapshot is None or snapshot.digest != digest:
            _refuse("context_stale", "source_revision_changed")
    _evidence_rows(
        spec,
        pack=package.pack,
        scope_witness=[(row.path, row.raw_revision) for row in manifest.scope_witness],
    )

    wire = project_wire(
        normalize_chat_request(
            model=package.pack.model,
            messages=list(package.pack.messages),
            tools=list(package.pack.tools) or None,
            response_format=dict(package.pack.response_format)
            if package.pack.response_format
            else None,
            thinking=package.pack.thinking,  # type: ignore[arg-type]
            output_cap=package.pack.metrics.output_tokens,
            max_output_tokens=None,
        )
    )
    if wire_fingerprint(wire) != manifest.wire_fingerprint:
        _refuse("context_stale", "wire_changed")
    if _canonical_sha(list(package.pack.messages)) != manifest.messages_sha256:
        _refuse("context_stale", "messages_changed")

    head_after = _head_for(packer.repository.root, git_mode)
    if head_after != head_before:
        _refuse("context_stale", "git_head_changed")
    log.debug(
        "[StagePackage] reproved stage=%s files=%s",
        manifest.stage,
        len(revisions),
    )
    return package.pack.model_copy(deep=True)
