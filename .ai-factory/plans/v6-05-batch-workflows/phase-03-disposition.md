# Phase 3: Close the audit or request a separately approved proposal

Plan: [index.md](index.md)  
Tasks: 3  
Depends on: Phase 1 / Task 1 and Phase 2 / Task 2.

## Objective

Publish one decision with a viable operator fallback and a precise reopening gate. No runtime code is authorized by this plan, including on a favorable audit.

## Current-Code Evidence

| Path | Owner or constraint |
|---|---|
| `.ai-factory/adr/ADR-002-orchestrator-langgraph-vs-minimal.md`, `.ai-factory/adr/ADR-005-optional-external-client-protocol-adapters.md`, `.ai-factory/RULES.md` | Existing minimal/native authority; external integrations require compatible scope and approval. |
| `src/lean_weave/workflow/session.py`, `src/lean_weave/integration/service.py`, `docs/integration-api.md` | Existing single-feature resume, cancel, status and result surfaces. |
| `src/lean_weave/workflow/stats.py`, `src/lean_weave/metrics/analytics.py`, `docs/v2-release-evidence.md` | Native telemetry, missing coverage semantics and separate formal V2 release evidence. |

## Files to Change

| Path | Action |
|---|---|
| `.ai-factory/plans/v6-05-batch-workflows/index.md` | Record final evidence, outcome, fallback, limitations, and completion of Task 3. |

The closure is plan-owned documentation. No governance, release tooling, operational configuration, test files or runtime files are touched.

## Task 3: Record the decision and rollback contract

### Intent

Separate a useful audit outcome from permission to build or deploy a runtime.

### Implementation Steps

1. Close **ALREADY COVERED** only with evidence that an existing supported approach meets all of the named workload's requirements, including durable unattended progression and recovery if required, with trusted checks, approvals and cancellation. Manual sequencing qualifies only for a workload that permits it. Use the existing owners; no new adapter or native scheduler.
2. Otherwise, recommend **a separately approved GO proposal** only when Phase 1 demonstrates a measured recurring gap that existing supported compositions cannot solve, the needed execution/approval/VERIFY boundary is proven, Phase 2's required cases pass, and an accountable operator has a lowest-cost option, positive net workload value and a successful rollback drill. The subsequent proposal must identify exact source seams, choose one scheduler and cursor, prove budget and process ownership, and use OMP or OpenCode for semantic work only where admitted. A missing trusted verification boundary is a reason to consider that narrower problem first, without proposing a batch runner.
3. In every other case close **NO-GO** and record each blocker: missing dependency, workload/owner, authority, test or rollback coverage, or unmeasured/nonpositive benefit. Keep manual sequencing available with direct AI Factory commands. For native features use the existing feature CLI or scoped `FeatureService` for status/result/resume/cancel and confirm trusted evidence before manually proceeding.
4. Keep fake-run coordination overhead separate from matched observations of the named workload. From eligible real pairs, take the minimum **signed** operator saving per fully verified batch (`baseline hands-on minutes − candidate hands-on minutes`), including slower and zero-saving pairs. Keep failed or incomplete runs in the outcome counts and require verified-completion parity before evaluating savings. Multiply by an owner-agreed conservative number of batches over a stated horizon, then subtract upper bounds for implementation, operations, maintenance and rollback drills in operator minutes. Require a positive balance and owner-agreed wall-clock and compute limits frozen before comparison. Separately assess spend using attributable actual usage only. When there are no eligible real pairs or cost coverage is missing, report unknown; do not run new live provider trials under this audit.

### Required Interfaces and Contracts

Decision record: revision and dependency identities; alternatives rejected and why; chosen disposition; authorized scheduler/process/session/approval/state owners; measured or unknown needs/costs; outcome and rollback conditions. No new public interface. The only allowed advance is current trusted structured VERIFY success with required checks and approvals; an audit decision cannot substitute for it.

### Requirement Evidence

Original Request 4–8, Verification and acceptance, Decision gate, and Ultra planning output requirements 7–8. Preserve ADR-002, deferred V3-01 and ADR-005. V4-06's worker NO-GO stands unless separately reconsidered under new evidence.

### Error Handling and Logging

Any mismatch keeps runtime NO-GO. Record concise outcome codes, evidence roots, counts and missing prerequisites; no raw gate payloads, prompts or credentials. An unknown external effect is an operator stop, never a retry signal.

### Tests and Acceptance Criteria

Review every Phase 2 case and the index links manually; verify no product/test/governance path is changed using `git status --short` and `git diff --name-only HEAD`, accounting for any unrelated user changes. Bound this check to five minutes. If an existing external candidate actually ran, drill rollback in its scratch fixture: prevent further admissions, use the existing cancel operation, await trusted termination or mark uncertain, retain evidence and scoped worktree, and continue from native inspection with manual sequencing only after reconciliation. Unconfirmed stop or duplicate effects fails the drill. No runner means no runtime rollback to exercise.

Completion is the supported decision, not a promise of implementation or evidence of benefit. Plan integrity is structural verification. Existing regressions and fake batch runs, if available, are internal engineering evidence. A real workload benchmark requires matched verified task completion and measured overhead; no external-release certification or publishing is required, and formal V2 tooling is untouched.

## Rollback and Estimated Overhead

This audit has no activation to undo. Preserve accepted checkpoints, usage and evidence; never reset or delete a user worktree. For any future opt-in disable admission first and fall back to existing manual and native paths without data migration; quarantine unresolved effects. Cost estimate: 15–30 operator minutes, plus at most five minutes for static closeout or a separately bounded scratch drill; zero provider tokens/spend. Runtime maintenance and build estimates remain unknown for an unapproved candidate.

## Phase Completion Checklist

Record the supported decision and missing evidence in the index before marking Task 3 complete. A supported NO-GO can close the stage without product tasks.
