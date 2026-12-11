# Phase 2: Scoped projection and freshness

Plan: [index.md](index.md)  
Tasks: 2–3  
Depends on: Phase 1 / Task 1

## Objective

Build and re-prove records on explicit demand in one checkout, with unchanged retrieval and client contracts.

## Current-Code Evidence

| Path | Symbol | Boundary |
|---|---|---|
| `src/lean_weave/context/repository.py` | `Repository.scan_retrieval_sources`, `_StrictScanner._visit`, `SourceScan.matches_retrieval_policy`, `SourceScan.revalidate` | Scope/read policy before body open; check the live descriptor and witnesses again immediately before publication. |
| `src/lean_weave/context/python_index.py` | `extract_python_facts`, `extractor_key`, `module_name_for_path` | One existing AST extractor; no import or execution of indexed code. |
| `src/lean_weave/code_index/identity.py` | `resolve_checkout` | Real path/device/inode namespace; sibling worktrees remain distinct even with identical content. No cache path needed. |
| `src/lean_weave/code_index/models.py` | `derive_file_id`, `derive_symbol_id`, `policy_key` | V2 IDs are generation/path based; use them only as V2 hints. Reuse existing policy digest input where applicable. |
| `src/lean_weave/context/retrieval_models.py` | `RetrievalHit`, `RetrievalResult`, `DependencyEvidence` | Use a hit as an untrusted locator; ranking reasons and related edges do not establish claims. |
| `src/lean_weave/workflow/context_lifecycle.py` | Scoped pre-open read policy | Established example for pass-through of caller read restrictions. V5 has no workflow call site. |

## Files to Change

| Path | Action | Responsibility |
|---|---|---|
| `src/lean_weave/knowledge/projection.py` | Create in Task 2, extend in Task 3 | Scoped derivation, identity and synchronous trusted reproof. |
| `tests/knowledge/test_projection.py` | Create | Real scan, scope and move tests using temporary fixtures and a representative existing source file. |
| `tests/knowledge/test_retrieval_compat.py` | Create | Real V2 retrieval result compatibility and fail-closed reproof. |

## Task 2: Derive records from a checked source scope

### Intent

Read exactly the caller's authorized comparison set through existing admission. Keep identity separate from the place and revision that prove it.

### Implementation Steps

1. Add a frozen `KnowledgeSelector(path, local_name=None, symbol_kind=None, definition_start_line=None)`. All three symbol components are present or all absent. Add `project_record(repository: Repository, selector: KnowledgeSelector, *, source_paths: tuple[str, ...], read_filter: Callable[[str], bool] | None = None) -> KnowledgeRecord`. This is a synchronous Python-only function for trusted local callers; a `Repository` and path set are passed by the host, never resolved from a record, hit, model, config or protocol input. Require `strict_source=True`. V1 scope includes only explicit `.py` or `.pyi` paths under checkout-relative `src/` or `tests/`; subject path must be in that set. No Git is required. Pass the intersection of caller read policy and the validated exact paths into `scan_retrieval_sources(paths=..., read_filter=...)`; no second scan or output-only filtering. Existing nested ignores, hard denies, protected paths, symlink/hardlink checks and existing repository caps still apply. Do not admit `.ai-factory`, docs, `.lean-weave`, nested repositories or any absolute/parent paths.
2. Limit the explicit set to 64 unique paths, 2 MiB aggregate admitted raw bytes, and 4,096 AST definitions considered across a symbol projection. Reject any invalid path or over-limit set without publishing output. Before scanning, reject effective repository limits above the current defaults (128 KiB per candidate, 8 MiB scan bytes, 20,000 visited entries); retain lower caller limits. Require a complete scan, equality of requested and admitted path sets, and raw revisions present; compare admitted raw sizes before AST work. The V5 2 MiB cap bounds post-scan processing, not reads. Resolve checkout identity before the scan and confirm it again with both live witness checks at the publication boundary. Convert scope changes/scan failures, including failing read policies, to sanitized refusals.
3. Compute `scope_key` as the existing checkout key from `resolve_checkout`; compute `scope_revision` as SHA-256 of sorted compact UTF-8 JSON `["lw-knowledge-scope-v1", scope_key, effective_policy, extractor_key, sorted_path_digest_pairs]`. `effective_policy` is `[policy_key(state_path, protected_paths, exclusions, candidate_bytes_max), scan_bytes_max, visited_entries_max, mode]` (use existing keyword arguments); each path pair is `[path, source_digest, raw_revision]` for every admitted member. Hash canonical JSON with the same settings as the wire helpers. Effective caller read policy is re-applied, not serialized; a refusal cannot publish an earlier revision.
4. `file_id = H(["lw-knowledge-file-v1", scope_key, raw_revision])`; `symbol_id = H(["lw-knowledge-symbol-v1", scope_key, local_name, kind, span_sha256])`, with `H` the same bare SHA-256. For a symbol query, run `extract_python_facts` at most once per admitted snapshot and stop when accumulated facts exceed 4,096 definitions. This bounds post-extraction work; it is not an AST parser limit. Map `parse_limit` or traversal/signature resource failures (`RecursionError` / `MemoryError`) to `record_limit`; map `syntax` or `ValueError` to `evidence_unknown`. File projection skips extraction. Check the selected file digest for duplicates across all admitted files. For symbols, locate exactly one fact and hash only ranges matching the selected local name and kind; pre-split lines once per relevant snapshot and stop above 2 MiB aggregate UTF-8 span input to fingerprint work. Duplicate selected file or symbol identity is `identity_conflict`. Never select by rank or occurrence order.
5. A symbol range is the exact inclusive `DefinitionFact.start_line`/`end_line` locator, not a complete source fragment: `_span` can start after the opening line of `@(...)`. Keep the V2 range unchanged. The proof binds both whole-file digests, the locator hash, and the exact AST declaration extracted from the full decoded snapshot. Do not render decorator text, claim full decorator coverage, or splice the range into source. A file uses its whole logical-line range; distinguish source/test by the first path component.
6. Derive the effective policy hash and verify limits from `scan.policy` as well as checking limits before open; it is the frozen policy of the observed read. Immediately before return require `scan.matches_retrieval_policy(repository)` and `scan.revalidate()` with the scan context still open. The optional caller filter must be a deterministic, side-effect-free predicate fixed for one operation; apply it again on each later operation. Encode/cap the result before the last witness check. Retain no records or source contents after return.

