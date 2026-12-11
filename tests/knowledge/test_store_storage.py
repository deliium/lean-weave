from __future__ import annotations

import fcntl
import hashlib
import os
import sqlite3
from pathlib import Path

import pytest

from lean_weave.code_index.identity import (
    knowledge_store_location,
    open_lock,
    resolve_checkout,
)
from lean_weave.knowledge import _sqlite_store as storage
from lean_weave.knowledge._sqlite_store import (
    KnowledgeSqliteStore,
    KnowledgeStoreError,
    StoredFactRow,
    acquire_lease,
    row_checksum,
)

OWNER = "a" * 64
SLOT = "b" * 64
REVISION = "c" * 64


@pytest.fixture
def environment(tmp_path: Path):
    def _make(name: str = "repo"):
        root = tmp_path / name
        root.mkdir()
        base = tmp_path / "cache"
        base.mkdir(mode=0o700, exist_ok=True)
        identity = resolve_checkout(root)
        location = knowledge_store_location(
            identity, cache_base=base, source_root=root
        )
        return root, base, location, KnowledgeSqliteStore(location)

    return _make


def _row(
    *,
    owner: str = OWNER,
    slot: str = SLOT,
    revision: str = REVISION,
    payload: bytes = b'{"value":1}',
    checkout_key: str,
) -> StoredFactRow:
    checksum = row_checksum(
        checkout_key=checkout_key,
        owner_key=owner,
        slot_key=slot,
        scope_revision=revision,
        payload=payload,
    )
    return StoredFactRow(owner, slot, revision, payload, checksum, 1)


def _bootstrap(location, store) -> StoredFactRow:
    row = _row(checkout_key=location.checkout_key)
    with acquire_lease(location, exclusive=True, create=True) as lease:
        assert store.stage_put(lease, row) is True
        store.commit(lease)
    return row


def test_cold_read_creates_nothing(environment):
    _root, base, location, store = environment()
    with acquire_lease(location, exclusive=False, create=False) as lease:
        assert store.get(lease, OWNER, SLOT) is None
    assert not (base / "lean-weave").exists()
    assert not (base / "lean-weave" / "context-cache").exists()


def test_cold_read_with_existing_empty_lock(environment):
    _root, _base, location, store = environment()
    location.checkout_dir.mkdir(parents=True)
    os.chmod(location.checkout_dir, 0o700)
    fd = open_lock(location.lock, create=True)
    os.close(fd)
    with acquire_lease(location, exclusive=False, create=False) as lease:
        assert store.get(lease, OWNER, SLOT) is None
    assert not location.database.exists()
    assert not location.pending.exists()


def test_bootstrap_and_reopen(environment):
    _root, _base, location, store = environment()
    row = _bootstrap(location, store)
    assert location.database.exists()
    assert not location.pending.exists()
    reopened = KnowledgeSqliteStore(location)
    with acquire_lease(location, exclusive=False, create=False) as lease:
        fetched = reopened.get(lease, OWNER, SLOT)
    assert fetched == row


def test_unchanged_repeat_is_noop(environment):
    _root, _base, location, store = environment()
    row = _bootstrap(location, store)
    with acquire_lease(location, exclusive=True, create=False) as lease:
        assert store.stage_put(lease, row) is False
        store.abort()
    with acquire_lease(location, exclusive=False, create=False) as fresh:
        assert store.get(fresh, OWNER, SLOT) is not None
    with sqlite3.connect(location.database) as connection:
        assert connection.execute("SELECT sequence FROM meta").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM facts").fetchone()[0] == 1


def _rewrite_database(path: Path, statement: str) -> bytes:
    with sqlite3.connect(path) as connection:
        connection.execute(statement)
        connection.commit()
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_foreign_and_future_versions_refuse_unchanged(environment):
    _root, _base, location, store = environment()
    _bootstrap(location, store)
    for statement, code in (
        ("PRAGMA application_id=0", "incompatible_store"),
        ("PRAGMA user_version=0", "incompatible_store"),
        ("PRAGMA user_version=99", "incompatible_store"),
    ):
        before = _rewrite_database(location.database, statement)
        with acquire_lease(location, exclusive=False, create=False) as lease:
            with pytest.raises(KnowledgeStoreError) as caught:
                store.get(lease, OWNER, SLOT)
        assert caught.value.code == code
        assert hashlib.sha256(location.database.read_bytes()).hexdigest() == before


