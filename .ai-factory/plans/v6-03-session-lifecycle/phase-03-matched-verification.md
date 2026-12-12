# Phase 3: Run matched checks and measure eligible lanes

Plan: [index.md](index.md)  
Tasks: 3  
Depends on: Task 1 conditions freeze. Task 2 is required only for a gated simulator lane.

## Objective

Use the same task, checkout, effective model and mandatory checks to separate recoverability, local overhead, and real whole-task cost. Leave unavailable arms visible.

## Current-Code Evidence

| Path | Symbols or section | Evidence |
|---|---|---|
| `tests/cli/test_feature_recovery_e2e.py` | `test_independent_process_resume_parity_and_cost`, `test_cross_process_crash_refuses_without_replay` | Same review boundary and isolated CLI children; repair and uncertain-effect negative controls. The same-host arm uses a new transport at re-entry. |
| `src/lean_weave/verify/runner.py`, `workflow/orchestrator.py` | `ApprovedChecksRunner.run`, `_verify_stage`, existing repair attribution | Current-source fixture checks with trusted approvals and isolation; a successful edit or turn never confers a verdict. |
| `tests/workflow/test_stage_context_packages.py`, `tests/workflow/test_context_lifecycle.py`, `tests/retrieval_dependencies/{dev_baseline.json,test_dev_eval.py}` | `test_baseline_stock_v2_positive_anchor_and_import_closure`, denied-target characterization, strict refusal, frozen development gate | Real anchor/closure witnesses; `ready` alone is insufficient. |
| `tests/integration/test_cli_parity.py`, `tests/integration/test_control.py` | CLI/service shared path and strict review/cancel behavior | Protect the V3 fallback, no review capability transfer, no replay. |
| `tests/adapters/mcp/test_parity.py` | `_assert_accounting`, `_attributed_sources`, `test_attribution_requires_matching_source_before_first_patch` | Existing evidence pattern: align observed sends and journal segments, then bind path and exact source in the same send at or before the first effect. Reuse the pattern; MCP coverage does not stand in for a lifecycle lane. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `.ai-factory/plans/v6-03-session-lifecycle/index.md` | Update in execution | Record frozen schedule, outcomes and evidence labels. |
| `tests/benchmarks/test_session_lifecycle_policy.py` | Use only if created by Task 2 | Process its bounded inputs from approved projections; no new native harness. |
| Existing named test and packaged fixture paths | Read/run | Keep the fixtures, prior plans, release scripts, and acceptance thresholds intact. |

## Task 3: Verify matched outcomes and report cost coverage

### Intent

Verify the existing owner boundary independently of any agent's conclusion. A missing or refusing alternative remains part of the schedule.

### Implementation Steps

1. Reuse `test_independent_process_resume_parity_and_cost` to characterize V3’s native host-continuity vs clean process re-entry at the same approved PLAN→IMPLEMENT boundary in order continuous–independent–independent–continuous. Both hosts reconstruct native context: label these as two observations of the native hybrid baseline, never as two transcript policies. This test's approval is a throwaway fixture capability passed in subprocess argv on resume; do not repurpose that path for real capabilities or export it. Record source, effective model, gate, final bytes, verifier and native lifecycle parity before comparing local overhead.
2. Freeze the cohort using `src/lean_weave/benchmark/fixtures/manifests/{multi_file_feature,verify_then_repair,bug_fix}.json` and the corresponding packaged `trees/`, `edits/` and approved `oracles/` under that fixture root. Require V1 multi-file and verification-triggered repair success, plus strict V2 multi-file with existing dependency caps (depth 1, 8 definitions, 512 tokens). Strict V2 repair after `VALUE =` is an expected `context_insufficient` refusal with no check/retry and is ineligible for success-cost comparisons. `bug_fix` is the uncertain-effect negative control, not a success pair. Keep supported rows grouped by context mode; do not mix V1 repair with V2 multi-file to claim a strict-V2 aggregate.
3. For already available approved `persistent`/`fresh`/`hybrid` receipt cohorts, pair by task/source and starting tree digest, fixture/check/approval contract, effective model **and backend/route** and version, thinking/tool/limit settings, retry and check budgets, operator review mode and boundary, price regime, and repetition. Require equivalent isolated starting checkouts and record known repository-cache and provider-prefix carryover. Preserve original acquisition order and timestamps; never sort historical observations into a planned order. For a separately authorized future trial, preassign `persistent → fresh → hybrid`, then `hybrid → fresh → persistent` (two arms: `A → B → B → A`); this balances position but does not eliminate prefix carryover. Keep missing arms unavailable and match unchanged eligible V3 as a control. Uncontrolled historical observations can describe costs but cannot establish a rollout advantage when order or carryover plausible enough to change the verdict is unaccounted for. No live dispatch, external session reads or receipt acquisition in this task.
4. Use the trusted verifier and existing fixture oracle over current source, without implement dialogue, claimed output, reused results from a different revision, or agent/tool approval. In the existing V6-02 lane, use the orchestrator's blocking VERIFY and RETRY observations plus the final on-disk oracle assertion. These establish scripted repair control flow and final correctness; they do not prove every individual check executed at both revisions. For any candidate, require check IDs/results tied to both source revisions when repair is involved and zero VERIFY model sends independently accounted for. Correlate exact path plus source/anchor/required closure with the same applicable request before the corresponding effect (including a request whose response proposes that effect); catalog tests or final bytes alone cannot prove delivery. Reuse the frozen `dev_auth/auth/routes.py` anchor/import-use, `auth/session.py::login` target, and `tests/test_session.py` witness for regression checks; missing/denied/stale proof fails candidate eligibility even if a pack says `ready`. Keep dependency-development gates unchanged.
5. Show each arm and the count of scheduled, executed, refused, succeeded, failed and unavailable runs. For comparable complete cohorts, report total task-attributed spend across the schedule (including failed or retried attempts) divided by verified successes and per-task paired deltas, with no result for zero successes or unknown required coverage. Separate logical calls, transport attempts/retries, workflow repairs, billed vs tariff-derived cost, cache hit/miss and output with reasoning subset. For `V6_02_INDEPENDENT`, compare `resume_invoke_ms` on both sides; report `resume_process_ms` separately where present and never subtract one timing window from the other. Use its available checkpoint bytes, stage/sends and estimates. Mark whole-task wall time, human-wait split, per-check history and per-send source delivery unavailable wherever the producer did not capture them. Local estimates and index-cache metrics explain overhead, not dollar savings. The offline run dispatches no live model requests.

