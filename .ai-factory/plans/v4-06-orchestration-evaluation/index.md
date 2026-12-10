<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Worker and LangGraph Go/No-Go Decision

Plan ID: `v4-06-orchestration-evaluation`  
Mode: ultra  
Branch: `main` (existing checkout; plan-only)  
Created: 2026-12-10  
Status: **Stage closed — evidence-backed NO-GO for a native worker, LangGraph, managed OMP/Herdr and ACP; headless execution, review, recovery and isolated callers ALREADY COVERED. No runtime implementation.**  
Audited HEAD: `cfc239be58a016dccbb9d5c7dc65b9ab33fa67fc`

## Capability Inventory and Overlap Map

| Capability | Classification and source of truth |
|---|---|
| Workflow execution, serial task dependencies, attributed retry | **Implemented / reuse.** `src/lean_weave/workflow/{session,orchestrator,stages}.py`, `src/lean_weave/schemas/models.py`; [ADR-001](../../adr/ADR-001-component-boundaries.md) and [ADR-002](../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md). `wl feature` uses `FeatureSession`; `FeatureService` and optional MCP reuse the same engine. |
| Keyed admission, isolated concurrent callers, crash recovery, review/cancel | **Implemented / reuse within existing bounds.** `src/lean_weave/integration/service.py`, `src/lean_weave/worktree/{manager,registry}.py`, `src/lean_weave/workflow/{state,lifecycle}.py`; [ADR-004](../../adr/ADR-004-context-isolation-and-state.md), V4-03's guarded recovery, V4-04's review expiry. A checkpoint enables safe inspection/resume; it is not a durable scheduling promise. |
| Queue, restart takeover and same-worktree task fan-out | **Missing / conditional.** `FeatureService` advertises synchronous operation and `durable_jobs=False`; `src/lean_weave/adapters/mcp/server.py` bounds active work and rejects contention. Separate worktrees overlap without a worker. No verified owner requirement for a durable queue or same-worktree fan-out. |
| Budget, verification and context | **Implemented / reuse.** [ADR-003](../../adr/ADR-003-llm-provider-deepseek.md), [ADR-004](../../adr/ADR-004-context-isolation-and-state.md); `src/lean_weave/{providers,metrics,executor,verify,code_index,repository_map,context,context_cache}/`. V1 default/fallback according to existing policy; explicit V2 only, preserving dependency and anchor gates and existing usage telemetry. |
| MCP/OpenCode feature control and manual Herdr observation | **Implemented / already covered.** [ADR-005](../../adr/ADR-005-optional-external-client-protocol-adapters.md), completed V3-02/03/04/06/07 and V4-05. V3-05 delivered the Air guide, but real Air UI remains unverified; `docs/v3-readiness.md` retains its historical `UNKNOWN` verdict. |
| OMP RPC / Herdr product runtime | **Conditional / NO-GO.** Version-bound V4-02/V4-05 receipts prove limited RPC/process observations. No managed execution path, enforceable mediation or verified active stop and native recovery binding. |
| ACP, native SQLite worker, LangGraph | **NO-GO** on current evidence. ACP is conditional under ADR-005 and unactivated; a durable worker is missing and unneeded by the verified workloads; graph runtime is **out of scope** and [V3-01](../v3-01-langgraph-orchestrator/index.md) stays deferred. Hosted services, mandatory proprietary tooling, and independent release certification are **out of scope**. |

**Current gate:** retain the minimal driver. Native headless execution without Herdr is already available while its invoking process lives and trusted grants permit work. A worker could address a distinct failure: accepted work fails to start or make safe progress after the caller and its execution process disappear, when nobody explicitly resubmits or resumes it. No verified requirement of that kind has been established. A worker would not authorize a pending review or make an ambiguous side effect safe to repeat.

## Original Request

