# Phase 2: Paired development policy

Plan: [index.md](index.md)  
Tasks: 2  
Depends on: Task 1 comparator and `pilot_eligible`; otherwise record a verified skip.

## Objective

Determine whether a bounded rule can make a different decision while preserving exact mandatory coverage. Keep the policy and its outputs inside tests.

## Current-Code Evidence

| Path | Symbols / evidence | Why it matters |
|---|---|---|
| `src/lean_weave/context/packer.py` | `open_scoped`, `_apply_dependency_coverage`, `_optional_dependency_units`, `_revalidate_dependency_proof` | Pinned edges establish the specified obligation, not all possible closure. L2 revalidates recorded links for its seed; unrecorded links are not certified. |
| `src/lean_weave/context/packing_models.py` | `DependencyCoverageSummary`, `ExpansionRequest`, `PackMetrics`, `PackResult` | Use typed evidence, current digest, and real caps. `PackResult.receipt_id` alone is not proof of delivery. |
| `tests/context/test_packing_expansion.py` | `test_enabled_expansion_binds_dependency_proof_and_delivery_rechecks`, `test_already_covered_root_still_delivers_new_dependency_closure`, `test_narrower_expand_filter_cannot_hide_required_dependency` | A covered root by itself does not prove closure; both arms must preserve the original proof universe. |
| `tests/retrieval_dependencies/dev_eval.py` | `interval_fully_covered`, `evaluate_candidate_gates`, `run_v2_arm` | Reuse interval scoring. The standard runner’s initial-wire count does not include follow-up wire; it cannot show whole-task savings. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `tests/retrieval_dependencies/test_adaptive_policy.py` | Create only if admitted | One test-local decision table, matched driver, and control cases. No product imports of the test. |
| `$EVIDENCE/development.json` | Create externally | Paired outcomes, coverage, stop reasons, operation counts, and local observations; or verified skip. |
| `.ai-factory/plans/v7-02-adaptive-context-policies/index.md` | Update during execution | Task 2 progress and receipt digest. |

## Task 2: Exercise conservative selection against fixed policy

### Intent

Evaluate task type, dependency confidence, previous failures and budget without a second retrieval owner or prediction model.

### Implementation Steps

1. Use `DevCase` inputs from `tests/retrieval_dependencies/dev_cases.py`, and `tests/context/packing_support.py` for controlled L2 cases. Freeze the ordinary task query, exact approved lookup set and exact approved output set for each case; supply `scan_paths`, `read_filter` and `output_paths` separately. Keep allowed dependency files in the approval snapshot when the case expects their emission; derive no allowlist from an oracle. Score exact intervals/digests and failures separately. Use a shared `PackEnvelope`, immutable config and fresh `open_scoped` sessions; use `required_only=True` for the matched L1 proof probe, and `compose_scoped` without `required_only` for L0. The reduced L1 comparison needs Task 1's native-path control and cannot substitute for it.
2. Use the ordered table below. The only positive skip witness for a scheduled optional probe is an exact symbol root already supplied as a `required_symbols` seed by the caller and covered in the current strict L1. Require empty `required_paths` and `forced_fragments` for this witness, since `_select` gives those inputs precedence over `required_symbols`. Require a complete scan and enabled, complete closure from the unpinned `required_only=True` check; match the caller's exact symbol selector to its covered selector/fragment, scope and current digest, with no unresolved issues and no applicable failure. Use `interval_fully_covered` only on scorer input, never as a policy oracle. A covered interval, pinned completion summary, set of positive `DependencyEvidenceRow`s or revalidated L2 receipt alone does not establish that optional root's complete closure. Treat all other cases as unknown; do not invent a witness, rescan speculatively or broaden proof. Treat `remaining_expansions` as a preflight only; the packer enforces the budgets.
3. All arms call `expand` at most once. For a ready delta, call `prepare_expansion_delivery(session, receipt_id, session.receipts[receipt_id].carry_forward_ids, envelope=...)`. For each ready, complete prospective delivery (L0, L1 or revalidated L2), call the offline `prepare_packed_request` guard with the frozen output set; no provider dispatch. Score only materialized fragments of guarded deliveries, never `expand` preview fragments or mutated session coverage. `no_change` adds nothing; a mandatory or repair witness still needs complete current proof. A final stale or incomplete scan invalidates the whole arm; other L2 refusals may leave independently complete L1 only if the missing probe is optional. Record estimates per prospective delivery, counting the L2 carry-forward once in that delivery. Close sessions in `finally`; use disposable fixture trees for mutations.
4. Run two repetitions in separate fixture trees with the arm order reversed on the second. Use at most eight named scenarios and one L2 attempt per arm per scenario. Keep failed pairs and separate attempts, guarded deliveries, wall and CPU. Run the existing gates unchanged. If either correctness-eligible fixed arm matches or dominates the candidate on the full schedule, close the pilot as `already_covered` or `no_go`. A synthetic repeated probe alone does not demonstrate value.

### Required Interfaces and Contracts

