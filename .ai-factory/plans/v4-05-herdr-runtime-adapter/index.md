<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Optional Herdr Session Observability Bridge

Mode: ultra  
Plan ID: `v4-05-herdr-runtime-adapter`  
Branch: `main` (existing; select this bundle explicitly by path)  
Created: 2026-12-09  
Audited HEAD: `cdb5a85e69819128a192d76b6ca9565d69f6ab9d` (`fix(workflow): stop after unconfirmed patch acknowledgement`)  
Status: **Audit complete — runtime NO-GO; manual observation and native feature control ALREADY COVERED.**

## Capability Inventory and Overlap

| Capability | Classification | Evidence and owner |
|---|---|---|
| Native feature lifecycle, scope, authoritative outcome and cancellation | Implemented / reuse | `integration/service.py::{FeatureService,WorkspaceScope}`, `workflow/{session,orchestrator,state}.py`, `schemas/models.py`, `contracts/state_store.py`, `worktree/manager.py` under `src/lean_weave/`. ADR-001/002/004; V3-02/03/06 and V4-03. |
| Read-only operator inspection and independent human approval | Implemented / **ALREADY COVERED** | `wl status`, `wl result`, optional scoped MCP reads and foreground `wl mcp approve`; `src/lean_weave/adapters/mcp/{tools,approval}.py`, ADR-005. Manual Herdr session/pane inspection is independent. |
| V1 context and opt-in V2 guarded delivery, accounting and approvals | Implemented / reuse | `src/lean_weave/{code_index/index.py,context/retriever.py,context/packer.py,context_cache/service.py,workflow/context_lifecycle.py,executor/approval.py,providers/deepseek.py,workflow/budget.py,metrics/jsonl.py}`; ADR-003/004; V3-07 matched parity and V4-01. Preserve dependency, source-anchor and accounting gates. |
| Existing OMP hook, Herdr session listing and snapshot | Implemented by vendor / reuse manually | Herdr `0.9.5`, schema `1`, protocol `22`; OMP `19.4.9`; installed integration `v10`. Phase 1 binds versioned evidence; no duplicate hook or headless dependency. |
| Product-owned OMP execution and proven Herdr session/pane-to-Feature binding | Missing / **NO-GO** | V4-02 declines OMP execution. HEAD has no feature-owned OMP invocation or trustworthy generation/ownership binding. No demonstrated operator need beyond independent reads. |
| Stop/restore indicators in a Lean Weave projection, reconnect and process control | Conditional / **NO-GO** | Phase 1 shows vendor metadata and advertised attach/restore; V4-03 Phase 2 and V4-04 reject using observations as authority. No same-version proof of ownership across reconnect or verified stop. |
| Second orchestrator, agent/worker, hosted service, required proprietary dependency, formal release action | Out of scope | ADR-002/005, deferred V3-01 and original request. |

**Decision:** **NO-GO** for a Lean Weave mapping runtime, socket subscription or process control. **ALREADY COVERED** for manual Herdr observation alongside authoritative Lean Weave reads and native controls. An installed extension and a populated snapshot show terminal observability; they do not address a verified feature-level gap. This stage preserves the decision and its verification criteria without runtime implementation tasks.

## Original Request

Plan ID: v4-05-herdr-runtime-adapter
Plan Title: Optional Herdr Session Observability Bridge
Milestone: V4 — Optional Session Integration
Dependencies: v4-04-human-control; v4-02-omp-backend-adapter disposition; v4-03-recovery-concurrency

## Goal

Add the smallest opt-in read-only Herdr session mapping for interactive OMP execution, and only bounded process-control calls if evidence shows they are necessary.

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

1. Confirm installed Herdr CLI schema and integration version (not guessed commands); reuse `herdr integration install omp` manually rather than generating another OMP status hook.
2. First map Herdr session and pane IDs to existing Feature IDs, expose read-only status, stop/restore indicators and scope checks; do not make Herdr authoritative for feature success.
3. Prefer `herdr api snapshot` / CLI wrappers over raw socket. Use socket subscriptions only if proven needed and explicitly bounded.
4. Do not launch Herdr for headless tasks or require Herdr as a core dependency.
5. Reconcile native OMP session restore and Herdr reconnect against Lean Weave authoritative feature state; never infer task completion from pane idle state.
6. Do not auto-install agents/extensions or mutate Herdr config without permission.

## Verification and acceptance

- Offline fake CLI/socket response fixture, version drift, unavailable Herdr, stale pane, wrong workspace, reconnect and cancellation behavior.
- Optional interactive smoke; no unsupported success if Herdr absent; no extra LLM calls introduced.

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

- Testing: yes — bounded native regressions and disposition fixtures.
- Logging: verbose — sanitized audit receipts; no new runtime logging.
- Docs: yes — preserve the operator workflow and disposition in the plan; no product docs checkpoint for a runtime that does not ship.

## Roadmap Linkage

Milestone: "V4 — Optional Session Integration"  
Rationale: Keep the owner-specified stage label. The broader `V4 - Agent Execution Interoperability` entry committed in `bef10dd9d47c165c488da462bde961f798bc0472` explicitly records the V4-05 runtime NO-GO. The V4-05 audit itself predates that roadmap entry.

## Requirements Reconciliation

Authority: the original request sets the scope and decision gate; accepted `.ai-factory/adr/ADR-001-*` through `ADR-005-*` and `.ai-factory/RULES.md` set architectural and approval boundaries; committed code, predecessor receipts and pinned vendor observations establish available behavior. The roadmap is a milestone locator.

