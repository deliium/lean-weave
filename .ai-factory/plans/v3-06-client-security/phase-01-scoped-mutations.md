# Phase 1: Scope at mutation and start contention

Plan: [index.md](index.md)  
Tasks: 1–2  
Depends on: none

## Objective

Carry existing checkout authority through the session handoff, and preserve the distinction between lease contention before admission and failure after admission.

## Current-Code Evidence

| Path | Symbols / sections | Why it matters |
|---|---|---|
| `src/lean_weave/integration/service.py` | `_revalidate_scope`, `_lookup`, `start`, `decide_review`, `resume`, `cancel` | Scoped admission is checked at the service edge; the service then constructs a legacy session. |
| `src/lean_weave/workflow/session.py` | `__init__`, `resume`, `cancel`, `_validate_operator_config_path` | Legacy lookups and lease reads are broader than service reads; config validation resolves the path before checking for symlinks. |
| `src/lean_weave/worktree/manager.py` | `lookup_scoped`, `lease_scoped`, `revalidate_locked`, `create_keyed`, `request_cancel` | Existing routes, checks and locks should remain authoritative. A keyed start acquires the allocation lease before publication and can encounter other leases after publication. |
| `src/lean_weave/scoped_fs.py` | `directory_chain`, `read_regular_file` | Existing descriptor-relative bounded reads; no dependency on executor internals. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `src/lean_weave/integration/service.py`, `src/lean_weave/workflow/session.py` | Modify | Carry the existing scoped manager into continuation and cancel, recheck the canonical config at use, and preserve the typed admission outcome. |
| `src/lean_weave/config/loader.py` | Modify | Read scoped operator config through `scoped_fs` and parse the admitted bytes using existing YAML validation. |
| `src/lean_weave/worktree/manager.py`, `src/lean_weave/worktree/registry.py`, `src/lean_weave/errors.py` | Modify | Preserve scope at session use, validate the managed parent before keyed provisioning, and distinguish keyed allocation contention. |
| `tests/integration/test_scope.py`, `tests/integration/test_start.py`, `tests/workflow/test_session.py`, `tests/worktree/test_manager.py` | Modify | Add focused denial, contention and legacy parity regressions. |

## Task 1: Preserve scope at the mutation boundary

### Intent

Use the same checkout-authorized route at the service edge and when the session reads state, acquires its existing feature lease, or publishes cancel intent.

### Implementation Steps

1. Add a keyword-only `scoped_manager: WorktreeManager | None = None` to `FeatureSession.__init__`. Reject an injected manager that is unscoped or bound to another checkout; retain ordinary construction when absent. Pass `FeatureService._manager` for all delegated calls. When `start` builds its config-specific manager, retain scoped mode and verify its source root/Git dir/common dir match the injected manager before admission. Do not fall back to an unscoped manager or implicitly adopt a checkout.
2. In `WorktreeManager`, make `lookup` and `lease` delegate to `lookup_scoped` and `lease_scoped` when scoped. Make `request_cancel` use the checked lookup and `publish_cancel_scoped` on contention. For READY targets, validate live identity before initial checkpoint access and again under the actual lease used by `_finalize_cancelled_locked`. In that lease use the checked checkpoint and marker readers before any save or clear; return `inspection_required` for unsafe state or marker, allowing only genuine absence to take the existing no-checkpoint path. Clear only a checked marker for the validated record after terminal state is known. Keep checked marker validation at continuation and the driver's existing boundaries. No nested lease or new marker type.
3. Keep `FeatureView` return types. In scoped `_read_only_view` and `_view_from_state`, bypass `_changes` and its fallback; use the existing scoped state/marker readers for reads still needed, and reuse available state instead of reopening solely to render approval instructions. `FeatureService` still creates the public projection. In `_snapshot`, revalidate the READY route's live identity before reading its checkpoint; use the route returned by the revalidation rather than mixing its identity with an earlier route's `state_dir`. If the admitted route changed during the handoff, refuse rather than combining snapshots. Keep archive-only handling. Status/result may run bounded Git identity preflight but no Git status scan, execution lease, provider or state write.
4. In `FeatureSession._validate_operator_config_path`, keep the existing external-boundary checks and, for scoped execution, require the supplied absolute path to be canonical. Add a scoped opt-in to `load_config` that takes that path without resolving it again and reads it with `scoped_fs.directory_chain(Path("/"), source.parts[1:-1])` and `read_regular_file` (1 MiB cap for scoped operator YAML, including exact-boundary coverage). Decode those exact bytes as UTF-8 and reuse the normal YAML/model validation. Map missing, unsafe, over-cap, decode and parse failures to `ConfigError` with fixed scoped diagnostics, omitting paths, values and raw exceptions. Keep implicit/default loading and legacy CLI behavior unchanged. Exact replay, inspection and cancel still do not open the config.
5. At keyed admission in `WorktreeManager.create_keyed`, validate the canonical managed parent and its ancestors before `mkdir`, `chmod` or Git provisioning. Reuse `_refuse_symlink_below` from the canonical source parent and require any existing managed parent to be a real directory owned by the effective UID. In `FeatureSession.start`, take the existing feature execution lease before freezing worktree-dependent approval/baseline or creating provider/state/journal objects; verify the scoped READY record and pinned HEAD there using `revalidate_locked`. Keep config parsing before admission, one workflow driver, the original startup cancel-marker behavior, and the legacy create/adopt path.

### Required Interfaces and Contracts

