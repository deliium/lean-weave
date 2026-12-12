# Phase 1: Establish arm admission and ownership

Plan: [index.md](index.md)

Tasks: 1

Depends on: none

## Objective

Identify which workflow contrasts can actually be observed without changing execution authority or reopening a dependency's NO-GO.

## Current-Code Evidence

| Path | Contract and owner |
|---|---|
| `src/lean_weave/integration/service.py`, `workflow/session.py`, `workflow/state.py` (all paths below `src/lean_weave/` unless otherwise stated) | `FeatureService` delegates to `FeatureSession`; the native workflow owns durable feature state, budgets and worktree isolation. |
| `src/lean_weave/context/stage_package.py` and `workflow/context_lifecycle.py` | `compile_stage_package` / `require_current_stage_package` are explicit local APIs; `WorkflowContextAdapter` supplies the existing opt-in V2 workflow context. They are distinct paths. |
| `src/lean_weave/cli/commands/context.py::_packed_payload`, `tests/workflow/test_stage_context_packages.py::test_baseline_denied_target_still_returns_a_ready_pack` | Packed preview provides fragment text and provenance, not a delivery receipt. A missing dependency can coexist with `ready`. |
| `src/lean_weave/benchmark/live.py`, `docs/benchmarks.md` | Existing live preflight reserves a bounded native fixture batch. It does not admit arbitrary external clients or the held-aside workload. Do not broaden it. |
| `tests/adapters/mcp/test_opencode.py`, `docs/opencode.md`, v3-04 / v3-07 | Existing optional host tests exercise V3 projections via scripted transport. That is compatibility evidence, not a direct coding workload, comprehensive provider usage or a direct-client hard budget. |
| v4-02; v6-01 through v6-05 in `.ai-factory/plans/` | Pin and control evidence and explicit dependency dispositions. Paths and conclusions are linked from the index. |

## Files to Change

| Path | Action |
|---|---|
| `.ai-factory/plans/v6-06-e2e-benchmark/index.md` | Record only a redacted arm-admission matrix and the Task 1 checkpoint. |
| `$EVIDENCE/admission.md` | Private operator evidence, outside the checkout. Record exact locally inspected surfaces, versions, hashes and limits. No product change. |

## Task 1: Establish arm admission and ownership

### Intent

Use identical agent/provider identities where a comparison is meaningful. Keep opt-in or unavailable capabilities visible without adding routing, state or execution code.

### Implementation Steps

1. Bind the candidate commit and tree, `uv.lock` digest, Python/Git versions, OS and executable paths/digests. Recheck all five V6 decisions against code and retained tests. Verify optional tool version or pinned artifact identity from local metadata and documented, inert version/help surfaces only; do not start a service, agent or provider. Do not infer API fields from binary availability.
2. Define one stratum per eligible client, selecting OpenCode first if both qualify. A is the client's normal coding path with its ordinary repository tools and no Lean Weave material; B is the **same** client and tools plus a bounded operator-supplied result from `wl --config "$EVIDENCE/context.yaml" context build "$TASK_REQUEST" --packed --pack-level l1 --json`, run from the disposable fixture. Freeze `context.dependency_coverage.enabled: true` with the existing policy limits and explicit config digest; no user config is changed. Supply the full unchanged request. For B, require schema v2, `ready`, a complete scan, enabled and complete dependency coverage, and the frozen required anchors and dependency edges. Independently check each required path, canonical source digest and full line interval against the current fixture snapshot and exact fragment text in the material handed off. Map rows, gapped spans and matching text in another file are insufficient. Bind the checked delivery to its cell, stage and revision, verify the client accepted that material through its supported interface before the relevant effect, and recheck at Phase 3's refresh triggers. Record digests and check outcomes only. A typed insufficiency can exit zero; any missing, stale or unprovable required evidence refuses delivery. Do not expose oracle metadata, replace B with native `wl feature` or V3 review, or force the pack by adding private expected anchors to the query. If supported delivery cannot be demonstrated at preflight, B is unavailable; a refusal after a cell starts remains a trial failure.
3. C requires real revision-reproved package delivery at the registered stages **and** independently valid artifact continuation for the same feature, with attributable usage. The local compiler and native same-feature resume can be exercised separately offline; combining those observations does not instantiate C. D requires an enabled, approved hybrid policy with a frozen transition contract and the same gates; the native structured-state reference is not D. Mark both unavailable at this HEAD. Reopening either needs a separately approved change and a new preflight, not hidden wiring, disabling a guard or borrowing a V5 observation store. Treat OMP direct as separate from managed OMP; the latter stays NO-GO. Air, ACP/Herdr, V6-04 adapters and V6-05 batch runtime are not needed.
4. Preflight an existing enforceable **local** pre-dispatch cap including max output, hidden retries and descendants, request/output bounds, and proven stop/deadline plus containment. Use a scripted/no-credentials negative check for cap/kill/isolation when such a documented path exists. An advertised context limit, a timing kill alone, an SDK budget detached from the external client, or a provider-side spend notification does not prove the local cap. Hard cap absent, unsupported or unobserved for any compared arm → `UNAVAILABLE`, no dispatch. This phase assesses capability before a schedule exists. Express written authorization for the exact freeze digest is a separate Phase 2 gate and is checked in Phase 3 before launch. Never install packages or change user configuration. Phase 3 is still runnable offline.

