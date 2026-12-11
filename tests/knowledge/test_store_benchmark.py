"""Validity controls for the developer-only knowledge store harness."""

from __future__ import annotations

import json
import sqlite3
import subprocess
from pathlib import Path

import pytest

from benchmarks.knowledge_overhead import (
    BenchmarkError,
    nearest_rank,
    pair_order,
    publish_receipt,
)
from benchmarks.knowledge_store import (
    ARMS,
    MAX_PAYLOAD_BYTES,
    build_specs,
    collect_evidence,
    evaluate_limits,
    validate_loaded_source,
)
from lean_weave.config.models import ContextConfig
from lean_weave.context.models import content_digest
from lean_weave.context.repository import Repository
from lean_weave.knowledge.store import KnowledgeStore

RENDER = (
    "from lean_weave.context.models import X\n"
    "\n"
    "\n"
    "def render_system(constraints: list[str]) -> str:\n"
    '    return " ".join(constraints)\n'
)
MODELS = "def X():\n    return 1\n"
TEST_FILE = "def test_identity():\n    assert True\n"


def _fixture_repo(root: Path) -> tuple[Repository, dict[str, bytes]]:
    files = {
        "src/lean_weave/context/render.py": RENDER,
        "src/lean_weave/context/models.py": MODELS,
        "tests/code_index/test_identity.py": TEST_FILE,
    }
    blobs: dict[str, bytes] = {}
    for path, text in files.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        data = text.encode("utf-8")
        target.write_bytes(data)
        blobs[path] = data
    return Repository(root=root, config=ContextConfig(), strict_source=True), blobs


def test_percentile_and_pair_order_are_deterministic():
    assert nearest_rank([5, 1, 4, 2, 3], 0.50) == 3
    assert nearest_rank([5, 1, 4, 2, 3], 0.95) == 5
    assert [pair_order(index) for index in range(4)] == ["AB", "BA", "AB", "BA"]


def test_foreign_loaded_source_tree_is_rejected(tmp_path: Path):

    root = tmp_path / "repo"
    root.mkdir()
    inside = root / "src" / "lean_weave" / "__init__.py"
    inside.parent.mkdir(parents=True)
    inside.write_text("", encoding="utf-8")
    outside = tmp_path / "other" / "__init__.py"
    outside.parent.mkdir()
    outside.write_text("", encoding="utf-8")
    assert validate_loaded_source(root, inside) == inside.resolve()
    with pytest.raises(BenchmarkError) as caught:
        validate_loaded_source(root, outside)
    assert caught.value.code == "foreign_source_tree"


def test_collect_evidence_small_fixture(tmp_path: Path):
    root = tmp_path / "repo"
    root.mkdir()
    parent = tmp_path / "cache"
    parent.mkdir(mode=0o700)
    repository, blobs = _fixture_repo(root)
    specs = build_specs(blobs)
    evidence = collect_evidence(repository, specs, parent=parent, pairs=1)
    measurements = evidence["measurements"]
    assert len(measurements) == len(ARMS) * 3 * 1
    assert {item.arm for item in measurements} == set(ARMS)
    storage = evidence["storage"]
    assert storage["max_payload"] <= MAX_PAYLOAD_BYTES
    assert all(not item["present"] for item in storage["arms"]["cold_query"])
    assert all(item["present"] for item in storage["arms"]["first_refresh"])
    limits = evaluate_limits(
        measurements,
        max_payload=storage["max_payload"],
        max_main_bytes=storage["max_main_bytes"],
        pairs_per_selector=1,
    )
    assert isinstance(limits["passed"], bool)
    assert set(limits["arms"]) == set(ARMS)


def test_first_refresh_bases_are_empty_and_warm_bases_are_seeded(tmp_path: Path):
    root = tmp_path / "repo"
    root.mkdir()
    parent = tmp_path / "cache"
    parent.mkdir(mode=0o700)
    repository, blobs = _fixture_repo(root)
    evidence = collect_evidence(repository, build_specs(blobs), parent=parent, pairs=1)
    arms = evidence["storage"]["arms"]
    assert all(not item["present"] for item in arms["cold_query"])
    assert all(item["present"] and item["rows"] == 1 for item in arms["warm_query"])


