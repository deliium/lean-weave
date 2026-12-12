# Phase 1: Bind capabilities and receipts to the execution base

Plan: [index.md](index.md)  
Tasks: 1  
Depends on: none. Committed V6-01 and V6-02 are evidence dependencies; the V4 OMP adapter is optional and remains NO-GO for managed execution.

## Objective

Freeze an attributable cohort and distinguish host continuity, structured feature continuation, and upstream prefix caching before comparing strategies.

## Current-Code Evidence

| Path | Symbols or section | Reuse/boundary |
|---|---|---|
| `src/lean_weave/workflow/session.py`, `workflow/state.py`, `integration/service.py` | `FeatureSession.resume`, `JsonCheckpointStore`, `FeatureService.resume` / `decide_review` | Same-feature recovery and trusted review already exist. A client or process change does not create a fresh feature or transfer approval. |
| `src/lean_weave/providers/deepseek.py`, `src/lean_weave/metrics/{models,jsonl,analytics}.py` | `_normalize_sdk_usage`, `normalize_usage`, `reporting_snapshot`, `aggregate_usage` | Per-attempt normalized usage, presence, charge and unresolved obligations. Use the reporting view, never a raw journal export. |
| `src/lean_weave/benchmark/{conditions,offline,results}.py` | `fixture_conditions`, `verifier_conditions`, `ScriptedTransport`, `project_attempt_evidence` | Reuse pairing, fixture and dispatch evidence. Scripted measurements are labeled offline even when fixture replies populate provider-shaped counters. |
| `tests/cli/test_feature_recovery_e2e.py`; [V6-02 execution evidence](../v6-02-artifact-memory/index.md#execution-evidence) | `test_independent_process_resume_parity_and_cost`, `test_cross_process_crash_refuses_without_replay` | Existing continuous and reconstructed host arms, timing and local estimates. No observed paid comparison. |
| [V4-02 audit](../v4-02-omp-backend-adapter/phase-01-pinned-rpc-evidence.md); [V4-09 disposition](../v4-09-release-validation/index.md) | Idle RPC probes and runtime disposition | Pinned source plus prior idle observations; no proof of complete cost capture or managed execution. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `.ai-factory/plans/v6-03-session-lifecycle/index.md` | Update in execution | Add the frozen conditions, receipt availability and evidence coverage, without adding a second progress list. |
| `tests/cli/test_feature_recovery_e2e.py`, `tests/providers/test_deepseek.py`, `tests/metrics/test_usage.py` | Read/run | Reuse existing code. No fixture, journal, or runtime edits. |

## Task 1: Freeze authoritative capability and receipt evidence

### Intent

Identify a real comparison gap before adding even a developer-only evaluator. A native no-transcript resume or an OMP session ID is insufficient evidence of an actual provider cache decision.

### Implementation Steps

1. Bind execution to `git rev-parse HEAD HEAD^{tree}` and record the dependency commit identities, runtime, lock digest, and any local diff. Re-run the cited code and receipt checks when the base differs from the index. Never silently mix staged and committed sources.
2. Freeze ordered case IDs, task/check conditions and evidence classes from the index and Phase 3 before collecting candidate outcomes. For each arm inventory existing check, retry, attribution and model data; materialize only bounded projections in private scratch. Determine which arms are executable through supported entrypoints. Compare lower-cost alternatives first: existing V6-02 receipts for reconstruction, `wl stats` / benchmark projections for accounting, and pinned agent documentation for standalone lifecycle.
3. Bind optional OMP to `v19.4.9`, source `67e3ac158b31c811b126d7e0e201ce62c60001b7`, Linux x64 SHA-256 `c75620e4733fb5d49cb2d0690c50758c2594bce64e6c30604b7adc3e9cb5c156`. If present, hash `command -v omp` without launching it. A different binary, absent pin or absent attributable receipts keeps the lane unavailable. Use the pinned [RPC docs](https://github.com/can1357/oh-my-pi/blob/67e3ac158b31c811b126d7e0e201ce62c60001b7/docs/rpc.md#open_session-payload), [session manager](https://github.com/can1357/oh-my-pi/blob/67e3ac158b31c811b126d7e0e201ce62c60001b7/packages/coding-agent/src/session/session-manager.ts), [completion adapter](https://github.com/can1357/oh-my-pi/blob/67e3ac158b31c811b126d7e0e201ce62c60001b7/packages/ai/src/providers/openai-completions.ts#L2641-L2697), and [accounting implementation](https://github.com/can1357/oh-my-pi/blob/67e3ac158b31c811b126d7e0e201ce62c60001b7/packages/ai/src/providers/openai-shared.ts#L581-L601). Native new sessions reset conversation state; resume restores saved context/model subject to admission, and fork reuses a branch of history. An in-memory session disables session-file persistence, not provider caching. Compaction, handoff and fork belong to OMP; none confers Lean Weave authority.
4. Freeze provider model/version, endpoint/route, thinking/tool settings, limits, tariff source and applicable UTC tier for any existing real cohort. Cite DeepSeek's [cache rules](https://api-docs.deepseek.com/guides/kv_cache/), [usage schema](https://api-docs.deepseek.com/api/create-chat-completion/) and [pricing](https://api-docs.deepseek.com/quick_start/pricing). Prefix matching is best effort and depends on persisted matching units; host restart, a new session ID, and source-cache eviction do not imply a provider miss. Warmth is observed from receipts, never induced by an explicit flush, cache buster or account/key switch.
5. Freeze one decision before Task 2: **reuse** if existing projections answer the scoped question; **GO for offline evaluator only** if there is a named unmet comparison, either from genuinely different policies with admissible observations or from a specific question the existing projections cannot answer on a named executable lane. Record the lane, missing output, expected decision impact, and why smaller reuse fails. **NO-GO/unavailable** if observations cannot distinguish the proposed policies and there is no other actionable question. The native host-continuity pair changes process placement, not session policy; synthetic arithmetic alone supplies no missing capability.

### Required Interfaces and Contracts

- For native attempts consume normalized `ReportingSnapshot` plus checkpoint control only from the existing owner. Within a run correlate `(feature_id, request_id, attempt_id)` to each dispatched attempt and outcome; use `attempt_ordinal` for retry position only, and keep reservation identity for consistency checks. Include failed and retried sends. Export only case/arm-local labels and counts. Keep unknown/unresolved evidence, provider-reported total, derived total, reservation charge, and estimated input distinct.
- DeepSeek prompt = hit + miss; completion includes reasoning. Lean Weave exposes the hit and total prompt, so derive miss only when both are valid and compatible; the journal does not establish a cache-write quantity. OMP's pinned OpenAI-compatible DeepSeek path normally puts uncached prompt in `input`, hits in `cacheRead` and uses zero `cacheWrite` when both native hit/miss fields and a positive miss are present without a separate write counter. Do not generalize that mapping to another route or convert a normalized zero into confirmed coverage. `reasoning` is a subset on that route. Treat OMP `get_session_stats` as cumulative; snapshots, inherited fork counts, orchestration/subagents, retry/compaction and independently exported receipts require attribution before use. `contextUsage` is an estimate. Admission, correlated turn result, quiescence, process exit, and verified feature completion are five separate facts.
- In pinned OMP, [Chat Completions cache policy](https://github.com/can1357/oh-my-pi/blob/67e3ac158b31c811b126d7e0e201ce62c60001b7/packages/ai/src/providers/openai-completions.ts#L2363-L2401) emits keys or explicit prefix breakpoints only on compatible routes under its own settings. Local history compaction changes what may be sent; a cache key, retention setting, fork or idle estimate does not prove a provider-side hit, eviction or bill.
- `src/lean_weave/benchmark/live.py` uses uncached-input/output rates to cap admission. That cap, a journal token charge, and a calculation from usage × tariff are distinct from an actual reconciled charge. Never derive a receipt tariff from today's prices for a historical run.

### Requirement Evidence

Original Request items 1–2 and Single Ownership; ADR-003/004/005 and [V4-02](../v4-02-omp-backend-adapter/index.md). Check the matched binary, absent/mismatched binary, matching complete usage, and missing/snapshot-only evidence independently.

### Error Handling and Logging

Record fixed availability/coverage codes and safe aggregate counts at INFO; DEBUG may include fixture labels, versions and digest matches. Neither launch OMP nor read user sessions, secrets, prompts, raw provider bodies, local absolute paths or approval capabilities for the report. Unknown model route, scope or pricing disqualifies the monetary comparison without dropping the run.

### Tests

Run `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider tests/metrics/test_usage.py tests/providers/test_deepseek.py tests/benchmarks/test_workflow_context.py`. Use the installed environment only, with scratch pytest output and no network model transport.

### Acceptance Criteria

Native and optional-agent receipt semantics are cited separately, each required field has provenance and known coverage, and the gate identifies precisely which comparisons can proceed. The absence of paired real receipts is visible as an evidence gap.

### Verification

The targeted suite passes or the failure is recorded; manually reconcile one packaged native fixture's receipt coverage with its dispatch source, and one absent/idle-only OMP arm with `unavailable`. There is no observed provider-cost claim.

## Phase Risks and Mitigations

- Rollback: discard private projections and remove only any erroneous execution note; no code or user-state change.
- Overhead estimate: zero new model tokens or provider cost; one local artifact hash and existing offline tests, budgeted at 60 seconds for the targeted suite.

## Phase Completion Checklist

- Record freeze, applicability, and Task 2 disposition in the index.
- Update only the index progress entry once the audit is verified.
