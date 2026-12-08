# Phase 1: Local stdio compatibility

Plan: [index.md](index.md)
Tasks: 1–3
Depends on: delivered v3-02 and v3-03.

## Objective

Keep one local MCP transport and make its bounded descriptor handling work with the installed OpenCode subprocess launcher. Prove pipe compatibility and recovery before publishing the client configuration.

## Current-Code Evidence

| Path | Symbols / evidence | Why it matters |
|---|---|---|
| `src/lean_weave/adapters/mcp/stdio.py` | `_require_pipe`, `open_transport`, `BoundedPipeReader`, `BoundedPipeWriter`, `BoundedRequestStream` | FIFO-only admission rejects the observed OpenCode fd 0/1. The byte stream implementation already supplies bounds and private wire descriptors. |
| `src/lean_weave/adapters/mcp/server.py` | `_serve`, `_call_tool_result`, `build_server` | The SDK negotiates modern MCP; one slot each for execution, inspection and explicit cancellation. Existing sync worker calls are not abandoned on protocol cancellation. |
| `tests/adapters/mcp/test_stdio.py`, `tests/adapters/mcp/_stdio_child.py` | `_cli_params`, `_child_env`, gated provider, fixture discovery/replay/cancel tests | Reuse the real entry point, SDK client, Git fixture and existing barriers. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `src/lean_weave/adapters/mcp/stdio.py` | Modify | Admit the observed inherited local stream sockets alongside FIFO stdio; preserve descriptor, framing and write-deadline guarantees. |
| `tests/adapters/mcp/test_stdio.py` | Modify | Add socketpair and descriptor-safety regressions and exercise the missing active transport-loss cases. |
| `tests/adapters/mcp/_stdio_child.py` | Modify | If needed by the active-loss cases, emit one test-only completion signal via a fixture file after releasing the existing gated provider. |
| `tests/adapters/mcp/_wire_probe.py` | Create | Test-only descriptor probe for socket serving, stdout diversion, descendant inheritance and injected setup failures. |

## Task 1: Verify installed host configuration and identify the compatibility gap

### Intent

Completed during planning. Identify the installed host contract and distinguish a real runtime gap from behavior already supplied by V3-02, V3-03 or OpenCode.

### Implementation Steps

1. Record `opencode --version`, `opencode mcp add --help`, `opencode run --help`, and the official V2 config, MCP and permission documentation linked in the index.
2. In a disposable committed Git checkout and isolated HOME/XDG directories, configure documented `mcp.servers.lean_weave` with a direct absolute `wl mcp serve --workspace ABSOLUTE_TOP_LEVEL` argv and `protocol: "2026-07-28"`. Use a private OpenCode instance; allow for asynchronous registration before evaluating `mcp list`. A one-shot listing can return empty or `pending` before the process is registered.
3. Record startup failure and, using a temporary descriptor-only diagnostic child, record fd 0/1 type, socket family/type, peer presence and whether the descriptors identify distinct objects. Separately use an inert MCP fixture plus a local scripted host provider to verify the direct normalized tool name and success rendering. Do not introduce a product wrapper.

### Required Interfaces and Contracts

- Observed: OpenCode `2.4.6`, MCP SDK `2.3.0`, startup via V2 JSONC, host actions `lean_weave_<tool>`, ordered `permissions` with `allow`/`ask`/`deny`; config and agent rules load. The real `wl` child logs `wire_required` and discovery closes. fd 0 and fd 1 are **distinct connected non-listening AF_UNIX/SOCK_STREAM sockets**, not FIFOs.
- The inert real-client probe returned `content: []` and `structuredContent`; `opencode run --format json` and the next scripted model request both saw the structured JSON. Retain the existing response envelope. This does not establish real `wl` interop or how its errors appear; Task 5 checks that.

### Requirement Evidence

ADR-005 §§1, 5–7; OpenCode MCP docs (Local, Protocol version, Names, Permissions); `stdio.py::_require_pipe`.

### Error Handling and Logging

Retain only version, descriptor class, sanitized outcome and fixed diagnostic. No process environment values, actual endpoint credentials or raw prompt/result payloads in records.

### Tests

Run `opencode --version`, the command help above, and the private discovery check. Baseline focused run at `0f3c663` passed 183 tests with one expected skip (the missing-extra test in the extra-enabled lane).

