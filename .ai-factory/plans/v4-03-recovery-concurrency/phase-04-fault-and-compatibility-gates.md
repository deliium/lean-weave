# Phase 4: Verify native fault boundaries and retain the external NO-GO

Plan: [index.md](index.md)  
Tasks: 4  
Depends on: Tasks 1–3. External scenarios remain reopening criteria, not executable claims.

## Objective

Validate the native patch against the current CLI, service and MCP shapes and review each fault boundary without upgrading internal fixture results into live or release evidence.

## Current-Code Evidence

| Path | Coverage and limits |
|---|---|
| `tests/worktree/test_manager.py`, `tests/integration/test_start.py`, `tests/integration/test_scope.py` | Git-add failure, route uncertainty, same-key race, independent repositories and sibling-checkout denial. These do not prove dynamic recovery of partial Git add or removal. |
| `tests/adapters/mcp/test_stdio.py` | Protocol cancellation, EOF while active, busy/cancel/replay, real child hard kill and reconnect with the original persisted keyed route. |
| `tests/integration/test_control.py`, `tests/cli/test_feature_recovery_e2e.py` | Single-use approval, safe/unsafe idle and active cancellation, unconfirmed edit, terminal resume and existing CLI status/result paths. |
| `tests/workflow/test_orchestrator.py`, `tests/providers/test_deepseek_crosslayer.py`, `tests/metrics/test_jsonl.py` | Native check result and guard checkpoint together; restart budget refusal before transport; conservative journal accounting. |
| `tests/adapters/mcp/test_parity.py`, `tests/retrieval_dependencies/test_dev_eval.py`, `tests/benchmarks/test_workflow_context.py` | Checked-in matched multi-file and repair fixtures, V1 compatibility and V2 dependency/anchor proofs. |

## Files to Change

| Path | Required change |
|---|---|
| `tests/workflow/test_orchestrator.py` | Extend the verification boundary with one result-save fault fixture; no new runtime path. |
| `tests/cli/test_feature_recovery_e2e.py` | Add a parameterized CLI-to-service recovery regression using the installed gateway with `ScriptedTransport`. |
| `docs/integration-api.md` | Via `/aif-docs` during approved implementation, clarify that a committed patch with lost workflow acknowledgement is an inspection case; keep existing status/error names and no-replay guidance. |
| `.ai-factory/plans/v4-03-recovery-concurrency/index.md` | Record verified native outcomes and final stage dispositions. |

## Task 4: Run native fault and compatibility gates

### Intent

Keep spawn, delivery, edit, verification, cancellation and resume claims tied to the boundary actually exercised. Prove the native fix preserves budgets and existing state readers, without simulating a vendor and claiming the simulation proves vendor guarantees.

### Implementation Steps

1. Extend the existing `test_verification_outcome_and_marker_clear_in_one_checkpoint` fixture family: run one scripted approved verification with PASS, inject `StateError` before persisting the first DONE checkpoint with the cleared check guard, and reconstruct store/driver. Assert the previously stored CHECK remains pending with the same ID, no verification outcome was published as success, and resume cannot rerun the check or provider. Keep the existing success-side checkpoint assertion.
2. Add `test_post_edit_failure_blocks_cli_to_service_recovery` to `tests/cli/test_feature_recovery_e2e.py`, using `prepare_case("multi_file_feature", ..., context_mode=...)`, `success_script`, `ScriptedTransport`, `install_gateway_transport`, and `bind_feature_session`. In V1, inject a one-shot `StateError` before saving the first committed patch acknowledgement in `JsonCheckpointStore.save_checkpoint`; in V2, inject after confirmation by raising in `WorkflowContextAdapter.note_patch` from `src/lean_weave/workflow/context_lifecycle.py`. Use normal `wl feature --auto` via the existing `invoke_cli` helper, record the first patch path and expected bytes from the fixture/script, and include a spare next transport response so zero additional sends is a positive assertion. Require `interrupted`, no verification result, and exactly the expected first patch (all other approved fixture files remain at baseline).
3. Reopen `journal_for(worktree)` and snapshot its bytes and `spent(feature_id)`. Require exactly two successful journal attempts (plan and first patch-turn send) and spend equal to the sum of their scripted usage, without adding workflow round counters. Reopen the persisted route with a fresh `FeatureService` and `WorkspaceScope` for the origin with `read` and `resume` grants; require `status`, `result.feature` and `resume` to expose `interrupted / inspection_required / inspect` with no additional send. Also check direct CLI resume dispatches no provider/check and leaves the fixture and journal bytes unchanged; native resume can use `unresolved_effect` or `manual_inspection` according to the surviving guard. A direct service call is not MCP wire evidence.
4. Run Phase 1's suite after the fix, plus `tests/workflow/test_tools.py` and `tests/metrics/test_jsonl.py` (same bounded sandbox). Retain the actual MCP socket hard-kill/keyed-reconnect case as wire evidence and `test_keyed_routing_v2_round_trip_and_legacy_v1_stays_plain` as legacy routing evidence. They each check a different compatibility boundary; neither is a historical cross-version checkpoint fixture. Use matched CLI/MCP `multi_file_feature` and `verify_then_repair` profiles to compare normalized status, source effects, verification and budgets within each context mode.
5. Update the named docs paragraph and record the native gate and the separate external disposition in the index. No external probes, installations, live provider calls or governance edits.

