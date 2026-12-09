# Phase 2: Audit installed agent and session capabilities

Plan: [index.md](index.md)  
Tasks: 2  
Depends on: Phase 1 / Task 1

## Objective

Distinguish protocol discovery, active execution semantics, and policy enforcement. Pin observations to local executable hashes; an installed binary is not a repository dependency.

## Current-Code Evidence

| Source | Observed during planning |
|---|---|
| `pyproject.toml`, `uv.lock` | MCP SDK pinned to `2.3.0` as an optional extra. No OMP/Herdr dependency pin. |
| `/home/deliium/.local/bin/omp` | `omp/19.4.9`, SHA-256 `c75620e4733fb5d49cb2d0690c50758c2594bce64e6c30604b7adc3e9cb5c156`. `--help` advertises text/JSON/RPC/ACP/RPC-UI, print and session modes, profile/session isolation controls, tool/approval switches and time/spend guards. CLI print execution was not tested. |
| OMP RPC (same executable) | Local no-prompt stdio returned `ready` with v1 and advertised v1/v2 support, correlated `get_state`, `get_session_stats` (empty-session counters), and idle `abort` acknowledgement; unknown commands error, including `list_tools`. `get_state` contains more than a bounded safe projection. No active abort, tool interception, or usage attribution was verified. Model selection required a synthetic key to reach RPC startup; no prompt was submitted. |
| OMP SDK | Binary includes `@oh-my-pi/coding-agent`, `@oh-my-pi/pi-coding-agent`, and `createAgentSession` strings. Package export, supported SDK/version/ABI, and importability are **UNVERIFIED**; binary strings are not a public API. |
| OMP MCP client | Temporary `.omp/mcp.json` and `--only-mcp offline_audit` connected to a scratch stdio server; observed `initialize`, `notifications/initialized`, `server/discover`, then a renewed initialize sequence and `tools/list`. This verifies discovery to a mock MCP server, not tool invocation against Lean Weave, approval enforcement, or host compatibility. |
| OMP ACP server | `omp acp` accepted a protocol-v1 `initialize` and returned version `19.4.9`, load/session capability information and advertised HTTP/SSE MCP capabilities. No authentication, prompt, session lifecycle, tool grant, or cancellation was tested. Remote transports are not part of this plan. |
| `/home/deliium/.local/bin/herdr` | `herdr 0.9.5`, SHA-256 `14d9e8bc8b4a9e0118d77c32266f76d461f09b40342eb23752960bd89f59929d`. `api schema --json` exported schema v1/socket protocol 22. Named sessions, panes, agent start (including `omp`), wait/output, and pane/agent events are advertised. `AgentSessionInfo` can carry an ID or path; status categories describe terminal observation. |
| Herdr socket | `api snapshot` returned `server_not_running` with no scratch server; it returned a structured `id`/`result` snapshot against a private scratch `herdr server`. No agent was launched; no reattach, stop propagation, mutation isolation, or cost/usage authority was proved. |
| Licensing / provenance | OMP: **UNVERIFIED** license for this exact binary; embedded source identity `github.com/can1357/oh-my-pi`, no authoritative release/license artifact available from the inspected installation. Herdr: **UNVERIFIED** license for this exact binary; bundled CLI identifies `herdr.dev`, no authoritative release/license artifact found in the inspected installation. Neither executable was owned by a system package with a traceable local manifest. Require an attributable open-source license and exact version/source binding before dependency, redistribution or code integration. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `docs/v4-execution-contracts.md` | Append during execution | Record observed protocol/version/capability receipts and explicit unverified rows. |
| `/tmp/opencode/<fresh-probe-dir>/` or private sandbox tmpfs | Ephemeral only | Temporary config, test-only MCP stub and socket; never touch the operator's running Herdr or existing OMP state. |

## Task 2: Verify optional integrations against pinned local evidence

### Intent

Identify which tool can serve which role without cloning orchestration or guessing that a transport can broker all tool/provider calls.

### Implementation Steps

