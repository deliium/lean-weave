# Phase 2: Specify recovery authority without adding a backend

Plan: [index.md](index.md)  
Tasks: 2  
Depends on: Phase 1 / Task 1 and the recorded V4-01 and V4-02 dispositions.

## Objective

Specify the minimum durable correlation and fail-closed behavior that a separately approved, fully mediated backend would need. Preserve independent vendor session restoration; no new runtime contract is installed.

## Current-Code Evidence

| Path | Evidence |
|---|---|
| `docs/v4-execution-contracts.md` §§3–5 | V4-01 conceptual invocation and session reference; no installed execution seam or durable invocation store. |
| `.ai-factory/plans/v4-02-omp-backend-adapter/phase-01-pinned-rpc-evidence.md` | OMP `19.4.9`, JSONL v1, correlated idle responses, separate admission/result/settlement; no durable reattach or active teardown demonstrated. |
| `docs/v4-execution-contracts.md` §3.3 | Herdr `0.9.5`, protocol 22, no active agent reattach or stop demonstrated. A snapshot is supervision evidence only. |
| `src/lean_weave/workflow/state.py`, `src/lean_weave/worktree/registry.py` | Private checkpoint and routing owners already exist. |
| `src/lean_weave/integration/service.py`, `src/lean_weave/adapters/mcp/tools.py` | No public start, resume, or cancel field for external run, process, cursor or termination confirmation. |

## Files to Change

| Path | Action |
|---|---|
| `.ai-factory/plans/v4-03-recovery-concurrency/phase-02-reconciliation-contract.md` | Preserve this paper contract. |
| `.ai-factory/plans/v4-03-recovery-concurrency/index.md` | Record scope, disposition and task status. |

## Task 2: Define a gap-only recovery mapping

### Intent

The operator must be able to tell which system owns each state and what evidence is needed before any new action. The design must not imply that starting a fresh agent, restoring a conversation, or opening a terminal can resume the authoritative feature.

### Implementation Steps

1. Bind the proposal to the V4-01 conceptual invocation and current vendor evidence. The local OMP and Herdr digests matched the previous audits: OMP `c75620e4733fb5d49cb2d0690c50758c2594bce64e6c30604b7adc3e9cb5c156`; Herdr `14d9e8bc8b4a9e0118d77c32266f76d461f09b40342eb23752960bd89f59929d`. No vendor launch or active restore was used as evidence in this stage.
2. Define the mapping and decision order below. Treat the logical names as Lean Weave design terms, not vendor attributes or public DTO fields.
3. Apply the decision table to loss of the Lean Weave owner, loss of the backend, and restore by the vendor with Lean Weave still absent. In all three cases, permit at most observation until the trusted host establishes ownership, effect and budget evidence.

### Required Interfaces and Contracts

**Conditional storage choice.** Use one versioned, optional active invocation binding in the existing private checkpoint control envelope, under the existing whole-run feature lease with an explicit expected-generation check added for that binding if approved. The current per-write checkpoint lock does not implement generation CAS. The routing record stays the owner of feature-to-worktree allocation, the gateway journal the owner of native attempts, and the vendor the owner of its conversations. `FeatureState`, public DTOs, routing schemas and legacy checkpoint formats are unchanged in V4-03. An absent binding means native/legacy; a present but unknown, malformed or inconsistent binding must fail closed in a future compatible reader. Before enabling writes, prove old readers refuse active external state; reverting a writer must not let an older executable resume uncertain effects. No SQLite, migration, queue or second ledger is justified. Revisit storage only if a tested single-writer append/replace model cannot represent a newly approved requirement (for example, more than one independently active invocation); that requires a new decision.

