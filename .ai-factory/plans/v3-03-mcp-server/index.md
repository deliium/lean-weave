<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Local MCP stdio Adapter

Plan ID: `v3-03-mcp-server`  
Mode: ultra  
Branch: `main` (existing; no branch/worktree created)  
Created: 2026-12-08  
Dependencies: `v3-02` (`v3-02-integration-api`)  
Status: **Implemented — all six tasks verified; documentation updated.** Upstream cancel-probe correction committed in `3fb9462`; explicit project-owner approval of this implementation plan granted 2026-12-08.

## Original Request

Plan ID: v3-03-mcp-server
Plan Title: Local MCP stdio Adapter
Milestone: V3 — Client Integration
Dependencies: v3-02

Governance prerequisites:

- v3-02-integration-api must be implemented and verified, not merely planned.
    
- ADR-005 must be explicitly accepted before MCP runtime implementation.
    
- Any required RULES.md and dependency-policy changes must be approved and verified.
    
- The MCP server is an optional post-MVP protocol adapter, not a new orchestrator.
    
- The default Lean Weave installation must not require the MCP SDK.
    
- MCP must be isolated behind an optional dependency group.
    
- Preserve the existing minimal deterministic WorkflowOrchestrator, FeatureSession, FeatureService, and StateStore contracts.
    
- Preserve the deferred status of v3-01-langgraph-orchestrator.
    
- No change to V1/V2 context strategy defaults.
    

If ADR-005 is absent or not accepted, produce a conditional implementation plan with an explicit blocking gate. Do not implement MCP or modify accepted architectural decisions automatically.

Protocol compatibility:

- Inspect the installed MCP Python SDK and verify its supported protocol revision.
    
- Use the current supported server API, not assumed legacy FastMCP interfaces.
    
- Test protocol-version-appropriate discovery and tool invocation.
    
- Test legacy initialization only where compatibility requires it.
    
- Keep the stdio adapter local and independently testable.
    

Approval semantics:

- A trusted local CLI or explicitly authorized human-facing operation may grant approval.
    
- An LLM-generated MCP tool call must not grant its own approval.
    
- A separate external evaluator or custodian is not required for this personal-use integration.
    

Execution semantics:

- V3 remains synchronous-first.
    
- Define bounded request execution and timeout behavior.
    
- Do not advertise durable background execution.
    
- Do not add a job queue or worker in V3.

Goal:
Expose Lean Weave as a minimal local MCP server delegating all operations to FeatureService.

Shared constraints and source-of-truth rules:
Project: Lean Weave (`lean_weave`), public CLI `wl`, Python entrypoint `lean_weave:main`.
Architecture authority: `RULES.md` and approved ADRs; ADR-002 keeps the minimal deterministic Python WorkflowOrchestrator. The existing `v3-01-langgraph-orchestrator` is DEFERRED and must not be regenerated, overwritten, or silently adopted. Preserve V1/V2 tool approvals, worktree isolation, FeatureState/StateStore, budgets, verification and source provenance. Preserve V1 as fallback until V2 release gates are passed. Linux and open-source-compatible runtime only.
Development discipline: inspect the actual repository, accepted ADRs, completed work, tests, and all plans touching this area BEFORE specifying new code. The roadmap is a hypothesis, not proof that a component is missing. Reuse code and external integrations; document existing coverage and avoid duplicate infrastructure. Where a requirement is already satisfied, mark it as verified and do not implement a second copy. Never weaken release/holdout criteria or claim token savings without paired evidence. No speculative LangGraph, multiagent, vector DB, or hosted service dependencies.

Required work:
1. Verify the installed official Python MCP SDK API/protocol and pin compatible versions rather than assuming old class names.
2. Implement `wl mcp serve` using stdio; stdout only for protocol messages, stderr for redacted operational logs.
3. Expose the smallest useful tools: start, status, result, bounded diff, resume, cancellation request and read-only approval inspection.
4. Support actual approval only through an independently trusted human channel; an MCP tool call by an agent is not proof of user consent.
5. Validate feature/repository identity, tool schemas, size limits, cancellation semantics and client disconnect behavior.
6. Document that V3 stdio execution is not durable if its host process dies; V4 adds persistent queued jobs.

Verification and acceptance:
MCP client handshake/discovery and invocation, stdout cleanliness, hostile input, oversized results, disconnect, no model calls within adapter.
Each phase must include reproducible offline tests, safety and regression checks, and concrete success/failure criteria. Measure required-context coverage and complete-workflow token use when relevant. Never infer independent release status from unit tests.

