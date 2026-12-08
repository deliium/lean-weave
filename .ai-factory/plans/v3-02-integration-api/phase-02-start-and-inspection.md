# Phase 2: Idempotent start and bounded inspection

Plan: [index.md](index.md)  
Tasks: 3–4  
Depends on: Phase 1 / Tasks 1–2

## Objective

Start an authorized workflow at most once per scoped key and publish bounded, read-only result and change metadata.

## Current-Code Evidence

| Path | Symbols | Why it matters |
|---|---|---|
| `src/lean_weave/worktree/{manager,registry}.py` | `create`, `build_record`, `write_routing`, `touch_phase`, `cleanup` | One existing atomic routing record and allocation lock can own the submission binding. |
| `src/lean_weave/workflow/session.py` | `start`, `_build_approval`, `_select_checks`, `_changes` | Reuse trusted config, effective `ToolApproval`, `AppContext`, checkpoint and ledger wiring; startup failure can leave a ready route without a checkpoint. |
| `src/lean_weave/workflow/results.py` | `WorkflowResult`, `project_result`, `MAX_RESULT_TASKS` | Reuse typed workflow disposition and counters; verification details are too broad to export. |
| `src/lean_weave/worktree/git.py` | `read_status` | Existing bounded local Git porcelain works for linked worktrees. `executor/git_diff.py::inspect_git_diff` expects a real `.git` directory and is not the applicable reader. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `src/lean_weave/integration/{contracts,service}.py` | modify | Start, result, diff; stable projections and error mapping. |
| `src/lean_weave/worktree/registry.py` | modify | Add a validated keyed route variant and durable publication under the existing registry. |
| `src/lean_weave/worktree/manager.py` | modify | Lookup-or-reserve with existing allocation lease and one provisioning path. |
| `src/lean_weave/workflow/session.py` | modify | Add keyed managed-start branch and safe optional inspection inputs to existing projections. |
| `tests/integration/test_start.py`, `tests/integration/test_inspection.py` | create | Keyed start, scope and bounded inspection tests. |
| `tests/worktree/test_manager.py` | modify | Verify format and persistence compatibility using real routing. |

## Task 3: Bind duplicate starts to one route

### Intent

A caller can recover the original feature after an ambiguous response without creating a second branch, worktree, checkpoint, or model call.

### Implementation Steps

1. Derive a candidate `api-<64 lowercase hex>` feature ID from SHA-256 of compact, ASCII-escaped canonical JSON list `["lean-weave.integration.start.v1", canonical_source_root, idempotency_key]`. Use the resolved root string and repository-local registry, not HEAD or policy revision, so retries across edits still resolve the first admission. Compute a separate SHA-256 of `["lean-weave.integration.request.v1", mode, trimmed_description]` for semantic request comparison. This digest identifies the client operation; config and effective authority are bound by the original execution, never read from the replay body. Do not persist or log the raw key, description or digest in routing logs. The existing FeatureState still owns the original request.
2. Add `submission_digest` only on routing v2 records, validated as 64 lowercase hex and coupled to managed ownership and the reserved `api-` ID shape. Decode v1 and v2 explicitly; reject a submission digest in v1, leave legacy routing records schema v1 and omit the new field entirely when encoding v1. Preserve the digest and version by updating the reserved record when it becomes ready, and across failed/archiving/archive/tombstone transitions. No new files, tables or checkpoint schema. After existing file fsync and atomic replace, fsync the route's containing directory and the routing/common directory ancestors for newly created layout before provisioning; if publication durability is uncertain, return uncertainty and never dispatch from that attempt.
3. Introduce a private keyed reservation option in `WorktreeManager.create`, using the existing allocation lease, before any branch/path mutation. Check candidate route with the scoped reader; only exact `routing_missing` permits reservation. Matched digest returns the existing record (including partial or tombstone) without entering the provision/execute path. Different digest returns `idempotency_conflict`; corrupt/unsafe/foreign routes fail closed. Never provision a second route to recover a failed/partial reservation. If the allocation lease is busy, return `busy`; same-key retry after contention resolves the existing record or performs the first admission if none committed. Preserve random legacy create/adopt behavior and return type.
4. Put existing-key lookup before loading execution config on replay; perform a fast checked read first, then validate trusted operator config for a new start and repeat lookup-or-reserve inside the allocation lease. Thread the keyed option through `FeatureSession.start` without copying `_build_approval`, app assembly, or the driver. Run the original session path only for the winner. Take the existing feature lease before opening scoped workflow state or freezing worktree-dependent authority; recheck route, identity and pinned HEAD there. Keep explicit admission separate from any workflow checkpoint: `RESERVED`/`PROVISIONING` or `READY` without a checkpoint is not permission to execute another start. Read the winner or duplicate via the same cheap status projection. Advertise `start` only when it is implemented and the host has a start-mode grant.
5. Check the admitted cancel marker after taking the feature lease, and keep the same checked marker in the driver's safe-boundary callback. Let the existing initial checkpoint and cancellation transition settle a marker present when the original workflow starts, with zero provider sends, checks or patches. If startup fails before checkpoint publication, leave the marker and route intact and surface the incomplete state. Do not report a terminal cancellation from the marker alone. Task 6 specifies when another caller publishes the marker during provisioning or the checkpoint gap.
6. Define start failure boundaries: before any known route, report normal operation errors; after reservation, return the stable error with proven feature ID and keep the registered route. A process crash or external caller timeout can lose the response entirely; repeating the same start is the recovery lookup. Never mask failed provisioning as success: duplicate disposition can carry an unavailable status with `next_action=inspect`. Ready-without-checkpoint cannot be restarted automatically; reuse trusted local inspection/recovery. Keep keyed tombstones; no key reuse or TTL.

