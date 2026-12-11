"""Lifecycle and isolation tests for the explicit knowledge observation store."""

from __future__ import annotations

import contextlib
import dataclasses
import fcntl
import json
import multiprocessing
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

import lean_weave.knowledge.projection as projection
import lean_weave.knowledge.store as store_module
from lean_weave.code_index.identity import resolve_checkout
from lean_weave.config.models import ContextConfig
from lean_weave.context.repository import Repository, SourceScan
from lean_weave.knowledge import _sqlite_store as storage
from lean_weave.knowledge.contracts import KnowledgeError
from lean_weave.knowledge.extraction import (
    EvidenceIssue,
    _checked_evidence,
    extract_evidence,
)
from lean_weave.knowledge.store import (
    FactSelector,
    KnowledgeStore,
    KnowledgeStoreError,
)

OWNER = b"o" * 32
OTHER_OWNER = b"x" * 32

MOD = (
    "from pkg.other import thing\n"
    "\n"
    "\n"
    "def run(value: int) -> int:\n"
    "    return thing(value)\n"
)
OTHER = "def thing(value: int) -> int:\n    return value + 1\n"


def write_tree(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="")


def make_repo(
    root: Path, files: dict[str, str], *, config: ContextConfig | None = None
) -> Repository:
    write_tree(root, files)
    return Repository(root=root, config=config, strict_source=True)


@pytest.fixture
def project(tmp_path: Path):
    root = tmp_path / "repo"
    root.mkdir()
    base = tmp_path / "cache"
    base.mkdir(mode=0o700)
    files = {"src/pkg/mod.py": MOD, "src/pkg/other.py": OTHER}
    repo = make_repo(root, files)
    store = KnowledgeStore(repo, cache_base=base, owner=OWNER)
    return root, base, repo, store


SOURCE = ("src/pkg/mod.py", "src/pkg/other.py")
ENTRY = ("src/pkg/mod.py",)
FILE = FactSelector("file_anchor", "src/pkg/mod.py")
SIGNATURE = FactSelector("declared_signature", "src/pkg/mod.py", start_line=4)
IMPORT = FactSelector("static_import", "src/pkg/mod.py", start_line=1)


def test_cold_query_is_missing_without_disk(project):
    _root, base, _repo, store = project
    result = store.query(FILE, source_paths=SOURCE, entry_paths=ENTRY)
    assert result.state == "missing"
    assert result.fact is None
    assert not (base / "lean-weave").exists()


def test_refresh_reopen_and_noop(project):
    _root, _base, _repo, store = project
    created = store.refresh(FILE, source_paths=SOURCE, entry_paths=ENTRY)
    assert created.state == "verified"
    assert created.changed is True
    assert created.fact is not None

    reopened = KnowledgeStore(project[2], cache_base=project[1], owner=OWNER)
    warm = reopened.query(FILE, source_paths=SOURCE, entry_paths=ENTRY)
    assert warm.state == "verified"
    assert warm.changed is False
    assert warm.fact == created.fact

    repeat = reopened.refresh(FILE, source_paths=SOURCE, entry_paths=ENTRY)
    assert repeat.state == "verified"
    assert repeat.changed is False


def test_signature_and_import_refresh(project):
    _root, _base, _repo, store = project
    signature = store.refresh(SIGNATURE, source_paths=SOURCE, entry_paths=ENTRY)
    assert signature.state == "verified"
    assert signature.fact is not None
    assert signature.fact.origin.span is not None
    assert signature.fact.origin.span.start_line == 4

    imported = store.refresh(IMPORT, source_paths=SOURCE, entry_paths=ENTRY)
    assert imported.state == "verified"
    assert imported.fact is not None
    assert imported.fact.target is not None
    assert imported.fact.target.path == "src/pkg/other.py"


