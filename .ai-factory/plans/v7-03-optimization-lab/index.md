<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Isolated Bounded Policy Experiment Runner

Mode: ultra  
Plan ID: `v7-03-optimization-lab`  
Branch: `main` (existing; use the explicit plan path with AI Factory consumers)  
Created: 2026-12-13  
Status: **Executed 2026-12-13. Plan verification PASS; no candidate admitted (`no_go`); experiment NOT EVALUATED (verified skip); runtime NO-GO; real economics NOT EVALUATED.**

## Capability Inventory and Overlap Map

Inspected current HEAD `1cebcafd0dcda07ffb972d1a927e95cc235922b4`, tree `73b8c8c860053742245e8ab8cb8cb7b0d22741d3`. The executable audit began at `940ace5010594ebee3615be7e7dd9e8162d2bef4`; the subsequent commit changed only the V7-02 plan and roadmap. Implementation findings come from committed source, accepted ADRs, and tests read during planning. No candidate run was made.

| Disposition | Capability and owner | Overlap or gap |
|---|---|---|
| Implemented / reuse | `workflow/session.py::FeatureSession`, `workflow/orchestrator.py::MinimalWorkflowOrchestrator`, `schemas/models.py::FeatureState`, `contracts/state_store.py::StateStore`, `workflow/state.py::JsonCheckpointStore`, `worktree/manager.py`, `executor/approval.py`, `verify/runner.py`; [ADR-001](../../adr/ADR-001-component-boundaries.md), [ADR-002](../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md), [ADR-004](../../adr/ADR-004-context-isolation-and-state.md). | Native worktree isolation, approval, verification, recovery, and lifecycle already exist. The benchmark drives `FeatureSession` in fixture worktrees; no second executor or checkpoint store. `tests/workflow/test_feature_e2e.py` and `tests/workflow/test_budget.py` cover the native path. |
| Implemented / reuse | `config/models.py`, `workflow/context_lifecycle.py::WorkflowContextAdapter`, `context/{retriever,packer,dependency_coverage,packing_gateway}.py`, `code_index/`, `context_cache/`; `tests/workflow/test_context_lifecycle.py`, `tests/retrieval_dependencies/test_dev_eval.py`. | V1 defaults, strict V2, fallback-capable V2 and dependency/anchor gates already have owners. The benchmark `v2` maps to `v2-with-v1-fallback`. Do not treat that label as proof of strict V2 delivery. |
| Implemented / reuse | `integration/service.py::FeatureService`, optional `adapters/mcp/`; [ADR-005](../../adr/ADR-005-optional-external-client-protocol-adapters.md). Completed [V3-02](../v3-02-integration-api/index.md), [V3-03](../v3-03-mcp-server/index.md), [V3-04](../v3-04-opencode-integration/index.md), [V3-05](../v3-05-pycharm-integration/index.md), [V3-06](../v3-06-client-security/index.md), [V3-07](../v3-07-e2e-validation/index.md); `tests/integration/test_cli_parity.py`, `tests/adapters/mcp/test_parity.py`. | Clients delegate to the same native workflow with scoped grants; do not add a lab service/API or client integration. Real Air was unverified. Client timeout/EOF and authorization are distinct from native stop. |
| Implemented / reuse; conditional | `benchmark/{models,runner,offline,fixtures,conditions,results,compare}.py`; `tests/benchmarks/test_workflow_matrix.py` and `test_regressions.py`. | Pinned fixture/oracle execution, named modes, schedule and regression reporting exist. Arbitrary config admission, a pre-dispatch freeze binding all lab inputs, strict logical-slot reconciliation, and an aggregate offline deadline are not bundled by the runner. An isolated operator procedure can cover the existing selectors; no demand justifies productizing it at HEAD. |
| Implemented / reuse | `providers/deepseek.py`, `metrics/{jsonl,analytics}.py`, `workflow/stats.py`; [ADR-003](../../adr/ADR-003-llm-provider-deepseek.md), [V7-01](../v7-01-economic-baseline/index.md). | Native journal and scripted transport support attempt reconciliation. V7-01: 8/8 expected scripted outcomes, 18 sends, 252 scripted tokens. No matched real cohort, actual billing, or break-even. |
| Implemented / reuse as an authority contract | [V4-01](../v4-01-execution-contracts/index.md), `docs/v4-execution-contracts.md` §§2, 4–5; [V4-03](../v4-03-recovery-concurrency/index.md) and [V4-04](../v4-04-human-control/index.md). | V4-01's backend types are conceptual. Native identity, approved effects, uncertain-outcome/no-replay behavior and journal semantics are reusable; V4 did not ship a task runner, aggregate deadline or secondary execution API. |
| Implemented / explicit only or externally owned | `knowledge/{projection,extraction,store}.py`, [V5-07](../v5-07-e2e-validation/index.md); `docs/opencode.md`, [V4-06](../v4-06-orchestration-evaluation/index.md), [V6-04](../v6-04-ai-factory-adapter/index.md), [V6-05](../v6-05-batch-workflows/index.md). | V5 already reproofs source-backed facts; its store is not a task verifier or rollout baseline. OpenCode/Air and standalone OMP/Herdr own their own host sessions; AI Factory owns plans/checkpoints. None supplies matched native accounting or trusted lab authority. No managed external backend or extra store is needed. |
| Missing evidence / conditional | [V7-02](../v7-02-adaptive-context-policies/index.md) admission and current benchmark entry points. | V7-02 found no safe selector gap over native behavior; its local comparison was skipped. No repeatable funded hypothesis, scoped real economic baseline or demonstrated need for a new candidate registry/optimizer. Modern live preflight exists (`benchmark/live.py`, `cli/commands/benchmark.py`), but does not provide the complete immutable lab binding/billing evidence; no paid dispatch is admitted. |
| Out of scope | Deferred [V3-01 LangGraph](../v3-01-langgraph-orchestrator/index.md), standalone workflow service, autonomous worker/optimizer, new knowledge store, adapter APIs, hosting, and formal V2 release certification tooling (`benchmarks/release_evidence.py`, `docs/v2-release-evidence.md`). | Preserve approved boundaries and existing formal release tooling. Internal engineering evidence is a separate lane. |

