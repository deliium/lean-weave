<!-- aif:plan-mode:ultra -->
# Ultra Plan: V4 Internal Engineering Validation and OMP Cost Baseline

- Plan ID: `v4-09-release-validation`
- Mode: ultra
- Branch: `main` (existing)
- Created: 2026-12-11
- Audited HEAD: `f6db53500c8e7bcdc029ba47f419d2ef58601277` (tree `733b74fa58c9d16501632b310a5c03be47c35daa`)
- Status: **Closed — internal GO for native CLI/Python and optional local MCP on candidate `cb0c189`; live OMP cost NOT EVALUATED; managed OMP/Herdr/ACP remain NO-GO.** Stage record: [`docs/v4-release-validation.md`](../../../docs/v4-release-validation.md).

## Capability Inventory and Overlap

| Disposition | Capability | HEAD evidence and overlap |
|---|---|---|
| **Implemented / reused** | Native CLI/Python execution, state and worktree authority | `cli/commands/feature.py` and `integration/service.py::FeatureService` converge on `workflow/session.py::FeatureSession` and `workflow/orchestrator.py::WorkflowOrchestrator`. `schemas/models.py::FeatureState`, `workflow/state.py::JsonCheckpointStore`, `executor/approval.py::ToolApproval`, and `worktree/manager.py::WorktreeManager` own existing contracts and effects. [ADR-001](../../adr/ADR-001-component-boundaries.md), [ADR-002](../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md), [ADR-004](../../adr/ADR-004-context-isolation-and-state.md). |
| **Implemented / reused** | V3 optional local MCP, review, recovery, parity | `adapters/mcp/{tools,stdio,approval}.py`, `tests/integration/test_cli_parity.py`, `tests/adapters/mcp/test_parity.py`, `tests/cli/test_feature_recovery_e2e.py`. Host scope, trusted approval, isolated writes and replay remain native. [ADR-005](../../adr/ADR-005-optional-external-client-protocol-adapters.md). |
| **Implemented / reused** | V1 default, opt-in V2 index/map/retrieval/packer/cache and context lifecycle | `config/models.py`, `code_index/`, `repository_map/`, `context/{retriever,packer,dependency_coverage}.py`, `context_cache/`, `workflow/context_lifecycle.py`, `tests/retrieval_dependencies/`, `tests/workflow/test_context_lifecycle.py`. [ADR-004](../../adr/ADR-004-context-isolation-and-state.md). |
| **Implemented / reused** | Packaging, offline paired workflow, token telemetry | `pyproject.toml`, `uv.lock`, `benchmark/{fixtures,runner,results}.py`, `metrics/{jsonl,analytics}.py`, `workflow/stats.py`. Installed workflow runner compares native context modes; it does not dispatch OMP. Native DeepSeek accounting stays under [ADR-003](../../adr/ADR-003-llm-provider-deepseek.md). |
| **Missing evidence** | Current clean candidate wheel, full offline and installed results | V3's `bcdb0f6` report is historical. Re-run current gates; local editable imports do not verify an installed wheel. Package installation, if needed, requires express approval. |
| **Conditional / missing verification** | Real hosts and vendor executable smokes | OpenCode V3 host receipt is historical; the Air settings example has SDK evidence while actual Air is unverified. V4-02 binds OMP `19.4.9` to exact MIT release bytes; V4-05's Herdr `0.9.5` receipt is limited observation. Optional no-prompt smoke can confirm presence/version only. |
| **Missing / NO-GO** | Deterministic real OMP task arm, managed OMP/Herdr/ACP runtime and composed OMP+WL cost arm | No admitted OMP task harness, managed backend, aggregate spend/stop authority or fully verified OMP-to-WL discovery/call path. Prior protocols/idle smoke cannot establish these. Live comparison is **NOT EVALUATED**. |
| **Out of scope** | LangGraph, worker, duplicate agent/store/ledger, independent certification or publishing | [V3-01](../v3-01-langgraph-orchestrator/index.md) remains deferred; V4-06/07/08 retain their dispositions. Formal V2 build/custody/release tooling remains unchanged. |

**Planning decision:** GO for the internal evidence work using the existing native executor, CLI, Python, and opt-in local MCP; this is a decision to validate, not a path readiness claim. Native workflow/control functionality is **ALREADY COVERED**. No runtime implementation is justified. Preserve the current OMP/Herdr/ACP runtime **NO-GO**; OMP task and live cost comparisons are **NOT EVALUATED** unless their distinct gates are reopened and met.

## Original Request
Plan ID: v4-09-release-validation
Plan Title: V4 Internal Engineering Validation and OMP Cost Baseline
Milestone: V4 — Internal Engineering Validation
Dependencies: v4-01-execution-contracts through v4-08-acp-agent completed as implemented / ALREADY COVERED / reviewed NO-GO; current V3 baseline

## Goal

Verify integration reliability and benchmark total cost per successfully completed task using honest internal evidence; no external custodian requirement.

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

