# Phase 2: Parity and break-even

Plan: [index.md](index.md)  
Tasks: 3  
Depends on: Phase 1 / verified Tasks 1 and 2; use V7-01 accounting and V7-03's no-admission closeout.

## Objective

Issue an auditable disposition. Reject a new deterministic substitution unless a bounded missing operation, equivalent correctness, recurring demand, and favorable total cost are all supported.

## Current-Code Evidence

| Path | Symbols or sections | Why it matters |
|---|---|---|
| `src/lean_weave/workflow/context_lifecycle.py`, `src/lean_weave/workflow/orchestrator.py` | Native context lifecycle and workflow stage ownership | The original execution and mandatory verification remain available. |
| `src/lean_weave/context/packing_session.py`, `src/lean_weave/knowledge/projection.py` | Revision-bound expansion; `require_current` | Reproof stays with the original owner; stale evidence must never gain authority. |
| `tests/benchmarks/test_results.py`, `tests/benchmarks/test_workflow_context.py` | Evidence comparison and `test_comparison_keeps_missing_usage_explicit` | Existing internal checks cover evidence projection and missing usage without running benchmark arms. |
| `.ai-factory/plans/v7-03-optimization-lab/index.md` | `Execution Evidence`, Tasks 2–3 | `verified_skip`, zero scheduled and zero matched. The metadata walkthrough supplies no executed candidate runs, paired results, or measured regression. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `.ai-factory/plans/v7-04-intelligence-compilation/index.md` | Update during later execution | Append parity limits, economics worksheet and disposition under `## Audit Evidence`; mark verified Task 3. |

## Task 3: Decide from parity and total cost

### Intent

Make the current NO-GO reproducible or identify the exact evidence that would justify a separately approved, one-rule pilot.

### Implementation Steps

1. Eliminate equivalent native operations (`REUSE EXISTING`) and candidates missing a bounded residual, real repeat demand, or independently reviewable correctness criteria. For the reuse example, consume the frozen `tests/retrieval_dependencies/dev_baseline.json` comparison and the `imported_class_call_annotation` plus coverage-refusal controls verified in Task 1. Require both arms to satisfy each mandatory anchor against the expected interval and source digest before comparing them to one another. This establishes covered behavior only, not equivalence to arbitrary model output or a financial win.
2. For any residual, describe a predeclared finite input contract and the authoritative expected output: result identity, provenance, required anchors/dependency closure, typed uncertainty/refusal, and mandatory downstream verification. Evaluate already-captured paired evidence only if original behavior and case inputs were frozen and the runs matched task, checkout, worktree/approval boundary, budgets, verification, tier and captured provider price basis. Compare only one rule at a time. Require exact parity for applicable invariants, including ordinary inputs, cache hit/miss, changed revision/config/analyzer, missing or ambiguous evidence, cap exhaustion, and unapproved actions; any mismatch, full-task quality loss, or unmeasured required comparison is NO-GO. A stale, unavailable, refused, or failed substitution must leave the established original path and verification in control; honor native refusal and fallback rules. This bundle authorizes using existing offline checks only: no candidate run, code or automatic activation. If a pilot is justified, put the exact owner path, single AST/cache rule, contract, test cases and bypass in an explicitly approved refinement before editing source.
3. Apply the V7-01 yield-adjusted model. Freeze the horizon `H` in eligible attempted features, the allocation of fixed cost and an approved common valuation before comparing. For each arm `i`, `F_i` is fixed cost (discovery, implementation, initial verification, horizon maintenance and invalidation); `v_i` is all recurring whole-task cost, including failed attempts, divided by eligible started features; `y_i` is verified successes divided by the same denominator. Include billed provider spend, local resources, human review/rework, reproof, retries, fallbacks and verification at their actual scope; never double-count maintenance, invalidation, timers or effects. At horizon `h`, compare `v_i/y_i + F_i/(h*y_i)` at base, half (floor, minimum one) and one attempted feature, using the same fixed pools. With positive yields, let `D` be a conservative lower bound on `v_original/y_original - v_replacement/y_replacement` and `G` a conservative upper bound on `F_replacement/y_replacement - F_original/y_original`. For `D > 0`, the first strict break-even count is `max(1, floor(G/D)+1)`; require the conservative eligible demand to meet it. Compare `h*D` to `G` before rounding and use exact amounts/counts. For `D <= 0`, there is no sustained recurring advantage; for missing or incomparable evidence, zero yield, or no approved common valuation, record `NOT EVALUATED`. Neither authorizes synthesis. Keep raw labor, resources, time, billed USD and usage separate; no prompt-size or synthetic-token savings.
4. Close this audit with `REUSE EXISTING` or `NO-GO` per family and one overall decision, including evidence pointers, limits, and fallback. Record required check outcomes and derive task status, the index status line, and the interpretation from the final evidence. A verified NO-GO can coexist with a real benchmark and break-even `NOT EVALUATED` when optional evidence is absent. If a required check fails or cannot run, record `FAIL` or `INCOMPLETE` respectively, retain runtime NO-GO, and leave the affected task and dependents unchecked. If unexpected complete evidence supports a pilot, record `eligible for refinement` and stop at the review boundary. A production GO would additionally need a measured pilot with unchanged verification, successful fallback and actual whole-task economics; it cannot be inferred from this plan or its checks.

