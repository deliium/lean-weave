# Phase 3: Decide whether to retain an adapter

Plan: [index.md](index.md)
Tasks: 3
Depends on: Phase 1 / Task 1 and Phase 2 / Task 2.

## Objective

Compare against the best direct workflow and resolve the plan with a dated GO, ALREADY COVERED, or NO-GO. The current execution scope is audit only.

## Current-Code Evidence

| Path | Symbol or section | Relevance |
|---|---|---|
| `.ai-factory/plans/v3-07-e2e-validation/index.md`, `docs/v3-readiness.md` | Matched readiness scope and `UNKNOWN` disposition | Existing V3 comparison uses native execution and explicitly limits real-client claims. |
| `.ai-factory/plans/v6-01-stage-context-compiler/index.md`, `.ai-factory/plans/v6-02-artifact-memory/index.md` | Whole-task gate, independent resume and no-store dispositions | No inherited savings claim, activation, or new memory/runtime. |
| `tests/integration/test_cli_parity.py`, `tests/workflow/test_context_lifecycle.py`, `tests/workflow/test_stage_context_packages.py`, `tests/retrieval_dependencies/test_dev_eval.py` | Native parity, context policy and developer closure checks | Guards for native and V2 behavior; developer checks are internal evidence. |
| `src/lean_weave/workflow/stats.py`, `src/lean_weave/metrics/jsonl.py` | Existing reporting and attempt journal | No adapter accounting or second meter. |

## Files to Change

| Path | Action | Responsibility |
|---|---|---|
| `$AUDIT_DIR/test_artifact_comparison.py`, `$AUDIT_DIR/comparison-recipe.json` | Create in scratch only for an eligible comparison | Matched local driver and frozen recipe; reuse Phase 1 and 2 samples and oracles. |
| `.ai-factory/plans/v6-04-ai-factory-adapter/index.md` | Record disposition and evidence | Internal documentation checkpoint on ownership, failure behavior, measured or unavailable observations and remaining prerequisites. |
| `src/lean_weave/adapters/ai_factory.py`, `tests/adapters/test_ai_factory.py`, `docs/ai-factory-artifacts.md` | Reserved paths, not authorized edits in this bundle | Only an owner-approved successor may introduce the optional pure reader, tests, and user documentation. No new CLI/config/dependency, mandatory plug-in, service DTO, governance or release change. |

## Task 3: Apply the value gate and close the audit

### Implementation Steps

1. Verify Task 1's scratch manifest and freeze `$AUDIT_DIR/comparison-recipe.json` before timing: record its manifest digest, named consumer, baseline and candidate commands, environment/reset procedure, oracles, scheduled run order and timing/cost definitions. Use the same trusted explicit path, full/ultra inputs, checkout, required checks and gate evidence availability. Baseline A is the cheapest eligible direct reading or native integration; candidate B adds only the bounded projection for the real consumer. Charge any needed existing V3 status calls equally. If no named consumer, no supported gate provenance where required, or no eligible pair exists, skip timing and close as NO-GO or ALREADY COVERED with the precise blocker.
2. Run three paired repetitions per fixture: `AB`, `BA`, `AB` for full; `BA`, `AB`, `BA` for ultra. Reset per-arm state identically before each run and record the declared cache/process setup. Measure monotonic wall time from the first artifact access through consumption of the result, including admission, reproof, parsing and gate interpretation; report parser time separately for the same parse/validation scope. Also record active operator time (zero for fully unattended work), manual handling steps, bytes read, dependencies, checks, sends and retries. Report all six observations per fixture. A missing or mismatched pair remains visible and invalidates the comparison; do not replace, discard, or average it away. Exercise one equivalent pair and deliberately mismatched gates/checks before using the driver for measurement.
3. Require all oracles and refusals to hold. The candidate must remove a reproduced manual handoff/failure mode without a new recurring step, or reduce median wall time at least 20% on both fixtures. Both routes require zero added sends/retries, dependencies or state and at most 20 ms incremental median parser time per fixture. Estimate one-time implementation plus maintenance over ten uses in engineer minutes before timing; compare that total to ten times the smaller of the two fixtures' measured median active-operator minutes saved per use. No invented saving for unattended work or unmeasured avoided failure. Unavailable or insufficient benefit fails the cost gate; thresholds are fixed before data collection.
4. Re-run the offline native regression lane below and compare results to the Phase 1/2 effect assertions. Record subcommands or surfaces exercised, test and fixture counts, base commit, version, normal and refusal cases, and ownership in the index. Authoritative request, progress and gate outputs remain AI Factory-owned; worktree, stage, approval, budgets, context, retries, telemetry and native verification remain Lean Weave-owned.
5. Record **ALREADY COVERED** if an eligible direct or native flow satisfies the identified need; **NO-GO** for no demonstrated need, unavailable authority/evidence, any correctness/authority failure, or inadequate measured value; **GO to request separate approval** only if a real consumer demonstrates the gap and the candidate passes all gates. Do not add runtime with this bundle. If approved later, reuse the Phase 2 input contract in the reserved isolated paths, include all requested fixture cases, and require a real invocation-bound native result before reporting a gate as native. Parsing may return advisory progress without such a gate; it never triggers a Lean Weave transition.

