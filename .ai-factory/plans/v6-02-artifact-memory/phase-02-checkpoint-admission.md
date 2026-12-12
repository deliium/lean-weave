# Phase 2: Close the verified native admission gap

Plan: [index.md](index.md)
Tasks: 2
Depends on: Task 1 and current confirmation of each normal-entry persistence gap.

## Objective

Keep accepted request and plan content exact. Refuse detected credentials before publishing either object, with V3's existing public error/status contract.

## Current-Code Evidence

| Path | Symbols / relevance |
|---|---|
| `src/lean_weave/cli/commands/feature.py` | `feature_command` delegates to `FeatureSession.start`. |
| `src/lean_weave/workflow/session.py` | `FeatureSession.start` loads validated config, then allocates a worktree and calls `run_feature`. |
| `src/lean_weave/workflow/orchestrator.py` | `run_feature`/`run_simple` persist exact input before stage preparation; `_plan_stage` persists the normalized plan and review gate; `_drive` already maps `PlanValidationError` to `invalid_plan`. |
| `src/lean_weave/app.py` | `create_orchestrator` has the trusted `llm.api_key_env` for standalone and managed construction. |
| `src/lean_weave/context/policy.py`, `src/lean_weave/logging_setup.py` | `contains_secret` and `configured_secret_values` already own high-confidence detection and exact configured environment values. |
| `src/lean_weave/integration/service.py` | `_sensitive_text`/`start` reject under `invalid_request`, preserving keyed replay ordering and safe projections. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `src/lean_weave/workflow/session.py` | Modify | Refuse the native request before constructing the allocation manager or changing routing. Preserve cancel path and routing. |
| `src/lean_weave/app.py` | Modify | Supply configured environment variable names to the existing orchestrator factory. |
| `src/lean_weave/workflow/orchestrator.py` | Modify | Apply admission before state creation, before plan publication and before active legacy resume. |
| `src/lean_weave/context/policy.py` | Modify | Provide a shared text predicate combining the existing credential classifier and exact configured secret values. |
| `tests/cli/test_feature_recovery_e2e.py`, `tests/workflow/test_orchestrator.py` | Modify | Pin negative cases and unchanged safe checkpoint/replay. |

## Task 2: Refuse sensitive requests and plans before persistence

### Intent

Fix the two confirmed data-admission defects at their existing ownership boundaries. No new artifact transport, store, schema, persistence channel or discovery feature.

### Implementation Steps

1. Add `contains_sensitive_text(text: str, *, secret_env_names: Sequence[str] = ("DEEPSEEK_API_KEY",)) -> bool` in `context/policy.py`, reusing `contains_secret` and `logging_setup.configured_secret_values`. Treat empty environment values as absent. The caller supplies trusted variable names only. Confirm the dependency stays acyclic (`logging_setup` does not import context); leave V3's existing wrapper, stable errors and keyed ordering unchanged.
2. In `FeatureSession.start`, after validated operator config is available and before `WorktreeManager(...)` for allocation, check the normalized description against the configured `loaded.config.llm.api_key_env` and `DEEPSEEK_API_KEY`. Raise `ConfigError("sensitive_request")`. No route, worktree, checkpoint, journal, provider or check on refusal.
3. Add a keyword-only `secret_env_names` to `MinimalWorkflowOrchestrator` defaulting to `("DEEPSEEK_API_KEY",)` for existing direct callers. Have `app.py::create_orchestrator` supply the union of that default name and `context.config.llm.api_key_env` through its existing `extra` kwargs. Retain names only; read values through the existing predicate. In `run_feature`/`run_simple`, apply that predicate before first write. Check the normalized `run_simple` plan before assigning it to state.
4. In the orchestrator, inspect every string key or leaf in the normalized `FeaturePlan.model_dump(mode="python")` (including nested settings and reconciliation, lists and normalized filenames). Use an iterative traversal over mappings and lists, bounded by existing plan limits or the legacy checkpoint size limit. Do not scan raw provider payloads, join unrelated leaves or alter accepted content. At `_plan_stage`, run it immediately after `parse_plan_response` and before `_capture_baseline`, `state.plan` assignment and gate publication. For a detected plan credential, finish the prepared V2 stage with `invalid_plan` when present, then raise fixed-detail `PlanValidationError`; `_drive` uses existing `invalid_plan` handling. Keep settled usage and close the attempt using the existing terminal path; do not retry, publish an unsafe gate or proceed to implementation.
5. At `resume`, retain strict review precheck and terminal handling, then check stored request and normalized plan before attempt closure, checkpoint writes or dispatch. On a known match fail with a fixed `ConfigError("sensitive_checkpoint")`; scoped `resume` and `decide_review` already map `ConfigError` to `configuration_rejected`. No write, consume, or reissue of the approval on this refusal. Keep `FeatureSession` durable cancel precedence and terminal inspection. `_finalize_cancelled_locked` and worktree archival can preserve legacy bytes containing secrets; record this as a separate NO-GO, without disabling cancellation or mutating/removing legacy checkpoints.
6. Keep plaintext review capability and any confirmed diagnostic persistence as separate full-at-rest blockers. Do not claim that admission sanitizes existing data or detects arbitrary unknown secrets.

