# Phase 1: Ownership and recurrence

Plan: [index.md](index.md)  
Tasks: 1–2  
Depends on: no earlier phase; read the V7-01 and V7-03 dispositions and the V5 contracts before counting occurrences.

## Objective

Map the five operation families to current owners and establish what the available evidence can actually say about recurring LLM work.

## Current-Code Evidence

| Path | Symbols or sections | Why it matters |
|---|---|---|
| `src/lean_weave/context/python_index.py`, `src/lean_weave/context/retriever.py` | AST symbol/import extraction and task-aware retrieval | Check native analysis and lookup before treating either as missing. |
| `src/lean_weave/context/dependency_coverage.py`, `src/lean_weave/context/stage_package.py` | `DependencyAnalyzer`; explicit stage-package prototype | Separate supported packing/reproof from the unwired V6 experiment. |
| `src/lean_weave/knowledge/extraction.py`, `src/lean_weave/knowledge/store.py` | `extract_evidence`; explicit observation store | Reuse verified evidence in-process; store rollout has a separate NO-GO. |
| `src/lean_weave/workflow/stats.py`, `src/lean_weave/metrics/analytics.py` | Read-only checkpoint/journal reporting | Usage projections measure attempts, not operation-level equivalence or repeated intent. |
| `.ai-factory/plans/v7-01-economic-baseline/index.md`, `.ai-factory/plans/v7-03-optimization-lab/index.md` | Completed evidence and dispositions | Frozen offline evidence can calibrate the audit method; it cannot establish real repeated demand. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `.ai-factory/plans/v7-04-intelligence-compilation/index.md` | Update during later execution | Add `## Audit Evidence` with source/owner matrix, read-only evidence scope and recurrence ledger; mark verified Tasks 1–2. |

## Task 1: Confirm existing ownership

### Intent

Rule out work that native features or optional external tools already cover.

### Implementation Steps

1. Record `git rev-parse HEAD` and the evidence revision in the audit. Recheck the index inventory against that revision; explicitly record drift from the planning revision and stop if it changes an ownership or acceptance decision until the plan is refined.
2. For each of repository analysis, dependency lookup, error classification, context packaging, and verification preparation, record its named native owner, callable or entry point, overlapping external capability (where documented), source path, current enablement, input/output boundary, existing correctness checks, and invalidation triggers. Distinguish context facts from action authority and V1 defaults from opt-in layers.
3. Classify each row `implemented/reused`, `missing`, `conditional`, or `out-of-scope`. A `missing` operation must be a precisely bounded residual after comparing V2, V5, V6, and installed/pinned integrations where relevant. Record an exact counterexample or use `conditional` if evidence is insufficient. For native reuse, distinguish checkout identity, source/policy/extractor revision, consulted module bucket or index generation, cache epoch, and task scope/budgets. V5 requires current source reproof; V6's explicit package also checks approved read scope and requested absences. Check and retry decisions depend on the frozen authority and current eligible diagnostic evidence.

### Required Interfaces and Contracts

- Audit table: `family | operation | owner + entry point | activation | overlap | proof and invalidation | classification`. Markdown is the only new representation; it creates no runtime API.
- `FeatureService` and `FeatureSession` are the existing client and session boundaries. Artifact facts never override scan membership, anchors, approvals, or verification. Unknown external capability is recorded as unverified; inspecting package metadata does not require installing anything.

### Requirement Evidence

See the index ownership and authority rows. Bind `tests/retrieval_dependencies/dev_baseline.json` and `dev_cases.py` by digest. The frozen baseline comparison uses the native V1/V2 paths. The development evaluator's `candidate` arm exercises the already-implemented dependency-coverage setting; it is not a V7-04 substitution.

### Error Handling and Logging

Record evidence revision and safe source paths; use `unverified` or `drift` for unresolved entries. No runtime logs, request text, prompt contents, or user paths in the audit.

### Tests

Run the focused offline command in Verification. In `tests/retrieval_dependencies/test_dev_eval.py`, require `test_frozen_baseline_matches_live_suite_when_present` to pass without skipping, and record `test_candidate_arm_enables_dependency_coverage` (`imported_class_call_annotation`, ready on both arms, hits do not decrease and misses do not increase). For the negative controls, record `test_coverage_requires_full_interval_and_matching_digest` and `test_blocked_undelivered_fragments_score_zero_coverage`: partial or wrong-revision source cannot satisfy an anchor, and a blocked pack cannot claim coverage. Also run the existing V5 extraction and diagnostic checks.

### Acceptance Criteria

All five families have source-backed ownership and invalidation rows; any `missing` claim has a bounded counterexample. No runtime files change.

### Verification

`timeout 180s env -u DEEPSEEK_API_KEY PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider -m 'not network' tests/retrieval_dependencies/test_dev_eval.py tests/knowledge/test_extraction.py tests/verify/test_checks.py`

Expected: all required checks pass, including the non-skipped frozen baseline comparison. Record `INCOMPLETE` for an unavailable required check and `FAIL` for a failed one; leave Task 1 unchecked in either case. Do not install anything or treat the outcome as evidence of a missing capability.

## Task 2: Bound and count attributable demand

### Intent