Out of scope:
No HTTP server, remote auth, worker, transport-specific orchestrator, or ACP.

Ultra planning output requirements:
- Inspect current source/ADRs/plans first; provide a capability and duplication map.
- Generate `index.md` plus focused `phase-NN-*.md` files using the installed AI Factory conventions.
- For each phase specify exact file changes, interfaces, dependencies, checks, risk, rollback, and measurable acceptance criteria.
- Prefer small independently testable phases; no branches or unrelated work unless existing project policy explicitly requires them.
- If source already satisfies a requirement, verify and mark it complete instead of rebuilding it.
- Keep all plan prompts and generated artifacts in English; preserve the exact plan ID `v3-03-mcp-server`.
- Do NOT implement the plan as part of planning.

## Settings

- Testing: yes
- Logging: verbose; fixed adapter event/outcome names, safe counts and durations only
- Docs: yes; mandatory documentation checkpoint

## Roadmap Linkage

Milestone: "V3 — Client Integration"  
Rationale: Explicitly requested; it is not listed in [ROADMAP.md](../../ROADMAP.md). This is intent, not an edit or a roadmap completion claim.

## Governance and Activation

- **Verified:** [ADR-005](../../adr/ADR-005-optional-external-client-protocol-adapters.md) explicitly accepted by the project owner on 2026-12-08. Commit `6c124c2` applies the [RULES.md](../../RULES.md) and `tests/test_dependency_policy.py` changes; tests passed. No new governance decision or required rule change was identified. Recheck that this authority is still effective before runtime work. If absent, superseded without equivalent authorization, or unaccepted, do not implement.
- **Implemented (historical baseline):** V3-02 is delivered in `fffc402`, with completed [plan](../v3-02-integration-api/index.md), runtime, docs and tests. At inspected HEAD `6c124c2`, the focused suite (integration plus dependency policy) passed **119 tests**; full offline suite passed **1,365 tests**. The pre-fix probe showed that a malformed JSON marker published while an approved call was active returned `state_unavailable` only after the checkpoint reached `done`; a marker bound to a wrong worktree yielded terminal cancellation and was cleared. `FeatureSession.resume` used the legacy reader during dispatch, and `_cancel_requested` treated probe exceptions as absence. Pre-dispatch refusals were already tested.
- **Task 1 gate passed (2026-12-08):** upstream correction committed in `3fb9462`. `FeatureSession.resume` now uses the scoped marker reader for terminal, idle and active cancel probes; `_cancel_requested` raises an internal probe failure that stops the driver with `cancel_requires_inspection` instead of treating unreadable evidence as absent. Both active cases now stop at the next guarded boundary with the marker preserved and no terminal success/cancellation; valid and absent markers keep cooperative-cancel and normal-completion behavior. Committed regressions in `tests/integration/test_timeouts.py` cover malformed, wrong-worktree, valid and absent active resumes plus a start case across the plan/implement boundary. Evidence at `3fb9462`: focused integration + dependency policy **124 passed**; full repository offline suite **1,370 passed** (existing `.venv`, `env -u DEEPSEEK_API_KEY`). Isolated-lane replay happens in Phase 4.
- **Plan approval granted (2026-12-08):** ADR-005's *Approval and activation* required explicit approval of this separate implementation plan. The project owner granted that approval for `v3-03-mcp-server` on 2026-12-08 (recorded in the Status line above); Tasks 2–6 proceeded under both activation gates. This planning invocation made no code changes.

## Capability and Duplication Map

