# Phase 3: Measure scripted baselines and audit OMP/Herdr eligibility

- Plan: [index.md](index.md)
- Tasks: 3
- Depends on: Phases 1–2 / Tasks 1–2 for the wheel, offline prerequisites and matched V3 receipts. If the installed core is blocked, source diagnostics may be retained separately but may not fill the installed comparison row.

## Objective

Measure matched native toy-repository runs with unchanged fixtures and metrics, and determine whether there is an eligible real OMP arm. Keep correctness and efficiency separate.

## Current-Code Evidence

| Path | Symbols / sections | Use |
|---|---|---|
| `src/lean_weave/cli/commands/benchmark.py`, `src/lean_weave/benchmark/{fixtures,offline,runner,models,results}.py` | `benchmark_run`, `materialize`, `ScriptedTransport`, `run_matrix`, `run_offline_arm`, `ArmRow`, `project_attempt_evidence`, `project_request_components` | Existing CLI, strict fixtures, real native implementation and scripted transport, attempt and context projections. |
| `src/lean_weave/benchmark/{offline,runner,conditions}.py`, `src/lean_weave/workflow/{stats,context_lifecycle}.py` | `success_script`, `_repair_script`, `_changed_paths`, `release_binding`, `project_feature_stats` | Scripted read exposure, Git status limitations and existing context projections; install evidence is independent. |
| `tests/retrieval_dependencies/test_dev_eval.py`, `tests/benchmarks/test_workflow_context.py`, `tests/cli/test_feature_context_e2e.py`, `tests/adapters/mcp/test_parity.py` | Current dependency/anchor gates, before-patch source attribution | Development context evidence; existing historical holdout labels do not qualify as fresh holdout. |
| [V4-02 pin](../v4-02-omp-backend-adapter/phase-01-pinned-rpc-evidence.md), [V4-05 pin](../v4-05-herdr-runtime-adapter/phase-01-installed-surface.md), [V4-08 disposition](../v4-08-acp-agent/phase-02-stage-disposition.md) | OMP idle/RPC, Herdr read-only observation, inconclusive composed MCP discovery | None is a task-execution arm. |

## Files to Change

| Path | Action |
|---|---|
| Bundle `index.md` | Update Task 3 after native measurement and explicit vendor disposition. |
| `$E/workflow.json`, `$E/workflow-compare.json`, `$E/workflow-report.md`, `$E/vendor-smoke.json`, `$E/coverage.xml` | Create evidence outside the checkout. No production/test-harness changes in the repository. |

## Task 3: Measure paired toy baselines and classify vendor lanes

### Intent

Provide a reproducible development baseline and a meaningful no-go outcome where a verified OMP comparison is unavailable.

### Implementation Steps

1. Freeze the nine packaged workflow development cases, three repetitions, and the existing `v1` and `v2` variants (`v2-with-v1-fallback`), for 54 arms / 27 pairs. Record the manifest/oracle/edit-recipe digests, initial fixture HEAD verified by `materialize`, tree fingerprint, readable/writable paths, exact task request identity, expected outcome/criteria, effective nonsecret config/budget/check fingerprints and arm order. Use fresh origins and scratch caches. Require matching fixture and intended comparability conditions via `benchmark compare`. Execute from neutral scratch with the exact installed core wheel and scripted transport. Attach Phase 1's candidate and Phase 2's wheel/RECORD/import binding to the report. Preserve `benchmark/conditions.py`'s emitted revision and installation label as observations; neither establishes source SHA or installation identity for this run. No historical retrieval holdout is repurposed.
2. Reduce the existing matrix and V3 parity rows using the metric contract below. At minimum explicitly explain: `multi_file_feature` requires `src/config.py` and `src/app.py` and `assert_multi_file`; `verify_then_repair` requires `src/marker.py`, a bounded repair and `assert_marker`; `insufficient_context` must refuse the denied `private/needed.py` dependency without write/scope expansion; `budget_exhaustion` must stop before any send or edit. Preserve prior V1 coverage limitations as comparison points, not tolerances for new regressions. Pure V2 and dependency coverage evidence comes separately from the existing tests when applicable, not from changing what matrix variant labels mean.
3. Validate positive effect paths against each fixture's committed `edits/*.json` file set and manifest write scope. Require the exact nonempty edit paths, oracle pass and successful verification. `runner._changed_paths()` falls back to `[]` on Git status failure: for negative arms, an empty path list alone cannot substantiate no writes. Take no-write/cross-worktree evidence from the independent Phase 2 isolation checks and the fixture-specific Phase 1 recovery checks (`test_context_insufficient_plan_rejection_no_widen`, `test_budget_exhaustion_before_dispatch_and_across_resume`) plus the Phase 2 budget-denial receipt. Mark any unsupported per-row effect assertion `UNKNOWN`; do not label the benchmark row as independently proving no writes. `success_script` and `_repair_script` emit patches but no `read_range` or `read_symbol` calls; record `NO READ-TOOL EXPOSURE` for that schedule and leave comparative repeated tool reads `NOT EVALUATED`. Report measured repeated context fragments/bytes separately when available.
4. Optional existing-install smoke: if binaries are present and the isolated boundary can run them, compare SHA-256 to the exact V4-02/05 receipts and run one cleared-environment `timeout 8s "$OMP" --version` and `timeout 5s "$HERDR" --version` in a private scratch cwd. No installer, user/session socket access, server launch, agent turn, provider or user-configuration access. Record absence, mismatch, timeout and version separately. A match proves existing executable availability only; Herdr exact-build license/source suitability for product adoption remains unverified. Do not extrapolate to active stop, tool integration or agent parity.
5. **Current OMP paired task disposition: `NO-GO / NOT EVALUATED`.** No verified deterministic OMP task harness exists at HEAD; OMP-to-WL discovery/calls and managed mediation remain unverified. Do not substitute an idle probe, SDK test, mocked vendor binary, or native V1/V2 pair for OMP. Reopen standalone offline pairing only with separate approved scope and a demonstrated pinned real-binary harness that uses a credential-free deterministic local script with enforced no egress, no bypassing the fake route, bounded permissions/process tree and no user state. In that scope, materialize identical `multi_file_feature` and `verify_then_repair` fixture trees per native/OMP arm; freeze the same request, available source/grants, repair/applicable checks and oracles, two repetitions in opposite order, fresh workspaces, one attempt per arm and no post-result replacement. Report a comparable contract only if both paths can actually expose it; bound execution before launch or keep the present NO-GO. Do not reopen managed OMP runtime in this stage.

