# V4-01: Client-neutral execution backend contracts and capability audit

**Plan:** [`v4-01-execution-contracts`](../.ai-factory/plans/v4-01-execution-contracts/index.md)
**Milestone:** V4 — Agent Execution Interoperability (plan-local link; the audited roadmap does not yet list it)
**Decision:** **GO** for this audit and the existing Python execution path. **ALREADY COVERED** for MCP-based feature control. **NO-GO** for a direct OMP executor, Herdr bridge, native worker, and ACP adapter. V4-08 reconfirmed the custom ACP-agent **NO-GO** (§6.1).
**Scope:** documentation and offline verification only. No public DTO, runtime adapter, dependency, worktree, ledger, or lifecycle change.

This document records an internal engineering audit. It is not a live-provider
measurement, an independent release certification, or a token-savings claim.
Historical V3 readiness remains `UNKNOWN` only because the real JetBrains Air UI
was unverified; every scoped V3 gate cited here passed on the audited revision.

## 1. Audited revision and evidence environment

| Item | Value |
|---|---|
| Audited commit | `cfc59015c818e20f4776a5ad39e101f09769eaa8` (`docs(v3): publish cross-client compatibility and readiness assessment`) |
| Tracked working tree | clean (`git status --porcelain=v1 --untracked-files=no` empty) |
| Untracked delta | `.ai-factory/plans/v4-01-execution-contracts/` only (this plan bundle) |
| Executable-input delta since `bcdb0f6` | none; `git diff --stat bcdb0f6..HEAD` touches only `README.md`, `docs/v3-readiness.md`, and plan artifacts |
| Python | 3.12.14 (`.venv`, uv-managed CPython) |
| pytest | 9.2.0 |
| MCP SDK | `mcp` 2.3.0 (optional extra) |
| Git | 2.56.1 |
| Host tuple | Linux 6.18.66-1-lts x86_64, glibc 2.44 |
| Date | 2026-12-09 |

Evidence grades used below:

- **observed** — reproduced in this audit session from the pinned local artifact.
- **advertised** — the artifact's own help/schema claims it, not exercised end to end.
- **missing** — the artifact or repository has no such capability.
- **unverified** — not reproducible here, or requires a prerequisite that was not met.

Historical receipts from V3 remain valid for the V3 rows because no executable
input changed between `bcdb0f6` and `cfc5901`. V4 rows use the local probes
recorded in §3.

## 2. V3 authority and compatibility baseline (Task 1)

### 2.0 Capability inventory and overlap

| Capability | Status | Source and overlap |
|---|---|---|
| Feature admission, inspection, idempotency | implemented / reuse | `integration/{contracts,service}.py`, `worktree/{manager,registry}.py`; v1 service DTOs, scoped keyed starts, bounded projections. MCP is a client-facing V3 edge; the CLI stays local with its own projection. |
| Lifecycle, results, persistence, effects, isolation | implemented / reuse | `workflow/{session,orchestrator,results,state,lifecycle}.py`, `schemas/models.py`, `contracts/state_store.py`, `worktree/manager.py`; ADR-001/002/004. One Python authority; `WorkflowResult` is derived, not separately stored. |
| Tools and approvals | implemented / reuse | `workflow/tools.py`, `executor/approval.py`, `integration/service.py`, `adapters/mcp/{tools,approval}.py`; trusted write/check policy and single-use bound human review. MCP approval status is read-only. |
| Cancellation and timeouts | implemented at feature/operation level; task boundary missing | `workflow/session.py`, `integration/service.py`, `docs/integration-api.md`; durable cancel intent and current operation limits; no aggregate deadline or externally managed job. |
| Provider budget and context | implemented / reuse | `providers/deepseek.py`, `workflow/budget.py`, `metrics/{models,jsonl}.py`, `workflow/context_lifecycle.py`, `app.py`, `context/packer.py`; ADR-003/004. V1 default/fallback; V2 opt-in; budget preflight controls only the existing pipeline. |
| External-agent task identity, typed outcomes/events, accounting provenance | missing at task granularity / conditional | §4 defines the private conceptual mapping only. No public DTO, adapter runtime, authoritative session persistence, or second ledger. |
| OMP / Herdr / ACP | conditional capability; NO-GO for runtime integration | §3 records local observations. No active cancellation, bypass-proof approvals, shared budgets, or version-bound license evidence. |
| New worker, LangGraph, hosted services, release certification | out of scope | No demonstrated native gap. ADR-002 and `v3-01-langgraph-orchestrator` remain in force. ADR-005 authorizes conditional client edges, not a replacement executor. |

