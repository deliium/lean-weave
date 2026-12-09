<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Trusted Approvals and Cross-Backend Budget Control

Mode: ultra  
Plan ID: `v4-04-human-control`  
Branch: `main` (existing; select this bundle explicitly by path)  
Created: 2026-12-09  
Audited HEAD: `cdb5a85e69819128a192d76b6ca9565d69f6ab9d` (initial audit and broad offline lane: `f80ad2ac988b5de55ac76a3d21aaffb318ac5ab5`)  
Status: **Implemented and locally verified — narrow native GO delivered. External runtime NO-GO.**

## Capability Inventory and Overlap

| Capability | Status | Evidence and owner |
|---|---|---|
| V3 API/MCP feature status and independent human consent | Implemented / reuse / **ALREADY COVERED** | `src/lean_weave/integration/service.py::{FeatureService,WorkspaceScope}`, `src/lean_weave/adapters/mcp/{tools,approval}.py`; ADR-005. MCP reports status only for approval. Trusted local foreground `wl mcp approve` or host UI uses the same service gate. |
| Nonce, live feature/worktree/HEAD/policy binding, single consumption and cancelled/stale refusal | Implemented / reuse | `src/lean_weave/workflow/{lifecycle,session,orchestrator,state}.py`; ADR-002/004. Strict leased revalidation; durable acceptance precedes effects. `src/lean_weave/executor/approval.py::ToolApproval` owns separately approved write/check scope. |
| Expiry by elapsed wall time | Missing / narrow **GO** | `ReviewGate`, `publish_review_gate`, `validate_review_approval` have no clock or expiry check; a still-bound nonce survives indefinitely until consumed or state changes. Add expiry in that gate and its projections, including legacy local acceptance. |
| Token admission, retries, persistent debit, usage coverage and V1/V2 boundaries | Implemented / reuse / **ALREADY COVERED** | `src/lean_weave/workflow/{budget,context_lifecycle}.py`, `src/lean_weave/providers/deepseek.py`, `src/lean_weave/metrics/{jsonl,analytics}.py`, `src/lean_weave/context/{packer,packing_gateway}.py`; ADR-003/004. Native local hard admission, no provider-bill guarantee. |
| Per-feature currency total, shared external admission and external verified stop | Missing / **NO-GO** for runtime | `src/lean_weave/benchmark/live.py` has separate benchmark-only preflight; `docs/v4-execution-contracts.md` §§3–5 and V4-02 require bypass-proof mediation, attribution and active cancel/teardown. Phase 2 defines the accounting policy without new ledger or pricing service. |
| OMP RPC prompts/forms and optional Herdr process controls | Conditional / **NO-GO** for runtime | Pinned OMP `19.4.9` and observed Herdr `0.9.5`, matched by digest; no approved dispatch/control adapter or proven same-version active teardown. Operator intent and third-party prompts/status stay distinct; record the explicit deny/observation policy in Phase 2. |
| Log and audit retention | Reuse plus operator documentation | `src/lean_weave/logging_setup.py` redacts stderr; existing checkpoint/journal/archive retain their purpose. Personal incident retention is an operator policy; no new audit store. |
| Alternate orchestrator, agent, worker, optimizer, hosted runtime or release certification | Out of scope | ADR-001/002/005 and deferred `.ai-factory/plans/v3-01-langgraph-orchestrator/index.md`. Preserve formal V2 tooling and independent evidence labels. |

**Decision:** Proceed with planning expiry on the existing nonce, current-checkpoint approval projection, and accurate foreground decision receipts. Keep V3 authority and native token caps. The ordered V4-04 report closes OMP execution, Herdr control, and cross-backend hard-budget runtime as **NO-GO** and records native/V3 reuse as **ALREADY COVERED** where applicable. The completed external disposition contains no adapter backlog. The native change still requires implementation approval.

## Original Request

Plan ID: v4-04-human-control
Plan Title: Trusted Approvals and Cross-Backend Budget Control
Milestone: V4 — Agent Execution Interoperability
Dependencies: v4-03-recovery-concurrency; v4-02-omp-backend-adapter disposition (if approved)

## Goal

Preserve trusted local human control across V3 API/MCP, OMP RPC and optional Herdr while clearly distinguishing hard budget enforcement from usage observation.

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

1. Reuse existing approval tokens and FeatureService status; do not mint an independent approval authority in the adapter.
2. Define who may grant/reject approvals via trusted CLI or controlled interactive UI, verify feature/worktree scope, nonce, expiry, and replay refusal.
3. Map OMP agent tool approval prompts and Herdr process controls to explicit policy, distinguishing user intent from agent/tool-originated requests.
4. Define cumulative cost and token usage across retries and subagents; avoid double counting cached/uncached/reasoning/provider categories.
5. If no reliable third-party request admission hook exists, enforce coarse stop/cancel budgets and label the guarantee as best-effort; do not advertise provider-side hard enforcement.
6. Define log redaction, failure and audit event retention for personal use, and default deny for unattended destructive operations.

## Verification and acceptance

