# Phase 1: Audit ACP and MCP capabilities

Plan: [index.md](index.md)  
Tasks: 1  
Depends on: V4-06's ACP disposition; V4-07's local-worker disposition. The verified Air runtime prerequisite was checked and is **not satisfied**.

## Objective

Identify complementary client/agent roles and distinguish source support, observed protocol behavior, and verified Lean Weave workflow behavior.

## Current-Code Evidence

| Source | Evidence |
|---|---|
| `src/lean_weave/integration/service.py` and `contracts.py`; V3-02 | Public API v1: strict DTOs and host-issued `WorkspaceScope`; bounded `status`, `result`, `diff` and review projections; keyed `start`, explicit `resume`/`cancel`, and trusted `review_challenge`/`decide_review`. `capabilities()` reports synchronous operation and no durable jobs. |
| `src/lean_weave/workflow/session.py`, `state.py`, `orchestrator.py`, `src/lean_weave/worktree/manager.py`; ADR-001/002/004 | Existing session and worktree manager own execution and routing. The native driver validates the plan and checkpoints `FeatureState`; a keyed route and an eligible checkpoint have different recovery guarantees. |
| `src/lean_weave/adapters/mcp/tools.py`, `server.py`, `stdio.py`, `approval.py`; V3-03/04/06 | Explicit local `wl mcp serve`; default discovery offers `status`, `result`, `diff`, `approval_status`. Control tools require launch grants. Human review stays in a separate foreground terminal; MCP has no review-decision, arbitrary source, context-packing, or shell tool. |
| `src/lean_weave/cli/commands/mcp.py::serve`, `src/lean_weave/adapters/mcp/stdio.py::_admit_local_wire`, `src/lean_weave/adapters/mcp/server.py::_serve` | Scope is checked before serving. The wire accepts two correctly directed pipe descriptors or two distinct connected Unix stream descriptors. A fixed transport rejection can be logged with a clean process exit; exit status alone cannot certify MCP startup. |
| `src/lean_weave/workflow/context_lifecycle.py`, `src/lean_weave/context/packer.py`, `src/lean_weave/context/dependency_coverage.py`; ADR-004 and V3-07 | V1 remains the default; V2 uses native scoped context, including its index/retrieval/packing/cache where enabled. Required source and dependency/anchor checks remain in the native path. An ACP attachment is not admitted source or a substitute for these checks. |
| `docs/examples/jetbrains-air-mcp.json`, `tests/adapters/mcp/test_stdio.py::test_cli_discovers_and_calls_status_against_real_fixture`; V3-05 | Uses the published Air example with the pinned MCP SDK and real `wl`, including a checkout path with a space and a different cwd. Asserts structured service parity, forbidden control, malformed/unknown IDs, and sibling checkout scope. It does not launch Air or an ACP agent. |
| `docs/air-in-pycharm.md`, `docs/v3-readiness.md`; V3-05/07 | Air Chat is an ACP client and can forward an external local MCP registration to a compatible agent according to [Air help](https://www.jetbrains.com/help/air/air-in-ides-extend-agent-capabilities.html). Live handoff, tool rendering, decline/reconnect and disable behavior remain unverified. Air and legacy JetBrains AI Assistant are distinct surfaces. |

## Files to Change

| Path | Action |
|---|---|
| `.ai-factory/plans/v4-08-acp-agent/phase-01-capability-evidence.md` | Create the version and test receipt. |
| `.ai-factory/plans/v4-08-acp-agent/index.md` | Record completion of Task 1 in the sole ledger. |

## Task 1: Bind protocol and native evidence to versions

### Intent

Establish a reproducible comparison baseline without relying on plan or roadmap labels for implementation status.

### Implementation Steps

1. Inspect clean Git HEAD, accepted ADRs and rules, completed V3 evidence, executable paths and tests. Check for an existing plan ID before creating the bundle. Bind prior stage claims to the records linked in the index.
2. Bind the Air editor candidate, installed OpenCode and OMP to the observations below. Use tagged source for agent-side behavior and installed metadata for the editor; the public Air help describes the supported surface but does not verify this exact editor-to-agent handoff.
3. Run the isolated native lane and bounded no-prompt ACP observations. Keep the direct OMP launch, relay observation and SDK positive control distinct. Record tool discovery only if tool names and the MCP revision are observed on the same child connection.

### Required Interfaces and Contracts

- ACP client: Air Chat or the audit's scripted caller. OMP and OpenCode `acp` are **agents** on the ACP side. When hosting a local MCP registration, the agent is an **MCP client** and Lean Weave is the **MCP server**. Lean Weave's MCP `2026-07-28`, service API `1`, and ACP protocol `1` are independent.
- `wl mcp serve --workspace <absolute-git-checkout>` is an operator-owned launch. The host-supplied ACP session directory is not a Lean Weave grant. The checked-in Air example has no execution grants; its registration alone cannot start a feature or decide review.

### Requirement Evidence

| Pin or artifact | Observation and limit |
|---|---|
| Lean Weave `3e18166a9cfcdd02572baedc28086dc683e17707`; `.venv` Python `3.12.14`; optional `mcp==2.3.0` (`pyproject.toml`, `uv.lock`) | Inspected clean `main`; no ACP adapter or ACP suite. Installed SDK pin and local MCP lane verified. |
| PyCharm `2026.3.0.2` build `263.7307.351`, bundled plugin `com.intellij.air` `263.7307.351-linux-x86_64` | Verified local `product-info.json` and `air-plugin.jar!/META-INF/plugin.xml`; Linux inventory only. Air is an optional comparison target, not a mandatory product dependency. |
| OpenCode V3 candidate `v2.4.6`, [tag source](https://github.com/anomalyco/opencode/blob/9f37636147b5426080bb14cac524cca7ca71f116/packages/cli/src/acp/sessions.ts) | The stdio registration mapper uses client command/args/env and attaches registrations to the directory. V3-04 tested native MCP with this version, separately from Air ACP. The mapper does not supply native `codemode: false`; do not infer tool rendering from registration. |
| Installed OpenCode `v2.5.1`, `68a16c6e3c1ee6d1872bfdc8d5f42aeedfed863cfff3fc4a69e895678d9e025b` | Isolated ACP `initialize` returned version `2.5.1`, protocol `1`, and clean exit on EOF. This different binary does not revalidate the V3 tuple or Air forwarding. |
| OMP `19.4.9` Linux x64, `c75620e4733fb5d49cb2d0690c50758c2594bce64e6c30604b7adc3e9cb5c156`; MIT release binding in [V4-02](../v4-02-omp-backend-adapter/phase-01-pinned-rpc-evidence.md) | Same binary as V4-01/02; isolated protocol-v1 `initialize` and clean EOF reproduced. [Pinned ACP source](https://github.com/can1357/oh-my-pi/blob/67e3ac158b31c811b126d7e0e201ce62c60001b7/packages/coding-agent/src/modes/acp/acp-agent.ts) shows `newSession`, `#configureMcpServers` and `#toMcpConfig`: client-supplied stdio, optional named on-disk registrations, and MCP startup failures that need not fail session creation. [Pinned MCP client](https://github.com/can1357/oh-my-pi/blob/67e3ac158b31c811b126d7e0e201ce62c60001b7/packages/coding-agent/src/mcp/client.ts) describes modern revision support. Source and advertised HTTP/SSE flags do not prove a working Lean Weave stdio connection. |
| OMP + read-only `wl` in a private scratch checkout | No-prompt `session/new` returned an OMP session ID with direct `wl` argv and with a stdio relay. The relay observed the incoming MCP `initialize`, but captured no correlated response or tool list in its observation window. Direct launch also did not establish discovery. No Lean Weave workflow state was observed. Root cause not isolated; mark composed MCP discovery **UNVERIFIED**, neither a compatibility pass nor a confirmed protocol incompatibility. |

### Error Handling and Logging

Use DEBUG-level evidence fields only: build/hash, case, descriptor class and direction, correlated message type, revision, discovered names, known fixed diagnostic and exit status. Mark missing/drifted binaries, unavailable isolation, absent discovery or timeout as **UNVERIFIED** for that lane. Distinguish a failed assertion or an observed fixed rejection from missing evidence. No raw wire payloads, secrets, prompts, approval input, or user-local paths in evidence. No runtime logger changes.

### Tests

Use `audit_python` from the [V4-06 offline wrapper](../v4-06-orchestration-evaluation/phase-01-native-lifecycle-evidence.md#offline-matrix-and-verification) from the repository root. It uses the existing `.venv`, read-only checkout, private HOME and scratch tmpfs, cleared environment, network and PID namespaces, and a deadline. No environment synchronization or installs.

```sh
audit_python 10s -c 'from importlib.metadata import version; print("mcp", version("mcp"))'
audit_python 180s -m pytest -o addopts= -p no:cacheprovider -q -rs \
  tests/adapters/mcp/test_stdio.py tests/adapters/mcp/test_parity.py \
  tests/integration/test_control.py tests/workflow/test_context_lifecycle.py \
  tests/test_dependency_policy.py
```

For a targeted diagnostic replay, first isolate the positive control already included in that lane:

```sh
audit_python 45s -m pytest -o addopts= -p no:cacheprovider -q -rs \
  tests/adapters/mcp/test_stdio.py::test_cli_discovers_and_calls_status_against_real_fixture
```

Use the same checkout revision, interpreter, MCP extra, preinstalled `wl` and sandbox policy as the OMP probe. The control loads the published Air registration and checks the SDK's `server/discover` path, MCP revision `2026-07-28`, `tools/list`, and bounded status/result with scope and grant negatives. If the SDK control fails, investigate that baseline before drawing any OMP-specific conclusion.

For the ACP observation, verify the binary hashes above and use the same isolation and private HOME; mount each binary read-only as `/tmp/bin/omp` or `/tmp/bin/opencode` (keep `/tmp/opencode` available as a directory). Open a child with separate stdin/stdout pipes and run `<binary> acp`. Keep stdin open while reading the response. Send exactly this initial line:

```json
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":1,"clientCapabilities":{}}}
```

Allow six seconds for the correlated reply, retain only `id`, agent name/version, protocol and MCP capability flags, then close stdin and require exit `0` within five seconds. Use an outer 12-second deadline for handshake-only runs. For the OMP composition observation, allow 30 seconds total; use a fresh scratch Git checkout, replace `ROOT` and `WL` below with absolute scratch checkout and preinstalled launcher paths, and keep the same child after initializing:

```json
{"jsonrpc":"2.0","id":2,"method":"session/new","params":{"cwd":"ROOT","mcpServers":[{"name":"lean_weave","command":"WL","args":["mcp","serve","--workspace","ROOT"],"env":[]}]}}
```

Wait at most eight seconds for the ACP reply and two more for bootstrap observations. For direct launch, record only the correlated ACP outcome and any fixed child diagnostic or descriptor evidence actually observable. If a relay is needed, use a fresh scratch session and replace only the registration's command/args with the preinstalled Python and a scratch relay that spawns the original `wl` argv with two pipes. Forward each complete line unchanged in both directions. Keep child stderr separate and retain only a known fixed diagnostic, if present. Record the first `initialize` and any `server/discover` and `tools/list` separately, pairing each response by ID on that connection. The relay supplies its own pipes to `wl`; its result cannot certify OMP's native child descriptors.

No auth, prompt, `tools/call`, nested coding loop, or additional server in the ACP probe. A session ID, an incoming `initialize`, a legacy handshake, and clean EOF are insufficient. For discovery require observed modern MCP `2026-07-28` and the four default read tool names on the same connection. Missing data after the bound is unverified; keep any fixed rejection attached to its observed topology. Close stdin, reap the child, and let the private PID namespace/tmpfs dispose of the test state.

### Acceptance Criteria

- The pinned role matrix explains which three interfaces were inspected and which were exercised.
- The native regression lane passes and is labeled separately from ACP initialization and the unresolved OMP/MCP composition.
- Live Air remains unverified until the specific V3-05 checks run against a named tuple with authorization.

### Verification

- Current HEAD receipt: **89 passed, 0 skipped in 91.33 s**, with five existing V1 source-coverage warnings. `test_stdio.py` covers Air-example discovery, scope, bounds and reconnect; `test_control.py` covers native review and cancel; `test_parity.py` compares scripted workflows, including checked-in `multi_file_feature` and `verify_then_repair`, and uses a separate PTY approval path; `test_context_lifecycle.py` checks V2 context and fallback. None exercises ACP approval or real Air.
- Prior evidence, not part of the 89-test run: the dedicated `tests/adapters/mcp/test_approval.py` edge cases belong to the [V3 readiness offline matrix](../../../docs/v3-readiness.md); `tests/retrieval_dependencies/test_dev_eval.py` belongs to the [V4-06 parity receipt](../v4-06-orchestration-evaluation/phase-03-architecture-disposition.md#offline-verification-and-acceptance). The audit does not waive either gate. The single-test command above is a way to replay the existing positive control, not a second recorded pass.
- ACP receipt: OMP and installed OpenCode passed standalone initialization/EOF. OMP got as far as session admission and the MCP initialize request in the scratch relay; end-to-end compatibility is unverified.
- This phase incurred **0 live provider sends, 0 billed provider tokens, $0**. Scripted fixture counters are synthetic; actual host or integrated-workflow token overhead is unknown.

## Phase Risks and Mitigations

An agent can return a session ID after MCP startup fails; require wire evidence for discovery and a real bounded call for behavioral claims. Re-run only the changed lane when build, source, lock, fixture, launch shape, or isolation changes. No config or runtime migration; rollback is limited to this new plan bundle if explicitly authorized.

## Phase Completion Checklist

- Pins, observed outcomes, commands, and unverified lanes are captured.
- Task 1 is complete in `index.md`.
