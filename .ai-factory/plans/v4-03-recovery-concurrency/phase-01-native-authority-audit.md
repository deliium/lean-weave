# Phase 1: Audit native recovery and ownership

Plan: [index.md](index.md)  
Tasks: 1  
Depends on: V4-01 committed audit and V4-02 final NO-GO; verified scoped V3 behavior.

## Objective

Establish the current authority and its failure boundaries before proposing changes. Record one reproduced defect separately from existing conservative recovery and unverified edge cases.

## Current-Code Evidence

| Path and interface | Current behavior |
|---|---|
| `src/lean_weave/contracts/state_store.py::StateStore`, `src/lean_weave/workflow/state.py::{JsonCheckpointStore,ControlRecord}` | Public load/save only. Private envelope stores `FeatureState` and controls together, checks identity/version/shape, locks per write and file-fsyncs before rename; directory fsync is best effort. No general CAS or exactly-once side effect guarantee. |
| `src/lean_weave/workflow/{session,orchestrator,lifecycle}.py` | `FeatureSession.start/resume` holds the run lease across execution. `MinimalWorkflowOrchestrator.resume` blocks unresolved effects and uncertain continuation; known interruptions can restore `ContinuationCursor`. `_accept_review` durably consumes a bound gate before effects. `_begin_check_effect` / `_verify_stage` persist a guard before approved check dispatch and normally checkpoint outcome and guard removal together. |
| `src/lean_weave/workflow/{tools,tool_loop,orchestrator}.py` | Real defect: `_clear_effect` mutates in-memory guards before saving; `_apply_patch` swallows a confirmation exception and returns ordinary `committed`; `run_tool_loop` continues unless `unconfirmed`. |
| `src/lean_weave/worktree/{manager,registry,git}.py` | Allocation lease is Git-common-dir-scoped; feature lease serializes start/resume/cleanup per route. Provisioning creates a dedicated managed checkout; adoption checks candidates and scans routes for duplicate targets. `write_routing` is atomic but can report uncertain durability after replacement. A freed lease is not proof that a Git/check child exited. |
| `src/lean_weave/integration/service.py::{FeatureService,candidate_feature_id,request_digest}`, `src/lean_weave/workflow/session.py::FeatureSession.cancel` | Service scopes are host-issued and revalidated against checkout identity. Same normalized digest and scoped key return original route, changed digest conflicts; no replay dispatch. Active cancel writes intent, idle safe cancel can settle under lease; uncertain state remains for inspection. |
| `src/lean_weave/adapters/mcp/{stdio,tools,approval}.py` | SDK pinned in `pyproject.toml`/`uv.lock` to `mcp==2.3.0`; bounded synchronous projection, independent terminal human approval. EOF, transport cancellation and watchdog expiry differ from a durable feature cancel. |
| `src/lean_weave/workflow/{budget,tool_loop}.py`, `src/lean_weave/providers/deepseek.py::DeepSeekProvider.complete`, `src/lean_weave/metrics/jsonl.py::JsonlMetricsCollector` | Persist workflow debit before dispatch; journal reserves each gateway attempt (including retries) before transport. Open reservations count conservatively, and conflicting settlement fails closed. Workflow rounds and journal attempts are separate units; no direct durable join from every workflow operation to every gateway attempt. |
| `src/lean_weave/app.py`, `src/lean_weave/config/models.py::ContextConfig`, `src/lean_weave/workflow/context_lifecycle.py`, `src/lean_weave/context/packing_gateway.py` | V1 default; opt-in V2 scoped retrieval, packer, code index/map, cache and source delivery checks. `create_orchestrator` keeps one driver. |

## Files to Change

| Path | Action |
|---|---|
| `.ai-factory/plans/v4-03-recovery-concurrency/phase-01-native-authority-audit.md` | Record the audit and bounded reproducer. |
| `.ai-factory/plans/v4-03-recovery-concurrency/index.md` | Record revision, test receipt and Task 1 state. |

## Task 1: Audit and reproduce native recovery behavior

### Intent

Reuse stable V1/V3 controls and identify any boundary where an uncertain effect actually causes more dispatch.

### Implementation Steps

1. Compare clean executable HEAD with the committed V3-02 through V3-07 completion records and ADR-001 through ADR-005. V3-04 has OpenCode reconnect evidence; V3-05 and V3-07 preserve the real Air UI as unverified. Deferred `v3-01-langgraph-orchestrator` grants no authority. Read V4-01/V4-02 dispositions before classifying vendor behavior.
2. Trace start/admission, lease ownership, review, each guarded dispatch, checkpoint and cancel. Distinguish source-scoped service authority from legacy repository-local CLI routing. Same key in independent repositories or different source checkouts is not a shared identity; siblings share an allocation lock even though their keyed candidates differ. Existing admission rejects competing starts and duplicate registered targets under normal trusted-route operation. There is no multi-writer policy. A changed route, ambiguous ownership or suspect checkout must not authorize a second owner.
3. Reproduce the patch fault with `tests/workflow/test_orchestrator.py` fixtures: check in-memory control for the first `applied_effect` on `store.save_checkpoint`, confirm the on-disk checkpoint still has its original `pending_effect`, and raise a one-shot `StateError` before publishing confirmation. The previous turn uses the actual approved exact patch of `src/a.py` from `value = 1` to `value = 2`, with matching revision; script plan, one patch turn and a spare final response with `MockLLMProvider`, and a passing `ScriptedRunner`. HEAD observed the edited file, three total provider rounds (`plan`, patch request, extra round), one verification run and stage `done`. A safe result requires stopping at the patch turn. This run used an inline, 20-second scratch probe, no persistent test source and no provider network.