Paths in the inventory beginning at package modules are relative to `src/lean_weave/`.

**Decision gate:** GO for the Anti-Fluff audit and a documented reuse/no-run procedure; **NO-GO for new runtime, paid calls, or candidate dispatch at HEAD**. If a future candidate clears intake, reuse the current runner within the frozen offline envelope. A candidate outside that envelope needs its own approved gap and small-spend case before any change. The existence of a roadmap item does not authorize execution.

## Original Request

Plan ID: v7-03-optimization-lab
Plan Title: Isolated Bounded Policy Experiment Runner
Milestone: V7 — Evidence-Driven Optimization
Dependencies: v7-01-economic-baseline; v7-02-adaptive-context-policies

## Goal

Provide a low-overhead optional offline experiment harness that evaluates config candidates without touching production state.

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

1. Reuse existing benchmark runner and V4 execution contracts; avoid a second workflow service.
2. Define candidate/config digests, frozen tasks, reproducible artifact binding, a fixed total experiment budget and stop rules.
3. Allow opt-in paid provider trials only when explicitly authorized; default deterministic offline.
4. Keep experiment data isolated from currently used knowledge/retrieval index and do not automatically promote any candidate.
5. Report failed, inconclusive and regression outcomes with comparable baselines.

6. Add an Anti-Fluff candidate-intake gate. Reject or park an optimization hypothesis unless it names a repeatable observed bottleneck, measured baseline, single responsible owner, non-duplicative mechanism, expected benefit, fixed and maintenance costs, protected quality gates, bounded experiment budget, and rollback path.
7. Do not run an experiment or generate new infrastructure just to fill a roadmap task; NO-GO/NO CHANGE is a successful auditable decision.

## Verification and acceptance

