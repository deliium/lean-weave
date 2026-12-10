# Phase 4: Gate live cost evidence and close the ordered stage

- Plan: [index.md](index.md)
- Tasks: 4
- Depends on: Phases 1–3 / Tasks 1–3 having results or explicit blocker/failure dispositions; GO additionally requires all mandatory lanes for the named path to pass.

## Objective

Leave a version-bound internal readiness record, a defensible cost-evidence disposition, and an operator rollback procedure.

## Current-Code Evidence

| Path | Symbols / sections | Use |
|---|---|---|
| `src/lean_weave/benchmark/live.py`, `src/lean_weave/benchmark/runner.py::run_live_matrix`, `docs/benchmarks.md` | Native live preflight, pricing and usage limitations | Native V1/V2 benchmark only; no OMP arm and no cross-client cap. |
| `src/lean_weave/providers/deepseek.py`, `src/lean_weave/metrics/{models,jsonl,analytics}.py`, `src/lean_weave/workflow/{budget,stats}.py` | Native admission and attempt attribution | Native usage/accounting only; never substitute for unobserved agent-side billing. |
| `docs/mcp.md`, `docs/integration-api.md`, `docs/worktree-workflow.md`, `docs/v4-execution-contracts.md` | Native client rollback, downgrade and recovery | Disable optional transport without changing feature authority or replaying effects. |
| `docs/v2-release-evidence.md`, `benchmarks/{release_evidence,release_blind_capture,release_blind_score}.py` | Formal V2 external release process | Separate, unchanged and not a prerequisite for internal readiness. |

## Files to Change

| Path | Action |
|---|---|
| `docs/v4-release-validation.md` | Create the English V4-09 stage record during execution; include matrix, version/receipt references, cost disposition and rollback in this one document. |
| Bundle `index.md` | Link the stage record and update only the verified task statuses and candidate disposition. |
| `$E/SHA256SUMS`, `$E/live-disposition.json` | Create sanitized external evidence index and live gate outcome; no live capture unless the future authorization and verification gates below all pass. |

## Task 4: Resolve cost eligibility and record readiness with rollback

### Intent

Distinguish internal readiness from observed end-to-end efficiency and preserve a durable, evidence-backed NO-GO for unsupported paths.

### Implementation Steps

1. **Default live result: `NOT EVALUATED`** (`provider_spend_not_authorized`, `omp_wl_composition_unverified`, and `all_route_cost_capture_unverified` where each applies). This approved planning request does not authorize spending, installation, new adapter/agent integration, or an active probe. Native `wl benchmark run --live`, an OMP cost counter, historical receipt, or local estimate is not a fallback for the requested comparison.
2. For a separately approved follow-up only, require a successful pinned OMP task probe and real OMP-to-WL composition with no competing editor/agent writes to the same feature. Confirm external agent and native workflow dispatch ownership, trusted human review through the existing path, and observed same-version egress/stop bounds. Verify an owner-approved aggregate spend/attempt/deadline ceiling can account for and bound every provider route before dispatch (including retries, auxiliaries, and subagents; disable unused routes). Require actual attributed spend evidence for both OMP and native sends. If any condition fails, retain `NOT EVALUATED` and the existing managed-runtime `NO-GO`, even if provider spend alone was offered.
3. Freeze the authorized comparison before seeing results: four owner-approved held-aside tasks not previously used for tuning or seen in development fixtures, two arms per task (`OMP direct` vs `OMP + WL` via existing supported client boundary only), one scheduled run per arm with actual bounded retries counted, paired order alternating by task ID, fresh copies of identical repository snapshots and approved resources. Save hashes of task IDs/specifications, snapshot trees, required context, acceptance oracles, model/provider version, prompt/task identity and effective shared settings (thinking, limits, decoding where controllable, and provider cache conditions); explicitly list tool/transport differences intrinsic to treatment and reject unintended differences. Keep held-aside oracles outside model-visible paths. Label `INTERNAL HOLDOUT` only if actually held aside; otherwise `DEV`. OMP+WL must let Lean Weave own the feature's native writes and verification; do not let OMP edit around native authority. Apply the same external acceptance oracle and worktree/effect review to both arms. Never claim independence or publish private task data. Freeze consent scope, budget/rate currency, model/endpoint, measured charge sources, verification policy and bounded failure/stop rules. Task identities/caps cannot be guessed now; the default stage does not need them.
4. If ever admitted, measure one wall interval and complete attempt sequence per scheduled arm. Retain failure, timeout, partial and no-send rows. Reconcile attributed provider invoice/usage-cost receipts for each unique observed send, counting failing/aborted attempts and all retries, including separately billed OMP and WL sends and metered verification/auxiliary calls. De-duplicate by authoritative request identity; do not add overlapping cache/reasoning subsets to totals. When only usage and a frozen tariff are available, report a separately labeled usage-derived amount, not observed billing; if attempt attribution, billed costs, actual model settings, or matched outcomes are missing, the full-cost comparison is unavailable. Disclose local runtime/wall duration and any independently observed local/other paid charges; make a full-cost claim only within the declared boundary and only when every charged component is observed. Never report zero cost per success for a zero-success arm. Do not replace failed arms, silently retry the benchmark, or present four tasks as a general savings result.
5. Complete the stage record even when a gate is blocked. For each path record candidate SHA/tree, artifact/dependency/config/fixture hashes, evidence source and locality, commands and exits, scheduled/evaluated and coverage denominators, metric gaps, and precise known limitations. Include separate rows for native CLI/Python, local MCP, OpenCode host, Air, OMP/Herdr existing-install smoke, OMP offline tasks, OMP+WL live comparison, managed external runtime/ACP, and external certification. Cite the exact predecessor/receipt for each NO-GO and the reopening criteria for any missing optional lane. Summarize the rollback below. Hash final receipts (exclude the checksum manifest itself) and link their identifiers and hashes; do not add raw evidence to the repo.

