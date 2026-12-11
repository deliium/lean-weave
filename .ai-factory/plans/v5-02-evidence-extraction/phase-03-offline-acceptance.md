# Phase 3: Offline acceptance and usage

Plan: [index.md](index.md)

Tasks: 4

Depends on: Phase 2 / Task 3.

## Objective

Verify the explicit API against existing project artifacts and establish that normal workflow, retrieval, and provider paths did not change.

## Current-Code Evidence

| Path | Symbols | Why it matters |
|---|---|---|
| `tests/knowledge/test_retrieval_compat.py` | `test_default_and_opt_in_workflows_never_invoke_projection` | Existing scripted V1 and V2 isolation check; extend the negative control. |
| `src/lean_weave/benchmark/offline.py` | `prepare_case(..., context_extra=...)` | Existing fixture configuration is temporary and supports a V2 dependency-enabled arm. |
| `src/lean_weave/workflow/context_lifecycle.py`, `src/lean_weave/context/packer.py` | `ContextPacker.open_scoped`, `PackedContextV2.dependency_coverage` | A ready L1 pack with a coverage summary witnesses the dependency-enabled branch; requesting a config mode does not. |
| `tests/retrieval_dependencies/test_dev_eval.py`, `tests/retrieval_dependencies/dev_baseline.json` | frozen control parity and `test_candidate_gates_pass_on_development_suite` | Unmodified development completeness gate; no release claim. |
| `src/lean_weave/code_index/identity.py`, `tests/code_index/test_identity.py`, `pyproject.toml` | `resolve_checkout`, checked-in identity tests, `[project.scripts]` | Representative real declaration, test association and config witness. |
| `src/lean_weave/providers/deepseek.py`, `src/lean_weave/providers/mock.py`, `docs/v2-release-evidence.md` | provider `complete` seams and actual release-tool scope | Zero-use negative controls are independent of optional release evidence. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `tests/knowledge/test_extraction.py` | Modify | Assert real-source/config behavior, provider sentinel and absence of write effects. |
| `tests/knowledge/test_retrieval_compat.py` | Modify | Add forbidden extraction to the existing workflow regression; include opt-in V2 dependency coverage. |
| `docs/knowledge-records.md` | Modify | Document the opt-in API, scope, evidence semantics, and failure/retry limits. |

## Task 4: Verify the explicit API and preserve existing gates

### Intent and ordered implementation

1. In `tests/knowledge/test_extraction.py`, call the real API against the repository root with `source_paths=("pyproject.toml", "src/lean_weave/code_index/identity.py", "tests/code_index/test_identity.py")` and `entry_paths=("pyproject.toml", "src/lean_weave/code_index/identity.py")`. Assert `lean_weave.code_index.identity.resolve_checkout` has a source-backed signature and the function symbol kind, `project.scripts` has a checked config pointer, and `test_checkout_identity_is_path_and_inode_bound` has a direct, AST- and binding-checked association to `resolve_checkout`. Check pointer equality against actual scan-derived raw/canonical revision and span hash; do not pin today's line numbers. Repeat and compare full batch equality. This test examines checked-in test source; it does not infer a test outcome from that source.
2. Patch `lean_weave.app.create_llm_provider`, `DeepSeekProvider.complete`, and `MockLLMProvider.complete` to raise immediately if called during the real extraction and a refusal case. On the disposable scope fixture, assert before/after file inventory and content are unchanged, with `XDG_CACHE_HOME` set only in the test process to an absent child of `tmp_path`; assert the cache is never created. No new usage counters, network client, writes, or paid calls. The repository test network guard is a supplementary in-process guard, not a process sandbox.
3. Extend `test_default_and_opt_in_workflows_never_invoke_projection` with a forbidden sentinel for `lean_weave.knowledge.extraction.extract_evidence`; run the V1, V2 and opt-in dependency-enabled V2 fixture through the same existing scripted CLI harness. Use `context_extra={"dependency_coverage": {"enabled": True}}` for the third case and a distinct scratch path. In the test, wrap `ContextPacker.open_scoped` and call through unchanged; record only ready L1 results with a non-null pack and whether `pack.dependency_coverage` is present. Require no ready L1 pack in V1, a ready L1 pack without the summary in plain V2, and a ready L1 pack with the summary in the enabled arm. Keep successful CLI, scripted dispatch and V5-01 projection sentinel assertions for all arms. This witnesses branch execution even if CLI success alone could come from fallback. Do not change executor, worktree, provider, `FeatureService`, checkpoint or metric behavior to accommodate a test.
4. Document `extract_evidence` as an explicit call over trusted source/entry paths and an optional read filter checked again before publication. Include the real-artifact example, qualified names/kinds, candidate-versus-direct association semantics, in-process lexical admission, whole-file evidence for TOML/empty-file semantics, rename/fixture re-extraction, limits/refusals, and examples of unknown semantic/rationale claims. Clearly distinguish source observations from v1 `KnowledgeRecord` trust, actual test execution, provider accounting, and release certification. Preserve any existing overhead receipt and formal V2 release material.

