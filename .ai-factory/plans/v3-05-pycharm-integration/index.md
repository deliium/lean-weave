<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: JetBrains Air in PyCharm — MCP Integration

- Mode: ultra
- Plan ID: `v3-05-pycharm-integration`
- Branch: `main` (existing; plan only)
- Created: 2026-12-09
- Dependencies: [v3-02-integration-api](../v3-02-integration-api/index.md), [v3-03-mcp-server](../v3-03-mcp-server/index.md)
- Reference: [v3-04-opencode-integration](../v3-04-opencode-integration/index.md), where implemented and verified.

## Capability and Duplication Map

| Classification | Evidence | Plan disposition |
|---|---|---|
| **Already implemented** | v3-02 8/8 tasks; `integration/{service,contracts}.py`, `tests/integration/`; v3-03 6/6 tasks; `cli/commands/mcp.py`, `adapters/mcp/`, `tests/adapters/mcp/`. | One checkout-scoped `FeatureService`, keyed review start, bounded reads, resume/cancel, separate human approval, and modern local stdio already exist. Reuse them without runtime changes. |
| **Reusable** | `FeatureService._validate_scope`/`_revalidate_scope`, `WorktreeManager.lookup_scoped`/`revalidate_locked`, `run_approval`; existing disposable Git/mock, SDK and packaged parity fixtures. v3-04 work in progress in the working tree includes Unix-stream admission, native OpenCode example, fixture host and recorded interoperability. | Reuse service tests, transport/regression checks and the read-only-first setup pattern. v3-03 FIFO lane is the delivered baseline. Do not assume v3-04 socket changes have landed or copy its host-specific schema, policy, harness or claimed evidence into Air. No existing Air config helper; no helper is necessary. |
| **Configuration-only** | JetBrains Help documents Linux `~/.jetbrains/mcp/mcp.json`, `mcpServers`, `command` and `args`, local stdio and fresh compatible sessions. `wl mcp serve --help` confirmed the installed launcher and flags. | Ship one inert read-only example with explicit paths, plus a guide. Setup and optional control grants are manual. |
| **Missing** | No Air example, Air procedure or Air live evidence; SDK fixture did not previously consume the Air sample or verify its sibling-scope mapping via the wire. | Add only docs, the example and a focused extension to existing offline tests. No identified missing production code. |
| **Unsupported by selected agent / unverified** | OpenCode v2.4.6 is a **candidate** for Air Chat: its ACP implementation accepts supplied local MCP entries; the native v3-04 client is separately verified. Vendor docs do not establish Air forwarding for this exact agent/build, MCP `2026-07-28` negotiation, descriptor admission, structured-only rendering or disable behavior. | Do not claim any unsupported capability without observations. An agent/surface that does not accept Air's external stdio entry, or a legacy-only client that cannot negotiate the shared supported contract, is incompatible for this integration. Observe and record the exact limit; no bridge or native-config substitution. |
| **Out of scope** | ADR-002, ADR-005 and the request. | Legacy AI Assistant, standalone Air, Teams/cloud, PyCharm's IDE-owned server, new plugin/ACP agent/server/transport, feature or release-administration tools, second orchestrator/ledger, and V2 release gate changes. |

## Original Request
# V3-05 — JetBrains Air in PyCharm MCP Integration

Plan ID: v3-05-pycharm-integration

Plan Title: JetBrains Air in PyCharm — MCP Integration

Milestone: V3 — Client Integration

Dependencies:
- v3-02-integration-api
- v3-03-mcp-server

Reference integration:
- v3-04-opencode-integration, where implemented and verified

## Goal

Integrate Lean Weave with **JetBrains Air in IDEs running inside PyCharm**, using the existing local Lean Weave MCP stdio server.

JetBrains Air is the target agentic development environment. The legacy AI Assistant integration is not a target of this plan.

The integration must allow an Air-managed coding agent, where MCP support is available, to invoke Lean Weave's existing FeatureService operations through the shared MCP adapter.

