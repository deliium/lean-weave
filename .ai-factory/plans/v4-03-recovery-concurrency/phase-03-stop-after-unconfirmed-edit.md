# Phase 3: Stop when patch confirmation is uncertain

Plan: [index.md](index.md)  
Tasks: 3  
Depends on: Tasks 1 and 2 and explicit approval to implement the narrow native fix.

## Objective

Once a patch has committed, a failure to persist its confirmation must stop the same feature before another tool, provider round, check, retry or terminal success. Keep the original effect identity and spent budget available for inspection.

## Current-Code Evidence

| Path | Symbols and behavior |
|---|---|
| `src/lean_weave/workflow/orchestrator.py` | `_clear_effect` replaces the live guard before `_persist`; `_run_tool_stage.after_patch` then calls the opt-in V2 `note_patch`. The unconfirmed branch carries a pending guard when present but currently synthesizes one even when the original applied guard survives. `_budget` and tool-loop guard callbacks share the live control. |
| `src/lean_weave/workflow/tools.py` | `_apply_patch`, `AfterEffect`, `ToolCallResult`: executor-side uncertain file durability already returns `committed_unconfirmed`; confirmed file write plus failed checkpoint callback does not. |
| `src/lean_weave/workflow/tool_loop.py` | `run_tool_loop` exits immediately on `ToolCallResult.unconfirmed`; existing path needs no separate retry rule. |
| `tests/workflow/test_orchestrator.py`, `tests/cli/test_feature_recovery_e2e.py` | Existing JSON checkpoint, mock provider, accepted edit, continuation and CLI uncertain-file fixtures. |

## Files to Change

| Path | Required change |
|---|---|
| `src/lean_weave/workflow/orchestrator.py` | Make committed-patch guard promotion save-first in `_clear_effect`; reuse an existing applied guard in `_run_tool_stage` if there is no pending guard. |
| `src/lean_weave/workflow/tools.py` | Use the existing unconfirmed result for a committed patch whose confirmation callback raises. |
| `tests/workflow/test_orchestrator.py` | Add focused full-driver regression with real fixture patch and injected confirmation-save faults. |

## Task 3: Preserve the original guard and stop after confirmation failure

### Intent

Close the reproduced native gap without adding external recovery or a new effect lifecycle. Distinguish bytes committed in the worktree from the workflow's durable acknowledgement.

### Implementation Steps

1. Add the failing regression first. In `test_orchestrator.py` use `_orchestrator`, `_plan_response`, `MockLLMProvider` and `ScriptedRunner`. Include an exact approved patch using the fixture revision, followed by a `read_range` spy in the same batch and an available further scripted turn. Capture the operation ID from the persisted pending marker. Inject `StateError` only when the candidate promotes that operation to applied, before or after calling the real save. In each case test a writable interruption and a persistent write failure through interruption. Do not fault the initial marker or model round debit. Include a two-edit case in one tool batch: confirm the first patch, use its resulting file revision for the second, then fail the second confirmation before publication and allow the interruption save.
2. In `_clear_effect`, after its existing identity checks, create a candidate `control.model_copy(update={...})` with `applied_effect` equal to the confirmed copy of the original pending patch, and `pending_effect=None`. Call `self._store.save_checkpoint(self._require_state(), candidate)` before promoting those two fields in the same live `control` instance. Preserve object identity for the active `WorkflowBudget`. On exception leave the original pending guard and prior applied evidence intact in memory; let the exception reach `_apply_patch`. Preserve the noncommitted and non-patch behavior.
3. In `_apply_patch`, when an `apply_patch` success commits and `_after_patch(operation_id, True)` raises, return the same `ToolCallResult(status="committed_unconfirmed", committed=True, unconfirmed=True)` shape already used for file durability uncertainty, with its bounded existing patch-result projection. Use the existing stop in `run_tool_loop`. Keep `note_patch` after confirmation in `_run_tool_stage.after_patch`; a V2 callback failure there must also stop the round. In `_run_tool_stage` synthesize a fallback marker only when neither pending nor applied evidence exists. If confirmation succeeded and the V2 callback then failed, preserve the exact applied guard and interrupt without inventing a pending ID. Do not retry the callback, fall back to V1, or roll back the edit. Successful acknowledgements and uncommitted tool errors retain their behavior.
4. Reload with a fresh orchestrator and store. Compare durable evidence **before** resume (which may update the native reason or telemetry), then verify no redispatch, no further debit and retention of the original operation evidence. Use the table below for the distinction between lost acknowledgement and persistence loss.

