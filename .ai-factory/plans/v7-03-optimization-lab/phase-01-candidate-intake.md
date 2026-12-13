# Phase 1: Candidate intake and ownership

Plan: [index.md](index.md)  
Tasks: 1  
Depends on: the V7-01 accounting audit and the V7-02 admission outcome (a verified skip is a valid input).

## Objective

Apply the Anti-Fluff gate before preparing a run. At the planning revision the expected disposition is `no_go`: there is no admitted candidate.

## Current-Code Evidence

| Path | Ownership or evidence |
|---|---|
| `../v7-01-economic-baseline/index.md` | V7-01 reconciled 8/8 scripted outcomes and 252 scripted tokens. Real billing, matched cohort and break-even are unavailable. |
| `../v7-02-adaptive-context-policies/index.md` | Audit closed at the previous executable revision; its closeout is committed at the V7-03 planning revision. No safe candidate gap, verified skip, no held-aside claim. |
| `../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md`, `../../adr/ADR-005-optional-external-client-protocol-adapters.md`, `../../RULES.md` | Native execution, authority, defaults and client boundaries are binding. |
| `../../../src/lean_weave/benchmark/models.py` | `WorkflowVariant` and `workflow_variant` are the existing owner of named workflow benchmark treatments. |
| `../../../docs/v4-execution-contracts.md` | V4-01 documents native execution authority and task-level evidence limits; there is no alternate executable V4 contract to wire. |

## Files to Change

| Path | Action |
|---|---|
| `.ai-factory/plans/v7-03-optimization-lab/index.md` | During execution, record admission and input provenance in the progress ledger. |
| `$EVIDENCE/admission.json` | External sanitized receipt required for an admitted run so Phase 2 can bind its digest; on non-admission record in the index only. No runtime file or intake CLI. |

## Task 1: Apply the Anti-Fluff candidate gate

### Intent

Demonstrate a repeatable gap and accountable ownership before spending experiment resources.

### Implementation Steps

1. Resolve HEAD/tree and compare with the index. Read V7-01's accounting result and V7-02's disposition, including their evidence class, relevant source fingerprints and availability. Record exact input paths and hashes of any plan artifacts relied on. If an input is absent, altered or merely asserted, qualify the evidence; resolve required provenance before admitting a candidate. Do not reconstruct missing evidence by running a candidate.
2. Review at most one proposed candidate against the inventory, including the native fixed V1 and V2 behavior, V5 knowledge, and external tools that own their own sessions. Confirm that the measurand reflects the hypothesized bottleneck and that an existing setting or normal workflow action does not already resolve it. For this revision V7-02's adaptive selector is excluded by its own disposition; the V7-01 control matrix is neither a candidate nor real economic evidence.
3. Apply the intake contract below. Return a reasoned disposition per missing or failed requirement. Do not invent numeric measurements, substitute prompt length for whole-task cost, or use synthetic inputs to turn the current missing real baseline into an admitted economic hypothesis.

### Required Interfaces and Contracts

One operator-reviewed candidate record contains:

- Candidate ID, named accountable maintainer and authoritative subsystem; one mechanism and the exact existing named variant or a reason it cannot be exercised. Name the baseline variant, the one effective configuration leaf with its exact before/after values, and the Phase 2 `strategy` comparator axis. A matching variant label alone is not a compatible comparison.
- Repeatable bottleneck with task IDs, reproduction conditions and at least two observations of the same symptom; measured same-scope baseline with units, artifact hashes, sample count and quality result. Say which behavior cannot already be obtained through an existing setting, verified knowledge, client or workflow tool.
- A falsifiable benefit threshold in the same units, maximum acceptable regression per protected metric, fixed engineering/operator cost, recurring runtime/storage cost and maintenance estimates (with assumptions). A local overhead hypothesis may use local timings only; a token/billing savings claim needs the V7-01 real denominator and evidence. Projected benefit must plausibly exceed the scoped fixed and recurring costs without changing quality.
- Protected approved verification/oracles, workspace scope, exact dependency/anchor requirements and refusal/fallback expectations; Phase 2's fixed budget and stop rules or stricter values; explicit rollback owner/action. No protected setting may be the manipulated variable.

Decision precedence: `rejected` for a proposed authority, approval, dependency, verification, promotion or budget bypass; `already_covered` if verified unchanged functionality meets the need; `parked` for missing evidence, non-repeatable symptoms, no cost case, or a treatment outside the existing benchmark selectors; `admitted_offline` only when every gate passes and execution is explicitly in scope. `no_go` is the plan disposition when there is no admissible candidate; retain per-candidate reasons if one was submitted. Paid authorization is a separate decision and cannot be encoded as a candidate field that grants authority.

### Requirement Evidence

Original Request work 1, 6–7 and Single Ownership; V7-01 evidence limits; V7-02 verified skip; V4-01 audit and ADR-002/005.

### Error Handling and Logging

INFO: decision and owner; DEBUG: source revision, candidate ID, evidence hashes and reason codes; WARN: missing prereqs, conflicting ownership or attempted protected-setting change. No raw prompts, task contents, absolute private paths, keys or config bodies.

### Tests and Verification

Read-only checks: `git rev-parse HEAD 'HEAD^{tree}'`, `git status --short --untracked-files=all`, and `git show HEAD:.ai-factory/plans/v7-01-economic-baseline/index.md`. Read V7-02's committed index, checking its cited evidence revision and `no_go`/`verified_skip` results. Review `tests/benchmarks/test_workflow_matrix.py::test_whole_task_evidence_reconciles_frozen_controls` as the existing scoped accounting control. No fixture or candidate dispatch on the no-admission lane. Walk the intake table with three brief cases: missing maintenance cost → `parked`; proposed check removal → `rejected`; verified equivalent fixed behavior → `already_covered`. These are decision checks, not benchmark runs.

### Acceptance Criteria

The candidate decision can be traced to a measured input or explicit absence. For the current dependency outcomes there is no candidate/config run digest or populated experiment result; Tasks 2–3 validate the readiness and disposition rules on their no-run lanes.

## Overhead and Rollback

Estimated up to 15 operator minutes and 30 seconds for read-only Git/hash checks; zero provider calls, tokens and charges. Stop at the intake decision and leave existing controls/config untouched. Optional external receipt is removable individually by its owner; no migration or cleanup of production paths.

## Phase Risks and Mitigations

Do not treat V7-02's audit closeout as a code change, or missing receipts as positive results. Confirm actual revision and retain explicit provenance.

## Phase Completion Checklist

Record decision, source bindings and applicable controls in the index; update its only progress checkbox for this task after verification.
