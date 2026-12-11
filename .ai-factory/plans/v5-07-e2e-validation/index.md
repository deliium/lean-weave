<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: V5 Internal Knowledge Quality and Cost Evaluation

Plan ID: `v5-07-e2e-validation`  
Mode: ultra  
Branch: `main` (existing checkout)  
Created: 2026-12-11  
Planning-audited HEAD: `00c9e747b7a842150adb645883450525db77c48a` (tree `1e8c8fa8a2a9876dfcc8a9e68c61407e78d7e509`)  
Known delta to execution HEAD: the committed V5-06 bundle plus its 2026-12-11 patch only; re-audit paths if execution HEAD moves again.  
Status: **Complete — audited `ALREADY COVERED`; runtime change and store rollout `NO-GO`; workflow-savings claim `UNAVAILABLE`; internal evidence only.**

## Capability Inventory and Overlap Map

| Disposition | Capability and overlap | Current evidence |
|---|---|---|
| **Implemented / reuse** | V1 workflow, public clients and approval authority | [ADR-001](../../adr/ADR-001-component-boundaries.md), [ADR-002](../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md), [ADR-004](../../adr/ADR-004-context-isolation-and-state.md), [ADR-005](../../adr/ADR-005-optional-external-client-protocol-adapters.md). Under `src/lean_weave/`, `app.py::create_orchestrator`, `workflow/session.py::FeatureSession`, `schemas/models.py::FeatureState`, `contracts/state_store.py::StateStore`, `workflow/state.py::JsonCheckpointStore`, `executor/approval.py::ToolApproval`, `worktree/manager.py::WorktreeManager` and `integration/service.py::FeatureService` compose one authority. Exercise `tests/workflow/`, `tests/integration/test_cli_parity.py` and `tests/adapters/mcp/test_parity.py`. |
| **Implemented / reuse** | V2 checked index/retrieval/packer/cache and dependency gates | `code_index/index.py`, `context/retriever.py::ContextRetriever`, `context/packer.py::ContextPacker`, `context/dependency_coverage.py::DependencyAnalyzer`, `context_cache/`, `workflow/context_lifecycle.py::WorkflowContextAdapter`, and `config/models.py` (under `src/lean_weave/`). V1 remains default; V2, dependency coverage and cache are explicit options. `tests/retrieval_dependencies/` and `tests/workflow/test_context_lifecycle.py` verify delivered spans, refusal and fallback. |
| **Implemented / reuse** | V5-01/02 explicit records and deterministic evidence | [V5-01](../v5-01-knowledge-contracts/index.md), [V5-02](../v5-02-evidence-extraction/index.md). `src/lean_weave/knowledge/{contracts,projection,extraction}.py`: `KnowledgeRecord`, `project_record`, `require_current`, `extract_evidence`. Checked source is authority; verified syntax, inferred relations and unsupported behavior are distinct. `tests/knowledge/test_extraction.py` includes real source/test/config evidence. |
| **Implemented / NO-GO for rollout** | V5-03 prior-observation store, overlapping direct reproof | [V5-03](../v5-03-knowledge-store/index.md), `src/lean_weave/knowledge/store.py::KnowledgeStore`, `tests/knowledge/test_store.py`, `benchmarks/knowledge_store.py`. A retained hit still reproves the live scope; the historical absolute warm/cold/refresh timing gates missed, despite correctness passing. |
| **Missing by design / reuse alternatives** | V5-04 joined retrieval, V5-05 generated focus docs | [V5-04](../v5-04-knowledge-retrieval/index.md) and [V5-05](../v5-05-focus-docs/index.md) closed with audited NO-GOs. Direct extraction and authored guides are the actual paths. V5-04 recorded local estimates 645 baseline and 673 best replacement; these are not model usage. `tests/knowledge/test_retrieval_compat.py` proves non-invocation by tested V1/V2 workflows. No shipped V5-on workflow, client, packer or retrieval consumer to pair at HEAD. |
| **Implemented / audited NO-GO** | V5-06 maintenance closure | [V5-06 bundle](../v5-06-knowledge-maintenance/index.md) is committed at execution HEAD `b6af9ca` with status `Complete — audited ALREADY COVERED / runtime NO-GO`, and its 2026-12-11 patch reconciled the earlier pending prose. Task 1 still verifies its external `binding.json`, `mutation.json` and `cost.json` receipts against bound digests. Its unequal-scope cost comparison is ineligible for V5-07 metrics. |
| **Implemented / reuse with measurement limits** | Offline packaged benchmark, usage journal, prior internal parity | [ADR-003](../../adr/ADR-003-llm-provider-deepseek.md), `src/lean_weave/benchmark/{runner,offline,results}.py`, `src/lean_weave/metrics/{jsonl,analytics}.py` and `src/lean_weave/workflow/stats.py`. [V3-02](../v3-02-integration-api/index.md), [V3-03](../v3-03-mcp-server/index.md), [V3-04](../v3-04-opencode-integration/index.md), [V3-05](../v3-05-pycharm-integration/index.md), [V3-06](../v3-06-client-security/index.md), [V3-07](../v3-07-e2e-validation/index.md), and [V4-09](../v4-09-release-validation/index.md) establish reuse procedures; historical passes cannot certify this SHA. Real Air remains unverified. |
| **Missing / conditional** | Current candidate-bound scorecard and installed/held-aside V5 evidence | Existing harnesses cover component checks, development fixtures and V1/V2 scripted parity. Need a clean source run, exact wheel evidence and genuine held-aside tasks. Current model-completion and provider-token comparisons are unavailable without an eligible V5 arm and authorized model evidence. A matched external probe, if needed, is evaluation work only. |
| **Out of scope** | New runtime, protocol/provider integrations and formal certification | [V3-01](../v3-01-langgraph-orchestrator/index.md) remains deferred; no agent, worker, optimizer, graph store or new host adapter. Preserve `benchmarks/release_evidence.py`, `benchmarks/release_blind_capture.py`, `benchmarks/release_blind_score.py` and `docs/v2-release-evidence.md`. |

