# Phase 1: Bound the existing review gate

Plan: [index.md](index.md)  
Tasks: 1  
Depends on: verified V3-02/03/06 contracts, committed V4-03 baseline `cdb5a85` or a verified descendant, and explicit implementation approval.

## Objective

Add time expiry to the existing review nonce at both strict service and legacy local acceptance boundaries. Preserve the trusted operator path and keep review scope, cancellation, replay and effect permissions in their existing owners.

## Current-Code Evidence

| Path | Symbols and evidence |
|---|---|
| `src/lean_weave/workflow/lifecycle.py` | `ReviewGate`, `new_review_token`, `publish_review_gate`, `validate_review_approval`: opaque random nonce and hash; binding covers feature, plan, policy, worktree, HEAD, baseline and session extras. No temporal check. |
| `src/lean_weave/workflow/orchestrator.py` | `_strict_review_precheck`, `_accept_review`: revalidate cancellation, atomically persist accepted gate with plaintext cleared before effects. Both strict and legacy paths reach this acceptance boundary. |
| `src/lean_weave/workflow/session.py` | `FeatureSession._resume_leased` holds a worktree run lease and revalidates routing, but currently pairs the post-run result with pre-run `envelope.control` at return. `_view_from_state` uses that control to render the trusted legacy approval command. |
| `src/lean_weave/integration/service.py` | `FeatureService.review_challenge`, `decide_review`, `_challenge_from_envelope`, `_status_from_envelope`, `resume`: host-scoped permissions, leased strict admission, bounded review and redacted status. |
| `src/lean_weave/adapters/mcp/{approval,tools}.py`, `src/lean_weave/cli/commands/{feature,mcp}.py` | `wl mcp approve` uses the existing SDK-free foreground `/dev/tty` flow with escaped presentation and a fresh exact confirmation. `run_approval` writes the receipt after `decide_review`; `_write_all` uses `display_failed` at both pre- and post-decision positions, and the CLI labels both “refused.” MCP exposes `approval_status` only; its `resume` accepts no decision. The legacy `wl resume --approve` assumes an operator-controlled process and does not supply equivalent presentation or human confirmation by itself. |

## Files to Change

| Path | Action |
|---|---|
| `src/lean_weave/workflow/lifecycle.py` | Modify nonce generation and its validation; add shared freshness predicate. |
| `src/lean_weave/workflow/orchestrator.py` | Modify `_plan_stage` for clock failure, `_accept_review` for final freshness, and `resume` only as needed to preserve the first rejection's pause reason. |
| `src/lean_weave/workflow/session.py` | In `_resume_leased` use the current leased checkpoint for response projection; in `_view_from_state` suppress unusable or non-actionable approval material. |
| `src/lean_weave/integration/service.py` | Modify challenge eligibility and status projection with existing public errors and fields. |
| `src/lean_weave/adapters/mcp/approval.py`, `src/lean_weave/cli/commands/mcp.py` | Separate receipt display failure after a returned decision from refusal before a decision. |
| `tests/integration/{test_control,test_scope}.py`, `tests/workflow/{test_orchestrator,test_session}.py`, `tests/cli/{test_feature_e2e,test_feature_offline_e2e}.py`, `tests/adapters/mcp/{test_approval,_approval_child}.py` | Extend strict, local CLI and foreground fixtures for expiry, scope, current checkpoint projection and decision receipts. |

## Task 1: Add expiry to existing review tokens

### Intent

Prevent a once-valid but time-stale challenge from admitting work; avoid a second nonce, clock cache, state writer, or migration.

### Implementation Steps

