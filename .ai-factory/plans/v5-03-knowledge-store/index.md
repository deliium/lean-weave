<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: Incremental Provenance Store and Fact Lifecycles

- Plan ID: `v5-03-knowledge-store`
- Mode: ultra
- Branch: `main` (existing)
- Created: 2026-12-11
- Audited HEAD: `085d87de56296b0845238370dd72de964aca52cb` (tree `56d35cc9c6eab8c90e8d318f77c18cff78dfdc08`)
- Dependencies: [v5-01-knowledge-contracts](../v5-01-knowledge-contracts/index.md) committed; [v5-02-evidence-extraction](../v5-02-evidence-extraction/index.md) present only in the working tree at audit time.
- Status: **Implemented — opt-in runtime delivered and locally verified; rollout disposition NO-GO on the recorded host/corpus (see Implementation Outcome).**

## Capability Inventory and Overlap

| Disposition | Capability | Audited source and boundary |
|---|---|---|
| **Implemented / reused** | Authoritative workflow state, approval and accounting | `src/lean_weave/contracts/state_store.py::StateStore`, `workflow/state.py::JsonCheckpointStore`, `schemas/models.py::FeatureState`, `workflow/session.py::FeatureSession`, `workflow/orchestrator.py::MinimalWorkflowOrchestrator`, `worktree/manager.py::WorktreeManager`, `executor/approval.py::ToolApproval`, `providers/deepseek.py::DeepSeekProvider`, `metrics/jsonl.py` and `workflow/stats.py` within that package. State owns feature control, not knowledge lifecycle. [ADR-001](../../adr/ADR-001-component-boundaries.md), [ADR-002](../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md), [ADR-003](../../adr/ADR-003-llm-provider-deepseek.md), [ADR-004](../../adr/ADR-004-context-isolation-and-state.md). |
| **Implemented / reused** | Strict admission, checkout identity and verified syntax records | `src/lean_weave/context/repository.py::Repository.scan_retrieval_sources`/`SourceScan.revalidate`, `code_index/identity.py::resolve_checkout`, `knowledge/contracts.py::SourceEvidence`/`KnowledgeRecord`, `knowledge/projection.py::project_record`/`require_current`, and `tests/knowledge/test_projection.py`/`test_retrieval_compat.py`. V5-01 proves declarations and pointer currency; record IDs are stable subject identifiers where supported, not an observation revision or persistence mechanism. |
| **Implemented / reused; NO-GO as record stores** | V2 index, context cache, map, retrieval and packer | `src/lean_weave/code_index/sqlite_store.py::SqliteIndexStore.write_generation` replaces its Python-fact generation; `context_cache/models.py::CacheKey`/`CacheProof`/`CacheCodec`, `context_cache/store.py::SqliteCacheStore.publish` and `context_cache/service.py::SqliteContextCache.flush`/`clear` are disposable, typed and eviction-oriented. Some cache reads update LRU/counters; existing peer reuse is facts-only. `repository_map/service.py::scoped_graph_for_scan`, `context/retriever.py`, `context/packer.py`, and the dependency analyzer keep their existing proof/ranking behavior. Reuse identity, private storage and proof patterns; don't put retention in their schemas or bypass live source checks. |
| **Conditional dependency** | Scoped syntax and relation observations | V5-02 candidate `src/lean_weave/knowledge/extraction.py::extract_evidence` produces a transient `EvidenceBatch` using the strict scan, AST facts, scoped V2 map and `DependencyAnalyzer`. It supplies raw/canonical evidence and batch-local pointer indices, with no store or stable wire ABI. Require committed V5-02 code and offline acceptance before relying on it. |
| **Missing / scoped GO** | Cross-process prior observation, explicit lifecycle and bounded reclamation | No committed or working-tree runtime API was found that can distinguish an exact host-selected fact retained by a prior process from one never recorded, with current raw-source reproof, owner isolation, no read writes and owner-local pruning. V5-01 and V5-02 project now; neither supplies prior-observation evidence. |
| **Implemented / preserved** | V3 client boundary | `src/lean_weave/integration/service.py::FeatureService` and `adapters/mcp/` already use the workflow session and separate human approval. `tests/integration/test_scope.py`, `test_control.py`, `test_cli_parity.py` exercise scoping/control/parity. [ADR-005](../../adr/ADR-005-optional-external-client-protocol-adapters.md) refines ADR-001 and leaves ADR-002 intact. No new client or protocol operations. |
| **Out of scope** | Automatic or semantic knowledge consumption, new execution/runtime and external release | No prompt/workflow/retrieval hook, authored semantic claims, full batch/chat logs, worker, graph/vector database, peer sharing, provider or SDK changes, or alternative orchestrator. [V3-01](../v3-01-langgraph-orchestrator/index.md) stays deferred. [Formal V2 release evidence](../../../docs/v2-release-evidence.md) stays unchanged and independent of this plan. |

