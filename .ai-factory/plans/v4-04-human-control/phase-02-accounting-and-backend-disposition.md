# Phase 2: Define usage and stop guarantees by backend

Plan: [index.md](index.md)  
Tasks: 2  
Depends on: V4-01 committed audit and V4-02 final adapter NO-GO. The paper disposition can be verified independently of Task 1; no vendor activation depends on it.

## Objective

Preserve native admission and accounting, record what the pinned external tools can prove, and close the external runtime gate without inventing implementation tasks.

## Current-Code Evidence

| Path / symbols | Evidence |
|---|---|
| `src/lean_weave/workflow/budget.py::{WorkflowBudget.reserve,settle,feature_spend}`, `workflow/state.py::ControlRecord` (under `src/lean_weave/`) | Persistent feature/plan/task debits and per-round call limits survive repair/resume. Feature scope uses the journal when attached. One round is not one gateway send. |
| `src/lean_weave/providers/deepseek.py::{DeepSeekProvider.complete,_reserve,_after_settlement}`, `src/lean_weave/metrics/jsonl.py::JsonlMetricsCollector` | Trusted local gateway reserves per attempt, including retries; persistent locked journal also settles failed/invalid usage when available. Incomplete/unknown attempts retain a conservative debit. |
| `src/lean_weave/metrics/{models,budget,analytics}.py::{normalize_usage,charge_for_usage,aggregate_usage}`, `src/lean_weave/workflow/stats.py::project_feature_stats` | Nullable measured usage, explicit coverage, reservation charge and grouped projections. Compatibility counters can include zero-fill/synthesis; checkpoint result usage and `wl stats` are different views. |
| `src/lean_weave/workflow/{orchestrator,session,tool_loop}.py`, `src/lean_weave/adapters/mcp/stdio.py` | Native exhaustion stops new work; the separate cancel intent is cooperative between effect boundaries, not a synchronous provider interrupt or gateway-backoff cancellation. EOF/deadline is neither cancel intent nor stop confirmation. |
| `src/lean_weave/config/models.py`, `src/lean_weave/workflow/context_lifecycle.py`, `src/lean_weave/context/{packer,packing_gateway}.py`, `src/lean_weave/providers/deepseek.py::_validate_packed_guard` | V1 default and supported fallback; strict V2 requires ready packs, scoped anchors/dependencies and wire revalidation. Local pack estimates and source/cache data are not billing evidence. |
| `src/lean_weave/benchmark/{live,runner}.py`, `tests/benchmarks/test_live_limits.py` | Live benchmark USD preflight uses conservative estimates; the post-settlement fixture is evidence for that benchmark hook only. It grants no external gateway, measured invoice or shared cost ceiling. |
| `docs/v4-execution-contracts.md` §§3 and 5; `.ai-factory/plans/v4-02-omp-backend-adapter/{index,phase-01-pinned-rpc-evidence}.md` | OMP `19.4.9` binary digest `c75620e4733fb5d49cb2d0690c50758c2594bce64e6c30604b7adc3e9cb5c156` matches the audited release/source at `67e3ac158b31c811b126d7e0e201ce62c60001b7`. Herdr `0.9.5` digest `14d9e8bc8b4a9e0118d77c32266f76d461f09b40342eb23752960bd89f59929d` matches the observed protocol-22 fixture; license/source binding for that binary remains unverified. Digests were rechecked during this plan; idle/vendor observations are carried from those audits. MCP is pinned to `2.3.0` in `pyproject.toml` and `uv.lock`, also the locally installed version. |

## Files to Change

| Path | Action |
|---|---|
| `.ai-factory/plans/v4-04-human-control/phase-02-accounting-and-backend-disposition.md`, `.ai-factory/plans/v4-04-human-control/index.md` | Preserve this stage report, evidence and progress. No runtime or new tests for an absent adapter. |

## Task 2: Record the external NO-GO and accounting contract

### Intent

Make it possible to answer what is enforced, what is observable and when to stop, without treating vendor presence as permission or creating a second budget store.

### Backend Inputs, Decisions and Side Effects

