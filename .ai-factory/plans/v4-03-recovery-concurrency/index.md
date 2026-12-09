<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Cross-Backend Recovery, Ownership and Concurrency

Mode: ultra  
Plan ID: `v4-03-recovery-concurrency`  
Branch: `main` (existing; select the bundle explicitly by path)  
Created: 2026-12-09  
Audited HEAD: `f80ad2ac988b5de55ac76a3d21aaffb318ac5ab5`  
Status: **Stage complete: native post-edit acknowledgement fix implemented and verified; external recovery remains NO-GO.**

## Capability Inventory and Overlap

Paths in this table are relative to `src/lean_weave/` unless stated otherwise.

| Capability | Status | Current evidence and authority |
|---|---|---|
| Native lifecycle and checkpoint restart | Implemented / reuse | `workflow/{orchestrator,session,state,lifecycle}.py`, `schemas/models.py`, `contracts/state_store.py`; ADR-001/002/004. Known continuation can resume; unresolved effects block. No exactly-once promise for an operation whose outcome is unknowable. |
| Managed worktree, scoped keys, concurrent ownership | Implemented / reuse with limits | `worktree/{manager,registry,git}.py`, `integration/service.py`, `workflow/session.py`; separate allocation and run leases, scoped route/digest replay, approved checkout. Orphaned Git provisioning/removal and unreadable-route adoption are unresolved edge cases; no policy allows a second writer. |
| V3 cancellation, review and reconnect | Implemented / **ALREADY COVERED** | `integration/{service,contracts}.py`, `adapters/mcp/{tools,stdio,approval}.py`; ADR-005. Scoped MCP/CLI restart and human review use native state; durable intent is distinct from terminal cancellation and from disconnect. No external process termination API. |
| Native post-edit confirmation failure | Missing / narrow **GO** | `workflow/orchestrator.py::_clear_effect` mutates guards before save; `workflow/tools.py::_apply_patch` returns ordinary `committed` if its callback fails. Real fixture edit followed by extra dispatch reproduced on HEAD. `workflow/tool_loop.py` already knows how to stop on unconfirmed edits. |
| Budgets and context | Implemented / reuse | `workflow/{budget,context_lifecycle}.py`, `providers/deepseek.py`, `metrics/jsonl.py`, `app.py`, `config/models.py`, `context/{packer,packing_gateway}.py`; ADR-003/004. V1 default/fallback, V2 index/map/retrieval/packer/cache and dependency coverage opt-in; preserve anchor/source proofs. |
| Durable external ownership, session reattach, event cursor and termination proof | Missing / conditional / **NO-GO** | Committed `docs/v4-execution-contracts.md` §§3–5 and V4-02 report. Current pinned receipts prove idle OMP control and Herdr supervision observations, not active resume, exclusive mediation, stable delivery cursor or trusted teardown. No actual adapter exists to recover. |
| Store expansion and executor substitutions | Out of scope on this evidence | No SQLite/job store, duplicate session manager, worker, coding agent, LangGraph, hosted service or mandatory proprietary integration. ADR-002 and deferred `v3-01-langgraph-orchestrator` stand. External release certification is not a prerequisite. |

**Stage disposition:** **NO-GO** for implementing external cross-backend recovery; preserve [the design and reopening gates](phase-02-reconciliation-contract.md) as the ordered V4-03 stage report. Native restart and client reconnect are **ALREADY COVERED** within the audited bounds. **GO proposed only for the independently reproduced native acknowledgement gap**, subject to implementation approval. V4-01's committed audit and V4-02's final NO-GO are resolved prerequisites for the disposition, not adapter approval.

## Original Request
Plan ID: v4-03-recovery-concurrency
Plan Title: Cross-Backend Recovery, Ownership and Concurrency
Milestone: V4 — Agent Execution Interoperability
Dependencies: v4-01-execution-contracts; v4-02-omp-backend-adapter disposition (GO / NO-GO / ALREADY COVERED)

## Goal

Preserve authoritative Lean Weave feature state while external agent sessions, process restarts and worktrees recover independently.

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

1. Audit V1 state checkpoints, V3 cancellation, per-worktree leases and idempotency before adding anything.
2. Define durable mapping of Feature ID, worktree identity, external agent run/session ID, event cursor and process owner; no duplicate effect on restart.
3. Prohibit ambiguous replay of edits, approvals and provider calls. Track cancellation request separately from confirmed termination.
4. If OMP or Herdr already restores sessions, reconcile their IDs and timestamps rather than duplicating recovery.
5. Prevent concurrent feature runs from editing the same managed worktree unless an explicitly verified safe policy allows it.
6. Only introduce SQLite or a new job store when the smallest existing StateStore extension cannot meet validated requirements.