### 2.1 Single-owner authority map

| Authority | Owner and symbols | Evidence |
|---|---|---|
| Feature lifecycle, stage/retry/verification | `workflow/session.py::FeatureSession`, `workflow/orchestrator.py`, `workflow/lifecycle.py`, `workflow/stages.py` | `tests/integration`, `tests/workflow`, matched parity fixtures |
| Durable feature state | `schemas/models.py::FeatureState`; `contracts/state_store.py::StateStore` (`load`/`save`); `workflow/state.py::JsonCheckpointStore`, `CheckpointEnvelope`, `ControlRecord` | `tests/workflow/test_state.py` |
| Service contract and identity | `integration/contracts.py` (`API_VERSION = 1`, strict frozen DTOs, `ServiceError`); `integration/service.py::FeatureService`, `WorkspaceScope` | `tests/integration/test_contracts.py`, `test_scope.py` |
| Admission and routing | `worktree/manager.py::WorktreeManager.create_keyed`, `lease_scoped`, `publish_cancel_scoped`; `worktree/registry.py` routing v1/v2 | `tests/worktree/test_manager.py`, `tests/integration/test_start.py` |
| Review and approval | `FeatureService.review_challenge` / `decide_review`; `workflow/lifecycle.py` gate; `executor/approval.py::ToolApproval`; `adapters/mcp/approval.py` (separate PTY) | `tests/integration/test_control.py`, `tests/adapters/mcp/test_approval.py` |
| Tools and writes | `workflow/tools.py`, `executor/approval.py`, trusted `ToolApproval`; effect guards in `workflow/orchestrator.py` and `ControlRecord.pending_effect`/`applied_effect` | `tests/adapters/mcp/test_tools.py`, `tests/workflow` |
| Budget and attempt journal | `workflow/budget.py::WorkflowBudget`; `providers/deepseek.py::DeepSeekProvider._reserve`; `metrics/jsonl.py::JsonlMetricsCollector` | `tests/workflow/test_budget.py`, `tests/providers/test_deepseek_{crosslayer,retries}.py` |
| Context delivery and proofs | `context/packer.py`, `context/packing_gateway.py`, `workflow/context_lifecycle.py`; V1 default, V2 opt-in | `tests/adapters/mcp/test_parity.py`, `tests/retrieval_dependencies/test_dev_eval.py`, `tests/benchmarks/test_workflow_context.py` |
| CLI projection | `workflow/session.py::FeatureView`, `workflow/results.py::project_result` | `tests/integration/test_cli_parity.py` |
| MCP projection | `adapters/mcp/tools.py::ToolRegistry`, `adapters/mcp/stdio.py`; delegate to `FeatureService` | `tests/adapters/mcp/test_stdio.py`, `test_tools.py` |

No second orchestrator, state store, worktree registry, approval gate, provider
loop, or ledger exists in the audited tree. `v3-01-langgraph-orchestrator`
remains deferred under ADR-002.

### 2.2 Current call paths

```text
wl feature* ──────────────→ FeatureSession ─────────────→ WorkflowOrchestrator
                                 │  └─ WorktreeManager, JsonCheckpointStore,
                                 │     DeepSeekProvider, ToolApproval
                                 └─ FeatureView / WorkflowResult (local CLI projection)

wl mcp serve ─→ ToolRegistry ─→ FeatureService ─→ FeatureSession ─→ WorkflowOrchestrator
                                                            └─ bounded FeatureStatus /
                                                               FeatureResult / FeatureDiff /
                                                               approval_status envelope

wl mcp approve ─→ FeatureService(review_challenge, decide_review) ─→ existing gate
```

The CLI is a trusted local operator surface and does not acquire the service's
keyed-start contract. MCP maps a fixed allowlist onto public service calls; it
does not import the orchestrator directly. The approval helper is a separate
foreground-terminal process and never runs as an MCP tool.

### 2.3 Projection differences (semantics, not rendering)

| Projection | Stable content | Deliberately absent |
|---|---|---|
| CLI `FeatureView` + `WorkflowResult` | Local worktree path/branch, approval token/command, plan goal/tasks, `change_state`, task-level result and verification | Not client-neutral; not safe for remote disclosure |
| `FeatureResult` (service) | Status, optional checkpoint-observed usage (`usage_source`), verification summary, bounded task IDs/statuses, `truncated` | Request text, prompts, task titles, blockers, patch bodies, paths |
| `FeatureDiff` (service) | Relative path + Git porcelain flags, `availability`, `truncated` | Hunks, source bytes, branch, revision, absolute path |
| MCP envelope | Typed `structuredContent` from the same DTOs, 64 KiB cap, fixed `isError` codes | Raw validation text, tokens, prompts, source, paths, plan material |
| Approval status (MCP) | Redacted read-only snapshot | Any approval action or token |

