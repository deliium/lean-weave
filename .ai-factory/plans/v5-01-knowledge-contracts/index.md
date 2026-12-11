<!-- aif:plan-mode:ultra -->
# Ultra Plan: Canonical Knowledge Record Contracts and Provenance

- Plan ID: `v5-01-knowledge-contracts`
- Mode: ultra
- Branch: `main` (existing)
- Created: 2026-12-11
- Audited HEAD: `27c0ac70779c60ebe95ec57f1d40d3eeea1329ee` (tree `778aab74ec926b7277872053b9e9ce843661d8d5`)
- Status: **Implemented — scoped GO; bounded local overhead gate passed; storage NO-GO retained**

## Capability Inventory and Overlap

Source paths in this table are relative to `src/lean_weave/` unless rooted elsewhere. ADR-001 through ADR-005 are accepted.

| Disposition | Capability | HEAD evidence and boundary |
|---|---|---|
| **Implemented / reused** | Python definitions, file digests and read witnesses | `context/python_index.py::extract_python_facts`, `DefinitionFact`, `ImportFact`; `context/repository.py::FileSnapshot`, `SourceScan`, `Repository.scan_retrieval_sources`; `code_index/index.py::CodeIndex.read_generation_for_retrieval_scan` and `scoped_facts`. Index IDs are checkout/generation/path-derived; the facts and live hashes can be reused without lifting those IDs to stable record IDs. `tests/code_index/test_read_generation.py` and `tests/context/test_repository.py`. [ADR-004](../../adr/ADR-004-context-isolation-and-state.md). |
| **Implemented / reused** | Static relations, retrieval and packing | `repository_map/service.py::graph_for_retrieval_scan` and `scoped_graph_for_scan`, `context/retriever.py::ContextRetriever`, `context/packer.py::ContextPacker`, `context/dependency_coverage.py::DependencyAnalyzer`. Existing relations and ranking hints are not verified behavioral dependencies. Preserve `context/retrieval_models.py::RetrievalHit` / `RetrievalResult`, `tests/repository_map/test_retrieval_graph.py`, and `tests/retrieval_dependencies/`. No second graph, ranker, or prompt path. |
| **Implemented / reused** | Scope and workflow authority | `code_index/identity.py::resolve_checkout` distinguishes checkout instances; `worktree/registry.py::RoutingRecord` binds source/worktree identities and Git provenance; `worktree/manager.py::WorktreeManager` rechecks scope and leases. `workflow/session.py::FeatureSession`, `schemas/models.py::FeatureState`, `workflow/state.py::JsonCheckpointStore`, `executor/approval.py::ToolApproval`, and `integration/service.py::FeatureService` already own runtime effects. `integration/contracts.py` provides strict DTO/error patterns, without needing an API extension. `tests/integration/test_scope.py`, `test_inspection.py`, `test_control.py`. [ADR-001](../../adr/ADR-001-component-boundaries.md), [ADR-002](../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md), [ADR-004](../../adr/ADR-004-context-isolation-and-state.md), [ADR-005](../../adr/ADR-005-optional-external-client-protocol-adapters.md). |
| **Implemented / reused** | Source and governance references; provider and usage | `.ai-factory/adr/ADR-001` through `ADR-005` govern their documented decisions; `context/policy.py` keeps `.ai-factory` hard denied at runtime. References point to approved historical rationale without copying or rewriting it. `providers/`, `metrics/jsonl.py`, `metrics/analytics.py`, and `workflow/stats.py` are existing provider/usage boundaries, with no V5 accounting changes. [ADR-003](../../adr/ADR-003-llm-provider-deepseek.md); [RULES.md](../../RULES.md). |
| **Missing / GO** | Canonical knowledge interchange, stable scoped content identity, and proof of freshness | HEAD search across `src`, `tests`, ADRs and docs found no `KnowledgeRecord` contract, claim state model, or move-stable typed record/evidence projection. Existing AST facts and retrieval locators leave this gap. Implement a bounded local projection whose verified claims are limited to current AST-declared signatures. |
| **Conditional / NO-GO here** | Persistent records and runtime behavioral verification | `code_index/sqlite_store.py` is a checked generation of Python facts. `context_cache/models.py::CacheProof` and `context_cache/store.py` support bounded, disposable projections; they are not an authoritative record store. A future measured consumer could justify caching recomputable metadata with fresh reproof. V1 record invariants/errors/effects/dependencies can express unknown or inferred knowledge; proving behavioral claims from approved source, tests or ADRs needs a separately defined evidence contract. |
| **Out of scope** | LangGraph, new worker/agent, graph/vector DB, new client/provider behavior, external certification | Preserve the deferred [V3-01](../v3-01-langgraph-orchestrator/index.md), existing `FeatureService`/MCP authority, and V4 managed OMP/Herdr/ACP NO-GO. No new vendor API fields, tool names, hosted service, app configuration or release change. |