### Required Interfaces and Contracts

- Worksheet columns: `operation | original/candidate evidence IDs | correctness coverage and gaps | eligible starts and verified successes per arm | fixed cost components | recurring cost bounds | horizon | eligible demand bound | break-even count | decision/reason`. Use the eligibility rule and started denominator from Task 2; unknown starts, unresolved quality, or incomplete costs preclude a measured break-even estimate. If the historical demand window cannot support a conservative bound for the chosen horizon, mark its demand `NOT EVALUATED` and decline the pilot. This worksheet introduces no runtime data shape.
- Baseline and comparison must share the same trusted admission, proofs, mandatory verification and fallback semantics. No assumptions about external interfaces beyond the inspected pinned/installed versions. This audit changes no public API, config, schema, release tool, or adapter.

### Requirement Evidence

See the original request's break-even, verification and decision gates and the index evidence combinations. V7-01's scripted ledger reconciles accounting. V7-03 verified a skip and supplies no measured contrast. The dependency fixtures are internal correctness controls and do not measure real demand or cost.

### Error Handling and Logging

Record stable reasons `covered`, `gap-unproven`, `parity-unproven`, `demand-unproven`, `economics-unproven`, or `break-even-not-met`. Include only safe evidence references, aggregate quantities and test status. Missing evidence fails closed without runtime changes, opportunistic capture, or weaker acceptance.

### Tests

Use the existing offline comparison and context tests below and record these manual controls without modifying the fixture bytes or invoking candidate code:

- Anchor: start with both arms satisfying an expected full interval and digest. Remove the same required interval from both hypothetical observations: pairwise equality remains true, but the absolute anchor gate and the overall comparison fail. A blocked arm has no delivered source evidence even if it emitted map metadata.
- Strict threshold: in synthetic common units, `y_original = y_replacement = 1`, `v_original = 4`, `v_replacement = 2`, `F_original = 0`, `F_replacement = 10`. Then `D = 2`, `G = 10`: demand 5 is equality, not savings; demand 6 clears the economics threshold alone.
- Yield loss: keep the recurring costs at 4 and 2 but set `y_original = 1`, `y_replacement = 1/4`; `D = -4`. The replacement's lower cost per attempt cannot justify it. Also verify zero yield and missing maintenance yield `NOT EVALUATED`, and that overlap or a failing parity control blocks a candidate despite favorable complete arithmetic.

### Acceptance Criteria

The audit either identifies a precisely bounded, measured opportunity for approved refinement or provides a reproducible NO-GO with exact failed/unmeasured gates. No claim of algorithmic equivalence beyond the tested input contract, real provider savings from scripted evidence, or external-release certification. The rollback is explicit.

### Verification

`timeout 180s env -u DEEPSEEK_API_KEY PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider -m 'not network' tests/benchmarks/test_results.py tests/benchmarks/test_workflow_context.py::test_comparison_keeps_missing_usage_explicit tests/workflow/test_context_lifecycle.py`

Expected: all required tests and manual controls pass. If any required check fails or is unavailable, record the result without ticking Task 3. Review `git status --short --untracked-files=all` against the starting state: only the named audit/progress file may be changed by this execution.

## Phase Risks and Mitigations

- Shorter prompts may shift cost to retries or maintenance: compare the entire task and require unchanged verification.
- The existing V5 observation store and V6 prototype can tempt unwarranted activation: use only checked existing interfaces and keep both their dispositions intact.
- Rollback: remove only this phase's audit additions with approval and clear its progress entry; all product paths continue unchanged. Any separately approved pilot must be off by default, bypassable before admission, and removable without migration or leftover alternate authority.
- Estimated overhead (planning budget, no cost evidence): 2,000–4,000 agent tokens, 20–45 person-minutes, and one local test invocation capped at 180 seconds; zero paid DeepSeek calls. Log actual human effort for the discovery/verification line items where available.

## Phase Completion Checklist

- The audit shows a defensible disposition with source and verification references and distinguishes unknowns from zero.
- Required verification and all worksheet cases are recorded.
- Only the verified Task 3 is checked in `index.md`.