### Required Interfaces and Contracts

- Decision inputs: execution revision, frozen representative fixtures, named consumer/observable unmet need, per-arm effects/checks/outcomes, usage provenance and bounded cost observations. Output: one evidence-backed disposition and the reason; no state, approval, gate, dependency or launch action.
- Keep three evidence lanes: implementation verification of parsing/authority invariants; matched local engineering benchmark observations when eligible; external release certification (out of scope). Local estimates or scripted counters cannot establish actual provider token or spend savings. Existing formal V2 release tooling is not an input, blocker or edit target.

### Requirement Evidence

Original Request Single Ownership and Measurable Value, items 3/6/7 and Decision gate; ADR-002/004/005, V3 historical parity/readiness and V6-01 whole-task result. V6-02 recovery and V5 reproof are reuse baselines, not substitutes for AI Factory native gate provenance.

### Tests

Include the normal and refusal fixture lanes from earlier phases even when timing is skipped. The eligible comparison driver must reject mismatched task state, wrong-plan gates, fewer required checks, or any attributed additional send/retry. Native checks must preserve V1 fallback conditions, opt-in V2 and exact dependency/anchor assertions. Record absence or unreproducible setup instead of installing software.

### Error Handling and Logging

DEBUG arm/fixture IDs, filtered duration and counts; WARN fixed mismatched, missing or refused reason. Do not echo content or private identities. A regression, missing required comparison evidence, or threshold failure cannot be averaged away.

### Acceptance and Verification

- `timeout 120s env PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -o addopts='' -q -p no:cacheprovider --basetemp "$AUDIT_DIR/pytest-03" tests/integration/test_cli_parity.py tests/workflow/test_context_lifecycle.py tests/workflow/test_stage_context_packages.py tests/knowledge/test_projection.py tests/retrieval_dependencies/test_dev_eval.py tests/test_dependency_policy.py`. Use the preinstalled development environment; report blocked setup if unavailable.
- If eligible, run `timeout 60s env PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -o addopts='' -q -p no:cacheprovider --basetemp "$AUDIT_DIR/pytest-comparison" "$AUDIT_DIR/test_artifact_comparison.py"`. Require matching oracles and the frozen benefit/cost rule; otherwise no runtime recommendation.
- Verify the index's evidence, checklist, marker and links and compare final Git status to the preflight snapshot. An audit with a documented negative disposition passes when all required audit checks are evidenced; it is not proof of adapter implementation or product readiness.

## Phase Risks and Mitigations

- Selective timing or shorter prompt proxies: keep all comparable observations and time the consuming workflow, including parsing and verification overhead.
- Scope creep following a successful local test: a passing test permits a proposal, not runtime authorization.

## Rollback and Estimated Overhead

Discard only phase-created scratch outputs; retain the plan disposition and leave native artifacts alone. Any later approved stateless adapter would roll back by removing its opt-in caller and isolated files without state migration. Estimated 30–60 minutes for audit closeout plus 30–60 minutes if a matched lane is eligible; regression and measurement bounds above, zero paid calls and zero prompt tokens for this offline lane. Update only the index progress checkbox after verification.