**Decision gate:** GO to plan a bounded separate derived store for one local Python caller that records a selected observation in one process and checks whether that same fact is still provable in a later process. The benefit is prior-observation tracking, not faster extraction. NO-GO for sharing the V2 index/cache or workflow state, persisting trust, or adding a default integration. Before the first runtime edit, pin V5-02, re-audit HEAD and check whether a supported equivalent already meets the retained-vs-never-recorded case. If so, record that audited NO-GO and do not add code. If the dependency or evidence is unavailable, record a blocker. A candidate with unacceptable measured overhead or unsafe behavior cannot roll out.

## Original Request

Plan ID: v5-03-knowledge-store
Plan Title: Incremental Provenance Store and Fact Lifecycles
Milestone: V5 — Verified Knowledge
Dependencies: v5-01-knowledge-contracts; v5-02-evidence-extraction

## Goal

Persist compact validated facts and explicit verification status with minimal writes, source revision identity and safe garbage collection.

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

1. Evaluate existing SQLite index/cache and StateStore first; separate derived knowledge cache from authoritative feature state.
2. Implement only necessary record store/query APIs with source hash, record version, scope, ownership and dependency references.
3. Model verified, inferred, stale, missing and conflict states; preserve history only where useful and cost-effective.
4. Do not store raw complete chat logs as knowledge; store compact verified artifacts and pointers.
5. Protect against cross-worktree stale reads and invalidation races.

## Verification and acceptance

- Cold/warm/update/migration/rollback tests, source hash mismatch and multi-worktree isolation.
- Measured write/read overhead, no newly required external service.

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

- Testing: yes — bounded offline tests and a separate local benchmark.
- Logging: verbose — fixed codes, counts and timing buckets, excluding source and identity values.
- Docs: yes — mandatory checkpoint for `docs/knowledge-records.md`.
- Execution: select `@.ai-factory/plans/v5-03-knowledge-store/index.md` explicitly on the existing branch; multiple plans coexist on `main`.

## Roadmap Linkage

Milestone: "V5 — Verified Knowledge"

Rationale: User-supplied milestone. [ROADMAP.md](../../ROADMAP.md) has no V5 row at audited HEAD; a working-tree edit observed during the audit records only V5-01/V5-02 as completed and explicitly describes them as storage-free. This plan does not change it or treat it as runtime evidence.

## Requirements Reconciliation

Authority: Original Request defines scope/authorization; [RULES.md](../../RULES.md) and accepted ADRs govern architecture. Committed source, tests and locked dependencies establish current behavior. V5-01 and V5-02's no-store dispositions apply to those plans. They agree that any later persistence needs an independently justified consumer and fresh reproof; they do not authorize placing derived records in production caches or in workflow state.

