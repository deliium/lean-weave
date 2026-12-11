"""Scoped derivation of disposable knowledge records from admitted sources.

Projection is an explicit, synchronous Python-only operation. It reuses the
existing strict retrieval scan and AST extractor, publishes nothing by default
and keeps identity separate from the location and revision that prove it.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import re
import time
from typing import Any, Callable, Iterable, Iterator

from pydantic import (
    BaseModel,
    ConfigDict,
    ValidationError,
    field_validator,
    model_validator,
)

from lean_weave.code_index.identity import resolve_checkout
from lean_weave.code_index.models import policy_key
from lean_weave.context.models import SymbolKind, iter_lines
from lean_weave.context.python_index import (
    DefinitionFact,
    PythonFacts,
    extract_python_facts,
    extractor_key,
    module_name_for_path,
)
from lean_weave.context.repository import FileSnapshot, Repository, SourceScan
from lean_weave.context.retrieval_models import RetrievalHit
from lean_weave.errors import CodeIndexError, ContextError, ContextScanError
from lean_weave.knowledge.contracts import (
    FileSubject,
    KnowledgeClaim,
    KnowledgeError,
    KnowledgeRecord,
    SourceEvidence,
    SourceSpan,
    SymbolSubject,
    canonical_path,
    encode_record,
    span_sha256,
    validate_record,
)
from lean_weave.logging_setup import get_logger

log = get_logger("knowledge.projection")

MAX_SCOPE_PATHS = 64
MAX_SCOPE_BYTES = 2 * 1024 * 1024
MAX_DEFINITIONS = 4_096
MAX_FINGERPRINT_BYTES = 2 * 1024 * 1024

DEFAULT_CANDIDATE_BYTES_MAX = 131_072
DEFAULT_SCAN_BYTES_MAX = 8_388_608
DEFAULT_VISITED_ENTRIES_MAX = 20_000

_SCOPE_PREFIXES = frozenset({"src", "tests"})
_DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
_FILE_HIT_KINDS = frozenset({"file_head", "lexical_window", "empty_file"})
_SYMBOL_HIT_KINDS = frozenset({"indexed_definition", "live_definition"})



class KnowledgeSelector(BaseModel):
    """Explicit file or symbol selector; symbol components are all-or-none."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    path: str
    local_name: str | None = None
    symbol_kind: SymbolKind | None = None
    definition_start_line: int | None = None

    def __init__(self, **data: Any) -> None:
        try:
            super().__init__(**data)
        except ValidationError:
            raise KnowledgeError("invalid_input") from None

    @field_validator("path")
    @classmethod
    def _path(cls, value: str) -> str:
        try:
            return canonical_path(value)
        except ValueError:
            raise ValueError("path_invalid") from None

    @field_validator("local_name")
    @classmethod
    def _name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not value or any(ord(char) < 32 or ord(char) == 127 for char in value):
            raise ValueError("local_name_invalid")
        return value

    @field_validator("symbol_kind", mode="before")
    @classmethod
    def _kind(cls, value: Any) -> Any:
        if value is None or isinstance(value, SymbolKind):
            return value
        if isinstance(value, str):
            try:
                return SymbolKind(value)
            except ValueError:
                raise ValueError("symbol_kind_invalid") from None
        raise ValueError("symbol_kind_invalid")

    @field_validator("definition_start_line")
    @classmethod
    def _line(cls, value: int | None) -> int | None:
        if value is not None and (type(value) is not int or value < 1 or value > 1_000_000):
            raise ValueError("definition_start_line_invalid")
        return value

    @model_validator(mode="after")
    def _shape(self) -> "KnowledgeSelector":
        symbol_parts = (
            self.local_name is not None,
            self.symbol_kind is not None,
            self.definition_start_line is not None,
        )
        if any(symbol_parts) and not all(symbol_parts):
            raise ValueError("symbol_selector_must_be_complete")
        return self


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _hash(value: Any) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def _refuse(code: str) -> KnowledgeError:
    return KnowledgeError(code)


