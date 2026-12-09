<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Optional OMP RPC Execution Adapter

Mode: ultra  
Plan ID: `v4-02-omp-backend-adapter`  
Branch: `main` (existing; select the bundle explicitly by path)  
Created: 2026-12-09  
Audited HEAD: `cf5b53159a9841da2ad9304607306265fd4c7aa2` (tested executable inputs at `cfc59015c818e20f4776a5ad39e101f09769eaa8`)  
Status: **COMPLETE — audited NO-GO for runtime implementation**

## Capability Inventory and Overlap

| Capability | Disposition | Current HEAD and accepted decisions |
|---|---|---|
| Feature routing, lifecycle, idempotency and recovery | Implemented / reuse | `src/lean_weave/integration/{contracts,service}.py`, `src/lean_weave/workflow/{session,orchestrator,state,results}.py`, and `src/lean_weave/worktree/manager.py`; ADR-001/002/004. One scoped route, worktree and checkpoint, with results derived from existing state. |
| Approval, effects and verification | Implemented / reuse | `src/lean_weave/executor/approval.py`, `src/lean_weave/workflow/tools.py`, `src/lean_weave/integration/service.py`, `src/lean_weave/adapters/mcp/approval.py`; ADR-001/005. Existing trusted review, tool policy and effect guards own authorization. The service's cooperative cancellation is distinct from transport disconnect. |
| Native budget and context | Implemented / reuse | `src/lean_weave/workflow/{budget,context_lifecycle}.py`, `src/lean_weave/providers/deepseek.py`, `src/lean_weave/metrics/jsonl.py`, `src/lean_weave/app.py`, `src/lean_weave/context/{packer,packing_gateway}.py`; ADR-003/004. Keep V1 default/fallback and V2 index/map/retrieval/packing/cache and strict proof paths opt-in. |
| CLI/MCP feature control | Implemented / **ALREADY COVERED** | `src/lean_weave/adapters/mcp/{tools,stdio}.py` presents bounded V3 controls over `FeatureService`; ADR-005. `wl feature` remains the local operator path. OMP-specific MCP interoperability remains unverified; control does not replace execution. |
| External task dispatch and typed effect/accounting bridge | Missing / **NO-GO** | The V4-01 audit (`docs/v4-execution-contracts.md` §§4–5) defines a conceptual private boundary only. HEAD has no installed execution contract or proved reason to introduce one. |
| OMP binary, RPC and SDK | Conditional | `19.4.9` source/license binding and idle v1 JSONL observed; host tool callbacks, forms, request-correlated prompt results, and later settlement are documented at the pin. No proven all-path mediation, active teardown or source-delivery parity. |
| New worker, LangGraph, hosted execution, mandatory dependencies and independent release certification | Out of scope | ADR-002 and deferred `v3-01-langgraph-orchestrator` remain in force. Preserve ADR-005 boundaries and existing formal V2 release tooling. |

**Decision: NO-GO for direct OMP execution.** The pinned upstream MIT release matches the installed binary, closing the earlier source-binding gap. Neither the RPC schema nor the idle probe establishes exclusive tool/provider mediation, active cancellation with descendant teardown, or source-delivery parity. No unmet workflow need was verified. The committed V4-01 audit records NO-GO for runtime, with no superseding approval. Existing native execution and MCP feature control remain available. This is the final V4-02 disposition at this revision, with no runtime tasks pending.

## Original Request
Plan ID: v4-02-omp-backend-adapter
Plan Title: Optional OMP RPC Execution Adapter
Milestone: V4 — Agent Execution Interoperability
Dependencies: v4-01-execution-contracts (approved scope and GO/NO-GO decision); verified V3

## Goal

Offer OMP as an optional coding executor through a minimal, bounded RPC adapter without making Lean Weave a second coding-agent harness.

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

1. Confirm installed omp version and read its own RPC protocol schema/docs; prefer cross-process `omp --mode rpc` to TypeScript embedding from Python when appropriate. Preserve alternative CLI/MCP-only NO-GO if better.
2. Implement adapter only behind existing FeatureService/execution contracts and optional installation detection, with strict source root/worktree ownership, exact request IDs, session identity, typed event parse, completion vs admission distinction, and cancellation.
3. Map OMP RPC tool approval and optional forms to Lean Weave trusted approvals; never approve because an LLM requested it. Refuse unsupported interactive requests without an authorized human channel.
4. Preserve all provider, subagent, retry, context, and cache usage observations without double-counting; clearly label estimated/unknown data and monitor-only budget limitations.
5. Send compact task context plus provenance and acceptance criteria. Avoid passing duplicate AGENTS.md and repeated instructions when the agent already discovers them.
6. Implement timeout, bounded buffers, stdout protocol isolation, sanitized stderr, crash/EOF handling, and NO-OP when OMP is absent.

## Verification and acceptance

- Offline fake RPC fixture verifies handshake, events, error frames, idempotency, cancellation, clean EOF, tool refusals, worktree mismatch and no false success.
- V3 tests green, OMP remains optional, no new LLM calls from the adapter itself.
- One optional explicitly authorized live OMP smoke, otherwise NOT EVALUATED.
- Compare baseline OMP task output and OMP+WL context once real budget approval exists.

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

