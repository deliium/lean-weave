<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Cross-Client Compatibility and V3 Readiness

Plan ID: `v3-07-e2e-validation`  
Mode: ultra  
Branch: `main` (existing checkout; no branch or worktree created for planning)  
Created: 2026-12-09  
Dependencies: v3-02; v3-03; v3-04; v3-05; v3-06

## Original Request

Plan ID: v3-07-e2e-validation
Plan Title: Cross-Client Compatibility and V3 Readiness
Milestone: V3 — Client Integration
Dependencies: v3-02; v3-03; v3-04; v3-05; v3-06

Goal:
Prove CLI/MCP/OpenCode/PyCharm equivalence, document limitations, and preserve the V2 context-quality baseline.

Shared constraints and source-of-truth rules:
Project: Lean Weave (`lean_weave`), public CLI `wl`, Python entrypoint `lean_weave:main`.
Architecture authority: `RULES.md` and approved ADRs; ADR-002 keeps the minimal deterministic Python WorkflowOrchestrator. The existing `v3-01-langgraph-orchestrator` is DEFERRED and must not be regenerated, overwritten, or silently adopted. Preserve V1/V2 tool approvals, worktree isolation, FeatureState/StateStore, budgets, verification and source provenance. Preserve V1 as fallback until V2 release gates are passed. Linux and open-source-compatible runtime only.
Development discipline: inspect the actual repository, accepted ADRs, completed work, tests, and all plans touching this area BEFORE specifying new code. The roadmap is a hypothesis, not proof that a component is missing. Reuse code and external integrations; document existing coverage and avoid duplicate infrastructure. Where a requirement is already satisfied, mark it as verified and do not implement a second copy. Never weaken release/holdout criteria or claim token savings without paired evidence. No speculative LangGraph, multiagent, vector DB, or hosted service dependencies.

Required work:
1. Run the shared feature fixture with CLI and MCP; verify real OpenCode/PyCharm where available, marking absent clients UNVERIFIED.
2. Check identical status semantics, workspace isolation, approval rules, retries, token budgets and structured failure handling.
3. Measure MCP payload/transport overhead and total internal LLM usage; do not claim external client model costs if unavailable.
4. Keep V1 fallback supported; do not interpret successful integration as V2 retrieval certification.
5. Produce an evidence-linked compatibility matrix, reproducible command log and READY / NOT READY / UNKNOWN V3 assessment.

Verification and acceptance:
Offline protocol tests plus documented environment-limited client runs; regression suite, provenance, redaction and no double execution.
Each phase must include reproducible offline tests, safety and regression checks, and concrete success/failure criteria. Measure required-context coverage and complete-workflow token use when relevant. Never infer independent release status from unit tests.

Out of scope:
No worker, ACP, LangGraph, or release-gate weakening.

Ultra planning output requirements:
- Inspect current source/ADRs/plans first; provide a capability and duplication map.
- Generate `index.md` plus focused `phase-NN-*.md` files using the installed AI Factory conventions.
- For each phase specify exact file changes, interfaces, dependencies, checks, risk, rollback, and measurable acceptance criteria.
- Prefer small independently testable phases; no branches or unrelated work unless existing project policy explicitly requires them.
- If source already satisfies a requirement, verify and mark it complete instead of rebuilding it.
- Keep all plan prompts and generated artifacts in English; preserve the exact plan ID `v3-07-e2e-validation`.
- Do NOT implement the plan as part of planning.

## Settings

- Testing: yes
- Logging: verbose (sanitized metadata only)
- Docs: yes
- Execution: use the explicit bundle path `@.ai-factory/plans/v3-07-e2e-validation/index.md` because multiple bundles coexist on `main`.

## Roadmap Linkage

Milestone: "V3 - Client Integration" (requested display title: “V3 — Client Integration”)  
Rationale: Validate the clients listed under that milestone on one candidate without inferring completeness from the roadmap or modifying it during planning.

## Requirements Reconciliation

Authority: [RULES.md](../../RULES.md) and accepted ADRs govern architecture; public service/CLI contracts, fixture manifests and established tests define behavior. This request adds comparative evidence and an engineering verdict. The roadmap and prior plan checkboxes record scope and history. V2 certification remains under the independent release runbook. ADR-005 refines ADR-001's core-only adapter exclusion; ADR-002 remains in force, and v3-01 is deferred.

