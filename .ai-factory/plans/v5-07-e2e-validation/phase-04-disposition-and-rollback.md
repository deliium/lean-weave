# Phase 4: Decide internal readiness and verify rollback

Plan: [index.md](index.md)  
Tasks: 4  
Depends on: Phase 1 / Task 1, Phase 2 / Task 2 and Phase 3 / Task 3 dispositions. Hard failures or blocked lanes can yield a disposition without turning earlier tasks green.

## Objective

Make a fail-closed decision about the current scoped capability and exercise the disable path without changing user defaults.

## Current-Code Evidence

| Path | Symbols / sections | Why it matters |
|---|---|---|
| `docs/knowledge-records.md` | Explicit observation store and NO-GO disposition | Documents optional caller construction, proof and owner-local removal limits. |
| `src/lean_weave/config/models.py` | `ContextConfig`, `DependencyCoverageConfig`, `ContextCacheConfig` | V1 default; V2, dependency coverage, and caching are independently opt-in. There is no V5 workflow toggle. |
| `tests/knowledge/test_retrieval_compat.py`, `tests/workflow/test_context_lifecycle.py` | Non-invocation, default, refusal and fallback | Existing rollback and compatibility assertions. |
| `docs/v4-release-validation.md`, `docs/v2-release-evidence.md` | Internal disposition precedent and formal release protocol | Internal evidence does not alter or certify formal release. |

## Files to Change

| Path | Action |
|---|---|
| `$E/disposition.json`, `$E/rollback.xml`, `$E/SHA256SUMS` | External final gate inputs/results, disable-path receipt and evidence digest manifest. |
| `docs/knowledge-records.md` | At the execution-time `/aif-docs` checkpoint, use the existing explicit-store section and add a narrow opt-in/rollback clarification only if existing wording is insufficient. No generated views or config instructions for nonexistent toggles. |
| `index.md` | Record concise dispositions and evidence references; update only the canonical task ledger. |

## Task 4: Apply the evidence gate and verify disable behavior

### Intent

Complete the acceptance decision on the evidence available. An audited NO-GO or already-covered requirement may close the work without approving any runtime change or declaring readiness.

### Implementation Steps

1. Verify artifact/manifest digests, exact lanes and statuses. Reconcile source, wheel and fixture before/after snapshots, predecessor closure, dependency and authority gates, oracle comparisons and cost denominators. Distinguish plan/bundle or implementation verification (testable procedure and wiring), actual matched component/holdout evidence (this candidate and host only), and formal external certification (`OUT OF SCOPE`). No historical pass may fill a missing candidate lane.
2. Record separate rows for source/installed compatibility, fact/authority and dependency correctness, local reuse, docs usefulness/manual completion, store rollout, and workflow usage/savings. Use `PASS`, `FAIL`, `BLOCKED`, `NOT APPLICABLE` or `UNAVAILABLE` for the evidence state, and separately record the decision for the capability or claim. Apply the following rules to each affected row; a decision in one row does not replace another:

   | Gate | Disposition |
   |---|---|
   | Any wrong verified fact, stale/forbidden authoritative output, dependency/anchor loss on a claimed positive, or approval/scope/required offline assertion regression | `FAIL`; runtime and rollout NO-GO. Preserve the failing row and isolate the exact first failed boundary. |
   | Missing required lane, unreconciled V5-06 closure or missing genuine holdout | `BLOCKED` for the corresponding readiness or comparison; preserve separately measured evidence. |
   | Current explicit APIs and docs meet the need, and no real caller gap | `ALREADY COVERED` for the local capability; runtime-change NO-GO. |
   | Valid comparison shows no cost benefit, or store absolute gate fails | `NO-GO` for the affected savings claim or rollout. A repeated existing timing miss does not require a store rewrite. |
   | No eligible completion/workflow arm or no complete usage/cost data | `UNAVAILABLE` for the affected result, with any known subtotal explicitly labeled. Do not convert missing evidence into zero cost, measured failure or readiness. |
   | Named authorized caller with reproducible unmet behavior, clean scope, and tried existing APIs | Cite the failing case and exact owning seam as a candidate for separately approved refinement. This plan does not approve code or rollout. |