`FeatureResult.usage` is checkpoint-derived and may be `unavailable`; it is not
the settled journal view. `wl stats` remains the journal-backed projection.

### 2.4 Confirmed invariants

- `API_VERSION = 1`. Omitted `api_version` defaults to 1; unsupported integers,
  ill-typed versions, unknown fields, and invalid IDs are distinct failures.
- Keyed admission is owned by `WorktreeManager`. The same key + same normalized
  mode/description returns the original route; a changed request is
  `idempotency_conflict`; unknown post-admission outcome is reconciled by the
  same key, never a fresh one.
- Read grants expose `status`, `result`, `diff`, and redacted `approval_status`.
  Mutation grants are review-only `start`, `resume`, and cooperative `cancel`.
  There is no approval tool and no `start_auto` over MCP.
- `cancel_requested` is intent; `cancelled` is terminal. A protocol cancellation
  notification or client EOF is not the service `cancel` operation and creates no
  durable marker. A client wait deadline may expire while the call and lease stay
  alive. V3 reports `deadline="operation_limits"`, not a caller deadline.
- A workflow round and a provider attempt are different accounting units.
  `WorkflowBudget` admits rounds; `DeepSeekProvider._reserve` admits each
  transport attempt (including retries) through the journal. Missing counters
  stay missing rather than becoming zero.

### 2.5 Offline compatibility lanes (re-run in this audit)

All commands ran from the audited checkout inside a Bubblewrap private root:
`--unshare-net --unshare-pid --die-with-parent --clearenv`, read-only `/usr`,
`/etc`, checkout, and uv runtime; private tmpfs `/tmp`; `HOME=/tmp/home`,
`TMPDIR=/tmp/opencode`, `PATH=/usr/bin:/bin`, `LC_ALL=C.UTF-8`,
`PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider`, `-o addopts=`, `-rs`.

```sh
# Lane A
timeout 180 .venv/bin/python -m pytest -o addopts= -p no:cacheprovider -q -rs \
  tests/integration tests/workflow/test_state.py tests/workflow/test_budget.py \
  tests/worktree/test_manager.py tests/metrics/test_jsonl.py

# Lane B
timeout 180 .venv/bin/python -m pytest -o addopts= -p no:cacheprovider -q -rs \
  tests/adapters/mcp/test_tools.py tests/adapters/mcp/test_approval.py \
  tests/adapters/mcp/test_stdio.py tests/test_dependency_policy.py

# Lane C
timeout 180 .venv/bin/python -m pytest -o addopts= -p no:cacheprovider -q -rs \
  tests/adapters/mcp/test_parity.py tests/retrieval_dependencies/test_dev_eval.py \
  tests/benchmarks/test_workflow_context.py

# Lane D
timeout 75 .venv/bin/python -m pytest -o addopts= -p no:cacheprovider -q -rs \
  tests/workflow/test_budget.py tests/providers/test_deepseek_crosslayer.py \
  tests/providers/test_deepseek_retries.py
```

| Lane | Command scope | Result |
|---|---|---|
| A. Service/workflow baseline | `tests/integration tests/workflow/test_state.py tests/workflow/test_budget.py tests/worktree/test_manager.py tests/metrics/test_jsonl.py` | **179 passed** in 31.86 s; no skips |
| B. MCP and dependency policy | `tests/adapters/mcp/test_tools.py tests/adapters/mcp/test_approval.py tests/adapters/mcp/test_stdio.py tests/test_dependency_policy.py` | **66 passed**, 1 warning, in 31.00 s; no skips |
| C. Matched parity / retrieval / workflow context | `tests/adapters/mcp/test_parity.py tests/retrieval_dependencies/test_dev_eval.py tests/benchmarks/test_workflow_context.py` | **35 passed**, 5 warnings, in 58.02 s; no skips |
| D. Budget boundary | `tests/workflow/test_budget.py tests/providers/test_deepseek_crosslayer.py tests/providers/test_deepseek_retries.py` | **19 passed** in 0.48 s; no skips |

The Lane B warning is a harness-side `BrokenPipeError` from the oversize-frame
test. The Lane C warnings are the known V1 source-coverage baseline notices for
`multi_file_feature` and `verify_then_repair`; they are informational and do not
change the result. No required lane is `FAIL` or `UNVERIFIED`, and no
executable input changed.

