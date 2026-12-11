# Phase 2: Static references and test associations

Plan: [index.md](index.md)

Tasks: 3

Depends on: Phase 1 / Tasks 1–2.

## Objective

Reuse V2's scoped graph, dependency analyzer and lexical search to expose bounded source witnesses. Preserve class references, symbol-less files and complete import headers within the explicit scope.

## Current-Code Evidence

| Path | Symbols | Why it matters |
|---|---|---|
| `src/lean_weave/repository_map/service.py` | `scoped_graph_for_scan` | Builds an operation-local V2 graph over the checked snapshots; can take the already-loaded Python facts. |
| `src/lean_weave/repository_map/models.py` | `ImportRelation`, `ModuleNode`, `SourceRef` | Carries status, origin coordinates, and unique module targets, including modules with no definitions. |
| `src/lean_weave/context/dependency_coverage.py` | `DependencyAnalyzer.discover`, `DependencyRef`, `ProofGroup`, `DependencyIssue` | Resolves a conservative subset of static uses, with typed unsupported/ambiguous/depth evidence. Its deduplication is for packing; it is not an exhaustive reference index. |
| `src/lean_weave/context/search.py` | `search_snapshot_literals`, `_python_literal_hits` | Can reuse in-process literal matching on checked lines. The current default may pass the line table to an optional PATH-resolved `rg` process. |
| `tests/context/test_dependency_coverage.py`, `tests/repository_map/test_retrieval_graph.py`, `tests/retrieval_dependencies/test_dev_eval.py` | Existing proof, scope and completeness gates | Reuse these oracles unchanged. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `src/lean_weave/knowledge/extraction.py` | Modify | Add scan-local graph/analyzer adapters and bounded candidate/test verification. |
| `src/lean_weave/context/search.py` | Modify | Add a keyword-only in-process choice to the existing lexical helper. Keep all existing defaults and fallback behavior. |
| `tests/knowledge/test_extraction.py` | Modify | Add matched source/test/import fixtures and limit/uncertainty checks. |

## Task 3: Project bounded static relation evidence

### Intent and ordered implementation

1. Build `scoped_graph_for_scan` from the same `SourceScan`; use `facts_loader=lambda snapshot: catalog.python_facts(snapshot.path)` for Python snapshots already checked in Task 2. Pass `checkout_key` and the frozen scan policy's `state_dir`, `protected_paths`, `exclusions`, and `candidate_bytes_max`. Use `DependencyAnalyzer(catalog, graph)` for the rest of the call. Reuse the code index's extractor and graph input contract without opening SQLite, persisting a duplicate graph, or consuming rendered map rows. Do not pass an emission filter that changes the comparison universe.
2. For deterministically sorted map relations whose source range is an approved `import_header`, emit `static_import` only for `status == "resolved"` and a target node in the admitted scope. Point `origin` to the full header and `target` to that module's `file_anchor`, even without any definitions. Other statuses emit one `import_ambiguous` or `import_unresolved` issue per header/status, with null target. External imports and unresolved members are not promoted via names, rankings or candidate order. Relations from nested/conditional blocks that are not in the direct header set do not enter this map projection.
3. Seed one `discover` call per public top-level declaration or public direct method selected in Task 2, in `(path, start_line, end_line, local_name)` order, at `max_depth=2`, no `covered` input. Cap source seeds at 32 and reuse the analyzer memo across the call. For each `ProofGroup`, validate all links before admitting any. Intern origin and target spans from the checked witnesses; accept `same_file_definition`, `imported_definition`, `qualified_module_definition`, and `import_declaration` links as `static_reference_candidate` with `value` equal to the existing relation label, `line` equal to `reference_line`, `depth` equal to the analyzer link depth. Require the use line to be inside the origin span, definition targets to match an indexed definition span and import targets to match a full `ImportFact` span. Emit `import_header` for a witnessed import span even when it was already found or the target is a class/symbol-less module reference. A privately named definition may participate only when reached by a candidate link; do not generate standalone signatures or raise observations for it. No recursive walk outside the analyzer. Merge its `issues` and `blocked_frontier` by stable reason and checked origin/optional target spans. Depth/analysis limit issues convey incomplete evidence; they never imply no further edges or promote blocked targets. The packer's grouping and binding heuristics identify candidates; a checked span does not elevate a candidate to a guaranteed binding.
4. Add `allow_subprocess: bool = True` as a keyword-only argument to `search_snapshot_literals`; require it alongside the existing input-size condition before invoking `rg`. The disabled path uses the existing `_python_literal_hits` and result builder, with no backend-degradation reason. With selected public top-level declarations and scoped Python tests, call `search_snapshot_literals(lines_by_path, "", names, (), allow_subprocess=False)` once with sorted distinct simple names. Nominate the union of `result.files` and scoped files whose existing supplemental AST has a normalized `Name.id`, `Attribute.attr`, or final component of an `ast.ImportFrom` alias's `name` matching a selected simple name. Gather these AST hints within Task 2's node-walk bound. This covers aliases and Unicode spellings normalized by Python, even if the source text did not match. Neither set proves a test association. The union, not lexical rank or anchor caps, determines coverage of supported nominees. Select direct `test_` functions/async functions and direct `test_` methods on top-level `Test*` classes in nominated files, ordered by path/span/name. Refuse with `record_limit` beyond 32 test seeds rather than truncate.
5. Run `discover((test_ref,), max_depth=1)` separately per test seed with the same memo. For the test association, require a link from exactly that seed to a selected public top-level declaration. On the seed's AST body, require an exact load at the analyzer's `(reference_line, reference_column)` (AST columns are zero-based UTF-8 byte offsets): an `ast.Name` for `imported_definition`, or a one-hop `ast.Attribute` with `ast.Name` root for `qualified_module_definition`. Start at the test's body statements, never at its decorators, annotations or defaults; stop at nested def/class/lambda/comprehension boundaries. Use stdlib `symtable.symtable` on the same admitted test snapshot, once per nominated file, and locate the test's direct function table by matching name and definition line within the module or the matching `Test*` class table. Require a unique table and an implicit global root (`is_global()` and not `is_declared_global()`), which excludes parameters, closure locals and assignments anywhere in the function, even assignments after the load. Missing or nonunique bindings for a plausible direct use produce `test_binding_unknown` with the test span and null target. Non-body occurrences simply do not qualify. Resource errors refuse with `record_limit`; do not execute code. Emit analyzer issues for that seed's origin; other test-only links remain internal. Every admitted fixture file, such as `tests/conftest.py`, contributes to scope revision even if it supplies no association.
6. Validate and intern pointers using Task 1, keep any import header and class/definition within its analyzer group, and use the same observation/issue caps. A header needed by an earlier group can be referenced repeatedly without repeating text or pointer coordinates. If capacity cannot hold the whole result, refuse atomically. Re-derive explicitly against the same trusted inputs for a fresh batch. Changes to a fixture, rename or raw newline edit change `scope_revision`; callers never relabel old output as current. No `KnowledgeRecord` mutation or promotion.

