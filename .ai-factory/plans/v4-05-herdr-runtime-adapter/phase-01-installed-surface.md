# Phase 1: Audit the installed surface and existing overlap

Plan: [index.md](index.md)  
Tasks: 1  
Depends on: committed V4-01 audit, V4-02 runtime disposition, V4-03 recovery contract and native fix. V4-04 was worktree-only during this audit and subsequently landed in `bef10dd`; see Phase 2 for separate evidence.

## Objective

Bind the claims about Herdr and OMP to exact local versions and distinguish native terminal supervision from Lean Weave control.

## Current-Code Evidence

| Path | Evidence | Why it matters |
|---|---|---|
| `docs/v4-execution-contracts.md` §§3.3, 5 | Historical private-server probe and Herdr reopening criteria | Same-build discovery alone does not establish identity across reconnect, authority or teardown. |
| `.ai-factory/plans/v4-02-omp-backend-adapter/index.md` and `.ai-factory/plans/v4-03-recovery-concurrency/phase-02-reconciliation-contract.md` | OMP runtime NO-GO and external correlation prerequisites | No Lean Weave-owned OMP invocation exists to map. |
| `src/lean_weave/integration/service.py`, `src/lean_weave/workflow/session.py`, `src/lean_weave/worktree/manager.py` | `WorkspaceScope`, `FeatureService.status/result`, `FeatureSession`, `WorktreeManager` | Existing feature status, routing and worktree authority; no vendor pane binding. |
| `pyproject.toml`, `uv.lock` | Existing optional MCP extra; no OMP or Herdr dependency | Host availability does not change core or headless execution. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `.ai-factory/plans/v4-05-herdr-runtime-adapter/phase-01-installed-surface.md` | Create | Preserve the sanitized probe receipt below. |
| `.ai-factory/plans/v4-05-herdr-runtime-adapter/index.md` | Create | Record capability inventory and audit completion. |

## Task 1: Bind the installed Herdr surface

### Intent

Verify the actual CLI, bundled schema, integration and restore surfaces before proposing any automated use.

### Implementation Steps

1. Resolve `command -v herdr` and `command -v omp`; hash those executables and run bounded `--version` probes. Inspect `herdr api schema --json`, `herdr api snapshot --help`, `herdr session list --help`, `herdr integration install --help`, `herdr integration status`, and `omp --help`. Compare with V4-01's versioned receipt.
2. If a local server is already available and the operator authorizes the read, take at most one bounded snapshot and one session listing. Record JSON field names and version only; do not collect private values. Otherwise retain the bundled schema and historical absence receipt. Never launch a server as fallback. Treat live contract drift as unverified.
3. If installed, check the extension version marker and narrow lifecycle handlers. Reuse the existing vendor extension; the owner may manually run `herdr integration install omp` when desired. This installation is neither needed on the audited host nor part of the phase.

### Required Interfaces and Contracts

- **Verified local tuple:** Herdr `0.9.5` (SHA-256 `14d9e8bc8b4a9e0118d77c32266f76d461f09b40342eb23752960bd89f59929d`), API schema `1` and socket protocol `22` (`herdr api schema --json` SHA-256 `9e2af207e9aa8183d4aeca5fde9cc48e7909bb40cdbd7cf21608a6d3ea78075b`); OMP `19.4.9` (SHA-256 `c75620e4733fb5d49cb2d0690c50758c2594bce64e6c30604b7adc3e9cb5c156`). `herdr integration status` reported `omp: current (v10)` and the local `herdr-omp-agent-state.ts` version marker agreed. Inspected handlers report startup/switch and lifecycle state; they do not bind a Feature ID or prove exit on shutdown.
- **Observed read envelopes:** `herdr session list --json` returned `sessions[]` entries with `name`, `running`, `default`, `session_dir`, `socket_path`. `herdr api snapshot` against an already-running local endpoint returned `{id, result: {type: "session_snapshot", snapshot: …}}` with protocol `22` and version `0.9.5`. Session selection is external to the snapshot; there is no snapshot field for a named session or trusted server generation. Only a shape receipt was retained. A listing and a snapshot do not establish that two invocations target the same server generation. The installed CLI accepts the `--session NAME` option before `api snapshot` in help mode; targeting a nondefault live session was not exercised.
- **From the bundled schema:** pane selectors include `pane_id`, `terminal_id`, `workspace_id`, `tab_id`, and `revision`; optional observations include `cwd`, `foreground_cwd`, `agent_session`, `restore_error`. `AgentSessionInfo` has `source`, `agent`, `kind` (`id` or `path`) and `value`. `agent_status` categories are `idle`, `working`, `blocked`, `done`, `unknown`. None gives Lean Weave authority. A session listing's `running` flag and an optional pane `restore_error` are vendor observations; absence of an error is not proof of successful restoration.
- **Advertised, not exercised:** `omp --resume` selects a session; `omp --restore` can continue interrupted turns and subagents. Herdr `session attach` exists. No operation here proves active OMP recovery, reconnect identity, authenticated correlation or process teardown. CLI binary license/source binding for Herdr remains unverified as qualified in V4-01; the OMP release evidence in V4-02 is separate.

### Requirement Evidence

Original Request items 1, 3–6; ADR-001/002/004/005; V4-01 §§3.3, 5. Installed-and-accessible produced a sanitized read envelope; installed-but-unavailable is supported by V4-01's historical `server_not_running` receipt. Version drift and stale identity are Phase 2 fixture cases.

### Error Handling and Logging

Use a 5-second limit per command. If a binary, version, integration status or schema cannot be proved, log only the checked operation, audit version when known, and a fixed reason (missing, timeout, unverified, schema drift). Never record raw stdout/stderr, session values or paths, terminal titles, CWDs, prompts or transcripts. No product logger change.

### Tests

Exact discovery commands are above; use `timeout 5s` for each and no `--output` flag for the schema. Check version and shape against the current bundled schema and V4-01 receipt, not a guessed API. No install or active restore is part of verification. No socket client or product fixture is authored in this phase.

### Acceptance Criteria

Known version/build/integration claims have attributable evidence; advertised and live-tested capabilities are distinguishable. No server, OMP turn, installation, process control or configuration mutation occurs.

### Verification

Sanitized local shape checks and digest comparison completed on the planning host. This proves discovery against the given versions, including one read from an already-running endpoint, rather than OMP restore, idle-to-success equivalence or reconnect.

## Phase Risks and Mitigations

- Version drift or missing integration: preserve historical evidence and decline to apply the shape to the new build.
- Sensitive fields: retain only the schema names and the fixed result shape; never persist the source payload.
- **Overhead:** bounded local discovery processes; at most two live read invocations (one listing and one snapshot) with no background polling. Zero added LLM calls, model tokens or provider cost.
- **Rollback:** no runtime changes, configuration writes, state migration or installed artifacts to reverse; preserve this receipt with the plan.

## Phase Completion Checklist

- Version and API evidence is recorded with observed/advertised limits.
- Task 1 is marked in `index.md` only.