| Input | Policy and outcome |
|---|---|
| Native CLI/service or MCP using review start, read, resume, cancel | `FeatureService`/`FeatureSession` and the existing gate own state. An agent requesting a feature or action is proposing work. Render status from existing DTOs. Only the existing independent operator path may submit a strict decision; an MCP-originated approval, raw token or auto-start is refused by the tool surface. |
| OMP RPC tool callback, form, or native prompt | **NO-GO** for managed execution. An agent or extension request is untrusted intent, including a UI-shaped prompt or apparent timeout/default. It cannot become `decide_review`, issue a nonce, reuse a feature review as per-tool authority, or bypass frozen tool policy. The pinned audit documents headless refusal and dialog correlation, but registers no handlers here. If independently reopened, an explicit unsupported-input refusal/cancel with matching vendor correlation is required; never select an implicit timeout default, and no approval authority may reside in the RPC adapter. |
| Herdr pane/agent status, supervisor restart or close | **NO-GO** for a product bridge. Manual, operator-owned supervision is outside managed execution and has no feature/worktree, process ownership, approval or spend authority. Neither a pane prompt nor process status authorizes controls; a disappearing pane/snapshot does not settle a cancel. No automated pane input, process signal or global server stop. |
| Third-party hard token/currency limit requested without proven all-route admission | Refuse before launching or provisioning anything. No fallback to a weaker claim. Host presence, cached capability statements or a vendor self-cap do not establish mediation. |
| Future separately approved monitor-only launch, if a reliable usage feed and owned stop target are proved | Explicit operator opt-in only. Register a single workload bound to managed feature/worktree and a verifiable process owner. Pin a finite wall deadline and observed token/cost ceilings before launch. At first limit reached, absent/stale/contradictory telemetry beyond its bounded wait, owner mismatch or deadline: stop admitting work, request cooperative cancel when ownership is proven, observe bounded termination, and escalate only through an independently approved managed-process stop policy. If confirmation is missing, mark inspection required; retain uncertain spend/effects and never replay. Label best-effort with possible overshoot from in-flight/hidden sends and polling delay. This is a reopening condition, not an approved activation or claim that current OMP/Herdr can do it. |

### Cumulative Usage and Cost Contract

1. For managed native sends, count each canonical journal attempt once across planning, implementation, repair, provider retry and resume, including unsuccessful and invalid responses that carried usage. Track workflow round, provider attempt and observed send separately; an open reservation is neither a measured token count nor proof of a send. Never add checkpoint compatibility counters, grouped subtotals, gateway aggregate rows or vendor reports to the journal total. Use the current respective workflow and gateway caps as pre-dispatch controls, and term them **hard local admission under the trusted native gateway**, not an exact provider bill, in-flight stop, or exact post-response limit. Plan/task token limits are admission checks; native feature overage known after settlement stops subsequent dispatch. V1 tool rounds may disable gateway retry; strict V2 may inherit its bound. Do not change retries or fallback for this stage.
2. Derive a known total from provider-reported total or mutually consistent input/output when covered. Separate nullable measured counters, coverage, derived totals, estimates and budget charges. Cache-hit input is part of prompt input; reasoning reported as a completion subset is not added to output; local context cache is unrelated. Only reconstruct disjoint categories after checking each provider's documented definitions, ranges, units and coverage. Missing or contradictory coverage makes the complete total unavailable. An unresolved or incomplete attempt retains the existing conservative charge (`max(reservation, known lower bound)` where applicable); it never becomes fabricated measured usage.
3. For a price known for the exact provider/model/rate period/currency, compute quoted usage-derived cost from disjoint units: for native DeepSeek-style input splits, `(input − cache_hit) × uncached_rate + cache_hit × cached_rate + output × output_rate`, divided by the rate unit. Require valid cache partition evidence or a known uniform input rate; no reasoning surcharge unless the provider supplies a distinct billable category with documented nonoverlap. Sum complete, same-currency costs once per canonical attempt. Unknown tariff, currency, inclusion rules, usage, or overlap makes the full cost unavailable; explicitly labeled covered subtotals may be shown without implying a complete bill. Reserve/estimate and invoice-measured amounts remain distinct. Native `wl stats` has token accounting today; no runtime pricing schedule, monetary ledger or currency cap is added here.
4. There are no managed subagents at HEAD. A future approved mediated backend must attribute all child/auxiliary/retry sends under the same native admission scope, with unique physical attempt identities; aggregate parent totals and child records must not both be billed for the same sends. Without coverage or exact attribution, report only the available external session observation, never merge it into native `wl stats`, and make full feature totals unavailable. With OMP's pinned observed `get_session_stats`, a cumulative snapshot supersedes the previous same-session snapshot; never sum repeated snapshots or the embedded `total` and its component counters. Counter decrease, identity/version change, lost observation and unknown child overlap are gaps, not zero or implicit reset. Herdr exposes no verified usage accounting. Vendor `--max-cost` can overshoot in flight and is not a shared budget.

