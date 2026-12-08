# Phase 3: Real-client acceptance and workflow evidence

Plan: [index.md](index.md)
Tasks: 5–6
Depends on: Phases 1–2.

## Objective

Prove actual OpenCode discovery, tool use, permission rejection and recovery against the existing Lean Weave adapter, and show where workflow accounting and host overhead come from. Provide an SDK-client fallback with explicit coverage limits.

## Current-Code Evidence

| Path | Symbols / evidence | Why it matters |
|---|---|---|
| `tests/adapters/mcp/test_stdio.py` | `_review_feature`, real CLI fixture, `test_busy_status_cancel_matrix_and_same_key_replay` | Existing SDK-client fallback and loss/replay oracle; use a real Git checkout with a managed feature. |
| `tests/adapters/mcp/test_parity.py`, `tests/adapters/mcp/_parity_child.py` | `_config`, `_run_service_child`, `_run_approval_child`, `_assert_matched_arm`, `_journal_evidence`, `main_child` serve/approve modes | Reuse real CLI/PTY, installed fixture manifests, scripted DeepSeek gateway and paired complete workflow. No new fixture corpus, benchmark runner, or provider ledger. |
| `src/lean_weave/benchmark/offline.py`, `src/lean_weave/context/render.py`, `src/lean_weave/context/packing_tokens.py` | `ScriptedTransport`, `ContentShadow`, `_render_excerpts`, `render_source` | Observe pre-send prompt input in test memory and attribute required content under the actual source path. |
| `docs/benchmarks.md`, `docs/v2-release-evidence.md` | Comparison eligibility, operator-owned release protocol | Evidence from this phase is development/client parity only, even when both oracles pass. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `tests/adapters/mcp/test_opencode.py` | Create | Opt-in real-client smoke scenarios using the tracked config example, installed CLI, and existing fixture/parity helpers. |
| `tests/adapters/mcp/_opencode_host.py` | Create | Test-only private host process and loopback scripted chat fixture. No product HTTP, dependency, API hook or OpenCode SDK. |
| `tests/adapters/mcp/_parity_child.py` | Modify | Add bounded boolean/digest coverage evidence for path-attributed pre-edit source; keep the existing scripted gateway and separate approval process. |
| `tests/adapters/mcp/test_parity.py` | Modify | Assert per-task source coverage and reuse the existing comparative evidence for the real-client arm. Preserve existing default/opt-in, repair and interrupted regressions. |
| `docs/opencode.md` | Modify | Finalize reproducible commands, UI limitations observed on the installed client and separate host/workflow measurement instructions. |

## Task 5: Exercise real OpenCode discovery, permissions and reconnect

### Intent

Verify the host transports and presents the existing tool contracts. Keep genuine interoperability failures visible when OpenCode is installed.

### Implementation Steps

