# Phase 1: Confirm ownership and evidence admission

Plan: [index.md](index.md)  
Tasks: 1  
Depends on: the completed V6-06 audit disposition and existing V2/V3 telemetry; real V6-06 results are not a prerequisite for offline work.

## Objective

Identify which source can establish each economic fact and which lanes must remain unavailable.

## Current-Code Evidence

| Path | Symbols / sections | Consequence |
|---|---|---|
| `src/lean_weave/providers/deepseek.py`, `metrics/jsonl.py`, `metrics/analytics.py`, `tests/providers/test_deepseek_retries.py` | `DeepSeekProvider.complete`, `reporting_snapshot`, `aggregate_usage`, `test_retryable_usage_then_success` | Native attempt, settlement, and distinct logical-call ownership. The retry fixture observes usage on both the failed response and successful retry without MCP. |
| `src/lean_weave/workflow/{orchestrator,tool_loop,stats}.py`, `executor/`, `verify/` | Workflow repair, bounded tool rounds, checkpoint/journal join, approved tools and deterministic checks | Repair, provider retries, continuation and local operations are different observations. Tool results sent to the model already contribute to the next request's input. |
| `docs/integration-api.md`, `docs/opencode.md`, `tests/adapters/mcp/test_parity.py` | Public usage is checkpoint-observed; `_journal_evidence` and wire tests | A second presentation of native work is not a second charge. External host usage and wire bytes have different scopes. |
| `../v4-02-omp-backend-adapter/phase-01-pinned-rpc-evidence.md`, `../v4-04-human-control/phase-02-accounting-and-backend-disposition.md` | Digest-bound OMP idle probe and existing cumulative usage rules | Useful evidence contract, no managed or task-complete external telemetry. |
| `../v6-06-e2e-benchmark/index.md` | Tasks 1–4 evidence | Native controls are reusable; the real cohort and A–D arms were unavailable. |

## Files to Change

No tracked code or docs. Produce `$EVIDENCE/ownership.json` for this audit only; record the disposition and evidence digest in the plan entrypoint. Start measuring operator active and waiting time here for Phase 4; record phase/activity and elapsed minutes separately, with audit preparation labeled study-only.

## Task 1: Confirm owners and admissible observations

### Intent

Allow offline accounting to proceed without treating a missing live path as a capability to implement.

### Implementation Steps

1. Record `git rev-parse HEAD` and `git rev-parse 'HEAD^{tree}'`, the relevant tracked diff status, and digests of the lockfile and referenced evidence. If relevant code or evidence changed since planning, recheck the inventory and block on an unresolved ownership or compatibility change. Use the installed environment only; initialize a private evidence directory as in the index.
2. Map native evidence by scope: physical attempts from the journal, distinct requests from `aggregate_usage`, workflow repair/terminal verification from the existing checkpoint, independent sends from the offline transport, and checks/oracle from the frozen fixture. Note local read/patch/check work, tool-loop replay and repeated retrieval as potential costs without treating them as independent provider sends. Historical workflow/check summaries are not complete resource samples. Separate provider prompt-cache hits from local index/cache observations and disk activity.
3. Recheck the optional OMP executable using `command -v omp` and `sha256sum` on the resolved executable, without launching it. The matching `c75620e4733fb5d49cb2d0690c50758c2594bce64e6c30604b7adc3e9cb5c156` identifies the audited 19.4.9 release; absent/mismatched means `pin_unverified`. The pinned `get_session_stats` observation is cumulative session usage. For archived evidence only, later monotone same-session snapshots replace earlier ones (or use one attributable boundary delta); do not sum snapshots, embedded totals/components, or parent and child observations with unknown overlap. A counter reset, missing endpoint, or unproven retry/child/route ownership blocks whole-task attribution. Prompt result, settlement, process exit and verified work are separate. Idle abort, `--max-cost`, and local context estimates prove neither accounting completeness nor a hard cap/active stop.
4. Write one row per source (`native_journal`, `native_checkpoint`, `scripted_transport`, `fixture_verifier`, `mcp_wire`, `external_host`, `omp_session`, `local_measurement`) with `owner`, unit, evidence class, digest if present, valid scope, availability and reason. Record native scripted GO; native live evaluation unavailable; V6-06 A–D and managed external execution NO-GO. An optional source being absent does not block the native lane. Reopening any direct agent lane requires the pinned version and complete task/attempt attribution, proven stop/containment/caps across routes and descendants, exact delivery where applicable, verification, and separate written authorization on a frozen cohort.

### Required Interfaces and Contracts

`ownership.json` has `schema_version: 1`, candidate commit/tree, and the source rows above. It is a disposable index into existing evidence. Use only approved fixtures and read-only observations. No adapter, provider, service, or journal interface changes. V1 defaults, V2 opt-in/fallback and existing authority remain in place.

### Requirement Evidence

Original Request 1 and single ownership; ADR-001–005, project rules, V3-07 Phase 2 and V4 pin/accounting contracts. Verify a present matching OMP digest and reason through the absent/mismatched case; both exclude OMP from whole-task accounting. A native send seen through two clients remains one event in any one feature run.

### Error Handling and Logging

INFO: evidence class and lane disposition. DEBUG: digests, counts and fixed source labels. WARN: inconclusive provenance, missing scope or evidence drift. No raw journal/RPC content, credentials, host session IDs, model prompts or local absolute paths in exported evidence.

### Tests

```sh
timeout 120s .venv/bin/python -B -m pytest -q -p no:cacheprovider -m 'not network' \
  tests/test_metrics_analytics.py tests/test_workflow_telemetry.py \
  tests/providers/test_deepseek_retries.py tests/integration/test_cli_parity.py
```

Optional corroboration (only with the installed MCP SDK):

```sh
timeout 120s .venv/bin/python -B -m pytest -q -p no:cacheprovider -m 'not network' \
  tests/adapters/mcp/test_parity.py
```

The native suite is required with or without MCP. In `test_retryable_usage_then_success`, confirm the existing two sends, one failed attempt, one gateway retry and measured components `35 + 12 = 47`; Phase 3 adds the direct processed-token assertion. Report an absent optional SDK as `NOT EVALUATED` for its lane only. An attempted optional lane failure remains a failed corroboration; it cannot be reported as an SDK absence or a pass.

### Acceptance Criteria

Each cost/quality source has one owner and an explicit scope. Native send/retry/parity evidence reconciles; no OMP, local-cache or client projection is added to the native numerator. Unknown vendor coverage remains visible.

### Verification

Check exit codes and the eight ownership rows. Compare native and external scopes against the cited V3/V4 receipts and current code. A contradiction in mandatory native evidence blocks later numeric conclusions.

## Phase Risks and Mitigations

- Rollback: withdraw the derived audit receipt and its plan annotation; source logs, state and installation remain untouched.
- Estimated overhead: 15–35 minutes of operator audit; test commands capped at 120 seconds each; zero live provider requests/tokens and USD 0 provider spend. No monetary valuation of operator time is assumed.

## Phase Completion Checklist

- Evidence owners, admission and gaps are recorded; required checks passed or the blocker is documented without marking a failed native gate complete.
- Update only Task 1's checkbox in `index.md` after verified completion.