| Supported combination | Source and resulting behavior | Verification |
|---|---|---|
| No namespace / v1 namespace / old, foreign or future schema | Original Request 1–2; prior index/cache migrations provide patterns. With valid scope and an unambiguous selector, cold query returns `missing` without disk creation; first successful refresh bootstraps v1; unsupported existing schemas refuse unchanged. No prior production V5 schema to convert. | Task 1 cold/open/update and initial migration, version fencing, rollback and ambiguous publication tests. |
| Admitted exact host owner/scope + no row / current row | ADR-004, V5-01 `SourceEvidence`, V5-02 scope and pointer model. Query reports `missing` without a record when none was retained; a warm exact match returns only fresh metadata. Explicit refresh records one eligible observation; identical refresh is a no-op. | Task 2 real source/test fixture, process reopen, equal envelopes and sequence checks. |
| Admitted exact scope + different live raw bytes or proof revision | V5-01 raw revisions, V5-02 live scope. A structurally valid row is `stale` with no payload if the current selector is unambiguous. Refresh replaces it only with a matching current observation. Missing/denied source or failed final witnesses take precedence over provisional outcomes. | Task 2 CRLF, source/target/fixture edits, moved/vanished source and final revocation after staging. |
| Current syntax vs candidate vs ambiguity or corrupt storage | V5-02's selected syntax/static links may be marked `verified` only for that checked static property; a static-reference candidate is always `inferred`. Live ambiguity or a valid same-revision row that disagrees with the live projection gives `conflict`. Malformed/corrupt storage refuses; refresh must not conceal it by overwriting a row. | Task 2 cross-file dependency, same-revision forgery, stale-plus-ambiguous evidence, corrupt old row and typed refusal controls. |
| Different checkout, owner or scope vs permitted prune | ADR-004/worktree isolation. Reuse the path/device/inode key; the local host rotates its owner ID on checkout recreation or uncertain continuity. Explicit `prune` is owner-local and serialized under the same lease as writes; uncertain commit yields no deletion count and no automatic replay. | Tasks 2–3 linked worktrees, simulated key reuse, owner scoping, competing prune/writer and uncertain commit tests. |
| Direct extraction / explicit store / ordinary workflow | ADR-002 and ADR-005, V1 default and V2 opt-in. Direct API remains the fallback; no default store hook or provider use. Ordinary operations keep the approval, isolation and accounting they already have. | Task 4 actual V1/V2/coverage pack witnesses, closed-loop regression and measured local pairing. |

## Architecture and Decisions

- **Storage boundary:** one disposable SQLite namespace per checkout, explicitly enabled by constructing a local `KnowledgeStore` with a host-owned base and owner ID. The checkout key and owner/scope digests distinguish namespaces, slots distinguish selected observations, and the revision binds raw/canonical source plus policy/extractor evidence. Keep one compact latest record per slot, without preserving a version history or syncing across worktrees. Store only relative typed evidence pointers, versioned observation fingerprints and bounded classification metadata.
- **Concurrency boundary:** admit live source before taking the storage lease; match the admitted checkout key to the leased namespace, then hold the lease across lookup/staging, final witnesses and publication. Refuse abandoned journals on entry; a staged write may have its own validated rollback journal until commit. External editors do not take this lease; later reads always reprove. Storage unavailability provides no broader source authority. Use no workflow/control state changes.
- **V3 audit:** [v3-02](../v3-02-integration-api/index.md) defines public service/scoped routing; [v3-03](../v3-03-mcp-server/index.md) adds the optional stdio/TTY boundary; [v3-04](../v3-04-opencode-integration/index.md) records scripted local OpenCode; [v3-05](../v3-05-pycharm-integration/index.md) has SDK evidence but no verified live Air session; [v3-06](../v3-06-client-security/index.md) hardens scoped effects and projections; [v3-07](../v3-07-e2e-validation/index.md) records offline parity and historical `UNKNOWN` readiness for the missing Air lane. Those dispositions do not license a new client API or alter repository workflow defaults.

## Planning Evidence and Limits

- The planning audit checked committed HEAD separately from existing V5-02 working-tree changes. The V5-02 plan's checked ledger is not committed dependency evidence. The plan bundle does not run implementation tests or report a future V5-03 benchmark.
- A planning probe ran the working-tree V5-02 extractor on the three committed Phase 4 fixture blobs and found exactly one `render.py` anchor, one `render_system` signature and one `render.py` → `models.py` static import. This validates selector availability only, not store behavior, performance or the V5-02 acceptance gate.
- The refinement rechecked HEAD and dependency status. A private SQLite probe observed a `DELETE` rollback journal after staging a row and its disappearance after rollback. This verifies why entry and in-flight sidecar rules differ; it is not a V5-03 implementation test.
- The V5-01 receipt timed direct projection and measured in-memory SQLite page size on an earlier candidate. It is not a persistent-store latency baseline or evidence of token savings. Phase 4 requires a matched offline receipt with reproof included and independent functional tests. This is internal engineering evidence; it does not exercise paid provider billing, independent blind release certification or publishing.