1. Keep the existing `ReviewGate` fields, token hash, DTO bounds and approval commands. At `publish_review_gate`, generate one opaque token with an internal `v1.<16 lowercase hex Unix issuance seconds>.<32 lowercase hex random nonce>` shape (128 random bits). Use a private `_review_now_seconds()` seam in `lifecycle.py`: get whole UTC seconds with `time.time_ns() // 1_000_000_000`, and accept only seconds in `[0, 2**64 - 1]`. Map clock read/range failure to the existing `DependencyUnavailable` with fixed reason `review_clock_unavailable`. Use the existing hash for the entire string and `secrets.compare_digest` for hash equality in the approval validator. No timestamp field, adapter token or added configuration.
2. Add `review_token_is_fresh(token: str | None) -> bool` in `lifecycle.py`. Accept only a full match of the new format and `issued_at <= now < issued_at + 86_400`; catch the clock dependency error and return false. If issuance fails, catch that failure around publication in `_plan_stage` and call `_terminal(WorkflowStatus.FAILED, "review_clock_unavailable")` without publishing a gate or dispatching implementation. Preserve the planning attempt and its recorded spend; auto mode does not consult this clock. This is a UTC wall-clock lifetime: rollback before issuance fails closed; rollback into the original validity window can make an unconsumed gate appear fresh again. After a known clock discontinuity the operator should cancel the old review rather than reuse it. No anti-rollback store, checkpoint-time proxy, or automatic renewal.
3. In `validate_review_approval`, keep acceptance and equality checks and reject nonfresh tokens with the fixed internal reason `review_expired`. In `_accept_review` recheck the same token after binding validation and the existing strict cancel probe, immediately before saving consumption. Both strict refusals return `approval_conflict` and do not consume, persist a decision or dispatch. Legacy refusal uses the established interruption mechanism with `review_expired`; it may update pause metadata while leaving the gate unaccepted and issuing no model send, check or worktree write. Retain terminal/accepted handling and the existing cancel-marker and uncertain-effect precedence. Treat the last validated clock reading as the expiry admission decision; this is not an atomic wall-clock assertion across the checkpoint rename.
4. Apply the table below to `_challenge_from_envelope`, `_status_from_envelope` and `FeatureSession._view_from_state`; gate freshness is considered only for an otherwise actionable review. Check the gate stored in the observed checkpoint, even during the gate-publication/pre-pause window. In service status use `_unsafe_effect(control, include_open=True)` for review eligibility only; keep the existing in-progress/inspection split outside that branch. In the local projection check the same four control markers before advertising an action. Leave a missing gate on the existing unavailable/refusal path rather than labeling it expired. In `MinimalWorkflowOrchestrator.resume`'s pre-pause branch, do not overwrite an interruption already set by `_accept_review` with `review_pending`; keep the fallback interrupt if `_accept_review` returns false without setting one. Plain service `resume` must still return without mutation for pending review. No DTO, MCP schema, tool name or permission changes.
5. In `_resume_leased`, after `orchestrator.resume` returns, replace the separate `orchestrator.result` read and pre-run control argument with a single current checkpoint read under the existing lease, using `load_checkpoint_scoped` for scoped sessions and `load_checkpoint` otherwise. Project state and control from that same envelope with `project_result`; keep existing marker handling and error propagation. Do not use the pre-resume gate if the read fails or advertise a consumed token if accepted implementation returns interrupted. For old pending gates, cancel through the trusted path and inspect its result before starting a fresh review if needed. Same-key replay returns the original feature; use a new key only for a genuinely new run requested by the operator.
6. In `run_approval`, after `decide_review` returns a status, translate only a failure of the final `_write_all` from `display_failed` to fixed `decision_result_display_failed`. The CLI reports that the decision returned but its result could not be displayed and directs the operator to inspect the feature; it neither describes this as refusal nor retries. A failed pre-decision write still takes the existing refusal path and calls `decide_review` zero times. Keep returned business status distinct from a guarantee of successful implementation. For ambiguous `ServiceError` from the decision call itself, keep its stable code and advise status inspection: `state_unavailable`, `operation_failed`, `operation_uncertain` or `not_found` can fail to confirm a result, including during the service's final status read. Do not turn these into “not applied” or automatically call the service again.

| Observed condition | Required behavior |
|---|---|
| Pending, unaccepted, READY review, plan available, no existing stop/inspection condition, fresh gate | Keep public `interrupted / review_pending / review`; offer the legacy command only from the local CLI projection. An already persisted `review_pending` reason is not required for the pre-pause window. |
| Same otherwise-actionable state, but old format, expired or clock unavailable | Public `interrupted / review_pending / inspect`; challenge `review_unavailable`, strict decision `approval_conflict`. No command or token; local `review_expired / inspect`. No reissue or gate consumption. |
| Durable cancel or uncertain effect evidence | Do not project expiry or offer the command. Preserve the existing cancel/inspection classification and current strict refusal ordering. In-flight/open evidence is not eligible for an expiry hint; preserve the existing in-progress or inspection result rather than treating it as expiration. |
| Consumed, terminal, archived or missing gate | Preserve stored outcome and existing public refusal/archival behavior; no expiry hint or command. An accepted safe continuation does not consult the token clock. For a missing gate with `review_pending` recorded, keep the existing unavailable challenge and no-token projection. |

### Required Interfaces and Contracts

- Operator grants via the existing independent foreground CLI or a controlled host UI that owns `WorkspaceScope`, retains the challenge in-process, shows the exact challenge, and calls `decide_review` once only after an explicit operator action. `review_challenge` requires `approve`; approval requires `approve` and `resume`. Reading status, an IDE tool confirmation, transport possession of a token, or a model/tool request does not count as consent.
- Reject means no decision, or explicit cooperative `cancel` via the separately granted permission. TTY decline/EOF leaves the pending gate untouched; there is no durable “reject” vote. A missing reply after a decision calls for status inspection, not a retry. Treat legacy CLI output/argv as sensitive local operator surfaces; never invoke/scrape them from unattended adapters. Same-account software controlling the terminal or owner files is outside the trusted V3 boundary.
- Plan acceptance never widens frozen `ToolApproval`; remain deny-by-default for unattended destructive operations. Neither a plan nor a token authorizes arbitrary shell, destructive Git, unmanaged processes, unregistered checks or out-of-scope writes.

