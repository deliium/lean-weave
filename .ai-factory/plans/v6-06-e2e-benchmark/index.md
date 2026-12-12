<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Full Engineering Workflow Cost and Correctness Benchmark

Mode: ultra

Plan ID: `v6-06-e2e-benchmark`

Branch: `main` (existing; pass this bundle's explicit path to AI Factory consumers)

Created: 2026-12-12

Status: **Offline audit closeout complete (Tasks 1–4); runtime NO-GO; real cost NOT EVALUATED.**

## Capability Inventory and Overlap Map

Inspected clean starting HEAD `78b2ee9de1dcdfcb829131425af3ae2c9e7a4c5b`, tree `e2804f2381c0eae73abeb00273cf6a28737b604a`. Code, tests and accepted ADRs establish the following boundaries; roadmap status is milestone context.

| Disposition | Capability and authoritative owner | Overlap or gap |
|---|---|---|
| Implemented / reuse | Native execution: `src/lean_weave/workflow/{session,orchestrator,state}.py`, `schemas/models.py::FeatureState`, `worktree/manager.py`, `executor/approval.py`, `verify/runner.py`; [ADR-001](../../adr/ADR-001-component-boundaries.md), [ADR-002](../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md), [ADR-004](../../adr/ADR-004-context-isolation-and-state.md). | Existing deterministic verify, repair, single-feature recovery, approvals and effect isolation. No second execution infrastructure. |
| Implemented / reuse | Scoped optional client control: `src/lean_weave/integration/service.py::FeatureService` and `adapters/mcp/`; [ADR-005](../../adr/ADR-005-optional-external-client-protocol-adapters.md), [V3-02](../v3-02-integration-api/index.md), [V3-03](../v3-03-mcp-server/index.md), [V3-04](../v3-04-opencode-integration/index.md), [V3-06](../v3-06-client-security/index.md), [V3-07](../v3-07-e2e-validation/index.md). | Native feature execution only. OpenCode's scripted-host compatibility receipts do not establish a direct coding benchmark, real billing, or host-wide budget. [V3-05](../v3-05-pycharm-integration/index.md) documents Air; real Air remains unverified and optional. |
| Implemented / reuse | Context: `src/lean_weave/context/{provider,retriever,packer,dependency_coverage}.py`, `workflow/context_lifecycle.py`, `code_index/`, `repository_map/`, `context_cache/`. | V1 remains default; V2 is opt-in. Duplicate direct-client and WL lookup/indexing is a cost to measure when both occur. Installed benchmark `v2` is fallback-capable; strict mode is its own control. |
| Implemented / reuse | Native telemetry: `src/lean_weave/providers/deepseek.py`, `metrics/{jsonl,models,analytics}.py`, `workflow/stats.py`, `benchmark/{results,conditions,runner}.py`; [ADR-003](../../adr/ADR-003-llm-provider-deepseek.md). | Existing provider/journal/checkpoint own attempts, reservations and outcomes. The installed fixture runner proves scripted behavior, not real held-aside task cost or cross-client attempt attribution. |
| Implemented / explicit only | Verified knowledge: `src/lean_weave/knowledge/{projection,extraction,store}.py`. | Source-backed facts can be reproved; V5 records do not carry workflow authority or prove all import/use/test relationships. The V5 observation store remains opt-in and rollout NO-GO; no new knowledge maintenance capability is needed. |
| Conditional | **A** direct OpenCode or direct OMP; **B** same agent plus bounded WL context via explicit operator handoff. External agent owns its session and ordinary tools. | Local binaries present; OMP SHA-256 matched the historical 19.4.9 pin in [V4-02](../v4-02-omp-backend-adapter/index.md). Historical V3 OpenCode 2.4.6 acceptance was MCP compatibility only. No pinned direct A/B stratum on this HEAD has task-scoped effect/verification, complete attempt attribution and proven hard local cap/stop. No syntax or API-field assumption establishes those. |
| Conditional / unavailable at HEAD | **C** stage packages plus artifact memory; **D** enabled hybrid policy. | `context/stage_package.py` remains explicit and unwired; `FeatureSession` same-feature continuation is reusable but is not a C arm. Existing native hybrid-shaped recovery is a reference control, not a D policy. No supported activated C/D delivery. |
| Missing evidence | Matched held-aside full-workflow runs and complete whole-task cost across eligible A–D arms. | GO for the bounded protocol and offline verification. The gap is in measurement, not a demonstrated need for new runtime. No new runner, wrapper, ledger or scoring engine is proposed. |
| Out of scope / NO-GO | [V3-01 LangGraph](../v3-01-langgraph-orchestrator/index.md), managed OMP or Herdr, new ACP/MCP export paths, unattended cross-task automation, formal release certification. | Keep ADR-002 and optional transport boundaries. Existing formal V2 release tooling and archived holdouts are untouched. |

### Dependency Dispositions

- [V6-01](../v6-01-stage-context-compiler/index.md): prototype and tests reusable. Native package retention was rejected; the candidate used about 6% more estimated whole-task input in both scripted cases against the prior 15% reduction target. This is prior local evidence, not billed cost.
- [V6-02](../v6-02-artifact-memory/index.md): reuse same-feature structured recovery and request/plan admission. New cross-feature memory and OMP mirroring are NO-GO. Strict V2 repair refused before verification in the recorded independent-process lane; fallback repair cannot replace that result.
- [V6-03](../v6-03-session-lifecycle/index.md): native recovery and bounded parity already covered, no eligible persistent/fresh/hybrid receipt cohort. No runtime policy.
- [V6-04](../v6-04-ai-factory-adapter/index.md): audit only, no adapter or trusted invocation-bound native Verify handoff. AI Factory owns planning artifacts; a checkpoint checkbox does not attest to an executable effect.
- [V6-05](../v6-05-batch-workflows/index.md): audited NO-GO for runner, thin runtime adapter and unattended progression. The operator uses existing entry points for separately admitted individual cells.

**Decision before runtime work:** GO for offline evidence and an internal disposition. NO-GO for runtime changes, activating C/D, or dispatching a live A/B trial on current evidence. A future matched live observation must separately satisfy authorization, containment, stop, local-cap and complete usage/verification prerequisites. Their absence does not block offline closeout.

## Original Request

Plan ID: v6-06-e2e-benchmark
Plan Title: Full Engineering Workflow Cost and Correctness Benchmark
Milestone: V6 — Workflow Context Optimization
Dependencies: v6-01 through v6-05 as applicable

## Goal

Compare direct agent coding against Lean Weave context, artifact reuse and stage adaptation across full engineering tasks.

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

1. Define frozen per-task acceptance criteria and identical repository snapshots, model/provider and budget envelopes.
2. Compare A: direct OMP/OpenCode; B: agent + WL context; C: stage packages + artifact memory; D: hybrid policy where enabled.
3. Record planning, implementation, continuation, verify, fix and retry tokens, cache hits, reasoning, subagents, wall-clock, repeated reads, success and failure.
4. Count all attempts and amortized optimization/maintenance overhead; do not double count overlapping token classes.
5. Use internal held-aside cases and state limitations honestly. Provider calls require explicit authorization and hard local cap if available.
6. Prohibit savings claims on only successfully cherry-picked prompts without showing overall success rates.

7. Include the marginal cost of orchestration/integration layers, duplicated retrieval and indexing, context reconstruction, knowledge maintenance, test selection and failed retries; identify owners of each cost.
8. Report a NO-GO if the added context or workflow machinery produces no verified gain; do not infer improvement from context-size reductions alone.

## Verification and acceptance

- Release decision internal-only: required quality and dependency gates pass; cost per successfully verified task measured or NOT EVALUATED; rollback strategy recorded.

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
- Docs: yes — use the required documentation checkpoint for retained behavior; record audit-only completion in this bundle.

## Roadmap Linkage

Milestone: "V6 - Workflow Context Optimization"

Rationale: Measures full-task cost and correctness of the V6 strategies where they are available while preserving the existing V6 audit decisions.

## Requirements Reconciliation

Authority: the explicit request governs scope and evidence claims; accepted ADRs and `.ai-factory/RULES.md` own architectural and effect authority. HEAD and pinned local evidence govern observed availability; the roadmap is linkage. V3 and V6 audit boundaries refine, rather than replace, those authorities. The older help-only CLI note in `.ai-factory/ARCHITECTURE.md` was stale relative to `workflow/session.py`, `cli/commands/feature.py` and the CLI parity tests; it was corrected after verification on 2026-12-13 (documentation only).

| Decision / supported combination | Source | Verification evidence |
|---|---|---|
| Native scripted V1 and V2-with-fallback; strict V2 tested separately | ADR-002/004; `benchmark/models.py`; V6-02/03 | Current `multi_file_feature` and `verify_then_repair` fixtures; strict pre-verify repair refusal and uncertain-effect no-replay check. |
| Direct A vs WL-assisted B within one unchanged client/provider envelope | Original Request 1–2, 5; ADR-005, V3-04/07; `cli/commands/context.py::_packed_payload` | Preflight, approval bound to the freeze, initial tree, cap and stable-tree oracle receipts. B additionally requires exact, current anchor/dependency delivery; `ready` alone is insufficient. |
| C vs eligible simpler arms, D vs eligible simpler arms | Original Request 2, 8; V6-01/02/03/04/05 | Package/continuation proofs and enabled hybrid transition required; otherwise unavailable, without replacement by scripted proxy. |
| Complete, partial, absent or nonbillable/scripted usage | Original Request 3–7; ADR-003; `docs/benchmarks.md`; `benchmark/results.py::project_attempt_evidence` | Distinct started cells, observed sends, unsent reservations and unresolved attempts; reconcile charges and price observed non-provider work under frozen allocation horizons. |
| Unchanged required correctness, dependency closure and acceptance | Original Request, ADR-004, `.ai-factory/RULES.md`, `tests/retrieval_dependencies/` | Protected oracle and invocation-bound verdict; full request, current anchors and the unmodified development gate; unsupported lane makes no release claim. |
| Internal readiness separate from live cost and external release | Original Request 5–8; `docs/v2-release-evidence.md` | Separate verdicts, real-cost prerequisites, redacted limitations and rollback. No formal-release tooling invocation is needed. |

## Architecture and Decisions

- Preserve existing product entry points, config, dependencies, checks, journals and workflows. This bundle proposes evidence collection with existing APIs and tools; tables are disposable projections, owned by the benchmark operator.
- In a later execution session, prepare a private unique path with `umask 077` and `export EVIDENCE="$(mktemp -d /tmp/opencode/lw-v606.XXXXXX)"`; require success before using it. Use the existing `.venv` without syncing or installing. Offline controls use scripted transport and no real credentials or external client. Neither unset keys nor pytest flags alone prove external host isolation.
- Proposed internal decision policy: two repeats of six held-aside tasks per admitted client, every outcome accounted for, with a ≥15% full-cost reduction versus the cheapest eligible simpler baseline plus correctness and wall-clock gates. Phase 4 defines the calculation and sensitivity. This is a new benchmark policy to review before freeze; it does not replace any existing policy.
- Current blockers for real evidence: no authorized/enforceably capped and fully attributable external pair, no eligible C/D path and no sealed held-aside cohort. Phase 1–2 give deterministic `UNAVAILABLE`/blocked outcomes; no runtime or budget workaround. Offline verification is ready with the existing tools.
- Planning-time source checks: **67 tests passed** on the inspected code across stage packages, native context lifecycle, retrieval dependency development gates, CLI/service parity, benchmark results and dependency policy. Pytest reported old scratch cleanup warnings without test failures. These are planning-time regressions only; no A–D tasks, provider cost or certification were evaluated.
- Refinement on 2026-12-13 at the same HEAD: the existing Phase 3 CLI command produced **8 of 8 correct scripted control rows**. Authorization now follows the immutable freeze; required delivery and final scoring, dispatch accounting, and amortization are explicit. The four task IDs and dependencies are unchanged.

## Task 1 Evidence: Arm admission

Audit date: 2026-12-13. Read-only inspection at commit `78b2ee9de1dcdfcb829131425af3ae2c9e7a4c5b`, tree `e2804f2381c0eae73abeb00273cf6a28737b604a`; `uv.lock` SHA-256 `b27e0f509afce66500f00669b9cfdc77ec7085aee96310c1e2782e01caefb9cb`. No agent, client service, provider call, package install or user-config change was made.

| Client identity | Arm | Entry point / owner | Observed capability | Disposition | Reason |
|---|---|---|---|---|---|
| OpenCode v2.5.1 (`sha256:68a16c6e…9e025b`) | A direct | `opencode run`; client owns edits/provider calls, operator owns checks | No token, cost, request, output or deadline cap in `run --help`; `stats --cost --json` is post-hoc | **UNAVAILABLE** | `hard_local_cap_absent` |
| OpenCode v2.5.1 | B WL context | `opencode run` plus bounded WL pack result | Pack surface exists; client delivery acceptance not demonstrated; cap absent | **UNAVAILABLE** | `hard_local_cap_absent`; `delivery_unproven` |
| OMP 19.4.9 (`sha256:c75620e4…cb5c156`) | A direct | `omp -p`; client owns edits/provider calls, operator owns checks | `--max-cost` permits in-flight overshoot; no max-output or request bound; descendant/retry inclusion unproven | **UNAVAILABLE** | `cap_envelope_incomplete` |
| OMP 19.4.9 | B WL context | `omp -p` plus bounded WL pack result | Same cap gap; delivery acceptance not demonstrated | **UNAVAILABLE** | `cap_envelope_incomplete`; `delivery_unproven` |
| Native / none | C stage packages + artifact memory | `context/stage_package.py`; `FeatureSession` continuation | Explicit local compiler remains unwired; no combined revision-reproved delivery with attributable usage | **UNAVAILABLE** | `explicit_api_unwired`; `no_combined_delivery` |
| Native / none | D hybrid policy | Would require enabled approved hybrid transition | `workflow_mode` defaults to `v1`; dependency coverage defaults disabled; no hybrid policy found | **UNAVAILABLE** | `no_enabled_hybrid_policy` |

No client qualified for a live stratum, so no cell is dispatchable. The denied-target test confirmed `ready` can coexist with `coverage_complete is False`; a B candidate would have to refuse that input. The Phase 1 no-network suite passed **60 tests in 0.94 s**; the two denied/unclassified dependency-control tests passed in 0.45 s. External evidence is retained under a private operator path; only digests and safe identifiers are recorded here. No product, test, governance or release path changed.

## Task 2 Evidence: Blocked freeze

Audit date: 2026-12-13. Outcome: **`NO_FROZEN_COHORT`**. No `freeze.json`, digest sidecar, authorization, `context.yaml`, case directory or schedule exists; no simulated result was recorded.

The required cohort is six fresh internal held-aside cases (two multi-file features, two bug-fix/repair cases, one behavior-preserving refactor, one test-generation case with an ineffective-test control), each with frozen requests, edit bounds, fixed check argv, protected paths, dependency/anchor criteria and separate private oracles. It was not authored because:

- Task 1 admitted no client stratum; OpenCode A/B, OMP A/B, C and D are all `UNAVAILABLE`, so the reversed per-stratum schedule has no eligible cell.
- No operator-approved numeric request/token/output/descendant/retry/deadline/spend envelope or written authorization keyed to a freeze digest was supplied.
- No operator-supplied task set, snapshots, protected-path list or independent oracle review was available; the same session cannot tune and seal the cohort.
- No B delivery path or `context.yaml` was frozen, and C/D have no eligible envelope.

Packaged `multi_file_feature` and `verify_then_repair` remain known offline smoke controls only. `tests/benchmarks/test_fixtures.py` and `tests/retrieval_dependencies/test_dev_eval.py` passed **41 tests in 1.88 s**. Reversed-schedule, changed-request, differing-limit, private-oracle-access and wrong-freeze authorization checks are recorded as **unrun**, not passed. No source, user configuration or product state changed.

## Task 3 Evidence: Offline collection

Date: 2026-12-13. Evidence class: **offline scripted fixture controls**; **zero live dispatch**, no provider billing and no A–D arm. The installed workflow benchmark produced **8 schedule entries and 8 rows** with exact `(case_id, variant, repetition)` coverage, no duplicates/missing/extra, `evidence_source=offline_scripted`, `incomplete=false`, and every row `correct=true`, `oracle_ok=true`, `status=success`. Each row sent 5 requests at 8 input / 6 output / 14 total (aggregate 40/30/70); v2 rows requested `v2-with-v1-fallback`, not strict v2.

All four `verify_then_repair` rows show `verify failed (blocking) → retry → verify pass`; `workflow_retries=1`. The separate independent-process strict-V2 case refuses with `context_insufficient` after plan+implement, zero verification and unchanged unresolved charge; the cross-process crash case resumes as `unresolved_effect` with zero sends, unchanged bytes and no replay. The focused suite passed **70 tests in 32.80 s**; targeted crash/parity checks passed **5 tests in 22.75 s**.

Dry checks now cover the requested cases: `drycheck.py` shows a reserved-but-unsent attempt projects as `dispatch=unknown` with `logical_calls=0` and no token total (not a send), and repeated projection of one settled send stays at total 15 with cache-hit 2 / reasoning 3 as subsets. Unresolved reservations and startup refusals are covered by the existing tests. Duplicate source-event ingestion is not separately exercised (no fixture at HEAD); the projection-level duplicate check is the available evidence. External `cells.tsv` (8 rows), `attempts.tsv` (40 rows), `cost-items.tsv` (3 rows) and `drycheck.py` retain the evidence; `billed_usd` is `NA`. No product, test, governance or release path changed.

## Task 4 Evidence: Decision

Date: 2026-12-13. The four bounded Task 4 suites passed **54 tests in 1.36 s**. Live coverage is empty: 0 scheduled, 0 started, 0 verified for every A–D arm because no freeze or authorization exists. The 8 offline scripted control cells are 8/8 started and verified, but they are not A–D and their 560 scripted tokens are not billed usage. Offline all-started wall time is p50 313 ms / max 350 ms (workflow p50 264 ms / max 300 ms); no provider attempt failed. `full_cost_per_verified` is **`NOT EVALUATED`**; live spend is unknown because nothing was dispatched, not a measured zero.

Two arithmetic controls behaved as required: (1) A $1.00 vs B $1.10 per verified with B at 1/2 vs 2/2 correctness fails parity, and withholding the failed B cost yields `NOT EVALUATED`; zero successes return `NA` (naive Decimal division raises `InvalidOperation`). (2) With a $4.00 candidate-only fixed pool and two cells per arm, B is $1.15 per verified at `H=10`, $1.55 at `H=5`, and $4.75 at the one-task sensitivity versus A at $1.00, failing the 15% gate at every horizon.

**Decisions:** runtime retention/readiness **NO-GO** (no measured benefit; absence of evidence, not a proof of impossibility); benchmark cost evidence **NOT EVALUATED**; internal readiness **NO CLAIM**; external certification **out of scope**; product documentation **none** (audit-only). Rollback needs no runtime action: V1 remains default, strict V2 refusals and opt-in fallback are unchanged, and no state or budget was migrated. Task 3's dry checks are now covered at projection level; duplicate source-event ingestion remains unexercised. Post-verification, the user requested the stale `ARCHITECTURE.md` CLI note be corrected; that documentation-only edit is outside the four audit tasks and changes no product behavior.

## Phase Index

1. [Phase 1: Establish arm admission and ownership](phase-01-admission.md) — Task 1
2. [Phase 2: Freeze tasks, acceptance and comparison envelopes](phase-02-freeze.md) — Task 2
3. [Phase 3: Collect matched evidence and reconcile attempts](phase-03-collection.md) — Task 3
4. [Phase 4: Apply cost, correctness and rollback gates](phase-04-decision.md) — Task 4

## Cross-Phase Dependencies

- Task 2 depends on Task 1's capability and ownership dispositions; approval can be bound only after the trial manifest is frozen.
- Task 3 depends on Task 1 and Task 2. Offline can proceed with unavailable arms or a blocked real freeze; live requires passing preflight and authorization for the exact frozen contrast.
- Task 4 requires the recorded dispositions of Tasks 1, 2 and 3, including any failures or unavailability.

## Tasks

### Phase 1: Arm admission
- [x] Task 1: Establish arm admission and ownership ([details](phase-01-admission.md#task-1-establish-arm-admission-and-ownership))

### Phase 2: Freeze
- [x] Task 2: Freeze tasks and comparison envelopes ([details](phase-02-freeze.md#task-2-freeze-tasks-and-comparison-envelopes)) (depends on 1)

### Phase 3: Collection
- [x] Task 3: Collect and reconcile workflow evidence ([details](phase-03-collection.md#task-3-collect-and-reconcile-workflow-evidence)) (depends on 1, 2)

### Phase 4: Decision
- [x] Task 4: Apply quality and total-cost gates ([details](phase-04-decision.md#task-4-apply-quality-and-total-cost-gates)) (depends on 1, 2, 3)

## Definition of Done

- Freeze or explicitly block the real cohort; account for each requested arm and every observed attempt with independent acceptance evidence for successes.
- Preserve verification and dependency/anchor gates, defaults, authorities and formal V2 release tooling. Record reusable offline evidence, rollback and one candid internal value decision.
- Report plan/protocol verification separately from actual comparable workflow benchmark cost (**MEASURED** or **NOT EVALUATED**) and external certification (out of scope). Finishing the audit does not require executing unavailable arms or retaining any new runtime.