Plan ID: v4-06-orchestration-evaluation
Plan Title: Worker and LangGraph Go/No-Go Decision
Milestone: V4 — Architecture Gate
Dependencies: v4-05-herdr-runtime-adapter disposition (GO / NO-GO / ALREADY COVERED); v4-03-recovery-concurrency; v4-04-human-control

## Goal

Compare existing deterministic orchestration, external OMP/Herdr runtime and a hypothetical native local worker or LangGraph adapter using measured complexity and failure cases.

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

1. Inspect minimal orchestrator and deferred v3-01 without modifying it.
2. Measure real queueing, branching, approvals, recovery and parallel workloads; classify which layer should own each lifecycle.
3. Compare process reliability available from OMP RPC or Herdr against a potential Lean Weave worker and SQLite queue.
4. State whether native worker is necessary for unattended headless execution without Herdr, and what specific failure it resolves.
5. Specify ADR amendment only if minimal driver is demonstrably insufficient. The plan must not implement LangGraph.
6. Produce go/no-go gates for optional native worker and ACP and document installation and maintenance cost.

## Verification and acceptance

- Evidence-backed comparison, explicit minimal-driver default and no speculative dependency.
- Accept NO-GO for local worker and LangGraph as positive outcome; retain deferred v3-01.
- Offline deterministic test matrix for any discovered missing recovery invariants.

## Sequential stage disposition

- This is a numerically ordered V4 stage. If its optional capability is unnecessary, complete the stage with evidence-backed `NO-GO` or `ALREADY COVERED`, preserving the stage report; do not leave fabricated implementation work or skip the disposition.
- Do not modify earlier generated V4 plans or IDs silently.

## Decision gate

Implementation is justified by verified missing functionality; prefer a documented NO-GO when existing tools already satisfy the requirement.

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

- Testing: yes (bounded offline evidence lanes, no new tests or runtime in this bundle).
- Logging: verbose (sanitized audit metadata; no prompts, secrets, or approval artifacts).
- Docs: yes (plan-owned stage report in the linked phases).
- Dependencies: [V4-05](../v4-05-herdr-runtime-adapter/index.md) is complete, runtime **NO-GO** / manual observation **ALREADY COVERED**; [V4-03](../v4-03-recovery-concurrency/index.md) and [V4-04](../v4-04-human-control/index.md) are complete and their native changes are present at audited HEAD. [V4-02](../v4-02-omp-backend-adapter/index.md) supplies the OMP **NO-GO** evidence.
- Resolve the artifact explicitly by path when invoking a follow-on skill, since no `feature/` branch was created.

## Roadmap Linkage

Milestone: "V4 — Architecture Gate"  
Rationale: Owner-specified stage label within the broader `V4 - Agent Execution Interoperability` entry in [ROADMAP.md](../../ROADMAP.md); no roadmap edit or milestone closure is part of planning.

## Requirements Reconciliation

Authority: Original Request sets scope; [RULES.md](../../RULES.md) and the accepted ADRs constrain authorization and compatibility. Actual executable HEAD and bounded tests determine current behavior; previous reports provide version-bound or historical evidence, and the roadmap supplies only milestone context. [V3-02](../v3-02-integration-api/index.md), [V3-03](../v3-03-mcp-server/index.md), [V3-04](../v3-04-opencode-integration/index.md), [V3-05](../v3-05-pycharm-integration/index.md), [V3-06](../v3-06-client-security/index.md) and [V3-07](../v3-07-e2e-validation/index.md) have completed checklists; that does not override the published V3 readiness limitation. [V3-01](../v3-01-langgraph-orchestrator/phase-01-adoption-decision.md) is the existing graph reconsideration path, not a prerequisite or approval.