1. Prepare a version-bound clean wheel, offline suite, optional OMP/Herdr installation smoke and V3 parity tests.
2. Run deterministic paired toy workloads with identical repository snapshots comparing current internal executor and optional OMP; report readiness separately from efficiency.
3. Where user authorizes provider spend, measure OMP direct vs OMP+WL on held-aside tasks, identical model/config, all retries and verification; otherwise mark live NOT EVALUATED.
4. Record source SHA, artifact hash, configs, task identities, labels, required context and expected acceptance criteria. Distinguish dev, internal holdout and external independent evidence honestly.
5. Measure missing dependencies, edit success, retry count, cost per successful task, cached tokens, repeated reads and context overhead.
6. Document rollback to V3 feature execution, opt-in defaults, known limitations and unmet optional integrations.

## Verification and acceptance

- Full required offline suite green; installed-wheel smoke for supported path; no cross-worktree effects; no approval bypass.
- GO only for paths with real evidence; failures clearly attributed and full-cost claims only when observed.
- No formal blind signed release certification required for personal use.

## Sequential stage disposition

- This is a numerically ordered V4 stage. If its optional capability is unnecessary, complete the stage with evidence-backed `NO-GO` or `ALREADY COVERED`, preserving the stage report; do not leave fabricated implementation work or skip the disposition.
- Do not modify earlier generated V4 plans or IDs silently.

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

- Testing: yes — reuse the complete required suite and focused evidence lanes; no production change.
- Logging: verbose — bounded sanitized observations and explicit missing coverage.
- Docs: yes — mandatory stage record at `docs/v4-release-validation.md` via the docs checkpoint during execution.
- Execution: select this bundle explicitly at `@.ai-factory/plans/v4-09-release-validation/index.md`; multiple plans coexist on `main`.

## Roadmap Linkage

Milestone: "V4 — Internal Engineering Validation"

Rationale: This is the requested plan-local stage under the broader `V4 - Agent Execution Interoperability` roadmap item; the roadmap is a scope indicator and is unchanged.

## Requirements Reconciliation

Authority: Original Request defines scope and approval gates; [RULES.md](../../RULES.md) and accepted ADRs govern runtime boundaries. Executable HEAD, lock and current tests establish behavior. Earlier plans and receipts record predecessor dispositions and observations. ADR-005 refines ADR-001's core exclusion and does not supersede ADR-002 or authorize a new runtime.

| Supported combination | Contract and source | Verification / disposition |
|---|---|---|
| Clean candidate, core install, native execution | `pyproject.toml`, `uv.lock`, ADR-001/002/004, V1-05–08 and V3-02. Candidate-only package, native state/worktree/usage, fixture changes only within authority. | Phases 1–2: full offline, non-editable CLI/Python and installed fixture smoke. Missing approval/environment is a blocker; no help-only GO. |
| Optional MCP package, read vs granted control vs trusted human | ADR-005 §§2, 6–8, V3-03/06/07 and V4-03/04. Read-only launches cause no dispatch; granted review start is pending; trusted out-of-band decisions are scoped and single-use; no cross-worktree or replay effects. | Phase 2: real SDK wire plus scripted CLI/API/MCP parity. Actual OpenCode host and Air UI have separate rows. |
| V1 default vs explicit V2 fallback and dependency/anchor coverage | ADR-004, `workflow/context_lifecycle.py`, `benchmark/models.py`, V2-06–09. Preserve policies and distinguish what the variants actually select. | Phase 3: installed paired toy schedule and current strict source, dependency and fallback checks. Missing coverage is reported. |
| Existing vendor binary vs approved task comparison | V4-02/05 pinned receipts and V4-08's unverified composition. A binary smoke cannot trigger a task or establish vendor authority. | Phase 3: bounded optional existing-install smoke; current real OMP pair is ineligible; only a separately approved, proven offline harness can reopen it. |
| No spend consent vs separately consented, verified live configuration | Original Request items 3–5; ADR-003 and V4-04 accounting boundary. A consented spend limit does not itself establish cross-client mediation or billing coverage. | Phase 4: `NOT EVALUATED` by default; only complete matched and measured evidence can yield observed costs per success. |
| Development, internal holdout, external independent | Original Request and `docs/v2-release-evidence.md`. Public toy corpus is development; held-aside tasks count as internal only when frozen before results; this is not the formal V2 run. | Publish evidence labels, denominators and limitations. No external evaluator or certificate is required or claimed. |

## Ordered Prerequisites and Source Boundary