Prefer configuration, compatibility verification, and documentation over writing new integration infrastructure.

Do not create a JetBrains plugin, a separate PyCharm-specific MCP server, or a new coding agent.

## Project and architecture constraints

Project: Lean Weave (`lean_weave`)

Public CLI: `wl`

Python entrypoint: `lean_weave:main`

Architecture authority:
- RULES.md
- Accepted ADRs, including ADR-002 and the approved post-MVP MCP integration decision where applicable
- Existing V1/V2 contracts
- Implemented V3 FeatureService and MCP contracts

Requirements:

1. Preserve the minimal deterministic Python WorkflowOrchestrator.
2. Preserve FeatureState, StateStore, worktree isolation, approval boundaries, verification, source provenance, and token budgets.
3. Preserve the deferred status of `v3-01-langgraph-orchestrator`.
4. Keep V1 as the default context strategy and V2 as opt-in unless a separate approved decision changes this.
5. Do not add an additional orchestration or LLM execution loop.
6. Keep Lean Weave usable without PyCharm, JetBrains Air, or any JetBrains runtime dependency.
7. Linux and open-source-compatible Lean Weave components only.
8. Use the existing `wl mcp serve` interface or its verified equivalent.
9. Do not expose arbitrary shell execution, unrestricted filesystem tools, or release-administration functionality through this integration.
10. No formal external V2 certification is required for personal-use V3 development. Preserve existing formal release gates without weakening them.

## Target environment

Target:
- PyCharm with JetBrains Air in IDEs
- Local Linux workstation
- Local, user-owned repositories
- Local MCP stdio transport
- Compatible Air-managed coding agents

Verify current JetBrains documentation rather than relying on legacy AI Assistant configuration.

Distinguish:
- JetBrains Air in IDEs
- Standalone JetBrains Air applications
- Air Teams and cloud execution
- Legacy JetBrains AI Assistant
- PyCharm's IDE-owned MCP server
- External MCP servers used by Air-managed agents
- ACP agents hosted by Air

Only **Air in IDEs acting as an MCP integration host** is in scope.

Do not assume all Air-managed agents support MCP or receive the same MCP configuration.

## Required work

### 1. Capability and duplication audit

Inspect the actual repository before planning new implementation.

Verify:
- v3-02 FeatureService implementation and tests
- v3-03 MCP server implementation and schemas
- v3-04 OpenCode integration where relevant
- Accepted ADR/RULES constraints
- Existing client configuration helpers
- Existing integration fixtures
- Existing worktree and approval handling

Produce a capability map distinguishing:
- Already implemented
- Reusable
- Configuration-only
- Missing
- Unsupported by the selected Air agent
- Out of scope

Avoid duplicating functionality already provided by FeatureService, MCP, or JetBrains Air.

### 2. JetBrains Air compatibility

Verify the documented Air in IDEs integration capabilities and record the versions or tested compatibility range.

Confirm:
- Supported PyCharm versions
- Air plugin availability
- MCP stdio support
- MCP server configuration format
- MCP tool discovery and invocation
- Agent-specific MCP availability
- Session restart/reload behavior
- Local session versus worktree session behavior
- Supported approval and permission surfaces

Do not assume that Air's own authorization or agent permission UI satisfies Lean Weave's independent workflow approvals.

If the selected coding agent cannot consume external MCP tools, report the limitation rather than inventing support.

### 3. MCP configuration

Prepare a minimal local MCP configuration for JetBrains Air.

Use the verified Air in IDEs MCP configuration location and format.

Current documented Linux location:

`~/.jetbrains/mcp/mcp.json`

Use the existing `mcpServers` configuration format.

The generated example must:
- Launch the installed Lean Weave MCP command
- Use a verified executable path
- Avoid shell wrappers unless necessary
- Avoid secrets in configuration
- Preserve unrelated existing MCP servers
- Avoid auto-installation or modification of user configuration
- Remain compatible with the existing MCP contract
- Never require a hosted service