**Decision at HEAD:** GO for the bounded offline internal evaluation and reuse of existing tools. **NO-GO for new runtime, store rollout, or a workflow savings claim.** No shipped consumer or verified missing runtime requirement was found. The audit may close as `ALREADY COVERED` or audited `NO-GO`. A reproducible unmet caller need belongs in a separately approved refinement.

## Original Request

Plan ID: v5-07-e2e-validation
Plan Title: V5 Internal Knowledge Quality and Cost Evaluation
Milestone: V5 — Verified Knowledge
Dependencies: v5-01 through v5-06 implemented as applicable

## Goal

Demonstrate that verified knowledge reuse lowers repeated analysis and improves or preserves completion quality.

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

1. Run clean offline source/installed-wheel tests with before/after snapshots and internal holdout separated from development cases.
2. Measure verified fact accuracy, stale claim rate, dependency completeness, docs usefulness, retrieval size, added maintenance cost and total task tokens.
3. Distinguish cached reuse vs semantic correctness, preserve refusal for incomplete facts.
4. No formal independent custodian needed; explicit internal evidence labels and held-aside tasks required for honest comparisons.
5. Document optional feature toggle and rollback, keep V1/V2 default policy unchanged absent approval.

## Verification and acceptance

- Green required offline suite; no incorrect verified facts, no dependency loss, no unsupported performance claims.
- Report cost per successful task with all amortized maintenance overhead where possible.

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

- Testing: yes — reuse required offline suites and candidate-bound internal controls.
- Logging: verbose — durations, counts, typed codes and digests only; no credentials, private case answers or prompts.
- Docs: yes — mandatory `/aif-docs` checkpoint at execution; clarify the existing optional caller path only if needed.
- Artifacts and prompts: English. Select this bundle by its explicit path on `main`.

## Roadmap Linkage

Milestone: "V5 - Verified Knowledge"  
Rationale: This is the requested V5 follow-on evaluation. The roadmap marks the milestone complete, but that is not evidence of V5-07 execution and the roadmap stays unchanged.

## Requirements Reconciliation