- Tamper/readiness tests, reproducibility, budget enforcement and no production mutation until explicit approval.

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
- Docs: yes — record the documentation checkpoint; an audit with no retained product behavior requires no product docs edit.

## Roadmap Linkage

Milestone: "V7 - Evidence-Driven Optimization"

Rationale: V7's baseline and adaptive-policy audits feed admission of later evidence-driven changes. Neither dependency establishes the benefit of a new runner.

## Requirements Reconciliation

Authority: The Original Request sets work and success criteria; accepted ADRs and [project rules](../../RULES.md) govern permissions, ownership and defaults. Source/tests at HEAD establish actual behavior. V4 boundaries and V7 audit dispositions limit claims; the roadmap supplies linkage only.

| Decision / supported combination | Source and contract | Verification evidence |
|---|---|---|
| Candidate absent, redundant, insufficiently evidenced, or violates a protected requirement | Original Request 6–7; V7-01 and V7-02 outcomes; ADR-002/005 | Phase 1 checks prior evidence and owner; no dispatch claim, candidate results or new runtime. |
| Admitted named candidate versus an existing paired control, offline only | Original Request 1–4; `benchmark/runner.py::run_matrix`; `benchmark/compare.py::_axis_pair`; V4-01/V4-04 | Phase 2 dry-checks `strategy` compatibility and the exact permitted config difference, then binds fixtures, scope proofs and caps. Only the claimed screen may launch benchmark arms. |
| Drift, incomplete collection, or regression | Original Request 2, 5; benchmark comparator and workspace-evidence limitations; V7-01 coverage | Fail before dispatch on an invalid freeze. After claim bind each pair's intent and result, preserve all slots, and distinguish missing scope evidence or a failed baseline from a confirmed candidate regression. |
| Paid trial proposed or credentials present | Original Request 3; `benchmark/live.py::validate_live_request`; ADR-003 | Refuse in this plan. Separately authorized CLI admission and immutable whole-run binding/settlement must be feasible before a later paid plan; credentials alone are never sufficient. |
| Retained product behavior or external release requested | Original Request exclusions, ADR-002/004/005 and `docs/v2-release-evidence.md` | No automatic promotion, live state mutation, lab-to-release conversion, or change to V1 defaults or proof gates. Separate approved activation, if ever justified. |

## Architecture and Decisions

- Only the plan bundle is written during planning. Phase procedures use the existing offline benchmark and V4 ownership/stop/accounting rules. No machine-readable input schema, artifact recorder or supervisor becomes a product interface under this plan.
- Current execution lane is read-only eligibility/readiness audit and disposition. There is no requirement to rerun prior benchmark controls without an admitted candidate. A conditional future run requires one measured hypothesis supported by named installed variants and one exact allowed change.
- The existing `strategy` comparator accepts derived context-digest changes that the narrower `map`, `budget` and `cache` axes reject at HEAD. Admission still requires one exact protected-config diff and affirmative evidence for the frozen quality gates. When the runner cannot furnish required evidence and no existing read-only observation can do so, park the run without adding machinery. Internal scripted/local evidence, plan execution verification, real provider economics and external certification have separate outcomes.
- Downstream consumers should use `@.ai-factory/plans/v7-03-optimization-lab/index.md` explicitly because this bundle has no dedicated branch.

## Execution Evidence (2026-12-13)

Executed at HEAD `1cebcafd0dcda07ffb972d1a927e95cc235922b4`, tree `73b8c8c860053742245e8ab8cb8cb7b0d22741d3` — the same revision named in the capability inventory. The pre-execution working tree contained only this plan bundle as untracked files; no source, test, config, ADR or release-tooling bytes changed, and no `$EVIDENCE` directory was created because non-admission is recorded in this index only.

Input provenance (tracked and unchanged at HEAD):