Document the Air UI workflow for enabling, disabling, and reloading the server.

Document when a new agent session is required for configuration changes to take effect.

Do not modify the user's real Air configuration automatically.

### 4. FeatureService tool integration

Reuse the existing MCP tool surface.

Verify the availability and behavior of:
- Feature start
- Feature status
- Feature result
- Bounded diff or change inspection
- Feature resume
- Cancellation request
- Read-only approval inspection
- Existing plan/review lifecycle operations where actually supported

Do not invent new MCP tools to imitate legacy AI Assistant features.

Do not duplicate FeatureService methods.

Do not expose functionality that was intentionally excluded by v3-03.

Tool results must remain:
- Structured
- Bounded
- Deterministic where applicable
- Source-attributed
- Compatible with the existing error envelope
- Free of secrets and unnecessary context

Preserve accurate error handling for blocked, refused, incomplete, and unavailable operations.

### 5. Workspace and worktree identity

Air in IDEs can run sessions against the open project or a separate Git worktree.

Lean Weave also owns managed worktree lifecycle operations.

Design and verify safe interactions between those systems.

Requirements:

- Distinguish the IDE project root, Air session worktree, Lean Weave repository root, and Lean Weave-managed feature worktree.
- Do not infer repository authorization solely from the IDE's current project.
- Bind every FeatureService request to an explicitly validated repository identity.
- Reject mismatched workspace and feature identities.
- Reject stale or cross-worktree references.
- Preserve the existing worktree ownership and cleanup rules.
- Never allow one system to silently delete or adopt another system's worktree.
- Document how Air-created worktrees affect Lean Weave feature operations.
- Avoid duplicate worktree creation when existing contracts already support the necessary isolation.

Do not treat worktree separation as a security sandbox.

### 6. Approvals and execution safety

Verify that JetBrains Air can display the existing MCP tool responses and error states correctly.

Preserve Lean Weave's trusted approval model.

An agent-generated tool invocation is not proof of human authorization.

Requirements:

- No self-approval through MCP.
- No implicit approval from the Air agent's execution mode.
- Refuse stale or mismatched approval tokens.
- Preserve budget refusals.
- Preserve cancellation semantics.
- Preserve source and worktree boundaries.
- Handle disconnected or terminated Air sessions without fabricating completion.
- Do not introduce durable worker semantics in V3.
- Do not grant permission to perform arbitrary terminal commands.

Document the trusted local approval process using existing Lean Weave interfaces.

### 7. Error handling and recovery

Handle:
- PyCharm not installed
- JetBrains Air unavailable
- Unsupported Air or IDE version
- Selected agent lacking MCP support
- MCP server configuration missing or disabled
- Invalid MCP executable path
- MCP server startup failure
- Protocol incompatibility
- Tool discovery failure
- Server disconnection
- Session restart
- Workspace mismatch
- Feature not found
- Stale state
- Approval required
- Budget exhausted
- Cancellation requested
- Oversized tool result

Distinguish:
- Feature execution state
- MCP transport state
- Air agent session state

Never report a failed MCP call as a successful feature operation.

### 8. Offline tests

Use existing MCP and FeatureService fixtures.

Tests should cover:

1. Valid MCP server registration configuration.
2. Command and argument validation.
3. Tool discovery compatibility.
4. Tool invocation through the existing MCP adapter.
5. Status and result parity with FeatureService.
6. Error envelope compatibility.
7. Workspace identity validation.
8. Cross-worktree rejection.
9. Stale approval rejection.
10. Cancellation and disconnect handling.
11. Oversized output handling.
12. No unwanted stdout output.
13. No new LLM calls within the adapter.
14. No mandatory JetBrains dependency.
15. V1 default and V2 opt-in compatibility.
16. No regression in OpenCode MCP behavior.

