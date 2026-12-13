<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Repeated-Operation Detection and Deterministic Substitution

Plan ID: `v7-04-intelligence-compilation`  
Mode: ultra  
Branch: `main` (existing; use the explicit bundle path with AI Factory consumers)  
Created: 2026-12-13  
Inspected HEAD: `171be165f775b543137dbf0ea983d5b58902389a`  
Inspected tree: `e1877f16ad89769f063f6c9e12a0e87bd01981ec`  
Status: audit executed 2026-12-13 at the inspected revision — plan verification PASS; REUSE EXISTING for all five families; NO-GO for new deterministic substitution; real cohort, benchmark and break-even NOT EVALUATED.

## Capability Inventory and Overlap Map

| Operation | Status and authoritative owner at HEAD | Existing overlap / limit |
|---|---|---|
| Repository analysis | **Implemented / reused.** V1 targeted AST indexing in `src/lean_weave/context/provider.py`; V2 checked `CodeIndex` in `src/lean_weave/code_index/index.py`, repository map in `src/lean_weave/repository_map/graph.py`, retrieval in `src/lean_weave/context/retriever.py`, and optional checkout-local facts in `src/lean_weave/context_cache/`. | V5 `knowledge/extraction.py::extract_evidence` and `knowledge/projection.py::{project_record,require_current,project_hit}` reuse checked facts for explicit metadata consumers. The V5 observation store remains rollout NO-GO. No missing repository analyzer shown. |
| Dependency lookup | **Implemented / reused.** V1 targeted imports; V2 checked static map and `src/lean_weave/context/dependency_coverage.py::DependencyAnalyzer` for bounded, opt-in packing proof. | V5 import/test facts are not delivery proof. V6 `src/lean_weave/context/stage_package.py::{compile_stage_package,require_current_stage_package}` can require stricter closure for an explicit caller and is unwired. A stock ready pack is not proof of exact closure; preserve `tests/retrieval_dependencies/test_dev_eval.py` and existing refusal/anchor behavior. |
| Error classification | **Implemented / reused** for supported diagnostics. `src/lean_weave/verify/checks.py::run_checks` captures capped diagnostics; `src/lean_weave/verify/runner.py::ApprovedChecksRunner` and `workflow/orchestrator.py::_verify_stage` own safe retry attribution and bounds. | V5 named `raise` spellings are static facts, not runtime classifications. A possible ambiguity after diagnostic truncation warrants a separate correctness investigation; no repeated LLM operation or safe new classification rule is proven. |
| Context packaging | **Implemented / reused.** V1 stage-scoped context remains default; `src/lean_weave/context/packer.py`, `packing_session.py`, `packing_gateway.py`, and `workflow/context_lifecycle.py::WorkflowContextAdapter` own opt-in V2 packaging, bounded expansion, and guarded wire delivery. | V6's explicit compiler was withdrawn from native delivery. Repeated `open_scoped` compositions before a first V2 tool round are a source-backed local work-count lead (`prepare_tool_stage`, `_build_round`, and `workflow/tool_loop.py::run_tool_loop`); there is no measured LLM substitution, avoidable latency, or safe elimination of the freshness check. |
| Verification preparation | **Implemented / reused.** `src/lean_weave/workflow/session.py::FeatureSession` selects and freezes operator-approved checks; `src/lean_weave/verify/runner.py::ApprovedChecksRunner.preflight` and `verify/checks.py::run_checks` bind the fixed check batch and isolation before execution. | Static test associations can aid inspection; they cannot authorize a check, replace required verification, or turn a failed check into a success. Keep existing registry, worktree, and effect guards. |
| Execution, state, accounting and client boundary | **Implemented / reused.** Native CLI goes to `FeatureSession`; clients use `src/lean_weave/integration/service.py::FeatureService` over the same session. The authoritative Python orchestrator, `FeatureState`, `contracts/state_store.py::StateStore` / `workflow/state.py::JsonCheckpointStore`, worktree registry, and `DeepSeekProvider` own execution. `metrics/jsonl.py` owns physical attempt evidence; `workflow/stats.py` and `wl stats` are read-only projections. | [V3-02](../v3-02-integration-api/index.md) and [V3-03](../v3-03-mcp-server/index.md) delivered service and optional MCP terminal review; [V3-04](../v3-04-opencode-integration/index.md) verified OpenCode with a scripted provider; [V3-05](../v3-05-pycharm-integration/index.md) delivered Air registration/protocol evidence. [V3-06](../v3-06-client-security/index.md) hardened scope, keyed contention and review/projection boundaries. [V3-07](../v3-07-e2e-validation/index.md) recorded historical readiness `UNKNOWN` with real Air unverified. |
| Optional hosts and workflow tools | **Implemented externally / conditional locally.** `docs/opencode.md` and `docs/air-in-pycharm.md` show host session, permissions and presentation over optional MCP stdio; `pyproject.toml` and `uv.lock` pin the MCP extra. `.ai-factory/references/v1-01-aif-methodology-reuse.md` and V6-04/05 plans delimit AI Factory artifacts and operator sequencing. | `docs/v4-execution-contracts.md` records OMP/Herdr execution limits. Host tooling can own its own coding actions, sessions or panes, not Lean Weave proofs, approvals, or token totals. No assumption of external API parity or managed execution. |
| Attributable recurring LLM demand and measured substitute | **Missing evidence; conditional future pilot only.** V7-01 reconciles attempt accounting; V7-03 owns candidate admission and comparison, and admitted none. | This is an evidence gap, not missing runtime functionality. No competing detector, store, runner, or telemetry owner. |
| New agents, compilers, or external certification | **Out of scope.** ADR-002 and the deferred `v3-01-langgraph-orchestrator` remain in force. | No LangGraph adoption, nested execution/optimization loop, self-modification, speculative hosted services, mandatory proprietary runtime, or changes to formal V2 release tooling. |

