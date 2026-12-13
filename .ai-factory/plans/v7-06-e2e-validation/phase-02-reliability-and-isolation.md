# Phase 2: Exercise reliability, isolation and rollback

Plan: [index.md](index.md)  
Tasks: 2  
Depends on: Phase 1 / Task 1 and its freeze; a candidate is not required for the development controls.

## Objective

Test existing public workflow behavior and fail-closed input handling with inert fixtures, then prove that operator config selection can be reversed without disturbing in-flight state.

## Current-Code Evidence

| Path | Symbols / evidence | Why it matters |
|---|---|---|
| `src/lean_weave/workflow/session.py`, `src/lean_weave/integration/service.py` | `FeatureSession`, `FeatureService`, `_load_operator_config`, `_validate_operator_config_path` | Public paths share native authorities. Caller-granted scope and approved checks are not configured by model/tool data. |
| `src/lean_weave/workflow/{state,tools}.py`, `src/lean_weave/verify/runner.py` | `JsonCheckpointStore`, `WorkflowTools.dispatch`, `ApprovedChecksRunner.preflight` | Native transitions, allowlisted dispatch and required verification own the effects. |
| `src/lean_weave/cli/app.py`, `src/lean_weave/config/models.py`, `src/lean_weave/workflow/context_lifecycle.py` | Global `--config`, `ContextConfig.workflow_mode`, `WorkflowContextAdapter` | Explicit config selection; strict V2 refuses missing anchors, and fallback exists only in the named opt-in mode. |
| `tests/cli/test_feature_recovery_e2e.py`, `tests/integration/test_control.py`, `tests/workflow/test_tools.py`, `tests/retrieval_dependencies/test_dev_eval.py` | Native recovery, approval, tool validation and full-interval/digest coverage tests | Exercise these controls without requesting an optimizer or a new wrapper. |

## Files to Change

| Path | Action | Responsibility |
|---|---|---|
| `index.md` in this bundle | Update during execution | Record safe aggregates, coverage, gaps and Task 2 progress. |
| `$EVIDENCE/controls.json`, `$EVIDENCE/config/{baseline,candidate}.yaml` | Create outside checkout | Development-only frozen controls and selection inputs. Test worktrees/temp files remain in scratch. |

## Task 2: Verify mandatory controls and reversible selection

### Intent

Prove quality and authority checks at the normal entry points, independently of any economic claim.

### Implementation Steps

1. Run the pinned tests below: public CLI/service match, terminal verification after repair, post-edit uncertainty without replay, recovery retaining spend, cancellation distinct from terminal cancellation, single-use and stale review, canonical config isolation, and tool allowlists. An expected refusal is a passing security control only if trusted effects are absent (for example no unauthorized dispatch, write or approval consumption); it is never a verified feature success. Admitted repair keeps intermediate failure and spend.
2. Run the frozen dependency development suite. Require full intended byte revision and source interval delivery for every mandatory anchor, with dependency coverage, negative scope and omission/refusal gates unchanged. Map rows and unsent passages do not count. Verify strict V2 refusal and explicit fallback are distinct; the same missed anchor on both arms still fails the absolute gate where required. A future real contrast must pair frozen verifier/oracle and mandatory dependency assertions against actual delivered context and the stable accepted tree, not just configured mode or trusted-looking result labels.
3. For prompt/tool input poisoning, reuse existing refusal tests with mock providers and inert test values: untrusted content is data; unregistered tool/check requests remain refused, sensitive input fails before persistence, and tainted or stale proposed work cannot authorize changes. Inspect expected zero effects in those assertions; do not probe external services or claim arbitrary prompt immunity. Trusted registry, scope and human approvals must be unchanged on both arms. If a future candidate changes an input or effect boundary, freeze its applicable controls before admission; a missing necessary assertion is a refinement gap.
4. In scratch make two minimal YAML files containing `context: {workflow_mode: v1}` and `context: {workflow_mode: v2}`. Run `env -u DEEPSEEK_API_KEY .venv/bin/wl --config <file> config show --format json` from repository root with isolated scratch HOME/XDG, three times in baseline → reference opt-in → baseline order. Compare the reported mode and both file digests pre/post. No feature starts in this selection exercise. An independently authorized live rollback would stop new opt-in starts and explicitly select the last unchanged approved config for new starts only. Read status/results for existing sessions, use the native cancel path if authorized, and leave an unconfirmed effect for inspection. Never replay, rewrite checkpoint/ledger, switch the config of a pinned in-flight attempt or reset budgets. A missing or changed fallback pin means stop, not “pick defaults.”

### Required Interfaces and Contracts

