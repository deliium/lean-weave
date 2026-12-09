# Phase 3: Document operator policy and verify the narrow change

Plan: [index.md](index.md)  
Tasks: 3  
Depends on: Tasks 1 and 2; the V4-03 approved baseline must be present in the candidate being verified.

## Objective

Publish the native approval lifetime and personal audit policy, then verify compatibility and stop behavior without mistaking scripted regressions for live evidence.

## Current-Code Evidence

| Path | Role |
|---|---|
| `src/lean_weave/logging_setup.py::{configure_logging,SecretRedactionFilter}` | Redacted stderr logging, no managed audit log rotation. Filters are a last-mile safeguard; do not pass untrusted payloads to them. |
| `src/lean_weave/workflow/{state,session,stats}.py`, `src/lean_weave/metrics/jsonl.py`, `src/lean_weave/worktree/manager.py` | Checkpoint, cancel marker, route/archive and append-only usage journal have distinct retention and recovery roles; lifecycle evidence is not a raw event feed. |
| `docs/worktree-workflow.md` (review and lifecycle), `docs/mcp.md` (Human approval; Process ownership and recovery), `docs/integration-api.md` (Review; Resume and cancel), `docs/cli.md` (feature and stats commands) | The worktree guide contains the primary `resume --approve <token>` example; the remaining pages describe the CLI, API and MCP boundaries. |
| `.ai-factory/plans/v3-07-e2e-validation/phase-02-measurement.md`, `docs/v3-readiness.md`, `docs/v2-release-evidence.md` | Internal scripted/real client evidence tiers and formal V2 release tooling. |

## Files to Change

| Path | Action |
|---|---|
| `docs/integration-api.md` | Document existing authority plus new expiry/refusals, no refresh, status, prior gates, explicit cancel and uncertain-reply recovery. Scope strict presentation guarantees to the strict API path. Keep the committed V4-03 recovery wording. |
| `docs/mcp.md` | Document expired TTY outcomes and safe handling of missing/failing final output. State the personal log capture/retention policy and that OMP/Herdr do not confer approval or stop authority. |
| `docs/worktree-workflow.md` | Update the existing approval example with the expiry window, operator-only use, token suppression, and safe cancel/inspect/fresh-start sequence. |
| `docs/cli.md` | Link to the worktree guide for legacy token handling and expiry recovery; document native budget/usage labels and external NO-GO. |
| `.ai-factory/plans/v4-04-human-control/index.md` | Record outcomes and progress after verification. |

## Task 3: Publish operator policy and verify compatibility

### Intent

Give one local operator an actionable process for approval, cancellation, privacy, and evidence review without creating another audit or workflow service.

### Implementation Steps

1. Use the implementation documentation checkpoint for the four named docs. Recommend `wl mcp approve` (SDK-free) or a controlled local host UI; read/reject/cancel/approve, unknown outcomes and old pending gates follow Phase 1. Explain existing legacy token visibility on local CLI stdout and argv and keep those streams out of agent tooling, shell history/recordings and logs. Distinguish a pre-decision display failure, a returned decision with a failed receipt display, and a decision whose outcome could not be confirmed. Direct the operator to status by feature ID for the last two; do not infer that the gate was unconsumed or submit a fresh decision automatically.
2. Define personal audit retention without adding a persistent event sink: default diagnostic output is redacted stderr, with no additional event file. If the operator elects to retain a sanitized incident excerpt, retain only UTC time, operation/component, feature ID where needed, fixed reason/outcome, budget coverage/denial and stop-intent versus observed terminal state. Keep it local in owner-only storage for at most 30 days, with manual expiry; do not capture raw stderr/stdout, terminal transcript, prompts, source, token/hash, environment, full request, exception or vendor frame. INFO for lifecycle outcomes, WARN for expiry/refusal/exhaustion/uncertainty, DEBUG for bounded local counters and counts only; record no extra details at any level. Existing authoritative checkpoint/marker, route/archive and journal records follow their normal worktree lifecycle. Retain unresolved evidence and active reservations; never rotate/truncate these records to reset spend or remove evidence. Retention here is an operator policy, not new automated purge or changes to user config.
3. Run the single combined lane below against the actual candidate with V4-03 settled, then review docs examples and projection names. The final lane includes the Phase 1 and Phase 2 suites plus V4-03 recovery, each file once. Record the candidate identity, test counts/skips, failures, and scope separately from the planning baseline. Ensure rollback and operating limits are stated. Do not alter threshold files, historical V3 receipts, governance or formal V2 release code.