def _normalized_scope(source_paths: Iterable[str]) -> tuple[str, ...]:
    if isinstance(source_paths, (str, bytes)):
        raise _refuse("invalid_input")
    paths: list[str] = []
    try:
        values = list(source_paths)
    except TypeError:
        raise _refuse("invalid_input") from None
    for value in values:
        try:
            normalized = canonical_path(value)
        except ValueError:
            raise _refuse("invalid_input") from None
        parts = normalized.split("/")
        if len(parts) < 2 or parts[0] not in _SCOPE_PREFIXES:
            raise _refuse("invalid_input")
        if not (normalized.endswith(".py") or normalized.endswith(".pyi")):
            raise _refuse("invalid_input")
        paths.append(normalized)
    unique = tuple(sorted(set(paths)))
    if not unique:
        raise _refuse("invalid_input")
    if len(unique) > MAX_SCOPE_PATHS:
        raise _refuse("record_limit")
    return unique


def _check_limits(scan: SourceScan) -> None:
    policy = scan.policy
    if (
        policy.candidate_bytes_max > DEFAULT_CANDIDATE_BYTES_MAX
        or policy.scan_bytes_max > DEFAULT_SCAN_BYTES_MAX
        or policy.visited_entries_max > DEFAULT_VISITED_ENTRIES_MAX
    ):
        raise _refuse("record_limit")


def _check_repository_limits(repository: Repository) -> None:
    config = repository.config
    if (
        config.candidate_bytes_max > DEFAULT_CANDIDATE_BYTES_MAX
        or config.scan_bytes_max > DEFAULT_SCAN_BYTES_MAX
        or config.visited_entries_max > DEFAULT_VISITED_ENTRIES_MAX
    ):
        raise _refuse("record_limit")


def _admitted_scope(scan: SourceScan, requested: tuple[str, ...]) -> tuple[FileSnapshot, ...]:
    if not scan.complete:
        raise _refuse("scope_unavailable")
    snapshots = tuple(sorted(scan.snapshots, key=lambda item: item.path))
    admitted = tuple(item.path for item in snapshots)
    if admitted != requested:
        # A member of the declared set is absent, denied, ignored or unsupported.
        raise _refuse("evidence_unknown")
    if any(item.raw_revision is None for item in snapshots):
        raise _refuse("evidence_unknown")
    if sum(item.size_bytes for item in snapshots) > MAX_SCOPE_BYTES:
        raise _refuse("record_limit")
    return snapshots


def _scope_revision(
    checkout_key: str,
    scan: SourceScan,
    snapshots: tuple[FileSnapshot, ...],
) -> str:
    policy = scan.policy
    effective_policy = [
        policy_key(
            state_path=policy.state_dir,
            protected_paths=policy.protected_paths,
            exclusions=policy.exclusions,
            candidate_bytes_max=policy.candidate_bytes_max,
        ),
        policy.scan_bytes_max,
        policy.visited_entries_max,
        policy.mode,
    ]
    pairs = [
        [item.path, item.digest, item.raw_revision]
        for item in snapshots
    ]
    return _hash(
        ["lw-knowledge-scope-v1", checkout_key, effective_policy, extractor_key(), pairs]
    )


def _evidence_kind(path: str) -> str:
    return "test" if path.split("/", 1)[0] == "tests" else "source"


def _source_evidence(snapshot: FileSnapshot, span: SourceSpan | None) -> SourceEvidence:
    return SourceEvidence(
        kind=_evidence_kind(snapshot.path),
        path=snapshot.path,
        source_digest=snapshot.digest,
        raw_revision=snapshot.raw_revision or "",
        span=span,
        span_sha256=span_sha256(snapshot.text, span),
    )


def _file_span(snapshot: FileSnapshot) -> SourceSpan | None:
    lines = len(iter_lines(snapshot.text))
    return SourceSpan(start_line=1, end_line=lines) if lines else None


def _file_id(checkout_key: str, snapshot: FileSnapshot) -> str:
    return _hash(["lw-knowledge-file-v1", checkout_key, snapshot.raw_revision])


def _symbol_id(
    checkout_key: str, local_name: str, kind: str, span_hash: str
) -> str:
    return _hash(["lw-knowledge-symbol-v1", checkout_key, local_name, kind, span_hash])


