# Phase 2: Freeze whole-task accounting and quality rules

Plan: [index.md](index.md)  
Tasks: 2  
Depends on: Task 1.

## Objective

Define exactly when a whole-task number can be published and how unavailable observations propagate.

## Current-Code Evidence

| Path | Symbols / sections | Consequence |
|---|---|---|
| `src/lean_weave/benchmark/{models,runner}.py` | `ArmRow`, `run_matrix` | Existing scheduled cells and fixture verdicts. `tokens_per_verified_task` uses internal completed plan tasks, not accepted engineering scenarios. |
| `src/lean_weave/benchmark/conditions.py` | `scenario_definition`, `fixture_conditions`, `verifier_conditions`, `canonical_digest` | Reuse the schedule and pre-dispatch condition formats. `verifier_conditions()["digest"]` excludes oracle bytes: compare `checks[*].oracle_digest` separately via the full object. `source_tree_digest` includes names, not contents, of untracked files. |
| `src/lean_weave/benchmark/{results,compare,live}.py` | `project_attempt_evidence`, `compare_runs`, live pricing admission | Existing attempts, paired comparisons and conservative admission estimates are inputs or cross-checks. None is a complete bill or this denominator. |
| `../v6-06-e2e-benchmark/phase-04-decision.md`, `../v4-04-human-control/phase-02-accounting-and-backend-disposition.md` | Quality/cost and disjoint-category contracts | Reuse source priorities and nonoverlap; make null handling and confidence explicit. |

## Files to Change

No tracked code. Write `$EVIDENCE/freeze.json` and use the receipt layout below in Phase 3. Record the freeze digest in `index.md` when executing.

## Task 2: Freeze the denominator and receipt contract

### Intent

Count all in-scope work, including terminal failures and unsuccessful attempts, and count a verified engineering scenario only once.

### Implementation Steps

