# Phase 3: Verify independent resume and reconstruction cost

Plan: [index.md](index.md)
Tasks: 3
Depends on: Task 1. Run the baseline first; run candidate parity against Task 2 if its fix is retained.

## Objective

Measure the cost of reconstructing a runnable stage in another process and prove parity with uninterrupted host operation at a supported handoff. Prove that uncertain effects fail closed.

## Current-Code Evidence

| Path | Symbols / relevance |
|---|---|
| `tests/cli/test_feature_context_e2e.py`, `tests/integration/test_cli_parity.py` | Existing review-resume and paired CLI/service fixture patterns. |
| `tests/workflow/test_orchestrator.py`, `tests/cli/test_feature_recovery_e2e.py`, `tests/worktree/test_manager.py` | Existing interrupted PLAN, unconfirmed patch, interrupted VERIFY and cleanup fault coverage. |
| `src/lean_weave/benchmark/offline.py`, `src/lean_weave/benchmark/results.py` | `prepare_case`, `ContentShadow`, scripted transport, `project_request_components`: offline prompts and receipt splits. |
| `src/lean_weave/metrics/jsonl.py`, `src/lean_weave/workflow/stats.py` | `reporting_snapshot` and existing workflow stats; keep unavailable and unresolved data explicit. |

## Files to Change

Modify `tests/cli/test_feature_recovery_e2e.py` only for the independent-process case and bounded measurement driver; add verified totals and dispositions to the bundle's `index.md`. No production, installed benchmark, or formal release tooling changes.

## Task 3: Demonstrate process-independent parity and bounded reconstruction cost

### Intent

Show that an independent process needs the same durable state and trusted inputs as native resume, without copying an in-memory object, vendor profile or conversation.

### Implementation Steps

1. Freeze `multi_file_feature` and `verify_then_repair` manifests, check/oracle IDs, approved read/write paths, model settings, and the exact transport schedule. Run default V1 and strict V2 (`workflow_mode: v2`, dependency coverage enabled, no fallback). Use scratch checkouts and HOME/XDG roots. For `multi_file_feature`, use the PLAN and edit tail from `success_script`; for repair, use the broken `VALUE =` patch, final response, verification-triggered `VALUE = 2` patch, and final response from `test_matched_verify_then_repair_parity`. Assert the repair arm actually executes RETRY and blocking verification.
2. Compare one process with two using the same review pause, CLI calls via `invoke_cli`, script boundaries and approval inputs. In each `sys.executable` child, install `bind_feature_session` and `install_gateway_transport` locally before invoking the CLI, and require the scripted provider seam; fixture checks run under the existing test isolation path. Use `ContentShadow` from the current managed worktree to reconstruct only the response script. Transfer the feature ID and operator config reference, plus the existing approval capability over an anonymous pipe; never copy provider/session objects, past messages or source snapshots to the second process. For V3, reuse the CLI/service parity tests and assert a new scoped `FeatureService.resume` returns `review_pending` with zero additional dispatch; a new `review_challenge` reads the existing gate and does not mint a replacement. `decide_review` consumes the valid challenge and rejects reuse.
3. In a separate scratch crash lane, block inside the scripted transport handler after the workflow's `pending_effect` and attempt reservation are readable on disk; signal a pipe barrier and kill/reap only that child before returning a reply. Reopen in a fresh process. Assert zero additional sends, edits and checks, no released reservation, and the existing `unresolved_effect`/inspection disposition. Allow expected attempt closure or interruption fields to change; compare target-file hashes, effect counts, marker identity and reserved/journal accounting instead of requiring byte-identical control. Use existing injected tests for applied-patch and verification publication faults and for corrupt, wrong-checkout, cancelled or archived routes.
4. Require equal terminal status and mandatory checks, passing fixture oracles, equal touched paths and exact final bytes, no repeated effects or PLAN, no extra sends/retries across the clean handoff, and no raw tool turns/responses persisted. Bind critical source/anchor evidence to the applicable outbound request before its edit, not a substring anywhere in the run. Treat absent gates or proof as failed/unavailable evidence; do not loosen default or strict packing. Verify Task 2 canaries separately from ordinary parity and legacy review capability.
5. Report per fixture and mode: checkpoint bytes at the pause, cold resume wall time, start-to-first-send time (child launch recorded separately), first post-resume request bytes and estimated input, whole-task input estimates for all sends, scripted input/output/cache/reasoning usage separately, and total sends/retries/checks and non-released charge. Correlate each transport attempt with actual stage and existing journal data; use `project_request_components` for matching captured attempts, and label absent calibration/components unavailable. Measure equivalent clean-boundary lanes with two repetitions in continuous–independent–independent–continuous order. Crash recovery reports refusal and booked spend separately; its intentionally unmatched calls are excluded from parity/cost comparisons. No actual provider usage or paid savings claim.