Accepted boundaries: [ADR-001](../../adr/ADR-001-component-boundaries.md) (components), [ADR-002](../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md) (orchestrator), [ADR-003](../../adr/ADR-003-llm-provider-deepseek.md) (provider), [ADR-004](../../adr/ADR-004-context-isolation-and-state.md) (context/state), and [ADR-005](../../adr/ADR-005-optional-external-client-protocol-adapters.md) (adapters). Unqualified package paths above are relative to `src/lean_weave/`.

**Decision:** GO for an audit with existing tools and bounded offline checks. **NO-GO** for tool synthesis and runtime edits: no verified missing operation with attributable recurring LLM cost and a matched parity/economics result. Unknown economics do not make this audit unexecutable.

## Original Request

Plan ID: v7-04-intelligence-compilation
Plan Title: Repeated-Operation Detection and Deterministic Substitution
Milestone: V7 — Evidence-Driven Optimization
Dependencies: v7-01-economic-baseline; v7-03-optimization-lab; V5 knowledge reuse

## Goal

Identify repetitive expensive LLM work and replace only verified stable operations with reusable deterministic tools or compact knowledge.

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

1. Start with recurring repository analysis, dependency lookup, error classification, context packaging and verification preparation.
2. Record occurrence frequency, fixed development cost, correctness coverage, invalidation triggers and break-even count.
3. Prototype one small rule/tool at a time, using existing AST or caches rather than introducing a separate compiler infrastructure.
4. Compare quality/cost of original vs substituted execution and reject uncertain or brittle replacements.
5. No arbitrary self-modifying code and no recursive optimization loop.

6. Enforce an economic break-even test that includes discovery, implementation, verification, maintenance and invalidation costs. Require proof that the proposed deterministic replacement is not already covered by existing V2/V5/V6 tools.
7. Decline tool synthesis if equivalent correctness, repeated demand or favorable total cost cannot be established; NO-GO is an accepted outcome.

## Verification and acceptance

- At least one evidence-backed substitution or documented NO-GO; no unsupported claims of algorithmic equivalence; safe rollback.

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
- Documentation checkpoint: record the audit disposition in this bundle. No product behavior or product docs change; route any later approved product documentation change through `/aif-docs`.
- Activation: audit only; no live provider dispatch, benchmark candidate run, dependency installation, branch/worktree creation for planning, or configuration edits.

## Roadmap Linkage

Milestone: "V7 - Evidence-Driven Optimization"  
Rationale: establishes whether compiling one repeated operation can improve whole-task economics without adding overlapping runtime ownership.

## Requirements Reconciliation