### Required Interfaces and Contracts

`admission.md` has one row per `(client identity, requested arm)` with exact entry point, owner of edits/verification/continuation and provider calls, observed capability and usage source, effect/stop proof references, and `OFFLINE_ONLY`, `PREFLIGHT_PASS` or `UNAVAILABLE` plus a reason. `PREFLIGHT_PASS` is a capability result, never permission to start. Documentation alone cannot prove the preflight. Ordinary agents own their isolated sessions; Lean Weave owns only its native state and approvals. The operator alone owns external check authority and trial admission.

### Requirement Evidence

Original Request items 2, 5, 7–8 and Decision gate; ADR-001/002/004/005, `.ai-factory/RULES.md`, dependency dispositions in the index. Verify direct-vs-enriched matching and unavailable C/D independently of the SDK/reference lane.

### Error Handling and Logging

INFO: pinned candidate and arm dispositions; DEBUG: bounded capability names, counters and nonsecret evidence IDs; WARN: unmatched pin, missing authorization/cap/stop/usage, stale package or unavailable delivery. Do not record credentials, prompts, user configuration, reasoning text, approval material, or raw tool output in the repository.

### Tests

Use the existing no-network tests for transport-free contracts, fixed workflow context behavior and dependency policy:

```sh
timeout 90s env -u DEEPSEEK_API_KEY -u OPENAI_API_KEY -u LW_OPENCODE_SMOKE -u LW_OPENCODE_INTERACTIVE PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider -o addopts= -q -m 'not network' --basetemp "$EVIDENCE/pytest-admission" tests/integration/test_contracts.py tests/workflow/test_context_lifecycle.py tests/test_dependency_policy.py
```

The fixture must use a fresh evidence path from the index. Check a credential-free row with cap absent, one with a wrong client digest and one with `PREFLIGHT_PASS` but no approval; none can dispatch. Use the existing denied-target test to exercise `ready` with incomplete coverage. For any proposed handoff, check a known full span and negative cases for a missing line, stale digest, and correct text attached to the wrong path before considering that surface proven. No optional host launch is required for this task.

### Acceptance Criteria

The arm matrix covers A–D with exact owners and evidence links; C/D stay unavailable at the audited HEAD, and no unavailable arm can dispatch. V1/V2/default authority regressions pass or are recorded as blocking failures. Client installation or historical MCP smoke cannot create a cost-eligible row.

### Verification

Cross-check pinned arm fingerprints and status against the requirement table in the index and the Phase 1 test exit. Check that only the bundle changed in Git; inspect external evidence by digest only.

## Phase Risks and Mitigations

- A tool may start background work on normal startup. Prefer static identity checks; a missing static or inert inspection surface leaves the capability unproven.
- Rollback: discard this benchmark's provisional admission records and leave existing workflow/review controls and user configuration in place. No installed surface is activated or changed.
- Overhead budget: zero model tokens and $0; at most 90 seconds for the test command and 30 minutes of operator inventory. Record time; this setup is separate from recurring arm costs.

## Phase Completion Checklist

- Matrix and tests are tied to the actual candidate; failures or unavailability are explicit.
- Update the Task 1 checkbox only in `index.md`.
