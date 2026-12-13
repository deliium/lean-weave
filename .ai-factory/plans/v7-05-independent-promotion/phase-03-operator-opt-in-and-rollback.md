# Phase 3: Operator opt-in and rollback

Plan: [index.md](index.md)  
Tasks: 4  
Depends on: Phases 1–2 / Tasks 1–3. The audit exercises only a synthetic opt-in; a real candidate requires separate express authorization from the personal operator and complete real evidence.

## Objective

Demonstrate reversible selection via the existing versioned external configuration path. Keep candidate recommendations outside the native feature review API and preserve the existing policy on current evidence.

## Current-Code Evidence

| Path | Symbols / checks | Reuse and limit |
|---|---|---|
| `src/lean_weave/cli/app.py`, `src/lean_weave/cli/commands/feature.py`, `src/lean_weave/cli/commands/config.py` | global `--config`, `feature_command`, `resume_command`, `cancel_command`, `config show` | Explicit config per command; stock feature CLI constructs a session without an injected backend. The inspection command redacts scopes/checks to counts, so it proves selection only. |
| `src/lean_weave/config/models.py`, `src/lean_weave/app.py` | `ContextConfig.workflow_mode`, `create_orchestrator` | V1 default; existing `v2` and `v2-with-v1-fallback` are separate opt-ins. Preview flags do not select workflow policy. |
| `src/lean_weave/integration/service.py`, `src/lean_weave/adapters/mcp/approval.py`, `src/lean_weave/workflow/session.py` | `FeatureService.start`, `decide_review`, `run_approval`, `FeatureSession._select_checks`, `resume` | The trusted in-process host can inject a backend into the existing service. Feature review and drift checks do not authorize promotion. `_select_checks` refuses workspace-code checks without a backend. |
| `docs/v2-release-evidence.md`, `benchmarks/release_evidence.py`, `benchmarks/release_blind_capture.py`, `benchmarks/release_blind_score.py` | Formal release protocol and verdict | Separate pipeline; never called or modified by this runbook. `READY` is not an internal approval label. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `.ai-factory/plans/v7-05-independent-promotion/index.md` | Modify during execution | Record sandbox-free scratch config selection, native protections and audited disposition, without creating an approval. |

## Task 4: Verify sole authority and reversible opt-in

### Intent

The personal operator alone can deliberately choose a candidate for a bounded set of new features, and can restore the previous policy without editing checkpoints, loosening gates or overwriting the previous config.

### Implementation Steps

1. Under the future operator procedure, retain the exact previous external config under an immutable-by-procedure versioned filename and exact digest. The candidate version is separate, has one approved policy change, and uses only existing config fields supported by the already deployed trusted executable. Candidates needing new runtime fields, deployment or a new authority mechanism require a separately approved plan. Do not change user configuration during this audit.
2. For future opt-in only, the personal operator acts through their own channel inaccessible to agents/runners, reviews the frozen comparison, and records a dated decision against both freeze digests, the comparison digest, exact prior/candidate config hashes, product/lock identity, route/check scope, expiration and ceilings for new starts/time/cost. An agent-provided declaration, an old decision, tool output, review token, or authorization for another config or feature is not consent. Before each eligible start, revalidate the binding and expiry/scope, budget remaining, untouched gates, prior config availability, and precise config delta. If identity or permission cannot be established, stop candidate starts. This is a manual operator boundary, not machine-enforced authorization for arbitrary same-user callers.
3. Before a future specifically authorized start, require the actual route to support every frozen required check and the protected execution boundary from Phase 1. If any check runs workspace code, stock `wl feature` has no injected backend and is ineligible; use only an already approved trusted in-process host that binds the exact config to `FeatureService` and supplies the existing approved `IsolationBackend`, or keep `NO CHANGE` pending refinement. Backend injection enables the check boundary; it does not by itself prove protection of the operator or holdout data. Never remove checks or change their `runs_workspace_code` declarations to fit a route. Stock `wl --config /operator-controlled/<approved-version>.yaml feature "<bounded task>" --review` is conditional on the approved check set and actual execution boundary being supported. Normal feature review remains required before implementation; starting review may dispatch a provider call. Do not repoint any shared default, service, MCP, wrapper, or background process. Record each start and observe native results/checks/usage. The selection simulation uses scratch `config show` only; the separate existing refusal test uses scripted transport and must observe zero sends.
4. Rollback trigger: operator revocation, expiry, limit, regression, missing receipt, drift or a failed observation. Stop selecting candidate config for new work, and return to the exact verified prior config via the next explicit `--config` selection. If the prior config also fails identity validation, stop rather than guessing or silently falling back. Observe in-flight candidate work with `wl status <feature-id>` via its existing route; under authorized operator action use `wl cancel <feature-id>` and verify terminal disposition before relying on stop. A pending effect or uncertain cancellation stays unresolved; do not switch config mid-resume, reset worktrees, modify already-created effects, rewrite state, or claim config rollback undoes code edits. Resume an eligible in-flight feature only under its original frozen authority if the operator explicitly chooses to continue. Revoked or expired evidence requires a new decision before any later opt-in.

