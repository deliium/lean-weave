<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Client-Neutral Feature Service and Integration Contracts

Plan ID: `v3-02-integration-api`  
Mode: ultra  
Branch: `main` (existing branch; planning only)  
Created: 2026-12-08  
Status: implementation-ready  
Dependencies: completed V1/V2, specifically [v1-06](../v1-06-orchestrator.md), [v1-07](../v1-07-worktree-state.md), and [v2-06](../v2-06-workflow-integration/index.md).

## Original Request

Plan ID: v3-02-integration-api
Plan Title: Client-Neutral Feature Service and Integration Contracts
Milestone: V3 — Client Integration
Dependencies: Completed V1/V2; v1-06; v1-07; v2-06

## Current Project Baseline and Governance

V1 and V2 implementation is complete.

The latest V2 internal engineering acceptance is:  
INTERNAL READY WITH LIMITATIONS.

Verified baseline:

- Git revision: 6d25bcbec0d5da809d4e54603c3aa49b79b95f54
    
- Full offline suite: 1251 passed, 0 failed, 0 skipped
    
- Fresh non-editable wheel installation: PASS
    
- V1 remains the default context strategy
    
- V2 remains explicitly opt-in
    
- V2 dependency coverage remains explicitly opt-in
    
- Formal independent V2 release certification: NOT READY
    
- Live DeepSeek token savings: NOT MEASURED
    

This is a personal-use project.

External custodians, independent signed blind holdouts, and formal release certification are not prerequisites for V3 engineering development.

Use the latest verified repository state rather than assuming the baseline SHA is still HEAD.

Architecture and implementation constraints:

1. Preserve the minimal deterministic Python WorkflowOrchestrator required by ADR-002.
    
2. Preserve the deferred status of v3-01-langgraph-orchestrator.
    
3. Reuse existing FeatureSession, FeatureView, WorkflowResult, AppContext, JsonCheckpointStore, WorktreeManager, and token accounting interfaces.
    
4. Do not introduce a second orchestrator, duplicate state store, or independent LLM execution loop.
    
5. Preserve V1 fallback and explicit V2 opt-in behavior unless separately authorized.
    
6. Do not weaken accepted ADRs or RULES.md.
    
7. Plan v3-02 as a client-neutral Python application API, without implementing MCP or ACP.
    
8. MCP integration in v3-03 requires a separate explicit ADR/RULES decision before implementation.
    
9. Avoid new background workers or network services in v3-02.
    
10. Reconcile the plan against actual repository code and avoid duplicate functionality.
    

This plan must be implementation-ready under the current accepted architecture, without assuming that LangGraph or MCP has already been approved.

Goal:
Expose the existing feature workflow through a stable, small Python application service without making the API an LLM or workflow engine.

Shared constraints and source-of-truth rules:
Project: Lean Weave (`lean_weave`), public CLI `wl`, Python entrypoint `lean_weave:main`.
Architecture authority: `RULES.md` and approved ADRs; ADR-002 keeps the minimal deterministic Python WorkflowOrchestrator. The existing `v3-01-langgraph-orchestrator` is DEFERRED and must not be regenerated, overwritten, or silently adopted. Preserve V1/V2 tool approvals, worktree isolation, FeatureState/StateStore, budgets, verification and source provenance. Preserve V1 as fallback until V2 release gates are passed. Linux and open-source-compatible runtime only.
Development discipline: inspect the actual repository, accepted ADRs, completed work, tests, and all plans touching this area BEFORE specifying new code. The roadmap is a hypothesis, not proof that a component is missing. Reuse code and external integrations; document existing coverage and avoid duplicate infrastructure. Where a requirement is already satisfied, mark it as verified and do not implement a second copy. Never weaken release/holdout criteria or claim token savings without paired evidence. No speculative LangGraph, multiagent, vector DB, or hosted service dependencies.

Required work:
1. Inventory CLI/application APIs, FeatureState, approval policy, workspace identity and workflow results; reuse the existing service seam if present.
2. Define versioned request/result DTOs for submit/start, status, bounded diff/result, review decision, resume and cancellation; do not expose internal prompt/history by default.
3. Specify synchronous V3 semantics, timeouts, interruption reporting, capability discovery, stable errors and future compatibility with V4 durable jobs.
4. Enforce caller-supplied workspace scope, authorization and idempotency; never treat an LLM message as human approval.
5. Provide the same application behavior to CLI and future transport adapters; avoid importing transport SDKs into the core.
6. Keep metadata and telemetry concise; status queries must require zero LLM calls.

