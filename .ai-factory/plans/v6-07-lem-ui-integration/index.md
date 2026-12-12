<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Optional Lem CLI/MCP Frontend Integration (Conditional)

Mode: ultra\
Plan ID: `v6-07-lem-ui-integration`\
Branch: `main` (existing; plan by explicit path)\
Created: 2026-12-13\
Initial audit: `78b2ee9de1dcdfcb829131425af3ae2c9e7a4c5b`\
Refinement checked at: `d5571cab29c9d5dde1fac537c49af67a4d85bc2e` (documentation-only delta from initial audit)\
Execution audit at: `d5571cab29c9d5dde1fac537c49af67a4d85bc2e` (Task 1, 2026-12-13; versions and hashes unchanged)\
Status: **Complete (no-code): capability audit and manual guide delivered; conditional human trial NOT APPLICABLE by owner decision; runtime audited NO-GO; no prototype, dependency or state change.**

## Capability Inventory and Overlap Map

| Disposition | Capability and authoritative owner | HEAD / pinned evidence and overlap |
|---|---|---|
| Implemented / reuse | Workflow, isolation, review, usage and verification | `workflow/orchestrator.py`, `workflow/session.py::FeatureSession`, `workflow/state.py::JsonCheckpointStore`, `schemas/models.py::FeatureState`, `worktree/manager.py::WorktreeManager`, `app.py::create_llm_provider`, `workflow/stats.py::project_feature_stats` and the existing ledger. ADR-001/002/003/004 and `RULES.md` retain one Python orchestrator, state, provider and accounting path. Lem/Herdr/OMP cannot own these capabilities. |
| Implemented / reuse | Native operator status/result | `cli/app.py` registers `wl status` and `wl result`; `cli/commands/feature.py::_print_view` may print terminal-only paths, plan/approval material. `src/lean_weave/__init__.py::main` is the canonical Python entry; both executable aliases reach the same app. No standalone machine-safe `wl diff` or `wl review` command. Terminal reads satisfy direct inspection and must not be scraped into a view. |
| Implemented / reuse | Bounded client status/result/diff/approval hint | `integration/{service,contracts}.py` owns typed, scoped projections; `adapters/mcp/tools.py` maps reads to `FeatureService`. `cli/commands/mcp.py::serve` launches read-only on fixed local stdio scope with no grants; `diff` is filtered relative-path metadata, not a patch. `adapters/mcp/approval.py::run_approval` remains separate. ADR-005 rules out arbitrary CLI passthrough and automated approval. |
| Implemented / leave with current owners | V2 index/retrieval/packing/cache and V6 stage package | `app.py::{create_code_index,create_retrieval_provider,create_context_packer,create_context_cache}`, `context/dependency_coverage.py`, `workflow/context_lifecycle.py`, `context/stage_package.py`. V1 is the default/fallback and V2/strict coverage stay opt-in. [V6-01](../v6-01-stage-context-compiler/index.md) ended native retention as NO-GO; the unwired compiler does not need activation or source delivery for a UI. |
| Implemented / no relevant overlap | V5 verified knowledge and observation store | `knowledge/projection.py::{project_record,require_current}`, `knowledge/extraction.py::extract_evidence`, `knowledge/store.py`. Verified code observations are not feature/runtime status. No knowledge join, retrieval work or persistence is needed here; V5-03 rollout remains NO-GO. |
| Installed / conditional manual reuse | Lem CLI and ncurses/webview | Installed `2.3.0-18e91fe80` build advertises both selectors with `lem -h`; pinned build source binds both. Neither renderer was launched. No verified Lean Weave-specific native status view. |
| Implemented in Lem / incompatible direction; compatible client missing from evidence | Lem MCP | Pinned `extensions/mcp-server/README.md` documents inbound HTTP `2024-11-05`; Lean Weave serves local stdio `2026-07-28` with optional `mcp==2.3.0`. No compatible provider-free native Lem client was identified. Existing editor MCP may already cover the use case: V3 OpenCode has historical client evidence, but provider-free direct UI is unverified for this task; live Air remains unverified. |
| Installed / reuse manually | Herdr terminal layout and optional OMP neighboring pane | Herdr `0.9.5`, OMP `19.4.9` match the [V4-05 receipt](../v4-05-herdr-runtime-adapter/phase-01-installed-surface.md); no feature binding, managed invocation or control. Process/pane status stays independent. See [Phase 1 receipt](phase-01-capability-audit.md#initial-planning-receipt-2026-12-13). |
| Conditional / out of scope | Optional Common Lisp view / additional execution or transport | Only a demonstrated UI gap can justify a read-only view. A worker, session manager, agent, HTTP service, LangGraph, arbitrary shell/filesystem tool, new source path or formal certification are out of scope. |

### Execution audit receipt (Task 1, 2026-12-13)

- **Tested HEAD:** `d5571cab29c9d5dde1fac537c49af67a4d85bc2e`; working tree clean except this untracked plan bundle. No drift from the refinement baseline, so the inventory rows above are retained unchanged.
- **Product runtime:** `.venv` reports Lean Weave `0.1.0`, MCP `2.3.0` and Python `3.12.14`; canonical launchers are `.venv/bin/wl` and `.venv/bin/lean-weave` (no `wl` on the bare `PATH`).
- **Optional executables (hashes match the initial receipt):** Lem `/usr/bin/lem` `2.3.0-18e91fe80` SHA-256 `5395f04b…8044`; Herdr `0.9.5` SHA-256 `14d9e8bc…929d`; OMP `19.4.9` SHA-256 `c75620e4…c156`. The `PKGBUILD` pin `2.3.0.926.g18e91fe80` matches. `lem -h` advertises `sdl2`, `sdl3`, `ncurses`, `webview`, `-q`, `-v` and `-e`; no renderer was launched during Task 1 (ncurses was later probed in the Task 3–4 follow-up below; webview remains unrun).
- **Lem MCP direction:** at pinned commit `18e91fe804e2860548804bf2931ec37854b0cf03`, `extensions/mcp-server` is an inbound HTTP `/mcp` server on protocol `2024-11-05`. No native provider-free Lem client for Lean Weave's local stdio `2026-07-28` surface was found; not launched.
- **Authority check:** `wl mcp serve` grants only `read`; the tool table exposes no approval/decision tool, and `not_found` is shared by missing and foreign feature requests.
- **Bounded regressions (network-isolated, key-stripped, private `TMPDIR`):** 114 passed, 1 skipped (absent-SDK case) in 48.85 s across V3/CLI/dependency-policy suites; 63 passed in 0.97 s for the context/dependency/knowledge baseline. An initial run under an over-deep temp path failed three `AF_UNIX path too long` setup cases; the short-path rerun passed, so this is an environment note, not a product failure. Internal regression evidence only; no Lem frontend was exercised.

**Decision at HEAD:** **GO** for an install-free manual guide and bounded interaction audit. **NO-GO** for runtime code now: native handoffs cover operator inspection and separate approval; a Lem-specific gap is unmeasured and a compatible provider-free client binding is unproven. An evidence-backed reuse or NO-GO closes the plan. A Common Lisp prototype needs both a measurable gap and an explicit, separate user GO.

## Original Request

Plan ID: v6-07-lem-ui-integration
Plan Title: Optional Lem CLI/MCP Frontend Integration (Conditional)
Milestone: V6 — Optional User Interface
Dependencies: v6-01-stage-context-compiler; V3 CLI/MCP verified

## Goal

Provide a minimal optional Lem view for Lean Weave status/results/approvals only if current Lem CLI and existing editor MCP cannot already meet the need.

## Shared source-of-truth and planning rules

- Project: Lean Weave (`lean_weave`); CLI `wl`; Python entrypoint `lean_weave:main`.
- Before outlining implementation, inspect **actual current HEAD**, existing ADRs, `.ai-factory/RULES.md`, completed V3 plans, relevant V1/V2/V3 code and tests. Do not infer implementation status from this roadmap.
- Preserve ADR-002's minimal deterministic Python orchestrator and the deferred `v3-01-langgraph-orchestrator` unless an independently approved ADR changes them.
- Reuse `FeatureService`, `FeatureSession`, `FeatureState`, `StateStore`, provider abstractions, V2 index/retrieval/packer/cache, worktree isolation, trusted approvals and existing token telemetry. Avoid second sources of truth.
- V1 remains available as default/fallback; V2 and new execution adapters are opt-in unless separately approved. Do not weaken dependency/anchor retrieval gates or claim token savings from local token estimates.
- Personal Linux/open-source-only project: **internal engineering evidence** is sufficient for development and optional internal readiness; external evaluator/custodian, signed independent blind release certification and publishing are not prerequisites. Preserve existing formal V2 release tooling unchanged and do not mislabel internal tests as independent.
- No hard-coded MCP/ACP/OMP/Herdr class names or API fields without inspecting the installed/pinned version. Agents, IDEs, subprocesses and other tools remain optional integrations.
- Treat a complete audited NO-GO or already-covered requirement as acceptable plan completion. Do not implement a redundant worker, session manager, LLM agent, vector DB, knowledge graph or optimizer just because a plan mentions it.
- Ensure all code and test changes are small, reversible and have an explicit failure behavior. No paid provider calls, package installation, destructive actions or modifications to user configuration without express approval.
- Prompts and generated artifacts must be in English. Planning is not implementation. Avoid inserting AI Factory's internal plan marker verbatim into Original Request (prevents duplicate-marker integrity errors).

### Single Ownership and Measurable Value

Every workflow and optimization capability must have one authoritative owner.

Before proposing new implementation, identify existing equivalent functionality in Lean Weave, V5 verified knowledge, external coding agents, and workflow tools.

Prefer reusing existing execution infrastructure over introducing new state machines, schedulers, stores, or agent loops.

A new mechanism is justified only when it addresses a demonstrated gap, preserves correctness and mandatory verification, and has a measurable benefit relative to its total implementation, runtime, and maintenance cost.

No change, reuse of existing functionality, or a documented NO-GO is a valid successful outcome.

Do not weaken acceptance criteria, remove required verification, or count shorter prompts as evidence of lower total task cost.

## Required work

1. Audit installed Lem ncurses/webview, CLI support and MCP server functionality with pinned versions; no global runtime dependency.
2. Initially document Lem inside Herdr with OMP neighboring panes and `wl` commands; no editor plugin by default.
3. If a measured interaction gap remains, prototype Common Lisp extension calling trusted local `wl` API for status, diff and approval presentation, not a second workflow engine.
4. Limit source exposure and disallow implicit approvals, arbitrary agent shell and cross-worktree path access.
5. Handle editor restart, stale feature selection and missing Herdr/OMP gracefully.

## Verification and acceptance

- Manual install-free workflow preferred; conditional extension only with user-approved Go decision; no dependency in core and no paid calls.

## Decision gate

Optional and user-interface-only. A no-code setup guide may be the correct outcome.

## Out of scope

No LangGraph adoption, independent release certification, duplicate coding agent, speculative hosted services, or mandatory proprietary dependency.

## Ultra planning output requirements

1. Begin with a capability inventory and overlap map grounded in source paths and accepted ADRs.
2. Explicitly mark implemented/reused/missing/conditional/out-of-scope capabilities and make a GO/NO-GO call before adding runtime code.
3. Use **`/aif-plan ultra`** conventions from the installed AI Factory. Generate `index.md` and focused `phase-NN-*.md` files, with stable plan ID and one canonical ultra-mode marker only where AI Factory itself requires it.
4. Each phase must specify exact touched paths when established by inspection, API contracts, dependency prerequisites, bounded offline tests, rollback steps, success/failure criteria and estimated token/cost overhead.
5. Preserve the original requested plan text as a single Original Request section without duplicating ultra header markers or checkpoint task lists.
6. If a previously generated plan with the same ID already exists, STOP and report its path/status; ask to reconcile it via approved refinement rather than overwriting or creating two active versions.
7. Do not create a branch, implement code, commit or change governance documents as part of planning without explicit repository policy.
8. Explicitly distinguish plan-implementation verification from real benchmark evidence and external-release certification.

## Settings

- Testing: yes
- Logging: verbose
- Docs: yes
- Branch/worktree creation: no for this plan
- Verification: normal; separate internal evidence layers below

## Roadmap Linkage

Milestone: "V6 — Optional User Interface"\
Rationale: User-specified plan-local label; `.ai-factory/ROADMAP.md` has a distinct V6 Context Optimization milestone and no matching UI row. No automatic completion or roadmap edit.

## Requirements Reconciliation

Authority: accepted ADRs and `.ai-factory/RULES.md` set architectural boundaries; the Original Request controls this plan's scope and gates. Committed HEAD source/tests establish implementation status; predecessor receipts establish only the named tested revisions. The roadmap supplies direction.

| Decision / supported combination | Source and reconciliation | Verification evidence |
|---|---|---|
| Owner terminal + known feature in owning checkout → current human status/result; no persisted UI selection, no bookkeeping or approval from a read. | `cli/commands/feature.py`; ADR-004. CLI output is operator-only, unlike bounded MCP projections. | `tests/cli/test_feature.py`, CLI/service parity; checked-in `single_file_feature` reviewed fixture. |
| Compatible direct editor MCP + canonical host scope + known ID → bounded status/result/diff/approval snapshot; business `failed`/`review_pending` render as states, no mutation. An empty changed-path list can represent `filtered`, `archived` or `unavailable`. | ADR-005 §§1–8; `integration/{service,contracts}.py`; `adapters/mcp/tools.py`. No client-supplied root or authority. | `tests/adapters/mcp/test_tools.py`, `test_stdio.py` and `tests/integration/test_inspection.py`; check availability and truncation independently. |
| Missing/foreign/invalid ID, dropped/restarted view, absent Herdr/OMP/Lem/SDK, or incompatible client → clear any stale projection, explicit reselection or native terminal fallback. No automatic restore or resume. | ADR-004/005; `WorkspaceScope` and fixed errors; Original Request work 5. Absent proof is never a passed optional lane. | Foreign scope vs missing result; break/reopen/read fixture; manually omit each optional tool in the guide. |
| Human considers adjacent approval hint → single-use decision stays with fresh independent operator TTY and trusted operator config, even without the optional MCP SDK; expiry, decline, non-TTY or stale binding cannot approve; uncertain outcome requires status re-read. | `cli/commands/mcp.py::approve`, `adapters/mcp/approval.py`, `integration/service.py`, `docs/mcp.md`. ADR-005 approval rules apply when the editor can render a hint. | `tests/test_cli_mcp.py` import-boundary help test and `tests/adapters/mcp/test_approval.py` runtime PTY tests; separate Lem rendering evaluation if supported. |
| Timed-out or superseded read → discard stale presentation; no second request on an unsettled read slot or inferred workflow cancellation. | `docs/mcp.md` execution and limits; UI wait is not a server deadline. | Existing stdio timeout/cancellation tests; any prototype must additionally prove late-settlement/reselection and verified read-only reconnect. |
| V1 default or explicit V2/dependency coverage → existing policy, retrieval proof, ledger, worktree and deterministic verification remain authoritative. | ADR-002/004/005; V6-01 disposition; `config/models.py`, `workflow/context_lifecycle.py`. No context compiler consumer or optimization here. | Matched CLI/service parity, V6 stage context and dependency coverage regressions. |
| Demonstrated unmet gap + verified pinned client + explicit user GO → conditional presentation-only prototype; covered, incompatible or unproven → guide/reuse or audited NO-GO. | Original Request's decision gate and ADR-005's fixed surface. The current Lem server and missing compatible client evidence block the runtime lane. | Phase 2 matched interaction trials, then Phase 3 predeclared value and failure gates. |

## Architecture and Decisions

- Predecessors inspected: [V3-01](../v3-01-langgraph-orchestrator/index.md) deferred; [V3-02](../v3-02-integration-api/index.md), [V3-03](../v3-03-mcp-server/index.md), [V3-04](../v3-04-opencode-integration/index.md), [V3-05](../v3-05-pycharm-integration/index.md), [V3-06](../v3-06-client-security/index.md) and [V3-07](../v3-07-e2e-validation/index.md) have recorded task closure. V3-05 closed with live Air unverified; [V3 readiness](../../../docs/v3-readiness.md) is `UNKNOWN` overall for that reason. The prerequisite here is the verified CLI/MCP capability, not a claim that all clients passed. V6-01 satisfies the audit prerequisite without activating the compiler. V6-06 is not a predecessor.
- Keep the UI outside the core. Trusted human terminal → native `wl`; compatible existing editor client → read-only `wl mcp serve` → public `FeatureService` → existing `FeatureSession`. The independent operator terminal performs any desired review with `wl mcp approve`. The diff view is scoped metadata and cannot open a file or retrieve raw source. No automated action is reachable through the view.
- Local installs, Herdr/OMP panes and SDK are optional. No agent transcripts, pane IDs, runtime-vendor state or model output enter workflow state or become approval proof. The guide does not change user settings.

## Blocking Open Questions (Runtime Only)

- Does repeated manual use reveal an owner-confirmed gap after trying the best existing provider-free route? No Lem/Herdr UI timings exist yet.
- Is there a proven installed, open-source Lem client API for the pinned local stdio protocol with bounded delivery and lifecycle? No such client was found at planning time. Before any code, refine this bundle with the inspected Lisp entrypoints, exact invocation and tested tuple, then obtain explicit user GO. No blocker to the manual guide.

## Phase Index

1. [Phase 1: Capability audit and authority baseline](phase-01-capability-audit.md) — Task 1
2. [Phase 2: Manual workflow and interaction baseline](phase-02-manual-workflow.md) — Tasks 2–3
3. [Phase 3: Runtime decision and gated prototype](phase-03-runtime-decision.md) — Task 4

## Cross-Phase Dependencies

- Task 2 requires Task 1's confirmed tool/authority boundaries; Task 3 requires Tasks 1–2 to measure the documented routes.
- Task 4 requires Tasks 1–3 for the decision. Its runtime branch additionally requires pinned capability evidence, approved refinement and explicit user GO. The task may complete without code.

## Tasks

### Phase 1: Capability audit and authority baseline
- [x] Task 1: Bind the installed capability inventory ([details](phase-01-capability-audit.md#task-1-bind-the-installed-capability-inventory))

### Phase 2: Manual workflow and interaction baseline
- [x] Task 2: Document the install-free workflow ([details](phase-02-manual-workflow.md#task-2-document-the-install-free-workflow)) (depends on 1)
- [x] Task 3: Measure the existing interaction routes ([details](phase-02-manual-workflow.md#task-3-measure-the-existing-interaction-routes)) (depends on 1, 2)

### Phase 3: Runtime decision and gated prototype
- [x] Task 4: Decide whether to prototype a Lem view ([details](phase-03-runtime-decision.md#task-4-decide-whether-to-prototype-a-lem-view)) (depends on 1, 2, 3; runtime blocked)

## Verification and Evidence

- **Plan/implementation verification:** Validate bundle links/marker and trace every required behavior; execution later runs the listed offline contracts, packaged fixtures and guide walkthrough. Initial audit passed 85 focused V3/CLI cases and 63 stage-context, dependency-coverage and verified-knowledge cases. Refinement passed 32 targeted CLI, projection, fixture and wire tests; one absent-SDK case was skipped in the SDK-installed environment. The offline seed procedure independently reached pending review and verified success. These results are internal baseline evidence; the Lem UI and operator timing remain unmeasured.
- **Actual interaction evidence:** Collect measured local human actions/time on named builds in Phase 2. A single available route can establish observed capabilities and costs but cannot establish comparative convenience. In Phase 3 compare common steps and restored output for a functional gap; compare complete routes for convenience. Scripted sends, context estimates, and transport bytes are different from actual model tokens, whole-task cost or provider spend. No workflow token savings are asserted.
- **External release certification:** Not required or performed. Existing formal V2 release tooling, blind evidence and release gates are untouched; no independent or publishing claim.

## Execution Evidence for Task 3–4 Closure (2026-12-13)

**Environment identity:** HEAD `d5571cab29c9d5dde1fac537c49af67a4d85bc2e`; Linux; Python
`3.12.14`; Lean Weave `0.1.0`; MCP SDK `2.3.0`. Lem
`2.3.0-18e91fe80` (SHA-256 `5395f04b…8044`), Herdr `0.9.5`
(`14d9e8bc…929d`) and OMP `19.4.9` (`c75620e4…c156`) match the Task 1
receipt. The Lem ncurses renderer was later started and exited with status 0 in an
isolated throwaway home under a PTY with network isolation (follow-up probe); no
Lean Weave view, client negotiation, Herdr session or OMP session was exercised.
The pinned Lem MCP extension remains an inbound HTTP `/mcp` server on protocol
`2024-11-05`; no compatible provider-free Lem **client** exists for Lean Weave's
local stdio `2026-07-28` surface.

**Prepared state and observed reads:** the packaged `single_file_feature` case was
seeded under a private temporary root with offline scripted transport; the
review-only seed reached `reason=review_pending`. From the owning checkout,
`wl status FEATURE` and `wl result FEATURE` returned bounded views with
`changes=` / `modified=` relative-path metadata; operator-only fields
(`approve=`, `plan_digest=`, `worktree=`) stayed on the terminal. A missing ID
and a foreign sibling checkout both produced the same fixed `routing_missing`
refusal, and the post-read status was still `review_pending`. No live provider
call, approval decision, dependency, or state change occurred.

**Human trial disposition — NOT APPLICABLE (owner decision, 2026-12-13):** no Lem
extension or runtime prototype exists; Task 2 delivered an install-free guide
only. Existing CLI/MCP surfaces already provide status, result, relative diff
metadata, an approval hint, and a separate foreground-TTY approval path. Per the
owner direction, no paired human timing study is created solely to satisfy the
conditional trial requirement, and no automated test is substituted for human
measurement.

**Limitations:** no measured human elapsed time, action counts, failure counts or
operator preference; no live Lean Weave view, editor MCP client negotiation,
Herdr session, OMP session or webview run. The ncurses probe covers renderer
startup/exit only. This is internal capability evidence only, with no
token-savings or release claim.

**Task 4 disposition — AUDITED NO-GO:** no user-visible gap is demonstrated, a
verified compatible provider-free client is unavailable, and the owner elected
not to prototype. Runtime remains blocked; no `examples/lem/*` files, dependency,
transport, grant or state change were added.

**Verification disposition (2026-12-13):** the remaining warnings are the unrun
webview and editor-client lanes, the plan-local roadmap label, and the
owner-approved NOT APPLICABLE human trial. They are accepted limitations rather
than defects; none blocks commit and no further code or evidence action is
justified by this plan.



- An install-free guide documents the verified route, explicit human approval and missing-tool/restart fallbacks.
- A verified interaction baseline (or named evidence limitation) and audited disposition are recorded. A no-code outcome is sufficient; any retained implementation meets the explicit approval and measured-value gates.
- No extra core dependency, approval or worktree bypass, source exposure, duplicate state, paid calls or weakened workflow verification.
