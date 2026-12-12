# Phase 3: Collect matched evidence and reconcile attempts

Plan: [index.md](index.md)

Tasks: 3

Depends on: Task 1 and Task 2 dispositions

## Objective

Verify the measurement protocol on existing scripted fixtures; collect real results only for authorized, eligible matched arms.

## Current-Code Evidence

| Path | Contract and owner |
|---|---|
| `src/lean_weave/benchmark/{runner,offline,conditions,results}.py` | `run_offline_arm`, `run_matrix`, `ScriptedTransport`, `capture_arm_conditions`, `project_metrics`, `project_attempt_evidence`: fresh fixtures, rolled-up and per-attempt evidence. |
| `src/lean_weave/metrics/{jsonl,models,analytics}.py`, `workflow/stats.py` | `reporting_snapshot`, `normalize_usage`, `aggregate_usage`, `project_feature_stats`: existing journal and checkpoint are authoritative; no new ledger. |
| `tests/cli/test_feature_recovery_e2e.py`, `tests/benchmarks/test_workflow_matrix.py` | Independent process parity, uncertain-effect refusal, matched runtime scenarios and repair history. |
| `tests/workflow/test_stage_context_packages.py`, `tests/retrieval_dependencies/test_dev_eval.py` | Six unwired package profiles, strict anchor/dependency checks, no proof of an enabled C arm. |

## Files to Change

| Path | Action |
|---|---|
| `$EVIDENCE/native-controls.json`, `$EVIDENCE/native-stdout.json`, `$EVIDENCE/native-stderr.log`, `$EVIDENCE/cells.tsv`, `$EVIDENCE/attempts.tsv`, `$EVIDENCE/cost-items.tsv` | Private artifacts for this run only. `native-controls.json` is the unmodified installed benchmark output. The tables use the contracts below. No product files or new ledger. |
| `.ai-factory/plans/v6-06-e2e-benchmark/index.md` | Record evidence digests, gate results and limitations. |

## Task 3: Collect and reconcile workflow evidence

### Intent

Join independent verification, actual attempts and recurring costs without counting retries, subagents or overlapping token buckets twice.

### Implementation Steps

