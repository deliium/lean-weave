# Phase 1: Verify owners and qualify the gap

Plan: [index.md](index.md)  
Tasks: 1  
Depends on: none; use the three prerequisite dispositions in the index.

## Objective

Determine whether a real Linux operator workload needs unattended sequencing and whether it can use an existing owner. Separate missing Lean Weave behavior, a missing trusted handoff, and an external capability that has simply not been verified.

## Current-Code Evidence

| Path | Owner or constraint |
|---|---|
| `src/lean_weave/integration/service.py`, `src/lean_weave/integration/contracts.py` | `FeatureService` starts or observes one keyed feature; human decisions and cancel remain scoped public operations. |
| `src/lean_weave/workflow/{session,orchestrator,state,budget}.py`, `src/lean_weave/verify/runner.py` | Native worktree, lifecycle, checkpoint, budget and verification authorities. |
| `.opencode/skills/aif-plan/references/ULTRA-FORMAT.md`, `.opencode/skills/aif-verify/references/GATE-RESULT-CONTRACT.md` | Real plan/phase ordering and advisory structured skill output; no trusted batch completion credential. |
| `docs/opencode.md`, `tests/adapters/mcp/test_opencode.py`, `docs/v4-execution-contracts.md` | Optional client guides and parity scope; no unattended-agent or external worker durability proof. |

## Files to Change

| Path | Action |
|---|---|
| `.ai-factory/plans/v6-05-batch-workflows/index.md` | Record revision, dependency/receipt identities, named operation and owner (or absence), and Task 1 result. |
| Task 1 read paths | Read only. No new dependency, source or test file. |

## Task 1: Qualify the scheduling and verification gap

### Intent

Avoid building an engine to compensate for an unverified agent contract or an already-covered operator workflow.

### Implementation Steps

1. Record `git rev-parse HEAD` and `git status --short`. Re-read the three dependencies and affected ADRs/rules and classify committed versus working-tree evidence. Use the completed V3-02 through V3-07 ledgers, `docs/v3-readiness.md`, and current integration/MCP tests together. Preserve deferred V3-01. If a prerequisite is absent or materially drifts, mark it unavailable and keep activation closed.
2. For OMP/Herdr record applicable installed version or pinned-receipt identity, alongside any differences from source/docs. For OpenCode distinguish the repository MCP client baseline from documented command/session APIs. Compare direct AI Factory invocation, then AIF Handoff as the closest existing scheduler, Temporal for durable waits, and Argo if Kubernetes is already available. For each external engine record documented versus actually demonstrated order, durable history, three crash boundaries (before acceptance, after acceptance with lost response, after pass before cursor advance), active stop, controller-owned hard caps and trusted approvals. Do not require or install an engine. Unavailable or docs-only arms cannot be promoted to tested equivalents.
3. Require one named, recurring operator workload with ordered English inputs, stable checkout/worktree identity, required check registry, approval requirements, expected frequency, existing baseline, measured operator burden or reliability failure, and a human accountable for operation and incident recovery. Record workload measurements only from admissible existing evidence. If no workload or owner is supplied, record it as missing; do not invent one.
4. Classify the minimum missing link and record one Phase 2 input: `existing candidate eligible for offline comparison` or `external lane unavailable`, with the reason. An eligible lane needs a named workload, an accountable operator, a supported offline fake, and a credible trusted execution and verification boundary to test. Missing authority, need, or prerequisites keep activation closed but do not block Phase 2's native evidence check or Phase 3's closeout. Phase 3 owns the final decision.

### Required Interfaces and Contracts

- Read-only comparison input: revision, dependency disposition, installed/pinned identities where applicable, operator workload and reference arm. Output in `index.md`: capability status and evidence level (source, prior receipt, rerun, or unknown), authoritative ownership, support envelope, and external-lane eligibility.
- Candidate owner split: external scheduler owns order/cursor only; execution host owns process and actual stop evidence; coding host owns agent session; trusted human and existing admission boundary own permissions; Lean Weave owns native feature state/checks/usage. Missing trusted external result delivery remains explicit. No new scheduling or result interface is authorized.

### Requirement Evidence

Original Request 1, 3, 7–8 and decision gate; ADR-002/004/005; V4-06 (single-feature execution covered), V6-03 (no eligible managed agent lane), V6-04 (no retained runtime adapter). Use the real V6-03 `index.md` and its linked phases as the ordered Ultra fixture; inspect read-only.

### Error Handling and Logging

Record coarse statuses and version/hash/source references only. On missing executable, unclear payload, missing owner, drift, or missing attribution, use `unknown`/`unavailable` and stop any dependent attempt. Do not collect prompts, transcripts, keys, or private configuration.

### Tests

Check that the V6-03 fixture's ordered phase links resolve and that its checked tasks map to those phases. Use the fixture only as read-only order evidence. Identify the keyed-start, strict-review, cancel, and OpenCode harness cases from source; Phase 2 alone owns running or reusing the native regression lane.

### Acceptance Criteria and Verification

An evidence row and single owner exist for every required capability, including gaps. A source-vs-observation check rejects any claim that a session CLI, prompt, or MCP restart alone provides unattended verified progression. No owner or measured need means runtime NO-GO while the audit may finish.

## Rollback and Estimated Overhead

No runtime state to roll back. Stop read-only probes on uncertainty and leave working plans/config untouched; retain references in the index. Budget 30–60 operator minutes; zero model scheduling calls, provider tokens and provider spend. These are estimates for the audit only.

## Phase Completion Checklist

Record the classification, missing inputs, fixture check and Phase 2 eligibility in the index before marking Task 1 complete.