def test_owner_and_scope_isolation(project):
    _root, base, repo, store = project
    assert store.refresh(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"
    other = KnowledgeStore(repo, cache_base=base, owner=OTHER_OWNER)
    assert other.query(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "missing"

    wrong_scope = FactSelector("file_anchor", "vendor/other.py")
    with pytest.raises(KnowledgeError) as caught:
        store.query(wrong_scope, source_paths=SOURCE, entry_paths=("src/pkg/other.py",))
    assert caught.value.code == "invalid_input"


def test_raw_only_crlf_change_is_stale_then_replaced(project):
    root, _base, _repo, store = project
    assert store.refresh(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"
    path = root / "src/pkg/mod.py"
    path.write_bytes(MOD.replace("\n", "\r\n").encode("utf-8"))
    stale = store.query(FILE, source_paths=SOURCE, entry_paths=ENTRY)
    assert stale.state == "stale"
    replaced = store.refresh(FILE, source_paths=SOURCE, entry_paths=ENTRY)
    assert replaced.state == "verified"
    assert replaced.changed is True


def test_dependency_and_unrelated_admitted_change_are_stale(project):
    root, _base, _repo, store = project
    assert store.refresh(IMPORT, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"
    (root / "src/pkg/other.py").write_text(
        "def thing(value: int) -> int:\n    return value + 2\n", encoding="utf-8"
    )
    assert store.query(IMPORT, source_paths=SOURCE, entry_paths=ENTRY).state == "stale"

    repo = store.repository
    files = {"src/pkg/mod.py": MOD, "src/pkg/other.py": OTHER, "src/pkg/extra.py": "value = 1\n"}
    write_tree(root, files)
    wider = KnowledgeStore(repo, cache_base=project[1], owner=OWNER)
    scope = SOURCE + ("src/pkg/extra.py",)
    assert wider.refresh(SIGNATURE, source_paths=scope, entry_paths=ENTRY).changed is True
    (root / "src/pkg/extra.py").write_text("value = 2\n", encoding="utf-8")
    assert wider.query(SIGNATURE, source_paths=scope, entry_paths=ENTRY).state == "stale"


def test_ambiguous_import_yields_conflict_without_write(project):

    evidence = (
        store_module.SourceEvidence(
            kind="source",
            path="src/pkg/mod.py",
            source_digest="sha256:" + "1" * 64,
            raw_revision="sha256:" + "1" * 64,
            span=store_module.SourceSpan(start_line=1, end_line=1),
            span_sha256="2" * 64,
        ),
        store_module.SourceEvidence(
            kind="source",
            path="src/pkg/other.py",
            source_digest="sha256:" + "3" * 64,
            raw_revision="sha256:" + "3" * 64,
            span=store_module.SourceSpan(start_line=1, end_line=2),
            span_sha256="4" * 64,
        ),
    )
    batch = store_module.EvidenceBatch(
        scope_key="a" * 64,
        scope_revision="b" * 64,
        entry_paths=("src/pkg/mod.py",),
        evidence=evidence,
        observations=(
            store_module.EvidenceObservation(
                kind="static_import", origin=0, target=1
            ),
        ),
        issues=(
            EvidenceIssue(code="import_ambiguous", origin=0),
        ),
    )
    candidate, ambiguous = store_module._select(
        batch, FactSelector("static_import", "src/pkg/mod.py", start_line=1)
    )
    assert candidate is None
    assert ambiguous is True


def test_forged_revision_without_matching_checksum_is_corrupt(project):
    _root, _base, _repo, store = project
    assert store.refresh(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"
    # Rewriting only the revision leaves a row that can no longer be decoded.

    location = store_module.knowledge_store_location(
        store_module.resolve_checkout(project[0]),
        cache_base=project[1],
        source_root=project[0],
    )
    with sqlite3.connect(location.database) as connection:
        connection.execute("UPDATE facts SET scope_revision=?", ("a" * 64,))
        connection.commit()
    # decode rejects the forged revision as corrupt rather than silently
    # treating it as a missing candidate.
    with pytest.raises(KnowledgeStoreError) as caught:
        store.query(FILE, source_paths=SOURCE, entry_paths=ENTRY)
    assert caught.value.code == "corrupt_store"


def test_corrupt_row_is_not_overwritten_by_refresh(project):
    _root, _base, _repo, store = project
    assert store.refresh(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"

    location = store_module.knowledge_store_location(
        store_module.resolve_checkout(project[0]),
        cache_base=project[1],
        source_root=project[0],
    )
    with sqlite3.connect(location.database) as connection:
        connection.execute("UPDATE facts SET checksum=?", ("0" * 64,))
        connection.commit()
    before = location.database.read_bytes()
    with pytest.raises(KnowledgeStoreError) as caught:
        store.refresh(FILE, source_paths=SOURCE, entry_paths=ENTRY)
    assert caught.value.code == "corrupt_store"
    assert location.database.read_bytes() == before


def test_final_revocation_beats_provisional_storage_error(project, monkeypatch):
    seen: set[str] = set()

    def revoke(path: str) -> bool:
        if path in seen:
            return False
        seen.add(path)
        return True


    monkeypatch.setattr(
        store_module,
        "acquire_lease",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            KnowledgeStoreError("storage_unavailable")
        ),
    )
    with pytest.raises(KnowledgeError) as caught:
        project[3].refresh(
            FILE, source_paths=SOURCE, entry_paths=ENTRY, read_filter=revoke
        )
    assert caught.value.code == "scope_unavailable"


def test_busy_and_unavailable_preserve_codes(project, monkeypatch):

    for code in ("busy", "storage_unavailable"):
        monkeypatch.setattr(
            store_module,
            "acquire_lease",
            lambda *args, _code=code, **kwargs: (_ for _ in ()).throw(
                KnowledgeStoreError(_code)
            ),
        )
        with pytest.raises(KnowledgeStoreError) as caught:
            project[3].query(FILE, source_paths=SOURCE, entry_paths=ENTRY)
        assert caught.value.code == code


def test_invalid_selectors(project):
    store = project[3]
    cases = [
        FactSelector("file_anchor", "src/pkg/mod.py", start_line=1),
        FactSelector("declared_signature", "src/pkg/mod.py"),
        FactSelector("static_reference_candidate", "src/pkg/mod.py", start_line=1),
        FactSelector("unknown", "src/pkg/mod.py"),
        FactSelector("file_anchor", "vendor/other.py"),
    ]
    for selector in cases:
        with pytest.raises(KnowledgeError) as caught:
            store.query(selector, source_paths=SOURCE, entry_paths=ENTRY)
        assert caught.value.code == "invalid_input"


def test_unsupported_public_kind_is_not_stored(project):
    store = project[3]
    with pytest.raises(KnowledgeError) as caught:
        store.refresh(
            FactSelector("export_name", "src/pkg/mod.py"),
            source_paths=SOURCE,
            entry_paths=ENTRY,
        )
    assert caught.value.code == "invalid_input"


def test_empty_file_anchor(project):
    root, _base, repo, store = project
    (root / "src/pkg/empty.py").write_text("", encoding="utf-8")
    scope = SOURCE + ("src/pkg/empty.py",)
    selector = FactSelector("file_anchor", "src/pkg/empty.py")
    result = store.refresh(selector, source_paths=scope, entry_paths=("src/pkg/mod.py",))
    assert result.state == "verified"
    assert result.fact is not None
    assert result.fact.origin.span is None


def test_renamed_source_is_scope_refusal(project):
    root, _base, _repo, store = project
    assert store.refresh(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"
    (root / "src/pkg/mod.py").rename(root / "src/pkg/renamed.py")
    with pytest.raises(KnowledgeError) as caught:
        store.query(FILE, source_paths=SOURCE, entry_paths=ENTRY)
    assert caught.value.code in {"evidence_unknown", "scope_unavailable"}


def test_storage_replacement_before_commit(project):

    _root, _base, repo, store = project
    selector = FILE
    location = store_module.knowledge_store_location(
        store_module.resolve_checkout(project[0]),
        cache_base=project[1],
        source_root=project[0],
    )
    sqlite = storage.KnowledgeSqliteStore(location)
    row_owner = store_module._owner_key(OWNER)
    slot = store_module._slot_key(
        location.checkout_key, row_owner, SOURCE, ENTRY, selector
    )

    payload = b"{}"
    row = storage.StoredFactRow(
        row_owner,
        slot,
        "a" * 64,
        payload,
        storage.row_checksum(
            checkout_key=location.checkout_key,
            owner_key=row_owner,
            slot_key=slot,
            scope_revision="a" * 64,
            payload=payload,
        ),
        1,
    )
    with storage.acquire_lease(location, exclusive=True, create=True) as lease:
        sqlite.stage_put(lease, row)
        replacement = location.lock.with_name("replacement.lock")
        replacement.write_bytes(b"x")
        os.chmod(replacement, 0o600)
        os.replace(replacement, location.lock)
        with pytest.raises(KnowledgeStoreError) as caught:
            sqlite.commit(lease)
    assert caught.value.code == "unsafe_storage"


def test_extraction_seam_still_refuses_revoked_filter(tmp_path: Path, monkeypatch):

    root = tmp_path / "repo"
    root.mkdir()
    repo = make_repo(root, {"src/pkg/mod.py": "value = 1\n"})
    monkeypatch.setattr(SourceScan, "revalidate", lambda self: False)
    with pytest.raises(KnowledgeError) as caught:
        extract_evidence(
            repo,
            source_paths=("src/pkg/mod.py",),
            entry_paths=("src/pkg/mod.py",),
        )
    assert caught.value.code == "scope_unavailable"


def test_static_reference_candidate_is_inferred(project):
    _root, _base, _repo, store = project
    selector = FactSelector(
        "static_reference_candidate",
        "src/pkg/mod.py",
        start_line=4,
        reference_line=5,
        target_path="src/pkg/other.py",
        target_start_line=1,
    )
    result = store.refresh(selector, source_paths=SOURCE, entry_paths=ENTRY)
    assert result.state == "inferred"
    assert result.fact is not None
    assert result.fact.state == "inferred"
    assert result.fact.relation in {"imported_definition", "qualified_module_definition", "same_file_definition"}
    assert result.fact.target is not None
    assert result.fact.target.path == "src/pkg/other.py"
    warm = store.query(selector, source_paths=SOURCE, entry_paths=ENTRY)
    assert warm.state == "inferred"
    assert warm.changed is False


def _location(project):

    return store_module.knowledge_store_location(
        store_module.resolve_checkout(project[0]),
        cache_base=project[1],
        source_root=project[0],
    )


def _rewrite_payload(location, mutate):

    with sqlite3.connect(location.database) as connection:
        revision, owner, slot, payload = connection.execute(
            "SELECT scope_revision, owner_key, slot_key, payload FROM facts"
        ).fetchone()
        document = json.loads(payload)
        mutate(document)
        rewritten = json.dumps(
            document, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")
        checksum = storage.row_checksum(
            checkout_key=location.checkout_key,
            owner_key=owner,
            slot_key=slot,
            scope_revision=revision,
            payload=rewritten,
        )
        connection.execute(
            "UPDATE facts SET payload=?, checksum=? WHERE owner_key=? AND slot_key=?",
            (sqlite3.Binary(rewritten), checksum, owner, slot),
        )
        connection.commit()


def test_forged_same_revision_payload_is_conflict(project):
    _root, _base, _repo, store = project
    assert store.refresh(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"
    location = _location(project)
    before = location.database.read_bytes()
    _rewrite_payload(
        location, lambda document: document.__setitem__("observation_digest", "0" * 64)
    )
    result = store.query(FILE, source_paths=SOURCE, entry_paths=ENTRY)
    assert result.state == "conflict"
    assert result.fact is None
    assert result.changed is False


def test_fake_verified_candidate_is_corrupt(project):
    _root, _base, _repo, store = project
    selector = FactSelector(
        "static_reference_candidate",
        "src/pkg/mod.py",
        start_line=4,
        reference_line=5,
        target_path="src/pkg/other.py",
        target_start_line=1,
    )
    assert store.refresh(selector, source_paths=SOURCE, entry_paths=ENTRY).state == "inferred"
    location = _location(project)
    _rewrite_payload(
        location, lambda document: document.__setitem__("state", "verified")
    )
    before = location.database.read_bytes()
    with pytest.raises(KnowledgeStoreError) as caught:
        store.refresh(selector, source_paths=SOURCE, entry_paths=ENTRY)
    assert caught.value.code == "corrupt_store"
    assert location.database.read_bytes() == before


def test_malformed_linkage_is_corrupt(project):
    _root, _base, _repo, store = project
    assert store.refresh(SIGNATURE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"
    location = _location(project)

    def move_origin(document):
        document["origin"]["start_line"] = 1

    _rewrite_payload(location, move_origin)
    before = location.database.read_bytes()
    with pytest.raises(KnowledgeStoreError) as caught:
        store.query(SIGNATURE, source_paths=SOURCE, entry_paths=ENTRY)
    assert caught.value.code == "corrupt_store"
    assert location.database.read_bytes() == before


def test_same_revision_without_candidate_is_conflict(project):

    _root, _base, repo, store = project
    row = SimpleNamespace(scope_revision="a" * 64, payload=b"{}")
    existing = SimpleNamespace(scope_revision="a" * 64)
    batch = store_module.EvidenceBatch(
        scope_key="a" * 64,
        scope_revision="b" * 64,
        entry_paths=ENTRY,
        evidence=(),
        observations=(),
        issues=(),
    )
    result, write = store._decide(
        operation="refresh",
        batch=batch,
        selector=FILE,
        candidate=None,
        ambiguous=False,
        row=row,
        existing=existing,
        proof_revision="a" * 64,
    )
    assert result.state == "conflict"
    assert write is None


def test_prune_is_owner_local_and_bounded(project):
    _root, base, repo, store = project
    other = KnowledgeStore(repo, cache_base=base, owner=OTHER_OWNER)
    assert store.refresh(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"
    assert store.refresh(SIGNATURE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"
    assert store.refresh(IMPORT, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"
    assert other.refresh(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"

    assert store.prune(keep_latest=1) == 2
    assert store.prune(keep_latest=1) == 0
    assert store.query(IMPORT, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"
    assert store.query(SIGNATURE, source_paths=SOURCE, entry_paths=ENTRY).state == "missing"
    assert other.query(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"

    assert store.prune(keep_latest=0) == 1
    assert store.query(IMPORT, source_paths=SOURCE, entry_paths=ENTRY).state == "missing"
    assert other.query(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"


def test_prune_absent_namespace_creates_nothing(project):
    _root, base, _repo, store = project
    assert store.prune(keep_latest=3) == 0
    assert not (base / "lean-weave").exists()


def test_prune_rejects_invalid_limits(project):
    store = project[3]
    for value in (-1, 1025, True, "1"):
        with pytest.raises(KnowledgeError) as caught:
            store.prune(keep_latest=value)  # type: ignore[arg-type]
        assert caught.value.code == "invalid_input"


def test_prune_capacity_can_free_a_slot(project):

    _root, _base, repo, store = project
    location = _location(project)
    owner_key = store_module._owner_key(OWNER)
    assert store.refresh(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"
    with sqlite3.connect(location.database) as connection:
        for index in range(1023):
            slot = f"{index:064x}"
            connection.execute(
                "INSERT INTO facts(owner_key, slot_key, scope_revision, payload, "
                "checksum, sequence) VALUES(?,?,?,?,?,?)",
                (owner_key, slot, "a" * 64, b"{}", "0" * 64, index + 2),
            )
        connection.execute("UPDATE meta SET sequence=?", (1024,))
        connection.commit()
    assert store.prune(keep_latest=10) == 1024 - 10
    assert store.refresh(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"


def test_public_extraction_is_unchanged(project):
    repo = project[2]
    public = extract_evidence(repo, source_paths=SOURCE, entry_paths=ENTRY)
    with _checked_evidence(repo, SOURCE, ENTRY, None) as private:
        assert private == public


def test_unsafe_cache_base_returns_fixed_storage_refusal(tmp_path: Path):
    root = tmp_path / "repo"
    root.mkdir()
    repo = make_repo(root, {"src/pkg/mod.py": MOD, "src/pkg/other.py": OTHER})
    unsafe = tmp_path / "cache"
    unsafe.mkdir(mode=0o755)
    os.chmod(unsafe, 0o755)

    for cache_base in (unsafe, Path("relative-cache"), tmp_path / "missing"):
        store = KnowledgeStore(repo, cache_base=cache_base, owner=OWNER)
        for operation in (store.query, store.refresh):
            with pytest.raises(KnowledgeStoreError) as caught:
                operation(FILE, source_paths=SOURCE, entry_paths=ENTRY)
            assert caught.value.code == "unsafe_storage"
    assert not (unsafe / "lean-weave").exists()


_CHILD_SCRIPT = """
import json
import sys
from pathlib import Path

from lean_weave.context.repository import Repository
from lean_weave.knowledge.store import FactSelector, KnowledgeStore, KnowledgeStoreError

root, cache, operation, owner, kind, path, start, sources, entries = sys.argv[1:10]
selector = FactSelector(kind, path, start_line=None if start == "" else int(start))
repository = Repository(Path(root), strict_source=True)
store = KnowledgeStore(
    repository, cache_base=Path(cache), owner=bytes.fromhex(owner)
)
try:
    result = getattr(store, operation)(
        selector,
        source_paths=tuple(sources.split(",")),
        entry_paths=tuple(entries.split(",")),
    )
    print(json.dumps({"state": result.state, "changed": result.changed}))
except KnowledgeStoreError as error:
    print(json.dumps({"error": error.code}))
"""


def _child_operation(root: Path, cache: Path, operation: str, selector: FactSelector):
    completed = subprocess.run(
        [
            sys.executable,
            "-c",
            _CHILD_SCRIPT,
            str(root),
            str(cache),
            operation,
            OWNER.hex(),
            selector.kind,
            selector.path,
            "" if selector.start_line is None else str(selector.start_line),
            ",".join(SOURCE),
            ",".join(ENTRY),
        ],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert completed.returncode == 0, completed.stderr
    return json.loads(completed.stdout)


def test_cross_process_warm_replay_is_read_only(project):
    _root, base, _repo, store = project
    assert store.refresh(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"
    location = _location(project)
    before = location.database.read_bytes()

    child = _child_operation(project[0], base, "query", FILE)

    assert child == {"state": "verified", "changed": False}
    assert location.database.read_bytes() == before


def test_cross_process_first_refresh_is_visible_to_parent(project):
    root, base, _repo, store = project
    assert store.query(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "missing"

    child = _child_operation(root, base, "refresh", FILE)

    assert child == {"state": "verified", "changed": True}
    parent = store.query(FILE, source_paths=SOURCE, entry_paths=ENTRY)
    assert parent.state == "verified"
    assert parent.fact is not None


def _git(root: Path, *args: str) -> str:
    completed = subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    return completed.stdout


def _init_git_repo(root: Path, files: dict[str, str]) -> None:
    write_tree(root, files)
    _git(root, "init", "-q")
    _git(root, "config", "user.name", "Knowledge Store Test")
    _git(root, "config", "user.email", "knowledge@example.invalid")
    _git(root, "config", "commit.gpgsign", "false")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "initial")


def test_sibling_git_worktree_is_a_separate_namespace(tmp_path: Path):
    if shutil.which("git") is None:
        pytest.skip("git is unavailable")
    main = tmp_path / "main"
    sibling = tmp_path / "sibling"
    main.mkdir()
    files = {"src/pkg/mod.py": MOD, "src/pkg/other.py": OTHER}
    _init_git_repo(main, files)
    _git(main, "worktree", "add", "-q", "--detach", str(sibling), "HEAD")

    base = tmp_path / "cache"
    base.mkdir(mode=0o700)
    main_store = KnowledgeStore(
        Repository(root=main, strict_source=True), cache_base=base, owner=OWNER
    )
    sibling_store = KnowledgeStore(
        Repository(root=sibling, strict_source=True), cache_base=base, owner=OWNER
    )

    assert main_store.refresh(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"
    assert sibling_store.query(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "missing"
    assert (
        sibling_store.refresh(FILE, source_paths=SOURCE, entry_paths=ENTRY).changed
        is True
    )
    assert main_store.query(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"
    namespaces = list((base / "lean-weave" / "knowledge-store").iterdir())
    assert len(namespaces) == 2


def test_recreated_checkout_recycled_key_rotated_owner_is_hidden(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    root = tmp_path / "repo"
    root.mkdir()
    base = tmp_path / "cache"
    base.mkdir(mode=0o700)
    files = {"src/pkg/mod.py": MOD, "src/pkg/other.py": OTHER}
    repo = make_repo(root, files)
    fixed = resolve_checkout(root)
    assert (
        KnowledgeStore(repo, cache_base=base, owner=OWNER)
        .refresh(FILE, source_paths=SOURCE, entry_paths=ENTRY)
        .state
        == "verified"
    )

    monkeypatch.setattr(projection, "resolve_checkout", lambda _root: fixed)
    monkeypatch.setattr(store_module, "resolve_checkout", lambda _root: fixed)
    shutil.rmtree(root)
    root.mkdir()
    recreated = make_repo(root, files)

    rotated = KnowledgeStore(recreated, cache_base=base, owner=OTHER_OWNER)
    assert rotated.query(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "missing"
    assert rotated.prune(keep_latest=0) == 0

    resumed = KnowledgeStore(recreated, cache_base=base, owner=OWNER)
    assert resumed.query(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"


def test_ambiguous_live_selector_retains_prior_row(
    project, monkeypatch: pytest.MonkeyPatch
):
    _root, _base, repo, store = project
    assert store.refresh(IMPORT, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"
    location = _location(project)
    before = location.database.read_bytes()
    public = extract_evidence(repo, source_paths=SOURCE, entry_paths=ENTRY)
    origin = next(
        observation.origin
        for observation in public.observations
        if observation.kind == "static_import"
        and public.evidence[observation.origin].path == "src/pkg/mod.py"
    )
    ambiguous = dataclasses.replace(
        public, issues=public.issues + (EvidenceIssue("import_ambiguous", origin),)
    )

    @contextlib.contextmanager
    def fake_checked_evidence(*_args: object, **_kwargs: object):
        yield ambiguous

    monkeypatch.setattr(store_module, "_checked_evidence", fake_checked_evidence)
    conflict = store.query(IMPORT, source_paths=SOURCE, entry_paths=ENTRY)
    assert conflict.state == "conflict"
    assert conflict.fact is None
    refreshed = store.refresh(IMPORT, source_paths=SOURCE, entry_paths=ENTRY)
    assert refreshed.state == "conflict"
    assert refreshed.changed is False
    assert location.database.read_bytes() == before


def test_warm_query_and_noop_refresh_leave_file_metadata(project):
    _root, _base, _repo, store = project
    assert store.refresh(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"
    location = _location(project)
    before = (location.database.stat().st_size, location.database.stat().st_mtime_ns)

    assert store.query(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"
    assert store.refresh(FILE, source_paths=SOURCE, entry_paths=ENTRY).changed is False

    after = (location.database.stat().st_size, location.database.stat().st_mtime_ns)
    assert before == after
    assert not location.database_journal.exists()
    for sidecar in location.unsafe_sidecars:
        assert not sidecar.exists()


def test_prune_leaves_other_owner_and_foreign_files_unchanged(project):
    root, base, repo, store = project
    other = KnowledgeStore(repo, cache_base=base, owner=OTHER_OWNER)
    assert store.refresh(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"
    assert other.refresh(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"

    location = _location(project)
    sqlite = storage.KnowledgeSqliteStore(location)
    owner_key = store_module._owner_key(OWNER)
    other_key = store_module._owner_key(OTHER_OWNER)
    slot = store_module._slot_key(location.checkout_key, other_key, SOURCE, ENTRY, FILE)
    with storage.acquire_lease(location, exclusive=False, create=False) as lease:
        other_row = sqlite.get(lease, other_key, slot)
    assert other_row is not None

    v2 = base / "lean-weave" / "context-cache" / "fixture" / "cache.sqlite3"
    v2.parent.mkdir(parents=True, exist_ok=True)
    v2.write_bytes(b"v2-fixture")
    checkpoint = root / ".lean-weave" / "workflow" / "checkpoint.json"
    checkpoint.parent.mkdir(parents=True, exist_ok=True)
    checkpoint.write_bytes(b'{"state":1}')

    assert store.prune(keep_latest=0) == 1
    assert v2.read_bytes() == b"v2-fixture"
    assert checkpoint.read_bytes() == b'{"state":1}'
    with storage.acquire_lease(location, exclusive=False, create=False) as lease:
        assert sqlite.get(lease, owner_key, slot) is None
        assert sqlite.get(lease, other_key, slot) == other_row


def _hold_lease(location, ready, release) -> None:
    with storage.acquire_lease(location, exclusive=True, create=False):
        ready.set()
        release.wait(10)


def _refresh_in_child(
    root: str,
    base: str,
    owner: bytes,
    selector: FactSelector,
    sources: tuple[str, ...],
    entries: tuple[str, ...],
    queue,
) -> None:
    try:
        repository = Repository(root=Path(root), strict_source=True)
        store = KnowledgeStore(repository, cache_base=Path(base), owner=owner)
        result = store.refresh(selector, source_paths=sources, entry_paths=entries)
        queue.put(("ok", result.state, result.changed))
    except KnowledgeStoreError as error:
        queue.put(("error", error.code))
    except BaseException as error:  # pragma: no cover - child diagnostics
        queue.put(("crash", type(error).__name__, str(error)))


def _fork_context():
    if "fork" not in multiprocessing.get_all_start_methods():
        pytest.skip("fork start method is unavailable")
    return multiprocessing.get_context("fork")


def test_prune_is_blocked_by_a_live_lease(project):
    context = _fork_context()
    _root, _base, _repo, store = project
    assert store.refresh(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"
    location = _location(project)
    ready = context.Event()
    release = context.Event()
    holder = context.Process(target=_hold_lease, args=(location, ready, release))
    holder.start()
    try:
        assert ready.wait(10)
        with pytest.raises(KnowledgeStoreError) as caught:
            store.prune(keep_latest=0)
        assert caught.value.code == "busy"
    finally:
        release.set()
        holder.join(10)
        if holder.is_alive():
            holder.terminate()


def test_refresh_started_during_prune_observes_post_prune_rows(project):
    context = _fork_context()
    root, base, _repo, store = project
    assert store.refresh(FILE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"
    assert store.refresh(SIGNATURE, source_paths=SOURCE, entry_paths=ENTRY).state == "verified"
    location = _location(project)
    owner_key = store_module._owner_key(OWNER)
    sqlite = storage.KnowledgeSqliteStore(location)
    queue = context.Queue()

    with storage.acquire_lease(location, exclusive=True, create=False) as lease:
        assert sqlite.prune(lease, owner_key=owner_key, keep_latest=1) == 1
        blocked = context.Process(
            target=_refresh_in_child,
            args=(str(root), str(base), OWNER, FILE, SOURCE, ENTRY, queue),
        )
        blocked.start()
        assert queue.get(timeout=20) == ("error", "busy")
        blocked.join(10)

    retried = context.Process(
        target=_refresh_in_child,
        args=(str(root), str(base), OWNER, FILE, SOURCE, ENTRY, queue),
    )
    retried.start()
    result = queue.get(timeout=30)
    retried.join(10)
    queue.close()
    assert result == ("ok", "verified", True)


def test_real_render_static_import_and_unrelated_test_drift(tmp_path: Path):
    repository_root = Path(__file__).resolve().parents[2]
    render_path = "src/lean_weave/context/render.py"
    models_path = "src/lean_weave/context/models.py"
    test_path = "tests/code_index/test_identity.py"
    render = (repository_root / render_path).read_text(encoding="utf-8")
    models = (repository_root / models_path).read_text(encoding="utf-8")
    identity = (repository_root / test_path).read_text(encoding="utf-8")
    start_line = next(
        index
        for index, line in enumerate(render.splitlines(), 1)
        if line.startswith("from lean_weave.context.models import")
    )

    root = tmp_path / "repo"
    root.mkdir()
    base = tmp_path / "cache"
    base.mkdir(mode=0o700)
    repo = make_repo(
        root, {render_path: render, models_path: models, test_path: identity}
    )
    store = KnowledgeStore(repo, cache_base=base, owner=OWNER)
    sources = (render_path, models_path, test_path)
    selector = FactSelector("static_import", render_path, start_line=start_line)

    result = store.refresh(selector, source_paths=sources, entry_paths=(render_path,))
    assert result.state == "verified"
    assert result.fact is not None
    assert result.fact.target is not None
    assert result.fact.target.path == models_path

    (root / test_path).write_text(identity + "\n# drift\n", encoding="utf-8")
    assert (
        store.query(selector, source_paths=sources, entry_paths=(render_path,)).state
        == "stale"
    )
