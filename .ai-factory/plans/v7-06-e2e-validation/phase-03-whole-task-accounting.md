# Phase 3: Reconcile whole-task attempts and economic overhead

Plan: [index.md](index.md)  
Tasks: 3  
Depends on: Phase 1 / Task 1 and Phase 2 / Task 2; real collection additionally requires separately authorized admission.

## Objective

Show that the existing evidence path counts failed attempts and non-provider costs. Compute economic effects only for a complete, comparable held-aside cohort.

## Current-Code Evidence

| Path | Symbols / evidence | Why it matters |
|---|---|---|
| `src/lean_weave/metrics/jsonl.py`, `src/lean_weave/workflow/stats.py`, `src/lean_weave/benchmark/results.py` | `JsonlMetricsCollector.reporting_snapshot`, `project_feature_stats`, `project_attempt_evidence` | Journal owns attempts; projections are not additional counters. |
| `src/lean_weave/benchmark/{runner,conditions,compare}.py` | `run_matrix`, `capture_arm_conditions`, `load_run`, `compare_runs` | Reuse the fixed fixture runner and comparisons; check exact frozen slot membership and actual scope separately. |
| `src/lean_weave/cli/commands/benchmark.py`, `src/lean_weave/benchmark/models.py` | `benchmark_report`, `BenchmarkRun.to_dict` | CLI Markdown reconstruction omits serialized `source_revision` and `metrics`. Use run JSON and native receipts; no report-code fix is required for this audit. |
| `src/lean_weave/knowledge/store.py`, `src/lean_weave/context_cache/`, `src/lean_weave/workflow/context_lifecycle.py`, `src/lean_weave/adapters/mcp/` | Explicit store, optional cache, context assembly and optional transport | Measure only components actually invoked; separate cold setup, recurring hits, invalidation and teardown. |

## Files to Change

| Path | Action | Responsibility |
|---|---|---|
| `index.md` in this bundle | Update during execution | Keep reconciliation counts, evidence hashes, limitations and Task 3 progress. |
| `$EVIDENCE/{cells.jsonl,attempts.jsonl,local-costs.jsonl,comparison.json}` | Create outside checkout | Sanitized, non-authoritative receipt projections. Any authorized private run uses separate protected storage and the same contract. |

## Task 3: Reconcile costs, verified yield and uncertainty

### Intent

Apply V7-01 and V7-05 accounting to the frozen schedule without inventing a cohort, omitting failures, or counting estimates as savings.

### Implementation Steps

