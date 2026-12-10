# Local MCP adapter

Lean Weave can expose a **minimal local MCP server over stdio** as an optional
post-MVP adapter. It is authorized by
[ADR-005](../.ai-factory/adr/ADR-005-optional-external-client-protocol-adapters.md)
and delegates every operation to the existing public `FeatureService`.

The adapter is transport and presentation only. It adds no orchestrator, state
store, queue, ledger, worktree registry, review policy, or LLM loop. The default
Lean Weave installation remains free of the MCP SDK.

## Installation

The SDK is an optional extra and is never a default dependency:

```bash
# default install: no MCP SDK, no default adapter launch
uv sync

# optional adapter install
uv sync --extra mcp
# or, from a wheel
pip install 'lean-weave[mcp]'
```

`mcp==2.3.0` and `anyio>=4.16,<5` are pinned in the `mcp` extra. The SDK `cli`
extra is intentionally not enabled. The accepted protocol revision is the modern
**MCP `2026-07-28`** revision supported by the pinned SDK. This is distinct from
`API_VERSION = 1` in the Lean Weave service DTOs. Discovery uses
`server/discover`, then `tools/list` and `tools/call`. There is no legacy
compatibility promise and no HTTP, SSE, WebSocket, or remote listener.

## Launching

`wl mcp serve` is an explicit launch. It does not run on import, application
boot, or `--help`.

```bash
# Read-only surface: status, result, diff, approval_status
wl mcp serve --workspace /absolute/path/to/checkout

# Review-mode start, resume and cancellation, using a trusted operator config
wl mcp serve \
  --workspace /absolute/path/to/checkout \
  --operator-config /absolute/path/operator.yaml \
  --allow-start --allow-resume --allow-cancel
```

Rules:

- `--workspace` must be an absolute canonical Git top level. Pass it as entered;
  `WorkspaceScope` validates it.
- `--operator-config` is required when `--allow-start` or `--allow-resume` is
  used. The adapter never searches `cwd` or `.lean-weave` for it.
- The parent `--config` option is rejected for `mcp serve` and `mcp approve`.
- Without explicit grants the surface is read-only. There is no `approve`,
  `start_auto`, backend, shell, or arbitrary-path flag.
- Start is review-only. An explicitly granted resume may continue previously
  authorized work.
- Both `wl` and `lean-weave` share the same behavior.
- The installed launcher does not inject a workspace-code isolation backend.
  Checks that require one fail closed; do not disable required verification to
  make a run pass.

If the SDK is missing, launch fails before serving with a fixed stderr error and
a nonzero exit. The `[mcp]` install hint is shown only when the SDK is absent.
No launch banner is written to stdout.

## Grant matrix

| Host grant | Tools enabled | Effect |
|---|---|---|
| `read` (implicit) | `status`, `result`, `diff`, `approval_status` | Bounded snapshots only; `diff` is relative-path metadata |
| `--allow-start` (`start_review`) | `start` | New review-mode admission or keyed replay/conflict |
| `--allow-resume` (`resume`) | `resume` | Continue previously authorized work |
| `--allow-cancel` (`cancel`) | `cancel` | Cooperative cancellation intent or terminal state |

The tool table is an immutable launch-time intersection of the host grants and
`FeatureService.capabilities()`. A tool that is not advertised cannot be called.
There is **no approval tool**: `approval_status` is a redacted snapshot, not an
indication that approval is currently available.

## Tool contracts

Inputs are derived from the public request DTOs. `start.mode` is narrowed to
`review`; bounds and `additionalProperties: false` are preserved. The adapter
does not re-implement service validation:

- arguments must be a JSON object, at most 32 KiB compact ASCII JSON;
- `inputResponses` and `requestState` continuations are refused;
- an explicit `mode: "auto"` is refused with `forbidden`;
- all other field, version, bounds, identity and authority checks stay in the
  service. Omitted arguments map to an empty object.

