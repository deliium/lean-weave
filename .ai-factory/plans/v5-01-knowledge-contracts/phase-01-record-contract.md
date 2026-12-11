# Phase 1: Versioned record and evidence contract

Plan: [index.md](index.md)  
Tasks: 1  
Depends on: V4 internal receipt, V2/V3 audit in the index

## Objective

Define the smallest versioned contract that can round-trip evidence without turning a serialized assertion into trusted knowledge.

## Current-Code Evidence

| Path | Symbol or policy | Reuse |
|---|---|---|
| `src/lean_weave/integration/contracts.py` | `_Contract`, `require_exact` | Follow strict fixed DTO and sanitized error patterns; the knowledge schema has its own version. |
| `src/lean_weave/context/repository.py` | `FileSnapshot`, `SourceScan` | Canonical text digest, separate raw-byte revision, inclusive line ranges and a live admission witness. |
| `src/lean_weave/context/python_index.py` | `DefinitionFact`, `ImportFact`, `PythonFacts` | Existing local symbol name, kind, signature and syntax facts. |
| `src/lean_weave/context/policy.py` | `is_hard_denied`, `contains_secret` | `.ai-factory` is hard denied at runtime; do not broaden admission to get ADR text. |

## Files to Change

| Path | Action | Responsibility |
|---|---|---|
| `src/lean_weave/knowledge/__init__.py` | Create | Package marker; no eager imports/registrations. |
| `src/lean_weave/knowledge/contracts.py` | Create | Strict DTOs, canonical wire helpers, fixed refusal codes. |
| `tests/knowledge/test_contracts.py` | Create | Round-trip, validation, state and payload ceilings. |

## Task 1: Define strict knowledge and evidence types

### Intent

Keep the wire shape, claim types, and trust rules independent of V2 generation IDs and V3 workflow/API schemas.

### Implementation Steps

1. Use frozen Pydantic models with `extra="forbid"`, strict scalar validation and a discriminated subject/evidence shape. Add `encode_record(record: KnowledgeRecord) -> bytes` and `decode_record(payload: bytes) -> KnowledgeRecord`; use sorted compact UTF-8 JSON without non-finite values. Before validating the original bytes in strict Pydantic JSON mode, enforce the byte cap, strict UTF-8, unique object keys at every level, a top-level object, and `type(schema_version) is int`. Follow `integration/contracts.py::require_exact`'s exact-type pattern: Pydantic's strict `Literal[1]` accepts `true` and `1.0` in the current environment. Apply the exact version guard to direct DTO construction too. A missing or noninteger version is `invalid_input`; any integer other than `1` is `unsupported_version`. Catch Unicode/JSON/validation/recursion failures at the boundary without echoing input or the underlying exception.
2. Use checkout-relative canonical POSIX paths (reject traversal, absolute paths, normalization aliases, backslash, control/secret content). Scope/key/ID and ADR blob hashes are lowercase 64-hex; `source_digest` and `raw_revision` are `sha256:<hex>` as emitted by `FileSnapshot`. A source/test pointer contains both current digests, bounded inclusive range (or `null` range for an empty file), and a 64-hex `span_sha256` over `context.models.iter_lines()` line slices joined by LF without a synthetic final LF; use the empty byte string for an empty file. All paths and values are bounded below.
3. Validate links that exist on the wire: subject path equals primary evidence path, `record_id` equals the selected subject ID, each claim points at valid evidence indices, and a symbol requires a nonempty primary span. Only live projection can check the file and span hashes. Encode deterministically and return `record_limit` for a wire-size breach in either direction; do not truncate a claim or pointer.

### Required Interfaces and Contracts

