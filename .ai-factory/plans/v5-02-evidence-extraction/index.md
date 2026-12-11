<!-- aif:plan-mode:ultra -->
# Ultra Plan: Deterministic Technical Fact Extraction

- Plan ID: `v5-02-evidence-extraction`
- Mode: ultra
- Branch: `main` (existing)
- Created: 2026-12-11
- Audited HEAD: `085d87de56296b0845238370dd72de964aca52cb` (tree `56d35cc9c6eab8c90e8d318f77c18cff78dfdc08`)
- Dependency: [V5-01 Knowledge Contracts](../v5-01-knowledge-contracts/index.md), implemented at HEAD
- Status: **Implemented — scoped GO; local implementation verification complete**

## Capability Inventory and Overlap

Source paths below are relative to `src/lean_weave/` unless stated otherwise.

| Disposition | Capability | Audited source and boundary |
|---|---|---|
| **Implemented / reused** | Admission, provenance and individual signatures | `context/repository.py::Repository.scan_retrieval_sources`, `FileSnapshot`, `SourceScan`; `knowledge/projection.py::project_record`, `project_hit`, `require_current`; `knowledge/contracts.py::SourceEvidence`. V5-01 verifies a file pointer or one signature. It does not verify additional claim kinds from a wire record. `tests/knowledge/test_projection.py`, `test_retrieval_compat.py`; [ADR-004](../../adr/ADR-004-context-isolation-and-state.md). |
| **Implemented / reused** | AST index and graph | `context/python_index.py::extract_python_facts`, `DefinitionFact`, `ImportFact`; `code_index/index.py::CodeIndex.scoped_facts`; `repository_map/service.py::scoped_graph_for_scan`, `repository_map/models.py::ImportRelation`. The graph resolves scoped import targets and retains ambiguity. Reuse the indexer's live AST facts, not a second extractor/index or the persistent whole-generation read path. |
| **Implemented / reused** | Lexical candidates and bounded dependency proofs | `context/search.py::search_snapshot_literals`, `context/packing_source.py::PackingCatalog`, `context/dependency_coverage.py::DependencyAnalyzer.discover`, `context/packer.py::ContextPacker`. Search finds lexical occurrences; the analyzer supplies proof groups and uncertainty for packing. Neither result proves runtime behavior or test coverage. `tests/context/test_dependency_coverage.py` and `tests/retrieval_dependencies/test_dev_eval.py` gate V2 behavior. |
| **Missing / GO** | Explicit evidence extraction over source, tests and project config | HEAD has no batch API that returns checked public declarations, whole headers, named `raise` syntax, config declarations, bounded cross-file witnesses and static test associations together. Add a small synchronous metadata projection over one checked read, with anchors for symbol-less files. Keep the `KnowledgeRecord` v1 wire ABI and its verification rules. |
| **Implemented / reused** | Runtime authority and telemetry | `workflow/orchestrator.py::MinimalWorkflowOrchestrator`, `workflow/session.py::FeatureSession`, `schemas/models.py::FeatureState`, `workflow/state.py::JsonCheckpointStore`, `integration/service.py::FeatureService`, `worktree/manager.py::WorktreeManager`, `executor/approval.py::ToolApproval`, `providers/deepseek.py::DeepSeekProvider`, `metrics/jsonl.py`, `metrics/analytics.py`, `workflow/stats.py`. Preserve the existing ownership and entrypoints; extraction needs none of their effects. [ADR-001](../../adr/ADR-001-component-boundaries.md), [ADR-002](../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md), [ADR-003](../../adr/ADR-003-llm-provider-deepseek.md), [ADR-005](../../adr/ADR-005-optional-external-client-protocol-adapters.md). |
| **Conditional / NO-GO here** | Semantic contracts, consumer integration and persistence | Source-backed review would be required to assert actual exception identity or propagation, execution, behavior, rationale, or test outcomes. `context_cache/` holds checked disposable V2 artifacts, not authority; V5-01 storage remains NO-GO. No new persistence, prompt budget, data retention, workflow/client hook or migration without a separate justified consumer. |
| **Out of scope** | LangGraph, external execution and release claims | [V3-01 remains deferred](../v3-01-langgraph-orchestrator/index.md). No worker, agent, vector DB, knowledge graph, optimizer, vendor SDK or API, remote service, paid/live provider, holdout, or external certification. |

**Decision gate:** GO for the missing standalone projection of witnessed syntax and limited static relationships. NO-GO for duplicating the index, map, search, resolver, or packer; changing runtime defaults or authority; or certifying semantic claims from names or lexical hints. If the narrowly scoped API cannot pass the gates using the existing seams, close with a documented, source-backed NO-GO and roll back the extracted runtime path; a redundant engine is not a fallback.

## Original Request

Plan ID: v5-02-evidence-extraction
Plan Title: Deterministic Technical Fact Extraction
Milestone: V5 — Verified Knowledge
Dependencies: v5-01-knowledge-contracts

