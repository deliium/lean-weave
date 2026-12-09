# Phase 3: Define the missing task boundary and decide whether to build

Plan: [index.md](index.md)  
Tasks: 3–4  
Depends on: Phase 1 / Task 1 and Phase 2 / Task 2; Task 4 also depends on Task 3

## Objective

Specify a client-neutral task contract only on paper and decide whether any route justifies runtime work. Close as ALREADY COVERED or audited NO-GO where warranted.

## Current-Code Evidence

| Path | Why it matters |
|---|---|
| `src/lean_weave/workflow/orchestrator.py` | `_run_tool_stage`, `_mark_patch_effect`, `_accept_review`, `_verify_stage` and `_drive` own stage dispatch, review, verified writes and final disposition. |
| `src/lean_weave/workflow/tool_loop.py`, `src/lean_weave/workflow/tools.py`, `src/lean_weave/executor/approval.py` | The existing tool loop carries ephemeral provider/tool correlation; `ToolApproval` is frozen host authority. It is not a general external-agent permission protocol. |
| `src/lean_weave/context/packer.py`, `src/lean_weave/context/packing_gateway.py`, `src/lean_weave/workflow/context_lifecycle.py` | Reuse the existing stage-scoped context and V2 provenance/wire guard; external protocol envelopes cannot substitute for revision-checked source delivery or dependency proof. |
| `src/lean_weave/providers/deepseek.py`, `src/lean_weave/workflow/budget.py`, `src/lean_weave/metrics/jsonl.py` | `WorkflowBudget.reserve` admits a workflow round. `DeepSeekProvider.complete` and `_reserve` admit each transport attempt, including a retry, through the journal. These layers constrain the same pipeline at different granularities; there is no shared third-party pre-send broker. |
| `tests/adapters/mcp/test_parity.py`, `tests/retrieval_dependencies/test_dev_eval.py`, `docs/v3-readiness.md` | Matched V3 fixture and source evidence, frozen development baseline and request/wire accounting available without live service. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `docs/v4-execution-contracts.md` | Complete during execution | Document the gap-only contract, owner mapping, offline evidence, cost model and final dispositions. |
| `tests/adapters/mcp/test_parity.py`, `tests/retrieval_dependencies/test_dev_eval.py`, `tests/benchmarks/test_workflow_context.py` | Read and run | Preserve existing matched and retrieval gates; no amended expectations. |
| `tests/workflow/test_budget.py`, `tests/providers/test_deepseek_crosslayer.py`, `tests/providers/test_deepseek_retries.py` | Read and run | Reproduce workflow overage, persisted cross-stage admission and per-transport-attempt denial through existing offline mocks. |

## Task 3: Specify the missing execution contract on paper

### Intent

Draw the smallest viable line between a supervised external task and an existing V3 feature. There is no runnable V4 API, flag, dependency, or schema migration in this plan.

### Implementation Steps and Required Interfaces

1. Reuse the native `FeatureState` task ID, feature ID, stage, existing context bundle/proofs, active authority and operation IDs. Add only the following conceptual private types to the audit document; these are Lean Weave names, not mappings inferred from a vendor protocol. They must not be added to `FeatureService` v1.

   | Conceptual type | Required data and meaning |
   |---|---|
   | `BackendIdentity` / `AgentSessionRef` | Host-selected backend kind, observed build/version and protocol revision; per-process instance ID and one opaque backend-owned handle. Ref is absent before allocation, expires on process exit unless explicitly proven reconnectable, and has no ability to locate or authorize a feature. |
   | `TaskInvocation` | Strict `contract_version: Literal[1]`, host-generated invocation ID and request digest, existing feature ID, current approved task ID and stage (`implement` or `retry`), host-only immutable provenance binding (workspace identity, pinned HEAD, existing plan/approval authority digest, checked context/receipt digest), existing bounded task-context projection, trusted operation permissions by reference, and finite host-selected timeout in milliseconds converted to a monotonic deadline. No route ID, credentials, raw token, arbitrary argv/path, provider selection or self-asserted authority is accepted from a backend. |
   | `TaskCompletion` | Versioned host-owned projection with invocation correlation and immutable binding, optional session ref and a closed outcome (`returned`, `refused`, `cancelled`, `timed_out`, `outcome_uncertain`, `backend_error`). An untrusted backend can acknowledge receipt or report an observation; it cannot assign a `TaskCompletion` outcome. `returned` acknowledges delivery only. Python owns the effect and verification decision. |
   | `ToolEvent` / approval mapping | `requested` carries a bounded correlation within the invocation and a candidate tool name; that correlation is not an operation ID. `denied` is a host response with fixed reason. `applied` is an observation from the trusted executor/effect guard using the existing host-issued operation ID. Args go through current tool schemas and remain live only. Absent/stale authority refuses dispatch. Present the existing review flow only if a gate is already actionable; an external event cannot create, consume or replace it. `ControlRecord` guards current effects; it is not a historical per-operation event ledger or a replay cache. |
   | `UsageObservation` | Invocation correlation and existing journal attempt ID when proved; provenance (`existing_gateway`, `backend_reported`, `unavailable`); granularity (`attempt`, `session_total`); nullable reported counters and currency-qualified cost where known. For a known gateway attempt, reference its single journal entry. For third-party observations, retain their granularity and source, never coerce session aggregates to attempts or add repeated snapshots, never mutate budget/checkpoint counters, and distinguish unknown from measured zero. |