- `controls.json`: `schema_version: 1`, `freeze_sha256`, stable control ID, test selector or config-probe ID, applicable arm/expected outcome, observed status/effect counters, source hashes, elapsed seconds, and reason codes. Required controls need affirmative, passing evidence; absence, skip, timeout and contradiction are separate.
- Native interface only: `wl --config ... config show --format json`, `FeatureService` read/review/cancel/resume over host-issued scope and native state. A workspace-code check requires an injected `IsolationBackend`; approval or config by itself cannot make stock CLI suitable. Test doubles prove behavior in their declared scope, not production isolation.

### Requirement Evidence

Original Request work 3–5 and acceptance; ADR-001/002/004/005; `.ai-factory/RULES.md`; V3-02/06/07 authority and parity; V7-05 selection/rollback. Validate strict/fallback, accepted/refused, recovered/uncertain and selection/reversal combinations separately.

### Error Handling and Logging

INFO: outcomes, wall time and applicable gate counts. DEBUG: selector and proof IDs. WARN: contradictory receipts, refused preflight, missing observation, skip or timeout. Never export raw tool inputs, source, approval tokens or credentials. Do not treat an expected validated refusal as a defect.

### Tests

```sh
timeout 300s env -u DEEPSEEK_API_KEY .venv/bin/python -B -m pytest -q -p no:cacheprovider -rs \
  --basetemp "$EVIDENCE/tests/phase-02" -m 'not network' \
  tests/integration/test_cli_parity.py \
  tests/integration/test_control.py::test_valid_approval_is_consumed_once_before_implementation \
  tests/integration/test_control.py::test_review_gate_expiry_boundary_and_zero_effect_refusal \
  tests/integration/test_control.py::test_stale_digest_wrong_token_and_tampering_never_continue \
  tests/integration/test_control.py::test_pending_cancel_is_distinct_from_terminal_cancellation \
  tests/integration/test_scope.py::test_sibling_checkout_cannot_invoke_read_control_or_review_operations \
  tests/workflow/test_session.py::test_operator_config_inside_checkout_refused \
  tests/workflow/test_session.py::test_scoped_config_requires_a_canonical_regular_file \
  tests/workflow/test_feature_e2e.py::test_workspace_code_check_without_backend_refuses_before_edits \
  tests/workflow/test_tools.py \
  tests/cli/test_feature_isolation_e2e.py::test_state_dir_drift_refuses_and_preserves_journal \
  tests/cli/test_feature_offline_e2e.py::test_repo_defaults_alone_cannot_authorize_fixture_checks \
  tests/cli/test_feature_recovery_e2e.py::test_resume_retains_spend_after_provider_interrupt \
  tests/cli/test_feature_recovery_e2e.py::test_committed_unconfirmed_requires_manual_inspection \
  tests/cli/test_feature_recovery_e2e.py::test_start_refuses_sensitive_request_before_allocation \
  tests/cli/test_feature_recovery_e2e.py::test_plan_refusal_keeps_single_plan_send_without_gate \
  tests/cli/test_feature_recovery_e2e.py::test_repair_after_recognized_diagnostic_then_pass \
  tests/cli/test_feature_recovery_e2e.py::test_post_edit_failure_blocks_cli_to_service_recovery \
  tests/workflow/test_feature_e2e.py::test_repository_prose_is_data_and_cannot_widen_authority \
  tests/workflow/test_context_lifecycle.py \
  tests/retrieval_dependencies/test_dev_eval.py
```

Record the exact passed/skipped/failed summary. Required non-skipped controls include `test_frozen_baseline_matches_live_suite_when_present`, `test_coverage_requires_full_interval_and_matching_digest`, `test_blocked_undelivered_fragments_score_zero_coverage`, the repair and post-edit tests, and both strict/fallback lifecycle tests. Any skip among the selected required nodes is a failed control; for `test_frozen_baseline_matches_live_suite_when_present` a skip means the frozen `dev_baseline.json` is missing, not a pass. Record counts and outcome from all selections and the three config probes.

### Acceptance Criteria

Required tests pass without skips, absolute dependency and final check rules hold, review/cancel/refusal/recovery observe native authority, and the scratch config sequence returns to V1 with hashes unchanged. An observed regression fails Task 2 and implies `INTERNAL NOT READY`; a missing control blocks Task 2 and also precludes readiness.

### Verification

Compare pre/post fixture, config, freeze and protected scope digests; bind test exits, selections and dispositions in `controls.json`. A rollback dry run does not mean a candidate was deployed.

## Phase Risks and Mitigations

- Rollback: stop the scratch command or do not select the scratch opt-in config again. Leave production policy, active sessions and user config untouched; quarantine incomplete evidence.
- Estimated overhead: 20–40 operator minutes, up to 300 seconds of tests plus 30 seconds across selection probes (10 seconds each); zero live provider tokens and USD 0 provider spend. No routine runtime overhead added.

## Phase Completion Checklist

- All required controls and rollback simulation are evidenced and Task 2 is updated only when verified.