### Required Interfaces and Contracts

Local CLI, `FeatureService` v1 DTOs/error codes, existing MCP tool table and checkpoint routing/ledger formats remain compatible. Compare per-repository and per-feature scope plus effect/attempt identity; never add workflow round counters to gateway attempt totals. Old readable checkpoints and same-key start lookups remain valid after restart. `inspection_required` is a deterministic stop; it is not auto-repair.

### Requirement Evidence

Original Request verification and acceptance; ADR-002/003/004/005; V3-04 reconnect and V3-06 authorization, V3-07 parity; V4-01 and V4-02 external gates.

| Boundary | Bounded native exercise / expected evidence | Required only if separately reopening external execution |
|---|---|---|
| Spawn/admit | Manager `test_failed_add_preserves_origin`; service `test_uncertain_route_publication_never_dispatches` and `test_ready_route_without_checkpoint_replays_as_unavailable`. No new provider send on an ambiguous route. | Kill an inert child host before spawn, after child allocation before ID persistence, and after exact binding. Zero duplicate spawn/dispatch; uncertain owner blocks. Native Git add/remove crash auto-repair is not established. |
| Event delivery | MCP `test_request_stream_bounds_duplicates_and_cancellation`, `test_input_eof_while_active_exits_cleanly_without_cancel` and `test_hard_kill_and_keyed_reconnect_do_not_dispatch`. Delivery loss does not replay start or manufacture feature cancel. | Deliver an exact and a conflicting event at the cursor, an older unproved effect and a gapped successor in a fake transport. Match Phase 2's outcome table: never redispatch; advance only on the proved successor with durable evidence. |
| Edit/approval | Tasks 3–4 and `test_consumed_gate_is_unavailable_and_cannot_be_replayed`: exact edit count under lost acknowledgement, trusted review unchanged, no repeat patch or send through fresh CLI/service views. | Crash at before/after the real approved edit and approval commit; reattach may inspect evidence, never infer a new approval or replay the effect. |
| Verify | Task 4's injected result-save failure and existing verification guard test: one run, outcome or guard, no ambiguous retry. | Kill while an inert check has a descendant. Without independent teardown proof retain uncertain state, even if the original process exits. Native runner exception/host death is not a universal descendant-termination guarantee. |
| Cancel | `test_pending_cancel_is_distinct_from_terminal_cancellation`, `test_uncertain_idle_cancel_preserves_state_bytes_and_marker`, `test_protocol_cancellation_leaves_no_marker`. Explicit intent and terminal evidence remain different. | Abort acknowledged while child remains live; later trusted teardown with reconciled effects can settle, late vendor success has no authority. |
| Resume/accounting/isolation | New CLI/service regression; `test_restart_then_different_stage_denied_before_transport`, `test_resume_retains_spend_after_provider_interrupt`, `test_busy_lease_and_duplicate_path_conflict`, `test_separate_runs_do_not_share_checkpoints`, and `test_sibling_checkout_cannot_invoke_read_control_or_review_operations`. Assert no new spend on denial, no second owner on a busy or duplicate target, and no cross-scope reads/writes. | Concurrent hosts against the same worktree, a reused PID, a restored vendor session with changed namespace and an active open reservation; only proved owner can dispatch, unknown charge is retained, no shadow ledger. |

### Error Handling and Logging

Timeout, failure or required skip blocks verification of the native patch. Record fixed lane status, source revision, test counts and whether marks were synthetic or real-process. No secrets, prompts, absolute fixture paths, patch text or raw child payloads in stage receipts. For external recovery, retain NO-GO unless separately authorized with positive evidence for each listed gate and the V4-02 mediation/source proof gates.

### Tests

Run the Phase 1 command with `tests/workflow/test_tools.py tests/metrics/test_jsonl.py` appended and keep the 200-second deadline; the focused Phase 3 lane bounds debugging. Require zero skips in those targeted lanes, no duplicate effects or charges, and clean operator cancel/inspect behavior. Capture failures separately from absent optional Air/vendor tests.

### Acceptance Criteria

The native regression and verification failpoint pass; original and resumed CLI/MCP routes, budgets, approvals and V2 proofs stay compatible. Record remaining Git partial-state, adoption and process-proof limitations. Keep the unsupported external lane closed with the paper contract and reopening tests preserved.

### Verification

Run the bounded pytest lanes plus bundle link/anchor/checkbox validation and `git diff --check` including new files. Record three distinct outcomes: implementation verification (internal offline), real paid benchmark (not evaluated), signed external-release certification (out of scope). Existing formal V2 release tooling is unchanged.

## Phase Risks and Mitigations

- Rollback: revert only the scoped test/docs plus Phase 3 patch as authorized; retain stage evidence and existing native state. Never prune a worktree, restart an agent, clear a guard or rewrite the ledger to make a fault fixture look green.
- Overhead: no new provider or backend calls beyond fixture simulation, no additional model prompt tokens, $0 paid cost for this phase. Extra verification fixture is one local scripted check; vendor throughput, latency, billable usage and savings remain unknown.

## Phase Completion Checklist

- Verify targeted phases, record uncovered boundaries and retain the external NO-GO.
- Update Task 4 only in `index.md`.
