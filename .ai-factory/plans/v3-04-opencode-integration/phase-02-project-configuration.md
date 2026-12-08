# Phase 2: Project-local client configuration and operator workflow

Plan: [index.md](index.md)
Tasks: 4
Depends on: Phase 1, Tasks 1–3.

## Objective

Give an operator a copyable, disabled-by-default OpenCode V2 example and a clear review and recovery procedure. OpenCode requests actions and presents Lean Weave results; the existing workflow remains the sole executor.

## Current-Code Evidence

| Path | Symbols / evidence | Why it matters |
|---|---|---|
| `src/lean_weave/cli/commands/mcp.py` | `serve`, `approve`, launch flags | Host config determines checkout and grants; foreground review uses a separate process. |
| `src/lean_weave/adapters/mcp/tools.py`, `src/lean_weave/integration/contracts.py` | `ToolRegistry`, `StartRequest`, `FeatureRequest`, `ResultRequest`, `DiffRequest` | Reuse current wire names and sizes. No new scope field or execution policy. |
| `docs/mcp.md`, `docs/integration-api.md`, `docs/worktree-workflow.md` | Launch, grants, review, cancellation and recovery | Link to existing authorities; document only OpenCode-specific presentation and limits. |
| `README.md` | Documentation table | Existing integration guide discovery point. No project MCP config or Lean Weave OpenCode agent is present. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `docs/examples/opencode.jsonc` | Create | Strict JSON compatible with JSONC, one disabled server and one explicitly selected client-only agent. Placeholders are safe while disabled. |
| `docs/opencode.md` | Create | Linux install/opt in, tool/permission usage, review, result and recovery walkthrough, smoke instructions and evidence limits. |
| `docs/mcp.md` | Modify | Link OpenCode guide; document accepted fd kinds and existing workspace-code isolation limit. Correct “no adapter entrypoint” to say no SDK/default launch. |
| `README.md` | Modify | Add one link in the documentation table. |

## Task 4: Publish opt-in configuration and client behavior

### Intent

Make the integration usable without a plugin, extra project command, skill, runtime library or automatic activation in someone's checkout.

### Implementation Steps

1. Add `docs/examples/opencode.jsonc` with `$schema: "https://opencode.ai/config.json"`. Under `mcp.servers.lean_weave` set `type: "local"`, `disabled: true`, `protocol: "2026-07-28"`, `codemode: false`, `pool: false`, `cwd: "."`, and `command: ["/ABSOLUTE/PATH/TO/wl", "mcp", "serve", "--workspace", "/ABSOLUTE/CANONICAL/GIT/TOP_LEVEL"]`. Do not add `environment` secrets or pin a host model. The operator merges these two named entries into an existing project `opencode.jsonc`/`.opencode/opencode.jsonc` (or creates one), substitutes canonical local paths after inspecting the project, and flips `disabled` only when ready. Do not create a live root config or change normal OpenCode agents.
2. Define `agents.lean-weave-client` as `mode: "primary"`, with a concise description and `system` instructions to use only the Lean Weave tools for that feature. In the agent permissions use broad `"*":"*"` deny, then four exact `allow` rules for `lean_weave_status`, `lean_weave_result`, `lean_weave_diff`, `lean_weave_approval_status`, and three exact `ask` rules for `lean_weave_start`, `lean_weave_resume`, `lean_weave_cancel`; every rule uses `resource: "*"`. No default agent override, broad MCP allowance, native edit/shell/subagent access, or approval command. Ask rules cannot make unadvertised tools available; only the operator can add the server's `--allow-*` flags. Do not add a command/skill: selecting the agent and giving it the short intent or feature ID is sufficient, and a second prompt surface would add no behavior.
3. Document read-only first, project scope and verification with `/mcps` and `opencode mcp list`, `uv sync --locked --extra mcp` or an installed `[mcp]` wheel, and why initial listing can be pending. For starts or resume, append explicit `--operator-config ABSOLUTE_TRUSTED_OUTSIDE_CHECKOUT` plus only required `--allow-start`, `--allow-resume`, or `--allow-cancel`; grants belong to the operator, not the agent. Explain that launch grants cover the checkout and are not per-feature ACLs. Document environment-only credentials, separation between project presentation and trusted operator config, required canonical Git top level, and that the installed launcher has no workspace-code isolation backend: checks requiring one fail closed. Do not suggest disabling required verification to make a run pass.
4. Show the only start arguments: short `description` (trimmed, at most 4,096 UTF-8 bytes), `mode: "review"`, user-provided stable `idempotency_key` (16–128 ASCII letters, digits, `_`, `-`; reuse only for the same logical submission); `api_version: 1` is optional. No checkout/scope field, file contents, conversation, approvals, tokens, extra options or secrets. Explicit approved write/check scope is supplied out-of-band through the operator config and verified by Lean Weave. Do not ask OpenCode to read, plan, edit, verify, repair or start a worktree for the same feature. Use a single feature ID for later calls, with small inspection limits (e.g. `limit: 10`).
5. Document the interaction table below in the guide and exercise it with Task 5. Use the tool panel and bounded output, not OpenCode's native diff, undo, shell or worktrees. Tell operators to reject an unwanted OpenCode permission request and decline a Lean Weave plan at its separate terminal prompt. Removal is local: disconnect via `/mcps`, then disable/delete the named entries; use the existing CLI for state inspection and cleanup.