### Required Interfaces and Contracts

No API edits in this phase. Supported native entry points remain `lean_weave:main`, `wl` and synchronous `FeatureService` v1. A checkpoint, routing record or journal entry owns only its existing domain. Do not report lost acknowledgement as no effect, replay an open attempt, conflate cancellation intent and process termination, or permit a second writer because a process appears idle.

### Requirement Evidence

Original Request work items 1, 3, 5 and 6; `.ai-factory/RULES.md`; ADR-001/002/003/004/005; `docs/integration-api.md` (Review / Resume and cancel) and `docs/v4-execution-contracts.md` §§2 and 4. Provisioning can stop after actual Git add but before READY, READY can lack a first checkpoint, and cleanup can stop after Git removal but before tombstone. HEAD does not auto-repair those cases. `adopt` performs some validation before allocation and its occupancy scan skips unreadable routes; do not infer a global lock on arbitrary paths or strong revalidation of corrupt routes. Cleanup checks terminal stage and `pending_effect`; it is not proof that every other uncertain effect is absent. See the [Phase 4 fault matrix](phase-04-fault-and-compatibility-gates.md#requirement-evidence); no speculative auto-repair is scheduled.

### Error Handling and Logging

INFO: HEAD, tested lane and observed outcome. DEBUG: fixed reason codes and counts. For missing required test prerequisites, timeout or failure, record the gap and do not claim that lane passed. Do not publish source, absolute managed paths, tokens, raw prompts, credentials or state files.

### Tests and Verification

Run with already installed Python and MCP extra, private Bubblewrap root (`--unshare-net --unshare-pid --die-with-parent --clearenv`), read-only repository, standard `/usr` and its `/bin`, `/lib`, `/lib64` mappings, and resolved uv interpreter plus its venv-target symlink. Mount private 0755 `/tmp` and `/tmp/opencode`, set `HOME=/tmp/home`, `TMPDIR=/tmp/opencode`, `PATH=/usr/bin:/bin`, `LC_ALL=C.UTF-8`, `PYTHONDONTWRITEBYTECODE=1`. From the checkout in that namespace:

```sh
timeout 200 .venv/bin/python -m pytest -o addopts= -p no:cacheprovider -q -rs \
  tests/workflow/test_state.py tests/workflow/test_session.py \
  tests/workflow/test_orchestrator.py tests/workflow/test_budget.py tests/worktree \
  tests/cli/test_feature_recovery_e2e.py tests/cli/test_feature_isolation_e2e.py \
  tests/integration tests/adapters/mcp/test_stdio.py tests/adapters/mcp/test_approval.py \
  tests/adapters/mcp/test_parity.py tests/providers/test_deepseek_crosslayer.py \
  tests/providers/test_deepseek_retries.py tests/retrieval_dependencies/test_dev_eval.py \
  tests/benchmarks/test_workflow_context.py tests/test_dependency_policy.py
```

Evidence includes the checked-in MCP hard-kill/keyed-reconnect fixture, approval consumption and active/idle cancel fixtures, native continuation and verification checkpoint fixtures, and real local Git fixtures. `test_competing_starts_launch_at_most_one_workflow` uses threads; the hard-kill fixture kills during a provider request, not Git provisioning. `test_cleanup_restarts_after_archival_before_removal` covers before Git removal, not after. Do not claim those boundaries received equivalent process tests. V2 dependency and anchor checks are internal regressions only.

### Acceptance Criteria

Current native contracts, coverage limitations, V4 dependencies and the reproduced post-edit bug are explicit. A bounded baseline with zero required skips is the expected compatibility receipt. The reproduced fault is the only approved candidate proposed for production changes by this plan.

## Phase Risks and Mitigations

- Rollback: the audit adds only its plan records; sandbox teardown discards all fixture states. No checkout edits, state migrations, package changes or vendor processes.
- Overhead: the one fault reproduction used three mock-provider rounds and one scripted verification, zero live provider calls, zero paid tokens and $0 external cost. Test fixture counters are not real benchmark evidence.

## Phase Completion Checklist

- Bind audit and test receipts to HEAD and record gaps explicitly.
- Update Task 1 only in `index.md`.