### Required interfaces and contracts

- `static_import`: `origin` header pointer, `target` file-anchor pointer, other fields null.
- `static_reference_candidate`: use-span and target pointers with the V2 relation label, checked use line, and depth `0..2`. It reports a representative analyzer candidate with checked coordinates, not a certified binding or an exhaustive list.
- `test_association`: test span and source-declaration pointers, checked use line, other fields null. Only direct static use in the admitted test source; gaps such as dynamic collection and re-export chains stay unproven.
- All three relation kinds leave `qualified_name` and `symbol_kind` null. Static import status and analyzer uncertainty are issues, with optional target only when a bounded, checked span is available from the analyzer. Reject invalid coordinates, missing target snapshots, and mismatched digests with `evidence_unknown`. Do not place unresolved choices in the observation list.

### Requirements, errors and logging

Original Request items 1–5 and acceptance, ADR-004 and V2 development gate. A fully admitted symbol-less dependency, referenced class, and multiline header survive caps together or the call refuses with `record_limit`. Absence of a test association means no supported witness was produced. Fixed reason codes only; extend the phase 1 completion DEBUG counts to include relation/issue counts. Do not log query terms, source or filenames. Extraction must not invoke optional `rg`; existing V2 callers retain their current default and fallback.

### Tests, acceptance and verification

Add a `tmp_path` scope with `src/pkg/entry.py`, `src/pkg/widgets.py`, `src/pkg/constants.py` (importable module with no definitions), `tests/test_widgets.py` and `tests/conftest.py`; select `entry.py` and `widgets.py` as entry paths. Include a multiline aliased class import, static cross-file use, direct test-body references (including a normalized Unicode spelling in a separate file with no canonical literal hit), a spelling-only negative test, tests referencing the class only in a default/decorator or nested helper, and a local assignment after the apparent use. Cover a qualifying direct method under `Test*` as well as a top-level test. Retain conditional binding, off-scope import, and two-hop chain/cycle controls. Assert the exact header/class/test ranges and that a fixture edit changes the revision without creating a test outcome. Inject an out-of-range span and wrong digest and assert refusal. Replace `_run_rg_literals` with a raising sentinel during extraction; keep existing V2 lexical backend tests unchanged. Exercise count exhaustion without losing a header or file anchor in a successful batch.

`PYTHONDONTWRITEBYTECODE=1 timeout 120s .venv/bin/python -m pytest -p no:cacheprovider -m 'not network' tests/knowledge/test_extraction.py tests/context/test_dependency_coverage.py tests/context/test_retrieval_search.py tests/repository_map/test_retrieval_graph.py tests/retrieval_dependencies`

Success: evidence contains the bounded witnessed relationships, a class target and symbol-less file anchor; no name-only promotion and the existing development gate passes unchanged. Fail and retain the audited NO-GO if the existing analyzer cannot prove the supported cross-file cases without weakening a V2 gate or reimplementing binding resolution.

## Phase risks, rollback and completion

- The packer's proof model is partial by design. Preserve its typed uncertainty, keep candidates distinct from direct test associations, and do not add a fallback resolver. For rollback revert this phase's additions to `extraction.py`, `context/search.py`, and `test_extraction.py`; no schema or store rollback.
- Estimated overhead: **0 LLM calls, 0 provider tokens, $0 provider cost**. One scoped graph, one bounded in-process lexical pass, at most one symbol table per nominated test file, and at most 32 source plus 32 test seed calls on one memoized analyzer; retain existing per-call analyzer caps and the phase 1 128 KiB result cap. No prompt injection, pack expansion or token savings are planned. No benchmark result is implied.
- Complete when the new fixtures and all unchanged gate tests pass and Task 3 is checked in the index.
