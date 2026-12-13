# Phase 4: Measure local overhead and evaluate break-even

Plan: [index.md](index.md)  
Tasks: 4  
Depends on: Tasks 1–3; use their recorded blockers if the real comparison is unavailable.

## Objective

Separate measured local resource overhead from billed USD and determine whether there is enough evidence to estimate optimization break-even.

## Current-Code Evidence

| Path | Symbols / sections | Consequence |
|---|---|---|
| `src/lean_weave/benchmark/runner.py`, `workflow/context_metrics.py` | `duration_ms`, `workflow_wall_ms`, `oracle_ms`, `collection_ms`, context observations | Reuse observations with their scopes. Nested spans are not additive; context/transport counters do not establish process resources. |
| `benchmarks/{context_cache,knowledge_overhead,knowledge_store}.py` | Existing local component probes | Component maintenance and reproof measurements may explain overhead. They are not inputs to a whole-task total without compatible scope and allocation. |
| `../v6-06-e2e-benchmark/phase-04-decision.md`, `docs/benchmarks.md` | Frozen pools/horizon and separate comparison protocol | Preserve prior gates and evidence classes while adding the break-even equation for explicit future candidates. |

## Files to Change

No tracked code or product docs. Write `$EVIDENCE/local-costs.jsonl` and `$EVIDENCE/disposition.json`, and attach the evidence digest and disposition to `index.md`. At the documentation checkpoint, record this as audit/test-only with the durable plan contract; route any documentation edit for retained product behavior through `/aif-docs`, if separately approved.

## Task 4: Evaluate measured overhead and disposition

### Intent

Make all material fixed and recurring work visible. Reject unsupported savings claims while providing a reproducible calculation when the evidence exists.

### Implementation Steps

1. Read Task 3's `cli-resources.json` and row timings; the measurement boundary is the single bounded CLI invocation, including scripted collection, outside the pre-run freeze. Record all-started arm wall p50/max, observed timing count and started count separately; if any started cell lacks timing, label the aggregate partial. `workflow_wall_ms` includes runner setup; `oracle_ms` is the separately timed oracle batch; `collection_ms` is a residual, not an independent timer; arm duration ends before scratch teardown. Batch elapsed includes teardown and CLI overhead. Reaped-child CPU and child peak RSS are batch-level observations, not per-arm CPU/RSS or simultaneous tree peak; keep incomplete invocation observations labeled included-through-exit and never derive missing cell resources from them. Retained sanitized receipt bytes are final evidence storage, not peak temporary or SQLite footprint. Use the operator's active and waiting observations started in Phase 1; allocate only measured disjoint activities. Do not derive operator time from elapsed workflow time or rerun collection to replace an adverse observation.
2. Inventory fixed implementation/setup/migration and shared upkeep, and recurring provider bills, CPU/memory/storage, duplicate indexing/retrieval, knowledge reproof, context rebuild, tool/verification retries and operator interventions by owner. A recurring cost incurred per cell stays in that cell; study-only effort is a separate row. When an operation is proven inactive, mark `not_applicable` (or zero for a positively observed quantity); otherwise use `null`. Record measurement scope, repetitions, cache/host conditions and unit per row. Never add nested timers or multiple views of shared work. Keep raw wall, CPU, memory, storage and labor beside provider USD. Without an agreed valuation model, report separate resource deltas and no blended USD. The observed offline audit overhead is not the fixed cost of an unbuilt optimization.
3. For an eligible future measured contrast only, freeze the base horizon `H` in attempted cells per arm and the allocation of each fixed pool before analysis. `F_i` is the arm's share of those same measured fixed pools, held constant at base, half (floor, minimum one), and one-task horizons. Any volume-dependent recurring cost belongs in recurring inputs, and a material change invalidates the constant-unit sensitivity model. Let `v_i` be recurring cost per attempted cell (all costs including failures divided by started cells in a complete matched cohort), and `y_i` verified successes per attempted cell. At horizon `h`, `cost/verified_i = v_i/y_i + F_i/(h*y_i)`. All cost operands share one unit and scope. For `D = v_base/y_base − v_candidate/y_candidate > 0` and `G = F_candidate/y_candidate − F_base/y_base`, first no-loss horizon is `max(1, ceil(G/D))` and first strict-savings horizon is `max(1, floor(G/D) + 1)`; state whether equality actually occurs for a positive integer horizon. Use exact comparisons of `h*D` and `G` before display rounding (or cross-multiply the original counts and amounts to avoid division rounding near an integer boundary). For `D <= 0`, report no sustained recurring-cost advantage; disclose any horizon-specific fixed-cost benefit separately. Positive yield, like-for-like quality and complete measured inputs are prerequisites. Use seconds only for like-for-like disjoint time costs; never combine unlike units without the approved model. Preserve V6-06's stricter gates for its own contrasts; break-even is not approval.
4. Close with three explicit dispositions. **Plan-execution verification:** whether deterministic checks and receipt arithmetic passed. **Real economic benchmark:** `MEASURED` only for a separately authorized matched cohort with complete evidence, otherwise `NOT EVALUATED` including break-even. **External release certification:** out of scope; leave formal V2 tools and holdouts untouched. If existing projections and this audit are sufficient, mark runtime `ALREADY COVERED` for native telemetry and `NO-GO` for added machinery. Even a measurement gap is not reason to add an adapter/ledger; any later capability proposal must identify its owner, evidence of benefit, bounded interface and explicit approval.

