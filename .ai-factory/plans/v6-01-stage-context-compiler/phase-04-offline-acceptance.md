# Phase 4: Offline acceptance and consumer parity

Plan: [index.md](index.md)
Tasks: 4
Depends on: Tasks 1–3, Task 1's frozen comparator and decision rule, and the retained V4-02 managed-execution disposition.

## Objective

Measure all six profiles offline, verify one compiled payload at the native/future adapter boundary, and decide whether the benefit of the runtime candidate justifies its whole-task and maintenance cost.

## Current-Code Evidence

| Path | Symbols / evidence | Why it matters |
|---|---|---|
| `src/lean_weave/context/packing_tokens.py`, `src/lean_weave/workflow/stats.py`, `src/lean_weave/metrics/analytics.py` | `measure`, `TokenMeasurement`, existing usage projections | Separate measured request size, reserved output and journal/provider usage. The default counter is conservative, no verified DeepSeek tokenizer ships. |
| `src/lean_weave/benchmark/runner.py`, `src/lean_weave/benchmark/results.py` | `run_offline_arm`, `project_metrics`, `project_attempt_evidence` | Existing native workflow runner, fixture oracles, journal projections and explicit check-history availability. Reuse for paired whole-task runs; the final verification projection alone does not count earlier check batches. |
| `tests/benchmarks/test_workflow_context.py`, `tests/retrieval_dependencies/test_dev_eval.py`, `tests/integration/test_cli_parity.py` | Existing paired context cases, dependency-development gates and public parity | Regression protection; retain existing corpora, gates and comparison labels. |
| `src/lean_weave/integration/service.py`, `src/lean_weave/adapters/mcp/tools.py`, `docs/v4-execution-contracts.md` | `FeatureService`, bounded MCP operation table, V4 contract and reopening criteria | No authorized source/prompt export to V3 clients and no OMP execution or delivery adapter at HEAD. |
| `.ai-factory/plans/v4-02-omp-backend-adapter/phase-01-pinned-rpc-evidence.md`, `.ai-factory/plans/v4-08-acp-agent/phase-01-capability-evidence.md` | Pinned OMP 19.4.9 receipt; observed RPC/ACP surface and incomplete interoperability evidence | Historical pin only. No inference of installed APIs or authority; no runtime vendor trial within this plan. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `tests/workflow/test_stage_context_packages.py` | Modify | Six-stage measurements and in-process consumer parity/failure cases. |
| `tests/benchmarks/test_workflow_context.py` | Extend for the candidate | Use the existing offline harness for the paired whole-task lane; keep observation test-local and existing thresholds unchanged. |
| `docs/context-packing.md` | Update via `/aif-docs` checkpoint if runtime lands | Describe trusted entry points, explicit activation, failure/rollback, measurement semantics and conditional consumer parity. |
| `index.md` in this bundle | Update | Record candidate-bound offline measurements/disposition and unavailable lanes. |

## Task 4: Verify offline parity and record the internal disposition

### Intent

Verify the artifact contract without shipping or simulating a managed OMP backend as if one existed. Make token and readiness claims commensurate with evidence.

### Implementation Steps

1. Capture the actual first PLAN, IMPLEMENT and FIX submissions with the existing offline provider harness; correlate send ordinal with stage/task attempt. Have a second in-process read-only consumer inspect the same handle produced by that native attempt, through the live handoff check. Compare its canonical messages, normalized wire fingerprint and per-requirement/source witnesses against the actual send; require the expected path+span and criterion body in the same send, not just manifest fields resembling an oracle. Assert one compile, no instructions appended, and no second ranking/analysis/ledger entry through the consumer. Exercise the comparator with a corrupt message, unchanged messages but a tampered tool schema/output cap, a correct span at a wrong path and a later-round send presented as the first. Exercise handoff refusal for stale source and unauthorized sibling/scope. The second consumer has no tool, provider, routing or filesystem authority.
2. Record the adapter outcome in the index. **Managed OMP remains NO-GO**; an OMP client of the current `FeatureService` is not an OMP stage-package execution consumer, and V3 public projections must not export prompt/source. No OMP code, command, dependency, type or field is introduced. A later separately approved adapter must inspect and bind the exact installed artifact/API before specifying a mapping, prove exclusive tool/provider mediation, hard-budget/active-stop/effect reconciliation and preserve the public service boundary. If that gate ever passes, its trusted in-process host hands off the same checked canonical payload (same hashes, no extra instructions); if it needs a second retrieval, changed/additional instructions, unbounded export, or authority the host cannot prove, record NO-GO. Do not call an executable or install one to satisfy this plan.
3. On the frozen offline six-profile fixtures run at most two compiles per positive input per arm, plus focused adverse cases. Each candidate row must include case ID, measured input/section counts, estimator ID, reserved output, selected/required evidence counts, expected/present mandatory requirements, manifest match, and local elapsed time. Report an adjacent baseline raw size only when actually captured; a delta requires equal mandatory inputs, approved read/emit universe, fixture revision, envelope, closure policy, and counter. Label differing arms `NON-COMPARABLE` (including an intentionally added criterion), or `UNAVAILABLE` when uncaptured; do not compute a savings delta from them. VERIFY's native baseline has **zero provider sends**, not a zero-size prompt; IMPROVE/CONTINUE have no native package baseline. A V1 bundle estimate is not a wire measurement. Do not modify packaged benchmark fixtures, release commands or thresholds.
4. Run the frozen whole-task comparison through the existing offline runner/provider harness. Measure from feature start through terminal disposition, including all check batches, verification-triggered FIX, re-verification and result adjudication. Record fixture-oracle and mandatory-check outcomes, elapsed time and local compilation/reproof overhead, sends and retry attempts, context/tool/replay input estimates, output and reasoning observations or explicit coverage gaps, and reservations separately from settled usage. Suppress neither failures nor attempts; do not double-count workflow rounds and transport attempts or treat reservations, estimates or scripted counters as paid usage. Capture check history through the existing harness or a test-local observation of the existing check runner; if incomplete, mark it unavailable. Report touched production seams and added interfaces, flags and regression/support obligations against Task 1's frozen cost bounds. Preserve run order, repetitions and decision rule. Keep the baseline's observed contract failure as an outcome where applicable; do not create it by changing requirements, scopes, scripts or check policy.
5. Record counts/results in the index against clean candidate `HEAD`/tree or an explicitly identified worktree diff, with exact commands, Python version, cap/model/counter and fixtures. Internal GO requires six measured, reproducible candidate packages, zero required criteria/anchor/closure omissions, zero accepted stale/authority negatives, no default or service regression, and sizes within existing caps. Runtime retention also requires the frozen whole-task rule to pass against the cheapest eligible alternative. A missing correctness lane, missing candidate measurement, unavailable/non-comparable whole-task evidence, or failed value/cost bound blocks retention. An unavailable profile-size baseline or unverified real OMP client still blocks its corresponding comparison/integration claim. Report only the demonstrated local benefit; no inference about model quality, paid usage or total monetary savings from scripted responses. If a smaller change wins, record reuse; otherwise record **NO-GO** and withdraw candidate wiring. Preserve V5-07's independent dispositions. Use `/aif-docs` for the scoped completion documentation checkpoint only if runtime is retained.