## Goal

Extract contracts and dependency evidence from AST, tests, public interfaces and configs without extra LLM calls by default.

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

1. Reuse existing code indexer, repository map, lexical search and tests; record provenance of derived claims.
2. Extract public symbols, signatures, references, import headers, error types and test associations with bounded dependency closure.
3. Reserve semantic claims or rationale needing synthesis as unverified until source-backed review; do not infer behavior from naming.
4. Ensure symbol-less files, referenced classes and import headers do not disappear merely to meet token budget.
5. No automatic generation for every private function; no duplicate full source payload.

## Verification and acceptance

- Fixture coverage for renamed symbols, cross-file refs, symbol-less files, dependency headers, changed test fixtures and invalid source spans.
- No retrieval completeness regression; zero model calls from deterministic extractor.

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

- Testing: yes — existing environment, bounded offline runs and targeted fixtures.
- Logging: verbose — fixed codes, counts and local time; no source values or workspace identity in logs.
- Docs: yes — mandatory checkpoint for `docs/knowledge-records.md`.
- Execution: select `@.ai-factory/plans/v5-02-evidence-extraction/index.md` explicitly; multiple plans coexist on `main`. Use the requested plan ID on the current branch.

## Roadmap Linkage

Milestone: "V5 — Verified Knowledge"

Rationale: User-supplied plan-local milestone. [`ROADMAP.md`](../../ROADMAP.md) has no V5 row at audited HEAD; no governance edit is needed.

## Requirements Reconciliation

Authority: Original Request sets scope and approvals. [Project rules](../../RULES.md) and accepted ADRs govern runtime. Executable HEAD, its pinned dependencies and current tests establish actual behavior; the roadmap and older plan states do not. Source declarations, test source, actual test-run outcomes, ADR decisions and measured provider usage remain distinct. ADR-005 refines ADR-001's core exclusion without displacing ADR-002.

| Supported combination | Source and resulting behavior | Verification |
|---|---|---|
| Trusted strict repository + explicit admitted Python/config scope | ADR-004 and `Repository.scan_retrieval_sources`; one checked scan, exact admission, read-filter recheck and final witness before in-memory publication. Root `pyproject.toml` is a scoped public config specimen; runtime/user config is excluded. | Tasks 1–2 scope, mid-scan revocation, size and span controls; Task 4 real source/test/TOML. |
| Selected public source + syntax known | `python_index.py::DefinitionFact` / `ImportFact` and Original Request 2–5: qualified names and declaration kinds with signatures, import headers, static export spellings, named `raise` operands or unknown, and fixed TOML key presence. No semantic assertion is promoted. Files with no definitions still have anchors. | Task 2 public/private/renames/same-name methods/raises/config and symbol-less fixtures. |
| Known scoped target vs unsupported, ambiguous or capped closure | Existing `ImportRelation`, `DependencyAnalyzer`, and V2 gates: keep static imports separate from checked analyzer candidates, retain required headers and targets together, and record uncertainty or refuse atomically. No persistence or token-budget side effect. | Task 3 cross-file class, symbol-less import, cycle/depth, off-scope and invalid proof fixtures. |
| In-process lexical/AST nomination + direct test-body binding vs unsupported occurrence | `search_snapshot_literals` and normalized AST names nominate. Analyzer locations, direct-body AST loads and the test's Python symbol table together qualify the supported associations. Fixtures are evidence inputs; changed raw fixture revision invalidates the old batch's scope identity. | Task 3 Unicode alias, shadowing/nested/default negatives, no-subprocess sentinel and fixture edit; Task 4 actual `test_identity.py`. |
| Normal V1 or explicitly enabled V2 vs explicit extraction | ADR-002/004/005, `tests/knowledge/test_retrieval_compat.py`, and V5-01 contract: normal workflow/client/CLI does not use the API. Extraction adds no provider calls, write or approval authority, persisted state, or token telemetry. | Task 4 checks actual ready L1 packs and coverage summaries in scripted V1/V2/dependency-enabled V2, provider refusal sentinel, and existing V2 completeness gates. |

## Architecture and Decisions

