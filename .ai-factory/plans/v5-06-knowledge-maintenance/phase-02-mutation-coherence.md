# Phase 2: Compare freshness after each mutation

Plan: [index.md](index.md)  
Tasks: 2  
Depends on: Phase 1 / Task 1 and frozen fixture binding

## Objective

Use bounded Git deltas, actual source hashes, and the existing checked dependency map to locate potentially affected work. Compare live and retained results against a fresh checked computation after every transition. Show which results may be reused, must be omitted, or do not exist.

## Current-Code Evidence

| Path | Symbols and significance |
|---|---|
| `src/lean_weave/code_index/index.py`, `src/lean_weave/code_index/models.py` | `CodeIndex.build`, `update`, `read_generation`; canonical path/digest revision, exact moves and reuse of unchanged AST facts. |
| `src/lean_weave/repository_map/graph.py`, `src/lean_weave/repository_map/models.py` | `build_graph`, `refresh_graph`, `DependencyGraph.reverse`, `symbol_references`; existing static relations and watched module changes. |
| `src/lean_weave/context/repository.py`, `src/lean_weave/knowledge/projection.py` | `FileSnapshot.digest`, `raw_revision`, `_scope_revision`; live admission and separate raw-byte evidence. |
| `src/lean_weave/context/git_metadata.py`, `src/lean_weave/executor/git_diff.py` | Current preview and executor diffs deliberately omit rename pairing and refuse linked gitfiles; do not broaden their public contract. |
| `src/lean_weave/context/packer.py`, `src/lean_weave/context_cache/service.py` | `ContextPacker` builds live proof and revalidates expansions for delivery. Cache accepts only proof-keyed metadata; no ready task-context store. |

## Files to Change

| Path | Action |
|---|---|
| `$AUDIT/test_maintenance.py`, `$AUDIT/mutation.json` | Create an external pytest probe and result receipt; use pytest `tmp_path` for fixture Git/index/cache files. |
| `$AUDIT/comparator_controls.py`, `$AUDIT/control.json` | Prove the semantic comparators reject tampered arms: positive parity/anchor, anchor removal, and one-arm path drift. |
| `.ai-factory/plans/v5-06-knowledge-maintenance/index.md` | Update Task 2 and link the revision-bound receipt summary. |

## Task 2: Verify the mutation and rollback matrix

### Intent

Detect a stale authoritative result without assuming a Git diff, graph edge, or cached row is proof. Compare actual outputs, not just counts.

### Implementation Steps

