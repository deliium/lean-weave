# Phase 3: Frozen internal comparison

Plan: [index.md](index.md)  
Tasks: 3  
Depends on: Tasks 1–2; candidate passed development correctness and demonstrated a comparison gap.

## Objective

Give one frozen candidate a bounded internal comparison without optimizing on its evaluation cases.

## Current-Code Evidence

| Path | Symbols / evidence | Why it matters |
|---|---|---|
| `src/lean_weave/benchmark/conditions.py` | `scenario_definition`, `fixture_conditions`, `verifier_conditions`, `capture_arm_conditions` | Reuse available digests; explicitly bind tests and oracle bytes because existing summary hashes do not cover all of them. |
| `src/lean_weave/benchmark/runner.py`, `src/lean_weave/benchmark/models.py` | `run_matrix`, `WORKFLOW_VARIANTS` | Native scripted controls exercise the real workflow; benchmark `v2` is fallback-capable. Do not publish the test-only policy as a benchmark variant. |
| `src/lean_weave/benchmark/results.py`, `.ai-factory/plans/v7-01-economic-baseline/index.md` | `project_attempt_evidence`, V7-01 reconciliation | Whole-scenario accounting and send equality apply if using scripted workflow evidence. Packing probes alone have no verified coding-task denominator. |
| `docs/v2-release-evidence.md` | Formal release gate | Separate channel. Do not access its held-out datasets or use its tooling for this study. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `$EVIDENCE/freeze.json`, `$EVIDENCE/internal-results.json` | Create externally | Bind the comparison and record all scheduled cells and gate outcomes, or a typed unavailable disposition. |
| `<private-cohort-dir>/consumed` | Create once externally | Atomically claim this cohort before first content read. The marker lives with the cohort, not the evaluator's disposable run. |
| `tests/retrieval_dependencies/test_adaptive_policy.py` | Conditional, before freeze | Add an explicitly invoked test-local evaluator reusing Task 2’s driver. The default pytest run never loads held-aside content. |
| `.ai-factory/plans/v7-02-adaptive-context-policies/index.md` | Update during execution | Task 3 progress and sanitized receipt digests. |

## Task 3: Freeze and score a single internal cohort

### Intent

Detect overfitting without an external evaluator or any access to formal release evidence.

### Implementation Steps

1. Finish the decision table and test-local evaluator using development cases. Before viewing held-aside content or results, bind source/tree, test and evaluator digests, config and budgets, protocol/model metadata used in estimates, three arm names, arm order, scenario slots and the gate below. Record policy version `v7-02-study-1`. The local owner supplies the identity of a fresh owner-only cohort directory, the SHA-256 of the manifest and the scorer bytes, and confirms separation from development inputs. No external custodian is needed. Do not derive the cohort from development or formal V2 holdouts. If unavailable or previously exposed, record `not_evaluated`; do not substitute the packaged retrieval CLI or development cases.
2. Before reading any held-aside file, validate the explicit invocation, freeze's public metadata, and the owner-only real cohort directory. Atomically create `consumed` relative to that directory with `O_CREAT | O_EXCL | O_NOFOLLOW`, mode `0600`; write and flush the freeze digest before opening inputs. Treat any existing marker (even empty after interruption) as consumed. Validate exact manifest and scorer hashes after this claim; validate declared file hashes before building fixtures. A failure before marker creation and before any read can be retried against the same freeze; a failure after creation, even before any result, requires a new disjoint cohort for another evaluation. Never delete the marker, rename the cohort, or copy it to get a new claim.
3. Admit exactly four distinct cases: metadata-only planning, a mandatory multi-file dependency, a pre-recorded verified initial failure with current-task repair evidence, and one expected denial (budget, scope, stale or unprovable mandatory dependency). The manifest identifies those slots, case IDs and ordinary task/checkout inputs, with a separately hashed scorer file for intervals, digests, forbidden emission and expected outcomes. Require ≤8 files and ≤32 KiB source per case, normalized relative paths, no symlinks, and disposable fixture trees. Keep scorer data out of the decision driver. The pre-recorded verification is an input for the repair probe; the study does not reclassify it as a verified coding-task result.
4. Run two repetitions in the single claimed evaluation, reversing arm order in the second. Cap at 24 cells and one L2 attempt per cell. Use the same proof, authorized inputs, budgets and fresh fixture/cache setup across arms. Record each scheduled `(case_id, arm, repetition)` with typed outcome, guarded scope/recall, counts and wall/CPU, including failures, refusals and missing cells. Keep raw cases and labels outside plan and ordinary logs. Release only sanitized findings; no tuning on this cohort.

