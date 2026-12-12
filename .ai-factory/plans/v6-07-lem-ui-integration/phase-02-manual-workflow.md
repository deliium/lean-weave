# Phase 2: Manual workflow and interaction baseline

Plan: [index.md](index.md)\
Tasks: 2–3\
Depends on: Phase 1 / Task 1

## Objective

Document the smallest usable install-free route for an already-prepared feature, then establish whether a product-owned Lem view solves any user-visible problem.

## Current-Code Evidence

| Path | Symbols / behavior | Why it matters |
|---|---|---|
| `src/lean_weave/cli/app.py`, `src/lean_weave/cli/commands/feature.py` | `status_command`, `result_command`, `_print_view`; no top-level structured `diff` command | Native human reads need no optional SDK but can render paths and approval material. |
| `src/lean_weave/cli/commands/mcp.py`, `src/lean_weave/adapters/mcp/{tools,approval}.py` | `serve`, `approve`, `ToolRegistry`, `run_approval` | Bounded metadata comes from read-only stdio; human review goes through a separate terminal. |
| `docs/{mcp,opencode,worktree-workflow,v4-execution-contracts}.md` | Existing options, trusted checkout, operator config and optional pane supervision | Link to existing contracts instead of duplicating setup or authority. |
| `src/lean_weave/benchmark/fixtures/manifests/single_file_feature.json` | Packaged reviewed fixture with `src/greeter.py` | Representative workflow state for terminal/MCP comparison; no live agent. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `docs/lem.md` | Create | Small manual guide with verified commands, fallbacks, trust boundary and probe scope. |
| `README.md` | Modify | Add one link in the documentation table. |
| `.ai-factory/plans/v6-07-lem-ui-integration/index.md` | Modify during execution | Task ledger and compact aggregate receipt; no raw captures. |

## Task 2: Document the install-free workflow

### Intent

Let the owner inspect a feature and approach approval using already available tools, even when no optional editor or pane manager is usable.

### Implementation Steps

1. In `docs/lem.md`, show an existing Herdr terminal layout: Lem ncurses in one pane when available and verified, optional already-open OMP in a neighboring pane, `wl` commands in a separate operator-controlled terminal/pane. Use only launcher instructions verified in Phase 1; document webview as unverified or separate if it cannot run in this layout. Do not configure hooks, start a vendor server programmatically, or instruct OMP to act on a feature. When an agent can drive the terminal, use a separate terminal it cannot control for review. If Herdr or OMP is missing, omit that pane; if Lem is missing, use an ordinary terminal.
2. From the owning Git top level, require a freshly selected feature ID and show `wl status FEATURE_ID` and `wl result FEATURE_ID` for direct human use. Remind the operator to recheck the checkout and ID after editor restart/pane reuse and whenever an ID is absent, invalid or stale. Show no automatic restore, retry, start, resume, cancel or approval. Mark structured changed-path metadata unavailable on the CLI-only arm if existing summaries do not suffice; do not use an unscoped `git diff` workaround.
3. For an already available, compatible editor MCP client, link to existing setup and show only `wl mcp serve --workspace /absolute/canonical/checkout` as a host-owned stdio launch with no mutation grants. Present status/result/approval snapshot/relative changed paths (`diff(limit=32)` or lower). Preserve `availability` and `truncated` independently: only `clean` means a clean scan; `filtered`, `archived` and `unavailable` with no entries do not establish cleanliness, and `changes` shows only admitted entries. If the SDK/client is absent, the client requires an LLM round trip, or it cannot negotiate safely, mark the provider-free editor lane unavailable; do not ask an agent to call the tools.
4. Explain that `approval_status` is a hint, even when it reports `review_pending`. The separate `wl mcp approve FEATURE_ID --workspace /absolute/canonical/checkout --operator-config /absolute/path/operator.yaml` command does not need the MCP SDK; it still needs the trusted existing config and an operator-controlled foreground TTY. Without either, keep the guide on inspection. No copy/paste of tokens, editor keybinding, agent decision or automatic retry. Decline and expiry leave the review unchanged; `next_action=inspect` is not an invitation to retry or renew. Show how to re-read status after an uncertain/lost receipt. Link to `docs/mcp.md` for expiry and recovery. Add the README link and complete the configured docs checkpoint.

### Required Interfaces and Contracts

- Read-only path: manual `wl status`/`wl result` in a human terminal or `FeatureRequest` / `ResultRequest` / `DiffRequest` through the existing MCP grants, with no client-supplied checkout path in a request. For MCP claims identify the tested host/client build. A Lem MCP **server** cannot stand in for a compatible **client**.
- Present no raw patch/source, tokens, raw checkpoint, automated shell action or worktree path in any editor/agent projection. Human terminal output can include approval material; never capture it into an editor buffer, agent context, pane sync, transcript or evidence.
- Reads/restart/decline have no workflow mutation. A real affirmative `wl mcp approve` can continue the workflow and incur model use; no live affirmative choice is part of this plan's execution.

### Requirement Evidence

Original Request work 2, 4 and 5; ADR-005 §§5–8; `docs/mcp.md` grant matrix and human approval; `docs/v4-execution-contracts.md` observation limits.

### Error Handling and Logging

Show the fixed service/error category or “unavailable”; never use a cached success after failure. No product logging changes. Record sanitized availability/disposition only, without IDs, tokens, paths, plan contents or raw terminal output.

### Tests

Reuse Phase 1 regressions. Verify each guide command against existing `wl --help`, `wl mcp serve --help` and `wl mcp approve --help` from the pinned local environment (10 seconds each; no changes to user configuration). Walk the fallback on the packaged fixture, reselect after restart/close, check wrong checkout, and decline/verify still pending. For changed-path labels reuse the assertions in `tests/integration/test_inspection.py` and `tests/adapters/mcp/test_tools.py`. For approval reuse the existing PTY harness; do not approve a live feature.