| Capability | Existing evidence / disposition | V3-03 delta |
|---|---|---|
| Execution, durable state, isolation and approvals | **Verified existing:** `FeatureSession`, minimal orchestrator, worktree manager/leases, atomic checkpoint and journal; v1-05–08 and v3-02 offline suites. | No engine/store, Git authority, approval, tool loop, isolation or accounting changes. |
| Identity, keyed start, result and path diff | **Verified existing:** `WorkspaceScope`, `FeatureService.start/status/result/diff`, strict `contracts.py` and scope/start/inspection tests. | Host launch grants and transport mapping only. Reuse service bounds and projections. |
| Review and resume | **Verified existing:** strict challenge and single-use digest/token comparison, ordinary resume cannot approve pending gates, and legacy CLI interoperability (`tests/integration/test_cli_parity.py`). A disposable checkout probe confirmed `review_pending` can coexist with a cancellation marker while the challenge refuses. | Redacted approval status preserves cancellation and archive flags. Independent TTY command requires fresh input after displaying the challenge. No approval method or material over MCP. |
| Cancellation and interruption | **Verified existing:** marker intent, safe idle finalization, held leases during provider wait, recovery after interruption. **Open:** active malformed/wrong-worktree case (Task 1). | Bound concurrent calls; transport-loss handling without durable cancel or automatic retry. |
| Optional packaging and protocol | **Verified existing:** core boundary policy, one Typer app, redacted stderr. No MCP runtime, dependency, or competing V3-03 plan at inspected HEAD. **SDK verified:** official `mcp` 2.3.0 negotiated `2026-07-28` and listed/invoked a stdio tool on Linux Python 3.14 and in a fresh Python 3.12 environment. The latter succeeded with the network namespace disabled and schema-validated structured output. SDK-only legacy probe identified `2025-11-25`, which is not an adapter target. The temporary lock resolution accepted the extra without changing existing versions. | Pin official SDK; verify the installed Lean Weave wheel and its actual subprocess protocol. |
| Context and release evidence | **Verified existing:** V1 default, V2 opt-in, v2-06 workflow context, v2-07 metrics, v2-08 parity, v2-09 dependency development gates and v2-10/v2-11 independent release evidence. V3-01 remains deferred per its plan and ADR-002. | Paired same-mode fixture parity only. No release certification or live token-savings claims. |

## Requirements Reconciliation

Authority: [RULES.md](../../RULES.md) and accepted [ADR-005](../../adr/ADR-005-optional-external-client-protocol-adapters.md) govern the adapter boundary; [ADR-002](../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md), ADR-001/003/004 and the implemented V3-02 public service govern the core. The Original Request defines this adapter's narrower behavior. ADR-005 clarifies ADR-001's historical MVP exclusion and supersedes the pre-decision wording in `docs/integration-api.md` for planning purposes. The ADR allows more operations than this launch grants; it does not require approval exposure over MCP.

| Supported combination / effect | Source | Verification |
|---|---|---|
| Default install/help/import, optional install not launched, or explicit local launch → only explicit extra-enabled serve opens protocol. No accidental SDK imports or configuration discovery. | ADR-005 §§1, 4–5; Request governance/protocol | Fresh default and extra wheels with import probes; separate exact core, MCP and full development lanes. |
| Explicit review start grant and valid new, matched or conflicting key → service execution or replay/refusal; unknown/foreign identity, request authority and auto mode refuse. Inspection returns scoped status and bounded DTOs only. | ADR-005 §§2, 6–7; V3-02 Phases 1–2 | Wire mapping plus real managed Git fixture and malicious input checks. |
| Pending, unavailable, cancelled or stale review → MCP read-only status, not eligibility; normal resume never approves. Fresh confirmation on the trusted terminal → strict `decide_review` on current challenge, or fail safely; no decline mutation. | ADR-005 §7; v3-02 Phase 3; Request Approval | Pending-plus-marker projection and TTY tests for queued input, replay, drift and refusal; zero new sends at pending resume. |
| Active/idle/terminal explicit cancel follows service. Busy execution, protocol cancel, timeout, disconnect, and death do not synthesize a marker or completion. Unreadable/wrong-worktree evidence must stop at the next guarded boundary for inspection. | `docs/integration-api.md` Resume/cancel and limits; v3-02 Phase 3 Task 6 | Task 1 blocked-provider evidence, Phase 3 transport cancellation matrix and same-key recovery. |
| Concurrent frames, equivalent outstanding IDs and a peer that stops reading → bounded protocol backlog and orderly teardown without additional service effects. | Request Execution and Verification; pinned SDK dispatcher/stdio behavior | Pipe backpressure, write deadline, duplicate-ID and request-settlement tests. |
| Successful same-mode V1/V2/V2-dependency runs → unchanged fixture oracle, first-send path-attributed context coverage, journal coverage and token totals; interrupted outcomes remain partial. | ADR-005 §8; v3-02 Phase 4; release evidence protocol | Installed multi-file fixture and paired direct service/MCP evidence, matched to child sends by ordinal. |

## Architecture and Decisions

- `wl mcp serve` lazily loads `adapters/mcp` → public `FeatureService` → existing `FeatureSession` and deterministic workflow. `wl mcp approve` is a separate, SDK-free operator process. Preserve `wl`, `lean-weave`, and `lean_weave:main`; no remote transport, worker or shell passthrough.
- Modern MCP uses the pinned low-level `Server` callbacks, SDK `stdio_server`, and `Client` discovery; `2026-07-28` is distinct from version `1` of the service request DTO. No legacy compatibility contract is required by the request. No API/route/schema migration.
- Without explicit launch grants the MCP surface is read-only. Only review-mode start can be granted; no `approve`, `start_auto`, token or challenge. `approval_status` is a status projection, with independent full review through the trusted terminal.
- A bounded synchronous call holds its slot until completion. Separate execution, observation and cancel slots keep control responsive without a queue. The transport also caps outstanding request IDs and pipe writes. Existing operation and budget limits are authoritative; no hard aggregate service deadline is introduced. V3 host loss can leave an unknown outcome; V4 persistent queued jobs are separate.

