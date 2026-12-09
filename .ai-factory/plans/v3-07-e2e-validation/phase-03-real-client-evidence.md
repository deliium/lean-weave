# Phase 3: Installed OpenCode and PyCharm client evidence

Plan: [index.md](index.md)  
Tasks: 3  
Depends on: Phases 1–2 / Tasks 1–2; missing external client prerequisites do not stop Phase 4.

## Objective

Observe actual client behavior for an identified host tuple. Keep scripted SDK results, real-host interoperability and production-provider evidence distinct.

## Current-Code Evidence

| Path | Symbols / tests | Why it matters |
|---|---|---|
| `tests/adapters/mcp/test_opencode.py`, `_opencode_host.py` | `test_opencode_complete_workflow_parity_and_host_overhead`, `OpenCodeHost`, `ScriptedProvider`, `step_usage` | Existing real Linux host and loopback scripted-provider harness; no new client implementation. Current final no-send assertion uses frozen prior counts. |
| `tests/adapters/mcp/test_stdio.py` | `test_cli_discovers_and_calls_status_against_real_fixture` | Air-style settings exercised by the SDK against installed `wl`; no Air IPC or model exercised. |
| `docs/examples/opencode.jsonc`, `docs/examples/jetbrains-air-mcp.json` | Tracked examples | Authority defaults and versioned protocol are already documented. |
| `docs/air-in-pycharm.md`, `docs/opencode.md` | Live smoke procedure; Observed client behavior and Measurement | Existing operator instructions and known host caveats. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `tests/adapters/mcp/test_opencode.py` | Modify | Replace the completed-workflow no-send tautology with pre/post observations. Reuse existing host and provider harness; keep default skips. |
| `$EVIDENCE/client-runs.json`, `$EVIDENCE/commands.log` | Write externally | Sanitized per-case host observations and dispositions; final report is Phase 4. Disposable host configs/launch files stay in scratch. |

## Task 3: Verify real clients on named host tuples

### Intent

Show what the installed hosts actually do, including limitations of their rendering and permissions. An absent or unauthorized environment yields `UNVERIFIED` for that client.

### Implementation Steps