### Required Interfaces and Contracts

- For each experimental arm (`OMP direct` or `OMP + WL`), `cost per successful task = all observed in-scope charges across its predeclared schedule / count of scheduled scenarios accepted by the common oracle and required effect checks`. Count each accepted scenario once, regardless of internal subtasks or retries. Include spending on failures in the numerator. Require every scheduled row and no unknown charged attempts for an observed full-cost comparison; zero accepted scenarios yields `N/A`. Report scheduled, attempted and accepted scenarios, paired outcomes and currency/price/coverage provenance. The offline matrix's `verified_tasks` and `tokens_per_verified_task` describe Lean Weave's internal plan tasks and scripted usage; neither supplies the live denominator. Apply Phase 3's other metrics to live arms only where their observation is demonstrably comparable.
- **Internal GO per path** requires actual evidence on this candidate: full required offline suite, installed-wheel smoke for that path, V3 parity, unchanged context gates and no approval bypass/cross-worktree effects. `BLOCKED` or `UNVERIFIED` means missing evidence, and `FAIL` means observed failure. An optional scope can close `NO-GO` or `ALREADY COVERED` with evidence. No formal release decision follows.

### Requirement Evidence

Original Request items 3–6 and sequential disposition; ADR-002/003/004/005; V4-02/04/05/06/07/08; V3 readiness report and documented native recovery. Preserve V1 default and unchanged formal V2 release governance.

### Error Handling and Logging

Record row dispositions and reason codes, digests and safe coverage counts. Missing data, missing consent, budget uncertainty, or route drift stops the affected validation; no fallback spend or scope elevation. Do not disclose private configs, request bodies, invoices containing personal information, prompt text, keys or raw state. An infrastructure failure is not an observed product regression.

### Tests

- Bounded offline receipt review: compare scheduled and observed row keys, rehash source/wheel/fixture/evidence identities and review the affected pytest reports directly. Verify that failures, optional skips and partial counters do not award GO.
- Manually exercise the accounting rules with fixed dummy rows: one accepted scenario with several internal subtasks contributes one to the denominator; both the successful run and a failed paid attempt contribute to the numerator. A duplicate request receipt is counted once; an unpriced attempt invalidates full observed cost; zero accepted scenarios is `N/A`; an expected refusal is not an accepted edit scenario. These are calculation checks, never benchmark evidence.
- Check rollback against `tests/integration/test_cli_parity.py::test_cli_and_service_cancel_do_not_dispatch`, `tests/cli/test_feature_recovery_e2e.py::test_post_edit_failure_blocks_cli_to_service_recovery`, and the actual Phase 2 receipts. If a receipt is missing, rerun those two nodes in Task 1's sandbox with a 90-second limit, no new packages or provider activity.
- Validate the doc links, `git diff --check` and the original checkout's before/after fingerprints. Only the stage document and this bundle's progress may be changed by execution; preexisting dirty files stay intact.

### Acceptance Criteria

The report gives a reasoned, evidence-linked GO only for named paths that pass full gates. Live cost remains `NOT EVALUATED` absent approved and complete observed evidence; managed OMP/Herdr/ACP stay NO-GO. OpenCode historical vs current and Air SDK vs actual UI are distinct. No other stage is rewritten.

### Verification

Verify each verdict against its hashed candidate receipt and review unsupported paths for reason/activation limits. Match the operator steps to the existing CLI/API docs:

1. Stop the affected private/optional client launch; if previously adopted, disable only its registration through an authorized operator action. Connection loss, host restart and stop are not native cancellation.
2. Return to V3 feature execution via `wl` or Python `FeatureService` on the original feature ID. Use `wl status`, `wl result` and `wl worktree inspect` before trusted resume/cancel; use the original identical keyed payload only to recover uncertain admission. Preserve guards and require inspection for uncertain edits. Wait for settled cancellation where applicable.
3. Select V1/default for **new** runs if an opted-in V2 path is suspect. Keep current compatible routing/checkpoint readers, approval expiry and ledgers; do not change the active feature's policy or downgrade to an incompatible binary. No resetting/reverting authorized edits, forced worktree cleanup, or deleting routing/journal records.

## Phase Risks and Mitigations

- Readiness and efficiency can diverge. Keep four statements distinct: plan integrity, observed integration/test results, comparative costs, and formal external certification.
- Rollback of this validation is logical: stop selecting the validation candidate/client, retain the receipts and use the existing native path. Report-only changes do not alter runtime state.
- Estimated overhead under this plan: **0 authorized live sends, 0 billed tokens, $0**. Any later live run starts with an owner-set explicit aggregate ceiling; cost, tokens, and overhead are unestimated until its configuration and routes are proven.

## Phase Completion Checklist

- Measured, unavailable, blocked, failed and historical evidence have distinct dispositions; no automatic GO from a successful evidence-writing task.
- The ordered report and rollback are durable, and `index.md` reflects the actual status of Tasks 1–4.
