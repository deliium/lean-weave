<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Incremental Invalidation and Context Cache Coherence

Plan ID: `v5-06-knowledge-maintenance`  
Mode: ultra  
Branch: `main` (existing checkout)  
Created: 2026-12-11  
Audited HEAD: `00c9e747b7a842150adb645883450525db77c48a` (tree `1e8c8fa8a2a9876dfcc8a9e68c61407e78d7e509`)  
Status: **Complete — audited ALREADY COVERED / runtime NO-GO.**

## Capability Inventory and Overlap Map

| Disposition | Capability | Evidence at audited HEAD |
|---|---|---|
| **Implemented / preserved** | One workflow and integration authority | `pyproject.toml` scripts and `src/lean_weave/__init__.py::main`; `workflow/session.py::FeatureSession`, `workflow/orchestrator.py`, `schemas/models.py::FeatureState`, `contracts/state_store.py::StateStore`, `workflow/state.py::JsonCheckpointStore`, `executor/approval.py::ToolApproval`, `worktree/manager.py::WorktreeManager`, `integration/service.py::FeatureService` under `src/lean_weave/`. `providers/deepseek.py`, `metrics/jsonl.py`, `workflow/stats.py` own provider effects and usage. Accepted [ADR-001](../../adr/ADR-001-component-boundaries.md), [ADR-002](../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md), [ADR-003](../../adr/ADR-003-llm-provider-deepseek.md), [ADR-004](../../adr/ADR-004-context-isolation-and-state.md) and [ADR-005](../../adr/ADR-005-optional-external-client-protocol-adapters.md) govern these seams. Tests: `tests/workflow/test_feature_e2e.py`, `tests/integration/test_cli_parity.py` and `tests/integration/test_scope.py`. |
| **Implemented / reused** | V2 index and map incremental work | `src/lean_weave/code_index/index.py::CodeIndex._reconcile` reads/hashes all admitted Python, reuses unchanged AST facts, and preserves identity on unique canonical-digest moves; a move with a changed canonical digest is add/remove. `code_index/sqlite_store.py::_replace_rows` rewrites file rows on changed generations. `repository_map/graph.py::refresh_graph` re-resolves changed importers and watchers of changed module buckets, with static reverse references. `tests/code_index/test_incremental.py` and `tests/repository_map/test_incremental.py` cover reuse. Parsing/resolution reuse is distinct from scan, hash, or SQL savings. |
| **Implemented / reused** | Live cache/packing authority | `src/lean_weave/context/provider.py::DeterministicContextProvider`, `context/retriever.py::ContextRetriever`, `context/packer.py::ContextPacker`, `context/dependency_coverage.py::DependencyAnalyzer`, and `context_cache/models.py::CacheProof` keep live scan, scopes, and quotas authoritative. `workflow/context_lifecycle.py::WorkflowContextAdapter` keeps V1 default/fallback and V2 optional. `tests/context_cache/test_dependency_coverage.py`, `tests/workflow/test_context_expansion.py` and `tests/retrieval_dependencies/test_dev_eval.py` cover invalidation, delivery drift and dependency/anchor gates. Cache hits do not make cached packs or closure authoritative. |
| **Implemented / reused with limits** | Git hints, raw evidence, worktree boundaries | `src/lean_weave/context/git_metadata.py::read_retrieval_diff` and `executor/git_diff.py::inspect_git_diff` are bounded path/status views; they do not pair renames or support linked gitfiles. `worktree/git.py` and `worktree/manager.py` preserve scoped identity; `FeatureService.diff` exposes current bounded metadata, not a historical diff. `context/repository.py::FileSnapshot` separates canonical digest and raw revision; `code_index/identity.py::resolve_checkout` separates sibling worktree namespaces. Reuse read-only Git as a fixture hint and the checked map/digests as evidence. |
| **Implemented / reused** | V5 live and retained facts | `src/lean_weave/knowledge/projection.py::require_current`, `knowledge/extraction.py::extract_evidence` and `knowledge/store.py::KnowledgeStore.query/refresh` reprove the live scope. Scope revision includes canonical and raw digests; a changed admitted but unrelated file can conservatively stale a stored selector. Static test/config observations are live V5-02 outputs; the exact V5-03 store does not accept those selector kinds. Its correctness controls passed historically but its absolute 100/150 ms timing limits did not. [V5-03 outcome](../v5-03-knowledge-store/index.md#implementation-outcome); `tests/knowledge/test_store.py`. |
| **Missing / NO-GO; no shipped consumer** | Derived Human Docs, LLM knowledge packages, selective reconciliation for V5 | [V5-04](../v5-04-knowledge-retrieval/index.md#implementation-outcome) added no task-context join: direct extraction sufficed and the local estimate increased (645 baseline, 673 best replacement). [V5-05](../v5-05-focus-docs/index.md#execution-outcome) added no renderer, publication target, or profile cache: authored guides plus direct extraction met the paired tasks. No `src/` callers of the knowledge package outside the package were found at HEAD. An exact prior-observation caller has V5-03; an active derived-output cache has not been demonstrated. |
| **Conditional / audit only** | Transitive impact and ADR pins | The existing import graph provides bounded impact candidates, not proof of transitive behavior or test results. `knowledge/contracts.py::AdrReference` checks typed pin syntax, not existence, current endorsement or permission. A fixed historical Git blob check is a local audit control; `.ai-factory/` remains protected by `context/policy.py`. |
| **Out of scope** | Runtime expansion and formal certification | [V3-01](../v3-01-langgraph-orchestrator/index.md) remains deferred. [V3-02](../v3-02-integration-api/index.md), [V3-03](../v3-03-mcp-server/index.md), [V3-04](../v3-04-opencode-integration/index.md), [V3-05](../v3-05-pycharm-integration/index.md), [V3-06](../v3-06-client-security/index.md) and [V3-07](../v3-07-e2e-validation/index.md) were checked against current authority paths/tests. Real Air is unverified and aggregate V3 readiness is historically `UNKNOWN`. No worker, graph store, new client/SDK contract, duplicate authority or changes to formal [V2 release tooling](../../../docs/v2-release-evidence.md). |

**Decision:** GO for bounded offline audit and local cost comparison. NO-GO for runtime changes, store rollout, or generated-view wiring at this HEAD. V2 already reuses selected work, and explicit V5 proof already fails closed; there is no deployed V5 consumer to justify a new invalidation layer. A demonstrated stale authoritative result or a named, genuinely unmet caller requirement can justify an approved refinement. An audited reuse/NO-GO is a valid completion. Planning verified four targeted existing regressions (real drift, sibling worktree, selector boundary, and workflow tripwire); execution later ran the Phase 2 matrix and paired benchmark (see Execution Outcome).

## Original Request

# v5-06-knowledge-maintenance

Plan ID: v5-06-knowledge-maintenance
Plan Title: Incremental Invalidation and Context Cache Coherence
Milestone: V5 — Verified Knowledge
Dependencies: v5-03-knowledge-store; v5-04-knowledge-retrieval; v5-05-focus-docs

## Goal

Update only knowledge affected by source/test/config/ADR changes and prevent stale derived facts from contaminating task context.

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

1. Use Git diff, source hashes and existing dependency map, not full reanalysis by default.
2. Implement selective invalidation for changed symbols, referenced dependencies, renamed files and test contracts.
3. Tie derived Human Docs and LLM packages to source revision, invalidate cached projections on meaningful changes.
4. Handle source worktrees and external edits safely; if verification cannot prove freshness, mark records stale and omit them from authoritative view.
5. Record update cost and cache hit correctness separately.

## Verification and acceptance

- Mutation-based fixtures, transitive invalidation, rollback, clean worktree provenance; compare incremental vs full rebuild cost and missed invalidations.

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

- Testing: yes — bounded offline cases in scratch.
- Logging: verbose — fixed codes, counts and timings; no source, secrets, prompts or protected paths in logs.
- Docs: yes — use `/aif-docs` for the completion documentation checkpoint; the index carries audit evidence and no product documentation change is required for a NO-GO without user-facing behavior changes.
- Artifacts/prompts: English. No branch or production changes. Use the explicit plan path when selecting this bundle on `main`.

## Roadmap Linkage

Milestone: "V5 - Verified Knowledge"  
Rationale: Requested V5 follow-on. The completed roadmap row is not evidence for this stage and stays unchanged.

## Requirements Reconciliation

Authority: Original Request sets scope. Accepted ADRs and [rules](../../RULES.md) bound authority; committed code and tests establish behavior. V5-03 is code plus a NO-GO rollout disposition. V5-04 and V5-05 are completed decision prerequisites, with no runtime imports to depend on. Historical evaluations are not current benchmark receipts.

| Supported combination | Rule and verification |
|---|---|
| Git hint available, same checkout and fully admitted | Work 1–2: use Git path candidates and checked static old/new reverse maps. Prove freshness against live bytes and full proof scope; compare each mutation to a freshly built oracle. No durable frontier. |
| Clean, unavailable or incomplete hint, raw-only/external drift, or new topology | Work 1–2, 4; ADR-004: empty Git is not proof. Normal admission, separate raw/canonical witnesses and current reproof remain required; refuse if current evidence cannot be established. Compare staged/unstaged/untracked, ambiguity, revocation and siblings. |
| Verified exact prior row, stale/unavailable/inferred row, or no previous row | Work 2 and 4; V5-03: only current verified result contributes to the authoritative subset. Proven compatible no-op replay makes no write; stale/unknown returns no authoritative payload, with typed outcome or refusal. Restore bytes then reprove instead of reviving records by label. |
| Test/config/ADR changes | Work 2–4; V5-02 and ADR-004: test association is static; config projection emits approved key presence and source provenance, not the key's value. Compare removal of a test association, config value drift at unchanged key presence, and config key removal with independent expectations. Verify the historical ADR object in the audited checkout and live drift in scratch; protected bytes never enter task prompts. |
| Authored docs and current direct projections; no published V5 derived views | Work 3 and decision gate: do not invalidate authored docs or build a store for absent outputs. Keep historical ADRs. If an approved future generated consumer exists, require checkout, exact live inputs, scope/policy and renderer/version binding, reproof before reuse, and omission on uncertainty; no historical fallback as current context. |
| Existing safeguards and measured costs | Work 5 and Acceptance: require independent expected facts as well as paired parity. Separate observed hits from fallback recomputation and conservative misses. A reproduced correctness defect remains actionable without valid timings; make timing claims only for complete equivalent strata. No provider savings from estimates and no change to formal release criteria. |

## Architecture and Decisions

- Use existing Git and index/map as diagnostic acceleration; use a full checked rebuild only as an offline control, never a new default refresh path. The audit measures path/hash scans, resolution, and storage separately.
- No changes to `FeatureService`, `FeatureSession`, `FeatureState`, `StateStore`, approvals, worktree routing, provider or usage journal, V1 default/fallback or V2 opt-in behavior. No new product API, schema, caches, or flags.
- Scope of implementation verification for this bundle is correctness of the scratch probes and unchanged product behavior. Phase 3 produces separate matched internal benchmark evidence with bound inputs. Neither can stand in for provider-token data, independent evaluation, or external release certification.
- **Reopening blocker:** no named supported caller with a failed action that requires selective V5 refresh or a generated-view cache. A verified witness calls for approved refinement, with Phase 3's evidence and without reviving the prior V5-04/V5-05 runtime plans by implication.

## Phase Index

1. [Phase 1: Bind the candidate and verify the caller gap](phase-01-capability-gate.md) — Task 1
2. [Phase 2: Compare freshness after each mutation](phase-02-mutation-coherence.md) — Task 2
3. [Phase 3: Measure update cost separately from cache-hit correctness](phase-03-paired-local-cost.md) — Task 3

## Cross-Phase Dependencies

- Task 2 depends on Task 1's pinned local input manifest, fixture recipes and caller binding. Keep comparator controls independent of matched-arm agreement.
- Task 3 depends on Tasks 1 and 2 for frozen inputs and a validated correctness oracle. A reproduced, isolated defect makes the affected arm ineligible for timing but does not block valid independent strata. A failed oracle control blocks comparisons that depend on it.

## Tasks

### Phase 1: Capability gate
- [x] Task 1: Confirm the caller gap before runtime edits ([details](phase-01-capability-gate.md#task-1-confirm-the-caller-gap-before-runtime-edits)) — completed as audited `no_unmet_caller`

### Phase 2: Mutation coherence
- [x] Task 2: Verify the mutation and rollback matrix ([details](phase-02-mutation-coherence.md#task-2-verify-the-mutation-and-rollback-matrix)) (depends on 1) — completed; zero false-fresh results

### Phase 3: Paired local cost
- [x] Task 3: Compare incremental and full checked cost ([details](phase-03-paired-local-cost.md#task-3-compare-incremental-and-full-checked-cost)) (depends on 1, 2) — completed; runtime NO-GO

## Definition of Done

- Bind the capability/disposition audit to actual source and test inputs. Record clean/sibling worktree provenance and typed failure behavior.
- Check the mutation and rollback results against a full rebuild and independent expected facts, with positive and negative comparator controls. An already-covered finding requires no stale authoritative outputs, missed dependencies/anchors, or weakened fallback.
- Record tested behavior, measured update cost, observed cache-hit correctness and external-release status as separate evidence. A well-supported NO-GO closes this stage without adding runtime. An incomplete lane stays incomplete. A reproduced correctness gap goes to approved refinement with its reproduction regardless of the timing verdict.

## Execution Outcome

**Status: Tasks 1–3 complete.** No runtime, schema,
CLI, cache or prompt change was made. The comparison inputs are frozen outside
the checkout under one owner-only `$AUDIT` directory.

Audited HEAD: `00c9e747b7a842150adb645883450525db77c48a` (tree
`1e8c8fa8a2a9876dfcc8a9e68c61407e78d7e509`). Working tree: clean tracked files;
at audit time the four plan files were the only untracked artifacts.

### Phase 1 — caller gap (Task 1)

Binding receipt: `$AUDIT/binding.json`. Inputs: 445 tracked files under
`src/`, `tests/`, `benchmarks/`, `pyproject.toml`, `uv.lock`, the fixed ADR-002
file and the two authored V5-05 references; every local raw byte matched its
pinned Git blob. Runtime: Python 3.12.14, SQLite 3.53.1, pytest 9.2.0,
Lean Weave 0.1.0; the installed `mcp` 2.3.0 was not exercised by any control.

- **Caller result: `no_unmet_caller`.** No `src/` module outside
  `src/lean_weave/knowledge/` imports the knowledge package; only
  `benchmarks/knowledge_*.py` and knowledge tests consume it.
- The real `render_system` slice produced a current declaration, resolved its
  direct `from lean_weave.context.models import ...` import, and completed the
  prior-observation lifecycle (`verified` → `stale` after unrelated test-file
  drift → `verified` after reproof, `changed=True`).
- The four Phase 1 regressions passed (`4 passed in 1.87s`).
- V5-04 and V5-05 remain completed decision prerequisites with no runtime
  consumer, so there is no shipped generated view or retained frontier to
  invalidate. A witness, not absence of a combined API, would justify new
  runtime; none was found.

### Phase 2 — mutation coherence (Task 2)

Probe: `$AUDIT/test_maintenance.py`; receipt: `$AUDIT/mutation.json`.
Fresh-fixture preimage `sha256:46a00764952a05a0493102e165e27026fbab333edae2ed78b325087f31375ba0`.
Eight cases passed, with zero false-fresh results and four openly counted
conservative misses.

| Case | Observed result |
|---|---|
| `noop_unrelated` | No-op query/refresh left the store database byte-identical and journal-free; an out-of-scope `unrelated.py` edit kept the narrow fact verified; including it conservatively staled the wider slot; incremental graph equalled the fresh rebuild. |
| `signature_transitions` | Staged `value: str` and unstaged `item: str` spellings were observed at the same start line; the old row returned `stale`, refresh wrote once (`changed=True`), a repeat refresh was `changed=False`; the reverse closure from `base` contained `base`, `middle`, `top` and `tests/test_base.py`; a commit with no live diff kept the row current. |
| `raw_bytes` | CRLF-only rewrite left canonical V2 digests equal but failed V5 raw proof (`stale`); A→B→A restoration returned `verified` without a write. |
| `moves` | Byte-identical move preserved the unique file ID and lost the old resolved edge; the old scope refused, the new selector was `missing` without a write; move-plus-edit became add/remove (no identity transfer); delete/recreate matched a fresh rebuild. |
| `delete_ambiguity` | With the competing `src/pkg/base/__init__.py` inside the requested scope, the V2 graph was `ambiguous` and the exact V5 selector returned `conflict` with `fact is None` and no write; out-of-scope ambiguity is invisible to a bounded scan by design. Missing file and `.gitignore` changes refused rather than returning stale data. |
| `test_config_adr` | Removing the test-body call kept the import header/static import but removed the `test_association`; editing `[project.scripts]` kept the approved key while changing its origin raw digest and batch revision; removing the table removed the observation; the ADR-002 historical blob/heading matched the audited object database while the fixture copy's live heading drifted; markdown never enters an admitted proof scope. |
| `revocation` | A revoking `read_filter` refused both query and extraction; a foreign owner saw `missing`; missing/ignored paths refused; restored bytes reproved. Existing first-row rollback, sibling-worktree and foreign-owner regressions were replayed in the Phase 2 lanes. |
| `pack_parity` | Warm, cold and cache-disabled packs were semantically equal before and after a source edit; dependency evidence retained the required anchor and refreshed the edited fragment digest. |

Verification lanes: `77 passed` (code index/map/cache/packing/execution),
`101 passed` (knowledge/store/extraction/retrieval), `8 passed` (external
probe). No missed invalidation, parity, anchor or dependency regression was
reproduced.

Comparator controls: `$AUDIT/comparator_controls.py` produced
`$AUDIT/control.json`
(`sha256:d59a154491df5592d33110cc35609e7f7e02a194913be0e67145b006548d6d76`)
with seven checks. The genuine pack and graph pairs passed; removing the
required `compute` anchor from both pack arms kept parity but failed the anchor
expectation; changing a target path in one arm only failed parity; and mutating
one graph node path failed graph parity. Phase 3 separates measured update cost
from cache-hit correctness below.

### Phase 3 — paired local cost (Task 3)

Driver: `$AUDIT/measure_maintenance.py`; receipt: `$AUDIT/cost.json`.
Validated against `binding.json` and `mutation.json` by raw digest, current
HEAD/tree, the full 445-file input manifest and the rematerialized fixture
preimage. Five strata, 2 untimed warm-ups and 20 adjacent measured pairs each;
arm order alternated; fixture staging and seed builds excluded from timings.
Elapsed 10.2 s against the 300 s cap; zero incomplete lanes.

Update lane (incremental `update → read_generation → refresh_graph` versus full
`build → read_generation → build_graph`, milliseconds):

| Stratum | Incremental p50 / p95 | Full p50 / p95 | Incremental parses / resolvers | Full parses / resolvers |
|---|---|---|---|---|
| `real_render_noop` | 5.17 / 6.64 | 11.61 / 13.93 | 0 / 0 | 60 / 60 |
| `synthetic_noop` | 2.31 / 3.69 | 3.39 / 4.96 | 0 / 0 | 120 / 120 |
| `synthetic_signature_edit` | 3.47 / 3.94 | 3.15 / 3.74 | 20 / 60 | 120 / 120 |
| `synthetic_signature_edit_50_importers` | 12.23 / 13.09 | 11.35 / 13.11 | 20 / 1060 | 1120 / 1120 |
| `synthetic_signature_edit_100_unrelated` | 17.21 / 19.39 | 15.53 / 21.10 | 20 / 60 | 2120 / 2120 |

Parsing reuse is real and large (one file per edit versus the whole checkout),
but it does not produce a consistent wall-clock win. Incremental p95 is modestly
worse on `synthetic_signature_edit` (3.94 vs 3.74 ms), roughly equal on
`50_importers` (13.09 vs 13.11 ms), and about 8% lower on `100_unrelated`
(19.39 vs 21.10 ms); the `100_unrelated` p50 remains higher (17.21 vs 15.53 ms).
Admission, hashing and row publication still dominate, and the no-op/real-render
strata have no caller action to accelerate. No stratum meets the pre-registered
future-candidate gate of ≥20% lower p95 with ≤5% control regression; the gate is
not applied to a correctness repair.

Hit lane (V2 `ContextPacker`, warm enabled cache versus cache-disabled control,
same policy/scope/request):

| Stratum | Warm p50 | Disabled p50 | Observed hit | Cache outcomes |
|---|---|---|---|---|
| `synthetic_noop` | 13.25 | 7.51 | 220 | `hit=220` |
| `synthetic_signature_edit` | 29.27 | 7.65 | 400 | `hit=400`, `invalidated=100` |

Warm and cold packs were semantically equal after every transition; no missed
invalidation. The warm path is materially slower than the disabled control on
both strata, so there is no demonstrated warm-cache speed benefit at this scale,
only correct reuse of spans/facts. A positive observed hit exists, so the
measurement is eligible; the delta is a local component cost, not a provider
saving.

V5 lane (`KnowledgeStore` versus direct `extract_evidence`, milliseconds):

| Stratum | Store operation | Store p50 | Direct p50 | Mismatches |
|---|---|---|---|---|
| `synthetic_noop` | warm query | 2.08 | 1.93 | 0 |
| `synthetic_signature_edit` | changed refresh | 2.71 | 1.96 | 0 |
| `synthetic_signature_edit_50_importers` | changed refresh | 3.13 | 2.34 | 0 |
| `synthetic_signature_edit_100_unrelated` | changed refresh | 3.61 | 2.79 | 0 |

Every verified store result matched the exact direct observation by source
digest; every changed refresh wrote once and reproved. The retained store is
modestly slower than direct extraction on these local components, consistent
with the historical V5-03 NO-GO and with live reproof remaining mandatory.

### Disposition

**ALREADY COVERED / runtime NO-GO. NO-GO / no consumer for the omitted V5-04
retrieval join and V5-05 generated views.**

- Zero false-fresh results, zero missed invalidations, full checked graph
  parity, unchanged V2 anchor/dependency gates and unchanged V1 default/fallback.
- The caller gap is `no_unmet_caller`; the shipped paths already complete the
  supported actions, and the only measured regressions are path overheads, not
  stale authority.
- No runtime, schema, CLI, store rollout, prompt, provider or release-tooling
  change is justified. `release_status` is `out_of_scope`; this is internal
  engineering evidence, not provider spending, independent evaluation or formal
  V2 release certification.
- Reopening requires a named supported caller whose action fails, plus a fresh
  equivalent comparison (and fresh V5-03 100/150 ms evidence for any store
  rollout proposal).