## Phase Index

1. [Phase 1: Prerequisites and optional packaging](phase-01-prerequisites-and-packaging.md) — Tasks 1–2
2. [Phase 2: FeatureService tool contracts](phase-02-tool-contracts.md) — Task 3
3. [Phase 3: Local stdio and human review](phase-03-stdio-and-human-review.md) — Tasks 4–5
4. [Phase 4: Offline parity and documentation](phase-04-parity-and-documentation.md) — Task 6

## Cross-Phase Dependencies

- Task 1 depends on v3-02 and accepted ADR-005. Task 2 depends on Task 1 passing both activation gates.
- Task 3 depends on Task 2's locked boundary. Task 4 depends on Task 3's tool contracts.
- Task 5 depends on Task 4's CLI registration and exercises the same start/review journey with independent authority. Task 6 depends on Tasks 4–5.

## Tasks

### Phase 1: Prerequisites and optional packaging

- [x] Task 1: Verify upstream execution and activation gates ([details](phase-01-prerequisites-and-packaging.md#task-1-verify-upstream-execution-and-activation-gates))
- [x] Task 2: Lock and isolate the optional SDK ([details](phase-01-prerequisites-and-packaging.md#task-2-lock-and-isolate-the-optional-sdk)) (depends on 1)

### Phase 2: FeatureService tool contracts

- [x] Task 3: Bind the minimal public tools ([details](phase-02-tool-contracts.md#task-3-bind-the-minimal-public-tools)) (depends on 2)

### Phase 3: Local stdio and human review

- [x] Task 4: Serve bounded synchronous requests over stdio ([details](phase-03-stdio-and-human-review.md#task-4-serve-bounded-synchronous-requests-over-stdio)) (depends on 3)
- [x] Task 5: Require an independent human review decision ([details](phase-03-stdio-and-human-review.md#task-5-require-an-independent-human-review-decision)) (depends on 4)

### Phase 4: Offline parity and documentation

- [x] Task 6: Prove parity and document the installed adapter ([details](phase-04-parity-and-documentation.md#task-6-prove-parity-and-document-the-installed-adapter)) (depends on 4, 5)

## Commit Plan

- **Commit 1** (Tasks 1–3): `feat(mcp): add optional SDK and scoped tool bindings` (`1627d99`; Task 1 upstream correction landed separately in `3fb9462`)
- **Commit 2** (Tasks 4–6): `feat(mcp): serve local stdio with independent terminal review` (`5808ab8`)
- **Commit 3** (verification follow-up): `test(mcp): tighten parity and failure-path evidence` (`0f3c663`)

## Verification Log

- **Task 1 (`3fb9462`):** focused integration + dependency policy **124 passed**; full repository offline suite **1,370 passed**. Active malformed and wrong-worktree markers stop at `interrupted` (`cancel_requires_inspection`) with the marker preserved and no later dispatch; valid/absent controls unchanged.
- **Task 2:** `uv lock --offline` added only the optional MCP closure (no existing version changed). SDK `mcp==2.3.0` / `mcp-types==2.3.0`, `LATEST_PROTOCOL_VERSION == "2026-07-28"`. SDK probe listed and invoked an inert tool over stdio. Two fresh `--no-editable` wheel environments were created outside the checkout: core is SDK-free across imports and both help aliases; the extra negotiates `2026-07-28` while normal imports/help keep `mcp`/`mcp_types` out of `sys.modules`. The literal `uv pip install` lane was blocked by a missing cached Linux wheel for `pyyaml==6.0.3`; the equivalent non-editable wheel install was used and is recorded as an offline cache setup limitation.
- **Task 3:** `tests/adapters/mcp/test_tools.py` plus scope/start/inspection/control and dependency policy: **88 passed**. Registry ladders are grant/capability intersections; start is review-only in discovery; unknown/ungranted/decision tools, auto mode, continuations, oversize arguments and oversize projections fail before or without extra effects; real service scope, version, limit, identity, keyed duplicate/conflict, pending review, marker snapshot and archive paths are covered.
- **Task 4:** `tests/adapters/mcp/test_stdio.py` **9 passed** in the SDK lane: modern `server/discover`/`2026-07-28` (no `initialize`), exact read-only discovery, status against a real managed feature, competing execution `busy`, responsive status and explicit cancel, same-key replay, protocol cancellation with zero marker, child-stdout wire isolation, and transport unit checks for bounded reads, invalid/oversize/unterminated frames, partial writes, the five-second write deadline, 16-slot admission, duplicate numeric IDs, cancellation folding and fixed JSON-RPC error sanitization. SDK-free CLI/logging/dependency lane: **197 passed, 2 skipped**.
- **Task 5:** `tests/adapters/mcp/test_approval.py` **9 passed**: PTY queued input is flushed before the prompt and only a fresh exact line decides once; decline, EOF, oversize, missing controlling TTY, foreground/flush failures, ASCII-escaped control/bidi display, replay-safe gate state and no approval link from server dispatch. `tests/test_cli_mcp.py` covers both subcommands, parent-config rejection, absolute paths, operator-config requirements, missing-extra hint and no SDK import in help (**10 passed/2 skipped** without the extra; **11 passed/1 skipped** with it). Existing `test_control.py` and `test_cli_parity.py` remain the service replay/stale/competing-approval oracle.
- **Task 6:** `tests/adapters/mcp/test_parity.py` **7 passed**: direct strict `FeatureService` review versus actual MCP start plus `wl mcp approve` terminal approval, with matching send counts, ordinal-aligned per-send coverage, stage order, prompt/completion/reasoning tokens, booked charge, estimates and attempts; both changed-file oracles pass. Per-send coverage is paired with the exact path and pre-edit source in the same send and correlated by ordinal with the settled journal `stage`/`task_id` segments; the two `multi_file_feature` tasks must each satisfy their first attributed implement send (2/2), while metadata-only, wrong-path and later-send controls fail. Covered V1 (default), opt-in V2 and V2 dependency coverage on `multi_file_feature`, `verify_then_repair`, and a paired plan-only interrupted case; discovery/inspection add zero sends and the adapter source has no provider/model import. `docs/mcp.md` now covers install, grants, protocol, tool/error contracts, terminal trust boundary, bounds, synchronous limits, V3 non-durability and rollback; README/CLI/integration/architecture and `.ai-factory` docs were made ADR-005-consistent. Approval now also proves a stale gate digest between display and confirmation fails closed, and `wl mcp serve` reports a fixed error for an installed but broken SDK. Final wheel smoke built a fresh wheel, installed non-editable core and `[mcp]` environments outside the checkout, proved the core is SDK-free with both aliases and the fixed missing-extra hint, and ran the installed extra entrypoint through real `2026-07-28` discovery/list/status. Local full lanes: core **1,403 passed / 3 skipped** (SDK-only skips), focused extra **171 passed**, full repository **1,429 passed / 1 skipped** (missing-extra test), `uv lock --check` and `git diff --check` clean. The formal `uv run` lanes hit offline-cache gaps for `pytest`/`iniconfig`; the locked development environment plus the extra lane site-packages and non-editable wheel environments were used as the equivalent offline evidence, and the stale cached uv wheel was force-reinstalled from the fresh build.
- **Post-implementation verification (2026-12-08):** independent re-run reproduced core **1,403 passed / 3 skipped**, focused extra **171 passed**, adapter lane **46 passed**, and full repository **1,429 passed / 1 skipped**; `uv lock --check` and `git diff --check` clean. The installed wheel environment (hash-matched to HEAD) re-negotiated `2026-07-28` via `server/discover` with no `initialize`, listed exactly `status`, `result`, `diff`, `approval_status`, and started/stopped cleanly. Kernel network isolation via unprivileged user namespaces could not be used in this environment: mapping root makes `/` appear owned by an unmapped uid, so the code-index cache ancestor policy rejects it (`unsafe_cache`). The same lanes ran under the repository's offline socket guard instead; this is recorded as an environment limitation, not a waived product check.

## Definition of Done

- Task 1 gates pass at the implementation revision. All four phases pass their offline, safety and regression checks.
- The installed default remains SDK-free; the optional Linux extra negotiates the verified MCP protocol, advertises exactly granted tools, invokes them over stdio, and keeps stdout clean.
- Scope and bounds hold, cancellation is cooperative and explicit, independent human review is the only approval path offered by the adapter, and there is no adapter-side model call or durable job.
- Matched offline fixture coverage and complete-workflow token measurements are equal; unchanged release/holdout criteria and V1/V2 defaults are verified without claiming release status.
