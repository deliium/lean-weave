"""Developer-only overhead harness for the explicit knowledge store.

The harness is not part of the product CLI. It binds one JSON receipt to the
local HEAD fixture blobs, the loaded first-party sources, the host and the
candidate benchmark, and never calls a provider or installs packages.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import platform
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

import lean_weave
import pydantic

from benchmarks.knowledge_overhead import (
    BenchmarkError,
    nearest_rank,
    pair_order,
    publish_receipt,
    summarize,
)
from lean_weave.config.models import ContextConfig
from lean_weave.context.repository import Repository
from lean_weave.knowledge._sqlite_store import (
    MAX_DB_BYTES,
    MAX_PAYLOAD_BYTES,
    MAX_ROWS,
    KnowledgeSqliteStore,
    StoredFactRow,
    acquire_lease,
    row_checksum,
)
from lean_weave.knowledge.contracts import KnowledgeError
from lean_weave.knowledge.extraction import extract_evidence
from lean_weave.knowledge.store import (
    EXTRACTION_PROOF_VERSION,
    FactSelector,
    KnowledgeStore,
    _build_fact,
    _encode_fact,
    _owner_key,
    _proof_revision,
    _select,
    _slot_key,
    knowledge_store_location,
)
from lean_weave.code_index.identity import resolve_checkout

EVIDENCE_VERSION = 1
PAIRS = 10
ARMS = ("cold_query", "first_refresh", "warm_query", "update")
MAX_WARM_MS = 100.0
MAX_WARM_RATIO = 2.0
MAX_COLD_MS = 100.0
MAX_FIRST_MS = 150.0
MAX_UPDATE_MS = 150.0
OWNER = b"k" * 32

FIXTURE_PATHS = (
    "src/lean_weave/context/render.py",
    "src/lean_weave/context/models.py",
    "tests/code_index/test_identity.py",
)
ENTRY_PATHS = ("src/lean_weave/context/render.py",)
SOURCE_DIGEST_PATHS = (
    "src/lean_weave/knowledge/__init__.py",
    "src/lean_weave/knowledge/contracts.py",
    "src/lean_weave/knowledge/projection.py",
    "src/lean_weave/knowledge/extraction.py",
    "src/lean_weave/knowledge/store.py",
    "src/lean_weave/knowledge/_sqlite_store.py",
    "src/lean_weave/code_index/identity.py",
    "src/lean_weave/context/models.py",
    "src/lean_weave/context/repository.py",
    "src/lean_weave/context/python_index.py",
    "src/lean_weave/errors.py",
    "src/lean_weave/logging_setup.py",
    "benchmarks/knowledge_overhead.py",
    "benchmarks/knowledge_store.py",
    "uv.lock",
)

_FIXED_DIAGNOSTIC = "knowledge_store: invalid evidence"


@dataclass(frozen=True)
class Spec:
    family: str
    selector: FactSelector


@dataclass(frozen=True)
class Measurement:
    arm: str
    family: str
    pair: int
    order: str
    direct_ns: int
    candidate_ns: int
    state: str
    changed: bool
    raw_variant: str


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _hash_file(path: Path) -> str:
    try:
        return _sha256(path.read_bytes())
    except OSError:
        raise BenchmarkError("fixture_missing") from None


def _clean_env() -> dict[str, str]:
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("GIT_") and key not in {"HOME", "XDG_CONFIG_HOME"}
    }
    env["GIT_CONFIG_GLOBAL"] = "/dev/null"
    env["GIT_CONFIG_SYSTEM"] = "/dev/null"
    env["GIT_OPTIONAL_LOCKS"] = "0"
    env["GIT_NO_LAZY_FETCH"] = "1"
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def _git(root: Path, *args: str, timeout: float = 10.0) -> bytes:
    try:
        completed = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            check=False,
            timeout=timeout,
            env=_clean_env(),
        )
    except (OSError, subprocess.SubprocessError):
        raise BenchmarkError("git_unavailable") from None
    if completed.returncode != 0:
        raise BenchmarkError("git_unavailable")
    return completed.stdout


def resolve_head_blobs(root: Path) -> tuple[str, str, dict[str, bytes]]:
    commit = _git(root, "rev-parse", "--verify", "HEAD^{commit}").strip().decode("ascii")
    tree = _git(root, "rev-parse", "HEAD^{tree}").strip().decode("ascii")
    if len(commit) not in {40, 64} or any(char not in "0123456789abcdef" for char in commit):
        raise BenchmarkError("git_unavailable")
    blobs: dict[str, bytes] = {}
    for path in FIXTURE_PATHS:
        data = _git(root, "cat-file", "blob", f"{commit}:{path}")
        if not data:
            raise BenchmarkError("fixture_missing")
        blobs[path] = data
    return commit, tree, blobs


def build_specs(blobs: Mapping[str, bytes]) -> list[Spec]:
    try:
        text = blobs["src/lean_weave/context/render.py"].decode("utf-8", "strict")
    except (KeyError, UnicodeDecodeError):
        raise BenchmarkError("fixture_missing") from None
    tree = ast.parse(text, filename="render.py")
    declarations = [
        node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == "render_system"
    ]
    imports = [
        node
        for node in tree.body
        if isinstance(node, ast.ImportFrom)
        and node.module == "lean_weave.context.models"
    ]
    if len(declarations) != 1 or len(imports) != 1:
        raise BenchmarkError("selector_ambiguous")
    return [
        Spec("file", FactSelector("file_anchor", "src/lean_weave/context/render.py")),
        Spec(
            "signature",
            FactSelector(
                "declared_signature",
                "src/lean_weave/context/render.py",
                start_line=declarations[0].lineno,
            ),
        ),
        Spec(
            "import",
            FactSelector(
                "static_import",
                "src/lean_weave/context/render.py",
                start_line=imports[0].lineno,
            ),
        ),
    ]


def _source_digests(root: Path) -> dict[str, str]:
    return {path: _hash_file(root / path) for path in SOURCE_DIGEST_PATHS}


def validate_loaded_source(root: Path, package_file: str | os.PathLike[str]) -> Path:
    """Refuse evidence produced by a first-party package outside this checkout."""

    try:
        resolved_root = Path(root).resolve(strict=True)
        resolved_package = Path(package_file).resolve(strict=True)
    except (OSError, RuntimeError, ValueError):
        raise BenchmarkError("foreign_source_tree") from None
    if not resolved_package.is_relative_to(resolved_root):
        raise BenchmarkError("foreign_source_tree")
    return resolved_package


def _normalize_variant(data: bytes, variant: str) -> bytes:
    text = data.decode("utf-8", "strict").replace("\r\n", "\n")
    if variant == "crlf":
        text = text.replace("\n", "\r\n")
    return text.encode("utf-8")


def _write_variant(root: Path, path: str, data: bytes, variant: str) -> None:
    target = root / path
    target.write_bytes(_normalize_variant(data, variant))


def _new_private_base(parent: Path, label: str) -> Path:
    base = parent / f".lw-v503-{label}-{uuid.uuid4().hex}"
    base.mkdir(mode=0o700)
    return base


def _direct_fact(
    repository: Repository,
    spec: Spec,
    source_paths: tuple[str, ...],
    entry_paths: tuple[str, ...],
):
    batch = extract_evidence(
        repository, source_paths=source_paths, entry_paths=entry_paths
    )
    candidate, ambiguous = _select(batch, spec.selector)
    if candidate is None or ambiguous:
        raise BenchmarkError("direct_missing")
    return _build_fact(batch, spec.selector, candidate, _proof_revision(batch.scope_revision))


def _storage_snapshot(base: Path) -> dict[str, Any]:
    database = base / "lean-weave" / "knowledge-store"
    files = list(database.glob("*/cache.sqlite3")) if database.exists() else []
    if not files:
        return {"present": False, "main_bytes": 0, "pages": 0, "rows": 0, "max_payload": 0, "sequence": 0}
    path = files[0]
    try:
        connection = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True, timeout=0)
    except sqlite3.Error:
        raise BenchmarkError("storage_unavailable") from None
    try:
        connection.execute("PRAGMA query_only=ON")
        pages = int(connection.execute("PRAGMA page_count").fetchone()[0])
        size = int(connection.execute("PRAGMA page_size").fetchone()[0])
        rows = int(connection.execute("SELECT COUNT(*) FROM facts").fetchone()[0])
        sequence = int(connection.execute("SELECT sequence FROM meta").fetchone()[0])
        longest = connection.execute("SELECT COALESCE(MAX(length(payload)),0) FROM facts").fetchone()[0]
    except sqlite3.Error:
        raise BenchmarkError("storage_unavailable") from None
    finally:
        connection.close()
    return {
        "present": True,
        "main_bytes": path.stat().st_size,
        "pages": pages,
        "page_size": size,
        "rows": rows,
        "max_payload": int(longest),
        "sequence": sequence,
    }


def _journal_sample(base: Path, repository: Repository, spec: Spec, source_paths, entry_paths):
    fact = _direct_fact(repository, spec, source_paths, entry_paths)
    checkout = resolve_checkout(repository.root)
    location = knowledge_store_location(checkout, cache_base=base, source_root=repository.root)
    sqlite = KnowledgeSqliteStore(location)
    owner_key = _owner_key(OWNER)
    slot_key = _slot_key(location.checkout_key, owner_key, source_paths, entry_paths, spec.selector)
    payload = _encode_fact(fact)
    row = StoredFactRow(
        owner_key,
        slot_key,
        fact.scope_revision,
        payload,
        row_checksum(
            checkout_key=location.checkout_key,
            owner_key=owner_key,
            slot_key=slot_key,
            scope_revision=fact.scope_revision,
            payload=payload,
        ),
        1,
    )
    with acquire_lease(location, exclusive=True, create=True) as lease:
        sqlite.stage_put(lease, row)
        journal = location.pending_journal
        pending = location.pending
        sample = {
            "pending_bytes": pending.stat().st_size if pending.exists() else 0,
            "journal_bytes": journal.stat().st_size if journal.exists() else 0,
        }
        sqlite.abort()
    return sample


def _run_child(kind: str, repository: Repository, base: Path, spec: Spec) -> int:
    script = (
        "import sys\n"
        "from pathlib import Path\n"
        "from lean_weave.config.models import ContextConfig\n"
        "from lean_weave.context.repository import Repository\n"
        "from lean_weave.knowledge.store import KnowledgeStore, FactSelector, KnowledgeStoreError\n"
        "root=Path(sys.argv[1]); cache=Path(sys.argv[2]); operation=sys.argv[3]\n"
        "kind=sys.argv[4]; path=sys.argv[5]; start=sys.argv[6]\n"
        "sources=tuple(sys.argv[7].split(',')); entries=tuple(sys.argv[8].split(','))\n"
        "owner=bytes.fromhex(sys.argv[9])\n"
        "selector=FactSelector(kind, path, start_line=None if start=='' else int(start))\n"
        "repo=Repository(root=root, config=ContextConfig(), strict_source=True)\n"
        "store=KnowledgeStore(repo, cache_base=cache, owner=owner)\n"
        "try:\n"
        "    result=getattr(store, operation)(selector, source_paths=sources, entry_paths=entries)\n"
        "    sys.exit(0 if result.state in ('verified','inferred','missing','stale','conflict') else 4)\n"
        "except KnowledgeStoreError as exc:\n"
        "    sys.exit(3 if exc.code=='busy' else 5)\n"
    )
    started = spec.selector.start_line
    try:
        completed = subprocess.run(
            [
                sys.executable,
                "-c",
                script,
                str(repository.root),
                str(base),
                kind,
                spec.selector.kind,
                spec.selector.path,
                "" if started is None else str(started),
                ",".join(FIXTURE_PATHS),
                ",".join(ENTRY_PATHS),
                OWNER.hex(),
            ],
            capture_output=True,
            check=False,
            timeout=30,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        )
    except (OSError, subprocess.SubprocessError):
        raise BenchmarkError("subprocess_unavailable") from None
    return completed.returncode


def _two_process_control(repository: Repository, parent: Path, spec: Spec) -> dict[str, Any]:
    base = _new_private_base(parent, "two-process")
    store = KnowledgeStore(repository, cache_base=base, owner=OWNER)
    before = store.query(spec.selector, source_paths=FIXTURE_PATHS, entry_paths=ENTRY_PATHS)
    child = _run_child("refresh", repository, base, spec)
    after = store.query(spec.selector, source_paths=FIXTURE_PATHS, entry_paths=ENTRY_PATHS)
    return {
        "control": "two_process",
        "before": before.state,
        "child_exit": child,
        "after": after.state,
        "ok": before.state == "missing" and child == 0 and after.state in {"verified", "inferred"},
    }


def _contention_control(repository: Repository, parent: Path, spec: Spec) -> dict[str, Any]:
    base = _new_private_base(parent, "contention")
    store = KnowledgeStore(repository, cache_base=base, owner=OWNER)
    seed = store.refresh(spec.selector, source_paths=FIXTURE_PATHS, entry_paths=ENTRY_PATHS)
    if seed.state not in {"verified", "inferred"}:
        raise BenchmarkError("control_failed")
    checkout = resolve_checkout(repository.root)
    location = knowledge_store_location(checkout, cache_base=base, source_root=repository.root)
    with acquire_lease(location, exclusive=True, create=False):
        child = _run_child("query", repository, base, spec)
    return {"control": "contention", "child_exit": child, "ok": child == 3}


def _noop_control(repository: Repository, parent: Path, spec: Spec) -> dict[str, Any]:
    base = _new_private_base(parent, "noop")
    store = KnowledgeStore(repository, cache_base=base, owner=OWNER)
    first = store.refresh(spec.selector, source_paths=FIXTURE_PATHS, entry_paths=ENTRY_PATHS)
    second = store.refresh(spec.selector, source_paths=FIXTURE_PATHS, entry_paths=ENTRY_PATHS)
    return {
        "control": "noop_refresh",
        "first_changed": first.changed,
        "second_changed": second.changed,
        "ok": first.changed is True and second.changed is False,
    }


def _prune_control(repository: Repository, parent: Path, specs: Sequence[Spec]) -> dict[str, Any]:
    base = _new_private_base(parent, "prune")
    store = KnowledgeStore(repository, cache_base=base, owner=OWNER)
    for spec in specs:
        store.refresh(spec.selector, source_paths=FIXTURE_PATHS, entry_paths=ENTRY_PATHS)
    deleted = store.prune(keep_latest=1)
    return {"control": "prune", "deleted": deleted, "ok": deleted == len(specs) - 1}


def collect_evidence(
    repository: Repository,
    specs: Sequence[Spec],
    *,
    parent: Path,
    clock: Callable[[], int] = time.perf_counter_ns,
    pairs: int = PAIRS,
) -> dict[str, Any]:
    """Run matched arms and return measurements plus storage evidence."""

    measurements: list[Measurement] = []
    storage: dict[str, Any] = {
        "arms": {},
        "max_payload": 0,
        "max_main_bytes": 0,
        "max_pages": 0,
        "journal_sample": None,
    }
    base_render = repository.root / FIXTURE_PATHS[0]
    original = base_render.read_bytes()
    try:
        for arm in ARMS:
            arm_storage: list[dict[str, Any]] = []
            for spec in specs:
                for pair in range(pairs):
                    label = f"{arm}-{spec.family}-{pair}"
                    base = _new_private_base(parent, label)
                    store = KnowledgeStore(repository, cache_base=base, owner=OWNER)
                    variant = "lf"
                    if arm == "warm_query":
                        seeded = store.refresh(
                            spec.selector,
                            source_paths=FIXTURE_PATHS,
                            entry_paths=ENTRY_PATHS,
                        )
                        if seeded.state not in {"verified", "inferred"}:
                            raise BenchmarkError("control_failed")
                    elif arm == "update":
                        seed_variant = "lf" if pair % 2 == 0 else "crlf"
                        variant = "crlf" if seed_variant == "lf" else "lf"
                        _write_variant(repository.root, FIXTURE_PATHS[0], original, seed_variant)
                        seeded = store.refresh(
                            spec.selector,
                            source_paths=FIXTURE_PATHS,
                            entry_paths=ENTRY_PATHS,
                        )
                        if seeded.state not in {"verified", "inferred"}:
                            raise BenchmarkError("control_failed")
                        _write_variant(repository.root, FIXTURE_PATHS[0], original, variant)
                    elif arm == "cold_query":
                        if _storage_snapshot(base)["present"]:
                            raise BenchmarkError("cold_not_empty")

                    direct = lambda: _direct_fact(repository, spec, FIXTURE_PATHS, ENTRY_PATHS)
                    if arm == "cold_query":
                        candidate = lambda: store.query(
                            spec.selector,
                            source_paths=FIXTURE_PATHS,
                            entry_paths=ENTRY_PATHS,
                        )
                    elif arm == "first_refresh":
                        candidate = lambda: store.refresh(
                            spec.selector,
                            source_paths=FIXTURE_PATHS,
                            entry_paths=ENTRY_PATHS,
                        )
                    elif arm == "warm_query":
                        candidate = lambda: store.query(
                            spec.selector,
                            source_paths=FIXTURE_PATHS,
                            entry_paths=ENTRY_PATHS,
                        )
                    else:
                        candidate = lambda: store.refresh(
                            spec.selector,
                            source_paths=FIXTURE_PATHS,
                            entry_paths=ENTRY_PATHS,
                        )

                    order = pair_order(pair)
                    if order == "AB":
                        started = clock()
                        direct()
                        direct_ns = clock() - started
                        started = clock()
                        result = candidate()
                        candidate_ns = clock() - started
                    else:
                        started = clock()
                        result = candidate()
                        candidate_ns = clock() - started
                        started = clock()
                        direct()
                        direct_ns = clock() - started

                    if arm == "cold_query":
                        expected = result.state == "missing" and result.changed is False
                    elif arm == "first_refresh":
                        expected = result.state in {"verified", "inferred"} and result.changed is True
                    elif arm == "warm_query":
                        expected = result.state in {"verified", "inferred"} and result.changed is False
                    else:
                        expected = result.state in {"verified", "inferred"} and result.changed is True
                    if not expected:
                        raise BenchmarkError("arm_mismatch")

                    snapshot = _storage_snapshot(base)
                    if snapshot["present"]:
                        storage["max_payload"] = max(storage["max_payload"], snapshot["max_payload"])
                        storage["max_main_bytes"] = max(storage["max_main_bytes"], snapshot["main_bytes"])
                        storage["max_pages"] = max(storage["max_pages"], snapshot["pages"])
                    arm_storage.append(snapshot)
                    measurements.append(
                        Measurement(
                            arm=arm,
                            family=spec.family,
                            pair=pair,
                            order=order,
                            direct_ns=direct_ns,
                            candidate_ns=candidate_ns,
                            state=result.state,
                            changed=result.changed,
                            raw_variant=variant,
                        )
                    )
            storage["arms"][arm] = arm_storage
        storage["journal_sample"] = _journal_sample(
            _new_private_base(parent, "journal"),
            repository,
            specs[0],
            FIXTURE_PATHS,
            ENTRY_PATHS,
        )
    finally:
        base_render.write_bytes(original)
        repository.refresh()
    return {"measurements": measurements, "storage": storage}


def evaluate_limits(
    measurements: Sequence[Measurement],
    *,
    max_payload: int,
    max_main_bytes: int,
    pairs_per_selector: int = PAIRS,
) -> dict[str, Any]:
    expected = len(ARMS) * 3 * pairs_per_selector
    if len(measurements) != expected:
        raise BenchmarkError("pair_count")
    if max_payload > MAX_PAYLOAD_BYTES or max_main_bytes > MAX_DB_BYTES:
        raise BenchmarkError("capacity")

    arms: dict[str, Any] = {}
    failures: list[str] = []
    for arm in ARMS:
        families: dict[str, Any] = {}
        for family in ("file", "signature", "import"):
            selected = [
                item
                for item in measurements
                if item.arm == arm and item.family == family
            ]
            if len(selected) != pairs_per_selector:
                raise BenchmarkError("stratum_missing")
            direct = summarize([item.direct_ns for item in selected])
            candidate = summarize([item.candidate_ns for item in selected])
            if arm == "cold_query":
                limit, ratio = MAX_COLD_MS, None
            elif arm == "first_refresh":
                limit, ratio = MAX_FIRST_MS, None
            elif arm == "update":
                limit, ratio = MAX_UPDATE_MS, None
            else:
                limit, ratio = MAX_WARM_MS, MAX_WARM_RATIO
            ok = candidate["p95_ms"] <= limit
            if ratio is not None:
                ok = ok and candidate["p95_ms"] <= ratio * max(direct["p95_ms"], 0.001)
            if not ok:
                failures.append(f"{arm}:{family}")
            families[family] = {
                "direct": direct,
                "candidate": candidate,
                "limit_ms": limit,
                "ratio_limit": ratio,
                "ok": ok,
            }
        arms[arm] = families
    return {
        "passed": not failures,
        "arms": arms,
        "failures": failures,
        "reason": "limits_passed" if not failures else "limits_missed",
    }


def _environment() -> dict[str, Any]:
    return {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "sqlite": sqlite3.sqlite_version,
        "pydantic": pydantic.VERSION,
        "cpu_count": os.cpu_count(),
    }


def run_benchmark(
    root: Path,
    output: Path,
    *,
    clock: Callable[[], int] = time.perf_counter_ns,
    pairs: int = PAIRS,
) -> tuple[dict[str, Any], int]:
    root = root.resolve()
    output = Path(output)
    if os.path.lexists(output):
        raise BenchmarkError("target_exists")
    validate_loaded_source(root, lean_weave.__file__)
    commit, tree, blobs = resolve_head_blobs(root)
    specs = build_specs(blobs)
    digests_before = _source_digests(root)
    parent = output.parent.resolve(strict=True)
    scratch = Path(tempfile.mkdtemp(prefix=".lw-v503-", dir=str(parent)))
    cache_root = Path(tempfile.mkdtemp(prefix=".lw-v503-cache-", dir=str(parent)))
    try:
        for path, data in blobs.items():
            target = scratch / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        repository = Repository(root=scratch, config=ContextConfig(), strict_source=True)
        try:
            evidence = collect_evidence(
                repository, specs, parent=cache_root, clock=clock, pairs=pairs
            )
            controls = [
                _two_process_control(repository, cache_root, specs[0]),
                _noop_control(repository, cache_root, specs[0]),
                _prune_control(repository, cache_root, specs),
                _contention_control(repository, cache_root, specs[0]),
            ]
        except KnowledgeError:
            raise BenchmarkError("invalid_evidence") from None
        except (OSError, RuntimeError, ValueError):
            raise BenchmarkError("invalid_evidence") from None
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
        shutil.rmtree(cache_root, ignore_errors=True)

    if _source_digests(root) != digests_before:
        raise BenchmarkError("fixture_drift")
    if not all(item["ok"] for item in controls):
        raise BenchmarkError("control_failed")

    limits = evaluate_limits(
        evidence["measurements"],
        max_payload=evidence["storage"]["max_payload"],
        max_main_bytes=evidence["storage"]["max_main_bytes"],
        pairs_per_selector=pairs,
    )
    paired = [
        {
            "arm": item.arm,
            "family": item.family,
            "pair": item.pair,
            "order": item.order,
            "direct_ms": round(item.direct_ns / 1_000_000, 3),
            "candidate_ms": round(item.candidate_ns / 1_000_000, 3),
            "delta_ms": round((item.candidate_ns - item.direct_ns) / 1_000_000, 3),
            "state": item.state,
            "changed": item.changed,
            "raw_variant": item.raw_variant,
        }
        for item in evidence["measurements"]
    ]
    payload = {
        "evidence_version": EVIDENCE_VERSION,
        "candidate": {
            "commit": commit,
            "tree": tree,
            "branch": _git(root, "branch", "--show-current").strip().decode("utf-8", "replace"),
            "source_digests": digests_before,
        },
        "environment": _environment(),
        "fixtures": [
            {
                "path": path,
                "sha256": _sha256(blobs[path]),
                "bytes": len(blobs[path]),
            }
            for path in FIXTURE_PATHS
        ],
        "method": {
            "arms": list(ARMS),
            "pairs_per_selector_per_arm": pairs,
            "expected_pairs": len(ARMS) * 3 * pairs,
            "actual_pairs": len(paired),
            "pair_order": "alternate AB/BA by pair ordinal, starting AB",
            "direct": "extract_evidence plus exact selector projection",
            "candidate": "KnowledgeStore query/refresh with the same checked scope",
            "clock": "time.perf_counter_ns",
            "provider_calls": 0,
            "package_install": False,
        },
        "pairs": paired,
        "storage": evidence["storage"],
        "controls": controls,
        "limits": {
            "warm_query_p95_ms": MAX_WARM_MS,
            "warm_query_ratio": MAX_WARM_RATIO,
            "cold_query_p95_ms": MAX_COLD_MS,
            "first_refresh_p95_ms": MAX_FIRST_MS,
            "update_p95_ms": MAX_UPDATE_MS,
            "payload_bytes": MAX_PAYLOAD_BYTES,
            "main_database_bytes": MAX_DB_BYTES,
            "rows": MAX_ROWS,
            "extraction_proof_version": EXTRACTION_PROOF_VERSION,
        },
        "disposition": {
            "decision": "GO" if limits["passed"] else "NO-GO",
            "limits_passed": limits["passed"],
            "limits": limits,
            "reason": limits["reason"],
            "correctness_passed": True,
            "scope": "explicit local API only; internal engineering evidence",
        },
    }
    return payload, 0 if limits["passed"] else 1


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    root = Path.cwd()
    try:
        payload, code = run_benchmark(root, args.output)
        publish_receipt(args.output, payload, root)
        return code
    except BenchmarkError as exc:
        print(f"{_FIXED_DIAGNOSTIC}: {exc.code}", file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover - explicit developer entry
    raise SystemExit(main())
