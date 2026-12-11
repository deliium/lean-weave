<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Task-Aware Verified Knowledge Retrieval

Plan ID: `v5-04-knowledge-retrieval`  
Mode: ultra  
Branch: `main` (existing)  
Created: 2026-12-11  
Audited HEAD: `9bee3ac1d12c90dc3edfd42087c9a6496febe2c3` (tree `e82799eb9fb6f5fa3757c7ca78a324728bf816ed`)  
Status: **Audited NO-GO (Task 1); no runtime preview was added.**

## Capability Inventory and Overlap

| Disposition | Capability | Evidence at audited HEAD |
|---|---|---|
| **Implemented / reused** | One feature authority and approval/budget chain | `src/lean_weave/integration/service.py::FeatureService` → `workflow/session.py::FeatureSession` → `workflow/orchestrator.py::MinimalWorkflowOrchestrator`; `schemas/models.py::FeatureState`, `contracts/state_store.py::StateStore`, `workflow/state.py::JsonCheckpointStore`, `worktree/manager.py::WorktreeManager`, and `executor/approval.py::ToolApproval`. `providers/deepseek.py::DeepSeekProvider`, `metrics/jsonl.py`, and `workflow/stats.py` own provider effects and token evidence. [ADR-001](../../adr/ADR-001-component-boundaries.md), [ADR-002](../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md), [ADR-003](../../adr/ADR-003-llm-provider-deepseek.md), [ADR-004](../../adr/ADR-004-context-isolation-and-state.md). |
| **Implemented / reused** | Stage context and retrieval | `src/lean_weave/context/provider.py::DeterministicContextProvider.build`/`retrieve`, `context/retriever.py::ContextRetriever.rank_checked`, `context/repository.py::Repository.scan_retrieval_sources`, `code_index/index.py`, and `repository_map/service.py`. Ranking gives admitted locations, not proof of behavior. `workflow/context_lifecycle.py` and `workflow/orchestrator.py` keep existing V2 opt-in and scoped V1 fallback. |
| **Implemented / reused** | Exact source, dependency evidence and measured V2 envelopes | `src/lean_weave/context/packer.py::_select`, `_apply_dependency_coverage`, `_assemble`, `expand`, `prepare_expansion_delivery`; `context/packing_source.py::PackingCatalog`, `context_cache/` live-proof fact/map/span caches, and `context/packing_gateway.py::prepare_packed_request`. `tests/context/test_dependency_coverage.py`, `tests/retrieval_dependencies/test_dev_eval.py` and `tests/workflow/test_context_lifecycle.py` are existing gates. Neither a pointer nor a rank hit can replace source required by those gates. |
| **Implemented / reused** | V5 declarations, raw/canonical provenance and narrow static evidence | `src/lean_weave/knowledge/projection.py::project_hit`/`require_current` already map or reprove exact declarations; `knowledge/extraction.py::extract_evidence` already produces live static imports, named raises, and binding-checked test associations. `tests/knowledge/test_extraction.py` and `test_retrieval_compat.py` exercise real source and deny drift, inference and default-path invocation. Reuse their proofs; do not package a second signature or infer behavior from tests. [V5-02](../v5-02-evidence-extraction/index.md) is committed at audited HEAD. |
| **Missing / conditional GO** | A checked task/stage/symbol-specific selection and packing policy | `ContextPacker._ready` exposes V2 relation and dependency metadata separately from `messages`; `_assemble` renders normal map/source and has no V5 selector. `extract_evidence` has no task/stage-aware packing caller. There is no supported same-snapshot compact preview matching those two surfaces. Prove that at least one task actually needs a missing fact and that composition beats direct reuse before adding runtime. |
| **Conditional prerequisite / NO-GO for store consumption** | V5-03 prior-observation lifecycle | [V5-03 plan](../v5-03-knowledge-store/index.md), `knowledge/store.py`, and its benchmark remain working-tree artifacts, absent from audited HEAD. [V5-03 Phase 4](../v5-03-knowledge-store/phase-04-offline-acceptance.md) now permits explicit inert local retention after a rollout NO-GO, consistent with its outcome. The historical timing receipts do not bind the current working-tree `store.py` bytes. Query is exact owner/scope/selector reproof, not ranked retrieval. V5-04 inherits the decision against store consumption; it does not depend on that runtime or claim that it passed. |
| **Implemented / preserved** | V3 service and client boundary | [V3-02](../v3-02-integration-api/index.md) owns the typed service; [V3-03](../v3-03-mcp-server/index.md) adds local stdio and terminal review; [V3-04](../v3-04-opencode-integration/index.md) adds OpenCode; [V3-05](../v3-05-pycharm-integration/index.md) documents Air (live Air unverified); [V3-06](../v3-06-client-security/index.md) hardens authority; [V3-07](../v3-07-e2e-validation/index.md) records historical `UNKNOWN` readiness. `tests/integration/test_cli_parity.py` and `tests/adapters/mcp/test_parity.py` exercise the real service path. [ADR-005](../../adr/ADR-005-optional-external-client-protocol-adapters.md) preserves the existing boundaries and approval authority. |
| **Out of scope** | Alternative runtimes, dispatch and release certification | No V5 workflow/client/transport hook, authored ADR/text ingestion, expanded source authority, new persistent or vector store, knowledge graph, agent, optimizer, or worker. [V3-01](../v3-01-langgraph-orchestrator/index.md) remains deferred. [Formal V2 release tooling](../../../docs/v2-release-evidence.md) is unchanged. |