### Required Interfaces and Contracts

Human-authored decision record in the same protected domain as Phase 1: `internal-operator-decision-v1`, UTC decision time, both freeze digests and comparison digest, prior/candidate config digests, source/lock identity, approved route/check/isolation scope, expiry/caps, decision and reason. Allowed dispositions: `APPROVE OPT-IN`, `REJECT`, `NO CHANGE`, and a subsequent `REVOKE` referencing an actual approval. Only `RECOMMEND OPT-IN` with all bindings current can be considered for approval; the operator may still decline. Validation result, approval, and explicit configuration selection are separate actions. Current audit output: `NO CHANGE`, no approval ID, no config edits, no live dispatch.

### Requirement Evidence

Original Request items 4–7; ADR-002/004/005; existing scoped config/review semantics and V3 client closeouts; historic V2 `READY` reserved for its own process.

### Error Handling and Logging

DEBUG decision/evidence digest and safe reason codes (`no_candidate`, `no_authority`, `stale`, `regression`, `revoked`, `baseline_unavailable`); WARN on blocked selection, unresolved in-flight work, or inability to validate prior config. Keep control channel, review tokens, policy secrets and raw config bytes out of shared artifacts.

### Tests

```sh
timeout 120s env -u DEEPSEEK_API_KEY uv run --offline --no-sync pytest -q -m 'not network' \
  tests/config/test_context_config.py::test_workflow_mode_defaults_to_v1_and_validates_values \
  tests/config/test_context_config.py::test_workflow_mode_is_independent_of_preview_flags \
  tests/workflow/test_context_lifecycle.py::test_v2_strict_refuses_no_complete_anchor_before_implement_dispatch \
  tests/cli/test_feature_isolation_e2e.py::test_workspace_code_check_without_backend_refused \
  tests/integration/test_control.py::test_valid_approval_is_consumed_once_before_implementation \
  tests/integration/test_cli_parity.py::test_cli_and_service_cancel_do_not_dispatch
```

In fresh scratch, keep `baseline-v1.yaml` (`context.workflow_mode: v1`) and `candidate-v2.yaml` (`context.workflow_mode: v2`, expressed as nested YAML) with SHA-256 identities. As a **synthetic** approved-selection control, inspect each in baseline → candidate → baseline order via `timeout 10s env -u DEEPSEEK_API_KEY uv run --offline --no-sync wl --config "$absolute_file" config show --format json`. Verify `.context.workflow_mode` and identical file digests before/after; this proves selection and reversal only. Walk the refusal table: agent/harness self-approval → no activation; stale digest or expired approval → no activation; required regression despite valid-looking document → no activation; missing/altered prior config → stop; revoked opt-in → choose verified prior for new starts, never reuse old authorization; pending effect → unresolved, no forced state rewrite. No actual real operator approval is produced by this simulation.

### Acceptance Criteria

Existing default/protection tests pass with no skips, including CLI refusal before any scripted send when a workspace-code check lacks a backend. The synthetic selection returns exactly to the prior policy, invalid recommendations never become activation, and no V2 formal release receipt or label is emitted.

### Verification

Record exact exit statuses/modes, negative controls, and three status lines: implementation audit `PASS`/`FAIL`/`INCOMPLETE`, real benchmark `NOT EVALUATED`, external certification `OUT OF SCOPE`. Preserve `NO CHANGE` even if all tests pass.

## Phase Risks and Mitigations

- Mistaking rollback for undoing effects: old config governs new runs only; rely on native status/cancel and current review authority for work already started.
- Documentation checkpoint: record operator procedure/limitations in the bundle; no product behavior/doc change. Route any future authorized product documentation through `/aif-docs`.
- Overhead estimate: 120 seconds automated plus three 10-second probes and 10–20 operator minutes; zero provider calls/spend and no workflow token overhead. Future review, rollout and rollback labor belongs in `F_upper`.

## Phase Completion Checklist

- All checks pass and rollback simulation is reversible; the current decision remains NO CHANGE.
- Confirm repository changes are restricted to the audit index and mark Task 4 only after verification.
