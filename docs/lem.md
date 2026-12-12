# Lem CLI / MCP frontend (manual)

Lem is an **optional** terminal frontend for inspecting Lean Weave feature state.
This guide adds no editor plugin, no new service, no transport, and no second
workflow engine. It documents how to arrange already-installed tools and how to
use the existing operator surfaces:

`operator terminal → wl status|result` or `editor client → wl mcp serve → FeatureService → FeatureSession → WorkflowOrchestrator`

Only a separate operator-owned terminal can decide a review. An editor, agent,
pane manager, or terminal buffer is never approval authority.

## Compatibility status

| Item | Status | Notes |
|---|---|---|
| Lem CLI `2.3.0-18e91fe80` | Advertised only | `lem -h` lists `sdl2`, `sdl3`, `ncurses`, `webview`, `-q`, `-v` and `-e`. |
| Lem ncurses renderer | Startup/exit verified | Launched in an isolated throwaway home under a PTY with network isolation; rendered the dashboard and exited with status 0. No Lean Weave view or client negotiation was exercised. |
| Lem webview renderer | **NOT VERIFIED** | Isolated probes produced no interactive output; no display-backed run is claimed. List it separately; do not assume it works in a Herdr pane. |
| Lem native MCP **client** | **INCOMPATIBLE** | The pinned Lem extension is an inbound HTTP `/mcp` **server** on protocol `2024-11-05`, not a client for Lean Weave's local stdio surface. |
| Lean Weave local MCP adapter | Verified by project tests | Local stdio, protocol `2026-07-28`, read-only grants by default. See [Local MCP adapter](mcp.md). |
| Herdr `0.9.5` | Manual layout only | Optional pane manager. It carries no workflow or approval authority. |
| OMP `19.4.9` | Manual layout only | Optional neighboring pane. Do not ask it to act on a feature. |
| Live Lem UI run | **NOT VERIFIED** | The steps below are a manual procedure, not a certified integration. |

## Trust boundary

- Use a terminal the operator controls. If an agent can drive a terminal, keep a
  **separate** terminal that it cannot control for review.
- Never copy terminal output, feature IDs, tokens, plan material, or paths into an
  editor buffer, agent prompt, pane sync, transcript, or evidence file.
- Reading status, re-reading a view, declining, or restarting an editor has no
  workflow effect. Only an explicit foreground `wl mcp approve` decision acts.
- No tile, pane, or editor state is workflow state. Do not restore selections
  from disk or assume a pane still points at the same checkout.

## Prerequisites

- Linux with a canonical Git top level for the owning checkout.
- The trusted Lean Weave executable is installed (`command -v wl`, or
  `.venv/bin/wl` in a source checkout).
- Optional only: a Lem build with the ncurses interface, Herdr, OMP, and the
  optional MCP extra for an editor client. None of these is required for the
  terminal route.

## Layout with Herdr (optional)

Use an existing session; do not add hooks, keybindings, or startup automation:

1. **Lem pane** — run `lem -i ncurses` only if the interface is available and
   you have verified it starts and exits. Leave webview out unless you have
   separately verified it in this layout.
2. **Neighbor pane** — an already-open OMP session may stay visible for
   reference. Do not configure it to start, resume, cancel, or approve Lean
   Weave work.
3. **Operator terminal** — a separate pane or window for `wl` commands. Keep the
   review decision in this terminal.

If Herdr is missing, use ordinary terminal splits or windows. If Lem is missing,
use the ordinary terminal. If OMP is missing, omit that pane. Do not install a
tool just to follow this guide.

## Inspect without an editor

Run from the owning Git top level and use a freshly selected feature ID:

```bash
cd "$(git rev-parse --show-toplevel)"
wl status FEATURE_ID
wl result FEATURE_ID
```

`wl status` prints the workflow status, stage, reason, next action, changed-path
state, and bounded task/usage detail. `wl result` prints the terminal/archived
result projection. Both are read-only.

Changed-path labels:

- `changes=clean` is the only result that establishes a clean scan.
- `changes=archived` and `changes=unavailable` are not clean.
- `changes=modified` is followed by `modified=N` and up to 32 relative paths.
- Do not substitute an unscoped `git diff`; it is not a workflow projection and
  can expose material the operator view would not.

After an editor restart, pane reuse, or checkout change, recheck the repository
and select the ID again. Missing, foreign, invalid, or stale IDs surface as the
same fixed `routing_missing` refusal (the client service projects it as
`not_found`); stop and reselect. There is no automatic restore, retry, start,
resume, cancel, or approval from a read.

## Read-only editor MCP lane

Only use this lane with an already installed client that can negotiate Lean
Weave's local stdio surface **without an LLM round trip**. Existing setup guides:

- [Local MCP adapter](mcp.md) — wire contract, grants, limits, recovery
- [OpenCode client](opencode.md) — opt-in project config and permissions
- [JetBrains Air in PyCharm](air-in-pycharm.md) — Air registration; live Air is
  **NOT VERIFIED**

Start host-owned stdio with no mutation grants:

```bash
wl mcp serve --workspace /absolute/canonical/checkout
```

The read-only surface is `status`, `result`, `diff`, and `approval_status`.
`diff` returns relative-path metadata only; pass `limit` of 32 or lower. Treat
`availability` and `truncated` as independent: an empty `filtered`, `archived`,
or `unavailable` list does not establish cleanliness, and `changes` shows only
admitted entries.

If the SDK or client is absent, the client requires a model round trip, or it
cannot negotiate safely, mark this lane **unavailable** and use the terminal
route. Do not ask an agent to call the tools on your behalf.

## Approaching approval

`approval_status` is a hint, even when it reports `review_pending`. It is not an
approval action and does not renew a gate.

A real decision stays in the separate operator terminal and does not need the
MCP SDK:

```bash
wl mcp approve FEATURE_ID \
  --workspace /absolute/canonical/checkout \
  --operator-config /absolute/path/operator.yaml
```

This still requires the trusted operator config and a foreground controlling
TTY. Without either, keep the session read-only. Do not copy/paste approval
tokens, bind an editor key, let an agent decide, or retry automatically. Decline
and expiry leave the pending review unchanged, and `next_action=inspect` is not
an invitation to retry or renew. If a receipt is lost or the outcome is
uncertain, re-read `wl status FEATURE_ID` instead of repeating the decision. See
[Human approval and recovery](mcp.md#human-approval) for expiry and recovery
rules.

## Fallbacks

| Situation | Action |
|---|---|
| Lem not installed or not verified | Use an ordinary terminal. |
| Webview unavailable | Use ncurses or the ordinary terminal; do not infer webview support. |
| Herdr missing | Use ordinary terminal splits. |
| OMP missing | Omit the neighbor pane. |
| No compatible editor MCP client | Stay on `wl status` / `wl result`. |
| Editor restart or pane reuse | Reselect the checkout and feature ID; re-read status. |
| Missing/foreign/stale ID | Stop on the fixed `routing_missing` / `not_found` refusal and reselect. |
| Stale view after a timeout | Discard it; re-read only after the call settles or a verified read-only reconnect. |
| Uncertain approval receipt | Re-read `wl status`; never retry blindly. |

## Limits

This guide is install-free and makes no runtime or token-savings claim. The Lem
ncurses renderer was exercised only for startup/exit in an isolated home; no Lean
Weave view, client negotiation, Herdr/OMP session, agent handoff, or model call
was exercised. Lean Weave's local MCP surface and its tests are internal
evidence, not independent release certification.
