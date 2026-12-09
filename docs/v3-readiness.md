# V3 client-integration readiness

**Verdict: `UNKNOWN`.**

Every executed V3 gate passed on the named candidate. The verdict is not
`READY` because the real JetBrains Air UI row is `UNVERIFIED`: this run could
not obtain an independently authorized interactive Air agent session. No
observed failure requires `NOT READY`. The production-provider path and the
formal V2 release decision are separate dispositions and were not evaluated
here.

- Scope: V3 client integration — SDK-free CLI, the local Python service, the
  installed MCP stdio adapter, OpenCode, and the PyCharm/Air settings path.
- Candidate: commit `bcdb0f6dc2e43f244895fd44bf9280772e303d3b`
  (tree `b4d2abfa54fb46e9fb749de4e860e7ff49efe1f1`), `uv.lock` SHA-256
  `b27e0f509afce66500f00669b9cfdc77ec7085aee96310c1e2782e01caefb9cb`.
- Runtime: Linux 6.18.66-1-lts, Python 3.12.14, uv 0.13.12, Git 2.56.1,
  installed `mcp` 2.3.0.
- Evidence directory: `/tmp/opencode/lw-v307-evidence-bcdb0f6-clean` (outside
  the checkout; local-only receipts), with a durable copy at
  `$HOME/.local/share/lean-weave/evidence/v3-07-bcdb0f6`. Lanes were executed
  from a clean detached checkout at the candidate commit, so the recorded
  `revision` and provenance match the tested tree. Each evidence ID below is
  bound by SHA-256 in [Evidence binding](#evidence-binding).
- Documentation delta: this report, the README link, and the plan checkboxes
  were added in a docs-only commit after the tested candidate; no executable
  input, release threshold, ADR, or default changed.

This document records a development/compatibility assessment. It is **not** a
V2 retrieval certification, a live release qualification, or a token-savings
claim. See the independent [V2 release runbook](v2-release-evidence.md) and
the dated [V2 readiness](v2-readiness.md) disposition.

## Compatibility matrix

| Row | Scope / versions | Observed statuses and effects | Approvals / isolation | Retries / accounting | Evidence | Status |
|---|---|---|---|---|---|---|
| SDK-free CLI | Default wheel `lean_weave-0.1.0`; `wl` and `lean-weave` aliases; Python 3.12.14 | Both help paths exit 0; `mcp`/`mcp_types` absent; normal imports never populate the SDK or adapter namespaces | Core wheel carries no MCP/ACP transport or grants | Not applicable | `WHEEL-CORE` | PASS |
| CLI/MCP shared review | Six matched profiles over packaged fixtures; `mcp` 2.3.0, protocol `2026-07-28` | Same status taxonomy on both arms: `interrupted/review_pending`, `success/completed`, `failed` (`retry_exhausted` locally), `budget_exhausted`; identical scripted send counts and source delivery | CLI `--approve` token used in memory only; MCP approval in a separate PTY; one managed worktree per arm; origins keep HEAD/status/tracked bytes/index | 5 sends (multi and repair), 4 sends (exhausted repair), 0 sends (budget denial); one workflow retry in both repair rows; no provider retries | `OFFLINE-PARITY`, `WIRE-USAGE` | PASS |
| Installed MCP and controls | Extra wheel; `mcp serve --workspace`; four read tools | Negotiates `2026-07-28`; discovery lists only `approval_status`, `diff`, `result`, `status`; missing ID returns fixed `not_found`; no routing or journal created by reads | Read-only grants only; no arbitrary filesystem/shell tools; bounded local stdio | No workflow send or creation from status reads, keyed replay, conflicts, or terminal reads | `WHEEL-MCP`, `REGRESSION` | PASS |
| OpenCode host | OpenCode v2.4.6, Linux host tuple above; loopback scripted provider | Review start `review_pending`; post-approval `status=success`, bounded `result`, one-entry `diff(truncated=true)`; routing/checkpoint/journal unchanged by read-only run | Host permission grant only; approval remains the separate Lean Weave PTY action | Workflow sends reconciled independently; host-loopback request counts are synthetic host observations | `OPENCODE` | PASS |
| OpenCode interactive reject | OpenCode v2.4.6 mini agent, isolated PTY | Permission prompt names `lean_weave_start`; choosing Reject creates no route or managed worktree and no execution | Rejection in the client UI does not authorize implementation | 2 provider requests, no workflow send | `OPENCODE` | PASS |
| Air settings example via SDK | `docs/examples/jetbrains-air-mcp.json` exercised by the SDK against installed `wl` | Discovery and read-only `status` succeed; this is settings/protocol evidence, not Air execution | Read-only entry, no control grants | No workflow send | `REGRESSION` | PASS |
| Real Air in PyCharm | Installed PyCharm/Air build `PY-263.7307.351` on the host tuple | Not exercised; no tool visibility, approval, decline, reconnect, or disable-before-restart observation | Not observed | Not observed | `AIR` | UNVERIFIED |
| Production DeepSeek provider | Live network/provider path | `DEEPSEEK_API_KEY` unset; all lanes use the scripted offline transport | Not applicable | External model cost `UNAVAILABLE` | — | NOT EVALUATED |

## Matched offline parity

Two independent `prepare_case` arms per profile over the installed fixture
manifests. Both arms share identical `llm`, `workflow`, and `tools` config and
keep the operator config outside the checkout. Every profile passed all
receipt assertions.

| Profile | Fixture / mode | Sends (CLI / MCP) | Prompt / completion / total | Workflow retries | Provider retries | Strict source delivery |
|---|---|---:|---:|---:|---:|---|
| `multi-v1` | `multi_file_feature`, V1 | 5 / 5 | 40 / 30 / 70 | 0 | 0 | 1/2 (`src/app.py`) |
| `multi-v2` | `multi_file_feature`, V2 | 5 / 5 | 40 / 30 / 70 | 0 | 0 | 2/2 |
| `multi-v2-dependencies` | `multi_file_feature`, V2 + dependency coverage | 5 / 5 | 40 / 30 / 70 | 0 | 0 | 2/2 |
| `repair-v1` | `verify_then_repair`, V1 | 5 / 5 | 40 / 30 / 70 | 1 | 0 | 0/1 (V1 baseline) |
| `repair-exhausted-v1` | `verify_then_repair`, `max_retries=1` | 4 / 4 | 32 / 24 / 56 | 1 | 0 | 0/1 |
| `budget-v1` | `budget_exhaustion` | 0 / 0 | unavailable (no dispatch) | 0 | 0 | n/a |

Key observed invariants:

- Before approval there is one pending review route, no implementation send,
  and no tracked worktree write. Pending `resume`, same-key MCP replay
  (`duplicate`, original ID), and changed-description conflict add zero sends
  and leave tracked bytes, routing inventory, checkpoint and journal bytes
  unchanged.
- Successful multi and repair rows deliver the intended files, pass the
  deterministic oracle, keep one isolated worktree, and leave both origins at
  the pinned HEAD with unchanged status, tracked bytes and index digest.
- Exhausted repair keeps the broken `VALUE =` bytes, fails the oracle, and
  records exactly one retry stage. Budget denial reports `budget_exhausted`
  with zero sends and unchanged `src/small.py`.
- Terminal `status`, `result`, `diff(limit=1)`, terminal `resume`, keyed replay
  and conflict/missing/foreign lookups add zero fresh sends. Missing and
  foreign IDs both project as `not_found`.
- Journal reconciliation uses `aggregate_usage(...).totals`: attempts and
  finalized attempts equal the observed transport sends, unresolved and
  contradictory totals are zero, and ordered stage/task segments match.
- Source attribution requires a matching block at or before the first patch
  response (same ordinal is valid). First matching source send / first patch
  ordinal: `multi-v1` `src/app.py` 4 / 4; `multi-v2` `src/config.py` 2 / 2 and
  `src/app.py` 4 / 4. A later-only source block is rejected by the negative
  control.

## Wire and usage measurement

MCP wire bytes were counted at the adapter boundary in the test child
(`len(frame.encode("utf-8")) + 1` on receive, `len(text.encode("utf-8"))` per
successful write). The application payload baseline is compact UTF-8 JSON
(`ensure_ascii=False`, separators `(',', ':')`). Round-trip milliseconds are
descriptive samples including server work; they are not a bare-transport
latency claim.

`multi-v1` start session (one reviewed start):

| Operation | Requests | Request bytes | Reply bytes | Request payload | Reply payload | Request overhead | Reply overhead |
|---|---:|---:|---:|---:|---:|---:|---:|
| `tools/call:start` | 2 | 812 | 974 | 274 | 580 | 538 | 394 |
| `tools/call:status` | 1 | 355 | 434 | 85 | 237 | 270 | 197 |
| `tools/call:resume` | 1 | 355 | 434 | 85 | 237 | 270 | 197 |
| `tools/call:approval_status` | 1 | 364 | 412 | 85 | 215 | 279 | 197 |
| setup `server/discover` | 1 | 246 | 262 | n/a | n/a | n/a | n/a |
| setup `tools/list` | 1 | 241 | 9,913 | n/a | n/a | n/a | n/a |

Session totals: start 2,373 request bytes / 12,429 reply bytes; read-only
inspect reconnect 3,363 / 13,769. `tools/list` dominates setup traffic. The
approval PTY exchange is outside the MCP wire subtotal. Notifications are
counted separately; no uncorrelated or duplicate reply IDs were observed.

Whole-workflow token totals cover plan, implement, verify, and retry through
terminal projection. They are scripted internal gateway usage only; host events
and any external client cost are separate and unmeasured.

## Limits and unsupported behaviour

- The real Air UI was not observed. Its settings example passing through the
  SDK does not prove Air tool visibility, rendering, or approval UX.
- No production-provider call was made; external model cost is `UNAVAILABLE`.
  The scripted HTTP transport cannot establish provider success or spend.
- Checks that execute workspace code still require an injected
  `IsolationBackend`; there is no direct-execution fallback. Fixture checks in
  this run declare `runs_workspace_code: false`.
- MCP bounds are fixed: local stdio only, argument and result byte caps, no
  arbitrary filesystem or shell tools, no HTTP/remote service, and no durable
  job identity. A host death does not leave a durable background job.
- Timeout and cooperative cancel are different: cancel persists intent and may
  settle later; a disconnect creates no marker.
- The open-source CLI/MCP surfaces are text projections; client-specific
  rendering differences beyond the observed OpenCode runs are out of scope.
- This is a development gate. The V2 strategy comparison is not a release
  certification and no token-savings claim is made.

## Evidence binding

Receipts are local-only under `/tmp/opencode/lw-v307-evidence-bcdb0f6-clean`; they are
not committed. SHA-256 values:

| ID | Receipt(s) | SHA-256 |
|---|---|---|
| `OFFLINE-PARITY` | `offline-parity.jsonl` | `7817bc9259189d8caaa619d89db07f4fbf9ff7ac16183c04c040fc02d4a8fa16` |
| `WIRE-USAGE` | `offline-parity.jsonl` (wire/usage fields), `workflow.json` | `7817bc9259189d8caaa619d89db07f4fbf9ff7ac16183c04c040fc02d4a8fa16`, `bc286afdaea9b4396c3c1f095897ec2df984f019e768fc621e938ef2cc37bf2f` |
| `V2-WORKFLOW` | `workflow.json`, `workflow-compare.json`, `workflow-report.txt` | `bc286afdaea9b4396c3c1f095897ec2df984f019e768fc621e938ef2cc37bf2f`, `2063a55541c043ceecb668f29e400e5489fa0de8c4576283c96e05bef7185b54`, `53a60a41c6575ebbece3e11ba7f29d5646d6f1a2671af30680b2830a9dd260d4` |
| `OPENCODE` | `opencode-smoke.log`, `opencode-interactive.log` | `46da5f2cbcb7a80c278c1c33c8fa5f0cf50a217bc122dbe90f372ce30b913d68`, `d01ee22ce0d5ceee9cc812532ee6baed5548e0572b81acf3227e1cfb392d5c12` |
| `AIR` | `client-runs.json` | `2c4aa79fca80fce37a718d072952d58abcb9bb194e4202e2376cf79312bd090e` |
| `WHEEL-CORE` | `wheel-build.log`, `wheel-core-install.log`, `wheel-core-imports.txt`, help logs | see `SHA256SUMS` in the evidence directory |
| `WHEEL-MCP` | `wheel-extra-install.log`, `wheel-extra-imports.txt`, `wheel-extra-sdk.txt` | see `SHA256SUMS` |
| `REGRESSION` | `full-suite.log`, `sdk-free.log`, `task3-offline-fallback.log`, `commands.log` | see `SHA256SUMS` |

Recompute with `sha256sum -c SHA256SUMS` from the receipt directory. The
`SHA256SUMS` file covers all named public receipts above.

## Repeatable command log

Run from the repository root with `TMPDIR=/tmp/opencode`,
`PYTHONDONTWRITEBYTECODE=1`, and `DEEPSEEK_API_KEY`, `OPENAI_API_KEY`,
`LW_OPENCODE_SMOKE`, `LW_OPENCODE_INTERACTIVE`, and `PYTHONPATH` unset.

```sh
# Matched parity receipts
uv run --offline --locked --extra mcp pytest -q -s -m 'not network' \
  tests/adapters/mcp/test_parity.py::test_cli_matches_mcp_review_workflow \
  | sed -n 's/^LW_V307_OFFLINE //p' > "$EVIDENCE/offline-parity.jsonl"

# Usage, journal, context and benchmark policy tests
uv run --offline --locked --extra mcp pytest -q -m 'not network' \
  tests/adapters/mcp/test_parity.py tests/test_cli_stats.py \
  tests/test_metrics_analytics.py tests/test_workflow_telemetry.py \
  tests/workflow/test_context_lifecycle.py::test_v2_fallback_uses_v1_builder_for_no_complete_anchor \
  tests/benchmarks/test_workflow_matrix.py tests/benchmarks/test_workflow_context.py \
  tests/cli/test_feature_context_e2e.py

# V1/V2 development workflow gate
uv run --offline --locked wl benchmark run --suite workflow --variant v1 --variant v2 \
  --repeats 3 --output "$EVIDENCE/workflow.json"
uv run --offline --locked wl benchmark compare "$EVIDENCE/workflow.json" \
  "$EVIDENCE/workflow.json" --axis strategy --baseline-variant v1 \
  --candidate-variant v2 --thresholds benchmarks/validation/v2-08-workflow-thresholds.json \
  --json > "$EVIDENCE/workflow-compare.json"
uv run --offline --locked wl benchmark report "$EVIDENCE/workflow.json"

# Full regression with the MCP extra and test-only spikes
uv run --offline --locked --extra mcp --group spikes pytest -o addopts='' -q -ra \
  -m 'not network'

# SDK-free lane
uv run --offline --locked --isolated --group dev pytest -o addopts='' -q -ra \
  tests/test_cli_mcp.py::test_missing_extra_has_a_fixed_hint tests/test_dependency_policy.py

# Client fallback/discovery/approval checks
uv run --offline --locked --extra mcp pytest -q -ra -m 'not network' \
  tests/adapters/mcp/test_opencode.py tests/adapters/mcp/test_stdio.py \
  tests/adapters/mcp/test_tools.py tests/adapters/mcp/test_approval.py

# Real OpenCode (isolated network namespace; loopback scripted provider)
PY=/absolute/path/to/.venv/bin/python
scratch=$(mktemp -d "${TMPDIR:-/tmp/opencode}/lw-v307-host.XXXXXX")
bwrap --ro-bind / / --bind "$scratch" "$scratch" --dev /dev --proc /proc \
  --unshare-net --die-with-parent -- env TMPDIR="$scratch" \
  PYTHONDONTWRITEBYTECODE=1 LW_OPENCODE_SMOKE=1 "$PY" -m pytest \
  -p no:cacheprovider --basetemp="$scratch/pytest" -ra tests/adapters/mcp/test_opencode.py
scratch=$(mktemp -d "${TMPDIR:-/tmp/opencode}/lw-v307-pty.XXXXXX")
bwrap --ro-bind / / --bind "$scratch" "$scratch" --dev /dev --proc /proc \
  --unshare-net --die-with-parent -- env TMPDIR="$scratch" \
  PYTHONDONTWRITEBYTECODE=1 LW_OPENCODE_SMOKE=1 LW_OPENCODE_INTERACTIVE=1 \
  "$PY" -m pytest -s -p no:cacheprovider --basetemp="$scratch/pytest" -ra \
  tests/adapters/mcp/test_opencode.py::test_opencode_interactive_reject

# Non-editable core/extra wheels (from a scratch directory outside the checkout)
out=$(mktemp -d "${TMPDIR:-/tmp/opencode}/lw-v307-wheel.XXXXXX")
uv build --offline --wheel --out-dir "$out"
uv export --offline --locked --no-default-groups --no-emit-project --no-hashes -o "$out/core.txt"
uv export --offline --locked --no-default-groups --no-emit-project --no-hashes --extra mcp -o "$out/mcp.txt"
wheel=$(find "$out" -maxdepth 1 -name 'lean_weave-*.whl')
uv venv --offline --python 3.12 "$out/core"
uv venv --offline --python 3.12 "$out/extra"
uv pip install --offline --python "$out/core/bin/python" -c "$out/core.txt" "$wheel"
uv pip install --offline --python "$out/extra/bin/python" -c "$out/mcp.txt" "${wheel}[mcp]"
cd "$out" && ./core/bin/wl --help && ./core/bin/lean-weave --help
cd "$out" && ./extra/bin/wl --help && ./extra/bin/lean-weave --help
```

Observed results on the candidate:

| Command group | Result |
|---|---|
| Receipt lane | 6/6 profiles `PASS` |
| Usage/context/benchmark tests | 48 passed |
| Workflow benchmark | 54 rows, incomplete `false`, comparable `true`, `failed_gates: []` |
| Full suite | 1,477 passed, 6 skipped (optional host + SDK-absent cases) |
| SDK-free lane | 12 passed |
| Client fallback lane | 56 passed, 5 skipped (real-host opt-ins) |
| OpenCode smoke | 5 passed, 1 skipped (interactive opt-in) |
| OpenCode interactive reject | 1 passed |
| Wheel core/extra | build/export/install/help/import/SDK checks exit 0 |
| Child early-exit control | bounded `parity evidence missing` failure in 0.505 s |

## Related operator documentation

- [Local MCP adapter](mcp.md)
- [Integration API](integration-api.md)
- [OpenCode client](opencode.md)
- [JetBrains Air in PyCharm](air-in-pycharm.md)
- [Worktree workflow](worktree-workflow.md)
- [Benchmarks](benchmarks.md)
- [V2 release evidence](v2-release-evidence.md)
