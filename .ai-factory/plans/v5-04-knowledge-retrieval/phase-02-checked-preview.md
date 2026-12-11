# Phase 2: Select and pack checked knowledge in an explicit preview

Plan: [index.md](index.md)  
Tasks: 2–3  
Depends on: Phase 1 / Task 1 scoped GO

## Objective

Join bounded live V5-02 facts to an existing V2 L1 composition. Produce a local-only candidate without changing baseline rankings, source, dependency evidence, expansion, defaults, or dispatch.

## Current-Code Evidence

| Path | Symbols | Why it matters |
|---|---|---|
| `src/lean_weave/knowledge/extraction.py` | `_normalized_scope`, `_extract`, `_Pointers`, `_project_relations` | Reuse V5-02 caps, selectors, provenance and extraction logic. V5-03's working-tree `_checked_evidence` is not a consumer contract. |
| `src/lean_weave/knowledge/projection.py`, `src/lean_weave/repository_map/service.py` | `_check_limits`, `_admitted_scope`, `_checked_projection`, `scoped_graph_for_scan` | Check exact scope and keep competing modules in the proof graph even if they cannot be emitted. |
| `src/lean_weave/context/retriever.py` | `rank_checked`, `_execute` | Callback sees an open scan before the final witness; cached and uncached paths both revalidate. |
| `src/lean_weave/context/packer.py` | `_compose`, `_observed_select`, `_select`, `_assemble`, `_section_failures` | Baseline order and final-wire budgeting already exist; use them directly. |
| `src/lean_weave/context/packing_source.py`, `src/lean_weave/repository_map/render.py` | `PackingCatalog.symbol_unit`, `_name_matches`, `module_row`, `escape_map_field` | Enforce exact qualification beyond V2's suffix matching; preserve source spans and module mappings. |
| `src/lean_weave/context/packing_gateway.py` | `prepare_packed_request` | Accepts a dispatchable `PackedContextV2`; it does not check live source freshness. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `src/lean_weave/knowledge/extraction.py` | Modify | Factor existing extraction collector for a preadmitted exact subset; preserve standalone API and witness behavior. |
| `src/lean_weave/context/knowledge_preview.py` | Create | Strict preview request/result and fact selectors, bounded selection and deterministic row rendering. No dependency on `packer.py`. |
| `src/lean_weave/context/packer.py` | Modify | Explicit preview entry and an internal post-selection hook; carry the result out only after existing V2 revalidation. |
| `tests/knowledge/test_task_retrieval.py` | Create | Checked selection, identity, scope, budget and unchanged-dispatch controls. Reuse Task 1 fixtures. |

## Task 2: Select exact live evidence for the task

### Intent

Use V2's task-ranked locations and V5-02's proofs without re-ranking source, resolving arbitrary documentation, or trusting persisted observations.

### Implementation Steps

