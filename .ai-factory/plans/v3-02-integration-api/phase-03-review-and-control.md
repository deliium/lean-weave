# Phase 3: Review, resume, and cancellation

Plan: [index.md](index.md)  
Tasks: 5–6  
Depends on: Phase 2 / Tasks 3–4

## Objective

Expose the existing synchronous control flow with an explicit, single-consumption human approval, stable interruption reporting, and cooperative cancellation.

## Current-Code Evidence

| Path | Symbols | Why it matters |
|---|---|---|
| `src/lean_weave/workflow/{session,orchestrator,lifecycle}.py` | `resume`, `_accept_review`, `validate_review_approval`, `ReviewGate` | Existing gate validates token and live binding and consumes it before effects. Legacy resume after an accepted gate can continue; that must not be the behavior of a replayed public approval command. |
| `src/lean_weave/worktree/manager.py` | `revalidate`, `lease`, `request_cancel` | Resume currently has separate validation and execution lease windows. Cancel uses the independent marker and can see lease contention. |
| `src/lean_weave/workflow/session.py` | `_finalize_cancelled_locked`, `_view_from_state` | Existing idle finalization and pending effect refusal. Gate/status must be projected from one checkpoint. |
| `src/lean_weave/workflow/{lifecycle,context_lifecycle}.py` | `canonical_plan_projection`, `_task_specification` and implement scope selection | Approval digest covers descriptions; V2 uses descriptions and the effective `testing` flag at execution. |
| `src/lean_weave/worktree/registry.py` | `publish_cancel_marker`, `read_cancel_marker` | Existing marker persists intent independently of the first checkpoint. |
| `src/lean_weave/workflow/{tool_loop,orchestrator}.py`, `src/lean_weave/verify/checks.py`, `src/lean_weave/providers/deepseek.py` | dispatch guards, bounded checks and provider deadlines | No aggregate call deadline or hard kill exists. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `src/lean_weave/integration/{contracts,service}.py` | modify | Review challenge/decision, resume, cancel, stable statuses and errors. |
| `src/lean_weave/app.py` | modify | Reuse a supplied provider directly when assembling the orchestrator. |
| `src/lean_weave/workflow/session.py` | modify | Single leased mutation path; explicit scoped review support and owned provider lifetime. |
| `src/lean_weave/worktree/manager.py` | modify | Extract already-leased identity validation; use scoped lookup when cancelling. |
| `src/lean_weave/worktree/registry.py` | modify | Publish scoped cancellation via the existing marker with atomic replacement and directory durability. |
| `src/lean_weave/workflow/{lifecycle,orchestrator}.py` | modify | Optional strict approval precondition on existing resume path; reuse live CAS checks. |
| `src/lean_weave/errors.py` | modify | Internal typed review refusal carrying fixed category only. |
| `tests/integration/test_control.py`, `tests/integration/test_timeouts.py` | create | Strict review/CAS, recovery, timeout and cancellation tests. |
| `tests/workflow/test_orchestrator.py` | modify | Assert strict acceptance/replay without altering legacy resume semantics. |

## Task 5: Require an explicit single-use review decision

### Intent

Only a trusted caller with an explicit human decision can consume a pending gate. Losing the response to approval cannot authorize a second drive.

### Implementation Steps

1. Add `review_challenge(ReviewRequest | Mapping) -> ReviewChallenge`, requiring `approve`, and `decide_review(ReviewDecisionRequest | Mapping) -> FeatureStatus`, requiring `approve` and `resume`. `ReviewChallenge` comprises `feature_id`, `plan_digest`, `token`, `goal`, `testing` (the effective boolean, `plan.settings.get("testing") is True`), and ordered tasks (`id`, `title`, `description`, relative `files`, `depends_on`). Build it from the same scoped `FeatureState`/`ReviewGate` snapshot. Task descriptions and effective `testing` belong here because they guide implementation and source scope. Do not include the feature request, other settings, transcripts, commands, baseline or policy details. Treat all plan text as untrusted presentation data; require a live, unaccepted gate with a token and plan, no cancel marker, and no pending/applied/in-flight effect or open attempt. Do not expose tokens on any other service response. Keep token fields out of repr and validation errors; explicit challenge serialization is for the authorized human-facing channel only.
2. Cap the review challenge at 32 tasks, 32 files and 32 dependencies per task, 1,024 UTF-8 bytes per goal/title/path, 8,192 UTF-8 bytes per task description, safe bounded IDs, and 64 KiB compact ASCII JSON. Apply existing credential/path policy and refuse `review_unavailable` if any required field cannot be presented in full (bounds, malformed/denied paths, credential-like text or control text other than description newlines/tabs), or if the stored digest does not match the canonical plan. Apply the same eligibility check to `decide_review`, inside the lease, so callers cannot bypass an unavailable challenge using a raw/legacy token. The digest identifies the full saved plan; the challenge shows the execution-relevant projection only. Approval is the only supported v1 review decision. Declining a feature uses `cancel` with separate permission, not an implicit approval transition or a stored negative vote.
3. Extend `FeatureSession.resume` internally with optional expected plan digest for the strict service operation. Extract the live checks in `WorktreeManager.revalidate` into a helper taking an already-leased record; call it under the same feature lease as authoritative checkpoint load, authority calculation and mutation. No nested lease. Recheck routing/phase/identity/pinned HEAD, pending cancel, checkpoint, and original config/check selection within that lease. Terminal, archived, cancelled, consumed, or no-gate approval must refuse, even if a plain resume would just report the current result. Handle the crash window after gate publication but before the interrupted-stage checkpoint by looking for the unaccepted gate, not just a status string.
4. Extend the existing typed resume decision with an optional expected digest. In the strict decision branch, check review mode, gate, expected digest, unsafe effect/attempt markers and current authority before mutating or reconciling attempts. Reuse `validate_review_approval` and baseline/binding callbacks, including the gate token hash and recomputed plan. Factor validation and consumption within the existing `_accept_review` flow rather than reimplementing either in the service. A strict refusal raises the internal typed error with no checkpoint change and no fallback to ordinary resume. On a match, persist `accepted=True, token=None` before any new implementation effect; resume through the existing continuation and `_drive`. A cancelled or uncertain effect wins over approval. A plain resume after accepted approval remains available when existing continuation guards permit.