| Input | SHA-256 | Evidence class |
|---|---|---|
| `.ai-factory/plans/v7-01-economic-baseline/index.md` | `5565ef3d57dfed3b81b45361827e4eab07edb01e3e9b5175fc5b5f04e0c10ba9` | Prior offline audit: 8/8 scripted outcomes, 18 sends, 252 scripted tokens; matched real cohort, billing and break-even unavailable. |
| `.ai-factory/plans/v7-02-adaptive-context-policies/index.md` | `64e1a370ee3734bd298929916f627e6545393299140dc857af36d85e33e0657c` | Executed closeout: plan verification PASS, local screen NOT EVALUATED (verified skip), runtime NO-GO, real economics NOT EVALUATED. |
| `.ai-factory/RULES.md` | `e7865ec78844d923069e5bf73e5dd1b4f303fc0fc4fd4595a7b720921d3bb337` | Binding ownership, default and permission rules. |

### Task 1 — intake disposition: `no_go`

- Submitted candidates: none. No record names a repeatable bottleneck with two same-scope observations, a measured baseline with hashes and sample count, one accountable owner and mechanism, an exact existing variant plus one effective config leaf, a falsifiable benefit threshold, fixed/recurring cost estimates, protected quality gates, a bounded budget and a rollback owner.
- Decision checks: missing maintenance cost → `parked`; proposed approval/check removal or budget bypass → `rejected`; verified unchanged fixed behavior meeting the need → `already_covered`. These are decision checks, not measurements.
- V7-02's adaptive selector stays excluded by its own disposition; the V7-01 control matrix remains prior scripted evidence, not a candidate or economic baseline. No synthetic input was used to manufacture an admitted hypothesis.
- Result: no candidate digest, `admission.json`, dispatch or experiment result exists. The lane closed as the plan's `no_go` disposition.

### Task 2 — readiness: `verified_skip`

Existing artifacts were inspected read-only; no benchmark fixture workflow was dispatched and no run claim, intent, batch or receipt was minted.

| Control | Observation |
|---|---|
| `src/lean_weave/benchmark/fixtures/manifests/bug_fix.json` | SHA-256 `ba0f0ea88114fb9d69449c2f01422e75c0eb93e6dd7b37c0e718e14f616b2025`; expected success with `assert_add`. |
| `src/lean_weave/benchmark/fixtures/manifests/verify_then_repair.json` | SHA-256 `ae9f60739604217a2b03ed59395dd69a942a738e038818f73b42801576579194`; success after a blocking retry. |
| `src/lean_weave/benchmark/fixtures/manifests/insufficient_context.json` | SHA-256 `0c538a556c6f93ba030f56a165444c34afd4c91d66adc7eade54383d79c5ea87`; invalid-plan refusal with unchanged paths and no widened access. |
| `src/lean_weave/benchmark/fixtures/manifests/budget_exhaustion.json` | SHA-256 `4aaf8416205bdb0b156248c0d9de5b1ab6eb26c90abfb4e7262a1f5918fc8652`; one-unit feature/task budget, unchanged on stop. |
| `src/lean_weave/benchmark/fixtures/oracles/assert_add.py` | SHA-256 `cfec4dd1d660492b0502709782ada82b3782fa9d0c1b220538f103d016280ae1`. |
| `src/lean_weave/benchmark/models.py::WORKFLOW_VARIANTS` | The named variants `v2-map-off` (`context.packing.map_tokens=0`), `v2-tight` (`context.packing.source_tokens=512`) and `v2-cache-cold` (`context.cache.enabled=true`) exist; `v2` selects `v2-with-v1-fallback`. |
| `src/lean_weave/benchmark/compare.py::_axis_pair` | The `strategy` axis accepts a derived `context_digest` change while `map`, `budget` and `cache` reject it; Phase 2's separate exact-leaf check remains mandatory. |
| `src/lean_weave/benchmark/runner.py` | `_changed_paths` returns `[]` on Git failure and `_negative_matches` does not inspect changed paths for `budget_exhaustion`; only affirmative scope observation would be acceptable evidence. |
| `src/lean_weave/verify/process.py` | Verification starts a new process session; a matrix-level timeout alone cannot prove descendant teardown. |