1. Factor the V5-02 collector out of `_extract` (or `_checked_evidence` if the store has landed). Preserve public extraction limits, exceptions, output and final witnesses. Add internal `_extract_from_admitted_scan(repository, scan, *, source_paths, entry_paths)` around that collector. Require the complete strict scan to match the exact bounded requested `source_paths` via `_admitted_scope`, validate `_check_limits` and live root/policy, then derive `_scope_revision` from all those snapshots. Compare checkout identity before collection and before returning from the preview callback. Never construct a filtered `SourceScan` to prove relations: omitting a conflicting module changes the answer of `scoped_graph_for_scan`. No new scan, wider lookup, or persistent caching. The batch is provisional and stays inside the live callback.
2. Define frozen `KnowledgePreviewRequest(stage, objective, symbol, architecture_paths, required_facts=())` in `context/knowledge_preview.py`: `stage` is `plan | implement | retry | verify`; `objective` uses V2 `TaskKind`; `symbol` is one existing `SymbolSelector`; `architecture_paths` is a nonempty tuple of at most 16 unique canonical Python paths under `src/` or `tests/`, including the symbol path. It is a trusted component/ADR-derived restriction, not an ADR parser or authority grant. `required_facts` is a tuple of at most four `FactSelector`s: kind and exact origin path and inclusive span, target path and span when present (`static_import` uses a file anchor), reference line for `test_association`, and explicit `delivery: local | context`. The raise selector has no target and may specify the exact dotted spelling. Reject duplicates by fact identity regardless of `delivery`, invalid shape, paths outside architecture scope, or incompatible stage/kind before I/O.
3. Within the callback, resolve the selected declaration with `PackingCatalog.symbol_unit` and require an exact module-qualified name (compare `module_name_for_path` plus local symbol; do not accept `_name_matches`'s suffix match as exact), canonical digest and matching V2 ranked definition or materialized required definition at the same path and span. Compare decorator-inclusive spans to the live extraction locators, not the undecorated definition-start index. The symbol path is the sole V5 entry; all declared `scan_paths` participate in proof. Filter resulting observation endpoints by explicit output paths and `architecture_paths` only after proof. A read-only competing path can invalidate uniqueness but cannot be returned as an endpoint. Pointers must carry and match the live raw revision, canonical digest and exact span hash. Never fall back to a smaller proof universe if requested paths were denied, missing or over limit.
4. Select only the following **checked static** observations. For plan/refactor or feature, prioritize `static_import` rooted in the selected module and label it module-level (never proof that the symbol uses it). For implement/retry with bugfix/diagnose, prioritize `raise_expression` inside the exact selected declaration, then module-level `static_import`. For verify or objective `test`, choose `test_association` whose target span is the exact selected declaration. In other supported combinations select module-level imports only. Apply the verify/test rule first, then implement/retry bugfix/diagnose, then the remaining import rule. Do not select `static_reference_candidate`, signatures, exports, raw import text, issues, prose, instruction files, or caller-supplied records. A relation with an exact equivalent in baseline structured dependency evidence is already represented; require the same relation kind, endpoints, and reference location, never infer equivalence from two paths.
5. Mandatory exact selectors come first. Match one current observation; ambiguity, unsupported shape, or provenance mismatch cannot satisfy it. Record its disposition as `source` (same path and digest, full exact interval visibly establishes the property), `structured` (the local typed record, using an exact unchanged baseline equivalent where one exists), or `row` (new rendered evidence). Two separate source fragments containing relation endpoints alone establish neither the import resolution nor the test binding. A covered named raise requires the entire exact raise span. For equivalence require the same predicate and endpoints/reference, not just path similarity. `delivery=local` uses `source` or `structured` without adding a duplicate row; `delivery=context` accepts only `source` or `row`, so structured evidence alone still needs one counted row. Sort optional rows by fixed kind priority, rank position (unranked last), origin path/range, target path/range, reference line and spelling; deduplicate by full evidence identity including revisions. Keep at most eight facts total.

### Required Interfaces and Contracts

- Fresh pointers are existing `SourceEvidence`; record contains kind, origin and optional target, optional reference line and optional admitted identifier spelling. Label the source of proof as checked syntax/static association, never output vague `verified` behavior claims. Preserve canonical line coordinates and raw revision in the local record; no private checkout key or absolute path in output.
- The preview only consumes fresh same-snapshot V5-02 evidence. It accepts neither caller-provided `KnowledgeRecord`/wire data nor store results including persisted `verified`. V5-03's stale/inferred/missing/conflict statuses cannot enter the selection path.

### Requirement Evidence

Original Request items 1–5; ADR-004; V5-02 `extract_evidence` and `test_retrieval_compat.py`. The symbol, objective/stage, architecture restriction, and provenance are independent filters; exercise their allowed combinations from the index.

### Error Handling and Logging

`invalid_input` for request shape; `scope_unavailable` for lost live scope; `required_fact_unavailable` for an unproved or ambiguous mandatory fact. Optional absence in an otherwise current eligible proof scope yields `unchanged`. Drift and revocation refuse even optional-only requests. Log fixed code, counts, elapsed milliseconds and stage/objective enums at DEBUG, with no query, selector, path, digest, observations or source.

### Tests and Verification

`uv run --offline --no-sync pytest tests/knowledge/test_task_retrieval.py tests/knowledge/test_extraction.py tests/knowledge/test_retrieval_compat.py`

Use exact-span, wrong-qualifier and duplicate-symbol tests, decorated declaration, verify/test binding and decoy shadowing, module import versus use-site distinction, named raise already delivered, repeated fixture creation in reverse order, denied docs and path/symlink rejection. Include a package/module or `.py`/`.pyi` collision in read scope with only one side emittable; it must remain ambiguous, with the existing map graph's collision rules. Test denied/missing proof paths separately and both raw-only CRLF drift and read-filter revocation before final witness. Assert identical standalone extraction behavior and a single preview scan. Where the store is committed, run `tests/knowledge/test_store.py` without modifying its callers.

### Acceptance Criteria

Every emitted fact is currently proved within both scopes, deterministic, and limited to the chosen task/stage/symbol. Exact oracle spans match canonical snapshot slices; no unverified status, extra file scan or persistence can publish a fact.

## Task 3: Budget and expose the local-only candidate

### Intent

Use V2's real full-wire counter while guaranteeing the knowledge mode cannot change outgoing workflow context.

### Implementation Steps

1. Add `ContextPacker.preview_with_knowledge(request: PackRequest, knowledge: KnowledgePreviewRequest, *, scan_paths: frozenset[str], read_filter: Callable[[str], bool]) -> KnowledgePreviewResult`. Require strict L1, coverage enabled, 1–16 explicit canonical V5 Python proof paths (`src/` or `tests/`), `request.output_paths` contained in `scan_paths`, and a callable filter. No replay. Wrap the filter before `_compose`: accept only `type(value) is bool`, with exceptions/non-bools producing fixed `scope_unavailable` before reading that body. The ordinary matched V2 arm gets the same paths, filter and `PackRequest`; the preview objective never changes V2 rankings.
2. In `_compose`, pass the explicit preview option through `_observed_select` to a post-`_select` step inside the rank callback. Propagate baseline preflight/selection refusals. A `ready` V2 result with absent/incomplete coverage never yields a ready preview: `unchanged` for optional-only and `refused` for mandatory facts, both `baseline_dependency_incomplete`. For coverage-complete candidates, recheck the filter for **all** proof paths and match live policy/root after final assembly, then rely on the existing `rank_checked` file witness. Carry the provisional result internally through `_compose`'s `Composition` reconstruction and discard it if a witness fails; no external side channel. Ordinary build/workflow/L2 calls remain unchanged; preserve baseline pack and cache behavior. Use `app.create_context_packer` without changing wiring or CLI.
3. Preserve baseline fragments, dependency data, task/system, tools/framing, editable revisions and output reserve. Keep ordinary map rows verbatim except those corresponding to fact endpoints already represented by retained same-digest fragments. For preserved mappings, use the original escaped module label and a compact locator `F<n>` referring to the one-based position of the first matching fragment in the unchanged source block; specify `F<n> = source fragment n` once in the knowledge block when used. Use escaped relative path where no source fragment represents the endpoint. Include origin/target spans and reference line where required by the predicate. Replace rows at the first matching original slot only if their exact module-to-file mappings are represented explicitly in the compact row; no module-name inference from a bare path. Preserve order and all unrelated rows or previously placed facts. Append a mandatory new row without a replaceable row if it fits; omit such an optional row. Use existing map-field escaping and the shared credential filter for emitted fields.
4. Render compact deterministic rows inside the measured V2 map section as untrusted labeled data, with a fixed kind and escaped relative paths plus only necessary line coordinates/spelling. Keep the exact hash provenance in the local typed record instead of printing duplicate hashes/source/signatures. Reassemble the baseline's existing fragments/rows with `_assemble` and the same normalized envelope, then score the candidate using the existing `ConservativeByteCounter` for both comparison measurements. Do not use a custom-counter baseline metric as the comparator. Retain the original V2 section envelopes and total/output limits. Reject comparisons with different estimator/envelope. Independently cap rendered knowledge at eight rows, 1,024 UTF-8 bytes and no increase beyond the usual combined map row limit. Test mandatory rows together before optional trials. Take an optional row only if it provides new evidence and the full local estimate does not rise versus the prior accepted candidate. Leave required facts intact; if their complete candidate exceeds any cap, refuse rather than emitting partial success.
5. `KnowledgePreviewResult` is separate from `PackedContextV2` and `LLMRequest`. `ready` returns ordered `PackedFragment`s, the exact ordered counted map strings (including any locator legend), checked records with `source`/`structured`/`row` disposition, existing dependency summary/evidence/issues, and baseline/candidate measurements. The exact map strings scored must be the strings returned. `unchanged` carries fixed reasons/counters only (no eligible optional change), and `refused` carries fixed reasons/counters and any baseline failure status/codes, with no partial payload. All mandatory facts may be represented by exact baseline material for an unchanged estimate; score any in-payload oracle separately. No `messages`, dispatch flag, session, store, checkpoint or expansion receipt. The existing gateway rejects the dedicated preview type.

### Required Interfaces and Contracts

- Priority: baseline V2 preflight and anchors → complete required dependency groups under the existing gate → unchanged V2 fragments/map context → mandatory knowledge within remaining or redundant map space → optional knowledge. Knowledge must never satisfy a source or dependency gate by pointer.
- `required_fact_over_budget` returns no candidate. Mandatory failure is not a successful fallback. V1 remains the workflow default; normal V2 continues to use only its existing V1 fallback reason. `unchanged` tells the local caller it may use the ordinary V2 path, not to reinterpret scope or re-use old bytes.

### Requirement Evidence

Original Request priority, fallback, exact-span and duplication rules; ADR-004 and ADR-005 defaults; `ContextPacker._apply_dependency_coverage`, `_assemble`, `prepare_packed_request`, and existing frozen dependency development gates.

### Error Handling and Logging

Log fixed outcome/reason, count of retained/selected/omitted facts and count delta at DEBUG; omit source, paths, prompt text and identities. No ready payload on failed final check, mandatory refusal, an existing baseline refusal or an unsupported counter comparison.

### Tests and Verification

`uv run --offline --no-sync pytest tests/knowledge/test_task_retrieval.py tests/context/test_packer.py tests/context/test_dependency_coverage.py tests/context/test_packing_expansion.py tests/context_cache/test_packing.py tests/providers/test_deepseek_packed_context.py tests/workflow/test_context_lifecycle.py`

Assert exact returned-versus-counted rows, full comparable counts, preserved map module labels and locator dereference, source/dependency and fallback parity, ready-but-incomplete coverage with and without mandatory facts, invalid filter return values before any body open, hard cap ±1, mandatory over-budget with no payload, unchanged output reserve and ordinary no-V5 tripwires. Verify `preview_with_knowledge` cannot yield a session or enter the packed gateway.

### Acceptance Criteria

Candidate is only reachable by the explicit Python preview. Full request budgeting includes every rendered byte; required anchor, dependency and absence checks remain intact. No prompt, workflow or retrieval defaults change.

## Rollback and Cost

Omit the call to use ordinary V2. If candidate verification fails, remove the new preview entry/module and revert only the candidate's extraction factoring and tests; no state migration or user-config cleanup. At most 1,024 rendered UTF-8 bytes before wire escaping, 16 evidence paths, eight facts and one bounded V5-02 pass; whole-wire and map caps remain operative. Measure actual paired local counts and latency in Phase 3. 0 provider tokens and $0 provider cost.

## Phase Risks and Mitigations

The existing guard only fingerprints counted messages. Keep the candidate type non-dispatchable; transport/retry reproof would require a separate design and approval. Scope both endpoints and retain no scan handle after the callback. Do not merge or rely on the dirty V5-03 subtree to compile the prototype.

## Phase Completion Checklist

- Selection and packing tests pass offline with exact spans and existing refusals.
- Verify that default paths and existing wire/output DTOs are unmodified, then update only the index task ledger.
