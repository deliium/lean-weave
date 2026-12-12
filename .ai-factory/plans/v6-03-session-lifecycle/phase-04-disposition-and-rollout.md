# Phase 4: Close the runtime decision and bound any follow-up

Plan: [index.md](index.md)  
Tasks: 4  
Depends on: Tasks 1 and 3. Include Task 2 if gated in.

## Objective

Record a clear reuse, NO-GO, or separately approvable opt-in recommendation with a tested fallback to existing V3 control.

## Current-Code Evidence

| Path | Symbols or section | Reuse/boundary |
|---|---|---|
| `src/lean_weave/integration/service.py`, `workflow/session.py`, `workflow/context_lifecycle.py` | `FeatureService`, `FeatureSession.resume`, existing context mode selection/fallback | V3 behavior stays authoritative, including opt-in V2 and strict refusal rules. |
| `tests/integration/test_control.py`, `tests/cli/test_feature_recovery_e2e.py` | Review/cancel, idempotence and uncertainty checks | Disablement changes no durable approval, attribution or effect state. |
| [V6-01 execution outcome](../v6-01-stage-context-compiler/index.md#execution-outcome), [V6-02 execution evidence](../v6-02-artifact-memory/index.md#execution-evidence), [V4-02](../v4-02-omp-backend-adapter/index.md) | Withdrawn compiler activation, reused native recovery, managed OMP NO-GO | No evidence authorizes reopening any of these runtime paths here. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `.ai-factory/plans/v6-03-session-lifecycle/index.md` | Update in execution | Record the gate results and disposition. |
| `src/lean_weave/`, `docs/`, `.ai-factory/{adr,ROADMAP.md,RULES.md}`, `benchmarks/release_*.py` | Read-only for this plan | No rollout, user setting, authority, installed API or certification edits. Required docs checkpoint: record in the bundle that no product behavior was retained; route actual product documentation through `/aif-docs` only in a separate approved rollout. |

## Task 4: Decide runtime retention and define V3 fallback

### Intent

Close on evidence rather than implementing a new lifecycle owner to fill an unavailable comparison cell.

### Implementation Steps

1. Choose **REUSE / ALREADY COVERED** if available native or the scoped standalone owner meets the supported lifecycle need at the same quality and the observations expose no material unmet need. Keep default behavior. Choose **NO-GO** for the unsupported optimization when verification/ownership fails, a comparative cohort or real charge is unavailable, the gain fails the frozen gate, or fewer changes achieve the same result. A NO-GO ends this bundle successfully when the evidence and gaps are documented.
2. Recommend a separately approved, limited rollout only if a reproduced caller gap remains after existing-owner reuse, the candidate changes one bounded existing-owner decision, and the matched gates pass for every normal or repair lane in the proposed scope. An unavailable repair lane excludes repair from that scope; it does not inherit a normal-lane result. Use the same baseline eligibility and full-schedule cost per verified success as Tasks 2–3: require a matched V3 baseline, compare against the cheapest eligible unchanged control with complete comparable charges and positive cost, and require ≥15% lower observed whole-task cost per verified success. Also require no cost regression on any matched task/repetition, no drop in verified success/check coverage, no additional sends, retries or uncertain effects, and no more than +10% median execute-to-verdict wall time excluding explicitly reported human wait. A missing timing window or unresolved order/cache confound blocks this gate. Compare complete task-attributed provider charges reconciled to billing evidence; a tariff model alone can motivate future measurement. Report state bytes and reconstruction overhead, show no new state schema, process owner, dependency or model call is required, and estimate maintenance against the measured gain. The two-repetition internal gate is a screening criterion, not a statistical or release claim.
3. Define the only eligible follow-up shape: one explicitly opted-in local checkout, one pinned backend/model and approved clean boundary class from the measured cohort; default off and excluded from strict unsupported lanes. Run an offline shadow recommendation first, then at most five locally authorized canary feature runs in a separate approval with a predeclared stop/usage cap. Compare each against V3 with identical check contract. Any missing mandatory check, scope drift, cost ceiling breach, loss of receipt attribution, or uncertain effect stops further admissions immediately. Recheck exact entrypoint and config path on the future execution base before designing a knob; this bundle adds none.
4. Fallback contract: off, ineligible, unknown economics or canary stop before dispatch leaves the native V3 path under the current trusted `context.workflow_mode`: `v1` stays V1; `v2` keeps strict refusal; explicit `v2-with-v1-fallback` may use V1 only under the existing native fallback guards and must report the effective strategy. After dispatch/effect uncertainty, normal native hold/inspection or explicit cancel takes precedence; never auto-restart, replan, reissue approval, switch worktree, reset the ledger or rerun a check to mask uncertain publication. Return to ordinary `FeatureService` status/resume/control at the next safe existing boundary.
5. Document three separate outcomes: plan/code verification; internal observations (offline scripted/estimated or properly attributed real measurements); and formal external release certification, which is out of scope. Record the docs checkpoint and the reason for any unavailable lane. Managed OMP requires separate V4 authority/effect/budget/stop proof even if a standalone cost receipt is eventually favorable.

### Required Interfaces and Contracts

- No new product API, schema, rollout switch, command, approval flow or ledger in this bundle. The disposition is an index subsection with evidence links, gating outcome, matched denominator and fallback behavior.
- A recommendation cannot authorize paid calls or user configuration changes. Reuse `FeatureService` scope and trusted terminal decisions; policy advice carries no approval.

### Requirement Evidence

Original Request items 4–5 and Decision gate; ADR-002/004/005; V3 review/cancel and V4 audit dispositions. Check disabled, unavailable, strict refusal, unresolved effect, settled, cancelled and terminal cases against the same V3 owner.

### Error Handling and Logging

Use fixed decision labels `reuse`, `no_go`, `follow_up_eligible` and safe counts only. Missing required evidence is a reason to close or defer, never a positive comparison. No full costs derived from raw prompts or local counters.

### Tests

`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider tests/integration/test_control.py tests/integration/test_cli_parity.py tests/workflow/test_context_lifecycle.py tests/cli/test_feature_recovery_e2e.py` in private scratch. Review the installed pipeline diff and confirm there is no new product wiring. Use the same evidence when already run on an unchanged execution base.

### Acceptance Criteria

The conclusion is traceable to the frozen success, verification, timing and accounting gates. It provides normal V3 operation and a fail-closed rollback path without introducing runtime changes. A scoped experiment may close NO-GO with no real three-arm comparison.

### Verification

Reconcile the index decision with Phase 3 pair counts/outcomes and check the code and governance diff. Verify the bundle with the installed ultra contract; keep external release tooling untouched.

## Phase Risks and Mitigations

- Rollback: no runtime rollout in this plan. For a later approved rollout, disable future policy selection, preserve existing journals and checkpoints, and reconcile active runs through the native owner.
- Overhead estimate: no model tokens or spend here; ≤180 seconds of local compatibility checks (reuse Phase 3 where possible), zero new product paths. A later paid cap needs explicit approval and measured receipts; no assumed dollar amount.

## Phase Completion Checklist

- Record the explicit scoped disposition and evidence boundary.
- Update only the index progress entry.