### Required interfaces and contracts

No new API beyond Tasks 1–3. No automatic hook, persistence, config value, prompt budget debit or integration capability. A new direct extraction can legitimately produce a different scope revision after edits; no source change is authorized by extraction. The V1 default and existing V2/review paths must still run without invoking it.

### Requirements, errors and logging

Original Request acceptance and planning requirements 4 and 8; ADR-001/002/003/004/005 and [project rules](../../RULES.md). No runtime logging path is added by verification; test output is limited to assertions and fixed-code diagnostics. A sentinel invocation, changed frozen control outcome, regression in coverage/anchors, environment unavailable, or timeout blocks acceptance; report the precise lane and disposition. Retain caps and negative controls even if a failing baseline or runtime limit leads to NO-GO.

### Tests, acceptance and verification

1. `PYTHONDONTWRITEBYTECODE=1 timeout 180s .venv/bin/python -m pytest -p no:cacheprovider -m 'not network' tests/knowledge tests/code_index tests/repository_map tests/context_cache tests/retrieval_dependencies tests/integration`
2. `PYTHONDONTWRITEBYTECODE=1 timeout 180s .venv/bin/python -m pytest -p no:cacheprovider -m 'not network' tests/context/test_retriever.py tests/context/test_retrieval_search.py tests/context/test_dependency_coverage.py tests/context/test_packer.py tests/context/test_packing_expansion.py tests/cli/test_dependency_config.py tests/cli/test_feature_context_e2e.py tests/workflow/test_context_lifecycle.py`
3. `git diff --check` and review `git status --short` against the phase paths. Inspect the docs example against the tested signature and confirm that no policy, baseline oracle, formal release tool, or user configuration changed.

Expected: both bounded suites pass; required negative controls execute, provider calls remain zero, existing gates show no retrieval completeness regression, and output/documentation carry only supported conclusions. A skipped required test is not a pass. A missing offline dependency is a blocker, not permission to install it. Keep V2's development gate expectations as-is, including its existing initial-input accounting; passing it does not measure cumulative L2 usage.

### Evidence disposition and estimated cost

- **Implementation verification:** these checks establish reproducibility, refusal behavior, fixture and real-source extraction, and no measured provider dispatch from the API.
- **Benchmark evidence:** this plan does not require or claim a new performance benchmark. A future real measurement must bind the candidate, fixtures, runtime and repeated timings/metadata sizes. V5-01's checked-in single-record overhead receipt is a different workload. Pytest wall clock, local token estimates and serialized bytes are not provider savings.
- **External-release certification:** outside scope. Keep existing formal V2 tooling unchanged; no holdout use, paid/live call, custodian or publication.
- Estimated overhead: **0 extractor LLM calls, 0 provider tokens, $0 provider cost**. Workflow parity uses pre-existing scripted transports only. Two test commands have a combined local upper timeout of 360 seconds; this is a verification limit, not a performance result.

## Phase risks, rollback and completion

- If the gate cannot pass without widening authorization, duplicating a V2 engine or weakening an existing oracle, close with a documented audited NO-GO and retain the gate. For rollback revert only these new tests and doc additions plus the extraction changes in earlier phases; never rewrite pre-existing fixtures, receipts or gates.
- Complete when the two bounded suites, diff check and documentation checkpoint pass, or when a verified NO-GO records the failed prerequisite and the new runtime is not exposed. Update Task 4 and outcome in the index.