1. Before the timed collection, build `freeze.json` from the installed fixture and condition helpers without dispatch. In order, take `bug_fix`, `verify_then_repair`, `budget_exhaustion`, `insufficient_context`, each with `v1` then `v2` and repetition `1`. For each, use `load_manifest`, `workflow_variant` and `scenario_definition`; include `fixture_conditions(manifest, origin_head=manifest.expected_head)` and the full `verifier_conditions(manifest)` including per-check oracle hashes. Use existing `prepare_case` and `capture_arm_conditions` in separate scratch to freeze the normalized config/limits and write scope (no `FeatureSession.start`). Require nonempty verifier and oracle evidence for the two positive fixtures. Bind the source revision/tree digest and lock digest plus content hashes of any proposed untracked test files used for the audit. Capture executable source inputs immediately before and after the CLI collection; drift in bound values invalidates the batch. Encode the exact freeze file as UTF-8 and bind every receipt to SHA-256 of those bytes. Freeze the roles `scripted_success` (`bug_fix`, `verify_then_repair`) and `negative_control` (the other two); no real cohort is admitted. For any future admitted cohort, resume/restarted streams of a frozen cell contribute attempts to that same cell; genuine failed, refused or cancelled task runs stay in its numerator. Never promote or exclude cells based on observed cost.
2. Use one receipt per frozen key `(case_id, variant, repetition)`. Start is `started` with affirmative exposure evidence (an arm's normal returned row proves it entered the runner; `status=error` can still prove start when the runner recorded that arm error), `not_started` only with affirmative non-start evidence (for example, preflight refused the batch before launch), or `unknown` when rows are missing and exposure cannot be established. Missing rows after process failure are never implicit no-sends. Keep `scripted_fixture_pass` (correct terminal success, nonblocking verifier pass, oracle pass, frozen input match) separate from real verified success `S` (also requires all applicable scope, delivery and dependency gates and an oracle tied to the stable accepted tree). The installed runner does not emit a final-tree attestation; its configured V2 mode is not effective delivery. Expected-negative success and plan subtask counts increment neither count. Treat conclusive failure as non-success; unknown required evidence or interrupted work without a terminal quality result is `unknown_quality` for a started cell.
3. Per stratum report `scheduled = started + not_started + unknown_start` and, for the declared quality definition, `started = verified + known_non_success + unknown_quality`. Report observed `S/started` and `S/scheduled` when denominators exist, plus missing-evidence bounds `[S, S + unknown_quality + not_started + unknown_start] / scheduled`. This is an observed floor and a possible ceiling, not a statistical interval. Use analogous explicitly labeled fixture-pass counts/bounds for scripted controls. Publish a complete real ratio only with every frozen economic cell started, conclusively classified, and covered by dispatch and usage/billing evidence; table partial observations and known subtotals even when this fails.
4. For each settled, attributable physical send use consistent reported total or, if absent, derive it only from both reported input/output. Validate nonnegative integral counts, matching totals and reported subgroup bounds. Cache hits and reasoning are subsets; estimates and charges are separate. Reconcile the independent send count with distinct finalized attempts and no unresolved attempts for the scripted lane. An independently proven no-send contributes zero provider tokens; an absent journal or conflicting evidence does not. Leave unresolved local charge intact. `processed_tokens_per_verified = Σ tokens / S` includes full failed attempts from all started economic cells, and requires complete coverage and `S > 0`. Give scripted controls a separately labeled subtotal or fixture-pass ratio under the equivalent completeness rule.
5. Define `billed_usd_per_verified = Σ attributable billed USD / S` over the same complete cohort. Admission estimates, journal charges and hypothetical scripts are not authoritative bills. Require a scope/time/route-bound billing receipt reconciling each send or disjoint task-bound billing group, including failed/auxiliary sends and any separately attributable provider fees. Do not add group and member charges. Without it, dollars are `NOT EVALUATED`. Keep quoted valuation separate: under a frozen currency/model/route/effective period and rate unit, use Decimal `(uncached × uncached_rate + cached × cached_rate + output × output_rate) / rate_unit`. Missing cache split permits the input total only if the rates are identical; otherwise withhold. A miss counter or subtraction is valid only with proven partition semantics. Report billed, quoted, and synthetic USD separately; round only for display.

### Required Interfaces and Contracts

- Freeze and external receipts use `schema_version: 1` and `freeze_sha256` on every derived receipt. `cells.jsonl`: cell key, provenance (scripted, measured if separately admitted, or unavailable), start/terminal and quality status, requested/effective mode if observed, verifier/oracle/gate flags, attempt/send counts, known field counts, known subtotal and nullable complete token/billed/quoted values, and bounded reason codes. `attempts.jsonl`: cell key, within-cell attempt alias (distinct underlying canonical reservation lineage), stage, retry ordinal, outcome, dispatch evidence, nullable counters, and attribution/usage evidence flags. Timing and resources stay in Task 4's separate table. Store no raw IDs, bills, paths, prompts, transcripts or source. Validate keys before projecting and hash the sanitized inputs; do not use both journal and benchmark rows as separate attempt sources.
- Missing reasons: `not_started`, `start_unknown`, `freeze_mismatch`, `quality_unverified`, `dispatch_unknown`, `attempt_mismatch`, `usage_missing`, `usage_conflict`, `scope_unproven`, `price_missing`, `billing_unavailable`, `no_verified_success`. Absent or non-applicable optional metrics have explicit flags; absence of reasoning is not zero and does not block total tokens when independent total coverage is complete.

### Requirement Evidence

Original Request 2 and 4, ADR-003/004, V6-06 Phase 4 and V4-04 pricing controls. Complete terminal success, terminal failure with known usage, unresolved dispatch, no-send refusal, and absent verification are separate admitted receipt states. Duplicate canonical observations are idempotent upstream; duplicate or conflicting physical rows in the frozen projection fail reconciliation.

### Error Handling and Logging

Fail the affected calculation on mismatched coverage, duplication, policy mismatch or ambiguous billing scope. Preserve counts and reason codes even on failure. INFO: cohort counts; DEBUG: disjoint counter counts and evidence hashes; WARN: missing/mismatched scope or withheld ratios. No identifiers or content from bills or raw journal events.

### Tests

Use two hand-checks before collection: 1 success at 70 plus 1 failed cell at 56 yields 126 tokens/verified, not 70; unknown failed-cell tokens yields `null` with a known subtotal of 70. Four scheduled with two started (one verified and one unknown quality), one proven unstarted and one unknown start give observed `1/2`, scheduled `1/4`, bounds `[1/4, 4/4]`, and no complete ratio. Replacing the unknown quality with a conclusive failure lowers the upper bound to `3/4`. Phase 3 verifies cache/retry arithmetic and the returned evidence against the freeze. Cross-check existing comparability controls:

```sh
timeout 60s .venv/bin/python -B -m pytest -q -p no:cacheprovider -m 'not network' \
  tests/benchmarks/test_results.py tests/benchmarks/test_regressions.py
```

### Acceptance Criteria

Freeze is bound to source and verifier/oracle evidence before collection; ratios, output units, admission and all missing-data behaviors are reproducible. Report actual dollar evidence separately as `NOT EVALUATED` if unavailable, regardless of numerical synthetic controls.

### Verification

Recalculate both arithmetic samples and enforce exact cell-key uniqueness. Ensure journal totals, benchmark/CLI presentations, and cost dollars cannot be accidentally summed as independent sources. Freeze drift requires a new evidence set before any collection.

## Phase Risks and Mitigations

- Rollback: withdraw the freeze and any derived receipts together; no schema migration or product changes.
- Estimated overhead: 20–40 minutes of operator work, at most 60 seconds of regression tests, zero provider tokens and USD 0 provider spend.

## Phase Completion Checklist

- Coverage policy and hand-checks verified; record the freeze digest and update only Task 2 in `index.md`.
