# Phase 2: Transport, usage and context measurements

Plan: [index.md](index.md)  
Tasks: 2  
Depends on: Phase 1 / Task 1.

## Objective

Measure actual MCP wire and payload bytes, reconcile internal provider usage for whole workflows, and run the existing V1/V2 development regression gate. Keep these three evidence types independent.

## Current-Code Evidence

| Path | Symbols / tests | Why it matters |
|---|---|---|
| `src/lean_weave/adapters/mcp/stdio.py`, `server.py`, `tools.py` | `BoundedPipeReader._read_frame`, `BoundedPipeWriter.write`, `_call_tool_result`, `MAX_*_BYTES` | Observe actual UTF-8 frames without reimplementing JSON-RPC or changing the transport. |
| `tests/adapters/mcp/_parity_child.py`, `test_parity.py` | `_write_evidence`, `_coverage`, `_attributed_sources`, transport observations | Reuse the private child evidence channel and installed fixtures. |
| `src/lean_weave/metrics/jsonl.py`, `metrics/analytics.py`, `workflow/stats.py` | `reporting_snapshot`, `aggregate_usage`, `project_feature_stats` | Established usage presence and attribution; no new ledger or client verb. |
| `docs/benchmarks.md`, `benchmarks/validation/v2-08-workflow-thresholds.json`, `docs/v2-release-evidence.md` | Offline evidence; separate release procedure | Reuse exact workflow comparison policy; keep historical blind material out of development runs. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `tests/adapters/mcp/_parity_child.py` | Modify | Opt-in field-only observation around the existing stdio reader/writer in the test child. No new launcher. |
| `tests/adapters/mcp/test_parity.py` | Modify | In the Phase 1 matrix, verify reconciled accounting and export sanitized paired receipts; add source/byte-accounting negative controls only where missing. |
| `$EVIDENCE/offline-parity.jsonl`, `$EVIDENCE/workflow.json`, `$EVIDENCE/workflow-compare.json`, `$EVIDENCE/commands.log` | Write externally | Paired client receipts plus unmodified existing benchmark outputs and reproducible commands. |

## Task 2: Measure wire overhead and whole-workflow usage

### Intent

Give auditable numbers for transport and complete workflow cost while preserving context provenance, failure visibility and the separate V2 release decision.

### Implementation Steps

1. Enable `LW_PARITY_MEASURE_WIRE=1` only for Phase 1's `serve` and `inspect` children. In `_parity_child.py`, wrap `BoundedPipeReader._read_frame` and `BoundedPipeWriter.write` in that child, preserving signatures, exception handling and returned content. Count `len(frame.encode("utf-8")) + 1` for a successfully received line (reader strips one LF) and `len(text.encode("utf-8"))` for each successful writer call (serialized framing already included). Never alter framing, add a listener, or persist frame bodies.
2. Correlate responses with request IDs in memory, using fixed labels for `server/discover`, `tools/list`, and known Lean Weave `tools/call` names. Count other notifications separately; do not serialize IDs. Return per-session (`start`, `inspect`) per-operation counts, request/reply bytes and payload-byte estimates via Task 1's private child evidence file. For call arguments and `result.structuredContent`, the application payload baseline is compact UTF-8 JSON (`ensure_ascii=False`, separators `(',', ':')`). A JSON-RPC error with no `structuredContent` has no response-payload comparison; still include all its bytes in the wire subtotal. Record discovery/list as setup traffic separately. For tool exchanges with both measures report signed `wire bytes − compact payload bytes` per direction, labeled envelope/framing/serialization overhead including redundant presentation fields. Record one client-observed elapsed millisecond value per call with a monotonic clock, labeled round-trip including work. PTY approval is outside the MCP wire subtotal.
3. Extend `_journal_evidence` in place. Reopen `reporting_snapshot(feature_id)` and use `aggregate_usage(snapshot).totals` for counters, presence, attempts and charge instead of the existing `or 0` sums. Keep ordered `(stage, task_id)` from the snapshot for attribution; replace the derived-length equality with an independent comparison to observed `ScriptedTransport.send_count` and captured requests from each child, including the concatenated start and approval script. For each settled pair (including expected `failed`), assert planned dispatched steps, observed sends, finalized attempts, and ordered stage/task segments align with zero unresolved reservations. Compare complete counter fields and their denominators; keep known partial sums labeled, with no publishable whole-workflow total. Report distinct finalized requests, workflow retry count from the checkpoint and provider retries from attempt ordinals separately. `coverage.total_tokens` counts reported values; `reported_totals + derived_totals` is known-total coverage, and contradictory totals fail the scripted lane. Keep reasoning/cache presence, estimates and budget charge separate. Never count a local verify, a bare reservation, or an MCP call as a send. A paused run has no whole-workflow total even if all observed attempts settle. Budget denial may have no journal, but must have a known zero observed send count.
4. Keep the first matching source coverage helper and require a qualifying matching block at or before the first patch response for that task/path (same ordinal is valid because the request precedes the response). Report first implementation send coverage separately; later sends, wrong active tasks, maps, mismatched bytes/ranges and replayed text outside a verified source block do not inflate initial coverage. Reuse the existing negative controls and add a later-only negative against the new before-patch rule. For runs without an implementation observation use unavailable rather than 0%.
5. When capture is disabled, emit one allowlisted `LW_V307_OFFLINE ` JSON line in the matched test's `finally` for each started profile. Start the row with `schema_version: 1`, fixture/profile, manifest HEAD and a fixed `last_completed_check`; default its `status` to `FAIL` until all assertions pass. Fill arm outcomes and checks, coverage, ordered stage/task labels, usage, replay flags and wire aggregates only as observed. Let the original exception propagate and never serialize it or infer unobserved values. Expected product failures and budget denial have `status: PASS` when their assertions pass; record product outcomes in separate fields. In the command log inventory all six profiles, recording any never-started profile as `UNVERIFIED` with the collection/setup blocker; reject duplicate or extra receipt IDs. Separate command output for benchmark `compare` and `report`; unchanged v2-08 thresholds validate workflow correctness and comparability, not transport overhead or token savings.

