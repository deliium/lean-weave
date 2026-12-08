# Phase 01 — LangGraph Adoption Decision (Go / No-Go)

**Parent:** [index.md](index.md) · **Task 1** · **Status: deferred; architecture-only**

## Objective

Produce an evidence-based ADR proposal, without implementing LangGraph or changing accepted ADR-002. Explicitly compare a minimal deterministic Python driver (plus a native approval boundary) with a thin optional LangGraph adapter.

## Existing Evidence to Inspect

- `.ai-factory/adr/ADR-002-orchestrator-langgraph-vs-minimal.md`
- `.ai-factory/adr/ADR-004-context-isolation-and-state.md`
- `.ai-factory/RULES.md`
- `.ai-factory/references/v1-01-langgraph-validation.md` (spike evidence, not approval)
- `spikes/langgraph_probe/probe.py` (if present)
- `src/lean_weave/workflow/orchestrator.py` and its actual stage handlers
- `src/lean_weave/workflow/state.py`, `src/lean_weave/workflow/session.py`
- `tests/workflow/` and documented recovery/approval scenarios
- Any V4 orchestration evaluation that actually exists in the repository; reuse its verified decision evidence instead of duplicating the approval workflow. If none exists, record `INSUFFICIENT_EVIDENCE` rather than citing a speculative evaluation.

Verify exact paths and API names against the actual checkout before making claims.

## Ordered Work

1. Inventory the existing state machine: actual branch count, retry transitions, approval decisions, interruption boundaries, and recovery requirements. Search for an existing V4 orchestration evaluation; if it is absent, state that evidence is unavailable and do not invent it.
2. Identify unmet requirements that cannot be satisfied with small localized changes; distinguish concrete failures from speculative capability wishes.
3. Compare four options: (A) retain minimal driver, (B) small extensions, (C) optional LangGraph adapter, (D) full migration.
4. Assess technical justification, dependency/install cost, state migration and replay risk, test/maintenance overhead, operator burden, token impact, and rollback.
5. Define measurable adoption criteria, test scenarios, and a decision matrix.
6. Write an **unapproved ADR proposal** and concise go/no-go recommendation for owner review; preserve existing accepted ADR contents.
7. Stop: do not start Task 2, introduce dependencies, or change runtime code without the owner's explicit approval.

## Data and Interfaces

No application API changes. Proposed ADR may reference existing `FeatureState`, `StateStore`, `WorkflowOrchestrator`, and stage handler contracts, but may not redefine them silently.

## Failure Handling and Logging

Missing evidence yields `INSUFFICIENT_EVIDENCE`, not adoption by default. Log only the chosen options, evidence references, and decision state, never source prompts or secrets.

## Tests / Verification

- Confirm zero runtime/dependency diffs resulting from the proposal.
- Confirm ADR-002 still has `accepted` status and v3-01 remains `deferred` unless explicitly amended.
- Cross-check every asserted requirement with test or code evidence.

## Acceptance Criteria

A traceable go/no-go proposal exists; costs, alternatives, gate conditions, and reversal plan are explicit; **no automatic implementation** occurs.