1. In `_opencode_host.py`, give the host and all CLI clients the same allowlisted environment, scratch HOME/XDG paths, per-instance DB and ephemeral `OPENCODE_PASSWORD` (never argv or logs). Start `opencode serve --hostname 127.0.0.1 --port PORT` in the canonical fixture checkout. Resolve OpenCode from `PATH` and record its version. Use the `wl` console script beside the pytest environment's `sys.executable`, or an absolute `LW_OPENCODE_WL` override for installed-wheel smoke; require it to be executable. The generic `installed_wl()` helper may fall back to `uv run`, which would sync inside isolation, so do not use that fallback here. Allocate the test provider port with bind to port 0; select a separate candidate host port, bound the readiness check to 15 seconds, and allow one retry only for a confirmed address-in-use startup failure. Confirm readiness with authenticated `opencode mcp list --server URL` against the same checkout; allow an initial empty list or `pending` until the deadline and require `connected` for an enabled launch. Then use `opencode run --server URL --agent lean-weave-client --model fixture/fixture --format json`. Only loopback is available. Keep provider/host settings in disposable copies, no shared OpenCode service.
2. Drive host requests with a small stdlib `ThreadingHTTPServer` on `127.0.0.1` implementing only `POST /v1/chat/completions` for the documented `@opencode/ai/providers/openai-compatible` test provider. Return fixed streaming chat-completion chunks: optional no-tool title/maintenance text, one scripted native `tool_calls` delta, then terminal text after receipt of the tool result. Include synthetic usage with a final chunk and `[DONE]`; cap exchange counts and bytes and reject unexpected paths, tool names and payload shapes. Observe declared tools, invocation events, and the follow-up tool result; do not log host messages or treat fixture usage as measured model spend. Keep this loopback fixture and config overlay in tests only.
3. Read the tracked `docs/examples/opencode.jsonc` as strict JSON. Check the disabled state, then enable the temporary copy using the real `wl` console script and a canonical fixture checkout from `_review_feature`. Assert actual connection, exactly the four prefixed read tools, visible structured `review_pending`, an empty pre-edit diff, bounded pending result and a missing-feature error. Assert the provider-facing tool catalog omits native `read`, `edit`, `shell`, `subagent` and execution alternatives; script a fixed harmless native action (e.g. read a fixture canary) and assert no tool dispatch or canary is returned. Verify pending outputs do not expose raw source, absolute paths or approval fields, and that a tool error cannot be mistaken for a successful feature outcome. If OpenCode renders only fixed text or drops `isError` in its event, retain the existing envelope and record the exact observed limitation for Task 6's guide.
4. On a separate fixture use `_parity_child.py` with its existing explicit grants and scripted Lean Weave provider as the test launch (which invokes `wl mcp serve` through the CLI). Assert the production example orders the broad deny before the four `allow` and the three `ask` rules. Check real rejection using a temporary `deny` override on `lean_weave_start`, with the host fixture attempting that exact tool: it must be absent or blocked with zero admission and zero provider sends. Add `test_opencode_interactive_reject`, additionally gated by `LW_OPENCODE_INTERACTIVE=1`: under `pytest -s` and a controlling terminal, launch `opencode mini --server URL --agent lean-weave-client --model fixture/fixture --prompt "Request the scripted review start"` with inherited terminal handles and a 120-second timeout. The operator selects Reject and exits mini; check that the host requested the start but no route/worktree or provider send was created. Record the observed prompt/choice separately from the automatic denial test. Restrict a separate affirmative test instance with a temporary exact `allow` only for the fixture's start; do not use `--auto` or change the checked-in `ask`. Submit the manifest's intent, `"review"` and the predeclared stable key; assert the tool call contains exactly these fields, starts one feature and returns a review gate. Shut down the host and relaunch it on the same checkout; manual replay with identical arguments returns `duplicate`, matching feature ID, one routing record and one managed worktree. An altered description with that key gives a conflict and no new dispatch. Reuse Task 3 for transport loss during active execution; the host restart check demonstrates client recovery of the actual persisted gate.
5. Before approving, reuse the existing PTY decline behavior from `test_approval.py` against the real-host-created feature; assert OpenCode still reports the pending review and no implementation send or write occurred. Task 5 completes at the pending gate. Task 6 independently approves a matching fixture and checks post-approval snapshots. Use `test_tools.py` and `test_stdio.py` for raw wire error codes, oversized arguments/results, malformed frames and transport bounds.

### Required Interfaces and Contracts

Test selector: `LW_OPENCODE_SMOKE=1`. Without it, only the real-host lane is skipped and the isolated SDK lane remains active; with it, a missing binary is an explicit prerequisite failure for the real lane. Both lanes use Linux, the existing modern SDK extra, bounded subprocess timeouts and synthetic data. If the installed binary fails negotiation/discovery or cannot use the approved example, mark real compatibility failed; fallback cannot convert that to a pass. No unsupported client or undocumented API is a product prerequisite.

### Requirement Evidence

OpenCode V2 docs on CLI, providers, MCP and permissions; ADR-005 §§5–8; `docs/mcp.md` on review, capabilities, moderation of content and disconnect. SDK fallback checks the same wire rather than claiming OpenCode-specific permission or display behavior.

### Error Handling and Logging

Redact host test output to version, duration, status, accepted tool names, count and fixed errors. Clean up and reap the private host, scripted endpoint and child in `finally`. A login prompt, attempt to use a non-loopback endpoint, disproportionate tool payload or wrong normalized tool name fails the smoke.

### Tests

- Fallback: `uv run --offline --locked --extra mcp pytest -ra tests/adapters/mcp/test_stdio.py tests/adapters/mcp/test_tools.py tests/adapters/mcp/test_approval.py tests/integration/test_start.py`.
- Real host: prepare the locked `[mcp]` environment before isolation (`uv sync --offline --locked --extra mcp`). Resolve `opencode` from `PATH`, set `PY` to the absolute pytest environment Python, and create `scratch=$(mktemp -d /tmp/opencode/wl-client.XXXXXX)`. From the repo root run `bwrap --ro-bind / / --bind "$scratch" "$scratch" --dev /dev --proc /proc --unshare-net --die-with-parent -- env TMPDIR="$scratch" PYTHONDONTWRITEBYTECODE=1 LW_OPENCODE_SMOKE=1 "$PY" -m pytest -p no:cacheprovider --basetemp="$scratch/pytest" -ra tests/adapters/mcp/test_opencode.py`. The project and installed tools are read-only. HOME/XDG and fixture worktrees must remain under the writable scratch directory; no `uv` sync inside the namespace.
- Actual Reject UX from a foreground terminal: same isolated command with a fresh scratch directory; pass `LW_OPENCODE_INTERACTIVE=1`, `-s` and selector `tests/adapters/mcp/test_opencode.py::test_opencode_interactive_reject`. Preserve inherited foreground TTY handles. Record a missing terminal or namespace prerequisite as not run, separate from a client failure.
- Run a read-only smoke against `wl` from a non-editable `[mcp]` wheel as in v3-03; repeat `wl --help` and `lean-weave --help` from an SDK-free core wheel. No dependency/lock changes.