def test_corrupt_schema_refuses(environment):
    _root, _base, location, store = environment()
    _bootstrap(location, store)
    with sqlite3.connect(location.database) as connection:
        connection.execute("DROP INDEX idx_facts_retention")
        connection.commit()
    with acquire_lease(location, exclusive=False, create=False) as lease:
        with pytest.raises(KnowledgeStoreError) as caught:
            store.get(lease, OWNER, SLOT)
    assert caught.value.code == "corrupt_store"


def test_checksum_mismatch_is_corrupt(environment):
    _root, _base, location, store = environment()
    _bootstrap(location, store)
    with sqlite3.connect(location.database) as connection:
        connection.execute("UPDATE facts SET payload=? WHERE owner_key=?", (sqlite3.Binary(b"tampered"), OWNER))
        connection.commit()
    with acquire_lease(location, exclusive=False, create=False) as lease:
        with pytest.raises(KnowledgeStoreError) as caught:
            store.get(lease, OWNER, SLOT)
    assert caught.value.code == "corrupt_store"


def test_oversized_database_refuses(environment):
    _root, _base, location, store = environment()
    _bootstrap(location, store)
    with open(location.database, "r+b") as handle:
        handle.truncate(storage.MAX_DB_BYTES + 1)
    with acquire_lease(location, exclusive=False, create=False) as lease:
        with pytest.raises(KnowledgeStoreError) as caught:
            store.get(lease, OWNER, SLOT)
    assert caught.value.code == "capacity"


def test_unsafe_sidecars_links_and_modes(environment):
    _root, _base, location, store = environment()
    location.checkout_dir.mkdir(parents=True)
    os.chmod(location.checkout_dir, 0o700)
    lock = open_lock(location.lock, create=True)
    os.close(lock)

    location.database.with_name(location.database.name + "-wal").write_bytes(b"")
    with pytest.raises(KnowledgeStoreError) as caught:
        with acquire_lease(location, exclusive=False, create=False):
            pass
    assert caught.value.code == "unsafe_storage"
    location.database.with_name(location.database.name + "-wal").unlink()

    os.chmod(location.lock, 0o644)
    with pytest.raises(KnowledgeStoreError) as caught:
        with acquire_lease(location, exclusive=False, create=False):
            pass
    assert caught.value.code == "unsafe_storage"


def test_db_without_lock_is_refused(environment):
    _root, _base, location, store = environment()
    _bootstrap(location, store)
    location.lock.unlink()
    with pytest.raises(KnowledgeStoreError) as caught:
        with acquire_lease(location, exclusive=False, create=False):
            pass
    assert caught.value.code == "unsafe_storage"


def test_abandoned_journal_and_pending_refuse(environment):
    _root, _base, location, store = environment()
    location.checkout_dir.mkdir(parents=True)
    os.chmod(location.checkout_dir, 0o700)
    fd = open_lock(location.lock, create=True)
    os.close(fd)

    location.database_journal.write_bytes(b"journal")
    with pytest.raises(KnowledgeStoreError) as caught:
        with acquire_lease(location, exclusive=False, create=False):
            pass
    assert caught.value.code == "storage_unavailable"
    location.database_journal.unlink()

    location.pending.write_bytes(b"pending")
    with pytest.raises(KnowledgeStoreError) as caught:
        with acquire_lease(location, exclusive=False, create=False):
            pass
    assert caught.value.code == "storage_unavailable"


def test_first_row_rollback(environment):
    _root, _base, location, store = environment()
    row = _row(checkout_key=location.checkout_key)
    with acquire_lease(location, exclusive=True, create=True) as lease:
        assert store.stage_put(lease, row) is True
        assert location.pending.exists()
        store.abort()
    assert not location.pending.exists()
    assert not location.database.exists()
    assert not location.pending_journal.exists()


def test_mid_ddl_failure_cleans_pending(environment, monkeypatch):
    _root, _base, location, store = environment()
    monkeypatch.setattr(
        storage, "_SCHEMA", _SCHEMA_PREFIX + "CREATE TABLE broken(;"
    )
    row = _row(checkout_key=location.checkout_key)
    with acquire_lease(location, exclusive=True, create=True) as lease:
        with pytest.raises(KnowledgeStoreError) as caught:
            store.stage_put(lease, row)
    assert caught.value.code in {"storage_unavailable", "corrupt_store"}
    assert not location.pending.exists()
    assert not location.database.exists()


