"""Private SQLite storage for one checkout's explicit knowledge observations.

The store is disposable and checkout-bound. It is never opened by the default
CLI, workflow, retrieval or packing paths and it owns no source authority:
every returned row is a prior observation that a caller must still reprove
against live source.
"""

from __future__ import annotations

import contextlib
import fcntl
import hashlib
import json
import os
import re
import sqlite3
import stat
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from lean_weave.code_index.identity import (
    CacheLocation,
    describe_leaf,
    ensure_knowledge_store_location,
    open_lock,
)
from lean_weave.errors import CodeIndexError, LeanWeaveError
from lean_weave.logging_setup import get_logger

log = get_logger("knowledge.store")

APPLICATION_ID = 0x4C574B53  # "LWKS"
SCHEMA_VERSION = 1
PAGE_SIZE = 4096
MAX_DB_BYTES = 8 * 1024 * 1024
MAX_ROWS = 1024
MAX_PAYLOAD_BYTES = 4096
MAX_JOURNAL_BYTES = MAX_DB_BYTES

_HEX64 = re.compile(r"^[0-9a-f]{64}$")

_FACT_COLUMNS = [
    "owner_key",
    "slot_key",
    "scope_revision",
    "payload",
    "checksum",
    "sequence",
]
_META_COLUMNS = ["singleton", "checkout_key", "sequence"]
_OBJECTS = frozenset(
    {
        ("table", "meta"),
        ("table", "facts"),
        ("index", "idx_facts_retention"),
    }
)

_SCHEMA = """
CREATE TABLE meta(
    singleton INTEGER PRIMARY KEY CHECK(singleton = 1),
    checkout_key TEXT NOT NULL,
    sequence INTEGER NOT NULL CHECK(sequence >= 0)
) STRICT;
CREATE TABLE facts(
    owner_key TEXT NOT NULL,
    slot_key TEXT NOT NULL,
    scope_revision TEXT NOT NULL,
    payload BLOB NOT NULL,
    checksum TEXT NOT NULL,
    sequence INTEGER NOT NULL CHECK(sequence > 0),
    PRIMARY KEY(owner_key, slot_key)
) STRICT;
CREATE INDEX idx_facts_retention ON facts(owner_key, sequence, slot_key);
"""

_STORE_CODES = frozenset(
    {
        "busy",
        "unsafe_storage",
        "storage_unavailable",
        "incompatible_store",
        "corrupt_store",
        "capacity",
        "publication_uncertain",
    }
)

_STORE_MESSAGES = {
    "busy": "Knowledge store is busy",
    "unsafe_storage": "Knowledge store storage is unsafe",
    "storage_unavailable": "Knowledge store storage is unavailable",
    "incompatible_store": "Knowledge store schema is not supported",
    "corrupt_store": "Knowledge store contents are corrupt",
    "capacity": "Knowledge store capacity is exhausted",
    "publication_uncertain": "Knowledge store publication is uncertain",
}


class KnowledgeStoreError(LeanWeaveError):
    """Stable private knowledge-store failure. Messages carry one fixed code."""

    def __init__(self, code: str) -> None:
        resolved = code if code in _STORE_CODES else "storage_unavailable"
        self.code = resolved
        super().__init__(_STORE_MESSAGES[resolved])


def _refuse(code: str) -> KnowledgeStoreError:
    return KnowledgeStoreError(code)


def _bucket(milliseconds: int) -> str:
    if milliseconds < 5:
        return "lt5ms"
    if milliseconds < 20:
        return "lt20ms"
    if milliseconds < 100:
        return "lt100ms"
    if milliseconds < 500:
        return "lt500ms"
    return "gte500ms"


def _translate(error: CodeIndexError) -> KnowledgeStoreError:
    if error.code == "busy":
        return _refuse("busy")
    if error.code in {"unsafe_cache", "unsafe_storage"}:
        return _refuse("unsafe_storage")
    return _refuse("storage_unavailable")


@dataclass(frozen=True)
class StoredFactRow:
    owner_key: str
    slot_key: str
    scope_revision: str
    payload: bytes
    checksum: str
    sequence: int