2. Apply existing scoped task/tool size caps, strict types and closed enums. Construct the request digest from the approved task, bound provenance, grants by reference and timeout policy in the trusted host; never take a peer's digest as authority. Revalidate current workspace, task and authority before every dispatch and re-prove the relevant context/revision at delivery and effect admission. Do not transfer the native provider's wire guard to an unrelated vendor message and claim equivalent source delivery.
3. Model outcomes under the existing workflow lease, without a persistent invocation store:

   | Observation | Private disposition and permitted next action |
   |---|---|
   | Unsupported version, changed digest, invalid task/grant, stale authority, or refused context before dispatch | Refuse; zero sends and effects. No implicit review or profile fallback. |
   | Same identity and digest during active dispatch | Lookup or busy; do not dispatch again. A completed result can be returned only while the trusted host still holds that exact result and authority is revalidated. The same opaque ID after host loss is not a resume token. |
   | Timeout before dispatch, or verified teardown after dispatch and reconciled effects | Report timeout (or cancel if driven by authorized cancellation and teardown was confirmed). A tool effect may still have been applied; only the host's checkpoint/verification evidence can resolve it. Task outcomes never write a terminal feature status by themselves. |
   | EOF, abort acknowledgment with unproved termination, lost outcome, or late result after deadline/authority loss | Stop admitting new effects and ignore late peer data for control. Report `outcome_uncertain` if a send/write could still be active or its outcome is unproven. Under existing lease/recovery rules inspect `ControlRecord.pending_effect`/`applied_effect`, routing/cancel marker, actual admitted worktree revision and gateway journal reservation. Preserve charges and escalate to `inspection_required` when unresolved; no blind retry, reap-by-name or silent native fallback. |

4. Document allowed combinations:

   | Combination | Authority and failure behavior | Verification scenario |
   |---|---|---|
   | Native Python / V1 or explicit V2 | Existing leases, budgets, effect guard, verification and retry; unchanged. | Matched multi-file V1/V2 and retry fixtures; compare source blocks at or before first patch. |
   | External MCP caller / read-only or review-start grants | Feature still executes natively. Read denial is fixed; review must precede mutation; client disconnect is not cancel. | Existing scope, replay, rejected approval, PTY and disconnect tests. |
   | Supervised external execution / future opt-in only | Engine owns its session; `FeatureSession` owns the feature, `WorktreeManager` owns checkout and routing, trusted executor owns writes, and a trusted human owns approvals. Supervisor may observe/interrupt a process but has no feature authority. No bypass of existing tool and provider paths; `cancel_requested` is nonterminal until verified; no direct workspace access for the backend that can bypass grants. | Before any future GO: deny stale scope, unapproved write, duplicate action, interrupted child, and invalid source/receipt without effects or new sends. |
   | Unsupervised third-party execution | Separate operator activity, outside authoritative Lean Weave worktree/tool/ledger; no `FeatureResult` adoption, no shared budget or effects. Do not start it from this pipeline. | Assert it cannot acquire a workflow route, grant, approval or authoritative ledger entry through the proposed boundary. |

### Error Handling and Logging

Document denial/disconnect/stale/timeout as different observations. On uncertain interruption hold authority until reconciliation; process-exit or pane state is no terminal feature evidence. Log fixed outcome, selected backend version, event counts and timing at DEBUG; redact prompts, patches, paths, tokens, raw output and vendor IDs. No new runtime log sink.

### Tests and Verification

Use the existing schema/denial tests from Phase 1 and the real packaged `multi_file_feature`/`verify_then_repair` manifests exercised by `tests/adapters/mcp/test_parity.py`. Walk the proposed mappings against pending, denied, successful, interrupted and budget-denied observations. For source attribution require the same send to contain both approved relative path and matching source bytes/proof, no later than the first patch; use the existing mismatched-bytes and later-send negatives. Review the outcome table against a duplicate while active, late success after deadline, confirmed patch without a terminal result, and stale/grant-mismatched second dispatch. These are paper contract checks, not evidence of external runtime behavior; keep them as negative tests for a separately approved runtime plan.

