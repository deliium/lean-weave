# Phase 4: Verify local usefulness and overhead

Plan: [index.md](index.md)  
Tasks: 4  
Depends on: Tasks 1–3; frozen Task 1 oracles and baseline.

## Objective

Separate correctness and regression checks from internal measured overhead and a small usability sample. Decide whether to retain the explicit renderer.

## Current-Code Evidence

`src/lean_weave/context/packing_tokens.py::ConservativeByteCounter.count_text/count_request` supplies versioned-by-source local accounting; `src/lean_weave/metrics/analytics.py::aggregate_usage` reports actual recorded usage and is not invoked or populated by this trial. `tests/retrieval_dependencies/test_dev_eval.py`, `tests/context/test_dependency_coverage.py`, and `tests/workflow/test_context_lifecycle.py` protect existing gates. `docs/v2-release-evidence.md` and `benchmarks/release_evidence.py` are formal-tooling references only.

## Files to Change

Extend `tests/knowledge/test_focus_docs.py` with a parameterized local measurement control (assert consistent arithmetic, labels, caps, and facts; do not assert wall-clock timing in CI). Complete the narrow `docs/knowledge-records.md` usage section only on GO. Record receipts, usability status, final GO/NO-GO under `## Execution Outcome` in the plan `index.md`. No generated report suite, production telemetry writes or changes to release tooling.

## Task 4: Gate the candidate on local evidence

### Intent

Demonstrate that the profile outputs keep all required facts without generic filler, fit the declared budgets, and improve practical access to evidence before keeping the operation.

### Implementation Steps

1. Run the bounded verification lane below. Match real cases, limits, checkout and tests to Phase 1. Independently check every retained required claim against the named source and test, including the distinction between a static observation, a reviewed behavioral sentence, and executed test evidence. Validate exact references, refusals, selective write/no-op behavior, and absence of prompt/client/cache integration.
2. For Task 1's two positive cases, first verify the compact baseline and candidate cover the same mandatory facts and references. Use `ConservativeByteCounter.count_text` and `count_request` with the identical frozen question/envelope; only the reference artifact changes. Record two candidate counts: required facts only (using the same renderer with no optional rows admitted, for the like-for-like comparison), and the normal complete view with optional rows and all formatting (for actual delivered overhead). Capture emitted/required IDs, omissions, text bytes, full-envelope units and signed deltas against the compact baseline. Require zero missing/unsupported mandatory facts, no generic filler and both complete views within profile caps. If a view is larger than the compact baseline, identify the measured overhead and what verified usability or refresh benefit justifies it; count it as overhead, never as a compression win. If no such benefit is demonstrated, record NO-GO. Check the remaining five profiles for cap and required-fact preservation and report their units without claiming matched improvement.
3. Measure end-to-end render and no-op check/sync locally: one warmup and ten measured runs for each positive profile on the exact frozen checkout, with mode and machine/environment notes and min/median/max in milliseconds. The synchronous call must finish within five seconds per case on the test host; an environment timeout or refusal cannot be recorded as a zero. Observe test runs separately from these measurements. No default-path resource claim beyond the tested no-call/no-import behavior.
4. Sample usability locally with one project maintainer and the frozen questions. For each positive case, use the human view for the rationale/example-location question and the LLM view as a reference sheet for the exact contract/failure question; require all four correct, with valid evidence pointers in at most two minutes each. Record outcomes and rough times only. This is a small human sample, not an evaluation of a model or statistically independent evidence.
5. Record functional verification, internal measurements and usability separately. Local readiness **GO** needs functional and measurement gates plus a passing sample. A missing sample is `NOT SAMPLED`: if functional/measurement gates pass, record `FUNCTIONALLY VERIFIED — NOT SAMPLED`, leave Task 4 open, withhold the documentation checkpoint and do not claim readiness. Incorrect facts, missed limits or a completed evaluation showing no practical benefit are audited NO-GO; withdraw only candidate edits, preserving histories and baseline V1/V2 behavior. No default activation is proposed even on GO.

### Required Interfaces and Contracts

Use the same pair API, CLI and measurement labels as Phases 1–3. Store only numeric receipts and references to the fixed cases, with tested source revision. Report `implementation verification`, `internal offline measurement / usability`, and `external release certification` as distinct lines; the latter is out of scope.

### Requirement Evidence

Original Request Verification and acceptance, Decision gate, and Ultra output requirement 8; Phase 1 frozen baseline and negative controls; ADR-002, ADR-004 and ADR-005 boundaries; V5-04 audited and closed retrieval NO-GO.

### Error Handling and Logging

Use the bounded safe status/metadata from prior phases; do not log fixture transcripts, generated documents or provider data. Missing timing/sample and invalid matched comparison are explicit outcomes. Never present a local estimate as usage, cost savings, or semantic attention allocation.

### Tests

`uv run --offline --no-sync pytest -q tests/knowledge/test_focus_docs.py tests/knowledge/test_contracts.py tests/knowledge/test_extraction.py tests/knowledge/test_retrieval_compat.py tests/context/test_packer.py tests/context/test_dependency_coverage.py tests/context/test_packing_tokens.py tests/retrieval_dependencies/test_dev_eval.py tests/workflow/test_context_lifecycle.py tests/cli/test_feature_context_e2e.py tests/integration/test_cli_parity.py tests/test_workflow_telemetry.py -m 'not network'`

Limit the manual measurement to the cases above. No provider, package install, paid usage, external evaluator or release-tool run. Rerun the existing regression lane without the candidate if withdrawing it.

### Acceptance Criteria

The exact local lane, snapshots, factual/reference audit, retention and no-filler review pass; matched estimates use equivalent evidence and human sample meets its threshold for readiness. A bounded audited NO-GO identifies the failed gate and the applicable existing alternative; skipped work is not delivered work. Missing sample evidence is a pending status, not a failed usability result.

### Verification

Check receipts include full-envelope counts with local labels, no independently certified or live-token claim, and exact revision and test commands. Review diff for unchanged V2 release files, ADRs, configs, clients, and default behavior; run `git diff --check` on the later implementation.

### Rollback and Cost

Withdraw only candidate-created implementation and tests/snapshots and the candidate guide section; preserve the plan's decision and any user edits. No migrations or default prompt overhead. Authorized provider calls: 0; spend: $0. Full-envelope and artifact overhead are measured here, with elapsed local cost reported separately.

## Phase Risks and Mitigations

- Comparing different envelopes or question inputs: freeze the baseline recipe and assert only the reference artifact field changes.
- Overinterpreting a tiny sample: publish exact sample size/method and limit conclusions to local use.

## Phase Completion Checklist

- Record measured and unavailable evidence distinctly, finish the docs checkpoint only on GO, and update Task 4 disposition.
