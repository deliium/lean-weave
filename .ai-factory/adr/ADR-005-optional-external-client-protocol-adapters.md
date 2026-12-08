# ADR-005: Optional External Client Protocol Adapters

- Status: **Accepted**
- Date: 2026-12-08
- Accepted: 2026-12-08
- Decision owner: project owner
- Related: ADR-001, ADR-002, ADR-003, ADR-004, `RULES.md`, `v3-02-integration-api`, `v3-03-mcp-server`
- Supersedes: None
- Clarifies: the post-MVP scope of the MCP/ACP restriction in ADR-001 and the MVP 1 rule in `RULES.md`

## Context

V1 and V2 are implemented. The V2 internal engineering acceptance is
**READY WITH LIMITATIONS**. V1 remains the default context strategy and V2
remains opt-in. Lean Weave is intended for personal use.

V3-02 has delivered a client-neutral application API in
`src/lean_weave/integration/`. `FeatureService` exposes strict, versioned DTOs
over the existing `FeatureSession`, `WorkflowOrchestrator`, `StateStore`,
budgets, worktree isolation, review gate, and verification path. It contains no
transport, no second orchestrator, no duplicate state store, and no independent
LLM loop.

V3-03 is planned as an optional local MCP stdio server. V3-01 (LangGraph) is
deferred and must remain deferred. Before V3-03 can be implemented, the project
needs an explicit decision that distinguishes the MVP 1 prohibition on
MCP/ACP from a permanent architectural ban.

### Why this decision is needed

The current governance has an ambiguity:

- ADR-001 records the MVP 1 component boundary and forbids MCP/ACP **for that
  boundary**.
- `RULES.md` says "**MVP 1** forbids MCP clients, ACP clients, ...".
- `ARCHITECTURE.md`, `DESCRIPTION.md`, the README, and the CLI docs use
  "MVP 1 exclusions" or "MVP exclusions" headings.
- `tests/test_dependency_policy.py` currently checks only
  `project.dependencies`, but its comment says no MCP is allowed. That makes the
  intent broader than the actual test.
- The V3-02 plan and `docs/integration-api.md` correctly state that MCP needs a
  separate explicit ADR/RULES decision before V3-03.

Therefore the existing restrictions are **MVP 1-scoped in their stated
rationale**, but they do **not yet authorize** any post-MVP protocol adapter.
This ADR supplies that authorization without rewriting the accepted historical
record.

## Scope determination: Are MCP/ACP prohibited after MVP 1?

**No — not categorically.** The accepted prohibition is scoped to MVP 1 and the
core runtime boundary. It is not a permanent product-wide ban.

Evidence:

| Source | Current statement | Scope |
|---|---|---|
| ADR-001 | "MVP 1 needs clear seams..." and "Forbidden: MCP/ACP..." | MVP 1 component boundaries; no post-MVP authorization |
| `RULES.md` | "MVP 1 forbids MCP clients, ACP clients..." | Explicitly MVP 1 |
| `ARCHITECTURE.md` | "MVP exclusions: MCP/ACP..." | MVP exclusions |
| `DESCRIPTION.md`, README, CLI docs | "MVP 1 exclusions: No MCP, ACP..." | MVP 1 |
| `tests/test_dependency_policy.py` | Forbids `mcp`/`langgraph`/`docker` in `project.dependencies`; comment is broader than the check | Core runtime dependency policy, inherited from MVP 1 |
| `tests/integration/test_contracts.py` | Forbids `import mcp` inside `integration/` | Keeps the V3-02 application API transport-free; remains valid |
| V3-02 plan, `docs/integration-api.md` | MCP requires a separate explicit ADR/RULES decision | V3-03 is blocked until this ADR is accepted |

The conclusion is: post-MVP adapters are **not prohibited by an accepted
architectural decision**, but they are also **not authorized** until this ADR
is accepted. Until then V3-03 must not begin.

## Decision

Authorize **optional, post-MVP external client protocol adapters** for MCP and
ACP, subject to every requirement below. This is a category authorization, not
approval to implement either adapter in this task.

### 1. Adapters stay outside the core orchestration layer

- MCP and ACP remain outside the core orchestration layer.
- Adapter code lives in a separate package, for example
  `src/lean_weave/adapters/mcp/` and `src/lean_weave/adapters/acp/`.
