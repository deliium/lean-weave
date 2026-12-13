# Phase 1: Admit the evidence lanes and freeze inputs

Plan: [index.md](index.md)  
Tasks: 1  
Depends on: none; consume the V7-01–05 dispositions as applicable.

## Objective

Bind the comparator, existing controls and candidate admission before observing any outcomes. Keep an absent candidate distinct from a broken evidence run.

## Current-Code Evidence

| Path | Symbols / evidence | Why it matters |
|---|---|---|
| `src/lean_weave/benchmark/runner.py`, `src/lean_weave/benchmark/conditions.py` | `run_matrix`, `run_offline_arm`, `fixture_conditions`, `verifier_conditions`, `capture_arm_conditions` | Native fixtures and expected conditions are available; the runner is not private-task ingestion. |
| `tests/benchmarks/test_workflow_matrix.py`, `tests/retrieval_dependencies/{dev_cases.py,dev_baseline.json}` | Frozen workflow controls and real checked-in development dependency inputs | Qualify the audit; already-visible fixtures are never held aside. |
| `.ai-factory/plans/v7-01-economic-baseline/index.md` through the V7-05 closeout (paths in index) | Scripted accounting, no safe selector, no admitted candidate, five existing owners, manual promotion controls | Bind each separately to provenance. None supplies an eligible real candidate or current matched result. |
| `.ai-factory/plans/v3-07-e2e-validation/index.md`, `docs/v2-release-evidence.md` | Historical client assessment and formal release scope | Earlier results and formal holdouts are not inputs to internal economic validation. |

## Files to Change

| Path | Action | Responsibility |
|---|---|---|
| `index.md` in this bundle | Update during execution | Record bound revisions/digests, admission, safe aggregate facts, and Task 1 progress. |
| `$EVIDENCE/freeze.json` | Create outside checkout | One immutable phase-input snapshot; `$EVIDENCE` is a fresh operator-owned directory under `/tmp/opencode` for offline controls only. Private evaluation stays in a separately approved protected location. |

## Task 1: Freeze the baseline and record candidate admission

### Intent

Authorize a reproducible development audit and stop the candidate lane before it can consume any protected task or provider resources.

### Implementation Steps

1. Record `git rev-parse HEAD HEAD^{tree}` and compare the inspected revision to current `HEAD`, then inspect staged, unstaged and untracked drift for `src/`, `tests/`, `benchmarks/`, `pyproject.toml`, `uv.lock`, relevant `docs/`, `.ai-factory/{config.yaml,RULES.md,adr/}` and prerequisite plans. Bind committed versions from `git show HEAD:<path>`; record SHA-256 for each prerequisite and frozen input. Check the V7-05 closeout at the recorded digest and keep its inspected source revision distinct from its commit. If absent or changed, reconcile its disposition before any candidate use; offline source/test checks may still run where inputs agree. Bound-source or verifier drift blocks the affected lane; do not silently rebase. Hash exact bytes before and after checks. `benchmark.conditions.SOURCE_PATHS` covers `src`, `benchmarks`, `pyproject.toml` and `uv.lock` only, so `source_tree_digest` is not test coverage: bind every selected `tests/` file from `git show HEAD:<path>` into `freeze.json` as separate hashes.
2. Freeze `v1` as the default stable control. Native opt-in fixed `v2` and `v2-with-v1-fallback` are reference configurations, never claimed as new candidates. For an adaptive proposal, also freeze the best quality-eligible fixed comparator from a **separate development** observation before viewing validation; if there is no such observation, no adaptive win can be claimed. Compare against both V1 and that comparator when distinct, with both contrasts predeclared and uncertainty adjusted in Phase 3. Record requested mode and actual delivery/fallback independently.
3. Admit the stock scripted reconciliation cases `bug_fix`, `verify_then_repair`, `budget_exhaustion`, `insufficient_context`, one repetition each. Runner variants are `v1` and `v2`; the latter requests `v2-with-v1-fallback`, not strict V2. Bind the case source/test oracle, workflow/config, provider script, fixture commit, anchor data, verifier, approval scope and runner executable/lock. The package fixture supplies positive and refusal controls; no real economic comparison is scheduled by it.
4. Check V7-03 intake and V7-04 overlap disposition. At inspected HEAD record `no_candidate`: scheduled real pairs `0`; no candidate hashes, approval or benchmark execution claimed. A package fixture, stock configuration, V5 store timing receipt, V7-05 promotion simulation or V6 prototype cannot fill that slot.
5. A later candidate is eligible only in a separately approved run: one immutable owner/operation/input contract and missing capability, explicit operator authorization, reproducible build/config hashes, baseline and exact eligible comparators, private tasks and exact oracle bytes frozen separately from candidate development, stable starting tree, paired allocation, and freshly protected scopes before revealing cases. The same operator can own both internal phases. Freeze task strata covering applicable normal completion, repair and recovery, and separate expected-refusal controls; use identical case bytes, allowed paths, mandatory checks/anchors and model/check/tool budgets per arm except the declared candidate variable. Freeze host/backend, provider route/model/settings, fresh worktrees and per-arm cache roots, cold/warm/invalidation sequences, alternating arm order, deadline/stop rules, fixed sample size and cost limits. Require isolation that protects controls from candidate code and can attest allowed effects; private permissions alone do not isolate a same-UID process. If a protected, backend-capable route or required independent observations are unavailable, stop admission. Never use the stock fixture runner as a substitute for private evaluation.

