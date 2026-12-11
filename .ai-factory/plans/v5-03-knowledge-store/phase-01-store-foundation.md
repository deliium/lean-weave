# Phase 1: Verify the gap and establish the private store

Plan: [index.md](index.md)  
Tasks: 1  
Depends on: committed, offline-verified V5-02 on top of V5-01.

## Objective

Prove that an explicit caller needs to distinguish an observation retained by a prior process from one that was never recorded. Only then establish a versioned, disposable SQLite namespace for that use.

## Current-Code Evidence

| Path | Symbols | Why it matters |
|---|---|---|
| `src/lean_weave/code_index/identity.py` | `resolve_checkout`, `CacheLocation`, `context_cache_location`, `ensure_cache_location`, `open_lock` | Reusable path/device/inode identity, checked private leaves and retained lock; existing folders stay fixed. |
| `src/lean_weave/code_index/index.py` and `code_index/sqlite_store.py` in that package | `_publish_first_build`, `SqliteIndexStore.write_generation`, `migrate` | First publication and rollback patterns; the index replaces its own generation, not observations. |
| `src/lean_weave/context_cache/models.py`, `store.py`, `service.py` | `CacheProof`, `CacheCodec`, `row_checksum`, `SqliteCacheStore.publish`/`migrate_v1`, `SqliteContextCache.flush`/`clear` | Useful envelope, transaction and fencing patterns. LRU/cache counters and eviction cannot answer a retained-observation contract. |
| `src/lean_weave/contracts/state_store.py`, `src/lean_weave/workflow/state.py` | `StateStore`, `JsonCheckpointStore.save_checkpoint` | Authoritative workflow control has a different lifecycle under ADR-004. |

## Files to Change

| Path | Action | Responsibility |
|---|---|---|
| `src/lean_weave/code_index/identity.py` | Modify | Add the sibling knowledge location using the existing private directory and lock primitives. |
| `src/lean_weave/knowledge/_sqlite_store.py` | Create | Private fixed schema, safe opens, transactional lookup/write/first publication. |
| `tests/knowledge/test_store_storage.py` | Create | Storage, version, contention and rollback controls. |

## Task 1: Gate persistence and establish the store

### Intent

Deliver storage only for the explicit local caller in the index. The same source in two separate invocations, one with a prior recorded fact and one without it, is indistinguishable from source alone. If a supported repository API can already distinguish those cases with the required live checks and ownership, document the audited NO-GO in the plan and stop before editing runtime files.

### Implementation Steps

