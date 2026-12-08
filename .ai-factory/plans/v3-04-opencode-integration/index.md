<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: OpenCode MCP Integration Without Double Orchestration

Mode: ultra
Plan ID: `v3-04-opencode-integration`
Branch: `main` (existing; no branch or worktree created)
Created: 2026-12-08
Inspected revision: `0f3c663e04098a511679de995cfe24884335249d`
Dependencies: `v3-02`, `v3-03` (delivered)

## Original Request
Plan ID: v3-04-opencode-integration
Plan Title: OpenCode MCP Integration Without Double Orchestration
Milestone: V3 — Client Integration
Dependencies: v3-02; v3-03

Goal:
Make existing Lean Weave tools usable from OpenCode while preserving a single internal engineering workflow.

Shared constraints and source-of-truth rules:
Project: Lean Weave (`lean_weave`), public CLI `wl`, Python entrypoint `lean_weave:main`.
Architecture authority: `RULES.md` and approved ADRs; ADR-002 keeps the minimal deterministic Python WorkflowOrchestrator. The existing `v3-01-langgraph-orchestrator` is DEFERRED and must not be regenerated, overwritten, or silently adopted. Preserve V1/V2 tool approvals, worktree isolation, FeatureState/StateStore, budgets, verification and source provenance. Preserve V1 as fallback until V2 release gates are passed. Linux and open-source-compatible runtime only.
Development discipline: inspect the actual repository, accepted ADRs, completed work, tests, and all plans touching this area BEFORE specifying new code. The roadmap is a hypothesis, not proof that a component is missing. Reuse code and external integrations; document existing coverage and avoid duplicate infrastructure. Where a requirement is already satisfied, mark it as verified and do not implement a second copy. Never weaken release/holdout criteria or claim token savings without paired evidence. No speculative LangGraph, multiagent, vector DB, or hosted service dependencies.

Required work:
1. Verify actual installed OpenCode version, supported local MCP configuration and permission model.
2. Provide documented project-local configuration and a lightweight optional command/skill only if it materially simplifies invocation.
3. Make OpenCode a client of the `wl` feature service, not a second plan/implement/retry executor for the same feature.
4. Pass only task intent and explicit approved scope; avoid duplicating the entire repository and conversation in MCP arguments.
5. Define and document how async limitations, diffs, approvals, retries and restarts surface in the UI.
6. Avoid undocumented hooks and proprietary runtime dependencies; measure host-client LLM overhead separately where available.

Verification and acceptance:
Real-client smoke where installed, isolated test-client fallback, one-feature/one-job invariant, approval rejection, disconnected client and bounded tool content.
Each phase must include reproducible offline tests, safety and regression checks, and concrete success/failure criteria. Measure required-context coverage and complete-workflow token use when relevant. Never infer independent release status from unit tests.

Out of scope:
No OpenCode fork, agent-in-agent delegation, or full external ADE replacement.

Ultra planning output requirements:
- Inspect current source/ADRs/plans first; provide a capability and duplication map.
- Generate `index.md` plus focused `phase-NN-*.md` files using the installed AI Factory conventions.
- For each phase specify exact file changes, interfaces, dependencies, checks, risk, rollback, and measurable acceptance criteria.
- Prefer small independently testable phases; no branches or unrelated work unless existing project policy explicitly requires them.
- If source already satisfies a requirement, verify and mark it complete instead of rebuilding it.
- Keep all plan prompts and generated artifacts in English; preserve the exact plan ID `v3-04-opencode-integration`.
- Do NOT implement the plan as part of planning.

## Settings

- Testing: yes
- Logging: verbose (fixed outcomes, no sensitive payloads)
- Docs: yes
- Language: English

## Roadmap Linkage

Milestone: "V3 — Client Integration"
Rationale: The requested milestone and v3-02/v3-03 plans use this label; `.ai-factory/ROADMAP.md` at the inspected revision has no V3 entry. Link by the supplied name, without treating the roadmap omission as missing runtime work or editing the roadmap.

## Requirements Reconciliation

Authority: `.ai-factory/RULES.md` and accepted ADRs 001–005 govern boundaries, orchestration, provider, context/state and optional adapters. The user request defines this integration's scope. Current code and focused tests establish delivered behavior. Prior plans and roadmap record intent; a stale header or unchecked milestone is not proof of an implementation gap. OpenCode's public V2 documentation and installed binary govern its client configuration.