- The dependency direction is one-way:
  `adapter -> FeatureService -> existing FeatureSession/workflow`.
- Core packages (`workflow/`, `integration/`, `providers/`, `context/`,
  `executor/`, `verify/`, `worktree/`, `metrics/`, `code_index/`,
  `repository_map/`, `context_cache/`) must not import adapter modules or
  protocol SDKs.
- The core runtime must not require, import, or initialize MCP/ACP.

### 2. Adapters delegate to `FeatureService`

- Every adapter operation must call public `FeatureService` methods.
- Adapters must not call `FeatureSession`, the orchestrator, `StateStore`,
  provider, ledger, or Git mutation paths directly.
- Adapters must not add a second admission path, idempotency store, review gate,
  cancellation marker, worktree registry, or configuration discovery path.

### 3. No duplicate orchestration or state

- No duplicate LLM orchestration, tool loop, retry logic, budget accounting, or
  verification logic.
- No duplicate `FeatureState`, `StateStore`, checkpoint store, worktree
  registry, token ledger, queue, scheduler, or durable job identity.
- Adapters are transport and presentation only. Durable workflow authority
  remains the existing checkpoint/state path.
- Adapter-local preferences, if any, are non-authoritative, separate, and
  deletable; they never become workflow state.

### 4. No mandatory runtime dependency

- MCP and ACP SDKs must be optional extras or optional dependency groups, never
  entries in `[project].dependencies`.
- A default install and a default CLI/API run must work with no MCP/ACP package
  installed.
- Importing `lean_weave`, the CLI, `FeatureService`, or the workflow engine must
  not import a protocol SDK.
- The adapter entrypoint is started explicitly by the user, not by package
  import or application boot.

### 5. V3 transport is local-only

- The V3 MCP adapter uses **local stdio transport only**.
- No HTTP server, SSE listener, WebSocket listener, remote bind, hosted queue,
  or network service is authorized in V3.
- No remote access, remote authentication, multi-tenant hosting, or public
  endpoint is authorized.
- ACP is authorized in principle by this ADR, but is not part of V3
  implementation. Any later ACP adapter must satisfy the same constraints and
  receive its own implementation plan before code lands.

### 6. No arbitrary filesystem or shell tools

- MCP must not expose arbitrary filesystem reads/writes, shell execution,
  command runners, patch application, or generic process tools.
- The exposed tool surface is limited to allowlisted `FeatureService`
  operations: capabilities, start, status, result, diff, review challenge,
  review decision, resume, and cancel, each subject to host-granted
  permissions.
- Responses remain the existing bounded DTO projections. They must not add
  source bodies, prompts, transcripts, secrets, checkpoint payloads, raw patch
  bodies, absolute paths, or unbounded diagnostics.
- `diff` remains path metadata only.

### 7. Existing authority and safety policies remain authoritative

- Existing user approvals, budgets, worktree isolation, context policy,
  verification, routing, archive, and cancellation policies remain
  authoritative.
- The trusted host constructs `WorkspaceScope` and grants permissions
  out-of-band. A client request cannot supply a path, scope, permission,
  authority, approval flag, token, or operator config.
- `decide_review` requires an explicit human decision through a trusted host
  channel. Possession of a challenge token is not approval by itself.
- **Tool calls from an LLM are not independent proof of human approval.** An MCP
  tool call, prompt, model output, or automated agent cannot self-approve a
  review, manufacture a token, or bypass a gate.
- The adapter must not broaden permissions, silently retry unsafe operations,
  or reinterpret service errors as success.

### 8. Compatibility defaults stay unchanged

- V1 fallback and V2 opt-in behavior remain unchanged.
- V1 remains the default context strategy; V2 and dependency coverage remain
  explicit opt-ins.
- No default workflow, provider, state schema, routing schema, review policy,
  budget, or verification behavior changes.
- The CLI and the Python integration API remain valid without adapters.

### 9. No LangGraph adoption

- **No LangGraph adoption is authorized by this ADR.**
- ADR-002 remains authoritative: the minimal deterministic Python state machine
  is the orchestrator, and LangGraph remains deferred.
