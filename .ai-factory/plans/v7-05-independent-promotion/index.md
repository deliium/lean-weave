<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Controlled Internal Candidate Promotion and Rollback

Plan ID: `v7-05-independent-promotion`  
Mode: ultra  
Branch: `main` (existing; use the explicit bundle path with AI Factory consumers)  
Created: 2026-12-13  
Inspected HEAD: `71fec5fda053aea3f13f77b48bc9104de47b1f13`  
Inspected tree: `6c0724e73fd414d4c734128aecd7e5c43d331883`  
Status: audit executed 2026-12-13 at the inspected revision; implementation audit PASS; `NO CANDIDATE` / `NO CHANGE`; no runtime implementation or activation authorized. Real benchmark `NOT EVALUATED`; external certification `OUT OF SCOPE`.

## Capability Inventory and Overlap Map

| Capability | Status and authoritative owner at HEAD | Overlap / gap |
|---|---|---|
| Workflow, source scope, budget, and durable effects | **Implemented / reused.** `src/lean_weave/workflow/{session,orchestrator,state,budget}.py`, `contracts/state_store.py`, `worktree/manager.py`, `executor/approval.py`, and `verify/runner.py`. The CLI and `integration/service.py::FeatureService` use the same `FeatureSession`, `FeatureState` and checkpoint owner. ADR-001/002/004. | Existing tool/check grants and worktree boundaries govern feature work. They do not authorize optimization promotion or isolate arbitrary same-user candidate processes. |
| Context and dependency proof | **Implemented / reused.** `src/lean_weave/app.py::create_orchestrator`, `context/provider.py`, `code_index/index.py`, `repository_map/graph.py`, `context/{retriever,packer,dependency_coverage}.py`, `context_cache/`, `workflow/context_lifecycle.py`. | `tests/retrieval_dependencies/{dev_baseline.json,dev_cases.py,test_dev_eval.py}` and `tests/workflow/test_context_lifecycle.py` cover anchors, delivery and refusal. V1 remains default; strict V2 and V2-with-V1-fallback are distinct opt-ins. No new selector. |
| Measurement and accounting | **Implemented / reused.** ADR-003 provider seam; `src/lean_weave/metrics/jsonl.py`, `workflow/stats.py`, and `benchmark/{runner,conditions,results,compare}.py`. | Native benchmark uses packaged offline cases and scripted provider controls; it does not accept arbitrary private tasks or own validation oracles, bills, or approval. Bind test/oracle bytes separately; require affirmative workspace and receipt observations. |
| Candidate admission and substitution | **Implemented as audit / reused.** [V7-03](../v7-03-optimization-lab/index.md) owns intake/comparison; it closed with `no_go`, `verified_skip`, zero scheduled/matched. [V7-04](../v7-04-intelligence-compilation/index.md) closed with `REUSE EXISTING` and runtime NO-GO. | No candidate was admitted. [V7-01](../v7-01-economic-baseline/index.md) reconciled scripted usage; no real economic contrast or break-even is established. |
| Verified knowledge | **Implemented / optional, no new reuse beyond source evidence.** `src/lean_weave/knowledge/{projection,extraction,store}.py`; checked facts and live reproof, optional observation store. | Metadata and test associations cannot approve a change, replace actual delivery/verification, or prove recurring economic benefit. V5 store remains rollout NO-GO. |
| Human approval and client overlap | **Implemented / reused for features.** `integration/service.py::FeatureService.decide_review`, `workflow/orchestrator.py::_accept_review`, `adapters/mcp/approval.py::run_approval`. ADR-005. | [V3-02](../v3-02-integration-api/index.md) and [V3-03](../v3-03-mcp-server/index.md) deliver scoped service and local stdio with separate terminal review; [V3-04](../v3-04-opencode-integration/index.md) observed OpenCode with a scripted provider; [V3-05](../v3-05-pycharm-integration/index.md) documented Air with live Air unverified; [V3-06](../v3-06-client-security/index.md) hardens existing scope and review; [V3-07](../v3-07-e2e-validation/index.md) records historical readiness `UNKNOWN`. Checked against native tests including `tests/integration/{test_control,test_scope,test_cli_parity}.py` and MCP `test_tools.py`. Client/agent sessions can propose or present results; feature approval is not promotion consent. |
| External execution and workflow tooling | **Implemented externally / conditional locally.** `docs/{opencode,air-in-pycharm,v4-execution-contracts}.md`, [V6-04](../v6-04-ai-factory-adapter/index.md), and [V6-05](../v6-05-batch-workflows/index.md) describe client/tool or scheduling roles. | OpenCode, Air, AI Factory artifacts, OMP/Herdr or workflow tools cannot confer native state/effect authority, verification, spend attribution or policy promotion. Managed OMP/Herdr execution remains NO-GO. No integration API changes assumed. |
| Internal held-aside evidence and promotion | **Missing inputs; conditional manual procedure.** The single personal operator owns freezes, held-aside cases, decision, explicit selection and revocation. Existing `src/lean_weave/cli/app.py` `--config` and `config/models.py::ContextConfig.workflow_mode` provide versioned explicit selection. | No eligible frozen candidate, real matched cohort or completed approval at HEAD. The procedural gap is addressed by this bundle's runbook and bounded controls; no need for a new authority store, benchmark scheduler, CLI flag, agent loop or runtime enforcement surface is established. |
| Formal V2 release / LangGraph | **Out of scope.** `docs/v2-release-evidence.md` and `benchmarks/release_{evidence,blind_capture,blind_score}.py` retain their formal protocol; [V3-01](../v3-01-langgraph-orchestrator/index.md) is deferred under ADR-002. | No formal `READY` verdict, signed external evaluator/custodian, publication, new orchestrator or hosted service. |

