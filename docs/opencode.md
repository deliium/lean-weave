# OpenCode client

Lean Weave exposes its existing local MCP adapter to OpenCode as a **client**.
OpenCode sends a short feature intent and presents bounded snapshots. It does
not become a second planner, implementer, verifier, or worktree owner:
`OpenCode → wl mcp serve → FeatureService → FeatureSession → WorkflowOrchestrator`
remains the only execution path.

This guide is Linux-specific and matches the modern MCP revision documented in
the [Local MCP adapter](mcp.md). The example is disabled by default; nothing in
this repository activates it for your checkout.

## Prerequisites

- Linux with a canonical Git top-level checkout.
- The Lean Weave CLI installed (`wl` or `lean-weave`), with the optional MCP
  extra: `uv sync --locked --extra mcp` or `pip install 'lean-weave[mcp]'`.
- An OpenCode V2 installation with local MCP support.
- `DEEPSEEK_API_KEY` supplied through the host environment only. Never put it in
  project configuration, tool arguments, logs, plans, or committed files.

`uv sync` does not install the SDK by default. Without the extra, launch fails
before serving with a fixed stderr error and a nonzero exit.

## Opt in

Copy [docs/examples/opencode.jsonc](examples/opencode.jsonc) into your existing
project `opencode.jsonc` or `.opencode/opencode.jsonc`, or create that file.
Merge only these two named entries:

- `mcp.servers.lean_weave`
- `agents.lean-weave-client`

A higher-precedence OpenCode config replaces a same-named server as a whole
record, so do not override `lean_weave` elsewhere with a partial object. Preserve
unrelated servers, agents, providers, and permissions.

Then:

1. Replace `/ABSOLUTE/PATH/TO/wl` with the absolute path of the trusted installed
   executable (`command -v wl`).
2. Replace `/ABSOLUTE/CANONICAL/GIT/TOP_LEVEL` with the canonical Git top level
   (`git rev-parse --show-toplevel`). `--workspace` rejects relative or
   non-canonical paths.
3. Keep `disabled: true` until you are ready. Change it to `false` only when the
   executable, checkout, and SDK extra are verified.
4. Run `opencode mcp list` or use `/mcps`. Registration is asynchronous: a first
   listing can be empty or `pending` before the child is registered. Do not
   respond by switching to remote, legacy negotiation, or another wrapper.
5. Run `opencode debug agents` if available and confirm the ordered permission
   rules for `lean-weave-client`. OpenCode appends agent rules after global ones
   and uses the last match.

The example sets `protocol: "2026-07-28"` because Lean Weave does not implement
the legacy `initialize` handshake. It sets `codemode: false` so the tool names
stay on the provider's native tool list, `pool: false` so each directory gets
its own local server, and `cwd: "."` so the child starts in the workspace.

## Read-only first

The disabled example advertises four inspection tools:

- `lean_weave_status`
- `lean_weave_result`
- `lean_weave_diff`
- `lean_weave_approval_status`

Select the `lean-weave-client` agent and ask for a feature ID or a status
inspection. With no launch grants, start, resume, and cancel are not advertised
at all. An OpenCode `ask` rule cannot make an unadvertised tool available; only
the operator can add the server's launch grants.

Do not add a command, skill, plugin, or wrapper for this workflow. Selecting the
agent and giving it a short intent or feature ID is sufficient; a second prompt
surface would add no behavior and another place to leak scope.

## Starts, resume, and grants

To allow feature work, append the absolute trusted operator config and only the
grants you need to the server command in `opencode.jsonc`:

```jsonc
"command": [
  "/ABSOLUTE/PATH/TO/wl",
  "mcp",
  "serve",
  "--workspace",
  "/ABSOLUTE/CANONICAL/GIT/TOP_LEVEL",
  "--operator-config",
  "/ABSOLUTE/TRUSTED/OUTSIDE/CHECKOUT/operator.yaml",
  "--allow-start"
]
```

- `--operator-config` must be absolute and should live outside the checkout.
  The adapter never searches `cwd` or `.lean-weave` for it.
- Add `--allow-resume` and/or `--allow-cancel` only when needed. `--allow-start`
  and `--allow-resume` require the operator config.
- Launch grants cover the whole checkout. They are not per-feature ACLs, and the
  model cannot supply or widen them.
- Explicit approved write/check scope belongs to the operator config and is
  verified by Lean Weave. Never pass a checkout, scope, file body, conversation,
  approval token, or secret as a tool argument.
