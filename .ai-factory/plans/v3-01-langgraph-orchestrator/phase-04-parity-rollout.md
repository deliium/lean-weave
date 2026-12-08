# Phase 04 — Behavioral Parity, Rollback and Documentation

**Parent:** [index.md](index.md) · **Task 4** · **Status: blocked pending approved Tasks 1–3**

## Objective

Prove that the optional graph adapter preserves the existing MVP workflow contract, including safe rollback to the minimal driver, and document the approved optional feature.

## Hard Gate

Do not start without an approved ADR and successful Tasks 2–3. The current baseline remains the Python state machine.

## Evidence / Existing Surfaces

- V1 deterministic `MockLLMProvider` scenario matrix and the copied real-module fixture in `tests/workflow/`.
- Existing crash injection, authorization, approval, cancellation, budget, archival, and context-lifecycle tests.
- `tests/workflow/test_orchestrator.py` (including `run_simple`, `result`, review gate, cancellation, dead-plan/dead-edit, and budget cases).
- `tests/workflow/test_session.py` (start/resume/status/result and archived terminal state).
- `tests/workflow/test_context_lifecycle.py` and `tests/workflow/test_context_expansion.py` (V2 `context.workflow_mode`).
- `tests/test_dependency_policy.py` and `tests/cli/test_feature_e2e.py::test_both_entrypoints_and_no_langgraph_runtime_dependency`.
- `tests/spikes/test_langgraph_probe.py` as spike evidence only, never as production parity proof.
- `docs/architecture.md`, `docs/getting-started.md`, `docs/cli.md`, and `docs/worktree-workflow.md` (verify paths).
- Actual public driver-selection seam and config defaults.

## Ordered Work

1. Run equivalent test vectors through the minimal and optional graph drivers: plan, implement, verify, retry, refusal, terminal results, interrupted resumption, review-gate approval, cancellation, `run_simple` bypass, and `result()`/`project_result`.
2. Include session-level vectors through `FeatureSession.start`, `resume`, `status`, and `result`, including archived terminal state and V2 `context.workflow_mode`.
3. Test workspace and checkpoint isolation, stale identity (`pinned_head`/`authority_digest`/workspace), duplicate-effect prevention, and bounded retries/budgets.
4. Verify rollback to the minimal driver **only from safe, explicitly reconciled boundaries**; no unsafe cross-driver checkpoint interpretation.
5. Confirm optional extras remain optional, no graph types leak into shared APIs, and the default installation remains graph-free. Assert that a default CLI import leaves no `langgraph` module in `sys.modules`.
6. Verify logs include transition/checkpoint metadata only and do not contain LLM messages, prompts, credentials, or resume payloads.
7. Run the mandatory `/aif-docs` checkpoint **only after** approved implementation and testing. Update `docs/architecture.md` and `docs/getting-started.md` with opt-in, compatibility, rollback, and checkpoint retention; update `docs/cli.md` for the new `workflow.driver` key; add a note to `docs/worktree-workflow.md` if session behavior changes. Treat `docs/plan-history/v3-01-langgraph-orchestrator-full.md` as read-only archived history.
8. Produce an evidence-based recommendation whether to expose the adapter for personal use. Do not change the default automatically.

## Tests / Verification

Run the full relevant offline suite plus graph-specific parity and crash cases. Report actual test counts and any skipped nodes; do not claim parity solely from matching happy paths. Explicitly cover the existing review-gate, cancellation, `run_simple`, `result`, archival, and V2 context-lifecycle paths.

## Risks

Unsafe replay, hidden dependency drift, checkpoint divergence, incomplete rollback, or test matrix mismatches. On any unresolved risk, keep the adapter disabled and preserve the current minimal driver.

## Acceptance Criteria

Demonstrated parity across the full existing workflow and session surface, safe optional rollout and rollback, complete documentation, preserved accepted ADR constraints, and zero unapproved default behavior changes.
