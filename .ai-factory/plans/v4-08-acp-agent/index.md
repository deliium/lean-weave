<!-- aif:plan-mode:ultra -->
# Ultra Plan: ACP Feasibility and Reuse of Existing Agents (Conditional)

Plan ID: `v4-08-acp-agent`  
Mode: ultra  
Branch: `main` (existing)  
Created: 2026-12-10  
Audited HEAD: `3e18166a9cfcdd02572baedc28086dc683e17707`  
Status: **Closed — NO-GO for a custom Lean Weave ACP agent**

## Capability Inventory and Overlap

| Status | Capability | Source and overlap |
|---|---|---|
| **Implemented / reused** | Feature lifecycle, native authority, review and recovery | `src/lean_weave/integration/service.py` → `workflow/session.py` → minimal orchestrator, `FeatureState`/`StateStore`, worktree manager, native provider and ledger. ADR-001/002/003/004 govern these seams. CLI `wl` / `lean_weave:main`, Python and the optional MCP edge reuse them. |
| **Implemented / reused** | Bounded local MCP and native context | `src/lean_weave/adapters/mcp/` uses public `FeatureService` (ADR-005); `workflow/context_lifecycle.py` owns the V1/V2 boundary. Index, retrieval, packer, cache and strict source admission stay in Lean Weave. No context-export MCP tool. |
| **Reused / conditional** | ACP editor and existing agents | Air Chat is the editor-side client; OMP and OpenCode implement the agent side. OMP `19.4.9` and installed OpenCode `2.5.1` answered ACP v1 initialization. V3-05's pinned OpenCode `2.4.6` with Air is a distinct candidate. Pin and source evidence: [Phase 1](phase-01-capability-evidence.md). |
| **Missing verification** | Real Air handoff and OMP ACP → Lean Weave MCP composition | Air in PyCharm and the OMP-to-`wl` discovery/call path remain unverified. Existing Air example/SDK and OpenCode native MCP evidence cannot fill that gap. |
| **Missing requirement / conditional** | Custom Python ACP adapter | No owner-named, measured operation requires it. ADR-005 allows consideration with separate approval. No runtime work is scheduled. |
| **Out of scope** | LangGraph, durable worker, managed OMP/Herdr, hosted protocols, duplicate agent or state, certification | ADR-002 and deferred V3-01 stand; V4-06/07 dispositions stand. |

**Decision:** close the ordered stage as **NO-GO**. Native lifecycle capability is **ALREADY COVERED**; a custom agent has no demonstrated incremental value. The required Air verification is missing, and the inconclusive OMP-to-MCP observation does not establish incompatibility or a need for a replacement agent.

## Original Request
Plan ID: v4-08-acp-agent
Plan Title: ACP Feasibility and Reuse of Existing Agents (Conditional)
Milestone: V4 — Optional Protocols
Dependencies: v4-06-orchestration-evaluation ACP feasibility disposition; verified V3 PyCharm Air integration; v4-07-local-worker disposition (if applicable)

## Goal

Evaluate whether an additional Lean Weave ACP agent provides a concrete capability not met by PyCharm Air MCP integration or existing OMP ACP mode.

## Shared source-of-truth and planning rules

- Project: Lean Weave (`lean_weave`); CLI `wl`; Python entrypoint `lean_weave:main`.
- Before outlining implementation, inspect **actual current HEAD**, existing ADRs, `.ai-factory/RULES.md`, completed V3 plans, relevant V1/V2/V3 code and tests. Do not infer implementation status from this roadmap.
- Preserve ADR-002's minimal deterministic Python orchestrator and the deferred `v3-01-langgraph-orchestrator` unless an independently approved ADR changes them.
- Reuse `FeatureService`, `FeatureSession`, `FeatureState`, `StateStore`, provider abstractions, V2 index/retrieval/packer/cache, worktree isolation, trusted approvals and existing token telemetry. Avoid second sources of truth.
- V1 remains available as default/fallback; V2 and new execution adapters are opt-in unless separately approved. Do not weaken dependency/anchor retrieval gates or claim token savings from local token estimates.
- Personal Linux/open-source-only project: **internal engineering evidence** is sufficient for development and optional internal readiness; external evaluator/custodian, signed independent blind release certification and publishing are not prerequisites. Preserve existing formal V2 release tooling unchanged and do not mislabel internal tests as independent.
- No hard-coded MCP/ACP/OMP/Herdr class names or API fields without inspecting the installed/pinned version. Agents, IDEs, subprocesses and other tools remain optional integrations.
- Treat a complete audited NO-GO or already-covered requirement as acceptable plan completion. Do not implement a redundant worker, session manager, LLM agent, vector DB, knowledge graph or optimizer just because a plan mentions it.
- Ensure all code and test changes are small, reversible and have an explicit failure behavior. No paid provider calls, package installation, destructive actions or modifications to user configuration without express approval.
- Prompts and generated artifacts must be in English. Planning is not implementation. Avoid inserting AI Factory's internal plan marker verbatim into Original Request (prevents duplicate-marker integrity errors).

