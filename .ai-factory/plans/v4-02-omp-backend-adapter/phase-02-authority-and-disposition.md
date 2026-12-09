# Phase 2: Reconcile current authority and close the adapter gate

Plan: [index.md](index.md)  
Tasks: 2  
Depends on: Phase 1 / Task 1, V4-01's same-HEAD disposition, and verified scoped V3 behavior. The local V4-01 artifacts record a NO-GO; they do not establish separate approval for runtime work.

## Objective

Decide whether the extra executor is justified and authorized. Preserve a durable stage report and test disposition without adding a runtime surface.

## Current-Code Evidence

| Path | Symbols and overlap |
|---|---|
| `src/lean_weave/integration/contracts.py`, `integration/service.py`, `worktree/manager.py` (under `src/lean_weave/`) | `API_VERSION = 1`, `FeatureService`, `WorkspaceScope`, `start`, `review_challenge`, `decide_review`, `resume`, `cancel`; `create_keyed`, `lease_scoped`, `publish_cancel_scoped`. The admission key, worktree scope and cancellation marker already have owners. No external task invocation API. |
| `src/lean_weave/workflow/session.py`, `workflow/orchestrator.py`, `workflow/state.py`, `workflow/results.py`, `schemas/models.py`, `contracts/state_store.py` (under `src/lean_weave/`) | `FeatureSession`, `WorkflowOrchestrator`, `JsonCheckpointStore`, `ControlRecord.pending_effect` / `applied_effect`, `project_result`, `FeatureState`, `StateStore`. Existing lifecycle, retry and verification remain authoritative. |
| `src/lean_weave/executor/approval.py`, `workflow/tools.py`, `adapters/mcp/tools.py`, `adapters/mcp/approval.py` (under `src/lean_weave/`) | `ToolApproval`, fixed tool names, approved patch/check paths, `ToolRegistry` and separate terminal decision. A host-tool callback is a request, and an OMP dialog cannot replace worktree/tool authority or single-use review. |
| `src/lean_weave/workflow/budget.py`, `providers/deepseek.py`, `metrics/jsonl.py`, `workflow/stats.py` (under `src/lean_weave/`) | Workflow reservations, `DeepSeekProvider._reserve` per attempt, `JsonlMetricsCollector` and read-only analytics. OMP-local sends and aggregates have no proved mapping to these reservations. |
| `src/lean_weave/config/models.py`, `app.py`, `workflow/context_lifecycle.py`, `context/packer.py`, `context/packing_gateway.py` (under `src/lean_weave/`) | `workflow_mode = "v1"`, opt-in context builders and V2 cache/index/retrieval seams, `WorkflowContextAdapter`, `ContextPacker`, and the native provider guard. Presence in an OMP input frame does not prove provider-visible delivery. |
| `docs/v3-readiness.md`, `.ai-factory/plans/v3-02-integration-api/index.md` through `.ai-factory/plans/v3-07-e2e-validation/index.md` | Completed V3 service, MCP, OpenCode, PyCharm/Air documentation, client security and parity plans. The Air settings path was tested via SDK; live Air and production-provider behavior were outside the verified scope. `v3-01-langgraph-orchestrator` remains deferred. |

## Files to Change

| Path | Action |
|---|---|
| `.ai-factory/plans/v4-02-omp-backend-adapter/phase-02-authority-and-disposition.md` | Preserve the decision evidence and reopening criteria as the stage report, with the verification receipt in the index. |
| `.ai-factory/plans/v4-02-omp-backend-adapter/index.md` | Record the decision, verification disposition and task progress. |

## Task 2: Record the evidence-backed runtime NO-GO

### Intent

Close the ordered stage with the smallest supported result: current native execution and V3 controls serve the established workflow; there is a missing external executor contract, but no verified operator need or authorized safe activation to justify building it.

### Implementation Steps

1. Bind the source and tests to the HEAD in the index. Compare `git diff --stat bcdb0f6..HEAD` and tracked status to the historical V3 receipts. The V4-01 audit was committed during planning; confirm the commit contains only the audit and plan files, and cite it as the prerequisite disposition, without inferring runtime approval.
2. Run the bounded existing tests below. Classify the optional Air and live-provider cases separately. Preserve the existing matched `multi_file_feature` and `verify_then_repair` fixture checks rather than substituting a pretend OMP run.
3. Record **NO-GO** for direct execution (RPC, print CLI or embedded SDK), **ALREADY COVERED** for the Lean Weave MCP feature-control surface, and **unverified** for OMP-host interoperability with that surface. Prefer structured cross-process RPC over embedding only if the gate is reopened. Keep manual OMP CLI outside Lean Weave managed execution; do not import its outputs as workflow results.

### Required Interfaces and Contracts

`FeatureService` v1, native state, tool authority, public DTOs, routing, and journals stay intact. V4-01's `TaskInvocation`, `TaskCompletion`, `ToolEvent` and `UsageObservation` are conceptual private types, with no installed interface to implement against. Absence of OMP is a no-op: zero detection, spawn, config, dependency, or API consequences on current entry points. Existing V1 remains default/fallback and V2 stays opt-in. No implicit retry or fallback from a possibly applied external effect is permissible if a later stage is approved.

### Requirement Evidence and Reopening Criteria

These gates are acceptance criteria for a separately approved reopening, not work scheduled by this NO-GO:

