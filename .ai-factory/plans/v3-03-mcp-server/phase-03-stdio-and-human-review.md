# Phase 03: Local stdio and human review

Plan: [index.md](index.md)  
Tasks: 4–5  
Depends on: Phase 2 / Task 3

## Objective

Run the tool table over MCP stdio and provide a separate terminal action for a human to review and decide. Prove the separation, including under concurrent calls and disconnects.

## Current-Code Evidence

| Path | Symbols / behavior |
|---|---|
| `src/lean_weave/cli/app.py`, `cli/__init__.py`, `logging_setup.py` | Lazy Typer wiring, `SafeGroup` and redacted stderr, both existing aliases. |
| Installed MCP 2.3.0 | `Server.run` and `stdio_server` accept transport streams. The stock stdio reader consumes whole lines and the stock stdout wrapper can wait on a blocking pipe. SDK `JSONRPCDispatcher._dispatch_request` spawns before tool code runs and uses `coerce_request_id` to correlate numeric strings and integers; `ServerMessageMetadata.on_request_unanswered` signals cancellation settlement without a reply. |
| `src/lean_weave/integration/service.py` | `WorkspaceScope`/`FeatureService` bind and revalidate checkout/Git/config identity; public calls are synchronous. `resume`, `cancel`, `review_challenge`, and `decide_review` already own durable semantics. |
| `tests/integration/test_timeouts.py`, `test_cli_parity.py` | Existing blocked-provider/cancel and cross-client review tests. The legacy approval CLI works with keyed routes but does not enforce the strict digest on decision or present the same full projection. |

## Files to Change

| Path | Action | Responsibility |
|---|---|---|
| `src/lean_weave/cli/app.py`, `src/lean_weave/cli/commands/mcp.py` | Register / create | Add lazy `mcp serve` and `mcp approve` subcommands with explicit launch inputs. Config/help and defaults stay lazy and offline. |
| `src/lean_weave/adapters/mcp/server.py` | Create | Build official low-level server, invoke tools with bounded service slots, publish safe error/log mapping. |
| `src/lean_weave/adapters/mcp/stdio.py` | Create | Own diverted descriptors, bounded pipe input/output and pending protocol request accounting around the SDK streams. |
| `src/lean_weave/adapters/mcp/approval.py` | Create | SDK-free, trusted interactive challenge presentation and strict decision. No new approval policy or persistent state. |
| `tests/adapters/mcp/test_stdio.py`, `tests/adapters/mcp/test_approval.py` | Create | Subprocess wire tests plus dedicated controlled-terminal approval tests. Test harnesses and scripted injection live in these test paths only. |

## Task 4: Serve bounded synchronous requests over stdio

### Implementation Steps

