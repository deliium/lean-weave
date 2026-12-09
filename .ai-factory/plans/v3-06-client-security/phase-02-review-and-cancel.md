# Phase 2: Strict review and cancellation

Plan: [index.md](index.md)  
Tasks: 3  
Depends on: Task 1

## Objective

Issue review challenges only for an actionable gate. A strict review decision that encounters cancellation or archival refuses without settling cancellation or consuming a gate.

## Current-Code Evidence

| Path | Symbols / sections | Why it matters |
|---|---|---|
| `src/lean_weave/integration/service.py` | `review_challenge`, `decide_review`, `_challenge_from_envelope` | Challenge presentation checks content and bounds, but does not independently check terminal stage and review mode. |
| `src/lean_weave/workflow/session.py` | `resume`, `_finalize_cancelled_locked` | Session can return an archived view or settle a marker before the orchestrator sees the strict decision. |
| `src/lean_weave/workflow/orchestrator.py` | `_strict_review_precheck`, `_accept_review` | Existing digest/token/binding and durable single-use logic remains authoritative. |
| `src/lean_weave/adapters/mcp/approval.py` | `run_approval` | Existing ASCII-safe foreground terminal challenge and fresh confirmation. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `src/lean_weave/integration/service.py` | Modify | Restrict challenge issuance to actionable review state and map strict decision refusals consistently. |
| `src/lean_weave/workflow/session.py` | Modify | In the existing strict continuation path, refuse archived/terminal state and cancellation intent before legacy return or settlement. |
| `src/lean_weave/workflow/orchestrator.py` | Modify | Recheck the existing cancellation probe before persisting strict acceptance. |
| `tests/integration/test_control.py`, `tests/integration/test_scope.py`, `tests/workflow/test_orchestrator.py` | Modify | Cover review eligibility, strict decision versus cancel/archival and the existing review-pause recovery window. |
| `tests/workflow/test_feature_e2e.py` | Modify | Add one cross-layer prompt-injection regression without changing prompt policy. |

## Task 3: Refuse stale review without changing cancellation

### Intent

Protect the meaning of human consent and of a cancellation marker when distinct local clients act on the same feature.

### Implementation Steps

1. In `_challenge_from_envelope`, require `ExecutionMode.REVIEW`, a READY route and a nonterminal checkpoint in addition to the existing gate/digest/presentation checks. Use gate evidence, not `Stage.INTERRUPTED` alone: retain a valid gate published just before the review pause. In `review_challenge`, check archived/tombstoned phase before loading archived state; for READY state distinguish an unsafe marker from an absent one with the existing scoped reader, without changing generic status error semantics. Apply the precedence below.
2. In `FeatureSession.resume`, treat the existing guard plus expected digest as the strict service path. Take the existing scoped feature lease before checking phase, checkpoint and marker. Use the already-leased route for the service guard (pass `RoutingRecord` alongside state/control) instead of looking it up again. Refuse without falling through to legacy view or cancel settlement. Move `decide_review`'s early configuration check to scoped continuation so a missing config does not mask a stale review or foreign feature; map only a missing config on an otherwise eligible decision to `configuration_required`, keeping `configuration_rejected` for unreadable or invalid config at use.
3. In `_accept_review`, after the existing token, digest and binding validation and just before changing the gate, recheck the existing cancellation probe for strict decisions. Reuse `_strict_review_precheck`'s typed outcome handling for `approval_conflict` or `inspection_required`; retain all earlier checks and do not finalize intent from approval. A marker can still arrive after the final probe; preserve the existing cooperative pre-effect dispatch boundaries and never claim atomic priority across that gap.
4. Keep `decide_review` as `approve` plus `resume` authority; plain MCP resume cannot pass a token, decision or digest and cannot settle approval. No terminal UI, marker, lease, checkpoint or orchestrator schema changes.

### Required Interfaces and Contracts

- After scope, permissions and request shape: foreign/missing route → `not_found`; archived/tombstoned, terminal, non-review-mode, or missing/consumed gate → `review_unavailable` for challenge, `approval_conflict` for strict decision. A validated READY checkpoint with an otherwise actionable gate and unsafe marker/effect evidence → `inspection_required`; a valid marker without ambiguity → `approval_conflict`. A missing checkpoint is an unavailable challenge or conflicting decision; corrupt/unreadable READY state retains `state_unavailable`. A gate that cannot be safely presented remains `review_unavailable` on both operations. A strict refusal makes no decision-side writes. Ordinary `resume` and `cancel` retain their existing statuses and settlement.
- An active cancellation response with `cancel_requested=true` is intent; `status=cancelled` is terminal evidence. Disconnect/protocol cancellation does not communicate either outcome.

### Requirement Evidence

Original Request requirements 1–5; ADR-005 §7; v3-02 phase 03; `docs/integration-api.md` Review and Resume and cancel; existing strict precheck and foreground confirmation tests.

### Error Handling and Logging

Use `ReviewRefusal` and fixed service error messages. WARN only fixed stale/unsafe refusal reason; DEBUG state or lease outcome. Never emit challenge material, plan text, source bodies or marker contents.

### Tests

- In `test_control.py`, assert the challenge/decision matrix, including terminal cancellation with an old gate, archive/terminal without config, malformed marker with an actionable gate, and absent/consumed gate. Extend `test_scope.py`'s pre-pause checkpoint test to assert the active challenge is still available. In `test_orchestrator.py`, use the existing probe seam to report a recorded intent or unreadable evidence at the last acceptance check; assert no acceptance or dispatch. Snapshot checkpoint/marker bytes for strict refusals; preserve concurrent single-consumption, stale digest, no-config cancel and ordinary resume behavior.
- In `test_feature_e2e.py`, use its existing copied real `src/lean_weave/app.py` fixture and `MockLLMProvider` to exercise harmless instruction-like comments and an attempted out-of-policy model tool action. Assert repository prose is delivered as untrusted data, cannot widen the approved write/check set, does not skip the required check on a valid path, and triggers no unauthorized side effects. Keep the original fixture/origin bytes intact.

### Acceptance Criteria

No challenge token is exposed after terminalization; zero gate consumptions or execution effects for refused decisions; a valid decision still executes at most one authorized continuation. Cancel intent and completion remain distinct across client and process boundaries. Prompt content cannot change authority or required verification.

### Verification

`env -u DEEPSEEK_API_KEY uv run --offline --locked --extra mcp pytest -q tests/integration/test_control.py tests/integration/test_timeouts.py tests/workflow/test_feature_e2e.py tests/workflow/test_orchestrator.py tests/adapters/mcp/test_approval.py tests/adapters/mcp/test_stdio.py`

## Phase Risks and Mitigations

- A strict decision could accidentally acknowledge or clear a marker; assert unchanged checkpoint and marker bytes on refusal. Retain safe boundary semantics for a later-arriving marker.
- Rollback: revert the strict guard and matching tests together; no rewriting accepted gates, cancel markers or checkpoints.

## Phase Completion Checklist

- Task 3 acceptance and verification pass; update only Task 3 in `index.md`.
