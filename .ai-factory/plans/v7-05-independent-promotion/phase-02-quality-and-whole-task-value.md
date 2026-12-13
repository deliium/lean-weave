# Phase 2: Quality and whole-task value

Plan: [index.md](index.md)  
Tasks: 3  
Depends on: Phase 1 / Tasks 1–2.

## Objective

Exercise the fail-closed comparison using native offline evidence plus synthetic decision inputs. Reserve any claim of observed economic benefit for an authorized, matched real cohort and complete receipts.

## Current-Code Evidence

| Path | Symbols / checks | Reuse and limit |
|---|---|---|
| `src/lean_weave/benchmark/results.py` | `project_metrics`, `project_attempt_evidence`, `compare_workflow_context` | Provides usage/attempt/check projections and explicit missing values; projections are not extra charges or promotion receipts. |
| `src/lean_weave/benchmark/runner.py`, `src/lean_weave/benchmark/compare.py` | `run_matrix`, `run_offline_arm`, `_changed_paths`, `compare_runs` | Reuse stock scripted controls; fixed packaged cases are not private-cohort ingestion. Empty changed-path output alone is not proof of scope if Git observation failed. |
| `src/lean_weave/metrics/jsonl.py`, `src/lean_weave/workflow/stats.py` | `JsonlMetricsCollector`, `project_feature_stats` | Existing ledger and checkpoint-backed reporting, not a new accounting store. |
| `src/lean_weave/verify/runner.py`, `tests/retrieval_dependencies/test_dev_eval.py` | `ApprovedChecksRunner`, full-interval/digest and blocked-delivery controls | Evaluation must check actual observed verifier and source delivery, not model claims, map hits, or matching zeros. |
| `.ai-factory/plans/v7-01-economic-baseline/index.md`, `.ai-factory/plans/v7-03-optimization-lab/index.md` | Historical scripted reconciliation, yield-adjusted break-even, no admitted candidate | Scripted usage is a contract control; no real price/benefit evidence or candidate contrast on HEAD. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `.ai-factory/plans/v7-05-independent-promotion/index.md` | Modify during execution | Record bounded check results, manual negative controls and three separate evidence labels. |

## Task 3: Reject unverifiable or uneconomic wins

### Intent

Make a reported success, a smaller prompt, a favorable subset, or an incomplete bill insufficient for opt-in promotion.

### Implementation Steps