| Decision / supported combination | Source | Verification evidence |
|---|---|---|
| Native/headless, vendors missing or present: existing lifecycle, V1/V2 opt-in and budget paths; no vendor detection or autostart. | ADR-001/002/003/004; `workflow/session.py`, `workflow/context_lifecycle.py` | Native fixture lane and dependency policy in Phase 2. |
| Operator interactive, matching installed tuple: verify the locally selected Herdr session before interpreting its pane metadata. If selection is ambiguous or vendor data is absent, stale, drifted or from another workspace, leave it unassociated. Use the scoped native result independently. | Original Request 1–4 and 6; `FeatureService.status/result`; Phase 1 bundled schema | Phase 1 verified snapshot shape only. Phase 2 fakes verified native independence, and native scope tests verified refusal. No session join or vendor-rejection path was exercised. |
| OMP restore or Herdr reconnect: independent recovery; only an exact, newly proven association could be considered in future. A reused ID, idle/done or apparent restore cannot complete a feature. | V4-03 Phase 2; `workflow/state.py`, `workflow/orchestrator.py`; Original Request 5 | Phase 2 synthetic pane variations, CLI-to-service guarded recovery, and MCP same-key reconnect. Vendor reconnect and OMP restore were not evaluated. |
| Vendor stop or native cancellation: status hint only on the vendor side. Native cancellation is explicit; the service/MCP path requires a host-issued `cancel` grant. Active cancel intent remains distinct from terminal settlement. | ADR-005; committed V4-04 disposition; `FeatureService.cancel`, `FeatureSession.cancel`; `docs/integration-api.md` | Phase 2 explicit native idle cancel, native active cancel and transport-loss tests. No vendor stop or process teardown was exercised. |

## Architecture and Decisions

- Committed V3 review: V3-01 is deferred; V3-02/03 provide scoped service and optional MCP, V3-04 documents verified OpenCode use, V3-05 delivers the Air guide but no live Air evidence, V3-06 hardens scope/approvals, and V3-07 publishes readiness `UNKNOWN` because real Air is unverified (`docs/v3-readiness.md`). None establishes OMP as a Lean Weave execution engine. Do not infer client readiness from the roadmap checkbox.
- Ordered dependency results: [V4-01](../../../docs/v4-execution-contracts.md) records manual Herdr supervision and bridge NO-GO; [V4-02](../v4-02-omp-backend-adapter/index.md) closes OMP runtime NO-GO; [V4-03](../v4-03-recovery-concurrency/index.md) lands the native uncertain-patch stop at the audited HEAD and keeps external recovery NO-GO. [V4-04](../v4-04-human-control/index.md#implementation-verification-task-3) was worktree-only at the V4-05 audit baseline and subsequently landed in `bef10dd9d47c165c488da462bde961f798bc0472`. It adds native review-gate expiry and preserves the external-control NO-GO. The commit adds no Herdr runtime or dependency.
- Keep external session and pane metadata outside both the state machine and model context. Do not copy OMP or Herdr transcripts, counters, paths or environment values into a product response, log or state file. ADR-005's optional client boundary does not grant execution or process authority.
- Reopen only via approved refinement with a reproducible unmet operator workflow, exact-build open-source provenance, trusted feature/worktree/run correlation, stable identity and bounded reconnect proof. A read-only need cannot justify controls; any control must independently prove necessity and verified stop against an inert child. Herdr CLI license/source binding for the observed binary remains unverified; the audited OMP pin is separately bound to MIT source in V4-02.

## Planning-Time Verification

- Installed tuple and existing server's sanitized response shape are verified in Phase 1. Phase 2 records 13 bounded fake CLI observations with unchanged native reads and independent idle cancellation. These are disposition checks; there is no adapter implementation to verify. No active OMP restore, Herdr reattach or process teardown was tested.
- At `cdb5a85`, **182 native offline tests passed with zero failures or skips** in 55.05 seconds in a cleared, read-only checkout with private network/PID namespaces. This covers the scoped native service, MCP cancellation/reconnect, the committed recovery case and V2 dependency gates. Separately, V4-04 records **418 passing tests** on its candidate before landing in `bef10dd`, including a private-namespace rerun. The V4-05 receipt does not cover the V4-04 delta; the refinement inspected the commit without rerunning either lane.
- Real benchmark and interactive smoke: **NOT EVALUATED**. No LLM prompt, paid provider call or new runtime token use. Model token estimates and local wire evidence are not measured cost or savings.
- External-release certification: out of scope. Existing formal V2 release tooling stays unchanged; internal audit evidence cannot be applied as independent certification.

## Phase Index

1. [Phase 1: Audit the installed surface and existing overlap](phase-01-installed-surface.md) — Task 1
2. [Phase 2: Verify the read-only boundary and retain the NO-GO](phase-02-bridge-disposition.md) — Task 2

## Cross-Phase Dependencies

- Task 2 depends on Task 1 for the exact observed version tuple and the distinction between schema, live shape and unexercised behavior.
- Task 2 relies on the V4-02/03 dispositions and the V4-04 human-control disposition. The V4-04 candidate receipt and landing commit are tracked separately from the V4-05 audit.

## Tasks

### Phase 1: Installed surface

- [x] Task 1: Bind the installed Herdr surface ([details](phase-01-installed-surface.md#task-1-bind-the-installed-herdr-surface))

### Phase 2: Disposition

- [x] Task 2: Verify and retain the runtime no-go ([details](phase-02-bridge-disposition.md#task-2-verify-and-retain-the-runtime-no-go)) (depends on 1)

## Definition of Done

- V4-05 preserves its stable ID, pinned evidence, scoped manual alternative, offline outcomes and explicit runtime NO-GO. Any unevaluated scenario remains labeled.
- No product implementation, branch, prior-plan changes, package installation, config mutation or governance edits. Native defaults, gates, ledger and formal release tooling are preserved.