## Phase Index

1. [Phase 1: Verify the gap and establish the private store](phase-01-store-foundation.md) — Task 1
2. [Phase 2: Publish and query checked observations](phase-02-fact-lifecycle.md) — Task 2
3. [Phase 3: Collect old observations safely](phase-03-garbage-collection.md) — Task 3
4. [Phase 4: Measure overhead and decide rollout](phase-04-offline-acceptance.md) — Task 4

## Cross-Phase Dependencies

- Task 1 requires committed V5-01 and V5-02 with the verified extraction seam and a renewed gap check.
- Task 2 depends on Task 1's schema, leases and atomic publication.
- Task 3 depends on Tasks 1 and 2 for storage fencing and owner/slot lifecycle.
- Task 4 depends on Tasks 1–3 for the full locally executable candidate.

## Tasks

### Phase 1: Verify the gap and establish the private store
- [x] Task 1: Gate persistence and establish the store ([details](phase-01-store-foundation.md#task-1-gate-persistence-and-establish-the-store))

### Phase 2: Publish and query checked observations
- [x] Task 2: Expose scoped record and query operations ([details](phase-02-fact-lifecycle.md#task-2-expose-scoped-record-and-query-operations)) (depends on 1)

### Phase 3: Collect old observations safely
- [x] Task 3: Add transactional owner-local pruning ([details](phase-03-garbage-collection.md#task-3-add-transactional-owner-local-pruning)) (depends on 1, 2)

### Phase 4: Measure overhead and decide rollout
- [x] Task 4: Measure and document the offline disposition ([details](phase-04-offline-acceptance.md#task-4-measure-and-document-the-offline-disposition)) (depends on 1, 2, 3)

## Definition of Done

- Record the pinned predecessor and the renewed audit. Either show tested missing functionality with an explicitly bounded opt-in implementation and a valid measured disposition, or document an audited NO-GO with no redundant runtime. A blocked dependency or unavailable measurement is not completion.
- Verify all five states, exact-scope and worktree isolation, no-op and update behavior, initial schema and incompatible version rollback, pruning races, and real offline latency/write overhead. Functional results and benchmark measurements are reported separately.
- The new path adds no model calls, default activation, workflow authorities or external service. Existing V1/V2/V3 and formal release boundaries remain intact. Do not infer provider billing or external certification from internal evidence.

## Implementation Outcome

- Pinned dependency: V5-02 commit `9bee3ac` (`feat(knowledge): add deterministic evidence extraction`) on top of V5-01 `085d87d`. Both prerequisite offline commands passed before runtime edits.
- Gap audit: no committed or working-tree API could distinguish an observation retained by a prior process from one never recorded. The explicit store was justified; no redundant V2 cache/state path was added.
- Runtime delivered: `code_index/identity.py` knowledge-store location, `knowledge/_sqlite_store.py`, `knowledge/store.py`, the private extraction seam in `knowledge/extraction.py`, and the explicit opt-in API only. Default V1/V2/V3 paths are unchanged and tripwired.
- Verification: bounded offline tests for storage, lifecycle, ambiguity, owner/scope isolation, CRLF drift, forged/corrupt rows, rollback, capacity, contention, pruning, benchmark validity and default-path non-invocation pass.
- Benchmark: 120 matched pairs plus controls ran on the recorded host. All correctness/control checks passed; absolute p95 ceilings were missed on both the first run and the identical rerun (store overhead remained near the matched direct extraction, which dominated the total). Receipts retained externally as `knowledge-store.json` and `knowledge-store-rerun.json`.
- Disposition: **NO-GO for rollout** on the recorded host/corpus. The opt-in runtime remains available for explicit local use as an inert local API; no default activation, provider saving, independent certification or release claim follows. This is the explicit retention decision for the Phase 4 withdrawal clause.
- Re-verification: unsafe/missing/non-private `cache_base` now returns a fixed storage refusal; cross-process, sibling-worktree, recreated-checkout/rotated-owner, live-ambiguity-with-old-row and prune/refresh lease-barrier controls were added; fresh candidate-bound `NO-GO` receipts were regenerated against the final runtime.
