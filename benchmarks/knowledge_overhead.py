"""Developer-only overhead benchmark for scoped knowledge records.

This module is intentionally not registered in the product CLI. It binds a
receipt to the local HEAD fixture blobs, the harness and projection source
digests, and the recorded host. It makes no provider calls and never writes
outside the private receipt directory.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time
import tracemalloc
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

import pydantic

from lean_weave.context.models import SymbolKind, content_digest, iter_lines
from lean_weave.context.python_index import extract_python_facts
from lean_weave.context.repository import FileSnapshot, Repository
from lean_weave.knowledge.contracts import (
    KnowledgeError,
    KnowledgeRecord,
    decode_record,
    encode_record,
)
from lean_weave.knowledge.projection import (
    KnowledgeSelector,
    project_record,
    require_current,
)

EVIDENCE_VERSION = 1
REPEATS = 5
WARMUPS = 1
TIMING_LIMIT_MS = 100.0
BASELINE_RATIO_LIMIT = 3.0
WIRE_LIMIT_BYTES = 4_096
MAX_SCOPE_PATHS = 64
MAX_SCOPE_BYTES = 2 * 1024 * 1024
MAX_DEFINITIONS = 4_096

FIXTURE_SELECTIONS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("src/lean_weave/code_index/identity.py", ("CheckoutIdentity", "IndexLocation")),
    ("src/lean_weave/context/python_index.py", ("extractor_key", "DefinitionFact")),
    ("src/lean_weave/context/retrieval_models.py", ("_Model", "_reject_query")),
    ("src/lean_weave/integration/contracts.py", ("ServiceError", "_Contract")),
    (
        "tests/code_index/test_read_generation.py",
        ("test_healthy_generation_is_ordered_immutable", "test_empty_generation_is_valid"),
    ),
)

SOURCE_DIGEST_PATHS: tuple[str, ...] = (
    "src/lean_weave/knowledge/__init__.py",
    "src/lean_weave/knowledge/contracts.py",
    "src/lean_weave/knowledge/projection.py",
    "src/lean_weave/context/models.py",
    "src/lean_weave/context/policy.py",
    "src/lean_weave/context/repository.py",
    "src/lean_weave/context/python_index.py",
    "src/lean_weave/context/retrieval_models.py",
    "src/lean_weave/code_index/identity.py",
    "src/lean_weave/code_index/models.py",
    "src/lean_weave/errors.py",
    "src/lean_weave/logging_setup.py",
    "benchmarks/knowledge_overhead.py",
    "uv.lock",
)

_FIXED_DIAGNOSTIC = "knowledge_overhead: invalid evidence"


class BenchmarkError(RuntimeError):
    """Fixed-code benchmark refusal; no source text or absolute path is echoed."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class SelectorSpec:
    path: str
    local_name: str | None
    symbol_kind: str | None
    definition_start_line: int | None
    stratum: str

    def selector(self) -> KnowledgeSelector:
        if self.local_name is None:
            return KnowledgeSelector(path=self.path)
        return KnowledgeSelector(
            path=self.path,
            local_name=self.local_name,
            symbol_kind=SymbolKind(self.symbol_kind or ""),
            definition_start_line=self.definition_start_line,
        )


@dataclass(frozen=True)
class Baseline:
    path: str
    source_digest: str
    span: tuple[int, int] | None
    local_name: str | None
    symbol_kind: str | None


@dataclass(frozen=True)
class Measurement:
    pair: int
    stratum: str
    baseline_ns: int
    candidate_ns: int


