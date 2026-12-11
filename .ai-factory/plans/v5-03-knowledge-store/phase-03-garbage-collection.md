# Phase 3: Collect old observations safely

Plan: [index.md](index.md)  
Tasks: 3  
Depends on: Phases 1–2 / Tasks 1–2.

## Objective

Provide one explicit owner-local retention operation. Deleting derived observations must be atomic and unable to affect another owner, checkout, cache or workflow.

## Current-Code Evidence

| Path | Symbols | Why it matters |
|---|---|---|
| `src/lean_weave/context_cache/store.py` | `_ensure_capacity`, `migrate_v1` | V2 evicts on write; V5 uses explicit owner-local retention and does not edit V2's eviction. |
| `src/lean_weave/context_cache/service.py` | `flush`, `clear`, `rebuild` | Writer/maintenance fencing pattern. A retained knowledge lock plus a single lease across staging, proof and commit eliminates a separate epoch for V5. |
| `src/lean_weave/worktree/manager.py` and `src/lean_weave/workflow/state.py` | `WorktreeManager`, `JsonCheckpointStore` | Worktree and checkpoint cleanup are independent authority; knowledge collection makes no calls to either. |

## Files to Change

| Path | Action | Responsibility |
|---|---|---|
| `src/lean_weave/knowledge/_sqlite_store.py` | Modify | Owner-filtered transactional deletion using the existing lease and ordered index. |
| `src/lean_weave/knowledge/store.py` | Modify | Expose the explicit bounded `prune` operation. |
| `tests/knowledge/test_store_storage.py`, `tests/knowledge/test_store.py` | Extend | Deterministic collection, noninterference, races and rollback. |

## Task 3: Add transactional owner-local pruning

### Intent

Bound retained observations without marking live evidence trusted, deleting another owner’s facts, or sweeping arbitrary files. Supersession already removes the previous payload at its slot; a prior version is useful only until fresh replacement or explicit prune.

### Implementation Steps

1. Add `KnowledgeStore.prune(*, keep_latest: int) -> int`. Require exact integer `0..1024` (`0` explicitly drops all rows for that owner). Resolve the checkout and the host's current incarnation-specific owner ID; use only that owner in retention queries. No source scans or payload reads are needed. If all leaves are absent, return `0` without creating anything; if a lock exists, take its exclusive lease before declaring the DB absent. A DB without its lock or with an abandoned journal refuses. Validate checkout/location and schema before mutation and use the Phase 1 live-journal check immediately before commit.
2. Under `BEGIN IMMEDIATE`, delete only this owner's rows outside its newest `keep_latest` by `sequence DESC, slot_key ASC`, using one owner-filtered bounded SQL statement. Verify a nonempty deletion's affected count and commit once; for a no-op close the transaction without touching metadata. Keep sequence monotonic; reads never affect retention. Enable SQLite `secure_delete=ON` for this private namespace's mutations and permit freed pages to be reused. No VACUUM, background sweep, schema reset, directory removal, clock dependence, or age-based traversal. Never traverse or edit other namespaces, private V2 caches, Git, workflow state or a removed worktree.
3. Serialize DB access using the same retained inode from Phase 1. A refresh holding the lease blocks prune with `busy`; an exclusive prune blocks any existing-store lease acquisition. A refresh whose scan started before prune may proceed after prune only after acquiring the lease, seeing the post-prune row set, and passing its final source witness. Unrecognized stores, journals and orphaned worktree namespaces remain untouched.

### Required Interfaces and Contracts

`prune` takes the host-held namespace established by `KnowledgeStore` and exposes only a bounded deletion count for that namespace. Result `0` covers absent store, absent owner, or retention limit already satisfied. Corrupt/incompatible/unsafe storage, lost checkout, contention and ambiguous commit retain their fixed error path. No age or `last_access` field exists. Page reuse is logical GC; physical database length need not shrink, and SQLite deletion is not an OS-level secure-erasure guarantee.

### Requirement Evidence

Original Request required work 3 and 5; ADR-004 state ownership; index reconciliation for supersession, owner-local collection, uncertain commits and lease contention.

### Error Handling and Logging

Roll back on statement abort, injected failure, root swap or invalid prerequisites; report no deletion count before confirmed commit. DEBUG operation, bounded deleted count, fixed code and timing only; never log the owner, slot, path or payload. On `publication_uncertain`, do not infer a count or replay the old operation. After checked reopen, the host may query individual known selectors if needed; any subsequent prune is a new retention decision against the then-current rows. An abandoned journal follows Phase 1 refusal guidance.

### Tests

Use two owners with interleaved inserts in one checkout and the same owner in a sibling checkout. Check `keep_latest` 0/1/at-capacity, superseded-slot ordering, no row/sequence changes on repeat, capacity reuse after pruning, no access-based reorder, and no filesystem writes in an absent namespace. Simulate a recycled checkout key with a newly issued owner ID: no query or prune may reveal or delete prior-incarnation rows. Verify conflicting leaves, rollback after delete, and uncertain commit with no reported count. Use process barriers both with prune blocked by an existing lease and with a refresh scan waiting at lease acquisition while prune commits. Confirm another owner's logical row bytes, other namespace files, V2 and checkpoint fixtures are unchanged. Do not require the main file to shrink.

### Acceptance Criteria

Collection is bounded and deterministic per owner and checkout, can free capacity for a later refresh, retains the prior snapshot on known failure, and cannot expose or resurrect stale rows via a concurrent operation.

### Verification

- `PYTHONDONTWRITEBYTECODE=1 timeout 120s .venv/bin/python -m pytest -q -o addopts='' -p no:cacheprovider -m 'not network' tests/knowledge/test_store_storage.py tests/knowledge/test_store.py tests/context_cache/test_store.py tests/workflow/test_state.py` → all required selectors pass.

## Phase Risks, Rollback and Overhead

An absent worktree does not prove its namespace is safe to remove. Leave it outside the active API and document retention limitations. Roll back this method independently without migrating or clearing any files. Bounded work: one owner-scoped delete of at most 1,024 rows, no new source scan, no prompt tokens/model calls, $0 provider cost.

## Phase Completion Checklist

Complete Task 3 only after verifying owner isolation, bounded retention, transaction failure behavior and maintenance fencing.