### Acceptance Criteria

An operator can follow the guide without installing software or launching an agent; only the separate operator-owned terminal can decide a review. Each unavailable tool has a documented fallback; unsupported renderer/client lanes are labeled.

### Verification

Compare the guide against Phase 1 receipts and inspect the two-file docs diff for real commands, valid links and no instructions to install or enable automatic controls. If no Lem build is present, the guide still passes for the verified terminal route and identifies the unrun Lem steps.

## Task 3: Measure the existing interaction routes

### Intent

Identify a repeatable usability or functionality gap before considering any implementation.

### Implementation Steps

1. Freeze the task and expected outcome before timing. Select the owning scope, inspect the pending fixture and decline on the independent TTY; select the separate completed fixture, read its result and changed-path availability; close/reopen the view, explicitly reselect, and re-read status. Include unknown ID and a foreign/sibling checkout as untimed refusal controls. Note any changed-path requirement the owner actually needs (a CLI summary may suffice); only equivalent outputs count for paired timing.
2. Seed fixture states under a private temp root outside the repository, without persisting a helper in project files. In an isolated scratch invocation with the existing `.venv`, offline `lean_weave.benchmark.offline` helpers and `pytest.MonkeyPatch.context()`, call `prepare_case("single_file_feature", root / label)` with separate `pending` and `completed` labels. Bind each case with `bind_feature_session` and `install_gateway_transport`. For the pending seed use `ScriptedTransport(review_plan_only_script(case.manifest))` and `invoke_cli("--config", str(case.config_path), "feature", case.manifest.request, "--review")`; assert `reason=review_pending`. For the completed seed use `ScriptedTransport(success_script(case.manifest, case.shadow))` and the same call with `--auto` **only inside the injected, offline setup**; assert `status=success` and the packaged oracle passes. Use `parse_view` in memory to extract the synthetic case ID. Only test-local origin/config/ID handles are handed to the operator, never copied into receipts. All preparation precedes timing. In timed trials use only reads and decline; do not invoke a real approval against a fixture expecting a scripted gateway outside the harness.
3. Name the ordinary standalone terminal and the documented manual layout separately when both can run. Add the best already-available provider-free editor-MCP route only when directly tested (no agent invocation). If connection/tool access is unverified, mark `NOT EVALUATED`. If one route is available, run five bounded single-route trials to describe that route's capability and cost; no paired convenience or comparative claim. Missing required output on an exercised route is a functional observation; missing tools or untested hosts are not.
4. For two comparable routes, run five paired trials alternating order, at most two minutes per route/script, with equivalent frozen states. Count each command or submitted answer once; each deliberate view switch and each required reselection once, without counting the same action twice. Record per-step outcomes and medians. To justify a functional candidate, an owner-required output must be absent in at least three of five trials on applicable supported routes, and no verified install-free route may cover it. To justify a convenience-only candidate, record an owner-confirmed recurring workflow and name two executed, complete routes: an existing reference and the ordinary required layout. On the same steps, identify at least two extra manual actions and five additional seconds in at least three paired trials. If the faster reference can be used as-is, prefer it. An incomplete or untested comparator cannot support a convenience claim. Any later prototype compares to the best complete existing route for convenience, or to the shared steps of the best available existing route for a functional gap.

### Required Interfaces and Contracts

Use only Phase 1 reads and the Task 2 terminal path. Capture pre/post fixture routing, checkpoint, checkout and ledger equality for read/decline intervals; use scripted gateway counts where available. Report interaction time and actions separately from workflow send counts, tokens and spend. Fixture creation and any scripted positive native approval are separate from the measured interaction interval.

### Requirement Evidence

Original Request goal, single ownership/measurable value, work 1–5 and decision gate; V3-07 internal parity and V4-05 manual disposition. A complete verified route may close as already covered.

### Error Handling and Logging

Unexpected sends, state change, unsafe output or wrong-scope data fails the trial and blocks candidate work; investigate in the existing owner path. Missing build/client or denied test environment yields `NOT EVALUATED` for that lane. Store only aggregate counts, sanitized status categories and elapsed times in the plan ledger.

### Tests

Run the Phase 1 bounded command with its private `TMPDIR`, selecting `tests/integration/test_cli_parity.py`, `tests/adapters/mcp/test_approval.py` and `tests/adapters/mcp/test_stdio.py`. Manual cases above are needed for real UI claims. If the verified preinstalled environment is unavailable, record `NOT EVALUATED` instead of installing.

### Acceptance Criteria

Record a bounded paired interaction baseline or an explicit evidence blocker. Existing safe completion closes the gap as already covered unless the owner-confirmed measured convenience threshold is met. Missing evidence cannot grant GO.

### Verification

Compare the recorded per-arm outcomes against the predeclared script, timing and action rules, and confirm no model sends or writes attributable to inspection.

## Phase Risks and Mitigations

- **Rollback:** Remove the README link and new guide if withdrawn. Close the scratch views and discard only test-owned ephemeral selections. No product data, approval state, worktree or settings cleanup is required.
- **Estimated overhead:** 0 added provider sends/tokens and $0 provider spend for the read/decline paths; 0–4 existing reads per inspection, based on chosen route. Per comparison, five paired trials allow up to 20 operator minutes plus setup and refusal controls; a single-route run allows up to 10 operator minutes plus setup and refusal controls.

## Phase Completion Checklist

- Both tasks satisfy their acceptance criteria; unavailable lanes and trust limits are explicit.
- Update only the corresponding task checkboxes in `index.md`.