def nearest_rank(values: Sequence[int], quantile: float) -> int:
    """Return the nearest-rank percentile for a non-empty sample."""

    if not values:
        raise BenchmarkError("empty_sample")
    ordered = sorted(values)
    rank = max(1, int(-(-quantile * len(ordered) // 1)))
    return ordered[min(rank, len(ordered)) - 1]


def summarize(values: Sequence[int]) -> dict[str, float | int]:
    return {
        "samples": len(values),
        "p50_ms": round(nearest_rank(values, 0.50) / 1_000_000, 3),
        "p95_ms": round(nearest_rank(values, 0.95) / 1_000_000, 3),
        "max_ms": round(max(values) / 1_000_000, 3),
    }


def pair_order(pair_index: int) -> str:
    return "AB" if pair_index % 2 == 0 else "BA"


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


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _hash_file(path: Path) -> str:
    try:
        return _sha256(path.read_bytes())
    except OSError:
        raise BenchmarkError("fixture_missing") from None


def resolve_head_blobs(root: Path) -> tuple[str, str, dict[str, bytes]]:
    commit = _git(root, "rev-parse", "--verify", "HEAD^{commit}").strip().decode("ascii", "strict")
    tree = _git(root, "rev-parse", "HEAD^{tree}").strip().decode("ascii", "strict")
    if len(commit) not in {40, 64} or any(char not in "0123456789abcdef" for char in commit):
        raise BenchmarkError("git_unavailable")
    blobs: dict[str, bytes] = {}
    for path, _names in FIXTURE_SELECTIONS:
        data = _git(root, "cat-file", "blob", f"{commit}:{path}")
        if not data:
            raise BenchmarkError("fixture_missing")
        blobs[path] = data
    return commit, tree, blobs


def build_selectors(blobs: Mapping[str, bytes]) -> list[SelectorSpec]:
    specs: list[SelectorSpec] = []
    for path, names in FIXTURE_SELECTIONS:
        try:
            text = blobs[path].decode("utf-8", "strict")
        except (KeyError, UnicodeDecodeError):
            raise BenchmarkError("fixture_missing") from None
        facts = extract_python_facts(
            FileSnapshot(path, text, content_digest(text), len(blobs[path]))
        )
        if facts.status != "ok":
            raise BenchmarkError("fixture_unparseable")
        specs.append(SelectorSpec(path, None, None, None, "file"))
        for name in names:
            matches = [item for item in facts.definitions if item.local_name == name]
            if len(matches) != 1:
                raise BenchmarkError("selector_ambiguous")
            item = matches[0]
            specs.append(
                SelectorSpec(
                    path,
                    item.local_name,
                    item.kind.value,
                    item.start_line,
                    "symbol",
                )
            )
    return specs


def baseline_locate(
    repository: Repository,
    selector: KnowledgeSelector,
    source_paths: tuple[str, ...],
) -> Baseline:
    """Benchmark-only locator arm: same scan, one selected AST match."""

    with repository.scan_retrieval_sources(paths=frozenset(source_paths)) as scan:
        if not scan.complete:
            raise BenchmarkError("scan_incomplete")
        snapshots = {item.path: item for item in scan.snapshots}
        snapshot = snapshots.get(selector.path)
        if snapshot is None:
            raise BenchmarkError("scope_mismatch")
        if selector.local_name is None:
            lines = len(iter_lines(snapshot.text))
            span = (1, lines) if lines else None
            result = Baseline(snapshot.path, snapshot.digest, span, None, None)
        else:
            facts = extract_python_facts(snapshot)
            if facts.status != "ok":
                raise BenchmarkError("fixture_unparseable")
            matches = [
                item
                for item in facts.definitions
                if item.local_name == selector.local_name
                and item.kind.value
                == (selector.symbol_kind.value if selector.symbol_kind else "")
                and item.start_line == selector.definition_start_line
            ]
            if len(matches) != 1:
                raise BenchmarkError("selector_ambiguous")
            item = matches[0]
            result = Baseline(
                snapshot.path,
                snapshot.digest,
                (item.start_line, item.end_line),
                item.local_name,
                item.kind.value,
            )
        if not scan.matches_retrieval_policy(repository) or not scan.revalidate():
            raise BenchmarkError("witness_changed")
        return result


def _agrees(baseline: Baseline, record: KnowledgeRecord) -> bool:
    span = record.evidence[0].span
    current = (span.start_line, span.end_line) if span is not None else None
    if (
        baseline.path != record.subject.path
        or baseline.source_digest != record.evidence[0].source_digest
        or baseline.span != current
    ):
        return False
    if baseline.local_name is None:
        return record.subject.kind == "file"
    return (
        record.subject.kind == "symbol"
        and baseline.local_name == record.subject.local_name
        and baseline.symbol_kind == record.subject.symbol_kind.value
    )


def compare_arms(
    repository: Repository,
    selector: KnowledgeSelector,
    source_paths: tuple[str, ...],
) -> tuple[Baseline, KnowledgeRecord]:
    baseline = baseline_locate(repository, selector, source_paths)
    record = project_record(repository, selector, source_paths=source_paths)
    if not _agrees(baseline, record):
        raise BenchmarkError("arm_mismatch")
    if len(encode_record(record)) > WIRE_LIMIT_BYTES:
        raise BenchmarkError("record_limit")
    return baseline, record


def _baseline_payload(baseline: Baseline) -> bytes:
    return json.dumps(
        {
            "path": baseline.path,
            "source_digest": baseline.source_digest,
            "span": list(baseline.span) if baseline.span is not None else None,
            "local_name": baseline.local_name,
            "symbol_kind": baseline.symbol_kind,
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")


def measure_storage(
    baseline_rows: Sequence[bytes],
    candidate_rows: Sequence[bytes],
    *,
    page_size: int = 4_096,
) -> dict[str, Any]:
    """Compare same-shape in-memory SQLite tables; no production store is opened."""

    def measure(rows: Sequence[bytes]) -> dict[str, int]:
        try:
            connection = sqlite3.connect(":memory:")
        except sqlite3.Error:
            raise BenchmarkError("storage_unavailable") from None
        try:
            connection.execute(f"PRAGMA page_size={int(page_size)}")
            connection.execute(
                "CREATE TABLE records (id INTEGER PRIMARY KEY, payload BLOB NOT NULL)"
            )
            before = int(connection.execute("PRAGMA page_count").fetchone()[0])
            connection.executemany(
                "INSERT INTO records(payload) VALUES (?)",
                [(row,) for row in rows],
            )
            connection.commit()
            after = int(connection.execute("PRAGMA page_count").fetchone()[0])
            return {
                "rows": len(rows),
                "page_size": int(page_size),
                "pages_before": before,
                "pages_after": after,
                "page_delta": after - before,
                "marginal_bytes": max(after - before, 0) * int(page_size),
            }
        except sqlite3.Error:
            raise BenchmarkError("storage_unavailable") from None
        finally:
            connection.close()

    return {
        "baseline": measure(baseline_rows),
        "candidate": measure(candidate_rows),
        "code_index": "NO-GO",
        "context_cache_physical_fit": "conditional",
        "context_cache_integration": "NO-GO",
        "vector_db": "NO-GO",
        "runtime_store": "none",
        "context_cache_requirements": [
            "new artifact kind and codec for knowledge records",
            "checkout-local key spanning schema, extractor, policy and evidence",
            "fresh reproof before any consumer trusts a cached payload",
            "bounded retention and eviction without storing authority or claims",
            "no peer sharing and no schema migration in this plan",
        ],
    }


def evaluate_gate(
    measurements: Sequence[Measurement],
    *,
    record_bytes: Sequence[int],
    controls_ok: bool,
    expected_pairs: int | None = None,
    timing_limit_ms: float = TIMING_LIMIT_MS,
    ratio_limit: float = BASELINE_RATIO_LIMIT,
) -> dict[str, Any]:
    """Evaluate the recorded host gate; invalid evidence is not a NO-GO."""

    expected = expected_pairs if expected_pairs is not None else len(FIXTURE_SELECTIONS) * 3 * REPEATS
    if len(measurements) != expected:
        raise BenchmarkError("pair_count")
    if any(size > WIRE_LIMIT_BYTES or size <= 0 for size in record_bytes):
        raise BenchmarkError("record_limit")
    if not controls_ok:
        raise BenchmarkError("control_failed")

    strata: dict[str, Any] = {}
    timing_ok = True
    for name in ("file", "symbol"):
        selected = [item for item in measurements if item.stratum == name]
        if not selected:
            raise BenchmarkError("stratum_missing")
        baseline = summarize([item.baseline_ns for item in selected])
        candidate = summarize([item.candidate_ns for item in selected])
        ratio_ok = candidate["p95_ms"] <= timing_limit_ms and candidate["p95_ms"] <= (
            ratio_limit * baseline["p95_ms"]
        )
        timing_ok = timing_ok and ratio_ok
        strata[name] = {
            "baseline": baseline,
            "candidate": candidate,
            "ratio_ok": ratio_ok,
        }
    return {
        "timing_gate_passed": timing_ok,
        "strata": strata,
        "reason": "timing_gate_passed" if timing_ok else "timing_gate_missed",
    }


def _summarize_arm(
    measurements: Sequence[Measurement],
    arm: str,
    *,
    encode_ns: Sequence[int] | None = None,
    decode_ns: Sequence[int] | None = None,
    wire_bytes: Sequence[int] | None = None,
    allocation_peak: int,
) -> dict[str, Any]:
    samples = [
        item.baseline_ns if arm == "baseline" else item.candidate_ns
        for item in measurements
    ]
    summary: dict[str, Any] = {
        **summarize(samples),
        "strata": {
            name: summarize(
                [
                    item.baseline_ns if arm == "baseline" else item.candidate_ns
                    for item in measurements
                    if item.stratum == name
                ]
            )
            for name in ("file", "symbol")
        },
        "tracemalloc_peak_bytes": allocation_peak,
    }
    if encode_ns is not None and decode_ns is not None and wire_bytes is not None:
        summary.update(
            {
                "encode_us_p50": round(nearest_rank(encode_ns, 0.50) / 1_000, 3),
                "encode_us_p95": round(nearest_rank(encode_ns, 0.95) / 1_000, 3),
                "decode_us_p50": round(nearest_rank(decode_ns, 0.50) / 1_000, 3),
                "decode_us_p95": round(nearest_rank(decode_ns, 0.95) / 1_000, 3),
                "wire_bytes_p50": nearest_rank(wire_bytes, 0.50),
                "wire_bytes_p95": nearest_rank(wire_bytes, 0.95),
                "conservative_units_p50": nearest_rank(wire_bytes, 0.50),
            }
        )
    return summary


def _refusal_controls(
    repository: Repository,
    source_paths: tuple[str, ...],
    record: KnowledgeRecord,
) -> list[dict[str, Any]]:
    controls: list[dict[str, Any]] = []

    def expected(label: str, code: str, action: Callable[[], object]) -> None:
        observed = "none"
        try:
            action()
        except KnowledgeError as exc:
            observed = exc.code
        except Exception:  # noqa: BLE001 - a control failure is invalid evidence
            observed = "unexpected"
        controls.append(
            {"control": label, "expected": code, "observed": observed, "ok": observed == code}
        )

    forged_evidence = record.evidence[0].model_copy(
        update={"source_digest": "sha256:" + "9" * 64}
    )
    forged = KnowledgeRecord(
        schema_version=record.schema_version,
        scope_key=record.scope_key,
        scope_revision=record.scope_revision,
        record_id=record.record_id,
        subject=record.subject,
        evidence=(forged_evidence,),
        claims=record.claims if record.subject.kind == "symbol" else (),
        state=record.state,
    )
    expected(
        "forged_pointer",
        "evidence_stale",
        lambda: require_current(repository, forged, source_paths=source_paths),
    )

    stale = KnowledgeRecord(
        schema_version=record.schema_version,
        scope_key=record.scope_key,
        scope_revision=record.scope_revision,
        record_id=record.record_id,
        subject=record.subject,
        evidence=record.evidence,
        claims=record.claims if record.subject.kind == "symbol" else (),
        state="stale",
    )
    expected(
        "stale_state",
        "evidence_stale",
        lambda: require_current(repository, stale, source_paths=source_paths),
    )

    selector = KnowledgeSelector(path=record.subject.path)
    expected(
        "denied_read",
        "evidence_unknown",
        lambda: project_record(
            repository,
            selector,
            source_paths=source_paths,
            read_filter=lambda _path: False,
        ),
    )

    duplicate_source = "src/lean_weave/code_index/identity.py"
    duplicate_copy = "src/lean_weave/code_index/identity_copy.py"
    if duplicate_source in source_paths:
        shutil.copyfile(repository.root / duplicate_source, repository.root / duplicate_copy)
        repository.refresh()
        try:
            expected(
                "duplicate_copy",
                "identity_conflict",
                lambda: project_record(
                    repository,
                    KnowledgeSelector(path=duplicate_source),
                    source_paths=(*source_paths, duplicate_copy),
                ),
            )
        finally:
            (repository.root / duplicate_copy).unlink(missing_ok=True)
            repository.refresh()
    return controls


def _allocation_peak(
    repository: Repository,
    specs: Sequence[SelectorSpec],
    source_paths: tuple[str, ...],
    *,
    candidate: bool,
) -> int:
    tracemalloc.start()
    try:
        for spec in specs:
            selector = spec.selector()
            if candidate:
                project_record(repository, selector, source_paths=source_paths)
            else:
                baseline_locate(repository, selector, source_paths)
        _current, peak = tracemalloc.get_traced_memory()
        return int(peak)
    finally:
        tracemalloc.stop()


def collect_evidence(
    repository: Repository,
    specs: Sequence[SelectorSpec],
    source_paths: tuple[str, ...],
    *,
    clock: Callable[[], int] = time.perf_counter_ns,
    repeats: int = REPEATS,
) -> dict[str, Any]:
    """Time matched arms and collect storage/refusal evidence."""

    baseline_rows: list[bytes] = []
    candidate_rows: list[bytes] = []
    measurements: list[Measurement] = []
    encode_ns: list[int] = []
    decode_ns: list[int] = []
    wire_bytes: list[int] = []

    for spec in specs:
        selector = spec.selector()
        for _ in range(WARMUPS):
            _baseline, record = compare_arms(repository, selector, source_paths)
        baseline_rows.append(_baseline_payload(_baseline))
        candidate_rows.append(encode_record(record))

    pair_ordinal = 0
    for _repeat in range(repeats):
        for spec in specs:
            selector = spec.selector()
            order = pair_order(pair_ordinal)
            if order == "AB":
                started = clock()
                baseline = baseline_locate(repository, selector, source_paths)
                baseline_ns = clock() - started
                started = clock()
                record = project_record(repository, selector, source_paths=source_paths)
                candidate_ns = clock() - started
            else:
                started = clock()
                record = project_record(repository, selector, source_paths=source_paths)
                candidate_ns = clock() - started
                started = clock()
                baseline = baseline_locate(repository, selector, source_paths)
                baseline_ns = clock() - started
            if not _agrees(baseline, record):
                raise BenchmarkError("arm_mismatch")

            started = clock()
            payload = encode_record(record)
            encode_ns.append(clock() - started)
            started = clock()
            decode_record(payload)
            decode_ns.append(clock() - started)
            wire_bytes.append(len(payload))
            if len(payload) > WIRE_LIMIT_BYTES:
                raise BenchmarkError("record_limit")

            measurements.append(
                Measurement(
                    pair=pair_ordinal,
                    stratum=spec.stratum,
                    baseline_ns=baseline_ns,
                    candidate_ns=candidate_ns,
                )
            )
            pair_ordinal += 1

    controls = _refusal_controls(repository, source_paths, record)
    controls_ok = all(item["ok"] for item in controls)
    gate = evaluate_gate(
        measurements,
        record_bytes=wire_bytes,
        controls_ok=controls_ok,
        expected_pairs=len(specs) * repeats,
    )
    allocation_baseline = _allocation_peak(
        repository, specs, source_paths, candidate=False
    )
    allocation_candidate = _allocation_peak(
        repository, specs, source_paths, candidate=True
    )
    baseline_summary = _summarize_arm(
        measurements,
        "baseline",
        allocation_peak=allocation_baseline,
    )
    candidate_summary = _summarize_arm(
        measurements,
        "candidate",
        encode_ns=encode_ns,
        decode_ns=decode_ns,
        wire_bytes=wire_bytes,
        allocation_peak=allocation_candidate,
    )
    return {
        "measurements": measurements,
        "controls": controls,
        "gate": gate,
        "baseline_summary": baseline_summary,
        "candidate_summary": candidate_summary,
        "encode_ns": encode_ns,
        "decode_ns": decode_ns,
        "wire_bytes": wire_bytes,
        "storage": measure_storage(baseline_rows, candidate_rows),
    }


def _source_digests(root: Path) -> dict[str, str]:
    return {path: _hash_file(root / path) for path in SOURCE_DIGEST_PATHS}


def _fixture_payload(
    blobs: Mapping[str, bytes], specs: Sequence[SelectorSpec]
) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for spec in specs:
        if spec.local_name is None:
            continue
        grouped.setdefault(spec.path, []).append(
            {
                "local_name": spec.local_name,
                "symbol_kind": spec.symbol_kind,
                "definition_start_line": spec.definition_start_line,
            }
        )
    return [
        {
            "path": path,
            "sha256": _sha256(blobs[path]),
            "canonical_digest": content_digest(blobs[path].decode("utf-8", "strict")),
            "declarations": grouped.get(path, []),
        }
        for path, _names in FIXTURE_SELECTIONS
    ]


def _environment() -> dict[str, Any]:
    return {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "sqlite": sqlite3.sqlite_version,
        "pydantic": pydantic.VERSION,
        "cpu_count": os.cpu_count(),
    }


def _write_staged(directory: Path, name: str, payload: Mapping[str, Any]) -> Path:
    data = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), allow_nan=False
    ) + "\n"
    staging = directory / f".{name}.{uuid.uuid4().hex}.tmp"
    try:
        with open(staging, "x", encoding="utf-8") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
    except OSError:
        staging.unlink(missing_ok=True)
        raise BenchmarkError("publication_failed") from None
    return staging


def _private_parent(output: Path, checkout_root: Path) -> Path:
    if not output.is_absolute():
        raise BenchmarkError("unsafe_output")
    try:
        parent = output.parent.resolve(strict=True)
        root = checkout_root.resolve(strict=True)
    except (OSError, RuntimeError, ValueError):
        raise BenchmarkError("unsafe_output") from None
    if parent.is_relative_to(root):
        raise BenchmarkError("unsafe_output")
    try:
        info = os.stat(parent)
    except OSError:
        raise BenchmarkError("unsafe_output") from None
    if not stat.S_ISDIR(info.st_mode):
        raise BenchmarkError("unsafe_output")
    if info.st_uid != os.geteuid() or info.st_mode & 0o077:
        raise BenchmarkError("unsafe_output")
    return parent


def publish_receipt(output: Path, payload: Mapping[str, Any], checkout_root: Path) -> Path:
    """Publish once with a same-directory hard link; never overwrite."""

    output = Path(output)
    parent = _private_parent(output, checkout_root)
    target = parent / output.name
    if os.path.lexists(target):
        raise BenchmarkError("target_exists")
    staging = _write_staged(parent, output.name, payload)
    try:
        try:
            os.link(staging, target)
        except FileExistsError:
            raise BenchmarkError("target_exists") from None
        except OSError:
            raise BenchmarkError("publication_unsupported") from None
        try:
            directory_fd = os.open(parent, os.O_RDONLY)
        except OSError:
            return target
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
        return target
    finally:
        staging.unlink(missing_ok=True)


def run_benchmark(
    root: Path,
    output: Path,
    *,
    clock: Callable[[], int] = time.perf_counter_ns,
    repeats: int = REPEATS,
) -> tuple[dict[str, Any], int]:
    """Collect a candidate-bound receipt; returns payload and process code."""

    root = root.resolve()
    output = Path(output)
    parent = _private_parent(output, root)
    if os.path.lexists(parent / output.name):
        raise BenchmarkError("target_exists")
    try:
        commit, tree, blobs = resolve_head_blobs(root)
    except BenchmarkError:
        raise
    specs = build_selectors(blobs)
    source_paths = tuple(path for path, _names in FIXTURE_SELECTIONS)
    digests_before = _source_digests(root)

    scratch = Path(tempfile.mkdtemp(prefix=".lw-v501-", dir=str(parent)))
    try:
        for path, data in blobs.items():
            target = scratch / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        repository = Repository(root=scratch, strict_source=True)
        try:
            evidence = collect_evidence(
                repository, specs, source_paths, clock=clock, repeats=repeats
            )
        except KnowledgeError:
            raise BenchmarkError("invalid_evidence") from None
        except (OSError, RuntimeError, ValueError):
            raise BenchmarkError("invalid_evidence") from None
    finally:
        shutil.rmtree(scratch, ignore_errors=True)

    if _source_digests(root) != digests_before:
        raise BenchmarkError("fixture_drift")

    gate = evidence["gate"]
    decision = "GO" if gate["timing_gate_passed"] else "NO-GO"
    paired = [
        {
            "pair": item.pair,
            "stratum": item.stratum,
            "baseline_ms": round(item.baseline_ns / 1_000_000, 3),
            "candidate_ms": round(item.candidate_ns / 1_000_000, 3),
            "delta_ms": round((item.candidate_ns - item.baseline_ns) / 1_000_000, 3),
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
        "fixtures": _fixture_payload(blobs, specs),
        "method": {
            "repeats": repeats,
            "warmups_per_selector": WARMUPS,
            "expected_pairs": len(specs) * repeats,
            "actual_pairs": len(paired),
            "pair_order": "alternate AB/BA by global pair ordinal, starting AB",
            "arms": {
                "baseline": "benchmark-only locator over the same strict scan",
                "candidate": "project_record with cross-file identity and claims",
            },
            "clock": "time.perf_counter_ns",
            "writes": "private scratch and the explicit receipt only",
            "provider_calls": 0,
        },
        "baseline": evidence["baseline_summary"],
        "candidate_arm": evidence["candidate_summary"],
        "paired_deltas": paired,
        "refusals": evidence["controls"],
        "storage": evidence["storage"],
        "limits": {
            "wire_bytes": WIRE_LIMIT_BYTES,
            "selectors": len(specs),
            "expected_pairs": len(specs) * repeats,
            "timing_limit_ms": TIMING_LIMIT_MS,
            "baseline_ratio_limit": BASELINE_RATIO_LIMIT,
            "scope_paths": MAX_SCOPE_PATHS,
            "scope_bytes": MAX_SCOPE_BYTES,
            "definitions": MAX_DEFINITIONS,
        },
        "disposition": {
            "decision": decision,
            "timing_gate_passed": gate["timing_gate_passed"],
            "correctness_passed": True,
            "reason": gate["reason"],
        },
    }
    return payload, 0 if decision == "GO" else 1


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        payload, code = run_benchmark(Path.cwd(), args.output)
        publish_receipt(args.output, payload, Path.cwd())
        return code
    except BenchmarkError as exc:
        print(f"{_FIXED_DIAGNOSTIC}: {exc.code}", file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover - explicit developer entry
    raise SystemExit(main())