Use deterministic fixtures. Do not require a running PyCharm installation for the offline suite.

Avoid asserting complete source coverage from V1 in cases where the approved V1 baseline does not provide it.

Do not weaken V2 source-completeness expectations to match V1 limitations.

### 9. Live PyCharm Air smoke verification

If a compatible local PyCharm installation with Air in IDEs and an MCP-capable agent is available, perform an end-to-end smoke test.

Verify:

- Lean Weave MCP server appears in Air settings.
- Selected coding agent receives the expected MCP tools.
- Read-only status and result tools work.
- A bounded feature operation works when explicitly authorized.
- Repository/worktree identity is correct.
- Approval-required operations remain blocked until trusted approval.
- Tool errors are displayed without false success.
- Session restart does not corrupt Lean Weave feature state.
- Disabling the server removes tools from new compatible sessions.

Do not initiate paid model calls without explicit authorization.

If no compatible local Air installation, interactive session, or MCP-capable agent exists, mark live Air smoke as NOT VERIFIED and document exact manual steps.

Do not invent a passing result.

### 10. Documentation

Create a concise JetBrains Air integration guide.

Cover:
- Supported PyCharm/Air versions
- Required MCP-capable agent
- Local MCP configuration
- Configuring the executable path
- Enabling the server in Air
- Starting a new session
- Available Lean Weave operations
- Repository and worktree selection
- Trusted approval workflow
- Common failures
- Disabling or uninstalling the integration
- Scope and security limitations

Clearly distinguish Air's IDE-owned MCP server from Lean Weave's external MCP server.

Document that Air integration is not an ACP implementation of Lean Weave.

Avoid duplicating the full MCP protocol documentation already maintained by v3-03.

## Acceptance criteria

The plan is complete when:

1. Existing FeatureService and MCP contracts are reused.
2. JetBrains Air configuration is correct for a verified version.
3. No separate PyCharm-specific backend or orchestrator exists.
4. No JetBrains runtime dependency is added to the Lean Weave core.
5. MCP tool discovery and invocation pass offline protocol tests.
6. Repository/worktree identity is validated.
7. Stale approvals and unsafe operations are rejected.
8. Tool result sizes and stdout cleanliness remain bounded.
9. Existing OpenCode integration remains compatible.
10. V1 fallback and V2 opt-in behavior remain unchanged.
11. Live PyCharm Air evidence is accurately reported as PASS, FAIL, or NOT VERIFIED.
12. Documentation contains actionable setup and troubleshooting steps.

A missing local PyCharm installation must not cause the offline test suite to fail, but it must not be represented as successful live verification.

## Out of scope

- Legacy AI Assistant-specific integration
- JetBrains plugin development
- Standalone Air application integration
- Air Teams/cloud integration
- ACP agent implementation
- IDE editor automation
- New MCP transport
- New FeatureService
- New workflow orchestrator
- Background worker
- HTTP server
- LangGraph adoption
- New retrieval or ranking algorithms
- Changes to V2 formal release gates

## Ultra planning output requirements

1. Inspect current code, ADRs, tests, and completed plans before planning.
2. Generate `index.md` and focused `phase-NN-*.md` files using the installed AI Factory conventions.
3. Start with an explicit capability and duplication map.
4. For each phase specify exact file changes, reused interfaces, dependencies, tests, risks, rollback, and acceptance criteria.
5. Separate configuration/documentation work from actual missing code.
6. Prefer small independently testable phases.
7. Preserve the exact plan ID `v3-05-pycharm-integration`.
8. Keep plan prompts and generated files in English.
9. Do not introduce branches unless project policy requires them.
10. Do not implement during planning.
11. Do not mark an unavailable live PyCharm smoke test as passed.
12. Document any genuine architecture conflict before proposing changes.

The goal is the **smallest maintainable JetBrains Air integration**, not a second implementation of Lean Weave's client infrastructure.

## Settings