| Logical field or evidence | Durable owner and semantics if reopened |
|---|---|
| Feature/worktree | Existing feature ID, task ID, stage, worktree ID, checked source and checkout identity, pinned HEAD, and plan/approval/request digests. Reference existing authoritative route and control data; compare against live witnesses under lease before any control. Do not adopt a path supplied by a vendor. |
| Invocation/run/session | Host-generated nonreused invocation ID and binding generation plus backend identity, tested build/protocol and backend instance namespace. Record a host intent before spawn. Run/session IDs are opaque, optional until positively correlated, immutable for that invocation, and never authorize a route. If start might have happened but identity was lost, block, even if the next vendor session lists a similar name. |
| Process owner | Host instance nonce and verifiable process/session-instance witness, separate from Feature ID and vendor session. For Linux, a PID alone is insufficient: require a live trusted supervisor or proof that binds process identity to boot/start identity and verifies descendant containment and exit. Elapsed time, released flock, PID absence/reuse or a restored pane alone does not prove teardown. A new host must acquire the existing lease and prove the old process domain settled or is safely reattachable before admitting effects. |
| Cursor/timestamps | Store one bounded durable cursor per invocation and backend stream generation, plus the identity/digest of the last acknowledged event. At the cursor, an exact duplicate does not redispatch; a conflicting event blocks. Below the cursor, discard observation-only events; refuse effect-bearing events unless trusted existing operation/attempt evidence proves the exact prior outcome, in which case return that outcome or a no-op without redispatch. A cursor alone cannot validate older payloads. Above the cursor, accept only the proved successor; a gap/reset or missing trustworthy order blocks. Advance only after trusted effect/approval/attempt evidence is durable; combine acknowledgement with the checkpoint update where possible. Across storage boundaries, inspect original evidence; never acknowledge an ambiguous effect. Compare timestamps only in their origin/clock domain as supporting evidence; never use wall time, “latest” or timestamp equality as a cursor or ownership proof. Keep no raw event history. |
| Cancel and termination | Existing scoped durable cancel intent is independent of trusted process termination and effect/journal reconciliation. Only trusted owner evidence can confirm teardown of the declared process domain. Cancellation intent, abort ACK, EOF, host exit, an idle pane or a terminal-looking vendor event cannot satisfy it. If confirmed and reconciled, let the existing workflow settle cancellation; otherwise retain intent and inspection. |

**Decision order:** validate trusted scope, lookup route and re-prove live worktree identity under lease; compare checkpoint generation and invocation binding; then compare vendor instance, run/session identity, cursor and timestamp evidence read-only. Reject ambiguous ownership or non-quiescent effects; only then permit the named checkpoint transition. A reattach never implies a new task dispatch. Treat already acknowledged observations as read-only. For edits, trust existing pending/applied guards and exact admitted source fingerprints; for review, trust the original single-use approval gate; for provider calls, use existing attempt/reservation evidence. Never replay an ambiguous effect, resend an open provider attempt, refund uncertain usage, infer approval from context, or fall back to native implementation while external effects may still be live. Preserve bytes and block with the existing inspection behavior until trusted evidence is available.

### Requirement Evidence

Original Request work items 2–6, ADR-001/002/004/005, V4-01 §§4–5, and V4-02 final NO-GO. For restore by OMP or Herdr, correlate only an exact version-bound namespace/run/session plus owner and event evidence; timestamps and vendor status are corroboration only. No native protocol or tooling offers that full proof on HEAD.

### Error Handling and Logging

The audit records decision/unknown at INFO. A future approved implementation should use fixed DEBUG reason codes for mismatches, duplicate/gap, busy and uncertain termination; retain only bounded and redacted diagnostics. Never log raw handles, command frames, prompts, user configuration, checkpoint data or credentials. Unsupported or unverifiable vendor evidence leaves the NO-GO unchanged.

### Tests

Perform the paper contract walk with existing checked-in `tests/integration/test_control.py` (consumed gate and cancellation), `tests/adapters/mcp/test_stdio.py` (EOF and hard-kill reconnect), and `tests/providers/test_deepseek_crosslayer.py` (restart budget refusal before transport). The native lane command is in Phase 1. The external column of the [Phase 4 fault matrix](phase-04-fault-and-compatibility-gates.md#requirement-evidence) defines acceptance gates for a separately approved backend; this audit's walkthrough is not an executable adapter test.

### Acceptance Criteria

Every mapping field has one owner and positive matching evidence. Stale owner, ambiguous spawn, missing or changed session, timestamp-only restore, cursor gap, and unknown termination all deny new effects. A clean resume on paper requires exact correlation and recovery proof; the plan makes no claim that any pinned backend provides it.

### Verification

Compare the two local digests via `sha256sum "$(command -v omp)" "$(command -v herdr)"` against the committed receipts. Missing or changed vendor binaries leave their observations historical and do not block native use. Review the table against `git show HEAD:docs/v4-execution-contracts.md` §§3–5 and the V4-02 phase files.

## Phase Risks and Mitigations

- Rollback: this is a document-only proposal; withdrawal affects only the new bundle. Never rewrite a checkpoint, kill a process or delete a session to roll back this audit. An eventual opt-in backend must disable new admissions first and reconcile or retain previously active state before any reader downgrade.
- Overhead: zero new model calls, prompt tokens or billed cost. A future correlation-only control record is local metadata and adds no model context; backend traffic, usage and cost remain unmeasured.

## Phase Completion Checklist

- Record the complete mapping, failure fallbacks and vendor evidence grades.
- Record Task 2 progress only in `index.md`.