| Decision / supported combination | Source path and section | Verification evidence |
|---|---|---|
| Linux local stdio only; FIFO/FIFO and the observed distinct connected Unix-stream pair with readable input, writable output and separate stderr carry the same session. Unsupported wire kinds and directions fail before dispatch. | ADR-005 §§1, 5–7; `stdio.py::open_transport`; installed OpenCode descriptor probe | Tasks 1–2, original SDK lane, partial descriptor-setup rollback and actual client in Task 5. |
| Read-only launch advertises four tools. Explicit host start/resume/cancel flags intersect with service capabilities and host permissions; neither the model nor a tool request supplies trusted scope. | `docs/mcp.md` Grant matrix, tool contracts; `integration/contracts.py::StartRequest`; ADR-005 §7 | `test_tools.py`, Task 5. Disabled config opens no session; read without grants supplies bounded checkout-wide snapshots. |
| New approved-scope intent with an unused stable key → one review admission; same normalized payload/key → current snapshot for the same feature; changed payload/key reuse → conflict. Reads and replay add no execution. | `docs/integration-api.md` Start; `FeatureService.start`; v3-02 phase 2 | Existing `tests/integration/test_start.py`; phased replay tests against one route/worktree. |
| Host rejection → no request/admission; terminal decline → existing pending gate unchanged; human approval → one independently authorized workflow continuation. | ADR-005 §7; `docs/mcp.md` Human approval; `approval.py` | `test_approval.py`, `test_control.py`, Task 5 and one independent approval in Task 6. No approval token or auto mode in MCP. |
| A client-only wait expiry leaves the original RPC open; protocol cancellation, EOF and broken output do not publish workflow intent. Host death can interrupt execution; inspect durable records. Only explicit cancel may publish intent. Resume uses prior authorization and service eligibility. | `docs/mcp.md` Execution, cancellation and limits; `integration/service.py`; v3-03 phase 3 | Task 3 separates wait expiry, protocol cancellation and transport loss; Task 5 covers the real-host restart and pending gate. No durable client job or workflow synthesis. |
| Terminal and pending business outcomes come from bounded DTOs; `busy` is a tool error. Diff is changed-path/status metadata. | `docs/integration-api.md` Status, result, and diff; `docs/mcp.md` Tool contracts | Existing inspection/tool tests, Task 5 pre-approval and Task 6 post-approval checks; Task 6 verifies truncation with the packaged two-file fixture. |
| V1 stays default and fallback; V2/dependency coverage stay opt-in; client parity and token accounting do not establish independent V2 release status. | ADR-002; ADR-005 §§8–9; `docs/benchmarks.md`; `docs/v2-release-evidence.md`; v2-06 to v2-11 | Task 6 packaged fixture/oracle and journal comparison; no release changes. |

## Capability and Duplication Map

| Capability | Where verified | Disposition |
|---|---|---|
| Engineering workflow, provider, isolated worktrees, budgets, state and verification | `workflow/session.py`, `workflow/orchestrator.py`, `app.py`, ADRs 001–004; v1-05 through v1-08 and v2-06 | **Existing.** All client paths use the same orchestrator. `v3-01-langgraph-orchestrator` remains deferred and is not a dependency. |
| Scoped Python service, keyed idempotency, bounded results, resume/cancel and strict review | `integration/service.py`, `integration/contracts.py`, `tests/integration/`; [v3-02](../v3-02-integration-api/index.md), 8/8 tasks | **Verified existing.** Reuse. No additional service, feature/job ID, state/routing store or approval policy. Older status prose in the v3-02 plan is superseded by delivered code and checks. |
| Review-only local MCP tools, argument and response bounds, foreground approval and optional SDK | `cli/commands/mcp.py`, `adapters/mcp/`, `docs/mcp.md`, `tests/adapters/mcp/`; [v3-03](../v3-03-mcp-server/index.md), 6/6 tasks | **Verified existing for the SDK pipe client.** Reuse; do not add a second server, bridge, scope layer or tool suite. Prior documented disconnect behavior has incomplete active-loss tests; extend evidence in Task 3. |
| Installed OpenCode local configuration and dedicated tool permissions | OpenCode `2.4.6`; private project config and controlled fixture probes; V2 docs | **Verified host capability.** Local launch parses, permission rules load, direct normalized tool and structured-only success display work. Real `wl` negotiation is blocked today by FIFO-only admission; Task 2 targets that gap. Task 5 tests actual enforcement and real `wl` tool calls. |
| User-facing project config, review/reconnect guide, real client smoke | No existing Lean Weave client config in tracked `opencode.json(c)`/`.opencode`, no such guide/test | **New work.** Copyable disabled config, scoped selectable agent and real-client verification. A command/skill would duplicate this invocation. |
| Existing telemetry, parity and release infrastructure | v2-06/07/08/09 and v2-10/11; installed benchmark fixtures, `wl stats`, prior MCP parity | **Verified existing.** Reuse counters and oracles. Existing parity finds the first matching send with path and marker anywhere in that request; do not call it first-send or path-attributed source-block evidence. Task 6 closes that evidence gap and reports host overhead separately. The historical V2 readiness report is archival; no current independent release decision was established. |

