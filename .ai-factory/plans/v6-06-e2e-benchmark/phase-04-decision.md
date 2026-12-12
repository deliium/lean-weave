# Phase 4: Apply cost, correctness and rollback gates

Plan: [index.md](index.md)

Tasks: 4

Depends on: Task 1, Task 2 and Task 3 dispositions, including blockers

## Objective

Make an internal-only engineering decision with complete denominators and explicit limits on what the receipts establish.

## Current-Code Evidence

| Path | Contract and owner |
|---|---|
| `src/lean_weave/benchmark/compare.py`, `benchmarks/validation/v2-08-workflow-thresholds.json` | `compare_runs` gates eligible native comparisons; reuse the expected failure behavior, not a format substitution for A–D. |
| `.ai-factory/plans/v6-01-stage-context-compiler/index.md`, `.ai-factory/plans/v6-03-session-lifecycle/index.md` | Prior whole-task 15% rules, with retention/cost claims refused where evidence was insufficient. Their locked thresholds and decisions stay in effect for those candidates. |
| `docs/v2-release-evidence.md`, `benchmarks/release_evidence.py`, `benchmarks/release_blind_{capture,score}.py` | Existing formal release authority is separate and unchanged. |

## Files to Change

| Path | Action |
|---|---|
| `.ai-factory/plans/v6-06-e2e-benchmark/index.md` | Record closeout, sanitized decision record, rollback and evidence digests. |
| `$EVIDENCE/decision.md` | External decision inputs and arithmetic matched to frozen cell IDs. No new score engine, threshold file or release artifact. |

## Task 4: Apply quality and total-cost gates

### Intent

Decide whether the value is demonstrated even after failed attempts and added machinery are accounted for.

### Implementation Steps

1. Validate coverage before calculating results. Derive `scheduled` from the freeze, `started` from the explicit cell flag, and `verified` only from stable-tree verification with all applicable gates. Show per arm and case these counts and each status count; show `verified / started` and `verified / scheduled` separately (`NA` for an empty denominator). Include all started work, even an invalid result, timed out process, or refusal before a send. List unstarted, unmatched and unavailable cells without assigning spend or success; retain any cost actually incurred before a trial stopped. Show proven sends, proven unsent reservations and unresolved dispatch counts separately. Unknown spend is explicitly unknown. Report requested vs effective modes and failure reasons.
2. Reconcile recurring costs per owner before comparing. Use disjoint money line items; report resource quantities/timers separately when a shared wall span overlaps.

   | Cost | Authoritative owner and accounting |
   |---|---|
   | Primary, subagent, auxiliary, transport and failed/fix/retry provider attempts | Client/native provider route and billing evidence. Charge unique attempts once, including failed work; native gateway journal for native sends, host receipts for direct sends, reconcile to provider bill. |
   | Orchestration/integration, process startup, transport overhead, operator interventions and teardown | External client for direct execution, existing session/service for native, operator for workflow handoffs. Price disjoint recurring local compute/operator work; record user wait separately. |
   | Indexing, cache warming/maintenance, duplicated agent and WL retrieval or read scans | V2 index/cache/retrieval/packer and external client's tool owner separately. Charge both if both occur. Classify per-cell work separately from fixed shared work; never allocate over successful cells only. |
   | Context replay/reconstruction, revision reproof and artifact upkeep | Native `FeatureSession`/context owner or the existing client/tool providing it. Distinguish V5 evidence extraction/reproof/observation maintenance where actually used; mark inactive costs zero only if non-use is proven. |
   | Test selection, deterministic checks, independent oracle, repeat verification | Selection owner plus check/verification operator. Every mandatory check runs regardless of selection; measure actual recurring check/selection time, including failing runs. Study-only oracle authoring is shown separately. |
   | Implementation and maintenance of optimization and integration | Operator records incremental implementation/migration and recurring maintenance labor/time, plus local compute or separately authorized provider costs actually incurred. Allocate across a frozen number of expected attempted tasks, with 1-task and half-horizon sensitivity; don't hide sunk or one-time candidate costs. |