### Required Interfaces and Contracts

- IDs represent matching content in one checkout and one declared comparison universe, not rename history. An unambiguous, byte-identical file relocation retains `file_id`; its unchanged symbols retain `symbol_id`. An exact symbol-span move with unchanged local name/kind retains `symbol_id` even if its file ID changes. Moving to another checkout, editing file bytes (file ID), editing canonical symbol span bytes, changing local name/kind, or a collision is outside the continuity guarantee. A move does not carry old evidence or authorize new reads. Changing the declared set is a fresh projection, never proof of uniqueness outside that set or of historical lineage.
- Reprojection at a trusted new location is explicit. Evidence paths, ranges, raw/canonical digests and scope revision always describe the current observation; old records never follow a move.
- No logical repository registry, Git rename heuristics, source persistence, provider fetch, map traversal or context cache writes.

### Requirement Evidence

- Original Request items 1, 3 and 4; ADR-004; `context/repository.py`, `context/python_index.py` and `code_index/identity.py`. The byte-preserving move and stale-locator cases are separate tests.

### Error Handling and Logging

Malformed or out-of-root selector → `invalid_input`; incomplete/replaced root or unprovable scan → `scope_unavailable`; absent/denied/unsupported file within the declared path set or unprovable symbol → `evidence_unknown`; ambiguous selected ID/selector → `identity_conflict`; size/count ceilings → `record_limit`. No fallback to loose file I/O. Bounded DEBUG code/count/timing only on explicit calls, no paths or payloads; preserve existing policy logging.

### Tests

`tests/knowledge/test_projection.py`: temp source/test paths (`.py` and `.pyi`); file rename and shifted/moved symbol; class/local-name and duplicate definitions, copy conflict, raw change with same canonical text, content edit, unrelated source change and empty file. Cover ignore/symlink/hardlink/secret/protected/read-filter denial, incomplete witness, wrong checkout, no-Git, parser traversal resource refusal and pre/post-scan or fingerprint caps. For `@(...)`, assert the V2 locator can omit the leading decorator line but a changed whole-file digest fails freshness. Assert excluded **candidate bodies** are not opened; the scanner can still visit out-of-scope metadata and read ignore-policy files. Copy `src/lean_weave/code_index/identity.py` into the temporary admitted tree and project its actual `resolve_checkout` definition, without importing fixture source.

### Acceptance Criteria

Stable IDs for the enumerated moves and ambiguity refusals; no report from a partial view or changed witness; evidence traces exact AST span and bytes. No writes or provider/verification dispatch.

### Verification

`timeout 60s .venv/bin/python -m pytest -o addopts='' -q -p no:cacheprovider -m 'not network' tests/knowledge/test_projection.py tests/context/test_repository.py tests/code_index/test_read_generation.py` → pass.

## Task 3: Reprove record evidence and reuse retrieval hits

### Intent

Keep a small typed adapter at the new module boundary; decline stale or unknown facts even when a serialized object says `verified`.

### Implementation Steps