| Stage | Audited disposition |
|---|---|
| V3 baseline | [V3-02](../v3-02-integration-api/index.md) Python facade, [V3-03](../v3-03-mcp-server/index.md) local MCP, [V3-04](../v3-04-opencode-integration/index.md) OpenCode, [V3-05](../v3-05-pycharm-integration/index.md) Air setup/SDK, [V3-06](../v3-06-client-security/index.md) client hardening, and [V3-07](../v3-07-e2e-validation/index.md) match/measurement completed in their scoped lanes. [V3 readiness](../../../docs/v3-readiness.md) is historically `UNKNOWN` because the actual Air UI was not verified. |
| [V4-01](../v4-01-execution-contracts/index.md), [V4-02](../v4-02-omp-backend-adapter/index.md) | Authority audit complete; native V3 reused. Direct OMP runtime NO-GO despite exact license/release binding. |
| [V4-03](../v4-03-recovery-concurrency/index.md), [V4-04](../v4-04-human-control/index.md) | Native unconfirmed-edit stop, recovery, approval expiry and receipt hardening delivered; external recovery, stop and shared hard-budget runtime NO-GO. |
| [V4-05](../v4-05-herdr-runtime-adapter/index.md), [V4-06](../v4-06-orchestration-evaluation/index.md), [V4-07](../v4-07-local-worker/index.md) | Herdr bridge NO-GO; native execution/manual observation covered. Minimal driver retained; managed runtimes, worker and custom ACP NO-GO. Worker stage closed NOT APPLICABLE. |
| [V4-08](../v4-08-acp-agent/index.md) | Custom ACP closed NO-GO in `f6db53500c8e7bcdc029ba47f419d2ef58601277`. The receipt audited `3e18166a9cfcdd02572baedc28086dc683e17707`; the intervening commit changes the V4-08 bundle and docs only. Record both SHAs and hash the committed receipt; the older receipt is prerequisite evidence, not a current candidate test result. If that prerequisite cannot be substantiated, block final sequential closure. |

## Architecture and Decisions

- Reuse V1 native execution and V3 authority; no new worker, wrapper service, adapter, schema, telemetry store, provider loop, default or dependency. Only the stage document and this plan ledger are expected tracked execution changes.
- The audit fixes the planning anchor, not the eventual readiness result. Use one frozen clean candidate and an external private evidence directory. Record setup and supply-chain identities before running. A different candidate requires prerequisite/source recheck and rebinding all required receipts.
- Phase completion verifies planned procedure/results, not a provider bill. A passing scripted benchmark measures offline behavior, not real cost. Only realized, comparable charge evidence can support full-cost claims. External release certification is out of scope; retain the existing V2 tool and policy.

## Phase Index

1. [Phase 1: Candidate and full offline suite](phase-01-candidate-and-offline-suite.md) — Task 1
2. [Phase 2: Installed wheel and V3 authority parity](phase-02-installed-and-v3-parity.md) — Task 2
3. [Phase 3: Scripted baselines and optional vendor eligibility](phase-03-offline-baselines.md) — Task 3
4. [Phase 4: Cost gate and ordered disposition](phase-04-cost-and-disposition.md) — Task 4

## Cross-Phase Dependencies

- Task 2 depends on Task 1's frozen candidate and wheel for installed smokes. Task 1's source environments do not depend on a Task 2 install; source-only checks remain reportable even when the installed lane is blocked.
- Task 3 depends on Tasks 1–2 for installed native pairing and V3 measurement receipts; unavailable wheel or effect evidence does not erase independently observed source diagnostics.
- Task 4 requires dispositions for Tasks 1–3; it can report blocked or failed lanes but cannot promote them to GO.

## Tasks

### Phase 1: Candidate and full offline suite
- [x] Task 1: Bind the wheel and full offline suite ([details](phase-01-candidate-and-offline-suite.md#task-1-bind-the-wheel-and-full-offline-suite))

### Phase 2: Installed wheel and V3 authority parity
- [x] Task 2: Verify installed entry points and V3 authority parity ([details](phase-02-installed-and-v3-parity.md#task-2-verify-installed-entry-points-and-v3-authority-parity)) (depends on 1)

### Phase 3: Scripted baselines and optional vendor eligibility
- [x] Task 3: Measure paired toy baselines and classify vendor lanes ([details](phase-03-offline-baselines.md#task-3-measure-paired-toy-baselines-and-classify-vendor-lanes)) (depends on 1, 2)

### Phase 4: Cost gate and ordered disposition
- [x] Task 4: Resolve cost eligibility and record readiness with rollback ([details](phase-04-cost-and-disposition.md#task-4-resolve-cost-eligibility-and-record-readiness-with-rollback)) (requires dispositions for 1, 2, 3)

## Definition of Done

- The V4-09 record identifies the source, artifact, configuration and fixtures; names actual source, installed, parity and paired evidence for each path; and retains blockers and known limitations. Only paths meeting current gates receive internal GO.
- No unauthorized approvals, duplicate dispatch or cross-worktree effects; V1 defaults, opt-in V2/optional clients, existing dependency/anchor checks and V3 rollback are preserved.
- Offline/scripted, measured live, internal holdout and external independent results are separately labeled. No unsupported OMP result, unobserved full-cost claim, formal certification, or fabricated runtime backlog.
