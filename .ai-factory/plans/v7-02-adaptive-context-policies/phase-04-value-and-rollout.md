# Phase 4: Value decision and rollback contract

Plan: [index.md](index.md)  
Tasks: 4  
Depends on: Tasks 1–3 and their verified outcomes, including skips where applicable.

## Objective

Close the plan with a traceable reuse/NO-GO decision, or support a separate opt-in proposal if evidence eventually warrants one.

## Current-Code Evidence

| Path | Symbols / evidence | Why it matters |
|---|---|---|
| `.ai-factory/plans/v7-01-economic-baseline/phase-04-break-even-and-disposition.md` | Complete billed dollars, rate coverage, measured-input break-even | Prior audit has no real matched totals; unknown cannot become zero or a savings claim. |
| `src/lean_weave/workflow/orchestrator.py`, `src/lean_weave/workflow/context_lifecycle.py` | `MinimalWorkflowOrchestrator`, `WorkflowContextAdapter` | The context owner is the only possible future activation seam; execution and verification authority remain native. |
| `src/lean_weave/config/models.py`, `tests/workflow/test_context_lifecycle.py` | Existing V1, strict V2 and V2 with fallback; default and refusal tests | No config or migration is needed to revert an isolated study. Existing fallback retains its narrow semantics. |
| `tests/integration/test_cli_parity.py`, `tests/adapters/mcp/test_parity.py` | Native parity and source-coverage notices | Existing control path still behaves the same; no client-driven selection. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `$EVIDENCE/disposition.json` | Create externally | Separate verification, local screen, real economics, release and runtime decisions. |
| `.ai-factory/plans/v7-02-adaptive-context-policies/index.md` | Update during execution | Status, measured evidence digests and documentation checkpoint. |

## Task 4: Apply value gate and close disposition

### Intent

Avoid adding product machinery until it shows a defensible whole-task benefit over fixed policies.

### Implementation Steps

1. Reconcile all scheduled rows and negative controls. If valid evidence shows an existing fixed strategy covers the gap, record `already_covered`; if a valid comparison fails the candidate's quality or local-work screen, record `no_go`. A screen pass can only be `proposal_candidate`. A failed mandatory control (such as an existing regression test), source drift, invalid receipt, or interrupted claimed collection is an incomplete or failed verification, even while runtime remains NO-GO. Distinguish legitimate non-admission (no safe gap, or no held-aside cohort before claim) from a broken admitted run. Do not check off a blocked/failed task or turn it into a verified skip.
2. Keep economics `not_evaluated` on the currently available evidence. A separately approved optional readiness evaluation must use a new predeclared real paired cohort and the V7-01 denominator: start with the same task scenarios and exact verifier/oracle/scope/approval; require zero fixed-to-candidate verified-success regressions and no additional check omissions, unaccounted sends/retries, or scope effects. Bind required approved checks and the oracle to the stable accepted tree. Include **all** attributable attempts, restarts and repairs, failed or successful, with positive transport-to-journal equality; retain repeated observations separately from distinct scenarios. Compare against the best quality-eligible fixed strategy over the full schedule, with no post-hoc matched subset. Require either more verified successes at no greater total billed cost and no greater processed tokens, or the same verified success at lower billed cost without increasing processed tokens. Both require complete totals, measured non-provider overhead and positive break-even at a precommitted plausible volume under V7-01. Report local wall/CPU/memory/storage and operator burden separately unless an agreed model prices them. Quotes, scripted usage and shorter prompts are not eligibility evidence for activation.
3. Record the future rollout boundary only if the evidence permits a proposal: explicit opt-in at `WorkflowContextAdapter` behind an existing workflow-owned configuration boundary, with no public SDK contract or approvals change. A separate approved activation plan must demonstrate instant revert to the unchanged fixed policy on the next attempt, without state/schema migration and without interrupting or replaying in-flight effects. Off means no selector construction or I/O. Preserve V1 default, strict V2 refusal and fallback-capable V2’s existing pre-dispatch IMPLEMENT `no_relevant_source` exception. No flags, new delivery path, docs release or production changes are authorized in this bundle.
4. Update the index with completion evidence and the configured documentation checkpoint. If audit/test-only, record that there is no retained product behavior to document. No governance or formal release-tooling edits.

### Required Interfaces and Contracts

- Receipt: `plan_verification`, `local_screen`, `real_economics`, `runtime_disposition`, `external_release`, `reason`, `upstream_receipt_hashes`. `plan_verification`: `pass` for completed controls plus applicable verified skips; `failed` for a failed mandatory control or invalid evidence; `blocked` for a missing prerequisite, source drift or incomplete admitted collection. `local_screen`: `passed_screen`, `failed_screen`, or `not_evaluated`. Keep `real_economics=not_evaluated` for this bundle. `runtime_disposition`: `already_covered`, `no_go`, or `proposal_candidate`; none authorizes activation. `external_release` is `out_of_scope`.
- Evidence provenance must distinguish scripted scenario success, required-source probe success and real verified coding-task success. Missing usage, billing or completeness stays explicitly unavailable. Reuse the provider ledger and existing verifier; no secondary usage or task-state store.

### Requirement Evidence

Original Request work 5, decision gate and Ultra requirement 8; ADR-002/004/005 and `.ai-factory/RULES.md`; V7-01 break-even contract; V6-01 native retention NO-GO.

### Error Handling and Logging

INFO: aggregate disposition by evidence type; DEBUG: input digest and count only; WARN: coverage mismatch or unavailable data. No fixtures, costs joined to identifying account data, prompts or credentials. Failure of a prerequisite cannot be converted to pass or an activation recommendation.

### Tests

```sh
.venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/workflow/test_context_lifecycle.py tests/workflow/test_context_expansion.py \
  tests/integration/test_cli_parity.py tests/adapters/mcp/test_parity.py
```

Expect existing behavior, including strict refusal and legacy V1 source-coverage notices. Review test-only scope with `git diff --name-only` and `git status --short`; no source, acceptance gate, formal release evidence, or config changes should be attributable to this plan.

### Acceptance Criteria

Disposable pilot and existing controls verify or fail explicitly, with no forbidden changes. A documented NO-GO/reuse can close applicable tasks only when mandatory controls verify. An absent optional cohort can be a verified skip; a broken freeze or failed prerequisite cannot. No real benchmark or external certification claims are derived from plan checks.

### Verification

Check that the disposition links to the exact admission/freeze/scoring receipts available for its branch, that no results from a skipped cohort are presented, and that the explicit fixed policy is available with no migration.

## Overhead and rollback

Estimated ≤2 minutes for targeted offline tests and about 20 minutes of operator reconciliation; zero provider calls/tokens/charges in scope. Production overhead is not measured. Roll back the study by not running the test or by removing only the separately introduced test file after review; stored workflow state and product defaults need no conversion.

## Phase Risks and Mitigations

Reducing average cost by refusing harder tasks corrupts the denominator. Compare the complete matched schedule, retain failures, and disallow verified-success regressions.

## Phase Completion Checklist

Task 4 disposition and documentation checkpoint are recorded; use the index as the only progress ledger.