_SCHEMA_PREFIX = (
    "CREATE TABLE meta(singleton INTEGER PRIMARY KEY CHECK(singleton=1),"
    " checkout_key TEXT NOT NULL, sequence INTEGER NOT NULL);"
    "CREATE TABLE facts(owner_key TEXT NOT NULL, slot_key TEXT NOT NULL,"
    " scope_revision TEXT NOT NULL, payload BLOB NOT NULL, checksum TEXT NOT NULL,"
    " sequence INTEGER NOT NULL, PRIMARY KEY(owner_key, slot_key));"
)


def test_failed_update_retains_old_row(environment):
    _root, _base, location, store = environment()
    old = _bootstrap(location, store)
    new = StoredFactRow(
        OWNER,
        SLOT,
        "d" * 64,
        b'{"value":2}',
        row_checksum(
            checkout_key=location.checkout_key,
            owner_key=OWNER,
            slot_key=SLOT,
            scope_revision="d" * 64,
            payload=b'{"value":2}',
        ),
        2,
    )
    with acquire_lease(location, exclusive=True, create=True) as lease:
        assert store.stage_put(lease, new) is True
        store.abort()
    with acquire_lease(location, exclusive=False, create=False) as lease:
        assert store.get(lease, OWNER, SLOT) == old


def test_update_commits_while_live_journal_present(environment):
    _root, _base, location, store = environment()
    _bootstrap(location, store)
    new = StoredFactRow(
        OWNER,
        SLOT,
        "d" * 64,
        b'{"value":2}',
        row_checksum(
            checkout_key=location.checkout_key,
            owner_key=OWNER,
            slot_key=SLOT,
            scope_revision="d" * 64,
            payload=b'{"value":2}',
        ),
        2,
    )
    with acquire_lease(location, exclusive=True, create=True) as lease:
        assert store.stage_put(lease, new) is True
        assert location.database_journal.exists()
        store.commit(lease)
    assert not location.database_journal.exists()
    with acquire_lease(location, exclusive=False, create=False) as lease:
        assert store.get(lease, OWNER, SLOT) == new


def test_lock_replacement_refuses_commit(environment):
    _root, _base, location, store = environment()
    _bootstrap(location, store)
    with acquire_lease(location, exclusive=True, create=True) as lease:
        replacement = location.lock.with_name("replacement.lock")
        replacement.write_bytes(b"x")
        os.chmod(replacement, 0o600)
        os.replace(replacement, location.lock)
        with pytest.raises(KnowledgeStoreError) as caught:
            store.get(lease, OWNER, SLOT)
    assert caught.value.code == "unsafe_storage"


def test_post_rename_fsync_ambiguity(environment, monkeypatch):
    _root, _base, location, store = environment()
    real_fsync = os.fsync
    calls = {"count": 0}

    def ambiguous(fd):
        calls["count"] += 1
        real_fsync(fd)
        if calls["count"] >= 2:
            raise OSError("ambiguous")

    monkeypatch.setattr(storage.os, "fsync", ambiguous)
    row = _row(checkout_key=location.checkout_key)
    with acquire_lease(location, exclusive=True, create=True) as lease:
        assert store.stage_put(lease, row) is True
        with pytest.raises(KnowledgeStoreError) as caught:
            store.commit(lease)
    assert caught.value.code == "publication_uncertain"
    assert location.database.exists()


def test_capacity_rolls_back_new_insert(environment):
    _root, _base, location, store = environment()
    _bootstrap(location, store)
    with sqlite3.connect(location.database) as connection:
        for index in range(storage.MAX_ROWS - 1):
            owner = f"{index:064x}"
            connection.execute(
                "INSERT INTO facts(owner_key, slot_key, scope_revision, payload, "
                "checksum, sequence) VALUES(?,?,?,?,?,?)",
                (owner, SLOT, REVISION, b"x", "0" * 64, index + 2),
            )
        connection.execute(
            "UPDATE meta SET sequence=?", (storage.MAX_ROWS,)
        )
        connection.commit()
    incoming = _row(slot="e" * 64, checkout_key=location.checkout_key)
    with acquire_lease(location, exclusive=True, create=True) as lease:
        with pytest.raises(KnowledgeStoreError) as caught:
            store.stage_put(lease, incoming)
        store.abort()
    assert caught.value.code == "capacity"
    with sqlite3.connect(location.database) as connection:
        assert connection.execute("SELECT COUNT(*) FROM facts").fetchone()[0] == storage.MAX_ROWS


