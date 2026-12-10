# JetBrains Air in PyCharm

Lean Weave exposes its existing local MCP adapter to **JetBrains Air in IDEs** as
an MCP **host**. Air passes a registered external stdio server to a compatible
agent; the agent calls the bounded Lean Weave tools. This guide does not add a
JetBrains plugin, an ACP implementation, a second service, or a new transport:

`Air agent → wl mcp serve → FeatureService → FeatureSession → WorkflowOrchestrator`

remains the only execution path. Air's own agent permissions and Lean Weave's
independent human review are separate authorities.

This guide is Linux-specific, uses the modern MCP revision documented in the
[Local MCP adapter](mcp.md), and never modifies your real Air configuration. The
example is inert and must be merged by the operator.

## Compatibility status

| Item | Status | Notes |
|---|---|---|
| PyCharm 2026.2 | Vendor-documented availability | Air requires the **Air** plugin from JetBrains Marketplace. |
| PyCharm 2026.3 | Vendor-documented availability | Air is bundled; enable it under **Settings → Plugins**. |
| Observed local inventory | Observed, not a live Air run | PyCharm `2026.3.0.2` (build `263.7307.351`) with the bundled `air-plugin` on Linux; OpenCode `v2.4.6` present. |
| Live Air interoperability | **NOT VERIFIED** | No Air session, agent handoff, wire negotiation, or model call was exercised for this guide. See [Live smoke procedure](#live-smoke-procedure). |
| Custom Lean Weave ACP agent | **NO-GO** (V4-08) | Existing MCP + compatible agents cover the needed feature path; no measured ACP-only gap. See [V4 execution contracts §6.1](v4-execution-contracts.md#61-follow-up-v4-08-custom-acp-agent-2026-12-10). |

### Recorded evidence (2026-12-09)

Tested environment tuple: Linux; PyCharm `2026.3.0.2` (build `263.7307.351`,
bundled `air-plugin`); OpenCode `v2.4.6` installed; Lean Weave checkout at
`4bc1382`; MCP SDK `2.3.0`; protocol `2026-07-28`. No interactive Air session,
agent handoff, or authorized model call was available.

| Lane | Disposition |
|---|---|
| Real Air | **NOT VERIFIED** — no interactive Air session or agent handoff was exercised. Manual steps are below. |
| Offline SDK/CLI | `uv run --offline --locked --extra mcp pytest -o addopts='' -q tests/integration tests/adapters/mcp tests/test_cli_mcp.py tests/test_dependency_policy.py` → **200 passed, 6 skipped**. SDK-free missing-extra check → **1 passed**. Opt-in OpenCode lane (scripted provider) → **6 passed**. |
| Production-provider path | **NOT VERIFIED** — DeepSeek usage was not authorized. |

Air in IDEs is the only target. This guide does **not** cover the standalone Air
application, Air Teams or cloud execution, the legacy AI Assistant, PyCharm's own
IDE-owned MCP server, or an ACP agent hosted by Air. Lean Weave serves MCP only;
it is not an ACP agent.

Two different settings surfaces are often confused:

- **Settings → AI → Air → MCP Servers** — external MCP servers that Air passes to
  the agents it manages. This is where the Lean Weave entry belongs.
- **Settings → AI → MCP Server** — PyCharm's own server for external clients. It
  is the opposite direction and is unrelated to this integration.
- `jetbrains_air_ide` (JetBrains tooling) is separate from `lean_weave`.

## Prerequisites

- Linux with a canonical Git top-level checkout.
- The Lean Weave CLI installed (`wl` or `lean-weave`) with the optional MCP extra:
  `uv sync --locked --extra mcp` or `pip install 'lean-weave[mcp]'`.
- PyCharm 2026.2 with the Air plugin, or PyCharm 2026.3 with Air enabled.
- A compatible Air-managed coding agent that accepts an external local stdio
  server and negotiates Lean Weave's supported MCP revision. OpenCode ACP in the
  **Chat** surface is an evidence-based candidate, not a certification of every
  OpenCode or Air version.
- `DEEPSEEK_API_KEY` supplied through the host environment only. Never put it in
  configuration, tool arguments, logs, plans, or committed files.

`uv sync` does not install the MCP SDK by default. Without the extra, launch fails
before serving with a fixed stderr error and a nonzero exit. The optional SDK can
be omitted if no other client uses it.

## Opt in

The published example is
[docs/examples/jetbrains-air-mcp.json](examples/jetbrains-air-mcp.json):

```json
{
  "mcpServers": {
    "lean_weave": {
      "command": "/absolute/path/to/bin/wl",
      "args": ["mcp", "serve", "--workspace", "/absolute/path/to/source-checkout"]
    }
  }
}
```

Air consumes a `mcpServers` object with a `command` string and an `args` array.
There is no `cwd`, environment map, protocol field, or secret here. Each argv
element is literal, so a checkout path containing spaces stays one argument.

1. From a trusted terminal, resolve the installed executable and confirm it runs:

   ```bash
   realpath .venv/bin/wl        # or: command -v wl
   /absolute/path/to/wl mcp serve --help
   ```

2. Resolve the canonical source checkout and confirm it is a Git top level:

   ```bash
   git -C /path/to/checkout rev-parse --show-toplevel
   realpath /absolute/path/to/source-checkout
   ```

3. Open **Settings → AI → Air → MCP Servers**. Check the effective path shown
   under **Your servers** before editing; a disposable project or IDE profile does
   not isolate the user-level file. Use **Edit MCPs** and merge **only** the
   `lean_weave` entry into the Linux user-level `~/.jetbrains/mcp/mcp.json`.
   Preserve unrelated servers. A name collision needs a manual choice: update the
   known entry or pick a new name.
4. Save, click **Reload**, select or clear the server checkbox explicitly (new
   entries can be enabled by default), then click **OK**.
5. Start a **new** compatible Air agent session. Configuration changes are not
   guaranteed to reach an already running agent process. An OpenCode ACP agent
   may keep injected registrations in its session directory for the life of that
   ACP process; a new Air conversation alone does not prove a process restart.

Never auto-install or rewrite the user configuration, and never register the same
server in a native OpenCode configuration while you are verifying the Air entry.

## Read-only first

The default launch advertises four inspection tools:

- `status`
- `result`
- `diff`
- `approval_status`

With no grants, `start`, `resume`, and `cancel` are not advertised at all. An Air
agent's permission prompt cannot make an unadvertised tool available; only the
operator can add the server's launch grants.

Keep inspection calls small, for example `limit: 10`. The Lean Weave feature ID
is the only workflow identity. Air conversation, session, and directory values are
correlation data, not authority.

## Grants and control

To allow work, append the absolute trusted operator config and only the grants you
need to the server `args`:

```json
{
  "mcpServers": {
    "lean_weave": {
      "command": "/absolute/path/to/wl",
      "args": [
        "mcp",
        "serve",
        "--workspace",
        "/absolute/path/to/source-checkout",
        "--operator-config",
        "/absolute/trusted/outside/checkout/operator.yaml",
        "--allow-start"
      ]
    }
  }
}
```

| Grant | Adds |
|---|---|
| none | `status`, `result`, `diff`, `approval_status` |
| `--allow-start` | review-only `start` |
| `--allow-resume` | `resume` |
| `--allow-cancel` | `cancel` |

- `--operator-config` must be absolute and should live outside the checkout and
  Git directories. The adapter never searches `cwd` or `.lean-weave` for it.
- `--allow-start` and `--allow-resume` require the operator config.
- Grants cover the whole checkout. They are not per-feature ACLs and the model
  cannot supply or widen them.
- Start is review-only; `mode: "auto"` is refused. `start` requires a user-supplied
  stable `idempotency_key` (16–128 letters, digits, `_`, or `-`), reused only for
  the same logical submission.

MCP exposes no approvals, raw plans, hunks, cleanup, release administration, or
shell tools. The installed `wl mcp serve` launcher also does not inject a
workspace-code isolation backend: checks that require isolation fail closed. Do
not weaken or skip required verification to make a run pass.

## Review and approval

A review-mode start can finish with `review_pending`. The plan is not approved by
a tool call or by an agent/IDE confirmation. The operator independently reviews it
in a foreground terminal they control:

```bash
wl mcp approve FEATURE_ID \
  --workspace /absolute/path/to/source-checkout \
  --operator-config /absolute/trusted/outside/checkout/operator.yaml
```

The command requires a controlling terminal and prints the ordered plan. Only the
exact typed confirmation is accepted; declining leaves the pending gate untouched.
A pending `resume` cannot accept a gate. Never capture, paste, or automate an
approval token. Air's "allow once"/"allow always" decisions authorize only agent
tool requests; they never approve a Lean Weave plan. The shared
[authority matrix](integration-api.md#authority-matrix) applies unchanged to Air;
this guide's Air live-use disposition remains **NOT VERIFIED**.

## Repository and worktree identity

Keep four identities distinct:

1. **IDE project** — what PyCharm has open.
2. **Air session cwd** — Local or New Local Worktree.
3. **Lean Weave source checkout** — the explicit `--workspace` passed at launch.
4. **Lean Weave-managed feature worktree** — created by the service under its own
   ownership and cleanup rules.

A fixed MCP launch always addresses its explicit source, regardless of the Air
session cwd. Start Lean Weave tasks in **Local** mode: Lean Weave creates and owns
its managed worktree, so using Air's **New Local Worktree** for the same job is
redundant. The server never switches to, adopts, or removes an Air checkout, and
it never treats an Air-managed worktree as the supported source. A different Git
root can be bound explicitly, but a sibling worktree cannot inspect the first
root's feature ID. Use the returned feature ID in the same checkout, and inspect
or clean up only Lean Weave-managed records with the trusted CLI.

Worktree separation is not a security sandbox.

## Interaction map

| What you see | What to do |
|---|---|
| **Air session:** PyCharm/Air unavailable, unsupported version, or missing/disabled plugin | Use the CLI or SDK. Otherwise install/enable Air and confirm the supported version. |
| **Air session:** server missing, disabled, absent tools, or agent lacks external stdio support | Merge and reload the entry, explicitly enable it, and start a new session; choose a compatible agent or use the CLI. If registration is visible but tools are absent, check agent capability, surface, permissions, and protocol. An agent may route MCP calls through Code Mode instead of listing each name; look for evidence of the underlying server and operation. A settings card or agent summary alone is not proof of discovery. |
| **MCP transport:** launch failure or wrong executable | Test the absolute path with `--help`, check the `[mcp]` extra, args, scope, and sanitized stderr. Keep stderr separate. |
| **MCP transport:** legacy-only negotiation, unsupported wire, discovery failure | Record the exact symptom and use a compatible client. Do not add a bridge or switch to remote/legacy as a workaround. |
| **MCP transport:** timeout, Stop, close, or restart | Not successful execution and not feature cancellation. After reconnect, inspect by original source and feature ID. If admission is unknown, replay only the identical keyed review request; never invent a key or rerun automatically. Only an explicit `cancel` requests cancellation. |
| **Feature:** `invalid_scope` or `not_found` | Check the exact repository and feature ID; do not guess scope. `state_unavailable`, `inspection_required`, or `operation_uncertain` means inspect with `wl status`, `wl result`, `wl worktree inspect` from the original source. No state surgery. |
| **Feature:** `review_pending` or a stale approval | Trusted review is required; stale approval fails closed (`approval_conflict` or an unavailable challenge). |
| **Feature:** `budget_exhausted`, interrupted, or `cancel_requested` | These are feature results, not completion. `busy` is the only retryable tool error; inspect before any new operation. |
| **Feature:** truncated or oversized output | `diff`/`result` are bounded metadata, not patches or source bodies; use smaller limits. An oversized projection returns fixed `operation_failed`, not a partial success. |

## Results, diffs, and limits

Successful responses use typed `structuredContent`. Errors use `isError: true`
with a fixed `code`, `message`, and `retryable` field; `busy` is the only retryable
code. Tool arguments are capped at 32 KiB, compact results at 65,536 bytes, input
frames at 128 KiB, and outstanding request IDs at 16.

`diff` is changed-path/status metadata for the managed worktree, not a patch.
Preserve path attribution where present and do not claim source bodies or a
fallback text rendering. Lean Weave state, MCP transport, and the Air session have
independent outcomes: a failed MCP call is never a successful feature operation,
and closing an Air session says nothing about Lean Weave completion.

## Recovery and removal

- Stop the Air agent process or close the session to disconnect; the adapter
  restores its descriptors and exits without writing workflow state of its own.
- V3 stdio is not durable execution. A hard host death can interrupt work; inspect
  existing records with `wl status`, `wl result`, and `wl worktree inspect`.
- To remove the integration, disable or delete only the `lean_weave` entry in
  **AI → Air → MCP Servers**, click **Reload**, and close affected sessions. Confirm
  absence in a new compatible session.
- If tools remain visible, stop the affected agent process through Air, or restart
  PyCharm if no separate stop is available, then check again. Report this as a
  restart fallback, not as a successful new-session disable.
- Removing the entry and the `mcp` extra does not touch existing features,
  checkpoints, approvals, worktrees, or ledgers; no migration is required.

## Security notes

Air user-level MCP configuration launches an executable with the host user's
privileges. Use a trusted installed `wl` and treat the local OS user as the trust
boundary. Account login, Air's enable checkbox, and agent operation modes are
independent of Lean Weave launch grants and human review. Use the least-permissive
viable agent mode and avoid enabling native shell or file permissions for this
integration; Lean Weave grants do not constrain separate agent or IDE tools.

Do not paste raw ACP records, prompts, plans, approval input, secrets, or
checkpoint contents into support evidence. `LEAN_WEAVE_LOG_LEVEL` controls
sanitized stderr only; keep it separate from the wire.

## Live smoke procedure

Live Air interoperability is **NOT VERIFIED**. Do not infer support from passing
offline tests or a successful settings card. To measure a named tuple:

1. Record date, OS, PyCharm version/build, Air plugin version, agent/version and
   Chat/Terminal surface, Lean Weave revision, SDK/protocol, and whether a
   permitted model and hands-on interaction are available. Do not start a paid
   agent or provider call without explicit authorization.
2. Seed disposable fixtures and print the source/operator paths with the mock
   provider (no model call):

   ```sh
   export AIR_FIXTURE="$(mktemp -d "${TMPDIR:-/tmp}/lw-air-smoke.XXXXXX")"
   uv run --locked --extra mcp python - <<'PY'
   import os
   from pathlib import Path
   from lean_weave.integration import FeatureService, WorkspaceScope
   from lean_weave.providers.mock import MockLLMProvider
   from tests.adapters.mcp.test_stdio import ALL, _config, _review_feature
   from tests.integration.support import make_repo, plan_response

   fixture = Path(os.environ["AIR_FIXTURE"]).resolve()
   source = make_repo(fixture)
   operator_config = _config(fixture)
   print("Source checkout:", source)
   print("Operator config:", operator_config)
   print("Pending feature:", _review_feature(source, operator_config))
   cancel_fixture = FeatureService(
       WorkspaceScope(source, ALL, operator_config),
       llm_provider=MockLLMProvider([plan_response()]),
   ).start({
       "description": "edit a",
       "mode": "review",
       "idempotency_key": "air-smoke-cancel-fixture",
   })
   print("Pending cancellation fixture:", cancel_fixture.feature.feature_id)
   PY
   ```

3. Open the fixture checkout, check **Your servers**, add a uniquely named
   temporary entry based on the read-only example, reload, enable it explicitly,
   and start a **new Local Chat** session. Record whether the agent lists named
   tools or routes through Code Mode. Call `status`, `result` with `limit: 1`,
   `diff`, and `approval_status`; call `status` on a syntactically valid missing ID
   such as `abc123`. Confirm the four read tools, no control/approval tool, and a
   visible fixed `not_found`. An agent summary that hides the underlying error is
   not evidence.
4. Repeat `status` in a **New Local Worktree** session; it must still refer to the
   original source. Bind a separate disposable sibling worktree explicitly and
   retry the original ID in a new session; expect `not_found`. Restore the entry to
   the original fixture manually. Inspect `git worktree list --porcelain` and
   `wl worktree inspect FEATURE_ID`; no Air checkout is adopted or cleaned.
5. With explicit consent, add `--allow-resume --allow-cancel` and the operator
   config, reload, and open a new Local session. Call `resume` on the pending
   feature: expect pending with no implementation. In a separate foreground
   terminal run `wl mcp approve ...`, decline with an inexact confirmation, and
   verify the gate remains pending from Air and the CLI. Request `cancel` only on
   the separate cancellation fixture, then inspect intent/state with `status`.
6. Close and reopen the Air session and re-read the primary fixture; reopening must
   not synthesize cancellation or completion. To prove a positive approval
   transition without DeepSeek, run the existing approval child in a foreground
   terminal and manually confirm:

   ```sh
   LW_TEST_WORKSPACE=/absolute/fixture/origin \
   LW_TEST_CONFIG=/absolute/fixture/operator.yaml \
   LW_TEST_FEATURE_ID=PASTE_PRIMARY_FEATURE_ID \
     uv run --locked --extra mcp python -m tests.adapters.mcp._approval_child
   ```

7. Disable the temporary server and save. First check a new compatible session in
   the same source checkout before intentionally restarting. If the previous
   registration is still usable, mark new-session disable `FAIL`, then separately
   stop the agent process (or restart PyCharm) and check again; report the restart
   result as a fallback.
8. Publish three independent evidence groups: **real Air** (per-check results and
   exact tuple), **offline SDK/CLI** (protocol, DTO, scope, optional SDK), and
   **production-provider path** (result or `NOT VERIFIED`). Mark `PASS` only with
   observations, `FAIL` for an attempted adverse result, or `NOT VERIFIED` if not
   executed. Overall Air `PASS` requires real settings/discovery/reads, bounded
   control, correct scope, independent fixture-backed approval, a fixed error,
   reconnect, and new-session disable checks.

Offline evidence for this repository: `uv run --offline --locked --extra mcp
pytest -o addopts='' -q tests/integration tests/adapters/mcp tests/test_cli_mcp.py
tests/test_dependency_policy.py` passed 200 tests with 6 skipped; the SDK-free
missing-extra check passed separately; the opt-in OpenCode lane passed 6 tests.
None of these is evidence of Air tool delivery.

## See also

- [Local MCP adapter](mcp.md) — grants, tool contracts, approval and transport
- [OpenCode client](opencode.md) — a separately verified native-client setup
- [V4 execution contracts](v4-execution-contracts.md) — ACP/OMP/Herdr dispositions, including V4-08 NO-GO
- [Integration API](integration-api.md) — start, status, resume, cancel
- [Worktree workflow](worktree-workflow.md) — isolation, approvals, cleanup
- [CLI reference](cli.md) — `wl mcp serve` and `wl mcp approve`