3. Freeze shared cost pools (ID, owner, amount or measured quantity and valuation rate, maintenance period, applicable arms and allocation shares summing to one) and a positive workload horizon `H` in attempted tasks per arm. For each complete contrast with `N` preregistered cells per arm, allocate `N × (sum of that arm's allocated fixed USD shares) / H`. Use the same numerator inputs and the same `N` for `max(1, floor(H/2))` and `1` sensitivity horizons; do not reassign shares based on outcomes. Keep usage for context/indexing done per cell in that cell, never in both categories. For each horizon compute `full_cost_per_verified = (reconciled billed USD for all attempts + nonoverlapping per-cell non-provider USD + allocated fixed USD) / verified`. Include failed attempts. Report billed USD separately from explicitly valued observed labor/compute and modeled amortization. A frozen labor or compute rate applied to observed work can support the labeled economic calculation; estimated provider charges, unobserved quantities, missing material prices or zero successes leave the affected claim `NOT EVALUATED`. Use decimal arithmetic and round only for display. Report study-only prep/collection separately, plus raw token/coverage totals and all-started wall time (p50 and max, including failures). Report per-case and per-repeat comparisons where complete.
4. Apply the preregistered internal value rule on identical frozen case/repetition cells across the candidate and its proposed comparators. Use the cheapest eligible simpler arm at the base horizon for the primary comparison; at the half horizon require the reduction against the cheapest eligible simpler arm at that horizon too, from the same fixed comparator set and cells. No post-hoc intersection of favorable subsets. Require representative offline gates green, all mandatory verifier and applicable dependency/anchor gates passed on every claimed success, no unauthorized effects, unhandled uncertainty, policy violations or missing material coverage, and no candidate failure where its matched comparator passed. Require no lower verified fraction, at least one verified success in each case class, and complete coverage for the full claimed contrast. Require **at least 15% lower full cost per verified task** at base and half horizons and all-started median wall time at most **110%** of the base comparator. Report the one-task sensitivity without changing the rule. For C/D include their marginal delta from the preceding eligible arm and the direct comparison when supported; disclose missing contrasts. A zero-cost comparator cannot pass a percentage-improvement rule. Report sample size, versions, internal case selection, shared-operator bias, cache/environment limits and uncertainty; no population inference from two repeats.
5. Record two separate decisions: runtime retention/readiness (`NO-GO`, `ALREADY COVERED`, or `GO FOR SEPARATE OPT-IN PROPOSAL` only on the rule above) and benchmark cost evidence (`MEASURED`, `NOT EVALUATED`). A measured result without benefit is still NO-GO. Absence of evidence gives NO-GO for added machinery, not proof it cannot ever help. No product rollout in this plan. A revert/discard of future experiment wiring, if ever separately accepted, must restore the previous route without migrating state: V1 is the default; strict V2 retains refusals and only existing opt-in fallback mode can fall back. For active/uncertain work, inspect and use existing cancellation, never replay or reset budgets. Document any retained behavior via `/aif-docs`; audit-only closeout has no product documentation edit. Preserve formal release tooling.

### Required Interfaces and Contracts

The evidence record has freeze/candidate and receipt digests, count and coverage tables, cost items and arithmetic with frozen assumptions, verifier/dependency verdicts, exceptions and rollback. A control-test pass, real workflow benchmark, and independent release certification are three separate evidence claims. Only the second can establish paid cost; the third is out of scope. Do not export the external result tables as a new runtime storage format.

### Requirement Evidence

Original Request items 4–8 and “Verification and acceptance”; ADR-002/004/005, `tests/retrieval_dependencies/test_dev_eval.py`, and preserved formal release runbook. Check identical correctness gates before evaluating any economics.

### Error Handling and Logging

INFO: counts, eligible contrasts and dispositions; DEBUG: aggregate arithmetic operands, rates/horizon IDs and evidence digests; WARN: missing checks, cost, incomparable arms and failed thresholds. Do not log raw provider traces, confidential billing/session IDs, or held-aside inputs.

### Tests

```sh
timeout 120s env -u DEEPSEEK_API_KEY -u OPENAI_API_KEY PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider -o addopts= -q -m 'not network' --basetemp "$EVIDENCE/pytest-decision" tests/benchmarks/test_regressions.py tests/retrieval_dependencies/test_dev_eval.py tests/context/test_dependency_coverage.py tests/test_dependency_policy.py
```

Manually reconcile two arithmetic controls. (1) A has two verified runs at $1 each; B has one verified at $0.50 and one failed at $0.60 before overhead. B is $1.10 per verified vs $1.00 for A and loses correctness parity. Withhold the failed B cost and confirm `NOT EVALUATED`; verify no division at zero successes. (2) Both arms verify both cells; A pays $1 per cell and B $0.75 plus a $4 candidate-only fixed pool. At `H=10`, B is $1.15 per verified; at `H=5`, it is $1.55. Lower provider charges do not pass the total-cost gate. These are synthetic arithmetic controls. Verify the existing dependency gates remain intact.

### Acceptance Criteria

The decision is reproducible from the frozen input and complete or explicitly missing attempt/check data; no partial prompt result produces savings. An honest no-change or NO-GO closeout completes the plan even when no real arm qualified. Internal readiness requires all quality and dependency gates; if an applicable gate was unavailable, label readiness accordingly.

### Verification

Check dependency gate exit and receipts, absence of formal release or product diffs, and that the A–D denominators, costs, decision and rollback are all present. Do not check Task 4 for an unrecorded disposition.

## Phase Risks and Mitigations

- A favorable subset or optimistic amortization can conceal regression. Freeze the cohort and report both full and sensitivity denominators with missing-data policy enforced.
- Rollback: discard the proposed optimization or stop the benchmark-only opt-in, keep native runtime settings/authority and preserve only redacted receipts. Do not revert others' changes.
- Overhead budget: zero provider tokens and $0 for adjudication; two-minute offline test cap plus an estimated 1–2 operator hours. Separately report entered maintenance and labor costs used for the value gate.

## Phase Completion Checklist

- Decision, coverage, quality checks and rollback are bound to the freeze and receipts.
- Update the Task 4 checkbox only in `index.md`.
