<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Artifact-Based Cross-Session Memory

Mode: ultra
Plan ID: `v6-02-artifact-memory`
Branch: `main` (planning on the current branch)
Created: 2026-12-12
Status: **Audit and parity GO; scoped request and plan admission GO after baseline recheck; new runtime memory NO-GO.**
Audited HEAD: `71dc295f445b94aca4e4fd93638064e4077867a9`; tree `29e66ea21ee81f9833ae438874a598154c1c62ab`.
Original planning baseline: `6c833b944c93ad48c7a51e8b8d2491347962619c`; tree `e99943925cf2a199bf178eb482a9401cdc7f1913`.

## Capability Inventory and Overlap Map

| Classification | Capability and existing owner | HEAD evidence and boundary |
|---|---|---|
| Implemented / reuse | Same-feature state and recovery: Lean Weave | `src/lean_weave/schemas/models.py::{FeatureState,FeaturePlan,VerificationResult}` and `workflow/state.py::{JsonCheckpointStore,CheckpointEnvelope,ControlRecord}` hold plan, progress, typed failures, control guards and compact telemetry. `workflow/session.py::FeatureSession` and `workflow/orchestrator.py::MinimalWorkflowOrchestrator` resume the same feature without transcript replay. `worktree/manager.py::WorktreeManager` owns route/lease/isolation and explicit terminal archival. [ADR-001](../../adr/ADR-001-component-boundaries.md), [ADR-002](../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md), [ADR-004](../../adr/ADR-004-context-isolation-and-state.md); [V3-01 remains deferred](../v3-01-langgraph-orchestrator/index.md). |
| Implemented / reuse | Scoped cross-client access: `FeatureService` | `src/lean_weave/integration/{service,contracts}.py` and `adapters/mcp/tools.py` expose bounded status/result/diff plus scoped control. A fresh authorized client supplies an explicit feature ID. It cannot read raw checkpoints or supply memory to a start. [V3-02](../v3-02-integration-api/index.md), [V3-03](../v3-03-mcp-server/index.md), [V3-04](../v3-04-opencode-integration/index.md), [V3-05](../v3-05-pycharm-integration/index.md), [V3-06](../v3-06-client-security/index.md), and [V3-07](../v3-07-e2e-validation/index.md#execution-outcome) document completed work; the historical V3 verdict is `UNKNOWN` with real Air unverified. [ADR-005](../../adr/ADR-005-optional-external-client-protocol-adapters.md) binds the authority edge. |
| Implemented / reuse | Live context and usage: existing retrieval, provider and journal | V1 `src/lean_weave/context/provider.py` renders stage digests. V2 `workflow/context_lifecycle.py::{prepare_tool_stage,_round,_read}` and `context/packer.py` rebuild current scoped context using existing admission, index/retrieval/cache and proof. At `71dc295`, the existing V2 IMPLEMENT/RETRY task section includes `FeatureState.request` verbatim. `workflow/budget.py`, `metrics/jsonl.py`, `workflow/stats.py` hold/project spend. [ADR-003](../../adr/ADR-003-llm-provider-deepseek.md) keeps tool-loop history ephemeral. |
| Implemented / reuse | Checked evidence: V5 and source/test owners | `src/lean_weave/knowledge/{extraction,projection}.py::{extract_evidence,require_current}` provide explicit deterministic extraction and reproof. Indicated or serialized evidence does not replace current files/tests/ADRs. [V5-03 store](../v5-03-knowledge-store/index.md), [V5-04 joined retrieval](../v5-04-knowledge-retrieval/index.md), and [V5-07 acceptance](../v5-07-e2e-validation/index.md#execution-outcome) do not authorize rollout or memory injection. |
| Implemented / reuse | Development handoff: repository plus AI Factory | `.opencode/skills/aif-warmup/SKILL.md` and `.opencode/skills/aif-implement/SKILL.md` recover explicit context and reconcile plan checkboxes with code/Git. They are development procedures, with no product workflow authority; runtime context denies those control directories. |
| Conditional / NO-GO | OMP memory and hosted integrations | The installed OMP executable's SHA-256 matches the historical `19.4.9` pin (`c75620e4733fb5d49cb2d0690c50758c2594bce64e6c30604b7adc3e9cb5c156`). [V4-02 pinned evidence](../v4-02-omp-backend-adapter/phase-01-pinned-rpc-evidence.md) and [execution audit](../../../docs/v4-execution-contracts.md#32-omp-1949) describe idle probes and session-local counters; they do not prove managed execution or an endorsed history import contract. OMP owns standalone session selection, turns and snapshots. OpenCode/Herdr likewise own their host sessions and supervision. No executable run, host history inspection by this plan, or vendor API binding is needed. |
| Missing / verified | Native request and normalized plan admission | `FeatureService.start` rejects detected secret-bearing descriptions. Native CLI persisted a synthetic request credential despite exit 1 and **zero sends** in V1 and V2. Separately, `workflow/orchestrator.py::_plan_stage` accepted a scripted credential in the normalized plan goal and persisted it with a review gate after **one PLAN send** in both modes. Check both boundaries before publication. |
| Missing / unproven value | Prior-feature reuse and full at-rest guarantee | A fresh feature has no prior-feature selector or import. The checkpoint serializer is not a general redaction boundary: `ReviewGate` intentionally persists a live local capability while pending, and `_finalize_cancelled_locked` can reserialize existing legacy state. Neither is exportable memory. These existing behaviors block an unconditional full at-rest verdict; they do not justify a new store or a review protocol redesign here. |
| Out of scope | Duplicate owners and delivery | No new store, worker, scheduler, orchestrator, agent, vector/graph store or prompt optimizer; no OMP mirroring, hosted service, package install, paid calls, mandatory optional tool, or formal V2 release tooling changes. |

**Decision at HEAD:** Reuse structured state for independent sessions resuming the same feature. GO for bounded verification and fixing the two confirmed admission gaps, subject to the Phase 1 gate. NO-GO for an unconditional at-rest guarantee, a new artifact store, a runtime cross-feature memory path, or managed OMP. A successful explicit handoff experiment can justify only a separately approved, evidence-bound refinement.

## Original Request

Plan ID: v6-02-artifact-memory
Plan Title: Artifact-Based Cross-Session Memory
Milestone: V6 — Workflow Context Optimization
Dependencies: v6-01-stage-context-compiler; V5 knowledge records

## Goal

Resume work from compact verified artifacts, not repeated full chat history, with explicit boundaries between OMP session memory and Lean Weave workflow state.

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

1. Inventory StateStore checkpoints, FeatureSession, OMP sessions and V5 knowledge first.
2. Persist only plan, verified milestones, outstanding tasks, accepted decisions, source revisions, failure summaries, usage receipts and provenance.
3. Do not mirror OMP internal turn history or snapshots unless a measured missing capability demands it.
4. Define garbage collection, stale/invalid partial state, redaction and bounded expansion during resume.
5. Support recovery in independent sessions without hidden implicit memory assumptions.

## Verification and acceptance

- Resume and crash tests; parity against continuous session; no duplicate effects or raw secret persistence; measured reconstructed-context cost.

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

- Testing: yes — bounded offline execution, existing fixture oracles and crash/negative cases.
- Logging: verbose — structural DEBUG telemetry and stable reason codes; no raw inputs, prompts, paths, secret values or vendor sessions in evidence.
- Docs: yes — documentation checkpoint for retained behavior via `/aif-docs`; audited no-change/NO-GO is recorded in this bundle.
- Dependencies: V5 checked local APIs and the committed [V6-01 disposition](../v6-01-stage-context-compiler/index.md#execution-outcome). `71dc295` retains the explicit, unwired compiler and the owner-local V2 acceptance-text correction. Use the committed native V1/V2 paths as the baseline, with no compiler activation.

## Roadmap Linkage

Milestone: "V6 — Workflow Context Optimization"
Rationale: The committed roadmap's completed V6 row describes V6-01 only; it is not V6-02 completion evidence.

## Requirements Reconciliation

Authority: Original Request defines scope and value; accepted ADRs and `.ai-factory/RULES.md` bind workflow ownership and compatibility. Committed code and tests establish current behavior. Plans and historical receipts inform dispositions; they do not establish new runtime capability.

| Supported combination / decision | Source | Required evidence |
|---|---|---|
| Same feature + valid checkpoint + same trusted checkout: re-enter at the durable continuation under fresh caller authority. | ADR-002/004/005; `workflow/session.py::_resume_leased`, `workflow/orchestrator.py::resume` | Matched distinct-process review resume and continuous session; no plan replay, stale approval acceptance or duplicate effects. |
| Pending review, durable cancel, terminal or archived state: existing control/inspection only; archive is read-only. | `workflow/lifecycle.py`, `integration/service.py`, `worktree/manager.py::cleanup` | Wrong/reused review and cancellation checks; repeated terminal resume dispatches zero. Archived projection uses original workspace identity. |
| Corrupt, foreign, stale authority, pending/applied effect or unresolved in-flight stage: refuse unsafe continuation. Safe V1 fallback is only existing explicitly allowed behavior. | `workflow/state.py`, `workflow/orchestrator.py::resume`, `workflow/context_lifecycle.py::fallback_allowed` | No dispatch, widened scope, duplicate mutation or reset charge; distinguish uncertain fault from clean boundary. |
| Fresh feature or agent host: explicit checked repository facts may help; no automatic inherited state, historical approval or turn history. | ADR-004/005; `integration/contracts.py`, V5 `require_current`, V4-02 | Direct repository/V5 baseline, current and stale locator controls, unchanged public API. |
| Detected credential in initial request or new normalized plan: refuse before publishing either object; valid content stays exact. A recognized contaminated active checkpoint may not enter execution. | `.ai-factory/RULES.md`, ADR-004; `FeatureSession.start`, `MinimalWorkflowOrchestrator._plan_stage`, and V3 `start` | Initial CLI denial has zero sends and no route/checkpoint. Plan denial retains booked PLAN usage but no plan or review gate and no later send/check/edit. Cover normal and strict resume, terminal inspection, and cancel precedence; audit diagnostics and existing review capability separately. |
| Cost and readiness are separate from correctness. | Original Request measurement rules; existing benchmark/journal paths | Whole-task paired local cost, source/check oracle and exact outcome. Estimator, scripted usage and paid provider/certification evidence remain separate. |

## Architecture and Decisions

| Allowed memory evidence | Canonical source and retention |
|---|---|
| Accepted plan and outstanding tasks | Existing `FeaturePlan`/task state and continuation cursor; for development, the explicit plan index and reviewed repository state. Task `DONE` and `outcome_digest` are progress, not verification or source identity. |
| Verified milestone and failure summary | Existing typed `VerificationResult` plus mandatory fixture/current source proof; use bounded diagnostic projections and typed refusals. Never include raw tool output or reasoning. |
| Accepted decisions | Existing review binding and approved plan digest, plus ADRs or reviewed project records. No capability, raw approval token or authority transfer in a handoff. |
| Source revisions and provenance | Existing routed checkout/HEAD and current scoped path/span/revision witnesses; reprove against live source, admission and policy. No copied bodies, separate selector store, or substitution of an outcome digest for source proof. |
| Usage receipts | Existing provider journal and bounded checkpoint telemetry, read through `wl stats`/projections. Book nothing twice. |

- The list is the allowlist for handoff memory. Existing private execution control (leases, budgets, cancel and effect markers, authority binding) stays with its owner; it is not exportable artifact memory. No new persisted artifact type or snapshot is authorized here.
- Garbage collection: drop in-memory expansion with stage/process lifetime; scratch handoff candidates expire at experiment exit. Existing checkpoint size/telemetry limits and confirmed terminal `WorktreeManager.cleanup` own operational retention and archival. There is no automatic archive purge at HEAD; never delete an active checkpoint, related receipt or unrecognized temp/orphan as part of resume or this plan. A partial archive, missing state, or unconfirmed source remains read-only/unavailable under existing guards.
- Redaction: refuse detected credentials in new requests and normalized plans and refuse active execution from a known contaminated request or plan. Do not publish checkpoint contents as sanitized output. Existing plaintext review capability and legacy cancellation/archival preserve existing data; keep the full at-rest gate **NO-GO** rather than treating either as an exemption. Any independently confirmed diagnostic sink is another NO-GO row until resolved.
- Expansion: start with existing budgeted stage context, re-read only in the authorized current-task scope using live proofs and existing caps. A `ready` V2 pack is insufficient proof of complete required closure. Acceptance must check the actual required evidence and fail on missing or pruned anchors; stale artifact locators do not trigger widening. Do not persist any packs, tool transcripts or expansion receipts.
- Planning and refinement evidence: **31 tests passed** on the original archive and **31 passed** on `71dc295` across `test_state.py`, `test_feature_recovery_e2e.py`, `test_cli_parity.py`, and `test_workflow_context.py` (current run emitted warnings while cleaning old pytest temporary directories). Scripted V1/V2 CLI probes confirmed the request and model-plan canaries described above. These checks establish the baseline and defects. Candidate verification, independent-process acceptance, and the reconstructed-context benchmark have not run; external certification is out of scope.

## Phase Index

1. [Phase 1: Audit existing recovery](phase-01-existing-recovery.md) — Task 1
2. [Phase 2: Close the verified native admission gap](phase-02-checkpoint-admission.md) — Task 2
3. [Phase 3: Verify independent resume and reconstruction cost](phase-03-independent-resume.md) — Task 3
4. [Phase 4: Decide whether explicit handoff needs anything new](phase-04-explicit-handoff-gate.md) — Task 4

## Cross-Phase Dependencies

- Task 2 requires Task 1's normal-path reproduction of each admission defect. If either is already fixed on the execution base, verify that boundary and skip its edit.
- Task 3 requires Task 1 to freeze its oracle. Its baseline does not require Task 2; candidate parity and candidate retention require Task 2 when implemented.
- Task 4's fact audit depends on Task 1 only. Its optional paired follow-up requires the measurement setup from Task 3. Incorporate Task 2/3 dispositions in bundle closeout, with no dependency on a runtime change or successful benchmark for a fact-level NO-GO.

## Tasks

### Phase 1: Audit existing recovery
- [x] Task 1: Verify the recovery overlap and reproduce gaps ([details](phase-01-existing-recovery.md#task-1-verify-the-recovery-overlap-and-reproduce-gaps))

### Phase 2: Close the verified native admission gap
- [x] Task 2: Refuse sensitive requests and plans before persistence ([details](phase-02-checkpoint-admission.md#task-2-refuse-sensitive-requests-and-plans-before-persistence)) (depends on 1)

### Phase 3: Verify independent resume and reconstruction cost
- [x] Task 3: Demonstrate process-independent parity and bounded reconstruction cost ([details](phase-03-independent-resume.md#task-3-demonstrate-process-independent-parity-and-bounded-reconstruction-cost)) (depends on 1; candidate depends on 2)

### Phase 4: Decide whether explicit handoff needs anything new
- [x] Task 4: Close the separate fresh-task handoff decision ([details](phase-04-explicit-handoff-gate.md#task-4-close-the-separate-fresh-task-handoff-decision)) (depends on 1; measured follow-up depends on 3)

## Definition of Done

- Produce a verified same-feature reuse disposition, measured local reconstructed-context cost and explicit no-replay/refusal results at supported durable and uncertain boundaries.
- Verify both request and normalized-plan admission if the scoped change lands. Report broader raw-secret, parity, and cost verdicts separately without changing their acceptance thresholds.
- Record a grounded separate decision for fresh-task handoff and OMP-owned history. Leave new memory runtime and OMP mirroring disabled.
- Keep exact authoritative artifacts and separate implementation verification, matched internal benchmark evidence and external certification (out of scope). No release or paid-token savings claims from offline evidence.

## Execution Evidence

### Task 1 — recovery overlap and reproduced gaps

- Execution base confirmed: HEAD `71dc295f445b94aca4e4fd93638064e4077867a9`, tree `29e66ea21ee81f9833ae438874a598154c1c62ab`; V6-01 compiler remains explicit and unwired. No branch or governance changes.
- Baseline suites: **31 passed** with `PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider`, private `--basetemp`, in 1.25 s (`test_state.py`, `test_feature_recovery_e2e.py`, `test_cli_parity.py`, `test_workflow_context.py`). No provider or paid calls.
- Durable same-feature recovery is **ALREADY COVERED** by `FeatureSession`/`MinimalWorkflowOrchestrator`/`JsonCheckpointStore`/`FeatureService`: named cases cover review pause, spend retention, uncertain effect, corrupt/missing state, wrong checkout, cancel precedence, terminal idempotence and archive reads. `DONE` plus `outcome_digest` remains progress; a verified milestone still requires the required check and current source evidence.
- Reproduced admission gaps use a local `sk-`-shaped canary and a scripted transport on the `bug_fix` fixture (`--review`, strict and default modes):

| Lane | Mode | Exit | Sends | Route | Canary persisted | Gate |
|---|---|---|---|---|---|---|
| Request canary in description | V1 | 1 (`Feature request was rejected by the credential filter`) | 0 | 1 | yes | none |
| Request canary in description | V2 | 1 (`Retrieval query was rejected`) | 0 | 1 | yes | none |
| Normalized plan goal canary | V1 | 0 | 1 | 1 | yes | `review_pending`, plaintext token |
| Normalized plan goal canary | V2 | 0 | 1 | 1 | yes | `review_pending`, plaintext token |

- V3 comparison: `FeatureService.start` already rejects the same request shape under `invalid_request` with keyed replay ordering intact (existing `tests/integration/test_start.py` coverage); no native-equivalent refusal exists at HEAD.
- Separate, unchanged full-at-rest blockers: `ReviewGate` intentionally persists a live plaintext capability while pending; `_finalize_cancelled_locked` and archival can reserialize legacy bytes; diagnostics are unprobed. These remain NO-GO and are not exemptions.
- Decision: **ALREADY COVERED** for same-feature durable resume and source evidence; **GO** for bounded owner-local admission hardening covering the two reproduced boundaries (Task 2); **NO-GO** for a new artifact store, cross-feature runtime memory, OMP mirroring, or managed execution.

### Task 2 — bounded admission hardening

- Added `context.policy.contains_sensitive_text` as a shared predicate over `contains_secret` and `configured_secret_values`; empty configured values are absent and callers pass trusted variable names only.
- `FeatureSession.start` refuses `ConfigError("sensitive_request")` after operator config load and before `WorktreeManager`, leaving no route, worktree, checkpoint, journal or provider.
- `MinimalWorkflowOrchestrator` gained keyword-only `secret_env_names`; `app.py::create_orchestrator` supplies the union of `DEEPSEEK_API_KEY` and the configured `llm.api_key_env`. `run_feature` and `run_simple` refuse before the first write; the normalized `run_simple` plan is checked before state assignment.
- `_plan_stage` iteratively inspects mapping keys and string leaves of `FeaturePlan.model_dump(mode="python")` with node/byte bounds, immediately after `parse_plan_response`. A detected credential finishes the V2 stage and attempt as `invalid_plan`, then raises `PlanValidationError`; `_drive` publishes the existing failed/`invalid_plan` terminal with settled usage and no plan or gate.
- Active `resume` checks the stored request and normalized plan after strict review precheck and terminal handling, before attempt closure, writes or dispatch, and raises `ConfigError("sensitive_checkpoint")`. `FeatureService` keeps mapping it to `configuration_rejected`; CLI cancellation and terminal reads remain available; legacy contaminated bytes are retained.
- Verification: `tests/cli/test_feature_recovery_e2e.py`, `tests/workflow/test_orchestrator.py`, `tests/integration/test_start.py`, `tests/integration/test_cli_parity.py` — **84 passed**; full `tests/integration` — **133 passed**. The one pre-existing V3 expectation that treated a credential-like generated plan as a hidden review gate was updated to the new fail-closed `failed` result with no gate. Final full offline suite: **1750 passed, 7 skipped**.
- Remaining separate blockers and limits unchanged: plaintext review capability, legacy cancellation/archival reserialization, diagnostics, and arbitrary unknown secrets. No full at-rest claim is made.

### Task 3 — independent process parity and reconstruction cost

- Added a scratch child driver (test-local only; no production or benchmark changes) that installs the fixture CLI seam and scripted gateway inside `sys.executable`, reconstructs only the response script from `ContentShadow`, and returns sanitized counters. Approval capability crosses an anonymous pipe; nothing is written to evidence files.
- Clean lanes are measured in continuous–independent–independent–continuous order. V1 `multi_file_feature` and `verify_then_repair` reach matching `success` outcomes; V2 `multi_file_feature` also matches. Across those arms, stage sequences, final bytes, oracle results, sends, first post-resume request bytes and local input estimates are equal, with exactly one PLAN send, no repeated patch effect, no persisted tool turns and zero unresolved charge.
- Local measurements (single run per lane, not a benchmark claim): V1 multi — pause checkpoint 2927 B, 5 sends, first resume request 2565 B / 919 estimated tokens, whole task 5093 estimated tokens, charge 70; V1 repair — 2828 B, 5 sends (stages plan/implement/verify/retry/verify with blocking verification), 2571 B / 921, 4840, 70; V2 multi — 2957 B, 5 sends, 2449 B / 881, 4692, 70. Cold independent resume process time 648–803 ms and in-process invocation 132–213 ms, including interpreter start. 115 targeted suite tests passed.
- Strict V2 `verify_then_repair` is an explicit **unavailable** parity arm: after the mandated broken `VALUE =` patch, the no-fallback V2 adapter refuses with `context_insufficient` in both continuous and independent lanes (2 sends, stages plan/implement, no retry, no verification, same broken bytes, same first-request estimate). This is a policy refusal, not a replay or hidden-host input; V1 remains the available repair baseline.
- V3 assertions reuse the scoped service: `FeatureService.resume` on the pause returns `review_pending` with zero additional dispatch, two `review_challenge` calls return the same existing token, and the existing single-use decision suites still pass.
- Scratch crash lane: the child was killed while a durable `llm_call` pending effect and open IMPLEMENT attempt were readable. A fresh process resumed with **0 sends**, left target bytes unchanged, closed the attempt as interrupted, returned `unresolved_effect` for inspection, and retained the unresolved charge (1132 booked tokens) without releasing it. Existing injected applied-patch, verification-publication, corrupt, wrong-checkout, cancelled and archived cases remain covered by the suite.

### Task 4 — fresh-task handoff decision

- Fact lane used a read-only strict `Repository` over the packaged `dev_auth` fixture and a scratch copy relocated under `src/` for the V5 record checks. The checked-in `auth/routes.py` layout cannot enter V5 projection or extraction at all: both return `invalid_input` because the committed V5 scope accepts only `src/` or `tests/` paths. This is a scope-contract refusal, not missing evidence about the source.
- On the relocated scratch copy, `project_record` for `handle_login` produced a verified symbol record (1,031 wire bytes); `decode_record` plus `require_current` in a fresh caller reproduced it as verified. `extract_evidence` found the `auth.routes.handle_login` declaration and static imports, but no test association because the scratch import root no longer matches the fixture's `auth.session` text. The checked-in fixture's test relation remains evidenced by `tests/test_session.py` and the frozen direct-composition baseline.
- Negative controls: raw newline drift → `evidence_stale`; relocation of the declaration → old record `evidence_stale` while a new selector re-discovers the symbol; host read-filter denial → `evidence_unknown`; tampered source digest → `evidence_stale`; unrelated checkout → `scope_unavailable`. No locator widened scope or substituted a fresh positive for a stale record.
- Direct composition already answers the fresh-task question: strict V1/V2 packing over the checked-in fixture delivers the anchor, import/use and target relation, and `tests/workflow/test_stage_context_packages.py::test_baseline_stock_v2_positive_anchor_and_import_closure` passes. Required suites (`test_projection.py`, `test_extraction.py`, `test_dev_eval.py`, `test_dependency_coverage.py`, plus the frozen baseline) — **85 passed**.
- Decision: **ALREADY COVERED / NO-GO** for adding a prior-artifact handoff, record importer, store, or OMP history bridge. A declaration record does not attest the import/use/test edges, and the checked-artifact arm cannot represent this fixture without an unauthorized relocation. The gated 15% paired comparison is inapplicable; no provider, release or certification claim is made.
