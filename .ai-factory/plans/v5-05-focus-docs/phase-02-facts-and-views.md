# Phase 2: Project checked facts into two views

Plan: [index.md](index.md)  
Tasks: 2  
Depends on: Task 1 GO; V5-01 `SourceEvidence` and V5-02 `extract_evidence`.

## Objective

Produce two bounded Markdown views of an explicit profile using one transient set of checked facts. This is a developer/maintainer operation outside the runtime context path.

## Current-Code Evidence

`src/lean_weave/knowledge/extraction.py::EvidenceBatch` carries indexed evidence, observations, and issues returned after final witnesses. `src/lean_weave/knowledge/contracts.py::SourceEvidence` carries independent raw, canonical and span digests. `src/lean_weave/context/packing_tokens.py::ConservativeByteCounter.count_text` counts UTF-8 bytes. No new extractor, validation bypass, Packer clone, wire record or storage dependency is needed.

## Files to Change

| Path | Action |
|---|---|
| `src/lean_weave/knowledge/_focus_profiles.py` | New private, fixed allowlists, selection/presentation policy and reviewed-claim pins. |
| `src/lean_weave/knowledge/focus_docs.py` | New opt-in builder and renderers; not exported from `knowledge/__init__.py`. Phase 3 adds the explicit module entry point. |
| `tests/knowledge/test_focus_docs.py` | New bounded selector, render and real-repo cases. |
| `tests/knowledge/fixtures/focus_docs/debugging-human.md`, `tests/knowledge/fixtures/focus_docs/debugging-llm.md` | New paired synthetic Markdown reference fixtures; real repository checked by exact selectors/references, not line-number snapshots. |

## Task 2: Build two bounded views from checked facts

### Intent

Make critical facts and citations survive selection across both views; add context to the human view through existing authored rationale/examples, without hand-maintaining two technical narratives.

### Implementation Steps

1. Introduce the following fixed profile table in `_focus_profiles.py`. `src` means `src/lean_weave/`. `entry_paths` is exactly the entry column; `source_paths` is the union of entries and supporting files. Supporting files contribute checked anchors but no selected declarations. Select declarations by exact full `qualified_name` plus origin path and `declared_signature` (e.g. `lean_weave.integration.service.FeatureService.status`). Config selectors use the exact observation kind/value. Use declared order for priority, then fixed ID lexicographically for ties; reject duplicate IDs across the selected profile. Unlisted observation kinds are excluded, including candidates, arbitrary import/raise bodies, and unrelated tests. An optional selector can appear in multiple profiles with the same fact ID/meaning.

   | Profile | Entry paths | Supporting paths | Mandatory, in order | Optional, in order | Human rationale/example references | Human / LLM document cap |
   |---|---|---|---|---|---|---|
   | `architecture` | `src/workflow/session.py`, `src/schemas/models.py` | none | `FeatureSession`, `FeatureState` | `FeatureSession.start` | `docs/architecture.md` §§ Workflow orchestrator and durable state, Orchestrator decision; accepted ADR-002 as rationale | 4096 / 1536 |
   | `public_api` | `src/integration/service.py` | none | `FeatureService.status`, `FeatureService.capabilities` | `FeatureService.result` | `docs/integration-api.md` §§ Capabilities, Status, result, and diff | 3072 / 1024 |
   | `implementation` | `src/context/provider.py`, `src/executor/approval.py` | none | `DeterministicContextProvider.build`, `approve_tools` | none | `docs/architecture.md` §§ Context retrieval, Standalone code tools | 4096 / 1536 |
   | `debugging` | `src/integration/service.py` | `src/workflow/session.py`, `src/workflow/orchestrator.py`, `src/workflow/lifecycle.py`, `tests/integration/test_control.py` | `FeatureService.decide_review`, `review.single_use` reviewed failure invariant | `FeatureService.review_challenge` | `docs/integration-api.md` §§ Review, Stable errors | 4096 / 1536 |
   | `refactoring` | `src/contracts/state_store.py`, `src/workflow/state.py` | `src/schemas/models.py`, `tests/workflow/test_state.py` | `StateStore`, `JsonCheckpointStore.load`, `state.legacy_decode` reviewed compatibility | `JsonCheckpointStore.save` | `docs/architecture.md` § Workflow orchestrator and durable state; `docs/worktree-workflow.md` § State locations | 4096 / 1536 |
   | `integration` | `src/integration/service.py` | `src/worktree/manager.py`, `tests/integration/test_scope.py` | `WorkspaceScope`, `FeatureService.status`, `scope.sibling_read` reviewed authority invariant | `FeatureService.capabilities` | `docs/integration-api.md` §§ Scope and authority, Status, result, and diff; ADR-005 rationale | 4096 / 1536 |
   | `maintenance` | `pyproject.toml`, `src/context/packing_tokens.py` | `tests/context/test_packing_tokens.py` | `config_key:project.scripts`, `ConservativeByteCounter.count_text`, `counter.estimate` reviewed measurement invariant | `ConservativeByteCounter.count_request` | `docs/knowledge-records.md` § Evidence kinds; `docs/context-packing.md` § Accounting | 3072 / 1024 |