3. A positive local repeated-analysis claim requires fewer observed analysis operations for the same checked answer and lower measured amortized local per-success cost on the frozen work mix, without any correctness or case-level completion loss where completion is compared. For such a claim only, confirm the directional result on one identical fresh run with new scratch cache/processes, preserving both receipts and showing absolute counts, p50, p95 and sample sizes. If it fails to repeat, or only time/size improves while work counters are unavailable, report that narrower observation and mark reduced analysis unproven. Keep original V5-01/V5-03 caps and V2 dev gates. V5-06's stricter optimization thresholds apply only to an independently justified maintenance optimization, not to an audit disposition. Any positive model-quality or realized token-cost claim requires a separately authorized matched treatment and actual model evidence, unavailable at current HEAD.
4. Verify and document the optional path: choose direct live `extract_evidence` or construct `KnowledgeStore` only from an explicit trusted Python caller with a private scope and cache. Rollback is to stop constructing/using the store or supplying experimental proof attachments, then use standard V1 or the pre-existing opt-in V2 path as before; retained observations may be left unused. If needed, exercise `prune(keep_latest=0)` only for the experiment owner in its disposable namespace; the user cache, other owners, Git, state, telemetry and lockfiles stay intact. Reuse `/aif-docs` for the checkpoint; document the exact policy and proof that authoring existing guides remains authoritative rather than inventing a feature flag.

### Required Interfaces and Contracts

- `disposition.json` binds manifest and each receipt digest, with per-capability evidence state, decision, scope, evidence class, gate and reason. For example, a blocked installed lane can coexist with already-covered explicit APIs, store rollout NO-GO and provider savings unavailable. Preserve full attempt denominator, successful-task count, attributable overhead and missing quantities.
- Document that omitting the explicit Python call is the opt-out and rollback. Preserve `.lean-weave/config.yaml` default policy and ADR-002. Do not authorize a new action by calling it a prerequisite.

### Requirement Evidence

Original Request work items 4–5, acceptance and decision gate; ADR-002/004/005; `docs/knowledge-records.md` (Explicit observation store, Offline disposition); frozen gates from Tasks 1–3.

### Error Handling and Logging

DEBUG: gate, status, receipt digest and counts; INFO: disposition by path; ERROR: correctness/authority failure codes. Missing or incompatible receipts cannot pass; retain validated partial evidence. Do not expose raw user checkout details, test solutions, private oracle bytes, or credentials.

### Tests

From Task 1's clean source with offline `$PY`:

```sh
timeout 180s "$PY" -m pytest -p no:cacheprovider -m 'not network' \
  --basetemp="$E/rollback-tmp" --junitxml="$E/rollback.xml" \
  tests/knowledge/test_retrieval_compat.py::test_default_and_opt_in_workflows_never_invoke_projection \
  tests/workflow/test_context_lifecycle.py::test_v1_default_does_not_construct_workflow_adapter \
  tests/workflow/test_context_lifecycle.py::test_v2_fallback_uses_v1_builder_for_no_complete_anchor \
  tests/knowledge/test_store.py
```

Exercise one scratch toggle-off after a populated experiment namespace; verify the baseline/expected workflow response, no V5 API touch and no unexpected workspace or storage effect. Recompute one disposition with a deliberately missing comparison receipt and one with a failing oracle in a disposable copy; neither may give readiness GO.

### Acceptance Criteria

Current evidence and historical context are distinguished, full provenance and rollback are verified, applicable gaps are explicit, and every claim follows the gate. Incomplete collection cannot justify runtime work or certify model savings. An audited NO-GO is allowed without claiming all prerequisites passed.

### Verification

Check the evidence digest manifest and expected gate outcomes; compare snapshot digests and confirm opt-out does not change existing V1/V2 behavior. Ensure docs distinguish local replay, live evidence and external release certification.

## Phase Risks and Mitigations

- An apparently cheap success can hide failed tasks, all-refuse behavior or off-ledger maintenance. Require valid oracle and numerator/denominator reconciliation before showing per-success figures.
- Rollback: stop scratch processes and attachments, leave retained observations unused or prune only the dedicated owner using the public API. If a docs clarification is inaccurate, withdraw only that clarification through normal review.
- Estimated provider overhead: **0 live sends, 0 billed tokens, $0**. Gate checks, optional confirmation and docs work incur local elapsed/operator time only.

## Phase Completion Checklist

- Verify receipts, rollback and conditional docs checkpoint; close only the evidenced decision.
- Keep any failed/blocked prerequisites visible in `index.md` even if the audit reaches a defensible NO-GO.