### Required Interfaces and Contracts

- `FeatureService.start(StartRequest | Mapping) -> StartResult`; requires matching start-mode permission. New admission requires host config and ordinary approval and check backend checks; duplicate requires scope and the same mode permission but does not parse/reload the config or construct a provider. New admission without config → `configuration_required`; invalid/drifted host config → `configuration_rejected`; mismatched request with same key → `idempotency_conflict` (nonretryable). Known post-reservation uncertain outcome → `operation_uncertain` with feature ID; retry the same key only to resolve, never to restart.
- Model call, checkpoint creation and worktree provisioning happen only on the first admitted invocation. “At most one” is scoped to cooperative callers using this API and retained registry entries. It is not exactly-once execution or isolation from a malicious local OS user.

### Requirement Evidence

Original Request items 1, 3–5 and duplicate-start acceptance; v1-07 worktree provisioning and v1-06 checkpoint uniqueness. Existing CLI starts without a key intentionally remain independent.

### Error Handling and Logging

Log `start` outcome (`started`, `duplicate`, `busy`, `conflict`, `uncertain`) at DEBUG and provisioning uncertainty at WARN. No key/digest/request/policy or path logs. Existing provider retry and journal semantics stay unchanged.

### Tests

`tests/integration/test_start.py`: matched replay from fresh service instance, conflicting description or mode, key reuse in another checkout, unrelated HEAD/config drift after success, competing processes synchronized at reservation, crash/exception after reservation or after terminal checkpoint but before response, `READY` without checkpoint, corrupt route, archived/tombstoned replay, and a checked marker injected through the real registry before the first checkpoint. Use actual Git and scripted provider or a fail-on-call sentinel; count worktrees, checkpoints, sends and ledger rows. `tests/worktree/test_manager.py`: v1 unchanged, strict v2 round-trip, v2 digest retained across routing phases, mixed-version lookup and legacy random allocation.

### Acceptance Criteria

In matched sequential and concurrent cases there is one route, one provisioning attempt and one workflow launch at most. Conflicting or corrupt records cause zero new effects. Phase/error snapshots after partial failure expose recovery without allocating anything. Legacy CLI non-keyed start remains distinct.

### Verification

`UV_OFFLINE=1 uv run --locked pytest tests/integration/test_start.py tests/worktree/test_manager.py tests/workflow/test_session.py tests/cli/test_feature_e2e.py` — all pass.

## Task 4: Bound result and path metadata

### Intent

Return useful deterministic summaries without exposing raw checkpoints, model text or patch contents.

### Implementation Steps

