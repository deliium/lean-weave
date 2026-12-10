# Phase 3: Close the architecture gate

Plan: [index.md](index.md)  
Tasks: 3  
Depends on: Phases 1–2 / Tasks 1–2

## Objective

Preserve an evidence-backed stage disposition, compatibility results, and a falsifiable reopening bar. No runtime option is approved in this plan.

## Current-Code Evidence

| Path | Evidence and compatibility contract |
|---|---|
| `src/lean_weave/config/models.py`, `src/lean_weave/app.py`, `src/lean_weave/workflow/context_lifecycle.py` | Existing context-mode selector; V1 default, V2 opt-in, existing bounded V1 fallback only. No new selector or alternate provider loop. |
| `src/lean_weave/{code_index,repository_map,context_cache}/`, `src/lean_weave/context/{retriever,packer,packing_source,packing_gateway,dependency_coverage}.py` | Reuse checked facts and context delivery; preserve revision/digest validation, dependency closure and positive direct evidence for anchors. A map entry, wrong content, or source arriving after the first patch is not delivery proof. |
| `src/lean_weave/metrics/{analytics,jsonl}.py`, `src/lean_weave/cli/commands/stats.py`, `src/lean_weave/integration/service.py` | `wl stats` uses the existing attempt journal; service usage projection is checkpoint-observed or unavailable. Never add these totals together or equate scripted usage with live spend. |
| `docs/v3-readiness.md`, `docs/v2-release-evidence.md`, `benchmarks/release_evidence.py` | V3 evidence is historical and scoped; no real Air UI verification. Keep V2 formal release tooling and scoring workflows unchanged. |

## Files to Change

Preserve the stage report in this file and its final disposition/status and checkbox in `index.md`. Documentation checkpoint is this plan-owned report; if using `/aif-docs`, scope review to the report and require approval for any edits outside the bundle. No previous plan, roadmap, ADR, test, product doc or package changes in this evaluation.

## Task 3: Record the architecture disposition and reopening gates

### Implementation Steps

1. Confirm Phase 1's observed native outcomes and Phase 2's evidence grades. For each receipt, record revision, lane or probe, matching inputs and coverage, and whether reused, replayed or unverified. Record verdicts per candidate with the behavior proved, the behavior unavailable, and a concrete condition to reopen.
2. Record **ALREADY COVERED** for headless execution under a live caller with trusted grants, scoped review and recovery, and independent callers with isolated worktrees; default to the minimal driver. Record **NO-GO** for a native worker on current requirements, LangGraph, managed OMP/Herdr and ACP. If new evidence justifies revisiting an option, preserve the finding and route to separately approved scope before any code, governance or dependency change.
3. Before closing, require an owner-approved follow-up for any missing invariant. Record the narrowest native reproduction first: input checkpoint/route or scripted stimulus, failure window, actual/expected result and affected path, then the offline matrix below. A bug fix in native state/recovery does not imply a scheduler or graph.
4. Store the resulting stage verdict and decision evidence in this phase and update only the linked bundle status and ledger. `V4 — Architecture Gate` is a plan-local label; do not use closeout to mark the broader roadmap milestone complete.

### Decision and Reopening Criteria

| Option | Current disposition and falsifiable gate |
|---|---|
| Native worker | **NO-GO.** Herdr is not needed for headless `wl` or synchronous Python service under an existing caller. A worker class of solution is relevant only if the owner requires acknowledged work to begin or safely continue after every caller/process has exited, with no manual resubmission/resume and a named maximum delay after the host is available. Prove the failure twice at the same checkpoint/admission boundary in native execution, compare explicit resume and external local supervision using the same native entry points, and show why those do not meet the requirement. Before approving a worker design, require restart/claim/idempotency tests, no duplicate sends or writes, native authority, offline workload results at the agreed bound, and an operational rollback preserving all routes and checkpoints. A worker cannot resolve uncertain external effects or replace an absent human. |
| LangGraph | **NO-GO / out of scope for runtime.** Only reopen if a named branching/HITL workload fails under the minimal driver and a small native extension cannot satisfy the acceptance criteria. Compare native extension against the historical spike's scope and reconciliation burden; propose one ADR-002 amendment or successor via the existing `v3-01` Phase 1 decision record only after demonstrated insufficiency, with controls, cost and rollback. No ADR is warranted on this evidence and this plan never implements LangGraph. |
| OMP/Herdr | **NO-GO** for managed execution; prior ordered dispositions stand. Manual supervision is already covered. Reopening requires a named unmet need, exact-build open-source provenance, stable process/feature correlation, proven active stop and descendant handling, and forced native authority for all effects and attempts. Availability, restore metadata or idle abort does not pass. |
| ACP | **NO-GO.** Need an owner-named client operation existing CLI/Python/MCP cannot provide, verified installed or pinned version and complementary client/agent roles, and a bounded offline stdio handshake plus end-to-end `FeatureService` parity for scoped access, denied authority, human review, idempotency, disconnect/cancel and bounds. Require a separate activated plan under ADR-005, optional SDK/maintained version surface with install and upgrade cost, and no queue or second engine. OMP's agent/server handshake is insufficient. |

### Offline Verification and Acceptance

