# Phase 2: Publish and query checked observations

Plan: [index.md](index.md)  
Tasks: 2  
Depends on: Phase 1 / Task 1 and the pinned V5-02 extraction contract.

## Objective

Record or query one selected observation by trusted checkout, owner, scope and locator. A current result is freshly derived; a stale, missing or conflicting result has no retained payload.

## Current-Code Evidence

| Path | Symbols | Why it matters |
|---|---|---|
| `src/lean_weave/knowledge/contracts.py` | `SourceEvidence`, `SourceSpan`, `canonical_path`, `KnowledgeRecord`, `encode_record`, `decode_record` | Reuse typed provenance; keep the V5-01 wire ABI and meaning of a verified V5-01 claim. |
| `src/lean_weave/knowledge/extraction.py` (V5-02 candidate) | `extract_evidence`, `_extract`, `_normalized_scope`, `EvidenceBatch`, `EvidenceObservation`, `EvidenceIssue` | One scoped extraction and bounded pointer table; local indices are not durable IDs. |
| `src/lean_weave/knowledge/projection.py` and `src/lean_weave/context/repository.py` | `_checked_projection` (V5-02 candidate), `_scope_revision`, `SourceScan.revalidate`, `matches_retrieval_policy` | Keep exact admitted scope, policy, raw/canonical revisions and final witnesses. |
| `src/lean_weave/context/dependency_coverage.py`, `src/lean_weave/repository_map/service.py` | `DependencyAnalyzer`, `scoped_graph_for_scan` | Reuse evidence through V5-02; no second resolver or persisted V2 proof graph. |

## Files to Change

| Path | Action | Responsibility |
|---|---|---|
| `src/lean_weave/knowledge/extraction.py` | Modify | Keep the existing projection and final filter/witness logic open around the private store operation. |
| `src/lean_weave/knowledge/store.py` | Create | Explicit API, selector, strict payload adapter and lifecycle. |
| `tests/knowledge/test_store.py` | Create | Real-source, status, byte-drift, isolation, forgery and race tests. |
| `tests/knowledge/test_extraction.py` | Extend | Existing API equivalence and final witness regression for the private extraction seam. |

## Task 2: Expose scoped record and query operations

### Intent

Make observed facts distinguishable across local invocations with one bounded, opt-in Python API. Stored metadata is evidence of prior observation, not a trust decision, an authority token or an assertion of runtime behavior.

### Implementation Steps

1. In `extraction.py`, convert the body of `_extract` to a private context manager `_checked_evidence(repository, requested, entries, read_filter)` yielding the same canonical `EvidenceBatch`. After yield, re-apply the wrapped filter for each admitted path and exit `_checked_projection` so checkout/policy/source witnesses run. Keep `extract_evidence`'s existing input normalization, caps, return shape and DEBUG accounting by returning the batch only after normal exit. No duplicate scan or relaxed final filter.
2. In `store.py`, validate the selector and exact trusted scope/entries using V5-02 before storage access. Derive one candidate from the current batch's origin/target `SourceEvidence`; use exact path and line, never rank or same-name substitution. Zero qualified observations means there is no live candidate. An `import_ambiguous` issue at the selected header or multiple distinct qualified observations means live ambiguity, even if one resolved import also exists. Unsupported issue types cannot prove a fact.
3. Validate and canonicalize the bounded metadata envelope. Persist one origin and at most one target pointer, a digest of the exact canonical selected V5-02 observation (replace batch indices with the typed pointers before hashing), use line/depth where present and allowlisted relation enum only. No signature text, AST text, qualified names, config values, or issue collections on disk. The persisted digest covers the live spelling/name/kind/value where present, so a signature fact can be identified without retaining expressions/defaults. Hash canonical UTF-8 JSON with sorted keys, compact separators and `allow_nan=False`; strict decoder rejects duplicate keys, non-canonical re-encoding, wrong exact types, ambiguous version, unknown fields, mismatched pointer shape, and wrong scope/linkage. Reuse `SourceEvidence` validation. Persist verification classification as `verified` or `inferred` only; stale/missing/conflict are observed results, not tombstones.
4. Enter `_checked_evidence` inside an outer `ExitStack`. Acquire the storage lease through the outer stack only once the batch is admitted, so the lease survives final witnesses and commit. Require the admitted batch's `scope_key` to equal the leased checkout key; refuse a root replacement between admission and lease acquisition. Inspect and strictly decode any row, then follow the table below. `query` never stages effects. `refresh` stages a write only for a unique candidate requiring an insert/replacement. If storage refuses within the checked context, keep the fixed `KnowledgeStoreError` as a provisional refusal and raise it after normal witness exit; do not allow V5-02's exception translation to return it as a source refusal. A source witness failure takes precedence and unwinds all staged effects. First refresh may provision the lock and private directories only when a unique candidate could be recorded. Cold query never provisions them.
5. Finalize only after the filter/source/policy/checkout witnesses and Phase 1 storage identity checks pass. Keep the lease through commit or read return. Before the first DB publication, keep staged data private and publish only after the witnesses. For `verified` or `inferred` return only fresh metadata; `changed=True` requires a confirmed insert or supersession. With no DB and no lease inode, a query can observe absence before a concurrent first writer; if the inode exists, it must acquire the shared lease before reading or reporting absence. No automatic retry.