### Required Interfaces and Contracts

- Test consumer receives the exact in-process checked representation from `require_current_stage_package`, not original specs or raw transcripts. No new public MCP/ACP or V4 extension API, tool or package transport.
- Plan verification checks implementation fidelity and local fixture correctness. Fixture counts and canonical reproduction are **internal engineering evidence**. A genuine benchmark result requires a separately executed, traceable run on fixed candidates with comparable arms; paid-token/cost claims require actual provider usage and are unavailable here. External release evaluation/certification is outside scope; leave formal V2 tooling unchanged.

### Requirement Evidence

- Original Request item 5 and Verification/Acceptance; ADR-005; V3-06/07 authority/parity evidence; V4-02/Omp and V5-07 dispositions. Compare the actual current native payload to the consumer view, not two independent recompiles or a mock RPC handshake.

### Error Handling and Logging

- No new runtime logging. Capture integer sizes, hashes of the fixed fixtures, revision identities and fixed status codes only; no message bodies or private paths. Distinguish unavailable measures from zero, and scripted usage from provider usage.

### Tests

- `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider tests/workflow/test_stage_context_packages.py tests/benchmarks/test_workflow_context.py tests/retrieval_dependencies/test_dev_eval.py tests/context_cache/test_dependency_coverage.py tests/knowledge/test_retrieval_compat.py tests/integration tests/test_dependency_policy.py`
- Use the fixture command with `-s -k measured_profiles` to capture the six stage rows from a single explicit test; that test must make stable correctness/cap assertions but no timing assertions. Reuse installed dependencies; a missing optional SDK/binary remains blocked evidence rather than an installation or paid call.
- Run the focused paired whole-task test in `tests/benchmarks/test_workflow_context.py` with the repetition/order protocol frozen by Task 1. Keep timing decisions in the recorded comparison using the frozen rule, separate from deterministic pytest assertions about workflow outcomes and checks.

### Acceptance Criteria

- Required offline gates pass against the recorded candidate; actual first dispatch matches the compiler where enabled; all six candidate sizes are measured, with baseline comparability stated separately. Retention requires verified normal and repair runs that meet the frozen benefit and cost bounds with mandatory verification intact. OMP status is truthful: shared receiver contract tested in process; real OMP delivery unverified and managed execution NO-GO.

### Verification

- Run the regression, six-profile measurement and paired whole-task lanes on the bound candidate. Check all authority/negative results and apply the frozen whole-task rule before selecting internal GO.

## Phase Risks and Mitigations

- Smaller local counts can hide missing evidence; fail on omissions before interpreting any size delta. A status/read-only MCP test cannot validate stage-package transfer.
- Rollback: retain opt-in off and the audited outcome; remove only optional new compiler wiring/tests/docs if the runtime candidate is withdrawn. No separately shipped OMP integration, persisted artifacts, or release-tool changes to undo.
- Estimated overhead: up to two positive compiles per profile per measured arm, plus Task 1's bounded whole-task runs; $0 provider spend. Report measured counts and elapsed time against the predeclared local cost bounds.

## Phase Completion Checklist

Record all lane outcomes and documentation checkpoint status, then update Task 4 in the index.