Verification and acceptance:
Offline mocked service/API tests, invalid scope and input, duplicate start, stale approval, bounded responses, CLI parity, no additional LLM calls.
Each phase must include reproducible offline tests, safety and regression checks, and concrete success/failure criteria. Measure required-context coverage and complete-workflow token use when relevant. Never infer independent release status from unit tests.

Out of scope:
No MCP/ACP implementation, background worker, second state store, or new orchestrator.

Ultra planning output requirements:
- Inspect current source/ADRs/plans first; provide a capability and duplication map.
- Generate `index.md` plus focused `phase-NN-*.md` files using the installed AI Factory conventions.
- For each phase specify exact file changes, interfaces, dependencies, checks, risk, rollback, and measurable acceptance criteria.
- Prefer small independently testable phases; no branches or unrelated work unless existing project policy explicitly requires them.
- If source already satisfies a requirement, verify and mark it complete instead of rebuilding it.
- Keep all plan prompts and generated artifacts in English; preserve the exact plan ID `v3-02-integration-api`.
- Do NOT implement the plan as part of planning.

## Settings

- Testing: yes
- Logging: verbose; fixed outcome codes and safe counts only
- Docs: yes; mandatory documentation checkpoint

## Roadmap Linkage

Milestone: "V3 — Client Integration"  
Rationale: This is the explicitly requested milestone. It is not yet listed in [ROADMAP.md](../../ROADMAP.md); this records intent only, with no roadmap completion or edit implied.

## Verified Baseline

- Inspected clean starting HEAD `41846f5397dbb740a98c62ba8ec6c17e14b66cdf` on `main`. `git diff --name-status 6d25bcbec0d5da809d4e54603c3aa49b79b95f54 HEAD` shows only planning docs and dependency-link changes related to deferred v3-01. Runtime, tests, dependency lock, ADRs, and release tooling are identical to the supplied baseline.
- Reran `UV_OFFLINE=1 uv run --locked pytest -ra`: **1251 passed, 0 failed, 0 skipped**. Pytest reported temporary-directory cleanup warnings. Offline wheel build passed at HEAD; fresh non-editable wheel install passed at the supplied verified baseline. The attempted HEAD offline reinstall could not fetch a lock-pinned dependency missing from the local cache; it did not independently reverify the install.
- Refinement confirmed unchanged HEAD and ran the existing session, worktree manager, CLI context and workflow context regression modules: **23 passed**. This verifies current code, not the planned Python service.
- Internal V2 engineering acceptance: **INTERNAL READY WITH LIMITATIONS**. V1 is default; V2 and dependency coverage require explicit opt-in. Formal independent V2 release certification: **NOT READY**. Live DeepSeek token savings: **NOT MEASURED**. [Historical readiness evidence](../../../docs/v2-readiness.md) is not a new baseline or release approval. [Release protocol](../../../docs/v2-release-evidence.md) remains binding for formal claims; external certification is not a prerequisite for this engineering plan.

## Requirements Reconciliation

Authority: [RULES.md](../../RULES.md), accepted [ADR-001](../../adr/ADR-001-component-boundaries.md), [ADR-002](../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md), [ADR-003](../../adr/ADR-003-llm-provider-deepseek.md) and [ADR-004](../../adr/ADR-004-context-isolation-and-state.md) govern architecture; the Original Request defines v3-02 behavior. Completed plans and source/tests establish current contracts. The older architecture phrase “help-only feature commands” is superseded as a description by the actual CLI wiring and v1-07 acceptance. No blocking requirements conflict.

