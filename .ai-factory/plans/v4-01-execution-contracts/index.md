<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Client-Neutral Execution Backend Contracts and Capability Audit

Mode: ultra  
Plan ID: `v4-01-execution-contracts`  
Branch: `main` (existing; select this bundle explicitly by path)  
Created: 2026-12-09  
Audited HEAD: `cfc59015c818e20f4776a5ad39e101f09769eaa8`  
Status: ready for documentation and offline verification; external runtime implementation **NO-GO**

## Capability Inventory and Overlap

Paths in this table, except ADRs and docs, are relative to `src/lean_weave/`. [Phase 1](phase-01-v3-authority.md) names exact source, symbol and test anchors; [Phase 2](phase-02-capability-audit.md) gives installed versions, hashes, probe results and license dispositions.

| Capability | Status | Source and overlap |
|---|---|---|
| Feature admission, inspection and idempotency | Implemented / reuse | `integration/{contracts,service}.py` plus `worktree/{manager,registry}.py`; v1 service DTOs, scoped keyed starts and bounded projections. MCP is a client-facing V3 edge; CLI remains local, with its own projection. |
| Feature lifecycle, results, persistence, effects and isolation | Implemented / reuse | `workflow/{session,orchestrator,results,state,lifecycle}.py`, `schemas/models.py`, `contracts/state_store.py`, and `worktree/manager.py`; ADR-001/002/004. One Python authority for stage/retry/verification; `WorkflowResult` is derived, not stored separately. |
| Tools and approvals | Implemented / reuse | `workflow/tools.py`, `executor/approval.py`, `integration/service.py`, `adapters/mcp/{tools,approval}.py`; trusted write/check policy plus single-use bound human review. MCP approval status is read-only; operator decision stays separate. |
| Cancellation and timeouts | Implemented at feature/operation level; task boundary missing | `workflow/session.py`, `integration/service.py`, `docs/integration-api.md`; durable cancel intent and current operation limits; no aggregate deadline or externally managed job. |
| Provider budget and context | Implemented / reuse | `providers/deepseek.py`, `workflow/budget.py`, `metrics/{models,jsonl}.py`, `workflow/context_lifecycle.py`, `app.py`, `context/packer.py`; ADR-003/004. V1 stays default/fallback; V2 index/map/retrieval/packer/cache and strict source proofs stay opt-in. Existing budget preflight only controls sends through the existing pipeline. |
| External-agent task identity, typed outcomes/events and accounting provenance | Missing at task granularity / conditional | [Phase 3](phase-03-contracts-and-decision.md) defines the private conceptual mapping only. Do not add public DTO fields, adapter runtime, authoritative session persistence or a second ledger. |
| OMP/Herdr/ACP | Conditional capability, NO-GO for runtime integration | Local OMP `19.4.9` RPC/ACP handshakes and MCP discovery observed; Herdr `0.9.5` socket schema and scratch snapshot observed. No active cancellation, bypass-proof approvals, shared budgets or version-bound license evidence. |
| New worker, LangGraph, hosted services and release certification | Out of scope | Native worker has no demonstrated gap. ADR-002 and `v3-01-langgraph-orchestrator` remain in force. ADR-005 authorizes conditional client edges, not a replacement executor. Formal V2 release tooling remains independent and unchanged. |

**Decision:** GO for the audit and existing Python execution; existing MCP feature control is **ALREADY COVERED**. NO-GO for a direct OMP executor, Herdr bridge, native worker or ACP adapter. A later plan can reopen a runtime option only for a verified unmet requirement and with separately approved authority. An external engine's after-the-fact counters cannot enforce a shared budget.

## Original Request
Plan ID: v4-01-execution-contracts
Plan Title: Client-Neutral Execution Backend Contracts and Capability Audit
Milestone: V4 — Agent Execution Interoperability
Dependencies: Verified V3 feature API, MCP integration, approval and security tests

## Goal

Inventory V3 contracts and define the smallest external-agent execution boundary, explicitly comparing current Python execution with OMP RPC/CLI and Herdr session management.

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

