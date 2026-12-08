# Phase 03 — Safe Interrupt, Resume and Graph Checkpoints

**Parent:** [index.md](index.md) · **Task 3** · **Status: blocked pending approved Tasks 1–2**

## Objective

Add optional LangGraph interruption and checkpointing without replacing authoritative `FeatureState`/`StateStore` or violating recovery/idempotency guarantees.

## Hard Gate

Requires an explicitly approved ADR, a completed and verified Task 2, and an approved per-workspace storage policy. Record that storage approval in the ADR amendment/successor or an explicit operator decision note, including the graph checkpoint path, retention, and size bound. Otherwise make no edits.

## Existing Evidence / Interfaces

- `StateStore` (`src/lean_weave/contracts/state_store.py`), `JsonCheckpointStore` (`src/lean_weave/workflow/state.py`), `CheckpointEnvelope`, `FeatureState`, and the private `ControlRecord`.
- Durable identity fields: `workspace_identity(root)` (returns `sha256:<64hex>`), `CheckpointEnvelope.feature_id`/`workspace`, `ControlRecord.pinned_head`, `ControlRecord.authority_digest`, and `ControlRecord.mode`/`review_gate`/`continuation`.
- Effect and budget markers: `ControlRecord.pending_effect`, `applied_effect`, `inflight_stage`, `EffectKind`, `PendingEffect`, `TaskSpend`, and the JSONL budget ledger.
- Public `resume(feature_id, decision)` and `run_feature(feature_id, request)` behavior in `MinimalWorkflowOrchestrator`; there is no monotonic `FeatureState` revision counter, so resume identity must not depend on a non-existent "state revision."
- Existing worktree identity, workspace root boundaries, single-writer lease, symlink checks, and approval/authority checks.
- Current LangGraph interrupt and `Command(resume=...)` API, actual installed version.

## Proposed Files to Change (Conditional)

- `src/lean_weave/workflow/langgraph_checkpoint.py`
- `tests/workflow/test_langgraph_checkpoint.py`
- Minimum necessary adapter integration changes.
- `pyproject.toml` and `uv.lock` for the approved optional graph extra; name the production extra explicitly (for example `orchestration`) rather than relying on the `spikes` group by accident.
- `tests/test_dependency_policy.py` and `tests/cli/test_feature_e2e.py` for default-install and import isolation.

## Ordered Work

1. Define safe interrupt boundaries and ensure no mutating operations precede a potentially replayed pause within a node.
2. Derive the graph thread key from the durable pair `(workspace_identity(root), feature_id)`. Persist and validate `CheckpointEnvelope.workspace`, `feature_id`, `state.feature_id`, `state.version`, `ControlRecord.pinned_head`, and `ControlRecord.authority_digest`; reject any mismatch before continuing.
3. Keep `StateStore` authoritative for business workflow state, effect markers, approvals, and budget usage; the graph saver tracks only its routing cursor. Never write product state only into the graph checkpoint.
4. Implement an in-memory test saver and an optional workspace-contained SQLite saver. Place the SQLite file under `<state_dir>/workflow/` with the same containment, no-symlink, owner-only, and bounded-size rules as `JsonCheckpointStore`; do not apply the 1 MiB JSON checkpoint cap blindly, but define and test a separate bound.
5. Wrap `interrupt()` and `Command(resume=...)` behind the existing public resume interface. Resume payloads must pass the same review/approval and budget checks as the minimal driver.
6. Reject stale, cross-feature, cross-worktree, authority-drifted, or unauthorized resume payloads. A changed `pinned_head` or `authority_digest` fails closed.
7. Reconcile the graph cursor with authoritative state after crashes; fail closed on `inflight_stage`, `pending_effect`, or `applied_effect` ambiguity.
8. Prevent duplicate file edits, repeated completed stages, and budget reset on checkpoint restart. Preserve cancellation-marker behavior.
9. Add the optional extra without changing default-runtime dependencies; verify the default CLI still imports no `langgraph` module.

## Errors and Logging

Typed results/refusal codes for stale state, ambiguous mutation, approval invalidation, budget exhaustion, checkpoint corruption, and identity mismatch. Log only checkpoint IDs, feature/workspace identity, pinned head, authority digest, and non-sensitive refusal labels; never resume payloads, prompts, or secrets.

## Tests / Verification

- In-memory safe pause/resume.
- SQLite fresh-process round trip under the contained state directory.
- Crash before/after effect marker and save boundaries.
- Lease/stale identity and cross-workspace prevention.
- Identity mismatch tests for `workspace`, `feature_id`, `pinned_head`, `authority_digest`, and envelope/state disagreement.
- SQLite containment, symlink rejection, owner/permission, and size-bound tests.
- Duplicate-effect and cumulative budget preservation.
- Default install and default CLI import remain graph-free; optional extra is present only when selected.

## Acceptance Criteria

Checkpointing does not become a second business-state store; graph identity is derived from existing durable fields, not a new revision counter; resume obeys existing approvals, cancellation, and budgets; storage is contained and bounded; uncertain effects are never replayed automatically.