## Architecture and Decisions

- `OpenCode → wl mcp serve → FeatureService → FeatureSession → WorkflowOrchestrator`. `lean_weave:main` and both public aliases stay authoritative. OpenCode owns a session view, never a duplicate Lean Weave feature/job. The supported **one-feature/one-job** invariant is one keyed feature and one workflow execution path, with zero additional durable job objects, not one job per OpenCode session or retry.
- OpenCode sends short intent and an explicit stable key; the operator supplies scope, config and grants at trusted launch. Feature IDs, small inspection limits and distinct permission prompts are the only client-facing control surface. OpenCode session metadata neither correlates admissions nor authorizes actions.
- `2026-07-28` MCP and DTO version `1` are distinct. Preserve 32 KiB arguments, 65,536-byte compact results, 128 KiB frames, 16 outstanding requests, five-second output write deadline and current smaller DTO bounds; no legacy MCP, network listener or unbounded code/patch output. Keep SDK optional and no LangGraph, ACP, plug-in runtime, vector store or hosted job service dependency.
- Config is a disabled example under `docs/`, not an automatically active configuration. No V1/V2 defaults, state layout, provider policy, release files or governance change.
- OpenCode V2 sources verified: [config](https://opencode.ai/docs/config), [local MCP and protocol](https://opencode.ai/docs/mcp-servers), [permissions](https://opencode.ai/docs/permissions), [agents](https://opencode.ai/docs/agents), [CLI](https://opencode.ai/docs/cli), [custom providers](https://opencode.ai/docs/providers).

## Phase Index

1. [Phase 1: Local stdio compatibility](phase-01-stdio-compatibility.md) — Tasks 1–3
2. [Phase 2: Project-local client configuration and operator workflow](phase-02-project-configuration.md) — Task 4
3. [Phase 3: Real-client acceptance and workflow evidence](phase-03-client-acceptance.md) — Tasks 5–6

## Cross-Phase Dependencies

- Task 2 depends on 1 for the observed wire types.
- Task 3 depends on 2 for the dual launch and independently closable socket endpoints.
- Task 4 depends on 1–3 for supported installation, connection and recovery guidance. Task 4 validates static docs and configuration independently.
- Task 5 depends on 2–4 for the tracked example, working local launch and fallback; it verifies real-client behavior through the pending gate.
- Task 6 depends on 5 for the verified client setup and observations and on the existing v3-02/v3-03 complete-workflow fixtures. It repeats the setup independently, owns post-approval inspection and finalizes the observed UI notes.

## Tasks

### Phase 1: Local stdio compatibility

- [x] Task 1: Verify installed host configuration and identify the compatibility gap ([details](phase-01-stdio-compatibility.md#task-1-verify-installed-host-configuration-and-identify-the-compatibility-gap))
- [x] Task 2: Admit the observed local stream descriptors ([details](phase-01-stdio-compatibility.md#task-2-admit-the-observed-local-stream-descriptors)) (depends on 1)
- [x] Task 3: Prove disconnect and restart behavior under load ([details](phase-01-stdio-compatibility.md#task-3-prove-disconnect-and-restart-behavior-under-load)) (depends on 2)

### Phase 2: Project-local client configuration and operator workflow

- [x] Task 4: Publish opt-in configuration and client behavior ([details](phase-02-project-configuration.md#task-4-publish-opt-in-configuration-and-client-behavior)) (depends on 1, 2, 3)

### Phase 3: Real-client acceptance and workflow evidence

- [x] Task 5: Exercise real OpenCode discovery, permissions and reconnect ([details](phase-03-client-acceptance.md#task-5-exercise-real-opencode-discovery-permissions-and-reconnect)) (depends on 2, 3, 4)
- [x] Task 6: Demonstrate complete-workflow parity and account for host overhead ([details](phase-03-client-acceptance.md#task-6-demonstrate-complete-workflow-parity-and-account-for-host-overhead)) (depends on 5)

## Commit Plan

- **Commit 1** (Tasks 1–3): `fix(mcp): support inherited local stream stdio`
- **Commit 2** (Tasks 4–6): `docs(integration): document and verify the OpenCode MCP client`

## Verification Log

- Task 1: `opencode --version` reported `2.4.6`; installed MCP SDK is `2.3.0`. A private Linux OpenCode server loaded project `mcp.servers` and registered the configured child after an initial pending state; with real `wl`, it failed negotiation with `wire_required`. Separate diagnostic confirmed distinct connected AF_UNIX/SOCK_STREAM fd 0/1. The V2 named agent and ordered permission entries appeared in `opencode debug agents`; the real-client inert tool and loopback scripted provider demonstrated `lean_weave_status` naming and structured-only success in the CLI tool event and follow-up provider request. No live model dispatch.
- Baseline: locked `[mcp]` development environment outside the checkout, `python -m pytest -o addopts='' -q -r s --basetemp=<fresh-directory> tests/test_dependency_policy.py tests/test_cli_mcp.py tests/integration tests/adapters/mcp`: 183 passed, one expected skip (missing-extra case). Initial offline setup lacked a cached pytest wheel; dependencies were prepared before rerunning tests. This establishes a focused baseline only. A Linux `bwrap --unshare-net` loopback bind probe passed.
- Refinement baseline: disposable real-service pipe probes gated one admitted review start, then closed input or forced a write to closed output with a status request. In both cases the existing adapter stayed alive until release, then exited zero with no workflow cancel marker. This was a pipe-only diagnostic; it did not prove socket behavior or post-loss refusal of a distinct start.
- Task 2: `_require_local_wire` now admits FIFO/FIFO or two distinct connected AF_UNIX/SOCK_STREAM endpoints (including `O_RDWR`), rejects reversed access, mixed kinds, regular/character descriptors, internet, datagram, unconnected and listening sockets, and duplicate socket inodes. `open_transport` saves `F_GETFL`/`F_GETFD`, duplicates both descriptors CLOEXEC before mutation, restores only redirected standards plus flags on partial failures, and keeps `wire_unavailable`/`wire_required`/`diversion_failed` distinct. Focused lane: `tests/adapters/mcp/test_stdio.py tests/test_cli_mcp.py tests/test_dependency_policy.py` passed (42 passed, one expected missing-extra skip); `tests/integration tests/adapters/mcp` passed (170 tests). New socket CLI coverage negotiates `2026-07-28` and returns the same `review_pending` status as the FIFO lane; probe covers stdout/descendant canaries on stderr only, private-descriptor CLOEXEC and no descendant leak, plus injected second-duplicate, second-nonblocking and post-stdin-redirect failures with exact descriptor identity/flag/open-count restoration.
- Task 3: Socket-path loss matrix passes as four distinct cases using the gated real `FeatureService`: bounded client wait expiry collects the original reply without `notifications/cancelled`; input EOF exits cleanly with output open; broken output forces a write then rejects a distinct keyed start; hard kill is reaped and inspected by ID. None creates a cancel marker, completion or retry. A no-send reconnect replays the same key/description/mode as one `duplicate` route and one managed worktree, while a changed payload returns `idempotency_conflict`; checkpoint bytes and the one-send evidence stay unchanged. Explicit cancel and protocol cancellation remain separate controls. Focused command passed twice with fresh basetemps (47 tests each); `tests/integration tests/adapters/mcp` passed (174 tests); `git diff --check` clean.
- Task 4: Added `docs/examples/opencode.jsonc` as strict JSON matching JSONC: one disabled `mcp.servers.lean_weave` local entry (`protocol: 2026-07-28`, `codemode: false`, `pool: false`, `cwd: "."`) and one `agents.lean-weave-client` primary agent with broad deny followed by four inspection allows and three control-tool asks. Added `docs/opencode.md` covering opt-in merge, read-only first, `/mcps` pending registration, operator config and per-launch grants, review/approval separation, the interaction map, result/diff bounds, stderr and workspace-code isolation limits, recovery/removal and security/evidence limits. Updated `docs/mcp.md` (accepted fd kinds, no default launch, isolation limit, OpenCode link) and the README documentation table. `python -m json.tool` and local link checks pass; focused regression `tests/test_cli_mcp.py tests/adapters/mcp/test_tools.py tests/adapters/mcp/test_approval.py` passed (42 passed, one expected missing-extra skip); `git diff --check` clean.
- Task 5: Real installed-client lane (`opencode 2.4.6`, MCP SDK 2.3.0, Linux) passed with `LW_OPENCODE_SMOKE=1`: exactly the four prefixed read tools in the provider catalog, native `read` denied with no canary leakage, structured `review_pending`, empty pre-edit `diff`, bounded `result`, fixed missing-feature error, and no absolute path or approval token in outputs. A temporary exact `deny` on `lean_weave_start` produced only a blocked tool event with zero routes/worktrees. A temporary exact `allow` started one scripted review feature; host restart replayed the same key/description/mode as `duplicate` plus `idempotency_conflict` for a changed payload, with one route and one managed worktree. PTY decline left the gate unaccepted and OpenCode still reported `review_pending`; no implementation send or write occurred. The interactive `opencode mini` Reject UX was not run because this lane has no controlling terminal. Fallback SDK command `tests/adapters/mcp/test_stdio.py tests/adapters/mcp/test_tools.py tests/adapters/mcp/test_approval.py tests/integration/test_start.py` passed (67 tests). The tracked example/agent order is also checked without `LW_OPENCODE_SMOKE`.
- Task 6 (rebased 2026-12-08 to the observed V1 compatibility baseline): Paired real-host/direct `multi_file_feature` arms passed both expected edits, deterministic oracle, stage/task order, settled attempts and scripted token/charge equality. Post-approval OpenCode reads reported terminal success, passing verification, and `diff limit: 1` returned one sorted relative path with `truncated=true`; those reads added no workflow gateway send. Host overhead is recorded separately from scripted workflow usage (auxiliary title/tool-follow-up requests and `step_finish` tokens are not merged into Lean Weave counters). `docs/opencode.md` records the observed pending/terminal/error rendering, native-tool denial, reconnect behavior, measurement boundary and source-coverage baseline.
  **Coverage result:** V1 is asserted as an explicit compatibility baseline, not complete coverage: `multi_file_feature` = 1/2 (`src/app.py` only) and `verify_then_repair` = 0/1; symbol-less files are map/digest only. The opt-in V2 `multi_file_feature` arm is strict 2/2 for `(1, src/config.py)` and `(2, src/app.py)` with exact path, inclusive range and delivered-byte correspondence; map rows, digests and metadata never count. Negative controls for map-only, wrong path, mismatched span bytes and later blocks fail coverage. No V1/V2 retrieval, packing, dependency ranking, context-budget, release-gate or default behavior changed; no new V2 case expectation was invented.
  **Interactive rejection:** executed under a controlled PTY with `LW_OPENCODE_SMOKE=1 LW_OPENCODE_INTERACTIVE=1`. `opencode mini` showed `Permission required` for `lean_weave_start`; selecting Reject and confirming produced zero routes, zero managed worktrees and no follow-up Lean Weave provider send.
  Commands: `pytest tests/adapters/mcp/test_parity.py tests/integration/test_cli_parity.py tests/test_dependency_policy.py tests/benchmarks` passed (with the V1 baseline warning visible); `LW_OPENCODE_SMOKE=1 LW_OPENCODE_INTERACTIVE=1 pytest tests/adapters/mcp/test_opencode.py` passed; full `--extra mcp` lane passed; `uv lock --check` and `git diff --check` clean.

## Definition of Done

- The real installed OpenCode client connects to and invokes Lean Weave; installed-client and isolated SDK results are recorded distinctly. Failed real-client interop is not masked by the SDK lane.
- Read-only, explicit scope/grants, permission rejection, terminal decline/approval, bounded tool content and diff, transport loss and restart checks pass. One keyed feature has one route and managed worktree, with no duplicate plan/implementation or durable job.
- Matched complete-workflow outputs, required delivered source coverage and scripted internal accounting pass; host overhead is separate or explicitly unavailable. No live savings or independent release claim without its own paired evidence.
- Core remains SDK-free by default, V1/V2 and approved ADR behavior are unchanged, and the opt-in hookup can be removed without deleting state or requiring a migration.