- Adversarial tests: self-approval, stale token, cross-worktree token, untrusted MCP approval, cancelled approval, exhausted budget and unknown usage.
- Stop-path tests and no token metrics fabricated; all existing V3 approval tests green.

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

- Testing: yes
- Logging: verbose, fixed safe fields only
- Docs: yes
- Evidence: local source/fixture verification; no paid provider call, package install, branch, or user config change.

## Roadmap Linkage

Milestone: "V4 — Agent Execution Interoperability"  
Rationale: Owner-specified milestone. It was plan-local at the audited revision; `.ai-factory/ROADMAP.md` now records the V4 milestone after verification so future planning and verification share one linkage.

## Requirements Reconciliation

Authority: Original Request sets scope and demands a sequential disposition; `.ai-factory/RULES.md` and accepted ADR-001 through ADR-005 set architectural limits. Executable HEAD and tests establish current behavior; V3 completion plans and published receipts provide historical evidence. V4-01 and V4-02 are prerequisite audits; V4-02 supersedes V4-01's OMP licensing uncertainty for its exact pin, with the same runtime NO-GO.

| Supported combination | Authority and behavior | Verification evidence |
|---|---|---|
| Fresh, presentable V3 review + host `approve`/`resume` + explicit operator action | ADR-005 §7; V3-02/03/06. Same scope and gate; existing state consumes before effects. A fresh legacy local gate still follows the existing binding contract; legacy CLI does not supply strict service presentability or authenticate the operator. | Service single-use/concurrency, TTY and trusted local CLI fixtures; Phase 1 boundary-clock checks. |
| V3 review refused by wrong scope/nonce/digest, cancellation, replay, age, or unknown clock | V3-06 review/cancel rules; Phase 1 adds expiry without a new public reason enum. Unsafe effects retain inspection precedence; strict refusals preserve checkpoint/marker; a cancelled state or clock failure does not renew a decision. | Real scoped/sibling and two-managed-worktree fixtures with distinct keys; stale/replayed/cancelled cases, actual pre-pause checkpoint, exact expiry and pre-save timing. |
| Foreground review expires after presentation; returned decision loses its final TTY receipt; accepted run later interrupts | `src/lean_weave/adapters/mcp/approval.py::run_approval` and `src/lean_weave/workflow/session.py::_resume_leased`; Phase 1 preserves the existing service authority, forbids decision retry after an uncertain receipt, and uses current leased control for local status. | Real PTY expiry and display-failure fixtures; CLI message assertion; interrupted-after-acceptance response has no token. |
| MCP/model sends review request, or ordinary resume without decision | ADR-005; V3-03/04/05/06. Review-only start under grant; approval status redacted; no consent or authority in prompt/tool origin or IDE tool permission. | `test_tools.py`, `test_stdio.py`, `test_approval.py`; OpenCode earlier real-host evidence, live Air unresolved. |
| Native feature V1 / opt-in strict V2 / supported V1 fallback, including repairs, retries and partial usage | ADR-002/003/004; V3-07 measurement. Reserve native workflow rounds and gateway attempts independently; compare billing only with coverage. Neither V2 dependency/anchor limits nor exhausted/uncertain spend opens a new dispatch route. | Matched profiles with checked-in multi-file/repair cases, exact zero-send denial, cache and unknown-coverage fixtures, guarded pack/anchor tests. |
| OMP/Herdr installed (or absent); hard external budget or process-control requested | V4-01 §§3/5 and V4-02 final NO-GO. No launch, authority or persisted state; if later approved without proven request mediation, at most best-effort monitor/stop, explicitly labeled. | Pinned receipts and current hash comparison; no active cancellation, external attribution or vendor cost verification. |

## Architecture and Decisions

- `lean_weave:main`, `wl`, `FeatureService` → existing `FeatureSession` → deterministic orchestrator/`StateStore` stay canonical. No change to provider routing, ledger, SDK dependencies, gating authority, feature schema or V1 defaults/V2 opt-in.
- Proposed choices for review: 24-hour UTC gate lifetime from issue; pending legacy tokens with unknown age fail closed, already accepted runs continue under existing rules, and expiry does not cancel a feature. Wall-clock rollback into the original validity window can make an unconsumed token appear fresh again. See Phase 1 for clock-discontinuity, downgrade and restart handling.
- Runtime budget enforcement ends at the trusted admission boundary. The accounting and best-effort stop policy in Phase 2 is an explicit condition on possible future approved execution. No OMP RPC or Herdr data is treated as trusted control, and no external session snapshot is merged with managed native usage.
- **Dependencies:** V4-03's native post-edit acknowledgement fix and completed receipt landed at `cdb5a85e69819128a192d76b6ca9565d69f6ab9d` during planning. The committed plan records 350 offline passes against `f80ad2a` plus the V4-03 change. Use `cdb5a85` or a verified descendant before Task 1; preserve its effect guard and rerun the bounded candidate tests. Committed V4-02 is complete NO-GO and grants no activation. No independent approval to reopen it was found.

## Planning-Time Verification