1. `wl mcp serve --workspace PATH [--operator-config PATH] [--allow-start] [--allow-resume] [--allow-cancel]`: require an explicit absolute canonical Git top-level path, pass it as entered to `WorkspaceScope` for validation, and grant `read` plus only explicitly selected `start_review`, `resume`, and `cancel`. Require explicit operator config when allowing start/resume; pass it to the same service validation, with no search in `cwd` or `.lean-weave`. Reject a parent `--config` for these commands to avoid ambiguity. No approval, auto-start, backend or shell selection flag. Standalone CLI passes no isolation backend; existing service rejection of workspace-executing checks without a trusted backend stays in force. Start is review-only; an explicitly granted resume may continue previously authorized work. Do not print a launch banner, import the SDK under CLI/help or imports, or implicitly start a server. Catch missing/broken optional SDK at actual launch, with a fixed stderr error and nonzero exit; include the `[mcp]` install hint only when SDK is absent. Both aliases share behavior.
2. Use `Server("lean-weave", version=<installed Lean Weave version>, on_list_tools=..., on_call_tool=...)` and `Server.run(reader, writer, server.create_initialization_options())` inside `stdio_server`. Let the SDK own protocol serialization, dispatch, and its version ladder. Do not register additional resources, prompts, notifications, input-required turns, roots/sampling/elicitation, or HTTP. Do not claim or implement legacy support; modern clients use `server/discover` with per-request protocol `_meta`, then `tools/list` and `tools/call`. The SDK's incidental legacy fallback is not an adapter compatibility promise. Add an explicit legacy initialization test only if an approved client requirement calls for it.
3. Give `stdio_server` explicit input and output streams. Require Linux pipe/FIFO stdin and stdout; duplicate fd 0 and fd 1 non-inheritably and fail before serving if isolation fails. Divert fd 0 to `/dev/null` and fd 1 to stderr so application or child output cannot enter the wire. On the private input fd use nonblocking reads in chunks of at most 4 KiB with `anyio.wait_readable`, retaining at most a 128 KiB frame (excluding LF) plus a chunk. Strictly decode UTF-8 and use the SDK envelope validator; close on invalid, oversize or unterminated input without relaying parser diagnostics. Bound string IDs to 128 UTF-8 bytes and integer IDs to the signed JSON safe-integer range. On the private output fd write SDK-generated UTF-8 lines by nonblocking partial writes and `anyio.wait_writable`, with one five-second total deadline per frame, including partial writes. EPIPE or expiry closes admissions and cancels the transport scope; no blocking file-write thread or fallback to raw stdout. Restore original fd flags and descriptors only after SDK transport tasks finish, including when startup fails midway.
4. Bound SDK work before dispatch, separately from the service slots. Wrap the typed SDK receive stream passed to `Server.run`: maintain at most 16 outstanding request IDs, comparing IDs with the pinned SDK's `coerce_request_id` so numeric equivalents collide. Reserve before forwarding a request (including discover, list and errors); close with a fixed diagnostic on collision or overflow. Only forward one `notifications/cancelled` per currently outstanding ID; discard unrelated notifications and unsolicited responses, since this server sends no requests to the client. No additional notification handling is required for modern clients. Delegate stream context entry/exit and `aclose` to the SDK streams. Release on reply handoff to the SDK's zero-buffer writer (which holds at most one additional frame), or when `ServerMessageMetadata.on_request_unanswered` signals that a cancelled request has actually settled; a cancellation message alone never releases capacity. Make release idempotent and discard remaining connection-local bookkeeping at teardown. Use the same write delegate to sanitize SDK-generated `JSONRPCError`: keep the bounded correlation ID and standard error code, use fixed messages, and strip reflected details. For unsupported versions preserve only SDK-owned supported revisions. Leave successful frames and tool-level errors unchanged. Keep JSON-RPC serialization, request routing, and protocol cancellation in the SDK.
5. Keep the event loop responsive with `anyio.to_thread.run_sync(..., abandon_on_cancel=False)` only for in-flight synchronous service calls. Use non-waiting AnyIO capacity gates: one shared execution slot for start/resume, one inspection slot for status/result/diff/approval status, and a separate cancel slot. Acquire immediately or return fixed `busy`; never queue work. Release only when the call returns/raises, including when the request awaiter is cancelled. Discovery reads precomputed metadata. No separate task survives the server lifetime and no durable execution is advertised.
6. No aggregate deadline or caller timeout field. Bound operations by existing Git command timeouts, configured DeepSeek timeout/retries, verification check/batch limits, driver iteration and workflow budgets. Document client wait (for example 120 seconds, chosen by operator) as a response deadline only. Once EOF or broken output is observed, close admissions for the connection; protocol cancellation applies only to the corresponding request. Wait for admitted service calls to unwind during orderly close, suppress late replies when the channel is gone, and never publish a cancel marker or replay a request automatically. Hard host termination may interrupt work; inspect existing records by ID, or reissue only the same keyed start to resolve unknown admission. Explicit cancel in its reserved slot delegates to the service and reports intent or terminal state without inventing a transition.

### Requirement Evidence, Errors and Logging

Original Request Protocol and Execution semantics, required work 1–3 and 5–6; ADR-005 §§1–8; `docs/integration-api.md` §§Resume and cancel, Synchronous semantics and limits. For the dedicated serving process configure stderr via `logging_setup`; admit only fixed adapter/launcher outcome messages to the served stderr handler. Suppress SDK/SDK-type stack traces and default logger propagation there (isolated server process only). Treat a broken pipe during shutdown as disconnect; no exception groups or error bodies containing raw input. Log fixed launch, busy, refuse, close and unexpected-failure codes, lengths/durations and no payloads. External trusted checks remain subject to existing captured-output policy.

### Tests, Verification and Acceptance

Run the CLI, logging and dependency-policy tests in the exact SDK-free source lane specified in Phase 4. Run the following targeted SDK tests from a separate environment:

```sh
lanes=$(mktemp -d /tmp/opencode/lean-weave-v303-stdio.XXXXXX)
unshare --user --map-root-user --net -- \
  env -u DEEPSEEK_API_KEY UV_PROJECT_ENVIRONMENT="$lanes/mcp" \
  uv run --offline --locked --exact --python 3.12 --extra mcp \
  pytest -q tests/adapters/mcp/test_stdio.py
```

