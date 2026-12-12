# Phase 2: Evaluate deterministic policies offline

Plan: [index.md](index.md)  
Tasks: 2  
Depends on: Task 1's recorded disposition. Only an explicit offline evaluator GO enables the test-only addition.

## Objective

Compare admissible choices from attributable receipts and make missing evidence visible. Exercise policy logic without creating a product selector or a second sum of record.

## Current-Code Evidence

| Path | Symbols or section | Reuse/boundary |
|---|---|---|
| `src/lean_weave/benchmark/results.py` | `project_metrics`, `project_attempt_evidence`, `compare_workflow_context` | Existing journal/checkpoint projection, coverage and stage accounting. |
| `src/lean_weave/benchmark/compare.py` | `compare_runs` | Reuse its identity/coverage patterns; the stock comparison axes have no lifecycle dimension. Keep installed schema and formal release gates fixed. |
| `src/lean_weave/workflow/{context_lifecycle,orchestrator}.py` | `fallback_allowed`, `MinimalWorkflowOrchestrator.resume`, `_verify_stage` | Reuse native admission and verification. A selector action cannot override their result. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `tests/benchmarks/test_session_lifecycle_policy.py` | Create only if Task 1 gates it in | Private, pure evaluator and its table-driven tests in one module, using existing evidence projections; no public import or CLI. |
| `.ai-factory/plans/v6-03-session-lifecycle/index.md` | Update in execution | Record the gate and structural test result. |

## Task 2: Evaluate receipt-driven choices without runtime wiring

### Intent

Make state size, cache benefit, stage, error class and completion constraints explicit. A shorter request cannot by itself win the comparison.

### Implementation Steps

1. Check Task 1's named lane and missing output. On reuse/NO-GO, record the reason and evidence, then close this task as a verified gate disposition without a test module. On GO, implement private `_evaluate_boundary(boundary, candidates)` in the named test module. It consumes sanitized observations in memory and returns one recommendation and reason, plus eligible strategies and their observed/projected cost breakdown. It must not execute actions. Use standard library and the existing attempt/checkpoint projection; add no parallel journal or package schema.
2. Normalize labels `persistent`, `fresh`, `hybrid`, `v3`, `verify_only`, `hold`. The first three refer to context/session choices in the index, not the durable feature state. Use this ordered rule table:

   | Condition | Result |
   |---|---|
   | Terminal/archived/cancelled or explicit deny | Existing read/cancel/deny result; no lifecycle action. |
   | Uncertain dispatch/effect, unresolved charge from a prior attempt, stale authority or pending review | `hold` with the owner's fixed disposition; no restart, dispatch, replay or spend reset. A clean review boundary is eligible only after legitimate single-use approval. |
   | Active tool loop or recoverable transport retry still owned by the current native invocation, without the uncertainty above | `v3`: leave the active invocation with its native bounded loop and booked retry path; no second invocation. |
   | Other running or unsettled execution | `hold`; never treat a live or unloaded external session as a clean transition. |
   | VERIFY scheduled at a clean native boundary | `verify_only`: leave existing independent checks in charge of current admitted source and trusted checks; no implementation history, model dispatch or inherited verdict. |
   | PLAN for a new feature at a clean start | `v3`: clean native stage projection. A provider cache hit does not change the logical session. |
   | Safely re-enterable IMPLEMENT/RETRY at a clean existing boundary | Filter candidates by backend support, same-feature identity, current approvals/revision, independently complete acceptance/dependency evidence, settled usage, current task, remaining budget/completion constraints, and both measured state-byte and full-request/output caps. An approved, attributable blocking check failure is input to native RETRY, not success or change-of-owner permission. |
   | Eligible clean boundary with comparable economics | Require an eligible unchanged V3 baseline and use the cheapest eligible unchanged control, including V3, as the comparison benchmark. Prefer the supported candidate with the lowest calibrated whole-task cost per verified success; require at least 15% advantage over that benchmark. Equal alternatives prefer fewer boundary changes, then order `hybrid`, `fresh`, `persistent`. V3 remains the default; aliasing native hybrid as both candidate and control supplies no strategy contrast. |
   | Missing, stale, contradictory or incomparable observations | `v3` when the native path is eligible; otherwise `hold`. Preserve native V2 refusal/fallback behavior exactly. |

