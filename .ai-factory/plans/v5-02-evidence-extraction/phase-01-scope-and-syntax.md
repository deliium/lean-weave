# Phase 1: Checked scope and syntax evidence

Plan: [index.md](index.md)

Tasks: 1–2

Depends on: completed [V5-01](../v5-01-knowledge-contracts/index.md); the index GO gate.

## Objective

Produce a bounded local projection of file anchors, public declarations and syntax observations from one explicitly scoped, checked read. Preserve the V5-01 wire contract.

## Current-Code Evidence

| Path | Symbols | Why it matters |
|---|---|---|
| `src/lean_weave/knowledge/projection.py` | `_admitted_scope`, `_scope_revision`, `_source_evidence`, `_check_repository_limits`, `_project` | Defines exact membership, revisions, and checkout/policy/content witnesses. `_normalized_scope` deliberately restricts the existing API to Python. |
| `src/lean_weave/knowledge/contracts.py` | `SourceEvidence`, `SourceSpan`, `span_sha256`, `KnowledgeError`, `KnowledgeRecord._linkage` | Reuse pointers and codes. V1 verified records cannot carry verified errors, dependency edges or test associations. |
| `src/lean_weave/context/repository.py` | `Repository.scan_retrieval_sources`, `SourceScan`, `FileSnapshot` | Explicit paths and admission filter apply before body opens. Retrieval scans already support TOML. |
| `src/lean_weave/context/python_index.py` | `DefinitionFact`, `ImportFact`, `extract_python_facts` | Source of paths, signatures and import spans. It also indexes nested/conditional syntax, so facts alone do not identify top-level public API. |
| `pyproject.toml`, `src/lean_weave/config/models.py`, `tests/knowledge/test_projection.py` | `[project]`, `[project.scripts]`, public config classes, live-workspace controls | Real project config/interface specimens; user runtime config is outside extraction scope. |

## Files to Change

| Path | Action | Responsibility |
|---|---|---|
| `src/lean_weave/knowledge/projection.py` | Modify | Factor the existing checkout/scan/final-witness envelope into a package-private `_checked_projection` context manager, shared by `_project` and the new caller. |
| `src/lean_weave/knowledge/extraction.py` | Create | Explicit API, bounded DTOs and syntactic projection; phase 2 adds evidence relations here. |
| `tests/knowledge/test_extraction.py` | Create | Fixture helpers and scoped tests; phase 2 adds relation fixtures here. |

## Task 1: Define the transient extraction boundary

### Intent and ordered implementation

1. Add `extract_evidence(repository: Repository, *, source_paths: tuple[str, ...], entry_paths: tuple[str, ...], read_filter: Callable[[str], bool] | None = None) -> EvidenceBatch`. Both path inputs are nonempty tuples of unique canonical strings; reject strings, generators, duplicates, and entry paths outside `source_paths` with `invalid_input`. Sort paths after validating. There are at most 64 scope paths and 16 entry paths. Permit `.py`/`.pyi` under `src/` or `tests/`, and exactly the root `pyproject.toml`. Entry paths may be any of those paths; association search always uses the explicitly admitted `tests/` members.
2. Factor `_checked_projection(repository, requested, read_filter)` from `_project` as a context manager yielding `(scan, snapshots, checkout_key, scope_revision)`. Keep the same initial strict-policy/limit checks and fixed error mapping, final `resolve_checkout`, `matches_retrieval_policy`, and `scan.revalidate()` after the caller constructs and validates its result, while the root descriptor is live. Check requested/admitted equality and raw revisions using `_admitted_scope`. Keep `_project` selector validation and observable error precedence; leave `_require_current`, `_project_hit`, and the v1 codecs as they are. Extraction does not call `project_record` repeatedly or widen its separate `_normalized_scope`.
   `SourceScan.matches_retrieval_policy()` and `revalidate()` do not re-evaluate the caller's callback. For extraction only, pass a wrapper for the optional `read_filter` that requires an actual `bool` and maps a raised exception or invalid return to `scope_unavailable` without including callback details. Initial `False` still denies admission (`evidence_unknown`); once a complete batch is constructed and before the shared final witnesses run, reapply the same wrapper to every admitted path in canonical order. A final `False` means `scope_unavailable`; nothing is returned. A noncallable argument is `invalid_input`. The host supplies a side-effect-free callback and must hold stable authorization after the synchronous call if it wants to use that evidence later. No callback state or new grants are embedded in the result.