| ID / supported combination | Contract and source | Expected state, result and verification |
|---|---|---|
| A. Source-scoped read, known vs missing/foreign feature | ADR-004/005; `FeatureService.status/result/diff`; `docs/integration-api.md` Authority matrix | Bounded status/result/path metadata; indistinguishable `not_found` for missing and foreign IDs; no provider send or checkpoint write. Task 1 plus `test_scope.py`, `test_inspection.py`, `test_stdio.py`. |
| B. Explicit local CLI review vs granted MCP review | ADR-005 §§6–8; `feature.py`, `tools.py`, `FeatureService.start` | One managed worktree and pending gate; MCP binds a key, legacy CLI starts remain unkeyed. Pending resume cannot authorize a patch; CLI's `resume_with_approve` and MCP's `review` are equivalent actions. Task 1 uses fresh pinned fixture origins in both arms. |
| C. Operator approves vs denies, stale or replayed | ADR-005 §7; `FeatureSession`, `FeatureService.decide_review`, MCP `approval.py` | One accepted transition before implementation; a decline leaves pending; stale/consumed decision cannot act again. CLI approval is external to the model; PTY review is outside MCP. Task 1 plus `test_approval.py`, `test_control.py`. |
| D. Success, retry success, exhausted retry, pre-send budget denial | ADR-002/003; `workflow/orchestrator.py`, `integration/service.py::_TERMINAL_STATUS` | Identical business outcomes under matched scripts and budgets, with intentional projection differences. No extra sends from inspection, pre-send denial or terminal replay. `is_error`/CLI exit codes distinguish command refusal from a workflow failure. Tasks 1–2. |
| E. Active cancel intent, settled cancellation, disconnect and keyed recovery | `docs/integration-api.md` Resume and cancel; ADR-005; `test_stdio.py`, `test_timeouts.py` | Explicit cancel persists intent and may eventually settle; disconnect creates no marker or durable job. Same key and payload return the original feature; changed payload conflicts. Task 1 and existing real-wire controls. |
| F. V1 default, explicit V2, explicit V2 with dependency coverage | ADR-004/005; v2-06, v3-03/04/06; packaged `multi_file_feature` and `verify_then_repair` manifests | Observed V1 multi 1/2 and repair 0/1; V2 multi 2/2 in both opt-in arms. Older broad or substring coverage statements are not strict source attribution. Record exact attribution, first-send coverage separately and pre-patch evidence. Tasks 1–2. |
| G. Complete, partial or absent usage vs wire vs host | ADR-003; `docs/benchmarks.md`; `docs/opencode.md` Measurement | Journal and actual sends reconcile across plan/implement/repair; missing stays unavailable. MCP bytes and host events are independent. Use unchanged offline workflow comparison; no independent V2 verdict or savings claim. Tasks 2–4. |
| H. Real host observed vs unavailable/unauthorized | v3-04/v3-05; `docs/opencode.md`, `docs/air-in-pycharm.md` | Assert behavior on named Linux host tuple and actual tool calls. SDK success and historical host success supply separate rows. Absent or unobserved real client is `UNVERIFIED`. Tasks 3–4. |

## Capability and Duplication Map

Inspected the source and tests at `7665349e0f7dce79ae24470698d40fdd5ec38905` plus the existing v3-06 worktree changes. Relevant plan lineage: v1-05–08 (tool execution, verification, workflow/worktree/CLI, offline fixture corpus); v2-06–09 (workflow context, journal and benchmark, baseline and development coverage); v2-10/11 (independent release evidence). The following status statements distinguish code/test coverage from a fresh candidate pass.

