<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Thin AI Factory Workflow Artifact Adapter

Plan ID: `v6-04-ai-factory-adapter`
Mode: ultra
Branch: `main` (existing; explicit artifact path)
Created: 2026-12-12
Status: **Audit complete — NO-GO; no runtime adapter retained.** Offline contract, consumer-boundary and value evidence are recorded below at the inspected HEAD.
Inspected HEAD: `62d16a057d2e813a8362fcc0321cb69984496eda`; tree `cf59913eb39b33bab08a98d1edc347f20b38f8be`.
Dependencies: [v6-01-stage-context-compiler](../v6-01-stage-context-compiler/index.md) (unwired explicit context compiler; native retention NO-GO) and [v6-02-artifact-memory](../v6-02-artifact-memory/index.md) (native recovery reused, admission hardened; new memory NO-GO).

## Capability Inventory and Overlap

Paths under `src/lean_weave/` below identify existing owners; completion was checked against HEAD, not inferred from roadmap status.

| Capability | Disposition | Ownership, source and overlap |
|---|---|---|
| Plan/Improve/Implement/Verify sequence, plan resolution, task progress | **Implemented / reuse** | AI Factory owns methodology and artifacts. `.opencode/skills/aif-{plan,improve,implement,verify}/SKILL.md` and `aif-plan/references/ULTRA-FORMAT.md` specify explicit paths, stable `Task N` numbers, checklist continuation, preservation, and phase order. Native host invocation plus direct inspection is the first baseline. |
| Native quality-gate output | **Implemented format / reuse; missing trusted delivery** | AI Factory 2.19.0 `aif-verify/references/GATE-RESULT-CONTRACT.md` specifies the final fenced JSON result. No run-/plan-/revision-binding field, persisted native gate receipt in the inspected artifacts, or supported executable gate consumer was found. `ai-factory audit-artifacts --json` audits metadata/traceability, not this gate or ultra task integrity. |
| Stage instructions and context order | **Implemented / reuse** | `workflow/instructions.py::load_instructions`, `workflow/context_lifecycle.py::WorkflowContextAdapter`, `app.py::create_orchestrator` and `context/stage_package.py::compile_stage_package` already cover bounded instructions, native V2 opt-in and explicit profiles. Reuse `code_index/`, `repository_map/`, `context/{retriever,packer,dependency_coverage}.py` and `context_cache/` through existing owner paths; no new packages or activation. ADR-002/004 and V6-01 bind this boundary. |
| Execution, continuation, isolation and gates | **Implemented / reuse** | `workflow/session.py::FeatureSession`, `workflow/orchestrator.py::MinimalWorkflowOrchestrator`, `schemas/models.py::{FeatureState,VerificationResult}`, `contracts/state_store.py::StateStore`, `workflow/state.py::JsonCheckpointStore`, `worktree/manager.py::WorktreeManager`, `executor/approval.py::ToolApproval` and `verify/` own these functions under ADR-001/002/004. Provider abstractions and existing budget, journal and stats code own all Lean Weave sends/accounting (ADR-003). AI Factory checkboxes are progress, not effects, and a valid JSON fence is not Lean Weave verification. |
| External clients and workflow tools | **Implemented / reuse; external execution conditional** | `integration/service.py::FeatureService` and `adapters/mcp/` provide optional V3 control over the native workflow under ADR-005. `docs/opencode.md` documents a supported external host; it does not run AI Factory tasks on Lean Weave's behalf. AI Factory skills can run directly in the host; its separate `aif-loop` is a producer/evaluator workflow, not a read-only handoff. `docs/v4-execution-contracts.md` documents conceptual seams and managed OMP/Herdr/ACP NO-GO constraints. The [V6-03 lifecycle audit](../v6-03-session-lifecycle/index.md#execution-evidence) separately found no eligible attributable OMP task receipts; existing hooks do not grant authority to an external engine. |
| Verified knowledge | **Implemented / reuse for its existing domain** | `knowledge/projection.py::require_current` and `knowledge/extraction.py::extract_evidence` verify bounded Python-source facts. Their source-reproof principle applies; plan Markdown, gate statements, and task lifecycle are outside their domain. No importer, observation store, graph or knowledge authority is added. |
| Unified read-only projection for a named external executor | **Missing / conditional** | `workflow/planning.py::parse_plan_response` parses Lean Weave model JSON, not AI Factory artifacts. No versioned, executable cross-format projector or named consumer requiring it was found at HEAD. Lack of an API alone does not justify a product adapter. A fake external plug-in is useful only for offline boundary verification. |
| LangGraph, nested slash-command execution, new state/store/worker, mandatory SDK, hosted transport and external certification | **Out of scope** | ADR-002, [deferred v3-01](../v3-01-langgraph-orchestrator/index.md), `.ai-factory/RULES.md` and ADR-005. No second authority, agent loop, scheduler, ledger, optimizer, or state schema. |