### Required Interfaces and Contracts

- `approval_conflict`: absent, stale, mismatched, consumed or terminal gate, or live approval binding mismatch; nonretryable for the same decision. `review_unavailable`: challenge cannot be issued, including invalid/bounded-out plan or no pending gate on challenge read; nonretryable without state change. `inspection_required`: unresolved state prevents safe control; no automation retry. `busy`: lease contention; retry only after inspecting current state. A durable cancel blocks an approval; status/cancel clarify the outcome. Configuration errors remain separate.
- Service scope and token serve different purposes: host alone authorizes the approval call and must acquire an explicit human decision; token alone is insufficient, and neither prompt nor internal tool can call this API. CLI `--approve` stays compatible with the same gate and live validation; service-specific strictness is opt-in. Advertise the challenge only with `approve`, and the decision only with both `approve` and `resume`, once implemented.

### Requirement Evidence

Original Request items 2, 4–5 and stale-approval acceptance; v1-07 review binding; ADR-002 and ADR-004. Keep authority digest and reviewed path set identical to existing execution conventions.

### Error Handling and Logging

DEBUG operation/outcome, WARN typed gate refusal and uncertain state, existing INFO approval transition. Do not log the token, canonical projection, digest, config path, request text, or raw validation errors.

### Tests

Wrong/absent token, stale plan digest, changed approved input bytes, HEAD or config/check binding, no-gate and terminal, truncation and credential canaries, missing permissions, review pause without effects, concurrent approval races, checkpoint before pause, and interrupted response after successful consumption followed by plain resume. Include two plans with the same labels/files but different task descriptions or effective testing values; assert the human-visible challenge changes and stale digest rejects. Include an unsafe/oversized description that hides the challenge and forbids approval even when a legacy token is known. Check refusal against checkpoint bytes, zero new ledger entries, calls and effects; inject persistence failure and assert no implementation or check dispatch.

### Acceptance Criteria

Valid approval is consumed once durably before any implementation. Replay or mismatched approval never continues execution and does not modify checkpoints. Read capability alone cannot disclose a token. Legacy `--approve` and accepted-crash recovery still pass.

### Verification

`UV_OFFLINE=1 uv run --locked pytest tests/integration/test_control.py tests/workflow/test_orchestrator.py tests/cli/test_feature_isolation_e2e.py` — all pass.

## Task 6: Define synchronous control and interruption behavior

### Intent

Expose real workflow outcomes and safe recovery without another driver, timeout worker, or scheduling abstraction.

### Implementation Steps