Successful results are allowlisted DTOs or the local approval projection and are
limited to 65,536 bytes of compact JSON. MCP success uses typed
`structuredContent` with an empty `content` list. Errors use `isError: true`,
fixed `code`/`message`/`retryable` fields, an optional service-authored feature
ID, and one fixed safe text item. `busy` is the only retryable code; stale
review, unavailable presentation, and unsafe-state refusals appear as
`approval_conflict`, `review_unavailable`, and `inspection_required`. Raw
JSON-RPC validation details, exception text, prompts, source, paths, tokens and
plan material are never forwarded.

Business outcomes such as `failed`, `review_pending`, `budget_exhausted` and
`cancelled` remain successful tool responses. Service errors are transport-level
tool errors with fixed codes.

## Human approval

Approval is a separate operator-owned process, not an MCP tool:

```bash
wl mcp approve FEATURE_ID \
  --workspace /absolute/path/to/checkout \
  --operator-config /absolute/path/operator.yaml
```

It launches a fresh service holding only `approve` and `resume`, calls
`review_challenge`, and presents the goal, effective testing setting and ordered
tasks (IDs, titles, descriptions, files, dependencies) as labeled ASCII-safe
JSON. Control and Unicode characters, including terminal/bidi controls, are
escaped. The plan digest and token stay private in memory and are never printed
or passed through arguments or environment variables.

The command requires `/dev/tty` with a controlling terminal and checks that the
process group is in the foreground before presentation, before the prompt, and
again before the single `decide_review` call. It flushes pending terminal input
with `TCIFLUSH` before printing the prompt. Only one line of at most 256 bytes is
read, and only the exact ASCII text `approve <feature_id>` is accepted. EOF,
oversize input, decline, or losing the foreground sends no decision. A decline
leaves the pending gate untouched. Service failures fail closed; the command
never requests a new challenge or retries automatically.

A pending challenge is valid for 24 hours from issuance on the UTC wall clock.
After that the command reports the fixed service refusal and sends no decision;
`wl status` shows `review_pending / inspect`. Reading status or rerunning
`wl mcp approve` does not renew the gate. Cancel the old feature and start a
fresh review when the operator still wants the work.

The final receipt is written only after `decide_review` returns. If that write
fails, the command reports `decision_result_display_failed`: the decision may
already be applied, so inspect `wl status` instead of retrying. A pre-decision
display failure sends no decision. A decision call whose outcome cannot be
confirmed (`state_unavailable`, `operation_failed`, `operation_uncertain`,
`not_found`) also requires inspection by feature ID. None of these states mean
"not applied".

The adapter writes no audit file or event sink; default diagnostics are redacted
stderr. An operator who chooses to keep a sanitized incident excerpt should store
only UTC time, operation/component, feature ID where needed, fixed reason or
outcome, budget coverage/denial, and stop intent versus observed terminal state.
Keep it local with owner-only permissions for at most 30 days and delete it
manually. Do not retain raw stdout/stderr, terminal transcripts, prompts, source,
tokens/hashes, environment, full requests, or vendor frames. Existing checkpoint,
cancel-marker, routing/archive, and journal records follow their normal worktree
lifecycle; never truncate them to reset spend.

TTY checks prove a foreground terminal launch. They are **not authentication**:
a same-user agent that also controls the terminal is outside this trust
boundary. The existing `wl resume --approve` command remains available with the
same 24-hour expiry and the same operator-only handling of its stdout/argv.

OMP RPC prompts/forms and Herdr pane or process status are third-party
observations. They never confer approval, cancellation, or stop authority; only
the trusted service/CLI gate with an explicit operator action does.

## Process ownership and recovery

- The OS account and the terminal/process launched by the operator are the
  boundary. Different MCP sessions under the same account are not distinct
  security principals, and grants apply across a checkout rather than per
  feature.
- Launch only trusted clients with the checked-in command and absolute workspace
  and config paths. A client name, process name, transport request ID, or shared
  idempotency key is not a user identity.
- A client tool confirmation is not a plan approval. Plan approval requires the
  separate foreground `wl mcp approve` decision.
- If a response is missing after a mutating call, inspect by feature ID or repeat
  **only the same keyed start**. Never reissue a distinct start or blindly retry
  an uncertain resume/cancel.
