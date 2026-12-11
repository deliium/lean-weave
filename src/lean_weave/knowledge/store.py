"""Explicit, bounded observation store for one trusted local caller.

The public surface answers one question with live source reproof: did this
owner record the currently provable observation in an earlier process? Stored
metadata is evidence of prior observation only. It grants no source authority,
is never read by the default workflow, and never replaces the extraction
surface.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import sys
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from lean_weave.code_index.identity import (
    knowledge_store_location,
    resolve_checkout,
)
from lean_weave.context.dependency_coverage import (
    RELATION_IMPORT_DECL,
    RELATION_IMPORTED_DEF,
    RELATION_QUALIFIED_MODULE,
    RELATION_SAME_FILE,
)
from lean_weave.context.repository import Repository
from lean_weave.errors import CodeIndexError
from lean_weave.knowledge._sqlite_store import (
    MAX_PAYLOAD_BYTES,
    MAX_ROWS,
    KnowledgeSqliteStore,
    KnowledgeStoreError,
    StoredFactRow,
    acquire_lease,
    row_checksum,
)
from lean_weave.knowledge.contracts import (
    KnowledgeError,
    SourceEvidence,
    SourceSpan,
    canonical_path,
)
from lean_weave.knowledge.extraction import (
    EvidenceBatch,
    EvidenceObservation,
    _checked_evidence,
    _normalized_scope,
)
from lean_weave.logging_setup import get_logger

log = get_logger("knowledge.store")

RECORD_VERSION = 1
EXTRACTION_PROOF_VERSION = 1
MAX_SELECTOR_LINE = 1_000_000

FACT_KINDS = frozenset(
    {
        "file_anchor",
        "declared_signature",
        "static_import",
        "static_reference_candidate",
    }
)
FACT_STATES = frozenset({"verified", "inferred"})
RESULT_STATES = frozenset({"verified", "inferred", "stale", "missing", "conflict"})
RELATIONS = frozenset(
    {
        RELATION_IMPORT_DECL,
        RELATION_IMPORTED_DEF,
        RELATION_QUALIFIED_MODULE,
        RELATION_SAME_FILE,
    }
)

_POINTER_KEYS = frozenset(
    {
        "kind",
        "path",
        "source_digest",
        "raw_revision",
        "start_line",
        "end_line",
        "span_sha256",
    }
)
_PAYLOAD_KEYS = frozenset(
    {
        "record_version",
        "scope_revision",
        "kind",
        "state",
        "observation_digest",
        "origin",
        "target",
        "reference_line",
        "depth",
        "relation",
    }
)
_SELECTOR_KEYS = (
    "kind",
    "path",
    "start_line",
    "reference_line",
    "target_path",
    "target_start_line",
)


def _canonical_json(value: object) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )


def _hash(value: object) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8", "strict")).hexdigest()


def _refuse(code: str) -> KnowledgeError:
    return KnowledgeError(code)


@dataclass(frozen=True)
class FactSelector:
    """Exact locator for one supported observation shape."""

    kind: str
    path: str
    start_line: int | None = None
    reference_line: int | None = None
    target_path: str | None = None
    target_start_line: int | None = None


@dataclass(frozen=True)
class StoredFact:
    """Versioned metadata projection retained for one selector slot."""

    record_version: int
    scope_revision: str
    kind: str
    state: str
    observation_digest: str
    origin: SourceEvidence
    target: SourceEvidence | None
    reference_line: int | None
    depth: int | None
    relation: str | None


@dataclass(frozen=True)
class FactResult:
    """One bounded lifecycle outcome. ``changed`` covers committed writes only."""

    state: str
    fact: StoredFact | None
    changed: bool = False


def _positive_line(value: object) -> bool:
    return type(value) is int and 1 <= value <= MAX_SELECTOR_LINE


def _validate_selector(
    selector: object, requested: tuple[str, ...]
) -> FactSelector:
    if type(selector) is not FactSelector:
        raise _refuse("invalid_input")
    if type(selector.kind) is not str or selector.kind not in FACT_KINDS:
        raise _refuse("invalid_input")
    try:
        path = canonical_path(selector.path)
    except (TypeError, ValueError):
        raise _refuse("invalid_input") from None
    if path != selector.path or path not in requested:
        raise _refuse("invalid_input")
    if not (path.endswith(".py") or path.endswith(".pyi")):
        raise _refuse("invalid_input")

    start = selector.start_line
    reference = selector.reference_line
    target_path = selector.target_path
    target_start = selector.target_start_line

    if selector.kind == "file_anchor":
        if any(value is not None for value in (start, reference, target_path, target_start)):
            raise _refuse("invalid_input")
        return selector

    if selector.kind in {"declared_signature", "static_import"}:
        if not _positive_line(start):
            raise _refuse("invalid_input")
        if any(value is not None for value in (reference, target_path, target_start)):
            raise _refuse("invalid_input")
        return selector

    if not all(
        (
            _positive_line(start),
            _positive_line(reference),
            _positive_line(target_start),
        )
    ):
        raise _refuse("invalid_input")
    if type(target_path) is not str:
        raise _refuse("invalid_input")
    try:
        normalized_target = canonical_path(target_path)
    except (TypeError, ValueError):
        raise _refuse("invalid_input") from None
    if normalized_target != target_path or target_path not in requested:
        raise _refuse("invalid_input")
    if not (target_path.endswith(".py") or target_path.endswith(".pyi")):
        raise _refuse("invalid_input")
    return selector


def _proof_revision(scope_revision: str) -> str:
    python_version = (
        f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    )
    return _hash(
        [
            "lw-knowledge-proof-v1",
            scope_revision,
            EXTRACTION_PROOF_VERSION,
            python_version,
        ]
    )


def _owner_key(owner: bytes) -> str:
    return _hash(["lw-knowledge-owner-v1", owner.hex()])


def _slot_key(
    checkout_key: str,
    owner_key: str,
    requested: tuple[str, ...],
    entries: tuple[str, ...],
    selector: FactSelector,
) -> str:
    return _hash(
        [
            "lw-knowledge-slot-v1",
            checkout_key,
            owner_key,
            list(requested),
            list(entries),
            {key: getattr(selector, key) for key in _SELECTOR_KEYS},
        ]
    )


def _pointer_payload(evidence: SourceEvidence) -> dict[str, object]:
    span = evidence.span
    return {
        "kind": evidence.kind,
        "path": evidence.path,
        "source_digest": evidence.source_digest,
        "raw_revision": evidence.raw_revision,
        "start_line": None if span is None else span.start_line,
        "end_line": None if span is None else span.end_line,
        "span_sha256": evidence.span_sha256,
    }


def _decode_pointer(value: object) -> SourceEvidence:
    if type(value) is not dict or set(value) != _POINTER_KEYS:
        raise KnowledgeStoreError("corrupt_store")
    start = value["start_line"]
    end = value["end_line"]
    if (start is None) != (end is None):
        raise KnowledgeStoreError("corrupt_store")
    span = None
    if start is not None:
        if not _positive_line(start) or not _positive_line(end):
            raise KnowledgeStoreError("corrupt_store")
        span = SourceSpan(start_line=start, end_line=end)
    try:
        return SourceEvidence(
            kind=value["kind"],
            path=value["path"],
            source_digest=value["source_digest"],
            raw_revision=value["raw_revision"],
            span=span,
            span_sha256=value["span_sha256"],
        )
    except Exception:
        raise KnowledgeStoreError("corrupt_store") from None


def _observation_digest(
    observation: EvidenceObservation, batch: EvidenceBatch
) -> str:
    origin = batch.evidence[observation.origin]
    target = (
        None if observation.target is None else batch.evidence[observation.target]
    )
    return _hash(
        {
            "kind": observation.kind,
            "origin": _pointer_payload(origin),
            "target": None if target is None else _pointer_payload(target),
            "value": observation.value,
            "line": observation.line,
            "depth": observation.depth,
            "qualified_name": observation.qualified_name,
            "symbol_kind": (
                None
                if observation.symbol_kind is None
                else observation.symbol_kind.value
            ),
        }
    )


def _select(
    batch: EvidenceBatch, selector: FactSelector
) -> tuple[EvidenceObservation | None, bool]:
    matched: list[EvidenceObservation] = []
    ambiguous = False
    for observation in batch.observations:
        if observation.kind != selector.kind:
            continue
        origin = batch.evidence[observation.origin]
        if origin.path != selector.path:
            continue
        if selector.kind != "file_anchor":
            if (
                origin.span is None
                or origin.span.start_line != selector.start_line
            ):
                continue
        if selector.kind == "static_import":
            if observation.target is None:
                continue
        if selector.kind == "static_reference_candidate":
            if observation.target is None:
                continue
            target = batch.evidence[observation.target]
            if (
                target.path != selector.target_path
                or target.span is None
                or target.span.start_line != selector.target_start_line
                or observation.line != selector.reference_line
            ):
                continue
        matched.append(observation)

    for issue in batch.issues:
        if issue.code != "import_ambiguous":
            continue
        origin = batch.evidence[issue.origin]
        if origin.path != selector.path:
            continue
        if selector.kind != "file_anchor" and (
            origin.span is None or origin.span.start_line != selector.start_line
        ):
            continue
        ambiguous = True

    if len(matched) > 1:
        ambiguous = True
    if ambiguous or not matched:
        return None, ambiguous
    return matched[0], False


def _build_fact(
    batch: EvidenceBatch,
    selector: FactSelector,
    observation: EvidenceObservation,
    proof_revision: str,
) -> StoredFact:
    origin = batch.evidence[observation.origin]
    target = (
        None if observation.target is None else batch.evidence[observation.target]
    )
    state = (
        "inferred"
        if selector.kind == "static_reference_candidate"
        else "verified"
    )
    return StoredFact(
        record_version=RECORD_VERSION,
        scope_revision=proof_revision,
        kind=selector.kind,
        state=state,
        observation_digest=_observation_digest(observation, batch),
        origin=origin,
        target=target,
        reference_line=(
            observation.line
            if selector.kind == "static_reference_candidate"
            else None
        ),
        depth=(
            observation.depth
            if selector.kind == "static_reference_candidate"
            else None
        ),
        relation=(
            observation.value
            if selector.kind == "static_reference_candidate"
            else None
        ),
    )


def _fact_payload(fact: StoredFact) -> dict[str, object]:
    return {
        "record_version": fact.record_version,
        "scope_revision": fact.scope_revision,
        "kind": fact.kind,
        "state": fact.state,
        "observation_digest": fact.observation_digest,
        "origin": _pointer_payload(fact.origin),
        "target": None if fact.target is None else _pointer_payload(fact.target),
        "reference_line": fact.reference_line,
        "depth": fact.depth,
        "relation": fact.relation,
    }


def _encode_fact(fact: StoredFact) -> bytes:
    try:
        payload = _canonical_json(_fact_payload(fact)).encode("utf-8", "strict")
    except (ValueError, TypeError):
        raise KnowledgeStoreError("corrupt_store") from None
    if len(payload) > MAX_PAYLOAD_BYTES:
        raise KnowledgeStoreError("capacity")
    return payload


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_key")
        result[key] = value
    return result


def _reject_constant(_value: str) -> object:
    raise ValueError("non_finite")


def _decode_fact(
    payload: bytes,
    *,
    scope_revision: str,
    selector: FactSelector,
    requested: tuple[str, ...],
) -> StoredFact:
    try:
        text = payload.decode("utf-8", "strict")
        raw = json.loads(
            text,
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, ValueError, TypeError, RecursionError):
        raise KnowledgeStoreError("corrupt_store") from None
    if type(raw) is not dict or set(raw) != _PAYLOAD_KEYS:
        raise KnowledgeStoreError("corrupt_store")
    try:
        canonical = _canonical_json(raw).encode("utf-8", "strict")
    except (ValueError, TypeError, RecursionError):
        raise KnowledgeStoreError("corrupt_store") from None
    if canonical != payload:
        raise KnowledgeStoreError("corrupt_store")

    if type(raw["record_version"]) is not int or raw["record_version"] != RECORD_VERSION:
        raise KnowledgeStoreError("corrupt_store")
    if type(raw["scope_revision"]) is not str or raw["scope_revision"] != scope_revision:
        raise KnowledgeStoreError("corrupt_store")
    if type(raw["kind"]) is not str or raw["kind"] != selector.kind:
        raise KnowledgeStoreError("corrupt_store")
    state = raw["state"]
    if type(state) is not str or state not in FACT_STATES:
        raise KnowledgeStoreError("corrupt_store")
    digest = raw["observation_digest"]
    if type(digest) is not str or not _is_hex64(digest):
        raise KnowledgeStoreError("corrupt_store")

    origin = _decode_pointer(raw["origin"])
    target = None if raw["target"] is None else _decode_pointer(raw["target"])
    reference_line = raw["reference_line"]
    depth = raw["depth"]
    relation = raw["relation"]

    if origin.path != selector.path:
        raise KnowledgeStoreError("corrupt_store")
    if selector.kind != "file_anchor":
        if origin.span is None or origin.span.start_line != selector.start_line:
            raise KnowledgeStoreError("corrupt_store")

    if selector.kind == "file_anchor":
        if target is not None or reference_line is not None or depth is not None or relation is not None:
            raise KnowledgeStoreError("corrupt_store")
        if state != "verified":
            raise KnowledgeStoreError("corrupt_store")
    elif selector.kind == "declared_signature":
        if target is not None or reference_line is not None or depth is not None or relation is not None:
            raise KnowledgeStoreError("corrupt_store")
        if state != "verified":
            raise KnowledgeStoreError("corrupt_store")
    elif selector.kind == "static_import":
        if target is None or reference_line is not None or depth is not None or relation is not None:
            raise KnowledgeStoreError("corrupt_store")
        if target.path not in requested:
            raise KnowledgeStoreError("corrupt_store")
        if state != "verified":
            raise KnowledgeStoreError("corrupt_store")
    else:
        if target is None or reference_line is None or depth is None or relation is None:
            raise KnowledgeStoreError("corrupt_store")
        if not _positive_line(reference_line) or type(depth) is not int or depth < 0:
            raise KnowledgeStoreError("corrupt_store")
        if type(relation) is not str or relation not in RELATIONS:
            raise KnowledgeStoreError("corrupt_store")
        if target.path != selector.target_path:
            raise KnowledgeStoreError("corrupt_store")
        if target.span is None or target.span.start_line != selector.target_start_line:
            raise KnowledgeStoreError("corrupt_store")
        if reference_line != selector.reference_line:
            raise KnowledgeStoreError("corrupt_store")
        if state != "inferred":
            raise KnowledgeStoreError("corrupt_store")

    return StoredFact(
        record_version=RECORD_VERSION,
        scope_revision=scope_revision,
        kind=selector.kind,
        state=state,
        observation_digest=digest,
        origin=origin,
        target=target,
        reference_line=reference_line,
        depth=depth,
        relation=relation,
    )


def _is_hex64(value: str) -> bool:
    return len(value) == 64 and all(char in "0123456789abcdef" for char in value)


class KnowledgeStore:
    """Explicit local store for one trusted checkout and caller incarnation."""

    def __init__(
        self, repository: Repository, *, cache_base: Path, owner: bytes
    ) -> None:
        if type(owner) is not bytes or len(owner) != 32:
            raise _refuse("invalid_input")
        if not isinstance(repository, Repository):
            raise _refuse("invalid_input")
        self.repository = repository
        self.cache_base = Path(cache_base)
        self._owner = owner

    # ------------------------------------------------------------------
    # Public operations
    # ------------------------------------------------------------------
    def query(
        self,
        selector: FactSelector,
        *,
        source_paths: tuple[str, ...],
        entry_paths: tuple[str, ...],
        read_filter: Callable[[str], bool] | None = None,
    ) -> FactResult:
        return self._run(
            "query",
            selector,
            source_paths=source_paths,
            entry_paths=entry_paths,
            read_filter=read_filter,
        )

    def refresh(
        self,
        selector: FactSelector,
        *,
        source_paths: tuple[str, ...],
        entry_paths: tuple[str, ...],
        read_filter: Callable[[str], bool] | None = None,
    ) -> FactResult:
        return self._run(
            "refresh",
            selector,
            source_paths=source_paths,
            entry_paths=entry_paths,
            read_filter=read_filter,
        )

    def prune(self, *, keep_latest: int) -> int:
        """Drop this owner's observations outside its newest ``keep_latest`` rows."""

        if type(keep_latest) is not int or not 0 <= keep_latest <= MAX_ROWS:
            raise _refuse("invalid_input")
        try:
            checkout = resolve_checkout(self.repository.root)
        except CodeIndexError:
            raise _refuse("scope_unavailable") from None
        try:
            location = knowledge_store_location(
                checkout, cache_base=self.cache_base, source_root=self.repository.root
            )
        except CodeIndexError:
            raise KnowledgeStoreError("unsafe_storage") from None
        owner_key = _owner_key(self._owner)
        store = KnowledgeSqliteStore(location)
        with acquire_lease(location, exclusive=True, create=False) as lease:
            if lease.empty:
                return 0
            if lease.stored is None or lease.stored.database is None:
                return 0
            return store.prune(lease, owner_key=owner_key, keep_latest=keep_latest)

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    def _run(
        self,
        operation: str,
        selector: FactSelector,
        *,
        source_paths: tuple[str, ...],
        entry_paths: tuple[str, ...],
        read_filter: Callable[[str], bool] | None,
    ) -> FactResult:
        requested, entries = _normalized_scope(source_paths, entry_paths)
        selector = _validate_selector(selector, requested)
        if read_filter is not None and not callable(read_filter):
            raise _refuse("invalid_input")
        owner_key = _owner_key(self._owner)

        provisional: KnowledgeStoreError | None = None
        result: FactResult | None = None
        staged = False
        lease = None
        store = None
        with ExitStack() as outer:
            evidence_stack = ExitStack()
            try:
                batch = evidence_stack.enter_context(
                    _checked_evidence(
                        self.repository, requested, entries, read_filter
                    )
                )
            except BaseException:
                evidence_stack.close()
                raise
            try:
                try:
                    checkout = resolve_checkout(self.repository.root)
                except CodeIndexError:
                    raise _refuse("scope_unavailable") from None
                if batch.scope_key != checkout.key:
                    raise _refuse("scope_unavailable")
                try:
                    location = knowledge_store_location(
                        checkout,
                        cache_base=self.cache_base,
                        source_root=self.repository.root,
                    )
                except CodeIndexError:
                    log.debug(
                        "[FIX] op=%s storage_refusal=unsafe_storage",
                        operation,
                    )
                    provisional = KnowledgeStoreError("unsafe_storage")
                    location = None
                if location is not None:
                    slot_key = _slot_key(
                        checkout.key, owner_key, requested, entries, selector
                    )
                    store = KnowledgeSqliteStore(location)
                proof_revision = _proof_revision(batch.scope_revision)
                candidate, ambiguous = _select(batch, selector)
                write_candidate = (
                    operation == "refresh" and candidate is not None and not ambiguous
                )
                if provisional is None and location is not None:
                    try:
                        if write_candidate:
                            lease = outer.enter_context(
                                acquire_lease(location, exclusive=True, create=True)
                            )
                        else:
                            lease = outer.enter_context(
                                acquire_lease(location, exclusive=False, create=False)
                            )
                    except KnowledgeStoreError as error:
                        provisional = error
                        lease = None
                if provisional is None and lease is not None:
                    try:
                        row = store.get(lease, owner_key, slot_key)
                        existing = None
                        if row is not None:
                            existing = _decode_fact(
                                row.payload,
                                scope_revision=row.scope_revision,
                                selector=selector,
                                requested=requested,
                            )
                            if existing.scope_revision != row.scope_revision:
                                raise KnowledgeStoreError("corrupt_store")
                        result, fact_to_write = self._decide(
                            operation=operation,
                            batch=batch,
                            selector=selector,
                            candidate=candidate,
                            ambiguous=ambiguous,
                            row=row,
                            existing=existing,
                            proof_revision=proof_revision,
                        )
                        if fact_to_write is not None:
                            payload = _encode_fact(fact_to_write)
                            row_to_write = StoredFactRow(
                                owner_key=owner_key,
                                slot_key=slot_key,
                                scope_revision=proof_revision,
                                payload=payload,
                                checksum=row_checksum(
                                    checkout_key=location.checkout_key,
                                    owner_key=owner_key,
                                    slot_key=slot_key,
                                    scope_revision=proof_revision,
                                    payload=payload,
                                ),
                                sequence=1,
                            )
                            staged = store.stage_put(lease, row_to_write)
                    except KnowledgeStoreError as error:
                        provisional = error
                        store.abort()
                        staged = False
                try:
                    evidence_stack.close()
                except BaseException:
                    if store is not None:
                        store.abort()
                    raise
                if provisional is not None:
                    raise provisional
                if staged:
                    assert lease is not None
                    assert store is not None
                    store.commit(lease)
                    assert result is not None
                    result = FactResult(result.state, result.fact, changed=True)
                assert result is not None
                log.debug(
                    "[Knowledge.store] op=%s state=%s changed=%s",
                    operation,
                    result.state,
                    result.changed,
                )
                return result
            except BaseException:
                if store is not None:
                    store.abort()
                with contextlib.suppress(Exception):
                    evidence_stack.close()
                raise

    def _decide(
        self,
        *,
        operation: str,
        batch: EvidenceBatch,
        selector: FactSelector,
        candidate: EvidenceObservation | None,
        ambiguous: bool,
        row: StoredFactRow | None,
        existing: StoredFact | None,
        proof_revision: str,
    ) -> tuple[FactResult, StoredFact | None]:
        if ambiguous:
            return FactResult("conflict", None), None
        if row is None:
            if candidate is None:
                return FactResult("missing", None), None
            fact = _build_fact(batch, selector, candidate, proof_revision)
            if operation == "query":
                return FactResult("missing", None), None
            return FactResult(fact.state, fact), fact
        if existing is None:
            raise KnowledgeStoreError("corrupt_store")

        if row.scope_revision != proof_revision:
            if candidate is None:
                return FactResult("stale", None), None
            fact = _build_fact(batch, selector, candidate, proof_revision)
            if operation == "query":
                return FactResult("stale", None), None
            return FactResult(fact.state, fact), fact

        if candidate is None:
            return FactResult("conflict", None), None
        fact = _build_fact(batch, selector, candidate, proof_revision)
        if _encode_fact(fact) != row.payload:
            return FactResult("conflict", None), None
        return FactResult(fact.state, fact), None


__all__ = [
    "FACT_KINDS",
    "FACT_STATES",
    "FactResult",
    "FactSelector",
    "KnowledgeStore",
    "KnowledgeStoreError",
    "RESULT_STATES",
    "StoredFact",
]