Accepted boundaries: [ADR-001](../../adr/ADR-001-component-boundaries.md), [ADR-002](../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md), [ADR-003](../../adr/ADR-003-llm-provider-deepseek.md), [ADR-004](../../adr/ADR-004-context-isolation-and-state.md), and [ADR-005](../../adr/ADR-005-optional-external-client-protocol-adapters.md).

**Decision:** GO for the internal procedure, bounded offline audit and rollback simulation. **NO-GO** for new runtime and live promotion; **NO CHANGE** on current evidence. A candidate and qualified real evidence are missing inputs for promotion, not blockers to completing the audit. If protected, authorized evaluation cannot use existing surfaces, return for approved refinement with the exact gap and cost before adding code.

## Original Request

Plan ID: v7-05-independent-promotion
Plan Title: Controlled Internal Candidate Promotion and Rollback
Milestone: V7 — Evidence-Driven Optimization
Dependencies: v7-03-optimization-lab; v7-04-intelligence-compilation

## Goal

Permit a single personal operator to approve or reject optimization candidates using honest internal testing without pretending to have an independent external evaluator.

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

1. Define internal candidate freeze, source/config/task binding, held-aside validation and human approval, but do not mandate external signed custodians.
2. Protect current production policy and evaluation cases against candidate mutation; separate candidate and validation tasks even if same human operates them.
3. Record any quality regressions, effect sizes, coverage, confidence and total cost; reject changes that reduce mandatory safety or dependency coverage.
4. Rollback by versioned config/feature flag; no silent live promotion.
5. Do not modify historic V2 formal release protocol or misuse its READY status.

6. Make the personal operator the sole promotion authority. Candidate-generation agents and the evaluation harness may propose and measure, but never approve their own changes or weaken mandatory gates.
7. Require observed quality-preserving benefit versus a frozen baseline, not merely fewer prompt tokens; if inconclusive or economically negative, keep the existing policy with an explicit NO CHANGE decision.

## Verification and acceptance