2. Define the reviewed rows once. Review the cited implementation and exact test assertions, then run the named tests offline before recording or refreshing pins. If wording is not supported, stop for refinement. For every path listed in a reviewed row below, require exactly one checked file anchor and compare its `SourceEvidence.raw_revision` to the fixed expected pin; also require the corresponding structural declaration. A missing/ambiguous anchor in an admitted batch or a changed pin refuses that profile with `review_required`, including a change outside the visible declaration in a pinned file. A file denied or unavailable at extraction refuses as `source_unavailable`. Never recompute expected pins from the live scan during rendering. For non-entry files, cite the reviewed symbol with a checked file range, without claiming a live symbol-span proof. The named tests, source paths and pins bind the reviewed examples; they do not prove all transitive behavior or imply the tests ran during generation. Use these precise examples:
   - `review.single_use`: “On the strict service path, a valid approval is consumed once; a stale digest or wrong token returns `approval_conflict` without continuing.” `integration/service.py::FeatureService.decide_review`; `workflow/session.py::FeatureSession.resume`; `workflow/orchestrator.py::_accept_review`; `workflow/lifecycle.py::validate_review_approval`; `tests/integration/test_control.py::test_valid_approval_is_consumed_once_before_implementation` and `test_stale_digest_wrong_token_and_tampering_never_continue`.
   - `state.legacy_decode`: “The checkpoint store can load the tested legacy `FeatureState` payload without a control envelope.” `workflow/state.py::JsonCheckpointStore.load` and `_decode`; `schemas/models.py::FeatureState`; `tests/workflow/test_state.py::test_roundtrip_save_and_legacy_decode`.
   - `scope.sibling_read`: “The tested `FeatureService.status` call from a sibling worktree returns `not_found` even when the Git common directory is shared.” `integration/service.py::FeatureService.status` and `_lookup`; `worktree/manager.py::WorktreeManager.lookup_scoped` and `_validate_scoped_record`; `tests/integration/test_scope.py::test_sibling_worktree_with_same_common_dir_cannot_read_the_feature`.
   - `counter.estimate`: “The conservative text count is the UTF-8 byte count, a local estimate; it is not provider usage.” `context/packing_tokens.py::ConservativeByteCounter.count_text`; `tests/context/test_packing_tokens.py::test_conservative_counter_counts_utf8_bytes_and_framing`.
3. Select from one batch per profile. Require one match per mandatory selector with correct path/type and valid cited evidence; refuse missing, ambiguous, unreviewed or drifted required claims. Match repo-relative path and inclusive span from `SourceEvidence` and keep proof digests in the in-memory result. Do not expose batch-wide `scope_revision`, full-file revisions, full source, or raw issue details in Markdown. Use display references `path:Lstart-Lend` (or `path` for a null span); reviewed rows retain the test identifier alongside its file reference.
4. Render both views from that fact tuple, in English. Human: `## Why and where to look` uses the table's named guide/ADR references as navigation, and `## Checked facts and examples` explains each exact fact and points to one source/test example or the existing authored walkthrough. Render authored prose neither as a checked claim nor as a paraphrase that must be maintained here. LLM: compact Markdown rows with kind, fact, and source references, grouping contracts, invariants and failure modes where present. Omit empty sections. Use only static copy for headings, labels, and contextual links. Treat source text as data: encode markup/metacharacters, keep single-line values, and refuse malformed/control text rather than allowing injected links, blocks or instructions. A `config_key` row explicitly says key presence only; no proof from test names, ADRs, or decoded wire claims alone.
5. Begin each artifact with `<!-- lean-weave:focus-docs:v1 profile=PROFILE view=VIEW -->`; then include the heading, scope/estimate label, omission totals, mandatory rows and complete citations. Use a fixed-width (three digits) count per summary reason (`unavailable`, `budget`), not counts of excluded unrelated observations. Do not silently drop or truncate required rows. For each view independently, attempt whole optional rows in order against the final UTF-8 count, skipping a nonfitting row and proceeding to the next. Count the ownership line, all formatting, omissions and final LF. Store emitted fact IDs and omissions separately for test/measurement. Do not append generated views to V1/V2 prompts or substitute for a required source anchor or dependency proof.

