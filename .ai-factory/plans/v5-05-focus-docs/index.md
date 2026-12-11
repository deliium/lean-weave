<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Human and LLM Documentation Views from Shared Facts

Mode: ultra  
Plan ID: `v5-05-focus-docs`  
Branch: `main` (current checkout; no planning branch)  
Created: 2026-12-11  
Audited HEAD: `31411c16daeb5fd392072c9f584bf6052219ed62`  
Status: **Completed: audited NO-GO after Task 1; Tasks 2–4 skipped/inapplicable.**

## Capability Inventory and Overlap Map

| Status | Capability | Verified overlap at audited HEAD |
|---|---|---|
| Implemented / preserve | V1 workflow, tools, state and approvals | `src/lean_weave/__init__.py::main`, `pyproject.toml` scripts, `workflow/session.py::FeatureSession`, `workflow/orchestrator.py`, `schemas/models.py::FeatureState`, `contracts/state_store.py::StateStore`, `workflow/state.py::JsonCheckpointStore`, `worktree/manager.py::WorktreeManager` and `executor/approval.py::ToolApproval` in `src/lean_weave/`; `tests/workflow/test_feature_e2e.py`, `tests/workflow/test_state.py`. ADR-001/002/004 govern boundaries. |
| Implemented / reuse narrowly | V2 index/map/retrieval/packing/cache | `src/lean_weave/app.py::create_code_index/create_context_cache/create_context_packer`, `context/provider.py::DeterministicContextProvider`, `context/packer.py::ContextPacker`, `context/dependency_coverage.py::DependencyAnalyzer`, `workflow/context_lifecycle.py::WorkflowContextAdapter`; `tests/context/test_dependency_coverage.py`, `tests/workflow/test_context_lifecycle.py`, `tests/benchmarks/test_retrieval_pack.py`. Source selection/packing and anchors already exist; reuse their checked evidence path through V5-02 and the existing local counter. No context-path join. |
| Implemented / reference | V3 service and client integration | `src/lean_weave/integration/service.py::FeatureService`, `adapters/mcp/tools.py`, `cli/commands/mcp.py`; `tests/integration/test_cli_parity.py`, `test_scope.py`, `test_control.py`. [V3-02](../v3-02-integration-api/index.md), [V3-03](../v3-03-mcp-server/index.md), [V3-04](../v3-04-opencode-integration/index.md), [V3-05](../v3-05-pycharm-integration/index.md), [V3-06](../v3-06-client-security/index.md), [V3-07](../v3-07-e2e-validation/index.md) supply delivery context; [readiness](../../../docs/v3-readiness.md) limits claims (real Air UI unverified; aggregate readiness unknown). ADR-005 retains one authority and optional local adapters. |
| Implemented / reused | V5-01 live records; V5-02 extraction | [V5-01](../v5-01-knowledge-contracts/index.md) and [V5-02](../v5-02-evidence-extraction/index.md). `knowledge/contracts.py::SourceEvidence`, `knowledge/projection.py::require_current`, `knowledge/extraction.py::extract_evidence` in `src/lean_weave/`; `tests/knowledge/test_extraction.py` verifies real scoped evidence and drift. `EvidenceBatch` describes syntax/static relations, not arbitrary behavioral truth; it is not a serialized record. |
| Implemented / reuse | Human rationale/examples and narrow renderers | `docs/architecture.md`, `docs/knowledge-records.md`, `docs/integration-api.md`, `docs/context-packing.md`, and local `aif-docs` already serve human prose and focused examples. `src/lean_weave/repository_map/render.py`, `context/render.py`, `benchmark/report.py` generate map, prompt, and benchmark output respectively. First compare direct extraction plus existing guides; do not duplicate guides or add Markdown framework dependencies. |
| Implemented / reuse narrowly | Accounting | `src/lean_weave/context/packing_tokens.py::ConservativeByteCounter`, `metrics/analytics.py::aggregate_usage`, `workflow/stats.py`; `tests/context/test_packing_tokens.py`, `tests/test_workflow_telemetry.py`. Reuse the local counter. Do not write or reinterpret attempt telemetry. ADR-003 is provider rationale, not current measurements. |
| Closed / NO-GO | V5-03 rollout and V5-04 retrieval consumption | The [V5-03](../v5-03-knowledge-store/index.md) explicit store is committed but missed local rollout limits. [V5-04](../v5-04-knowledge-retrieval/index.md) § Execution Outcome supersedes its older planning context: direct V5-02 sufficed and the join increased local estimates (645 baseline, 720 additive, 673 best replacement). Downstream tasks were skipped. Treat the completed audit as the dependency disposition; no retrieval or store runtime is needed here. |
| Missing / conditional | Paired documentation profiles and selective generation | No examined Lean Weave entry point composes two bounded, source-cited views from one selected fact set with view-specific omissions and refresh. Read-only probes found the selected direct anchors and admitted the expanded `debugging`, `integration`, and `refactoring` support scopes with unchanged declaration entries. Combining service and contracts as entry files exceeded existing bounds. Confirm practical need against the compact, source-equivalent existing path before adding a renderer. |
| Out of scope | LangGraph, automatic context, LLM synthesis, duplicate infrastructure, external validation | [ADR-002](../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md) and [V3-01](../v3-01-langgraph-orchestrator/index.md) retain deferral. No client/IDE SDK work, provider call, persisted fact store, background execution, vector or graph store, semantic attention claims, or changes to formal V2 evidence tooling. |