- A transport failure is distinct from a business snapshot: `cancel_requested`
  is recorded intent, `status=cancelled` is completion, and an uncertain effect
  requires local inspection.

## Execution, cancellation and limits

V3 remains synchronous-first:

- one shared execution slot for `start`/`resume`, one inspection slot for
  read-only tools, and a separate cancellation slot;
- a call that cannot acquire a slot returns fixed `busy` immediately; work is
  never queued;
- `anyio.to_thread.run_sync(..., abandon_on_cancel=False)` keeps the event loop
  responsive and waits for an in-flight synchronous call to unwind;
- there is no aggregate service deadline or caller-supplied timeout field.
  Existing Git, provider, verification, driver and workflow limits remain
  authoritative. A client-side wait (for example 120 seconds) is only a response
  deadline chosen by the operator.

Explicit `cancel` in its reserved slot delegates to the service and reports
intent or terminal state. Protocol cancellation, a client read timeout, EOF, or
a broken output pipe affects only the corresponding request/connection and
**does not** synthesize a cancel marker, completion, or retry. After EOF or a
broken output pipe, admissions close and the process waits for admitted service
calls to unwind during an orderly close. Hard host termination can interrupt
work: inspect existing records by feature ID, or reissue only the same keyed
start to resolve an unknown admission. The adapter never replays a request
automatically.

The transport accepts Linux-local stdin/stdout pairs: two FIFOs or the distinct
connected `AF_UNIX`/`SOCK_STREAM` endpoints an OpenCode-style launcher assigns to
fd 0/1. Input must be readable, output writable, and `O_RDWR` is allowed for
both. It rejects mixed kinds, regular files, TTYs, internet sockets, listeners,
unconnected Unix sockets, datagrams, and duplicate socket endpoints. Keep stderr
separate; do not merge it into either wire endpoint. The adapter duplicates the
wire descriptors non-inheritably, diverts fd 0 to `/dev/null` and fd 1 to stderr
so stray application or child output cannot enter the protocol channel, bounds
input frames at 128 KiB, caps outstanding request IDs at 16 (numeric-equivalent
IDs collide), and gives each output frame a five-second total partial-write
deadline. Descriptors and flags are restored when the SDK transport tasks finish,
including after a partial setup failure.

**V3 stdio has no durable execution if the host process dies.** Feature
checkpoints can still be inspected with `wl status`/`wl result`, and the same
keyed start can be replayed to resolve an unknown admission. Persistent queued
jobs belong to V4 and are not advertised here.

## Recovery and rollback

- Stop the client or host to close the connection. The adapter restores the
  process descriptors and exits; it does not write workflow state of its own.
- Inspect a feature with `wl status FEATURE`, `wl result FEATURE` and
  `wl worktree inspect FEATURE`; use the trusted CLI for cleanup or approval.
- Roll back by stopping the launch and omitting/uninstalling the `mcp` extra.
  Remove the adapter entrypoint if desired. Existing v1/v2 routing readers,
  worktrees, checkpoints, approvals and ledgers stay valid; no migration is
  required.
- Do not delete or rewrite routing records to make a downgrade appear safe.

## Limits of this document

This page describes the modern protocol revision actually exercised by the
adapter and the observed local behavior. It makes no live token-savings claim and
does not certify a release. Offline parity uses the installed fixture corpus;
internal tests are not formal release evidence.

## See also

- [OpenCode client](opencode.md) — opt-in project config, permissions, review and recovery
- [JetBrains Air in PyCharm](air-in-pycharm.md) — Air registration, identity, approval and recovery
- [V4 execution contracts](v4-execution-contracts.md) — why there is no Lean Weave ACP agent (V4-08 NO-GO)
- [Integration API](integration-api.md) — the public service behind every tool
- [CLI reference](cli.md) — `wl mcp serve` and `wl mcp approve`
- [Worktree workflow](worktree-workflow.md) — isolation, approvals, cancellation
- [Architecture](architecture.md) — adapter boundary and ADR table
- [ADR-005](../.ai-factory/adr/ADR-005-optional-external-client-protocol-adapters.md)