Transport-control anchors from `tests/adapters/mcp/test_stdio.py` all passed:

- `test_protocol_cancellation_leaves_no_marker`
- `test_client_wait_expiry_keeps_the_original_call_alive`
- `test_input_eof_while_active_exits_cleanly_without_cancel`
- `test_busy_status_cancel_matrix_and_same_key_replay`
- `test_hard_kill_and_keyed_reconnect_do_not_dispatch`

Accounting anchors all passed:

- `tests/workflow/test_budget.py::test_feature_budget_refusal_and_known_overage_stop_before_tools`
- `tests/providers/test_deepseek_crosslayer.py::test_restart_then_different_stage_denied_before_transport`
- `tests/providers/test_deepseek_retries.py::test_budget_denies_retry_send`

These establish internal offline behavior for the named revision. They do not
establish live-provider cost or V2 release certification.

## 3. Installed agent and session capabilities (Task 2)

### 3.1 Binary identity

| Artifact | Version | SHA-256 | Kind |
|---|---|---|---|
| `/home/deliium/.local/bin/omp` | `omp/19.4.9` | `c75620e4733fb5d49cb2d0690c50758c2594bce64e6c30604b7adc3e9cb5c156` | dynamically linked ELF x86-64, not stripped |
| `/home/deliium/.local/bin/herdr` | `herdr 0.9.5` | `14d9e8bc8b4a9e0118d77c32266f76d461f09b40342eb23752960bd89f59929d` | static-pie ELF x86-64, not stripped |

Both hashes match the planning-time observations, so the historical rows remain
bound to the same executables. Neither executable is a repository dependency.

### 3.2 OMP (`19.4.9`)

| Surface | Grade | Evidence |
|---|---|---|
| CLI help / modes | observed | `omp --help` advertises text/JSON/RPC/ACP/RPC-UI, print and session modes, profile/session isolation, tool/approval switches, `--max-time`, `--max-cost`, `--offline` |
| RPC v1 readiness | observed | no-prompt stdio returned `ready`, `protocolVersion: 1`, `supportedProtocolVersions: [1,2]`, `maxFrameBytes: 1048576`, plus a large `available_commands_update` |
| RPC commands | observed | correlated `response` for `get_state`, `get_session_stats`, `abort`; unknown `list_tools` returned `Unknown command: list_tools`; idle `abort` acknowledged with `success: true` |
| RPC state projection | observed | `get_state` includes `systemPrompt`, `sessionId`, `model`, queue/todo fields, and `contextUsage`; this is broader than a bounded safe projection, so it cannot be forwarded to an external client as-is |
| Session counters | observed | `get_session_stats` exposes `tokens` (`input`, `output`, `cacheRead`, `cacheWrite`, `reasoning`, `total`), `cost`, message/tool counts, and `contextUsage`; idle scratch session reported `contextUsage.tokens = 2631` |
| ACP server | observed | `omp acp` accepted protocol-v1 `initialize` and returned `agentInfo = {name: omp, version: 19.4.9}`, `protocolVersion: 1`, `authMethods`, and capabilities `loadSession`, `mcpCapabilities`, `promptCapabilities`, `sessionCapabilities` |
| SDK | unverified | binary embeds `@oh-my-pi/coding-agent`, `@oh-my-pi/pi-coding-agent`, and `createAgentSession` strings, but package exports, ABI, and importability are not established; strings are not a public API |
| MCP client discovery | unverified in this run | historical stub discovery is not reattested. In this build, RPC startup with `get_state` did not open a configured local stdio server under `~/.omp/agent/mcp.json`, `<cwd>/.mcp.json`, or `<cwd>/.omp/mcp.json`, with `mcp.startupTimeoutMs=5000`, `mcp.shared=false`, and `mcp.allowedServers=["offline_audit"]`; no child handshake was logged. Whether a prompt turn would connect it is untested because that would submit a model prompt outside this audit's scope. Independent SDK discovery against the real `wl mcp serve` passes in Lane B |
| License / source binding | unverified | embedded source identity `github.com/can1357/oh-my-pi`; no authoritative release, license, or package manifest accompanies the inspected binary. No local `LICENSE`/`package.json` was found under `~/.omp` |

The no-dispatch RPC frames were exactly:

```jsonl
{"id":"state","type":"get_state"}
{"id":"stats","type":"get_session_stats"}
{"id":"unknown","type":"list_tools"}
{"id":"idle-abort","type":"abort"}
```