### Required Interfaces and Contracts

Keep `ToolCallResult`, `ControlRecord`, `FeatureState`, journal formats and `FeatureService` v1 unchanged. No new reason enum or status. "Committed" describes the executor's effect; "unconfirmed" prevents acknowledging it as a completed workflow step. Resume is permitted only via existing positive evidence; a pending/applied guard is never cleared to retry on operator request.

| Fault | Last readable checkpoint after exit | Expected behavior |
|---|---|---|
| Confirmation fails before or after replacement; interruption saves | Original pending ID; prior applied guard if a prior patch succeeded; `committed_unconfirmed` | Native interruption; service `inspection_required`. Even when confirmation was published but its acknowledgement was lost, the later conservative interrupt keeps the original pending ID. |
| Confirmation fails before replacement; interruption cannot save | Original pending ID and prior applied guard if present | Existing store error propagates; guarded native resume refuses dispatch. |
| Confirmation replacement succeeds but acknowledgement and later saves fail | Original ID in `applied_effect` | Existing store error propagates; native resume uses `manual_inspection`, not a second dispatch. |
| V2 `note_patch` raises after confirmed publication | Original ID in `applied_effect`, no synthetic pending guard | Interrupt with `committed_unconfirmed`; no packed rebuild, new send, or V1 fallback. |

### Requirement Evidence

Original Request work items 1, 3 and 5, ADR-002/004, V4-01 §4.3 and Phase 1 reproducer. Existing executor unconfirmed-durability and passed-verification fixtures exercise the two adjacent supported branches.

### Error Handling and Logging

Use a single fixed `post_commit_callback_failed` warning for the committed-result callback exception: `WorkflowTools` cannot tell which part of that callback failed. Reuse the existing `committed_unconfirmed` loop/interrupt diagnostics; leave the uncommitted-result marker-clear diagnostic unchanged. Preserve normal INFO success only when the callback succeeds. No exception text, patch, prompt, credentials, route path or data dump. Neither cancellation nor generic stage retry may erase the unresolved edit.

### Tests

- In each injected branch, assert the expected file bytes and exact patch-effect count (one edit in the basic case, two distinct edits in the two-edit case), no later same-batch tool dispatch, two mock-provider rounds including plan, no verification call, no task success, and no repeat edit or send on fresh resume. Snapshot `ControlRecord.plan_spend` and `task_spend` after model settlement but before confirmation and compare to reloaded debits; `MockLLMProvider` is not gateway journal evidence. In the two-edit case require the first operation's applied ID and the second's pending ID to remain distinct. For persistent failure, require `StateError` on the attempted interruption, then remove the fault to inspect the last durable checkpoint. Phase 4 exercises the V2 post-confirmation callback and actual gateway journal.
- Keep the successful patch, existing uncertain-file and repair behavior green. Use the same namespace and installed interpreter as Phase 1. The focused command is:

```sh
timeout 60 .venv/bin/python -m pytest -o addopts= -p no:cacheprovider -q -rs \
  tests/workflow/test_orchestrator.py tests/workflow/test_tools.py \
  tests/cli/test_feature_recovery_e2e.py
```

### Acceptance Criteria

Regression fails on HEAD's ordinary-commit path and passes with the fix. Acknowledgement loss cannot advance the batch, run verification, replay, lose admitted accounting, or become feature success. Ordinary confirmed commits retain their baseline behavior.

### Verification

Run the focused command, then Phase 4 compatibility checks. Compare guards and counters on the fresh store in tests; an ultimately passing check is not evidence that dispatch was safe.

## Phase Risks and Mitigations

- Rollback: revert the narrow code/test change as one reviewed unit if needed. No schema or route migration. Preserve unresolved guards and worktree bytes; affected runs stay blocked under the prior readers. Rolling back re-exposes the confirmed defect for new runs, so stop affected workflows before downgrading.
- Overhead: one in-memory control copy per confirmed write and the same number of successful-path checkpoint writes. Failure path uses the existing interruption write, sends no extra prompt and has $0 cost in regression. Production token/spend impact is unmeasured.

## Phase Completion Checklist

- Observe red then green on the regression; confirm normal and interrupted readers use existing wire contracts.
- Update Task 3 only in `index.md`.