Reuse the planning-time receipt when production files, selected tests and their helpers/fixtures, dependency lock, relevant installed runtime versions, and isolation scope match. For a doc-only commit after the audited revision, record the executable-input comparison rather than requiring the same commit hash. A changed input triggers only its affected lane(s); a missing prerequisite leaves new verification `UNVERIFIED` and does not invalidate a bounded historical observation for its original inputs. Keep successful unrelated receipts. Do not rerun a matching lane merely to check off the task.

If replay is needed, use `audit_python` from Phase 1; no network, package sync or paid dispatch. Bound each lane to 180 seconds. The parity fixture must include the checked-in `multi_file_feature`, `verify_then_repair`, and `budget_exhaustion` manifests under `src/lean_weave/benchmark/fixtures/manifests/`.

```sh
audit_python 180s -m pytest -o addopts= -p no:cacheprovider -q -rs \
  tests/adapters/mcp/test_parity.py tests/retrieval_dependencies/test_dev_eval.py \
  tests/benchmarks/test_workflow_context.py tests/test_dependency_policy.py \
  tests/workflow/test_budget.py tests/providers/test_deepseek_crosslayer.py \
  tests/providers/test_deepseek_retries.py
```

Planning-time receipt on `cfc239be58a016dccbb9d5c7dc65b9ab33fa67fc`: **65 passed in 58.26 s, no skips**, five known warnings for V1's source coverage baseline. Preserve the V2 strict path/bytes-before-first-patch and dependency/anchor negatives; the V1 warnings do not waive V2 checks. For additional recovery coverage if a defect is reproduced, reuse the listed suite: assert same-key reread after route admission, competing writer/approval refusal, checkpoint write failure after a committed patch or check, pre-send/retry denial, unsettled charge after ambiguous provider exit, and expired/cancelled approval. Use synchronization barriers or injected failures; compare effect/file bytes, guard state, send count and reservation at each boundary. New tests are only in a separately approved fix, matched to the observed gap.

Record three distinct outcomes:

- **Plan verification:** one ultra marker, correct source paths, exact Original Request, dependency order and task mapping; only this bundle changes. Stage execution verifies the evidence and the decision report, with production implementation verification **not applicable** under NO-GO.
- **Engineering evidence:** the named offline native lanes, pinned historical vendor observations, and explicit limits. No measured candidate throughput, real provider benchmark or token-savings claim.
- **Formal release evidence:** external certification and publishing are out of scope. Preserve existing formal V2 tools, thresholds, holdout procedures and verdict vocabulary; internal tests do not certify release.

### Stage Report

**Verdict (revision `cfc239be58a016dccbb9d5c7dc65b9ab33fa67fc`, 2026-12-10):** minimal driver retained. **NO-GO** for a native worker/durable queue, LangGraph runtime, managed OMP/Herdr execution and ACP. **ALREADY COVERED** for headless execution under a live caller with trusted grants, scoped review/expiry, guarded recovery and isolated concurrent callers. ADR-002 stands and V3-01 remains deferred. No runtime code, dependency, ADR, product doc or configuration changed.

**Receipt ledger**

| Receipt | Revision | Lane / probe | Matching inputs | Coverage | Status |
|---|---|---|---|---|---|
| Phase 1 native matrix | `cfc239b…` | 110 offline tests in read-only Bubblewrap, no network | same revision, CPython 3.12.14, pytest 9.2.0, `mcp` 2.3.0, unchanged lock/tests | admission contention, keyed replay, branching/retry, review, lost reply, missing checkpoint, active kill/cancel | reused |
| Phase 1 parallel probe | `cfc239b…` | two same-origin worktrees, 3/3 trials | same revision and wrapper | planning overlap, distinct routes, unchanged source | reused |
| Phase 2 vendor identity | `cfc239b…` | `command -v` + `sha256sum` | OMP/Herdr hashes match pinned receipts | binary binding only; no live state | rebound, reused |
| Phase 3 parity lane | `cfc239b…` | 65 tests, same isolated lane | same revision and inputs | MCP parity, retrieval-dependency, benchmark context, budget, provider gates | reused |

**Outcome classes**

- **Plan verification:** one ultra marker, three phase links resolve, Tasks 1–3 map to one `## Task N` section each, and only this bundle changed.
- **Engineering evidence:** the reused native/parity lanes and hash-bound vendor observations above. Local fixture evidence only; no candidate throughput, live provider benchmark, token-savings claim or vendor teardown measurement.
- **Formal release evidence:** out of scope. Existing V2 release tooling, thresholds, holdouts and verdict vocabulary are untouched; internal tests do not certify release.

**Missing invariants:** none reproduced. No owner-approved follow-up is required, and no native regression, scheduler or graph work is implied.

**Reopening:** follow the option-specific gates in the Decision table above; any successor requires separately approved scope.

### Failure Behavior, Rollback and Cost

- DEBUG record fixture ID, fixed outcome, usage provenance and source revision; WARN record skipped/failed lanes or drift without copying sensitive diagnostics. A required failure, skip or unbound revision leaves the affected claim unverified and blocks a GO; no changes to make a test pass.
- Roll back only new report text/checklist changes and discard isolated scratch material; existing approvals, checkpoints, journals, config and default behavior are untouched.
- Added model tokens/sends: **0**. Provider cost: **$0**; one bounded parity lane and a manual bundle/ADR review.