1. Run the existing pinned reconciliation test: independent scripted transport sends, physical attempts and terminal/negative outcomes. Capture frozen keys and summary from its native inputs and assertions; use package fixtures only. Reconcile the four positive and four refusal cells, including failed repair steps and both no-send and sent refusals. The V7-01 reference is 18 sends and 252 scripted tokens across eight cells, including 28 in dispatched refusals; 224 scripted tokens is the positive-cell subtotal, not whole-task accounting. Recheck source/verifier hashes and the explicit `tests/` bindings from `freeze.json`; `source_tree_digest` excludes `tests/` and cannot substitute for them. If collecting JSON separately, consume it once and check exact unique keys, outcomes and oracle results, not the CLI exit status or rendered Markdown.
2. Future authorized cohort only: use operator-scheduled fresh native `FeatureSession`/`FeatureService` runs with the approved backend and an independently protected external oracle. Drive identical frozen tasks per arm, retaining all stopped, failed, cancelled, refused, in-flight and resumed observations. Reconcile native journal reservations and settled physical sends against independent transport counts and task-scoped bills, using the existing V7-01 receipt contract. Scope requires an affirmative workspace observation before and after (an empty paths list on failed Git observation is not proof). Count a feature success once only on a stable matched tree, verified final checks, independent oracle, applicable anchors/dependencies and permitted effects/approvals. Expected-refusal controls report separately. Never drop a failed arm or repair attempt; close pending evidence explicitly. Current lane records `no_candidate`, `NOT EVALUATED`, and no real dispatch.
3. Report scheduled/started/non-start/unknown-start, verified/non-success/unknown-quality; give `S/started`, `S/scheduled` and the missing-evidence range `[S, S+unknown_quality+proven_non_start+unknown_start]/scheduled` where defined. Separate repair and interrupted-resume counts and outcomes, uncertain effects, approval requests/decisions/refusals and operator wait, wall p50/max (including failure), verification and provider latencies, local CPU/memory/storage and run order/cold-warm stratum. Wall time is a run boundary, not a number to sum with nested phase clocks. For complete attributable data and `S>0`, report provider processed tokens and billed USD, both totals and `/S`, with cache/reasoning as subsets, not additions. Preserve known subtotals plus coverage when fields are unavailable. Quoted rates, reserves, scripted usage and prompt estimates cannot substitute for billed or provider-observed evidence.
4. Assign every measured quantity one owner, boundary and pool. In addition to bills, include per-start context prep and index/read/rank/pack, verification and isolation, approvals and labor, worktree setup/recovery, cache setup/hits/invalidation/rebuild, V5 store refresh/query/reproof/storage, memory admission/reproof/checkpoint/resume, and agent/host startup, tool work, model calls and teardown if active. Mark optional components explicitly `disabled/not_applicable` with observed activation evidence or `unknown`; do not assign an unobserved zero. Identify instrumented local samples as development measurements. Allocate once-only implementation/evaluation/rollout and continuing maintenance obligations (compatibility, upgrades, regression reruns, invalidation, storage) to named owners and a frozen horizon. Disclose experimental spend/labor separately and include decision-relevant experimental cost in fixed pools once. For each duplicate function left enabled, report implementations and owner, duplicate executions/eligible starts, disjoint resource or spend totals and maintenance burden; where not observed, report count of added copies from diff separately from unknown existing runtime frequency. Do not double-count nested host/workflow clocks, shared AST facts, separate projections or bills. Freeze valuation rates and shared-pool allocations before looking at outcomes; report raw units beside USD.
5. Require every frozen feature cell to start and have conclusive coverage; a proven non-start or unknown start blocks the comparison. For complete real pairs compute `v_a = total attributable recurring USD / starts_a`, `y_a = S_a / starts_a`, and `C_a(h) = v_a/y_a + F_a/(h*y_a)`, at `H_attempts`, `max(1,floor(H_attempts/2))`, and one attempt. Report matched per-task deltas and discordant successes; any baseline success lost, failed absolute gate, missing material costs, unresolved accounting or nonpositive verified yield blocks a positive verdict. Compute recurring difference `D = v_base/y_base - v_candidate/y_candidate`, incremental fixed cost per success-adjusted horizon `G = F_candidate/y_candidate - F_base/y_base`; report the first strict break-even horizon `max(1,floor(G/D)+1)` only for `D>0`, using exact Decimal inputs before display rounding. `D<=0` does not prove a sustained saving. Account for required expected-refusal evaluations in the fixed cost pool, separate from feature yield.
6. Reuse V7-05 conservative one-sided bounds for independent representative task pairs with frozen sample size and enforceable per-start cost bounds. For `k` predeclared contrasts and `n` distinct eligible pairs per contrast, use radius `B_a * sqrt(log(4*k/0.05)/(2*n))` for a bounded mean cost and `B_a=1` for binary yield; clamp bounds, never data. Pair costs may be dependent within a task; retries or repeats are not new independent tasks. With positive candidate yield lower bound calculate `D_lower = v_base_lower/y_base_upper - v_candidate_upper/y_candidate_lower`. Require `D_lower > M` and `H_successes * D_lower > F_upper` for every required contrast, using V7-05's conservative demand horizon in verified successes and a precommitted upper bound on incremental fixed USD. Cap violation, a small/inadequate or unrepresentative sample, or an unsupported interval yields `INCONCLUSIVE` / `NO CHANGE`, with descriptive results only. Preserve V7-02's billed and processed-token constraints for an adaptive proposal in addition to all-in cost: same verified yield requires lower billed cost and no greater processed tokens; greater yield requires no greater billed cost or processed tokens.

### Required Interfaces and Contracts