1. Project `FeatureResult` from one scoped snapshot and existing `WorkflowResult`: `feature: FeatureStatus`, `usage` (nullable; prompt/completion/reasoning tokens and LLM call count, total = prompt+completion), `usage_source` (`checkpoint_observed` or `unavailable`), `verification` (nullable; status and blocker count), `tasks` (ID and task status only), and `truncated`. `TokenCounters` can be all defaults on old/unstarted data and may lag settled calls after interruption. No readable checkpoint, all-default counters, or invalid counters → `usage=null`, `usage_source=unavailable`. Otherwise return the snapshot's nonnegative counters with `checkpoint_observed` even for terminal results; no claim that they are the settled ledger totals. Do not query the journal merely to fill public absence. Keep ID/order from workflow plan; use the `WorkflowResult` task cap, and carry the original total from the same checkpoint when needed to know omissions. No titles, request/plan text, path, blockers or diagnostic text in generic result.
2. Implement explicit `diff` via the existing `FeatureSession._changes`/`read_status` path, factoring out raw status observation for a single validated route and keeping the CLI projection over that observation. Report `FeatureDiff(feature_id, availability, entries, truncated)`. Each entry is a relative `path` and `index` and `worktree` porcelain flags from the existing parser; use `??` as the untracked pair. Sort by path. This is a local change summary, not a HEAD comparison; no hunk, source bytes, branch, absolute path, or Git revision output. Check route/identity before and after collection; discard on drift, archive race or Git incomplete output.
3. Apply `normalize_tool_path`, `is_hard_denied(..., state_dir=record.state_dir)`, the protected operator-config basename when available, and `contains_secret` to path text; omit noncanonical, control-containing, out-of-scope or sensitive names without exposing counts of hidden entries. Never open changed files: this is a workspace-authorized metadata operation, not an LLM tool or source read. Keep whole entries only, rejecting path strings over 1,024 UTF-8 bytes. `availability`: `clean` only for an inspected empty change set, `changes` for eligible changes, `filtered` if changes exist but policy withholds all, `archived` if archived/tombstoned, `unavailable` if observation not provable. `truncated` is true on item/size omission of otherwise eligible entries, never on Git capture failure or policy filtering alone.
4. Enforce 32 items maximum (or caller limit), 128 characters per safe task ID, and 64 KiB compact ASCII JSON size for both DTOs. Drop whole trailing over-budget entries, maintain canonical order and set `truncated`; test actual encoded bytes including escapes. Restrict IDs to the existing safe identifier pattern when exposing them; omit unrepresentable records. Keep status, counts and flags even when no preview fits. Ordinary status and result never run Git status.

### Required Interfaces and Contracts

- `FeatureService.result(ResultRequest | Mapping) -> FeatureResult`; `FeatureService.diff(DiffRequest | Mapping) -> FeatureDiff`. Both require `read`; neither depends on execution configuration except denying the configured basename when present. They do not construct a provider or write state. Use normal stable routing errors for unknown/fenced records and DTO availability for known but unavailable evidence.
- Add `result` and `diff` to discovery together with the implemented read methods and only for the `read` grant.

### Requirement Evidence

Original Request items 2 and 6, bounded-response verification; ADR-004; existing `WorkflowResult` and bounded `worktree.git.read_status`.

### Error Handling and Logging

Use fixed categories at DEBUG for unavailable, filtered, truncated and archived responses. WARN for failed safe observation. No filenames, task text, verification output, raw Git diagnostics or subprocess argv in new logs.

### Tests

`tests/integration/test_inspection.py`: authorized real linked worktree staged/unstaged/untracked changes, archived and clean cases, truncated/failed Git capture, archive race/identity mismatch, more than 32 tasks/paths, escaped Unicode, secret/absolute/control paths and long individual values. Include legacy/default counters, a seeded journal ahead of the checkpoint, and terminal observed counters; verify stable null/source behavior without consulting the journal. Assert JSON byte limits, verification count only, redacted canaries, no state/journal writes and no provider construction.

### Acceptance Criteria

Complete responses and truncated previews have the declared shapes and byte limits. Missing, unavailable and empty are distinguishable. No path inspection runs on status/result, and no provider call on any query.

### Verification

`UV_OFFLINE=1 uv run --locked pytest tests/integration/test_inspection.py tests/worktree/test_git.py tests/cli/test_feature.py` — all pass.

## Phase Risks and Mitigations

- Reservation and execution can be separated by a crash: preserve the route, surface unknown/inspection and never replay start.
- Older binaries reject keyed v2 routing records: disable keyed admissions to roll back exposure, but retain the v1/v2 reader and active records. Full old-binary rollback is safe only in workspaces without keyed routes; never delete or rewrite records to make downgrade appear safe. Legacy v1 records require no migration.
- Result payloads can grow via escaping or old values: test serialized size and omit whole entries.
- Rollback: withdraw keyed admissions and new public projections without touching existing CLI views; keep the mixed-version reader as described above.

## Phase Completion Checklist

- Tasks 3–4 satisfy the verification and race tests.
- Update only the corresponding checkboxes in [index.md](index.md).