**Decision gate:** GO for Task 1’s bounded comparison. Conditional GO for explicit offline documentation generation only if real source-linked tasks expose an observable gap in the combined existing guide-plus-extraction path. A guide remaining unchanged after an edit is not enough. NO-GO for prompt injection, workflow/retrieval hooks, or consuming the V5 store. An audited NO-GO is a valid completion; once decided, mark downstream work skipped/inapplicable by disposition. The planning probe demonstrates source feasibility, not usefulness, measured readiness, or approval to add code.

## Original Request

Plan ID: v5-05-focus-docs
Plan Title: Human and LLM Documentation Views from Shared Facts
Milestone: V5 — Verified Knowledge
Dependencies: v5-01-knowledge-contracts; v5-04-knowledge-retrieval

## Goal

Generate focused human-readable Markdown and compact agent context from one evidence-backed technical fact layer.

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

1. Define a small set of focus profiles: architecture, public_api, implementation, debugging, refactoring, integration, maintenance.
2. Profile priorities, exclusions, output budgets, omissions and mandatory fact retention must be deterministic where possible.
3. Produce Human Docs for rationale/examples and LLM view for contracts/invariants/failures/source references; no two manually maintained truth stores.
4. Regenerate only affected generated docs; preserve historical ADRs and operator-authored explanations.
5. Where LLM synthesis is unavoidable, require source references, explicit authorization/budget, and fact-verification review; never claim semantic attention allocation guarantees.

## Verification and acceptance

- Snapshot/reference tests, no unsupported claims in verified docs, critical fact preservation, no generic filler, measured token overhead and doc usability sampling.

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
- Artifacts/prompts: English
- Git: current checkout only for planning; no branch, worktree, commit or push authorized here.

## Roadmap Linkage

Milestone: "V5 - Verified Knowledge"  
Rationale: Requested V5 follow-on using the existing evidence layer; the completed milestone is not reopened or edited by this plan.

## Requirements Reconciliation

Authority: Original Request defines the deliverable and explicit constraints; accepted ADRs and `.ai-factory/RULES.md` constrain architecture. Current code and tests establish behavior and admissible facts; operator guides and ADRs provide human rationale. Roadmap and completion checkboxes do not prove runtime behavior. A review pin only binds an explicit maintainer assertion to evidence at the reviewed revisions.

