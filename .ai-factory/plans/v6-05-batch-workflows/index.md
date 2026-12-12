<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Optional Sequential Prompt Execution Driver

Plan ID: `v6-05-batch-workflows`  
Mode: ultra  
Branch: `main` (existing; use the explicit plan path for AI Factory commands)  
Created: 2026-12-12  
Inspected HEAD at save: `b39f63200b6ca00527f8824f5102fa8ee5a1ae29`; tree `57a2675e39137d4eb6e2d31c802c9ee907a5e893`. Source and test audit started at `62d16a057d2e813a8362fcc0321cb69984496eda`; the only intervening change is the committed V6-04 audit bundle.  
Status: **Runtime NO-GO; audit closeout complete (Tasks 1–3). No implementation tasks or activation.**

## Capability Inventory and Overlap

| Disposition | Capability and existing authority | Consequence for a batch |
|---|---|---|
| **Implemented / reuse** | Native per-feature order, worktree, state and recovery: `workflow/session.py::FeatureSession`, `workflow/orchestrator.py::MinimalWorkflowOrchestrator`, `schemas/models.py::{FeatureState,VerificationResult}`, `contracts/state_store.py::StateStore`, `workflow/state.py::JsonCheckpointStore`, `worktree/manager.py::WorktreeManager`. Paths in this and subsequent native rows are under `src/lean_weave/`. ADR-001/002/004 govern the boundaries. | Headless single-feature execution under a live caller, bounded retries and explicit recovery already have an owner. They do not imply ordered multi-feature dispatch or background execution after the last caller exits. |
| **Implemented / reuse** | Public admission, review, results and stop: `integration/service.py::FeatureService`, `integration/contracts.py`, `executor/approval.py::ToolApproval`, `verify/runner.py`, V3-02 through V3-06, `tests/integration/{test_start,test_control}.py`. ADR-005 governs the optional `adapters/mcp/` interface. | Host-issued scope, stable keyed starts, expiring human review and scoped inspection are reusable. An MCP call cannot supply human approval. Pending cancel or lost transport does not prove stop; connection loss is not cancel. A public native result cannot attest to arbitrary external agent effects. |
| **Implemented / reuse** | V1 default and opt-in V2: `context/provider.py`, `workflow/context_lifecycle.py`, `code_index/`, `context/{retriever,packer,dependency_coverage}.py`, `context_cache/`; independent development regression cases in `tests/retrieval_dependencies/`. V5 facts: `knowledge/{projection,extraction}.py`. ADR-003/provider abstractions, `workflow/budget.py`, `workflow/stats.py` and `metrics/analytics.py` own native budget/accounting. | Keep current dependency and anchor gates, checks and V1 fallback. V5 reproof applies to Python facts, not run decisions or gate provenance. External usage is unknown without trustworthy attributed receipts. |
| **Implemented / reuse** | AI Factory 2.19.0 methodology and plan order: `.opencode/skills/aif-{plan,implement,verify}/`, `aif-loop/SKILL.md`, and `aif-verify/references/GATE-RESULT-CONTRACT.md` within `.opencode/skills/`. | Direct host invocation is the baseline. `aif-loop` already owns iterative artifact production/evaluation, not this trusted unattended cross-prompt gate. Ultra checkboxes show progress; the final structured gate can inform inspection, but lacks trusted binding to execution, revision, required tests and approvals. |
| **Conditional / external** | OMP 19.4.9 [pinned RPC goal](https://github.com/can1357/oh-my-pi/blob/67e3ac158b31c811b126d7e0e201ce62c60001b7/docs/rpc.md#goal-payload), [CLI plan mode](https://github.com/can1357/oh-my-pi/blob/67e3ac158b31c811b126d7e0e201ce62c60001b7/docs/cli-reference.md#L131-L147), [V4-02](../v4-02-omp-backend-adapter/index.md) and [V6-03](../v6-03-session-lifecycle/index.md#execution-evidence). | Typed RPC goal and opt-in continuation exist; restored active goals pause, and agent-reported completion is not a verified result. Plan mode proposes a session-local plan; auto-accept is inadmissible for mandatory human approval. Prior probes were idle and do not prove mediated effects, hard attributable budget or active stop. |
| **Conditional / external** | Herdr 0.9.5 [automation](https://herdr.dev/tui/docs/agent-automation/) and [session restore](https://herdr.dev/tui/docs/session-state/), [V4-05](../v4-05-herdr-runtime-adapter/index.md), `docs/v4-execution-contracts.md`. | Reuse optional operator observation. Pane idle is not a correlated prompt result, and layout/session restoration is not process recovery. Prior scratch/idle evidence does not prove trusted approval, crash-safe effects or active stop across descendants. No mandatory Herdr. |
| **Implemented client / conditional standalone automation** | OpenCode [headless commands and sessions](https://opencode.ai/docs/cli/commands#run); committed `docs/opencode.md`, `docs/v3-readiness.md`, `tests/adapters/mcp/test_opencode.py`; AI Factory `aif-implement/SKILL.md` accepts explicit plan/task selection and allows interactive skip-Verify. | Historically tested OpenCode 2.4.6 is a scoped local MCP client. Headless JSON events/exit or session resume do not establish trusted check/approval provenance or reconcile a lost effect. Skipping Verify is inadmissible. Air guide delivery is not a verified Air run. |
| **Conditional / closest existing AI Factory scheduler** | MIT [AIF Handoff queue](https://github.com/lee-to/aif-handoff/blob/ef2170dc22ed2b1714ea92132094e80b81b8d0a4/docs/architecture.md#L348-L384) and [transition/Verify policy](https://github.com/lee-to/aif-handoff/blob/ef2170dc22ed2b1714ea92132094e80b81b8d0a4/docs/architecture.md#L202-L229) at pinned source; the local `aif-implement` skill documents coordinator-owned mode. | Coordinator and SQLite already own FIFO, claims, transitions and sequencing; a profile owns agent session/transport. The documented queue advances on `done` or `verified`; human approval can still be pending at `done`. Verify can accept warnings and the legacy parser permits missing/malformed gates. Stricter parsing alone does not add trusted checks. Check this existing option first if reopened, with defaults never treated as a safe equivalent. No integration was run. |
| **Conditional / external comparison** | [Temporal Activities](https://docs.temporal.io/activities) and [failure detection](https://docs.temporal.io/encyclopedia/detecting-activity-failures); [Argo DAGs](https://argo-workflows.readthedocs.io/en/latest/walk-through/dag/) and [suspend steps](https://argo-workflows.readthedocs.io/en/latest/walk-through/suspending/). Design/documentation comparison only. | Temporal can own durable order/retry and Argo can own dependencies, retries and pauses. Both require an execution worker and a real trusted gate at the activity/task boundary. An activity or pod reporting success, or a resumed workflow, does not certify Lean Weave approvals and tests. Argo also needs Kubernetes, an overhead consideration for personal Linux. These are potential existing scheduler owners, not verified batch equivalents. |
| **Missing / conditional** | No executable artifact adapter or trusted invocation-bound AI Factory VERIFY receipt at audited HEAD. No native cross-feature cursor, source handoff, sequence stop/hard budget or demonstrated recurring workload with an operational owner and comparative cost. | Each managed start forks from the source checkout’s committed HEAD; earlier verified edits need explicit authorized integration and reproof before dependent work. A thin adapter can propagate order/IDs and carry a trusted result if one exists. It cannot manufacture a trusted effect, hard stop, cap, or approval from a model/event/TTY report. A new runner cannot fill that authority gap by owning a queue. No external equivalent is declared proven. |
| **Out of scope** | LangGraph ([V3-01](../v3-01-langgraph-orchestrator/index.md) remains deferred), new worker/scheduler or session manager, nested AI Factory autonomous sessions from the pipeline, mandatory tool/hosted service, alternate knowledge/usage authority, formal external release certification. | Preserve `.ai-factory/RULES.md`, ADR-002 and ADR-005, the existing native engine and formal V2 release tooling. |

**Decision at HEAD:** Reuse native single-feature controls and direct AI Factory invocation. **NO-GO for a new runner or thin runtime adapter on current evidence.** The missing link is trusted cross-prompt verification and effect ownership; there is no admitted batch path, measured recurring need, named operator, or paired overhead baseline. An audit can close with this finding. Only a separate approval after the Phase 3 gate could authorize runtime design.

## Dependencies

- [v6-04-ai-factory-adapter](../v6-04-ai-factory-adapter/index.md): initially untracked; now committed by `b39f632` as an audit-only dependency. Records NO-GO, no retained adapter, no real consumer, no trusted native Verify receipt, and no eligible timing pair.
- [v6-03-session-lifecycle](../v6-03-session-lifecycle/index.md#execution-evidence): committed audit closeout, despite the older planning status header. Native reconstruction reused; no eligible matched persistent/fresh/hybrid engine receipts; no runtime selector or evaluator retained.
- [v4-06-orchestration-evaluation](../v4-06-orchestration-evaluation/index.md): committed stage closure. Native headless caller, review and recovery already covered; worker, managed external runtime and LangGraph NO-GO. Progress after all execution and caller processes exit is not implemented or justified by that audit.

## Original Request

Plan ID: v6-05-batch-workflows
Plan Title: Optional Sequential Prompt Execution Driver
Milestone: V6 — Workflow Context Optimization
Dependencies: v6-04-ai-factory-adapter; v6-03-session-lifecycle; v4-06-orchestration-evaluation

## Goal

Enable sequential unattended AI Factory prompt batches only when existing external workflow engines/agent APIs lack a safe equivalent.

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

1. Before coding, compare OMP goal/plan mode, Herdr automation, existing OpenCode workflows and external engines; document why thin adapters alone fail.
2. When justified, implement deterministic plan order, preflight, approvals, bounded retries, phase results, checkpoints, cancellation and budget exhaustion.
3. Use OMP/OpenCode for semantic plan/implement/verify work; Lean Weave chooses predefined transitions and persists structured results only.
4. No automatic approval of destructive operations, weakened tests, or repeated identical failed prompts.
5. Make the driver optional, with precise resume/rollback and no mandatory Herdr.

6. Treat structured VERIFY success (including required tests and approvals) as the only allowed transition to the next prompt. A model-generated success summary is not sufficient.
7. Identify which component owns task scheduling, execution process, agent session, approval and persisted workflow state. Do not add a second scheduler/queue to duplicate OMP, Herdr, OpenCode or the existing Lean Weave workflow.
8. Require measured need, an operational owner, overhead estimate and rollback before proposing any new batch runner; NO-GO is valid.

## Verification and acceptance

- Offline fake agent end-to-end batch, restart/crash/budget/approval tests, zero LLM scheduling calls and measured task completion vs overhead.
- Accept NO-GO/no implementation if existing tools suffice.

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

- Testing: yes (bounded offline audits and existing regressions; eligible fake batch only, never a new runtime).
- Logging: verbose (audit reason codes and path/version evidence; no prompt or secret dumps).
- Docs: yes (findings stay in the plan; there is no product documentation change in the audit).

## Roadmap Linkage

Milestone: "V6 - Workflow Context Optimization"  
Rationale: Qualifies an optional follow-on capability without changing the completed roadmap row or inferring runtime status from it.

## Requirements Reconciliation

Authority: The Original Request sets the batch intent and activation conditions; accepted ADRs and `.ai-factory/RULES.md` bind product ownership; actual HEAD establishes implemented behavior. Historical plans supply evidence with their revision and scope. External docs describe capabilities and do not grant native authority.

| Decision / supported combination | Source and consequence | Verification evidence |
|---|---|---|
| One native feature / external batch | ADR-001/002/004/005 and `docs/integration-api.md`: native execution remains under native ownership. Any future external scheduler owns only its order/cursor; no nested native AI Factory execution. | Phase 1 inventory and current scoped keyed-start tests. |
| Pass versus warn/fail, stale, foreign, contradictory, or missing evidence | Original Request 6 + AI Factory gate result contract: use a consistent final VERIFY pass and independently validate every frozen required check against the exact approved invocation and bytes. | Phase 2 cases include replay, missing checks in both arms, and exact invocation binding; the real V6-03 bundle is the read-only ordering fixture. |
| Preflight, approval and hard budget | Original Request 2/4 and ADR-005: absent capability or uncertain budget refuses admission, pending current human review waits, approved bounded work can proceed only under the trusted owner. No reduced checks or implicit destructive grants. | Native tests and Phase 2 approval and budget matrix. |
| Read-only recovery, retry, uncertain effects and cancel | Original Request 4/5 + V4-06 and `FeatureService.start`: inspect by known ID first. Same-key resubmission can start work if no route exists and must be authorized as a first dispatch; duplicate status does not prove frozen inputs. No identical failed semantic retry or successor admission after a winning stop intent. | Phase 2 fault matrix includes a route without checkpoint, competing advance and cancel-before-admission; Phase 3 covers fallback. |
| Existing documented external option versus proven equivalent | Original Request 1/7/8: capabilities and ownership need verification. Engine history is not a native feature checkpoint. Missing provenance or measurable need keeps NO-GO. | Source and receipt audit, comparable workload evidence only when available. |
| Internal validation versus costs and release | Original Request and existing V2 formal tooling: regressions and fake timings are internal engineering evidence. Real workload value requires admissible matched verified work, signed savings including slower pairs, and attributable actual usage for spend claims. | Phase 2 separates fake timing from workload evidence; Phase 3 applies the disposition rubric. |

## Architecture and Decisions

- **Owner split:** Manual baseline: the operator owns cross-prompt order, the coding host owns execution/session, and the existing trusted boundaries own approvals and verification. Native Lean Weave owns per-feature worktree, wired checks, checkpoints and usage. In a separately admitted external composition, one scheduler may own the cursor and link to keyed results, while the execution host owns processes/actual stop and the coding host owns the agent session. None of those roles grants permission or creates a second feature truth.
- **Preflight and transition:** Freeze deterministic order, identities, required checks and limits before starting; establish owner and authority; perform semantic work only through an admitted OMP/OpenCode lane. Advance only after a trusted structured pass is bound to the prompt, run/attempt, approved scope and verified revision. Retain structured results in the original owner; do not store chat or raw prompts as runtime state. Phases spell out stop/resume behavior; the plan introduces no API.
- **Activation blockers:** No trusted handoff including approval and required check provenance; no admitted external execution lane for the named batch; no measured recurring workload, operational owner, or cost/rollback proof. Existing project evidence does not answer whether a safe equivalent could be configured. If reopened, evaluate existing engines first, with runtime scope separately approved.

## Evidence at Planning

- Offline native/control/OpenCode-client harness and V2/V5 regressions: **121 passed, 5 skipped in 48.82 s** on source/test files unchanged between the two audited revisions, using the existing Python, plugin autoload disabled, no pytest cache, and a fresh scratch base. The five skipped cases require explicit real OpenCode or mini-PTY opt-ins. The elapsed suite time is not an overhead benchmark.
- Previous OpenCode acceptance is scoped in `docs/v3-readiness.md`; real Air remains unverified. The V6-04 synthetic capture did not establish a real invocation-bound Verify result. No OMP/Herdr agent, external engine or eligible fake batch was exercised during planning. No matched task benchmark, provider call, or external certification was performed.

## Task 1 Evidence: Capability Gate

Audit date: 2026-12-12. Read-only inspection; no engine, package or provider invocation.

### Revision and dependency disposition

- HEAD `b39f63200b6ca00527f8824f5102fa8ee5a1ae29`, tree `57a2675e39137d4eb6e2d31c802c9ee907a5e893`.
- `git status --short` showed only `?? .ai-factory/plans/v6-05-batch-workflows/`. `git diff --name-only 62d16a0..HEAD` lists only the four committed V6-04 plan files; no source, test, lock or config drift.
- Dependencies: V6-04 is committed audit-only at HEAD (NO-GO, no retained adapter); V6-03 is a committed audit closeout at `ecb5c20` (managed OMP NO-GO, no eligible matched lifecycle receipts); V4-06 is committed stage closure (worker/managed external runtime/LangGraph NO-GO). V3-01 remains deferred. No prerequisite is missing; none supplies a trusted cross-prompt result.

### Installed versus specified identities

| Tool | Observed identity | Source/evidence level |
|---|---|---|
| OMP | `omp/19.4.9` | Matches the pinned V4-02/V6-03 identity; installed binary probed read-only. |
| Herdr | `herdr 0.9.5` | Matches the pinned V4-05 identity; installed binary probed read-only. |
| OpenCode | `opencode v2.5.1` | Newer than the historically tested 2.4.6 recorded in `docs/v3-readiness.md`; not re-accepted for batch use. |
| Python / pytest | 3.12.14 / 9.2.0 | Local environment; native lane only. |

### External comparison (documented versus demonstrated)

| Candidate | Order/durability claim | Demonstrated in this audit | Trusted check/approval/stop boundary |
|---|---|---|---|
| Direct AI Factory invocation (manual) | Operator owns order; no cursor or queue | Baseline in use; no new probe required | Operator performs transition; advisory skill output only |
| AIF Handoff | FIFO/claims/transitions documented at pinned source | Not run (no installed instance checked) | Queue may advance on `done` while human review is pending; no native check provenance |
| OMP 19.4.9 | Typed RPC goal and opt-in continuation documented | Not run; prior probes were idle | Agent-reported completion, no mediated effect/budget/stop proof |
| Herdr 0.9.5 | Automation and session-restore docs | Not run | Pane idle is not a correlated prompt result; session restore is not process recovery |
| OpenCode v2.5.1 | Headless events/exit and session resume documented | Repository MCP-client tests only (5 opt-in cases skipped) | Exit/JSON does not establish bound checks or approval provenance |
| Temporal | Durable activities and failure detection documented | Not installed/run | Needs an execution worker and a real trusted gate at the activity boundary |
| Argo Workflows | DAG retry/suspend documented | Not installed/run | Needs Kubernetes plus the same trusted task boundary |

No documented-only or idle-probe arm is promoted to a tested equivalent.

### Workload and owner

No named recurring operator workload was supplied: no ordered English input set, stable checkout/worktree identity, required check registry, approval policy, expected frequency, existing baseline, measured operator burden/reliability failure, or accountable operator for incident recovery. Recorded as **missing**; none invented.

### Classification and Phase 2 input

- Minimum missing link: a trusted, invocation-bound VERIFY result with required-check and approval provenance, plus ownership of effects and active stop across prompts. This is not supplied by any current external lane.
- Capability status: native single-feature execution and control are **implemented/reuse**; external batch sequencing is **conditional/unavailable**; no new runner is authorized.
- Phase 2 input: **`external lane unavailable`** — no named workload, no accountable operator, no supported offline fake, and no credible trusted execution/verification boundary to pair against.

### Candidate owner split

If a future proposal is approved: one external scheduler owns only the order/cursor; the execution host owns processes and actual stop evidence; the coding host owns the agent session; the trusted human plus existing admission own permissions; Lean Weave retains native feature state, checks and usage. No new scheduling/result interface is created by this audit.

Fixture check: the V6-03 bundle's four `Phase Index` links resolve on disk, and its checked Tasks 1–4 map one-to-one to the four phase files; used as read-only ordering evidence only.

## Task 2 Evidence: Offline Boundaries

Audit date: 2026-12-12. No product or test file was added or changed.

### Native regression lane

Matching basis: source, selected tests, helpers, `uv.lock`, `pyproject.toml` and test options are unchanged between `62d16a0` and HEAD (the only commit delta is the V6-04 plan bundle). The lane was rerun once at HEAD anyway, with a disposable `mktemp -d /tmp/opencode/lw-v605-pytest.XXXXXXXX` base, `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`, `PYTHONDONTWRITEBYTECODE=1`, `-m 'not network'`, no cache provider, and a 120 s timeout.

Result at HEAD: **121 passed, 5 skipped in 48.31 s**, exit 0. Skips were 4 real-OpenCode smoke cases (`LW_OPENCODE_SMOKE=1` not set) and 1 mini-PTY case (`LW_OPENCODE_INTERACTIVE=1` not set). The elapsed time is local suite time, not an overhead benchmark.

### Eligible comparison arms

None. Phase 1 returned `external lane unavailable`: there is no named workload, accountable operator, supported offline fake, or trusted execution/verification boundary to pair. Therefore:

- the disposable two-prompt fake batch was **not run**;
- the five paired timing runs and all crash/cancel/budget/approval fault cases were **not run**;
- no scheduler, adapter or test fixture was written to make a lane green;
- zero scheduling LLM calls, provider tokens or provider spend occurred.

These arms are recorded as **unrun**, not as passes. The native fakes exercised by the suite cover single-feature checkpoint, budget, recovery, review and scoped-control behavior only.

### Batch applicability decision

Native single-feature building blocks are usable and verified by the lane above. No candidate can be shown equivalent for unattended cross-prompt progression, so the batch lane stays unavailable and **NO-GO is retained** for Phase 3.

## Task 3 Evidence: Disposition

Audit date: 2026-12-12. Outcome code: **NO-GO (audit-only closeout)**.

### Decision and blockers

No separate batch runner, thin runtime adapter or new scheduler is authorized. Blockers, each independently sufficient:

- **Dependency/boundary:** no trusted, invocation-bound cross-prompt VERIFY receipt covering required checks, approvals and source bytes; no effect/active-stop ownership after caller exit.
- **Workload/owner:** no named recurring workload, measured operator burden or accountable operator for operation and incident recovery.
- **Evidence:** no eligible external lane, so fake-batch, fault-matrix and paired timing arms are unrun rather than passed.
- **Value/rollback:** no eligible paired observations, signed savings or exercised rollback drill; net workload value is unknown.

Documented capabilities (OMP goal/plan mode, Herdr automation, OpenCode headless/session APIs, AIF Handoff queue, Temporal, Argo) do not close the gap; none was demonstrated as a trusted equivalent here.

### Fallback

Manual sequencing stays available: direct AI Factory plan/implement/verify commands, and the native `wl feature` / scoped `FeatureService` status, result, resume and cancel surfaces for one feature. Native checkpoints, budgets, approvals, worktrees and usage remain authoritative.

### Reopening gate

Reconsider only under a separately approved proposal that supplies: (1) a named recurring ordered workload with an accountable operator and baseline burden; (2) a demonstrated trusted execution/verification boundary bound to invocation, attempt, approved scope and checked revision; (3) crash-before-acceptance, lost-response, post-pass/pre-cursor, active-stop, hard-budget and approval fault evidence; (4) eligible matched pairs with signed savings including failures and slower runs, plus a successful rollback drill. A missing trusted VERIFY boundary should be addressed as its own narrower problem first.

### Evidence separation and closeout check

- Plan-implementation verification: this bundle's links, tasks and checkboxes.
- Internal regression evidence: 121 passed / 5 skipped native lane above (local, not independent).
- Fake-batch evidence: unrun and recorded as unavailable.
- Real workload benchmark and external-release certification: not performed; formal V2 release tooling untouched.

Static closeout: `git status --short` showed only the untracked plan bundle, and `git diff --name-only HEAD` was empty. No product, test, governance, ADR, rules or release path was changed. Operator cost stayed within the plan estimate; zero provider tokens/spend. There is no activated runtime to roll back.

## Phase Index

1. [Phase 1: Verify owners and qualify the gap](phase-01-capability-gate.md) — Task 1
2. [Phase 2: Check batch boundaries and value offline](phase-02-offline-evidence.md) — Task 2
3. [Phase 3: Close the audit or request a separately approved proposal](phase-03-disposition.md) — Task 3

## Cross-Phase Dependencies

- Task 2 depends on Task 1 for authoritative capability and workload classification. If the external lane is unavailable, Task 2 still reuses or reruns the native regressions once and records the external lane as unrun for Phase 3.
- Task 3 depends on Tasks 1 and 2 for the owner split, fault-test disposition and comparable evidence or recorded absence.

## Tasks

### Phase 1: Capability gate
- [x] Task 1: Qualify the scheduling and verification gap ([details](phase-01-capability-gate.md#task-1-qualify-the-scheduling-and-verification-gap))

### Phase 2: Offline evidence
- [x] Task 2: Check fail-closed transitions and measure eligible comparisons ([details](phase-02-offline-evidence.md#task-2-check-fail-closed-transitions-and-measure-eligible-comparisons)) (depends on 1)

### Phase 3: Disposition
- [x] Task 3: Record the decision and rollback contract ([details](phase-03-disposition.md#task-3-record-the-decision-and-rollback-contract)) (depends on 1, 2)

## Definition of Done

- One documented outcome, including audited NO-GO or ALREADY COVERED, with the workload/owner status, authority boundaries, fallback, and exact reopening evidence.
- No successor release from an untrusted or incomplete VERIFY result in any eligible batch trial; unavailable batch/fault trials are recorded separately, never reported as passes.
- Plan-implementation verification, internal regression/fake evidence, real benchmark evidence, and external-release certification are reported separately. Planning and current NO-GO modify only this bundle.