def _extract_facts(
    snapshots: tuple[FileSnapshot, ...],
) -> dict[str, PythonFacts]:
    facts: dict[str, PythonFacts] = {}
    total = 0
    for snapshot in snapshots:
        try:
            result = extract_python_facts(snapshot)
        except (MemoryError, RecursionError):
            raise _refuse("record_limit") from None
        except (ValueError, SyntaxError):
            raise _refuse("evidence_unknown") from None
        if result.status == "parse_limit":
            raise _refuse("record_limit")
        if result.status != "ok":
            raise _refuse("evidence_unknown")
        total += len(result.definitions)
        if total > MAX_DEFINITIONS:
            raise _refuse("record_limit")
        facts[snapshot.path] = result
    return facts


def _project_symbol(
    selector: KnowledgeSelector,
    snapshots: tuple[FileSnapshot, ...],
    facts: dict[str, PythonFacts],
    checkout_key: str,
) -> KnowledgeRecord:
    if selector.symbol_kind is None or selector.local_name is None:
        raise _refuse("invalid_input")
    by_path = {item.path: item for item in snapshots}
    selected_snapshot = by_path[selector.path]
    # The selected declaration must live in the selected file. Cross-file
    # occurrences are checked for identity collisions below, never substituted
    # for the caller's explicit path.
    matches: list[DefinitionFact] = [
        item
        for item in facts[selector.path].definitions
        if item.local_name == selector.local_name
        and item.kind == selector.symbol_kind
        and item.start_line == selector.definition_start_line
    ]
    if not matches:
        raise _refuse("evidence_unknown")
    if len(matches) > 1:
        raise _refuse("identity_conflict")

    selected = matches[0]
    span = SourceSpan(start_line=selected.start_line, end_line=selected.end_line)

    # Only declarations with the selected name and kind participate in the
    # identity check; hashing every definition would spend cap without value.
    fingerprint_bytes = 0
    identities: list[str] = []
    lines_by_path: dict[str, list[str]] = {}
    for path in sorted(facts):
        snapshot = by_path[path]
        for item in facts[path].definitions:
            if (
                item.local_name != selector.local_name
                or item.kind.value != selector.symbol_kind.value
            ):
                continue
            item_span = SourceSpan(start_line=item.start_line, end_line=item.end_line)
            if path not in lines_by_path:
                lines_by_path[path] = iter_lines(snapshot.text)
            lines = lines_by_path[path]
            if item_span.end_line > len(lines):
                raise _refuse("evidence_unknown")
            chunk = "\n".join(lines[item_span.start_line - 1 : item_span.end_line])
            fingerprint_bytes += len(chunk.encode("utf-8"))
            if fingerprint_bytes > MAX_FINGERPRINT_BYTES:
                raise _refuse("record_limit")
            identities.append(
                _symbol_id(
                    checkout_key,
                    item.local_name,
                    item.kind.value,
                    hashlib.sha256(chunk.encode("utf-8")).hexdigest(),
                )
            )
    if len(set(identities)) != len(identities):
        raise _refuse("identity_conflict")

    span_hash = span_sha256(selected_snapshot.text, span)
    file_id = _file_id(checkout_key, selected_snapshot)
    symbol_id = _symbol_id(
        checkout_key, selected.local_name, selected.kind.value, span_hash
    )
    record = KnowledgeRecord(
        schema_version=1,
        scope_key=checkout_key,
        scope_revision="0" * 64,
        record_id=symbol_id,
        subject=SymbolSubject(
            kind="symbol",
            symbol_id=symbol_id,
            file_id=file_id,
            path=selected_snapshot.path,
            local_name=selected.local_name,
            symbol_kind=selected.kind,
        ),
        evidence=(_source_evidence(selected_snapshot, span),),
        claims=(
            KnowledgeClaim(
                kind="declared_signature",
                value=selected.signature,
                evidence_indices=(0,),
                state="verified",
            ),
        ),
        state="verified",
    )
    return record