### Acceptance Criteria

Installed host connects and actually invokes Lean Weave tools; read-only catalog is exact. No start on denial, no approval from MCP, one feature/route/worktree for same-key starts across reconnect, and no hidden job or retry. Host-visible results and failure limitations are accurately documented; raw MCP bounds and stable errors pass the fallback.

### Verification

Run the real-client and fallback commands. Record version and actual host subprocess result separately from SDK-only proof, with the reason for every skip or unsupported lane.

## Task 6: Demonstrate complete-workflow parity and account for host overhead

### Intent

Distinguish internal engineering parity from additional host model work and from independent V2 release certification.

**Rebase note (2026-12-08):** This task now treats the observed default-V1
source behavior as a compatibility baseline instead of requiring complete V1
source delivery. The opt-in V2 arm keeps the strict source-coverage gate. This
is a scope correction only: it does not change V1/V2 retrieval, packing,
dependency ranking, context budgets, release gates, or the V1 default.

### Implementation Steps

1. In `test_opencode.py`, reuse Task 5's fixture helpers to start a fresh `multi_file_feature` at default V1; do not share state across test cases. Run the direct `FeatureService` arm via `_run_service_child`; finish the host arm through `_run_approval_child` and use `_assert_matched_arm`/`_assert_outputs`. Match fixture manifest/tree, verifier, budgets, mode and scripted completions; vary only client. Place the OpenCode project config in the disposable origin after its pinned commit; do not commit it into the fixture. Verify both origin HEADs and tracked bytes are unchanged. Compare outputs, verification outcomes, stage/task order, settled attempts, prompt/completion/reasoning counters, charge, estimates and exact retry count.
   - **V1 compatibility baseline:** `multi_file_feature` delivers path-attributed source for `src/app.py` only (1/2; `src/config.py` has no symbol range) and `verify_then_repair` delivers none (0/1; `src/marker.py` has no symbol range). Symbol-less files represented only by repository-map rows or digests never count as delivered source. The OpenCode integration must preserve these exact results without regression; do not claim complete V1 source coverage.
   - **Opt-in V2 requirement:** the existing `multi_file_feature` V2 arm must remain 2/2 with exact source path, exact inclusive line ranges and delivered-byte correspondence for `src/config.py` and `src/app.py`. Map rows, digests and metadata never count. Do not invent V2 expectations for additional cases without separately verifying them.
   - After terminal approval, inspect `status`, `result` and `diff` through OpenCode without starting again: require terminal success, the expected verification result, and one sorted relative path entry plus `truncated=true` for `diff` with `limit: 1` on the two edited files. Assert these reads, replay and approval-status queries add zero gateway sends. Update `docs/opencode.md` with the observed pending/terminal views, V1 source-coverage baseline, failure rendering and rejection/restart findings from Tasks 5–6.
2. In `_parity_child.py`, capture response ordinals and patch targets by inspecting the fixture's ordered completion dictionaries before `ScriptedTransport` consumes the list. For each `apply_patch` tool call, decode `function.arguments` and record the exact `path` at that response ordinal; never infer the target from request text or a hard-coded call index. Assert planned, observed and settled counts agree on complete arms; retain partial evidence for the interrupted arm without treating unserved steps as sends. Against the immutable fixture snapshot, verify that each candidate source block's exact header path and inclusive line interval agree with its text and include the marker: V1 `SOURCE EXCERPTS (untrusted)` plus per-excerpt terminating marker; V2 `<source_fragments>` plus per-fragment headers. Use fixture text with the renderer's newline framing, not a substring of the entire request. Ignore map, task text, tool replay and provenance aliases. Retain only match flags or digests and ordinals.
   - For the **V1 baseline**, align journal stage/task segments with the first patch response for that task/path or an earlier same-task implementation request, then assert the observed compatibility result: `multi_file_feature` = 1/2 with only `(2, src/app.py)` and `verify_then_repair` = 0/1. These are explicit passing baseline assertions, not xfails; a symbol-less file delivered only as a map row or digest is not coverage.
   - For the **opt-in V2 arm**, require 2/2 for `(1, src/config.py)` and `(2, src/app.py)` with exact path, inclusive range and delivered-byte correspondence. Do not infer additional V2 case results.
   - Report first-implementation-send coverage as a separate metric. Add negative controls for map-only, wrong path, mismatched span bytes and a correct block arriving after the first patch. Retain the existing repair correctness/stage oracle and SDK parity variants (V1, V2, dependency mode and interrupted). Missing V2 coverage fails the check; V1 baseline drift also fails without changing production retrieval or its denominator.