## Required work

1. Read the pinned editor client ACP support, OMP ACP mode, Lean Weave V3 Air MCP tests and current ADR/RULES.
2. Compare direct use of OMP as ACP agent plus Lean Weave MCP/context, against writing a Python ACP agent that wraps FeatureService.
3. Document provenance, approvals, context injection, worktree ownership, token duplication, installation complexity, migration and rollback.
4. If no measurable, tested requirement needs a custom ACP agent, close this plan as documented NO-GO without new runtime code.
5. Only if justified and explicitly approved, specify a thin optional Python ACP adapter with no agent loop or duplicate session state, plus compatibility fixtures.

## Verification and acceptance

- GO/NO-GO with reproducible existing ACP/MCP tests and version pins.
- NO-GO is acceptable completion; a custom ACP implementation requires explicit owner approval and measured advantage.
- No change to v3-01 LangGraph status.

## Sequential stage disposition

- This is a numerically ordered V4 stage. If its optional capability is unnecessary, complete the stage with evidence-backed `NO-GO` or `ALREADY COVERED`, preserving the stage report; do not leave fabricated implementation work or skip the disposition.
- Do not modify earlier generated V4 plans or IDs silently.

## Decision gate

Conditional plan. Never implement an ACP agent merely because an ACP protocol exists.

## Out of scope

No LangGraph adoption, independent release certification, duplicate coding agent, speculative hosted services, or mandatory proprietary dependency.

## Ultra planning output requirements

1. Begin with a capability inventory and overlap map grounded in source paths and accepted ADRs.
2. Explicitly mark implemented/reused/missing/conditional/out-of-scope capabilities and make a GO/NO-GO call before adding runtime code.
3. Use **`/aif-plan ultra`** conventions from the installed AI Factory. Generate `index.md` and focused `phase-NN-*.md` files, with stable plan ID and one canonical ultra-mode marker only where AI Factory itself requires it.
4. Each phase must specify exact touched paths when established by inspection, API contracts, dependency prerequisites, bounded offline tests, rollback steps, success/failure criteria and estimated token/cost overhead.
5. Preserve the original requested plan text as a single Original Request section without duplicating ultra header markers or checkpoint task lists.
6. If a previously generated plan with the same ID already exists, STOP and report its path/status; ask to reconcile it via approved refinement rather than overwriting or creating two active versions.
7. Do not create a branch, implement code, commit or change governance documents as part of planning without explicit repository policy.
8. Explicitly distinguish plan-implementation verification from real benchmark evidence and external-release certification.

## Settings

- Testing: yes — reuse bounded offline tests and versioned probes.
- Logging: verbose — sanitized audit observations only.
- Docs: yes — the stage report in this bundle is the deliverable; no runtime implementation documentation checkpoint is pending.

## Roadmap Linkage

Milestone: "V4 — Optional Protocols"  
Rationale: Requested plan-local stage label under the roadmap's broader V4 Agent Execution Interoperability work; this report does not close or edit the roadmap milestone.

## Requirements Reconciliation

Authority: the Original Request defines scope and activation; accepted ADRs and project rules govern runtime authority; current HEAD source and test results establish behavior. Earlier plans supply ordered dispositions and versioned evidence, not substitutes for current runtime checks.