### Required Interfaces and Contracts

`local-costs.jsonl` fields: `scope`, `owner`, `class` (fixed, recurring, study-only), `unit`, nullable quantity, `boundary`, `sample_count`, `source_digest`, `availability`, nullable valuation with approved rate/horizon ID. `disposition.json`: freeze/artifact hashes, counts, applicable gates, evidence classes, separate provider/resource tables, nullable break-even with reason, and runtime decision. No new product API, schedule execution or persistent runtime store. Model arithmetic uses Decimal from exact input strings.

### Requirement Evidence

Original Request 3, 5 and decision gate; V6-06 Phase 4 and V5 component evidence. Distinguish fixed vs recurring, directly observed vs partial and resource-only vs priced rows. Every failed run stays in recurring scope.

### Error Handling and Logging

Withhold break-even for missing valuation, incomplete cohort, incomparable host/cache conditions, nonpositive yield or missing measured material costs. INFO: aggregate units, quality and verdict; DEBUG: sanitized arithmetic operands and digest-bound assumptions; WARN: unobserved inputs and unmet gates. Never export personal operator identifiers, raw tool content or credentials.

### Tests

Manually execute deterministic Decimal controls in the installed Python: equal yields of `1`, baseline recurring `1.00`, candidate `0.75`, candidate incremental fixed `4.00` → first no-loss `16` (equality), first strict savings `17`; half of `H=16` gives candidate `1.25` per success with the same fixed pool. With incremental fixed `4.10`, both thresholds are `17` and there is no integer equality. If candidate yield is `0.5` and baseline yield `1`, `D=-0.50`, no sustained advantage. With zero yield, withheld failed-attempt cost or incompatible units, return no number. Verify that incomplete CLI process observations and known-start-but-missing cell timings do not become complete resource aggregates. Keep the full native proof gates from Task 3 green and run:

```sh
timeout 60s .venv/bin/python -B -m pytest -q -p no:cacheprovider -m 'not network' \
  tests/benchmarks/test_regressions.py tests/retrieval_dependencies/test_dev_eval.py \
  tests/test_dependency_policy.py
```

### Acceptance Criteria

Measured fixed and recurring local inputs are exposed at their actual scope; absent measurements are explicit. The break-even calculation is reproducible where supported and remains `NOT EVALUATED` for the unavailable real optimization cohort. Separate all three evidence dispositions and record the audit-only docs checkpoint.

### Verification

Check sample counts, measurement scopes, all-started and failure inclusion, and all arithmetic controls. Review the tracked diff for formal release, governance, runtime and user-config changes; none are authorized by this plan. No comparison is inferred from a smaller prompt, a passing test or a faster isolated component.

## Phase Risks and Mitigations

- Rollback: discard the derived evidence and withdraw the disposition; no runtime switch or state migration. For the test-only changes use Task 3's rollback.
- Estimated overhead: 25–50 operator minutes, tests capped at 60 seconds, one already bounded scripted invocation for local observation; zero live provider tokens and USD 0 provider spend.

## Phase Completion Checklist

- Validate the local scopes and decision, record the evidence digests, and update only Task 4 in `index.md`.