No prompt frame was submitted and no provider call was made. `OPENAI_API_KEY`
was an offline placeholder; the model option is startup metadata only.

### 3.3 Herdr (`0.9.5`)

| Surface | Grade | Evidence |
|---|---|---|
| CLI help / agent kinds | observed | `herdr --help`, `herdr session --help`, `herdr agent start --help`; supported kinds include `omp`, `opencode`, `claude`, `codex`, and others; `agent start` requires an existing pane and readiness wait |
| Socket API schema | observed | `herdr api schema --json` → `schema_version: 1`, `protocol: 22`; events include workspace/tab/pane/agent categories; `AgentSessionInfo` carries `source`, `agent`, `kind` (`id` or `path`), `value`; status categories are terminal observations (`idle`, `working`, `blocked`, `done`, `unknown`) |
| Absent server | observed | `herdr api snapshot` before start returned `{"id":"cli:api:snapshot","error":{"code":"server_not_running",...}}` |
| Scratch server snapshot | observed | after a private scratch `herdr server`, status reported `running`, protocol 22, compatible; snapshot returned structured `id`/`result` with `type: session_snapshot`, `protocol: 22`, `version: 0.9.5`, and empty `agents`/`layouts`/`panes`/`tabs`/`workspaces` |
| Shutdown | observed | `herdr server stop` returned the server to `not running` |
| Agent execution / reattach / cancellation | unverified | no agent was launched; no active-cancel, descendant teardown, reattach, or mutation isolation was proved |
| License / source binding | unverified for this binary | the bundled desktop artifact `~/.local/share/herdr-app/LICENSE` declares Apache-2.0, but the inspected `herdr` CLI has no adjacent license/release manifest; `herdr.dev` appears in the binary, which is not a license grant |

### 3.4 Capability disposition

| Claim | Disposition |
|---|---|
| OMP can start in RPC/ACP and answer idle control frames | observed |
| OMP can serve as a Lean Weave executor without bypass | not established: no tool/provider mediation, active cancellation/descendant proof, source-provenance parity, or license binding |
| OMP `--max-cost` enforces a shared Lean Weave budget | false: session-side cutoff, in-flight overshoot explicitly allowed by help |
| Herdr can supervise a terminal and expose a snapshot | observed |
| Herdr can authorize work, enforce approvals, or broker spend | false by current evidence: a pane/snapshot is not a worktree, approval, or budget authority |
| OMP or Herdr is a repository dependency | false: optional host tools only |

## 4. Gap-only execution contract (Task 3)

These are **conceptual private types** for a possible later runtime plan. They
are Lean Weave names, not vendor-protocol mappings. They are not added to
`FeatureService` v1, not persisted, and not exposed as a public API in V4-01.

### 4.1 Conceptual types

| Type | Required data and meaning |
|---|---|
| `BackendIdentity` / `AgentSessionRef` | Host-selected backend kind, observed build/version, protocol revision; per-process instance ID and one opaque backend-owned handle. The ref is absent before allocation, expires on process exit unless reconnectability is separately proved, and cannot locate or authorize a feature. |
| `TaskInvocation` | Strict `contract_version: Literal[1]`; host-generated invocation ID and request digest; existing feature ID; current approved task ID and stage (`implement` or `retry`); host-only immutable provenance binding (workspace identity, pinned HEAD, existing plan/approval authority digest, checked context/receipt digest); existing bounded task-context projection; trusted operation permissions by reference; finite host-selected timeout in milliseconds converted to a monotonic deadline. A backend cannot supply a route ID, credential, raw token, arbitrary argv/path, provider selection, or self-asserted authority. |
| `TaskCompletion` | Versioned host-owned projection with invocation correlation and immutable binding, optional session ref, and a closed outcome (`returned`, `refused`, `cancelled`, `timed_out`, `outcome_uncertain`, `backend_error`). An untrusted backend may acknowledge receipt or report an observation; it cannot assign the outcome. `returned` acknowledges delivery only. |
| `ToolEvent` / approval mapping | `requested` carries a bounded correlation within the invocation and a candidate tool name; that correlation is not an operation ID. `denied` is a host response with a fixed reason. `applied` is an observation from the trusted executor/effect guard using the existing host-issued operation ID. Arguments go through current tool schemas and remain live only. Absent or stale authority refuses dispatch. An external event cannot create, consume, or replace the existing review gate. `ControlRecord` guards current effects; it is not a historical per-operation replay cache. |
| `UsageObservation` | Invocation correlation and existing journal attempt ID when proved; provenance (`existing_gateway`, `backend_reported`, `unavailable`); granularity (`attempt`, `session_total`); nullable reported counters and currency-qualified cost where known. A known gateway attempt references its single journal entry. Third-party observations keep their source and granularity: session aggregates are never coerced to attempts, repeated snapshots are not added, and unknown is distinct from measured zero. |