1. In disposable scratch only, create a Git fixture with `src/pkg/__init__.py`, `src/pkg/base.py` exporting `compute(value: int) -> int`, `src/pkg/middle.py` defining `middle` via a direct imported `compute` call, `src/pkg/top.py` defining `top` via a direct imported `middle` call, `src/pkg/unrelated.py`, `tests/test_base.py` importing and calling `compute` inside `test_compute`, root `pyproject.toml` containing `[project.scripts]`, and the fixed ADR-002 path copied from the bound revision. Make fixture commits and any sibling worktree only inside scratch. Also copy the real Phase 1 source/test slice for a separate real import check. Seed current declarations and one verified V5-03 signature slot; seed the V2 index and a graph from its checked generation. Never execute fixture source or test code as part of evidence extraction.
2. For **trusted fixture roots only**, use absolute Git with `--no-replace-objects`, isolated environment/config, optional locks off, no external diff or text conversion, no shell, and root/canonical-path checks. Compare base commit to live worktree with `git diff --no-ext-diff --no-textconv --name-status -z --find-renames <base-oid> --`; separately capture `git diff --cached --no-ext-diff --no-textconv --name-status -z <base-oid> --`, unstaged `git diff --no-ext-diff --no-textconv --name-status -z --`, and `git ls-files --others --exclude-standard -z --`. Union paths; an `R` contributes both endpoints, and an unmatched rename contributes delete/add paths when witnessed. Limit each read to 2 seconds, 64 KiB and 256 paths; capture with an enforced streamed byte cap. Treat malformed NUL records, unsafe paths, expiry, missing/foreign roots or unavailable Git as no hint. For scripted edits record exact before/after raw SHA-256, including raw-only and off-index bytes; confirm admitted Python with checked snapshots. An empty staged/unstaged result across a committed edit, ignored change, or detectable external edit is no proof.
3. Keep the pre-edit checked graph for affected-set **hints only**. Reconcile via `CodeIndex.update()` and obtain the new `read_generation()`; run `refresh_graph(old_graph, generation)`. Walk `reverse` from affected old/new file nodes to a deterministic fixed point, visiting each at most once (256 modules max); include direct `symbol_references` for a changed exported symbol. Keep old/new paths separate for moves and include both closures. If module topology, admission, unresolved/ambiguous evidence, or cap invalidates the frontier, label `uncertain` and use the full checked *audit* oracle or record refusal. An importer in the frontier is a candidate for reproof, not evidence that all its symbols changed. Do not publish a speculative frontier or filter authoritative context using it.
4. For each row below run current V5 reproof and the relevant query or pack lookup. Compare the incremental index/graph to a fresh `CodeIndex(..., cache_base=empty_private_base).build()` on the same checkout snapshot and `build_graph(fresh_index.read_generation())`. Resolve history-dependent IDs to paths and symbol locators; assert move-ID continuity separately only for a unique exact move. Compare normalized symbol kinds/names/ranges and digests, import edge endpoints/ordinals/status/reason/candidates, and facts with evidence pointers resolved to paths, spans, canonical and (where required) raw digests. For paths with V2 packing, compare warm versus disabled initial packs (same request/scope/budgets) for status, canonical request/envelope, required anchors, fragment ranges/digests and dependencies/issues; exclude only transport-local identity or telemetry. Use `tests/context_cache/test_dependency_coverage.py` helpers as the setup reference. For V5 compare any verified store result to direct `extract_evidence` for its exact selector; classify `stale`/`missing`/`conflict`/typed refusal separately from mismatched positive results. Do not demand identical cache-state labels from a stateless rebuild.
5. In the trusted audited source checkout only, use `git ls-tree -z <full-commit-oid> -- <fixed-path>` to require one regular blob and bounded `git cat-file blob <blob-oid>` under the same read-only subprocess rules. Require matching raw SHA-256 and exactly one matching Markdown heading for the audit pin. Check the modified fixture copy by its raw bytes; do not require its Git history to contain the product commit. Match means the stated historical content exists; it grants no current approval or context admission. Classify V5-04 packages and V5-05 generated views as `not_applicable` at this HEAD, and check the supported outputs through direct extraction or a current V2 pack.
6. Evaluate predefined expectations separately from pair equality. For each transition snapshot expected selected facts, refusal/state, writes, and named closure members from the fixture recipe before calling either arm. For comparison controls, use the same validator with the genuine matching pair (must pass), then remove the required `compute` anchor from both normalized arms (must fail the expectation despite parity), and change a target path in one arm only (must fail parity). For V5-03 match the public `StoredFact` kind and origin/target pointers to the selected direct observation, and check the direct signature value against the literal fixture expectation. Use a separate fresh store as a same-revision positive control for equality of the opaque `observation_digest`; never use that digest alone as an independent semantic oracle.

### Required Interfaces and Contracts

All audit calls take explicit roots, exact source/entry scopes and their original read filter. `mutation.json` carries the binding, fixture preimage, probe and expectation digests; case ID, checked revision evidence, hint availability, affected and compared counts; expected and observed outcomes with oracle digests; and distinct counts of false-fresh results, conservative misses, and incomparable transitions. Record per-case `pass`, `defect_reproduced` or `incomplete`. `stale`, `missing`, and `conflict` require `fact is None` and no write. A required absent/denied path may refuse as `evidence_unknown`; final revocation can refuse as `scope_unavailable`. Neither is a returned `stale` result. Only a live matching `verified` result may count as authoritative; inferred, stale, revoked, incomplete or absent data is omitted. Do not create a public API, durable frontier, generated record, cache flush, or V5 prompt.

### Requirement Evidence and Tests

The matrix covers Original Request work 1–4 and acceptance; it preserves ADR-004, `.ai-factory/RULES.md`, both V2 anchor/dependency gates and the V5-03 exact-scope contract.