## Verification and acceptance

- Fault injection at spawn, event delivery, edit, verification, cancel and resume boundaries.
- Prove no duplicate side effects, no lost budget accounting, isolation between repositories/features and deterministic blocked states.
- Old CLI/MCP state survives restart; signed external release evidence is not a prerequisite for internal tests.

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
- Docs: yes (the linked phases preserve the NO-GO; the native patch has a scoped `/aif-docs` checkpoint in Phase 4)
- Offline, using preinstalled tools only. No branch, code, governance, vendor state, config or commit changes in planning.

## Roadmap Linkage

Milestone: "V4 — Agent Execution Interoperability"  
Rationale: Owner-specified, plan-local linkage; `.ai-factory/ROADMAP.md` at audited HEAD has no V4 row.

## Requirements Reconciliation

Authority: the Original Request sets scope; `.ai-factory/RULES.md` and accepted ADRs constrain activation; executable HEAD and scoped tests establish behavior. The completed V3 plans provide acceptance history, subject to `docs/v3-readiness.md` recording Air UI as unverified. Committed V4-01 and V4-02 settle the absent external activation contract.

| Supported combination or decision | Sources | Expected evidence |
|---|---|---|
| Native CLI or scoped service/MCP; V1 default or explicit V2 | ADR-002/003/004/005; `src/lean_weave/workflow/session.py`; `src/lean_weave/config/models.py` | Existing persisted native state and keyed replays reload without a fresh dispatch; matched `multi_file_feature`/`verify_then_repair` source and result checks; V2 dependency and anchor negatives pass. |
| Existing route, exact key/digest vs changed digest, different checkout or active owner | `src/lean_weave/integration/service.py`, `src/lean_weave/worktree/{manager,registry}.py` | Same key/digest yields the existing route/lookup; changed digest conflicts; unproven targets refuse. Active effects are serialized on the feature lease; public caller cannot nominate a target to share. |
| Bound accepted approval, active cooperative cancel, disconnected client, uncertain nonterminal checkpoint | `docs/integration-api.md`, `src/lean_weave/workflow/{session,lifecycle}.py`, ADR-005 | Replay refuses consumed approval, disconnect leaves no marker, active explicit cancel persists intent, and unsafe idle settlement preserves uncertainty. |
| Confirmed patch vs edit committed with failed checkpoint callback or failed V2 callback; successful verification vs failed outcome publication | Phase 1 repro, `src/lean_weave/workflow/{tools,tool_loop,orchestrator,context_lifecycle}.py` | Stop at first lost acknowledgement or failed post-confirmation callback; preserve exact pending/applied IDs, previous applied evidence and spent rounds. No next tool/send/check or V2 fallback on ambiguity. Phase 3 covers checkpoint failures; Phase 4 checks public projections and the real journal under scripted transport. |
| Open native attempt vs reported vendor aggregate | `src/lean_weave/metrics/jsonl.py`, `src/lean_weave/workflow/budget.py`, V4-01 §§4–5 | Existing gateway reserves before transport and conservatively charges unresolved attempts; no implied refund, separate units, no external spending claims or new journal. |
| Vendor absent, present, or restored independently | V4-02 final decision, V4-01 audited OMP/Herdr versions, Phase 2 | No detection/spawn on native path. Future observations require exact generation, run/session, owner and checkout correlation. A bounded cursor proves only the retained event identity; older effect-bearing events require trusted evidence and never redispatch. No external runtime tests claimed. |

## Architecture and Decisions

- `FeatureSession`, the minimal orchestrator and existing checkpoint are the only feature authority. Worktree routing and the provider gateway journal keep their existing narrower roles. Review must remain trusted human approval. No speculative fallback after a possibly applied effect.
- Reuse the existing pending/applied guard and unconfirmed stop. Advance neither workflow progress nor approval or budget authority based on a restored vendor session.
- An approved future backend would need at most a versioned active correlation in the existing private checkpoint, live ownership evidence and stable event identity. Before reopening, prove mediation, active teardown and delivery proofs from the V4-02 report and Phase 4. New SQLite/job storage needs a demonstrated failure of that smaller design and a fresh decision.
- The partial Git add/remove and adoption edge cases in Phase 1 are not automatic recovery features. Scope changes there require a separate reproduced operator need and a positive ownership/termination policy. No names, timestamps, missing PID, open lease or route phase can prove ownership alone.