**Decision at planning:** GO for bounded offline verification of the artifact contract, reuse and value; **NO-GO for runtime code now**. Native workflow handling is **ALREADY COVERED** by its two owners; a structured interop gap exists, but a real need and a trusted way to consume a native gate have not been demonstrated. If findings support a narrower adapter, request separate owner approval using the frozen comparison in Phase 3. No audit task authorizes product code.

## Original Request

Plan ID: v6-04-ai-factory-adapter
Plan Title: Thin AI Factory Workflow Artifact Adapter
Milestone: V6 — Workflow Context Optimization
Dependencies: v6-01-stage-context-compiler; v6-02-artifact-memory

## Goal

Provide optional read-only parsing and task-stage mapping for AI Factory plans, improvements, implementations and verification artifacts without coupling Lean Weave core to AI Factory.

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

1. Inspect actual installed AI Factory ultra conventions, original request marker handling, task checklists, artifact paths and verification output; do not guess from stale prompts.
2. Create optional adapter for prompt order, plan artifact resolution, stable task IDs, completed/remaining work and gate result parsing.
3. Keep stage transition decisions deterministic and worktree authority in Lean Weave; do not execute slash commands via LLM orchestration inside Lean Weave.
4. Support an external executor plug-in and fail closed for ambiguous or malformed artifacts.
5. Never rewrite Original Request text or duplicate AI Factory ultra markers.

6. Document ownership: AI Factory owns methodology, plans and its native gate semantics; Lean Weave owns context packages, resource policy and its own workflow state. Do not reinterpret an agent's self-reported completion as a verified AI Factory gate.
7. Prove the adapter adds value over direct artifact parsing or a supported existing integration; otherwise record ALREADY COVERED/NO-GO.

## Verification and acceptance

- Fixture tests for full/ultra structures, duplicate markers, task continuation, malformed gate results, cross-plan IDs and clean NO-GO when AI Factory absent.

## Decision gate

Implementation is justified by verified missing functionality; prefer a documented NO-GO when existing tools already satisfy the requirement.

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
- Documentation checkpoint: record ownership and disposition in this audit bundle; public adapter documentation is conditional on separately approved runtime work.

## Roadmap Linkage

Milestone: "V6 - Workflow Context Optimization"
Rationale: This audit belongs to the requested V6 milestone; the link uses the existing roadmap's exact spelling and does not reopen or update the milestone.

## Requirements Reconciliation

Authority: Original Request defines the goal, exclusions and value gate. `.ai-factory/RULES.md` and accepted ADRs govern Lean Weave. The installed, checked-in AI Factory skill contracts own the native format and gate semantics. Committed source and tests establish what actually exists. Historical plan execution notes document earlier dispositions, not current test results.

| Supported combination | Source and decision | Evidence |
|---|---|---|
| Explicit full file or ultra directory/index; unambiguous matching plan | Native implement prefers ultra with a warning on a same-branch collision. The proposed reader requires explicit selection and never applies this precedence. Config paths never grant filesystem access. | Real full V1-07 and ultra V3-02 fixtures, separate native and reader collision/path/marker expectations (Task 1). |
| Mixed progress, cross-plan ID, withdrawal or changed snapshot | Native implement updates the ledger; improve preserves completed work on approved refinement. Tasks are scoped by checkout and plan, progress is advisory, current live snapshot required for a binding. | Mixed continuation, V6-01 withdrawn Task 3 and foreign/stale negatives (Tasks 1–2). |
| Verify output captured for a matching host invocation and unchanged checked inputs, or absent/unbound/malformed output | Verify selects the final native fence; syntax and provenance are separate. The trusted host must bind exact output bytes to the invocation and compare the checked inputs again before publication. No gate or command inferred from prose/checkmarks. | Native schema fixtures, swapped output, same-HEAD input drift, and foreign/truncated output; simulated host capture only (Tasks 1–2). |
| An external caller wants a stage or gate projection; need and authority are not demonstrated | Original Request + ADR-001/002/004/005; the caller chooses an advisory category, Lean Weave never loads or manages an executor. Native workflow/control and V2 anchor/dependency gates stay with their owners; V1 remains default/fallback. | No-effect fake caller, existing scoped controls/dependency tests, real consumer requirement (Tasks 2–3). |
| Direct workflow is enough, candidate unavailable, or measured benefit fails | Original Request decision/value rule; no forced implementation. V6-01 and V6-02 establish no inherited activation/savings claim. | Matched comparison only when eligible; no-change outcome is recorded with reasons (Task 3). |