def _project_file(
    selector: KnowledgeSelector,
    snapshots: tuple[FileSnapshot, ...],
    checkout_key: str,
) -> KnowledgeRecord:
    by_path = {item.path: item for item in snapshots}
    selected = by_path[selector.path]
    file_id = _file_id(checkout_key, selected)
    duplicate = any(
        item.path != selected.path
        and item.raw_revision == selected.raw_revision
        for item in snapshots
    )
    if duplicate:
        raise _refuse("identity_conflict")
    span = _file_span(selected)
    record = KnowledgeRecord(
        schema_version=1,
        scope_key=checkout_key,
        scope_revision="0" * 64,
        record_id=file_id,
        subject=FileSubject(kind="file", file_id=file_id, path=selected.path),
        evidence=(_source_evidence(selected, span),),
        claims=(),
        state="verified",
    )
    return record


def _with_scope_revision(record: KnowledgeRecord, revision: str) -> KnowledgeRecord:
    return KnowledgeRecord(
        schema_version=record.schema_version,
        scope_key=record.scope_key,
        scope_revision=revision,
        record_id=record.record_id,
        subject=record.subject,
        evidence=record.evidence,
        claims=record.claims,
        state=record.state,
    )


def _build_record(
    selector: KnowledgeSelector,
    snapshots: tuple[FileSnapshot, ...],
    checkout_key: str,
    revision: str,
    *,
    facts: dict[str, PythonFacts] | None = None,
) -> KnowledgeRecord:
    if selector.local_name is None:
        base = _project_file(selector, snapshots, checkout_key)
    else:
        if facts is None:
            facts = _extract_facts(snapshots)
        base = _project_symbol(selector, snapshots, facts, checkout_key)
    return _with_scope_revision(base, revision)


@contextlib.contextmanager
def _checked_projection(
    repository: Repository,
    requested: tuple[str, ...],
    read_filter: Callable[[str], bool] | None,
) -> Iterator[tuple[SourceScan, tuple[FileSnapshot, ...], str, str]]:
    """Open one checked retrieval scan and keep its witnesses live.

    The caller builds and validates its result inside the context. Final
    checkout, policy and content witnesses run only after a normal exit, so a
    refused result never races a changed source into a caller.
    """

    if not repository.strict_source:
        raise _refuse("scope_unavailable")
    _check_repository_limits(repository)
    try:
        checkout = resolve_checkout(repository.root)
    except CodeIndexError:
        raise _refuse("scope_unavailable") from None

    try:
        with repository.scan_retrieval_sources(
            paths=requested, read_filter=read_filter
        ) as scan:
            _check_limits(scan)
            snapshots = _admitted_scope(scan, requested)
            revision = _scope_revision(checkout.key, scan, snapshots)
            yield scan, snapshots, checkout.key, revision
            try:
                live = resolve_checkout(repository.root)
            except CodeIndexError:
                raise _refuse("scope_unavailable") from None
            if live.key != checkout.key:
                raise _refuse("scope_unavailable")
            if not scan.matches_retrieval_policy(repository) or not scan.revalidate():
                raise _refuse("scope_unavailable")
    except KnowledgeError:
        raise
    except ContextScanError:
        raise _refuse("scope_unavailable") from None
    except ContextError:
        raise _refuse("evidence_unknown") from None
    except CodeIndexError:
        raise _refuse("scope_unavailable") from None
    except ValidationError:
        # Record-construction caps (label/value/line/wire bounds) are limits,
        # not scope failures; keep the typed refusal stable.
        raise _refuse("record_limit") from None
    except (OSError, RuntimeError, ValueError):
        raise _refuse("scope_unavailable") from None


def _project(
    repository: Repository,
    selector: KnowledgeSelector,
    requested: tuple[str, ...],
    read_filter: Callable[[str], bool] | None,
) -> KnowledgeRecord:
    if not repository.strict_source:
        raise _refuse("scope_unavailable")
    if not isinstance(selector, KnowledgeSelector):
        raise _refuse("invalid_input")
    if selector.path not in requested:
        raise _refuse("invalid_input")
    with _checked_projection(repository, requested, read_filter) as (
        _scan,
        snapshots,
        checkout_key,
        revision,
    ):
        record = _build_record(selector, snapshots, checkout_key, revision)
        # Cap before the final witness checks so a refused record never races
        # a changed source into a caller.
        encode_record(record)
        return record


