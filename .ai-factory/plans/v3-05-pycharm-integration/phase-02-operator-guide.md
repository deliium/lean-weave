# Phase 2: Operator guide

- Plan: [index.md](index.md)
- Tasks: 3
- Depends on: Tasks 1–2.

## Objective

Publish an actionable Air-in-PyCharm guide that uses the existing server, pins one source checkout, and gives the operator distinct recovery paths for the agent session, connection and feature.

## Current-Code Evidence

| Path | Symbols / sections | Reuse |
|---|---|---|
| `docs/mcp.md`, `docs/integration-api.md`, `docs/worktree-workflow.md` | Launching, Grant matrix, Human approval, recovery, route ownership | Link the canonical contracts instead of reproducing the API. |
| `docs/opencode.md`, `docs/examples/opencode.jsonc` | Read-only first, interaction map and local recovery | Reuse setup structure; Air format, tool presentation and permissions differ. |
| `src/lean_weave/integration/service.py` | `WorkspaceScope`, `_revalidate_scope`, `start`, `resume`, `cancel` | One trusted launch scope; no caller path or approval fields; keyed admission. |
| `src/lean_weave/worktree/manager.py` | `lookup_scoped`, `create_keyed`, `adopt`, `cleanup`, `revalidate_locked` | Scope, ownership and target commitments remain service responsibilities. No adopt/cleanup tool in MCP. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `docs/air-in-pycharm.md` | Create | Version matrix, setup, operation examples, boundaries, troubleshooting, teardown and manual smoke procedure. |
| `README.md` | Modify | One entry in the existing documentation table. |
| `docs/mcp.md` | Modify | One Air guide link in See also, preserving the OpenCode link and the shared contract. |

## Task 3: Document setup and recovery

### Intent

Let a Linux user configure and remove the integration without installing a new service or changing Lean Weave defaults.

### Implementation Steps

