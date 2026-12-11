# Phase 3: Check completion parity and account for task cost

Plan: [index.md](index.md)  
Tasks: 3  
Depends on: Phase 1 / Task 1's verified source environment for compatibility checks. Manual held-aside comparison also requires its frozen cohort and Phase 2 / Task 2's validated appendix treatment for those cases; unrelated measurement and installed lanes do not block it.

## Objective

Measure full-task offline workflow behavior and decide whether there is an eligible knowledge-on/off completion or token comparison.

## Current-Code Evidence

| Path | Symbols / sections | Why it matters |
|---|---|---|
| `src/lean_weave/app.py`, `src/lean_weave/workflow/orchestrator.py`, `src/lean_weave/workflow/context_lifecycle.py` | `create_orchestrator`, `MinimalWorkflowOrchestrator`, `WorkflowContextAdapter` | Existing state machine, V1 default, optional scoped V2 and narrow fallback. |
| `src/lean_weave/workflow/session.py`, `src/lean_weave/integration/service.py`, `tests/integration/test_cli_parity.py` | `FeatureSession`, `FeatureService`, matched CLI/service tests | Same workflow and approvals through both entry points. |
| `src/lean_weave/benchmark/{offline,runner,results}.py`, `docs/v3-readiness.md` | Scripted transport, packaged oracles, `run_offline_arm`, `project_attempt_evidence` | Tests integration and accounting. `task_tokens` covers task-attributed implement/retry only; feature totals cover the whole workflow. |
| `src/lean_weave/metrics/{models,jsonl,analytics}.py`, `src/lean_weave/workflow/stats.py` | `UsageCounters`, `AttemptSummary`, journal/analytics, `wl stats` projection | Existing accounting; reservations, estimates, provider counters, and unresolved attempts are different measures. |
| `tests/knowledge/test_retrieval_compat.py`, `src/lean_weave/config/models.py` | V5 workflow tripwire and context defaults | No shipped V5 knowledge-on workflow arm at the audited HEAD. |

## Files to Change

| Path | Action |
|---|---|
| `$E/workflow.json`, `$E/workflow-compare.json`, `$E/workflow-parity.xml`, `$E/completion-cost.json` | External compatibility, optional held-aside completion and accounting receipts. |
| `$E/accounting.py` | Scratch-only, exclusive-create driver that emits `$E/completion-cost.json` from the bound workflow, journal and held-aside receipts. |
| `$E/holdout/completion/` | Optional manual solver scratch artifacts and oracle exits, never packaged or used in development. |
| `index.md` | Update only Task 3 progress after verification. No product edits, new workflow, prompt hook, benchmark variant, provider, test transport or ledger. |

## Task 3: Replay compatibility and establish measurement eligibility

### Intent

Preserve the existing workflow and attribute cost to successful tasks without conflating V1/V2 variation with a V5 effect.

### Implementation Steps

1. Run the packaged V1 and `v2` (meaning `v2-with-v1-fallback`) matrix and existing V3 parity tests with the existing scripted provider. Test strict opt-in `v2` mode separately in the existing workflow lifecycle and parity tests. Verify that only no-complete-anchor implementation in the fallback mode can fall back to scoped V1, with no fallback for unrelated failure, denial, or strict V2. Check successful oracle+verify, expected repair/exhaustion/denial outcomes, authorized final paths, no unwanted origin/sibling effects, and no projected reads or client-side actions creating allowance. Review and failure tests keep their expected terminal states; do not count an expected failed workflow as a successful task. Use the pinned MCP parity tests for adapter compatibility and pre-patch source coverage only; no user IDE or client configuration is loaded.
2. At the audited HEAD the product knowledge-on arm is `UNAVAILABLE`: default and opt-in workflow paths do not invoke V5. V1/V2 compatibility is not a V5 treatment. For the manual held-aside lane, use pinned scratch fixtures, identical guides, fixed commands/instructions and the same time limit (at most 15 minutes per arm/task). Arm A uses the guides; B also receives the independently checked appendix from Task 2 for the same fixture snapshot. Record whether B actually received it; an unavailable/refused appendix stays in the cohort but cannot count as a tested positive treatment. Use distinct solvers per matched task when available; otherwise disclose same-operator carryover, counterbalance order, and report descriptive rather than causal results. Freeze patch and claimed facts before applying the private completion oracle. Require allowed diff, oracle pass and necessary dependencies/anchors for success; score abstention separately. Report per-case gains/regressions. Without eligible real completion attempts, mark the human comparison unavailable. This lane tests evidence-assisted human work, not store efficacy or model ability. An independently approved future V5 workflow arm would need a new audit with matched manifests and approved model evidence; this bundle neither creates nor invokes one.
3. Read the whole-feature `input_tokens`, `output_tokens`, and `total_tokens` from the existing benchmark journal aggregation (`aggregate_usage` / `wl stats` where the scratch journal is available); `ArmRow.task_tokens` is an implement/retry subtotal and is never the cost numerator. Reconcile attempts by `(feature, request, attempt)` against send counts and coverage, including planning, tool follow-ups, failed/sent attempts and workflow/provider retries. Track verification/tool work as local elapsed unless actual sends are evidenced. Separate reservation estimates, budget charges and unresolved attempts from measured totals. A feature with incomplete counters has a labeled known subtotal and missing coverage, not a complete total; cache hits and reasoning are subdivisions. Record `offline_scripted`, `estimate_only`, `provider_reported`, or `unavailable` for each usage field. Provider-reported totals for V5 are unavailable in this audit even when the scripted transport returns report-shaped counters. No credential, replay of live traffic, live provider call, pricing assumption or local-estimate savings claim.
4. Compute per-arm cost over the complete frozen cohort, retaining failures and timeouts: `per_success = (all attempted task costs + attributable maintenance share) / verified successful tasks`. Apply within a single unit, cohort and evidence class. Include direct lookups, prime/rebuild, invalidation/reproof, update, pruning and docs/fixture maintenance if attributable to that arm; if Task 2 already includes refresh in serving, do not charge it again as maintenance. Do not combine the store-query cohort with manual guide/appendix successes or scripted V1/V2 tokens. Give observed-horizon totals and sensitivity at 1, 5 and 20 attempts per maintenance cycle, declaring what is measured and what is a scenario. For every missing component record the reason and use subtotal/unknown explicitly; no inferred zero total. Denominator zero means unavailable. Report experiment-only tooling overhead separately. The offline run has $0 provider spend; real usage or cost per successful model task remains unavailable. Emit `$E/completion-cost.json` from `$E/accounting.py`; refuse an existing output and record the manifest/split digests, denominators, each cost component, what is measured versus scenario, and unavailable reasons.

