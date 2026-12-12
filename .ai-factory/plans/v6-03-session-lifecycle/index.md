<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Persistent vs Fresh vs Hybrid Session Policies

Mode: ultra  
Plan ID: `v6-03-session-lifecycle`  
Branch: `main` (current branch)  
Created: 2026-12-12  
Audited HEAD: `ecb5c20f8afec41381cbd0636c13c072ff9e05cc` (tree `1452b79c445aff2914b1559e870c662e79d8fabd`)  
Status: **Ready for the offline audit and matched native verification. Test-only evaluator conditional. Runtime change and managed OMP NO-GO on current evidence.**

## Capability Inventory and Overlap Map

| Classification | Capability and owner | Evidence and boundary |
|---|---|---|
| Implemented / reuse | Structured execution and same-feature recovery — Lean Weave | `src/lean_weave/schemas/models.py::FeatureState`, `workflow/state.py::JsonCheckpointStore`, `workflow/session.py::FeatureSession`, `workflow/orchestrator.py::MinimalWorkflowOrchestrator`, `worktree/manager.py::WorktreeManager`. These own durable state, route/lease, stage/effect guards, budget, and reconstruction. [ADR-001](../../adr/ADR-001-component-boundaries.md), [ADR-002](../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md), [ADR-004](../../adr/ADR-004-context-isolation-and-state.md); [V3-01 stays deferred](../v3-01-langgraph-orchestrator/index.md). |
| Implemented / reuse | Scoped feature control and independent checks — Lean Weave | `integration/service.py::FeatureService` owns scoped client access and delegates to the native session; `executor/approval.py` and `verify/runner.py::ApprovedChecksRunner` own trusted effect/check admission. `MinimalWorkflowOrchestrator._verify_stage` performs verification and publishes its own result. `tests/integration/test_cli_parity.py`, `tests/integration/test_control.py`, `tests/cli/test_feature_recovery_e2e.py` exercise the real paths. [V3-02](../v3-02-integration-api/index.md), [V3-03](../v3-03-mcp-server/index.md), [V3-04](../v3-04-opencode-integration/index.md), [V3-05](../v3-05-pycharm-integration/index.md), [V3-06](../v3-06-client-security/index.md), [V3-07](../v3-07-e2e-validation/index.md#execution-outcome) and [ADR-005](../../adr/ADR-005-optional-external-client-protocol-adapters.md) define the delivered scope. V3 overall historical verdict was `UNKNOWN`; real Air was unverified. |
| Implemented / reuse | Stage context and repository facts — native V1/V2/V5 | `context/provider.py`, `workflow/context_lifecycle.py::WorkflowContextAdapter`, `code_index/`, `context/retriever.py`, `context/packer.py`, `context/dependency_coverage.py`, `context_cache/` own live stage context, facts and proof. V1 remains default; strict V2 is opt-in. V5 `knowledge/{extraction,projection}.py::{extract_evidence,require_current}` provides explicit checked facts, not runtime continuation or verification. V5 observation-store rollout stays NO-GO. |
| Implemented / reuse | V6 dependencies | [V6-01](../v6-01-stage-context-compiler/index.md#execution-outcome) keeps `context/stage_package.py::{compile_stage_package,require_current_stage_package}` explicit and unwired; native retention NO-GO. [V6-02](../v6-02-artifact-memory/index.md#execution-evidence) tests same-feature re-entry in `tests/cli/test_feature_recovery_e2e.py`; no prior-feature importer or agent-history mirroring. V6-02 moved from staged on `71dc295` to committed on audited HEAD; the plan uses committed code, not the initially staged snapshot or a roadmap status. |
| Implemented / reuse | Spend, estimates and current model cache — provider and Lean Weave accounting | [ADR-003](../../adr/ADR-003-llm-provider-deepseek.md), `providers/deepseek.py`, `metrics/{models,jsonl,analytics}.py`, `workflow/stats.py` and `benchmark/{results,compare}.py`. DeepSeek controls prefix-cache hits; native attempt telemetry records observations and bookings. V2 cache is separate and does not hold model output. Existing benchmark axes compare context/config variations and have no lifecycle axis. |
| Implemented / reuse | Standalone host sessions and development workflow — external tools | [OpenCode](../../../docs/opencode.md) owns its own agent history and uses optional scoped MCP for Lean Weave control; other clients manage their own sessions. [Herdr](../v4-05-herdr-runtime-adapter/index.md) supervises terminals; [AI Factory warmup](../../../.opencode/skills/aif-warmup/SKILL.md) and planning/implementation skills own repository handoff and development progress. These are useful overlaps, with no feature-state, approval, check, or ledger authority. |
| Conditional / NO-GO for managed execution | Standalone OMP persistence/resume/fork, usage and compaction | [V4-02](../v4-02-omp-backend-adapter/index.md) and Phase 1 pin OMP 19.4.9; installed Linux x64 binary hash matched. `new_session` resets its conversation; resume restores saved history/model subject to admission; fork shares a selected history prefix. Neither session identity nor `--no-session` declares a provider cache hit/miss. Historical probes were idle; managed effects/active stop/budgets and complete task attribution are unproved. Only pre-existing, comparable approved observations can enter this plan. |
| Missing evidence / conditional test-only work | Whole-task lifecycle comparison | The committed V6-02 test compares same-host with replacement-host review resume; both reconstruct context. `BenchmarkMetricReport` / `ReportingSnapshot` supply parts of the evidence, but no inspected comparison has complete matched persistent/fresh/hybrid receipt coverage through verification. Audit reuse first. A small private evaluator is conditional on a useful comparison gap; missing real observations do not establish a missing product capability. |
| Out of scope | Duplicate owners and release changes | No worker, session manager, LLM router, store, vector/knowledge graph, optimizer, hosted service, adapter expansion, LangGraph, package installation, paid calls, mandatory agent/IDE, or modifications to formal V2 release tooling. |

**Decision at HEAD:** Reuse native structured recovery and deterministic verification. GO for the receipt audit and bounded native comparison. The current missing capability is measurement, not execution. NO-GO for runtime policy wiring or a savings claim unless a later approved plan has a reproduced unmet need and passes the paired evidence gate.

## Original Request

Plan ID: v6-03-session-lifecycle
Plan Title: Persistent vs Fresh vs Hybrid Session Policies
Milestone: V6 — Workflow Context Optimization
Dependencies: v6-01-stage-context-compiler; v6-02-artifact-memory; optional V4 OMP adapter

## Goal

Measure whether persisting, restarting or partially reconstructing agent sessions minimizes end-to-end cost while preserving independent verification.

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

1. Gather actual OMP cache/session semantics and provider token categories; avoid assuming fresh sessions are always cheaper.
2. Implement deterministic candidate policies or offline simulator from observed receipts, no LLM-based router by default.
3. Select session strategy by stage, state size, cache benefit, errors and completion constraints; no forced cache flush.
4. Do not allow implement and verify to silently share unverified conclusions.
5. Define fallback to V3 behavior and limited opt-in rollouts only after paired evidence.

## Verification and acceptance

- Compare strategies over same tasks, source and model; report full cost, success, retries and caching separately; no regressions in stage isolation.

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

- Testing: yes — bounded offline suites with existing fixtures and independent deterministic checks.
- Logging: verbose — structural DEBUG and fixed disposition codes; omit raw prompts, source, provider payloads, session handles and approvals.
- Docs: yes — documentation checkpoint at completion; a no-change closeout is recorded here. Product docs belong to any separately approved retained change.
- Dependencies: committed V6-01 and V6-02 evidence; optional V4 OMP receipts, never a required installed adapter.

## Roadmap Linkage

Milestone: "V6 — Workflow Context Optimization"  
Rationale: This audit tests whether session strategy adds measurable value beyond completed context compilation and structured recovery work; the milestone label implies no rollout.

## Requirements Reconciliation

Authority: The Original Request defines scope and evidence requirements. Accepted ADRs and `.ai-factory/RULES.md` bind compatibility and authority; the committed source/test paths establish current behavior. Plans and prior observations are evidence with their own version and bounds.

| Supported combination / decision | Source | Verification evidence |
|---|---|---|
| New feature and PLAN → clean native stage. Same authorized feature and clean review boundary → current continuation; only admitted strategy advice can vary. | ADR-002/004/005, `FeatureService`, `FeatureSession`, `JsonCheckpointStore`; Original Request items 2–3 | Matched same-host/replacement-host at one trusted review; exactly one PLAN and no duplication of effects. Fresh feature has no imported checkpoint or approval. |
| An active, owner-managed native loop or recoverable retry stays with that invocation. Uncertain effects, other unsettled work, stale approval, cancellation and terminal states cannot start a new invocation through policy advice. | `workflow/orchestrator.py::resume`, `workflow/lifecycle.py`; V4-03/04 | Cross-process fault resumes with no send or edit and retained charge. Exercise native retry vs unsettled external work separately; review/cancel/terminal controls stay authoritative. |
| IMPLEMENT result → independent VERIFY from current trusted check and source; attributable blocking diagnostics may drive existing RETRY. | ADR-004; `verify/runner.py`; Original Request item 4 | Verify broken then repaired bytes on the supported repair fixture, with zero VERIFY model sends and no inherited success. |
| Preserve trusted `v1`, strict `v2` or explicit `v2-with-v1-fallback`; use native fallback guards only. | V6-01, `workflow/context_lifecycle.py::fallback_allowed`, frozen dependency development test | `dev_auth` exact witnesses and negative admission; successful V1 repair, strict V2 repair refusal, and existing opt-in fallback recorded separately. |
| Candidate session supports a settled boundary with exact conditions and complete evidence → score whole-task cost per verified success against the cheapest eligible unchanged control, with matched V3 required. Missing coverage or unsafe policy → continue V3 when eligible, otherwise hold. | Original Request full-cost / decision gates; V6-02, DeepSeek semantics and V4-02 pin | Match model, scope, inputs, budgets, checks and repetitions. Keep calibration tasks separate, use real attempt identity for deduplication, and report acquisition order, cache, spend, retries, success and latency separately. Scripted/estimated evidence cannot approve rollout. |

## Architecture and Decisions

| Strategy | Context/session along a feature | Present evidence |
|---|---|---|
| Persistent | Keep one authorized agent's permitted live context within a stage or re-enter from its saved same-stage history where the backend supports it. Never carry prior-stage turns into VERIFY or across the native stage boundary as authority. | Native in-attempt tool-loop continuity exists; no native persistent chat arm at the matched review boundary. Standalone OMP mechanics are pinned, not a verified comparable task arm. |
| Fresh | Use an empty agent conversation at each eligible clean boundary. Re-admit current source/task and approvals; no new feature or replay for an existing task. Server-side prefix caching can still hit. | Logical native stage context is fresh, but still based on structured state, hence not evidence of an isolated fresh-agent strategy. No verified matched fresh-agent receipt. |
| Hybrid / V3 baseline | Preserve structured feature state and bounded within-stage turns. At re-entry reprove current scoped context and reconstruct only the required stage inputs. Keep deterministic VERIFY independent. | Existing native V1/opt-in V2. Same-host and fresh-process measurements characterize reconstruction, not persistent versus fresh transcript savings. |

- Policy advice is restricted to proven clean entry points. Boundary state `unresolved_effect`, an active tool loop, review hold, or terminal/archive state cannot be reframed as a cheap restart. No forced cache flush, shared verdict, or new state owner.
- Keep the V6-02 timing windows, checkpoint outcomes and fixture oracles scoped to what they capture. Candidate parity needs independent verification and matched pre-effect source evidence. Interesting historical associations are not sufficient when order/cache carryover could change the verdict. A limited rollout recommendation applies only to measured normal or repair lanes that individually meet the gate.
- **Planning verification:** 66 existing offline tests passed on audited HEAD (CLI recovery, CLI/service parity, stage packages, dependency-development and workflow context). That checks existing code only. The checked-in V6-02 receipts establish local reconstruction observations, not provider-billed spend. Phase 3 freezes a matched benchmark procedure; no new lifecycle benchmark or external-release certification was performed during planning.
- **Open evidence gap:** no admissible three-strategy receipt cohort with matched task/source/model, independent check outcomes and attempt-level billed cost. This blocks runtime and rollout readiness, without blocking the offline evidence work. The strict V2 repair row and managed OMP remain unavailable for the successful comparison.

## Phase Index

1. [Phase 1: Bind capabilities and receipts](phase-01-capabilities-and-receipts.md) — Task 1
2. [Phase 2: Evaluate deterministic policies offline](phase-02-offline-policy.md) — Task 2
3. [Phase 3: Run matched checks and measure eligible lanes](phase-03-matched-verification.md) — Task 3
4. [Phase 4: Close the runtime decision](phase-04-disposition-and-rollout.md) — Task 4

## Cross-Phase Dependencies

- Task 2 requires Task 1's recorded gate. On reuse/NO-GO, close Task 2 by verifying and recording the reason; only GO enables the test module.
- Task 3 requires Task 1's frozen conditions; Task 2 is required only for its simulator lane.
- Task 4 requires Tasks 1 and 3 and consumes Task 2 if it ran. A reuse or NO-GO closeout does not require any runtime change or real paid run.

## Tasks

### Phase 1: Bind capabilities and receipts
- [x] Task 1: Freeze authoritative capability and receipt evidence ([details](phase-01-capabilities-and-receipts.md#task-1-freeze-authoritative-capability-and-receipt-evidence))

### Phase 2: Evaluate deterministic policies offline
- [x] Task 2: Evaluate receipt-driven choices without runtime wiring ([details](phase-02-offline-policy.md#task-2-evaluate-receipt-driven-choices-without-runtime-wiring)) (depends on 1; evaluator conditional)

### Phase 3: Run matched checks and measure eligible lanes
- [x] Task 3: Verify matched outcomes and report cost coverage ([details](phase-03-matched-verification.md#task-3-verify-matched-outcomes-and-report-cost-coverage)) (depends on 1; simulator lane also depends on 2)

### Phase 4: Close the runtime decision
- [x] Task 4: Decide runtime retention and define V3 fallback ([details](phase-04-disposition-and-rollout.md#task-4-decide-runtime-retention-and-define-v3-fallback)) (depends on 1, 3; review 2 if executed)

## Definition of Done

- The inventory establishes a single owner for state, authority, verification, accounting and each optional host's sessions.
- Bounded native parity and refusal cases preserve current source, check and approval authority; every missing or ineligible candidate remains visible.
- Whole-task measurement distinguishes local overhead, scripted usage, observed provider usage with tariff modeling, and reconciled charges. An unavailable real cohort cannot yield a real-cost or rollout claim.
- Close with reuse, audited NO-GO, or an evidence-backed recommendation for a separately authorized local opt-in, retaining V3 fallback and preserving formal V2 release tooling.

## Execution Evidence

### Task 1 — frozen execution base and receipt coverage

- **Execution base confirmed:** HEAD `ecb5c20f8afec41381cbd0636c13c072ff9e05cc`, tree `1452b79c445aff2914b1559e870c662e79d8fabd` — identical to the audited base in the header. Runtime Python 3.12.14; `uv.lock` SHA-256 `b27e0f509afce66500f00669b9cfdc77ec7085aee96310c1e2782e01caefb9cb`; `pyproject.toml` SHA-256 `154e3307dfc668b0a4bbf3de6fb5f6b49df582ee853a397842f13e05cf1aaaf8`. Working tree clean except the untracked plan bundle; no staged/committed source mix and no local code diff.
- **Dependency identities:** V6-01 at `71dc295f445b94aca4e4fd93638064e4077867a9` (`context/stage_package.py` explicit and unwired, native retention NO-GO); V6-02 evidence committed at the audited HEAD (`../v6-02-artifact-memory/index.md#execution-evidence`). The V4 OMP pin is documentation-only; managed execution remains NO-GO.
- **Frozen ordered case IDs, tasks and checks:** (1) `multi_file_feature` v1 success, pinned head `4bb4658e513579e5a9eaf514bf39ddf2ad1f38df`, check `assert_multi_file`; (2) `verify_then_repair` v1 success-after-repair through blocking VERIFY → RETRY; (3) `multi_file_feature` v2 success with dependency caps depth 1 / 8 definitions / 512 tokens; (4) `verify_then_repair` v2 expected `context_insufficient` refusal, ineligible for success-cost comparison; (5) `bug_fix` uncertain-effect negative control, not a success pair; (6) V6-02 `V6_02_INDEPENDENT` / `V6_02_CRASH` lanes as native hybrid-baseline observations (both reconstruct context; not transcript policies). Rows stay grouped by context mode; V1 repair is never aggregated with V2 multi-file.
- **Frozen evidence classes:** native offline-scripted provider-shaped counters with no billable transport; local state bytes and timings; availability/refusal codes. These are distinct from provider-billed and tariff-derived charges, and are never reported as reconciled spend.
- **Provider/model semantics:** no admissible real cohort exists, so no tariff tier or historical price is bound. The applicable family is `deepseek-flash` / `deepseek-v4-pro` at `https://api.deepseek.com` with the project's configured thinking/tool/limit settings. Tariff sources for any future cohort are DeepSeek's cache rules, usage schema and pricing pages. Prompt input = hit + miss; miss is derived only when hit and total prompt are both valid and compatible; completion includes reasoning; no cache-write quantity is established by the journal.
- **Receipt reconciliation (`multi_file_feature:v1:r1`, packaged native fixture):** `dispatch=observed`, `transport_sends=5 = reservations=5 = logical_calls=5`, `unresolved=0`, `telemetry_incomplete=false`, `truncated_attempts=0`; coverage complete for input/output/total and absent for cache-hit/reasoning (expected for scripted transport); `checks_observed=1` resolving to the `assert_multi_file` pass with `verification_sends=0`; charge 70 = measured total 70. The five scheduled sends reconcile with the five dispatched requests at or before the effect.
- **Projection finding:** every attempt in that reconciliation projects `status: "unknown"`. The journal's terminal statuses are `success`/`error`/`invalid`/`budget` (`metrics/jsonl.py::_TERMINAL_STATUSES`), which are disjoint from `benchmark/results.py::ATTEMPT_STATUSES` (`settled`/`failed`/`unresolved`/`cancelled`/`open`/`unknown`). Dispatch, coverage, charge and check counts are unaffected, but per-attempt `status` is not usable as evidence; failed-versus-settled attribution must come from `error_code`/`unresolved`/raw attempt identity until a separately approved fix. No code change is made in this plan.
- **OMP arm:** `command -v omp` resolves to `$HOME/.local/bin/omp` with SHA-256 `c75620e4733fb5d49cb2d0690c50758c2594bce64e6c30604b7adc3e9cb5c156`, matching the V4-02 pin; the binary is not launched and no session is read. No attributable task receipts exist (V4-02 probes were idle-only), so the persistent/fresh/hybrid lane is `unavailable` for managed execution.
- **Gate (Task 2 disposition):** existing projections already answer the reconstruction and accounting questions (`reuse`). No named executable lane has admissible matched persistent/fresh/hybrid observations, and synthetic arithmetic alone supplies no missing capability, so there is no actionable unmet comparison → **NO-GO for the test-only evaluator**. Task 2 closes as a verified gate disposition with no new test module.
- **Tests:** `tests/metrics/test_usage.py tests/providers/test_deepseek.py tests/benchmarks/test_workflow_context.py` — 39 passed, exit 0, no network model transport, `PYTHONDONTWRITEBYTECODE=1` and `-p no:cacheprovider`.
- No runtime, product, configuration, ledger or governance change; no observed provider-cost claim.

### Task 2 — evaluator gate closed without a runtime or test module

- Task 1 froze **NO-GO** for the conditional evaluator: the only named lifecycle lane (OMP persistent/fresh/hybrid) has no attributable task receipts and is `unavailable`, while native arms are all the same structured-state hybrid baseline. Reuse already answers reconstruction overhead, state bytes, sends, retries, charge and coverage through `project_attempt_evidence`, `project_metrics` and `compare_workflow_context`.
- Per the phase gate, this task closes as a verified disposition: no `tests/benchmarks/test_session_lifecycle_policy.py` is created, no `_evaluate_boundary`, no package/CLI/import surface, and no change to the installed comparison schema or formal release gates. The ordered rule table and tariff formulas remain unexercised by design rather than by omission.
- Verification: `tests/benchmarks/test_workflow_context.py tests/metrics/test_usage.py` — 15 passed, exit 0, zero model sends. `git status` shows only the plan bundle; `git diff --name-only` is empty for product code.

### Task 3 — matched schedule, outcomes and cost coverage

- **Suite:** the Phase 3 command completed with **103 passed**, exit 0, no network model transport. This includes the four `test_independent_process_resume_parity_and_cost` parametrizations (V1/strict-V2 × multi-file/repair) and `test_cross_process_crash_refuses_without_replay`.
- **Frozen cohort executed locally** (up to two repetitions; scripted transport; no live dispatch):

| Arm (ordered) | Runs | Outcome | Dispatch and checks | Scripted accounting |
|---|---|---|---|---|
| `multi_file_feature` v1 | 2 | 2 success, final oracle pass | 5 sends = 5 reservations; 1 blocking check pass; 0 retries | 40 in / 30 out / 70 charge; cache-hit and reasoning absent |
| `verify_then_repair` v1 | 2 | 2 success-after-repair | 5 sends; VERIFY fail(blocking) → RETRY → VERIFY pass; 2 verify observations | 70 charge |
| `multi_file_feature` v2-with-v1-fallback | 2 | 2 success | 5 sends; 1 check pass | 70 charge — fallback-capable, so **not** a strict-V2 proof |
| `verify_then_repair` v2-with-v1-fallback | 2 | 2 success-after-repair | 5 sends; fail → retry → pass | 70 charge — also not a strict-V2 proof |
| `bug_fix` v1 | 1 | negative control, oracle pass; **not** a success-cost pair | 3 sends; 1 check | 42 charge |
| `multi_file_feature` strict v2 (depth 1 / 8 defs / 512 tokens) | 4 lanes (continuous/independent ×2) | 4 success, native parity | 5 sends each; stages plan/implement/implement/verify | 70 charge; checkpoint 4412–4413 B; pause 2957 B |
| `verify_then_repair` strict v2 (same caps) | 4 lanes | 4 `context_insufficient` refusals, parity False, ineligible | 2 sends each; stages plan/implement; zero VERIFY/RETRY | 28 charge each; no success denominator |
| `bug_fix` v2 crash lane | 1 | refused without replay (uncertain effect) | 0 sends; 0 release; unresolved charge retained (V6-02 committed observation) | not a success row |
| OMP persistent / fresh / hybrid | 0 | **unavailable** | binary pinned, no attributable receipts | no cost |

- **Native hybrid-baseline parity (V6-02 lane, re-run here):** V1 multi-file: 5 sends, 70 charge, 5093 estimated input, first request 2565 B / 919 est, checkpoint 4312–4313 B, pause 2927 B, `resume_invoke_ms` 148.8–164.0 continuous vs 157.3–186.7 independent. V1 repair: 5 sends, 70 charge, 4840 total est, first request 2571 B / 921, invoke 169.5–188.1 vs 193.0–208.4. Strict V2 multi-file: 5 sends, 70 charge, 4692 total est, first request 2449 B / 881, invoke 170.2–193.1 vs 199.4–202.7. Independent `resume_process_ms` 672.9–790.2 (interpreter start included) is reported separately and never subtracted from an invoke window. All lanes are one structured-state baseline, not three transcript policies.
- **Coverage accounting:** scripted runs yield 70 charge per successful five-send arm and 28 per strict-refusal lane; total task-attributed scripted charge for the eight success-eligible benchmark runs is 560 over 8 verified successes. This is a fixed fixture arithmetic result, not spend: every attempt carries the same scripted 14 tokens, so the arms are economically identical by construction. Strict-V2 multi-file adds 280 over 4 verified successes. Cache-hit, reasoning, retries-as-money and reconciled billing remain unknown, so no whole-task dollar cost, no paired delta and no savings claim is produced.
- **Verification reconciliation:** every observed arm has `sends = reservations = logical_calls` with `unresolved=0`, `telemetry_incomplete=false` and `truncated_attempts=0`; verification aligns to the post-edit source only (repair rows show fail→pass on `src/marker.py`); V1 and V2 rows stay separated; the strict refusal and crash lanes are never counted as success or zero-cost. The installed `v2` benchmark variant is fallback-enabled and therefore cannot substitute for the strict-V2 rows, which come from the `context_mode="v2"` parity lanes.
- No product, runtime, fixture, journal, oracle or release-tooling change; no live or paid call.

### Task 4 — runtime disposition and V3 fallback

- **Decision labels: `reuse` + `no_go`.**
- **`reuse`:** native `FeatureService` / `FeatureSession` / `MinimalWorkflowOrchestrator` with structured `FeatureState` already carries same-feature continuation, review authority, deterministic VERIFY, RETRY, cancellation, uncertain-effect hold and reconstruction. The matched parity runs reproduce identical outcomes, bytes, checks, sends, charge and estimates across continuous and independent hosts. No material unmet lifecycle need is exposed for the supported scope.
- **`no_go`:** persistent/fresh/hybrid session selection, any runtime policy wiring, and managed OMP remain unsupported. There is no admissible matched three-strategy receipt cohort, no reconciled charge, no cache-hit coverage, and the scripted arms are economically identical by construction. The ≥15% whole-task cost-per-verified-success gate and the wall-time/effect gates cannot be evaluated, so neither a rollout recommendation nor a savings claim is made. Managed OMP additionally needs separate V4 authority/effect/budget/stop proof.
- **Phase 3 reconciliation:** 26 local observations total — 8 success-eligible scripted benchmark runs plus 1 negative-control `bug_fix`; 4 strict-V2 multi-file successes; 4 strict-V2 repair refusals; 8 V1 native-baseline parity lanes; 1 crash refusal. 3 OMP strategies unavailable. The strict refusal and crash lanes are excluded from success and zero-cost accounting; V1 repair is never aggregated with V2 multi-file.
- **Fallback contract:** there is no new knob, switch, schema, command, approval flow or ledger. Default remains current native `context.workflow_mode`: `v1` stays V1, `v2` keeps strict `context_insufficient` refusal, `v2-with-v1-fallback` may use V1 only under the existing native guards and must report the effective strategy. After dispatch or effect uncertainty, native hold/inspection or explicit cancel takes precedence; nothing auto-restarts, replans, reissues approval, switches worktree, resets the ledger or reruns a check.
- **Documentation checkpoint (no-change closeout):** no product behavior was retained, so no product docs are added or changed in this bundle. Actual product documentation, if ever needed, belongs to a separately approved rollout through `/aif-docs`. Formal V2 release tooling is untouched; external release certification is out of scope and not claimed.
- **Three separate outcomes:** (1) plan/code verification — 103 Phase 3 tests, 39 Task 1 tests, 15 Task 2 tests, all passing with zero model sends; (2) internal observations — offline scripted counters plus locally re-run V6-02 native parity, explicitly not billed spend; (3) external release certification — not performed and out of scope.
- **Diff check:** `git diff --name-only` is empty; `git status --porcelain` shows only the untracked plan bundle. No change under `src/lean_weave/`, `docs/`, `.ai-factory/{adr,ROADMAP.md,RULES.md}` or `benchmarks/release_*.py`.