- Testing: yes
- Logging: verbose (use existing bounded stderr diagnostics; no runtime logging additions)
- Docs: yes

## Roadmap Linkage

Milestone: "V3 - Client Integration"

Rationale: Evaluates a second local client of the delivered V3 service and MCP adapter without changing either contract.

## Requirements Reconciliation

Authority: `.ai-factory/RULES.md` and accepted ADRs define allowed architecture; existing V1/V2 and V3-02/V3-03 code/contracts define product behavior. The request adds Air setup and evidence requirements. JetBrains and agent documentation define client-side claims; a measured tuple is needed for a runtime compatibility claim. The roadmap and v3-04 are scope/reference evidence.

| Decision / supported combination | Source and reconciliation | Verification |
|---|---|---|
| **A.** Installed, enabled Air + eligible agent + fresh local session + supported MCP revision/bounded stdio → verify underlying tool discovery. Disabled/config absent → Air is documented to omit the entry for new sessions; an existing agent process may retain a registration. Unsupported host, agent, protocol or wire → no supported call, no new workflow path. | [Air in IDEs overview](https://www.jetbrains.com/help/air/air-in-ides-overview.html), [external MCP](https://www.jetbrains.com/help/air/air-in-ides-extend-agent-capabilities.html), [settings](https://www.jetbrains.com/help/air/air-in-ides-settings.html), [OpenCode ACP registration lifetime](https://opencode.ai/v2/docs/cli/acp#mcp-servers), `docs/mcp.md` Installation and limits. | Task 2 SDK/argv including spaces; Task 4 records direct or mediated discovery and tests disable before any restart fallback. |
| **B.** Read-only launch → four inspections; explicit permitted flags → additional control tools, only with required config. Reads create no workflow state. New valid review key → one admission; exact replay → current feature snapshot with no new execution; conflicting key reuse → fixed error. | ADR-005 §§6–7; `docs/mcp.md` Grant matrix; `FeatureService.start`; `StartRequest`. The Python service's auto mode and review-decision API do not become Air MCP tools. | Existing grant, replay and inspection tests, then explicit control smoke. |
| **C.** Source-pinned launch + correct feature → current projection; same Git common dir but sibling registration + foreign feature → `not_found`; invalid/replaced scope → `invalid_scope`; stale or invalid route follows existing refusal. An Air worktree cwd never rewrites scope. | [Air session worktrees](https://www.jetbrains.com/help/air/air-in-ides-start-a-session.html), `FeatureService._revalidate_scope`, `WorktreeManager.lookup_scoped`. Scope and ownership remain Lean Weave's. | `test_scope.py`, example-driven SDK test, Air Local/New Local Worktree pair. |
| **D.** Pending + agent/IDE approval or ordinary resume → pending; stale token/digest → refusal; fresh explicit trusted TTY confirmation → one existing workflow continuation. A decline leaves the gate untouched. | ADR-005 §7; `approval.py::run_approval`; `FeatureService.decide_review`; [Air agent interaction](https://www.jetbrains.com/help/air/air-in-ides-interact-with-the-agent.html). Air confirmations authorize agent actions only. | `test_approval.py`, `test_control.py`, and the Air pending/decline/fixture-approval sequence. |
| **E.** Feature state, MCP call and Air session have different outcomes. Explicit cancel may record intent; transport loss alone records no cancel or completion. Exact-key inspect/replay resolves unknown admission, subject to persisted state and existing errors. | `docs/mcp.md` Execution, cancellation and limits; `FeatureService.resume`/`cancel`. | `test_stdio.py` explicit cancel, protocol cancel, EOF, timeout and host kill; Task 4 reopen/disable. |
| **F.** Typed business outcomes (including review, budget, cancel) remain projections; `isError` is a failed invocation (`busy` alone retryable); oversized projection is rejected. Provenance stays in the existing bounded DTOs and workflow. | `docs/mcp.md` Tool contracts; `tools.py::ToolRegistry.dispatch`; `integration/contracts.py`; `cli/commands/feature.py::_print_view` is a separate operator-facing view with additional fields. Preserve empty success `content`, 32 KiB args, 65,536-byte compact projection cap, 128 KiB wire frames and clean stdout. | Task 2 exact SDK/direct DTO comparison; Task 4 bounded Air tool evidence plus common-field CLI cross-check. |
| **G.** V1 default/fallback and existing V2 opt-ins are preserved; V1 is 1/2 for packaged `multi_file_feature` and 0/1 for `verify_then_repair`, V2 holds strict 2/2 exact delivered definition/source spans for `multi_file_feature`. | ADR-005 §8; v3-04 verification log, `tests/adapters/mcp/test_parity.py`, `docs/v2-release-evidence.md`. No change to targets or formal evidence. | Existing parity uses the real packaged cases, deterministic stored evidence and path/range/source checks; SDK and v3-04 tests are separate from Air. |
| **H.** Optional SDK only; installed server uses the minimal deterministic orchestrator, no workspace-code execution fallback, no second service or durable job. | RULES, ADR-002, ADR-005 §§1–5 and 9; `docs/mcp.md` Launching. `v3-01-langgraph-orchestrator` stays deferred. | Existing dependency/import and approval/backend tests, plus a separate SDK-free run of the existing missing-extra check; review that implementation changes are limited to example, docs and tests. |

## Architecture and Decisions

- Air in IDEs → selected local coding agent → `wl mcp serve` over stdio → `FeatureService` → `FeatureSession` → existing `WorkflowOrchestrator`. `wl` and `lean_weave:main` stay canonical. Terminal approval reaches the same service independently. No migration, runtime code, or dependency is planned.
- **No architecture conflict requiring a change.** ADR-005 explicitly governs this post-MVP use of the existing adapter. A future wire or client incompatibility would be a compatibility limit, not authorization to change protocol, worktree or workflow policy here.
- **Documented availability:** PyCharm 2026.2 requires the Air plugin from Marketplace; 2026.3 bundles it. The [Air agent page](https://www.jetbrains.com/help/air/air-in-ides-manage-agents.html) describes Chat and Terminal capabilities per agent; [PyCharm's MCP server](https://www.jetbrains.com/help/pycharm/mcp-server.html) is the opposite direction from this hookup. Neither Air Teams nor standalone Air settings apply.
- **Local inventory:** PyCharm `2026.3.0.2` build `263.7307.351`, bundled `com.intellij.air` `263.7307.351-linux-x86_64`, and OpenCode `v2.4.6` were found on Linux. The [OpenCode ACP documentation](https://opencode.ai/v2/docs/cli/acp) and [tagged ACP registration code](https://github.com/anomalyco/opencode/blob/v2.4.6/packages/cli/src/acp/sessions.ts) make OpenCode ACP Chat an evidence-based candidate, not proof of JetBrains handoff.
- **Agent-specific observation:** the OpenCode ACP registration mapper does not set the native v3-04 example's `codemode: false` override, and OpenCode documents registrations living with the ACP process and directory. Test the underlying operations and distinguish a new Air session from a process restart. Inspect the effective user-level Air configuration path before manually adding a uniquely named smoke entry.
- **Live Air: NOT VERIFIED.** Setup is documented and local binaries were identified; no Air session, agent handoff, wire negotiation or model invocation was exercised during planning. No verified Air interoperability range is available yet. Task 4 measures it or records the exact limitation; a confirmed incompatibility blocks a positive support claim, not the offline tests or troubleshooting documentation.

## Phase Index

1. [Phase 1: Registration and protocol](phase-01-registration-and-protocol.md) — Tasks 1–2
2. [Phase 2: Operator guide](phase-02-operator-guide.md) — Task 3
3. [Phase 3: Air smoke verification](phase-03-air-smoke.md) — Task 4

## Cross-Phase Dependencies

- Task 2 depends on 1 for the exact example to launch.
- Task 3 depends on 1 and 2 for the setup and verified offline scope/protocol behavior.
- Task 4 depends on 1–3 for the example, control test and operator procedure. Live limitations do not invalidate offline results.

## Tasks

### Phase 1: Registration and protocol
- [x] Task 1: Define the Air registration ([details](phase-01-registration-and-protocol.md#task-1-define-the-air-registration))
- [x] Task 2: Exercise the example against the installed adapter ([details](phase-01-registration-and-protocol.md#task-2-exercise-the-example-against-the-installed-adapter)) (depends on 1)

### Phase 2: Operator guide
- [x] Task 3: Document setup and recovery ([details](phase-02-operator-guide.md#task-3-document-setup-and-recovery)) (depends on 1, 2)

### Phase 3: Air smoke verification
- [x] Task 4: Verify the real Air session ([details](phase-03-air-smoke.md#task-4-verify-the-real-air-session)) (depends on 1, 2, 3)

## Verification Log

- Planning baseline: existing integration, MCP, CLI MCP and dependency policy tests passed in the current working tree using `.venv/bin/pytest -q tests/integration tests/adapters/mcp tests/test_cli_mcp.py tests/test_dependency_policy.py`. This did not exercise the proposed Air example or the opt-in OpenCode host lanes.
- A repeat with a fresh test directory reported 198 passed, 6 skipped, and one intermittent failure in `tests/integration/test_start.py::test_competing_starts_launch_at_most_one_workflow`; the isolated rerun passed. The failure logged lease contention followed by an uncertain outcome. `FeatureService.start` can classify a `WorktreeBusy` as `operation_uncertain` if its follow-up lookup sees the winning call's record, which the test does not allow. This was observed before Air changes and needs separate triage if it recurs; retain current behavior and assertions in this plan.
- The combined opt-in run reached its 120-second command limit. A separate run of `tests/adapters/mcp/test_opencode.py` with `LW_OPENCODE_SMOKE=1 LW_OPENCODE_INTERACTIVE=1` passed all 6 tests using the scripted provider. Neither run exercised Air. The Phase 3 seed snippet also created both pending fixtures in a disposable repository using the mock provider.
- Planning inspection used the installed `wl mcp serve --help`, PyCharm product/plugin metadata, JetBrains Air in IDEs documentation and existing service/adapter source, tests and completed plans. No real Air configuration or source files were changed.
- Refinement probe: the installed `wl` accepted a literal `--workspace` path containing spaces while running from a sibling checkout. The SDK negotiated `2026-07-28`, listed the four read tools, matched the direct `status` and `result` DTOs, rejected an extra `workspace` argument as `invalid_request`, and returned `not_found` when the same ID was queried through the sibling scope. Local `wl status` / `wl result` showed additional operator-only fields; these are not part of the MCP comparison. The probe did not run Air or a paid model.
- SDK-free refinement check: `uv run --offline --locked --isolated --group dev pytest -o addopts='' -q -r s tests/test_cli_mcp.py::test_missing_extra_has_a_fixed_hint` passed; rerunning with a fresh pytest `--basetemp` also passed without the existing temp-directory cleanup warnings.

### Execution evidence (2026-12-09)

- Task 1: created `docs/examples/jetbrains-air-mcp.json` with the single read-only `lean_weave` entry (`command`, `args` only). `python -m json.tool` passed; `realpath .venv/bin/wl` and `wl mcp serve --help` confirmed the installed absolute launcher and flags.
- Task 2: extended `tests/adapters/mcp/test_stdio.py::test_cli_discovers_and_calls_status_against_real_fixture` to load the published example, resolve the installed `wl`, run from a different cwd with a checkout path containing a space, compare `status`/`result` `structuredContent` to direct service DTOs, and cover `forbidden`, `not_found`, extra-argument `invalid_request`, sibling-scope `not_found`, and sibling-cwd positive reuse on the original scope. All assertions passed.
- Installed-SDK lane: `uv run --offline --locked --extra mcp pytest -o addopts='' -q tests/integration tests/adapters/mcp tests/test_cli_mcp.py tests/test_dependency_policy.py` → **200 passed, 6 skipped** in ~95s. The known intermittent `tests/integration/test_start.py::test_competing_starts_launch_at_most_one_workflow` appeared once and passed 3/3 isolated reruns, consistent with the planning note above.
- SDK-free lane: `uv run --offline --locked --isolated --group dev pytest -o addopts='' -q -r s tests/test_cli_mcp.py::test_missing_extra_has_a_fixed_hint` → **1 passed**.
- OpenCode regression lane: `LW_OPENCODE_SMOKE=1 LW_OPENCODE_INTERACTIVE=1 uv run --offline --locked --extra mcp pytest -o addopts='' -q tests/adapters/mcp/test_opencode.py` → **6 passed** (scripted provider; not Air evidence).
- Task 3: created `docs/air-in-pycharm.md` (version/status matrix, setup, grants, approval, four identities, interaction map, limits, removal, smoke procedure) and added one link each to `README.md` and `docs/mcp.md`. Relative links resolved; `git diff --check` clean.
- Task 4: **Real Air = NOT VERIFIED.** Local inventory is PyCharm `2026.3.0.2` build `263.7307.351` with bundled `air-plugin` on Linux and OpenCode `v2.4.6`; no interactive Air session, agent handoff, or authorized model call was available. Exact tuple, three evidence groups, and manual steps are recorded in `docs/air-in-pycharm.md`. **Production-provider path = NOT VERIFIED** (no DeepSeek authorization). No live pass is claimed.
- Scope: changes are limited to one example, one guide, two documentation links, one test extension, and plan progress. No runtime, dependency, protocol, workflow, or V2 release-gate change.

### Strict verification evidence (2026-12-09)

- Plan integrity: one `aif:plan-mode:ultra` marker; all three Phase Index links resolve; Tasks 1–4 each map to exactly one `## Task N` section.
- Strict suite rerun: `uv run --offline --locked --extra mcp pytest -o addopts='' -q tests/integration tests/adapters/mcp tests/test_cli_mcp.py tests/test_dependency_policy.py` → **200 passed, 6 skipped** in ~80s.
- Lint probe: the repository has no committed ruff configuration. An ad-hoc `uv run --offline --with ruff==0.17.5 ruff check tests/adapters/mcp/test_stdio.py` reports **I001 + five SIM117** findings, and the pre-change `HEAD~1` copy of the same file reports the **same six** findings. The v3-05 edit therefore introduces **no new lint findings**; changing unrelated nested-`with` style was intentionally left out of this docs/test scope.
- Live Air remains **NOT VERIFIED**: PyCharm `2026.3.0.2` and the bundled `air-plugin` are present, but no operator-driven Air agent session or paid-provider authorization was available. The exact manual procedure is in `docs/air-in-pycharm.md`; no compatibility claim is made.
- Unrelated untracked `.ai-factory/plans/v3-06-client-security/` is outside this plan and was not evaluated.

## Definition of Done

- The read-only Air example, setup, optional control grants, approval, restart, troubleshooting and removal are documented; the example is executed by offline protocol tests using installed `wl` and deterministic fixtures.
- Scope/worktree rejection, structured bounds, stdout cleanliness, approval, cancellation, provider isolation, OpenCode and V1/V2 regression coverage remain intact.
- Air runtime evidence records the exact tested versions or concrete blockers, with separate results for new-session disable and any agent-restart fallback. Offline SDK/CLI evidence and optional authorized production-provider evidence have independent dispositions. No successful Air interoperability is inferred from either lane.
- All changes are docs, configuration examples or test evidence. The shared feature state, provider, verification, architecture, defaults and formal V2 release gates are preserved.