**Planning decision:** GO for a separately versioned, opt-in local Python record and live provenance projection. NO-GO for reindexing facts, adding persistence, or widening prompt, workflow, or client authority. The runtime projection GO is contingent on correctness and measured overhead in Phase 3; an audited NO-GO is a valid closure.

## Original Request

Plan ID: v5-01-knowledge-contracts
Plan Title: Canonical Knowledge Record Contracts and Provenance
Milestone: V5 — Verified Knowledge
Dependencies: V4 internal validated baseline; current V2 code index and V3 API

## Goal

Define a compact verified technical knowledge layer over existing authoritative repository sources without a second competing source of truth.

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

1. Audit V2 AST index, repository map, context cache, worktree provenance and ADR references to avoid copying facts into a new incompatible index.
2. Specify versioned KnowledgeRecord with stable symbol/file/source identity, source hashes, contracts, invariants, errors, side effects, dependencies, evidence pointer and verified/inferred/stale states.
3. Keep source, tests and approved ADRs authoritative; historical ADR rationale immutable.
4. Define exact source-root scope, stable IDs across harmless moves, invalidation and conflict policies.
5. Perform benchmark of record overhead and decide whether existing SQLite cache/index can store the records; no vector DB by default.

## Verification and acceptance

- Schema round-trip, evidence traceability, stale/unknown refusal and source identity tests; no unsupported assertion promoted to verified.
- Compatibility with existing retrieval result types; typed extension points only where needed.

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

- Testing: yes — bounded offline checks and existing test selectors; no installation or network.
- Logging: verbose — stable refusal codes, counts and local timings; no source bodies, prompts, credentials or full checkout paths.
- Docs: yes — mandatory docs checkpoint for `docs/knowledge-records.md` during execution.
- Execution: select explicitly at `@.ai-factory/plans/v5-01-knowledge-contracts/index.md`; multiple plans coexist on `main`. This plan uses the requested ID in place on the existing branch.

## Roadmap Linkage

Milestone: "V5 — Verified Knowledge"

Rationale: Requested plan-local milestone; the current roadmap contains no V5 entry. No roadmap or governance change is required to create the bundle.

## Requirements Reconciliation

Authority: Original Request defines scope and approvals; [project rules](../../RULES.md) and accepted ADRs govern runtime. Executable HEAD, pinned dependencies and current tests establish behavior. Repository source proves code declarations, tests and their bound run receipts prove only observed cases, and accepted ADRs govern their documented architectural decisions. If a runtime source observation disagrees with a test or documents an ADR drift, keep the authorities separate; do not resolve conflicts by majority, timestamps, Git history or model confidence. ADR-005 refines ADR-001's core exclusion without superseding ADR-002. ADRs and their rationale remain immutable in this stage; `.ai-factory` stays outside runtime admission.