- Clean baseline source and tracked plans were read at `f80ad2a` and the subsequent V4-03 delta was reviewed at `cdb5a85`. The V3-02 through V3-07 checked items and `docs/v3-readiness.md` are evidence of their recorded scopes, not V3 live readiness; V3-01 is deferred.
- Locally installed OMP/Herdr digests match the committed receipts. No active agent, live provider or external stop was invoked.
- The Phase 2 lane on a read-only `git archive` of `f80ad2a` in a private Bubblewrap network/PID namespace passed **324 tests, zero skips, five expected V1 source-coverage warnings** in 126.53 s. The first test attempt mounted the snapshot at a different path and seven installed-CLI cases could not start because the `wl` shebang pointed to the original path; the passing run mounted the snapshot and virtualenv at that path. This is a clean-HEAD compatibility receipt, not verification of the proposed expiry change or the V4-03 working changes.
- A second read-only archive lane on `cdb5a85` passed **102 tests, zero skips** in 27.57 s under the same network/PID isolation: `tests/integration/test_control.py`, `tests/integration/test_scope.py`, `tests/adapters/mcp/test_approval.py`, `tests/cli/test_feature_recovery_e2e.py`, `tests/workflow/test_session.py`, and `tests/workflow/test_orchestrator.py`. This confirms the committed V4-03 recovery and adjacent approval baseline. The two lane counts overlap and are not additive.
- **Plan-implementation verification:** completed for the native changes on the candidate recorded under "Implementation Verification (Task 3)". **Real benchmark, provider billing and savings:** not evaluated. **External-release certification:** outside this stage; formal V2 evidence tooling stays intact.

## Implementation Verification (Task 3)

Candidate: audited HEAD `cdb5a85e69819128a192d76b6ca9565d69f6ab9d` plus the
uncommitted candidate diff (18 tracked files, +1074/−52; this untracked plan
bundle is documentation only). `.venv/bin/wl` resolves to
`/home/deliium/src/lean-weave/.venv/bin/python` and imports `lean_weave` from
`/home/deliium/src/lean-weave/src/lean_weave`.

Ran the Phase 3 combined lane twice on that candidate (Python 3.12.14, no paid
provider, no package install, no user-config change). First on the checkout:
**418 passed, 0 failed, 0 skipped, 23 environment warnings in 143.65 s**.
Then a private-namespace rerun using a candidate copy mounted at the original
absolute path, with user/PID/network namespaces unshared, a minimal read-only
system root, private `HOME`/`TMPDIR`, and a cleared environment: **418 passed,
0 failed, 0 skipped, 5 expected V1 source-coverage warnings in 139.28 s**. The
host checkout was not modified by the sandbox run. Both lanes covered the Phase 1
expiry/scope/projection/receipt regressions, existing V3 review/cancel tests,
V4-03 recovery, native budget/usage suites, and the V1/V2 context gates.

Disposition: the expiry and receipt changes are implemented for the native
service and legacy local CLI. OMP execution, Herdr control, and cross-backend
hard-budget runtime remain **NO-GO**; native/V3 pieces remain **ALREADY
COVERED**. No live Air/provider/OMP/Herdr scenario was executed, so the evidence
is internal scripted verification, not live benchmark, billing, or
external-release certification. `.ai-factory/ROADMAP.md` now records the V4
milestone, so verification no longer depends on plan-local linkage.

## Phase Index

1. [Phase 1: Bound the existing review gate](phase-01-authority-and-approval-expiry.md) — Task 1
2. [Phase 2: Define usage and stop guarantees by backend](phase-02-accounting-and-backend-disposition.md) — Task 2
3. [Phase 3: Document operator policy and verify the narrow change](phase-03-operator-policy-and-verification.md) — Task 3

## Cross-Phase Dependencies

- Task 1 requires approved V4-03 recovery baseline and explicit implementation approval.
- Task 2 is independent of Task 1; it relies on the committed V4 audits and the clean V3/native baseline.
- Task 3 depends on Tasks 1 and 2 for final operator documentation and candidate verification.

## Tasks

### Phase 1: Review gate

- [x] Task 1: Add expiry to existing review tokens ([details](phase-01-authority-and-approval-expiry.md#task-1-add-expiry-to-existing-review-tokens))

### Phase 2: Accounting and external disposition

- [x] Task 2: Record the external NO-GO and accounting contract ([details](phase-02-accounting-and-backend-disposition.md#task-2-record-the-external-no-go-and-accounting-contract))

### Phase 3: Operator policy and compatibility

- [x] Task 3: Publish operator policy and verify compatibility ([details](phase-03-operator-policy-and-verification.md#task-3-publish-operator-policy-and-verify-compatibility)) (depends on 1, 2)

## Definition of Done

- Existing single approval gate refuses untrusted, stale, replayed, cross-worktree, expired and cancelled decisions; legitimate scoped review still continues once. Local responses never advertise a consumed gate and receipt loss after a returned decision does not appear as refusal. Existing V3 approvals and settled V4-03 recovery pass.
- Offline evidence proves admitted/denied send and stop boundaries, unknown coverage and strict V2 source guarantees. The operator policy covers safe recovery, redaction and retention.
- The ordered stage report preserves external NO-GO and native reuse, with no speculative runtime work or real cost/savings/certification claims.
