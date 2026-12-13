# Phase 3: Reconcile deterministic whole-task receipts

Plan: [index.md](index.md)  
Tasks: 3  
Depends on: Tasks 1–2.

## Objective

Demonstrate exact reconciliation on checked-in workflows and a failed-provider-attempt control, and retain honest partial/unavailable receipts.

## Current-Code Evidence

| Path | Symbols / tests | Consequence |
|---|---|---|
| `src/lean_weave/benchmark/runner.py` | `run_offline_arm`, `run_matrix` | Scripted transport, existing approved worktrees, fixture oracles, and frozen comparison conditions. |
| `src/lean_weave/benchmark/results.py`, `metrics/analytics.py` | `project_attempt_evidence`, `aggregate_usage` | Attempt rows and totals. Require independent count checks; do not use the projection's `logical_calls` as unique request count under retries. |
| `tests/benchmarks/test_workflow_matrix.py`, `tests/metrics/test_jsonl.py`, `tests/providers/test_deepseek_retries.py` | Matrix repair, duplicate finalize, explicit retry | Reuse journal and transport fixtures instead of mocking the orchestration or adding collectors. |
| `tests/adapters/mcp/test_parity.py`, `tests/retrieval_dependencies/test_dev_eval.py`, `tests/workflow/test_context_lifecycle.py` | Exhausted repair, refusal without a send, retrieval/anchor and fallback gates | Required accounting negatives and preservation checks already exist. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `tests/benchmarks/test_workflow_matrix.py` | Add one test `test_whole_task_evidence_reconciles_frozen_controls` | Cross-check existing attempt projection against scheduled cells, independent transport, terminal quality and verification. No parallel accounting library. |
| `tests/providers/test_deepseek_retries.py` | Extend `test_retryable_usage_then_success` with one assertion | Require `summary.measured.total_tokens == 47` independently of the existing budget charge assertion. |
| `$EVIDENCE/workflow.json`, `cells.jsonl`, `attempts.jsonl`, `cli-resources.json`, `commands.log` | External only | Private runner output, sanitized derived receipts, bounded-process resource observation and applicable command exits; record the checkpoint in `index.md`. |

## Task 3: Reconcile attempts against verifier and transport evidence

### Intent

Catch disagreements between independently observed sends, journal usage, and accepted task outcomes that the current per-arm data types alone cannot detect.

### Implementation Steps

1. In the named matrix test, follow `test_matched_workflow_arms_and_repair_history` with its temporary XDG cache and call `run_matrix` once with the eight keys frozen in Phase 2. Use a test-local assertion over `ArmRow` to check positive-send evidence: require independent positive `transport_sends`, journal available, `dispatch == "observed"`, zero unresolved, equal transport/reservation/attempt counts, and unique nonempty reservation IDs with only `settled` or `failed` statuses. For these fixtures require reported input/output/total, their identity per send, and the sum equal to `row.total_tokens`. Assert `verification_sends == 0`. Run the same assertion on copies of a passing `bug_fix` row with a) send count incremented and b) one attempt appended with the same ID and projected send/reservation counts adjusted; each must raise its specific `AssertionError` (`attempt_mismatch` or `duplicate_attempt`). Add any needed imports at module scope. Keep this check local to tests.
2. Require eight declared and returned unique keys and `offline_scripted`. For `budget_exhaustion` require `transport_sends == 0`, no attempts, `dispatch == "no_send"`, and nullable native usage (zero is derived in the audit only); for `insufficient_context`, require the existing refusal outcome, one observed send carrying 14 scripted tokens per variant, and no verification. For the two positive fixtures per variant require `status == "success"`, `correct is True`, `verification_status == "pass"`, `verification_blocking is False` and `oracle_ok is True`. For repair, require the ordered failed blocking VERIFY then passing VERIFY after retry. These establish fixture success, not stable-tree or strict V2 evidence.
3. Extend the existing required native gateway retry fixture as specified in the paths table. Reconcile one failed 5-token response and one successful 42-token response to two sends, one failed attempt, one retry and 47 measured processed tokens. Confirm the separate budget charge assertion cannot substitute for measured usage. Use the existing retry exhaustion, journal replay/finalization, analytics and results tests for unresolved dispatch, incomplete usage and duplicate events. Where MCP is installed, optionally corroborate terminal workflow failure with V3-07's `repair-exhausted-v1` parity case and separate the CLI and MCP runs; neither is a native matrix row. For quote arithmetic, retain the two-attempt hand-check: `8 in + 2 out` failed and `8 in + 6 out` successful = 24 tokens, with two cached input tokens in each send and three reasoning tokens in the successful response. Rates of 2 uncached / 1 cached / 3 output USD per million give `0.000052`; a missing cache split under different rates leaves the quote unavailable, and reported zero remains priceable.
4. Collect the existing CLI matrix once with the resource observer below. Before and after collection, check Phase 2 source/lock/test-file bindings. Compare the exact ordered `spec.schedule` against the freeze; index returned rows only after checking duplicates and extras. For every returned row compare run/source bindings and that row's finalized key, fixture identity, request digest, full verifier conditions (including oracle hashes), configured mode and normalized config/limits/write scope to their pre-run values. On mismatch mark `freeze_mismatch`, and withhold that batch's complete ratios. A missing row gets one frozen-key receipt with `start_unknown` unless independent non-start evidence exists. Do not infer no-send from `status=error`, no attempts, or batch timeout.
5. Apply the Phase 2 accounting checks to the private CLI output, with the same count and uniqueness rules as the matrix assertion (plus the general reported-or-derived/null handling). Only alias IDs after checking the canonical private identities. Record `row.logical_calls` as the distinct request view after reconciliation; it is not the physical count. A corrupted, conflicting, or ambiguous row cannot contribute to a claimed complete ratio; include only independently valid counts/usage in known subtotals and disclose omissions. Emit one sanitized receipt per frozen key and one per uniquely attributable attempt; keep rejected evidence separate. Compare a copy with one oracle digest altered (unchanged verifier summary digest), and a copy with one removed row and inconclusive start evidence: record `freeze_mismatch` and `start_unknown` respectively and withhold complete ratios. Report configured V2 with V1 fallback and `effective_mode: null` where no complete delivery proof exists. Reuse the existing strict coverage gates separately.

