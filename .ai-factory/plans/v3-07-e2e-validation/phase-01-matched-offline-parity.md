# Phase 1: Matched offline CLI and MCP parity

Plan: [index.md](index.md)  
Tasks: 1  
Depends on: v3-02 through v3-06 present in the candidate under test; run the existing prerequisite checks first.

## Objective

Prove a matched review workflow through the public CLI and the real local MCP wire, with the existing trusted operator approval paths and one scripted DeepSeek gateway per workflow. Retain the existing service parity evidence and add only the missing comparison.

## Current-Code Evidence

| Path | Symbols / tests | Why it matters |
|---|---|---|
| `tests/integration/test_cli_parity.py` | `test_cli_and_service_are_the_same_workflow_per_context_mode`, cross-surface review tests | Existing CLI↔service coverage uses `--auto` for the full paired run. Its substring checks do not establish path-attributed source delivery. |
| `tests/adapters/mcp/test_parity.py`, `tests/adapters/mcp/_parity_child.py` | `_run_serve_child`, `_run_approval_child`, `_script`, `_coverage`, `_attributed_sources`, `_journal_evidence`, `_assert_matched_arm` | Real SDK stdio, separate PTY approval, scripted gateway, journal and strict fixture attribution already exist. The current comparison arm is direct `FeatureService`. |
| `src/lean_weave/benchmark/offline.py` | `prepare_case`, `invoke_cli`, `approval_token`, `bind_feature_session`, `install_gateway_transport`, `run_installed` | Reuse installed fixture manifests, per-arm configs, the public Typer path and gateway injection. |
| `src/lean_weave/cli/commands/feature.py`, `src/lean_weave/integration/service.py` | `_print_view`, `resume_command`, `FeatureService._project_status` | Same workflow state, different projections and error surfaces. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `tests/adapters/mcp/test_parity.py` | Modify | Introduce the CLI review arm and paired test; parameterize the existing MCP helper for expected first outcome and an optional pending-phase observer. No new fixture or test harness. |
| `tests/adapters/mcp/_parity_child.py` | Modify | Add `repair_exhausted` to `_script` and an `inspect` mode using the same `mcp serve` branch with an empty gateway script and the existing side-channel evidence. |
| `$EVIDENCE/commands.log` | Write externally | Record sanitized outcomes and commands using the index contract. Phase 2 adds the paired evidence receipt; no repository runtime files change. |

## Task 1: Match public CLI and MCP workflows

### Intent

Close the same-review-mode evidence gap and catch regressions in status, approval, isolation and accounting without changing either public interface.

### Implementation Steps

1. Add `test_cli_matches_mcp_review_workflow` to `test_parity.py`, with these case IDs/profiles:
   - `multi-v1`, `multi-v2`, `multi-v2-dependencies`: `multi_file_feature`, using the same `None`/`"v2"` and dependency settings as `test_mcp_matches_direct_service_per_context_mode`.
   - `repair-v1`: `verify_then_repair`, default mode, using `_parity_child._script("repair", ...)`.
   - `repair-exhausted-v1`: same repair fixture and initial broken patch, with `extra_workflow={"max_retries": 1}` and a retry final response that does not fix the source. `_script("repair_exhausted", ...)` reuses the first three steps of the repair script and appends one final completion without another patch.
   - `budget-v1`: installed `budget_exhaustion` fixture with its own manifest limits, default mode, using `_script("plan", ...)` as a sentinel that must never reach transport.
2. Use two `prepare_case` arms under separate absolute disposable roots for each case. Assert manifest and pinned HEAD equality, equivalent check/write/LLM limits, and external config placement. Capture each origin's HEAD, tracked bytes, index and status before starting. Read Git status with `GIT_OPTIONAL_LOCKS=0` so the measurement itself cannot refresh the index. Check that the scoped MCP service returns `not_found` for the CLI arm's feature ID; no route or worktree may be shared.
3. CLI: use `invoke_cli` with external operator config, `feature DESCRIPTION --review`, `status FEATURE_ID`, and `resume FEATURE_ID` with no approval to observe pending. Use `approval_token` only in memory for `resume FEATURE_ID --approve TOKEN`. Inject `ScriptedTransport` through the existing helpers, using isolated monkeypatch contexts for start and continuation so providers are not wrapped twice. Pass the same plan and continuation scripts as the MCP arm, not an `--auto` run. For final read-only CLI `status`/`result` prefer `run_installed` against its fixture origin. For budget denial do not try to approve.
4. MCP: extend `_run_serve_child` with keyword-only `expected_start` (default current review tuple) and optional `on_pending(feature_id, client)` async observer, preserving existing callers and two-value return shape. Expect `structured_content["feature"]` for `start` and the status projection itself for `status`/`resume`. The observer snapshots tracked worktree bytes, route inventory, checkpoint and journal before pending `resume` and same-key replay; afterward require the same bytes, one route and a `duplicate` disposition for the same ID. On the CLI arm check unchanged source, checkpoint and journal around the pending no-approval call too. After clean shutdown of the start child, call `_run_approval_child` in the independent PTY. Reconnect to the same scope with `inspect` (empty script), then read terminal `status`, `result`, and `diff(limit=1)`. Check the verification projection against the oracle outcome, and on the two-file fixture require one relative path entry and `truncated=true`. Check terminal `resume`, exact keyed replay (`duplicate`, original ID), changed description with the same key (`idempotency_conflict`), and valid missing/foreign IDs (`not_found`). Require zero fresh sends. For budget denial expect a successful business reply (`budget_exhausted`, stage `failed`) and zero sends; inspect its terminal status/result without calling approval or asserting a pending gate. Compare route/worktree inventory, edited bytes and journal/checkpoint bytes before and after terminal reads and replay; run terminal CLI `resume` without config and assert the same invariants. Absent journals must stay absent.
5. For completed cases reuse `_assert_matched_arm` and `_attributed_sources`; use `_assert_outputs` for successful runs. Use `ContentShadow` of the initial origin for CLI `_coverage`; join CLI start and continuation by ordinal just as the MCP runner joins serve and PTY approval. Treat `_patch_targets` as expected scripted attempts; independently require exact final edited bytes, deterministic oracles, and authoritative retry counts from terminal evidence. Require one workflow retry on both repair rows. Successful repair has two expected patch requests to `src/marker.py` and a passing oracle; exhausted repair has only the initial broken patch request, broken `VALUE =` bytes and a failing oracle. No provider transport retry is expected. For budget denial compare zero independent transport sends, no effects and the terminal status; journal usage may be unavailable.
6. Do not create copies of stale-token, grant, cancellation, lost-response, redaction or no-isolation tests. Run the named existing scenarios below and cite their independent evidence in the matrix. Record safe outcome labels and counts after assertions; use the Phase 2 receipt output when available.