1. Resolve `command -v omp herdr`, then collect `sha256sum` and `--version` for each resolved binary. Inspect only version-matched local manifests, license files, source packages or release receipts for SDK and license claims. Record evidence origin and `UNVERIFIED` where absent. If either binary is absent or different, keep the historical row, add a new row only for the locally audited tuple, and skip dependent probes until rediscovered.
2. Repeat `omp --help` and `omp acp --help`. Only for the exact observed binary, inside a network-isolated namespace with private HOME and working directory and no real credentials, use `OPENAI_API_KEY=offline-placeholder omp --model openai/gpt-5.2 --mode rpc --no-session --no-tools --no-ui --no-skills --no-rules --no-context-files --no-extensions --offline`. Send the RPC and ACP frames below, one JSON object per line. The key/model option is startup metadata only. If network isolation cannot be established, omit the process probe and record `UNVERIFIED`. Record only response kind, correlation, approved key names and counter presence.
3. Use two separate OMP MCP discovery observations. First put one local stdio dummy server in scratch `.omp/mcp.json` as `mcpServers.offline_audit` with a fixed Python argv; reply to initialization and list one inert marker tool. Use the RPC argv from step 2 **without** `--no-tools` and with `--only-mcp offline_audit`. Second, in a fresh scratch Git checkout, point the same single registration at the installed Lean Weave CLI with argv `mcp serve --workspace <absolute-scratch-checkout>` and no operator config or mutation grants. Observe the subprocess exchange in memory with a scratch stdio relay retaining only message types, negotiated protocol and descriptor names. Expected discovery for `mcp==2.3.0`: `status`, `result`, `diff`, `approval_status`; no control tools, provider calls, routing records, or checkpoint/journal effects. Stop after discovery; do not send a model prompt or `tools/call`. Record timeout/refusal as observed, not as compatibility. This tests **discovery against the actual server**, not task execution or client tool calls. `tests/adapters/mcp/test_stdio.py::test_cli_discovers_and_calls_status_against_real_fixture` remains the independent SDK baseline for the same public server. If local SDK artifacts for OMP exist, inspect exports/licensing without loading a provider or adding any dependency.
4. For Herdr, capture `herdr api schema --json`, `herdr session --help` and `herdr agent start --help`. In the private HOME/run directory, run `herdr api snapshot` before the server exists, then repeat after the bounded readiness of the scratch `herdr server` child. Expect `server_not_running` for the first and structured `id`/`result` for the second. Bind each claim to a CLI response or bundled request/response/event schema; do not infer trusted tool, cancel, or accounting acknowledgement from snapshot text or pane events.

The no-dispatch frames for the pinned OMP executable are:

```jsonl
{"id":"state","type":"get_state"}
{"id":"stats","type":"get_session_stats"}
{"id":"unknown","type":"list_tools"}
{"id":"idle-abort","type":"abort"}
```

For `omp acp` send only:

```json
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":1,"clientCapabilities":{}}}
```

Expect the observed RPC readiness and matching IDs, success on idle state/stats/abort and a fixed unknown-command result. ACP initialization must report the observed protocol and backend version; do not call authentication or create a session. These frames are not defaults for other binary hashes.

### Required Interfaces and Contracts

- Use version-specific private wire vocabulary only in the probe; do not name third-party types in Lean Weave, publish guessed fields, or treat the raw frame limit as an acceptable model context size.
- OMP owns its agent session; Herdr owns only the optional terminal/session supervision layer. Session handles are engine-/instance-scoped, opaque to feature APIs, never `feature_id`. Do not publish paths from `get_state`, a transcript, or a socket schema.
- Idle `abort` shows an acknowledgement, not proof that in-flight calls or descendant processes stop. OMP `--max-cost` is session-side: help explicitly allows in-flight overshoot. `--offline` restricts auxiliaries; a network namespace provides probe isolation.

### Requirement Evidence

ADR-005 allows optional external **client** protocol edges; the OMP ACP server or Herdr Socket API cannot inherit Lean Weave authority from that decision. Installed binaries and their local protocol observations establish availability only; grants and version compatibility must be proven separately.

### Error Handling and Logging

Use a 5-second cap for metadata and each positive handshake, and a 12-second cap for a complete RPC startup/probe. Run children under a private PID namespace and bounded supervisor (`--unshare-pid --die-with-parent` with Bubblewrap); terminate only probe-owned processes and confirm teardown before moving on. A timeout or unexpected frame ends the probe. Discard oversize frames and restrict retained output to a sanitized summary (≤ 16 KiB); never log prompt/session content, homes/sockets, credentials or raw provider settings. INFO records version, digest, capability and disposition; DEBUG records bounded frame counts/bytes and correlation success. No fallback to the operator's session. Missing isolation, permission/cancel proof or license keeps the affected runtime option NO-GO; unavailable optional executables do not block a documented NO-GO.

### Tests and Verification

Use the offline commands in the steps above on the audited binaries and record tool-discovery frames, rejection of an unknown command, idle abort/disconnect, ACP initialization only, and Herdr absent/present snapshots. Validate that the only socket service used is the locally created probe service and that no prompt frame or provider call is made. No product tests or dependency changes are needed to exercise the capability inventory itself.

### Acceptance Criteria

Each CLI/RPC/SDK/MCP/ACP/Herdr claim is marked observed, advertised, missing, or unverified, with executable identity and applicable license disposition. Unknowns cannot be upgraded by analogy to older Pi/OMP versions.

## Phase Risks and Mitigations

- Optional tools may differ per machine or advertise unsupported semantics. Compare hash/version before using known frames and fail closed on mismatches.
- **Rollback:** stop only private probe processes and discard their scratch directory; remove the documentation addition if rejected. No user config, plugin, socket or persistent sessions are modified.
- **Overhead:** zero provider calls or costs. RPC smoke uses three idle operation round trips (`get_state`, stats, `abort`) plus the negative control; ACP uses one initialize; Herdr uses two snapshot invocations. Count startup and discovery frames separately, not as model messages.

## Phase Completion Checklist

- Record the two versioned evidence sets and all missing prerequisites.
- Update Task 2's checkbox only in `index.md` once verified.
