# Phase 2: Compare reuse and close the ACP stage

Plan: [index.md](index.md)  
Tasks: 2  
Depends on: Phase 1 / Task 1 and [V4-06 ACP reopening criteria](../v4-06-orchestration-evaluation/phase-03-architecture-disposition.md#decision-and-reopening-criteria). [V4-07](../v4-07-local-worker/index.md) is closed as not applicable; no worker prerequisite is activated. Verified V3 Air runtime is missing and blocks any GO.

## Objective

Record whether a second ACP agent delivers an owner-relevant, measured operation that the existing interfaces cannot serve.

## Current-Code Evidence

| Path | Boundary |
|---|---|
| `src/lean_weave/integration/service.py`, `contracts.py` | Host scope, explicit operations, stable errors and native feature identity. |
| `src/lean_weave/adapters/mcp/tools.py`, `approval.py`; `docs/air-in-pycharm.md` | Bounded external projection; terminal human approval and a documented client removal procedure. |
| `src/lean_weave/workflow/session.py`, `state.py`, `budget.py`; `src/lean_weave/worktree/manager.py`; `src/lean_weave/metrics/analytics.py` | Native worktree, checkpoint, provider budgets, review and usage authority are already shared by entry points. |
| `.ai-factory/adr/ADR-005-optional-external-client-protocol-adapters.md`; `.ai-factory/RULES.md` | Optional isolated protocol edges may delegate to public `FeatureService` only; activation is separate from architectural permission. |

## Files to Change

| Path | Action |
|---|---|
| `.ai-factory/plans/v4-08-acp-agent/phase-02-stage-disposition.md` | Create the comparison and ordered stage disposition. |
| `.ai-factory/plans/v4-08-acp-agent/index.md` | Record closed NO-GO, dependency status and verified Task 2. |

## Task 2: Record the custom ACP decision

### Intent

Close V4-08 without runtime work unless a measured advantage and the required approvals justify opening a separate implementation scope.

### Implementation Steps

1. Compare both routes against the verified native CLI/Python/MCP baseline using Phase 1's exact pins and evidence grades. Award no capability for an advertised flag, a session ID, or a scripted token estimate.
2. Record a per-route disposition and the reopening bar below. Apply NO-GO when no named, reproducible requirement distinguishes a custom agent, even if a particular OMP/Air tuple remains unverified.
3. Verify the bundle references, task ledger and tracked-file boundary. Preserve the report as the V4-08 result. No ADR, roadmap or previous plan edit is needed.

### Required Interfaces and Contracts

| Concern | Existing OMP ACP agent + Lean Weave MCP/context | Python ACP wrapper over `FeatureService` |
|---|---|---|
| Provenance and fit | OMP's exact release and ACP handshake are bound in Phase 1. It already provides the agent-side protocol as a standalone option. MCP session setup is source-supported; real Air handoff and composed Lean Weave discovery/calls are unverified. Direct OMP agent operations are not managed Lean Weave execution. | No implementation, SDK selection, or installed client pairing. Could expose native operations directly to an ACP-only host, without an external coding model for dispatch, if that host can represent the needed workflow. This is a hypothesis, not an observed advantage. |
| Grants and review | Air/OMP tool permission and OMP plan approval concern that agent's own session. They do not authorize Lean Weave. The operator chooses the explicit MCP checkout and launch grants; V3's trusted `wl mcp approve` remains the review path. OMP/IDE native effects are separate, so use the native CLI/Python if those cannot be kept out of the same feature. | Same trusted scope and single-use review semantics through public service methods. ACP context, filesystem capabilities, permission events and agent text confer no Lean Weave authority. A new review surface cannot be assumed from ACP permission UX. |
| Context and provenance | Hand a short work item to native review workflow; Lean Weave assembles admitted V1/V2 context locally. MCP projections are bounded and do not export a pack, raw source, or context injection endpoint. OMP can consume host context on its own side, but that context is not a trusted input, bypass, or provenance record for Lean Weave. No parallel agent reads/edits or duplicated context packs for the same feature. | Same native context and token/anchor gates. Mapping ACP attachments or unsaved buffers into the native workflow would require a separate admission contract and evidence; no such capability is assumed or scoped here. |
| Worktrees, identity and stop | IDE directory/worktree, OMP session, MCP child, and Lean Weave feature/worktree are distinct. The native manager owns its feature worktree. Restart/EOF/agent stop does not prove workflow cancellation or rollback. Inspect native state, then resume or cancel explicitly where allowed. | Session handle, if necessary, would be transport-local and subordinate to native identity. Host cwd cannot choose a managed worktree or expand scope. Disconnect cannot invent durable jobs or report successful cancellation without native settlement. |
| Token duplication | OMP driving a model/tool turn may incur its own model sends, tool schema/context and response replay in addition to Lean Weave's provider calls. Native status reads and offline discovery require no Lean Weave model call. For a real comparison, pair the same fixture and result oracle, count all sends/retries and compare provider-reported totals per side; mark missing or non-comparable fields partial. | Potentially avoids the OMP dispatch turn, but client overhead, functional parity and end-to-end advantage are unmeasured. A direct CLI or Python invocation already avoids an intermediary model. No second ledger, summed overlapping subtotals, or savings claims based on local estimates. |
| Installation and maintenance | Reuses existing OMP binary, compatible ACP client and optional Lean Weave MCP extra. Operator must check executable resolution, exact protocol support and, for real OMP prompting, its own provider setup. No installer or mandatory editor. | Adds an optional SDK or maintained wire implementation plus a launch hook and exact client compatibility maintenance; requires attributable open-source licensing and a known install/upgrade cost. Core wheel/help and SDK-free paths would remain unchanged. |
| Migration and rollback | No data migration. For separately approved adoption, preserve existing feature IDs, routes and grants; add only the intended client entry. To roll back, disable/remove that entry, check a fresh session, and stop the affected agent if it retains the registration. Recover with `wl`/Python and the same feature ID or original identical start key; do not resubmit with a fresh key after uncertain admission. | No implementation or migration in this stage. A future opt-in would have to be removable by unregistering/stopping only that adapter and dropping its optional dependency; no reverse migration of worktrees, approvals, checkpoints or journals. |

### Requirement Evidence

- **Stage disposition: CLOSED — NO-GO for a Lean Weave ACP agent.** Existing native control/read/review operations are **ALREADY COVERED**. A compatible OMP ACP route is eligible for independent operator evaluation, not promoted to supported Lean Weave integration or a managed backend. The Air prerequisite is **UNVERIFIED**; this blocks GO, not an audit-only NO-GO.

#### Reopening sequence

1. **Approve a bounded feasibility check only if there is a concrete question.** Name the ACP-only operation, exact client/agent tuple, comparable fixture, result oracle and measurable acceptance threshold. Explain what the existing `wl`/Python/MCP paths and existing agents cannot do for that operation. An Air or OMP discovery gap alone does not qualify. Get separate consent for any installations, settings changes, provider calls or prototype code needed to collect evidence.
2. **Verify the baseline and gap.** Require a pinned real-Air `PASS` under the [V3-05 live smoke procedure](../../../docs/air-in-pycharm.md#live-smoke-procedure): discovery and bounded reads, fixed errors, checkout scope in both local and worktree sessions, granted control, independently confirmed human review, reconnect and new-session disable. Report restart fallback separately and keep offline SDK and production-provider results separate. Compare the same feature outputs and error cases across alternatives; count native and host calls separately. Missing evidence keeps this stage closed.
3. **Make a separate activation decision.** Require a measured advantage at the agreed threshold, exact open-source SDK or maintained wire/source pin with install/upgrade cost, and explicit owner approval under ADR-005. The compatibility evidence for the named client must cover bounded stdio negotiation, scoped allow/deny, trusted review/decline and replay rejection, keyed idempotency, explicit cancel vs disconnect/EOF and recovery, fixed projection/frame limits, no extra sends/writes, V1 default/V2 parity and SDK-free CLI behavior. Reuse Phase 1 as the native control if executable inputs match. A newly authored compatibility fixture or prototype would need its own approved scope; the present report activates neither.

### Error Handling and Logging

On an unmet gate, record the concrete missing requirement or unverified lane and close NO-GO. No fallback that changes grants, retries admission, forces worktree cleanup, or grants ACP approval. Record dates, revision, fixture, verdict and safe counts at DEBUG; mark evidence drift/absence with WARN. No runtime logging changes.

### Tests

Reuse the [Phase 1 offline suite and probes](phase-01-capability-evidence.md#tests). Verify that the checked-in Air example is represented in the passing SDK lane, and that the only reported ACP successes are handshake/session observations. Review the V4-06/V4-07 receipts for prior authority and not-applicable worker status. Run `git diff --check`, validate relative links and their task anchors, and verify that `git status --short` lists only this plan bundle. These are bounded static checks; no additional runtime tests or product changes.

### Acceptance Criteria

- The decision covers provenance, review authority, context, worktree and session ownership, token duplication, installation, migration and rollback.
- A reader can distinguish Plan Task 1–2 verification, synthetic fixture behavior, unmeasured real benchmark performance, and external release certification. Internal evidence suffices to close this stage; existing formal V2 release tooling is outside this decision.
- No new package, command, provider call, config change, or LangGraph change. Scope of rollback, if requested, is this bundle only. Incremental live provider overhead: **0 sends, 0 billed tokens, $0**; comparative real model costs remain unavailable.

### Verification

Check that the index reports **NO-GO**, V4-07 **not applicable**, Air **unverified**, both audit tasks completed, and no queued ACP implementation. Refer to the pinned 89-test run for already-covered native behavior, without recasting it as live ACP/IDE validation or external certification.

## Phase Risks and Mitigations

Protocol presence can be confused with a new product capability. Preserve the strongest supported conclusion per route, require the same workload and verifiable outcomes before making a claim of advantage, and retain this disposition if a follow-up is separately approved.

## Phase Completion Checklist

- Comparison and applicability are recorded; the stage is closed.
- Task 2 is complete in `index.md`.