| Supported combination | State, effects, and this plan's evidence |
|---|---|
| Active headless caller, trusted auto grant, V1 or explicit V2 | Admit/run on the existing session and route; source/context admission and the budget stay native. Phase 1 same-origin V1 probe proves planning overlap; Phase 3 independently checks matched context and feature parity. |
| Review pause or concurrent/expired approval | Persist the existing gate; trusted fresh acceptance consumes it before effects. Missing, denied, expired or duplicate approval adds no implementation send. Phase 1 control tests and V4-04 receipt. |
| Retryable busy, lost admission response, or killed caller | Busy before allocation has no route. The same key finds an admitted route without redispatch; a ready route without a checkpoint is unavailable and requires inspection. Explicit resume is only for eligible checkpoints. Preserve uncertain effects/charges; approval and cancellation retain their existing contracts. Phase 1 distinguishes lost reply, missing checkpoint, active planning kill and post-edit uncertainty. |
| Pinned OMP/Herdr present, absent or drifting | No vendor process is required by native execution; manual process observations never settle a Lean Weave route, approval or budget. Unknown build/role stays unavailable. Phase 2 pins and historical dispositions. |
| Proposed durable enqueue or ACP | Existing no-caller dispatch and ACP-only workflow are not established. Do not write new state or expose a new edge; demonstrate the specific need and obtain separate approval first. Phase 3 gates. |

## Architecture and Decisions

- Lifecycle owner map: caller owns live invocation, retries for unadmitted `busy` and explicit re-entry; `WorktreeManager` owns routes/isolation; `FeatureSession` and the minimal orchestrator own work; `FeatureState` and the current checkpoint own recovery; the trusted human owns review; the existing gateway/journal own spend; external terminals only observe/supervise their own processes.
- Planning evidence: **175 offline tests passed** across the two lanes; the separate V1 sandbox probe overlapped planning for two isolated worktrees in all three trials. Historical vendor control receipts were rebound to matching binary hashes. Comparative production latency, active vendor teardown, worker and graph parity, provider billing and release certification were not measured.
- **Stage closed.** At `cfc239b` the receipt inputs match the same revision, CPython 3.12.14, pytest 9.2.0, `mcp` 2.3.0 and an unchanged dependency lock/tests, so the native and parity lanes were reused rather than replayed. `omp`/`herdr` SHA-256 rebinding matched the pinned receipts. Phase 3 records the NO-GO/ALREADY COVERED disposition and the gates; reopen only through separately approved scope. Preserve ADR-002 and deferred V3-01 on current evidence.

## Phase Index

1. [Phase 1: Measure native lifecycle and contention](phase-01-native-lifecycle-evidence.md) — Task 1
2. [Phase 2: Compare process reliability and cost](phase-02-runtime-comparison.md) — Task 2
3. [Phase 3: Close the architecture gate](phase-03-architecture-disposition.md) — Task 3

## Cross-Phase Dependencies

- Task 2 depends on Task 1's native ownership and failure evidence.
- Task 3 depends on Tasks 1 and 2 for a disposition and verification against the same baseline.

## Tasks

### Phase 1: Native evidence
- [x] Task 1: Verify native lifecycle and locate the unattended gap ([details](phase-01-native-lifecycle-evidence.md#task-1-verify-native-lifecycle-and-locate-the-unattended-gap))

### Phase 2: Comparison
- [x] Task 2: Compare management surfaces and failure windows ([details](phase-02-runtime-comparison.md#task-2-compare-management-surfaces-and-failure-windows)) (depends on 1)

### Phase 3: Disposition
- [x] Task 3: Record the architecture disposition and reopening gates ([details](phase-03-architecture-disposition.md#task-3-record-the-architecture-disposition-and-reopening-gates)) (depends on 1, 2)

## Definition of Done

- Record a revision-bound disposition for this ordered stage. An audited NO-GO or ALREADY COVERED closes the stage without runtime backlog.
- Retain the headless/lost-caller distinction, minimum offline recovery matrix, concrete worker and ACP reopening gates, and installation and maintenance costs. No ADR amendment without demonstrated insufficiency and separate approval.
- Keep plan implementation verification, offline fixture evidence, real benchmark evidence and formal release certification distinct. Protect V1 default/fallback, V2 opt-in and source/dependency gates, and the formal release tooling.