| Applicable combination | Source / decision | Verification |
|---|---|---|
| Live caller + approved native scope | [ADR-001](../../adr/ADR-001-component-boundaries.md), [ADR-002](../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md), [ADR-003](../../adr/ADR-003-llm-provider-deepseek.md), [ADR-004](../../adr/ADR-004-context-isolation-and-state.md); [V3-02](../v3-02-integration-api/index.md), [V4-06](../v4-06-orchestration-evaluation/phase-03-architecture-disposition.md). Native feature state/worktree and explicit resume stay authoritative; an optional worker is not applicable [per V4-07](../v4-07-local-worker/index.md). | Existing state and control tests; worker disposition reused, with no queue or unattended-execution claim. |
| Default-read MCP scope vs granted control | [ADR-005](../../adr/ADR-005-optional-external-client-protocol-adapters.md), [RULES](../../RULES.md), [V3-03](../v3-03-mcp-server/index.md) and [V3-06](../v3-06-client-security/index.md). Deny ungranted operations; a transport permission event cannot approve a plan. | Air-example SDK control, native service review, and scripted parity with a separate terminal approval path. Dedicated PTY edge cases are prior V3 evidence; see [receipt scope](phase-01-capability-evidence.md#verification). |
| Existing agent + external Lean Weave MCP | [V3-04](../v3-04-opencode-integration/index.md), [V3-05](../v3-05-pycharm-integration/index.md), [V3-07](../v3-07-e2e-validation/index.md) and [V4-01 ACP audit](../v4-01-execution-contracts/phase-02-capability-audit.md). Agent/IDE context and session stay outside native authority. | Pinned ACP v1 handshake and SDK positive control; Air runtime and composed OMP MCP remain unverified. A relay result would describe the relay topology only. |
| V1 default vs explicit V2 | `src/lean_weave/workflow/context_lifecycle.py`; ADR-004 and V3-07. Stage admission, V2 dependency/anchor checks, native budgets, and verification are preserved. | Current scripted source parity and context lifecycle tests; dedicated dependency evaluation is prior V4-06 evidence. No inferred savings or external release verdict. |
| Custom ACP agent | V4-06's reopening criteria and Original Request refine ADR-005's category permission. A bounded feasibility check and adapter activation require separate decisions. | NO-GO: no named, measured gap and no complete Air smoke. [Reopening sequence](phase-02-stage-disposition.md#reopening-sequence) specifies both gates. |

## Architecture and Decisions

- [V4-06](../v4-06-orchestration-evaluation/index.md) is closed and already rejected custom ACP on the current requirements. V4-08 rechecked that gate with exact source/version evidence and a current native lane. It does not change V4-06 or V4-07.
- Use `wl`/Python as the verified direct path, and the existing MCP edge with a verified host and trusted launch grants. Optional OMP ACP may be evaluated as a client-hosted agent, independently of a Lean Weave feature execution backend. [V3-01](../v3-01-langgraph-orchestrator/index.md) remains deferred.
- No pending implementation choice: missing Air verification and absence of measurable advantage leave the conditional implementation gate closed.

## Phase Index

1. [Phase 1: Audit ACP and MCP capabilities](phase-01-capability-evidence.md) — Task 1
2. [Phase 2: Compare reuse and close the ACP stage](phase-02-stage-disposition.md) — Task 2

## Cross-Phase Dependencies

- Task 2 depends on Task 1's bound protocol and native fixture receipts.

## Tasks

### Phase 1: Capability evidence
- [x] Task 1: Bind protocol and native evidence to versions ([details](phase-01-capability-evidence.md#task-1-bind-protocol-and-native-evidence-to-versions))

### Phase 2: Stage disposition
- [x] Task 2: Record the custom ACP decision ([details](phase-02-stage-disposition.md#task-2-record-the-custom-acp-decision)) (depends on Task 1)

## Definition of Done

- **Plan verification:** two completed audit tasks, pinned commands/versions and explicitly unverified lanes, ordered V4 disposition, and no runtime deliverables.
- **Internal engineering evidence:** 89 passing offline tests, five known V1 coverage warnings, separate ACP receipts, and no live provider sends. Scripted test outcomes do not establish real performance, token savings, or a real Air pass.
- **External release certification:** not performed or required for this stage. Existing formal V2 release tooling stays outside its scope.