@dataclass(frozen=True)
class _Identity:
    directory: tuple[int, int]
    lock: tuple[int, int]
    database: tuple[int, int] | None


def _file_identity(path: Path) -> tuple[int, int] | None:
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return None
    except OSError:
        raise _refuse("storage_unavailable") from None
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
        raise _refuse("unsafe_storage")
    if info.st_uid != os.geteuid() or info.st_mode & 0o077 or info.st_nlink != 1:
        raise _refuse("unsafe_storage")
    return (info.st_dev, info.st_ino)


def _directory_identity(path: Path) -> tuple[int, int]:
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        raise _refuse("storage_unavailable") from None
    except OSError:
        raise _refuse("storage_unavailable") from None
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        raise _refuse("unsafe_storage")
    if info.st_uid != os.geteuid() or info.st_mode & 0o077:
        raise _refuse("unsafe_storage")
    return (info.st_dev, info.st_ino)


def _leaf_kind(path: Path) -> str:
    kind = describe_leaf(path)
    if kind == "unsafe":
        raise _refuse("unsafe_storage")
    if kind == "unavailable":
        raise _refuse("storage_unavailable")
    return kind


def _check_absent(path: Path) -> None:
    if _leaf_kind(path) != "missing":
        raise _refuse("storage_unavailable")


def _check_sidecars(location: CacheLocation) -> None:
    for path in location.unsafe_sidecars:
        if _leaf_kind(path) != "missing":
            raise _refuse("unsafe_storage")


def _identity(location: CacheLocation) -> _Identity:
    return _Identity(
        directory=_directory_identity(location.checkout_dir),
        lock=_file_identity(location.lock) or _refuse("unsafe_storage"),
        database=_file_identity(location.database),
    )


@dataclass
class StorageLease:
    """One retained lock inode held for the duration of a store operation."""

    location: CacheLocation
    fd: int | None
    exclusive: bool
    stored: _Identity | None
    empty: bool

    def verify(
        self, *, allow_pending: bool = False, allow_journal: bool = False
    ) -> None:
        if self.empty:
            if (
                _leaf_kind(self.location.database) != "missing"
                or _leaf_kind(self.location.lock) != "missing"
            ):
                raise _refuse("unsafe_storage")
            return
        current = _identity(self.location)
        if current != self.stored:
            raise _refuse("unsafe_storage")
        _check_sidecars(self.location)
        if not allow_journal:
            _check_absent(self.location.database_journal)
        if not allow_pending:
            _check_absent(self.location.pending)


@contextlib.contextmanager
def acquire_lease(
    location: CacheLocation, *, exclusive: bool, create: bool
) -> Iterator[StorageLease]:
    """Acquire a shared or exclusive lease without implicit creation."""

    started = time.monotonic()
    _check_sidecars(location)
    lock_kind = _leaf_kind(location.lock)
    database_kind = _leaf_kind(location.database)
    pending_kind = _leaf_kind(location.pending)
    journal_kind = _leaf_kind(location.database_journal)
    pending_journal_kind = _leaf_kind(location.pending_journal)

    if lock_kind == "missing":
        if database_kind == "present" or pending_kind == "present":
            raise _refuse("unsafe_storage")
        if journal_kind == "present" or pending_journal_kind == "present":
            raise _refuse("unsafe_storage")
        if not create:
            lease = StorageLease(location, None, exclusive, None, True)
            log.debug(
                "[Knowledge.store] op=lease outcome=empty elapsed=%s",
                _bucket(int((time.monotonic() - started) * 1000)),
            )
            yield lease
            return
        try:
            ensure_knowledge_store_location(location)
        except CodeIndexError as error:
            raise _translate(error) from None

    # An abandoned journal or staging file is never silently recovered here.
    if pending_kind == "present" or pending_journal_kind == "present":
        raise _refuse("storage_unavailable")
    if journal_kind == "present":
        raise _refuse("storage_unavailable")

    try:
        fd = open_lock(location.lock, create=True)
    except CodeIndexError as error:
        raise _translate(error) from None
    try:
        try:
            mode = fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH
            fcntl.flock(fd, mode | fcntl.LOCK_NB)
        except BlockingIOError:
            raise _refuse("busy") from None
        except OSError:
            raise _refuse("storage_unavailable") from None
        try:
            # Re-inspect after the lock so cooperating writers cannot race the
            # check. External editors are handled later by the live witness.
            _check_sidecars(location)
            if _leaf_kind(location.pending) != "missing":
                raise _refuse("storage_unavailable")
            if _leaf_kind(location.database_journal) != "missing":
                raise _refuse("storage_unavailable")
            stored = _identity(location)
            if stored.database is not None and stored.lock is None:
                raise _refuse("unsafe_storage")
            lease = StorageLease(location, fd, exclusive, stored, False)
            yield lease
        finally:
            with contextlib.suppress(OSError):
                fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)
    log.debug(
        "[Knowledge.store] op=lease outcome=ok elapsed=%s",
        _bucket(int((time.monotonic() - started) * 1000)),
    )