## Architecture and Decisions

- **Direction:** an optional host-side reader, if ever approved, consumes explicit read-only inputs. Its result is advisory metadata. Artifact text never selects an executable stage, supplies approvals, grants paths, enters a provider prompt, starts a worktree, or replaces either owner's required gates. Lean Weave feature operations continue through the existing service/session/orchestrator; AI Factory operations continue through the existing skills and their owners.
- **Installed conventions:** `ai-factory --version` returned **2.19.0**; `.ai-factory.json` agrees. Installed and checked-in plan/improve/implement/verify skill entrypoints and the checked ultra and gate references match byte-for-byte. Config sets `.ai-factory/plans/`, slug IDs, and branch creation by default. The explicit ID and no-branch request govern this bundle; use `/aif-implement @.ai-factory/plans/v6-04-ai-factory-adapter/index.md` or explicit `@` for improvement. Verify's installed instructions ask which plan when discovery yields multiple candidates. No duplicate or same-stem variant was found.
- **Actual V3 dispositions examined:** V3-02 provides strict scoped service DTOs backed by `FeatureSession`; V3-03 adds optional stdio and separate human approval; V3-04 uses OpenCode as a client of the native flow; V3-05's real Air session is unverified; V3-06 hardens scopes and review; V3-07's published readiness is `UNKNOWN`. See each ID's `index.md` under `.ai-factory/plans/` and the corresponding `tests/integration/` and `tests/adapters/mcp/` suites. No finding authorizes an external execution engine.
- **Planning evidence:** the initial source review used `ecb5c20`. HEAD advanced during planning; the intervening benchmark attempt-projection change and V6-03 audit add no AI Factory parser, trusted receipt, or executor. The refreshed worktree-baseline lane passed **111 offline tests** (CLI/API parity, scoped control, context lifecycle, stage packages, V5 projection, dependency policy and benchmark results) in 19.62 s using the existing `.venv` and private scratch. This is not a clean-build proof. The installed Verify output specification and historical human execution summaries were inspected; a fresh native Verify output or provenance-bearing receipt was not obtained. Planned fixture and value tests are not reported as run.
- **Execution setup and resume:** from the repository root, create a private directory with `AUDIT_DIR=$(mktemp -d /tmp/opencode/v6-04-audit.XXXXXX) && export AUDIT_DIR` and use the existing `.venv`. Task 1 records the scratch directory locator, bound revision, and manifest digest in the index evidence. On resume, reuse only the verified directory and matching manifest; if missing, rebuild and reverify Task 1's inputs before running dependent evidence. Use only disposable fixtures. No installation, network/model calls, Git branches/worktrees, automation jobs, config changes, governance edits, or commits are part of this plan.

## Phase Index

1. [Phase 1: Establish the native artifact contract](phase-01-native-artifact-contract.md) — Task 1
2. [Phase 2: Test the external consumer boundary](phase-02-external-consumer-boundary.md) — Task 2
3. [Phase 3: Decide whether to retain an adapter](phase-03-value-and-disposition.md) — Task 3

## Cross-Phase Dependencies

- Task 2 uses Task 1's admitted format, fixture manifest and evidence rules; incompatible drift blocks candidate work and is recorded as evidence.
- Task 3 depends on Tasks 1 and 2 for the verified fixtures and ownership results. Freeze the comparison recipe before collecting results. If there is no eligible consumer or comparison, record that disposition without running a candidate benchmark.

## Tasks