**Decision gate:** GO for a bounded offline gap audit. Conditional GO for a store-free, explicitly invoked Python preview only if existing V2 plus standalone V5-02 cannot meet the frozen local caller's requirement and an exact render/count probe supplies the missing fact at lower full-envelope cost on a preregistered case, with no increases on the other positive cases. Use the same rule in the final benchmark. NO-GO for store-backed retrieval, default activation, or outbound integration. If existing surfaces suffice or the candidate fails the internal gate, finish with an audited NO-GO and no redundant runtime.

## Original Request

Plan ID: v5-04-knowledge-retrieval
Plan Title: Task-Aware Verified Knowledge Retrieval
Milestone: V5 — Verified Knowledge
Dependencies: v5-02-evidence-extraction; v5-03-knowledge-store

## Goal

Combine verified knowledge with existing V2 retrieval without drowning task context in duplicated documentation.

## Shared source-of-truth and planning rules

- Project: Lean Weave (`lean_weave`); CLI `wl`; Python entrypoint `lean_weave:main`.
- Before outlining implementation, inspect **actual current HEAD**, existing ADRs, `.ai-factory/RULES.md`, completed V3 plans, relevant V1/V2/V3 code and tests. Do not infer implementation status from this roadmap.
- Preserve ADR-002's minimal deterministic Python orchestrator and the deferred `v3-01-langgraph-orchestrator` unless an independently approved ADR changes them.
- Reuse `FeatureService`, `FeatureSession`, `FeatureState`, `StateStore`, provider abstractions, V2 index/retrieval/packer/cache, worktree isolation, trusted approvals and existing token telemetry. Avoid second sources of truth.
- V1 remains available as default/fallback; V2 and new execution adapters are opt-in unless separately approved. Do not weaken dependency/anchor retrieval gates or claim token savings from local token estimates.
- Personal Linux/open-source-only project: **internal engineering evidence** is sufficient for development and optional internal readiness; external evaluator/custodian, signed independent blind release certification and publishing are not prerequisites. Preserve existing formal V2 release tooling unchanged and do not mislabel internal tests as independent.
- No hard-coded MCP/ACP/OMP/Herdr class names or API fields without inspecting the installed/pinned version. Agents, IDEs, subprocesses and other tools remain optional integrations.
- Treat a complete audited NO-GO or already-covered requirement as acceptable plan completion. Do not implement a redundant worker, session manager, LLM agent, vector DB, knowledge graph or optimizer just because a plan mentions it.
- Ensure all code and test changes are small, reversible and have an explicit failure behavior. No paid provider calls, package installation, destructive actions or modifications to user configuration without express approval.
- Prompts and generated artifacts must be in English. Planning is not implementation. Avoid inserting AI Factory's internal plan marker verbatim into Original Request (prevents duplicate-marker integrity errors).

## Required work

1. Reuse ContextProvider, ContextRetriever and ContextPacker; keep existing mandatory dependency coverage and V1 fallback.
2. Select compact records by task objective, stage, symbol, architecture constraints and verification provenance.
3. Package source pointers and only necessary extracted evidence; retain exact source spans where a task requires them.
4. Use strict budget priority and mandatory facts; stale/inferred facts cannot masquerade as verified.
5. Avoid repeat inclusion of code signatures, AGENTS.md, LLM instructions and long narrative docs.