1. Reconcile FeatureService, FeatureSession, WorkflowResult, StateStore, WorktreeManager, budget journal, and current MCP/CLI semantics with actual HEAD and ADRs.
2. Inspect the pinned installed OMP capabilities (RPC, CLI, SDK, MCP, ACP) and Herdr CLI/Socket API; record tested versions and licenses. Do not assume they are installed.
3. Define typed task request/response, tool/approval event, usage event, backend identity, session identity, cancellation, timeout, idempotency and provenance mapping only where absent from V3.
4. Identify the single authoritative owner of feature lifecycle, agent session, tool approvals, and source/worktree changes. Model supervised vs unsupervised execution and limits for third-party usage accounting.
5. Write an explicit build-vs-integrate decision comparing direct OMP RPC, existing MCP client integration, native worker, and Herdr supervision; calculate expected extra calls/context overhead.
6. Specify whether external agents can actually enforce a shared budget or only report it after execution. No invented hard budget guarantees.

## Verification and acceptance

- Contract tests and interface inventory cite actual code; no second FeatureState or orchestrator introduced.
- Backward-compatible V3 CLI/MCP results; schema versioning and denial tests.
- Written GO/NO-GO for OMP adapter, Herdr bridge, native worker and ACP, including missing prerequisites.
- Offline only; no provider calls or automatic installs.

## Sequential stage disposition

- Run V4 plans in ascending numeric order; optional work may close with documented NO-GO or ALREADY COVERED.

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

- Testing: yes
- Logging: verbose
- Docs: yes (`docs/v4-execution-contracts.md` is the audit deliverable after approval)
- Offline only; no installation, provider dispatch, branch/worktree, runtime changes or commits during planning.
- No formal release/certification prerequisites. Internal engineering evidence is identified by revision, fixture, host tuple and scope.

## Roadmap Linkage

Milestone: "V4 — Agent Execution Interoperability"  
Rationale: Owner-specified milestone; `.ai-factory/ROADMAP.md` at the audited HEAD does not yet list it, so this is a plan-local link and does not change governance.

## Requirements Reconciliation

Authority: the Original Request defines V4 scope; accepted ADRs and `.ai-factory/RULES.md` constrain it; executable HEAD and current tests establish present behavior. Completed V3 plans describe intended/verified coverage; roadmap and retrospective docs cannot override executable behavior.

| Decision / supported combination | Source path and section | Verification evidence |
|---|---|---|
| V3 API/MCP dependency means verified scoped service, local transport, approvals and security; not full IDE/production readiness. | `.ai-factory/plans/v3-02-integration-api/index.md` through `v3-07-e2e-validation/index.md`; `docs/v3-readiness.md` compatibility matrix. | Current offline contract/security, PTY, wire and parity tests. Historical readiness `UNKNOWN` due to Air UI, not a scoped V3 baseline failure. The reporting delta after `bcdb0f6` is documentation-only. |
| Native default V1 and opt-in V2 retain existing lifecycle, budget and proofs. | ADR-002/003/004, `config/models.py` (`ContextConfig`), `workflow/context_lifecycle.py`, `context/packing_gateway.py`. | Existing multi-file, retry, budget, dependency and anchor positives/negatives. |
| Existing MCP read/control vs Python automatic mode stays distinct. No external self-approval. | ADR-005 §§1–9, `.ai-factory/RULES.md`, `docs/integration-api.md`; `adapters/mcp/tools.py` allowlist. | Version, invalid input, scope and authority denial; replay has no new sends; separate PTY approval; cancel versus disconnect. |
| Transport interruption, wait expiry and explicit service cancel have different effects. Task timeout does not finalize a V3 feature. | `integration/service.py::FeatureService.cancel`, `workflow/state.py::ControlRecord`, `tests/adapters/mcp/test_stdio.py`. | Compare notification, client timeout, EOF and explicit cancel; require existing lease/effect reconciliation before another dispatch. |
| Supervised execution can be considered only with host-held authority and proof of fail-closed mediation; unsupervised agents cannot participate in the authoritative workflow. | ADR-001/002/005, current effect guards and Phase 2 installed evidence. | Phase 3 mode matrix and explicit per-option reopening prerequisites. |
| A logical workflow round and a provider attempt are different accounting units. | `workflow/tool_loop.py::run_tool_loop`, `workflow/budget.py::WorkflowBudget`, `providers/deepseek.py::DeepSeekProvider.complete`, `metrics/jsonl.py::JsonlMetricsCollector`. | Reuse the existing offline cross-stage restart, overage and retry-admission tests; record sends separately from rounds and check no double charge. |
| Synthetic usage, local estimates and transport bytes are not billable savings or certification. | `docs/v3-readiness.md` Wire and usage measurement, `docs/v2-release-evidence.md`, existing journal, Original Request. | Preserve separate model/wire counters, no threshold or release-script changes; internal dev-suite evidence only. |