- Reuse V7-01 Phase 2 `cells.jsonl` and `attempts.jsonl` version 1 with `freeze_sha256`, matching case/arm/repetition, once-only attempt aliases, exposure/quality/dispatch flags and nullable observed totals. Add check/anchor/approval/recovery and time counts in the **audit projection** only; no app schema. Bind one finalization per physical send. Use the V7-01 Phase 4 local-cost contract and add duplicate-operation counts and pools; `comparison.json` carries class, completeness/cap reasons, all denominators, absolute gate outcomes, effects/bounds and nullable economics.
- `MEASURED` requires complete attributable billed and quality evidence. `INCONCLUSIVE` may describe measured but insufficient effects or uncertainty; missing material observations withhold the affected totals/claim. A proven zero-send refusal has zero provider usage but still incurs local cost.

### Requirement Evidence

Original Request work 1–3 and 6–7; ADR-003/004; V7-01 receipt and break-even contracts; V7-02 promotion gate; V7-04 overlap; V7-05 uncertainty. Distinguish complete natural failure, expected refusal, unknown coverage, offline accounting and complete real comparison.

### Error Handling and Logging

INFO: aggregate coverage, resource scopes, results and verdict flags. DEBUG: sanitized calculation inputs and hashes. WARN: missing observation, cap breach, duplicate attempt, mismatched scope or insufficient uncertainty. Keep bills, task bodies, approval tokens, paths, raw prompts and logs outside the summary.

### Tests

```sh
timeout 240s env -u DEEPSEEK_API_KEY .venv/bin/python -B -m pytest -q -p no:cacheprovider -rs \
  --basetemp "$EVIDENCE/tests/phase-03" -m 'not network' \
  tests/benchmarks/test_workflow_matrix.py::test_whole_task_evidence_reconciles_frozen_controls \
  tests/benchmarks/test_workflow_context.py::test_comparison_keeps_missing_usage_explicit \
  tests/providers/test_deepseek_retries.py::test_retryable_usage_then_success \
  tests/test_metrics_analytics.py tests/test_cli_stats.py \
  tests/context_cache/test_offline_e2e.py tests/context_cache/test_service.py tests/context_cache/test_store.py \
  tests/knowledge/test_store_benchmark.py::test_collect_evidence_small_fixture \
  tests/cli/test_feature_recovery_e2e.py::test_independent_process_resume_parity_and_cost
```

Record the exact passed/skipped/failed summary and treat any skip among the required accounting, cache and resume controls as a failed control. Manual controls: 70 successful + 56 failed tokens yields 126/verified; a missing failure receipt withholds the ratio. Baseline two $1 successes vs one $0.50 success plus one $0.60 failure gives $1.00 vs $1.10 per verified and fails quality. Two full-yield arms at $1 vs $0.75 per attempt with candidate-only fixed $4 cost give $1.15/verified at 10 attempts, equality at 16 and strict savings at 17 (point estimate only). Missing material maintenance cost, zero yield, violated bound and equality at either V7-05 threshold cannot recommend. Recompute V7-05's synthetic `n=100`/`k=1` example and a small-sample variant (`n=4`) using the same rates; only the large synthetic example clears the bounds, and neither authorizes anything.

### Acceptance Criteria

All offline accounting and arithmetic controls pass; unobserved metrics stay explicit. If admitted later, real effects require complete matched held-aside evidence and positive conservative economics after quality gates. Current non-admission can complete this task without a real economic claim.

### Verification

Cross-check freeze key membership, counts, attempt lineage, cost-pool uniqueness and arithmetic. Report observed verification and latency where they are comparable; do not substitute subprocess launch overhead or fixture seconds for real whole-task measurements.

## Phase Risks and Mitigations

- Rollback: stop additional candidate starts upon drift, cap or missing-evidence failure; retain observations and reconcile using native state. Quarantine the affected comparison, keeping earlier pins and baseline unchanged.
- Estimated overhead: 30–60 operator minutes and up to 240 seconds of deterministic tests; zero live provider tokens and USD 0 provider spend. Any separately authorized real run must have measured/approved limits for both arms before scheduling; no inferred quote from fixture totals.

## Phase Completion Checklist

- Record verified scripted controls, scoped local results and the real-lane disposition; update Task 3 only after accounting verification.