- Adversarial tests for tampering, stale configs, missing budget receipts, false success and regression promotion; reversible opt-in promotion.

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
- Documentation checkpoint: record the audit disposition and any verified limitations in this bundle. No product docs need changes for the audit; route any future authorized product documentation work through `/aif-docs`.
- Activation: audit only. Use only installed tools and offline controls; no real provider dispatch, installs, branch/worktree setup for planning, or edits to user settings. The index is the sole tracked audit output during execution; keep real private data outside the repository.

## Roadmap Linkage

Milestone: "V7 - Evidence-Driven Optimization"  
Rationale: closes the single-operator decision and rollback procedure without promoting an unmeasured optimization.

## Requirements Reconciliation

Authority: the Original Request sets scope and acceptance. `.ai-factory/RULES.md` and accepted ADRs govern ownership and defaults; actual committed source/tests establish implementation. Dependency closeouts are evidence only for their recorded checks. The roadmap is a milestone pointer.

| Decision / supported combination | Source and reconciliation | Verification evidence |
|---|---|---|
| No admitted candidate → audit only, `NO CHANGE` | Original Request decision gate, v7-03 `verified_skip`, v7-04 `REUSE EXISTING`; approval requires a separate evidence path. | Compare committed and local revisions against the inspected inputs, bind both closeout blobs, and apply the no-candidate control. |
| Frozen eligible candidate on supported config → separate internal roles; stale/mutated/leaked inputs → refuse | Original Request items 1–2, ADR-004, v7-03 freeze and V7-02's conditional held-aside procedure. Feature config/approval bindings do not cover private oracles. | Use `dev_baseline.json` and `dev_cases.py` as real development inputs. Record the early baseline/holdout pin and then the candidate pin; tamper shadow copies and verify that even a rehashed candidate cannot rebind the baseline. |
| Admissible pair with missing receipts, false success, loss of safety/coverage or no observed net benefit → reject or `NO CHANGE` | Original Request items 3, 6–7, ADR-003/004, V7-01 accounting, native verification and development anchor gates. | Bind each case/arm to native workflow/check/attempt evidence; test swapped or missing receipts, failed Git observation, terminal repair, distinct refusal controls, and fixed numeric economic thresholds. |
| Complete positive result → recommendation only; explicit operator approval and a route that supports required checks → opt-in; expiry/revoke → verified prior config | Original Request items 4, 6–7 and ADR-005. Feature review/cancel retain their original authority. Stock CLI has no backend for workspace-code checks. | CLI/service controls including zero sends without a required isolation backend; synthetic baseline → candidate → baseline selection; rejection of agent approvals and stale/expired artifacts. |
| Internal test evidence versus real benchmark and formal release | Original Request item 5, `docs/v2-release-evidence.md`, historic V2 runner. Synthetic results can pass the audit but do not establish real costs or formal certification. | Check changed-path scope; record the three statuses separately without reusing V2 `READY`. |

## Architecture and Decisions

- Own one manual promotion decision with the personal operator. Native orchestration, `FeatureService`, worktree management, checks, telemetry and checkpointing retain their existing owners. Candidate and evaluator produce proposals or evidence only. A versioned config and manual decision record introduce no application state machine.
- Split production policy, candidate-development scope and validation/oracle scope. For a future real cohort the operator can schedule explicit, isolated per-task native runs with the existing CLI/service as applicable, preserving protected measurements and workflow approvals. There is no stock arbitrary-private-task benchmark adapter; a missing isolation or observation capability means no run, not a fallback into the developer harness.
- `INTERNAL HOLDOUT` applies only after the sealed internal procedure actually runs on held-aside cases. Committed fixtures and synthetic receipts are development verification. Evidence fields remain operator-owned and non-consumable by runtime configuration. Same-person evaluation is not external independence.
- Prefer config-only opt-in for new sessions via a pinned config file, trusted executable and a route that meets the frozen checks and protection boundary. Stock CLI is ineligible for workspace-code checks; use an already approved backend-capable host or keep `NO CHANGE`. An unexpected need for new executable behavior, authority or live spending is a refinement boundary rather than a coding task in this bundle.

