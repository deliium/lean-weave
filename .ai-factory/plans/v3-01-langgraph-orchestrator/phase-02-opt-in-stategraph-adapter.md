# Phase 02 — Optional StateGraph Driver

**Parent:** [index.md](index.md) · **Task 2** · **Status: blocked until approved ADR change**

## Objective

Implement a thin opt-in LangGraph driver that delegates to the existing Lean Weave workflow behavior and preserves public contracts, budgets, safety, and default behavior.

## Hard Gate

Do not execute this phase unless Task 1 produced a proposal **and** an explicit owner-approved ADR amendment or successor authorizes the adapter. If the gate is missing, return `BLOCKED_ADR_APPROVAL` and make no edits.

## Existing Evidence / Files to Inspect

- Existing orchestrator, state, result, provider, tool and verification interfaces.
- `src/lean_weave/workflow/orchestrator.py` — current `MinimalWorkflowOrchestrator`, including private `_plan_stage`, `_implement_stage`, `_verify_stage`, `_retry_stage`, `_drive`, and public `run_feature`, `run_simple`, `resume`, `result`.
- `src/lean_weave/workflow/session.py` — `FeatureSession` constructs `AppContext` without orchestrator injection, calls `create_orchestrator`, asserts `isinstance(orchestrator, MinimalWorkflowOrchestrator)`, and calls `orchestrator.result(...)`.
- `src/lean_weave/app.py` — `create_orchestrator` and the existing `AppContext.orchestrator` injection override.
- `src/lean_weave/contracts/workflow_orchestrator.py` — current protocol exposes only `run_feature` and `resume`.
- `src/lean_weave/config/models.py` — `WorkflowConfig` inherits strict `extra="forbid"`; there is currently no driver-selection key.
- `src/lean_weave/workflow/{stages,state}.py`, `src/lean_weave/schemas/models.py`, `src/lean_weave/contracts/`.
- `pyproject.toml`, `uv.lock`, `tests/test_dependency_policy.py`, `tests/cli/test_feature_e2e.py` (the no-LangGraph runtime dependency test).
- `tests/workflow/test_orchestrator.py`, `tests/workflow/test_session.py`, `tests/test_app_context.py`.
- Approved ADR and exact installed LangGraph APIs. Avoid relying on old spike APIs alone.

## Proposed Files to Change (Conditional)

- Add `src/lean_weave/workflow/langgraph_adapter.py`.
- Modify `src/lean_weave/config/models.py` for a strict opt-in `workflow.driver` key with default `minimal`.
- Modify the minimum selection seam in `src/lean_weave/app.py` and/or `src/lean_weave/workflow/session.py`.
- Modify `src/lean_weave/contracts/workflow_orchestrator.py` only if the adapter implements the protocol rather than subclassing the minimal driver.
- Add optional dependency extras to `pyproject.toml` and `uv.lock` *only if approved*; name the production extra explicitly instead of relying on the spike group by accident.
- Add `tests/workflow/test_langgraph_adapter.py` and update aligned existing test modules.
- Update `docs/cli.md` for the new configuration key.

## Ordered Work

1. Decide and document the adapter shape. Either subclass `MinimalWorkflowOrchestrator` (which already supplies `run_simple` and `result`) or implement `WorkflowOrchestrator` directly after adding `result()` to the protocol. If the protocol path is chosen, replace the concrete `isinstance` assertions in `session.py` with a capability check and load the result through `project_result` or an adapter `result()`.
2. Add a strict opt-in selection key (`workflow.driver: Literal["minimal", "langgraph"] = "minimal"`) with deterministic validation and a typed error when the graph extra is unavailable. Thread it through `create_orchestrator` and `FeatureSession.start`/`resume`. Keep `AppContext.orchestrator` injection as the highest-priority override.
3. Define a graph-local routing state containing feature identity, workspace identity, pinned head, authority digest, and bounded routing labels **only**; never full model messages, prompts, raw tool buffers, or secrets.
4. Wire explicit prepare, plan, validate, implement, verify, diagnose/retry, and finalize nodes. The current stage logic is private and coupled to the orchestrator instance; either extract behavior-preserving stage collaborators under existing tests, or wrap the public lifecycle. Do not create a second transition authority and do not duplicate retry/budget policy.
5. Preserve existing deterministic transition, approval, cancellation, and retry/budget policy rather than defining a parallel engine.
6. Map results, denials, approvals, cancellations, and failures to existing typed workflow results, including `project_result`.
7. Ensure the default install and default execution never import LangGraph. Import the adapter only on explicit selection and keep graph types out of shared contracts.
8. Test parity against the existing `MockLLMProvider` matrix, the copied real-module fixture, and the session/CLI selection paths.

## Error Handling and Logging

Use existing typed errors for invalid state, disallowed effects, missing optional dependencies, budget exhaustion, and failed checks. Log route labels, feature/workspace identity, pinned head, authority digest, and sanitized statuses only; never prompts, tool buffers, resume payloads, or secrets.

## Tests / Verification

- Selection: default is `minimal`; explicit `langgraph` selects the adapter; unknown values are rejected; selecting the adapter without the optional extra raises a typed dependency error.
- Session/CLI: both drivers work through `FeatureSession.start` and `resume`; the default path remains unchanged when the graph package is unavailable.
- Exact feature-stage parity for accepted, refused, retried, cancelled, and review-gated workflows.
- Graph extra absent from the default dependency set; default driver works with the graph package unavailable.
- A default CLI import leaves no `langgraph` module in `sys.modules`.
- No graph types leak through shared contracts.
- Budget and authorization denials unchanged.

## Risks

Duplicated transition authority, accidental eager imports, extra persistence of messages, non-deterministic edge behavior, and replay of side effects. Any unresolved risk blocks promotion.

## Acceptance Criteria

Optional driver is selectable through an explicit, validated configuration or injection; the minimal driver remains the default; session and CLI paths support both; equivalent deterministic behavior and policy; no default-runtime graph dependency or import; no new user-visible API breakage.