- Run the actual Typer command in a subprocess with pipes, and use the pinned SDK client to prove `2026-07-28` discovery (wire-observe `server/discover`, no `initialize`), list exact granted tools and invoke at least status against a real fixture. Test raw modern framing separately (bounded reads across chunks, invalid UTF-8/JSON, oversized frames/args/ID, bad versions, schema coercion, unknown methods/tools, extra authority fields, sensitive canaries in parameters and SDK errors, oversized projections). For valid frames every stdout line is JSON-RPC; rejected transport frames close cleanly with no canary or traceback on either stream. No inherited child stdout enters the protocol channel.
- Gate provider I/O in an injected service in a test-only subprocess. Within a 5-second test watchdog show a competing execution quickly returns `busy`, status and explicit cancel are responsive, and no more than three service calls run concurrently. After explicit cancel a marker exists; after protocol cancellation, client read timeout, EOF mid-call or broken output alone no marker exists. Release the barrier and assert orderly exit within 5 seconds, no duplicate route or extra provider sends, and status or same-key replay can recover the outcome. Terminate a disposable host mid-call and assert bytes/status are owned by existing recovery semantics; do not expect successful completion or automatic retry. Reject wrong/foreign workspace without reads beyond service admission; test help/no SDK imports and fixed missing-extra errors with zero stdout for failed startup.
- Test 16-slot admission and release against the typed stream wrappers and real pipes: overlap numeric-equivalent IDs while the first is gated, prove the second never dispatches, and verify cancellation keeps its slot until the gated call unwinds. Fill a disposable output pipe without draining it, leave input open, and verify the five-second write limit closes admission and permits exit once admitted work returns. Exercise the 17th outstanding request separately with a stalled writer and confirm bounded pending work with no extra service effects. Test partial-write bytes/newline integrity and no output when descriptor diversion fails. Assert exit within two seconds after the write deadline/work-release boundary in this test, not within five seconds from provider start.
- All subprocesses inherit the network-isolated test namespace. If runner forbids namespaces, use an equivalent Linux no-network container/runner and record it; do not silently waive this check. No tool processing opens a listener, invokes a shell, or directly invokes a model.

## Task 5: Require an independent human review decision

### Implementation Steps

1. `wl mcp approve FEATURE_ID --workspace PATH --operator-config PATH` is a separate operator-owned process with a fresh service, grants exactly `approve` and `resume`, and no MCP SDK required. There is no approve tool, automatic invocation, prompt bridge, request-state token exchange, or code link from server dispatch. Require foreground owning terminal access via `/dev/tty` (verify controlling TTY and foreground process group); never read confirmation from stdin or accept a bypass flag. The operator must launch this from a terminal they control and do not delegate to the MCP client. A same-user agent that also controls a shell/PTY is outside this trust boundary; TTY checks are not authentication.
2. Call `review_challenge`; present the full goal, effective testing setting, tasks in order with IDs/titles/descriptions, file paths and dependencies. Render as labeled ASCII-safe JSON, escaping controls and Unicode, including terminal/bidi controls. Keep the exact digest/token private in memory. Flush the presentation to the controlling terminal, recheck the foreground process group, then discard pending terminal input with `termios.tcflush(fd, termios.TCIFLUSH)` before printing and flushing the prompt. A failed display, foreground check, or flush prevents decision. Read one line with a 256-byte limit; remove only its final LF and require exact ASCII `approve <feature_id>`. EOF, oversize, decline and interruption send no decision. Recheck foreground ownership before calling `decide_review` once with that challenge's feature ID, token and digest; display only the resulting fixed-code status. Do not pass credentials via args/env or print them. Existing `wl resume --approve` remains available and unchanged.
3. Service detects stale binding, conflicting lease, unavailable challenge and consumed gates. Fail closed and exit with a fixed stderr error on service failure; never request a new challenge or retry automatically. Decline leaves the pending gate untouched. Approval may synchronously continue execution through the service; the wait/unknown-outcome policy is the same as for other service callers.

### Requirement Evidence, Logging, Tests and Acceptance

Original Request Approval semantics and required work 3–4; ADR-005 §7; `FeatureService.review_challenge` and `.decide_review`; v3-02 Phase 3 Task 5. Log only static event/outcome names to stderr, never the plan, digest, token, exact confirmation string, IDs or validation input.

```sh
lane=$(mktemp -d /tmp/opencode/lean-weave-v303-approval.XXXXXX)
unshare --user --map-root-user --net -- \
  env -u DEEPSEEK_API_KEY UV_PROJECT_ENVIRONMENT="$lane/core" \
  uv run --offline --locked --exact --python 3.12 pytest -q \
  tests/adapters/mcp/test_approval.py tests/integration/test_control.py tests/integration/test_cli_parity.py
```

- Linux subprocess tests: no tty/piped confirmation, terminal EOF, declined, oversized input, control/Unicode canaries and strict foreground tty flow. Synchronize a PTY test before challenge display and enqueue the otherwise exact confirmation; fail if a decision occurs on that input, then confirm that a fresh line sent after the prompt yields one decision. Use barriers or observable output, not sleeps. Verify loss of foreground ownership or flush failure prevents decision. Test actual pending review with scripted provider, stale plan/binding between display and confirmation, competing approvals and replay refusal; no extra send or acceptance for refusal. Verify no token/digest escapes terminal display, stdout/stderr or model-facing responses.
- Pass: operator approval is possible through the new strict command, yet request input, transport metadata, shell passthrough and untrusted MCP calls have zero authority to exercise it. Pending resume retains the existing approval gate and yields zero implementation calls.

## Phase Risks and Rollback

SDK/version and fd teardown behavior can affect EOF; require real pipe tests, including hold-open input with closed output and blocked provider I/O. A terminal controlled by an agent cannot supply independent consent; document that deployment boundary. Roll back by stopping the stdio host and removing the new CLI registration and adapter files for this phase. Retain existing keyed route readers, worktrees, approvals and ledgers.

## Phase Completion Checklist

Both tasks satisfy the installed and offline checks; record failures and remaining limits, and update only [index.md](index.md).