### Required Interfaces and Contracts

- Use `prepare_case`, `ScriptedTransport`, `run_oracle`, `reporting_snapshot` and `project_attempt_evidence` through existing tests/tools. For model/tariff joins take requested/returned model and attempt identity from the snapshot, not the reduced projection. Do not use `project_attempt_evidence["logical_calls"]` to distinguish logical calls from transport retries; where identity and coverage are available, count distinct dispatched `request_id` values, unique attempt identities, and retry ordinals separately. Its `checks_observed` is a count of verify observations, not of individual check executions. Treat scripted counters and estimates as separate evidence classes.
- No counterfactual cost assignment to an unobserved strategy; no green aggregate for an unavailable arm or a missing verifier. Score a passing negative control separately from task success.

### Requirement Evidence

Original Request items 3–5 and Verification and acceptance; ADR-002/004/005; V6-01 frozen anchor/closure gate and V6-02 recovery receipt. Cover clean review, successful repair, strict refusal, uncertain stop, model final text without independent check success, and terminal/cancel idempotence.

### Error Handling and Logging

Record safe fixture/profile labels, check counts, outcome, timings, coverage and stable refusal categories. Missing isolation, check or trustworthy model/price identity is ineligible or unavailable with a reason. Keep raw source, stderr, full provider requests and review values out of evidence.

### Tests

Run with the installed interpreter and private pytest scratch:

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider \
  tests/cli/test_feature_recovery_e2e.py tests/integration/test_cli_parity.py \
  tests/integration/test_control.py tests/workflow/test_context_lifecycle.py \
  tests/workflow/test_stage_context_packages.py tests/retrieval_dependencies/test_dev_eval.py \
  tests/benchmarks/test_workflow_context.py
```

Keep network checks and live adapters off. If Task 2 landed, run its focused module too.

### Acceptance Criteria

The prescribed native rows preserve exact same-feature authority, mandatory checks and scoped re-entry. Outcomes, coverage and missing arms are explicit. A paired result about runtime costs requires actual paired data; scripted parity and counters cannot qualify.

### Verification

Check report totals against dispatch counts where independently observed, align verification to post-edit sources, and check V1/V2 rows separately. The strict refusal and crash lanes cannot appear as successful or zero-cost arms. Record suite status and evidence class separately.

## Phase Risks and Mitigations

- Rollback: reuse stock tests and drop only test-local projections/scratch. No config, checkpoint, receipt ledger, or release gate change.
- Overhead estimate: 0 new model tokens, $0 spend; budget up to 180 seconds locally for the named suite and up to two repetitions per arm/fixture for admitted observations. Timed offline observations include interpreter startup; historical V6-02 reports about 0.65–0.80 s for fresh-process resume on eligible fixtures, no universal claim.

## Phase Completion Checklist

- Record correctness, local measurements, and real-cost availability as separate outcomes.
- Update only the index progress entry.