- Start is review-only. `mode: "auto"` is refused; an explicitly granted resume
  continues previously authorized work.

The only start arguments are:

- `description`: trimmed, at most 4,096 UTF-8 bytes;
- `mode`: `"review"`;
- `idempotency_key`: 16–128 ASCII letters, digits, `_`, or `-`, provided by the
  user and reused only for the same logical submission;
- `api_version`: optional `1`.

Keep inspection calls small, for example `limit: 10`. The feature ID is the only
Lean Weave workflow identity; OpenCode session IDs and metadata are correlation
values, not authority.

## Review and approval

A review-mode start can finish with `review_pending`. The plan is not approved by
sending a tool call. The operator independently reviews it in a foreground
terminal:

```bash
wl mcp approve FEATURE_ID \
  --workspace /ABSOLUTE/CANONICAL/GIT/TOP_LEVEL \
  --operator-config /ABSOLUTE/TRUSTED/OUTSIDE/CHECKOUT/operator.yaml
```

The approval command requires a controlling terminal and prints the ordered plan.
Only the exact typed confirmation is accepted. Declining leaves the pending gate
untouched. MCP has no approval tool and no token path; `lean_weave_approval_status`
is a redacted snapshot, not a statement that approval is available. The shared
[authority matrix](integration-api.md#authority-matrix) is the single contract for
every local client; OpenCode tool confirmation is not plan approval.

OpenCode's `ask` decision and Lean Weave plan approval are separate:

- **Allow once** permits only the pending OpenCode tool request.
- **Reject** sends no request and is not a Lean Weave decision.
- Neither choice can approve a Lean Weave plan.
- Do not use `--auto` or save broad **Allow always** rules for this client. Saved
  approvals are durable project rules and can affect later `ask` requests.

## Interaction map

| What you see | What to do |
|---|---|
| Disabled, pending, or failed connection | Check the exact `wl` path, the `[mcp]` extra, the canonical Git top level, protocol `2026-07-28`, and host policy. Do not switch to remote or legacy as a workaround. |
| Waiting, `busy`, or a client timeout | Start/resume occupies one synchronous slot. `busy` is an immediate refusal for that call; wait and inspect before any explicit retry. A host timeout is a client response limit only. Do not auto-retry. |
| `review_pending`, declined plan, or rejected OpenCode prompt | Report the feature ID and status. The operator approves independently in a foreground terminal. A rejected OpenCode permission sends nothing; a declined terminal prompt leaves the plan pending. |
| `result`, `diff`, truncation, or an error | Show the returned task/status data and checkout-relative path/status metadata, including any `truncated` flag. MCP returns no patches, source bodies, or verification transcripts; inspect the managed worktree locally with the documented CLI if needed. Keep business status separate from tool/transport failure. |
| Cancel, retry, or restart | `cancel_requested` is intent. Lean Weave alone retries internally. Disconnect or UI interruption is not cancellation and is not durable execution. After reconnect, inspect by feature ID or explicitly reissue the exact keyed start if admission is unknown. A changed payload is an idempotency conflict. |

## Results, diffs, and limits

Successful MCP responses use typed `structuredContent`. Errors use
`isError: true` with a fixed `code`, `message`, and `retryable` field; `busy` is
the only retryable code. Tool arguments are capped at 32 KiB, compact results at
65,536 bytes, input frames at 128 KiB, and outstanding request IDs at 16.

`diff` is changed-path/status metadata for the managed worktree, not a patch.
OpenCode's native diff, undo, shell, and worktree tools are denied for this agent;
use the Lean Weave tool panel and bounded output. A human may inspect the managed
worktree through the documented CLI.

The stdio adapter accepts Linux FIFOs or the distinct connected Unix stream
sockets assigned to fd 0/1 by a local launcher. Keep stderr separate: do not use
`2>&1` or a shell wrapper that merges streams into the wire.

**Workspace-code isolation limit:** the installed `wl mcp serve` launcher does
not inject a workspace-code isolation backend. Checks that require isolation
fail closed. Do not weaken, delete, or skip required verification to make a run
pass; fix the environment or scope instead.

## Recovery and removal

- Stop the client or host to close the connection. The adapter restores process
  descriptors and exits; it writes no workflow state of its own.
- After a lost client, reconnect and inspect by feature ID. Reissue only the same
  keyed start if admission was unknown; a changed payload conflicts and is not a
  retry.
- A hard host death can interrupt work. V3 stdio is not durable execution; use
  `wl status`, `wl result`, and `wl worktree inspect` to inspect existing records.
- OpenCode reloads configuration; a changed local server may need reconnect or a
  host restart. Restarting the host is a separate recovery case, not a tool.
- To remove the integration, disconnect through `/mcps`, then disable or delete
  the two named entries. Remove the `mcp` extra if no longer needed. Existing
  features, checkpoints, approvals, and ledgers remain valid; no migration is
  required.

## Security notes

Project-local MCP configuration launches an executable with the host user's
privileges. The selected agent's tool restrictions neither sandbox subprocesses
nor govern other agents. Use trusted settings and a trusted installed `wl`; treat
the local OS user as the trust boundary.

OpenCode session metadata (`ai.opencode/sessionID`) is opaque correlation data,
not Lean Weave identity or authorization. Verbose raw session dumps, plans, and
prompts must not be pasted into the client or copied into MCP arguments.

## Observed client behavior

The following was observed with the installed OpenCode `2.4.6` and MCP `2.3.0`
on Linux; host rendering may change independently.

- With the tracked agent permissions, the provider-facing catalog contains
  exactly `lean_weave_status`, `lean_weave_result`, `lean_weave_diff` and
  `lean_weave_approval_status` (plus the explicitly allowed control tools when
  granted). Native `read`, `edit`, `write`, `patch`, `shell` and `subagent`
  tools are absent.
- A model attempt to call a native tool that is not available appears as a
  failed tool event (`No tool named "read" is currently available`) and does not
  read the fixture canary.
- Successful tools show their compact JSON `structuredContent`; `review_pending`
  is visible as business status. Tool errors such as a missing feature or an
  idempotency conflict appear as fixed error text in the tool event. OpenCode's
  `--format json` event does not expose the MCP `isError` flag separately, so
  keep the fixed error text distinct from a successful feature status.
- A rejected `ask` request sends no tool call. A temporary exact `deny` rule
  blocks the tool before any Lean Weave admission.
- `opencode mcp list` can report empty or `pending` during asynchronous
  registration. A hard host stop is not durable execution; inspect by feature
  ID after restart.
- The host makes auxiliary provider calls (for example session title
  generation) that are not Lean Weave workflow sends. Do not add them to the
  workflow token ledger.

## Measurement

`opencode run --format json` emits `step_finish` events with host-visible
`tokens`; `opencode stats --project . --cost --models --json` can report a
dedicated project view. Treat those as **host** usage only. Lean Weave workflow
usage comes from the journal or `wl stats --json feature FEATURE_ID`, with its
existing missing/partial semantics. Offline fixture counters are **scripted**
synthetic values, not measured model spend. A host total may omit auxiliary
calls; mark it partial or unavailable rather than assuming zero.

## Source coverage baseline

OpenCode client parity does not change retrieval behavior. In the default V1
workflow, a file without a symbol range is represented by a repository-map row
and metadata digest, not by a delivered source excerpt. That baseline is:

| Fixture | Default V1 path-attributed source |
|---|---|
| `multi_file_feature` | 1/2 — `src/app.py` only; `src/config.py` is map/digest only |
| `verify_then_repair` | 0/1 — `src/marker.py` is map/digest only |

This is a compatibility baseline, not complete V1 source coverage, and the
OpenCode integration must preserve it without regression. The opt-in V2
`multi_file_feature` arm is expected to deliver 2/2 source with exact path,
inclusive line range and delivered-byte correspondence. Map rows, digests and
metadata never count as source delivery. Do not infer V2 expectations for other
cases without verifying them.

## Evidence limits

This guide describes the supported configuration and the adapter's documented
behavior. It is not a live token-savings claim and does not establish an
independent release verdict. Installed-client and isolated SDK results are
recorded separately; a failed real-client connection is not hidden by a
synthetic fixture. See the plan's acceptance phases and
[V2 release evidence](v2-release-evidence.md) for the evidence boundary.

## See also

- [Local MCP adapter](mcp.md) — grants, tool contracts, approval and transport
- [Integration API](integration-api.md) — start, status, resume, cancel
- [Worktree workflow](worktree-workflow.md) — isolation, approvals, cleanup
- [CLI reference](cli.md) — `wl mcp serve` and `wl mcp approve`
