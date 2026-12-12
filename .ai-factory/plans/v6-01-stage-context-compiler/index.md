<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Stage-Scoped Reproducible Context Packages

Mode: ultra
Plan ID: `v6-01-stage-context-compiler`
Branch: `main` (audit and planning only; no branch creation)
Created: 2026-12-12
Status: **Audit and bounded compiler complete — native retention NO-GO from the frozen whole-task rule. Compiler retained as an unwired explicit local API; V2 request retention fixed owner-locally. No default or native activation. Managed OMP NO-GO.**
Audited HEAD: `6c833b944c93ad48c7a51e8b8d2491347962619c` (tree `e99943925cf2a199bf178eb482a9401cdc7f1913`).

## Capability Inventory and Overlap Map

| Classification | Capability | HEAD evidence and decision |
|---|---|---|
| Implemented / reuse | Native feature/session authority | `src/lean_weave/workflow/{session,orchestrator,state}.py` and `schemas/models.py` own `FeatureSession`, stage transitions, `StateStore` and `FeatureState`. `worktree/`, `executor/approval.py` and `verify/runner.py` own isolation, trusted effects and deterministic checks. Preserve [ADR-001](../../adr/ADR-001-component-boundaries.md), [ADR-002](../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md), [ADR-004](../../adr/ADR-004-context-isolation-and-state.md) and deferred [V3-01](../v3-01-langgraph-orchestrator/index.md). |
| Implemented / reuse | V1 stage context and V2 bounded packing | `context/provider.py` provides V1 bundles. `workflow/context_lifecycle.py::{prepare_plan,prepare_tool_stage,_round}` already scopes V2 plan, implement and retry. `context/packer.py::{compose_scoped,open_scoped,expand}` owns mandatory fit, source refs and explicit expansion. `context/dependency_coverage.py::DependencyAnalyzer` proves bounded local edges; current packs may be ready with incomplete coverage. `code_index/`, `repository_map/`, `context/retriever.py` and `context_cache/` remain fact/ranking sources. Keep the V1 default/fallback and existing V2 opt-ins. |
| Implemented / reuse | Source-backed V5 evidence | `knowledge/extraction.py::extract_evidence` and `knowledge/projection.py::{project_record,require_current}` provide checked, explicit facts. [V5-04](../v5-04-knowledge-retrieval/index.md) closed joined retrieval as audited NO-GO; [V5-03](../v5-03-knowledge-store/index.md) store rollout is NO-GO. [V5-07](../v5-07-e2e-validation/index.md#execution-outcome) is the internal baseline, not a shipped consumer or workflow savings result. Reuse witnesses as optional input evidence; build no new fact path. |
| Implemented / reuse | Provider accounting and guards | `context/packing_gateway.py`, `providers/deepseek.py`, `workflow/budget.py`, `workflow/stats.py` and `metrics/analytics.py` already guard counted requests and project existing usage. Reuse under [ADR-003](../../adr/ADR-003-llm-provider-deepseek.md). Conservative counts enforce caps; they do not demonstrate paid-token savings. |
| Implemented / reuse | V3 and V4 prerequisites | `integration/service.py::FeatureService` delegates to `FeatureSession`. [V3-02](../v3-02-integration-api/index.md), [V3-03](../v3-03-mcp-server/index.md), [V3-04](../v3-04-opencode-integration/index.md), [V3-05](../v3-05-pycharm-integration/index.md), [V3-06](../v3-06-client-security/index.md), and the [V3-07 receipts](../v3-07-e2e-validation/index.md#execution-outcome) establish delivered scoped features and remaining Air/readiness limits; `tests/integration/test_cli_parity.py` exercises HEAD. [V4-01](../v4-01-execution-contracts/index.md) and `docs/v4-execution-contracts.md` define the execution boundary; they do not supply a public pluggable runner. |
| Missing | Six-profile package contract and protected criteria | `schemas/models.py` has structured plan/tasks/verification but no task criteria field. V1 budgets pre-append bundles; V2 fits supplied hard sections and has source revisions/dispatch fingerprints, but its `PackRequest`/`PackedContextV2` do not express a full ordered criterion contract across all six profiles, a reproducible current-scope package identity or a shared checked consumer handoff. Native verification is deterministic; improve and continue are not new execution stages. |
| Conditional / NO-GO | OMP stage-package delivery | [V4-02](../v4-02-omp-backend-adapter/index.md) remains NO-GO for managed execution. [V4-08](../v4-08-acp-agent/index.md) does not prove an authorized OMP stage executor. Design a common in-process handoff and verify a second consumer offline. No prompt/source export via V3 service/MCP, no actual OMP wiring until separately authorized evidence meets the V4 gates. [ADR-005](../../adr/ADR-005-optional-external-client-protocol-adapters.md) and [project rules](../../RULES.md) retain their boundaries. |
| Out of scope | Duplicate infrastructure and external release claims | No LangGraph, worker, session manager, agent, hosted integration, semantic optimizer, graph/vector store, mandatory proprietary dependency, package install, paid calls or formal release changes. |

### Single ownership

| Capability | Authoritative owner and reuse boundary |
|---|---|
| Execution, recovery, approvals and verification | Lean Weave's existing `FeatureSession`, orchestrator, checkpoint, worktree and executor/check runner own their respective decisions. The package projects already-authorized inputs and never controls those decisions. |
| Stage inputs, source and proof | `workflow/context_lifecycle.py` owns native stage projection from existing authoritative inputs. `ContextPacker` owns selection, fitting and expansion; `DependencyAnalyzer` owns dependency proof; V5 owns explicit fact evidence. Any justified package code owns only canonical assembly and binding of those outputs. |
| Wire admission and accounting | The existing gateway and workflow reservations own dispatch/budget admission; the existing attempt journal owns provider observations. Reuse `benchmark/{runner,results}.py` and `workflow/stats.py` for evidence rather than collecting a second ledger. |
| Standalone coding agents and workflow tools | [OpenCode](../../../docs/opencode.md) and [OMP](../v4-02-omp-backend-adapter/index.md) own their standalone agent sessions and host observations. OpenCode's Lean Weave integration delegates feature control through MCP; OMP's historical context/session stats are neither Lean Weave cost evidence nor delivery authority. [Herdr](../../../docs/v4-execution-contracts.md#33-herdr-095) owns terminal supervision. Installed `.opencode/skills/aif-{plan,implement,verify}/SKILL.md` govern development artifacts and procedures, with no native workflow authority. |

**Decision at HEAD:** GO for Task 1 only. Ordered criteria and a revision-bound handoff are plausible gaps, but missing types or profiles alone do not justify implementation. Reproduce a real caller failure and evaluate unchanged behavior, composition of supported APIs, and the smallest existing-owner fix before approving a package prototype. Close with **ALREADY COVERED**, reuse, or audited **NO-GO** when appropriate. **NO-GO** for managed OMP, V5 store rollout, default activation, and any provider savings claim from this offline work.

## Original Request

Plan ID: v6-01-stage-context-compiler
Plan Title: Stage-Scoped Reproducible Context Packages
Milestone: V6 — Workflow Context Optimization
Dependencies: V5 internal baseline; V3 FeatureService and V4 execution contracts

## Goal

Compile the minimum sufficient context per PLAN/IMPROVE/IMPLEMENT/CONTINUE/VERIFY/FIX stage without rebuilding existing retrieval.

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

## Required work

1. Audit existing stage-scoped ContextProvider and V5 fact retrieval; use one schema for objective, stage, requirements, source refs, budget and expansion policy.
2. Require bounded dependency closure, source evidence and current repository revision. Avoid complete conversation transfer.
3. Define context packages as reproducible artifacts with hashes, not a second chat log.
4. Ensure stage-specific mandatory acceptance criteria are never pruned to meet a length budget.
5. Provide the same package to internal executor and optional OMP adapter without duplicate instructions.

## Verification and acceptance

- Offline stage fixtures, deterministic reproduction, no missing required dependencies, measured context tokens per stage.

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

- Testing: yes — bounded offline fixtures and existing regression gates.
- Logging: verbose — structural DEBUG telemetry only, without instructions, source, private paths, transcripts or credentials.
- Docs: yes — completion checkpoint via `/aif-docs` if runtime behavior lands.
- Dependencies: V5 internal baseline, V3 `FeatureService`, V4 execution contract and current authority dispositions. None requires an installed optional adapter.

## Roadmap Linkage

Milestone: "V6 — Workflow Context Optimization"
Rationale: User-supplied milestone for this bundle; `.ai-factory/ROADMAP.md` at audited HEAD does not yet contain it. The linkage does not add or change a roadmap entry.

## Requirements Reconciliation

Authority: Original Request defines scope and evidence rules. The approved Single Ownership and Measurable Value refinement adds reuse-first and whole-task value gates. Accepted ADRs and `.ai-factory/RULES.md` bind runtime authority and compatibility. Code/tests at pinned HEAD establish behavior. Roadmap and completed plans supply context and historical dispositions, not proof of current functionality.

| Supported combination / decision | Source anchor | Verification evidence |
|---|---|---|
| PLAN/VERIFY use trusted acceptance and metadata without source bodies; VERIFY never sends | ADR-004; Original Request items 1–4; `workflow/planning.py`, `verify/runner.py` | At HEAD V2 PLAN is body-free on the wire, but `_resolve_scope` reads locally. Check both; revoke or remove an approved PLAN path between preparation and the actual first send and assert refusal. |
| IMPROVE/CONTINUE/IMPLEMENT/FIX require exact anchors and proven bounded closure | Original Request items 1–4; `context/dependency_coverage.py::_resolve_name`, `context/packer.py`, `knowledge/extraction.py` | `dev_auth` positive with exact `handle_login`/import/`login` spans and a pre-covered target; denied/missing local target while importer remains present, plus declared versus unclassified external import. A complete flag alone cannot satisfy the edge oracle. |
| Explicit requirements keep their scoped provenance; native IMPLEMENT/FIX keep original acceptance when task mapping is unproven | Original Request item 4; `schemas/models.py::FeatureState`, `workflow/planning.py::_reconciliation` | Legacy plan omits an original criterion from its task/reconciliation; verify the actual initial and later request retains it verbatim or refuses to fit. |
| V1 or current V2 flag off: no new compilation. Strict V2 + dependency coverage + explicit activation: unchanged authority and fresh package on re-entry | ADR-002/004/005; `app.py`; `workflow/session.py`, `workflow/context_lifecycle.py`, `workflow/tools.py` | Default, injected-provider and fallback parity; revision/review mismatch and true first-send checks. Confirm an exact owned patch revision and refuse a same-task sibling or raw-only stale edit. No new state schema or store. |
| One checked in-process delivery; OMP remains conditional and has no public artifact route | Original Request item 5; ADR-005; [V4-02](../v4-02-omp-backend-adapter/index.md); `contracts/deepseek_request.py::wire_fingerprint` | Compare actual native first-send wire and second-consumer view of the same package; reject wrong-path, later-send and schema/cap tampering even with unchanged messages. No adapter launch or authority. |
| Strict expansion uses the existing read/pack/round path and preserves the raw-revision and mandatory-closure checks | Original Request items 2–4; `workflow/context_lifecycle.py::{_read,_round}`; `context/packer.py::expand` | An acknowledged forced root and its required closure appear on the next actual send, or a typed refusal blocks that send. Exercise denied targets, raw-only drift and existing expansion caps. |
| Six profile measurements establish the package contract; a separate matched whole-task comparison establishes local value | Original Request evidence rules; Single Ownership and Measurable Value refinement; [V5-07](../v5-07-e2e-validation/index.md#execution-outcome) | Freeze comparison inputs, value threshold and cost ceilings before prototyping. Require normal and verification-triggered repair cases, unchanged mandatory verification and whole-task evidence. Missing comparable whole-task evidence blocks runtime retention; no certification or paid-token claim from offline estimates. |

## Architecture and Decisions

- Compiler profiles do not add workflow transitions or agent commands. Local callers supply explicit stage inputs. The native workflow projects PLAN/IMPLEMENT/FIX where it sends a request; resume re-enters its existing stage and verification remains check-driven.
- Required-only initial context means all authoritative stage criteria plus all required witnessed anchors and their provable bounded closure. Optional source requires the existing explicit in-attempt expansion path. Hard text is never silently shortened; when content cannot fit, no package is sent.
- A deterministic manifest binds replay-free messages, the complete normalized wire fingerprint, effective policy/budget and raw source witnesses. Normalized digests remain fragment/evidence identifiers; they are not substitutes for raw revision checks. Keep bodies ephemeral; no second chat log, persistence, approval, routing or ledger.
- The V3 recheck used actual service, parity and prior outcome artifacts. The historical V3 overall verdict is `UNKNOWN`; neither real Air nor OMP product delivery is inferred. V4 contract evidence is adopted without reopening adapters.
- Planning baseline on audited HEAD: installed Python 3.12.14; **69 passed** across the five suites listed in Phase 1. Pytest warned while cleaning old temp directories. This is existing-code compatibility evidence only; no compiler run, stage token measurement, package build, vendor trial, benchmark result or certification occurred.

## Phase Index

1. [Phase 1: Gap and fixtures](phase-01-gap-and-fixtures.md) — Task 1
2. [Phase 2: Compiler contract](phase-02-compiler-contract.md) — Task 2
3. [Phase 3: Native delivery](phase-03-native-delivery.md) — Task 3
4. [Phase 4: Offline acceptance and consumer parity](phase-04-offline-acceptance.md) — Task 4

## Cross-Phase Dependencies

- Task 2 requires Task 1 prototype GO: a reproduced caller gap, rejected cheaper alternatives, a frozen six-profile oracle and a predeclared whole-task decision rule.
- Task 3 requires Tasks 1–2, a passing explicit compiler contract, and evidence that the gap requires changing the actual native delivery path.
- Task 4 requires Tasks 1–3 for the runtime candidate and retains V4-02's managed execution NO-GO. A failed value gate closes the candidate without runtime retention. On early audit or reuse closure, record the evidence and mark gated tasks inapplicable rather than implemented.

## Tasks

### Phase 1: Gap and fixtures
- [x] Task 1: Recheck the gap and freeze the offline oracle ([details](phase-01-gap-and-fixtures.md#task-1-recheck-the-gap-and-freeze-the-offline-oracle))

### Phase 2: Compiler contract
- [x] Task 2: Compile canonical revision-bound stage packages ([details](phase-02-compiler-contract.md#task-2-compile-canonical-revision-bound-stage-packages)) (depends on 1)

### Phase 3: Native delivery
- [ ] Task 3: Deliver through the native guarded request path ([details](phase-03-native-delivery.md#task-3-deliver-through-the-native-guarded-request-path)) (depends on 1, 2) — **evaluated, then withdrawn after Task 4 NO-GO; no native wiring retained**

### Phase 4: Offline acceptance and consumer parity
- [x] Task 4: Verify offline parity and record the internal disposition ([details](phase-04-offline-acceptance.md#task-4-verify-offline-parity-and-record-the-internal-disposition)) (depends on 1, 2, 3)

## Execution Outcome

### Task 1: Gap recheck — GO for a bounded prototype (2026-12-12)

- Execution identity: HEAD `6c833b944c93ad48c7a51e8b8d2491347962619c`, tree `e99943925cf2a199bf178eb482a9401cdc7f1913` (matches the audited binding).
- Environment: Python 3.12.14; `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider --disable-warnings` over the Phase 1 suite plus the new baseline module: **78 passed** (existing 69 plus 9 baseline cases).
- Baseline fixture module: `tests/workflow/test_stage_context_packages.py`. It copies the `dev_auth` tree to `tmp_path` and freezes anchor `auth.routes.handle_login` (lines 4–5), import `from auth.session import login` (line 1), use line 5, target `auth.session.login` (lines 1–2), and test witness `tests.test_session.test_login` (lines 4–5).

Reproduced caller gaps (normal supported paths, no new types required):

1. **Authoritative criteria are silently dropped.** A literal criterion in `FeatureState.request` (with a legacy `FeaturePlan` task description and reconciliation that omit it) is absent from the V1 IMPLEMENT bundle and from V2 `_task_specification`. Impact: the model receives a task without its original acceptance text while verification still judges it.
2. **A ready pack can carry incomplete required closure.** On the fully admitted `dev_auth` tree, stock V2 returns `status="ready"` and `dispatchable=True` while `dependency_coverage.coverage_complete=False`, with parameter loads misclassified as `dependency_uncertain:shadowed`. With `auth/session.py` denied, V2 still returns a dispatchable pack containing only the import declaration and no `login` definition. Impact: the caller cannot distinguish sufficient from missing required evidence.
3. **No external classification exists.** `PackRequest` has no trusted external-import input; an intended standard-library import and a missing local target both surface as a targetless import declaration. A completeness flag or import span alone cannot satisfy the required-edge oracle.
4. **No revision-bound package identity.** `PackRequest` and `PackedContextV2` expose no stage, manifest, or package ID. `wire_fingerprint` guards one normalized wire payload against drift; it does not bind ordered requirements, raw revisions, policy, or stage profile. Composition of V2 packs with V5 `EvidenceBatch` still needs a new assembling and identity seam.
5. **Native stages are plan/implement/verify/retry.** `FIX` maps to the existing retry stage; `IMPROVE` and `CONTINUE` have no native transition. This is an explicit-profile gap, not a transition defect.

Alternatives comparison:

- Unchanged V1 and strict V2 fail requirement 4 (criterion retention) and requirement 2 (complete required closure) today.
- Composing the supported V2 pack plus explicit V5 extraction supplies facts but not ordered typed requirements, reproducible package identity, or one checked delivery projection.
- An owner-local fix for the criterion row is small but does not cover dependency dispositions, external classification, or delivery parity; a `coverage_complete`-only refusal would reject valid packs because the current analyzer emits shadow issues and still cannot distinguish external imports.
- The bounded compiler prototype (Task 2) plus native delivery (Task 3) is the smallest path that keeps existing owners and satisfies items 1–5. It must not duplicate retrieval, ranking, proof, state, approval, or provider authority.

Frozen whole-task comparison rule (recorded before candidate results): fixtures `multi_file_feature` and `verify_then_repair`; cheapest eligible arm strict V2 with dependency coverage; candidate the same arm with stage packages; 2 repetitions in order baseline–candidate–candidate–baseline; primary outcome terminal success with all fixture checks/oracles and zero required criteria/anchor/closure omissions; ≥15% whole-task input-token reduction for an efficiency claim; zero extra sends/retries; ≤2.0 s per-package compile/reproof overhead; ≤4 added production seams and 1 added flag.

Disposition: **GO for a bounded prototype** (Task 2) with the above oracle. No runtime retention, provider savings, OMP delivery, or default activation is claimed. Provider spend: $0; no paid calls.
### Task 2: Compiler contract — verified local API (2026-12-12)

Implemented at the same HEAD/tree as Task 1:

- `src/lean_weave/context/stage_package.py` — strict six-profile `StageContextSpec`, canonical manifest and SHA-256, `compile_stage_package`, and `require_current_stage_package`.
- `src/lean_weave/context/packing_models.py` — pinned `RequiredEdge` descriptor.
- `src/lean_weave/context/dependency_coverage.py` — opt-in per-use `ReferenceDisposition` retention before charging/deduplication; default discovery output unchanged.
- `src/lean_weave/context/packer.py` — private opt-in `required_only`, pinned-edge validation and scope witness on scoped compose/open; optional units, map rows and optional closure are skipped in strict mode.
- `src/lean_weave/worktree/git.py` — `read_checkout_head` over the existing fixed read-only Git runner (checkout and linked worktree aware).
- `tests/workflow/test_stage_context_packages.py` — nine baseline cases plus nine candidate-contract tests.

Evidence:

- Six profiles compile with byte-identical manifest bytes on repeated compile in one process; all requirement IDs and verbatim texts survive in the task section; identical text renders once with all IDs.
- PLAN/VERIFY compile with empty source universes, no fragments or map rows, and no source-body read calls.
- Mandatory overflow refuses with `budget_exhausted`; the exact fitting `task_tokens` is retained and one-under refuses.
- Manifest identity changes with requirement text, output cap and raw source revision.
- Reproof refuses revoked read approval, changed packing policy, tampered messages/wire, removed requested paths and Git HEAD drift; a clean reproof returns a defensive copy.
- A denied required target refuses; an already-anchored target still discharges its pinned edge; a targetless import cannot be expressed without explicit trusted external classification; a classified external import compiles with complete required closure.
- V5 evidence must match path, span, normalized digest, raw revision and `span_sha256` on a covering emitted fragment; a mismatched span refuses.
- Scope witness binds every admitted raw revision and records requested absences; a new file at a previously absent path is detected on reproof.

Verification command: `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider --disable-warnings tests/workflow/test_stage_context_packages.py tests/context/test_packer.py tests/context/test_dependency_coverage.py tests/retrieval_dependencies/test_dev_eval.py` — **66 passed** (19 package tests). Default V2 pack projection and dependency-development oracle remain unchanged. Zero provider calls, $0.

Disposition: local compiler contract verified. Native delivery (Task 3) is not yet wired; runtime retention still requires Task 3–4 evidence and must remain opt-in and default-off.

### Task 3: Native delivery — evaluated, then withdrawn (2026-12-12)

A default-off native path was implemented and exercised in the working tree:

- `context.stage_packages` config gate (strict V2 + dependency coverage).
- Native PLAN metadata delivery with first-send reproof and no source bodies.
- Native IMPLEMENT/FIX package delivery retaining the full original `FeatureState.request`, active task, prerequisites, diagnostics and trusted check IDs.
- Exact confirmed-patch path/revision tracking, sibling/raw-only drift refusal and later-round required-only recomposition.
- Focused tests covered config admission, no-source PLAN, criterion retention, patch revision, denied closure, sibling/raw-only drift and later-round text.

Those native changes were **reverted** after the Task 4 value gate failed. The repository retains no `stage_packages` config flag, app admission, lifecycle delivery branch, orchestrator callback change or `WorkflowTools.last_patch`. The compiler remains only as the explicit, unwired local API from Task 2. No default, service, MCP, provider or state path can reach it.

### Task 4: Offline acceptance — internal disposition NO-GO (2026-12-12)

Identity and method:

- Python 3.12.14 at HEAD `6c833b944c93ad48c7a51e8b8d2491347962619c`, tree `e99943925cf2a199bf178eb482a9401cdc7f1913`.
- Default conservative counter `conservative_estimate`; no verified DeepSeek tokenizer; no paid calls; $0.
- Six-profile measurement command: `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider --disable-warnings tests/workflow/test_stage_context_packages.py -q -s -k measured_profiles`.

Six measured candidate sizes (input / reserved output / total tokens; fragments; manifest):

| Profile | Native stage | Input | Output | Total | Fragments | Manifest SHA-256 |
|---|---|---:|---:|---:|---:|---|
| PLAN | plan | 543 | 500 | 1043 | 0 | `sha256:7c7e63e8ec85af4e642ae2afadc139287271bea852209bc281dc59c2d0099af7` |
| IMPROVE | implement | 1062 | 500 | 1562 | 3 | `sha256:9121967966b622c8268642d022de8ae52ce6baabd3e0004352ac535cf2d71d33` |
| IMPLEMENT | implement | 1422 | 500 | 1922 | 5 | `sha256:bf2ed2061e8b99f9e269cff2b38ac9f77e2f9040152e24c6dce681306ca42b23` |
| CONTINUE | implement | 1193 | 500 | 1693 | 3 | `sha256:8062ccf641526e899f9f0e04e4d11d8fb72763fcf566018bbcfaf815cd7c4213` |
| VERIFY | verify | 589 | 500 | 1089 | 0 | `sha256:018f42e3b2725a95e912476b1e522982aadc1ec4864bd78febcf69897ee3bd76` |
| FIX | retry | 1142 | 500 | 1642 | 3 | `sha256:9c0397c5281de05087af5f343652aa7833d71c6ba4fe531bdb54e646f4cc40dc` |

Every candidate package kept its mandatory requirement rows, had zero source fragments for PLAN/VERIFY, and passed the Task 2 contract tests (19 package tests). The V1/V2 baseline suites remained unchanged.

Matched whole-task lane (2 repetitions, deterministic scripted responses, same fixtures/checks/scripts, baseline = strict V2 + dependency coverage, candidate = same + stage packages):

| Case | Reps | Baseline input | Candidate input | Ratio | Sends (base/candidate) |
|---|---|---:|---:|---:|---|
| multi_file_feature | 1, 2 | 4540 | 4811 | 1.0597 | 5 / 5 |
| verify_then_repair | 1, 2 | 2446 | 2601 | 1.0634 | 3 / 3 |

Both arms reached `success` with the fixture oracle and mandatory checks; the candidate added no sends or retries. However, the frozen rule required at least a **15% whole-task input-token reduction** against the cheapest eligible arm. The candidate was about **6% larger** on both fixtures and deterministic across repetitions. The fixtures did not exercise the criterion-retention failure, so no observable correctness repair offsets the size increase. Timing was not used for the decision.

Disposition:

- **NO-GO for native retention.** The candidate fails the predeclared whole-task value gate; native wiring is withdrawn.
- The compiler remains an explicit, unwired local API with no default path, prompt authority, persistence, provider call, state change or ledger entry.
- Managed OMP remains **NO-GO**; no adapter, executable, dependency or transport was added, and no source/prompt is exported through V3.
- V5-03 store and V5-04 retrieval dispositions remain unchanged.
- Smaller owner-local follow-up implemented after verification: the existing V2 tool task section now renders the full original `FeatureState.request` verbatim ahead of the active task. V1 keeps its frozen legacy projection so the dependency-development baseline stays unchanged. The compiler remains unwired.
- Documentation checkpoint: not run because runtime was not retained (per Task 4 step 5). No roadmap entry was added or changed.

### Follow-up fixes after verification (2026-12-12)

- **V2 authoritative request retention:** `workflow/context_lifecycle.py::_task_specification` now accepts and renders the full `FeatureState.request` verbatim as `FEATURE ACCEPTANCE` ahead of the active task; `prepare_tool_stage` supplies it for IMPLEMENT and FIX. The baseline characterization test now asserts the retained text. V1 remains the frozen legacy projection so `tests/retrieval_dependencies/dev_baseline.json` and its gates are unchanged.
- **Architecture drift:** `.ai-factory/ARCHITECTURE.md` records `context/stage_package.py` as an explicit, unwired local prototype and states that native retention is audited NO-GO.
- **Roadmap linkage:** `.ai-factory/ROADMAP.md` records the completed V6 audit and the native-retention NO-GO.
- **Lint:** unavailable in this environment (`ruff` is not installed and the plan forbids package installation); compile checks and all test suites pass.
- **Traceability:** the whole-task lane was removed with the withdrawn native wiring; its deterministic measurements remain recorded in this index.
- Task 3 remains withdrawn; no native config, app, lifecycle, orchestrator or tool wiring is retained.

## Definition of Done

- Either an audited no-change/reuse/NO-GO disposition or a tested explicit compiler with six reproducible stage profiles and no required criteria/dependency omissions or stale deliveries.
- Native delivery uses one checked package; optional OMP delivery is unverified and managed execution stays gated. Default V1/V2, V3 public authority and V4 dispositions hold.
- Record all six measured candidate sizes with estimator and provenance, baseline eligibility separately, flags/rollback and the documentation checkpoint. Retain runtime only if all correctness gates and the frozen whole-task decision rule pass against the cheapest eligible alternative. No external evaluation prerequisite or claims of independent certification, provider usage, or paid-token savings.