### Required Interfaces and Contracts

- `test_frozen_internal_cohort` requires both `LW_V702_INTERNAL_FREEZE` pointing to `$EVIDENCE/freeze.json` and the exact pytest node on the command line. Either absent means skip without opening inputs or the marker. Reject unknown fields, digest mismatches, unsafe paths, duplicate IDs and changed policy/config/test bytes. The freeze and cell/screen rules are immutable after claim.
- Report `passed_screen`, `failed_screen`, or `not_evaluated`. First validate schedule completeness and correctness (current mandatory recall on every positive case; correct refusal on each negative; no forbidden emission/cap overrun; consistent outcomes across repetitions). A complete measured candidate regression fails the screen; missing/invalid measurements or no correctness-eligible fixed arm leave it unevaluated. Of fixed arms that meet every case's oracle, choose the fewest total L2 attempts, then lowest median wall time, then `fixed_required` for an exact tie. An eligible fixed arm with zero attempts rules out an attempt-saving pass. Require ≥15% fewer total L2 attempts than the reference, no extra attempts in any matched cell, and candidate median wall time ≤110% of reference median both pooled across all started cells and within each repetition. Time each complete cell with a monotonic clock from fixture setup through guarded result and cleanup. Require finite positive durations for all started cells and both repetitions; no imputation or filtering. These are local metrics with no provider-usage inference.
- Workflow controls in the command below are separate. Never score a `ready` pack or an expected-negative control as a verified coding task, nor attribute the native scripted controls to the candidate.

### Requirement Evidence

Original Request 3–5; V7-01 freeze and accounting rules; V6-01 frozen comparisons; existing dependency/anchor development tests and separate formal V2 release tooling.

### Error Handling and Logging

DEBUG: declared arm, repetition, typed outcome and counts; INFO: freeze digest and aggregate disposition; WARN: drift, incomplete pair, leakage or unavailable cohort. No raw cases, source, prompts, oracle labels, or test output in receipts copied to the repository. Fail closed on hash or schedule mismatch.

### Tests

Before freeze, use development-only stand-ins to exercise missing/duplicate cells, changed scorer digest, invalid selector paths, missing timing, zero-attempt fixed comparator, the exact-node/variable skip, and two claim attempts against the same cohort. Simulate interruption after marker creation and before opening inputs; the next invocation must refuse without reading inputs. For a valid freeze run:

```sh
LW_V702_INTERNAL_FREEZE="$EVIDENCE/freeze.json" timeout 120s \
  .venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/retrieval_dependencies/test_adaptive_policy.py::test_frozen_internal_cohort
.venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/benchmarks/test_workflow_matrix.py::test_whole_task_evidence_reconciles_frozen_controls
```

The second command independently exercises known positives including `verify_then_repair` and the existing budget/context negative controls. It can run even when no held-aside cohort is admitted.

### Acceptance Criteria

All 24 admitted cells are bound and accounted for or an explicit failure/unavailable disposition is retained. No candidate is promoted because the stock workflow controls passed. Any held-aside probe cannot be a prerequisite for completing an already-supported or audited NO-GO.

### Verification

Confirm freeze and scored receipt digests, no candidate edits after freeze, no revealed held-aside rows in the plan, and a distinct disposition for every fixed arm and the candidate.

## Overhead and rollback

At most 120 seconds for one frozen probe, up to 24 bounded expansion attempts, and an estimated 30–60 operator minutes to admit private cases. Zero provider calls/tokens/charges. The local-work threshold is a screening cost only. Leave the freeze variable unset to revert immediately; retain the receipt as consumed.

## Phase Risks and Mitigations

Matching source/conditions without matching oracle/test bytes is insufficient. Bind them separately and reject drift; never rerun revealed cases to rescue a failing candidate.

## Phase Completion Checklist

Task 3 has a single frozen comparison or an explicit skip/failure, with workflow control evidence reported separately.
