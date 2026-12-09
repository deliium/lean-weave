<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Cross-Client Authorization and Lifecycle Hardening

Plan ID: `v3-06-client-security`  
Mode: ultra  
Branch: `main` (existing branch)  
Created: 2026-12-09  
Dependencies: `v3-02`; `v3-03`; `v3-04`; `v3-05`

## Original Request

Plan ID: v3-06-client-security
Plan Title: Cross-Client Authorization and Lifecycle Hardening
Milestone: V3 — Client Integration
Dependencies: v3-02; v3-03; v3-04; v3-05

Goal:
Close actual cross-client trust-boundary gaps without rebuilding existing security primitives.

Shared constraints and source-of-truth rules:
Project: Lean Weave (`lean_weave`), public CLI `wl`, Python entrypoint `lean_weave:main`.
Architecture authority: `RULES.md` and approved ADRs; ADR-002 keeps the minimal deterministic Python WorkflowOrchestrator. The existing `v3-01-langgraph-orchestrator` is DEFERRED and must not be regenerated, overwritten, or silently adopted. Preserve V1/V2 tool approvals, worktree isolation, FeatureState/StateStore, budgets, verification and source provenance. Preserve V1 as fallback until V2 release gates are passed. Linux and open-source-compatible runtime only.
Development discipline: inspect the actual repository, accepted ADRs, completed work, tests, and all plans touching this area BEFORE specifying new code. The roadmap is a hypothesis, not proof that a component is missing. Reuse code and external integrations; document existing coverage and avoid duplicate infrastructure. Where a requirement is already satisfied, mark it as verified and do not implement a second copy. Never weaken release/holdout criteria or claim token savings without paired evidence. No speculative LangGraph, multiagent, vector DB, or hosted service dependencies.

Required work:
1. Write a concise threat model for untrusted LLM tool calls, repository content, MCP inputs, client disconnects and local process ownership.
2. Audit feature/worktree access, path containment, symlink escapes, approval replay, duplicate mutation and client identity ambiguity.
3. Clarify which interactions are human-approved, model-requested, read-only or mutating; default to fail-closed on unprovable consent.
4. Validate scoped authorization, bounded logs/diffs, secret redaction, cancellation-request vs cancellation-completed and error semantics.
5. Add only missing policy checks in existing approval/FeatureService layers; do not invent a remote multiuser identity system.

Verification and acceptance:
Adversarial offline tests for cross-repo access, prompt injection, stale approval, symlinks, competing mutations and secret leakage.
Each phase must include reproducible offline tests, safety and regression checks, and concrete success/failure criteria. Measure required-context coverage and complete-workflow token use when relevant. Never infer independent release status from unit tests.

Out of scope:
No OAuth server, durable queue, hosted access control, or new policy framework.

Ultra planning output requirements:
- Inspect current source/ADRs/plans first; provide a capability and duplication map.
- Generate `index.md` plus focused `phase-NN-*.md` files using the installed AI Factory conventions.
- For each phase specify exact file changes, interfaces, dependencies, checks, risk, rollback, and measurable acceptance criteria.
- Prefer small independently testable phases; no branches or unrelated work unless existing project policy explicitly requires them.
- If source already satisfies a requirement, verify and mark it complete instead of rebuilding it.
- Keep all plan prompts and generated artifacts in English; preserve the exact plan ID `v3-06-client-security`.
- Do NOT implement the plan as part of planning.

## Settings

- Testing: yes — offline with scripted providers and disposable Git fixtures.
- Logging: verbose — bounded metadata and fixed outcomes only.
- Docs: yes — update shared client/operator guidance at the docs checkpoint.

## Roadmap Linkage

Milestone: "V3 - Client Integration"

Rationale: Hardens the shared boundary used by the delivered service, optional local MCP adapter, and client integrations; does not close the milestone or certify Air.

## Threat Model

Protected assets are checkout and worktree identity, operator configuration and consent, review material, checkpoints and effects, budgets, and bounded client projections. Trusted actors are the local operator and explicitly trusted host launching the installed CLI or constructing `WorkspaceScope`. The OS account and trusted directories/terminal are the process boundary. Different MCP sessions under that authority are not distinct security principals.

| Untrusted input or event | Risk | Control and residual limit |
|---|---|---|
| LLM tool calls and repository content | Model requests a write, check, scope widening or review approval; repository prose attempts to override verification. | Fixed model tool registry, active-task approval intersection, and deterministic required verification. Treat repository text and output metadata as data. Prompt delimiters do not guarantee model obedience; permissions are enforced independently. |
| MCP request input | Client supplies guessed feature ID, unexpected fields, oversized arguments, duplicate starts or stale approval data. | Strict DTOs, checkout binding, fixed grants, bounded metadata, scoped evidence at use, one keyed admission and one use of the existing review gate. |
| Client disconnect or owner loss | Lost response is mistaken for no effect, cancel or completion; retry repeats side effects. | Existing checkpoint/effect markers and leases, exact-key recovery, explicit cancel intent, no automatic restart of ambiguous work. No durable job or guaranteed continuation after process loss. |
| Local process or path ownership | A path aliases another checkout, config, worktree, or state location; a tool/UI poses as a human. | Canonical host-issued scope, checked routing and state admission, managed parent and approval path checks, foreground TTY consent and existing durable review gate. An operator-controlled terminal is not authentication against same-UID software that can control that terminal or the process. Use trusted client configuration and executable paths. |