Separate an observed expensive repeat from a repeated fixture, retry, or local deterministic action.

### Implementation Steps

1. Bind the dependency closeouts and any relied-on receipt or fixture bytes with `sha256sum`. For expressly approved retained V7-01 receipts, compare actual hashes of `freeze-v2.json` and `reconciliation.json` with the expected hashes in V7-01's `Audit Evidence Receipts`, Task 3; verify additional receipts against their recorded hashes before use. Bind actual test/fixture/oracle bytes separately: `benchmark.conditions.SOURCE_PATHS` does not cover tests. If receipts are absent, cite the committed closeout as reported historical evidence; if hashes mismatch, reject the affected receipts and report the discrepancy. V7-03's `Execution Evidence` is a verified skip with no candidate/run receipts. Do not search home directories, open raw logs or transcripts, dispatch a fixture workflow or live provider call, or add instrumentation.
2. For any already-captured, expressly approved real evidence, freeze the time window, scope, eligibility rule, operation identity/version, and source references before counting. Count each independently identified eligible **started** feature once, including unsuccessful terminal outcomes and in-flight starts. Track proven non-starts and unknown start separately from the denominator; unknown start or unknown quality prevents treating a partial cohort as a complete economic comparison. Within the started cohort, classify each feature as `present` (affirmative operation attribution), `absent` (affirmative coverage showing no occurrence), or `unknown` (missing or inconclusive attribution). The number present is the confirmed repeat count; for a complete, nonempty started cohort, report a rate interval from `present / started` to `(present + unknown) / started`. Do not infer occurrences from common tool names, stages, hashes, token counts or retries. Two independent real features with the operation present are a minimum for repeat demand, not evidence for how many eligible features will arrive over a future horizon.
3. Reconcile known physical sends to distinct recorded attempts for cost coverage; include failed attempts and retries once in total feature cost. Report unresolved attempts, missing usage, contradictory totals, or count mismatches as incomplete; the value `observed` in the dispatch field from `project_attempt_evidence` alone does not prove reconciliation. Retain observed subtotals as partial, never as complete cost. Record correctness coverage, invalidation events, and observed, bounded, or unavailable costs. Publish aggregates and public references only; the Phase 2 worksheet consumes this same started-feature denominator and the separately counted verified successes.

### Required Interfaces and Contracts

- Audit row: `operation and version | evidence class, revision and digest | known starts / non-starts / unknown starts | present / absent / unknown within starts | confirmed repeat count and rate bounds | verified successes / unknown quality | reconciled sends and distinct attempts | cost coverage | invalidators | disposition`. `NOT EVALUATED` is distinct from observed zero. No existing journal schema or classifier is modified.
- Cost evidence binds to the authoritative attempt journal/checkpoint or reviewed reconciled projection, with independent send counts where available. Unknowns can establish a documented NO-GO; they cannot enter a complete economic row as zero.

### Requirement Evidence

See the index evidence combinations. The V7-01 scripted results and V7-03 audit outputs are representative existing artifacts; any real cohort is a separate, optional input.

### Error Handling and Logging

Record aggregate counts and fixed reason codes `coverage`, `attribution`, `provenance`, or `no-cohort` for missing evidence. Never export prompts, source text, raw ledger IDs, or costs tied to a named user.

### Tests

Run the existing accounting/reporting tests, including `test_reported_contradiction_is_flagged_not_repaired` and `test_attributed_provider_retry_books_once_per_transport_attempt`. Walk the V7-01 `verify_then_repair` and `budget_exhaustion` controls: the former reports five scripted sends per variant, the latter proven zero sends with null native usage. Check that reuse of one feature's retry does not add an independent occurrence, an unknown attribution contributes only to the upper rate bound, and present evidence with a bad digest is rejected. A missing real cohort is `NOT EVALUATED`; do not treat either scripted cell as a real occurrence.

### Acceptance Criteria

Each family has a recurrence value with its denominator and evidence class, or `NOT EVALUATED` with a reason. No inference of real frequency from test data.

### Verification

`timeout 120s env -u DEEPSEEK_API_KEY PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider -m 'not network' tests/test_metrics_analytics.py tests/test_cli_stats.py`

Expected: required accounting checks pass and the audit distinguishes present, absent, and unknown opportunities, and retries. A failed or unavailable required check leaves Task 2 unchecked; a correctly recorded absence of optional real evidence does not.

## Phase Risks and Mitigations

- A current owner may overlap only partly: require a bounded residual and preserve the owner. A journal may show costs without attribution: mark the attribution unknown.
- Rollback: evidence inputs are read-only; with approval, remove only this phase's new audit content and clear its progress entries. No rollback of user data, cache, or state is needed.
- Estimated overhead (planning budget, no cost evidence): 3,000–5,000 agent tokens and 30–60 person-minutes; zero paid DeepSeek calls; local check time capped at 300 seconds across the two commands. Record actual audit effort if available as discovery cost.

## Phase Completion Checklist

- The audit contains the ownership and recurrence tables with verified evidence references.
- Required verification passes for each completed task; a failure or unavailable check leaves that task and its dependents unchecked.
- Only verified Tasks 1–2 are checked in `index.md`.
