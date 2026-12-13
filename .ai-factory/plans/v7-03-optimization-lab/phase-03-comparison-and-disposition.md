# Phase 3: Comparison and disposition

Plan: [index.md](index.md)  
Tasks: 3  
Depends on: Tasks 1–2, including a verified skip where applicable.

## Objective

Report comparison outcomes with exact coverage and an independently stated plan-verification result. Leave the existing policy in place.

## Current-Code Evidence

| Path | Symbols / boundary |
|---|---|
| `src/lean_weave/benchmark/{compare,report}.py` | `load_run`, `compare_runs`, axis and threshold checks; comparator may collapse duplicate logical slots and can infer schedule in legacy reports. Validate strict inputs first. |
| `src/lean_weave/benchmark/runner.py` | `_changed_paths` can return `[]` on Git failure and `_negative_matches` does not check changed paths for `budget_exhaustion`. `run_offline_arm` removes its scratch tree before returning; a later status check on that tree cannot repair missing evidence. |
| `src/lean_weave/benchmark/results.py` | `project_attempt_evidence`; native journal is the authority for usage fields, and scripted transport corroborates send counts. |
| `tests/benchmarks/test_workflow_matrix.py` | `test_whole_task_evidence_reconciles_frozen_controls` checks no-send/null usage, duplicate attempts, transport drift, retry and oracle evidence. |
| `tests/benchmarks/test_regressions.py`, `docs/v2-release-evidence.md` | Existing paired coverage/regression controls and separate formal release procedure. |

## Files to Change

| Path | Action |
|---|---|
| `.ai-factory/plans/v7-03-optimization-lab/index.md` | During execution, record evidence or verified non-admission, decisions, and documentation checkpoint. |
| `$EVIDENCE/disposition.json` | Optional on a no-run audit; external and required if admitted. Link retained batch comparison hashes and coverage; no telemetry store. |

## Task 3: Reconcile comparable outcomes and close disposition

### Intent

Preserve all scheduled scenarios, including unsuccessful or missing arms. Keep screening, economic evidence, and release decisions separate.

### Implementation Steps

1. If Task 1 did not admit a candidate, record `experiment=not_evaluated`, reason, and `runtime=no_change` or `no_go` as supported. Report the existing V7-01 controls as prior scripted evidence only. Do not publish an empty benchmark as a successful experiment.
2. If admitted, validate the trusted freeze and status digests, ordered intents, and exact batch byte hashes before trusting rows. Check each batch's declared schedule, logical keys, source/config/oracle bindings and arm identity against the freeze. Only then call `compare_runs` on the validated batch with explicit baseline/candidate variants and `axis="strategy"`. Its permissive axis check does not replace the exact preflight config diff. Result rows are sorted; report order from the declared schedule and prior pair intent. Reject duplicate IDs **or logical slots**, stray batches/rows, drift and invalid identity. Record both arms of each case exactly once. Mark `not_started` only with affirmative non-launch evidence under the Phase 2 intent contract; work possibly launched without a trusted result is `unknown`, never zero usage.
3. Establish quality before comparing metrics. For positives require `status="success"`, `correct=true`, `verification_status="pass"`, `verification_blocking=false`, `oracle_ok=true`, approved checks, and affirmative within-scope evidence; for `verify_then_repair` also require the blocking failure followed by retry and a non-blocking pass in the same arm. These are scripted fixture successes, not proof of a stable accepted real task tree or strict V2 delivery. For `budget_exhaustion` require the expected feature-token stop, `transport_sends=0`, `dispatch="no_send"`, no attempts, and affirmative unchanged evidence; for `insufficient_context` require invalid plan refusal, no verification sends/checks, and affirmative unchanged evidence. Require successful, scope-bound observation of the same live fixture worktree before cleanup (e.g. a checked Git-status observation with its successful exit and exact allowlist/exclusions); a reported `workspace_changes=[]` alone is unknown. If the current runner and existing observation cannot prove the required scope, do not admit collection in Phase 2; if proof unexpectedly goes missing during collection, report inconclusive. Hold mandatory dependency/anchor gates at their original floors and count expected negatives as controls.
4. Reconcile `transport_sends` with journal reservations and unique settled/failed attempts, including repair and failures. Proven no-send is distinct from missing collection (use null usage for unsupported values). For a complete batch retain succeeded, failed and refused arms and subtotals; any unknown usage/quality withholds the affected aggregate. Compare only the full predeclared schedule; retain failed/missing rows and report matched counts, baselines, coverage and reasons. Do not ascribe local estimated prompt sizes, cache hits or scripted usage to billed total. Do not use `tokens_per_verified_task` as a whole-scenario denominator.
5. Classify each pair first. For a regression, require a trusted comparable pair with a passing baseline control and a conclusive candidate failure of that positive or protected negative control. A baseline that fails its own control is `baseline_control_failed`, not evidence against the candidate; unknown baseline quality is inconclusive. On a paired candidate regression the safety stop can leave later pairs unstarted, and the regression remains visible without claiming a complete screen. At the experiment level, tamper, broken isolation, invalid execution/configuration, or a conclusive baseline-control failure → `failed`; a confirmed candidate regression on an eligible pair → `regression` if no overriding failure; otherwise incomplete collection, unusable comparator, unavailable proof/accounting, or noisy benefit bounds → `inconclusive`. Only full valid coverage permits `no_benefit` or `passed_offline_screen` against the declared threshold. A single timing observation is insufficient when the intake threshold requires an uncertainty bound. Keep individual findings even when a higher-priority failure applies. Real economics and independent release remain unevaluated/out of scope; none of these outcomes promotes settings.
6. Update the index's only task checklist after applicable checks. For reuse/NO-GO record that no retained product behavior needs documentation. Future activation, paid evaluation or a narrowly scoped benchmark enhancement needs new measured evidence and separate approval; a comparison receipt cannot edit user config or grant execution authority.