| Decision / supported combination | Source | Verification and effects |
|---|---|---|
| Ordinary authored docs or exact static fact lookup; existing tools suffice | Original Request Decision gate; knowledge guide and installed `aif-docs`; V5-04 outcome | Task 1 compares the combined existing path with a compact, source-equivalent packet, using a covered lookup and distinct unpinned-change, pinned-drift and unselected controls. Without a paired-use gap, record audited reuse/NO-GO. |
| Explicit profile + current required facts + sufficient budgets | Original Request work 1–3; V5-01 / V5-02 current proof | Task 2 returns two ephemeral views, with all mandatory fact IDs/citations and no storage. Real Lean Weave scopes and reference snapshots required. |
| Optional absent/ambiguous or over cap; required facts valid | Original Request work 2 and acceptance; current extractor emits typed uncertainty | Explicit `unavailable`/`budget` counts, continue with retained rows. Unknown observation kinds are excluded, not repackaged; deterministic boundary tests. |
| Invalid input/scope, revoked/stale evidence, incompatible reviewed pin, or mandatory overflow | Rules §§ context/secrets; `extract_evidence` and live `SourceEvidence`; cited enforcement and review tests | Refuse before publishing or return no pair. A change confined to a pinned implementation file requires review even if the public declaration/test is unchanged. No old artifact serves as fallback proof. Test caps, mutation, filter revocation, and review. |
| Explicit `render`/`check` or `sync` with missing/changed/identical owned output | Original Request work 4; documented ownership of human docs | Documented `-B` commands avoid bytecode writes. Only sync may publish to one target; changed/missing bytes publish atomically and identical bytes keep mtime. Unsafe, unowned or changed entries receive typed refusals. A failed stdout stream may already have emitted a prefix. |
| No synthesis needed; otherwise claim cannot be checked | Original Request work 5; ADR-003 provider boundary and rules | Deterministic wording, reviewed assertions and human links only. Future model use needs separate authorization, hard budget, exact source references and fact-verification review. No synthesized placeholder or attention guarantee. |
| Local correctness, estimation and usability vs. external release evidence | Original Request acceptance and shared rules; V2 formal evidence docs; existing V1/V2 regression gates | Task tests verify behavior; offline comparison uses equivalent mandatory facts/citations and labeled full-envelope deltas. No sample means readiness is pending even if functionality is verified. No external release evidence required or claimed. |

## Architecture and Decisions

- Trusted explicit root/profile → one scoped `extract_evidence` call → fixed selectors and reviewed pins on the named source, enforcement and tests → one transient fact tuple → two independent, budgeted views. No second source of operational truth.
- Developer-only module; no `wl` command, config key, provider dispatch, client/adapter contract or published service. Additional invocation overhead is local; default prompt overhead is zero. V1 default/fallback and V2 optional anchors/dependency gates remain authoritative.
- Affected output is defined by changed rendered bytes for the exact profile/view. Output paths are private outside-checkout artifacts, generated on explicit request; authored explanations and historical ADRs are referenced, not regenerated.
- Implementation verification: snapshots, factual/source checks, refusals, selective writes, and unchanged regression lanes. Benchmark evidence: separately measured artifact/full-envelope and elapsed local cost plus a bounded human usability sample. External release certification and provider usage/savings are not inferred from either. No implementation or benchmark ran during planning.

## Phase Index

1. [Phase 1: Prove the documentation gap](phase-01-gap-and-baseline.md) — Task 1
2. [Phase 2: Project checked facts into two views](phase-02-facts-and-views.md) — Task 2
3. [Phase 3: Regenerate only changed outputs](phase-03-selective-regeneration.md) — Task 3
4. [Phase 4: Verify local usefulness and overhead](phase-04-offline-acceptance.md) — Task 4

## Cross-Phase Dependencies

- Task 2 requires Task 1 GO and the existing V5-01/V5-02 contract. V5-04's audited NO-GO is a completed dependency decision, not an API prerequisite.
- Task 3 requires Task 2's evidence and output invariants.
- Task 4 requires Tasks 1–3 and the frozen audit baseline. If Task 1 returns NO-GO, Tasks 2–4 are inapplicable.

## Tasks

> Tasks 2–4 are checked only to close the ledger after the audited Task 1 NO-GO. They were **not implemented**; each line is explicitly marked skipped/inapplicable.

