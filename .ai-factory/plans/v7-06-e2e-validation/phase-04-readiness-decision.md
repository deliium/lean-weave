# Phase 4: Decide internal readiness and next ownership

Plan: [index.md](index.md)  
Tasks: 4  
Depends on: recorded outcomes from Tasks 1–3; an earlier failure precludes readiness, not an honest disposition.

## Objective

Close the audit with a reproducible decision and keep the existing workflow policy unless quality-preserving value is established and separately approved.

## Current-Code Evidence

| Path | Symbols / evidence | Why it matters |
|---|---|---|
| `.ai-factory/plans/v7-03-optimization-lab/index.md`, `.ai-factory/plans/v7-04-intelligence-compilation/index.md` | `no_go` intake; `REUSE EXISTING` | No new mechanism or candidate is established. |
| `.ai-factory/plans/v7-05-independent-promotion/index.md` | Local operator decision and rollback, audit only at inspected HEAD | A recommendation is not approval and the local audit proves no real gain. |
| `docs/v2-release-evidence.md`, `benchmarks/release_evidence.py`, `benchmarks/release_blind_capture.py`, `benchmarks/release_blind_score.py` | Formal V2 evidence owners | Preserve their tracked bytes and do not reuse their verdict. |
| `.ai-factory/adr/ADR-002-orchestrator-langgraph-vs-minimal.md`, `.ai-factory/plans/v3-01-langgraph-orchestrator/index.md` | Accepted orchestrator and deferred alternative | Audit outcomes do not change architecture or defaults. |

## Files to Change

| Path | Action | Responsibility |
|---|---|---|
| `index.md` in this bundle | Update during execution | Record one scoped verdict and the configured documentation checkpoint together with Task 4 progress. |
| `$EVIDENCE/disposition.json` | Create outside checkout | Non-executable decision receipt binding all applicable controls and evidence. |

## Task 4: Apply the internal readiness and no-change gates

### Intent

Make an audited NO-GO usable as a completion outcome without turning missing evidence into readiness or a routine implementation request.

### Implementation Steps

1. Rehash freeze, control and comparison receipts and check scope with `git diff --name-status "$INSPECTED_HEAD" HEAD`, `git diff --name-status HEAD` and `git status --short --untracked-files=all`. No runtime, source/test/config, dependency, governance, formal-release tooling or protected-input modifications are authorized in this audit, except the documentation checkpoint in this bundle's `index.md`: the five bundle files may appear untracked (before commit) or `index.md` as modified (after commit), and are expected. Exclude `.ai-factory/plans/v7-06-e2e-validation/` from the unauthorized-change set while still failing on any change to prerequisite plans, ADRs, `RULES.md`, formal-release tooling, source or tests. A different base revision or altered scope is handled by Phase 1; acknowledge existing local prerequisite artifacts without editing them.
2. Apply the decision table below in order. Record `plan_verification` independently of `internal_readiness`, `real_benchmark`, `runtime_disposition` and `external_release`. Put reason and next owner on any unmet mandatory input. `INTERNAL NOT READY` on non-admission means no candidate is ready; it does not revoke the baseline's own prior assessments. Distinguish lack of measured benefit from demonstrated negative value.

   | Observed case | Outcome |
   |---|---|
   | Required offline control failed, evidence false, or a required audit prerequisite missing | `FAILED` or `BLOCKED` audit; `INTERNAL NOT READY`; `NO CHANGE`. Keep unfinished failed/blocked checkboxes open. |
   | Offline audit passed with real non-admission | Audit `PASS`; real `NOT EVALUATED`; `INTERNAL NOT READY` for an optimization; `NO CHANGE`; runtime NO-GO. |
   | Valid real comparison with a quality/approval/recovery/security regression, omitted mandatory anchor/check, or no positive conservative economics | `INTERNAL NOT READY`; `NO-GO` / `NO CHANGE`; mark real evidence measured only where complete, with the reason. |
   | Real run admitted but incomplete, uncomparable, or statistically inconclusive | `INTERNAL NOT READY`; `NO CHANGE`; preserve partial evidence; no claimed savings. Record incomplete admitted execution as blocked/failed where required. |
   | All offline and real gates pass for the bound candidate, with reproducible conservative benefit | `INTERNAL READY` only for the named opt-in candidate and evaluated scope; recommend separate operator decision under V7-05. No activation by this bundle. |

3. Finalize the documentation checkpoint in the index: record tested capability, owner/overlap, scoped evidence and limits, missing or unobserved costs, and total study overhead. Bundle-only findings do not require a product-doc edit; any later approved product behavior or external release proposal follows its owner workflow. Leave formal external certification `OUT OF SCOPE`.

### Required Interfaces and Contracts

- `disposition.json` version 1: freeze and receipt digests, bound revision, audit status (`PASS`, `FAILED`, `BLOCKED`), internal readiness (`INTERNAL READY`, `INTERNAL NOT READY`), real benchmark (`MEASURED`, `NOT EVALUATED`, with separate effect confidence), runtime action (`NO CHANGE`, `NO-GO`, `RECOMMEND SEPARATE OPT-IN DECISION`), external release `OUT OF SCOPE`, reasons, required control counts and affected scope. Non-consumable by runtime configuration or approval.
- Verified audit scope and authorization remain distinct. If an actual missing functionality is newly demonstrated, document its current owner, small exact path, reproducing bounded evidence, possible reuse and expected total cost for approved refinement; no runtime edit or new worker/store/tool loop follows automatically.

### Requirement Evidence

Original Request acceptance, decision gate, work 5–7 and planning requirement 8; ADR-002/005, `.ai-factory/RULES.md`, V7-04 reuse and V7-05 sole operator ownership.

### Error Handling and Logging

INFO: decision, scope, accepted counts and remaining limitations. DEBUG: safe revision and evidence hashes. WARN: unmatched binding, unknown required data or failed gates. Never print raw evidence. Do not label an absent optional real run a failed product test.

### Tests

In at most 10 operator minutes, replay the decision table on six scratch rows: no candidate; required skip; missing anchor in both arms; full safety with equality at the cost threshold; inconclusive complete small sample; fully passing **synthetic** candidate. The first five must not recommend. A synthetic passing row demonstrates decision logic only; the recorded evidence class must prevent a real readiness decision. Confirm exact changed-path review using `timeout 30s git diff --check` and manual comparison of permitted paths with status output.

### Acceptance Criteria

Every status is supported by the bound evidence and the result does not tape over a prior failure. Phase 4 can record a valid NO-GO/NO CHANGE after passing its controls, while failed prerequisite checkboxes stay open. Formal-release files, user settings and runtime stay unchanged.

### Verification

Check the decision receipt against the index, prerequisites, numeric bounds and pre/post digests. Verify that any claimed `INTERNAL READY` has real authorized evidence with every applicable gate passing; a test or plan pass cannot supply it.

## Phase Risks and Mitigations

- Rollback: retract the evidence-bound recommendation/receipt if a binding changes; retain raw observations and native state, keep the approved prior policy. No promotion or changes to roll back in this audit.
- Estimated overhead: 10–20 operator minutes, no new workflow dispatch, zero live provider tokens and USD 0 provider spend.

## Phase Completion Checklist

- Decision table exercised, independent statuses recorded, and Task 4 updated only for the disposition actually verified.