def _selector_from_record(record: KnowledgeRecord) -> KnowledgeSelector:
    subject = record.subject
    if subject.kind == "file":
        return KnowledgeSelector(path=subject.path)
    span = record.evidence[0].span
    if span is None:
        raise _refuse("invalid_input")
    return KnowledgeSelector(
        path=subject.path,
        local_name=subject.local_name,
        symbol_kind=subject.symbol_kind,
        definition_start_line=span.start_line,
    )


def _provenance_checks(
    record: KnowledgeRecord,
    selector: KnowledgeSelector,
    snapshots: tuple[FileSnapshot, ...],
    facts: dict[str, PythonFacts],
    checkout_key: str,
) -> None:
    primary = record.evidence[0]
    by_path = {item.path: item for item in snapshots}
    snapshot = by_path[selector.path]
    if not isinstance(primary, SourceEvidence):
        raise _refuse("invalid_input")
    if primary.raw_revision != snapshot.raw_revision:
        raise _refuse("evidence_stale")
    if primary.source_digest != snapshot.digest:
        raise _refuse("evidence_stale")

    if selector.local_name is None:
        live_file_id = _file_id(checkout_key, snapshot)
        if live_file_id != record.subject.file_id or live_file_id != record.record_id:
            raise _refuse("evidence_stale")
        return

    if primary.span is None:
        raise _refuse("invalid_input")
    matches = [
        item
        for item in facts[selector.path].definitions
        if item.local_name == selector.local_name
        and item.kind.value == (
            selector.symbol_kind.value if selector.symbol_kind else ""
        )
        and item.start_line == selector.definition_start_line
    ]
    if not matches:
        raise _refuse("evidence_stale")
    if len(matches) > 1:
        raise _refuse("identity_conflict")
    fact = matches[0]
    if fact.end_line != primary.span.end_line:
        raise _refuse("evidence_stale")
    live_file_id = _file_id(checkout_key, snapshot)
    if live_file_id != record.subject.file_id:
        raise _refuse("evidence_stale")
    live_symbol_id = _symbol_id(
        checkout_key,
        fact.local_name,
        fact.kind.value,
        span_sha256(snapshot.text, primary.span),
    )
    if live_symbol_id != record.subject.symbol_id or live_symbol_id != record.record_id:
        raise _refuse("evidence_stale")
    if len(record.claims) != 1 or record.claims[0].value != fact.signature:
        raise _refuse("evidence_unknown")


def _fresh(
    selector: KnowledgeSelector,
    snapshots: tuple[FileSnapshot, ...],
    checkout_key: str,
    revision: str,
    *,
    facts: dict[str, PythonFacts] | None = None,
) -> KnowledgeRecord:
    fresh = _build_record(
        selector,
        snapshots,
        checkout_key,
        revision,
        facts=facts,
    )
    encode_record(fresh)
    return fresh


def _require_current(
    repository: Repository,
    record: KnowledgeRecord,
    requested: tuple[str, ...],
    read_filter: Callable[[str], bool] | None,
) -> KnowledgeRecord:
    if not repository.strict_source:
        raise _refuse("scope_unavailable")
    record = validate_record(record)
    if record.state == "inferred":
        raise _refuse("evidence_unknown")
    if record.state == "stale":
        raise _refuse("evidence_stale")
    if not isinstance(record.subject.path, str):
        raise _refuse("invalid_input")
    if record.subject.path not in requested:
        raise _refuse("evidence_unknown")

    try:
        checkout = resolve_checkout(repository.root)
    except CodeIndexError:
        raise _refuse("scope_unavailable") from None
    if record.scope_key != checkout.key:
        raise _refuse("scope_unavailable")

    try:
        with repository.scan_retrieval_sources(
            paths=requested, read_filter=read_filter
        ) as scan:
            _check_limits(scan)
            snapshots = _admitted_scope(scan, requested)
            revision = _scope_revision(checkout.key, scan, snapshots)
            if record.scope_revision != revision:
                raise _refuse("evidence_stale")
            snapshot = {item.path: item for item in snapshots}[record.subject.path]
            primary = record.evidence[0]
            if not isinstance(primary, SourceEvidence):
                raise _refuse("invalid_input")
            if (
                primary.raw_revision != snapshot.raw_revision
                or primary.source_digest != snapshot.digest
            ):
                raise _refuse("evidence_stale")
            selector = _selector_from_record(record)
            facts = _extract_facts(snapshots) if selector.local_name else None
            _provenance_checks(
                record,
                selector,
                snapshots,
                facts or {},
                checkout.key,
            )
            fresh = _fresh(
                selector,
                snapshots,
                checkout.key,
                revision,
                facts=facts,
            )
            try:
                live = resolve_checkout(repository.root)
            except CodeIndexError:
                raise _refuse("scope_unavailable") from None
            if live.key != checkout.key:
                raise _refuse("scope_unavailable")
            if not scan.matches_retrieval_policy(repository) or not scan.revalidate():
                raise _refuse("scope_unavailable")
            return fresh
    except KnowledgeError:
        raise
    except ContextScanError:
        raise _refuse("scope_unavailable") from None
    except ContextError:
        raise _refuse("evidence_unknown") from None
    except CodeIndexError:
        raise _refuse("scope_unavailable") from None
    except ValidationError:
        # Record-construction caps (label/value/line/wire bounds) are limits,
        # not scope failures; keep the typed refusal stable.
        raise _refuse("record_limit") from None
    except (OSError, RuntimeError, ValueError):
        raise _refuse("scope_unavailable") from None