| Capability | Existing evidence / disposition | Remaining work |
|---|---|---|
| Minimal workflow, approval, worktrees, budgets and deterministic verify | [ADR-002](../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md), [ADR-004](../../adr/ADR-004-context-isolation-and-state.md), installed fixture oracles and CLI/workflow tests. [v3-01](../v3-01-langgraph-orchestrator/index.md) deferred. | Re-run regression and exact checks. No runtime replacement or change. |
| Versioned scoped Python service | [v3-02](../v3-02-integration-api/index.md) delivered. CLI↔service accounting, handoffs, repairs and cancellation verified by the focused tests below. | Reuse as an anchor for matched review-mode CLI↔MCP; no second service. |
| Local stdio and independent review | [v3-03](../v3-03-mcp-server/index.md) delivered under [ADR-005](../../adr/ADR-005-optional-external-client-protocol-adapters.md). SDK wire, approval, reconnect and service↔MCP parity checks verified below; SDK-free packaging has historical evidence. | Reuse the same test functions and fixture; close direct review comparison and missing terminal/read and wire measurements. Protect current bounds. |
| OpenCode client | [v3-04](../v3-04-opencode-integration/index.md) delivered. Existing actual host and PTY runs with scripted providers observed on OpenCode 2.4.6, MCP 2.3.0; this is historical. | Re-run the same harness; replace the stale-count assertion with an actual before/after read check. No new adapter. |
| Air in PyCharm | [v3-05](../v3-05-pycharm-integration/index.md) completed the guide and example SDK lane. Live Air remains unverified by explicit design; settings and SDK discovery are not Air execution. | Use the existing live runbook and shared fixture when authorized; record a blocker if unavailable. |
| Authorization/lifecycle and redaction | [v3-06](../v3-06-client-security/index.md) is committed as `79eacd05c14fa410e1e708ed89629949fa751139` with all five tasks checked. Targeted contention checks passed at that commit; the v3-06 index records planning-time results rather than a complete post-implementation verification record. | Verify the integrated v3-06 behavior on the candidate and reuse its hardening. Task 2 strengthens the existing fixture accounting projection in place. |
| V1 fallback and V2 baseline | V1 default; V2 and dependency features are opt-in. Existing SDK tests verified source baselines. Installed workflow benchmark, journal analytics and formal release process already exist. | Re-run the development comparison plus strict fixture delivery; no release, blind, live or benchmark policy edits. |

### Planning-Time Validation

On the inspected worktree, using Python 3.12.14 and the existing locked venv (`uv run --offline --locked --no-sync`), with `DEEPSEEK_API_KEY` unset:

- `python -m pytest -p no:cacheprovider -m 'not network' tests/adapters/mcp/test_parity.py tests/integration/test_cli_parity.py tests/cli/test_feature_offline_e2e.py`: **27 passed**, with the expected source-baseline notices and unrelated pre-existing pytest scratch cleanup warnings.
- With the OpenCode opt-in flags unset and a fresh pytest base directory: `python -m pytest -p no:cacheprovider -o addopts='' -q -m 'not network' tests/integration tests/adapters/mcp tests/test_cli_mcp.py tests/test_cli_stats.py tests/test_dependency_policy.py tests/test_logging_setup.py`: **221 passed, 6 skipped** (five optional host cases and the SDK-absent test in an SDK-installed environment). This includes the existing scope, review, redaction and contention regressions. No real-client, package, production-provider or release lane was executed during planning.
- Refinement at `79eacd05c14fa410e1e708ed89629949fa751139`: `test_competing_starts_launch_at_most_one_workflow`, `test_allocation_contention_before_admission_is_busy`, and `test_v2_fallback_uses_v1_builder_for_no_complete_anchor` passed. A scripted CLI probe confirmed `budget_exhausted` with zero sends (`feature_token_limit` locally) and `failed`/`retry_exhausted` after four sends, projected as `failed` by the read-only service. These are source-level checks, not a candidate acceptance run.

## Architecture and Decisions

- No production code, schema, user config, release settings, dependencies or authority changes are planned. Test-only evidence plugs into the existing API/SDK/CLI, `FeatureSession`, gateway and journal. Installed MCP and real hosts remain optional Linux validation surfaces; PyCharm/Air is not a product runtime dependency.
- **Execution gate:** v3-02 through v3-05 are delivered within their documented scope. Confirm that the executable candidate contains the v3-06 hardening commit or an explicitly recorded equivalent. Run the existing v3-06 regression selectors in Task 1 (scope, review/cancel, fixed errors, redaction and both contention cases) and record their results against that revision. A provenance gap or a failing prerequisite blocks dependent validation and is reported by Task 4; route a hardening defect to v3-06. Task 2 owns the v3-07 paired accounting evidence and reuses the existing journal and analytics.
- **Run environment and provenance:** from the project root, prepare locked dependencies in a disposable environment where practical. Use `umask 077`, `export TMPDIR=/tmp/opencode PYTHONDONTWRITEBYTECODE=1`, `unset DEEPSEEK_API_KEY OPENAI_API_KEY LW_OPENCODE_SMOKE LW_OPENCODE_INTERACTIVE`, and `export EVIDENCE="$(mktemp -d "$TMPDIR/lw-v307-evidence.XXXXXX")"`; use `--basetemp` under a fresh scratch root when running a lane. Record clean candidate commit/tree and lock digest, Python/uv/Git/SDK versions, run UTC start, commands, exit codes, counts/skips and actual isolation. Tasks 1–3 may iterate on tests before the freeze. Task 4 binds final lane results or explicit dispositions to one clean executable tree; dirty runs remain development evidence. The in-process pytest socket guard and uv's offline dependency flag are not a child egress sandbox. Use scripted transports and the documented isolated real-host recipe.
- **Evidence ownership:** `docs/v3-readiness.md` will contain a self-contained redacted evidence summary and command log. Supplemental final receipts live outside the checkout and are referenced by ID and digest. Never retain raw prompts, configs, terminal output containing approval material, session identifiers or secrets. Assert required effects and zero unauthorized dispatch rather than relying on UI summaries.
- **Independent verdicts:** V3 compatibility does not certify V2 retrieval, qualify a live release, or show savings. Preserve defaults and cite the separate [V2 release runbook](../../../docs/v2-release-evidence.md). Use `UNKNOWN` when a required client is absent and there is no observed failure; an observed required-lane failure yields `NOT READY`.

