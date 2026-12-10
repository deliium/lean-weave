# Phase 2: Compare process reliability and cost

Plan: [index.md](index.md)  
Tasks: 2  
Depends on: Phase 1 / Task 1

## Objective

Compare process supervision, durable dispatch, workflow state and graph scheduling without creating a new runtime. An unbuilt candidate is a failure-mode and maintenance comparison, never a measured implementation.

## Current-Code Evidence

| Path | Existing contract |
|---|---|
| `../v4-02-omp-backend-adapter/phase-01-pinned-rpc-evidence.md` | Pinned OMP 19.4.9 RPC response/idle abort evidence and ACP/server role; same-build source/license binding. Not proof of active cancellation or provider/tool mediation. |
| `../v4-05-herdr-runtime-adapter/phase-01-installed-surface.md`, `../v4-05-herdr-runtime-adapter/phase-02-bridge-disposition.md` | Herdr 0.9.5 schema 1 / protocol 22 and installed OMP hook v10; manual observations only, no authoritative feature join, stop, or reattach. |
| `../v3-01-langgraph-orchestrator/index.md`, `../v3-01-langgraph-orchestrator/phase-01-adoption-decision.md`, `../../adr/ADR-002-orchestrator-langgraph-vs-minimal.md` | Historical interrupt/checkpoint spike, deferred decision, approval gate; no second source of truth or runtime implementation. |
| `../../../pyproject.toml`, `../../../uv.lock` | Default dependency boundary, optional `mcp==2.3.0` and LangGraph spike group/extra; no Lean Weave OMP/Herdr/ACP runtime dependency. |

## Files to Change

Update this phase's comparison receipt and Task 2 in `index.md`. Inspect the cited plans, metadata and binaries read-only. No SDK, RPC bridge, queue, prototype, store migration or user-config change.

## Task 2: Compare management surfaces and failure windows

### Implementation Steps and Interfaces

1. Rebind historical vendor observations using `command -v omp`, `command -v herdr`, and `sha256sum` of the resolved executables. Check the exact linked phase receipts before interpreting a wire field. A hash match binds the executable to the historical observation; it does not re-observe live server/hook state, establish a license, or promote an advertised feature to a tested one. OMP's exact release has MIT source/license binding in V4-02; the Herdr CLI's license/source binding remains unverified in V4-05. Report absence or drift as **UNVERIFIED** for the affected local claim; preserve the dated receipt. Do not attach to a running user session, submit a prompt, or stop a real service.
2. Compare the options across each failure row. For native behavior cite Phase 1. For OMP/Herdr record only version-bound observations; for SQLite/graph use a static failure walk-through. Count required durable records, ownership/coordination boundaries and restart obligations qualitatively; do not invent timing or code-size results for an unbuilt option.
3. When cost is unknown mark it unavailable. Measure operational overhead as shipped processes, required install/optional packages and state/recovery obligations; transport requests/bytes only where pinned evidence exists. No new runtime API is specified: public `FeatureService` v1 remains the transport boundary; a future trigger can only request current native admission/resume and cannot issue a grant or assert effect success.

### Reliability and Failure Matrix

| Failure/requirement | Minimal driver / caller | OMP RPC or Herdr | Unbuilt options and proof required |
|---|---|---|---|
| Caller goes away; native execution process remains alive | A host that already owns the live invocation need not redispatch merely because its client is gone. Keep `cancel` explicit; apply the transport's existing EOF rules. | A supervisor may keep a process or terminal alive; vendor session observations do not prove progress or native authority. | Compare a pre-existing external supervisor running the same native entry point first. This scenario alone does not justify a queue. |
| Busy admission or caller dies before an acceptance receipt | `busy` before allocation has no durable queue entry. A same-key retry can initiate new admission when no route exists, or look up an existing route without redispatch. | An RPC acknowledgement or terminal display is not a Lean Weave acceptance receipt. | Durable admission would acknowledge only after the scheduling intent is committed, dedupe lost replies by the same key, and reject changed intent. Uncommitted work has no delivery guarantee. |
| Native execution process dies after route creation, before a checkpoint or mid-run | A missing checkpoint is inspect-only; a known safe checkpoint may be explicitly resumed. Phase 1 verifies lost response and active-planning kill separately. | A restored session or pane does not establish the same native owner, feature generation, or effect outcome. | Reconcile routing/checkpoint/journal before reclaim. Queue claim and native state are distinct atomic domains; lease expiry is not proof of no effects. Do not presume a ready route can be restarted by same-key `start`. |
| Host restarts and no client returns | Persistent state can support inspection and eligible resume; nothing dispatches it automatically. | Retain advertised restore separate from exercised restart. An idle probe or snapshot cannot establish post-reboot delivery. | A persisted schedule still needs an independently restarted launcher; a graph saver alone is not a scheduler. Require an owner-specified delay after host availability, one restart owner and stale-owner fencing. If same-entry local supervision meets the requirement, keep it external. |
| Patch or provider attempt occurs before acknowledgement | Preserve existing pending/applied guard or journal reservation and fail closed when uncertain. | An abort acknowledgement, `idle`/`done` or vanished terminal doesn't prove teardown, no side effects, or accounting completeness. | Inject before/after claim, native route creation, patch/attempt and completion publication. Require zero duplicate effects or unsafe sends and inspection on uncertainty. Graph node replay carries the same obligation. |
| Approval expires/cancel arrives, or two jobs contend for a worktree | Driver owns review, per-feature/worktree lease, cooperative cancel and terminal settlement. | Process signals, receipt timeouts and host EOF are not approval or terminal cancellation. | No approval replay/extension, no parallel same-worktree effects, and no terminal success/cancel from external status. Require live grant validation and use existing control records; ad hoc queue status must not replace feature status. |
| Named branching or parallel workload | Sequenced ready tasks and bounded attributed retry; independent caller/worktree overlap observed. | External agents can own their own internal sessions; none validated as native workflow authority. | A graph only reopens for reproducible product branching/HITL complexity that the native driver cannot reasonably represent. A worker is for time-of-dispatch/process liveness, not a graph requirement. |