Authority: the Original Request sets scope and acceptance; `.ai-factory/RULES.md` and accepted ADRs govern ownership and behavior; committed code and tests establish current implementation. Completed plan evidence establishes only the measured or observed scope it records. The roadmap is a milestone pointer.

| Supported combination or decision | Source and reconciliation | Verification evidence |
|---|---|---|
| V1 default; existing V2 opt-in; exact-closure consumer uses checked proofs or refuses | ADR-002/004, V6-01, `src/lean_weave/config/models.py`, and the request agree. Preserve the existing narrowly scoped V1 fallback; no new bypass. | Native context lifecycle and dependency development tests; verify freshness, anchor coverage and refusal cases without changing gates. |
| Existing owner covers the verified operation | Request single ownership, V5 contracts/extraction, V6 stage compiler, and V7-03 intake agree: keep the owner. | Bind the checked-in dependency baseline; exercise positive coverage, blocked delivery and invalid digest/interval controls. Require each arm to meet the absolute anchors even if they agree with each other. |
| Insufficient demand, attribution, parity or cost → NO-GO | V7-01's eight scripted cells reconciled 18 sends and 252 scripted tokens, including negative controls; real cost and break-even remained `NOT EVALUATED`. V7-03 admitted no candidate (`verified_skip`, zero scheduled/matched), so it supplies no candidate contrast. | Check available receipt hashes against the recorded ones; distinguish a reported historical result from an inspected receipt. Use the same eligible started cohort for recurrence, whole-task cost and yield, with unknowns kept explicit. |
| Bounded gap with complete evidence → refinement boundary | Original Request and V7-03 intake agree that admission and execution require a separate decision. Invalidate on revision, proof/policy, approval, or cost/cohort drift. | Supply one existing owner and a proposed checked rule; compare full-task quality and cost; no production GO, synthesized tool, or auto-activation in this bundle. |
| Client consent versus plan approval | ADR-005 and completed V3-02–07 agree; host session/permission, provider usage and feature approvals have separate owners. | Inspect `tests/integration/test_control.py`, `tests/integration/test_cli_parity.py`, and `tests/adapters/mcp/test_parity.py`; no host launch or new protocol verification is required. |
| Evidence levels | Original Request and V7-01 closeout agree: internal plan verification is separate from real benchmark evidence and formal independent certification. | Label the audit `PASS`, `FAIL` or `INCOMPLETE`; real benchmark and break-even status (`NOT EVALUATED` on current evidence); and external certification (out of scope). Optional evidence absence can support a verified NO-GO; a failed or unavailable required check cannot complete a task. |

## Architecture and Decisions

- The only execution write target is this plan's index: append sanitized evidence and update task progress. No product API, telemetry schema, prompt template, storage, workflow, release tooling or external adapter is changed.
- The existing journal/checkpoint is the accounting source. Reconcile distinct observed sends with journal attempts where evidence permits; a dispatch label is not a reconciliation. Count failed attempts and retries once, exclude unresolved totals from complete claims, and do not treat budget estimates, subset counters or reporting rows as additional charges. An empty change list alone is not scope proof if Git observation failed.
- `.ai-factory/plans/v7-01-economic-baseline/index.md` and Phase 4 own historical baseline facts and yield-adjusted arithmetic; `.ai-factory/plans/v7-03-optimization-lab/index.md` owns the no-admission result. V5-01/V5-02 support explicit checked facts for audit reuse; V5-03's store and V6-01's compiler stay out of the native path.
- Compare only with a frozen, bounded contract and an approved existing execution path. Reuse AST/cache facts only while their live witnesses hold; never turn them into new source or action authority. If no case clears the gates, record NO-GO without creating a candidate receipt or dispatching a prototype.

## Phase Index

1. [Phase 1: Ownership and recurrence](phase-01-ownership-and-recurrence.md) — Tasks 1–2
2. [Phase 2: Parity and break-even](phase-02-parity-and-break-even.md) — Task 3

## Cross-Phase Dependencies

- Task 2 depends on Task 1: an occurrence must refer to a bounded operation with a known owner and behavior.
- Task 3 depends on Tasks 1 and 2: no parity or economic decision without checking overlap and provenance.

## Tasks

### Phase 1: Ownership and recurrence