### Required Interfaces and Contracts

Use the Phase 2 freeze and receipt format and current `ArmRow` fields. This phase adds no public entry point or schema. Preserve existing V3 mock-only parity and local proof gates. Fixture success is a scripted correctness observation, and synthetic costs are arithmetic controls only.

### Requirement Evidence

Original Request 1, 4 and verification; V2 telemetry, V3-07 Phase 2, V6-06 Tasks 3–4. Replay and duplicate finalize must not double-count; full terminal failures and known failed attempts must not disappear because `S` is lower. An unresolved reservation or a count mismatch is not settled usage.

### Error Handling and Logging

Keep the subprocess exit and mark missing rows unverified; one failed observation must not be silently dropped or replaced. DEBUG: counts/evidence digests and fixed case labels. INFO: lane completion and quality totals. WARN: reasons for gaps. Never export unfiltered workflow logs or raw attempt IDs.

### Tests

```sh
timeout 120s .venv/bin/python -B -m pytest -q -p no:cacheprovider -m 'not network' \
  tests/benchmarks/test_workflow_matrix.py tests/benchmarks/test_results.py \
  tests/metrics/test_jsonl.py tests/providers/test_deepseek_retries.py \
  tests/retrieval_dependencies/test_dev_eval.py tests/workflow/test_context_lifecycle.py \
  tests/cli/test_feature_context_e2e.py
```

Run this once in a fresh interpreter after the freeze. Preserve only scalar resource observations, the command exit and the existing private benchmark output:

```sh
.venv/bin/python -B - <<'PY'
import json
import os
import resource
import subprocess
import time
from pathlib import Path

evidence = Path(os.environ["EVIDENCE"])
command = [
    "timeout", "--kill-after=5s", "90s", ".venv/bin/wl", "benchmark", "run",
    "--suite", "workflow", "--variant", "v1", "--variant", "v2", "--repeats", "1",
    "--case", "bug_fix", "--case", "verify_then_repair",
    "--case", "budget_exhaustion", "--case", "insufficient_context",
    "--output", str(evidence / "workflow.json"),
]
before = resource.getrusage(resource.RUSAGE_CHILDREN)
started = time.monotonic()
try:
    run = subprocess.run(
        command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
except OSError:
    record = {"status": "launch_error", "returncode": None}
    returncode = 1
else:
    elapsed = time.monotonic() - started
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    returncode = run.returncode
    record = {
        "status": "finished" if returncode == 0 else "incomplete",
        "returncode": returncode,
        "elapsed_s": elapsed,
        "reaped_child_user_cpu_s": after.ru_utime - before.ru_utime,
        "reaped_child_system_cpu_s": after.ru_stime - before.ru_stime,
        "child_peak_rss_kib": after.ru_maxrss,
    }
(evidence / "cli-resources.json").write_text(json.dumps(record) + "\n", encoding="utf-8")
raise SystemExit(returncode if returncode >= 0 else 128 - returncode)
PY
```

Check the observer and test exits separately. A launch error leaves timing/CPU/RSS unavailable; a nonzero child exit preserves measured process data as an incomplete batch. If extracting optional MCP evidence use the existing named receipt-only prefix and record pytest's own exit, with no provider calls.

### Acceptance Criteria

Eight native scripted matrix rows reconcile and fixture/verifier gates pass. The native failed-retry total is directly checked without MCP. Mutated count, identity, oracle and missing-cell evidence cannot pass as complete. No mandatory gate may be skipped; separately report unavailable or failed optional corroboration.

### Verification

Inspect exact eight-cell coverage, every per-cell fixture and verifier/oracle binding, and reconciled counts. Check the four negative evidence cases and cost arithmetic. Verify the diff is limited to the named test changes and plan progress.

## Phase Risks and Mitigations

- Rollback: remove the two targeted test changes and withdraw disposable receipts. No journal, checkpoint or product behavior to revert.
- Estimated overhead: 35–65 minutes of operator work; commands individually capped as above. Zero live provider tokens or USD; eight mock cells plus existing tests may report scripted usage.

## Phase Completion Checklist

- Run the bounded gates, retain redacted evidence or record failure, and update only Task 3 on verified completion.