Tamper/readiness walk with fictitious metadata, no dispatch: changed config SHA, oracle/fixture hash, source/test digest, pair order, repeat count, protected leaf, artifact size and expected freeze digest each fail the freeze/schedule/exact-config comparison before claim; a missing isolation envelope, unproven namespace teardown, missing affirmative scope observation or a colliding claim refuses readiness. The freeze digest, exclusive `started`, per-pair intents and atomic batch/status contract remain unexercised because no candidate was admitted. No isolation primitive was added or claimed.

### Task 3 — disposition

| Field | Value |
|---|---|
| `admission_digest` / `candidate_digest` | none (`no_go`) |
| `experiment` | `not_evaluated` |
| `runtime` | `no_go` (no change) |
| `plan_verification` | `pass` |
| `real_economics` | `not_evaluated` |
| `external_release` | `out_of_scope` |
| `scheduled` / `matched` | 0 / 0 |
| `slots`, `batch_digests`, `comparison_axis` | empty / empty / `strategy` (declared only) |
| `reasons` | no admissible candidate; no dispatch, claim, intent or batch; V7-01 remains prior scripted control only |

Classification walk (fictitious metadata only): intended pair without a batch → `unknown`; never-intended pair after a verified stop → `not_started`; duplicate logical slot → `failed`; empty path list with a failed status observation → `unknown`; failed baseline control → `failed`, not candidate regression; passing baseline with a conclusive candidate failure → `regression`; two correct negative controls → zero positive tasks. No rows exist, so none of these outcomes is claimed as measured.

No protected setting, check, oracle, budget, dependency/anchor gate, V1 default or V2 opt-in was changed; no candidate was promoted; no production path, live state or shared cache was read or written. Plan execution, actual benchmark evidence and release certification stay separately labeled.

- **Documentation:** audit/no-run outcome; there is no retained product behavior, so no `/aif-docs` change (plan Docs setting recorded).
- **Rollback:** none required — no artifact, configuration or production path changed. A future admission, paid trial or runner enhancement needs new measured evidence and separate approval.

## Phase Index

1. [Phase 1: Candidate intake and ownership](phase-01-candidate-intake.md) — Task 1
2. [Phase 2: Frozen offline reuse](phase-02-frozen-offline-reuse.md) — Task 2
3. [Phase 3: Comparison and disposition](phase-03-comparison-and-disposition.md) — Task 3

## Cross-Phase Dependencies

- Task 2 depends on Task 1's intake disposition. No candidate or an unsuccessful intake goes to verified skip; admission and readiness are mandatory before dispatch.
- Task 3 depends on Tasks 1 and 2, including valid no-run dispositions. An invalid receipt or broken admitted run is not a verified skip.

## Tasks

### Phase 1: Candidate intake and ownership
- [x] Task 1: Apply the Anti-Fluff candidate gate ([details](phase-01-candidate-intake.md#task-1-apply-the-anti-fluff-candidate-gate)) — `no_go`, no candidate

### Phase 2: Frozen offline reuse
- [x] Task 2: Freeze and verify bounded offline reuse ([details](phase-02-frozen-offline-reuse.md#task-2-freeze-and-verify-bounded-offline-reuse)) (depends on 1) — `verified_skip`, no run

### Phase 3: Comparison and disposition
- [x] Task 3: Reconcile comparable outcomes and close disposition ([details](phase-03-comparison-and-disposition.md#task-3-reconcile-comparable-outcomes-and-close-disposition)) (depends on 1, 2) — `not_evaluated`, runtime `no_go`

## Definition of Done

- A traceable admission decision exists. Verified non-admission can complete the audit without new infrastructure, test changes, or any experiment.
- If separately eligible and run, the isolated experiment has a reproducible freeze, exact configuration/artifact/fixture binding, hard budget boundary, unchanged quality gates and full schedule accounting. Retain reasoned failed, inconclusive and regression outcomes.
- Verification of plan execution, actual benchmark evidence and external release certification are separately labeled. No plan checkbox, scripted success or opt-in credentials promote a candidate.