### Required Interfaces and Contracts

| Measure | Required source and interpretation |
|---|---|
| Missing dependencies | For the V3 parity-covered profiles, use the full task/path requirements from `tests/adapters/mcp/test_parity.py::COVERAGE_SPECS` and the manifest task plan as denominator: `multi_file_feature` requires two paths and `verify_then_repair` one. The receipt's `source_coverage.expected` is profile-specific behavior, not a requirement denominator. Compare the attributed `observed` pairs to that full set at or before the first applicable patch. First-send coverage is reportable only when a receipt preserves the required path/task correlation at that send; otherwise mark unavailable. Do not extrapolate to other cases or carry historical observations forward as current. Distinguish denied, unresolved and not observed. The development dependency gate is independent. |
| Edit success | Count positive scheduled scenarios with terminal success, oracle pass, passing verification and exact intended effect paths; report scheduled positives, successes and fail/unknown counts. Report expected negatives by exact refusal behavior, with separate effect evidence as above. |
| Retries/sends | Workflow repairs from checkpoints, transport attempt retries from the journal and independent scripted send observations; separate settled, failed, unresolved and pre-send refusal. |
| Cost and cached tokens | Report offline incremental provider spend as zero because no live sends occur; real cost per successful task is **NOT EVALUATED**. Report synthetic cached-token counts and coverage when present, distinguishing provider cache subsets from local file-index/context-cache hits. Missing is unavailable. |
| Context overhead | Report stage-local pack estimates, request components where attributed, repeated fragment/byte projections and measured MCP setup vs operation bytes from V3 parity. Keep the no-exposure repeated tool-read disposition separate. Show wall, workflow, oracle and collection times separately where available. Synthetic counters and local estimates cannot substantiate real savings. |

### Requirement Evidence

Original Request items 2, 4 and 5; ADR-002/003/004; `docs/benchmarks.md` paired schedules/usage; V3-07 source attribution; V4-02/05/08 limit vendor claims. Kept strictly separate from formal V2 release tooling.

### Error Handling and Logging

Keep each committed schedule row, even after timeout or failure; stop on identity or authority drift. Log arm labels, digests, safe counters, denominators, durations and fixed reason categories. Never print raw tool payloads, transcripts, credentials, host session values or aggregate incomplete usage as complete.

### Tests

```sh
timeout 900 "$CORE/wl" benchmark run --suite workflow --variant v1 --variant v2 \
  --repeats 3 --output "$E/workflow.json"
timeout 60 "$CORE/wl" benchmark compare "$E/workflow.json" "$E/workflow.json" \
  --axis strategy --baseline-variant v1 --candidate-variant v2 \
  --thresholds "$E/source/benchmarks/validation/v2-08-workflow-thresholds.json" \
  --json > "$E/workflow-compare.json"
timeout 60 "$CORE/wl" benchmark report "$E/workflow.json" > "$E/workflow-report.md"
```

Require all paired rows and zero failures/incorrect or incomplete pairs; `benchmark run` exit alone does not establish correctness. Bound the following source lane to 300 seconds:

```sh
timeout 300 "$PY_EXTRA" -m pytest -p no:cacheprovider -q -ra -m 'not network' \
  --basetemp="$E/coverage-tmp" --junitxml="$E/coverage.xml" \
  tests/retrieval_dependencies tests/benchmarks/test_workflow_context.py \
  tests/cli/test_feature_context_e2e.py \
  tests/workflow/test_context_lifecycle.py::test_v2_fallback_uses_v1_builder_for_no_complete_anchor
```

### Acceptance Criteria

Every native pair is accounted for, current context gates pass unchanged, unknown metrics have reasons/denominators, and the optional OMP row is explicitly decided with its prerequisites. Never report a paired efficiency result from a native-only run.

### Verification

Review schedule/row uniqueness and compare output against candidate digests and exact source evidence. Reject subset cherry-picking and candidate drift. Verify that the OMP/Herdr receipts state the maximum capability actually observed.

## Phase Risks and Mitigations

- Scripted fixtures primarily prove plumbing and deterministic effects; report them as `DEV / OFFLINE SCRIPTED` only.
- Rollback: stop using the validation candidate and continue through the existing V3/native path; no runtime, default, dependency or persisted state migration exists.
- Estimated provider overhead: **0 live sends, 0 billed tokens, $0**. Any receipt estimates or local time are reported independently.

## Phase Completion Checklist

- Native results, read-exposure disposition, context coverage and optional dispositions have bounded receipts.
- Update Task 3 only with the required native evidence and an explicit eligible/ineligible OMP finding; no fabricated OMP success.
