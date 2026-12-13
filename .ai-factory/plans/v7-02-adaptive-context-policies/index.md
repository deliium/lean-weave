<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Bounded Evidence-Based Context Policy Selection

Mode: ultra  
Plan ID: `v7-02-adaptive-context-policies`  
Branch: `main` (existing; use this bundle's explicit path with AI Factory consumers)  
Created: 2026-12-13  
Status: **Executed 2026-12-13. Plan verification PASS; local screen NOT EVALUATED (verified skip); runtime NO-GO; real economics NOT EVALUATED.**

## Capability Inventory and Overlap Map

Source inspected: committed HEAD `940ace5010594ebee3615be7e7dd9e8162d2bef4`, tree `ae7ac43893ba1575280e2540ee058beda27ea7b6`, with a clean pre-plan working tree. Status is based on the accepted ADRs, source and tests at that revision.

| Disposition | Capability and authoritative owner | Overlap or gap |
|---|---|---|
| Implemented / reuse | Workflow and quality: `src/lean_weave/workflow/{session,orchestrator,state}.py`, `schemas/models.py::FeatureState`, `worktree/manager.py`, `executor/approval.py`, `verify/runner.py`; [ADR-001](../../adr/ADR-001-component-boundaries.md), [ADR-002](../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md), [ADR-004](../../adr/ADR-004-context-isolation-and-state.md). | `FeatureSession`/`StateStore` own invocation and state. `MinimalWorkflowOrchestrator` alone advances the workflow; required verification is an approved local check. The policy may only propose context operations. |
| Implemented / reuse | Fixed stage choices and current-task scope: `context/provider.py`, `workflow/context_lifecycle.py::WorkflowContextAdapter`, `app.py::create_orchestrator`, `config/models.py`; `tests/workflow/test_context_lifecycle.py`. | V1 is default. V2 already uses map-only PLAN (L0), anchored IMPLEMENT/FIX (L1), and on-demand symbol/range reads (L2). Its scoped closure, attributed blockers, caps and guarded replay already adapt delivery within a stage. Strict `v2` and `v2-with-v1-fallback` are distinct; the existing fallback is only for pre-dispatch IMPLEMENT `no_relevant_source`. |
| Implemented / reuse | V2 evidence and fit: `src/lean_weave/{code_index,repository_map,context_cache}/`, `context/{retriever,packer,packing_session,dependency_coverage,packing_gateway}.py`; `tests/context/test_packing_expansion.py`, `tests/retrieval_dependencies/`. | Exact spans, live revisions, explicit expansion receipt reproof, scope/budgets and typed uncertainty already exist. `ready`, a map row or an index/cache hit cannot replace complete mandatory proof. No extra cache or proof engine. |
| Implemented / reuse | Provider and usage: `providers/deepseek.py`, `metrics/{jsonl,analytics}.py`, `workflow/stats.py`, [ADR-003](../../adr/ADR-003-llm-provider-deepseek.md), [V7-01](../v7-01-economic-baseline/index.md). | V7-01 reconciled 8/8 expected scripted outcomes, 18 sends and 252 scripted tokens. Billed cost, matched real cohort and break-even remain unavailable. |
| Implemented / reuse | Client authority: `integration/service.py::FeatureService`, optional `adapters/mcp/`, `tests/integration/test_cli_parity.py`, `tests/adapters/mcp/test_parity.py`; [ADR-005](../../adr/ADR-005-optional-external-client-protocol-adapters.md). | Completed [V3-02](../v3-02-integration-api/index.md), [V3-03](../v3-03-mcp-server/index.md), [V3-04](../v3-04-opencode-integration/index.md), [V3-05](../v3-05-pycharm-integration/index.md), [V3-06](../v3-06-client-security/index.md), [V3-07](../v3-07-e2e-validation/index.md) establish session delegation, optional OpenCode/Air surfaces, scope and parity. Real Air was unverified. No client supplies a policy or confers human approval; no added SDK contract. |
| Implemented / explicit only | V5 `knowledge/{projection,extraction,store}.py`; [V5-04](../v5-04-knowledge-retrieval/index.md), [V5-07](../v5-07-e2e-validation/index.md). | Extraction and reproof already provide local evidence. Observation-store rollout and joined retrieval did not pass their value gates. No knowledge integration, persistence, or inferred authority is needed. |
| Implemented / explicit only | V6 `context/stage_package.py::compile_stage_package`, `require_current_stage_package`; [V6-01](../v6-01-stage-context-compiler/index.md), [V6-02](../v6-02-artifact-memory/index.md), [V6-06](../v6-06-e2e-benchmark/index.md). | Strict scope and closure primitives are reusable; stage package native retention was NO-GO (~6% more estimated input in two scripted fixtures), and same-feature resume ownership is already native. A fallback pass cannot stand in for strict-V2 repair. |
| Implemented externally / out of scope here | OpenCode host context/session (`docs/opencode.md`), standalone OMP (`v4-02`, `v6-03` audits), manual Herdr/Lem (`docs/v4-execution-contracts.md`, `docs/lem.md`), AI Factory artifact/warmup (`.opencode/skills/aif-warmup/SKILL.md`, [V6-04](../v6-04-ai-factory-adapter/index.md)). | Existing host sessions, compaction and handoff overlap with managing context at the host layer. Those operations are neither native context authority nor matched task-cost evidence. No invocation or new integration is needed. |
| Missing / conditional | No general runtime rule selects between equivalent bounded context strategies based on task kind, exact dependency confidence, scoped prior failure and remaining budget. Whether a separate rule is useful is missing evidence. | Test the gap against native primitives and both fixed policies. If exact selectors, strict closure or a fixed setting suffice, close as already covered or audited NO-GO. |
| Out of scope | [Deferred V3-01 LangGraph](../v3-01-langgraph-orchestrator/index.md), new workflow/agent/store/optimizer, formal V2 release certification, hosted services and mandatory proprietary dependencies. | Preserve ADR-002, trusted authority, and existing formal release tooling. |

**Decision gate:** GO for the capability audit and offline comparisons. A test-local selector is conditional on a reproducible gap. **NO-GO for runtime code or activation at HEAD.** No shorter-prompt, scripted-token or local-probe result would by itself change that decision.

## Original Request

Plan ID: v7-02-adaptive-context-policies
Plan Title: Bounded Evidence-Based Context Policy Selection
Milestone: V7 — Evidence-Driven Optimization
Dependencies: v7-01-economic-baseline; V5/V6 retrieval/context APIs

## Goal

Choose from simple proven retrieval and context policies using recorded task and repository signals, without mutating source or acceptance gates.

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

### Single Ownership and Measurable Value

Every workflow and optimization capability must have one authoritative owner.

Before proposing new implementation, identify existing equivalent functionality in Lean Weave, V5 verified knowledge, external coding agents, and workflow tools.

Prefer reusing existing execution infrastructure over introducing new state machines, schedulers, stores, or agent loops.

A new mechanism is justified only when it addresses a demonstrated gap, preserves correctness and mandatory verification, and has a measurable benefit relative to its total implementation, runtime, and maintenance cost.

No change, reuse of existing functionality, or a documented NO-GO is a valid successful outcome.

Do not weaken acceptance criteria, remove required verification, or count shorter prompts as evidence of lower total task cost.

## Required work

1. Implement or assess deterministic selection among L0/L1/L2 bounded expansion based on dependency confidence, task type, previous failures and budget.
2. Preserve mandatory dependencies and scope; refuse or expand when confidence insufficient rather than omitting facts.
3. Use development data for tuning; protect held-aside internal cases from repeated optimization.
4. No automatic LLM policy training and no hidden provider calls.
5. Require improved verified success/cost over fixed policy before activation.

## Verification and acceptance

- Paired offline test fixtures for confidence, scope, budgets and dependency recall; rollout opt-in with instant revert.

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

- Testing: yes
- Logging: verbose
- Docs: yes — apply the documentation checkpoint. For an audit or test-only outcome record that there is no retained product behavior to document; route separately approved product documentation through `/aif-docs`.

## Roadmap Linkage

Milestone: "V7 - Evidence-Driven Optimization"

Rationale: The plan uses the completed V7-01 accounting audit and existing V5/V6 interfaces to test one context-policy choice against fixed controls. V7-01 completed its audit; it did not supply real economic evidence.

## Requirements Reconciliation

Authority: The Original Request sets scope and decision criteria; accepted ADRs and [project rules](../../RULES.md) govern ownership and permissions. Source at HEAD and existing tests establish behavior. Prior audits constrain evidence claims; the roadmap supplies linkage. In particular, the core config’s `v2` is strict, while the benchmark variant labeled `v2` selects `v2-with-v1-fallback`; record actual modes and fallbacks rather than equating the labels.

| Decision / supported combination | Source and contract | Verification evidence |
|---|---|---|
| Native V1 default; opt-in strict and fallback-capable V2 | ADR-002/004; `workflow/orchestrator.py` fallback path; `.ai-factory/RULES.md` | Default, strict refusal and narrow fallback tests in `tests/workflow/test_context_lifecycle.py`. No new runtime flag in this plan. |
| L0 only for a map-only task without source obligations; edits and repairs retain L1 anchors and closure | Original Request 1–2; `WorkflowContextAdapter.prepare_plan`, `prepare_tool_stage`; `ContextPacker._select` | Paired map and edit controls; full current dependency intervals for the admitted chain. |
| Known proof, typed relevant prior failure, or uncertain optional target within scope/budget | Original Request 1–2; `ContextPacker._apply_dependency_coverage`, `expand`, `prepare_expansion_delivery`; `WorkflowContextAdapter.prepare_tool_stage` | Check the native repair path before a reduced L1 study; require unpinned exact-root proof to skip an optional probe. Test unresolved closure, guard and receipt reproof, stale/denied inputs and hard limits. |
| Matched development vs one-use internal evaluation | Original Request 3–4; `tests/retrieval_dependencies/dev_eval.py`; V7-01 freeze | Hash-bound arms and tests, distinct case provenance, complete schedule, and an atomic claim before held-aside input reads. No external custody or certification required. |
| Verified success and whole-task economics before rollback-capable opt-in | Original Request 5; V7-01 accounting and break-even contracts; V6-01 value gate | Existing native workflow controls plus separate local experiment; real paired verified evidence/billing required to consider a future activation. |

## Architecture and Decisions

- Sole future product seam, if justified separately: `WorkflowContextAdapter`, with `ContextPacker` retaining scope, proof and fit. This plan has no production API changes; one conditional test file models the adaptive decision. A refused or incomplete mandatory proof never becomes dispatchable via reinterpretation, fallback, or a wider scan.
- Freeze both fixed policies before study and verify the candidate gap against native repair as well as a reduced strict pack. Use the lowest-attempt correctness-eligible fixed arm for the local screen, with a predeclared tie-break; preserve every failed, refused or missing arm. Probe cost, estimated wire size, scripted tokens, billed usage and verified task success are different evidence. Real economics remain `NOT EVALUATED` in this offline plan.
- **Planning-time verification:** Existing local pytest checks for packing/expansion, dependency development gates, workflow lifecycle/matrix, CLI/service parity and MCP parity passed (95 tests; existing V1 source-coverage notices). This is a baseline check at HEAD, not a V7-02 result, real benchmark, or release evaluation.
- Use an explicit bundle path with downstream consumers because there is no dedicated branch: `/aif-implement @.ai-factory/plans/v7-02-adaptive-context-policies`.

## Execution Evidence (2026-12-13)

Executed at HEAD `940ace5010594ebee3615be7e7dd9e8162d2bef4`, tree `ae7ac43893ba1575280e2540ee058beda27ea7b6` — the same admitted revision as planning. Evidence root is external and owner-only: `/tmp/opencode/lw-v702.kbfXMJ/`, created under `umask 077`. Sanitized receipts were copied to the durable owner-only store `~/.local/share/lean-weave/evidence/v7-02-adaptive-context-policies-20261213/` (directories `700`, files `600`). Raw fixtures and scratch trees are not committed or retained.

| Receipt | SHA-256 | Disposition |
|---|---|---|
| `admission.json` | `96255ba293aa3148cdf161c8f53b894fc20930c9cf7c61d893f613e4066b08c1` | `no_go` |
| `development.json` | `0e37b63e6104c7863ee8bf8fbdcb0a72d825a2b84c651ebc1c5369013398f1c2` | `verified_skip` |
| `internal-results.json` | `0acddff6ec7b059713d8aaf3cd9e5331ac0f7327cfcdc0f760964c89fd054127` | `not_evaluated` |
| `disposition.json` | `23e6bbeb15472107b67d493e8bf2d5e2110ee6ae151a8752ef3ba5151974eee5` | `plan_verification=pass`, `runtime_disposition=no_go` |

- **Frozen comparator:** native L0 map-only planning, native L1 implementation, attributed-path-only L1 retry, and explicit model-requested L2. `fixed_explicit` tries `none`, `mandatory_or_explicit` and `scheduled_optional` probes; `fixed_required` tries only `mandatory_or_explicit`. Core `v2` is strict while the benchmark variant labeled `v2` selects `v2-with-v1-fallback`; V1 stays default and unchanged. The `required_only=True` projection is not an eligible arm: it is reachable only through the unwired `context/stage_package.py`, and it refused or lost mandatory recall on 4 of 7 development cases.
- **Observed differences:** native L1 already delivers ranked optional units (the two-hop leaf beyond `max_depth=1` arrived with 4/4 must-cover); an L2 probe on an already-covered root returns `no_change` without repeating source, and the workflow never schedules optional probes; native retry restricts reads to attributed paths with an out-of-scope dependency read denied; an exact `SymbolSelector(occurrence=1)` delivered the nested helper. Remaining extra emissions are scorer-labelled ranking false positives with no admissible selector signal.
- **Result:** no matched case leaves a plausible advantage over both fixed arms while preserving mandatory proof. The candidate was not admitted, so no `tests/retrieval_dependencies/test_adaptive_policy.py` was created and no held-aside cohort was claimed.
- **Controls:** 56 passed (Task 1 admission suite), 36 passed (Task 2 gates), 44 passed (Task 4 lifecycle, expansion, CLI and MCP parity). Task 1 wall 4.107 s / CPU 3.726 s; admission replay wall 0.946 s / CPU 0.927 s; Task 4 wall 59.448 s / CPU 54.526 s. Zero provider calls, tokens or charges; `DEEPSEEK_API_KEY` unset.
- **Diff:** the executed plan produced no source, test, config or release-tooling changes; immediately after implementation only this plan directory was untracked. A follow-up V7 status note in `.ai-factory/ROADMAP.md` was added at the user's explicit request after verification.
- **Documentation:** audit/test-only outcome; there is no retained product behavior to document.

## Phase Index

1. [Phase 1: Capability and evidence admission](phase-01-capability-and-admission.md) — Task 1
2. [Phase 2: Paired development policy](phase-02-development-policy.md) — Task 2
3. [Phase 3: Frozen internal comparison](phase-03-frozen-internal-evidence.md) — Task 3
4. [Phase 4: Value decision and rollback contract](phase-04-value-and-rollout.md) — Task 4

## Cross-Phase Dependencies

- Task 2 uses Task 1’s fixed-policy comparison and verified gap or records why the pilot was skipped.
- Task 3 needs Tasks 1–2 and frozen, uncontaminated internal cases. Without them, record what was unavailable and do not score.
- Task 4 uses the dispositions from Tasks 1–3, including eligible skips, to close verification independently of economics or release.

## Tasks

### Phase 1: Capability and evidence admission
- [x] Task 1: Confirm overlap and freeze fixed comparator ([details](phase-01-capability-and-admission.md#task-1-confirm-overlap-and-freeze-fixed-comparator))

### Phase 2: Paired development policy
- [x] Task 2: Exercise conservative selection against fixed policy ([details](phase-02-development-policy.md#task-2-exercise-conservative-selection-against-fixed-policy)) (depends on 1) — verified skip (admission `no_go`)

### Phase 3: Frozen internal comparison
- [x] Task 3: Freeze and score a single internal cohort ([details](phase-03-frozen-internal-evidence.md#task-3-freeze-and-score-a-single-internal-cohort)) (depends on 1, 2) — `not_evaluated`, no cohort claimed

### Phase 4: Value decision and rollback contract
- [x] Task 4: Apply value gate and close disposition ([details](phase-04-value-and-rollout.md#task-4-apply-value-gate-and-close-disposition)) (depends on 1, 2, 3)

## Definition of Done

- Owner and overlap decisions are reproducible at the admitted source revision. Every applicable control passes, or failures/unavailable inputs are recorded without changing the acceptance gate.
- A candidate, if admitted, has matched evidence for confidence, mandatory recall, scope, budgets and refusal. It remains test-only; the study is disabled by default and reversible immediately.
- Plan-task verification, actual benchmark evidence and external-release certification are reported separately. A verified audit with reuse or runtime NO-GO is a successful outcome. Failed mandatory controls or an incomplete admitted run remain failed or blocked.