### Required Interfaces and Contracts

The only public endpoints are the existing `wl` commands and `FeatureService` v1. `cancel_requested` means intent; `cancelled` means terminal feature state and does not attest vendor teardown. `review_pending` with `inspect` indicates a local review requiring inspection rather than approval; pending expiry does not authorize a restart. `wl stats` is journal-backed telemetry; no external cumulative whole-feature or billing guarantee is exposed.

### Requirement Evidence

Original Request work items 1–6 and Verification and acceptance; Phase 1 gate, Phase 2 stop/accounting policy; ADR-004/005; V4-03 recovery verification; V3-07 validation. A full live/real benchmark would require separately authorized matched workloads, measured provider counters and verified coverage; no live cost or savings claim is derived from consistent mock sends or local context estimates. External-release certification is outside stage acceptance; formal V2 tooling stays intact.

### Error Handling and Logging

Report a failed/blocked required test lane as such and leave the task incomplete. Do not put an incident excerpt containing challenge data in a plan or publish it. Plan review and fixture success are internal engineering evidence only.

### Tests and Verification

Reuse the Phase 2 network/PID isolation, cleared environment and original virtualenv path. For this acceptance run, bind the candidate checkout read-only at its original absolute path, including the uncommitted candidate source and tests. Do not substitute `git archive HEAD` for a dirty candidate. Record HEAD and the candidate diff identity (include any new files explicitly), confirm test imports and installed `wl` resolve to the mounted candidate, and check that tracked source/test inputs did not change during the run. No commit is needed for verification.

```sh
timeout 240 .venv/bin/python -m pytest -o addopts= -p no:cacheprovider -q -rs \
  tests/integration tests/adapters/mcp/test_approval.py tests/adapters/mcp/test_tools.py \
  tests/adapters/mcp/test_stdio.py tests/adapters/mcp/test_parity.py \
  tests/cli/test_feature_e2e.py tests/cli/test_feature_offline_e2e.py \
  tests/cli/test_feature_recovery_e2e.py tests/workflow/test_session.py \
  tests/workflow/test_orchestrator.py tests/workflow/test_budget.py \
  tests/providers/test_deepseek_crosslayer.py tests/providers/test_deepseek_retries.py \
  tests/metrics tests/test_cli_stats.py tests/test_metrics_analytics.py \
  tests/retrieval_dependencies/test_dev_eval.py tests/benchmarks/test_workflow_context.py \
  tests/providers/test_deepseek_packed_context.py tests/workflow/test_context_expansion.py \
  tests/workflow/test_context_lifecycle.py tests/test_dependency_policy.py
```

Expected: zero required failures/skips, accepted continuation remains valid after token expiry, review/cancel/uncertain-effect boundaries and V1/V2 behavior remain verified, and docs match actual error outcomes. If real Air/provider/OMP/Herdr scenarios were not executed, record that explicitly and preserve earlier evidence's exact scope.

### Acceptance Criteria

The existing V3 and V4-03 recovery suites are green; the expiry and security adversarial cases pass without effect dispatch on refusal. Native admission and external best-effort/NO-GO labels are accurate, and docs contain operator-owned retention and uncertain-outcome handling.

## Phase Risks and Mitigations

- Rollback: revert only this stage's operator documentation alongside the corresponding code change, following Phase 1's downgrade constraint. Retain the ordered audit and existing authoritative evidence; no data migration or user-settings change.
- Estimated overhead: no production prompt, model call or paid cost. Offline tests use mocked/scripted traffic; fixture counters are not live benchmark data.

## Phase Completion Checklist

- Record the bounded candidate verification and mark Task 3 only in `index.md`.