### Required Interfaces and Contracts

- `freeze.json` version 1: inspected and observed revisions, source/lock/digests (including explicit `tests/` file hashes) and evidence class; exact case keys `(task_alias, arm, repetition)`, baseline/comparator and candidate identity or explicit null, class (`development`, `held_aside`, `negative_control`), scratch locations bound by alias, declared check/oracle/anchor/scope/budget/config hashes, order and prior evidence identifiers. Before a real run also require authorization, isolation, time/currency/rate scope, maximum spend/calls/time, hard per-start cost upper bound, minimum effect and fixed evaluation horizon. Validation digest is computed over exact private freeze bytes and stored separately from candidate-controlled output. No raw task text, credentials or private paths go in the index.
- `no_candidate` or no separately authorized real run → valid real-lane non-admission before scheduling. Drift, unexpected missing evidence or failed checks after admission → blocked/failed for that lane; never a verified skip. Historical formal release holdouts are ineligible for either lane.

### Requirement Evidence

Original Request work 1 and decision gate; ADR-002/004/005; V7-01 accounting freeze; V7-02 fixed-comparator rule; V7-03 intake; V7-04 overlap; V7-05 freeze and approval. Compare development baseline, admitted pair and non-admission as distinct cases.

### Error Handling and Logging

INFO: source ID, lane, case counts and admission. DEBUG: safe hashes and declared differences. WARN: drift, missing evidence, invalid scope or blocked controls. Do not emit case bodies, prompts, secret values, raw tool arguments or personal paths.

### Tests

Apply the [Offline Execution Guard](index.md#offline-execution-guard); exact selection:

```sh
timeout 90s env -u DEEPSEEK_API_KEY .venv/bin/python -B -m pytest -q -p no:cacheprovider -rs \
  --basetemp "$EVIDENCE/tests/phase-01" -m 'not network' \
  tests/benchmarks/test_workflow_matrix.py::test_schedule_is_declared_and_order_alternates \
  tests/benchmarks/test_workflow_matrix.py::test_conditions_match_for_pair_and_capture_effective_settings \
  tests/benchmarks/test_workflow_matrix.py::test_fixture_setup_failure_retains_arm_row \
  tests/benchmarks/test_workflow_matrix.py::test_duplicate_selectors_are_rejected_before_execution
```

Record the exact passed/skipped/failed summary; any skip among these required nodes is a failed control, not a pass. In scratch, compare identical frozen hashes, then change only the candidate config pin, only the protected oracle pin, and reuse one development case identity as a validation case; each mismatch must refuse admission. Read the actual V7-03/V7-04 closeouts into the no-candidate control and confirm no real cell key is issued.

### Acceptance Criteria

All required development controls pass with no skips, facts are bound to source, and the admission result explains exactly which lanes can run. No configuration grants additional authority.

### Verification

Recompute the freeze SHA-256 before Phase 2 and confirm only the expected development keys are scheduled on current evidence. A failed required control prevents Task 1 completion.

## Phase Risks and Mitigations

- Rollback: invalidate the digest and quarantine derived scratch observations together; retain native checkpoints and approved baseline untouched.
- Estimated overhead: 20–35 operator minutes, at most 90 seconds of tests; zero live provider tokens and USD 0 provider spend. Real-run bounds are unavailable and must be approved before scheduling.

## Phase Completion Checklist

- Reconciled provenance, non-admission and verification results appear only in the index; update Task 1 after verification.