### Requirement Evidence

Original Request work items 1, 2 and 6; `.ai-factory/RULES.md`; ADR-004 and ADR-005 §7; V3-06 Phase 2; `docs/integration-api.md` Review; `docs/mcp.md` human and process boundaries. Phase 2 has the accounting/stop contract and existing MCP adversarial tests.

### Error Handling and Logging

INFO: existing `review_pause` and `review_accepted` only. WARN: fixed expiry/clock or decision refusal code; DEBUG: fixed eligibility outcome. Do not include token/nonce/hash, challenge/digest, plan, raw exception, argv, workspace path or input in logs or public errors. An unsafe marker/effect remains inspection-required, and a valid marker still wins where existing strict checks see it. Do not silently create a new challenge after terminal write failure or unknown outcomes.

### Tests

- In `tests/integration/test_control.py` use `_start_review`, real local Git/config, `_checkpoint_path` and `MockLLMProvider`. Freeze the clock; exercise `T+86_399`, `T+86_400`, a clock before issuance, unavailable clock, and a checkpoint with an old-format token plus matching hash. Assert unchanged checkpoint/worktree bytes and zero new provider/check invocations on strict refusal; no token in status, no refresh, no plain-resume dispatch, and normal terminal cancellation. Use two distinct idempotency keys and the same executable plan in two managed worktrees; submit A's nonce with B's digest, assert neither gate consumed, then prove the corresponding valid token can consume its own gate. Existing sibling-scope and concurrent/replay tests remain separate.
- In `tests/integration/test_scope.py`, materialize an actual publication-before-pause checkpoint by injecting the failure just after persisting the plan and gate and before `_interrupt("review_pending")`; the current test named `test_review_pause_reports_review_before_pause_checkpoint` starts from a finished pause. Verify fresh and expired projections against the real pre-pause checkpoint, and pair expired with an unsafe effect or cancel marker to check precedence.
- In `tests/workflow/test_orchestrator.py`, extend the last-cancel-probe fixture so the clock can cross from valid to expired after initial validation. Assert no extra mock request, patch or check; strict refusals preserve checkpoint bytes. Cover legacy pre-pause expiry without a second pause write, issuance clock failure (one planning attempt, no gate, no implementation), and accepted continuation after expiry. In `tests/workflow/test_session.py`, consume a gate and interrupt implementation; assert the returned local view uses consumed control and does not echo the token or offer approval. Keep existing interruption reason and next action.
- In `tests/adapters/mcp/test_approval.py` reuse the PTY child and its actual `FeatureService`: add a test-only clock seam in `_approval_child.py` that supplies a fresh time during challenge and switches to the cutoff before the child calls `decide_review` after the operator's line. Assert the prompt was presented, the decision refused, no token appeared and the checkpoint is unchanged. Pair with the existing fresh PTY case. Inject pre-decision and final `_write_all` failures in the same trusted path; on the latter assert one decision, gate consumed, a fixed receipt failure code, and no retry. Assert CLI output distinguishes the two (a `CliRunner` invocation with the approval seam stubbed is sufficient for the message).
- In `tests/cli/test_feature_e2e.py` test legacy `resume --approve` at cutoff with the existing injected provider and no implementation dispatch. In `tests/cli/test_feature_offline_e2e.py`, create an expired checkpoint with a fixed historical, valid issuance timestamp through the review-start fixture; use `run_installed` to verify `wl status` and `wl result` show `review_expired / inspect` without the token or approval command. No sleeps or host clock changes.

### Acceptance Criteria

Fresh scoped approval works once; wrong/replayed, cross-worktree, stale-by-content, expired, cancelled and unversioned pending approvals cannot admit another send, patch or check. Expired review is visible for inspection and cannot be refreshed by a read. The existing V3 public DTOs and trust boundary remain intact.

### Verification

From the network-disabled test environment described in Phase 2:

```sh
timeout 120 .venv/bin/python -m pytest -q -rs -o addopts= -p no:cacheprovider \
  tests/integration/test_control.py tests/integration/test_scope.py \
  tests/workflow/test_orchestrator.py tests/workflow/test_session.py \
  tests/cli/test_feature_e2e.py tests/cli/test_feature_offline_e2e.py \
  tests/adapters/mcp/test_approval.py tests/adapters/mcp/test_tools.py
```

Expected: zero required failures/skips, and all new negative cases show zero effect dispatch.

## Phase Risks and Mitigations

- Rollback: existing schema and token bounds remain readable; a downgraded executable will not enforce expiry. Keep the enforcing release for pending runs or use the trusted cancel path and verify terminal state before permitting approval with an older release. No manual state edit, pending gate reissue, or destructive worktree action.
- Estimated overhead: one local clock check for projection and bounded local hash/format/clock operations for approval; 20 more characters in the private serialized token than the old 32-character nonce. No prompt inclusion, model calls, model tokens or paid cost.

## Phase Completion Checklist

- Verify before marking Task 1 complete in `index.md`.