| Mutation/control | Required observation |
|---|---|
| No-op; edit only `unrelated.py` first outside and then inside the V5 scope | Stable authoritative semantics for unchanged facts. An admitted edit may conservatively stale a V5 slot; a no-op `query`/`refresh` never writes a retained row. Track conservative misses separately. |
| Staged `compute` edit followed by a distinct unstaged signature edit; then a committed edit with no live diff against HEAD | Keep the declaration at the same start line. Assert the exact staged `value: str` and final unstaged `item: str` parameter spellings at their respective observation points, not simply a changed digest. Both checked static graphs must show the fixture's `top → middle → base` chain; the reverse frontier from `base` contains all three paths, plus `tests/test_base.py` for its direct `compute` import. The old store row's `query()` must return `stale`; `refresh()` may return `verified`, `changed=True` only after unique live proof and a committed write. A second identical refresh must be `changed=False`. |
| Raw-only CRLF edit and A→B→A byte restoration | Canonical V2 values can remain equal; stale V5 raw proof cannot pass. After byte restoration reprove; revision hashes are content identities, not monotonic epochs. |
| Byte-identical move, move with edit, deletion and recreation; untracked competing module or duplicate declaration | Move `base.py` to `relocated.py` without rewriting importers for the first control. Assert old path absence, unique canonical move-ID continuity, and loss of the old resolved edge. Query with the old required scope refuses; a new scope/selector queries `missing` before explicit refresh. In the move-plus-edit control assert add/remove, not an identity transfer. For ambiguous or denied proof no verified result or replacement write may occur. Compare to a fresh rebuild even if emitted paths did not change. |
| Change body of `test_compute` to remove its imported call; edit `[project.scripts]`; change live ADR heading | Initially require the association from `test_compute` to `compute`; keep the Python import but replace its test-body use with an unrelated literal, then require association absence while the import header remains. Change `wl` from `pkg.base:compute` to `pkg.middle:middle`: `_project_config` emits the approved key name `project.scripts`, so require the key to remain and its origin raw digest and batch revision to change. Then remove the table and require the observation to disappear. Keep V5-03 selector limitations. The exact historical ADR pin stays valid while the live pin mismatches. |
| Revoked `read_filter`, missing file or changed ignore rule, same-HEAD sibling and foreign owner | Typed refusal or no authoritative payload, no cross-checkout reuse. Reuse existing final-witness, sibling, foreign-owner and revoked-filter tests. Never mutate the source checkout or share its caches. |
| Staged cache/SQLite rollback or external edit during final witness | Run the existing first-row rollback, replacement, pack revalidation and pre-send regressions. Previous committed storage stays intact when rollback is possible; `publication_uncertain` stays a refusal, never guessed success. Zero stale results or sends in those covered windows. |

### Error Handling and Logging

Count timeouts, malformed hints, uncertain frontiers and typed proof refusals. Refusal is correct only where the fixture oracle expects it. Do not log absolute paths, source bytes, fact values, checkout/owner IDs, or prompt content. Preserve a reproducible correctness failure as `defect_reproduced`, including a minimal case and expected/observed state. Flag only its affected timing arm as ineligible; carry valid independent cases forward. Invalid bindings, a failed comparator control, or missing proof are `incomplete`. The external probe is outside `tests/conftest.py` scope: use the same in-process socket denial there, fail on provider construction, and permit child commands only for fixed local audit Git operations.

### Verification

```sh
timeout 120s .venv/bin/python -B -m pytest -p no:cacheprovider --basetemp "$AUDIT/pytest-phase02a" \
  tests/code_index/test_incremental.py tests/code_index/test_read_generation.py \
  tests/repository_map/test_incremental.py tests/context_cache/test_dependency_coverage.py \
  tests/executor/test_git_diff.py tests/context/test_retrieval_git.py \
  tests/context/test_packing_session.py tests/workflow/test_context_expansion.py
timeout 120s .venv/bin/python -B -m pytest -p no:cacheprovider --basetemp "$AUDIT/pytest-phase02b" \
  tests/knowledge/test_store.py tests/knowledge/test_store_storage.py \
  tests/knowledge/test_extraction.py tests/retrieval_dependencies/test_dev_eval.py
PYTHONPATH="$PWD/src" timeout 120s .venv/bin/python -B -m pytest -p no:cacheprovider \
  --basetemp "$AUDIT/pytest-phase02c" "$AUDIT/test_maintenance.py"
```

### Acceptance Criteria

Zero false-fresh results and no parity, anchor, or required-dependency regressions on each comparable transition. Record conservative misses, reproof/refusal and unavailable arms independently. Never score a missing artifact as evidence of working selective publication. A reproducible wrong authoritative result is an actionable gap, not an audit pass.

## Rollback, Risk and Cost

Restore fixture bytes from the known preimage in scratch and reprove; do not reset actual Git history or resurrect stale projections. Discard only freshly allocated scratch caches by abandoning that namespace; leave failed receipts available. No product paths to revert. Estimated execution-agent context: 5–8k tokens; provider calls/cost: 0 / $0; three capped 120-second test lanes.

## Phase Completion Checklist

- Check results per mutation against the full checked oracle, including the real product slice.
- Record verified outcomes or a reproduced defect in the index before advancing. A reproduced defect is a captured audit result, not a correctness pass; a broken comparator or unresolved reproduction is incomplete.