- A protocol adapter must not introduce LangGraph, a graph runtime, a second
  driver, or a new orchestration model.

## Consequences

### Positive

- V3-03 can be planned and implemented without weakening the accepted MVP 1
  boundaries.
- The core remains dependency-light and usable without protocol SDKs.
- One application service remains the single client-facing authority path.
- The decision gives future ACP or other local adapters a clear boundary.
- Historical ADRs remain intact and auditable.

### Negative and costs

- Adapter code and protocol SDK versions require maintenance and security
  review.
- Optional extras and import-boundary tests must be kept accurate.
- A local stdio server still expands the attack surface compared with the
  Python-only service; host permissions and the bounded tool surface are the
  primary controls.
- ACP is authorized conceptually but remains unscheduled and unproven.

## Alternatives considered

### Alternative 1: Keep the blanket MCP/ACP prohibition

**Rejected.** It would block the approved V3 direction and force users to wrap
the CLI or Python API outside the project. It also leaves the MVP/post-MVP
ambiguity unresolved.

### Alternative 2: Put MCP support inside the orchestrator or core

**Rejected.** This violates ADR-001, risks duplicate orchestration and state,
creates a mandatory dependency, and makes the core unusable without a protocol
SDK.

### Alternative 3: Expose the CLI through a subprocess wrapper

**Rejected.** A shell or CLI passthrough can bypass `FeatureService` admission,
scope, idempotency, bounded projections, and stable errors. It also invites
arbitrary command exposure.

### Alternative 4: Rewrite ADR-001 to remove the MCP/ACP prohibition

**Rejected.** ADR-001 is accepted history. Rewriting it would hide the original
MVP 1 decision. A new clarifying ADR preserves the record and states the
post-MVP boundary explicitly.

### Alternative 5: Add an HTTP or remote MCP server in V3

**Rejected for V3.** It introduces authentication, remote exposure, tenancy, and
network failure modes that are not needed for personal use. Local stdio is the
initial transport.

### Alternative 6: Use LangGraph to implement the adapter

**Rejected.** It is outside this decision and contradicts ADR-002's deferred
status. Adapters are protocol edges, not orchestration engines.

## Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Protocol SDK becomes a de facto core dependency | Default installs break or grow unexpectedly | Optional extras only; dependency policy test; import-boundary test |
| Adapter bypasses `FeatureService` | Duplicate admission, state, or approval behavior | Adapter code calls only public service methods; review and import tests |
| LLM tool call is mistaken for approval | Unauthorized implementation | Host-mediated human challenge; token alone insufficient; no approve permission inferred from tool call |
| Arbitrary filesystem/shell exposure | Local compromise or prompt-injection escalation | Allowlisted service operations only; no generic fs/shell tools; bounded DTOs |
| Remote exposure or unauthenticated endpoint | Network attack surface | Local stdio only in V3; no HTTP/remote server |
| Duplicate state or telemetry | Conflicting workflow authority | No second store, ledger, queue, or job identity; FeatureState remains authoritative |
| Protocol version churn | Breakage after SDK upgrades | Pin/constrain optional SDK; adapter-specific tests; isolated package |
| Scope or permission drift | Cross-workspace access | Host-issued `WorkspaceScope`; service revalidation; client cannot supply scope |
| Adapter config becomes authority | Policy bypass | Adapter preferences are non-authoritative; operator config remains host-supplied |
| Rollback leaves stale state | Unclear recovery | Adapters are stateless; stopping/uninstalling leaves existing features and checkpoints intact |

## Governance changes applied with acceptance

These are the minimal governance edits made after the project owner accepted
ADR-005 on 2026-12-08. They do not implement MCP or ACP.

### 1. `RULES.md`

The MVP 1 sentence was replaced with an explicitly MVP/core-scoped rule and the
post-MVP adapter rule was added. Applied text:

> - MVP 1 core forbids MCP clients, ACP clients, Docker orchestration, background
>   workers, multi-agent routers, and nested autonomous agent / `/aif-*` session
>   launches from the pipeline. These exclusions apply to the core runtime and do
>   not by themselves authorize post-MVP adapters.
> - Post-MVP external protocol adapters are permitted only under ADR-005: keep
>   MCP/ACP SDKs in optional extras, isolate adapters from the core, delegate
>   every operation to `FeatureService`, expose no arbitrary filesystem or shell
>   tools, use local stdio only in V3, add no HTTP/remote service, and never treat
>   an LLM or tool call as human approval. Existing approvals, budgets, worktree
>   isolation, verification, V1 defaults, V2 opt-in, and ADR-002's minimal
>   orchestrator remain authoritative.