## Phase Index

1. [Phase 1: Freeze and boundaries](phase-01-freeze-and-boundaries.md) — Tasks 1–2
2. [Phase 2: Quality and whole-task value](phase-02-quality-and-whole-task-value.md) — Task 3
3. [Phase 3: Operator opt-in and rollback](phase-03-operator-opt-in-and-rollback.md) — Task 4

## Cross-Phase Dependencies

- Task 2 depends on Task 1: bind inputs against verified owners and admission status.
- Task 3 depends on Tasks 1 and 2: comparison controls require a pinned packet, roles and receipt ownership.
- Task 4 depends on Tasks 1, 2 and 3: no operator selection is considered without a fresh binding and an eligible comparison; a synthetic success only tests the procedure.

## Tasks

### Phase 1: Freeze and boundaries

- [x] Task 1: Confirm admission and ownership ([details](phase-01-freeze-and-boundaries.md#task-1-confirm-admission-and-ownership)) — `NO CANDIDATE`, `NO CHANGE`
- [x] Task 2: Exercise freeze and tamper refusal ([details](phase-01-freeze-and-boundaries.md#task-2-exercise-freeze-and-tamper-refusal)) (depends on 1) — scratch controls PASS

### Phase 2: Quality and whole-task value

- [x] Task 3: Reject unverifiable or uneconomic wins ([details](phase-02-quality-and-whole-task-value.md#task-3-reject-unverifiable-or-uneconomic-wins)) (depends on 1, 2) — synthetic table PASS; real economics `NOT EVALUATED`

### Phase 3: Operator opt-in and rollback

- [x] Task 4: Verify sole authority and reversible opt-in ([details](phase-03-operator-opt-in-and-rollback.md#task-4-verify-sole-authority-and-reversible-opt-in)) (depends on 1, 2, 3) — selection/reversal PASS; `NO CHANGE`

## Audit Evidence

Executed read-only against the inspected checkout. No product source, test, config, roadmap, rules or ADR file was changed; this section and the checkbox/status updates above are the only repository edits. All scratch fixtures live outside the checkout and used `env -u DEEPSEEK_API_KEY uv run --offline --no-sync`, so no provider dispatch occurred.

### Task 1 — admission and ownership: `NO CANDIDATE` / `NO CHANGE`

- Observed `run_head` = `71fec5fda053aea3f13f77b48bc9104de47b1f13`; tree = `6c0724e73fd414d4c734128aecd7e5c43d331883`. The inspected values in the header match.
- Scoped status for `src`, `tests`, `benchmarks`, `pyproject.toml`, `uv.lock`, `.ai-factory/config.yaml`, `.ai-factory/RULES.md`, `.ai-factory/adr` and both prerequisite plan directories was empty. `git diff --name-status "$inspected" HEAD` and `git diff --name-status HEAD` over the same paths were empty (exit `0`). The only untracked paths were this bundle's own files, which are outside the bound scope.
- Prerequisite bindings:

| Artifact | Blob at `run_head` | Blob SHA-256 | Last path-changing commit | Recorded closeout |
|---|---|---|---|---|
| `.ai-factory/plans/v7-03-optimization-lab/index.md` | `3f986552a4fa804c6c9935bc63d7deb0046a5224` | `9e3477c1d6ef223b378c6e8622425ccf7d7e2b6d689daf9f9a268faa5048cee5` | `171be165f775b543137dbf0ea983d5b58902389a` | `no_go` intake, `verified_skip`, scheduled/matched `0/0`, runtime `no_go`, real economics `NOT EVALUATED` |
| `.ai-factory/plans/v7-04-intelligence-compilation/index.md` | `684c92913df9fe9af0068f9524f2b07335ffadf1` | `11092f421f597276a335dd0d52ca55ad29115669b7a4dff7ff0d61b547dfd96c` | `71fec5fda053aea3f13f77b48bc9104de47b1f13` | `REUSE EXISTING` for all five families; NO-GO for new substitution; real cohort/benchmark/break-even `NOT EVALUATED` |

- The v7-04 closeout's recorded v7-03 digest (`9e3477c1…`) matches the recomputed blob digest; the audit revision named inside each closeout is kept separate from these pins.
- Synthetic `verified_skip` control: a record with disposition `verified_skip`, no candidate digest and `scheduled/matched = 0/0` was evaluated as `INELIGIBLE` for approval. A skip cannot become a recommendation even when all audit checks pass.
- Drift decision exercise in a scratch shadow clone (no branch switch in the working checkout):
  - Docs-only revision `d3675aa1fea4e7fee2bf3b5ad43a02ec20281774` differed only at `docs/lem.md` outside the bound scope; the bound-scope diff was empty. Recorded the scope comparison and continued.
  - Verifier-input revision `8f331b48fdc664d3b8b1a0d26a9c2bfe70dc45ae` modified `tests/benchmarks/test_workflow_matrix.py`; the bound-scope diff was non-empty. Decision `INCOMPLETE` pending refinement, and the simulated candidate lane stopped.
- Outcome: `NO CANDIDATE`; no candidate receipt, dispatch or admission was created.

### Task 2 — freeze and tamper refusal: PASS

`timeout 180s … pytest -q -m 'not network'` on the four assigned targets: exit `0`, `4 passed`, no skips.

Scratch binding used unchanged copies of `tests/retrieval_dependencies/dev_baseline.json` (`sha256 8358c2d684f984edbecc4511316795bd5d43e45abfe4682f785b6345e909b39f`) and `tests/retrieval_dependencies/dev_cases.py` (`sha256 c5338a2d76f328dfc192cf383948b31f8fafe498eb3b5831c36ce287d8281555`), plus two synthetic config versions and disjoint development/validation task inputs. The synthetic candidate freeze digest was `af3eaaf7504b00da6d4054a7633ad2f12c6b2dfeaf7133647bd90b0c6cba9498`.

| Control | Expected | Observed |
|---|---|---|
| A. Unchanged scratch inputs | `binding-match` | `binding-match` |
| B. Config byte mutation | `stale` refusal | `stale` refusal |
| C. Copied case mutation | `stale` refusal | `stale` refusal (`dev_cases.py` changed) |
| D. Oracle/anchor mutation | `stale` refusal | `stale` refusal (`dev_baseline.json` changed) |
| E. Freeze-record mutation | `stale` refusal | `stale` refusal (earlier baseline pin mismatch) |
| F. Altered baseline + updated candidate reference + recomputed candidate digest | Earlier baseline pin still refuses | Refused as `stale`; internal consistency did not legitimize the change |
| G. Deliberately reused development/validation case | `leakage` refusal | `leakage` refusal (`imported_class_call_annotation`) |
| H. Proposal write list including the control root | `scope` refusal | `scope` refusal |
| I. Same-UID access without isolation | Arm ineligible | Control root readable and writable (`read=True write=True`); refused by procedure |

Control I confirms the documented limitation: mode `0700` is not an OS isolation boundary against a same-UID process, so such a candidate arm is ineligible. These are manual procedure controls, not proof of a production sandbox. No candidate registration, state change or activation occurred.

### Task 3 — quality and whole-task value: PASS (synthetic only)

`timeout 240s … pytest -q -m 'not network'` on the eight assigned targets: exit `0`, `13 passed`, no skips.

The synthetic decision table produced the expected fail-closed outcome for every row:

- Failed required final check or missing mandatory anchor → `REJECT`; equal mandatory-anchor failures cannot excuse a shared failure.
- Frozen repair with an intermediate failure and verified terminal pass → one verified success with all intermediate costs retained.
- Expected `budget_exhaustion` with proven zero sends → refusal gate passes, but it is not a feature success and not zero local cost.
- Missing receipt, unresolved start, failed Git observation or foreign/duplicate receipt → `NO CHANGE` (substitution/tampering confirmed → `REJECT`).
- Prompt-token-only savings or cost beyond `B_a` → `NO CHANGE`; the `4` vs `2` cost with yields `1` vs `0.25` example evaluates to `4` vs `8` per verified success.
- `D_lower = 2`, `H = 5`, `F_upper = 10`, `M = 1` → `NO CHANGE` at equality.
- Synthetic `n = 100` control: cost radius `1.4802`, yield radius `0.1480`, baseline cost lower `6.5198`, candidate cost upper `3.4802`, candidate yield lower `0.852`, so `D_lower = 2.4349`; `H * D_lower = 24.3494 > F_upper = 10` and `D_lower > M = 1` → `RECOMMEND OPT-IN` in scratch only.

This supplies no real comparison: real benchmark economics remain `NOT EVALUATED`.

### Task 4 — sole authority and reversible opt-in: PASS (synthetic selection)

`timeout 180s … pytest -q -m 'not network'` on the six assigned targets: exit `0`, `6 passed`, no skips. The workspace-code-check refusal test confirms that stock `wl feature` stops before any send when a required check lacks an injected backend.

Synthetic selection used `baseline-v1.yaml` (`sha256 9a7fa71cd9eb28b6d5e14015cd8588fe7a2fbfdbbcc4237d9f9734d8c5786cd0`, `context.workflow_mode: v1`) and `candidate-v2.yaml` (`sha256 b8a21504e830cfc48cabc2458bf04c227adc217b69865bcc4cebef682a7ecfe3`, `context.workflow_mode: v2`). Three `wl --config <file> config show --format json` probes in baseline → candidate → baseline order exited `0` and reported `v1`, `v2`, `v1`; both file digests were identical before and after. This proves explicit selection and reversal only.

The refusal table produced the expected outcomes: agent/harness self-approval, stale or expired approval, and a required regression never activate; a missing or altered prior config stops; a revoked opt-in returns to the verified prior config for new starts without reusing old authorization; a pending effect remains unresolved; only a fully bound `RECOMMEND OPT-IN` reaches the operator decision point, and a valid-looking document without a recommendation stays `NO CHANGE`.

### Disposition and limitations

- Implementation audit: **PASS** (all required offline checks and synthetic controls passed with no skips).
- Real benchmark / whole-task value: **NOT EVALUATED**; no matched real cohort, billing or break-even evidence exists, and none is claimed.
- External release certification: **OUT OF SCOPE**; the historic V2 protocol and its `READY` label were neither called nor modified.
- Final decision: **`NO CHANGE`**. No candidate was admitted, no approval ID exists, no user configuration was edited, and no live dispatch occurred. Stock `wl` remains ineligible for workspace-code checks without an approved backend-capable host, so any future candidate route needs either that existing host or `NO CHANGE`.
- Environment observation: the assigned pytest selections emitted only `PytestWarning` messages about failing to remove unrelated `test_v463_browser_comparison` temp directories under `/tmp`; exit status, pass counts and skips above are unaffected.
- Rollback: removing this `## Audit Evidence` section and clearing the four progress entries/status line with operator approval leaves all existing evidence, scratch inputs outside the checkout, and configuration untouched.

## Definition of Done

- The operator has an exact, fail-closed internal freeze, comparison, approval and rollback procedure and no second runtime authority.
- Required offline checks and synthetic controls are executed and recorded during the audit; an audited NO CHANGE is complete if all required checks pass. Missing setup or failed required controls cannot be papered over as a completed audit.
- Plan execution audit is separate from real benchmark/whole-task value (`NOT EVALUATED` at planning) and external release certification (`OUT OF SCOPE`); V2 tooling and user configuration stay intact.