### 4.2 Construction and revalidation rules

- Reuse the native `FeatureState` feature ID, task ID, stage, bounded context
  bundle/proofs, active authority, and operation IDs. Do not mint a second task
  identity.
- Apply existing scoped task/tool size caps, strict types, and closed enums.
- Build the request digest in the trusted host from the approved task, bound
  provenance, grants by reference, and timeout policy. Never accept a peer's
  digest as authority.
- Revalidate workspace, task, and authority before every dispatch; re-prove the
  relevant context/revision at delivery and effect admission.
- Do not transfer the native provider's wire guard to an unrelated vendor
  message and claim equivalent source delivery.

### 4.3 Outcome and recovery table

| Observation | Private disposition and permitted next action |
|---|---|
| Unsupported version, changed digest, invalid task/grant, stale authority, or refused context before dispatch | Refuse; zero sends and effects. No implicit review or profile fallback. |
| Same identity and digest during active dispatch | Lookup or `busy`; do not dispatch again. A completed result may be returned only while the trusted host still holds that exact result and authority revalidates. The same opaque ID after host loss is not a resume token. |
| Timeout before dispatch; or verified teardown after dispatch with reconciled effects | Report timeout, or cancel if driven by authorized cancellation and teardown was confirmed. A tool effect may still have been applied; only host checkpoint/verification evidence resolves it. A task outcome never writes a terminal feature status by itself. |
| EOF, abort acknowledgement with unproved termination, lost outcome, or late result after deadline/authority loss | Stop admitting new effects and ignore late peer data for control. Report `outcome_uncertain` if a send/write could still be active or its outcome is unproven. Inspect `ControlRecord.pending_effect`/`applied_effect`, the routing/cancel marker, the admitted worktree revision, and the gateway journal reservation under existing lease/recovery rules. Preserve charges; escalate to `inspection_required` when unresolved; never blind-retry, reap-by-name, or silently fall back to native execution. |

There is no persistent invocation store. The existing workflow lease is the
concurrency boundary, and `ControlRecord` remains the effect guard.

### 4.4 Allowed combinations

| Combination | Authority and failure behavior | Verification scenario |
|---|---|---|
| Native Python / V1 or explicit V2 | Existing leases, budgets, effect guard, verification, and retry; unchanged. | Matched multi-file V1/V2 and retry fixtures; compare source blocks at or before the first patch. |
| External MCP caller / read-only or review-start grants | The feature still executes natively. Read denial is fixed; review precedes mutation; client disconnect is not cancel. | Existing scope, replay, rejected approval, PTY, and disconnect tests. |
| Supervised external execution / future opt-in only | Engine owns its session; `FeatureSession` owns the feature; `WorktreeManager` owns checkout/routing; the trusted executor owns writes; a trusted human owns approvals. The supervisor may observe or interrupt a process but has no feature authority. No bypass of tool/provider paths; `cancel_requested` is nonterminal until verified. | Before any future GO: deny stale scope, unapproved write, duplicate action, interrupted child, and invalid source/receipt without effects or new sends. |
| Unsupervised third-party execution | Separate operator activity outside the authoritative worktree/tool/ledger. No `FeatureResult` adoption, shared budget, or effects. Not started from this pipeline. | Assert it cannot acquire a workflow route, grant, approval, or authoritative ledger entry through the proposed boundary. |

### 4.5 Paper contract checks

Walked against existing fixtures and negative tests:

- pending review, denied approval, successful start, interrupted run, and
  budget denial;
- duplicate request while active;
- late success after deadline;
- confirmed patch with no terminal result;
- stale or grant-mismatched second dispatch;
- source attribution requiring the same send to carry both the approved relative
  path and matching source bytes/proof no later than the first patch, with the
  existing mismatched-bytes and later-send negatives.

These are contract coverage checks, not evidence of external runtime behavior.

## 5. Build-versus-integrate and budget decisions (Task 4)

### 5.1 Comparison and dispositions