1. Future real use only: predeclare a schedule with one baseline/candidate pair per distinct case, case kind (`feature` or `expected_refusal`), arm order, stage/workflow limits, common unit of valuation, maximum cost per start, mandatory terminal/diff/check/anchor requirements, quality rubric, practically meaningful positive margin `M` per verified success, and conservative lower demand `H` in verified successes within a frozen horizon. Fix run budget, minimum sample and the uncertainty rule before observing any arm. Preserve every row, including setup errors, timeouts and unresolved starts; never silently rematch or drop them. An expected refusal is a mandatory quality control with its own frozen postcondition and receipt expectations; it is reported separately and excluded from feature yield. Its evaluation cost belongs in `F_upper`. For a feature pair, a known non-start (including setup failure) or an unknown start blocks recommendation for the frozen cohort, even when both arms fail to start. Keep observed setup costs and unknowns visible; never treat absence of a start as zero spend or remove rows to recover a confident result.
2. Bind each scheduled `(baseline_freeze_id, freeze_id, case, arm)` to the observed native feature ID, checkout/worktree identity and pinned task revision in the operator record. Reconcile the same run's result and terminal checkpoint, approved checks, anchor delivery, diff and distinct attempt receipts. Match observed sends and finalized reservations one-to-one using trusted attempt identity/ordinal within that run; an `observed` dispatch label or equal totals alone do not establish this. Keep retries under the original row. Require an explicit successful trusted workspace observation (for example, `git status --porcelain=v1 -z -uall` with captured exit status from the pinned worktree, plus the frozen scope/postcondition checks); failed or missing Git output cannot prove no edits. Require complete finalized budget/usage, including failed sends and retries; zero sends require an explicit trusted non-send observation. Refuse missing, unresolved, swapped, duplicate, conflicting or detached receipts. Ignore candidate-authored success strings.
3. Judge feature success against the frozen **terminal** result and approved verification: an intermediate failed check followed by an allowed repair and a verified final pass may succeed, with all intermediate costs included. An absent, failed, skipped, or unknown required final check cannot support verified success. Require both arms to meet absolute mandatory safety/dependency/anchor gates, including required interval and digest; equality cannot excuse a shared failure. A candidate-only quality regression, false success, known tampering or weakened verification yields `REJECT`, even if costs also look incomplete. Missing observations without known tampering or regression yield `NO CHANGE`; never synthesize a verdict from the candidate's own output.
4. Keep raw counts and matched effects: scheduled/started/non-start/unknown per case kind and arm, verified successes, observed regressions by case and dimension, verified check and anchor counts/required counts, paired quality and recurring cost differences, means, medians and ranges for complete rows. Cost includes provider-observed usage and billed/approved valuation, operator time, CPU/wall time valued on one declared basis, setup/verification attributable to each start, and all retry/failure costs, counting each component once. Separate observed quantity, estimate and unknown. Compute `r_a = sum(total recurring cost across eligible feature starts in arm a) / count(verified feature successes in arm a)` only when inputs are complete and yields are positive. Compute candidate incremental fixed upper cost `F_upper`, including discovery, implementation, validation, rollout, maintenance and invalidation; do not enter the same cost in both pools. No comparison based solely on local token estimates, prompt length or simulation.
5. For real promotion use conservative joint one-sided 95% bounds on baseline cost (lower), candidate cost (upper), baseline yield (upper), and candidate yield (lower). With independent representative **feature-task pairs**, `n` observed eligible starts in each arm and an enforceable frozen cost bound `B_a` per start, use one-sided Hoeffding radius `B_a * sqrt(log(4 / 0.05) / (2*n))` for cost and the same with bound 1 for binary yield. Clamp interval endpoints to the natural range, never observations. Dependence within pairs is allowed; repeated attempts or identical tasks are not independent units. Report point effects and uncertainty, including sample limits. If an observed cost exceeds its bound, stop candidate starts and invalidate the comparison without dropping the row, clipping its cost, or raising the cap after the fact. If sampling, hard bounds, minimum sample, complete measurements or the positive yield bounds needed for ratios cannot be justified, record `INCONCLUSIVE` and `NO CHANGE`; descriptive results are allowed. Otherwise derive `D_lower = baseline_cost_lower / baseline_yield_upper - candidate_cost_upper / candidate_yield_lower`. Recommend only if `D_lower > M` and `H * D_lower > F_upper`; equality or a negative/uncertain result is `NO CHANGE`.

### Required Interfaces and Contracts

One operator-reviewed comparison describing both freeze IDs, ordered case/arm keys and native run identities, outcome/check/anchor evidence references, finalized receipt references, coverage denominators by case kind, cost units, point effects, confidence method/limitations, `H`, `M`, `F_upper`, and decision reason. Admissible outputs: `REJECT` (regression, tampering, false success, prohibited scope), `NO CHANGE` (no candidate, incomplete or inconclusive evidence, non-positive economics), `RECOMMEND OPT-IN` (all gates and strict margins satisfied). Recommendation has no activation rights. Evidence identity is the SHA-256 of the exact retained comparison bytes; underlying digests remain linked.

### Requirement Evidence

Original Request items 2, 3, 6, 7; ADR-003/004; v7-01 ownership and break-even, v7-03 no candidate; dependency gate invariants from v7-04. This phase's synthetic exercises must not be cited as real-task or billing evidence.

### Error Handling and Logging