### Phase 1: Establish the native artifact contract
- [x] Task 1: Verify native artifact and gate semantics ([details](phase-01-native-artifact-contract.md#task-1-verify-native-artifact-and-gate-semantics))

### Phase 2: Test the external consumer boundary
- [x] Task 2: Test advisory handoff without granting execution authority ([details](phase-02-external-consumer-boundary.md#task-2-test-advisory-handoff-without-granting-execution-authority)) (depends on 1)

### Phase 3: Decide whether to retain an adapter
- [x] Task 3: Apply the value gate and close the audit ([details](phase-03-value-and-disposition.md#task-3-apply-the-value-gate-and-close-the-audit)) (depends on 1, 2)

## Definition of Done

- Establish full/ultra path, integrity and continuation evidence using real and negative fixtures, including missing AI Factory and malformed/foreign gates. Preserve Original Request bytes and native progress/ownership.
- Verify that an advisory external consumer cannot gain workflow, approval, worktree, verification or provider authority. Record a real unmet need and actual gate provenance if available; a synthetic pass is insufficient.
- Close with a justified GO for a separately approved proposal, ALREADY COVERED, or NO-GO. Keep implementation verification, eligible local comparison results and out-of-scope external certification distinct. No formal V2 release tooling change or provider-savings claim.

## Audit Execution Evidence

### Phase 1 — Native artifact contract (2026-12-12)

- Execution identity: HEAD `62d16a057d2e813a8362fcc0321cb69984496eda`, tree `cf59913eb39b33bab08a98d1edc347f20b38f8be` (matches the planning binding). `ai-factory --version` = `2.19.0`; `.ai-factory.json` agrees.
- Scratch locator: `/tmp/opencode/v6-04-audit.728omk` (disposable). Manifest: `fixture-manifest.json`, SHA-256 `5f575c20079cebfcdbf162c91b297865086cd7d4fcfefef64900c3e66ff000b5`; fixture-root digest `82075939de052ba38b1065ff65649c7c3849e48c261e0ebfb3e45f124dbf6838`.
- Scratch reconstruction (evidence is intentionally external): stage the fixture sources with `git show 62d16a057d2e813a8362fcc0321cb69984496eda:<path>` into `fixtures/full/v1-07/`, `fixtures/ultra/v3-02/` and `fixtures/ultra/v6-01/`, regenerate the manifest over the same 11 relative paths, then rerun the lane commands below. Driver digests for a recovered copy: `artifact_reader.py` `8afb7daa24bbe19603d74ea73b86739933e70180445866946b8f2c8d15d76c6a`; `build_fixture_manifest.py` `95950f65d7c749e13ea33733b56ba99eebe338c68111c1a400ae7a1f3720b9fb`; `test_artifact_contract.py` `93c3b6881bc4f15b41b3346bd1ac340f0fc71d66919079007e213676dc5d924a`; `consumer_boundary.py` `ed6983302104018ba776188fe2fad19934d4fb6e18cd064c5a474c83667d9b72`; `test_external_consumer.py` `f65428b1adeac0a1d4640a321153fbf3802e1ff0a1d072805d5ba164cd2a33cd`. No product artifact depends on the scratch copy.
- Fixture inventory: 11 base files — full `v1-07` entrypoint; ultra `v3-02` (index + 4 phases); ultra `v6-01` (index + 4 phases). Per-file byte lengths and SHA-256 values are bound in the manifest. Base fixtures were read-only; negative and continuation variants were disposable copies.
- Installed versus checked-in skills: six files (`aif-plan`, `aif-improve`, `aif-implement`, `aif-verify` entrypoints, `aif-plan/references/ULTRA-FORMAT.md`, `aif-verify/references/GATE-RESULT-CONTRACT.md`) are byte-for-byte identical between `/usr/lib/node_modules/ai-factory/skills/` and `.opencode/skills/`; digests are in the manifest.
- Native discovery observations (inspected installed consumer contracts): implement/improve accept an explicit `@<path>` with highest priority, warn and prefer ultra over a same-branch full file, and require selection when multiple named plans lack a branch match; verify resolves the same shapes and asks the user when discovery is ambiguous. The audit reader never applies this precedence or discovery: selection is caller-supplied and unresolved selection is refused.
- Real-fixture expectations passed: `v1-07` Tasks 1–8 checked; `v3-02` Tasks 1–8 checked; `v6-01` Task 3 open and explicitly withdrawn, with recorded dependencies `(1, 2)` and no inferred runnable intent. En-dash ranges (for example `2–3`) are prose, not recorded edges; only explicit `(depends on N[, M…])` clauses are recorded, and missing clauses never create edges.
- Contract cases verified (40 passing scratch tests, 0.06 s): explicit full beside an ultra sibling; missing selection; missing/duplicate/late marker; phase marker/checkbox/orphan/missing/escaping/aliased link; duplicate task ID; unknown dependency and cycle; fake `## Tasks` inside Original Request; fenced/quoted/nested row examples; cross-plan same task number; checkbox-only continuation with stable keys and changing snapshot digest; exact Original Request bytes unchanged.
- Gate contract verified: only the final top-level `aif-gate-result` fence is accepted, trailing whitespace only; examples, nested fences, corrupt final fences, duplicate JSON keys, wrong schema/gate/types, unknown commands and contradictory status/blocking/blocker states are refused; blocker `file` is optional; a syntax-valid result remains an untrusted claim.
- `ai-factory audit-artifacts --json` against the scratch fixture exited 1 with `fail` and zero artifacts because the target was outside the project boundary; the metadata audit is therefore `unavailable` for this audit and, by contract, would not validate ultra task integrity or the Verify gate anyway. `ai-factory --help` and `audit-artifacts --help` matched the observed behavior.
- Gate provenance search at the execution revision found no persisted run-/plan-/revision-bound native Verify receipt (only contract/reference text), so the genuine-receipt state is `not_observed`; no model-driven gate was invoked.
- Acceptance command: `timeout 60s env PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -o addopts='' -q -p no:cacheprovider --basetemp "$AUDIT_DIR/pytest-01" "$AUDIT_DIR/test_artifact_contract.py"` → 40 passed. No provider, network, package-install, Git-branch or worktree operation was used. Overhead: zero prompt/completion tokens, zero sends, $0 provider spend; fixture CPU under 1 s. Limits: this is an audit fixture contract over the checked-in profile, not a clean-build proof or AI Factory certification.

### Phase 2 — External consumer boundary (2026-12-12)

- Consumer disposition: **`no_consumer`**. The cheapest eligible reuse arm is an operator or existing host using native AI Factory discovery/continuation plus direct reading of the explicit plan and native gate text; a caller needing Lean Weave status already has `FeatureService` and the documented OpenCode/MCP path. No named consumer, frequency, or reproducible task requiring a new adapter was found, and the fake consumer is not value evidence.
- Boundary experiment: `inspect_artifacts(selection, admitted_snapshot, gate_input=None)` is a pure synchronous function over host-admitted bytes. Selection is caller-supplied; artifact text supplies no new read paths. Ultra links are validated against the admitted member set; traversal, aliases, unapproved members, missing members and phase-task duplication are refused. A missing selection is `unavailable`; multiple caller candidates or a conflicting resolved entry is `ambiguous`; neither falls back to discovery or a broader scope. Experiment limits enforced: 32 phase files, 256 KiB per artifact, 2 MiB total, 256 task rows, 64 KiB gate output, strict UTF-8, no partial projection or wider-scope fallback.
- Advisory projection: caller label maps PLAN → `plan`, IMPROVE/IMPLEMENT/CONTINUE → `implement`, VERIFY → `verify`. Incomplete work never infers IMPROVE and complete checklists never append VERIFY; FIX/retry remains unsupported. Output carries stage label, plan identity/snapshot/revision, recorded task keys and state, unmet recorded dependencies, and an optional gate projection. It contains no prompt body, raw Markdown, gate summary, filesystem path, provider object, process handle or next-stage command.
- Gate binding: the simulated host capture binds `(checkout_identity, plan_id, snapshot_digest, source_revision, checked_input_digest, invocation_id, output_sha256)`. The exact received bytes are hashed; invocation, capture and current snapshot must agree; incomplete capture or missing checked-input evidence is `unbound`, and any mismatch is `stale`. A substituted valid pass, agent-supplied digest, same-HEAD input drift, wrong worktree/plan/revision/run binding, malformed output and oversized output are all refused. A bound `pass` proves the synthetic comparison only; it grants no work or correctness claim.
- Zero-effect check: fake consumer ran with `subprocess.run`, `os.system`, `socket.socket` and `Path.write_*` replaced by failing stubs; none was called. The view exposes no paths, prompt, commands, approval, provider, process or next-stage attributes.
- Acceptance command: `timeout 90s env PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -o addopts='' -q -p no:cacheprovider --basetemp "$AUDIT_DIR/pytest-02" "$AUDIT_DIR/test_external_consumer.py" tests/integration/test_control.py tests/test_dependency_policy.py` → 62 passed (including existing scoped control and dependency-policy behavior). No CLI, process, write, network, provider, approval or workflow-state call was made by the adapter itself. Overhead: zero model tokens and sends, $0 provider spend; checks under 15 s.
- Limit: a synthetic host proves the comparison rules only. Absence of a real consumer or producer binding is audit evidence and is insufficient for a GO. No product import, registration, activation or persisted adapter was added.

### Phase 3 — Value gate and disposition (2026-12-12)

- Manifest rechecked before closeout: inventory match `true`, 11 files, manifest SHA-256 unchanged (`5f575c…00b5`). Frozen recipe: `comparison-recipe.json`, SHA-256 `c324c90737a85edd3e578922d2fbe3cbce4425e667c19e56c2a85e0d8377a856`; it fixes the AB/BA order, benefit and cost thresholds, and records ineligibility before any data collection.
- Comparison disposition: **timing skipped, no eligible pair**. The blocker is `no_consumer`: no named external consumer with a reproducible unmet need, and no required invocation-bound producer evidence, was available. Baseline A was native explicit plan reading plus direct native gate reading; candidate B would add only a bounded advisory projection. No observations were fabricated, averaged or replaced.
- Native regression lane re-run: `timeout 120s env PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -o addopts='' -q -p no:cacheprovider --basetemp "$AUDIT_DIR/pytest-03" tests/integration/test_cli_parity.py tests/workflow/test_context_lifecycle.py tests/workflow/test_stage_context_packages.py tests/knowledge/test_projection.py tests/retrieval_dependencies/test_dev_eval.py tests/test_dependency_policy.py` → 92 passed in 6.11 s. The run covers CLI/API parity, scoped control, context lifecycle, stage packages, V5 projection, dependency coverage and benchmark/result paths; the printed `V6_PROFILE_MEASUREMENTS` block is existing test output, not adapter accounting or a savings claim.
- Effect comparison to Phase 1/2 assertions: the adapter performed zero CLI/process, write, network, provider, approval, worktree or workflow-state calls; existing scoped control and dependency-policy tests stayed unchanged. No new dependency, lockfile entry, state schema, telemetry store or release-tooling change was introduced.
- **Disposition: NO-GO.** Reasons: no demonstrated consumer need; no trusted invocation-bound native gate evidence (`not_observed`); the contract and boundary checks pass, but a synthetic pass is insufficient for a GO and no matched benefit can be measured. `ALREADY COVERED` also applies to the native workflow surfaces, which remain owned by AI Factory and Lean Weave as before. No runtime code is retained.
- Ownership: AI Factory owns methodology, plans, recorded progress and native gate semantics. Lean Weave owns context packages, worktree/stage/approval/budget/retry/telemetry policy and its own native verification. Plan checkboxes and a valid JSON fence are advisory artifacts, never Lean Weave authorization or verified completion.
- Evidence lanes kept distinct: implementation verification of parsing/authority invariants (this audit); matched local engineering benchmark (ineligible, not run); external release certification (out of scope). No provider-savings claim is made.
- Remaining prerequisites for any future proposal: an owner-approved successor, a real named consumer with a reproducible task the reuse arm cannot satisfy, real invocation-bound host capture for any required gate, and a predeclared eligible comparison that passes the frozen benefit/cost rule. Reserved paths (`src/lean_weave/adapters/ai_factory.py`, `tests/adapters/test_ai_factory.py`, `docs/ai-factory-artifacts.md`) remain untouched.
- Rollback: scratch drivers, fixtures and observations are disposable; only this index's checkbox/evidence text changed. No migration, branch, worktree, configuration or governance edit is needed. Overhead: zero paid calls, zero prompt tokens, $0 provider spend.
- Post-verification follow-up (2026-12-12): the Phase 2 scratch contract now models `ambiguous` for multiple caller candidates or a conflicting resolved entry (zero candidates stays `unavailable`); the Phase 2 lane was re-run with the same 62-test count. Scratch reconstruction and driver digests are recorded under Phase 1 so the disposable evidence can be rebuilt and checked at the bound revision. These are evidence/completeness fixes only; the NO-GO disposition and authority boundaries are unchanged.