## Verification and acceptance

- Paired task fixtures for dependency recall, source span accuracy and budget refusals.
- Benchmark net context tokens and missing mandatory facts; fail any correctness regression.

## Decision gate

Implementation is justified by verified missing functionality; prefer a documented NO-GO when existing tools already satisfy the requirement.

## Out of scope

No LangGraph adoption, independent release certification, duplicate coding agent, speculative hosted services, or mandatory proprietary dependency.

## Ultra planning output requirements

1. Begin with a capability inventory and overlap map grounded in source paths and accepted ADRs.
2. Explicitly mark implemented/reused/missing/conditional/out-of-scope capabilities and make a GO/NO-GO call before adding runtime code.
3. Use **`/aif-plan ultra`** conventions from the installed AI Factory. Generate `index.md` and focused `phase-NN-*.md` files, with stable plan ID and one canonical ultra-mode marker only where AI Factory itself requires it.
4. Each phase must specify exact touched paths when established by inspection, API contracts, dependency prerequisites, bounded offline tests, rollback steps, success/failure criteria and estimated token/cost overhead.
5. Preserve the original requested plan text as a single Original Request section without duplicating ultra header markers or checkpoint task lists.
6. If a previously generated plan with the same ID already exists, STOP and report its path/status; ask to reconcile it via approved refinement rather than overwriting or creating two active versions.
7. Do not create a branch, implement code, commit or change governance documents as part of planning without explicit repository policy.
8. Explicitly distinguish plan-implementation verification from real benchmark evidence and external-release certification.

## Settings

- Testing: yes — offline and paired.
- Logging: verbose — fixed codes, counts, enums and timing, no paths, prompts or source in new events.
- Docs: yes — mandatory checkpoint with `/aif-docs` if the preview survives.
- Execution: explicitly select `@.ai-factory/plans/v5-04-knowledge-retrieval/index.md` on the existing branch. Stop at the Task 1 gate before runtime changes.

## Roadmap Linkage

Milestone: "V5 — Verified Knowledge"

Rationale: User-supplied linkage to the existing V5 row in [ROADMAP.md](../../ROADMAP.md); its checked status describes prior work and is not acceptance evidence for V5-04.

## Requirements Reconciliation

Authority: Original Request sets scope; [RULES.md](../../RULES.md) and the accepted ADRs govern boundaries. HEAD code and tests establish current behavior; separately observed worktree changes and historical receipts establish neither committed dependencies nor execution acceptance. V5-02 is a code prerequisite; V5-03 supplies the decision against store consumption.

| Decision / supported combination | Sources and behavior | Verification |
|---|---|---|
| V1/default, ordinary V2, or existing L2/dispatch | ADR-002/004/005 and Required work 1: use existing `ContextProvider` and existing `ContextPacker`; no preview hook or new fallback reason. No persisted change. | Default-path tripwires, frozen source/anchor gates and CLI/API parity. |
| Explicit local L1, coverage complete, exact bounded read scope, live exact symbol | Required work 2–5 and V5-02: prove over the whole approved scope; filter endpoints by architecture and emit scope after proof. No eligibility or authority from ADR prose or record claims. No durable state. | Real `render_system` and direct import, exact test association, and a read-only competing module that must preserve ambiguity. |
| Exact source, dependency closure, metadata already represented | V2 `_select` and `DependencyAnalyzer`; instructions and exact source keep priority. Retain module-to-file mappings when shortening map rows. Count a structured-only fact as locally available, not delivered in the composed payload. | Same fragment IDs, locations, canonical bytes and dependency evidence; exact normalized payload and module mapping assertions. |
| Mandatory verified fact fits / optional fact absent or fails fit | Required work 3–5: retain all required proved facts and fit optional evidence only after baseline/mandatory data. Optional no-op is `unchanged`; no new output is reused from an earlier scan. | Fit boundary and identical control envelope; stage/objective selection and duplicate control. |
| Incomplete V2 dependency coverage or missing, ambiguous, unapproved, drifted or over-budget mandatory result | V2 distinguishes a ready pack from complete coverage. Preserve its result; preview is `unchanged` for optional-only incomplete coverage and `refused` for a mandatory fact in that case. Drift or revocation refuses even optional-only. No automatic fallback converts a refused requirement to success. | Ready-but-incomplete and refused baselines, denied endpoints, raw-only drift, stale/inferred decoy, and mandatory cap refusal. |
| Internal evidence vs release | Original Request verification: exact paired source/fact oracles and full local request estimates; never label this measured provider usage, independent validation or release certification. | Offline scorecard and existing V2 dev gate, separate from formal release tooling. |