### Acceptance Criteria

Every proposed field either addresses an actual V3 gap or directly references existing state. No second lifecycle, approval gate, worktree, usage account, provider loop or persistent job identity is needed to describe the boundary.

## Task 4: Record build-versus-integrate and budget decisions

### Intent and Implementation Steps

1. Compare all alternatives against the same native fixture and report control round trips separately from model calls. Use the following starting dispositions, overridable only by new cited evidence and separate owner approval before code:

   | Option | Decision | Increment over in-process Python |
   |---|---|---|
   | Current Python | **GO / REUSE**. Existing native execution and V3 controls satisfy this baseline. | Zero new calls/context. Historical matched `multi-v1` fixture: five scripted sends and 70 scripted tokens, not production usage. |
   | Existing MCP client integration | **ALREADY COVERED** for feature control; **NO-GO** as a task execution replacement. No OMP-specific Lean Weave adapter. To claim OMP host compatibility, prove the installed client against the exact `wl mcp serve` version with scoped mock workspaces and grants. | Historical reviewed `multi-v1` start session: 7 requests = 2 setup + 5 operations; 2,373 request + 12,429 reply = 14,802 wire bytes plus separate PTY exchange. Zero added Lean Weave sends. Client-model sends, injected tool catalog and projected results are separate; no host-model tokens reported from wire bytes. |
   | Direct OMP RPC / CLI / SDK | **NO-GO** as executor. RPC is the best observed structured candidate, CLI print lacks a proven complete control/event contract, SDK unverified. Missing license/source binding, enforceable tool/provider mediation, active cancellation/descendant teardown and source provenance parity. | Planning model for one cold task: 1 ready event + 1 submit + 1 status + 1 usage round trip; `+1` for cancel when needed, plus unbounded native event volume until explicitly capped. CLI print substitutes one spawn/result exchange, with weaker observation. One actual external model turn would require ≥1 send, with unknown tool/retry sends; net sends versus native stage replacement = external sends − displaced native sends. |
   | Native worker | **NO-GO / redundant**. No verified concurrency, remote/durable execution or isolation gap that the existing session cannot satisfy. | A hypothetical same-engine subprocess adds a spawn/hand-off and result receipt per task; zero incremental model calls/context if it carries the same projection, plus process/lease complexity. |
   | Herdr supervision/bridge | **NO-GO** for a product bridge; manual optional supervision is already separate. A pane is not a verified worktree, approval channel or spend broker. Missing licence, stable agent identity/reconnect evidence, active cancellation/descendant proof and a concrete operator need. | Illustrative overhead on top of the agent: 1 start + 1 wait + 1 snapshot/result observation, plus polling/reconnect if needed; zero added model sends if used only as terminal supervision. Text fed back into a model would be extra context and is not in scope. |
   | ACP | **NO-GO**. OMP's observed handshake is in the opposite role from a Lean Weave client adapter. No ACP-only gap over MCP, end-to-end version/role/denial parity, or separate activation plan under ADR-005. | At least 1 initialize + 1 session operation + 1 prompt operation for a hypothetical fresh session; updates and tool exchanges extra. No model call at initialize; active execution overhead unknown. |

2. Quantify an illustrative OMP **input** overhead without claiming savings: observed idle `contextUsage.tokens=2631` was a local estimate with tool discovery disabled and no user task. Under an explicit sizing example of 512 bytes of metadata + 4,096 bytes of approved input at 4 bytes/token, the first input would be about `2631 + (512+4096)/4 = 3783` tokens; a native arm reusing the same 4,096 input bytes would have a shared ~1,024-token component, leaving ~2,759 tokens **before subtracting native instructions and before adding any OMP tools/history**. Neither the proxy conversion nor this subtraction measures actual upstream billing. For priced scenarios only use provider-measured `Δuncached × rate + Δcached × rate + Δoutput × rate`, in corresponding units; unknown counts/rates mean unavailable, zero expense for offline probes. Track tool framing, repeated context, completion/reasoning and retries independently.
3. Record the budget gate: a workflow round can drive several provider attempts. Compare admitted workflow rounds, actual transport sends and settled/reserved journal attempts as separate units; never add the workflow and journal token totals together. An external engine can enforce the shared admission budget **only** if every model send/retry/subagent/auxiliary route is forced through the existing trusted reservations, verified settlement and caps, with no bypass credentials or alternate provider route. For any future candidate require a fake transport to prove initial denial and retry denial make zero new sends, and that losing the completion does not release an unverified charge. Even this is admission policy, not an exact provider bill. Without such control, external usage is advisory or unavailable (e.g. aggregate OMP stats); `--max-cost` is an OMP-local cutoff with possible overshoot. Herdr, MCP and ACP alone cannot enforce a shared cap. Refuse hard-budget workflows for those backends.
4. Document the evidence required to reopen each decision: for OMP executor, licensed version-bound source plus an offline fake-transport test of tool/provider mediation, no bypass, source parity and active cancel/descendant teardown; for Herdr, a concrete supervision gap and same-version evidence of stable session identity, reconnect and verified stop against an inert child without checkout authority; for a native worker, a named local V3 lifecycle/isolation requirement with a failing native fixture and a plan that can preserve existing leases, effects and recovery; for ACP, a named client/workflow that MCP cannot serve, actual role/version overlap, an offline v1 service allow/deny parity check, and separate ADR-005 activation approval. Successful discovery alone meets none of these reopening bars.
5. Finish `docs/v4-execution-contracts.md` with source/test links, evidence grades, per-option blockers and dispositions. Once required baseline/compatibility and V2 parity lanes pass, documented missing optional capabilities can close their rows as NO-GO. Preserve ascending numeric V4 order; runtime authorization requires a separately approved plan and a demonstrated gap.