1. Pin implementation HEAD/tree and verify ancestry from the audited commit. Record the commit containing V5-02, confirm its extraction seam/caps against Phase 2, and run both offline commands in [V5-02 Phase 3 verification](../v5-02-evidence-extraction/phase-03-offline-acceptance.md#tests-acceptance-and-verification). If V5-02 is still uncommitted, the seam drifted, or verification is unavailable, stop this task as blocked. Re-check for equivalent APIs on the new HEAD. Test the two-process retained-versus-never-recorded use case through any equivalent API found; storage convenience or making a fresh projection faster does not justify another store.
2. Add `knowledge_store_location(identity, *, cache_base: Path, source_root: Path) -> CacheLocation` and `ensure_knowledge_store_location(location)` in `identity.py`. Reuse checkout resolution, ancestor checks and private-directory helpers with the fixed `knowledge-store` sibling and existing leaf names. Do not pass the new location to `ensure_cache_location`: that function explicitly creates `context-cache`. The cache base must be explicit, absolute, canonical, already present, owned by the effective UID, owner-only and outside the checkout; reject `..`, links and unsafe ancestors. Create only knowledge subdirectories, only on refresh. Use one retained `open_lock` inode with nonblocking shared/exclusive `flock`, never unlink it. All leaves absent is an empty namespace; an existing lock without a DB can be a valid empty namespace but must be leased before declaring it empty. DB or sidecars without a lock is a refusal. Validate owned, owner-only, single-link regular leaves; capture directory, lock and DB device/inode under the lease and compare them with the live paths before returning or committing. Never open WAL/SHM or follow links.
3. Implement the schema below using `sqlite3` in `_sqlite_store.py`. Open an existing database via `Path.as_uri()` with `mode=ro` or `mode=rw`, no implicit creation; use `query_only` for reads, `trusted_schema=OFF`, disabled extension loading, zero SQLite busy timeout and fixed SQL with bound parameters. Bound existing file size before opening, then validate application ID, user version, schema/objects, page size, journal mode and metadata before accessing facts. Refuse unsupported settings rather than converting them. Use `synchronous=FULL`, `secure_delete=ON` and bounded page count on writes after validation. `get` checks row keys, revision and payload length before materializing the bytes, then verifies their checksum; it does not depend on the Task 2 codec. Never open or migrate the V2 databases.
4. Provide private lease-scoped `get(owner_key, slot_key) -> StoredFactRow | None`, `stage_put(row) -> bool` and `commit()`. Begin an immediate transaction only for mutations. A byte-identical match uses no mutation transaction. Reject any pre-existing journal or pending file at lease acquisition. If an existing-DB mutation creates a journal, capture its device/inode under the exclusive lease after staging; immediately before commit allow only that same validated transaction-owned journal. Missing/replaced expected journal, unexpected sidecars and changed lock/DB identity refuse before commit. Phase 3 uses the same checks. Known failures roll back; do not manually unlink SQLite's live journal.
5. On first write, create the fixed pending file exclusively at `0600`, set page size/journal defaults and stage schema plus the row. Under the exclusive lease, commit the pending transaction, close and fsync the file, require its journal to be gone and the final path still absent, then publish atomically and fsync the directory. Task 2 runs the final source witness while effects are still private, before final publication or existing-DB commit. Clean only this operation's identified staging files on known failure. A post-rename fsync or ambiguous SQLite commit error is `publication_uncertain`; release the lease and require checked reopen, with no automatic replay. If an earlier process left a journal or pending file, fail closed, preserve it and document choosing a new private base and re-deriving facts; do not silently discard retained history or attempt recovery from this API.

### Required Interfaces and Contracts

- Private storage path: `<cache_base>/lean-weave/knowledge-store/<checkout_key>/cache.sqlite3`. Only the explicit API uses this namespace. Use `PRAGMA application_id=0x4C574B53`, `user_version=1`, 4 KiB pages, 8 MiB main database limit and at most 1,024 current rows; enforce both on writes. Capacity errors roll back; no automatic eviction. A rollback journal may temporarily add disk overhead; bound it with the bounded database/transactions and measure it in Phase 4.
- `meta(singleton INTEGER PRIMARY KEY CHECK(singleton=1), checkout_key TEXT NOT NULL, sequence INTEGER NOT NULL CHECK(sequence>=0)) STRICT`; `facts(owner_key TEXT NOT NULL, slot_key TEXT NOT NULL, scope_revision TEXT NOT NULL, payload BLOB NOT NULL, checksum TEXT NOT NULL, sequence INTEGER NOT NULL CHECK(sequence>0), PRIMARY KEY(owner_key,slot_key)) STRICT`; index `(owner_key, sequence, slot_key)` for Phase 3. Keys/checksum are lowercase 64-digit hex; payload max 4,096 bytes. Checksum is SHA-256 of canonical JSON for `["lw-knowledge-row-v1", checkout_key, owner_key, slot_key, scope_revision, sha256(payload)]`; it detects corruption and is not authentication. Allocate a sequence only for a changed row; overflow/cap refuses the write. Checkout, owner, slot and schema are distinct; no dependency payload comes directly from a caller.
- Fresh namespace → initial schema v1 is the only supported transition. There is no released predecessor knowledge schema at the audited ref. Version `0` in an existing database, future versions, foreign IDs, corrupt schemas and a downgrade against a newer DB refuse unchanged. Do not fabricate a historical migration. Any later schema migration needs its own explicit compatible conversion and rollback plan.

### Requirement Evidence

Original Request required work 1, 2 and 5; [ADR-004](../../adr/ADR-004-context-isolation-and-state.md); V5-01's storage decision; index reconciliation rows for bootstrap/foreign version, no-op update and isolation.

### Error Handling and Logging

Expose `KnowledgeStoreError(LeanWeaveError)` from `_sqlite_store.py`, re-export it from `knowledge.store` in Task 2, and use fixed codes: `busy`, `unsafe_storage`, `storage_unavailable`, `incompatible_store`, `corrupt_store`, `capacity`, `publication_uncertain`. Translate filesystem/SQLite failures at the storage boundary, preserving the distinction between known rollback and uncertain commit. DEBUG: operation, code, rows affected and elapsed bucket; never log paths, keys, payloads, SQL errors or hashes. Any active same-UID hostile tampering is outside the local threat model; live evidence proof is still required on every query.

### Tests

Use `tmp_path` with two checkout roots and a separate private cache base. Test cold read side-effect freedom (including an existing empty lock), v1 bootstrap and reopen, unchanged foreign/v0/future DB, mid-DDL failure, staged first-row rollback, and failed existing-row update retaining the old row. Include a successful update with the live rollback journal present before commit, a fresh-process refusal of an abandoned journal/pending file, and injected lock/DB replacement and post-rename fsync ambiguity. Cover link/ownership/WAL/SHM, oversized existing files, capacity and process contention. Use `tests/code_index/test_incremental.py` and `tests/context_cache/test_store.py` as patterns. Assert creating a knowledge store does not create a V2 `context-cache` directory or change V2 location/schema behavior.

### Acceptance Criteria

Verified gap, or audited NO-GO with no runtime edits. A supported store is private and checkout-bound, has exact schema and bounded transactions, creates nothing on a cold read, and preserves prior rows across failed updates and unsupported schema transitions.

### Verification

- `PYTHONDONTWRITEBYTECODE=1 timeout 180s .venv/bin/python -m pytest -q -o addopts='' -p no:cacheprovider -m 'not network' tests/knowledge tests/code_index tests/context_cache` → prerequisite selectors pass; after changes, storage controls also pass.

## Phase Risks, Rollback and Overhead

Directory/leaf checks are not a source lock. Use private ownership, the retained lease and final live source checks, and publish no authority derived from disk. Roll back only this task's code; ignore any V5 scratch database without clearing V2/index/state. No model calls or prompt tokens, $0 provider cost. Estimated changed-record payload ≤4 KiB; no row/page writes on a read or no-op repeat. Filesystem and SQLite latency are measured in Phase 4, not asserted here.

## Phase Completion Checklist

Record the exact dependency commit and equivalent-API audit; complete Task 1 only after the controls pass or a documented equivalent-API NO-GO.