### Required Interfaces and Contracts

- No new public service method, command, config or schema. Native request denial uses `sensitive_request`; rejected generated plans end `invalid_plan`; recognized contaminated execution attempts use `sensitive_checkpoint` internally. Preserve V3's `invalid_request` on sensitive starts and existing generic `configuration_rejected` on protected resume. Accepted plans/requests remain exact.
- Matched nonempty configured values and high-confidence patterns are refused. Environment variable names and nonsecret text remain usable. Rejection binds to existing owners, never to a weaker fallback.
- Existing terminal inspection and human cancellation remain possible. Disposition of an already-contaminated checkpoint is manual; the feature is not automatically resumed, scrubbed, archived or deleted by this fix.

### Requirement Evidence

Original Request item 2 and verification; ADR-004 secret boundary; `.ai-factory/RULES.md` environment-only secrets. Existing V3 guard supplies the baseline for meaningful compatibility, not authorization to expose artifact text.

### Error Handling and Logging

At most one structural event per refusal: DEBUG stage and `outcome=sensitive_request` or the existing fixed CLI/service error. No input snippets, secret values, configured env names, private paths or model payloads. Fail before any side effect at the relevant admission boundary.

### Tests

Use fake credential-shaped and exact custom environment canaries plus a normal request that includes a variable name and acceptance text. Assert no initial checkpoint, journal or route and zero sends/checks for rejected CLI starts. Assert no checkpoint on direct `run_feature`/`run_simple` rejection. Script goals and nested plan fields with canaries on native V1 and strict V2; require one settled PLAN send, `invalid_plan`, no plan/gate persisted, and zero later sends, effects or checks. Seed contaminated request and plan in separate fixture checkpoints: normal/strict active resume must leave bytes and usage unchanged, terminal reads remain available, and a durable cancel keeps existing behavior (including legacy byte retention). Confirm successful `FeatureService` starts, original V3 denial, and scoped error mapping; add assertions in `tests/cli/test_feature_recovery_e2e.py` and `tests/workflow/test_orchestrator.py` and run existing V3 suites.

### Acceptance Criteria

Both HEAD canaries become negative persistence tests for new requests and plans. The legacy rejection and cancel lanes have separate expected outcomes; preserving a pre-existing contaminated file never counts as a clean-at-rest pass. Ordinary accepted content continues through the same authorities. No claim of full at-rest readiness.

### Verification

```sh
.venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/cli/test_feature_recovery_e2e.py tests/workflow/test_orchestrator.py \
  tests/integration/test_start.py tests/integration/test_cli_parity.py
```

Run with a 120-second bound, no paid calls. Existing service and legacy-clean cases pass along with new refusal cases.

## Phase Risks and Mitigations

- Replacing checkpoint text would change accepted intent. Refuse the complete input rather than replacing substrings.
- Rollback: withdraw only the admission edits and corresponding regression additions if the gate fails, no schema/data rollback; retain baseline evidence and document the known defect. Never restore or erase individual user checkpoints as part of rollback.
- Estimated overhead: zero added stored bytes, model input, sends or spend for valid inputs. Bound additional admission time to 10 ms median per call on fixture inputs and worst-case fixture-length stress; measure locally (not an observed result).

## Phase Completion Checklist

- Re-run the canary and parity before marking Task 2 as verified.
- Record any remaining sinks and whether the retention gate is blocked.