| Gate | Required observation before GO |
|---|---|
| Authority and value | Show a named use case that current CLI/`FeatureService`/MCP cannot satisfy, approved V4-01 successor disposition and a reviewed private integration seam. No duplicate worker, session registry, retry policy or lifecycle. |
| Identity, idempotency and worktree | With one reviewed task and one isolated process, bind exact nonreused request IDs and one opaque session handle to existing scoped feature/task identity, request digest and pinned checkout. Fake or stale session, source-root mismatch, duplicate active request, changed digest, foreign routing and command errors must not spawn an extra dispatch, approve a write or emit success. Revalidate scope and effects through existing lease and approval paths. |
| Approval and tools | Offline test that native built-ins, direct writes, unapproved subprocesses and alternate tool routes cannot bypass the approved executor. Host tool calls use existing `ToolApproval`; human review stays bound through the trusted decision channel. With no authorized human channel, reject interactive requests and forms with no auto-answer or implied consent. |
| Settlement and bounded I/O | Fake RPC must cover handshake, response/event types, split/malformed/oversize frames, wrong and duplicate IDs, bounded stdout/stderr, hard monotonic deadline, tool refusals, timeout and clean versus premature EOF. Admission, `agent_end`, an abort acknowledgement, disconnect and process exit alone cannot be success. Test active stop with descendant teardown and effect/charge reconciliation on the pinned real binary using an offline mock route. If effects cannot be reconciled, report `outcome_uncertain` and require inspection; no blind retry. |
| Accounting and source parity | Prove all sends including retries, subagents and auxiliary routes are mediated if shared hard budgets are requested; otherwise refuse a hard-budget run and describe any approved external counters as monitor-only. Preserve provenance, units and granularity, do not add retry/parent/child/cache snapshots to totals that already include them, and keep estimated and unknown separate from measured counters. Deliver approved task context, path/revision provenance and acceptance criteria with existing caps and reproof. Avoid copying instructions already discovered by the approved agent policy; prove matching approved path and bytes reached the provider before or at first effect, including anchor/dependency negatives. |
| Live evidence | One smoke only with express authorization. A separate approved benchmark pairs baseline OMP against OMP plus the Lean Weave context projection using the same pinned task checkout, model, settings, approval scope and acceptance oracle. Record accepted output, first-effect source proof, provider-reported uncached/cached/output/reasoning usage where offered, attempts including retries, tool effects, latency and unknowns separately. Compare billed spend only when rates and measured units match. |

### Error Handling and Logging

Report lane outcome and audited revisions at INFO; use DEBUG only for version, counts and fixed reason codes. Never retain raw vendor messages, HTML, transcript, source bytes, credentials or unchecked stderr in the report. A required V3 regression or skip blocks a verified V3 receipt; an optional OMP real-turn check remains `NOT EVALUATED`. If a runtime gate is unproved, retain NO-GO.

### Tests and Verification

Use already installed Python and MCP SDK, a network-isolated private Bubblewrap root, read-only checkout/runtime and a sanitized environment. Set `HOME=/tmp/home`, `TMPDIR=/tmp/opencode`, `PATH=/usr/bin:/bin`, `LC_ALL=C.UTF-8`, and `PYTHONDONTWRITEBYTECODE=1`; private `/tmp` and `/tmp/opencode` must satisfy the existing cache ancestor check (0755 in the sandbox). Use the existing V4-01 §2.5 lanes as additional prior evidence. The scoped V4-02 rerun is:

```sh
timeout 180 .venv/bin/python -m pytest -o addopts= -p no:cacheprovider -q -rs \
  tests/integration tests/adapters/mcp/test_tools.py tests/adapters/mcp/test_approval.py \
  tests/adapters/mcp/test_stdio.py tests/adapters/mcp/test_parity.py tests/test_dependency_policy.py \
  tests/workflow/test_budget.py tests/providers/test_deepseek_crosslayer.py \
  tests/providers/test_deepseek_retries.py tests/retrieval_dependencies/test_dev_eval.py \
  tests/benchmarks/test_workflow_context.py
```

This checks native service/worktree admission and denial, approval and transport parity, provider accounting, dependency/anchor gates, and V2 fallback. No OMP adapter exists to subject to a fake RPC fixture; its fixture acceptance remains conditional on reopening. See the result in `index.md`. No live smoke or paid comparison was authorized or run.

### Acceptance Criteria

The document distinguishes a verified runtime NO-GO from a missing plan or unfinished implementation. Every proposed behavior either reuses an existing owner or has an explicit evidence gate; no new runtime paths or pending fabricated tasks. Required V3 compatibility evidence is attributed to the audited source and optional checks are clearly identified.

## Phase Risks and Mitigations

- Rollback: only this phase and its index are added for the disposition. If withdrawn, remove only this new bundle with explicit approval; no config, worktree, journal, checkpoint or schema migration.
- Overhead: zero new model calls, provider context, tool framing or billable cost for this phase. For a future sizing example only, 4,096 bytes of task context and 512 bytes of metadata at 4 bytes/token would add about 1,152 local-estimate input tokens before tool instructions, retries or duplicate context; OMP's idle 2,631-token estimate is a separate component. One modeled RPC turn would need a readiness event, state lookup, submit/admission and completion, plus optional usage and cancellation exchanges. Neither framing nor local estimates predict billed cost or savings; incremental cost and iteration counts remain unknown.

## Phase Completion Checklist

- Record current source overlap, scoped test disposition, and the reasons and thresholds for reopening.
- Record Task 2 progress only in `index.md`; retain the phase as the stage report.