| Type | V1 contract |
|---|---|
| `KnowledgeRecord` | `schema_version: Literal[1]`; `scope_key`, `scope_revision`, `record_id`; `subject`; `evidence`; `claims`; `state`. `record_id` is the subject ID; bind subject and primary evidence to the same path/hash/range. |
| Subject | `FileSubject(kind="file", file_id, path)` or `SymbolSubject(kind="symbol", symbol_id, file_id, path, local_name, symbol_kind)`; use existing `SymbolKind` values. File IDs are separate from location; no serialized absolute root, device, inode, Git route, or V2 symbol ID. |
| `EvidenceRef` | `SourceEvidence` has `kind="source"` or `"test"`, path, `source_digest`, `raw_revision`, span, `span_sha256`. Evidence index `0` is the primary source pointer; type/path must agree with the subject root. `AdrReference(kind="adr", adr_id, commit, blob_sha256, section)` is an external citation only, with `ADR-NNN`, exact Git commit OID (40 or 64 hex), blob SHA-256 and bounded section label. Its shape does not establish approval or resolve the reference. No arbitrary ADR path, prose, runtime `git show`, content copying or hard-deny exception. |
| `KnowledgeClaim` | `kind: declared_signature \| invariant \| error \| side_effect \| dependency`; `value: str`; `evidence_indices: tuple[int, ...]` sorted, unique and in range; `state: verified \| inferred \| stale`. For v1 only exact AST-declared signatures from primary source/test evidence are verifiable claims. Test syntax does not assert a passed test; import edges do not assert runtime behavior. `invariant`, `error`, `side_effect` and `dependency` can carry inferred assertions in the interchange shape, but v1 emits no behavioral assertions. An absent kind is unknown, never proof of none. ADR references cannot support a verified claim. |
| Record state | Verified file shape: one primary evidence pointer, no claims. Verified symbol shape: one primary pointer and exactly one verified `declared_signature` referencing `(0,)`. Inferred and stale shapes carry annotations or old evidence, but cannot satisfy a verified read. `verified` on the wire means “claimed verified”; successful `require_current` or direct live projection is what establishes current evidence. |
| Failures | `KnowledgeError.code`: `invalid_input`, `unsupported_version`, `scope_unavailable`, `evidence_unknown`, `evidence_stale`, `identity_conflict`, `record_limit`. Public messages contain only fixed text. |

Caps: 4,096 UTF-8 wire bytes per record, 8 evidence refs, 8 claims, 512 bytes per path or claim value, 256 bytes per symbol/ADR label, positive line numbers capped at 1,000,000. Validate byte counts and reject controls and values flagged by the existing credential filter. No free-form instruction field. Omitted evidence or claims are never silently substituted.

### Requirement Evidence

- Original Request items 2–4 and acceptance: separately version the record, preserve source traceability and distinguish syntax from behavioral claims.
- ADR-001/004 and `.ai-factory/RULES.md`: no state or input-authority changes. ADR-005: no new service or tool surface.

### Error Handling and Logging

Reject extra fields, invalid linkage, unsupported versions, path aliases and oversized payloads with typed codes. Emit DEBUG at most once per refused explicit operation, with code and counts only; no validation text, supplied values, absolute locations, snippets, hashes, or ADR prose in logs.

### Tests

`tests/knowledge/test_contracts.py`: round-trip a file, a symbol and an inferred ADR reference; canonical byte determinism; reject malformed JSON, nested duplicate keys, non-finite values, UTF-16 bytes, and invalid aliases. Test wire and direct-construction version cases `1`, `true`, `1.0`, `"1"`, missing and `2`; assert exception codes. Cover bad hashes/ranges, null file-only span, verified claim cardinality/links, forbidden extra fields, secret-looking text and UTF-8 byte boundaries.

### Acceptance Criteria

Identical values yield identical bytes, valid typed values round-trip and malformed input produces only stable refusal codes. Decoding never performs I/O, grants scope, or certifies evidence.

### Verification

`timeout 30s .venv/bin/python -m pytest -o addopts='' -q -p no:cacheprovider -m 'not network' tests/knowledge/test_contracts.py` → pass with zero network, providers, and SQLite.

## Phase Risks and Mitigations

Serialized `verified` may look authoritative: keep trusted reprojection explicit in Phase 2, and describe the schema as interchange only.

## Rollback and Overhead

Withdraw the three new files as a unit before exposing a caller; no migration or configuration. Zero extra prompt tokens or provider cost; wire cap is 4,096 bytes per standalone record (at most 4,096 local conservative units, never a usage estimate).

## Phase Completion Checklist

Task 1 tests pass; update only the manifest ledger after verification.