1. In the existing OpenCode workflow test capture the host fixture's routing inventory, checkpoint bytes and journal bytes immediately before and after the read-only OpenCode run; assert unchanged values and no new settled or reserved attempts. Keep the existing separate V1 fixture and PTY completion. Use Phase 2's independent sends/attempt reconciliation for workflow totals; the installed read-only launcher has no mutating grants. Record fixed outcomes, bounded result/diff, catalog, rejection, keyed reconnect and the separate foreground approval. Report `step_usage` and loopback request counts separately as synthetic host observations with an explicit coverage limit for auxiliary calls.
2. Run real OpenCode when a compatible installed binary and isolated host environment are available. Reuse v3-04's disposable host environments, exact modern protocol and no remote integration. Run ordinary host smoke and the interactive Reject case independently so a missing foreground PTY doesn't turn a non-interactive pass into a full host pass. Record version, UTC date, Linux, SDK/protocol, client mode, exact test counts and any attempted failures.
3. For Air, run the read-only installed-launcher portion of [the Air runbook](../../../docs/air-in-pycharm.md#live-smoke-procedure), then its scoped control/cancel, decline, reconnect and disable-before-restart checks. Record IDE/plugin/build/agent versions, surface, settings type, actual tool visibility and model authorization. Use a unique temporary entry and separate cancellation fixture. The read-only entry must use installed `wl mcp serve --workspace <origin>` with no control grants; keep it distinct from the shared-fixture control run.
4. For the Air shared fixture, seed `prepare_case("multi_file_feature", scratch / "air", context_mode=None)`. Stage three commands in owner-only scratch using `_env(case, mode, "success", evidence, feature_id)` and the prepared Python plus `_parity_child.py`, with `mode` set to `serve`, `approve`, or `inspect`. Assign a unique regular evidence file per process; pass the observed feature ID to `approve`. Because the Air settings example has only `command` and `args`, set the entry to the absolute prepared Python and a scratch Python launcher path; this launcher sets only the required `LW_PARITY_*` values and test `PYTHONPATH`, unsets provider keys, and `os.execv`s that Python with the parity child path. No wrapper is added to the repository. Bind only the disposable source and external operator config. Run the `serve` command through the explicitly granted scratch entry and observe real `start(mode="review")` with an ephemeral key; check one pending route and no pre-approval source write. Stop that child, perform manual foreground `approve`, and reconnect the entry in `inspect` mode for typed reads, exact-key replay and zero additional internal sends. Use the installed fixture oracle and compare the tracked worktree output and journal with Task 1's V1 baseline. Use the read-only installed entry for discovery and disable observations. Record missing or adverse actual tool observations separately from SDK results.
5. Stop private clients on completion and remove only the temporary registration when authorized. Record rows for SDK/example, OpenCode CLI, OpenCode interactive, Air UI interoperability and production provider. Real-client `PASS` requires measured outcomes; conflicting tool behavior is `FAIL`; absence of executable, authorization or required observations is `UNVERIFIED`. Air may require an independently authorized agent/model session; without that prerequisite do not start it. Lean Weave always uses the scripted backend in this plan; external model costs are `UNAVAILABLE` unless independently observed at a qualified boundary.

### Required Interfaces and Contracts

- OpenCode and Air use the existing local MCP authorization contracts, explicit client policy and independent terminal review. Neither client approval UX nor prompt text authorizes implementation. No Air restart result can replace the check before restart.
- Candidate comparison covers OpenCode and Air on named real-host tuples using the default V1 shared fixture when available. Strict V2 and repair baselines are shown by the lower-level matched offline lanes; don't imply these ran in the IDE.
- `client-runs.json`: `schema_version: 1`, checked candidate, UTC time, client/build/surface, negotiated SDK/protocol when observed, operation/outcome labels, send and usage observation flags, assertions reached, and fixed blocker category. Omit identity tokens, raw configs, control confirmations, SDK/service sessions and path values.

### Requirement Evidence

Index rows B–E and H; ADR-005, v3-04 phase 03, v3-05 phase 03, and the checked-in host guides. The OpenCode configuration interpretation follows the [OpenCode V2 MCP guide](https://opencode.ai/docs/mcp-servers); installed behavior is recorded by the tests.

### Error Handling and Logging

On failure or timeout, reap private children, leave no new admissions on reconnect and do not auto-retry. Distinguish host startup, tool permission refusal, local service refusal and business failure. Record only safe observations and counts; do not retain raw client/model transcripts, logs with secrets, or personal settings.

### Tests

```bash
uv run --offline --locked --extra mcp pytest -q -ra -m 'not network' \
  tests/adapters/mcp/test_opencode.py tests/adapters/mcp/test_stdio.py \
  tests/adapters/mcp/test_tools.py tests/adapters/mcp/test_approval.py
```

With the locked environment provisioned, run on Linux from the source root; set `PY` to the absolute prepared environment Python and use the foreground operator terminal for the second command. Reuse the previously verified v3-04 namespace pattern:

```bash
scratch=$(mktemp -d "${TMPDIR:-/tmp/opencode}/lw-v307-host.XXXXXX")
bwrap --ro-bind / / --bind "$scratch" "$scratch" --dev /dev --proc /proc \
  --unshare-net --die-with-parent -- env TMPDIR="$scratch" \
  PYTHONDONTWRITEBYTECODE=1 LW_OPENCODE_SMOKE=1 "$PY" -m pytest \
  -p no:cacheprovider --basetemp="$scratch/pytest" -ra tests/adapters/mcp/test_opencode.py

scratch=$(mktemp -d "${TMPDIR:-/tmp/opencode}/lw-v307-pty.XXXXXX")
bwrap --ro-bind / / --bind "$scratch" "$scratch" --dev /dev --proc /proc \
  --unshare-net --die-with-parent -- env TMPDIR="$scratch" \
  PYTHONDONTWRITEBYTECODE=1 LW_OPENCODE_SMOKE=1 LW_OPENCODE_INTERACTIVE=1 \
  "$PY" -m pytest -s -p no:cacheprovider --basetemp="$scratch/pytest" -ra \
  tests/adapters/mcp/test_opencode.py::test_opencode_interactive_reject
```

For Air, record the exact executed steps and installed build from the linked live smoke procedure, then the separate shared-fixture evidence if authorized. The package SDK lane is mandatory even if neither real client can run.

### Acceptance Criteria

- The offline fallback/discovery/grant/approval checks pass. Host evidence names the tuple and records pass/fail/unverified per required operation, with separate reconnect and disable results where applicable.
- For evidenced hosts: zero unauthorized/duplicate effects, no post-terminal dispatch, and expected typed/host-projected outcomes. For missing hosts: an explicit blocker, no fabricated equivalence claim and no readiness pass for that row.

### Verification

Check actual test counts and observed actions against the client evidence JSON and recorded repro commands. Any adverse attempted result remains a failure even if a different host or the SDK passes.

## Phase Risks and Mitigations

- Client registration, permissions and protocols vary by build. Limit the claims to observed tuples. `uv --offline` alone does not isolate child networking.
- Rollback: stop only the disposable hosts and remove only their temporary entries/wrappers. Revert the OpenCode assertion change if needed; no product/client config migration.

## Phase Completion Checklist

- Record explicit dispositions including `UNVERIFIED` where required, then update only the index checkbox.