## Planning-Time Verification

- At audited HEAD, the isolated, read-only Phase 1 lane produced **315 passed, zero skips, five known V1 source-coverage warnings**, in 120.84 seconds. It exercises checked-in V1/V2/V3 compatibility and guarded recovery, not exhaustive process-crash proof.
- A separate inline offline fault probe took a real approved fixture patch, injected the first confirmation-save failure before replacement, and observed `marker_clear_failed`, an additional scripted provider round and a verification run leading to `done`. The original pending guard was on disk at injection. Phase 3 regression/fix and Phase 4 verification are **pending**.
- Vendor digests were matched to committed pinned receipts. No active vendor reattach, teardown or provider dispatch was exercised. Real benchmark and paid cost effects are **NOT EVALUATED**. External-release certification is **out of scope**; formal V2 release tooling is unchanged.

## Implementation Verification

- Native fix: committed-patch guard promotion is save-first in `_clear_effect`; a failed post-commit callback returns the existing `committed_unconfirmed` result, the tool loop stops, and the surviving pending or applied guard keeps its original operation ID.
- Regression coverage: full-driver confirmation faults before/after replacement (writable interruption and persistent save failure), a two-edit batch with distinct applied/pending guards, a verification-result save fault, and a CLI-to-service V1/V2 recovery case.
- Bounded offline receipt at audited HEAD `f80ad2a` plus the working change: **350 passed, zero skips, five known V1 source-coverage warnings**, 126.62 seconds in a private Bubblewrap namespace (`--unshare-net --unshare-pid --die-with-parent --clearenv`). Journal evidence was two attempts with no unresolved charge; CLI and service resume dispatched no provider or check.
- External cross-backend recovery was not implemented or exercised. The V4-02 NO-GO, Phase 2 paper contract and the reopening gates remain authoritative. Real benchmark cost and external-release certification remain **NOT EVALUATED** / out of scope.

## Phase Index

1. [Phase 1: Audit native recovery and ownership](phase-01-native-authority-audit.md) — Task 1
2. [Phase 2: Specify recovery authority without adding a backend](phase-02-reconciliation-contract.md) — Task 2
3. [Phase 3: Stop when patch confirmation is uncertain](phase-03-stop-after-unconfirmed-edit.md) — Task 3
4. [Phase 4: Verify native fault boundaries and retain the external NO-GO](phase-04-fault-and-compatibility-gates.md) — Task 4

## Cross-Phase Dependencies

- Task 2 depends on Task 1 to ground all proposed reuse and on the recorded V4-01 and V4-02 dispositions.
- Task 3 depends on Tasks 1 and 2 for the native reproducer and to prevent scope expansion; implementation needs approval.
- Task 4 depends on Tasks 1–3 for the compatibility baseline, gap-only mapping and fix.

## Tasks

### Phase 1: Native authority

- [x] Task 1: Audit and reproduce native recovery behavior ([details](phase-01-native-authority-audit.md#task-1-audit-and-reproduce-native-recovery-behavior))

### Phase 2: Recovery contract

- [x] Task 2: Define a gap-only recovery mapping ([details](phase-02-reconciliation-contract.md#task-2-define-a-gap-only-recovery-mapping)) (depends on 1)

### Phase 3: Native recovery fix

- [x] Task 3: Preserve the original guard and stop after confirmation failure ([details](phase-03-stop-after-unconfirmed-edit.md#task-3-preserve-the-original-guard-and-stop-after-confirmation-failure)) (depends on 1, 2)

### Phase 4: Verification

- [x] Task 4: Run native fault and compatibility gates ([details](phase-04-fault-and-compatibility-gates.md#task-4-run-native-fault-and-compatibility-gates)) (depends on 1, 2, 3)

## Definition of Done

- The external **NO-GO** and the conditional recovery contract are durable in this bundle; no fabricated adapter work or pending vendor implementation.
- After separate approval, the native fix and offline fault matrix demonstrate deterministic stop, no second dispatch, approval replay or lost known accounting, and compatible CLI/MCP restart and V2 source proofs. Known gaps and untested boundaries remain explicit.
- Scope is limited to the paths in the phases. Plan integrity, product regression verification, real benchmark results and external certification are distinct.