### Required Interfaces and Contracts

- Normalize only the common business fields: lifecycle status, terminal stage, review eligibility/next action and explicit cancellation intent; a CLI reason may include local detail while the typed service uses a stable category. Pin pending to `interrupted`/`review_pending` and map CLI `resume_with_approve` and MCP `review` to operator review; for terminal success assert `success`/`done`, for exhaustion `failed`/`failed` (CLI `retry_exhausted`, service `failed`), for budget denial `budget_exhausted` and no work. CLI's missing cancellation flag and MCP `cancel_requested: false` map to no intent. Check MCP `is_error` separately from business status; CLI's exit code is not its workflow outcome. Check explicit cancellation semantics via existing fixtures.
- CLI `--approve` is a human/operator credential. MCP approval remains a separate PTY command; MCP start/resume, OpenCode confirmation and client reconnect grant no approval. CLI has no equivalent MCP idempotency-key parameter.
- Source coverage requires the same task, relative path, inclusive range and exact bytes on a matching implement send; map rows or marker-only tool outputs do not count. Require 1/2 (`src/app.py`) for V1 multi and 2/2 for both V2 multi profiles, 0/1 for the V1 repair baseline. No new V2 repair expectation.

### Requirement Evidence

Index rows A–F; ADR-004, ADR-005 §§6–8; `docs/integration-api.md` Authority matrix; v3-03 phase 04 and v3-06 phase 04. Use the three installed manifest IDs above, not hand-built substitute repositories.

### Error Handling and Logging

For the new matrix, pass an opt-in private regular evidence file to the existing child helpers rather than opening a FIFO whose reader can hang if startup fails. Reuse `_write_evidence`; create a unique file in the owner-only scratch directory and parse at most 1 MiB only after teardown. Use bounded SDK calls and the existing PTY deadline and cleanup. Missing, oversized, or malformed evidence fails the lane with a fixed diagnostic. Existing helper callers retain their defaults. An unclassified error, status mismatch or extra send fails the affected lane. DEBUG may report fixture/profile, operation, journal presence and counts; no text prompts, source, plans, checkout paths, raw stdout/stderr, approval credentials, keys or secrets in exported evidence.

### Tests

Run from the repository root after the index environment setup. Start with the v3-06 contention checks and authorization suite:

```bash
uv run --offline --locked --extra mcp pytest -q -m 'not network' \
  tests/adapters/mcp/test_approval.py tests/adapters/mcp/test_tools.py \
  tests/adapters/mcp/test_stdio.py tests/integration tests/workflow/test_feature_e2e.py \
  tests/workflow/test_budget.py tests/worktree/test_manager.py tests/test_logging_setup.py
uv run --offline --locked --extra mcp pytest -q -m 'not network' \
  tests/adapters/mcp/test_parity.py tests/cli/test_feature_offline_e2e.py \
  tests/cli/test_feature_isolation_e2e.py tests/cli/test_feature_recovery_e2e.py
```

Confirm that `test_competing_starts_launch_at_most_one_workflow` and `test_allocation_contention_before_admission_is_busy` from `tests/integration/test_start.py` both execute in the first command. Verify a child early-exit case reports missing evidence and terminates within the test deadline.

### Acceptance Criteria

- Six paired profiles pass. Successful multi/repair profiles observe 5 gateway sends per arm including 1 planning send. Exhausted repair observes 4 sends and one broken patch; both repair profiles include one workflow retry. Budget denial observes zero sends or patches. Recorded source coverage meets the profile-specific baseline.
- Before explicit approval there are no writes or implementation sends. Read-only inspection, pending resume and same-key MCP replay add zero sends and no additional route/worktree. Each successful arm has one isolated worktree and the expected file outputs; both origins retain original HEAD, status, tracked bytes and index.
- Existing scope, review replay, check isolation, transport loss and redaction regressions pass. No test is changed to accept a weakened approval rule or verification oracle.

### Verification

The two commands above exit 0; none of the six matched profiles is skipped. A mismatched worktree, skipped paired case, excess attempt, disallowed effect, unexpected result projection or canary disclosure is a failed lane.

## Phase Risks and Mitigations

- Beware partial evidence for setup failures and mismatched approval modes. Record which stages were reached and compare only same-arm defaults and scripts.
- Rollback: revert the new paired tests/helper changes and discard the disposable evidence run; the existing service, fixtures and state formats need no rollback.

## Phase Completion Checklist

- Task 1 meets all criteria, with exact commands and results; update only the index checkbox.