### Required Interfaces and Contracts

Disposition schema version `1`: `admission_digest`, `freeze_digest`, `candidate_digest`, `run_status_digest` (no run binding on non-admission), `scheduled`, `matched`, `slots`, `batch_digests`, `comparison_axis`, `quality_controls`, `usage_coverage`, `observations`, `reasons`, `plan_verification`, `experiment`, `runtime`, `real_economics`, `external_release`. Slot keys identify suite, case, variant and repetition; each row records start state, observed outcome, eligibility, quality class and numeric fields only where coverage is established. Receipt records wall time, CPU, storage, memory and operator effort separately if measured, otherwise null with reason. No credentials, raw prompts or private source.

`plan_verification=pass` requires all applicable readiness/verification controls and either a valid no-run disposition or complete valid execution evidence. It can coexist with a conclusive candidate regression. `failed` or `blocked` records an invalid or incomplete admitted run, failed expected control of the harness, or missing mandatory prerequisite. `real_economics=not_evaluated` pending V7-01-grade matched real evidence; `external_release=out_of_scope`. `runtime=no_change|no_go|future_proposal` is a decision only, never an activation.

### Requirement Evidence

Original Request work 5 and 7 and Ultra requirement 8; V7-01 whole-scenario accounting; V7-02 frozen comparator/rollback lessons; existing benchmark comparison and formal V2 release contracts.

### Error Handling and Logging

INFO: scheduled/matched/correct counts and separated decisions; DEBUG: digests, coverage and sanitized codes; WARN: duplicate or missing slots, drift, known regressions or incomplete budget settlement. Preserve required failure details without exposing sensitive values.

### Tests and Verification

- No-run review: inspect the existing V7-01 accounting controls and walk synthetic row metadata for an intended pair with no batch (unknown), a never-intended pair after a verified stop (not started), a duplicate slot (failed), an empty path list with failed status observation (unknown), a failed baseline control (failed, no candidate regression), a passing baseline with a conclusive candidate failure (regression), and two correct negatives (zero positive tasks). Do not run fixtures to fill any slot.
- Admitted lane only: use Phase 2's existing comparator tests under the same preflight cap; do not rerun them in reconciliation. Check the retained output against the trusted freeze, intents, batch hashes and exact identities. Check no production mount/state/config/cache canary changes, no result writing outside `$EVIDENCE`, and no candidate promotion. Review `git status --short --untracked-files=all` against the initial snapshot; inspect only this plan's delta.

### Acceptance Criteria

The disposition allows a reviewer to reproduce the classification and verify that no candidate was promoted. Missing metrics remain missing; failed, inconclusive and regression outcomes stay distinguishable. Audited non-admission is valid completion; an invalid receipt or broken admitted run is not.

## Overhead and Rollback

Estimated up to 15 operator minutes for classification. Zero provider calls, tokens and USD during reconciliation. Discard only this plan's optional external scratch with owner approval; retain a sanitized decision if needed. The unchanged fixed policy requires no schema/config rollback or migration.

## Phase Risks and Mitigations

No metric from a surviving subset or fixed scripted sends proves whole-task savings. Keep the full denominator and state the evidence class, even when every local case passes.

## Phase Completion Checklist

Record all applicable status fields and the documentation checkpoint in the sole progress ledger.