- [x] Task 1: Confirm existing ownership ([details](phase-01-ownership-and-recurrence.md#task-1-confirm-existing-ownership))
- [x] Task 2: Bound and count attributable demand ([details](phase-01-ownership-and-recurrence.md#task-2-bound-and-count-attributable-demand)) (depends on 1)

### Phase 2: Parity and break-even

- [x] Task 3: Decide from parity and total cost ([details](phase-02-parity-and-break-even.md#task-3-decide-from-parity-and-total-cost)) (depends on 1, 2)

## Audit Evidence

### Execution Context (2026-12-13)

- **Evidence revision:** `git rev-parse HEAD` = `171be165f775b543137dbf0ea983d5b58902389a`; tree = `e1877f16ad89769f063f6c9e12a0e87bd01981ec`; branch `main` (ahead of `origin/main` by 11 commits). This equals the revision and tree recorded in the plan header, so the Task 1 drift gate does **not** trigger and no ownership/acceptance decision changes.
- **Working tree:** before and after execution, only the three untracked files of this plan bundle. No source, test, config, ADR, lock, release-tooling or user-state byte changed; no evidence directory was created.
- **Read-only scope honored:** no provider dispatch, fixture/benchmark workflow, instrumentation, home-directory search, raw log/transcript read, install, branch/worktree creation or configuration edit. V7-01's retained external receipts were not opened; only its committed closeout was read (per the plan's "do not search home directories" rule).
- **Plan bundle digests before execution:** `index.md` `38e5ca98f41eb1559b3974cac0469e6dde72bbb1467197013e54ffc7526ee3a8`; `phase-01-ownership-and-recurrence.md` `f199c5dd9e2ce08cdb6cc128f4b62de978829fc061525024b99de6d27d72685b`; `phase-02-parity-and-break-even.md` `7bef2abbcbc44ff63571b2521d9895dffccf10c23c6f0f14222a7f363711f917`.
- **Local checks:** three required offline pytest invocations plus one targeted four-test confirmation, with `-m 'not network'` and `DEEPSEEK_API_KEY` unset. Observed local wall time ≈ 9.3 s total against the 300 s/180 s plan caps; zero paid calls.

Input provenance (read-only, tracked, verified at this revision):

| Input | SHA-256 | Evidence class / limitation |
|---|---|---|
| `.ai-factory/plans/v7-01-economic-baseline/index.md` | `5565ef3d57dfed3b81b45361827e4eab07edb01e3e9b5175fc5b5f04e0c10ba9` | Prior offline scripted audit: 8 cells, 18 sends, 252 scripted tokens; real ratios withheld (`no_verified_success`, `billing_unavailable`). External receipts not rehashed. |
| `.ai-factory/plans/v7-03-optimization-lab/index.md` | `9e3477c1d6ef223b378c6e8622425ccf7d7e2b6d689daf9f9a268faa5048cee5` | Prior audit closeout: `no_go` intake, `verified_skip`, zero scheduled/matched; executed at earlier HEAD `1cebcafd…`, so cited as reported prior evidence, not re-executed. |
| `.ai-factory/RULES.md` | `e7865ec78844d923069e5bf73e5dd1b4f303fc0fc4fd4595a7b720921d3bb337` | Binding ownership/default/permission rules. |
| `tests/retrieval_dependencies/dev_baseline.json` | `8358c2d684f984edbecc4511316795bd5d43e45abfe4682f785b6345e909b39f` | Frozen dependency baseline consumed by the native V1/V2 comparison. |
| `tests/retrieval_dependencies/dev_cases.py` | `c5338a2d76f328dfc192cf383948b31f8fafe498eb3b5831c36ce287d8281555` | Development cases; not a real-demand or cost input. |

V7-03's recorded input digests (`v7-01` `5565…`, `v7-02` `64e1…`, `RULES.md` `e786…`) match the current bytes, so its audit inputs did not drift even though HEAD moved. Its own claims remain reported evidence.

### Task 1 — Confirm Existing Ownership

| Family | Native owner + entry point (source path) | Activation / boundary | Documented external overlap | Correctness checks and proofs | Invalidators | Classification |
|---|---|---|---|---|---|---|
| Repository analysis | `context/python_index.py::extract_python_facts`, `PythonIndex.lookup/one_hop`; `context/retriever.py`; V2 `code_index/index.py`, `repository_map/graph.py`, `context_cache/` | V1 strict bounded scan is default; V5 reuses facts via lazy `app.py::create_retrieval_provider`/`knowledge`; index/cache are explicit (`cache.enabled=false`, `wl index`/`wl cache`) | Optional hosts/sessions in `docs/opencode.md`, `docs/air-in-pycharm.md`; they own their own actions, never Lean Weave membership/proofs | No-follow admission, ignore/credential policy, AST extraction without import, provenance; checkout identity + source/policy/extractor revisions + generation/epoch + task scope | Revision, ignore/policy, extractor version, index generation, cache epoch, task scope | `implemented/reused` |
| Dependency lookup | `context/dependency_coverage.py::DependencyAnalyzer` (L1/L2 packing proof); `repository_map` import graph; V6 `context/stage_package.py::{compile_stage_package,require_current_stage_package}` | `dependency_coverage.enabled=false` by default; V6 prototype is unwired with no default CLI/workflow hook | V5 import/test facts are metadata, not closure proof; `tests/retrieval_dependencies` gates preserved | Unique unconditional imports/top-level definitions, typed uncertainty, delivery-time reproof against original read universe | Analyzer contract/revision, policy/extractor, exact relationship or delivery receipt, approved scope | `implemented/reused` (native closure opt-in; V6 prototype out of native path) |
| Error classification | `verify/checks.py::run_checks`; `verify/runner.py::{preflight_checks,ApprovedChecksRunner}`; `workflow/orchestrator.py::_verify_stage` | V1 default for operator-approved checks; workspace-code checks require injected `IsolationBackend`; no LLM verify | V5 named `raise` spellings are static facts, not runtime classification | Capped diagnostics, fixed check batch, preflight approval/isolation, retry attribution, effect guards | Approval/check registry, isolation backend, diagnostic truncation, stage policy/budget | `implemented/reused` |
| Context packaging | `context/packer.py::ContextPacker`; `packing_session.py`; `packing_gateway.py`; `workflow/context_lifecycle.py::WorkflowContextAdapter` (`prepare_tool_stage`, `_build_round`, `open_scoped`) | `context.workflow_mode="v1"` default; packing `cli_default=false`; V2 opt-in; guarded DeepSeek wire | V6 explicit compiler withdrawn from native delivery and unwired | Revision-checked units, dedupe, independent section/request caps, expansion receipts, delivery-time freshness | Revision/witness, policy, approval, budget, delivery receipt | `implemented/reused` |
| Verification preparation | `workflow/session.py::FeatureSession`; `verify/runner.py::ApprovedChecksRunner.preflight`; `verify/checks.py::run_checks` | V1 default; checks come only from the operator registry, never YAML authority | V5 static test associations can aid inspection but cannot authorize a check | Frozen approval/check registry/worktree, fail-closed preflight, no LLM, unchanged effect guards | Operator approval, registry, worktree scope, isolation availability | `implemented/reused` |

V5 `knowledge/extraction.py::extract_evidence` and `knowledge/projection.py::{project_record,require_current,project_hit}` are shared fact/interchange consumers, not new analyzers; the V5-03 observation store is explicit-only and remains rollout NO-GO. V6 `context/stage_package.py` requires approved read scope and requested absences but has no native activation. No native callable or action authority was found missing.

**Residual result:** all five families are `implemented/reused` with traceable owners, boundaries and invalidators. The only `missing` item is attributable recurring LLM demand plus a measured substitute (iteration 1's evidence row); that is an evidence gap, not missing runtime functionality. No bounded counterexample justifies a new tool, compiler or store.

**Task 1 verification:** `tests/retrieval_dependencies/test_dev_eval.py`, `tests/knowledge/test_extraction.py`, `tests/verify/test_checks.py` → **46 passed** in 7.11 s, no failures or skips. Targeted confirmation of the four named controls → **4 passed** in 0.46 s, including the non-skipped `test_frozen_baseline_matches_live_suite_when_present`, the `imported_class_call_annotation` candidate arm, the full-interval/digest refusal and the blocked-delivery zero-coverage control. No runtime file changed.

### Task 2 — Bound and Count Attributable Demand

A real counting window/scope/eligibility rule cannot be frozen because no expressly approved real cohort exists. The plan's denominator rule is therefore recorded as the method and left unpopulated: one independently identified eligible **started** feature counts once (including unsuccessful and in-flight starts); proven non-starts and unknown starts stay outside the denominator; within starts each feature is `present`/`absent`/`unknown`; a complete nonempty cohort uses the interval `[present/started, (present+unknown)/started]`.

| Family (operation and version) | Evidence class, revision, digest | Known starts / non-starts / unknown | present / absent / unknown | Confirmed repeat count and rate bounds | Verified successes / quality | Reconciled sends / attempts | Cost coverage | Invalidators | Disposition |
|---|---|---|---|---|---|---|---|---|---|
| Repository analysis (V1 scan + V2 index/map/cache, HEAD `171be16…`) | No real cohort (`no-cohort`); method bound to `dev_baseline` `8358…` + `dev_cases` `c533…`; V7-01 `5565…`, V7-03 `9e34…` | NOT EVALUATED | NOT EVALUATED | NOT EVALUATED | Unknown (V7-01 withholds real ratios as `no_verified_success`) | Scripted only: 18 sends / 18 attempts across 8 cells, not attributable to this family; V7-03 0 / 0 | Unavailable (scripted tokens only; `billing_unavailable`; no real prices) | Revision/policy/extractor/index generation/cache epoch/task scope/cohort drift | NOT EVALUATED — `no-cohort`; cannot authorize synthesis |
| Dependency lookup (opt-in `dependency_coverage`, HEAD `171be16…`) | No real cohort; dependency fixtures are correctness controls only | NOT EVALUATED | NOT EVALUATED | NOT EVALUATED | Unknown | Same scripted subtotal; no family attribution | Unavailable | Analyzer/policy/approval/delivery-receipt or cohort drift | NOT EVALUATED — `no-cohort` |
| Error classification (`verify/checks.py` + `ApprovedChecksRunner`, HEAD `171be16…`) | No real cohort; only fixture diagnostics | NOT EVALUATED | NOT EVALUATED | NOT EVALUATED | Unknown | Same scripted subtotal; verification sends are 0 by fixture design | Unavailable | Check registry/approval/isolation/diagnostic truncation/cohort drift | NOT EVALUATED — `no-cohort` |
| Context packaging (V2 packer/session/gateway, HEAD `171be16…`) | No real cohort; V6 compiler is unwired and not counted | NOT EVALUATED | NOT EVALUATED | NOT EVALUATED | Unknown | Same scripted subtotal; no operation-level send identity | Unavailable | Revision/witness/budget/receipt policy or cohort drift | NOT EVALUATED — `no-cohort` |
| Verification preparation (`FeatureSession` + preflight, HEAD `171be16…`) | No real cohort | NOT EVALUATED | NOT EVALUATED | NOT EVALUATED | Unknown | Same scripted subtotal; no verification sends | Unavailable | Operator approval/registry/worktree/isolation or cohort drift | NOT EVALUATED — `no-cohort` |

Accounting walk and controls:

- **Scripted receipts (reported, not a real occurrence):** V7-01's committed closeout records 8 cells, 18 attempts, 18 sends, 252 scripted tokens, 8/8 expected outcomes and zero freeze mismatches; `verify_then_repair` reports 70 scripted tokens per variant and `budget_exhaustion` a proven zero sends with null native usage. These are fixture controls, never eligible started features.
- **V7-03:** `verified_skip` with zero scheduled and zero matched; it supplies no candidate contrast. Its recorded input digests match the current bytes, so no input drift is observed; only its run was not repeated.
- **Retry counting:** the `verify_then_repair` cell keeps one retry inside one started feature/cell; one feature's retry adds no independent occurrence. Failed attempts and retries enter total cost once.
- **Unknown attribution:** with `p` present and `u` unknown in a complete cohort of `n`, only the upper bound `(p+u)/n` may include unknowns; an unknown never becomes an observed occurrence.
- **Bad digest / partial coverage:** `test_coverage_requires_full_interval_and_matching_digest` and `test_blocked_undelivered_fragments_score_zero_coverage` affirm that partial-interval, wrong-digest, or blocked deliveries fail the absolute anchor gate and cannot claim coverage; such evidence is rejected rather than counted.
- **Minimum demand:** two independent real features with the operation present would be the minimum for repeat demand; zero real features are available, so no minimum is met.
- **Cost coverage:** the scripted lane reconciles sends to distinct finalized attempts (18/18 as recorded), but the committed closeout does not expose a separate unresolved count and has no approved billing/valuation or real cohort; observed subtotals remain partial. Unresolved attempts or count mismatches would make a claim incomplete, not zero.
- **Fixed and recurring cost:** no candidate implementation/fixed cost exists (nothing was built); this audit's local check time is ≈9.3 s. Agent token cost is not separately metered, so only the local resource observation is recorded as discovery cost.

**Task 2 verification:** `tests/test_metrics_analytics.py`, `tests/test_cli_stats.py` → **9 passed** in 1.17 s. The audit keeps `present`, `absent` and `unknown` distinct, preserves retry-once accounting, and records optional real evidence as `NOT EVALUATED` (`no-cohort`); the correctly recorded absence of optional real evidence does not block this task. No journal schema, classifier or telemetry store changed.

### Task 3 — Decide from Parity and Total Cost

**Reuse elimination (step 1):** every family resolves to an existing owner at this revision (Task 1 table). The frozen `dev_baseline` comparison and the `imported_class_call_annotation` candidate arm are consumed only as native correctness controls: both arms must satisfy each mandatory anchor interval and source digest before they are compared. That establishes covered behavior for the tested contract, not equivalence to arbitrary model output and not a financial win.

**Residual (step 2):** no bounded residual survives. A future pilot would need one exact owner path, one AST/cache rule, a predeclared finite input contract with result identity/provenance/anchors/typed uncertainty/refusal, unchanged downstream verification, paired frozen evidence, exact parity across ordinary and adversarial inputs, and an explicitly approved refinement before any source edit. None is present; no candidate run or activation is authorized.

**Break-even model (step 3):** with no candidate arm, `F_replacement`, `v_replacement`, `y_replacement` and `H` cannot be frozen. `D` and `G` are therefore unmeasured rather than zero, and the disposition is `NOT EVALUATED`; this does not authorize synthesis.

| Operation | Original / candidate evidence IDs | Correctness coverage and gaps | Eligible starts and verified successes per arm | Fixed cost components | Recurring cost bounds | Horizon `H` | Eligible demand bound | Break-even count | Decision / reason |
|---|---|---|---|---|---|---|---|---|---|
| Repository analysis | Original: `context/python_index.py`, `context/retriever.py`, V2 index/map/cache; Candidate: none | Offline checks pass; no real-task quality sample; no parity claim beyond tested contract | NOT EVALUATED / NOT EVALUATED | None added | Unmeasured | Not frozen | NOT EVALUATED (`no-cohort`) | NOT EVALUATED | `REUSE EXISTING` — `covered` |
| Dependency lookup | Original: `DependencyAnalyzer`, V2 map, unwired V6 prototype; Candidate: none | Frozen baseline + refusal/anchor controls pass; no real-task sample | NOT EVALUATED / NOT EVALUATED | None added | Unmeasured | Not frozen | NOT EVALUATED | NOT EVALUATED | `REUSE EXISTING` — `covered` |
| Error classification | Original: `run_checks`, `ApprovedChecksRunner`, `_verify_stage`; Candidate: none | Diagnostic/preflight checks pass; truncation ambiguity remains a separate question | NOT EVALUATED / NOT EVALUATED | None added | Unmeasured | Not frozen | NOT EVALUATED | NOT EVALUATED | `REUSE EXISTING` — `covered` |
| Context packaging | Original: `ContextPacker`, `PackingSession`, `PackingGateway`, `WorkflowContextAdapter`; Candidate: none | Lifecycle/comparison checks pass; V1 default preserved; no real-task sample | NOT EVALUATED / NOT EVALUATED | None added | Unmeasured | Not frozen | NOT EVALUATED | NOT EVALUATED | `REUSE EXISTING` — `covered` |
| Verification preparation | Original: `FeatureSession`, `preflight`, `run_checks`; Candidate: none | Required checks pass; approvals/worktree/effect guards unchanged | NOT EVALUATED / NOT EVALUATED | None added | Unmeasured | Not frozen | NOT EVALUATED | NOT EVALUATED | `REUSE EXISTING` — `covered` |

Manual controls (recorded, no candidate code invoked):

- **Anchor failure under symmetric removal:** starting from both arms satisfying the expected interval and digest, removing the same required interval from both hypothetical observations keeps pairwise equality true, but `interval_fully_covered` fails the absolute anchor gate and the overall comparison therefore fails. The passing `test_coverage_requires_full_interval_and_matching_digest` demonstrates the gate; a blocked arm has no delivered source evidence even if it emitted map metadata.
- **Strict threshold:** with `y_original = y_replacement = 1`, `v_original = 4`, `v_replacement = 2`, `F_original = 0`, `F_replacement = 10`, then `D = 2` and `G = 10`. Demand `h = 5` gives `h*D = G = 10` (equality, not savings); `h = 6` is the first strict savings horizon. Arithmetic alone does not admit a candidate.
- **Yield loss:** keeping recurring costs 4 and 2 but setting `y_original = 1` and `y_replacement = 1/4` gives `v/y` of 4 vs 8, so `D = -4`: the lower cost per attempt cannot justify the replacement. Zero yield, missing maintenance/invalidation cost, or no approved common valuation yields `NOT EVALUATED`.
- **Overlap/parity:** an existing-owner overlap or a failing parity control blocks a candidate even when the arithmetic is complete and favorable.

**Disposition:** `REUSE EXISTING` for all five families. Overall decision: **NO-GO** for new deterministic substitution, tool synthesis or a repeated-operation compiler on current evidence; the one unresolved item is attributable real demand with a measured substitute, which is an evidence gap and a candidate for a separately approved refinement, not this plan's implementation. No candidate receipt, dispatch or activation was created.

**Task 3 verification:** `tests/benchmarks/test_results.py`, `tests/benchmarks/test_workflow_context.py::test_comparison_keeps_missing_usage_explicit`, `tests/workflow/test_context_lifecycle.py` → **16 passed** in 0.53 s, including explicit preservation of missing usage. `git status --short --untracked-files=all` shows only this bundle, with `index.md` the sole edited audit/progress file; phase-file bytes remain `f199…` and `7bef…`. **Plan verification PASS**; real benchmark and break-even **NOT EVALUATED**; external release certification **OUT OF SCOPE**; runtime unchanged.

**Rollback:** remove this `## Audit Evidence` section and clear the three progress entries/status line with approval. No user data, cache, state, product path or configuration is affected; the V5 store and V6 compiler dispositions remain intact.

**Documentation checkpoint:** audit-only outcome recorded in this bundle. No product behavior changed, so no `/aif-docs` change is made; any later approved product documentation change routes through `/aif-docs`.

### Limitations and Gaps

- **External receipts not rehashed:** V7-01's retained `freeze-v2.json` / `reconciliation.json` were not opened, because the plan forbids searching home directories and the copies live outside the repository. Their digest lines are cited from the committed closeout as reported historical evidence only.
- **Per-cell send detail:** the committed V7-01 closeout exposes 18 sends / 18 attempts in total and 70 scripted tokens per `verify_then_repair` variant, but not the plan's stated "five scripted sends per variant". That per-cell figure lives only in the unopened reconciliation receipt and is therefore unconfirmed; the committed test requires a positive, reconciled send count and does not pin the value to five.
- **Prior-revision evidence:** V7-03 executed at HEAD `1cebcafd…`, not this revision. Its recorded input digests still match current bytes, so no input drift is observed, but its run was not repeated.
- **No real cohort or billing:** recurrence, whole-task recurring cost, `D`, `G`, eligible demand and break-even remain `NOT EVALUATED`; `NOT EVALUATED` is not observed zero.
- **Known unrelated risk:** diagnostic truncation can make a classification ambiguous. That is a separate correctness question and is not evidence for a new repeated-operation tool.
- **V7-01 source binding:** `benchmark.conditions.SOURCE_PATHS` omits `tests/`; V7-01 already records this and binds test bytes separately. Changing it would move the frozen digest, so it was left untouched.

## Definition of Done

- Five operation families have traceable owners, overlap, proof and invalidation boundaries, and observed frequency/cost or explicitly unknown values.
- Record at least one bounded, evidence-backed substitution or a reasoned NO-GO. The current execution scope is the audit-only route. Any unexpected pilot opportunity requires approved refinement.
- Document whole-task break-even and rollback conditions, verification results and limitations, and the documentation checkpoint. A passing audit does not establish savings, real benchmark readiness, or release certification.