## Architecture and Decisions

- A local caller reuses the existing wired V2 packer; ordinary `ContextProvider` remains the stage projection and V1 fallback. The join happens after baseline V2 L1 selection in `rank_checked`'s checked-scan callback; defer publication until final revalidation. Use existing live facts and `SourceEvidence`, never duplicate a cache or make metadata a source of authority.
- Use one complete bounded proof universe and apply narrower output policy after proof. Candidate rows may use exact same-revision source references in place of repeated paths while preserving module identity. Bind all counted rows to the matched full-envelope comparison. The dedicated local result cannot enter the V2 gateway or expansion session.
- Existing stage and policy constraints remain host-owned. Do not admit `.ai-factory/`, ADR narrative, `AGENTS.md`, instructions, or long docs into the proof subset. Keep `FeatureService`, `FeatureSession`, `FeatureState`, approvals, worktree isolation and the existing ledger unchanged.
- No new application config, product command, persistence, SDK, or provider interaction. Code paths in the phases are conditional candidate edits, not planning changes.

## Evidence Boundaries

Planning compared committed HEAD, accepted ADRs, project rules, V3 plan outcomes, and source/test paths with the dirty V5-03 dependency. It did not run the proposed V5-04 test or benchmark. Implementation verification checks functional behavior and regressions; the separate matched benchmark measures offline full-context estimates, spans, missing facts and elapsed time. Neither provides live model-token/billing evidence or external release certification.

## Phase Index

1. [Phase 1: Confirm the gap](phase-01-gap-and-baseline.md) — Task 1
2. [Phase 2: Build the checked preview](phase-02-checked-preview.md) — Tasks 2–3
3. [Phase 3: Run the paired offline gate](phase-03-paired-offline-gate.md) — Task 4

## Cross-Phase Dependencies

- Task 1 requires the committed extraction seam and a current audit of the V5-03 decision.
- Task 2 requires Task 1's scoped GO; Task 3 requires Task 2's checked selector.
- Task 4 requires Tasks 2 and 3 and the frozen Task 1 oracle. On an audited Task 1 NO-GO, mark downstream tasks inapplicable by disposition, not as implemented.

## Tasks

> Tasks 2–4 are checked only to close the ledger after the audited Task 1 NO-GO. They were **not implemented**; each line is explicitly marked skipped/inapplicable.