1. Run the offline commands below first. Match all eight `spec.schedule` entries to rows by `(case_id, variant, repetition)`; require `evidence_source=offline_scripted`, `correct`, `oracle_ok` and no duplicate, missing or extra row. On repair rows also inspect `evidence.closed_attempts` for blocking verification before retry and passing verification after retry. The installed `v2` variant requests `v2-with-v1-fallback`; report effective behavior only where the context evidence identifies it, and keep unknowns explicit. Strict V2 repair refusal from the separate independent-process test remains a pre-verification refusal even if fallback repair passes. Label repair, crash and cost findings by evidence class; scripted usage is fixture data. Run the package prototype only through existing tests. None of these are A–D.
2. Instantiate one row per frozen schedule entry, including unavailable entries. Before any arm-specific work, check the exact freeze against the separately recorded authorization, cell scope, limit, validity/withdrawal status, remaining aggregate budget, current preflight evidence and initial digests. If any gate fails before start, keep the cell unstarted. Otherwise mark it started when its first arm-specific operation begins (including context preparation before client launch). Use only the inspected existing client interface, approved disposable snapshot and containment. Keep the request intact. For B, apply Phase 1's delivery proof before use at start, continuation and repair; on revision drift prove a refresh or refuse. Retain every visible check/repair result. Before private final scoring, settle or stop the client and identify one stable resulting tree including uncommitted changes. Run every frozen blocking check and oracle in evaluator isolation against that tree, bind each receipt to its check/argv digest, timestamps, exit/outcome and exact source digest, and compare source/protected-input digests before and after. A drifting tree or unresolved writer cannot verify. No agent retry or oracle feedback after final scoring begins. Agent reports, UI events, exit status, `checks_observed` and final checkpoint alone cannot prove verification.
3. Keep one row per underlying attempt or reservation, not one per observed message. Use a stable cell-scoped ID for the authoritative attempt and join corroborating source events only when identity is proven. Classify `dispatch` independently of `outcome`: `observed` is a proven send and counts once, `no_send` an independently proven unsent reservation, and `unknown` unresolved dispatch. Do not derive individual dispatch proof solely from the native aggregate projection or terminal journal status. Retain cancelled, failed and outstanding records; never assign unknown dispatch zero usage or silently count it as an observed send. Include auxiliary/title, compaction, retry and subagent calls. When trustworthy enumeration or correlation is missing, mark coverage partial/unavailable. For a unique additive stage partition, label the activity `plan`, `implement`, `continue`, `verify`, `fix`, `retry` or `unattributed`: `fix` is diagnosis/repair preparation, `retry` is repeated implementation after a failed check. If one native retry call covers both, book it to `retry` and record the fix flag only; gateway retries inherit the parent stage and add a transport ordinal. Do not estimate per-stage allocation when an agent fuses stages.
4. Record the non-overlapping quantities: provider total already includes input plus output; cached input is a subset of input, reasoning a subset of output when the pinned provider specifies that relation. Report subagent/auxiliary and retry totals as tagged subsets, never as a surcharge on an already-counted attempt. Tokenizer estimates, budget charge/reservations, tool IO and cache hits inside Lean Weave are separate from billed provider usage. Reconcile billed cache buckets against the pinned provider/tariff/invoice before computing monetary results; a price model without reconciliation is an estimate. Unreconciled, missing or truncated billable attempts do not become zero. If provider billing is complete but stage/subagent telemetry is incomplete, report that breakdown as incomplete and withhold GO under Phase 4. If needed, a scoped provider invoice allocation with no trustworthy per-attempt join remains descriptive, not eligible.
5. Keep elapsed whole-task time (start through final checks/teardown, including failure and continuation delays) separate from overlapping timings. Record repeated reads as counts of subsequent admitted requests for the same `(relative path digest, source revision, span)` per tool owner; only deduplicate correlated duplicate telemetry for the same event. Where no span fidelity exists, report path-level counts separately. Capture local retrieval/cache counters, indexing work, duplicated tool access, artifact reconstruction/reproof, test selection and oracle/check time under the owner list in Phase 4. Use null/unknown for unobservable quantities.

### Required Interfaces and Contracts

Use UTF-8 TSV with headers and `NA` for unknown or inapplicable values; disambiguate with a `coverage`/`reason` column. Paths remain external; exports use stable nonsecret IDs and digests.

- `cells.tsv`: `freeze,cell,client,case,rep,arm,effective,started,status,reason,start,end,initial_digest,final_digest,checks_receipt,coverage`. `started` is independent of outcome; e.g., prelaunch setup can end as `invalid` with `started=true`, while preflight mismatch is `not_started` with `started=false`. Unavailable cells never start; a started cell with a missing end time remains in the denominator with incomplete timing. The receipt includes per-check results, dependency and anchor adjudication, recovery and stop evidence.
- `attempts.tsv`: `cell,route,attempt,parent,stage,kind,fix_related,transport_ordinal,dispatch,outcome,input,output,total,cached_input,reasoning,reserved_tokens,billed_usd,coverage,source_digest`. Reserved tokens are not measured usage. A `no_send` row may have proven zero usage but no invented settlement; reconcile any billed amount independently. Preserve the existing native dispatch/status semantics in the raw control and do not convert absent optional counters through `TokenUsage`'s zero-default compatibility view. `kind` marks primary, subagent or auxiliary; absence of a parent is not proof there were no subagents.
- `cost-items.tsv`: `cell_or_arm,owner,item,unit,value,scope,allocation,valuation,coverage,source_digest`. `scope` is `per_cell`, `shared_fixed`, or `study_only`; `valuation` distinguishes reconciled monetary cost from a rate applied to observed resource use. Provider amounts are joined by attempt ID; do not also enter them as local overhead. No new durable state.