Authority: Original Request defines scope and experimental goals; accepted ADRs and [project rules](../../RULES.md) constrain authority/defaults. Committed code/tests establish actual behavior. Completed predecessor plans supply historical dispositions only. The request asks for measured V5 workflow value; at current HEAD there is no such arm, so component and compatibility evidence can support an audited NO-GO but not a positive model or billing claim.

| Supported combination | Source / decision | Verification evidence |
|---|---|---|
| V1 default, strict V2 opt-in, scoped V1 fallback only in V2 fallback mode on no relevant implementation source | ADR-002/004, `config/models.py`, `workflow/orchestrator.py`; V3 client paths reuse this authority | Tasks 1 and 3: native parity, strict refusal, fallback, review/worktree controls and knowledge tripwire. |
| Direct checked evidence; retained observation current/inferred; stale/missing/conflict/denied | V5-01–03, `docs/knowledge-records.md`; retained data carries no independent trust | Task 2: same scopes and expected answer; retain refusal controls and charge required refresh work to the serving arm. |
| Full delivered dependency/anchor interval versus missing/blocked material under budget | V2 dev oracle, ADR-004; metadata/attachment never substitutes for required source | Task 2: frozen dev gates and held-aside digest-covered intervals, no altered cap or baseline. |
| Authored guides, optionally accompanied by checked evidence offline | V5-05; no renderer, generated docs view or workflow toggle | Tasks 2 and 4: usefulness rubric and explicit caller opt-out; real `render.py`/`models.py` example in development. |
| Source tests versus exact non-editable wheel; internal held-aside versus development | Original Request items 1 and 4, V4-09 compatible offline recipes; formal V2 evidence has separate rules | Task 1: SHA/RECORD, before/after snapshots, disjoint split; record blockers for absent install/scorer. |
| Scripted whole-task usage, estimates, optional local completion, absent measured V5 usage | ADR-003, `benchmark/runner.py`, `metrics/models.py`, `docs/v3-readiness.md`; neither an implement/retry subtotal nor scripted usage is measured whole-workflow V5 use | Task 3: reconcile whole-workflow totals and maintenance amortization. Task 4 decides compatibility, reuse, rollout and savings separately. |

## Architecture and Decisions

- Reuse the artifact, test, benchmark, oracle and journal owners. Evidence goes under a private `/tmp/opencode` root. Any necessary glue is a disposable offline evaluator, not a new packaged benchmark or execution engine.
- Distinguish **verification of the plan/procedure** from **benchmark evidence from actual execution** and **external certification**. This planning run inspected inputs and validates bundle integrity only; it does not satisfy the required offline tests or produce benchmarks.
- **Execution conditions:** reconcile V5-06 for maintenance closure; provide a genuine internal held-aside cohort before scoring; use pre-provisioned lock-matched tooling and an exact installed wheel or obtain express approval for necessary provisioning. Validate what each executable and child process imports. Without those conditions, run eligible independent work and record affected claims as blocked. No MCP/IDE, provider, or package installation is required to begin the audit.
- Same SHA/config for matched controls except for the predeclared experimental input. Keep V1 default and V2 opt-in. V5 has no workflow flag: the optional local caller can stop using knowledge APIs; keep user settings, approvals, caches, state, and formal gates intact.

## Phase Index

1. [Phase 1: Freeze inputs and verify clean source and installed core](phase-01-freeze-and-offline-parity.md) — Task 1
2. [Phase 2: Measure fact quality, repeated analysis and retrieval](phase-02-facts-reuse-and-retrieval.md) — Task 2
3. [Phase 3: Check completion parity and account for task cost](phase-03-completion-and-accounting.md) — Task 3
4. [Phase 4: Decide internal readiness and verify rollback](phase-04-disposition-and-rollback.md) — Task 4

## Cross-Phase Dependencies

- Task 2's component controls require Task 1's bound source environment and their own pinned inputs. Held-aside comparisons also require Task 1's frozen split/scoring and Task 2's development checks. Neither waits for the installed lane.
- Task 3's compatibility lanes require Task 1's bound source environment. Its held-aside manual comparison also requires Task 1's freeze and Task 2's validated treatment, not completion of every Task 2 measurement.
- Task 4 requires a recorded disposition for each relevant lane in Tasks 1–3. `BLOCKED` and `FAIL` are sufficient to decide against the affected claim, without marking it verified. The ledger below records phase order, not a requirement that unrelated lanes pass first.