| Supported combination | Source and resulting behavior | Verification |
|---|---|---|
| Trusted checkout + admitted Python source or test file | `context/repository.py::SourceScan` and ADR-004; publish only bounded current identity or a live AST signature, with source/test-qualified evidence. No persistence or run/test side effect. | Task 2 real-source fingerprint; Task 3 actual retrieval hit and unchanged DTO. |
| Byte-identical file relocation or exact symbol-span move within the trusted comparison universe | `python_index.py::DefinitionFact`, `FileSnapshot`, and original scope rule; same IDs for unambiguous matching content within the checkout, fresh location and revision required. With duplicate matches or another checkout, refuse or produce different identity, never follow ambiguous evidence. | Task 2 move, copy conflict, changed bytes and cross-worktree fixtures. |
| Wire claim, current locator, stale or unavailable evidence | `integration/contracts.py::require_exact`, `context/retrieval_models.py`, ADR-004 and original acceptance; exact integer version, no trust on decode, verified state requires live agreement. Distinguish changed provenance, unknown assertion, missing/denied member and unavailable witness. A V2 hit rechecks canonical digest only; old knowledge records recheck raw bytes too. | Tasks 1–3 strict version, real hit → wire → reproof, raw-only drift, stale/forged/denied and changed-witness tests. |
| Approved ADR reference vs runtime source/test evidence | ADR-001/002/004/005 and `.ai-factory/RULES.md`; ADR citation identifies immutable decision text externally, never bypasses hard deny, substitutes for live evidence, or creates a runtime assertion. | Task 1 citation validation; Task 3 forged ADR/refusal and scope tests. |
| V1/default or opt-in V2 vs explicit standalone record calls | ADR-002/004; `context/retrieval_models.py`, ADR-005 and `integration/contracts.py`; no changed default, storage, prompt, allowlist, API, or effects. | Tasks 3–4: zero projection calls through normal scripted workflows, existing retrieval/dependency/anchor/V3 gates, and separate file/symbol overhead gates for explicit calls. |

## Architecture and Decisions

- **Predecessors.** [V4-09](../v4-09-release-validation/index.md) is closed. Its checked-in [internal receipt](../../../docs/v4-release-validation.md) binds tested candidate `cb0c189f8d3d0bdc494c59a49cd79809f1d06a07`; the successor HEAD adds the receipt, README link, and ledger changes only. The local checksum manifest verified. The receipt reports 1,505 passed / 6 skipped, installed CLI/Python and optional local MCP evidence, and 6/6 offline V3 parity profiles. Live OMP cost and live Air UI were not evaluated. Baseline reopened only if executable inputs or requirements drift.
- **Audited V3 scope.** [V3-02](../v3-02-integration-api/index.md) delivered the Python facade; [V3-03](../v3-03-mcp-server/index.md) optional local stdio and separate trusted terminal approval; [V3-04](../v3-04-opencode-integration/index.md) OpenCode scripted-host evidence; [V3-05](../v3-05-pycharm-integration/index.md) Air settings/SDK evidence; [V3-06](../v3-06-client-security/index.md) scoped effects; [V3-07](../v3-07-e2e-validation/index.md) parity/readiness evidence. The historical [V3 verdict](../../../docs/v3-readiness.md) remains UNKNOWN for real Air. None grants a V5 API or changes the V1 implementation followed by V3.
- **No second truth.** V2 extraction and live admission are reused in an explicit Python module. Do not copy an AST database, provider ledger, workflow checkpoint, Git role, review decision, test outcome or ADR prose. Records are disposable derivatives; hashes separate matching content from current evidence. The V2 definition range is a locator, not a complete rendering of a decorated declaration. Keep behavioral coverage explicitly unknown where there is no specified verifier.
- **Scope and rollout.** Only caller-declared admitted `.py`/`.pyi` paths under `src/` or `tests/` in a single checked checkout. No default hooks in `wl`, `lean_weave:main`, V3 services, packer, or the orchestrator; no source-root discovery from model inputs. Existing budgets, defaults, dependency coverage, approvals and isolation remain authoritative.
- **Storage gate.** Code-index record storage is NO-GO; the context cache can physically carry small recomputable payloads but no knowledge codec/storage integration is justified by the current scope. No vector DB. Use benchmarks to decide whether the local projection clears the overhead gate; a future optional cache requires its own approved consumer and measured benefit.

