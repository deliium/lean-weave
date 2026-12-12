# Phase 3: Native delivery

Plan: [index.md](index.md)
Tasks: 3
Depends on: Tasks 1–2, a verified Phase 2 local contract, and Task 1 evidence that the caller needs a change to actual native delivery.

## Objective

Deliver the compiler output through the opt-in native workflow at the actual request boundary, without appending duplicate instructions or altering existing V1, V2, review, spend, or effect authority.

## Current-Code Evidence

| Path | Symbols | Why it matters |
|---|---|---|
| `src/lean_weave/app.py`, `src/lean_weave/config/models.py` | `create_orchestrator`, `ContextConfig.workflow_mode` | Existing lazy V2 opt-in uses trusted approval and respects injected providers/lifecycles. |
| `src/lean_weave/workflow/context_lifecycle.py`, `src/lean_weave/workflow/tool_loop.py` | `prepare_plan`, `prepare_tool_stage`, `_round`, `_read`; round builder before budget admission | The first real tool-stage send also calls the round builder with empty replay. Merely replacing `PreparedToolStage.request` would miss the normal entry point. |
| `src/lean_weave/workflow/session.py`, `src/lean_weave/workflow/orchestrator.py` | `_authority_digest`, `resume`, `_verify_stage`, `_run_tool_stage` | Existing checkpoint, review, re-entry, and deterministic verification own execution. |
| `src/lean_weave/schemas/models.py`, `src/lean_weave/workflow/planning.py` | `FeaturePlan`, `ImplementationTask`, `VerificationResult`, `plan_output_contract`, `parse_plan_response` | No dedicated durable task acceptance field exists. Use existing authoritative text losslessly; don't guess criteria from prose. |
| `src/lean_weave/context/packing_gateway.py`, `src/lean_weave/providers/deepseek.py` | `prepare_packed_request`, guarded wire validation | Existing payload guard protects the measured request without touching transport or spend logic. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `src/lean_weave/config/models.py`, `src/lean_weave/app.py` | Modify | Add explicit `context.stage_packages: false` opt-in, valid only with strict `v2` plus `dependency_coverage.enabled`; fail configuration/admission if selected without the approved native V2 seam. |
| `src/lean_weave/workflow/context_lifecycle.py` | Modify | Construct specs beside existing projections; call the compiler and deliver the checked pack through the V2 attempt path. Bind opt-in version to `context_authority_material`. |
| `src/lean_weave/workflow/orchestrator.py` | Modify | Invoke the enabled PLAN delivery check in the actual round builder; tell the opt-in context adapter the single confirmed patch path and post-edit raw revision from the executor result. |
| `tests/workflow/test_context_lifecycle.py`, `tests/workflow/test_context_expansion.py`, `tests/test_app_context.py` | Modify | Native first/later send, refused/disabled configurations, authority and compatibility regression cases. |

## Task 3: Deliver through the native guarded request path

### Intent

Make the package the actual source of delivered initial context where native stages use a model. Keep the compiler independent of process, tool, approval, and checkpoint authority.

### Implementation Steps

1. Default the flag off. Validate strict `v2` plus dependency coverage in `ContextConfig`; in `create_orchestrator`, reject absent approval or an injected orchestrator/context provider/lifecycle that bypasses the selected adapter, before the early injected-orchestrator return or provider construction. Pass the existing authoritative `check_ids` into the enabled adapter; absent trustworthy check IDs are an admission refusal rather than an inferred registry selection. Off preserves injected behavior. Add the enabled/versioned marker only to V2 `context_authority_material` when enabled so existing authority digests remain compatible. Resume under a different binding follows existing drift/refusal; don't migrate or edit in-flight state.
2. In `prepare_plan`, validate the exact approved path list using the complete repository inventory and `Workspace.metadata_decision`, without calling `_resolve_scope` or opening source bodies. A successful `metadata_decision` alone does not prove existence; require each name to be present in the inventory and pass the no-follow name/ignore checks. Refuse stale, newly denied or indeterminate approved names rather than silently dropping them or including new names. Include `plan_output_contract(paths)` once and `FeatureState.request` once, with registered instructions in the system role and the existing JSON envelope. Add an optional delivery callback to internal `PreparedStage`; `_plan_stage` gives it to the actual single round builder when enabled, preserving the existing callable otherwise. Repeat the metadata check and `require_current_stage_package` there before sealing the native wire.
3. In `prepare_tool_stage`, preflight the entire required target set (or exact retry subset) against frozen and current approval. Use explicitly scoped requirement rows for local callers; native `FeatureState` has no lossless criterion-to-task mapping, so retain the full original `state.request` as a mandatory feature-acceptance row for IMPLEMENT and FIX. Include active task ID, title, complete available description, exact prerequisite status, and trusted registered policy; keep existing normalized reconciliation rows as plan context, never as a replacement for original criteria (`planning._reconciliation` truncates values). Preserve recognized diagnostic attribution and selected trusted check IDs from the existing registry; don't treat arbitrary model plan settings as check approval. Explicit CONTINUE inherits its supplied scoped criteria, not a transcript or reconstructed plan summary. Identical canonical requirements from two sources appear once in the render, preserving all covered IDs in the manifest. Never parse free-form text to guess task ownership or prune it to fit. Scope expansion remains separately approved; unresolved dependencies outside the retry scope refuse.
4. In the tool path initialize `PackingSession` from the compiler composition. At the actual first `_round` with empty suffix re-prove and seal the original package; no append or rerender. For later opt-in rounds keep `required_only`, mandatory text, current-attempt replay, existing forced-root selection and limits. `_round` must compare raw revisions from the latest accepted pack, including disappearance/appearance. At HEAD the patch callback marks **all** task paths as owned and `note_patch` drops its revision argument. Preserve that legacy branch when off. When enabled, pass only the successful, confirmed `ApplyPatchSuccess.path` and `.revision` from `bound.dispatch` to the context adapter (not model arguments or the existing all-task marker). Before rebuilding require every observed changed path to match that exact expected raw revision; no failed or unconfirmed operation grants freshness. Keep pending-effect and cancellation handling unchanged. Compare the rebuilt composition's raw witness to the accepted pre-round observations, recheck HEAD and current approval, and apply the same dependency gate before the send. Rebuild editable revisions/forced refs only for the witnessed edit; never refresh another path silently. Subsequent wire requests carry the existing ephemeral replay, not a handed-off artifact.
5. Keep `context_lifecycle.py::_read`, `ContextPacker.expand`, and the existing `PackingSession` as the expansion path. With strict mode enabled, use the existing checked scan/proof for admission and check the raw witness before accepting a read, including the legacy `no_change` result. An acknowledged staged read must carry its exact root and required closure into the next guarded `_round` or refuse that send with no reservation. Enforce the same strict proof gate for forced roots and retain existing expansion limits and replay behavior. Add no second read, proof or expansion owner.
6. Map compiler refusals to the existing typed context refusal path; before a send do not book a call/charge or leave a pending patch/check. Keep model-facing native `plan`, `implement`, and `retry` stage names (`FIX` maps to `retry`). `CONTINUE` explicit packages read current approved state; native resume continues to re-enter the actual workflow stage and compile fresh context there. `VERIFY` explicit packages describe required gates locally; the existing runner still receives `FeatureState` and authoritative check IDs and does not receive a prompt. `IMPROVE` remains an explicit local stage profile: there is no new CLI verb, AI Factory session launch, or orchestrator transition. `CodeExecutor` continues to receive only bounded approved tool requests, never package text passed as command input.