### Required Interfaces and Contracts

- `KnowledgeStore(repository: Repository, *, cache_base: Path, owner: bytes)` has no I/O in construction. `owner` is an exact 32-byte opaque ID supplied by the trusted local host, stable across processes for one caller and checkout incarnation. The host must use a new ID on recreation of the checkout or if continuity is unknown: a path/device/inode key is not a permanent generation ID. Store only domain-separated SHA-256 of the owner ID; never accept it from a model, protocol, persisted row or feature state. The ID scopes retention within one trusted OS user; it grants no source authorization.
- `query(selector: FactSelector, *, source_paths: tuple[str, ...], entry_paths: tuple[str, ...], read_filter: Callable[[str], bool] | None = None) -> FactResult`; `refresh` has the same signature. `FactResult(state, fact: StoredFact | None, changed: bool = False)` is frozen. `changed` is true only on a committed insertion/replacement. `StoredFact` is a frozen, versioned metadata projection rather than a new V5-01 `KnowledgeRecord` wire variant. Expose these in `lean_weave.knowledge.store` only.
- `FactSelector(kind, path, start_line=None, reference_line=None, target_path=None, target_start_line=None)` is exact and frozen. For `file_anchor`, all optional fields are absent, origin must match path. For `declared_signature` and `static_import`, require only the origin's start line. For `static_reference_candidate`, require all optional fields, exact origin and target span start and occurrence line; compare `depth`/relationship in the returned proof, not as a tie-breaker. Lines are positive exact integers within `SourceSpan` bounds; paths are canonical `.py`/`.pyi` members of host `source_paths`. Other observation kinds remain available from transient extraction and are outside this first store contract.
- `verified` means current file-anchor, declared signature syntax, or a currently resolved **scoped static import**. `static_reference_candidate` is always `inferred`; neither replay nor prior state promotes it. Test/fixture paths and optional root `pyproject.toml` may participate in the V5-02 comparison scope if explicitly admitted; this API does not store configuration facts, test associations or test outcomes.
- `StoredFact` canonical payload keys are exactly `record_version`, `scope_revision`, `kind`, `state`, `observation_digest`, `origin`, `target`, `reference_line`, `depth`, `relation`. Require the duplicated revision to equal the row revision. Use explicit `null` for inapplicable fields: anchors and signatures have no target or relation fields; imports have a target file pointer but no use line/depth/relation enum; a static-reference candidate requires target, use line, depth and allowlisted relation. Rebind origin/target to the exact supplied selector and scope before using a decoded row, including when the revision is old. A stored pointer may describe an older admitted revision but cannot name an off-scope path or change the selector shape.
- Slot digest: SHA-256 of canonical JSON `["lw-knowledge-slot-v1", checkout_key, owner_key, sorted_source_paths, sorted_entry_paths, selector]`; this binds scope membership, not its current bytes. Persist a separate revision derived from `["lw-knowledge-proof-v1", batch.scope_revision, extraction_proof_version, python_version]`, with `extraction_proof_version=1` and exact Python major/minor/patch. Increment the proof version when extraction, map/analyzer or selection semantics change; `batch.scope_revision` already binds policy, AST extractor and each raw/canonical source digest. Store no absolute paths or raw owner identifier. `record_version=1` in the payload is separate from SQLite `user_version`. The 4 KiB cap applies before publish and decode.
- The source check defines a witnessed observation boundary, not a guarantee that files cannot change after it. An edit after that boundary invalidates the result on the next checked read. Compare all stored material to the current projection; a checksum or user-provided batch proves nothing about current source.

