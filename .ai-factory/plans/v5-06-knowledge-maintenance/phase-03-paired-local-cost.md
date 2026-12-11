# Phase 3: Measure update cost separately from cache-hit correctness

Plan: [index.md](index.md)  
Tasks: 3  
Depends on: Phases 1–2 / Tasks 1–2 and their frozen inputs and correctness oracle

## Objective

Quantify what the existing incremental paths save relative to checked reanalysis and what they still do on a cache hit. Close the stage with a revision-bound disposition; the measurement does not turn unshipped consumers into prerequisites.

## Current-Code Evidence

| Path | Symbols and significance |
|---|---|
| `src/lean_weave/code_index/index.py`, `src/lean_weave/code_index/sqlite_store.py` | `CodeIndex._reconcile`, `SqliteIndexStore.write_generation`/`_replace_rows`: parse reuse can coexist with full admission/hash scan and full row replacement. |
| `src/lean_weave/repository_map/graph.py`, `src/lean_weave/context_cache/imports.py`, `src/lean_weave/context_cache/service.py` | `_resolve_imports_for`, `refresh_graph`, `ImportCache.resolve`: count actual resolver calls. `SqliteContextCache.lookup` returns a `CacheOutcome`; its observer also sees `publish`, so publication events must not count as lookup misses. |
| `src/lean_weave/knowledge/store.py`, `src/lean_weave/knowledge/extraction.py` | `KnowledgeStore._run` invokes `_checked_evidence` on warm and cold paths. A matching retained observation is not an extraction bypass. |
| `benchmarks/context_cache.py`, `benchmarks/knowledge_store.py`, `docs/knowledge-records.md` | Existing developer methodology and historical measurements. The context-cache harness's count-only incremental comparison is insufficient as an oracle. The V5-03 absolute limits remain operative for any future rollout proposal. |

## Files to Change

| Path | Action |
|---|---|
| `$AUDIT/measure_maintenance.py`, `$AUDIT/cost.json` | Create one local driver and exclusive-create receipt, external to the checkout. Reuse Phase 2 fixture construction and semantic comparator. |
| `.ai-factory/plans/v5-06-knowledge-maintenance/index.md` | Update Task 3 and `Execution Outcome` with separate correctness, benchmark and release dispositions. |

## Task 3: Compare incremental and full checked cost

### Intent

Separate elapsed/CPU, local I/O and algorithmic work from whether a cache hit returns current facts. Use equal output contracts for relative claims. Detect both a missed invalidation and a supposed optimization that just moves cost to a scan or write.

### Implementation Steps

1. Recheck Phase 1 inputs and Phase 2 fixture/comparator bindings. Freeze each stratum and its selected evidence before timing: real `render.py` import, a no-op, and the synthetic chain signature edit; for V2 only, repeat the edit with 50 generated importers and separately with 100 unrelated Python files. Generate scaled fixtures from the preregistered recipes and bind their preimage digests before timing. Use 2 untimed warm-ups and 20 adjacent measured pairs per eligible stratum, alternating arm order. Use one scratch root per pair and separate private cache bases for its arms. Both arms must observe identical post-mutation scope, file digests, policy, and request; check before and after the pair and mark drift `incomplete`. Exclude fixture staging and seed builds from timings. The 300-second driver cap is global; an uncompleted stratum cannot make a timing claim.
2. **Update lane:** seed the incremental index and old graph at the pinned preimage before applying the edit. Time `CodeIndex.update()` + checked `read_generation()` + `refresh_graph()`. Leave the full rebuild base empty and time `CodeIndex.build()` + checked `read_generation()` + `build_graph()` after the same edit. Record the Git hint cost separately (no use of it to skip current-source verification); include it in total cost if evaluating a future hint-driven candidate. Count scan admissions/bytes if directly instrumentable, parses, actual resolver invocations, rows and bytes written (distinguish database/journal bytes from logical rows), wall and process CPU. Use a separate counted replay if wrappers materially alter timing. No-op reuse and row rewrites after changed generations are distinct results.
3. **Hit lane:** seed the enabled V2 cache with the exact request on the preimage; the control has no cache object and preserves all non-cache policy, dependency coverage, scope, and request fields. Check Phase 2 expectations and output parity after the transition. Count `CacheOutcome.hit` and `result` (`hit`, `miss`, `invalidated`, `bypass`) per artifact kind with an audit-only wrapper of `SqliteContextCache.lookup` that preserves arguments, result, and exceptions. Do not combine lookup and publication observer events. An eligible warm hit case needs a positive observed hit; a matching recomputation is correctness evidence but `no_observed_hit` for hit measurement. Compare seeded V5-03 warm query (prior observation at identical bytes) and changed refresh (old row seeded before edit) separately to `extract_evidence` and exact selection. Label these elapsed deltas local component costs; retention and live extraction have different output contracts. An exact retained hit requires `verified`, `changed=False` and metadata matching current direct proof. Use `null` with reason for unavailable counters, never directory size as a substitute for logical writes.
4. Record the number of measured pairs, p50 and nearest-rank p95 (`sorted[ceil(.95*n)-1]`), work counters, missed invalidations, conservative misses and acceptable typed refusals by stratum. A timeout, missing arm, non-equivalent output, or mixed input binding is `incomplete` and cannot support a positive performance claim. Source and attachment content stay outside the receipt; full-envelope hashes and aggregate counters suffice. If reporting local envelope size, reuse `ConservativeByteCounter` and label it estimated units, separate from actual cost.
5. Disposition: **ALREADY COVERED / runtime NO-GO** where an existing checked path completes the caller’s action and acceptance passes. **NO-GO / no consumer** for omitted V5-04 and V5-05 outputs. **Gap to refine — correctness** for a reproducible failure, irrespective of performance measurements. **Gap to refine — performance** only for documented unmet caller latency with a full equivalent comparison. For a future optimization candidate, propose 0 missed invalidations, all parity/anchor gates, fewer parses/resolutions for the affected use case, and ≥20% lower p95 total update cost on that stratum with ≤5% p95 regression on controls on two fresh runs. Do not apply those speed thresholds to a correctness-only repair. A store rollout would additionally need fresh evidence for V5-03's 100/150 ms gates. This bundle ends at the decision.