- Testing: yes
- Logging: verbose
- Docs: yes (the linked phase files are the stage report for this NO-GO)
- Evidence: read-only source review, local no-prompt probe and offline compatibility tests. No runtime phase, installation, paid dispatch or branch creation.

## Roadmap Linkage

Milestone: "V4 — Agent Execution Interoperability"  
Rationale: Owner-specified milestone; the audited `.ai-factory/ROADMAP.md` does not contain V4, so the linkage is plan-local.

## Requirements Reconciliation

Authority: the Original Request sets scope and accepts NO-GO; `.ai-factory/RULES.md` and accepted ADRs constrain activation; executable HEAD and current tests establish present behavior. `.ai-factory/plans/v4-01-execution-contracts/index.md` and `docs/v4-execution-contracts.md` are the committed prerequisite audit. The V4-01 licensing unknown is resolved by the exact release digest match; its runtime disposition is unchanged.

| Supported combination / decision | Source and effect | Verification evidence |
|---|---|---|
| Native workflow, with or without OMP present | V1 default/fallback, explicit V2; existing routing, budgets, effects and outcomes. OMP presence makes no change to accepted inputs, persisted state or side effects. ADR-002/003/004; `src/lean_weave/config/models.py`, `workflow/session.py` under `src/lean_weave/`. | Matched multi-file and repair profiles; dependency and anchor/source negatives; budget refusal and provider retry tests. |
| Existing MCP caller over scoped V3 contracts | Reviewed start/resume/cancel or bounded reads under host permissions; keyed replays use the existing route; foreign and stale requests fail closed; disconnect does not persist cancel intent. ADR-005, `src/lean_weave/integration/service.py`, `src/lean_weave/adapters/mcp/tools.py`. | V3 contract/authorization, PTY, replay, disconnect and parity tests; historical real OpenCode evidence in `docs/v3-readiness.md`. |
| Pinned OMP, scratch RPC with no prompt | Only control observations and an opaque session identity; no workflow state, tool grants, dispatch or effects. | Phase 1 handshake, request-ID match, error frame, idle abort and clean EOF. |
| OMP inside managed execution | Not supported. No executable selection, activation field, RPC approval mapping, usage adoption or external task result exists. Manual OMP activity outside managed execution has no workflow authority. | V4-01 §§4–5; Phase 2 authority review and reopening gates. A fake adapter fixture is applicable only after separate GO. |

## Architecture and Decisions

- Use the native CLI/`FeatureService`/MCP paths for available capabilities. Avoid a wrapper around OMP print output: it provides less control than structured RPC at this pin. Prefer local cross-process RPC to embedding only if a verified need and reviewed execution authority reopen this decision.
- An OMP tool request, prompt admission, successful idle abort, `agent_end` or EOF cannot authorize an effect or establish feature success. The pinned spec's separate request result and session-settlement signals still need trusted verification and effect reconciliation.
- No runtime edits are planned. Preserve the audit here and in the phases; a later GO requires a superseding decision with the evidence specified in Phase 2.

## Planning-Time Verification

- The scoped V3/V1/V2 rerun completed in a network-isolated, read-only Bubblewrap checkout: **246 passed, zero skipped, five known V1 source-coverage warnings** in 113.68 seconds. The final HEAD advanced during the audit; `cfc5901..cf5b531` adds only the V4-01 audit and plan bundle, and `bcdb0f6..cf5b531` contains only docs and plan files. No executable test input changed. See Phase 2 for exact test targets. `docs/v3-readiness.md` still records overall V3 readiness as `UNKNOWN` because real Air UI was not evaluated.
- Installed OMP `19.4.9` matched the official Linux x64 release digest; the no-prompt private RPC probe observed correlated responses and exit 0 after EOF. This establishes idle control and presence evidence only.
- **Adapter implementation verification:** not applicable under NO-GO. The existing offline product suite and idle vendor probe do not substitute for a fake adapter fixture or active real-binary tests.
- **Real benchmark and live OMP smoke:** `NOT EVALUATED`; no model prompt or paid provider call. The illustrative overhead estimates are not cost, quality or savings measurements.
- **External-release certification:** out of scope; no decision under the existing V2 release protocol.

## Phase Index

1. [Phase 1: Establish what the pinned OMP RPC can do](phase-01-pinned-rpc-evidence.md) — Task 1
2. [Phase 2: Reconcile current authority and close the adapter gate](phase-02-authority-and-disposition.md) — Task 2

## Cross-Phase Dependencies

- Task 2 depends on Task 1 for the exact binary pin and the observed-versus-documented split; it also requires the scoped V3 baseline and V4-01 disposition cited above.

## Tasks

### Phase 1: Pinned RPC evidence

- [x] Task 1: Bind and inspect the installed RPC surface ([details](phase-01-pinned-rpc-evidence.md#task-1-bind-and-inspect-the-installed-rpc-surface))

### Phase 2: Disposition

- [x] Task 2: Record the evidence-backed runtime NO-GO ([details](phase-02-authority-and-disposition.md#task-2-record-the-evidence-backed-runtime-no-go)) (depends on 1)

## Definition of Done

- The ordered V4-02 stage preserves its original request, auditable version/license evidence, overlap decision, verification results and reopening prerequisites.
- Existing offline scoped V3, provider and V2 gates pass. Model-prompt tests and paid benchmarking are reported as unevaluated.
- The bundle is the sole new deliverable; no duplicate plan, runtime work, changed governance, state migration or release claim.