## Requirements Reconciliation

Authority: `.ai-factory/RULES.md` and accepted ADRs govern architecture. ADR-005 refines ADR-001's MVP-only transport exclusion; ADR-002 is unchanged. The v1-05–08 and v3-02–05 contracts and primary source govern existing behavior. The roadmap and older plan status blocks describe scope/history, not proof. V2 rollout and release decisions remain governed by the existing v2-06, v2-09–11 evidence and release protocol.

| Supported interaction | Input, state and effects | Sources and check |
|---|---|---|
| **A. Read-only:** capabilities, status, result, path-only diff, MCP approval status | Requires appropriate read grant; scope derives only from the host. Wrong- or sibling-checkout feature is indistinguishable from missing. No checkpoint write, provider dispatch or raw diagnostic; archive is bounded read-only. | ADR-005 §§6–7; `FeatureService` and `test_scope.py`, `test_inspection.py`; Tasks 1, 4. |
| **B. Model-requested, mutating:** MCP review start, resume or cancel | Default launch is inspection only. Explicit host grant permits the requested verb; review start creates a keyed admission, not approval. Exact key replay uses the existing digest without reopening config; new dispatch checks the description for known credentials. Pre-admission busy differs from failure after possible admission, including failed response projection. Resume can continue previously authorized work but cannot approve a pending gate. | ADR-005 §7; v3-02 phase 02; `test_start.py`, `test_tools.py`; Tasks 1–4. |
| **C. Human-approved, mutating:** terminal decision or trusted Python host approval | Challenge is privileged read. Exact human confirmation and matching live token/digest/binding permit one durable acceptance before implementation. A valid gate published just before the pause remains eligible. Stale decisions or a checked cancel intent refuse; ambiguous marker/effect state requires inspection. Decline leaves the gate pending; a separate authorized cancel can settle it. | ADR-005 §7; v3-02 phase 03, v3-03 phase 03; `test_control.py`, `test_scope.py`, `test_approval.py`; Tasks 3–4. |
| **D. Trusted host auto start / legacy CLI** | The Python auto grant and explicit local CLI authority remain available. Model-generated workflow actions remain subject to the caller's existing frozen `ToolApproval`, task scope and verified execution backend. No MCP auto start or feature approval verb. | ADR-004, ADR-005 §§7–8; v1-05–08 and `test_feature_isolation_e2e.py`; Tasks 1, 3. |
| **E. Active or idle cancel versus transport loss** | Explicit cancel grant records intent for an active run; an idle safe feature can terminalize under lease. Terminal result, pending intent, uncertain effect and transport failure are distinct. No cancel marker on disconnect alone; no replay of uncertain effects. | `docs/integration-api.md` Resume and cancel; `test_timeouts.py`, `test_stdio.py`; Tasks 3, 5. |
| **F. V1/V2 paired parity** | V1 default/fallback and V2 opted-in paths retain selection, provenance and limits. Use checked-in `multi_file_feature` / `verify_then_repair` fixtures, the actual parity tests and shipped client config examples. Report fixture coverage and complete-workflow accounting separately from live claims. | ADR-005 §8; v2-06/v2-09, v3-04/v3-05 evidence; `test_parity.py`; Task 5. |

## Capability and Duplication Map

Source audit against `089769c`: inspected ADR-001–005, v1-04–08 implementation plans, relevant V2 context/release plans, v3-01's deferred record, and the v3-02–05 plan bundles, primary source and tests. Findings below distinguish retained capabilities from changes needed at their current boundaries.