def _valid_range(start: int | None, end: int | None) -> bool:
    return (
        type(start) is int
        and type(end) is int
        and 1 <= start <= end
    )


def _validate_hit(hit: RetrievalHit) -> RetrievalHit:
    if type(hit) is not RetrievalHit:
        raise _refuse("invalid_input")
    try:
        hit = RetrievalHit.model_validate(hit.model_dump(mode="python"))
    except (ValidationError, ValueError, TypeError):
        raise _refuse("invalid_input") from None
    if not isinstance(hit.source_digest, str) or not _DIGEST.match(hit.source_digest):
        raise _refuse("invalid_input")
    if hit.kind == "file":
        if hit.source_kind not in _FILE_HIT_KINDS:
            raise _refuse("invalid_input")
        if hit.definition_start_line is not None:
            raise _refuse("invalid_input")
        if hit.source_kind == "empty_file":
            if hit.start_line is not None or hit.end_line is not None:
                raise _refuse("invalid_input")
        elif not _valid_range(hit.start_line, hit.end_line):
            raise _refuse("invalid_input")
        return hit
    if hit.source_kind not in _SYMBOL_HIT_KINDS:
        raise _refuse("invalid_input")
    if not hit.qualified_name or not hit.qualified_name.strip():
        raise _refuse("invalid_input")
    if hit.definition_start_line is None or hit.definition_start_line < 1:
        raise _refuse("invalid_input")
    if not _valid_range(hit.start_line, hit.end_line):
        raise _refuse("invalid_input")
    return hit