## Tasks

### Phase 1: Freeze inputs and verify clean source and installed core
- [x] Task 1: Freeze the candidate, test lanes and held-aside inputs ([details](phase-01-freeze-and-offline-parity.md#task-1-freeze-the-candidate-test-lanes-and-held-aside-inputs))

### Phase 2: Measure fact quality, repeated analysis and retrieval
- [x] Task 2: Score direct proof, retained observations, and delivered source ([details](phase-02-facts-reuse-and-retrieval.md#task-2-score-direct-proof-retained-observations-and-delivered-source)) (depends on 1)

### Phase 3: Check completion parity and account for task cost
- [x] Task 3: Replay compatibility and establish measurement eligibility ([details](phase-03-completion-and-accounting.md#task-3-replay-compatibility-and-establish-measurement-eligibility)) (depends on 1, 2)

### Phase 4: Decide internal readiness and verify rollback
- [x] Task 4: Apply the evidence gate and verify disable behavior ([details](phase-04-disposition-and-rollback.md#task-4-apply-the-evidence-gate-and-verify-disable-behavior)) (depends on 1, 2, 3)

## Definition of Done

- Candidate-bound offline source/installed results, before/after identities, and genuinely separated held-aside results are recorded or explicitly blocked; readiness requires green required lanes.
- Zero incorrect verified facts, stale authoritative deliveries, dependency/anchor loss, or authority regressions for any positive disposition. Existing development gates stay unchanged.
- Retrieval size, docs usefulness, repeated work, maintenance, completion, usage and cost per successful task are supported by actual measurements or labeled unavailable with reasons and scope.
- Optional local-use and rollback behavior are verified. The decision follows the evidence, and external certification and provider savings are not implied.

## Execution Outcome

Candidate: `b6af9ca4d7bf97b1164d6d31c3c5cb28725d8958` (tree `3e4ceb7725290adefa63edd3b9b6c9c94e0f923e`). External evidence root: `/tmp/opencode/lw-v507.o7Kj4R` (`manifest.json`, `disposition.json`, `SHA256SUMS`, receipts).

| Lane / claim | Result |
|---|---|
| Source clone, full offline suite | `PASS` — 1714 passed, 7 skipped, 0 failed |
| Source core lane (no `mcp` extra) | `PASS` — 12 passed |
| Installed wheel | `PASS` — wheel `sha256:61603ac8…`, 202 RECORD files reconciled, no `mcp`, benchmark `correct/oracle/pass`, knowledge positive+negative smoke pass |
| Held-aside fact cohort | `PASS` — 6 cases, disjoint IDs/source paths; 20/20 verified and 5/5 inferred observations matched, negative refusal matched, 0 stale authoritative deliveries |
| Warm reuse | Prior hit 25/25; warm p50 ~468 ms vs direct ~465 ms; no semantic work counter. Reduced-analysis claim: `NO-GO` |
| Store rollout | Correctness passed, absolute cold/warm/refresh ceilings missed (store decision `NO-GO`); overhead harness `GO` |
| Workflow compatibility | 54 scripted arms / 27 pairs; compare comparable with no failed gates; per-success task cost 45.5 scripted tokens, provider spend `$0`. V5 workflow arm: `UNAVAILABLE` |
| Docs usefulness | 4/4 deterministic answerability; human usefulness/time `UNAVAILABLE`; manual completion `UNAVAILABLE` |
| Rollback | 41 tests passed; owner-local `prune(keep_latest=0)` verified |
| V5-06 closure | External receipts re-hashed and accepted; `ALREADY COVERED / runtime NO-GO` |

Decision: **GO for the bounded offline audit only. ALREADY COVERED for the explicit V5 APIs/docs; NO-GO for runtime change, store rollout, reduced-analysis and workflow-savings claims.** External certification remains **OUT OF SCOPE**. The only tracked change is the opt-out/rollback clarification in `docs/knowledge-records.md`.