def test_update_uses_both_raw_variants_with_identical_canonical_bytes(tmp_path: Path):
    root = tmp_path / "repo"
    root.mkdir()
    parent = tmp_path / "cache"
    parent.mkdir(mode=0o700)
    repository, blobs = _fixture_repo(root)
    evidence = collect_evidence(repository, build_specs(blobs), parent=parent, pairs=2)
    updates = [item for item in evidence["measurements"] if item.arm == "update"]
    assert {item.raw_variant for item in updates} == {"lf", "crlf"}
    lf = RENDER.replace("\r\n", "\n").encode()
    crlf = lf.replace(b"\n", b"\r\n")
    assert lf != crlf
    assert content_digest(lf.decode()) == content_digest(
        crlf.decode().replace("\r\n", "\n")
    )


def test_warm_query_does_not_write_rows(tmp_path: Path):
    root = tmp_path / "repo"
    root.mkdir()
    parent = tmp_path / "cache"
    parent.mkdir(mode=0o700)
    repository, blobs = _fixture_repo(root)
    specs = build_specs(blobs)
    store = KnowledgeStore(repository, cache_base=parent, owner=b"k" * 32)
    store.refresh(
        specs[0].selector,
        source_paths=(
            "src/lean_weave/context/render.py",
            "src/lean_weave/context/models.py",
            "tests/code_index/test_identity.py",
        ),
        entry_paths=("src/lean_weave/context/render.py",),
    )
    before = _rows(parent)
    result = store.query(
        specs[0].selector,
        source_paths=(
            "src/lean_weave/context/render.py",
            "src/lean_weave/context/models.py",
            "tests/code_index/test_identity.py",
        ),
        entry_paths=("src/lean_weave/context/render.py",),
    )
    assert result.changed is False
    assert _rows(parent) == before


def _rows(base: Path) -> tuple[int, int]:

    files = list((base / "lean-weave" / "knowledge-store").glob("*/cache.sqlite3"))
    assert len(files) == 1
    connection = sqlite3.connect(f"{files[0].as_uri()}?mode=ro", uri=True, timeout=0)
    try:
        rows = int(connection.execute("SELECT COUNT(*) FROM facts").fetchone()[0])
        sequence = int(connection.execute("SELECT sequence FROM meta").fetchone()[0])
    finally:
        connection.close()
    return rows, sequence


def test_store_operations_do_not_dispatch_subprocesses(tmp_path: Path, monkeypatch):

    root = tmp_path / "repo"
    root.mkdir()
    parent = tmp_path / "cache"
    parent.mkdir(mode=0o700)
    repository, blobs = _fixture_repo(root)
    spec = build_specs(blobs)[0]
    source_paths = (
        "src/lean_weave/context/render.py",
        "src/lean_weave/context/models.py",
        "tests/code_index/test_identity.py",
    )
    monkeypatch.setattr(
        subprocess, "run", lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError())
    )
    monkeypatch.setattr(
        subprocess, "Popen", lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError())
    )
    store = KnowledgeStore(repository, cache_base=parent, owner=b"k" * 32)
    assert store.refresh(
        spec.selector, source_paths=source_paths, entry_paths=("src/lean_weave/context/render.py",)
    ).state == "verified"
    assert store.query(
        spec.selector, source_paths=source_paths, entry_paths=("src/lean_weave/context/render.py",)
    ).changed is False


def test_receipt_is_immutable_and_requires_private_parent(tmp_path: Path):

    checkout = tmp_path / "repo"
    checkout.mkdir()
    private = tmp_path / "receipts"
    private.mkdir(mode=0o700)
    output = private / "receipt.json"
    publish_receipt(output, {"value": 1}, checkout)
    first = output.read_bytes()
    with pytest.raises(BenchmarkError) as caught:
        publish_receipt(output, {"value": 2}, checkout)
    assert caught.value.code == "target_exists"
    assert output.read_bytes() == first
    assert json.loads(first) == {"value": 1}

    unsafe = checkout / "receipt.json"
    with pytest.raises(BenchmarkError) as caught:
        publish_receipt(unsafe, {"value": 3}, checkout)
    assert caught.value.code == "unsafe_output"