### Phase 1: Confirm the gap
- [x] Task 1: Confirm the gap before runtime edits ([details](phase-01-gap-and-baseline.md#task-1-confirm-the-gap-before-runtime-edits)) — completed as audited NO-GO

### Phase 2: Build the checked preview
- [x] Task 2: Select exact live evidence for the task ([details](phase-02-checked-preview.md#task-2-select-exact-live-evidence-for-the-task)) (depends on 1) — skipped — inapplicable (Task 1 NO-GO); not implemented
- [x] Task 3: Budget and expose the local-only candidate ([details](phase-02-checked-preview.md#task-3-budget-and-expose-the-local-only-candidate)) (depends on 2) — skipped — inapplicable (Task 1 NO-GO); not implemented

### Phase 3: Run the paired offline gate
- [x] Task 4: Gate the candidate on paired offline evidence ([details](phase-03-paired-offline-gate.md#task-4-gate-the-candidate-on-paired-offline-evidence)) (depends on 2, 3) — skipped — inapplicable (Task 1 NO-GO); not implemented

## Definition of Done

- Reproduce a missing and currently provable task fact before runtime edits, or complete an audited NO-GO with the exact supported alternative or failed gate.
- For a retained preview, verify exact scope, provenance, dependency and anchor parity, deduplication, mandatory refusal, and an explicit default-off boundary.
- Record test verification separately from comparable matched context measurements. Only a passing paired gate permits internal use of the Python preview. No external evaluator, provider spend or release certification is required or implied.

## Implementation Outcome

### Pinned execution inputs

- Executed HEAD: `a5d93ca13667d2a660df81772d021a2130031a6d` (tree `6e90e4a0ce946e6518ffc1e2978cfa8576baa749`).
- V5-02 is committed at this HEAD. V5-03 (`knowledge/store.py`, `_sqlite_store.py`, receipts) is also committed at this HEAD; its recorded disposition remains **NO-GO for rollout** and it was not consumed, imported, or enabled by this audit.
- Frozen product slice (unchanged from audited HEAD `9bee3ac`):
  - `src/lean_weave/context/render.py` sha256 `a932914a23227c6b9a392df5672d505926444957cb55373e78329ac136e87e77`; line 12 is the direct `lean_weave.context.models` import; `render_system` occupies canonical lines 25–31; exact span digest sha256 `3635d02c95a442c5ecbbe84f7e3545d013ce9f7d96a0c048eea45b304cc2911c`.
  - `src/lean_weave/context/models.py` sha256 `5537a1259dd165e92f154aa16eb0dcd2f2b9d65a52e0ee01103f74d2949debe7`.
  - Existing required-dependency oracle: `multi_file_banner` / `v2_default` reports `missing_dependency_count == 0`; fixture bytes were not modified.
- Audit fixture: `src/pkg/core.py` (`compute` lines 1–2), `src/pkg/caller.py` (import line 1; `caller` lines 4–7; named `raise ValueError` line 6), and `tests/test_core.py` (unshadowed `test_compute` lines 4–5 with reference line 5; shadowed decoy lines 8–10).

### Gap witness

- V5-02 `extract_evidence` over the same proof paths returns the exact `test_association` `tests/test_core.py:4-5 -> src/pkg/core.py:1-2` at reference line 5, the `raise_expression` spelling `ValueError` at `src/pkg/caller.py:6-6`, and the module-level `static_import` `src/pkg/caller.py:1-1 -> src/pkg/core.py:1-2`. The shadowed decoy is excluded with `dependency_uncertain:shadowed`.
- Ordinary V2 L1 (`compose_scoped`, dependency coverage enabled, conservative counter) is `ready` and delivers the exact `compute` source span, but its counted payload contains neither `test_compute` nor `tests/test_core.py`. For the caller case, V2 structured evidence contains an `import_declaration` row at origin `src/pkg/caller.py:4-7` with reference line 7; it does not resolve the test binding. The caller case is `ready` yet dependency coverage is `incomplete` (`imports_added=1`), so readiness does not imply complete coverage.
- Mandatory refusal controls behave as required: `required_source_over_budget` for a mandatory source that cannot fit, and `dependency_limit:tokens` for a required closure that cannot fit. Both return no prompt payload.
- Covered/reuse outcome: standalone V5-02 already proves the exact missing association for a local Python caller. The absence of a one-call joined preview is not itself a gap.

### Compact candidate probe

The test-only probe reused `ContextPacker._assemble` (V2 normalizer, renderer and `ConservativeByteCounter`) on the unmodified baseline fragments and the Phase 2 compact rows. Source, system, task and tool sections were byte-identical; the only change was the approved map transformation plus one checked test-association row.

- Baseline complete input estimate: **645** bytes/units.
- Candidate (compact `pkg.core :: F1`, locator legend, checked `test_association` row): **720**; signed delta **+75**.
- Most favorable replacement variant (fact row replaces the original map row, no legend): **673**; signed delta **+28**.
- No preregistered positive case decreased. The efficiency rule (`strictly lower` on at least one missing-fact case, no increase elsewhere) **fails**.
- A local caller can still consume standalone V5-02 evidence directly, so no redundant preview is justified.

### Disposition

**Audited NO-GO.** Task 1 is complete; Tasks 2–4 are skipped/inapplicable by disposition and were not implemented. Their checkboxes are closed only to mark the plan ledger; the suffix on each task records the skip. No runtime module, CLI/config change, prompt hook, store consumption, persistence, provider call, package install, or documentation change was made. The temporary audit test `tests/knowledge/test_task_retrieval_baseline.py` was used for the run and removed afterward, per the Phase 1 rollback rule; this section retains the frozen inputs, witness and measured deltas.

### Verification

`uv run --offline --no-sync pytest -q -p no:warnings tests/knowledge/test_task_retrieval_baseline.py tests/knowledge/test_extraction.py tests/knowledge/test_retrieval_compat.py tests/retrieval_dependencies/test_dev_eval.py` passed (66 tests). After removing the temporary audit test, the same existing suites remain green. This is implementation verification and local estimate evidence only; it is not provider-token billing, independent validation, or release certification.