### Required Interfaces and Contracts

- One compiler artifact feeds native guarded delivery. No changes to service DTOs, protocol adapter contracts, `FeatureState`, `StateStore`, provider signatures or registered check authority.
- Opt-in must be explicit and strict. Off preserves legacy V1 default, V2 opt-in and existing V1 fallback behavior. For enabled failures none of those paths is an automatic downgrade.
- Package profiles are projections of admitted inputs, not grants. Phase 2 verifies reproducibility independently of native replay.

### Requirement Evidence

- Original Request items 4–5; ADR-002/003/004; `RULES.md`; V3-02 and V4-01 authority boundaries. Test both actual first dispatch and later active attempt, not just package construction.

### Error Handling and Logging

- Keep existing state/refusal routes and logs; DEBUG stage, profile, counts and estimator, WARN fixed refusal category/code. No package bodies, scope paths, diagnostics text, or thought/replay output in logs.

### Tests

- `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider tests/test_app_context.py tests/workflow/test_context_lifecycle.py tests/workflow/test_context_expansion.py tests/workflow/test_orchestrator.py tests/providers/test_deepseek_packed_context.py tests/integration/test_cli_parity.py`
- At the scripted first PLAN/tool sends inspect the actual normalized envelope. Mutate PLAN metadata after preparation (remove, ignore or replace an approved path with a symlink); prove zero sends and no source-body opens. Exercise a criterion absent from generated plan/task text and a reconciliation value near its parser truncation limit; full `state.request` must survive in initial IMPLEMENT, later rounds and FIX or return a budget refusal. Check active prerequisite status, exact single rendering, Unicode/multiline input, consistent cap and no replay in the artifact. Include mixed approval, owned revision refresh versus a same-task sibling edit, raw-only edits, a further replacement of the patched file with a different revision, dependency loss, unconfirmed patch, changed resume authority and no V1 downgrade. Assert no new booking/transport on refusal and preserve existing effect bookkeeping.
- In `tests/workflow/test_context_expansion.py`, exercise an acknowledged read followed by the actual guarded send and check root and closure in that send. Repeat with a denied dependency, raw-only drift (including an already-covered read), and the existing expansion cap; assert the typed refusal at read or round admission and no send carrying incomplete or stale evidence.

### Acceptance Criteria

- Byte/hash parity at native first delivery; later guarded sends preserve required content and closure while honoring existing replay/expansion caps. Default wire, state compatibility, no-model verification and V3 behavior pass unchanged.

### Verification

- Run the command above and inspect recorded first actual requests rather than relying on `PreparedToolStage.request`.

## Phase Risks and Mitigations

- Initial artifact cannot be reused after patch/resume; subsequent rounds preserve mandatory text but re-bind source in the active attempt.
- Rollback: leave compiled artifacts ephemeral, select unmodified V1/V2 for **new** attempts; existing opt-in attempts must settle under their original bound policy or be closed through existing review/cancel. Reverting the opt-in wiring needs no state migration.
- Estimated overhead: 0 extra provider calls; no serialized manifest on wire. Expect the same native tool/schema and output reserves; up to the additional mandatory criteria bytes from Phase 2. Initial tool delivery replaces a duplicate compose with a bounded reproof; time that path rather than assuming it is faster. $0 offline.

## Phase Completion Checklist

Complete native and compatibility tests and update Task 3 in the index.