- No request carries workspace, config or permission input. Foreign or missing managed routes use `not_found`; unsafe route/state uses `state_unavailable` or existing `inspection_required` for ambiguous effects. Invalid config at execution uses `configuration_rejected`; scope moved before call remains `invalid_scope`.
- Preserve CLI handling of explicitly adopted worktrees; service access remains managed-only. Preserve already-admitted terminal/archived status and no-config cancellation.
- The supported boundary covers repository content and existing OS-local ownership checks. It does not promise isolation from a local principal that can mutate trusted directories and the process concurrently.

### Requirement Evidence

Original Request requirements 2, 4 and 5; ADR-004; ADR-005 §§2, 7; v1-07 Ownership and location; v3-02 phase 01 checkout-scope contract.

### Error Handling and Logging

Reuse existing service mappings and fixed config refusal categories. At DEBUG emit operation/category only for new decisions; WARN for invalid route/config provenance. Do not log paths supplied by denied inputs, config values, feature descriptions, raw exceptions or tokens.

### Tests

- In `tests/integration/test_scope.py` extend the existing separate/sibling checkout fixtures over `status`, `result`, `diff`, `review_challenge`, `decide_review`, `resume`, and `cancel` with the appropriate grants. Assert equal not-found behavior, no dispatch, no marker and no changed target checkpoint. Exercise the scoped session handoff refusal by substituting typed identity/refusal outcomes at the existing manager seam; no filesystem race timing.
- Test invalidated config provenance with a disposable config fixture before executable start/resume: leaf and ancestor refusal, non-regular leaf, exact byte cap/over cap, invalid YAML and fixed diagnostics. Prove exact replay and cancel work without rereading it. Assert READY identity refusal stops before checkpoint access, scoped cancel checks again after acquiring the finalization lease, and unsafe marker evidence leaves marker/checkpoint bytes intact. Assert unsafe managed parent refusal leaves the external canary unchanged with no route/worktree created, and pin drift blocks approval/provider/checkpoint construction. Keep normal CLI configs and managed/adopted behavior exercised.

### Acceptance Criteria

Forbidden or changed scope authorizes zero provider, check or patch calls and causes zero marker/checkpoint writes to the foreign route; valid scoped operations and legacy CLI behavior still pass with unchanged schemas.

### Verification

`env -u DEEPSEEK_API_KEY uv run --offline --locked pytest -q tests/integration/test_scope.py tests/integration/test_start.py tests/integration/test_control.py tests/workflow/test_session.py tests/worktree tests/cli/test_feature_isolation_e2e.py`

## Task 2: Correct keyed start contention errors

### Intent

Resolve the observed `test_competing_starts_launch_at_most_one_workflow` failure: an allocation loser can currently be reported as uncertain because the service sees the winner's published route after the loser receives `WorktreeBusy`.

### Implementation Steps

1. Add `KeyedAllocationBusy(WorktreeBusy)` in `errors.py` and a default-preserving keyword-only `busy_error: type[WorktreeBusy] = WorktreeBusy` to `registry.exclusive_lease`. The subtype is raised only on failure to acquire the allocation lease in `WorktreeManager.create_keyed`; feature-lease and post-publication failures keep their current category.
2. In `FeatureService.start`, catch `KeyedAllocationBusy` before generic failures and return `ServiceError("busy")` without probing another caller's route. Map the existing `WorktreeConflict("idempotency_conflict")` at its known keyed-admission boundary even if another caller published between lookups. Do not change duplicate handling or admission serialization.
3. Replace `_keyed_record_or_none`'s swallow-all behavior with the existing `_keyed_record` distinction between missing and unusable evidence. Keep known config rejection and pre-admission contention separate. Treat the existing keyed routing durability failure, failures after `FeatureSession.start` returns, and failed projection after matching an existing digest as `operation_uncertain`. For other failures during the session, use a checked recovery read: a matched admission or unreadable evidence after the attempted start is uncertain; genuine absence retains the original safe error. Attach an ID only when a checked route matched the request digest, including an already-proven match in the same call. An initial lookup failure before the attempt retains the existing safe error.

### Required Interfaces and Contracts

- Pre-admission contention → `busy`; exact existing digest → `duplicate`; conflicting exact key → nonretryable `idempotency_conflict`; actually ambiguous post-admission outcome → `operation_uncertain` with the admitted feature ID when known. Same-key retry only; no retry loop, digest recomputation rule or routing change.

### Requirement Evidence

Original Request requirements 2 and 4; v3-02 phase 02 explicitly specifies allocation contention as `busy`; `docs/integration-api.md` Stable errors. The current competing-start failure is planning-time test evidence, not evidence of duplicate mutation.

### Error Handling and Logging

Reuse the registry busy event and log only outcome codes. No raw key, digest, exception or payload. A projection problem after possible admission must not masquerade as a safe retry.

### Tests

- In `tests/integration/test_start.py`, retain the real two-caller test. Exercise the real allocation lock with a deterministic fixture; use typed fault injection for the post-admission busy, failed route reread and failed projection branches. Assert codes, `retryable`, presence/absence of scoped ID, and no new provider calls on exact replay. Include the late conflicting digest and preserve existing crash and uncertain-publication tests.

### Acceptance Criteria

The refusal categories match the four cases above. The competing-start test asserts at most one route, one worktree and one set of provider sends, and no replay reruns admission.

### Verification

`env -u DEEPSEEK_API_KEY uv run --offline --locked pytest -q tests/integration/test_start.py tests/worktree`

## Phase Risks and Mitigations

- A scoped adapter change can break trusted local CLI operations; leave default legacy manager and config behavior intact and run CLI/worktree regression suites.
- Distinguishing lock sites by their exception text conflates pre- and post-admission errors; use the typed signal.
- Rollback: revert each task's code and tests together; no schema migration or state rewrite.

## Phase Completion Checklist

- Each task passes its named verification and criteria; update the matching checklist entries in `index.md`.