| Option | Decision | Increment over in-process Python |
|---|---|---|
| Current Python | **GO / REUSE**. Native execution and V3 controls satisfy the baseline. | Zero new calls/context. Historical matched `multi-v1` fixture: five scripted sends and 70 scripted tokens, not production usage. |
| Existing MCP client integration | **ALREADY COVERED** for feature control; **NO-GO** as a task execution replacement. No OMP-specific Lean Weave adapter. | Historical reviewed `multi-v1` start session: 7 requests = 2 setup + 5 operations; 2,373 request + 12,429 reply = 14,802 wire bytes, plus a separate PTY exchange. Zero added Lean Weave sends. Client-model sends, injected tool catalog, and projected results are separate; wire bytes do not measure host-model tokens. |
| Direct OMP RPC / CLI / SDK | **NO-GO** as executor. RPC is the best observed structured candidate; CLI print lacks a proven complete control/event contract; SDK unverified. Missing license/source binding, enforceable tool/provider mediation, active cancellation/descendant teardown, and source-provenance parity. | Planning model for one cold task: 1 ready event + 1 submit + 1 status + 1 usage round trip; `+1` for cancel when needed, plus unbounded native event volume until explicitly capped. CLI print substitutes one spawn/result exchange with weaker observation. One external model turn needs ≥1 send with unknown tool/retry sends; net sends versus native stage replacement = external sends − displaced native sends. |
| Native worker | **NO-GO / redundant**. No verified concurrency, remote/durable execution, or isolation gap the existing session cannot satisfy. | A hypothetical same-engine subprocess adds a spawn/hand-off and result receipt per task; zero incremental model calls/context if it carries the same projection, plus process/lease complexity. |
| Herdr supervision/bridge | **NO-GO** for a product bridge; manual optional supervision is already separate. A pane is not a verified worktree, approval channel, or spend broker. Missing license, stable agent identity/reconnect evidence, active cancellation/descendant proof, and a concrete operator need. | Illustrative overhead on top of the agent: 1 start + 1 wait + 1 snapshot/result observation, plus polling/reconnect if needed. Zero added model sends when used only as terminal supervision. Text fed back to a model would be extra context and is out of scope. |
| ACP | **NO-GO**. OMP's observed handshake is the opposite role from a Lean Weave client adapter. No ACP-only gap over MCP, end-to-end version/role/denial parity, or separate activation plan under ADR-005. | At least 1 initialize + 1 session operation + 1 prompt operation for a hypothetical fresh session; updates and tool exchanges extra. No model call at initialize; active execution overhead unknown. |

### 5.2 Illustrative OMP input overhead (not a savings claim)

Observed idle `contextUsage.tokens = 2631` was a local estimate with tool
discovery disabled and no user task. Under an explicit sizing example of 512
bytes of metadata + 4,096 bytes of approved input at 4 bytes/token, the first
input would be about:

```text
2631 + (512 + 4096) / 4 = 3783 tokens
```

A native arm reusing the same 4,096 input bytes has a shared ~1,024-token
component, leaving ~2,759 tokens **before subtracting native instructions and
before adding any OMP tools/history**. Neither the proxy conversion nor this
subtraction measures upstream billing. For priced scenarios, use only
provider-measured `Δuncached × rate + Δcached × rate + Δoutput × rate` in matching
units; unknown counts or rates mean unavailable. Offline probes cost zero.
Track tool framing, repeated context, completion/reasoning, and retries
independently.

### 5.3 Budget gate

A workflow round can drive several provider attempts. Keep these units separate:

- admitted workflow rounds (`WorkflowBudget.reserve`);
- actual transport sends (`DeepSeekProvider._reserve` per attempt);
- settled/reserved journal attempts (`JsonlMetricsCollector`).

Never add the workflow and journal token totals together. An external engine can
enforce the shared admission budget **only** if every model send, retry,
subagent, and auxiliary route is forced through the existing trusted
reservations, verified settlement, and caps, with no bypass credentials or
alternate provider route. Even then it is admission policy, not an exact
provider bill.

For any future candidate, require a fake transport to prove:

- initial denial and retry denial make zero new sends;
- losing the completion does not release an unverified charge;
- tool effects are unchanged when denied.

Observed OMP `get_session_stats` exposes aggregate session counters and
`--max-cost` is a session-local cutoff with possible in-flight overshoot.
Herdr, MCP, and ACP alone cannot enforce a shared cap. Hard-budget workflows for
those backends are refused.

### 5.4 Reopening conditions