### Required Interfaces and Contracts

- Reuse Product `FeatureService`/`FeatureSession`, `FeatureState` and `StateStore`; no alternate runner for feature execution. Use existing defaults, workflow and context budgets and strict approvals.
- Receipts include split/case and arm IDs, proven input/config digests, terminal result and successful-task bit, oracle and required-source outcomes, bounded attempts and retries, evidence class and usage presence, elapsed/cost components with units, horizon and denominator. No provider content, prompts, raw events, review tokens or user paths.

### Requirement Evidence

Original Request work items 1–4; ADR-002/003/004/005; `docs/v3-readiness.md` (matched parity, usage) and `tests/workflow/test_context_lifecycle.py`. V1/V2 controls can pass with actual V5 workflow effect unavailable.

### Error Handling and Logging

DEBUG: opaque case/arm IDs, event categories, sends/retry counts, elapsed, availability and evidence digests. INFO: overall compatibility outcome. Preserve valid failures and mark missing counters, candidate or completion oracles `UNAVAILABLE`; reject incompatible pairings and unexpected scope effects. Guard against double-counted retries, censored failures and budget charges presented as tokens.

### Tests

From clean source with prepared candidate-bound `$PY` and `$WL`, under Phase 1's offline boundary:

```sh
timeout 300s "$PY" -m pytest -p no:cacheprovider -m 'not network' \
  --basetemp="$E/parity-tmp" --junitxml="$E/workflow-parity.xml" \
  tests/integration/test_cli_parity.py tests/workflow/test_context_lifecycle.py \
  tests/workflow/test_context_expansion.py tests/cli/test_feature_context_e2e.py \
  tests/knowledge/test_retrieval_compat.py tests/test_metrics_analytics.py \
  tests/test_workflow_telemetry.py tests/benchmarks/test_workflow_matrix.py
timeout 300s "$PY" -m pytest -p no:cacheprovider -m 'not network' \
  --basetemp="$E/mcp-parity-tmp" \
  tests/adapters/mcp/test_parity.py::test_cli_matches_mcp_review_workflow \
  tests/adapters/mcp/test_parity.py::test_v2_required_source_coverage_is_two_of_two
timeout 900s "$WL" benchmark run --suite workflow --variant v1 --variant v2 \
  --repeats 3 --output "$E/workflow.json"
timeout 60s "$WL" benchmark compare "$E/workflow.json" "$E/workflow.json" \
  --axis strategy --baseline-variant v1 --candidate-variant v2 \
  --thresholds benchmarks/validation/v2-08-workflow-thresholds.json --json \
  > "$E/workflow-compare.json"
```

Keep each command exit and disposition. `run` can exit zero with incorrect rows; reconcile all 54 arms/27 pairs and apply the checked-in comparison correctness policy. Check enforced no-effect controls separately instead of treating an empty changed-path list as proof when Git evidence is missing. Retain any benchmark finding. Verify the accounting by hand on one full positive row with plan usage (it must not take its total from `task_tokens`) and one failed/incomplete row. Zero successes yields unavailable; failed attempt costs stay in the numerator.

### Acceptance Criteria

Required default/opt-in/fallback and authority assertions are green and scripted fixture rows are classified correctly. No held-aside completion regression can be hidden by scripted controls. Report evidenced completion, task usage and cost components at their actual evidence level; an absent eligible V5 arm yields no V5 workflow improvement or savings conclusion.

### Verification

Cross-check `workflow.json`, journal projections and oracle outcomes for one successful and one repair/failed fixture. Reconcile cost totals and maintenance assumptions; verify each V5 claim cites matched evidence or states its absence.

## Phase Risks and Mitigations

- Scripted usage can look provider-reported; origin is determined by the harness provenance, not the shape of the usage fields.
- Rollback: return to the normal V1 baseline or its existing opt-in V2 setting by dropping scratch settings/clients, and cease the separate V5 experiment. No product configuration change or user-state deletion.
- Estimated provider overhead: **0 live sends, 0 billed tokens, $0**. Log separately the finite scripted sends and local process time.

## Phase Completion Checklist

- Preserve tested compatibility, observed completion and token evidence as distinct rows.
- Update Task 3 once the required checks and conditional-lane disposition are reproducible.