### Requirement Evidence

Original Request work items 3–6; ADR-002/003/004/005, committed V4-01 §§2.5/3/5 and V4-02 pin and disposition. V3-07 Phase 2 and `docs/v3-readiness.md` distinguish fixture-derived totals and actual provider billing. Native budget/admission, accounting and V2 opt-in are **ALREADY COVERED** within the stated bounds. A dollar cap and shared external admission are missing; there is no approved managed external path to enforce either, so they are a runtime **NO-GO** here.

### Error Handling and Logging

Record only status/intent/stop/settlement dispositions, fixed reason codes and verified counts with coverage. On unknown dispatch or unsafe state, preserve evidence, do not release an unresolved charge, and inspect. Actual terminal `cancelled` is required to claim a feature cancelled, and active external/descendant stop is explicitly unverified. Do not persist raw RPC output, child stderr, session contents, prompt/source, credentials or unpublished IDs from probes.

### Tests and Verification

Run this lane in a private Linux network/PID namespace with the existing Python and MCP extra, read-only repo, private `HOME`/`TMPDIR`, clear environment, no provider key, and the virtualenv mounted at its original path so installed `wl` shebangs resolve. For a dirty checkout, mount a `git archive` of the baseline at the original project path and overlay the existing virtualenv read-only. Use `PYTHONDONTWRITEBYTECODE=1`, `/usr/bin:/bin`, and the resolved interpreter and executable symlink targets in the namespace. Do not install packages:

```sh
timeout 200 .venv/bin/python -m pytest -o addopts= -p no:cacheprovider -q -rs \
  tests/integration tests/adapters/mcp/test_approval.py tests/adapters/mcp/test_tools.py \
  tests/adapters/mcp/test_stdio.py tests/adapters/mcp/test_parity.py \
  tests/workflow/test_budget.py tests/providers/test_deepseek_crosslayer.py \
  tests/providers/test_deepseek_retries.py tests/metrics tests/test_cli_stats.py \
  tests/test_metrics_analytics.py tests/retrieval_dependencies/test_dev_eval.py \
  tests/benchmarks/test_workflow_context.py tests/providers/test_deepseek_packed_context.py \
  tests/workflow/test_context_expansion.py tests/workflow/test_context_lifecycle.py \
  tests/test_dependency_policy.py
```

Expected: first/retry denial and exhausted work budget cause zero additional sends/effects, native cancel/disconnect and unsafe-marker cases retain their distinct outcomes, and missing usage remains unknown. `test_cli_matches_mcp_review_workflow` uses checked-in multi-file and repair fixtures, three V1/V2 source coverage arms and `budget-v1` with zero sends and unavailable usage. Preserve strict dependency and anchor cases. Missing optional SDK in the verification environment, any required skip, timeout, failed readiness comparison, or unexplained test failure is recorded as a gate failure. A fake RPC/Herdr stop fixture is not applicable under runtime NO-GO; if reopened, require ownership-verified active cancel/descendant teardown against inert fixture children, explicit refusal and coverage gaps, no replay, and proven all-route admission before calling any cap hard.

### Acceptance Criteria

Native stop and usage guarantees are tied to actual code and passed bounded fixtures. OMP/Herdr remain absent from managed execution; no external hard guarantee, new state/ledger, data replay or token savings claim. The pinned OMP/Herdr reports and this policy are the retained sequential disposition.

## Phase Risks and Mitigations

- Rollback: this is an audit and policy record only; no runtime switch, vendor process, state or user config to revert.
- Estimated overhead: zero dispatched vendor tasks, prompts, provider calls or paid tokens ($0). The optional future monitor would add bounded local samples only; real billing, token and stop-latency overhead are unavailable.

## Phase Completion Checklist

- Keep the NO-GO and the bounded evidence receipt in `index.md`; mark Task 2 there only when verified.
