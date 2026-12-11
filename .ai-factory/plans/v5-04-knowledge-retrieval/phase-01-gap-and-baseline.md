# Phase 1: Confirm the retrieval gap and freeze the baseline

Plan: [index.md](index.md)  
Tasks: 1  
Depends on: committed V5-02; V5-03 dependency disposition recorded in the index

## Objective

Produce a reproducible missing-fact witness before editing runtime code. Find whether the supported V2 surfaces already deliver the requested fact with the exact required source and without duplicate prompt material.

## Current-Code Evidence

| Path | Symbols | Why it matters |
|---|---|---|
| `src/lean_weave/context/provider.py` | `DeterministicContextProvider.build`, `retrieve` | V1 is the control; retrieval preview does not alter stage context. |
| `src/lean_weave/context/packer.py` | `_select`, `_apply_dependency_coverage`, `_ready` | Compare what is actually rendered against metadata carried outside `messages`. |
| `src/lean_weave/context/packing_source.py` | `map_rows_from_graph`, `metadata_map_rows`, `relation_evidence` | Map rows are module/path metadata; static relation metadata is not necessarily prompt evidence. |
| `src/lean_weave/knowledge/extraction.py` | `extract_evidence`, `EvidenceBatch` | Independent, current syntax and static association witness. |
| `tests/retrieval_dependencies/dev_cases.py`, `tests/retrieval_dependencies/dev_eval.py` | `DEV_CASES`, `run_suite`, `interval_fully_covered` | Existing development oracle and outcomes; leave its frozen baseline untouched. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `tests/knowledge/test_task_retrieval_baseline.py` | Create for the audit | Reusable bounded fixture and baseline witness; retain only if the candidate proceeds. |
| `.ai-factory/plans/v5-04-knowledge-retrieval/index.md` | Update at execution | Record pinned inputs, witness, and gate disposition; task ledger remains here. |

## Task 1: Confirm the gap before runtime edits

### Intent

Avoid building a second retrieval surface for evidence V2 already delivers.

### Implementation Steps

1. Record HEAD/tree, scope, and V5-03 source status again. Work from committed V5-02 or a verified successor. Do not pick up uncommitted store changes as dependencies. If the store disposition changes, recheck the scope of its new evidence; do not enable it in this plan.
2. Freeze one committed product slice in a temporary tree: `src/lean_weave/context/render.py` and `src/lean_weave/context/models.py` from the same revision. At audited HEAD, `render_system` occupies lines 25–31 and the direct `models` import is on line 12. Assert the actual canonical line interval, digest and exact text from the pinned blobs. Use the packed `multi_file_banner` development case for the existing required-dependency oracle. Keep its original source and manifest bytes.
3. Add a small `src/` + `tests/` fixture: a public `compute` imported and called by an unshadowed top-level `test_compute`, a locally shadowed decoy, and a caller with one named `raise`. Declare the exact test reference, target declaration spans and raise spelling as truth. Add mandatory source/closure budget refusal and a ready-but-incomplete dependency control. Before looking at deltas, freeze the case IDs, caller objective and required deliverable, Stage/TaskKind/symbol/scopes, budgets, effective envelope and exact source/fact oracles. Use the same scoped V2 L1 coverage arm, graph/cache mode and conservative counter for all comparisons; V1 and L2 remain compatibility controls.
4. Try the least costly supported route first: ordinary V2 exact source and structured evidence, then direct V5-02 extraction with the same frozen proof paths. If those results already meet the declared local deliverable, record covered/NO-GO. A gap requires a missing fact that matters to that deliverable, such as evidence required in the counted context rather than a separate API result, and proof of that fact in frozen source. The absence of a one-call API is not a gap on its own. Distinguish ordinary V2 payload coverage, structured-only availability, and independently proved but undelivered facts.
5. In the test-only probe, reuse the V2 normalizer, renderer and conservative counter to score the unmodified baseline and the proposed compact rows from Phase 2. Assert the exact payload difference is limited to the approved map transformation, every existing module-to-file mapping and source span survives, and each required in-payload fact is present. Freeze the compact format and compare complete canonical request bytes plus framing and unchanged output reserve; no approximate per-row arithmetic. Require at least one preregistered missing-fact case with a strictly lower input estimate and no increases on any other positive case. Refusal controls are not comparison samples. Save the pinned case/intent and measured deltas in the plan for Phase 3; do not ship the probe as product code.

### Required Interfaces and Contracts

- Test-only fixtures expose task inputs, expected full source intervals/digests, required exact fact selectors, and expected ready/refusal outcomes. Determine truth from frozen source and manually fixed anchors, not the candidate's output.
- A current checked source span is authoritative. A static association proves the exact syntactic relation only, not test success, coverage, semantic call reachability, or policy correctness. Never accept a name match alone.
- Use `ContextPacker` and existing baseline tools. No changes to V1, V2/L2, provider, release tooling, or configuration.

### Requirement Evidence

Original Request decision gate and Required work 1–5; index reconciliation rows for unchanged default, required provenance, exact source and refusal; ADR-004 stage isolation. `test_retrieval_compat.py` already proves projecting an existing hit; the new gap witness must require more than reproducing that projection.

### Error Handling and Logging

Record `covered`, `missing-and-provable`, or `blocked` with fixture ID and reason, no source/task bodies in logs. Missing/incomparable evidence or an unavailable local runner is `blocked`. Complete evidence that existing surfaces suffice, or a comparable render/count probe that fails the efficiency rule, is an audited NO-GO, ending the remaining runtime path.

### Tests

- `uv run --offline --no-sync pytest tests/knowledge/test_task_retrieval_baseline.py tests/knowledge/test_extraction.py tests/knowledge/test_retrieval_compat.py tests/retrieval_dependencies/test_dev_eval.py`
- Check both a baseline positive and deliberate negative, including a duplicate signature already represented by source and unverified inferred decoy.

### Acceptance Criteria

Existing supported surfaces cannot fulfill the frozen caller requirement. At least one missing required fact is proved by V5-02, appears in the candidate payload without any loss of baseline semantics, and has a strictly smaller complete input estimate on a preregistered case; the other positive cases do not increase. Otherwise record audited NO-GO or blocked, with the observed case and no runtime changes.

### Verification

Run the command above with an already-provisioned environment; compare locators against fixture blobs and record fixture hash, exact revision and supported V2 paths tried. No packages are installed.

## Rollback and Cost

Stop at this phase on NO-GO and retain only the plan disposition; omit the proposed audit fixture if it would duplicate existing tests. No runtime or prompt overhead; 0 provider tokens and $0 provider cost.

## Phase Risks and Mitigations

Do not count a dependency edge as a new fact if the baseline already exposes the same usable property. Separate required exact source from facts that can use pointers; never call missing source “compact.”

## Phase Completion Checklist

- Record audited GO, NO-GO or blocked with an exact witness or blocker.
- Only a scoped GO permits Task 2. Update the index ledger after verifying the result.
