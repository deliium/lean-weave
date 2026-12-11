# Phase 1: Prove the documentation gap

Plan: [index.md](index.md)  
Tasks: 1  
Depends on: none; V5-01 and V5-02 are available, V5-04 is closed as NO-GO.

## Objective

Freeze real Lean Weave cases and decide whether a narrow offline renderer is warranted before adding code. A missing convenience wrapper alone is insufficient.

## Current-Code Evidence

| Path | Evidence |
|---|---|
| `docs/knowledge-records.md` § Deterministic extraction; `.opencode/skills/aif-docs/SKILL.md` | Existing exact observation and human docs paths. |
| `src/lean_weave/knowledge/extraction.py::extract_evidence`; `tests/knowledge/test_extraction.py::test_real_repository_extraction_is_repeatable` | Standalone checked batch, including an existing real-repo test. |
| `src/lean_weave/context/packer.py::ContextPacker._assemble`; `src/lean_weave/context/packing_tokens.py::ConservativeByteCounter` | Source/map prompt composition and the reusable local counter. Neither creates a shared documentation view. |
| `.ai-factory/plans/v5-04-knowledge-retrieval/index.md` § Execution Outcome | The rejected retrieval join used a different acceptance criterion; no implementation to call. |

## Files to Change

No permanent code or docs in this phase. Record commit, cases, counts and decision under `## Execution Outcome` in the plan `index.md`. Put any scratch script, outputs and private fixture copy under a fresh `/tmp/opencode` directory; keep them out of the checkout.

## Task 1: Confirm the gap before code changes

### Intent

Distinguish a missing shared, repeatable documentation deliverable from questions already answered by direct V5 extraction, existing guides, or V2 retrieval.

### Implementation Steps

1. Record the audited HEAD and rerun exact scoped extraction on all seven profiles, distinguishing declaration entry files from supporting files in the phase-02 table. Record resulting observation/pointer/issue counts; treat capped or missing mandatory proof as a stop, not authorization to widen the scanner. Do not assume `integration/contracts.py` and `integration/service.py` can share one entry scope: planning observed a bounded-limit refusal for that pair.
2. Freeze these paired cases before rendering a candidate:
   - **Positive: `debugging`.** Exact matched question: “Where is `FeatureService.decide_review` declared, what happens on a stale digest or wrong token, and which tests cover rejection and single use?” Baseline: `docs/integration-api.md` §§ Review and Stable errors plus direct V5 observations for the same paths. Mandatory oracle: phase-02 debugging rows.
   - **Positive: `maintenance`.** Exact matched question: “What can we conclude from the `project.scripts` observation, and how is the local text count different from provider usage?” Baseline: `docs/knowledge-records.md` § Evidence kinds and `docs/context-packing.md` § Accounting plus direct V5 observations. Mandatory oracle: phase-02 maintenance rows; key presence does not provide script values.
   - **Covered control: `public_api` signature lookup alone.** Direct V5-02 answers this; no runtime polish is justified by this control. **V2 regression controls:** `tests/retrieval_dependencies/test_dev_eval.py::test_candidate_arm_enables_dependency_coverage` and `tests/workflow/test_context_lifecycle.py::test_v2_strict_refuses_no_complete_anchor_before_implement_dispatch`; keep the requests, sources and behavior unchanged.