3. For the test-only selector, input `boundary` contains stage, clean/active/uncertain or terminal classification, review/cancel/authority disposition, observed live byte sizes and trusted remaining caps, and the matched condition fingerprint. Each `candidate` supplies label, applicable boundary and condition fingerprint, outcome/check/anchor proof flags, state/request bounds and cost components with coverage. Filter over-cap candidates; no truncation, compression or widened scope. Score only costs attributable to the task through mandatory verification; include paid setup/maintenance, retries, failed calls, and auxiliary/agent calls. Report end-to-end time and reconstruction/verification overhead separately; do not convert latency to money by inventing a labor rate. In an offline demonstration the price components are simulated, and the choice is labeled a simulation.
4. Use per-attempt decimal USD tariffs at the bound route, timestamp tier and currency: `(hit × hit_rate + miss × miss_rate + completion × output_rate) / 1_000_000`, plus only independently observed extra charges outside these counters. Missing rates, cache/attempt coverage or uncertain effects suppress the monetary total. Keep complete tariff estimates and reconciled charges in separate comparisons. Duplicate alias counters and reasoning are not additive. Reject incompatible totals, impossible ratios/subsets and repeated run-scoped attempt identities. Freeze disjoint calibration and evaluation task-family IDs by manifest/task identity (not repetition) before examining outcomes. Match within each cohort exactly; transfer calibration only across matching backend, model, context mode, and boundary/completion constraints. Never use an evaluation task's own receipt to select its earlier strategy. Without eligible calibration or an eligible unchanged baseline with positive cost and at least one verified success, scripted values can exercise the rule, but the observed recommendation stays V3 where eligible, otherwise `hold`.
5. Check sensitivity without changing provider cache: keep per-arm observed hit/miss separate and optionally show an all-miss and a break-even arithmetic scenario for a complete token cohort. Label them counterfactual; they cannot be used as an observed advantage. V2 repository-cache timings/counters, bytes, reservation charge, and scripted provider-like counters appear in separate columns.

### Required Interfaces and Contracts

- Pure in-memory function; deterministic output for equivalent candidate order and input. Max four strategies, 64 attempts per arm, 2 repetitions per arm/fixture for the observed offline cohort. Reject invalid, over-limit or untrusted aggregates before scoring. No direct transcript, session handle, credentials, model call, writes, or public API.
- Preserve `unknown` versus observed zero; `v3` means use exact existing `FeatureService`/native behavior under current scope, including existing optional V2 settings. It cannot turn a strict `context_insufficient` lane into a V1 success row.

### Requirement Evidence

Original Request items 2–5 and the cost/verification gate. Test every table branch, including active native retry versus unsettled foreign execution, an earlier unresolved attempt versus the active booking, a longer prompt that costs less on complete scripted cache data, a smaller state that fails dependency closure, and a simulated fresh process with nonzero cache hits.

### Error Handling and Logging

Use fixed rejection codes (`incomparable`, `usage_incomplete`, `state_cap`, `verification_required`, `owner_hold`) and structural DEBUG evidence only. Never log raw inputs, prompts, transcripts or review values. An invalid receipt may appear as a rejected arm; it cannot become zero cost.

### Tests

Run `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider tests/benchmarks/test_session_lifecycle_policy.py tests/benchmarks/test_workflow_context.py tests/metrics/test_usage.py`. Cover equal-cost tie stability, cache/zero/missing cases, two distinct attempts with the same ordinal versus a duplicate identity, overlapping/absent calibration, missing/zero-cost baseline, stage decisions, invalid pressure/caps, recovery holds and mandatory verification. If Task 1 selects reuse/NO-GO, run the existing suites only; no test module is created.

### Acceptance Criteria

The comparator returns repeatable, bounded decisions on frozen inputs, reports full available cost with provenance, and cannot select a candidate that weakens verification, silently replays, or has unknown economics. No native/adapter code imports it.

### Verification

Targeted suite passes with zero model sends. Review `git diff --name-only` and untracked paths: only the plan bundle and the gated test file are in this task's change scope.

## Phase Risks and Mitigations

- Rollback: remove the new test-only module if the experiment does not add useful evidence; preserve the audited outcome in the plan. No state migration or config change.
- Overhead estimate: 0 added model tokens, $0 provider spend, <100 ms for the pure table cases on the development machine (measure locally), at most one test-only module. Reporting this estimate is not a runtime performance claim.

## Phase Completion Checklist

- Every decision branch has a verified result or an explicit reason the evaluator was inapplicable.
- Update only the index progress entry.