| Supported combination and durable effect | Authority / source | Verification |
|---|---|---|
| Wrong DTO class or version type, unknown version, no scope grant or path/identity mismatch → fixed refusal, no target read or mutation. Sibling checkout sharing common Git metadata and unknown feature produce the same `not_found`. Capabilities describe implemented, granted operations. | Request 2–4; ADR-004; v1-07 layout | Tasks 1–2: exact DTO/version checks, real worktrees, crossed IDs, no-follow and bounded file admission. |
| Approved start in auto/review + matching authority → existing start or review pause. Same scoped key/payload returns snapshot of the original admission; conflict, uncertain provisioning, and busy cannot launch a second workflow. | Request 2–4; v1-06/v1-07 | Task 3: competing starts, partial/terminal replay, route/checkpoint/send counts. |
| Ready, in-progress, interrupted, terminal, archived, or unavailable → bounded snapshot. Diff is opt-in path metadata; usage is checkpoint-observed or unavailable. Reads never dispatch or persist. | Request 2, 6; ADR-004; `FeatureView`/`WorkflowResult` | Tasks 2, 4: one scoped snapshot, counters with legacy or ahead-of-checkpoint journal, no writes/calls, serialized-byte caps. |
| Review challenge only with approval grant, pending gate and a safely presentable execution plan, including descriptions and effective testing. Changed token/digest/authority/HEAD/baseline, replays and unsafe effects refuse. Valid approval consumes the existing gate durably before effects. | Request 2, 4; v1-07 review contract; V2 task context | Task 5: visible execution-field changes, live revalidation, byte equality on refusal, competing approvals. |
| Terminal/archived resume is read-only; live eligible resume uses stored continuation and frozen approvals. Pre-checkpoint or active cancel preserves a marker; idle safe cancel persists terminal state. Uncertain effects or open attempts remain inspectable. Caller-side timeout leaves outcome unknown. | Request 3–4; ADR-002/004; v1-06/v1-07 | Tasks 3, 5–6: cancellation between provisioning and checkpoint, lease, timeout, no-replay and budget tests. |
| Same-mode CLI/API arms retain exact workflow behavior and accounting; V1 default/fallback and opt-in V2/dependency coverage unchanged. Verification remains deterministic. | Request 5–6; v2-06, v2-07, v2-09; ADR-002/003 | Task 7: installed multi-file fixture and repair/review cases, matched coverage, totals and oracles. |
| Local in-process API, Linux and existing open-source-compatible runtime. No second engine/store, transport or scheduler. | Request governance and exclusions; ADR-001/002; RULES | Task 8: installed import/aliases, dependency and docs checks. |

## Capability and Duplication Map

| Capability | Verified existing coverage | v3-02 work |
|---|---|---|
| Application composition and CLI | `workflow/session.py::FeatureSession`, `cli/commands/feature.py`, `app.py::AppContext/create_orchestrator` already run all lifecycle operations. CLI has a separate human-oriented presentation and exit-code boundary. | Thin `lean_weave.integration` contract; both clients use the same session behavior. No second command dispatch or service composition. |
| Engine, durable state and results | `MinimalWorkflowOrchestrator`, `FeatureState`, `JsonCheckpointStore`, `WorkflowResult`; checked v1-06 tasks; effect guards, state and result tests. | Reuse; add only public projection and strict review precondition. No checkpoint schema change. |
| Isolation and authorization | `WorktreeManager` and Git preflight/leases, `ToolApproval`, plan policy, trusted operator config, injected isolation backend where required. Checked v1-05/v1-07 tasks and isolation tests. | Bind caller permissions and exact admitted source/route. Retain worktree and executor boundaries. |
| Start idempotency | `JsonCheckpointStore.create_checkpoint` prevents same-ID duplicates; CLI/session creates independent random IDs. | Keyed managed admission in existing routing record and allocation lease. |
| Review, resume, cancellation | Existing plan binding, review token, continuation, cancel marker, archives and pending-effect handling; `tests/workflow/test_orchestrator.py`, `tests/cli/test_feature_recovery_e2e.py`. | Expose explicit authorized challenge and compare/consume; public status categories and errors. Reuse native control. |
| Change/status and accounting | Session read projections and bounded Git status, `WorkflowResult`, journal and `wl stats`; v2-07. Reads do not call the LLM. | Remove eager initialization/status scan on scoped reads; bounded allowlisted DTOs; reuse counters without a new ledger. |
| Context and evidence | v2-01–05 primitives and v2-06 workflow integration; v2-07 accounting, v2-08 paired offline evidence, v2-09 development coverage, v2-10/v2-11 formal release gates. | Same-mode adapter parity on existing fixtures; no changes to context selection, scopes, prompts, provenance or release policies. |

Reviewed the affected contracts and plans above, [v1-08](../v1-08-e2e-validation.md) offline acceptance, and [v3-01](../v3-01-langgraph-orchestrator/index.md) including its adoption gate and downstream phases. Nothing in v3-01 is required by this plan. No separate existing v3-02 full plan or ultra bundle was present.

## Architecture and Decisions