- Test-local inputs: `task_kind` (`map_only`, `edit`, `repair`, `unknown`), `probe_class` as defined in Task 1, identical `ExpansionRequest | None` across all arms, and typed previous failure (`none`, `current_context_gap`, `other_or_unknown`). Reject inconsistent selector/class pairs. `current_context_gap` is admissible only for an attributed current-task repair with an exact matching selector and approved path/revision fixed before scoring; ambiguous or mismatched reports remain `other_or_unknown`. Outputs: actual chosen action `l0`, `l1`, `l1_l2`, or `refuse`; existing reason code or bounded test-only reason; guarded delivery revision/fragment IDs and counts. No durable state.

| Priority | Inputs | Decision and side effects |
|---|---|---|
| 1 | Denied scope, stale/incomplete scan, conflicting approval, changed revision, or impossible mandatory budget | `refuse`; do not widen scope, raise ceilings, use stale proof, or route via V1 to evade the denial. |
| 2 | Map-only planning, no source obligation, probe or failure | `l0`, no emitted body or L2. Reject inconsistent map-only inputs. |
| 3 | Edit, repair, or unknown task kind | Start with L1 and require complete mandatory proof. If L1 fails, `refuse`; do not start new sessions to evade a cap. |
| 4 | Mandatory L1 proof passes; an admitted mandatory/explicit probe, a matching `current_context_gap`, or a scheduled optional probe without the positive skip witness; expansion available | Attempt L2 once through normal admission and delivery reproof. A refused optional probe can leave L1 only when no matching repair witness is outstanding. A refusal that leaves a required witness missing is a failed probe, never a quality pass. |
| 5 | L1 complete; no selector, no remaining attempt, or scheduled optional probe with positive skip witness and `none` failure | Retain `l1` only when no required witness remains outstanding. `other_or_unknown` is neither grounds to create a selector nor grounds to skip one. A denied explicit read retains its actual typed result. |

### Requirement Evidence

Original Request work 1–4; ADR-004; `PackResult.validate_dispatchability`; strict gate in `ContextPacker._select`; `tests/retrieval_dependencies/test_dev_eval.py`. V1 remains separately available; this experiment cannot override a V2 strict refusal.

### Error Handling and Logging

- DEBUG: case ID, arm, action, bounded reason, expansion counts and local cap usage. WARN: failing expectation or scope/coverage refusal. No raw selector, source, prompt, diagnostic text or credential in logs.
- Invalid input or unknown evidence causes typed refusal or conservative L1/L2 routing as above. If the installed API cannot expose the necessary proof without core changes, record `no_go` for this pilot.

### Tests

- `control_no_dependency`: run separate map-only and edit pairs from the same ordinary request/checkout; map emits no source, edit retains the complete anchor.
- `relative_two_hop_chain`: all arms must deliver the mandatory chain or explicitly refuse; verify same-digest whole intervals and no negative emission.
- `ambiguous_wildcard_dynamic`: unknown/ambiguous proof cannot be accepted as complete. `budget_exhaustion_large_def`: no clipping, headroom fabrication or retries with higher caps.
- `control_optional_expansion`: test a predeclared optional selector with proof if available; otherwise record that no deduplication case was demonstrated. Keep the existing optional-negative interval excluded.
- Paired L2 fixture modeled on `_dependency_expand_fixture`: supply the same in-scope symbol selector to all arms; run (a) valid attributed repair and (b) a variant in which a known dependency crosses the approved universe or drift happens before delivery. In (a), first check whether native attributed L1 already delivers the evidence. If it does, do not label that case a gap. An explicit optional probe can supply a needed witness after a checked L1 when only the corroborated failure reveals the need; score that witness separately and count its absence in any arm as a failed repair-context probe. Verify receipt reproof and no successful delivery on denial or drift. Exercise unrelated previous failure and unknown task kind as decision-table unit inputs.
- These are eight paired scenarios (two map/edit, three dependency/ambiguous/tight, one optional, two L2). Test the decision rule separately with a covered root whose dependency remains unresolved, including a pinned summary with an unresolved issue, a stale digest, and a mismatched repair selector. None may qualify for the positive skip witness.

### Acceptance Criteria

Every supported pair preserves mandatory anchor and dependency recall, refusal and scope; both repetitions agree on actions and typed outcomes. A positive comparison needs at least one observed decision difference with real operations avoided under identical controls. Any regression fails the candidate; no measurable difference closes as `already_covered` or `no_go`.

### Verification

```sh
.venv/bin/python -m pytest -q -p no:cacheprovider tests/retrieval_dependencies/test_adaptive_policy.py tests/retrieval_dependencies/test_dev_eval.py tests/context/test_packing_expansion.py
```

For a verified skip, omit the absent test file and retain the existing gate output.

## Overhead and rollback

Estimated ≤2 minutes for the test run, ≤48 L2 attempts across the two three-arm passes, zero provider calls/tokens/charges. Measure local overhead from complete runs, including proof, rejected work and cache setup; future wire cost remains unmeasured. Stop running the study test to revert immediately; it adds no imports, defaults or persisted policy to the product.

## Phase Risks and Mitigations

Fixture labels could leak into decisions; separate scorer inputs from the driver and assert decisions are unchanged when oracle labels are withheld. Confirm that a valid closure for the original root does not authorize skipping a different root’s proof.

## Phase Completion Checklist

Task 2 has unchanged gate results and a validated paired receipt, or a verified skip with Task 1’s reason.