| Capability | Verified baseline and evidence | v3-06 delta |
|---|---|---|
| Scoped access, containment and symlinks | `FeatureService._validate_scope`/`_revalidate_scope`, `WorktreeManager.lookup_scoped`, and `JsonCheckpointStore.load_checkpoint_scoped`; baseline symlink/sibling/archive cases in `test_scope.py`, `test_workspace.py` and `test_manager.py`. | Carry scope through existing session handoff and validate live READY identity and keyed target at use. Check external config on the same approved file handle. No new containment layer. |
| Keyed admission / duplicate writes | Existing routing digest, allocation/feature leases and effect markers; exact repeat and uncertain recovery pass their focused cases. | Fix the observed classification of pre-admission allocation contention; retain admission and execution design. |
| Human authority and replay | Strict gate binds digest, token, policy, worktree and baseline; verification covers stale digest, single consumption, persistence failure, and fresh foreground confirmation. | Close terminal challenge and pre-orchestrator cancel/strict-decision gaps. No second challenge or consent flow. |
| Model/tool/verification boundary | Stage-separated untrusted sources, narrow `ToolApproval`, frozen approved checks and backend requirements (`test_tools.py`, `test_feature_isolation_e2e.py`). | Cross-layer regression only. No change to model prompts, context selection or checks. |
| Bounded metadata and secrets | Capped typed result/diff, redacted logs, review presentation bounds, bounded stdio; `test_inspection.py`, `test_logging_setup.py`, `test_stdio.py`. | Close unrepresentable/noncanonical path, unsafe public-field, config logging and review-decision representation gaps. Keep only bounded metadata. |
| Cancellation, disconnect and process ownership | Active/idle distinction, malformed-marker refusal, no marker from MCP EOF/protocol cancellation, keyed reconnect and hard-kill cases already covered. OpenCode demonstrated with scripted provider; Air only offline protocol evidence. | Retain existing controls; unify client guidance. Same-checkout grants are not per-feature or remote identity. |

### Planning-Time Validation

Ran `env -u DEEPSEEK_API_KEY uv run --offline --locked --extra mcp pytest -q tests/integration tests/adapters/mcp tests/executor tests/worktree tests/cli/test_feature_isolation_e2e.py tests/workflow/test_tools.py tests/workflow/test_session.py tests/test_dependency_policy.py` against the inspected baseline. One failure: `test_competing_starts_launch_at_most_one_workflow` reported an unexpected outcome; the logs showed lease busy followed by `operation_uncertain`. Five opt-in client cases skipped. The test failure demonstrates an error-classification defect, not duplicate execution; Task 2 includes a deterministic classification check. No live/provider or release validation was run.

## Architecture and Decisions

- Minimal `WorkflowOrchestrator`, existing checkpoints, holdout/acceptance criteria, approval, budgets, verification, provider, routing schemas and V1 fallback/V2 opt-in remain authoritative. `v3-01-langgraph-orchestrator` remains deferred.
- Shared checks live in `FeatureService` and existing session, approval, routing and `scoped_fs` helpers. The optional local MCP adapter inherits those checks. Public credential screening uses default and explicitly host-selected environment names independently of logging configuration. No service, identity store, durable queue or new dependency.
- Transport-only defense-in-depth observations (independent runtime response DTO enforcement and unusual stderr descriptor aliasing) are outside the approval/service patch scope. This plan retains the current real DTO and clean split-descriptor regression tests; it makes no new transport hardening claim.

## Phase Index

1. [Phase 1: Scope at mutation and start contention](phase-01-scoped-mutations.md) — Tasks 1–2
2. [Phase 2: Strict review and cancellation](phase-02-review-and-cancel.md) — Task 3
3. [Phase 3: Bounded public metadata and credential redaction](phase-03-public-projections.md) — Task 4
4. [Phase 4: Client acceptance and operator contract](phase-04-client-acceptance.md) — Task 5

## Cross-Phase Dependencies

- Task 3 depends on Task 1's scoped session and lease handoff. Tasks 2 and 4 introduce no separate state and can be verified independently.
- Task 5 depends on Tasks 1–4 to validate the final public outcomes and document them together.

## Tasks

### Phase 1: Scope at mutation and start contention
- [x] Task 1: Preserve scope at the mutation boundary ([details](phase-01-scoped-mutations.md#task-1-preserve-scope-at-the-mutation-boundary))
- [x] Task 2: Correct keyed start contention errors ([details](phase-01-scoped-mutations.md#task-2-correct-keyed-start-contention-errors))

### Phase 2: Strict review and cancellation
- [x] Task 3: Refuse stale review without changing cancellation ([details](phase-02-review-and-cancel.md#task-3-refuse-stale-review-without-changing-cancellation)) (depends on 1)

### Phase 3: Bounded public metadata and credential redaction
- [x] Task 4: Withhold unsafe public metadata ([details](phase-03-public-projections.md#task-4-withhold-unsafe-public-metadata))

### Phase 4: Client acceptance and operator contract
- [x] Task 5: Verify client parity and document authority ([details](phase-04-client-acceptance.md#task-5-verify-client-parity-and-document-authority)) (depends on 1, 2, 3, 4)

## Commit Plan

- **Commit 1** (after tasks 1–5): `fix(integration): harden local feature authorization and lifecycle`

## Definition of Done

- Required offline checks pass, with zero unauthorized or duplicate effects and no canary leaks; actual scoped refusals and business statuses match the documented matrix.
- Same checked-in fixtures preserve required source delivery and whole-workflow accounting in comparable direct/MCP arms. No default context change, token savings claim, or release/holdout decision follows from these results.
- Remaining Air live evidence, same-user trust limits, and optional client test limits are explicit. Only the existing service, approval and execution boundaries make authority decisions.