## Architecture and Decisions

- `FeatureSession` + Python `WorkflowOrchestrator` remain the lifecycle authority. `WorktreeManager` owns routing/provisioning/archive; the approved executor changes tracked source, and `JsonCheckpointStore` preserves effect state. The operator grants authority; an agent cannot self-approve.
- The external engine owns external conversations and agent-session identity; Herdr owns terminal supervision if manually used. Neither can dictate `FeatureState`, verification result, worktree registration or billing.
- No runtime seam is authorized by this plan. Keep absence of proven open-source release license, task-level mediation, in-flight cancellation and shared pre-send control visible as blockers, not tasks to implement speculatively. For a bounded audit the appropriate output is a credible NO-GO.
- Execute V4 plans in ascending numeric order. This documentation/verification task can complete while optional implementation remains declined.

## Planning-Time Verification

- On the audited HEAD, 263 existing service, workflow/state/budget, worktree, journal, MCP compatibility/security and dependency-policy checks passed in the read-only, network-isolated checkout. The first sandbox also ran eight passing V2 development checks and seven `unsafe_cache` refusals. The refusals disappeared when the tests were rerun in a private filesystem root with only the required binds and trusted scratch ancestors.
- The separate V2 rerun passed all 17 retrieval-development and workflow-context benchmark tests under the private root. These are internal offline checks, not a provider benchmark or a V2 release decision.
- Refinement rechecked the budget boundary under the private root: all 19 workflow budget, provider cross-layer and provider retry tests passed (including workflow tests already counted in the baseline). These use offline mocked transport.
- The installed OMP and Herdr probes used empty scratch homes and no production credentials, submitted no model prompt, and made no provider calls. OMP discovery against the actual Lean Weave server is a separately planned read-only check; existing OMP evidence is against the stub. License/source binding, active agent execution and enforcement remain unverified.

## Phase Index

1. [Phase 1: Establish the V3 authority baseline](phase-01-v3-authority.md) — Task 1
2. [Phase 2: Audit installed agent and session capabilities](phase-02-capability-audit.md) — Task 2
3. [Phase 3: Define the missing task boundary and decide whether to build](phase-03-contracts-and-decision.md) — Tasks 3–4

## Cross-Phase Dependencies

- Task 2 depends on Task 1 for the baseline used to classify overlap.
- Task 3 depends on Tasks 1 and 2 to scope the contract to actual gaps.
- Task 4 depends on Task 3 and the underlying evidence in Tasks 1 and 2 before recording dispositions.

## Tasks

### Phase 1: Existing V3 authority

- [x] Task 1: Verify the existing authority and compatibility baseline ([details](phase-01-v3-authority.md#task-1-verify-the-existing-authority-and-compatibility-baseline))

### Phase 2: Installed capabilities

- [x] Task 2: Verify optional integrations against pinned local evidence ([details](phase-02-capability-audit.md#task-2-verify-optional-integrations-against-pinned-local-evidence)) (depends on 1)

### Phase 3: Contract and decision

- [x] Task 3: Specify the missing execution contract on paper ([details](phase-03-contracts-and-decision.md#task-3-specify-the-missing-execution-contract-on-paper)) (depends on 1, 2)
- [x] Task 4: Record build-versus-integrate and budget decisions ([details](phase-03-contracts-and-decision.md#task-4-record-build-versus-integrate-and-budget-decisions)) (depends on 3)

## Definition of Done

- Ship the audited inventory, authority map, versioned observations/unknowns, typed gap-only mapping, evidence commands and per-option dispositions in the documentation deliverable.
- Required current V3 contract, approval/security, parity and V2 dependency/anchor lanes pass with no required case skipped. Missing optional probe prerequisites justify NO-GO and an explicit `UNVERIFIED` row; missing required compatibility evidence blocks closing the audit.
- Bundle integrity verification, offline product compatibility tests, benchmark evidence and historical external-release tooling retain their separate meanings. No public contract or runtime code changes in V4-01.