3. Build one pointer table keyed by `(path, start_line, end_line)` or `(path, None, None)` for empty files, sorted by path then span (null first). Reuse `_source_evidence` and `span_sha256`; compute each distinct pointer once. Span bounds must agree with `iter_lines` of the scanned snapshot, and a supplied V2 proof digest must equal that snapshot's canonical digest. A nonempty file anchor spans the whole file; `None` is for an empty file only. Emit a `file_anchor` for every admitted path, even identical/empty files or files with zero definitions. These are locators; do not mint occurrence-based symbol IDs or change V5-01 move/rename semantics.
4. Use frozen dataclasses with tuple fields; expose only `EvidenceBatch`, `EvidenceObservation`, `EvidenceIssue`, and `extract_evidence` from the new module. `EvidenceBatch` has `scope_key: str`, `scope_revision: str`, `entry_paths: tuple[str, ...]`, `evidence: tuple[SourceEvidence, ...]`, `observations: tuple[EvidenceObservation, ...]`, `issues: tuple[EvidenceIssue, ...]`. An observation has `kind`, `origin: int`, `target: int | None`, `value: str | None`, `line: int | None`, `depth: int | None`, `qualified_name: str | None`, `symbol_kind: SymbolKind | None`. Pointers are indices into `evidence`; `line` is the observed one-based use line when applicable; retain the origin span independently. `EvidenceIssue` has `code: str`, `origin: int` (file anchor or exact origin span), `target: int | None`. The only legal combinations are listed in Tasks 2–3. Sort and deduplicate observations by `(kind, origin, target, value, line, depth, qualified_name, symbol_kind.value)` and issues by `(code, origin, target)` with null first. No serialized trust bit, new codec, or synthetic behavioral assertion.
5. Enforce 2 MiB raw scope, 4,096 definition facts over the scope, 256 unique pointers, 256 observations, 256 issues, and 128 KiB for the final metadata (measure compact UTF-8 JSON of the dataclasses with `SourceEvidence.model_dump(mode="json")`; no public encoder). Check monotonic count caps when inserting each unique item and the byte cap before final witnesses. Reuse V5-01 effective scan maxima. Cap non-null metadata strings at 512 UTF-8 bytes; reuse its control and credential constraints. Empty string values are invalid. A required item that cannot fit refuses with `record_limit`; never trim output to fit or omit mandatory pointers. A rejected credential/control value refuses with `evidence_unknown`. Local dedup maps contain only metadata and are discarded on return.

### Requirements, errors and logging

Original Request items 1, 3–5 and acceptance; ADR-004 and V5-01 scope/cap rules. A denied/missing path or inconsistent derived span is `evidence_unknown`; non-strict repository, lost checkout witness, incomplete scan or changed policy/content during extraction is `scope_unavailable`; malformed public inputs are `invalid_input`; caps and AST resource failures are `record_limit`. No partial `EvidenceBatch` on refusal. Use the fixed-code `KnowledgeError` logging and one DEBUG completion summary with counts and elapsed milliseconds. Never log source/config text, literals, paths, digests, snippets or exception text.

### Tests, acceptance and verification

In `tests/knowledge/test_extraction.py`, use `tmp_path` plus a strict `Repository`. Exercise reordered tuples, an excluded body-open canary, symlink or denied path, duplicate input, unscoped entry, oversize input, two empty files, a symbol-less nonempty file, a patch of a span beyond live lines, and final witness failure. Add a stable-filter positive control, revoke the filter after snapshot admission while leaving bytes/policy unchanged, and check a raising or non-Boolean callback refuses without leaking details. Assert path/span/digests match `SourceEvidence` and refusal yields no batch. Run from root:

`PYTHONDONTWRITEBYTECODE=1 timeout 60s .venv/bin/python -m pytest -p no:cacheprovider -m 'not network' tests/knowledge/test_extraction.py tests/knowledge/test_projection.py tests/knowledge/test_contracts.py`

Success: unique, deterministic pointers and refusal codes; all unchanged V5-01 tests pass. Fail the phase if a denied body opens, output leaks source bodies, or existing V5-01 behavior changes.

## Task 2: Extract public declarations and syntax observations

### Intent and ordered implementation