No change is needed to the existing `FeatureService`/contract, state, provider,
or verification rules.

### 2. `tests/test_dependency_policy.py`

The core runtime check was kept, and the optional-adapter exception was made
explicit. Applied minimal changes:

1. Rename the existing test to `test_core_runtime_dependency_policy` and keep
   `openai` and `pathspec` as the only deliberately allowed non-stdlib runtime
   dependencies.
2. Extend the forbidden core set to include `acp` and `acp-*` alongside
   `langgraph`, `mcp`, `docker`, and their prefixes. Continue checking
   `project["project"]["dependencies"]` only, so an optional extra cannot satisfy
   the core runtime check accidentally.
3. Add `test_optional_adapter_dependency_policy`:
   - MCP/ACP names may appear only in a dedicated optional extra such as
     `[project.optional-dependencies].mcp` or `.acp` (or a single
     `integrations` extra), never in `[project].dependencies`.
   - The default install and the core runtime remain free of them.
   - The existing `spikes` optional/dependency-group checks remain unchanged.
4. Add a core import-boundary test that walks `src/lean_weave` **excluding**
   `src/lean_weave/adapters/` and asserts no `import mcp`, `from mcp`,
   `import acp`, `from acp`, or `import langgraph`/`from langgraph` tokens.
   If the adapter package does not exist yet, the test still passes and becomes
   meaningful when V3-03 lands.

`tests/integration/test_contracts.py` needs **no change**: it already keeps
`integration/` free of `mcp`, `langgraph`, Typer/Click, HTTP, and provider SDKs.
Adapters live outside that package, so the existing test remains correct.

### 3. Documentation consistency (deferred until V3-03 lands)

When V3-03 implementation is planned, update the MVP exclusion wording in
`ARCHITECTURE.md`, `DESCRIPTION.md`, `docs/architecture.md`,
`docs/integration-api.md`, `docs/cli.md`, and the README to state that the
exclusion applies to the MVP 1/core runtime and that optional post-MVP adapters
are governed by ADR-005. Add ADR-005 to the ADR tables. These are consistency
edits, not new architectural authority, and were not applied by this governance
change.

## Rollback policy

### Governance rollback

- If a future successor decision rejects this authorization, mark ADR-005 as
  **Superseded** or **Rejected** through that successor; no new MCP/ACP adapter
  work starts.
- Do not silently rewrite ADR-005. Publish a successor ADR that supersedes it,
  and restore the restrictive `RULES.md` and dependency-test wording in the same
  governance change.
- The historical decision stays visible in the ADR history.

### Runtime rollback

- Stop launching the adapter and uninstall/omit the optional MCP/ACP extra.
- Remove adapter-specific entrypoints and configuration. The core CLI and Python
  API remain fully functional.
- No state migration or checkpoint rewrite is required. Existing features,
  routing records, worktrees, budgets, and results remain valid and accessible.
- Adapters must not have created authoritative state. Any non-authoritative
  adapter-local cache/preferences may be deleted without affecting workflow
  recovery.
- Rollback does not require reverting V3-02 or changing V1/V2 defaults.

## Approval and activation

ADR-005 was accepted by the project owner on 2026-12-08. It authorizes the
optional adapter category; it does not itself implement MCP or ACP.

Until a separate V3-03 implementation plan is approved and started:

- No MCP/ACP package may be added to `[project].dependencies`.
- No adapter package, stdio server, or protocol tool surface may be implemented.
- `RULES.md` and the dependency policy tests now reflect this decision.
- ADR-001, ADR-002, ADR-003, and ADR-004 remain accepted and authoritative.

Next steps:

1. Plan V3-03 separately, using this ADR as the enabling decision.
2. Implement the adapter outside the core, add protocol SDKs only as optional
   extras, and prove the core import boundary.
3. Run the dependency-policy tests and the relevant offline suite before any
   adapter merge.