### Required Interfaces and Contracts

- New module API: `build_focus_views(repository: Repository, profile: str, *, read_filter: Callable[[str], bool] | None = None, human_limit: int | None = None, llm_limit: int | None = None) -> FocusViews`. A limit must be an actual positive integer at or below that profile's default. Trusted host controls root/filter; no caller- or model-supplied selectors. Validate arguments before scanning.
- Frozen, transient `FocusViews` contains `human` and `llm` `FocusView` values. Each holds Markdown (LF + one trailing LF), selected `Fact` tuple, omission counts, and `conservative_units`. `Fact` holds stable ID, label/kind, exact value or reviewed text, and tuple of `SourceEvidence` references with optional reviewed symbol labels; no new wire format. Map boundary failures to `FocusDocsError` with fixed codes `invalid_request`, `source_unavailable`, `mandatory_unproved`, `review_required`, `mandatory_over_budget`; no partial pair. Both views are evidence from the completed synchronous scan, not a perpetual freshness guarantee.
- Zero calls to any provider, workflows, caches, index builders, protocol SDKs, shell, network or external services. No configurable synthesis mode. If a future requested summary cannot be safely templated, refuse publication; require separate authorization with a bounded allowlisted input and hard budget through the existing provider boundary, citations per proposed sentence, and human verification/reproof before publication. Never assert semantic attention allocation.

### Requirement Evidence

Original Request Required work 1–3, 5; Verification and acceptance; index selection and failure combinations. Structural statements follow V5-01/02; prose review is a separate pinned maintainer assertion, never serialized as a verified `KnowledgeClaim`.

### Error Handling and Logging

DEBUG only: profile enum, safe phase/outcome, counts, estimate and elapsed extraction/render time. WARN on explicit refusal with one fixed code and no paths, digests, candidate text, prompt/body or exception details. Preserve safe extraction refusal semantics and fail closed rather than substitute stale data.

### Tests

`uv run --offline --no-sync pytest -q tests/knowledge/test_focus_docs.py tests/knowledge/test_extraction.py tests/knowledge/test_retrieval_compat.py tests/context/test_packing_tokens.py -m 'not network'`

- Synthetic evidence fixtures: reversed observation order, duplicate/missing required matches, optional unavailable/over-budget, below/exact required cap, UTF-8 and Markdown metacharacters, carried proof indices, no unsafe or unsupported rows, ambiguous test candidate, invalid profile/limits, raw drift and revoked filter.
- Real checkout: run the seven exact profile scopes; assert mandatory rows and source spans, reviewed file-range references, and repeatability. Run the five named review tests using exact pytest node IDs, including both review-control tests. In a scratch copy, edit only `workflow/lifecycle.py` and then only `worktree/manager.py` in separate runs; require `review_required` for the affected profile even though the public service file and test files are unchanged. Verify default CLI/workflow/retrieval paths do not import the module. Stub provider/cache entry points with failure sentinels; no installations or launches.

### Acceptance Criteria

Paired debug snapshots reproduce byte-for-byte; every technical row has evidence and both views retain every mandatory row. Selected or reviewed source drift obeys refusal/review rules; limits and output order are deterministic. Human reference material is distinct from asserted runtime facts.

### Verification

Run the listed tests and manually walk one `debugging` and one `maintenance` reference to its exact source or test. Expect whole rows with no unsupported assertions and no default runtime changes.

### Rollback and Cost

If scope, proof, or size checks fail, withdraw only the new module/profile and their tests/fixtures and record the audited reason. No migration, persisted facts, provider cost or default prompt overhead. Explicit view text is capped at 1024–1536 (LLM) and 3072–4096 (human) conservative units; full-envelope estimates are measured separately in Phase 4.

## Phase Risks and Mitigations

- A reviewed sentence outlives its evidence: compare live pins every time, require maintainer review on pins changing, and emit no unproved mandatory claim.
- Source churn causes irrelevant rewrites: display only selected evidence and relevant reference coordinates; do not include checkout revision or unrelated observations in generated bytes.

## Phase Completion Checklist

- Verify paired snapshots and real checkout selectors, then update Task 2 in the index.
