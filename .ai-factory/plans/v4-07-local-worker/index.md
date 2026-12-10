<!-- aif:plan-mode:ultra -->
# Ultra Plan: Native Local Worker Feasibility (Optional, Gate-Dependent)

Plan ID: `v4-07-local-worker`  
Mode: ultra  
Branch: `main` (existing checkout)  
Created: 2026-12-10  
Audited HEAD: `71a4e9d8b58dfc547a7ec069462f5a5be46ad8d6`  
Status: **Closed — NOT APPLICABLE. V4-06 returned NO-GO for a local worker.**

## Capability Inventory and Overlap Map

| Capability | Classification and source of truth |
|---|---|
| Headless start and explicit resume with a live caller and trusted grants | **Implemented / reused.** `wl feature`, `workflow/session.py::FeatureSession` and `integration/service.py::FeatureService` invoke the existing deterministic driver; [ADR-001](../../adr/ADR-001-component-boundaries.md) and [ADR-002](../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md). |
| Idempotent admission, separate worktrees, single-writer recovery and human control | **Implemented / reused.** `integration/service.py`, `worktree/manager.py`, `worktree/registry.py`, `workflow/state.py`, `workflow/lifecycle.py` and `workflow/orchestrator.py`; [ADR-004](../../adr/ADR-004-context-isolation-and-state.md), [V4-03](../v4-03-recovery-concurrency/index.md) and [V4-04](../v4-04-human-control/index.md). A recoverable checkpoint is distinct from a dispatch guarantee. |
| Provider limits, token accounting and source delivery | **Implemented / reused.** `workflow/budget.py`, `providers/deepseek.py`, `metrics/jsonl.py`, `workflow/context_lifecycle.py`, `code_index/`, `repository_map/`, `context/` and `context_cache/` under `src/lean_weave/`; [ADR-003](../../adr/ADR-003-llm-provider-deepseek.md) and ADR-004. V1 stays the default/fallback; V2 remains opt-in, preserving dependency and anchor gates. |
| Local MCP and operator supervision | **Implemented / reused within existing bounds.** `adapters/mcp/server.py` delegates to `FeatureService` under [ADR-005](../../adr/ADR-005-optional-external-client-protocol-adapters.md#3-no-duplicate-orchestration-or-state). MCP can return `busy`; ADR-005 authorizes transport and presentation and explicitly excludes queues and schedulers from adapters. Manual Herdr observation is already covered. |
| Managed OMP or Herdr execution and takeover | **Conditional / NO-GO.** The pinned [V4-02](../v4-02-omp-backend-adapter/index.md) and [V4-05](../v4-05-herdr-runtime-adapter/index.md) receipts do not establish native effect authority, active stop or durable reattachment. |
| Durable local queue, unattended restart dispatch and worker leases | **Missing / conditional.** `FeatureService.capabilities()` reports `execution="synchronous"` and `durable_jobs=False`. Existing execution covers the verified requirements. No owner-approved requirement to dispatch after every caller and execution process exits, and no V4-06 GO. |
| LangGraph, ACP, a second coding agent or workflow authority, always-on or cloud service, formal release certification | **Out of scope.** ADR-002 and the deferred [V3-01](../v3-01-langgraph-orchestrator/index.md) stand; there is no activation, dependency or governance change. |

## Original Request

Plan ID: v4-07-local-worker
Plan Title: Native Local Worker Feasibility (Optional, Gate-Dependent)
Milestone: V4 — Optional Native Worker
Dependencies: v4-06-orchestration-evaluation explicit approved GO for local worker; otherwise record NO-GO without runtime implementation

## Goal

Implement a minimal local durable queue/worker only if concrete requirements cannot be satisfied by existing FeatureSession, OMP RPC and optional Herdr supervision.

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

1. If v4-06 returned NO-GO, record NOT APPLICABLE and do not generate implementation phases.
2. Define exact job ownership distinct from FeatureState; reuse StateStore and verified execution contracts, avoid a second source of truth.
3. If approved, implement one local Python worker with strict process isolation, bounded retries, leases, recovery and output limits. Prefer existing SQLite when dependency justified.
4. Preserve trusted approvals, cancellation confirmation, budgets, and no duplicate effects.
5. No mandatory always-on service, no cloud broker, and no auto-start without authorization.

## Verification and acceptance

- Independent worker crash/start/restart and duplicate-claim tests; single-writer semantics; documented disable/rollback; measurable benefit vs existing runtime.
- NO-GO accepted when Herdr/OMP meet the need.

## Sequential stage disposition

- This is a numerically ordered V4 stage. If its optional capability is unnecessary, complete the stage with evidence-backed `NO-GO` or `ALREADY COVERED`, preserving the stage report; do not leave fabricated implementation work or skip the disposition.
- Do not modify earlier generated V4 plans or IDs silently.

## Decision gate

Only generate implementation phases after explicit positive go/no-go.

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

- Testing: yes (reuse revision-bound offline evidence; no new runtime tests under NO-GO).
- Logging: verbose (sanitized audit metadata only).
- Docs: yes (the linked phase is the plan-owned stage report).
- Dependency: [V4-06 orchestration evaluation](../v4-06-orchestration-evaluation/index.md) required an explicitly approved worker GO and closed with NO-GO.

## Roadmap Linkage

Milestone: "V4 — Optional Native Worker"  
Rationale: Request-defined ordered stage under the broader V4 Agent Execution Interoperability [roadmap](../../ROADMAP.md) item. This disposition does not close or edit that item.

## Requirements Reconciliation

Authority: the Original Request sets the explicit gate; [V4-06's recorded disposition](../v4-06-orchestration-evaluation/phase-03-architecture-disposition.md#stage-report) supplies the result. [Project rules](../../RULES.md) and accepted ADRs constrain any authority changes. Source and tests at audited HEAD establish behavior; the roadmap supplies context only. Completed V3 plans [02](../v3-02-integration-api/index.md), [03](../v3-03-mcp-server/index.md), [04](../v3-04-opencode-integration/index.md), [05](../v3-05-pycharm-integration/index.md), [06](../v3-06-client-security/index.md) and [07](../v3-07-e2e-validation/index.md) establish scope and validation history, not durable operation. Live Air UI remains unverified in the [V3 readiness assessment](../../../docs/v3-readiness.md).

| Supported combination | Result and evidence |
|---|---|
| Live headless caller, trusted grants, default V1 or explicit V2 | Existing synchronous workflow and isolated worktrees; native review, cancel, effect and budget controls apply. V4-06 native and parity receipts cover the existing paths. |
| Busy before allocation | Retryable `busy` carries no feature ID and creates no admitted work. A later explicit request may attempt admission if there is still no route. |
| Existing keyed route | Replay of the matching request returns `duplicate` without redispatch; changed intent returns `idempotency_conflict`. An eligible checkpoint still needs explicit resume. |
| Ready route without a checkpoint | Matching replay returns `duplicate` with `unavailable` and `next_action=inspect`; `resume` returns status without executing. An authorized `cancel` can still record intent; it does not confirm terminal cancellation. |
| No caller returns and no execution process survives | No automatic dispatch. Existing requirements did not demand this behavior; OMP/Herdr managed execution is not verified as a substitute. The missing capability does not override V4-06's NO-GO. |
| Hypothetical explicit worker GO | A proposal must name the acknowledgement boundary and maximum delay after host availability, reproduce the native gap twice, and show why explicit resume and same-entry local supervision miss the requirement. See the [stage report](phase-01-gate-disposition.md#reopening-gate). |

## Architecture and Decisions

- **NO-GO / NOT APPLICABLE.** Keep the existing minimal driver, native grants, leases, worktree routing, cancellation confirmation and accounting. Any future job would own scheduling and claims only; workflow state and effects stay with the current owners.
- The V4-06 native and parity receipts are reused because executable inputs are unchanged; they were not rerun. They are internal offline evidence, not a worker benchmark, a live provider measurement or external certification.

## Phase Index

1. [Phase 1: Record the worker gate disposition](phase-01-gate-disposition.md) — Task 1, completed evidence review only

## Cross-Phase Dependencies

- Task 1 depends on the completed V4-06 disposition. There are no implementation phases.

## Tasks

### Phase 1: Stage disposition

- [x] Task 1: Record the worker gate disposition ([details](phase-01-gate-disposition.md#task-1-record-the-worker-gate-disposition))

## Definition of Done

- Close V4-07 as NOT APPLICABLE with the predecessor verdict, current HEAD evidence, ownership boundary and reopening criteria preserved.
- Preserve the stage report and keep the bundle free of runtime tasks. Worker-specific tests and benchmarks are not applicable.