### Error Handling and Logging

Use fixed decision categories; report unavailable telemetry and confidence qualifiers. DEBUG record operation/attempt counts, bytes and source-proof matches; INFO record test status and decisions. Redact raw prompts, provider credentials, captured panes, and account pricing details. If test isolation or parity fails, leave readiness open and investigate before any GO; do not edit gates.

### Offline Test Environment and Verification

Keep all phases' test lanes credential-free and network-isolated. Scratch cache ancestors must satisfy `src/lean_weave/code_index/identity.py::_check_ancestors`, including `/` inside the namespace. Run the commands below inside a Bubblewrap private filesystem root (`--unshare-net --die-with-parent --clearenv`; use read-only `/usr`, `/etc`, checkout and installed Python runtime binds, `/bin` and library symlinks from the host layout, `/dev`, `/proc`, and private tmpfs `/tmp`). Set `PATH=/usr/bin:/bin`, `HOME=/tmp/home`, `TMPDIR=/tmp/opencode`, `LC_ALL=C.UTF-8` and `PYTHONDONTWRITEBYTECODE=1`; create both scratch directories, then set sandbox `/tmp` and `/tmp/opencode` to `0755`. Set the working directory to the source checkout within the namespace. The audited host used the installed runtime bind `/home/deliium/.local/share/uv/python` at the same absolute path as `.venv/bin/python` expects. Do not change host directory modes or use the host root as `/`. If the available sandbox cannot provide these properties, mark the affected lane `UNVERIFIED`.

```sh
timeout 180 .venv/bin/python -m pytest -o addopts= -p no:cacheprovider -q -rs tests/adapters/mcp/test_parity.py tests/retrieval_dependencies/test_dev_eval.py tests/benchmarks/test_workflow_context.py
timeout 75 .venv/bin/python -m pytest -o addopts= -p no:cacheprovider -q -rs tests/workflow/test_budget.py tests/providers/test_deepseek_crosslayer.py tests/providers/test_deepseek_retries.py
```

Check native/MCP fixture outcomes, unchanged approvals/worktree effects and send counts, required dependency/anchor delivery before the first patch, and rejection of mismatched/late content. Plan-document checks establish requirement coverage; fixture and development benchmark results establish internal engineering evidence for the named revision only. They do not establish live-provider cost, token savings, independently certified holdout results, or formal V2 release readiness. Keep `benchmarks/release_evidence.py`, blind capture/score helpers and `docs/v2-release-evidence.md` unchanged.

For accounting, cite `test_feature_budget_refusal_and_known_overage_stop_before_tools`, `test_restart_then_different_stage_denied_before_transport` and `test_budget_denies_retry_send` by outcome. The relevant refusal test must demonstrate exactly which unit was denied (workflow round or wire attempt), unchanged tool effects when denied, and no extra transport send beyond previously admitted attempts.

### Acceptance Criteria

All six alternatives have explicit dispositions; every missing prerequisite has a falsifiable reopening condition. A documented NO-GO satisfies V4-01 only after the existing offline contract and parity gates pass and the limitations are recorded.

## Phase Risks and Mitigations

- Avoid comparing wire bytes, tokenizer estimates and billed usage as interchangeable quantities.
- **Rollback:** remove only the newly written audit documentation if rejected; no public schema, lifecycle, provider, worktree or settings change to undo. Runtime rollback of a future adapter must be independently tested.
- **Overhead:** audit implementation adds zero runtime calls/context/cost. Estimates above are hypothetical alternatives and matching V3 evidence is scripted.

## Phase Completion Checklist

- Verify the gap-only mapping and disposition against source and the bounded offline tests.
- Update Tasks 3 and 4 only in `index.md` once verified.