3. For each case, use the existing guide sections as a discovery input. Freeze a compact, source-correct comparison packet before writing code: one row per mandatory fact in oracle order, exact direct extraction for declarations/key presence, and the shortest complete source-supported statement for each reviewed behavior. Cite the same required source and test anchors as the oracle. Include no optional rows or generic setup. Use `kind<TAB>value<TAB>reference[;reference...]` with LF and one trailing LF. Check that removing a clause or reference would lose a mandatory fact or pointer; do not pad the packet with full guide sections. Record its exact bytes in scratch, the recipe and hashes in the plan, and a row-by-row fact/citation coverage map. If an equivalent packet cannot be assembled, document the exact missing or unverifiable fact and resolve it before claiming a matched size win.
4. Verify three edit cases in separate source copies of the frozen inputs (include applicable tracked `.gitignore` files; do not execute edited modules). Change a parameter of `FeatureService.status` without changing line count for `public_api`, whose selected facts have no review pins: direct extraction must show the changed declaration, and a later candidate must update the affected output. Change a pinned `debugging` implementation file (e.g. a comment in `workflow/lifecycle.py`): direct extraction may still succeed, but facts tied to that pin must require review, not silently refresh. Change an unselected file outside the declared inputs: both the compact control and the proposed views should be identical. Separately freeze the two human sample questions: “Where is the operator example for a review decision?” (`docs/integration-api.md` § Review) and “Where does an operator find the accounting explanation?” (`docs/context-packing.md` § Accounting).
5. **Conditional GO:** try the combined guide-plus-extractor path end to end for both cases. Record which needed action cannot be completed using the existing path (both views agreeing on the current facts, detecting stale reviewed material, or regenerating affected views without redoing the others), its observable consequence, and at least one real source-change witness. A stale guide or the absence of a one-call wrapper is insufficient on its own. If ordinary documented reuse satisfies both cases, equivalent proof cannot be obtained, or the path would require weakening the scan or reopening V5-04, record **audited NO-GO** and the exact alternative/refusal. Close later tasks as skipped/inapplicable, never as implemented.

### Required Interfaces and Contracts

- Use `Repository(root, strict_source=True)` and `extract_evidence(repo, source_paths=..., entry_paths=...)` directly. Freeze the observation kind, selector and claim meaning; named static tests do not prove runtime behavior on their own.
- Use the same checkout revision and question text per pair and a fixed offline payload: `{"messages":[{"role":"system","content":"Answer using only the supplied references."},{"role":"user","content":"<case question>\n\n<artifact>"}]}`. Count text and full request separately with `ConservativeByteCounter`. No prompt is sent.

### Requirement Evidence

Original Request §§ Shared source-of-truth and planning rules, Decision gate, Verification and acceptance; index reconciliation rows for existing coverage, V5 proof, and local cost; code anchors above.

### Error Handling and Logging

Keep stdout to case ID, outcome and counts. On a denied or malformed fixture or unavailable offline environment, record the fixed error category and disclose the blocked case; do not silently substitute a synthetic success. No raw source, absolute paths, provider config, test payloads, or credentials in logs.

### Tests

- `PYTHONDONTWRITEBYTECODE=1 uv run --offline --no-sync pytest -q -p no:cacheprovider tests/knowledge/test_extraction.py tests/knowledge/test_retrieval_compat.py tests/retrieval_dependencies/test_dev_eval.py tests/context/test_dependency_coverage.py tests/workflow/test_context_lifecycle.py -m 'not network'`
- Run the real positive and covered cases against the frozen source tree and the three edit probes in scratch. Retain commands, fixture edits, and counts in the plan; no installer or live evaluator.

### Acceptance Criteria

Frozen real inputs, explicit controls, baseline measurements and repeatable witness for any GO. An audited NO-GO with evidence completes Task 1 by itself.

### Verification

Check both baseline receipts for evidence hashes and equivalent mandatory fact/citation coverage. Verify the signature lookup is classified as covered, the selected/pinned/unselected edits have distinct dispositions, and the V2 controls pass unchanged. Check the working tree for changes outside the plan before proceeding.

### Rollback and Cost

Stop using the scratch directory; do not revert repository files. No provider usage or spend. Artifact and full-envelope token estimates are measured here, not assumed; no generated content is added to any default request.

## Phase Risks and Mitigations

- Counting missing features instead of missing usable outcomes: use paired real tasks and an attributable edit, and allow audited NO-GO.
- HEAD or review fixtures drift: freeze exact inputs and rerun the scope audit before any edit.

## Phase Completion Checklist

- Record a GO or audited NO-GO before phase 2 and update Task 1 in the index.
