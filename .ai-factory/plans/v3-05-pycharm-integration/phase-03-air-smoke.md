# Phase 3: Air smoke verification

- Plan: [index.md](index.md)
- Tasks: 4
- Depends on: Tasks 1–3.

## Objective

Measure the real Air-to-agent-to-MCP path for a named Linux version tuple, or publish the exact remaining manual checks and an honest disposition.

## Current-Code Evidence

| Path / source | Symbols / sections | Reuse |
|---|---|---|
| JetBrains Air in IDEs documentation | External MCP servers, Chat versus Terminal, Local versus New Local Worktree | Documents Air's settings and handoff, not MCP revision negotiation or Lean Weave rendering. |
| [OpenCode V2 ACP documentation](https://opencode.ai/v2/docs/cli/acp) and v2.4.6 `sessions.ts::mcpConfig` | Client-supplied stdio MCP on session creation; registration lifetime is the ACP process and directory | Candidate in Air's Chat surface. The registration mapper does not set `codemode: false` as v3-04's native config does. |
| `tests/integration/support.py`, `tests/adapters/mcp/{test_stdio,_approval_child}.py` | `make_repo`, `git`, `plan_response`, `_config`, `_review_feature`, `ALL`, `_approval_child.main` | Seed offline pending fixtures and exercise independent foreground approval with the existing mock. |
| `tests/adapters/mcp/test_stdio.py`, `docs/mcp.md` | Real CLI `Client` lane, disconnect cases and protocol version | Diagnostic control and authoritative behavior if the actual Air path fails. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `docs/air-in-pycharm.md` | Modify | Fill in version, stage outcomes and reproduction details; include these manual steps if any step is unverified. |
| `.ai-factory/plans/v3-05-pycharm-integration/index.md` | Update at execution | Record exact test commands, dispositions and Task 4 completion. |

## Task 4: Verify the real Air session

### Intent

Verify Air specifically, without treating a settings card, an offline SDK pass, or a native OpenCode pass as evidence that Air delivered and invoked the tools.

### Implementation Steps

1. Record date, OS, PyCharm version/build, Air plugin version, agent/version and Chat/Terminal surface, Lean Weave revision/SDK/protocol, and whether local hands-on interaction and a permitted model are available. Select OpenCode ACP in **Chat** via Air's agent selector as the first candidate. Check that the candidate's native MCP config does not provide a Lean Weave server in the fixture workspace, so calls can be attributed to the Air entry. Mark an agent/transport that cannot consume the external server unsupported for the tested tuple. Without a compatible session or consent for a provider-backed prompt, check settings and discovery without prompting where possible, mark unobserved steps `NOT VERIFIED`, and publish the remaining steps. Stop before any paid Air-agent or DeepSeek request unless explicitly authorized; a fixture-backed Lean Weave run can still incur Air-agent model usage.
2. In the development checkout, run this seed using an installed `[mcp]` environment. It writes only to a disposable temp directory and uses the same mock review fixture as the offline suite. Publish the commands as a developer smoke recipe; users can substitute two distinct disposable pending features in one original checkout.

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

3. Open the fixture checkout in PyCharm. Check the effective path displayed under **Your servers** in **AI → Air → MCP Servers** before editing; a disposable project or profile alone does not isolate the user-level file. Have the operator manually add a unique temporary entry (for example `lean_weave_air_smoke` if unused) based on the read-only example with the installed executable and printed source root. Reload, explicitly enable and save. Start a **new Local Chat** session. Record whether the candidate offers direct named tools or routes through Code Mode; in either case require an agent tool catalog or call record attributing the underlying operations to the temporary entry. Invoke `status`, `result` with `limit: 1`, `diff`, and `approval_status` for the primary fixture, then `status` for a syntactically valid missing ID such as `abc123`. Confirm all four read tools work, no control or approval tool from that entry is available, and the missing ID shows `not_found` or its fixed error message in the observed tool result. A successful agent summary or a wrapper completing without showing the underlying error is not evidence. Compare bounded data to the direct service or SDK for the same arguments; cross-check only common semantics (feature ID, status, stage, reason, next action, and cancellation when applicable) against local `wl status` / `wl result`. The CLI also emits worktree, plan and approval fields and may format usage differently; never paste its full output into the agent or report.
4. Start a **New Local Worktree** session against the same fixture, with the same fixed registration. Repeat `status` on the fixture ID; it still refers to the original source. Create a separate disposable sibling Git worktree from the fixture and, after reloading the temporary entry with the sibling as explicit `--workspace`, retry that ID in a new session; expect `not_found`. If the agent appears to reuse the previous MCP launch, record that observation and repeat with a fresh agent process before judging scope enforcement. Restore the temporary entry to the original fixture root manually. Inspect `git worktree list --porcelain` and `wl worktree inspect FEATURE_ID` from the source to confirm worktree roles; no Air checkout is adopted or cleaned by Lean Weave, and read-only requests create no extra feature worktree. Skip destructive teardown; delete only a test worktree through its owning tool when authorized.
5. For a **bounded control** check under explicit operator consent, enable `--allow-resume --allow-cancel` plus the printed `--operator-config`, reload and open a new Local session. Verify the effective tool surface before invoking controls. Call `resume` on the primary pending feature before approval; expect pending with no implementation. Run `wl mcp approve` in a separate trusted foreground terminal, review the plan, enter anything other than the exact confirmation to decline, and confirm the gate remains pending from Air and CLI. Request `cancel` on the separate cancellation fixture only, then verify intent or terminal state through `status` without equating one with the other. These Lean Weave operations do not dispatch a DeepSeek workflow call.
6. Close and reopen the Air session and re-read the primary pending fixture via a new session; compare the common status fields to CLI after closure and ensure reopening did not synthesize cancellation or completion. To prove the positive approval transition without DeepSeek, run the existing approval child below in the operator's own foreground terminal from the development checkout and manually confirm the exact presented request. This uses `run_approval` with a scripted provider; read the resulting status in Air and CLI and record it as a fixture-backed live UI check. If the actual host exits mid-call, treat admission/result as unknown and follow the existing keyed recovery rules.

   ```sh
   LW_TEST_WORKSPACE=/absolute/fixture/origin \
   LW_TEST_CONFIG=/absolute/fixture/operator.yaml \
   LW_TEST_FEATURE_ID=PASTE_PRIMARY_FEATURE_ID \
     uv run --locked --extra mcp python -m tests.adapters.mcp._approval_child
   ```

7. Only if explicitly authorized for DeepSeek usage, optionally add `--allow-start` and call `start` for a new bounded review request with `mode: "review"` and a stable key, using the real CLI for approval. Observe the pending gate and a truthful post-approval outcome; do not bypass required verification. Record this production-provider check separately from the fixture-backed lane and existing offline start tests.
8. Disable the temporary server via its checkbox and save. First try a new compatible session in the **same source checkout before intentionally restarting the agent or IDE**. Verify absence of the underlying server's tools, even if a generic agent router remains visible. If the previous registration is still usable, mark new-session disable `FAIL`, then separately stop the affected agent process through Air (or restart PyCharm) and check a fresh session again. Report the restart result as a fallback, not as a pass for the original check. If the process/surface cannot expose usable evidence, mark the check `NOT VERIFIED`. Have the operator remove only the temporary entry, reload, and close affected sessions without touching unrelated registrations.
9. Record evidence in three independent groups: **real Air** (per-check results and exact tested tuple), **offline SDK/CLI** (protocol, DTO, scope, and optional SDK evidence), and **production-provider path** (result or `NOT VERIFIED` if authorization or preconditions are missing). Mark `PASS` only with observations, `FAIL` for an attempted adverse result, or `NOT VERIFIED` if not executed or evidence is unavailable. Overall Air `PASS` requires real settings/discovery/reads, bounded control, correct scope, independent fixture-backed approval, fixed error, reconnect and new-session disable checks; an optional production-provider pass does not replace these. An attempted required failure takes precedence over missing evidence. If the agent cannot consume the supported protocol, receive external stdio from Air, or surface result/error details, identify the precise verified limitation and CLI fallback. Do not add compatibility infrastructure. Claim compatibility only for the measured tuple and checks.

### Required Interfaces and Contracts

Air sessions and Lean Weave features are independent. The tool contract is MCP `2026-07-28`, success `structuredContent`, fixed `isError` failures, and narrow launch grants. Trust the original `WorkspaceScope` and persisted workflow response, not a session identifier or agent summary. No end-to-end coverage or savings claim follows from this smoke.

### Requirement Evidence

Original Request §§2, 4–7, 9–10 and acceptance criteria 2, 6–7, 11–12; index decisions A–H; `docs/mcp.md` Human approval and Execution, cancellation and limits; `tests/integration/test_scope.py::test_sibling_worktree_with_same_common_dir_cannot_read_the_feature`.

### Error Handling and Logging

Use only sanitized evidence: version tuple, admitted descriptor type and negotiated revision if observable, tool names, safe codes/statuses, and separate agent/transport/feature observations. If a field is not inspectable, say so; do not infer descriptor or protocol from the settings UI. Do not copy raw logs, secrets, plan text, local paths or review tokens into published evidence.

### Tests

Link the installed-SDK and SDK-free results from Task 2; rerun them if the checkout or installed dependencies changed. Execute Steps 1–9 interactively only when prerequisites are met. No new Air automation, stdout instrumentation or live model dependency belongs in pytest.

### Acceptance Criteria

Guide records an honest live disposition and exact tested version tuple or missing prerequisites. Negative results stay visible, and missing PyCharm/Air/agent availability does not fail offline tests or imply support.

### Verification

Compare the guide's smoke evidence to the checked repository/agent tuple, actual Air tool records, bounded SDK/direct projections and common CLI status fields. Verify that the pre-restart disable result, restart fallback (if needed), and provider-run result have distinct rows. For an unrun case, reproduce the setup up to the blocker and retain `NOT VERIFIED`.

## Phase Risks and Mitigations

- Installing the plugin or logging in does not prove tool handoff; measure the selected agent using an Air-only entry.
- An ACP process can retain registrations as sessions change. Do not equate editing the registry or opening a new conversation with removal from a running agent.
- A paid call or broad user-global grant could be triggered unexpectedly; use a disposable scope, default read-only, inspect before granting controls, and obtain explicit consent before spending.

## Rollback

Disable/remove the smoke entry, reload, close its sessions and retain feature state for inspection. Revert only the guide evidence if it is invalid; no runtime change, migration or cross-owner cleanup.

## Phase Completion Checklist

- Offline result and live disposition are recorded separately.
- Guide contains manual repro steps and compatibility limits for missing or failed evidence.
- Update Task 4 in the index when evidence and disposition are documented.