| Case, in precedence order after final source checks | `query` | `refresh` |
|---|---|---|
| Scope admission/final witness fails, or lease checkout does not match admitted batch | Typed source refusal | Same; rollback any staged write |
| Store refuses access or row is malformed, oversized, checksum-invalid or out of selector/scope | Fixed storage refusal (`corrupt_store` for invalid rows) | Same; no write |
| Live selector is ambiguous | `conflict`, no fact | Same; retain any prior row |
| No row, no ambiguity | `missing`, no fact, even when a live candidate exists | `missing` if no candidate; otherwise insert and return fresh `verified`/`inferred` |
| Valid row has another revision, no ambiguity | `stale`, no fact | `stale` if no candidate; otherwise replace and return fresh `verified`/`inferred` |
| Same revision, no live candidate or canonical payload differs | `conflict`, no fact | Same; retain prior row |
| Same revision and exact canonical equality | Fresh `verified`/`inferred` | Same, `changed=False`; no write |

### Requirement Evidence

Original Request required work 2–5, V5-01 currentness and V5-02 checked syntax/relationship semantics; index combination rows for warm match, changed source, missing/conflict, scope refusal and inferred evidence.

### Error Handling and Logging

Propagate extraction refusals (including `invalid_input`, `evidence_unknown`, `scope_unavailable` and `record_limit`) and fixed Phase 1 storage codes. `conflict` is non-exceptional only for matching ambiguity or a strictly decoded same-revision disagreement; malformed, oversized, checksum-invalid and out-of-scope disk envelopes are `corrupt_store`. DEBUG operation, status, state-change count and time bucket only. A storage failure never causes a broader scan, status based on disk alone, or eager refresh in `query`.

### Tests

- `tests/knowledge/test_store.py`: cold query, refresh and no-write warm replay in another process; raw-only CRLF change of origin and dependency; unrelated admitted fixture change; wrong entry/scope, owner, sibling linked Git worktree with identical commit/bytes, recreated checkout, edited span and renamed source. Use bounded subprocesses for worktrees and child operations only in private test scratch.
- Check `file_anchor` for empty/symbol-less file, fresh signature, static import target and unresolved/ambiguous cases, inferred candidate and unsupported kind. Simulate well-formed same-revision forged payload/digest with valid checksum, malformed/oversized linkage and fake verified candidate; no payload or write on mismatch. Use real `src/lean_weave/context/render.py` and `src/lean_weave/context/models.py` blobs for the static import `from lean_weave.context.models ...`; include a representative checkout test path in the declared scope and show drift works without changing that import.
- Exercise ambiguous live selector plus old row, same-revision missing candidate, and a corrupt old row that cannot be overwritten by refresh. Cross a staged or provisional outcome with final revocation and require source refusal, not `stale`, `conflict` or the deferred storage code. With an unchanged valid scope, injected `busy`/`storage_unavailable` preserve their exact codes. Insert a barrier before lease acquisition for checkout replacement and one after staging for origin/target edit, revocation and writer contention. Exercise first-bootstrap and existing-row rollback. For recreation, force the checkout-key resolver to return the same key for two incarnations and show that rotating the host ID prevents seeing a prior-incarnation row. `tests/knowledge/test_extraction.py`: public extraction remains equal on the real fixture and still refuses a revoked final filter.

### Acceptance Criteria

All five lifecycle outcomes and precedence combinations are tested. Every result with fact metadata equals the fresh checked observation; inferred remains inferred, invalid scope exposes nothing, unchanged repeats modify neither rows nor sequence, and a known rollback leaves no newly published fact.

### Verification

- `PYTHONDONTWRITEBYTECODE=1 timeout 180s .venv/bin/python -m pytest -q -o addopts='' -p no:cacheprovider -m 'not network' tests/knowledge tests/context tests/repository_map tests/retrieval_dependencies` → passes including currentness and unchanged dependency/anchor gates.

## Phase Risks, Rollback and Overhead

Lease ordering serializes cooperating store operations; it cannot freeze external editors. Keep the witness late and always reprove. Roll back the store API and the private extraction refactor together; keep existing V5-01/V5-02 public APIs and data. No new source reads outside V5-02's scope, no prompt tokens/model calls, $0 provider cost. Expected warm work is one full V5-02 proof plus a bounded row read and canonical comparison; no latency improvement is assumed.

## Phase Completion Checklist

Verify all statuses, lease/witness failure controls and V5-02 compatibility before checking Task 2 in the index.
