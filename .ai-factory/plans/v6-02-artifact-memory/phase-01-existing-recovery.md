# Phase 1: Audit existing recovery

Plan: [index.md](index.md)
Tasks: 1
Depends on: pinned HEAD baseline; V5 checked projection; V6-01 disposition review (native rollout not required).

## Objective

Establish which recovery requirements existing owners satisfy. Reproduce gaps on normal entry points before editing runtime.

## Current-Code Evidence

| Path | Symbols / relevance |
|---|---|
| `src/lean_weave/workflow/state.py` | `JsonCheckpointStore`, `CheckpointEnvelope`, `ControlRecord`: atomic checkpoint, bounded telemetry, workspace identity, lease, legacy decode. |
| `src/lean_weave/workflow/session.py`, `src/lean_weave/workflow/orchestrator.py` | `FeatureSession._resume_leased`, `MinimalWorkflowOrchestrator.resume`: fresh authority, review, cancellation, stage/effect recovery. |
| `src/lean_weave/integration/service.py`, `src/lean_weave/worktree/manager.py` | `FeatureService.resume`/`decide_review`; `WorktreeManager.cleanup`/`_archive_state`: independent scoped caller and confirmed archival. |
| `src/lean_weave/knowledge/projection.py`, `src/lean_weave/workflow/context_lifecycle.py` | `require_current`; `WorkflowContextAdapter.prepare_tool_stage`, `_round`, `_read`: live witness, bounded re-entry by the current task. |
| `tests/cli/test_feature_recovery_e2e.py`, `tests/workflow/test_state.py`, `tests/integration/test_cli_parity.py` | Existing spend, uncertain effect, corrupt/missing state, cleanup, terminal idempotence and cross-client acceptance. |

## Files to Change

No production paths. Record execution evidence and disposition in this bundle's `index.md`; temporary drivers and receipts belong under a private scratch directory. Reusable regression code is deferred to Tasks 2–3.

## Task 1: Verify the recovery overlap and reproduce gaps

### Intent

Separate durable workflow recovery, source evidence, host memory, and unsupported recovery from loss of the original checkout/control records.

### Implementation Steps

1. Confirm the execution HEAD/tree against `71dc295` and use a private archive of the chosen clean baseline. Compare against the original `6c833b9` evidence as history only. Confirm that the V6-01 compiler stays unwired, but benchmark the current native V2 task specification containing the verbatim request. Inventory the existing V3 status/result/resume/decision routes and native config/binding requirements; use the already-inspected OMP artifact only as historical host evidence. Never read an actual agent home or session file.
2. Run the existing suites below. Inventory the artifact matrix in the index against real `bug_fix`, `multi_file_feature`, `verify_then_repair` and `dev_auth` fixtures. Check that `DONE` alone means progress, while a passed required check plus its current source evidence is a verified milestone. Identify unsupported recovery states and distinguish safe refusal from missing functionality.
3. Reproduce the request and normalized-plan canaries independently in native V1 and strict V2 `bug_fix` review flows. Compare V3 request admission. Use the goal seam in `plan_completion`; also use a non-pattern exact match from a fixture-controlled `llm.api_key_env`, and probe diagnostic fields separately. Check private checkpoint bytes, temporary siblings, any fixture archives, journal, logs, and public projections. Record only Boolean presence, exit/transition, send counts and fixed reason codes. Inventory whether the review gate is published and holds a plaintext capability; do not print it or classify it as ordinary workflow text.
4. Decide against three alternatives in order: API composition and operator procedure; bounded hardening at the existing owner; separate mechanism. Qualifying parity closes the memory store as **ALREADY COVERED**. Open Task 2 for each reproduced request/plan boundary; report diagnostics, legacy cancellation republishing the current envelope, and plaintext review material separately. Preserve the full at-rest NO-GO while these blockers remain. Missing current evidence is `NOT EVALUATED`, not a pass.

### Required Interfaces and Contracts

- Another session uses the same trusted checkout, stable feature ID, and independently issued workspace or operator config; it may read `status`/`result` and resume or issue an allowed review decision. It supplies no chat or cached approval. New host credentials and approvals are still subject to the existing binding and validation.
- Invalid/missing checkpoint, unproven workspace identity, pending/unconfirmed effect and unavailable independent checkout are refusal/reporting cases. A safe resume uses only existing checkpoint/routing authority. Archive reads are terminal and read-only.
- Evidence is local: HEAD/tree, named fixture and mode, observed status and reasons, sends/checks/effect counts, credential-canary presence flags, OMP historical artifact digest and known gaps. No new state schema.

### Requirement Evidence

Original Request items 1, 3 and 5; ADR-002/004/005; V3-07 outcome and V4-02 NO-GO. Test same checkout with a fresh caller and compare with wrong checkout; audit pending/committed-unconfirmed against normal re-entry. Missing OMP proof does not block the native lane.

### Error Handling and Logging

Capture only fixture ID, mode, stage, outcome and typed reason; refuse a lane with surprising input or raw payload leakage. No runtime logging changes. On process timeout or missing installed dependency, fail the affected lane without installation or fallback to a live transport.

### Tests

Run from the pinned source using the existing environment, a private pytest temp root and a scripted/mock provider. Set `PYTHONDONTWRITEBYTECODE=1`; disable pytest cache. Cap the command at 120 seconds.

```sh
.venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/workflow/test_state.py tests/cli/test_feature_recovery_e2e.py \
  tests/integration/test_cli_parity.py tests/benchmarks/test_workflow_context.py
```

For an archive use the original environment's absolute interpreter and `PYTHONPATH=<archive>/src:<archive>`. Use `benchmarks.offline.{prepare_case,bind_feature_session,install_gateway_transport,capture_orchestrators,invoke_cli,plan_completion}` on `bug_fix` with a synthetic `sk-`-shaped canary, then check `JsonCheckpointStore` state and raw bytes. Supply the canary as request text in one arm and as `plan_completion(..., goal=canary)` with a clean request in the other. Use a private `--basetemp` to avoid stale shared pytest temp cleanup.

### Acceptance Criteria

The existing recovery disposition is supported by named cases. Both persistence gaps and the CLI/V3 intake difference are reproduced or the cause of nonreproduction is recorded per lane. Coverage claims exclude loss of checkout, OMP execution, unverified legacy state and successful replay of uncertain effects.

### Verification

Observed at `71dc295`: 31 baseline tests passed; both modes persisted the request canary without a send and persisted the plan canary after one PLAN send with a pending plaintext review gate. Diagnostics and exact custom environment matches still require execution evidence.

## Phase Risks and Mitigations

- A host resuming its own chat can mask hidden dependencies. Start a new native process in Task 3; omit agent profiles, histories and prior in-memory objects.
- Rollback: discard only private disposable probes; leave runtime, existing checkpoints, archives, Git and integrations untouched.
- Estimated overhead: zero added model tokens, sends and spend. Local test time budget 120 seconds plus up to 60 seconds for bounded canary probes.

## Phase Completion Checklist

- Record the gate disposition in `index.md` before proceeding.
- Mark Task 1 complete only after verification; leave any unavailable lane identified.