1. Describe PyCharm 2026.2 with the Marketplace Air plugin, and 2026.3 with bundled Air enabled under Settings → Plugins, as **vendor-documented availability**. Put observed tuples and a separate `PASS` / `FAIL` / `NOT VERIFIED` field in the guide; initialize live evidence to `NOT VERIFIED`. Distinguish Air in IDEs (target) from standalone Air, Air Teams/cloud and legacy AI Assistant. Air can host an ACP agent; Lean Weave only serves MCP. Distinguish Settings → **AI → Air → MCP Servers** (external servers Air passes to agents) from **AI → MCP Server** (PyCharm's own server for external clients); `jetbrains_air_ide` is separate from `lean_weave`.
2. Link the example and optional MCP install instructions. From a trusted terminal verify the absolute executable and canonical Git top-level path (`git -C /path/to/checkout rev-parse --show-toplevel`, confirm with `realpath`). In **AI → Air → MCP Servers**, check the path shown under **Your servers** and use **Edit MCPs** to merge just the `lean_weave` entry into the Linux user-level `~/.jetbrains/mcp/mcp.json`. Save, click **Reload**, select/clear the checkbox explicitly (new entries can be on by default), click **OK**, then start a **new** compatible Air agent session. For removal, disable or delete only that entry, reload, close affected sessions, and confirm absence in a new one. If the tools remain visible, stop the affected agent process through Air, or restart PyCharm if no separate stop is available, then check again; report this distinction in the tested-version notes. The optional SDK can be omitted if no other client uses it.
3. Explain that the selected agent and surface must accept an external local stdio server via Air and negotiate Lean Weave's supported revision. Use OpenCode ACP Chat as the candidate, not a certification of every OpenCode or Air version. Do not register the same server in native OpenCode config during Air verification. OpenCode may retain injected registrations in the session directory for the life of the ACP process; a new Air conversation alone does not prove a process restart. Account login, Air's enable checkbox and agent-specific operation modes/confirmations are independent of Lean Weave launch grants and human review. Use the least-permissive viable agent mode and avoid enabling native shell or file permissions for this integration; Lean Weave grants do not constrain separate agent/IDE tools. A disposable project or IDE settings profile does not establish isolation of `mcp.json`. Even a different IDE project may receive a server for the configured checkout.
4. Include a compact operation map: default `status`, `result`, `diff`, `approval_status`; `--allow-start` adds review-only `start` with a stable valid idempotency key, `--allow-resume` adds `resume`, and `--allow-cancel` adds `cancel`. Start/resume require `--operator-config` at a canonical absolute path outside the source checkout and Git dirs. No approvals, raw plans, hunks, cleanup, release admin or shell tools in MCP. The trusted user runs `wl mcp approve FEATURE_ID --workspace /absolute/source --operator-config /absolute/operator.yaml` in a foreground terminal they control, reads the presented plan and manually confirms or declines. A pending resume cannot accept a gate; never capture, paste or automate a token. Mention that the installed server cannot inject an isolation backend for workspace-code checks and must fail closed rather than skip required verification.
5. Show four identities: open IDE project, Air session cwd (Local or New Local Worktree), explicit Lean Weave source checkout, and Lean Weave-managed feature worktree. Start in **Local** mode for Lean Weave tasks: Lean Weave will create its own managed worktree; using Air's New Local Worktree for the same job is redundant. A fixed MCP launch continues to address its explicit source in either mode; it never switches to, adopts, or removes the Air checkout. Do not register an Air-managed worktree as the supported source for this integration. A sibling may be a valid Git root when explicitly bound but cannot inspect the first root's feature ID. Use the returned feature ID in the same checkout; use existing trusted CLI inspection/cleanup only for Lean Weave-managed records. A worktree is not a security sandbox.
6. Write a troubleshooting table based on these distinctions:
   - **Air session:** PyCharm missing (use CLI/SDK), unsupported version or missing/disabled plugin (check availability), agent lacks external stdio support (choose a compatible agent or use the CLI), settings missing/disabled (merge/reload/enable and start a fresh session). If registration is visible but tools are absent, check capability, surface, permissions and protocol. An agent can route MCP calls through Code Mode rather than showing each name in its catalog; look for evidence of the underlying server and operation. A visible server card or agent summary alone does not establish tool discovery.
   - **MCP transport:** wrong executable or launch failure (test path/help, check optional extra, args, scope and stderr); legacy-only negotiation, unsupported wire or discovery failure (record exact symptom and use a compatible client; do not add a bridge). Timeout/Stop/close/restart is not successful execution or feature cancellation. After reconnect inspect by original source and feature ID; if initial admission is unknown, only replay the identical keyed review request; never invent a new key or rerun automatically. Only explicit `cancel` requests feature cancellation.
   - **Feature:** `invalid_scope` or `not_found` means check exact repository/feature and avoid scope guessing; `state_unavailable`/`inspection_required` or `operation_uncertain` means inspect via `wl status`, `wl result`, `wl worktree inspect` from the original source; no state surgery. `review_pending` requires trusted review; stale approval fails closed (`approval_conflict` or unavailable challenge). `budget_exhausted`, incomplete/interrupted outcomes, and `cancel_requested` are feature results, not completion. A bounded `diff`/`result` can be truncated; use permitted smaller limits; an oversized projection yields fixed `operation_failed`, not a partial successful call. Preserve bounded structured results and path attribution where present; avoid claiming source bodies or a fallback text rendering. `busy` is the only retryable tool error; reinspection comes before any new operation.
7. Add the concrete smoke procedure from Phase 3 and link the guide from both entry points. Keep product/runtime, package metadata, V1/V2 settings and formal release instructions unchanged.

### Required Interfaces and Contracts

Read-only is the shipped example. Control grants are intentional manual launch options and fail closed under existing service authority. Feature business states come from typed projections; transport errors are not feature states; Air session completion says nothing about Lean Weave completion.

### Requirement Evidence

Original Request §§2–7, 9–10; decisions A–H in the index; ADR-005 §§5–9; `docs/mcp.md` grant matrix, wire contract and recovery; JetBrains settings, session and agent interaction docs linked in `index.md`.

### Error Handling and Logging

Point the operator to sanitized stderr and bounded error codes. Preserve `LEAN_WEAVE_LOG_LEVEL` behavior, keep stderr separate, and never request raw ACP records, prompts, secrets, approval input or checkpoint contents as support evidence.

### Tests

Re-run Task 2's suite if the example or options change. Validate the JSON with `python -m json.tool docs/examples/jetbrains-air-mcp.json`, check new relative links resolve, and compare each command with `wl mcp serve --help` or `wl mcp approve --help`. Follow the guide in a disposable setup only in Phase 3.

### Acceptance Criteria

The guide distinguishes documented availability from measured interoperability and covers installation, setup, trust, identities, recovery and removal without changing real settings, grants, or wire/schema behavior.

### Verification

Run `git diff --check`; manually verify the links and CLI help, then cross-check the guide against the Task 1 example and `docs/mcp.md` grant matrix.

## Phase Risks and Mitigations

- A globally enabled entry remains usable from other compatible sessions; make the explicit root and new-session semantics prominent.
- Feature resumption may be mistaken for Air session resumption. Document the three independent state layers and example failures.

## Rollback

Remove the guide and its two links. An operator can disable/remove only the Air entry and close its old sessions without touching checkpoints, worktrees, OpenCode or other registered servers.

## Phase Completion Checklist

- Guide, links and command examples meet the acceptance criteria.
- Update Task 3 in `index.md` after verification.