1. Add `resume(FeatureRequest | Mapping) -> FeatureStatus` requiring `resume`, and `cancel(FeatureRequest | Mapping) -> FeatureStatus` requiring `cancel`. Use one newly composed session per operation. Resume never accepts approval fields; a healthy unaccepted gate returns review-required status without dispatch or mutating the gate. Let the existing session decide if terminal/archived resume or idle cancel can return without execution config; nonterminal execution requires revalidated host config and frozen authority. Preserve the orchestrator's guard precedence for pending/applied/in-flight effects, budget stops, recovery and cancellation, and map them to stable categories (`inspection_required`, `context_refused`, `provider_error`, `budget_exhausted`).
2. Delegate cancel to `FeatureSession.cancel` and the existing registry marker. Revalidate the scoped route before publication or finalization; enforce live target identity once `READY`. For an admitted keyed `RESERVED`/`PROVISIONING` route, or `READY` with a genuinely missing checkpoint, publish a checked marker even when no execution lease is held; only the original start may consume it using Task 3. A corrupt checkpoint or a pre-existing unsafe/mismatched marker is not evidence of an idle run. For a valid running checkpoint, busy cancel may only publish a marker; idle cancel finalizes under the feature lease only after ruling out pending, applied and in-flight effects and open attempts. An uncertain idle checkpoint returns `inspection_required`, preserving checkpoint and any existing marker byte-for-byte. Terminal/archived cancel reports the stored outcome and never restarts work. A second-lease race may return `busy` only when marker publication is not proven. Publish via the existing atomic marker replacement and fsync its parent; map a failure with uncertain publication to `operation_uncertain`. `cancel_requested=true` denotes the validated intent, not terminal cancellation. No deletion/cleanup, process/server hooks or retries.
3. Use Task 2's checked marker reader at scoped start/resume/cancel and existing dispatch boundaries. A missing file permits normal operation; malformed/unreadable evidence refuses scoped dispatch and must not be collapsed to “absent” by `_cancel_requested` or reported as a completed cancellation. Thread the typed failure across the existing orchestrator and tool loop boundaries, preserving any effect already recorded. Preserve the legacy behavior of an unscoped cancellation callback. Advertise `resume` and `cancel` only once implemented and granted.
4. Publish limits through documentation and `capabilities`: synchronous inline start/resume/approve; Git command ceilings currently 5 s read/30 s mutation; existing DeepSeek configured transport timeout, verification per-check and batch limits, driver 64-step bound and existing budgets. No whole-operation deadline or caller deadline field. A caller watchdog/disconnect or Python interrupt is not a durable cancel. Leave `KeyboardInterrupt`/`SystemExit` propagation and release leases via context managers; after an unknown outcome inspect by ID, or repeat the **same** start to recover the route. Never release a lease early to return a timeout while its effect is live or convert provider timeout into reported cancellation.
5. Make the session the explicit owner of any default provider it creates. Call `lean_weave.app.create_llm_provider` after admission, with the existing journal and trusted test transport/key/settlement arguments when supplied; assign the returned instance to `AppContext.llm_provider`. In `create_orchestrator`, reuse a present `context.llm_provider` directly and retain lazy default construction for other callers. Close the session-created provider via `finally` on exit (including before result projection if execution raised), never close injected providers, and keep the existing app factory test injection point. Use `DeepSeekProvider.close`; reads, duplicate start and pre-dispatch review denial do not open an SDK client. A close failure must not overwrite the workflow outcome or log raw exceptions. Do not add LLM summaries or extra gateway calls.

### Required Interfaces and Contracts

- An operation can return a valid failed/interrupted workflow status without raising `ServiceError`. `busy`, `not_found`, `configuration_required`, `configuration_rejected`, `operation_uncertain`, and other service errors denote admission, infrastructure or uncertainty, not business status. Only transient `busy` is retryable without a state change, and mutating retries obey their individual semantics. Map raw provider timeout through the existing result category `provider_error`.
- `feature_id` identifies the existing workflow, not a separate job. A future V4 scheduler can wrap these methods and maintain its own job identity/expiry under separate approval. Adding durable jobs must not reinterpret V3 `started`, `duplicate`, status or approval semantics.

### Requirement Evidence

Original Request items 3–6; ADR-002/003/004; v1-06 effect and budget guards; v1-07 cancellation and continuation; v2-06 frozen context authority.

### Error Handling and Logging

DEBUG operation/category, INFO existing cancellation transition, WARN uncertainty and provider-close failure code. Do not log approval tokens, raw exceptions, usage journal entries or checkpoint/materialized context.

### Tests

`tests/integration/test_timeouts.py`: controlled scripted timeout/provider error, blocked provider and concurrent cancel using a barrier, contention while the execution lease is held, interrupt/finally and owned vs injected provider lifetime. `tests/integration/test_control.py`: synchronize cancel with provisioning, `READY` before initial state, and active provider dispatch; assert a pre-checkpoint request persists and the original start settles it without calls, patches or checks. Parametrize idle checkpoints with pending, applied, in-flight and open-attempt evidence; assert both checkpoint and marker bytes are unchanged. Test malformed marker before startup and after a send but before the next effect. Keep idle/terminal/archived cancel, no-config terminal/archived resume, no token replay, budget preservation and zero model calls for cancel or queries. Verify an active call retains the lease until safe return and the ledger never adds a second charge for one attempt.

### Acceptance Criteria

Status, review challenge, result, diff and cancel perform zero LLM calls. Pending cancellation is distinct from terminal cancellation. A timeout/interruption never triggers replay, and historical continuation/CLI outcomes remain stable.

### Verification

`UV_OFFLINE=1 uv run --locked pytest tests/integration tests/workflow/test_session.py tests/cli/test_feature_recovery_e2e.py` — all pass.

## Phase Risks and Mitigations

- Check-then-resume or double lease can accept stale authority: compare and consume with one already-held feature lease.
- Bounded challenge is not process isolation; display as untrusted data and do not use it as interactive commands or an LLM tool result.
- Rollback: disable public control entry points; the legacy CLI can continue using existing gates/markers and unchanged checkpoint schema with the routing reader from Phase 2. Do not undo a persisted approval or cancellation.

## Phase Completion Checklist

- Tasks 5–6 satisfy offline control, safety and regression checks.
- Update only the corresponding checkboxes in [index.md](index.md).