### Acceptance Criteria

Host syntax, installed version, direct-tool success rendering and exact launch failure are recorded; a false “OpenCode connected to Lean Weave” claim is a failure.

### Verification

Done at planning revision; rerun via Task 5 after transport correction. No repository source changes are needed for this task.

## Task 2: Admit the observed local stream descriptors

### Intent

Restore real-client startup using the same local stdio process contract. Do not open a listener or introduce a relay or new public interface.

### Implementation Steps

1. In `stdio.py`, replace `_require_pipe` with `_require_local_wire(fd)`, returning a descriptor kind. Check `os.fstat` and `fcntl(F_GETFL) & O_ACCMODE`: input must be readable, output writable, and `O_RDWR` is allowed for both. Keep FIFO support. For sockets, inspect a close-on-exec duplicate using stdlib `socket.socket(fileno=...)`: require `AF_UNIX`, `SO_TYPE == SOCK_STREAM`, `SO_ACCEPTCONN == 0`, and a successful `getpeername()` (unnamed socketpair peers are valid). Admit FIFO/FIFO or the observed pair of distinct connected Unix endpoints; for the socket pair reject matching `(st_dev, st_ino)` on fd 0/1. Reject mixed kinds, regular files, TTYs, internet sockets, listeners, unconnected Unix sockets and datagrams. Keep the Linux guard. Inspect only; no bind, connect, pathname use or descriptor transfer.
2. Before mutation, save both descriptors' `F_GETFL` and `F_GETFD`, then acquire both private duplicates with `F_DUPFD_CLOEXEC`, registering each for cleanup as soon as it succeeds. Transfer ownership of a socket inspection duplicate only after successful construction. Only then make the private descriptors nonblocking and divert fd 0 to `/dev/null` and fd 1 to separate stderr. On partial setup failure restore only successfully replaced standard descriptors, restore saved status flags via the still-open duplicates (the flags changed on the shared open-file descriptions), and restore original descriptor flags after `dup2`; ensure one failed restoration does not skip the others or duplicate closure. Launch contract: stderr is a separate diagnostic stream and must not be merged into either wire endpoint by the host. Preserve the existing reader/writer classes, SDK dispatch and all bounds.
3. Add child-level subprocess coverage with two `socket.socketpair(AF_UNIX, SOCK_STREAM)` pairs and a separate stderr pipe. Send modern newline-delimited discovery/list/status to the real CLI on a seeded feature; retain the SDK FIFO control. Assert the same catalog and status, an application and descendant stdout canary on stderr only, and no private wire descriptor inherited by the descendant. Add cases for reversed FIFO access modes, duplicate socket endpoints and rejected descriptor kinds. Inject failures during the second duplicate, during the second nonblocking setup, and after redirecting stdin but before redirecting stdout. Compare descriptor identities and flags before/after each failure and check that no descriptor leaked.

### Required Interfaces and Contracts

Same `wl mcp serve` options, MCP revision, SDK, DTOs and byte limits. `wire_unavailable` covers unavailable descriptor operations and nonblocking setup; `wire_required` covers unsupported kind, direction, or endpoint pairing; retain `diversion_failed` for failed diversion. Do not log descriptor addresses/paths or raw exceptions.

### Requirement Evidence

ADR-005 §§5–7, `RULES.md` optional-adapter rule, and Task 1's observed OpenCode launch. The dual test matrix covers installed host descriptor shape and original FIFO SDK clients; invalid kinds never reach service dispatch.

### Error Handling and Logging

Reuse the fixed closure code through `server.py::_serve`; no raw socket errors or new logging stores. A failure during setup must not leave standard descriptors redirected.

### Tests

`uv run --offline --locked --extra mcp pytest -ra tests/adapters/mcp/test_stdio.py tests/test_cli_mcp.py tests/test_dependency_policy.py`. Use a pre-populated lock environment; a missing cached dependency is setup failure, not a pass. Exercise positive and rejected kinds in disposable subprocesses; no external network.

### Acceptance Criteria

Both accepted fd pairs negotiate `2026-07-28` and return the same seeded status; rejected fds never initialize the SDK; malformed and oversize frames and backpressure still fail at existing limits. CLI import/default policy tests pass.

### Verification