## Phase Index

1. [Phase 1: Matched offline CLI and MCP parity](phase-01-matched-offline-parity.md) — Task 1
2. [Phase 2: Transport, usage and context measurements](phase-02-measurement.md) — Task 2
3. [Phase 3: Installed OpenCode and PyCharm client evidence](phase-03-real-client-evidence.md) — Task 3
4. [Phase 4: Candidate regression and V3 readiness](phase-04-readiness.md) — Task 4

## Cross-Phase Dependencies

- Task 1 requires the integrated v3-06 changes and starts with the existing prerequisite checks.
- Task 2 depends on Task 1 for matched arms and independent send counts.
- Task 3 depends on Tasks 1–2 for the shared fixture comparison and measurement contract.
- Task 4 starts once Tasks 1–3 have completed or have a recorded failure/blocker, including cases blocked by an upstream task. Only tasks that met their own completion criteria are checked. Publishing the assessment does not require all validation tasks to pass.

## Tasks

### Phase 1: Matched offline CLI and MCP parity
- [x] Task 1: Match public CLI and MCP workflows ([details](phase-01-matched-offline-parity.md#task-1-match-public-cli-and-mcp-workflows))

### Phase 2: Transport, usage and context measurements
- [x] Task 2: Measure wire overhead and whole-workflow usage ([details](phase-02-measurement.md#task-2-measure-wire-overhead-and-whole-workflow-usage)) (depends on 1)

### Phase 3: Installed OpenCode and PyCharm client evidence
- [x] Task 3: Verify real clients on named host tuples ([details](phase-03-real-client-evidence.md#task-3-verify-real-clients-on-named-host-tuples)) (depends on 1, 2)

### Phase 4: Candidate regression and V3 readiness
- [x] Task 4: Publish the candidate readiness assessment ([details](phase-04-readiness.md#task-4-publish-the-candidate-readiness-assessment)) (requires dispositions for 1, 2, 3)

## Definition of Done

- Exact matched offline cases and regression lanes yield reproducible, candidate-bound results, with assertions for source provenance, sealed operator authority, isolated writes, redaction, budget ceilings and no duplicate execution.
- The published compatibility matrix links each verdict to actual candidates, commands and observations, including explicit real-client limitations, complete-workflow counts, MCP overhead and unavailable external model costs.
- No V1 fallback change, V2 gate weakening, release/holdout claim, production-provider spend assertion or change to deferred v3-01. A truthful blocked, negative or unknown client disposition is acceptable evidence, not a `READY` verdict.

## Execution Outcome

- Tested candidate: `bcdb0f6dc2e43f244895fd44bf9280772e303d3b` (tree `b4d2abfa54fb46e9fb749de4e860e7ff49efe1f1`); the assessment was added in a docs-only follow-up commit.
- Published assessment: [docs/v3-readiness.md](../../../docs/v3-readiness.md).
- Verdict: `UNKNOWN` — all executed CLI, MCP, OpenCode, regression, packaging and workflow gates passed; the real Air UI row remains `UNVERIFIED` (`interactive_agent_session_unavailable`), and the production-provider path plus formal V2 release certification were not evaluated.
- Evidence: local-only receipts bound by SHA-256 in the assessment; source provenance uses the first matching block at or before the first patch response.