### Phase 1: Prove the documentation gap
- [x] Task 1: Confirm the gap before code changes ([details](phase-01-gap-and-baseline.md#task-1-confirm-the-gap-before-code-changes)) — completed as audited NO-GO

### Phase 2: Project checked facts into two views
- [x] Task 2: Build two bounded views from checked facts ([details](phase-02-facts-and-views.md#task-2-build-two-bounded-views-from-checked-facts)) (depends on 1) — skipped — inapplicable (Task 1 NO-GO); not implemented

### Phase 3: Regenerate only changed outputs
- [x] Task 3: Add explicit selective regeneration ([details](phase-03-selective-regeneration.md#task-3-add-explicit-selective-regeneration)) (depends on 2) — skipped — inapplicable (Task 1 NO-GO); not implemented

### Phase 4: Verify local usefulness and overhead
- [x] Task 4: Gate the candidate on local evidence ([details](phase-04-offline-acceptance.md#task-4-gate-the-candidate-on-local-evidence)) (depends on 1, 2, 3) — skipped — inapplicable (Task 1 NO-GO); not implemented

## Definition of Done

- Audited NO-GO with reproducible evidence and skipped phases, or an evidence-checked, bounded pair of views and selective generation that pass local acceptance.
- Critical facts and full references retained; no unsupported claims, generic filler, hidden omission, historical rewrites or weakened default paths.
- Attach independent categories of evidence to the plan: functional verification, internal measurements and sample, and the explicit out-of-scope formal release status.

## Execution Outcome

**Decision: audited NO-GO.** No runtime renderer, profile module, CLI entry point or
publication target was added. The existing authored guides plus direct
`extract_evidence` complete both frozen cases with equivalent mandatory facts and
citations; no needed action failed. Tasks 2–4 are skipped/inapplicable, not
implemented.

Audited HEAD: `31411c16daeb5fd392072c9f584bf6052219ed62` (2026-12-11).
Scratch (outside checkout): `/tmp/opencode/v5-05-focus-docs/`.

### Frozen extraction scopes

One checked batch per profile, exact phase-02 entry/supporting paths, no refusal.
All mandatory selectors, optional selectors and config keys resolved.

| Profile | Scope revision | Evidence | Observations | Issues | Mandatory / optional / config |
|---|---|---|---|---|---|
| `architecture` | `56e9c2b0548e` | 68 | 151 | 58 | all found |
| `public_api` | `a7539b358dc6` | 75 | 126 | 52 | all found |
| `implementation` | `4c8439c91353` | 40 | 67 | 34 | all found |
| `debugging` | `80b1248eed82` | 188 | 245 | 178 | all found |
| `refactoring` | `52305ff2825c` | 96 | 200 | 75 | all found |
| `integration` | `2f3e57c2e4ae` | 121 | 158 | 93 | all found |
| `maintenance` | `f309c5c999d2` | 38 | 74 | 27 | all found |

`integration` used `integration/service.py` as its only entry; the
`contracts.py` + `service.py` pair was not attempted (planning already observed a
bounded-limit refusal). Issues are typed analyzer uncertainty, not selector
failures. Receipts: `/tmp/opencode/v5-05-focus-docs/profile-audit.json`.

### Frozen cases and compact baselines

Recipe: exact `declared_signature`/`config_key` values from the audited batch,
shortest complete guide-supported reviewed sentences, and the same required
source/test anchors as the phase-02 oracle. Format
`kind<TAB>value<TAB>reference[;reference...]`, LF, one trailing LF.

| Case | Rows | Text units (bytes) | Full envelope | Packet SHA256 |
|---|---|---|---|---|
| `debugging` | 2 | 781 | 1117 | `sha256:ae4e6fa189f2af3bca44f77b3721ca18ffe79ca0b21c84dea1de19cb4dcbe546` |
| `maintenance` | 3 | 539 | 858 | `sha256:cc02d54a19e247c1387e65ded0bd35b72efd77286401414f23dc89a32b244c0a` |

Full envelope = the fixed offline system/user payload with the frozen question
and the packet as the only reference artifact; counted with
`ConservativeByteCounter`, never sent. Requests: `debugging-packet.tsv`,
`maintenance-packet.tsv`, `packets.json`.

Guide material used for discovery, measured only for disclosure and not copied
into the packets: `docs/integration-api.md` § Review 2895 bytes and § Stable
errors 1433 bytes; `docs/knowledge-records.md` § Evidence kinds 1656 bytes;
`docs/context-packing.md` § Accounting 917 bytes.

Row-by-row oracle coverage:

| Case / row | Oracle fact | Resolution | References |
|---|---|---|---|
| `debugging` / 1 | `FeatureService.decide_review` declaration | extraction `declared_signature` | `service.py:795-839` |
| `debugging` / 2 | `review.single_use`: consumed once; stale digest or wrong token → `approval_conflict`; named coverage | guide § Review + source guard + tests | `service.py:795-839`; `session.py:271-302`; `orchestrator.py:1239-1316`; `lifecycle.py:302-345`; `test_control.py:105-134::test_valid_approval_is_consumed_once_before_implementation`; `test_control.py:137-178::test_stale_digest_wrong_token_and_tampering_never_continue` |
| `maintenance` / 1 | `project.scripts` presence only; values never copied | extraction `config_key` + guide § Evidence kinds | `pyproject.toml:1-55` |
| `maintenance` / 2 | `ConservativeByteCounter.count_text` signature | extraction `declared_signature` | `packing_tokens.py:61-62` |
| `maintenance` / 3 | `counter.estimate`: UTF-8 byte count, local estimate, not provider usage | guide § Accounting + named test | `packing_tokens.py:53-65`; `test_packing_tokens.py:38-44::test_conservative_counter_counts_utf8_bytes_and_framing` |

Minimality check: no optional rows or generic setup. In `debugging`/2, removing
“consumed once” loses the single-use fact and removing “stale digest or wrong
token returns `approval_conflict`” loses the failure fact; each of the six
required anchors is a distinct mandatory pointer. In `maintenance`, removing
“present only; values are never copied” loses the key-presence conclusion and
removing “not provider usage” loses the accounting distinction; both anchors are
required.

### Covered control and edit probes

- `public_api` signature lookup alone is answered by direct V5-02 extraction
  (mandatory and optional declarations present in one batch); no runtime polish
  is justified by this control.
- Renaming the `FeatureService.status` parameter (`request` → `req`, 1228 lines
  before and after) changed the extracted signature while preserving line count.
- Appending a comment to pinned `workflow/lifecycle.py` left observations and
  issues unchanged but changed that file's `raw_revision`
  (`sha256:7d82eb33…` → `sha256:08b5cdbb…`), so a recorded pin detects the change;
  it is not silently refreshed.
- Changing an unselected `pyproject.toml` or adding an unrequested
  `context/render.py` left observations and evidence identical; only the
  per-run checkout revision differed because each probe tree is a distinct root.
- Receipts: `/tmp/opencode/v5-05-focus-docs/edit-probes.json`.

### Existing-path trial

| Needed action | Result |
|---|---|
| Both views agreeing on current facts | One packet is the single fact set for the human explanation and the compact reference sheet; no second truth store exists. |
| Detecting stale reviewed material | Per-file `raw_revision` plus the named offline tests detect a pinned-file change; the operator records pins in the frozen recipe. |
| Regenerating affected views without redoing others | Not applicable: there is one packet, and updating an affected row is a single edit. No second generated view exists to preserve. |

Real source-change witnesses are the parameter rename (selected fact changes),
the pinned comment (pin changes, observations do not) and the unselected change
(selected facts unchanged). None requires a new runtime: re-running extraction,
re-checking pins and updating the affected row is documented reuse. The absence
of a one-call wrapper or automatic selective writer is a convenience, which the
plan explicitly rejects as sufficient cause. No scan weakening or V5-04 reopening
is needed.

### Verification and evidence categories

- Phase 1 lane: 82 tests passed, exit 0 (`pytest-baseline.log`).
- V2 regression controls: `test_candidate_arm_enables_dependency_coverage` and
  `test_v2_strict_refuses_no_complete_anchor_before_implement_dispatch` passed
  (`v2-controls.log`).
- Named reviewed tests: 3 passed (`reviewed-tests.log`).
- Human sample questions resolve to the existing guide: review-decision example
  at `docs/integration-api.md` § Review (lines 148–159); accounting explanation
  at `docs/context-packing.md` § Accounting (line 128).
- Implementation verification: offline extraction, probes and tests above.
- Internal offline measurement: packet text/full-envelope units and section
  bytes; no model call, usability sample, wall-clock claim or savings claim.
- External release certification: out of scope and not claimed.

### Alternative and cost

Continue using `docs/integration-api.md` §§ Review and Stable errors,
`docs/knowledge-records.md` § Evidence kinds, `docs/context-packing.md`
§ Accounting, explicit `extract_evidence` calls and the named offline tests.
No `focus_docs.py`, `_focus_profiles.py`, CLI, sync target, config key or docs
rewrite. Provider calls: 0; spend: $0; repository changes: this plan outcome only.