Run the focused command above; then run `uv run --offline --locked --extra mcp pytest -ra tests/integration tests/adapters/mcp`. No regressions in real pipe, service, PTY or parity tests; the missing-extra test may skip in this lane.

## Task 3: Prove disconnect and restart behavior under load

### Intent

Close the evidence gap for a lost transport during an admitted call without adding job semantics or retry logic.

### Implementation Steps

1. Extend `test_stdio.py` using `_child_env`, the entered/release FIFO and the existing real `FeatureService`. Use a single gated launch per fault; prove active admission (entered signal, exactly one routing ID). Use nonblocking fixture barriers or bounded readiness waits so cleanup cannot block opening a FIFO. Reap processes and close all peer ends even on a failed assertion. The refinement's current-code pipe probes confirmed both EOF and broken output wait while the provider is gated, then exit without writing a cancel marker once released. Use those results as controls; the new socket path must preserve them.
2. Exercise separately: **client wait expiry** without cancelling the underlying RPC or emitting `notifications/cancelled` (bound only the observer's wait, keep reading the open connection, release and collect the original reply); **input EOF** while active (close only the input peer, release, then require clean exit while the output peer stays open); **broken output** with input open (close only the output peer, request `status` to force an attempted write, then attempt a distinct keyed `start` and assert that the adapter has closed the input or does not admit the request); **hard kill** after fenced admission (reap it before relaunch). Keep the existing SDK protocol-cancellation case separate from the wait-expiry control. Use the route count and provider send evidence after release as the admission oracle; do not treat an active request's `busy` refusal alone as proof of transport closure. An interrupted/in-flight hard-kill record is inspected by ID; never assert completion or replay `resume`.
3. After reconnect: same checkout, key, exact normalized description and review mode return the same feature (or its service-authored unavailable snapshot); changed payload gives `idempotency_conflict`. Inspect the routing record, `git worktree list --porcelain`, checkpoint, cancellation marker and attempt evidence before/after replay. Use a no-send provider for the replay so an extra dispatch fails. Hard kill may leave a pending reservation, which is unknown usage rather than zero or completion. Keep the existing explicit-cancel test as the marker-positive control.

### Required Interfaces and Contracts

EOF, write failure, host death, client timeout and protocol cancellation do not synthesize a workflow cancel marker, completion or retry. A `cancel` request uses the existing reserved slot. Service `busy` is immediate and does not add a job. The feature ID is the only workflow identity.

### Requirement Evidence

`docs/mcp.md` “Execution, cancellation and limits”; `docs/integration-api.md` “Start” and “Resume and cancel”; v3-03 phase 3 transport-loss matrix; `FeatureService.start`, `resume`, and the existing routing/marker readers.

### Error Handling and Logging

Use fixed transport or service outcomes and redact process output on failures. Treat any violation as a regression: stop this phase, record the failing case, and scope a correction to the existing adapter close path before claiming compatibility. Do not reinterpret a hard-kill outcome as graceful EOF or broaden automatic recovery.

### Tests

Use `uv run --offline --locked --extra mcp pytest -ra tests/adapters/mcp/test_stdio.py tests/integration/test_start.py tests/integration/test_timeouts.py` with no credentials or external traffic. Cases must fail on unwanted replay, extra dispatch, leaked subprocesses or implicit cancellation.

### Acceptance Criteria

Four distinct loss cases and the existing explicit-cancel control pass. A keyed replay produces one route, one managed worktree and no additional planning send across connections. No transport loss alone creates a cancel marker; an explicit cancelled result is distinct from cancellation intent.

### Verification

Run the focused tests twice with fresh disposable checkouts; compare route and send-count assertions rather than timing. Run `git diff --check`.

## Phase Risks and Mitigations

- Wrong descriptor admission or cleanup can break fail-closed startup and stdout isolation. Validate before mutation, test rollback from setup failures and run both descriptor forms.
- A fixture racing an asynchronous close can produce a false pass. Prove admission via the existing gate, then signal the loss and explicitly release/inspect the call.
- **Rollback:** revert the descriptor change and its new tests together if needed. The original FIFO adapter and Python/CLI entry points remain usable; leave existing routing, checkpoints, worktrees and ledgers intact.

## Phase Completion Checklist

- All Tasks 1–3 have evidence; the portability check refers only to Linux and the observed client version.
- Offline, safety and regression commands pass; update the single task ledger in `index.md`.