1. Add `require_current(repository: Repository, record: KnowledgeRecord, *, source_paths: tuple[str, ...], read_filter: Callable[[str], bool] | None = None) -> KnowledgeRecord`. Validate the DTO; fail inferred as `evidence_unknown` and stale as `evidence_stale` before scanning. A different checkout is `scope_unavailable`. For a verified record, use the primary locator and existing caller scope; never extend the set from record content. A locator outside the caller scope, or absence/denial in a complete admitted view, is `evidence_unknown`; incomplete scan or failed witness is `scope_unavailable`.
2. With a fully admitted scope, compare `scope_revision` and primary file digests before symbol lookup. Changes, mismatched live span/subject IDs, or no longer locating the declaration with that primary anchor give `evidence_stale`; a detected identity collision gives `identity_conflict`. If provenance matches but the rederived signature differs from the wire claim, return `evidence_unknown`. Extra authority pointers or behavioral claims asserting `verified` fail DTO validation before scanning. Test these paths separately. Reuse the one-scan projection path, compare canonical bytes before the last witness check, and return only the freshly derived object.
3. Add `project_hit(repository: Repository, hit: RetrievalHit, *, source_paths: tuple[str, ...], read_filter: Callable[[str], bool] | None = None) -> KnowledgeRecord`. `RetrievalHit` validates some combinations but permits shape combinations V2 never emits. Require file hits to use `file_head`, `lexical_window` or `empty_file`; only `empty_file` may have two absent range endpoints and must match an empty snapshot. Require symbol hits to use `indexed_definition` or `live_definition`, with a nonempty qualified name and positive definition start. Require nonempty hit ranges to satisfy `1 <= start <= end` and validate digest syntax before scanning. Malformed combinations are `invalid_input`; a well-shaped symbol locator with no matching live definition is `evidence_unknown`. Match symbols by `module_name_for_path(path)` plus AST local name and exact V2 locator start, with the hit window bounded by that locator. For matching shapes, digest or live range mismatch is `evidence_stale`; check digest before symbol lookup. File hits project whole-file evidence, not just the ranked window. V2 supplies only the canonical digest: raw-only newline drift may still project a new record from a hit, but the previous complete knowledge record fails reproof. Ignore `symbol_id`, ranking, costs and dependency hints. No retrieval DTO edits.

### Required Interfaces and Contracts

Reproof is valid at the synchronous publication boundary only; callers must repeat it for a later trust decision. ADR references remain external citations; V1 verified behavior is limited to a live AST declaration, never a guessed invariant, failure contract, effect, dependency, or passing test.

### Requirement Evidence

- Original Request acceptance and items 2–4, ADR-004/005, `context/retrieval_models.py`, `tests/retrieval_dependencies/`. Preserve V2 dependency and anchor outcomes and V3 DTO bytes.

### Error Handling and Logging

Use Task 2 error and logging policy. Missing/degraded lookup cannot grant authority. Do not retry under a wider scope or emit a stale record as verified.

### Tests

`tests/knowledge/test_retrieval_compat.py`: generate a real `RetrievalResult` with `ContextRetriever.retrieve` against temporary admitted files including the real `resolve_checkout` source fixture used by Task 2; project the hit, encode/decode, reprove, and assert result JSON remains unchanged. Cover absent V2 IDs, a decorated locator, lexical file/empty hit, invalid variant and nonpositive range, old hit after edit/rename, independently forged signature vs forged pointer, changed caller filter, changed checkout and final witness refusal. Verify both outcomes after a raw-only edit: old hit may freshly project; old record is stale. Use fixtures without provider credentials or network.

### Acceptance Criteria

Fresh evidence is independently reproducible; stale, forged and unknown records cannot become trusted. Existing V1/V2/V3 and dependency gates continue to pass.

### Verification

`timeout 120s .venv/bin/python -m pytest -o addopts='' -q -p no:cacheprovider -m 'not network' tests/knowledge tests/context/test_retriever.py tests/retrieval_dependencies tests/integration` → pass; no changed dependency/anchor baselines, workflow state or integration API.

## Phase Risks and Mitigations

Strict witness recheck and scoped uniqueness are intentionally conservative. Do not relax caps or admission to rescue a benchmark; record a NO-GO for wider or automatic use if the bounded design misses the Phase 3 gate.

## Rollback and Overhead

Remove the new projection and its two test modules together, then Phase 1 if unused. No persistent rows, migration or external dependency to unwind. Product increment: zero prompt tokens and zero provider cost. One bounded strict scan per operation; at most 64 admitted files, 2 MiB post-scan bytes, 4,096 definitions and one 4 KiB output; cache/index reads outside the existing caller path are zero.

## Phase Completion Checklist

Tasks 2–3 and their existing regression selectors pass; mark only verified tasks in the manifest.
