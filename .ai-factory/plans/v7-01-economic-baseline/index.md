<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Whole-Task Economic Baseline and Telemetry Audit

Mode: ultra  
Plan ID: `v7-01-economic-baseline`  
Branch: `main` (existing; pass this bundle's explicit path to AI Factory consumers)  
Created: 2026-12-13  
Status: **Ready for offline audit and verification; runtime NO-GO; real cost and break-even NOT EVALUATED.**

## Capability Inventory and Overlap Map

Inspected current HEAD `a7dd15be09abc0a07d87473655afdc5f172b0ba6`, tree `7a3a79d6c3f4cdddbfe0228acf2db172984f4bda`. The initial code audit was at `d5571cab29c9d5dde1fac537c49af67a4d85bc2e`; the intervening commit added the Lem manual guide and audit, with no source, test, rule or ADR changes. Implementation findings come from committed source, accepted ADRs and observed tests.

| Disposition | Capability and authoritative owner | Overlap or gap |
|---|---|---|
| Implemented / reuse | Native execution, control and quality: `src/lean_weave/workflow/{session,orchestrator,state,results}.py`, `schemas/models.py::FeatureState`, `worktree/manager.py`, `executor/approval.py`, `verify/runner.py`; [ADR-001](../../adr/ADR-001-component-boundaries.md), [ADR-002](../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md), [ADR-004](../../adr/ADR-004-context-isolation-and-state.md). | The same feature lifecycle owns retries, continuation, state and required verification. A checkpoint pass, local approved check, and fixture oracle have different roles. No additional agent, supervisor or session manager. |
| Implemented / reuse | Native token ledger and scope: `src/lean_weave/providers/deepseek.py::DeepSeekProvider`, `metrics/{jsonl,models,budget,analytics}.py`, `workflow/stats.py`; [ADR-003](../../adr/ADR-003-llm-provider-deepseek.md), [V2-07](../v2-07-token-telemetry/index.md). | Canonical reservations/outcomes, covered token fields, retries, contradictions and checkpoint joins already exist. `wl stats` and checkpoint compatibility counters are views, and preflight charge/estimate is not actual processed usage. |
| Implemented / reuse | Client boundary: `src/lean_weave/integration/service.py::FeatureService`, `adapters/mcp/`, CLI/service/MCP parity; [ADR-005](../../adr/ADR-005-optional-external-client-protocol-adapters.md), [V3-02](../v3-02-integration-api/index.md), [V3-03](../v3-03-mcp-server/index.md), [V3-04](../v3-04-opencode-integration/index.md), [V3-05](../v3-05-pycharm-integration/index.md), [V3-06](../v3-06-client-security/index.md), [V3-07](../v3-07-e2e-validation/index.md). | V3 reconciles native scripted sends with journal and wire evidence; host overhead is separate. OpenCode's host usage is not a native tally. Air live remains unverified. Lock at HEAD pins MCP 2.3.0/OpenAI 3.46.0; this audit needs no new SDK fields. |
| Implemented / reuse | V1 default/fallback; V2 context index/retrieval/packer/cache: `src/lean_weave/{code_index,repository_map,context_cache}/`, `context/{retriever,packer,dependency_coverage}.py`, `workflow/context_{lifecycle,metrics}.py`; `tests/retrieval_dependencies/`. | Local cache operations, provider input-cache subsets, and local estimates are different units. Preserve strict dependency and anchor verification. Installed workflow `v2` is fallback-capable. |
| Implemented / reuse; explicit only | `src/lean_weave/knowledge/{projection,extraction,store}.py`, `benchmarks/knowledge_{overhead,store}.py`; [V5-07](../v5-07-e2e-validation/index.md). | Source-backed reproof and component timings exist; the store's rollout remains NO-GO. Fact accuracy and reproof timings do not verify a coding task or justify a second cost store/knowledge system. |
| Conditional / unavailable for economic admission | Pinned OMP [V4-02](../v4-02-omp-backend-adapter/index.md), [V4 accounting rules](../v4-04-human-control/phase-02-accounting-and-backend-disposition.md); other external agents own their own sessions, tools and usage. | Local executable digest matches 19.4.9; idle RPC stats are cumulative and do not prove child, retry or all-route completeness, billing, or active stop. No managed subagent telemetry at HEAD. Herdr has no verified usage accounting. [Lem](../v6-07-lem-ui-integration/index.md) is a manual guide with runtime NO-GO and no operator timing evidence. AI Factory owns plan artifacts; a checkbox is not verification or a usage event ([V6-04](../v6-04-ai-factory-adapter/index.md)). |
| Implemented / reuse with bounded gap | `src/lean_weave/benchmark/{runner,conditions,results,compare,live}.py`, `tests/benchmarks/` and [V6-06](../v6-06-e2e-benchmark/index.md). | Existing matrix, scripted sends, oracle and condition evidence suffice for offline work. `tokens_per_verified_task` divides by internal plan subtasks, not accepted task scenarios; `observed` dispatch alone cannot establish positive send-count equality. Oracle results do not attest a stable final tree, and configured mode is not strict delivery. Reuse these sources with a pre-run freeze, scoped receipts and focused test-only assertions. |
| Missing evidence | Task-scoped bills, measured fixed/recurring candidate costs, and a complete matched real cohort. | V6-06 closed the offline audit (8/8 correct scripted cells, 560 scripted tokens) and found A–D unavailable. Unknown remains unknown; no implementation to manufacture a bill or evidence. |
| Out of scope | Deferred [V3-01 LangGraph](../v3-01-langgraph-orchestrator/index.md), new execution adapters or autonomous infrastructure, mandatory proprietary tooling, external certification or publishing. | Preserve ADR-002, existing V2 formal release tooling, and current defaults and approvals. |

**Decision gate:** GO for the offline accounting contract, existing audit/benchmark surfaces, and deterministic test-only cross-checks. **NO-GO for runtime changes and live dispatch.** The evidenced gap is whole-scenario denominator and coverage reconciliation, not native attempt recording. Further machinery needs measured value and separate approval.

## Original Request

Plan ID: v7-01-economic-baseline
Plan Title: Whole-Task Economic Baseline and Telemetry Audit
Milestone: V7 — Evidence-Driven Optimization
Dependencies: v6-06-e2e-benchmark; existing V2/V3 telemetry

## Goal

Ensure Lean Weave accurately attributes total token and local-computation cost to successfully verified tasks before making adaptive optimization claims.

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

1. Audit existing AttemptJournal/metrics, OMP usage events, cache categories, subagents, retries and local tools.
2. Formalize total processed tokens / successful task, total dollars / successful task and quality-denominator confidence.
3. Keep local wall time, memory, storage and operator burden separate unless an agreed economic model integrates them.
4. Develop truthful missing-data flags and receipts, no implicit zero for unreported tokens.
5. Estimate optimization break-even using measured fixed and per-run costs.

## Verification and acceptance

- Deterministic reconciliation fixtures and accounting invariants, no double counting, full failed attempts included.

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
- Docs: yes — record the audit-only documentation checkpoint; use `/aif-docs` for any separately approved retained product behavior.

## Roadmap Linkage

Milestone: "V7 — Evidence-Driven Optimization"

Rationale: User-supplied milestone; this baseline makes later optimization claims auditable. The milestone is not listed in the inspected `.ai-factory/ROADMAP.md`; record intent here without editing governance. Dependency V6-06 is complete as an audit/NO-GO, not as a measured live baseline.

## Requirements Reconciliation

Authority: the explicit request sets measurement scope and evidence claims; accepted ADRs and `.ai-factory/RULES.md` govern architecture, safety and authority. HEAD, pinned evidence and tests govern what is available. V3/V4 and V6-06 refine the accounting boundaries; roadmap labels are linkage only. The installed benchmark's legacy `tokens_per_verified_task` retains its existing subtask meaning; this audit uses the separately named whole-scenario ratios in Phase 2.

| Decision / supported combination | Source path and section | Verification evidence |
|---|---|---|
| Native CLI/service/MCP are existing views; local tools/checks do not send on their own; provider retries and workflow repair are separate | ADR-002/003/005; V3-07 Phase 2; `workflow/stats.py`, `providers/deepseek.py`, `benchmark/results.py` | Reconcile independent transport with journal once; retry, failure, and local verification controls. |
| Settled complete/partial, unresolved, or positively proven no-send | Original Request 1, 4; `metrics/{jsonl,analytics}.py`; V4-04 accounting contract | Required native failed-plus-success retry total, duplicate finalize, absent/zero fields, duplicate physical rows, send-count mismatch, unresolved charge and budget denial. |
| Scoped external telemetry vs unknown overlap | V4-02 pinned probe; V6-06 admission; `docs/opencode.md` | Inspect matching/absent pin, same-session cumulative scope, explicit NO-GO without full descendant/retry attribution. |
| Verified success, conclusive failure, unknown quality, unknown start or proven unstarted; expected-negative controls are separate | Original Request 2 and verification; V6-06 Phase 4; `benchmark/{fixtures,conditions,runner}.py` | Bind every returned condition row to the pre-run freeze, including oracle bytes. A missing cell or altered oracle withholds completeness. Scripted fixture passes are not stable-tree verified economic tasks. |
| Real billed dollars vs quote vs scripted usage; local units and modeled amortization separate | Original Request 2, 3, 5; V4-04 pricing; V6-06 Phase 4; `docs/benchmarks.md` | Decimal overlap, coverage and break-even controls; real quantities missing means no cost/benefit claim. |
| V1 default/fallback and unchanged V2 strict gates; distinct evidence classes | ADR-002/004/005; `tests/retrieval_dependencies/`; `docs/v2-release-evidence.md` | Required dependency/anchor checks, scripted-only receipts, and no formal V2 release judgment. |

## Architecture and Decisions

- There is no live implementation task. Reuse only existing interfaces and boundaries; optional external evidence can be unavailable without blocking the native offline audit. Any future evidence involving real provider use, optimization wiring, or external execution needs separate approval and the V6-06 admission prerequisites.
- In the later execution session use the existing `.venv`; use `umask 077` and `EVIDENCE="$(mktemp -d /tmp/opencode/lw-v701.XXXXXX)"` (check success before use), then export `EVIDENCE`. Create `$EVIDENCE/tmp` and `$EVIDENCE/cache` and export them as `TMPDIR` and `XDG_CACHE_HOME`, respectively. Unset `DEEPSEEK_API_KEY` for the audit and use no live flag or installs. Retain bounded sanitized evidence externally. Outside this bundle, only the two named test files are proposed tracked changes.
- Planning-time baseline: **67 existing offline tests passed** across analytics, workflow telemetry, benchmark results/matrix, integration and MCP parity, and retrieval dependency gates, with expected V1 source-coverage notices and unrelated pytest scratch cleanup warnings. A separate current-HEAD CLI smoke reconciled **8/8 scripted cells and 18 sends**: 42 tokens per `bug_fix`, 70 per `verify_then_repair`, 14 per `insufficient_context`, and zero sends with null usage per `budget_exhaustion`. These are neither completion of the planned test/receipts nor real spend/savings evidence.

## Phase Index

1. [Phase 1: Confirm ownership and evidence admission](phase-01-ownership-and-admission.md) — Task 1
2. [Phase 2: Freeze whole-task accounting and quality rules](phase-02-accounting-contract.md) — Task 2
3. [Phase 3: Reconcile deterministic whole-task receipts](phase-03-reconciliation.md) — Task 3
4. [Phase 4: Measure local overhead and evaluate break-even](phase-04-break-even-and-disposition.md) — Task 4

## Cross-Phase Dependencies

- Task 2 requires Task 1's owner map and admission dispositions.
- Task 3 requires Tasks 1–2; real cohort unavailability does not block native scripted verification.
- Task 4 consumes the operator timing initiated in Task 1 and the process observation collected with Task 3's CLI run. It requires Tasks 1–3 and retains their missing/failure dispositions.

## Audit Evidence Receipts

- Task 1 — `ownership.json` SHA-256 `8752af46523fc63e9c6283c78f85ddd9b12de94ea7c094996072a9110f194a0a`; candidate HEAD `a7dd15be09abc0a07d87473655afdc5f172b0ba6`, tree `7a3a79d6c3f4cdddbfe0228acf2db172984f4bda`, lock `b27e0f50…`, tracked tree clean. Disposition: `native_scripted` GO; `native_live_evaluation` unavailable; V6-06 A–D and managed external execution NO-GO. OMP pin verified (`c75620e4…`, not launched). Checks: native suite 28 passed, MCP parity 18 passed. Operator timing 1.7 study-only minutes (Phase 4 input).
- Task 2 — `freeze.json` SHA-256 `655691811c1cb78ffbff8adc0d601095005a8d6f2963d15d1f7225dc5c711210` (8 cells: 4 cases × v1/v2 × repetition 1; positive verifier/oracle evidence nonempty; key uniqueness 8/8). `receipt-contract.json` SHA-256 `5a52a8060e460b24ec76775a73fd993f363efe2308c62cd22f2c1da75d00b9ba`; hand-checks 5/5 pass (126 vs 70; unknown→null with 70 subtotal; 1/2 observed, 1/4 scheduled, bounds [1/4, 4/4]; conclusive failure tightens to [1/4, 3/4]). Regression suite 21 passed. Supersede rule: any source/test drift before collection requires a new freeze.
- Task 3 — `freeze-v2.json` SHA-256 `11aff3c8a3d9cc04462a0d571ae46d990534904604d3e99d2eef2f14e9e06fca` supersedes the Task 2 freeze because the two proposed test files changed (no receipts were attached to v1). WARN: `benchmark.conditions.SOURCE_PATHS` omits `tests/`, so `source_tree_digest` did not change; test content is bound separately. Test changes: `tests/benchmarks/test_workflow_matrix.py::test_whole_task_evidence_reconciles_frozen_controls` (local reconciler, send-count and duplicate-attempt mutations raise `attempt_mismatch`/`duplicate_attempt`) and one measured-total assertion (`== 47`) in `tests/providers/test_deepseek_retries.py`. Phase 3 suite 75 passed. CLI collection exit 0 (`finished`, 2.857 s, child CPU 2.09 s + 0.43 s, peak RSS 72,568 KiB). `reconciliation.json` SHA-256 `012ffd835362e4b5ccfb550c08dc54f0d2c11e7827110ea05d8ef0308a65b103`: 8 cells, 18 attempts, 18 sends, 252 scripted tokens, 8/8 expected-outcome correct (positives 4/4, negative controls 4/4), zero freeze mismatches, quote control `0.000052`, all 20 checks pass, real ratios withheld (`no_verified_success`, `billing_unavailable`).
- Task 4 — `local-costs.jsonl` SHA-256 `bdaebf62ea37f866c8eafd640a0b5cba567318483fa440964cc39cfd32949d9e` (15 scoped rows); `break-even-controls.json` SHA-256 `ab8b19237f9ddb27a54037ff537fbffd90c801976509a6f36b89fe6b060f3967` (9/9 Decimal and completeness controls pass); `disposition.json` SHA-256 `2217b63ca6874b42a745c90f2c6acd4fc8b5f5c2aa768d0dd017d43250ec8af6`. Observed: arm wall p50 260 ms / max 359 ms (8/8 started timed); batch 2.857 s, child CPU 2.521563 s, peak RSS 72,568 KiB; 2 workflow retries; operator 6.2 study-only minutes; retained evidence 95,693 bytes. Dispositions: **plan-execution verification PASS**; **real economic benchmark NOT EVALUATED** (no matched cohort or billing; break-even `NOT EVALUATED`, no measured contrast); **external release certification OUT OF SCOPE**; runtime **ALREADY COVERED** for native telemetry and **NO-GO** for added machinery. Documentation checkpoint: audit/test-only, no retained product behavior, no `/aif-docs` change.

### Verification disposition

- Roadmap linkage warning resolved: the V7 milestone is now listed in `.ai-factory/ROADMAP.md` as an open milestone carrying the audit status (runtime NO-GO; real benchmark NOT EVALUATED).
- Evidence retention addressed: sanitized receipts copied to `~/.local/share/lean-weave/evidence/v7-01-economic-baseline-20261213/` (owner-only; scratch trees and cache excluded).
- Deferred, outside plan scope: `benchmark/conditions.py` declares `SOURCE_PATHS` without `tests/` although its docstring claims test coverage. Changing it would move `source_tree_digest` and invalidate the frozen receipts; propose a separate approved fix or plan.
- Accepted: no installed/configured linter for the changed files; real economic benchmark and break-even remain `NOT EVALUATED` by design.
- Verification result: no blockers; warnings only.

## Tasks

### Phase 1: Ownership and admission
- [x] Task 1: Confirm owners and admissible observations ([details](phase-01-ownership-and-admission.md#task-1-confirm-owners-and-admissible-observations))

### Phase 2: Accounting and quality
- [x] Task 2: Freeze the denominator and receipt contract ([details](phase-02-accounting-contract.md#task-2-freeze-the-denominator-and-receipt-contract)) (depends on 1)

### Phase 3: Deterministic reconciliation
- [x] Task 3: Reconcile attempts against verifier and transport evidence ([details](phase-03-reconciliation.md#task-3-reconcile-attempts-against-verifier-and-transport-evidence)) (depends on 1, 2)

### Phase 4: Break-even and disposition
- [x] Task 4: Evaluate measured overhead and disposition ([details](phase-04-break-even-and-disposition.md#task-4-evaluate-measured-overhead-and-disposition)) (depends on 1, 2, 3)

## Definition of Done

- The frozen scenario denominator and every material attempt, failed run and missing value are traceable without duplicated accounting; deterministic controls pass without weakening verification.
- Local wall time, CPU, memory, storage and operator burden have scoped observations or explicit unavailable states. Break-even is measured-input only, or truthfully `NOT EVALUATED`.
- Plan-execution verification, real benchmark evidence, and external release certification are separate. An audited runtime NO-GO is an acceptable completion; no live trial, runtime activation or external certification is required.