### Required Interfaces and Contracts

Driver contract: `measure_maintenance.py --binding PATH --mutation PATH --output PATH`. Refuse unwitnessed input or an existing output; a performance verdict for a stratum requires complete equivalent pairs. `cost.json` records `binding_sha256`, `mutation_sha256`, `driver_sha256`, `strata`, `update_cost`, `hit_correctness`, `correctness_findings`, `disposition`, and `release_status: out_of_scope`. Each pair records arm timings and semantic equality or a typed failure. Keep diagnostic artifacts private and disposable; do not write to `StateStore`, the provider journal, production caches, or formal evidence tooling.

### Requirement Evidence

Original Request work 5 and acceptance; V2 proof and anchor semantics, V5-03 absolute rollout gate, and ADR-003 provider accounting boundary. A warm hit that still reproves can be correct even where it costs as much as, or more than, a direct extraction.

### Error Handling and Logging

Emit only lane/stratum, counts, stable outcome/reason and timing at DEBUG. Reuse Phase 2's network/provider tripwires (no pytest fixture is automatically loaded in the driver). If a validated correctness case fails, suppress performance claims for the affected arm, preserve the cited defect, and report unaffected complete strata independently. Missing or invalid proof controls are `incomplete`, not a defect or a pass. If the receipt cannot be written privately and exclusively, fail closed; do not report a measurement from partial output.

### Tests and Verification

```sh
timeout 120s .venv/bin/python -B -m pytest -p no:cacheprovider --basetemp "$AUDIT/pytest-phase03" \
  tests/context_cache/test_offline_e2e.py tests/code_index/test_offline_e2e.py \
  tests/integration/test_cli_parity.py tests/workflow/test_context_lifecycle.py \
  tests/test_dependency_policy.py
PYTHONPATH="$PWD/src" timeout 300s .venv/bin/python -B "$AUDIT/measure_maintenance.py" \
  --binding "$AUDIT/binding.json" --mutation "$AUDIT/mutation.json" --output "$AUDIT/cost.json"
```

Validate receipt cardinality, arm parity fields, and digest binding before quoting cost. Functional tests prove behavior and regressions; this paired run measures local benchmark evidence only. Neither represents provider spending, independent validation, or formal V2 release certification.

### Acceptance Criteria

Zero false-fresh hits, unchanged authority and full checked parity in comparable arms. The receipt shows update cost and correctness separately, marks N/A consumers and incomplete evidence explicitly, and supports a concrete stage disposition. A speed loss alone is not a correctness failure or grounds to add a new runtime.

## Rollback, Risk and Cost

Abandon only the private failed scratch output, retain its diagnostic record, and use a fresh `$AUDIT` for a new bound run. No schema, migrations or product rollback. Estimated execution-agent context: 4–6k tokens; provider calls/cost: 0 / $0; local caps: 120-second regression lane and 300-second benchmark.

## Phase Completion Checklist

- Validate matched measurement inputs and outcome cardinality.
- Record separate correctness and local benchmark results with the supported NO-GO or a bounded follow-up witness.
- Update Task 3 only after checking the stated completion criteria.
