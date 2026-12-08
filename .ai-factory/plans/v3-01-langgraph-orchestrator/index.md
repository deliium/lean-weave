<!-- aif:plan-mode:ultra -->
# Provisional Plan: LangGraph Feature Development Orchestrator

Plan ID: `v3-01-langgraph-orchestrator`  
Mode: ultra  
Branch: none created (plan-only changes on `main`)  
Original creation date: 2026-11-20  
Status: **deferred — not implementation-ready**  
Conversion: format-only draft based on the original full plan; no implementation or ADR amendment approved

## Original Request

ADR-002 should remain authoritative for MVP 1.

Update v1-06-orchestrator to implement the lightweight orchestration approach defined in ADR-002 rather than introducing LangGraph prematurely.

Preserve the existing FeatureState, LLMProvider, ContextProvider, CodeExecutor, and VerificationRunner interfaces so that LangGraph can be introduced later without rewriting the core pipeline.

Move LangGraph-specific requirements, including StateGraph, interrupt handling, and LangGraph checkpointing, to a separate post-MVP plan provisionally named v3-01-langgraph-orchestrator.

Do not silently supersede ADR-002. If LangGraph is considered necessary for MVP 1, first propose an explicit ADR amendment explaining the technical justification, implementation cost, and alternatives.

Priority: Approved ADRs and RULES.md take precedence over previously generated implementation plans.

## Settings

- Testing: yes; offline by default.
- Logging: verbose; **metadata only**, never prompts, credentials, or resume payloads.
- Docs: yes; mandatory `/aif-docs` checkpoint **only if implementation is subsequently approved**.
- Dependencies: completed `v1-06-orchestrator`, validated MVP baseline, and approved ADR amendment or successor **before runtime implementation**.
- Git branches: none created by this plan conversion; do not create a worktree for conversion.
- No paid API calls as part of planning or architecture assessment.

## Roadmap Linkage

Milestone: "Optional LangGraph revisit"  
Rationale: Evaluate LangGraph only when measured branching or human-approval requirements justify replacing or supplementing the minimal driver.

This is **not a prerequisite** for `v3-02-integration-api`, `v3-03-mcp-server`, or other V3 client integrations. `v4-06-orchestration-evaluation`, if adopted, should reuse the same ADR decision record instead of producing a second conflicting approval process.

## Requirements Reconciliation

Authority: [ADR-002](../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md) and [RULES.md](../../RULES.md) remain authoritative; [ADR-004](../../adr/ADR-004-context-isolation-and-state.md) governs persistence and stage isolation. Original LangGraph spike evidence is **not** adoption approval. Existing `FeatureState`, `LLMProvider`, `ContextProvider`, `CodeExecutor`, and `VerificationRunner` contracts stay unchanged wherever possible.

| Decision / state | Required behavior | Evidence |
|---|---|---|
| No approved amendment or no demonstrated need | Keep production Python state machine and dependency policy unchanged; do **not** implement phases 2–4 | Accepted ADRs, tests, evidence of actual workflow needs |
| Approved opt-in graph driver | Thin `StateGraph` driver delegates through behavior-preserving stage collaborators or the public lifecycle; strict `workflow.driver` defaults to `minimal`; same budgets, approvals, results | Parity matrix, session/CLI selection tests, and explicit ADR approval |
| Approved interrupt and resume | Interrupt at safe boundaries only; derive thread identity from `workspace_identity` + `feature_id`; validate `pinned_head`, `authority_digest`, approvals, and budgets; contain the SQLite saver under the state directory | In-memory interrupt, fresh-process SQLite, identity and containment tests |
| Default install and default execution | No LangGraph dependency or import unless explicitly selected; the optional extra remains optional | Dependency-policy test, `sys.modules` import test, lockfile review |
| Uncertain checkpoint/node restart | Reconcile with authoritative `FeatureState`; fail closed on uncertain edits | Crash/duplicate-effect injection tests |

## Phase Index

| Task | Phase | Status | Prerequisite |
|---|---|---|---|
| 1 | [Adoption decision and ADR proposal](phase-01-adoption-decision.md) | Deferred | A concrete documented need to revisit ADR-002 |
| 2 | [Optional StateGraph adapter](phase-02-opt-in-stategraph-adapter.md) | Blocked | Task 1 approved via ADR amendment/successor |
| 3 | [Interrupt/resume and checkpoints](phase-03-interrupt-resume-checkpoints.md) | Blocked | Task 2 and explicit storage/identity approval |
| 4 | [Parity, rollback, documentation](phase-04-parity-rollout.md) | Blocked | Tasks 2–3 approved and implemented |

## Tasks

- [ ] Task 1: Prepare a go/no-go ADR proposal comparing the current minimal orchestrator against an opt-in LangGraph adapter. **Stop after proposal until the owner explicitly approves an ADR amendment/successor.**
- [ ] Task 2: Implement a thin opt-in `StateGraph` driver with a strict `workflow.driver` selection seam and session/protocol compatibility, **only after Task 1 approval**.
- [ ] Task 3: Add LangGraph interrupt and checkpoint support behind the existing resume interface, binding identity from `workspace_identity`/`feature_id`/`pinned_head`/`authority_digest`, **only after Tasks 1–2 approval**.
- [ ] Task 4: Prove parity across the full workflow and session surface, verify safe rollback, and document the optional rollout, **only after Tasks 1–3 approval**.

Task checkboxes above are the **only** progress ledger. No task was performed by this format conversion.

## Decision Gate (Mandatory)

1. Keep `v3-01` **deferred** while no concrete, measured reason exists to depart from ADR-002.
2. Task 1 may begin only as an explicitly requested architecture evaluation. It creates a **proposal**, not a decision. If a V4 evaluation actually exists and has produced an approved result, reuse it; otherwise record `INSUFFICIENT_EVIDENCE` instead of citing a speculative evaluation.
3. Tasks 2–4 must **not** start without explicit approval of the ADR change. Do not infer authorization from the existence of this plan, a checked Task 1, or an `ultra` marker.
4. Retain the minimal Python driver as the default, with no mandatory graph runtime import.
5. Do not run `/aif-implement` on this bundle in the current deferred state.

## Proposed Commit Plan

No commits from conversion are part of runtime implementation. If later authorized: commit the accepted ADR separately; then isolate optional adapter and interrupt/checkpointer changes; finish with parity tests and the mandatory documentation checkpoint. Do not merge or publish automatically.

## Definition of Done

**Plan formatting:** valid marked `index.md` and four linked phase files, intact original intent, 4 unchecked tasks, unchanged status/ID, no runtime changes.  
**Implementation (conditional):** explicit approved ADR; strict opt-in driver selection with the minimal driver still the default; full parity across workflow, session, cancellation, review-gate, `run_simple`, result, archival, and V2 context-lifecycle paths; safe checkpoint and restart behavior with contained SQLite storage; no leaked graph abstractions or metadata; optional dependencies only; default CLI import remains graph-free; documented rollback; passing offline tests.