| Option | Falsifiable prerequisites before reopening |
|---|---|
| OMP executor | Licensed, version-bound source; offline fake-transport test of tool/provider mediation and no bypass; source parity; active cancel and descendant teardown. |
| Herdr bridge | A concrete supervision gap and same-version evidence of stable session identity, reconnect, and verified stop against an inert child without checkout authority. |
| Native worker | A named local V3 lifecycle/isolation requirement with a failing native fixture, and a plan that preserves existing leases, effects, and recovery. |
| ACP | A named client/workflow MCP cannot serve; actual role/version overlap; offline v1 service allow/deny parity; separate ADR-005 activation approval. |

Successful discovery alone meets none of these bars.

## 6. Final disposition

| Item | Outcome |
|---|---|
| V3 authority baseline | **GO / verified** on `cfc5901`; one owner per authority; all required offline lanes pass |
| Public V3 CLI/MCP compatibility | **unchanged**; schema versioning, denial, replay, timeout, and disconnect tests pass |
| MCP feature control | **ALREADY COVERED** |
| OMP direct executor | **NO-GO** (license/source binding, mediation, cancellation/teardown, provenance parity) |
| Herdr product bridge | **NO-GO** (license, identity/reconnect, cancellation, concrete need) |
| Native worker | **NO-GO / redundant** |
| ACP adapter | **NO-GO** (role mismatch, no gap over MCP, no activation plan) |
| New dependency / install / provider call | **none** |
| New runtime seam, public DTO, or state schema | **none** |

V4-01 closes as a documented audit plus NO-GO dispositions. A later plan may
reopen a runtime option only for a verified unmet requirement, with the
prerequisites above and separately approved authority. An external engine's
after-the-fact counters cannot enforce a shared budget.

### 6.1 Follow-up: V4-08 custom ACP agent (2026-12-10)

[`v4-08-acp-agent`](../.ai-factory/plans/v4-08-acp-agent/index.md) rechecked the
ACP gate on HEAD `3e18166` and closed **NO-GO** for a Lean Weave ACP agent.
Native CLI/Python/MCP feature control remains **ALREADY COVERED**. No runtime,
dependency, or public contract change shipped.

| Lane | Disposition |
|---|---|
| Custom Python ACP adapter over `FeatureService` | **NO-GO** — no named, measured gap over existing `wl`/Python/MCP paths |
| OMP `19.4.9` / OpenCode `2.5.1` ACP initialize | Observed protocol v1 handshake/EOF only; not a Lean Weave product surface |
| OMP ACP → Lean Weave MCP discovery/calls | **UNVERIFIED** — inconclusive; neither pass nor proven incompatibility |
| Real JetBrains Air handoff | **UNVERIFIED** — still blocks any GO; does not by itself justify a custom agent |
| Offline native control (MCP stdio/parity, control, context lifecycle, dependency policy) | **89 passed**, 5 known V1 coverage warnings; 0 live provider sends |

Reopening requires a concrete ACP-only operation with a comparable fixture and
oracle, a pinned real-Air live smoke pass under
[air-in-pycharm.md](air-in-pycharm.md#live-smoke-procedure), measured advantage,
and separate ADR-005 activation approval. See the plan's
[Phase 2 reopening sequence](../.ai-factory/plans/v4-08-acp-agent/phase-02-stage-disposition.md#reopening-sequence).

Roadmap note: V4 remains an open roadmap milestone for broader interoperability
work; this ACP stage does not close or edit it.

## 7. Reproduction notes

The lanes in §2.5 are reproducible with the installed environment and no
network. The private root must expose the checkout and uv runtime read-only,
provide a writable private `/tmp`, and satisfy
`src/lean_weave/code_index/identity.py::_check_ancestors` for scratch cache
ancestors. The exact command lists are preserved in the plan phase files:
[Phase 1](../.ai-factory/plans/v4-01-execution-contracts/phase-01-v3-authority.md)
and [Phase 3](../.ai-factory/plans/v4-01-execution-contracts/phase-03-contracts-and-decision.md).

The OMP and Herdr probes used empty scratch homes, a private working directory,
no production credentials, no model prompt, and no provider call. Their
observations bind only to the hashes in §3.1; other builds require rediscovery.

`benchmarks/release_evidence.py`, the blind capture/score helpers, and
[`docs/v2-release-evidence.md`](v2-release-evidence.md) were not changed. V1
remains the default, V2 and dependency coverage remain opt-in, and no token
savings are claimed.

## See also

- [Integration API](integration-api.md)
- [Local MCP adapter](mcp.md)
- [JetBrains Air in PyCharm](air-in-pycharm.md)
- [V3 client-integration readiness](v3-readiness.md)
- [V2 release evidence](v2-release-evidence.md)
- [ADR-005](../.ai-factory/adr/ADR-005-optional-external-client-protocol-adapters.md)