Keep stderr separate (no `2>&1` or shell wrapper). Explain that project-local MCP config launches an executable with the host user's privileges: use trusted settings and a trusted installed `wl`; the selected agent's tool restrictions neither sandbox subprocesses nor govern other agents. OpenCode `Allow once` gates the tool request only. Do not use `--auto` or save broad `Allow always` grants for this client; saved approvals may affect later `ask` requests. Neither choice can approve a Lean Weave plan. Changing config uses OpenCode reload behavior; restarting a host is a separate recovery case.

### Required Interfaces and Contracts

| User-visible state or action | Operator path and invariant |
|---|---|
| Disabled / pending / failed connection | `/mcps` or `opencode mcp list`; check exact `wl` path, SDK extra, Git top level, protocol and host policy. Do not switch to remote or legacy negotiation as a workaround. |
| Waiting, `busy`, or client timeout | Start/resume may occupy one synchronous slot; no V3 job ID, background completion, polling loop or aggregate deadline. `busy` is a refusal for that call; wait and inspect before any explicit retry. A host timeout is a client response limit only. Do not auto-retry. |
| `review_pending`; declined terminal plan; OpenCode permission reject | Report the feature ID and status. Operator independently runs `wl mcp approve FEATURE_ID --workspace … --operator-config …` in a foreground terminal and confirms only after reviewing the plan. Decline leaves it pending; MCP has no approve or token path. A host `ask` permits only sending the tool request, and rejecting it sends no request. |
| `result`, `diff`, truncation, errors | Show listed task/status data and checkout-relative path/status metadata and the returned `truncated` flag where present. No patch, source body or verification transcript in MCP; a human may inspect the managed worktree locally through documented CLI. Display business status separately from tool/transport failure; document any host simplification of fixed tool errors observed in Task 5. |
| Cancel, retry, restart | `cancel_requested` is intent. Lean Weave alone retries internally. Disconnect or UI interruption is not cancellation and is not durable execution. After reconnect inspect by ID, or explicitly reissue the exact keyed start if admission was unknown. A changed payload conflicts. Known preexisting authorization and a valid service transition are required for resume; inspect unsafe effects or authority drift first. |

### Requirement Evidence

`RULES.md`, ADR-005 §§5–8, `docs/mcp.md` grant and approval contracts, `docs/integration-api.md` start/status/diff/resume rules, and official OpenCode V2 ordered permissions and config precedence. This configuration narrows one named agent; other agents, managed policies and the local OS user's trust boundary are separate. Later V2 agent rules may refine permissions; operator must inspect effective rules when merging overrides. Host metadata/session IDs are neither Lean Weave feature identity nor authority.

### Error Handling and Logging

Use the existing fixed errors and status, with placeholders and synthetic data in examples. No new runtime logger; debug instructions collect only versions, outcome and safe counts. Warn against verbose raw session dumps or pasting plans/prompts into a client.

### Tests

`python -m json.tool docs/examples/opencode.jsonc > /dev/null` and `git diff --check`. Review the exact permission order, placeholders, disabled default and named-entry-only merge. Run `uv run --offline --locked --extra mcp pytest -ra tests/test_cli_mcp.py tests/adapters/mcp/test_tools.py tests/adapters/mcp/test_approval.py` for safe schemas, bounds, grants and PTY decline. Verify all example/README/guide links locally. Task 5 consumes the example and checks live client behavior; Task 6 owns the final observed UI and measurement notes.

### Acceptance Criteria

The example parses, is inert when copied, and specifies the four inspection tools and three conditional control tools. The permission rules deny native read/edit/shell/subagent operations and have no approval exception. The guide covers every state in the table and distinguishes expected behavior from client rendering that Task 5 must verify.

### Verification

Run the static, link and existing regression checks above. This phase is independently complete without the host harness; Task 5 checks both read-only and explicitly granted temporary copies.

## Phase Risks and Mitigations

- V2 config may override a same-named MCP server as an entire record. Instruct operators to merge the two named entries only, preserve unrelated settings and inspect effective agent permissions. Never use `--auto` for this workflow.
- If UI messages are incomplete, give the human a feature-ID-based diagnostic path; do not add a console plugin, heuristic approval or shell passthrough.
- **Rollback:** disable/remove the local named entries and the documentation/example changes. Existing Lean Weave features, checkpoints, approvals and ledger remain valid.

## Phase Completion Checklist

- Example parses, links resolve and focused regressions pass; Task 6 finalizes the version-specific rendering notes.
- Update Task 4 in the index ledger after its required checks.