def _project_hit(
    repository: Repository,
    hit: RetrievalHit,
    requested: tuple[str, ...],
    read_filter: Callable[[str], bool] | None,
) -> KnowledgeRecord:
    if not repository.strict_source:
        raise _refuse("scope_unavailable")
    hit = _validate_hit(hit)
    if hit.path not in requested:
        raise _refuse("evidence_unknown")
    try:
        checkout = resolve_checkout(repository.root)
    except CodeIndexError:
        raise _refuse("scope_unavailable") from None

    try:
        with repository.scan_retrieval_sources(
            paths=requested, read_filter=read_filter
        ) as scan:
            _check_limits(scan)
            snapshots = _admitted_scope(scan, requested)
            revision = _scope_revision(checkout.key, scan, snapshots)
            snapshot = {item.path: item for item in snapshots}[hit.path]
            # V2 supplies only the canonical digest. Check it before any
            # symbol lookup so a changed source cannot authorize a claim.
            if hit.source_digest != snapshot.digest:
                raise _refuse("evidence_stale")

            if hit.kind == "file":
                if hit.source_kind == "empty_file":
                    if snapshot.text:
                        raise _refuse("evidence_stale")
                else:
                    lines = len(iter_lines(snapshot.text))
                    if (
                        hit.start_line is None
                        or hit.end_line is None
                        or hit.start_line > lines
                        or hit.end_line > lines
                    ):
                        raise _refuse("evidence_stale")
                selector = KnowledgeSelector(path=hit.path)
                fresh = _fresh(
                    selector, snapshots, checkout.key, revision, facts=None
                )
            else:
                facts = _extract_facts(snapshots)
                module = module_name_for_path(hit.path)
                prefix = f"{module}." if module else ""
                if not prefix or not (hit.qualified_name or "").startswith(prefix):
                    raise _refuse("evidence_unknown")
                local_name = (hit.qualified_name or "")[len(prefix) :]
                if not local_name:
                    raise _refuse("invalid_input")
                matches = [
                    item
                    for item in facts[hit.path].definitions
                    if item.local_name == local_name
                    and item.start_line == hit.definition_start_line
                ]
                if not matches:
                    raise _refuse("evidence_unknown")
                if len(matches) > 1:
                    raise _refuse("identity_conflict")
                fact = matches[0]
                if (
                    hit.start_line is None
                    or hit.end_line is None
                    or hit.start_line < fact.start_line
                    or hit.end_line > fact.end_line
                ):
                    raise _refuse("evidence_stale")
                selector = KnowledgeSelector(
                    path=hit.path,
                    local_name=local_name,
                    symbol_kind=fact.kind,
                    definition_start_line=fact.start_line,
                )
                fresh = _fresh(
                    selector,
                    snapshots,
                    checkout.key,
                    revision,
                    facts=facts,
                )
            try:
                live = resolve_checkout(repository.root)
            except CodeIndexError:
                raise _refuse("scope_unavailable") from None
            if live.key != checkout.key:
                raise _refuse("scope_unavailable")
            if not scan.matches_retrieval_policy(repository) or not scan.revalidate():
                raise _refuse("scope_unavailable")
            return fresh
    except KnowledgeError:
        raise
    except ContextScanError:
        raise _refuse("scope_unavailable") from None
    except ContextError:
        raise _refuse("evidence_unknown") from None
    except CodeIndexError:
        raise _refuse("scope_unavailable") from None
    except ValidationError:
        # Record-construction caps (label/value/line/wire bounds) are limits,
        # not scope failures; keep the typed refusal stable.
        raise _refuse("record_limit") from None
    except (OSError, RuntimeError, ValueError):
        raise _refuse("scope_unavailable") from None


def project_record(
    repository: Repository,
    selector: KnowledgeSelector,
    *,
    source_paths: tuple[str, ...],
    read_filter: Callable[[str], bool] | None = None,
) -> KnowledgeRecord:
    """Derive one verified record from exactly the caller's admitted scope."""

    started = time.monotonic()
    requested = _normalized_scope(source_paths)
    result = _project(repository, selector, requested, read_filter)
    log.debug(
        "[Knowledge.projection] state=verified claims=%s elapsed_ms=%s",
        len(result.claims),
        int((time.monotonic() - started) * 1000),
    )
    return result


def require_current(
    repository: Repository,
    record: KnowledgeRecord,
    *,
    source_paths: tuple[str, ...],
    read_filter: Callable[[str], bool] | None = None,
) -> KnowledgeRecord:
    """Reprove a wire record; stale or unknown evidence is refused."""

    started = time.monotonic()
    requested = _normalized_scope(source_paths)
    result = _require_current(repository, record, requested, read_filter)
    log.debug(
        "[Knowledge.reproof] state=verified claims=%s elapsed_ms=%s",
        len(result.claims),
        int((time.monotonic() - started) * 1000),
    )
    return result


def project_hit(
    repository: Repository,
    hit: RetrievalHit,
    *,
    source_paths: tuple[str, ...],
    read_filter: Callable[[str], bool] | None = None,
) -> KnowledgeRecord:
    """Adapt one untrusted retrieval hit into a fresh record."""

    started = time.monotonic()
    requested = _normalized_scope(source_paths)
    result = _project_hit(repository, hit, requested, read_filter)
    log.debug(
        "[Knowledge.hit] state=verified claims=%s elapsed_ms=%s",
        len(result.claims),
        int((time.monotonic() - started) * 1000),
    )
    return result


__all__ = [
    "KnowledgeSelector",
    "MAX_DEFINITIONS",
    "MAX_SCOPE_BYTES",
    "MAX_SCOPE_PATHS",
    "project_hit",
    "project_record",
    "require_current",
]