## Planning Evidence and Limits

- Existing regression sample on audited executable inputs: **304 passed** across `tests/code_index`, `tests/repository_map`, `tests/context_cache`, `tests/retrieval_dependencies`, and `tests/integration` (`-m 'not network'`). Pytest emitted temporary-directory cleanup warnings; no test failed. This tests HEAD, not V5.
- **Exploratory DEV / OFFLINE proxy** on `27c0ac7`, CPython 3.12.14, SQLite 3.53.1: 120 top-level definitions (first four per file) from 37 committed `.py` files in `code_index`, `context_cache`, `integration`, `repository_map`, `worktree`, and `tests/integration`. Used Git blob text, existing AST extractor, a minimal locator vs a sketch record (identity, scope, raw/canonical digest, span hash, one signature, evidence, empty optional categories), sorted compact JSON, a 25-repeat in-process loop, and separate SQLite `:memory:` BLOB tables. No writes to a production store or provider calls.

| Proxy measure | Locator | Sketch record |
|---|---:|---:|
| Wire median / p95 | 161 / 172.3 B | 766 / 828.6 B |
| Total encoded bytes | 19,456 | 92,923 |
| Representative median local conservative units | 161 | 766 |
| SQLite marginal page bytes (120 rows) | 24,576 | 98,304 |
| JSON encode median / p95 per row | 3.35 / 3.86 µs | 4.13 / 5.26 µs |
| JSON decode median / p95 per row | 1.13 / 2.26 µs | 2.87 / 4.29 µs |

The probe measures representative serialization/layout overhead only. It excludes production validation, strict-scan I/O, reproof and cache hit behavior. Phase 3 must measure the real implementation; a passing test suite is implementation verification, and neither benchmark is observed provider billing, independent evaluation, or release certification. Formal V2 tooling stays unchanged.

## Phase Index

1. [Phase 1: Versioned record and evidence contract](phase-01-record-contract.md) — Task 1
2. [Phase 2: Scoped projection and freshness](phase-02-scoped-projection.md) — Tasks 2–3
3. [Phase 3: Record overhead and storage disposition](phase-03-overhead-and-storage.md) — Task 4

## Cross-Phase Dependencies

- Task 2 depends on Task 1 for strict DTOs, evidence bounds and refusal codes.
- Task 3 depends on Tasks 1 and 2 for the single checked projection and the freshness contract.
- Task 4 depends on Task 3 and passing compatibility checks; otherwise retain the measured failure/blocked disposition without promoting runtime readiness.

## Tasks

### Phase 1: Versioned record and evidence contract
- [x] Task 1: Define strict knowledge and evidence types ([details](phase-01-record-contract.md#task-1-define-strict-knowledge-and-evidence-types))

### Phase 2: Scoped projection and freshness
- [x] Task 2: Derive records from a checked source scope ([details](phase-02-scoped-projection.md#task-2-derive-records-from-a-checked-source-scope)) (depends on 1)
- [x] Task 3: Reprove record evidence and reuse retrieval hits ([details](phase-02-scoped-projection.md#task-3-reprove-record-evidence-and-reuse-retrieval-hits)) (depends on 1, 2)

### Phase 3: Record overhead and storage disposition
- [x] Task 4: Measure overhead and decide storage ([details](phase-03-overhead-and-storage.md#task-4-measure-overhead-and-decide-storage)) (depends on 3)

## Definition of Done

- Deterministic schema round-trip, traceable source evidence and tested stale/unknown/conflict refusals; no unsupported assertion returned as verified.
- Stable IDs for the declared harmless moves; independently checked scopes and unchanged retrieval DTOs and dependency/anchor outcomes.
- A bound offline benchmark with all required matched pairs and separate file/symbol gates; either the scoped GO meets both ceilings or a measured NO-GO records the reason and rollback. Invalid evidence cannot establish either outcome. No external certification claim.