### Requirement Evidence

Original Request items 3–7; ADR-003/004, `docs/benchmarks.md` telemetry definitions, V3 and V6 dependency records. Scenarios: known success, verified after repair, strict context refusal, interrupted/uncertain effect, absent counters and non-additive subsets. Unsupported C/D remain separate rows with no simulated usage.

### Error Handling and Logging

INFO: aggregate reconciled sends, verdicts and coverage per cell; DEBUG: attempt ordinals, safe statuses, timers and receipt digests; WARN: duplicates with conflicting data, missing usage, unexpected dispatch, cap or effect uncertainty, mismatches/late observations. Stop affected lanes before further dispatch; retain attributable incurred cost and unknown cost explicitly. Never copy transcripts, reasoning content, raw prompts, credentials or external session IDs to committed artifacts.

### Tests

Use existing pinned `.venv`, a fresh evidence directory, no keys, no optional host flags, and no `--live`:

```sh
timeout 90s env -u DEEPSEEK_API_KEY -u OPENAI_API_KEY PYTHONDONTWRITEBYTECODE=1 TMPDIR="$EVIDENCE" .venv/bin/wl benchmark run --suite workflow --case multi_file_feature --case verify_then_repair --variant v1 --variant v2 --repeats 2 --output "$EVIDENCE/native-controls.json" > "$EVIDENCE/native-stdout.json" 2> "$EVIDENCE/native-stderr.log"
timeout 150s env -u DEEPSEEK_API_KEY -u OPENAI_API_KEY -u LW_OPENCODE_SMOKE -u LW_OPENCODE_INTERACTIVE PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider -o addopts= -q -m 'not network' --basetemp "$EVIDENCE/pytest-collection" tests/benchmarks/test_workflow_matrix.py tests/benchmarks/test_results.py tests/benchmarks/test_workflow_context.py tests/cli/test_feature_recovery_e2e.py tests/workflow/test_stage_context_packages.py tests/providers/test_deepseek_retries.py
```

Reconcile a scripted five-send receipt (40 input, 30 output, 70 total) once. Dry-check one known-unsent reservation, one unresolved reservation, one startup/packing refusal after start, and one duplicate observation of a settled send with cached and reasoning subsets. The unsent reservation is not a send, the unresolved cost stays unknown, the refusal counts as started, and the duplicate does not increase totals. Inspect the intentional strict refusal and crash outcomes; an unexpected outcome blocks the dependency gate.

### Acceptance Criteria

Every scheduled cell has an explicit status, every observed attempt counts once, verifier evidence binds to resulting bytes, and scripted/local/live evidence is kept separate. Failure or missing evidence produces a typed refusal, partial result or `NOT EVALUATED` rather than silently excluding spend or awarding success.

### Verification

Reconcile the offline output and focused test exit plus all expected rows, actual external-oracle verdicts, counts, coverage and receipt digests. If live is not authorized or a required prerequisite is unavailable, explicitly record zero live dispatch and no cost observation.

## Phase Risks and Mitigations

- A timeout can leave outstanding effects. Preserve reservations and receipt identifiers, stop the study lane and inspect; no new start or resubmission while state is uncertain.
- Rollback: stop only confirmed benchmark-owned work, retain an external partial receipt, leave uncertain work for inspection, and return to unchanged manual/native V1 or opted-in V2 controls. No auto-cleanup of a live checkout.
- Overhead budget: offline controls/test timeouts total four minutes, zero real provider tokens and $0. Real optional work is bounded by Phase 2's approved numeric caps; its token and USD estimate is unknown until that freeze. Measure both recurring materialization/reconstruction and one-time evidence capture separately.

## Phase Completion Checklist

- Offline assertions and every authorized or unavailable cell are recorded with provenance.
- Update the Task 3 checkbox only in `index.md`.