3. Document offline counters as **scripted**, with exact coverage numerator/denominator and the complete workflow (including retries where applicable). Report Lean Weave workflow usage from the journal or `wl stats --json feature FEATURE_ID`; use existing missing-usage/partial semantics. For host counters, record OpenCode version, provider/model, session or isolated project scope, and `opencode run --format json` `step_finish` usage and/or `opencode stats --project . --cost --models --json` from a dedicated project. Step events may omit auxiliary calls (the local probe saw a non-tool host request before the tool-bearing request); if total host usage does not cover them, mark the full host total partial or unavailable. The loopback harness can count every local request and distinguish tool turns from auxiliary calls. Never add cache/reasoning subsets to totals twice; avoid summing different conventions. Do not claim host tokens are zero when missing.
4. Live measurement is optional and requires separate operator-authorized dispatch. Only compare paired complete correct arms with matched revision, fixture, mode, verification, provider conditions and full usage coverage. Disclose per-arm host overhead separately and any unavailable metric; retain failed/incomplete pairs. Do not change V2 release thresholds, evidence, blind schedule, ADRs or runtime defaults.

### Required Interfaces and Contracts

Evidence uses existing `manifest`, `ScriptedTransport`, terminal approval, `reporting_snapshot`/`wl stats` and fixture oracles. No new runtime metrics, stores, third workflow runner or release verdict. Coverage is B/N for actual delivered source attributed to its required path and task; return no source data in MCP.

### Requirement Evidence

v3-02/v3-03 parity plans and their actual tests; `docs/benchmarks.md` comparison eligibility and missing usage; `docs/v2-release-evidence.md` independent freeze/offline/blind/live gates; ADR-002 and ADR-005 compatibility decisions.

### Error Handling and Logging

Only emit version, fixture/case, stage/task/path identifiers and aggregate counts. A failed oracle, extra send, incomplete pairing, unproved required V2 coverage or V1 baseline drift fails the applicable client gate. Distinguish expected synthetic accounting from provider-reported measurements. Do not retain prompts, review text, credentials, worktree absolute paths or full host transcripts as evidence.

### Tests

`uv run --offline --locked --extra mcp pytest -ra tests/adapters/mcp/test_parity.py tests/integration/test_cli_parity.py tests/test_dependency_policy.py tests/benchmarks`, plus the real-client command in Task 5. Run the interactive mini rejection under a controlled PTY with `LW_OPENCODE_SMOKE=1 LW_OPENCODE_INTERACTIVE=1`; record it as NOT VERIFIED with manual steps if the PTY lane cannot run. Run the full extra lane with `uv run --offline --locked --extra mcp pytest -ra`; run the core dependency and missing-SDK checks in a separate environment without the optional extra. Run `uv lock --check` and `git diff --check`.

### Acceptance Criteria

Default host/direct multi-file arms produce both expected edits, both pass the deterministic oracle, and workflow attempt/order/token deltas are zero in the paired scripted run. The V1 compatibility baseline is preserved exactly: `multi_file_feature` 1/2 (`src/app.py` only) and `verify_then_repair` 0/1; no complete-V1 source claim is made. The opt-in V2 `multi_file_feature` arm is 2/2 with exact path/range/byte correspondence, and negative controls for map-only, wrong path, mismatched span bytes and later blocks fail coverage. SDK verify-and-repair exercises an internal `retry` and ends at `VALUE = 2`; interrupted evidence is partial. Host overhead is separately labeled measured/scripted/partial/unavailable, and no release or savings claim is inferred.

### Verification

Record exact commands, version, lane outcomes and coverage/counts in the plan verification log. Reuse current release tooling only through its documented operator procedure; these phase results cannot substitute for approved clean builds, pinned offline gates, sealed holdouts or live disposition.

## Phase Risks and Mitigations

- Host behavior and framing can evolve independently. Test the actual installed binary and pinned protocol; keep the fallback explicitly separate from the version-specific verdict.
- Fixture provider requests can be mistaken for model usage. Record provenance and auxiliary requests separately; missing coverage prevents a total/savings claim.
- **Rollback:** remove only the new client test and documentation changes and revert test-only coverage changes if needed. The host is disposable; no Lean Weave state, runtime defaults or release artifacts need migrating.

## Phase Completion Checklist

- Fallback, real-host smoke where installed, permission rejection, reconnect, paired oracles, safety and regression checks are recorded; discrepancies are explicit.
- Update Tasks 5–6 in `index.md` after their checks pass.