### Installation and Maintenance Cost

| Option | Incremental footprint and obligations | Token/cost estimate |
|---|---|---|
| Minimal native driver; existing MCP optional | No new packages/processes for CLI/Python. MCP already adds explicit local stdio and optional SDK pin, plus the separate foreground approval path. | Same native calls. Transport frames aren't model tokens. |
| OMP RPC | One externally installed, version-matched executable and managed process per chosen session; protocol drift, source/license recheck, bounded framing, teardown and tool/provider mediation. Observed idle RPC and correlated result, no active guarantee. | No prompt in audit; execution prompts/tool/retry tokens unknown, including duplicated context. |
| Herdr | Optional local executable/server plus panes/hooks if the operator uses them; version/schema drift and identity/cleanup cost. Retain manual observation. | Monitor-only adds zero model sends; never feed terminal history into prompts. |
| Native worker with SQLite queue | Potentially stdlib `sqlite3` if available, one opt-in supervised service, private DB, upgrade and rollback contract, permissions, lock/contention/backpressure testing, claim/restart/fencing, backup/corruption and operations support. At least enqueue/claim/settle durable transitions plus reconciliation with native state. No installation authorized. | Zero *expected* extra calls if it only invokes the same engine with identical context; dispatch and I/O overhead unmeasured, provider billing unknown. |
| LangGraph or ACP | Graph would introduce an optional graph/saver stack (historically spike-only), graph migration and parity burden; ACP would add an optional pinned SDK or maintained wire edge, explicit local process, negotiation, cancellation/authz parity and version upkeep. | Zero audit calls. Transport-only ACP could keep native sends unchanged; graph prompt/call parity unverified. Exact dependencies and prices unavailable. |

Planning checked the installed SHA-256 receipts: OMP `c75620e4733fb5d49cb2d0690c50758c2594bce64e6c30604b7adc3e9cb5c156`; Herdr `14d9e8bc8b4a9e0118d77c32266f76d461f09b40342eb23752960bd89f59929d`. These match the pinned observations. No active vendor execution was tested here.

### Implementation Closeout Record (Task 2)

Identity rebind at closeout on 2026-12-10:

- `command -v omp` → `/home/deliium/.local/bin/omp`, SHA-256 `c75620e4733fb5d49cb2d0690c50758c2594bce64e6c30604b7adc3e9cb5c156`.
- `command -v herdr` → `/home/deliium/.local/bin/herdr`, SHA-256 `14d9e8bc8b4a9e0118d77c32266f76d461f09b40342eb23752960bd89f59929d`.
- Both match the pinned V4-02/V4-05 receipts, so the historical observations stay bound to the installed executables. No live attach, prompt, session inspection or stop was performed, and no vendor process was launched. The hash match binds the binary only; it does not re-observe server/hook state, establish a license, or promote an advertised feature. The Herdr CLI license/source binding remains unverified.
- **Receipt decision:** comparison matrix **reused**; no row changed. OMP/Herdr stays **NO-GO** for managed execution, and the unbuilt worker/queue, LangGraph and ACP costs remain estimates.

### Failure Behavior, Acceptance, and Rollback

- Audit only: allow up to 10 seconds per identity command, 60 seconds total for external identity checks. Prefer prior probes; no active probe is required. Recheck every matrix row manually against Phase 1 and the admitted receipts. DEBUG fixed case/outcome and build; WARN unknown/version mismatch. No raw event payloads, paths from vendor projections, or user session data.
- Pass if process continuity, admission/restart, effects, approvals, and accounting have separate owners; unproved active behavior stays unavailable and hypothetical costs stay estimates. Fail if a vendor observation is used as native authority or receipt evidence is unbound.
- Rollback only the phase's receipt/checkbox and discard disposable material if used. No vendor shutdown, app rollback or queue cleanup on the host. Added model tokens/sends: **0**; provider cost: **$0**.