1. Build a `PackingCatalog(scan)` with no cache/batch; obtain Python facts via `python_facts(path)` once per scoped Python path. Reject syntax/unknown status with `evidence_unknown`, resource/truncated status with `record_limit`. For syntax forms not represented in those facts, parse admitted text with stdlib `ast` only; never import modules or run tests/config. Use a bounded node walk (16,384 visited nodes per Python file, across its one supplemental AST walk; fail closed on cap/resource failure). Match declaration AST nodes to facts by local name, kind and full indexed span, including the extractor's decorator start rule; reject inconsistent coordinates. Use AST direct children for unconditional module bodies and direct public class members.
2. For a Python entry under `src/`, emit direct top-level classes/functions/async functions with non-underscore names, plus their direct non-underscore methods. A single direct literal-list/tuple `__all__` assignment (`Assign` or `AnnAssign`, all unique identifier strings) narrows top-level declarations and can admit explicitly named underscore declarations. Emit one `export_name` per listed identifier, even for a static re-export with no local definition; the list statement is the evidence and does not prove a resolved export. If other direct writes to `__all__`, including augmentation or named method calls on it, coexist, or a lone write is nonliteral, report `export_list_unknown`; keep the non-underscore declarations labeled as syntax only. Runtime mutations and star imports never establish effective exports. `tests/` entries get anchors and headers, not a public API inventory.
3. Across the scope, emit one `import_header` per whole direct module-level `Import`/`ImportFrom` statement from the existing import facts, using its complete line range (including multiline headers); do not emit body text or identify semicolon siblings as isolated statements. For each selected public function or method, inspect direct-body descendants while stopping at nested function/class/lambda boundaries. Emit `raise_expression` for `raise Name`, `raise qualified.Name`, and their direct call forms (only the callee spelling, never arguments). `raise`, dynamic expressions, and lexical aliases do not certify an exception type; record `raise_target_unknown` for bare/dynamic operands. The observation asserts only that the given expression appears; no path reachability, exception resolution, invariant or side-effect claim. For source scopes with no public declarations the anchors and import headers still return.
4. If admitted `pyproject.toml` is an entry, validate with stdlib `tomllib.loads` (no application loader or write). Emit `config_key` for the fixed declared paths `project.requires-python`, `project.dependencies`, `project.optional-dependencies`, `project.scripts`, and `build-system.build-backend` when present. Values, dependency pins, paths below those tables and arbitrary keys are not copied. Use the whole-file anchor because `tomllib` has no source positions; invalid TOML refuses with `evidence_unknown`. Python configuration contracts are read as public declarations exactly like other Python entry paths. Runtime YAML, `.env` and `.lean-weave` remain outside scope.

### Required interfaces and contracts

`file_anchor` and `import_header` have only `origin`; `declared_signature` has `origin`, the existing V2 signature in `value`, and the `DefinitionFact.kind` in `symbol_kind`. Set its `qualified_name` by joining the nonempty `module_name_for_path(path)` and `DefinitionFact.local_name` with a dot, following `project_python_facts`; with an empty module, use the local name. The qualified name describes syntax, not an import guarantee or stable ID. `export_name`, `raise_expression`, `config_key` have `origin` and their respective name/key in `value`. All have null `target`, `line` and `depth`; only `declared_signature` sets the two symbol fields. The origin is the exact witness span (file-level only for file/TOML). Multiple statements sharing a logical-line interval share the span; identical observations collapse. `export_list_unknown` and `raise_target_unknown` point to the uncertain source span, with null target. Preserve V5-01 `KnowledgeRecord` verified-claim semantics. No semantic synthesis in this API.

### Tests, acceptance and verification

Extend the phase command above. Cover renamed public symbols (old qualified name absent, scope revision changes), private/nested declarations excluded, opt-in via literal `__all__`, static re-export, dynamic export uncertainty, two classes declaring the same async method signature with distinct qualified names and the same method kind, named/attribute/dynamic raises, multiline import on a symbol-less module, changed raw-only line endings, malformed TOML and omitted TOML values. Assert no body/env values leak into results or logs. Task 4 adds a real `pyproject.toml`/source case.

Success: syntax from live source is reproducible and precisely labeled; syntax errors and impossible spans refuse rather than produce an incomplete success. Failure: stop before phase 2 if public interface inference requires executing or importing code.

## Phase risks, rollback and completion

- Keep admission and reproof shared without broadening V5-01's callable path rules. Revert this phase's shared envelope edit and remove only the new extraction module and its tests if the gate fails.
- Runtime/verification overhead estimate: **0 LLM calls, 0 provider tokens, $0 provider cost** per extraction and test run; local explicit cost is one scoped scan, AST metadata plus one bounded supplemental AST pass per Python source inspected, and at most 128 KiB of metadata per result. No latency measurement is claimed.
- Complete when both tasks meet their acceptance criteria, bounded tests pass, and the two checkboxes in the index are updated. No application wiring or persistent migration.