### Required Interfaces and Contracts

- Existing `FeatureSession.start`/`resume`, `FeatureService` scope/decision and `JsonCheckpointStore` remain authoritative. Test child input is trusted fixture name, scratch root/config, feature ID and approval input; output is sanitized counters and verdict only. Pass temporary approval capability through an anonymous pipe, never in an evidence file.
- Preserve all existing limits. V2 rebuilds per-stage context from freshly admitted current-task source; old expansion receipts are process-local and invalid on re-entry. Scope, output cap, closure/anchor proof and fallback are not relaxed to reach parity.
- Only private scratch tests exercise actual cleanup after terminal state. Keep existing retention: no new GC command, archive TTL, job or orphan deletion. A scratch archive retaining a journal remains available through existing read-only projections.

### Requirement Evidence

Original Request items 4–5 and verification; ADR-002/003/004/005. Tie each refusal to the tested case. Document the distinction between a known reviewed pause, a caught interruption, and unknowable crash outcomes.

### Error Handling and Logging

Each child has a 15-second deadline and bounded pipe output; terminate/reap scratch children on deadline. Report child status, stage, measured counts and fixed failure codes only. Reject startup if the test transport is missing; do not invoke the helper fallback that can run `uv` or any live provider.

### Tests

Use the existing pytest environment and private `tmp_path`; run the positive and negative cases above. Check journal totals and actual mock transport counts. Compare pre/post workspace bytes and preserved charges for zero-effect failures; only require checkpoint byte identity on read-only or explicitly no-write refusals.

```sh
.venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/cli/test_feature_context_e2e.py tests/cli/test_feature_recovery_e2e.py \
  tests/integration/test_cli_parity.py tests/workflow/test_orchestrator.py \
  tests/workflow/test_context_expansion.py tests/worktree/test_manager.py \
  tests/retrieval_dependencies/test_dev_eval.py
```

### Acceptance Criteria

Clean paired lanes pass without replay or hidden host inputs. A killed or stale lane refuses safely and keeps spend/effects consistent. The result contains bounded reconstruction measurements with a named local estimator or an explicit unavailable disposition. Regressions or missing required evidence block retention.

### Verification

Run the suite with a 180-second outer bound and retain only sanitized measurements. A passing suite verifies implementation behavior. The matched measured lane is a separate internal benchmark result; formal release certification is outside this plan.

## Phase Risks and Mitigations

- Child crashes can be timing-dependent. Synchronize at durable publication and assert marker presence before killing only the spawned scratch child.
- Rollback: withdraw only the added test/driver if invalid; keep existing tests and record unavailable evidence. No production data changes.
- Estimated overhead: zero expected added model sends, persisted fields or paid spend; positive local estimates should match at equivalent requests. Resume costs one additional process start and a cold live proof; measure separately, with a 15-second child bound rather than inventing a measured latency.

## Phase Completion Checklist

- Record parity and crash verdicts separately from measurements in `index.md`.
- Mark the task complete only after the required lanes have verified outcomes.