def _quote(path: Path) -> str:
    return path.as_uri()


def _connect(path: Path, *, writable: bool) -> sqlite3.Connection:
    mode = "rw" if writable else "ro"
    try:
        connection = sqlite3.connect(
            f"{_quote(path)}?mode={mode}",
            uri=True,
            isolation_level=None,
            timeout=0,
        )
    except sqlite3.Error:
        raise _refuse("storage_unavailable") from None
    try:
        connection.enable_load_extension(False)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA trusted_schema=OFF")
        connection.execute("PRAGMA temp_store=MEMORY")
        connection.execute("PRAGMA busy_timeout=0")
        if writable:
            connection.execute("PRAGMA journal_mode=DELETE")
            connection.execute("PRAGMA synchronous=FULL")
            connection.execute("PRAGMA secure_delete=ON")
            connection.execute(
                "PRAGMA max_page_count=%d" % max(1, MAX_DB_BYTES // PAGE_SIZE)
            )
        else:
            connection.execute("PRAGMA query_only=ON")
    except sqlite3.Error:
        connection.close()
        raise _refuse("storage_unavailable") from None
    return connection


def _objects(connection: sqlite3.Connection) -> set[tuple[str, str]]:
    rows = connection.execute(
        "SELECT type, name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"
    ).fetchall()
    return {(str(row[0]), str(row[1])) for row in rows}


def _columns(connection: sqlite3.Connection, table: str) -> list[str]:
    return [str(row[1]) for row in connection.execute(f"PRAGMA table_info({table})")]


def _check_schema(connection: sqlite3.Connection) -> None:
    if int(connection.execute("PRAGMA application_id").fetchone()[0]) != APPLICATION_ID:
        raise _refuse("incompatible_store")
    version = int(connection.execute("PRAGMA user_version").fetchone()[0])
    if version != SCHEMA_VERSION:
        raise _refuse("incompatible_store")
    if int(connection.execute("PRAGMA page_size").fetchone()[0]) != PAGE_SIZE:
        raise _refuse("incompatible_store")
    journal = str(connection.execute("PRAGMA journal_mode").fetchone()[0]).lower()
    if journal != "delete":
        raise _refuse("incompatible_store")
    if _objects(connection) != _OBJECTS:
        raise _refuse("corrupt_store")
    if _columns(connection, "meta") != _META_COLUMNS:
        raise _refuse("corrupt_store")
    if _columns(connection, "facts") != _FACT_COLUMNS:
        raise _refuse("corrupt_store")
    meta = connection.execute(
        "SELECT checkout_key, sequence FROM meta WHERE singleton=1"
    ).fetchone()
    if meta is None:
        raise _refuse("corrupt_store")
    if not isinstance(meta[0], str) or not _HEX64.match(meta[0]):
        raise _refuse("corrupt_store")
    if type(meta[1]) is not int or meta[1] < 0:
        raise _refuse("corrupt_store")


def _open_existing(location: CacheLocation, *, writable: bool) -> sqlite3.Connection:
    try:
        size = os.lstat(location.database).st_size
    except FileNotFoundError:
        raise _refuse("storage_unavailable") from None
    except OSError:
        raise _refuse("storage_unavailable") from None
    if size <= 0 or size > MAX_DB_BYTES:
        raise _refuse("capacity")
    try:
        connection = _connect(location.database, writable=writable)
    except sqlite3.Error:
        raise _refuse("storage_unavailable") from None
    try:
        _check_schema(connection)
        meta = connection.execute(
            "SELECT checkout_key FROM meta WHERE singleton=1"
        ).fetchone()
        if meta is None or str(meta[0]) != location.checkout_key:
            raise _refuse("incompatible_store")
        if connection.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise _refuse("corrupt_store")
    except BaseException:
        connection.close()
        raise
    return connection


def _journal_identity(location: CacheLocation) -> tuple[int, int] | None:
    try:
        info = os.lstat(location.database_journal)
    except FileNotFoundError:
        return None
    except OSError:
        raise _refuse("storage_unavailable") from None
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
        raise _refuse("unsafe_storage")
    if info.st_uid != os.geteuid():
        raise _refuse("unsafe_storage")
    if info.st_size > MAX_JOURNAL_BYTES:
        raise _refuse("capacity")
    return (info.st_dev, info.st_ino)


def _validate_digest(value: object) -> str:
    if not isinstance(value, str) or not _HEX64.match(value):
        raise _refuse("storage_unavailable")
    return value


def row_checksum(
    *,
    checkout_key: str,
    owner_key: str,
    slot_key: str,
    scope_revision: str,
    payload: bytes,
) -> str:
    body = [
        "lw-knowledge-row-v1",
        checkout_key,
        owner_key,
        slot_key,
        scope_revision,
        hashlib.sha256(payload).hexdigest(),
    ]
    canonical = json.dumps(
        body, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8", "strict")
    return hashlib.sha256(canonical).hexdigest()


class KnowledgeSqliteStore:
    """One validated knowledge namespace behind a caller-owned lease."""

    def __init__(self, location: CacheLocation) -> None:
        self.location = location
        self._connection: sqlite3.Connection | None = None
        self._pending = False
        self._journal: tuple[int, int] | None = None
        self._database_identity: tuple[int, int] | None = None
        self._changed = False
        self._aborted = False

    # ------------------------------------------------------------------
    # Reads
    # ------------------------------------------------------------------
    def get(
        self, lease: StorageLease, owner_key: str, slot_key: str
    ) -> StoredFactRow | None:
        started = time.monotonic()
        _validate_digest(owner_key)
        _validate_digest(slot_key)
        lease.verify()
        if _leaf_kind(self.location.database) == "missing":
            return None
        connection = _open_existing(self.location, writable=False)
        try:
            header = connection.execute(
                "SELECT scope_revision, length(payload), checksum, sequence "
                "FROM facts WHERE owner_key=? AND slot_key=?",
                (owner_key, slot_key),
            ).fetchone()
            if header is None:
                return None
            revision = header[0]
            length = header[1]
            checksum = header[2]
            sequence = header[3]
            if not isinstance(revision, str) or not _HEX64.match(revision):
                raise _refuse("corrupt_store")
            if type(length) is not int or length < 0 or length > MAX_PAYLOAD_BYTES:
                raise _refuse("corrupt_store")
            if not isinstance(checksum, str) or not _HEX64.match(checksum):
                raise _refuse("corrupt_store")
            if type(sequence) is not int or sequence <= 0:
                raise _refuse("corrupt_store")
            payload = connection.execute(
                "SELECT payload FROM facts WHERE owner_key=? AND slot_key=?",
                (owner_key, slot_key),
            ).fetchone()
            if payload is None:
                raise _refuse("corrupt_store")
            data = bytes(payload[0])
            if len(data) != length:
                raise _refuse("corrupt_store")
            if checksum != row_checksum(
                checkout_key=self.location.checkout_key,
                owner_key=owner_key,
                slot_key=slot_key,
                scope_revision=revision,
                payload=data,
            ):
                raise _refuse("corrupt_store")
            return StoredFactRow(
                owner_key=owner_key,
                slot_key=slot_key,
                scope_revision=revision,
                payload=data,
                checksum=checksum,
                sequence=sequence,
            )
        except sqlite3.Error:
            raise _refuse("corrupt_store") from None
        finally:
            connection.close()

    # ------------------------------------------------------------------
    # Staged writes
    # ------------------------------------------------------------------
    def stage_put(
        self, lease: StorageLease, row: StoredFactRow
    ) -> bool:
        started = time.monotonic()
        if not lease.exclusive:
            raise _refuse("storage_unavailable")
        _validate_digest(row.owner_key)
        _validate_digest(row.slot_key)
        _validate_digest(row.scope_revision)
        _validate_digest(row.checksum)
        if type(row.payload) is not bytes or len(row.payload) > MAX_PAYLOAD_BYTES:
            raise _refuse("capacity")
        if row.checksum != row_checksum(
            checkout_key=self.location.checkout_key,
            owner_key=row.owner_key,
            slot_key=row.slot_key,
            scope_revision=row.scope_revision,
            payload=row.payload,
        ):
            raise _refuse("corrupt_store")
        lease.verify()
        if self._connection is not None:
            raise _refuse("storage_unavailable")
        database_kind = _leaf_kind(self.location.database)
        if database_kind == "missing":
            changed = self._stage_first(lease, row)
        else:
            changed = self._stage_existing(lease, row)
        log.debug(
            "[Knowledge.store] op=stage row=%s elapsed=%s",
            "changed" if changed else "unchanged",
            _bucket(int((time.monotonic() - started) * 1000)),
        )
        return changed

    def _stage_first(self, lease: StorageLease, row: StoredFactRow) -> bool:
        if lease.fd is None:
            raise _refuse("unsafe_storage")
        if _leaf_kind(self.location.pending) != "missing":
            raise _refuse("storage_unavailable")
        try:
            fd = os.open(
                self.location.pending,
                os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                0o600,
            )
        except OSError:
            raise _refuse("storage_unavailable") from None
        os.close(fd)
        try:
            connection = _connect(self.location.pending, writable=True)
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(self.location.pending)
            raise
        try:
            connection.execute(f"PRAGMA page_size={PAGE_SIZE}")
            connection.execute(f"PRAGMA application_id={APPLICATION_ID}")
            connection.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
            connection.execute("BEGIN IMMEDIATE")
            try:
                for statement in _SCHEMA.split(";"):
                    if statement.strip():
                        connection.execute(statement)
                connection.execute(
                    "INSERT INTO meta(singleton, checkout_key, sequence) VALUES(1,?,1)",
                    (self.location.checkout_key,),
                )
                self._insert(connection, row, sequence=1)
            except BaseException:
                connection.execute("ROLLBACK")
                raise
        except sqlite3.Error:
            connection.close()
            with contextlib.suppress(OSError):
                os.unlink(self.location.pending)
            raise _refuse("storage_unavailable") from None
        except BaseException:
            connection.close()
            with contextlib.suppress(OSError):
                os.unlink(self.location.pending)
            raise
        self._connection = connection
        self._pending = True
        self._changed = True
        return True

    def _stage_existing(self, lease: StorageLease, row: StoredFactRow) -> bool:
        existing_row = self.get(lease, row.owner_key, row.slot_key)
        if (
            existing_row is not None
            and existing_row.scope_revision == row.scope_revision
            and existing_row.payload == row.payload
            and existing_row.checksum == row.checksum
        ):
            self._changed = False
            return False
        try:
            connection = _open_existing(self.location, writable=True)
        except CodeIndexError as error:
            raise _translate(error) from None
        try:
            connection.execute("BEGIN IMMEDIATE")
            try:
                meta = connection.execute(
                    "SELECT checkout_key, sequence FROM meta WHERE singleton=1"
                ).fetchone()
                if meta is None or str(meta[0]) != self.location.checkout_key:
                    raise _refuse("incompatible_store")
                sequence = int(meta[1])
                existing = connection.execute(
                    "SELECT scope_revision, payload, checksum, sequence "
                    "FROM facts WHERE owner_key=? AND slot_key=?",
                    (row.owner_key, row.slot_key),
                ).fetchone()
                if existing is not None:
                    old_revision = existing[0]
                    old_payload = bytes(existing[1])
                    old_checksum = existing[2]
                    old_sequence = existing[3]
                    if (
                        not isinstance(old_revision, str)
                        or not _HEX64.match(old_revision)
                        or not isinstance(old_checksum, str)
                        or not _HEX64.match(old_checksum)
                        or type(old_sequence) is not int
                        or old_sequence <= 0
                        or len(old_payload) > MAX_PAYLOAD_BYTES
                        or old_checksum
                        != row_checksum(
                            checkout_key=self.location.checkout_key,
                            owner_key=row.owner_key,
                            slot_key=row.slot_key,
                            scope_revision=old_revision,
                            payload=old_payload,
                        )
                    ):
                        raise _refuse("corrupt_store")
                    if old_revision == row.scope_revision and old_payload == row.payload:
                        connection.execute("ROLLBACK")
                        connection.close()
                        self._changed = False
                        return False
                elif (
                    int(
                        connection.execute("SELECT COUNT(*) FROM facts").fetchone()[0]
                    )
                    >= MAX_ROWS
                ):
                    raise _refuse("capacity")
                next_sequence = sequence + 1
                if next_sequence <= 0 or next_sequence > 2**63 - 1:
                    raise _refuse("capacity")
                connection.execute(
                    "UPDATE meta SET sequence=? WHERE singleton=1",
                    (next_sequence,),
                )
                self._insert(connection, row, sequence=next_sequence)
                self._journal = _journal_identity(self.location)
                self._database_identity = _file_identity(self.location.database)
                if self._database_identity is None:
                    raise _refuse("unsafe_storage")
            except BaseException:
                with contextlib.suppress(sqlite3.Error):
                    connection.execute("ROLLBACK")
                raise
        except KnowledgeStoreError:
            connection.close()
            raise
        except sqlite3.Error as error:
            connection.close()
            if "FULL" in str(error) or "capacity" in str(error):
                raise _refuse("capacity") from None
            raise _refuse("storage_unavailable") from None
        self._connection = connection
        self._pending = False
        self._changed = True
        return True

    @staticmethod
    def _insert(
        connection: sqlite3.Connection, row: StoredFactRow, *, sequence: int
    ) -> None:
        connection.execute(
            "INSERT INTO facts(owner_key, slot_key, scope_revision, payload, "
            "checksum, sequence) VALUES(?,?,?,?,?,?) "
            "ON CONFLICT(owner_key, slot_key) DO UPDATE SET "
            "scope_revision=excluded.scope_revision, payload=excluded.payload, "
            "checksum=excluded.checksum, sequence=excluded.sequence",
            (
                row.owner_key,
                row.slot_key,
                row.scope_revision,
                sqlite3.Binary(row.payload),
                row.checksum,
                sequence,
            ),
        )

    def commit(self, lease: StorageLease) -> None:
        if self._connection is None or self._aborted:
            raise _refuse("storage_unavailable")
        lease.verify(allow_pending=True, allow_journal=True)
        if self._pending:
            self._commit_pending(lease)
            return
        connection = self._connection
        try:
            if self._journal is not None:
                if _journal_identity(self.location) != self._journal:
                    raise _refuse("unsafe_storage")
            elif _journal_identity(self.location) is not None:
                raise _refuse("unsafe_storage")
            if self._database_identity is not None and _file_identity(
                self.location.database
            ) != self._database_identity:
                raise _refuse("unsafe_storage")
            connection.execute("COMMIT")
        except KnowledgeStoreError:
            self._rollback_existing()
            raise
        except sqlite3.Error:
            self._rollback_existing()
            raise _refuse("publication_uncertain") from None
        finally:
            connection.close()
            self._connection = None
        log.debug("[Knowledge.store] op=commit outcome=ok")

    def _commit_pending(self, lease: StorageLease) -> None:
        connection = self._connection
        assert connection is not None
        try:
            connection.execute("COMMIT")
        except sqlite3.Error:
            with contextlib.suppress(sqlite3.Error):
                connection.execute("ROLLBACK")
            connection.close()
            self._connection = None
            with contextlib.suppress(OSError):
                os.unlink(self.location.pending)
            with contextlib.suppress(OSError):
                os.unlink(self.location.pending_journal)
            raise _refuse("publication_uncertain") from None
        connection.close()
        self._connection = None
        try:
            if _leaf_kind(self.location.pending_journal) != "missing":
                raise _refuse("storage_unavailable")
            if _leaf_kind(self.location.database) != "missing":
                raise _refuse("storage_unavailable")
            fd = os.open(
                self.location.pending,
                os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC,
            )
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
            os.replace(self.location.pending, self.location.database)
        except KnowledgeStoreError:
            self._clean_pending()
            raise
        except OSError:
            self._clean_pending()
            raise _refuse("publication_uncertain") from None
        try:
            dir_fd = os.open(
                self.location.checkout_dir,
                os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC,
            )
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        except OSError:
            raise _refuse("publication_uncertain") from None
        log.debug("[Knowledge.store] op=commit outcome=bootstrap")

    def _rollback_existing(self) -> None:
        connection = self._connection
        if connection is None:
            return
        with contextlib.suppress(sqlite3.Error):
            connection.execute("ROLLBACK")
        with contextlib.suppress(sqlite3.Error):
            connection.close()
        self._connection = None

    def _clean_pending(self) -> None:
        with contextlib.suppress(OSError):
            os.unlink(self.location.pending)
        with contextlib.suppress(OSError):
            os.unlink(self.location.pending_journal)

    def abort(self) -> None:
        self._aborted = True
        if self._connection is None:
            return
        if self._pending:
            connection = self._connection
            with contextlib.suppress(sqlite3.Error):
                connection.execute("ROLLBACK")
            with contextlib.suppress(sqlite3.Error):
                connection.close()
            self._connection = None
            self._clean_pending()
            return
        self._rollback_existing()

    # ------------------------------------------------------------------
    # Retention
    # ------------------------------------------------------------------
    def prune(self, lease: StorageLease, *, owner_key: str, keep_latest: int) -> int:
        started = time.monotonic()
        if not lease.exclusive:
            raise _refuse("storage_unavailable")
        _validate_digest(owner_key)
        if type(keep_latest) is not int or keep_latest < 0 or keep_latest > MAX_ROWS:
            raise _refuse("capacity")
        lease.verify()
        if _leaf_kind(self.location.database) == "missing":
            return 0
        try:
            connection = _open_existing(self.location, writable=True)
        except CodeIndexError as error:
            raise _translate(error) from None
        try:
            connection.execute("BEGIN IMMEDIATE")
            try:
                cursor = connection.execute(
                    "DELETE FROM facts WHERE owner_key=? AND slot_key NOT IN ("
                    "SELECT slot_key FROM facts WHERE owner_key=? "
                    "ORDER BY sequence DESC, slot_key ASC LIMIT ?)",
                    (owner_key, owner_key, keep_latest),
                )
                affected = cursor.rowcount
                if type(affected) is not int or affected < 0:
                    raise _refuse("storage_unavailable")
                if affected == 0:
                    connection.execute("ROLLBACK")
                    log.debug(
                        "[Knowledge.store] op=prune affected=0 elapsed=%s",
                        _bucket(int((time.monotonic() - started) * 1000)),
                    )
                    return 0
                journal = _journal_identity(self.location)
                database_identity = _file_identity(self.location.database)
                if database_identity is None:
                    raise _refuse("unsafe_storage")
            except BaseException:
                with contextlib.suppress(sqlite3.Error):
                    connection.execute("ROLLBACK")
                raise
            try:
                if _journal_identity(self.location) != journal or _file_identity(
                    self.location.database
                ) != database_identity:
                    raise _refuse("unsafe_storage")
                connection.execute("COMMIT")
            except sqlite3.Error:
                raise _refuse("publication_uncertain") from None
        except KnowledgeStoreError:
            raise
        except sqlite3.Error as error:
            if "FULL" in str(error) or "capacity" in str(error):
                raise _refuse("capacity") from None
            raise _refuse("storage_unavailable") from None
        finally:
            connection.close()
        log.debug(
            "[Knowledge.store] op=prune affected=%s elapsed=%s",
            affected,
            _bucket(int((time.monotonic() - started) * 1000)),
        )
        return affected


__all__ = [
    "KnowledgeSqliteStore",
    "KnowledgeStoreError",
    "MAX_DB_BYTES",
    "MAX_PAYLOAD_BYTES",
    "MAX_ROWS",
    "PAGE_SIZE",
    "StorageLease",
    "acquire_lease",
    "row_checksum",
]