### Required Interfaces and Contracts

- No new product interfaces. The measurement wrappers and opt-in flag are test-only. Receipt rows describe synthetic fixture runs with the selected candidate; `commands.log` binds the snapshot and runtime versions.
- Whole workflow covers planning, implementation and repair through terminal verification. For stock scripted completions the successful five-send rows report `40/30/70` (prompt/completion/total) and the four-send terminal-failure row `32/24/56`; reconcile from the journal rather than constructing the values from send counts. A missing reasoning counter is not measured zero; do not add reasoning or cached subsets to total. Host events and any external cost are separate.
- The stock V2 benchmark variant may fall back to V1; its verdict does not demonstrate strict V2 delivery. Record effective strategy/fallback as available, and use Task 1's strict fixture coverage for the exact 2/2 delivery claim. The benchmark must not read the historical holdout catalog: select `workflow` only.

### Requirement Evidence

Index rows F–G; ADR-003/004/005; v2-06 through v2-11 and v3-03/04/06 acceptance evidence; `docs/benchmarks.md` measurement uncertainty and comparison eligibility.

### Error Handling and Logging

Reject uncorrelated or duplicate response IDs for the measured serial exchanges, non-UTF-8/unterminated frames, extra sends, unknown receipt fields and missing applicable usage. Log only allowlisted operations, outcomes and counts. Treat benchmark failure or incomparable/unevaluable output as a regression-gate failure; do not replace it with a green test count.

### Tests

Run from the root with unused output paths in `$EVIDENCE` and `set -o pipefail`. The filter collects designated receipt lines without writing raw pytest output to disk. Record the pipeline's exit immediately even on failure, and retain any sanitized partial receipts for Task 4.

```bash
uv run --offline --locked --extra mcp pytest -q -s -m 'not network' \
  tests/adapters/mcp/test_parity.py::test_cli_matches_mcp_review_workflow |
  sed -n 's/^LW_V307_OFFLINE //p' > "$EVIDENCE/offline-parity.jsonl"
uv run --offline --locked --extra mcp pytest -q -m 'not network' \
  tests/adapters/mcp/test_parity.py tests/test_cli_stats.py tests/test_metrics_analytics.py \
  tests/test_workflow_telemetry.py \
  tests/workflow/test_context_lifecycle.py::test_v2_fallback_uses_v1_builder_for_no_complete_anchor \
  tests/benchmarks/test_workflow_matrix.py tests/benchmarks/test_workflow_context.py \
  tests/cli/test_feature_context_e2e.py
uv run --offline --locked wl benchmark run --suite workflow --variant v1 --variant v2 \
  --repeats 3 --output "$EVIDENCE/workflow.json"
uv run --offline --locked wl benchmark compare "$EVIDENCE/workflow.json" "$EVIDENCE/workflow.json" \
  --axis strategy --baseline-variant v1 --candidate-variant v2 \
  --thresholds benchmarks/validation/v2-08-workflow-thresholds.json --json \
  > "$EVIDENCE/workflow-compare.json"
uv run --offline --locked wl benchmark report "$EVIDENCE/workflow.json"
```

Include one Unicode-byte case and one notification/setup accounting case in the existing parity module's test additions; prove `str` character count is not used and explicit LF accounting is correct. Assert that a synthetic canary in a framed value cannot appear in a receipt. Retain existing protocol-size, stdout-canary and source-provenance regressions.

### Acceptance Criteria

- Six valid passing receipts for a passing gate. Each applicable exchange reconciles per-operation totals to the session totals and preserves wire/report behavior. A failed or missing profile remains visible in the command log with its disposition. No unexpected workflow sends, unclassified metric gaps, redaction failures or mixing of host and gateway counters.
- Complete fixture pairs have exact equal scripted totals and per-stage sends within each pair; expected failure and denial are visible. The three multi profiles preserve 1/2, 2/2, 2/2 source delivery and V1 repair retains 0/1. Whole-workflow totals are labeled scripted, with no live spend/savings claim.
- Unchanged V1/V2 workflow benchmark policy exits 0, comparisons are complete and correct, and the existing forced-fallback test passes. No history/holdout catalog or `release_evidence decide` run contributes to this gate.

### Verification

Verify command exits, matching profile counts and expected receipts in the files above. The phase fails on an invalid receipt, fixture baseline drift, or any failed or missing required offline gate.

## Phase Risks and Mitigations

- Observer overhead prevents a clean bare-transport latency claim. Report round-trip samples descriptively; bytes are measured at the adapter wire boundary.
- Rollback: remove the wrappers/receipt emission, retain established parity tests and metrics. Benchmark files are outside the checkout; none become a release artifact.

## Phase Completion Checklist

- Confirm that the sanitized paired receipts, exact commands and V1/V2 comparison agree; update only the index checkbox.