def test_process_contention_reports_busy(environment):
    _root, _base, location, store = environment()
    location.checkout_dir.mkdir(parents=True)
    os.chmod(location.checkout_dir, 0o700)
    fd = open_lock(location.lock, create=True)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(KnowledgeStoreError) as caught:
            with acquire_lease(location, exclusive=False, create=False):
                pass
        assert caught.value.code == "busy"
    finally:
        os.close(fd)


def test_knowledge_location_is_private_and_separate(tmp_path: Path):
    root = tmp_path / "repo"
    root.mkdir()
    base = tmp_path / "cache"
    base.mkdir(mode=0o700)
    identity = resolve_checkout(root)
    location = knowledge_store_location(identity, cache_base=base, source_root=root)
    assert location.checkout_dir == base / "lean-weave" / "knowledge-store" / identity.key
    with pytest.raises(Exception):
        knowledge_store_location(
            identity, cache_base=Path("relative"), source_root=root
        )
    with pytest.raises(Exception):
        knowledge_store_location(
            identity, cache_base=root, source_root=root
        )


def _put(store, location, owner, slot, sequence):
    payload = f'{{"n":{sequence}}}'.encode()
    row = StoredFactRow(
        owner,
        slot,
        "c" * 64,
        payload,
        row_checksum(
            checkout_key=location.checkout_key,
            owner_key=owner,
            slot_key=slot,
            scope_revision="c" * 64,
            payload=payload,
        ),
        sequence,
    )
    with acquire_lease(location, exclusive=True, create=False) as lease:
        assert store.stage_put(lease, row) is True
        store.commit(lease)


def test_prune_owner_isolation_and_order(environment):
    _root, _base, location, store = environment()
    _bootstrap(location, store)
    other = "d" * 64
    _put(store, location, OWNER, "e" * 64, 1)
    _put(store, location, other, "f" * 64, 1)
    with acquire_lease(location, exclusive=True, create=False) as lease:
        assert store.prune(lease, owner_key=OWNER, keep_latest=1) == 1
    with acquire_lease(location, exclusive=False, create=False) as lease:
        assert store.get(lease, OWNER, SLOT) is None
        assert store.get(lease, OWNER, "e" * 64) is not None
        assert store.get(lease, other, "f" * 64) is not None
    with sqlite3.connect(location.database) as connection:
        sequence = connection.execute("SELECT sequence FROM meta").fetchone()[0]
    with acquire_lease(location, exclusive=True, create=False) as lease:
        assert store.prune(lease, owner_key=OWNER, keep_latest=1) == 0
    with sqlite3.connect(location.database) as connection:
        assert connection.execute("SELECT sequence FROM meta").fetchone()[0] == sequence


def test_prune_rolls_back_on_late_failure(environment, monkeypatch):
    _root, _base, location, store = environment()
    _bootstrap(location, store)
    _put(store, location, OWNER, "e" * 64, 1)

    def refuse(_path):
        raise KnowledgeStoreError("storage_unavailable")

    with acquire_lease(location, exclusive=True, create=False) as lease:
        monkeypatch.setattr(storage, "_file_identity", refuse)
        with pytest.raises(KnowledgeStoreError) as caught:
            store.prune(lease, owner_key=OWNER, keep_latest=1)
        monkeypatch.undo()
    assert caught.value.code == "storage_unavailable"
    with acquire_lease(location, exclusive=False, create=False) as fresh:
        assert store.get(fresh, OWNER, SLOT) is not None
        assert store.get(fresh, OWNER, "e" * 64) is not None


def test_prune_uncertain_commit_reports_no_count(environment, monkeypatch):
    _root, _base, location, store = environment()
    _bootstrap(location, store)
    _put(store, location, OWNER, "e" * 64, 1)

    class Proxy:
        def __init__(self, real):
            self._real = real

        def execute(self, sql, *args, **kwargs):
            if sql == "COMMIT":
                raise sqlite3.OperationalError("ambiguous")
            return self._real.execute(sql, *args, **kwargs)

        def __getattr__(self, name):
            return getattr(self._real, name)

        def __setattr__(self, name, value):
            if name == "_real":
                object.__setattr__(self, name, value)
            else:
                setattr(self._real, name, value)

    real_connect = storage.sqlite3.connect

    def connect(*args, **kwargs):
        return Proxy(real_connect(*args, **kwargs))

    with acquire_lease(location, exclusive=True, create=False) as lease:
        monkeypatch.setattr(storage.sqlite3, "connect", connect)
        with pytest.raises(KnowledgeStoreError) as caught:
            store.prune(lease, owner_key=OWNER, keep_latest=1)
        monkeypatch.undo()
    assert caught.value.code == "publication_uncertain"