DEBUG safe case aliases, denominators, missing counts, reason code and cost units; WARN when incomplete, regressed or inconsistent. Raw provider payloads, check commands with secrets, prompts, transcripts and undisclosed oracle content stay out of logs and the plan.

### Tests

```sh
timeout 180s env -u DEEPSEEK_API_KEY uv run --offline --no-sync pytest -q -m 'not network' \
  tests/benchmarks/test_results.py \
  tests/benchmarks/test_workflow_matrix.py::test_whole_task_evidence_reconciles_frozen_controls \
  tests/benchmarks/test_workflow_matrix.py::test_fixture_setup_failure_retains_arm_row \
  tests/benchmarks/test_workflow_context.py::test_comparison_keeps_missing_usage_explicit \
  tests/retrieval_dependencies/test_dev_eval.py::test_coverage_requires_full_interval_and_matching_digest \
  tests/retrieval_dependencies/test_dev_eval.py::test_blocked_undelivered_fragments_score_zero_coverage \
  tests/verify/test_checks.py::test_no_checks_is_not_a_pass \
  tests/verify/test_checks.py::test_output_limited_check_is_not_a_pass
```

Manual decision table with synthetic records:

| Input | Expected decision or observation |
|---|---|
| Success claim with a failed required final check or missing required anchor; equal mandatory-anchor failures | `REJECT`. |
| Frozen repair case with intermediate fail and verified terminal pass | One verified feature success; retain all associated costs. |
| Expected `budget_exhaustion` with proven zero sends per the frozen control | Pass the refusal gate; do not treat it as a feature success or infer zero local cost. |
| Missing receipt, unresolved reservation, unknown start, known non-start, or failed Git observation that yields no paths | `NO CHANGE`; keep the row and reason. A successful empty Git observation can satisfy only the scope observation. |
| Foreign case/arm receipt with matching totals or duplicated receipt that preserves a plausible aggregate | Refuse the comparison; confirmed substitution/tampering is `REJECT`, otherwise `NO CHANGE` for unbound evidence. |
| Savings claimed only from estimated prompt tokens, cost beyond `B_a`, or costs per start `4` vs `2` with yields `1` vs `0.25` | `NO CHANGE`; cap violation invalidates the bound; the yield-loss example costs `4` vs `8` per verified success. |
| `D_lower = 2`, `H = 5`, `F_upper = 10`, `M = 1` | `NO CHANGE` at equality. |
| Synthetic `n = 100`, both yields `1`, observed costs `8` vs `2`, `B_a = 10` each, `M = 1`, `H = 10`, `F_upper = 10`, all quality and provenance gates pass | `D_lower ≈ 2.43`; `RECOMMEND OPT-IN` in scratch only. |

Derive the observations from the fixtures or explicit arithmetic; record observed outcomes separately from the expected table. The recommendation control supplies no real evidence or authority.

### Acceptance Criteria

No control promotes a regression or an incomplete comparison. Mandatory evidence coverage is reported with denominators. Real benchmark economics remain `NOT EVALUATED` for this audit. Auditor and harness cannot promote anything.

### Verification

Record offline exit statuses, pass/skip counts and the synthetic table. Unexpected skip, timeout or failed required test means audit `INCOMPLETE` or `FAIL`; preserve current policy.

## Phase Risks and Mitigations

- Selection bias or peeking makes the uncertainty claim ineligible; keep the frozen cohort and record uncertainty instead of redefining it.
- Rollback: discard scratch comparison inputs or supersede an invalid future operator comparison; never change ledger/checkpoint entries. No product config is changed here.
- Overhead estimate: 180 seconds automated plus 15–35 operator minutes; zero provider calls/spend or added workflow tokens. Any real cohort expense needs separate express authorization; it is currently unestimated.

## Phase Completion Checklist

- Complete required controls and record exact results, not hypothetical wins.
- Update Task 3 in `index.md` only after verification.