- `wl` local adapter → `FeatureSession` ← `lean_weave.integration.FeatureService` ← future authorized adapter. `FeatureSession` remains the only lifecycle composition over `WorktreeManager`, `AppContext`, the minimal orchestrator, checkpoints and gateway/journal. No transport imports into core or new runtime dependencies; the existing DeepSeek provider remains the LLM seam.
- V1 of the integration contract is distinct from V1/V2 context and from the existing workflow state schema. Versioned DTOs, fixed codes and capability discovery define a small stable Python surface. Scope is passed by a trusted Python host rather than inferred from config or supplied by a request/model.
- Synchronous turns return a feature snapshot. Time limits are the existing operation limits; there is no aggregate deadline or durable job ID. No service retry loop, worker, network service, MCP, ACP, LangGraph, or new configuration knobs. v3-03 MCP requires a separately approved ADR/RULES decision. Preserve v3-01 as deferred.
- Durable keyed admission adds only a versioned binding to existing routing, with explicit mixed-version read and rollback in Phase 2. All transaction owners and accounting remain unchanged.
- Review keeps current gate and effect authority. API-only strict comparison and metadata limits do not change legacy CLI invocation, both entry points, or release gates.

## Phase Index

1. [Phase 1: Contracts and workspace scope](phase-01-contracts-and-scope.md) — Tasks 1–2
2. [Phase 2: Idempotent start and bounded inspection](phase-02-start-and-inspection.md) — Tasks 3–4
3. [Phase 3: Review, resume, and cancellation](phase-03-review-and-control.md) — Tasks 5–6
4. [Phase 4: CLI parity, evidence, and documentation](phase-04-parity-and-docs.md) — Tasks 7–8

## Cross-Phase Dependencies

- Task 2 depends on 1 for the public validation and projection contracts.
- Tasks 3–4 depend on 1–2 for scoped admission and snapshot reads; they have independent verification.
- Task 5 depends on 2–4 for the scoped session, keyed routes and bounded projections.
- Task 6 depends on 5 for the shared leased review/resume path and on Task 3's keyed startup/marker contract. Task 3 is tested with a marker injected through the existing registry; Task 6 exercises publication via the service.
- Task 7 depends on 3–6 for the complete API surface. Task 8 depends on 7 to document verified behavior.

## Tasks

### Phase 1: Contracts and workspace scope

- [x] Task 1: Define versioned Python contracts ([details](phase-01-contracts-and-scope.md#task-1-define-versioned-python-contracts))
- [x] Task 2: Bind service operations to a trusted checkout ([details](phase-01-contracts-and-scope.md#task-2-bind-service-operations-to-a-trusted-checkout)) (depends on 1)

### Phase 2: Idempotent start and bounded inspection

- [x] Task 3: Bind duplicate starts to one route ([details](phase-02-start-and-inspection.md#task-3-bind-duplicate-starts-to-one-route)) (depends on 1, 2)
- [x] Task 4: Bound result and path metadata ([details](phase-02-start-and-inspection.md#task-4-bound-result-and-path-metadata)) (depends on 1, 2)

### Phase 3: Review, resume, and cancellation

- [x] Task 5: Require an explicit single-use review decision ([details](phase-03-review-and-control.md#task-5-require-an-explicit-single-use-review-decision)) (depends on 2, 3, 4)
- [x] Task 6: Define synchronous control and interruption behavior ([details](phase-03-review-and-control.md#task-6-define-synchronous-control-and-interruption-behavior)) (depends on 3, 5)

### Phase 4: CLI parity, evidence, and documentation

- [x] Task 7: Prove cross-client and complete-workflow parity ([details](phase-04-parity-and-docs.md#task-7-prove-cross-client-and-complete-workflow-parity)) (depends on 3, 4, 5, 6)
- [x] Task 8: Document the installed API contract ([details](phase-04-parity-and-docs.md#task-8-document-the-installed-api-contract)) (depends on 7)

## Commit Plan

- **Commit 1** (Tasks 1–4): `feat(integration): add scoped feature contracts and keyed start`
- **Commit 2** (Tasks 5–8): `feat(integration): expose review and control with offline parity`

## Definition of Done

- The published Python API operates on existing features with explicit scope and approval, deterministic bounds, documented synchronous recovery and no second authority or execution loop.
- Same-mode parity and zero additional LLM calls pass with offline scripted evidence; scope, drift, duplicate, interruption, and serialization failures satisfy their phase checks.
- Full offline suite, fresh installed package/aliases and docs checkpoint pass. Existing release requirements, formal V2 certification and live savings status are unchanged by this engineering acceptance.