- **V1/V3 boundary audited.** [V3-02](../v3-02-integration-api/index.md) and [V3-03](../v3-03-mcp-server/index.md) establish the existing service and optional stdio/TTY boundary. [V3-04](../v3-04-opencode-integration/index.md) records real OpenCode with a scripted provider; [V3-05](../v3-05-pycharm-integration/index.md) has SDK evidence but no verified live Air UI. [V3-06](../v3-06-client-security/index.md) binds scoped effects and public projections; [V3-07](../v3-07-e2e-validation/index.md) records parity and a historical readiness `UNKNOWN` for real Air on an older candidate. At HEAD `integration/service.py`, `workflow/session.py`, `workflow/state.py`, `tests/integration/test_scope.py`, `test_control.py`, and the runtime review-expiry and committed-but-unconfirmed patch protections remain authoritative. No new service/agent/protocol surface follows from these plans.
- **Local evidence only.** `lean_weave.knowledge.extraction.extract_evidence` consumes the existing repository admission witness, V2 fact extractor, map and proof model. Each result includes current checkout/scope revisions and deduplicated original-source pointers. The transient `EvidenceBatch` has no wire trust, storage or automatic use; v1 records and storage disposition remain unchanged. Exact body text is never duplicated in the batch. Re-extract after changes.
- **Conservative initial boundary.** Python source and tests in `src/` and `tests/`, plus explicit root `pyproject.toml` key declarations; no runtime config extraction, arbitrary YAML, runtime introspection, coverage inference, or semantic LLM review. Proven use is bounded by the existing analyzer's binding rules. Output bounds refuse instead of dropping file anchors, class targets, or required headers.
- **Audited NO-GO path.** First check for equivalent functionality at execution HEAD. If available, record the existing API and show the fixture and gate results without duplicating it. If missing but the proof edges cannot meet the contract through the existing resolver and checked scope, retain failure evidence and do not expose a weakened runtime. A missing environment or inconclusive check is blocked, not an audited proof of redundancy.

## Planning Evidence and Limits

- At audited HEAD, `.venv/bin/python` ran the offline `tests/knowledge`, `tests/code_index`, `tests/repository_map`, `tests/retrieval_dependencies` and `tests/integration` suites: **362 passed, 1 skipped** in 36.13 s. The 18 warnings were pytest temporary-directory cleanup warnings. This is a pre-change regression sample; it does not test V5-02.
- A read-only probe admitted the three real paths in Phase 3, nominated `tests/code_index/test_identity.py` via existing lexical search, and observed a V2 analyzer witness from `test_checkout_identity_is_path_and_inode_bound` to `resolve_checkout`. The final source witness passed. This checks the proposed reuse seam, not the future API.
- Refinement probes reproduced three limits of the current seams: the filesystem/policy witness passed after revoking the caller's filter; a raw `Klass` search missed Python's normalized `Klass`; and the packing analyzer returned candidate links for a nested helper, a default argument and a locally shadowed name. These are inputs to Tasks 1 and 3, not current extraction behavior.
- The existing `single_file_feature` scripted harness produced the proposed Task 4 control: no ready L1 pack in V1, a ready L1 pack without a coverage summary in V2, and one with a summary in dependency-enabled V2. Each arm made three scripted sends. This verifies the branch witness against HEAD; it does not test the future extraction sentinel.
- Future implementation verification uses the specified fixtures, actual project artifacts and unchanged V2 gates. Expected extractor overhead is zero model calls/tokens and zero provider cost because there is no provider path. No runtime latency, real benchmark result, billed-token savings, independent evidence or release certification is claimed. The existing V5-01 single-record overhead result and formal V2 release tooling remain separate.

## Phase Index

1. [Phase 1: Checked scope and syntax evidence](phase-01-scope-and-syntax.md) — Tasks 1–2
2. [Phase 2: Static references and test associations](phase-02-static-relations.md) — Task 3
3. [Phase 3: Offline acceptance and usage](phase-03-offline-acceptance.md) — Task 4

## Cross-Phase Dependencies

- Task 2 depends on Task 1 for checked scope, pointers and caps.
- Task 3 depends on Tasks 1 and 2 for scoped graph inputs, selected declarations and validated headers.
- Task 4 depends on Task 3 for the complete opt-in API and proof fixtures, and preserves all previous gates.

## Tasks

### Phase 1: Checked scope and syntax evidence
- [x] Task 1: Define the transient extraction boundary ([details](phase-01-scope-and-syntax.md#task-1-define-the-transient-extraction-boundary))
- [x] Task 2: Extract public declarations and syntax observations ([details](phase-01-scope-and-syntax.md#task-2-extract-public-declarations-and-syntax-observations)) (depends on 1)

### Phase 2: Static references and test associations
- [x] Task 3: Project bounded static relation evidence ([details](phase-02-static-relations.md#task-3-project-bounded-static-relation-evidence)) (depends on 1, 2)

### Phase 3: Offline acceptance and usage
- [x] Task 4: Verify the explicit API and preserve existing gates ([details](phase-03-offline-acceptance.md#task-4-verify-the-explicit-api-and-preserve-existing-gates)) (depends on 3)

## Definition of Done

- Every returned observation points to a checked source/test/config witness. All specified rename, cross-file, symbol-less, header, fixture, scope and invalid-span controls pass, or the plan closes with a documented audited NO-GO.
- Complete metadata survives within bounds or the call fails explicitly. No semantic claims, whole-source copies, automatic private generation, new persistent data, or weakened gates.
- Normal V1 and opt-in V2 paths stay unchanged. Extraction never calls a provider; implementation verification, performance measurement and certification remain separate.
