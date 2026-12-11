"""Overhead benchmark pairing, gate, storage and publication tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from benchmarks import knowledge_overhead as ko
from lean_weave.context.models import SymbolKind
from lean_weave.context.repository import Repository
from lean_weave.knowledge.contracts import decode_record, encode_record
from lean_weave.knowledge.projection import KnowledgeSelector


def write_tree(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")


def measurements(
    *,
    file_candidate_ns: int = 2_000_000,
    symbol_candidate_ns: int = 2_000_000,
    symbol_slow: int = 0,
) -> list[ko.Measurement]:
    values: list[ko.Measurement] = []
    pair = 0
    for _ in range(25):
        values.append(ko.Measurement(pair, "file", 1_000_000, file_candidate_ns))
        pair += 1
    for index in range(50):
        candidate = (
            200_000_000 if index < symbol_slow else symbol_candidate_ns
        )
        values.append(ko.Measurement(pair, "symbol", 1_000_000, candidate))
        pair += 1
    return values


def test_nearest_rank_and_percentiles() -> None:
    values = list(range(1, 11))
    assert ko.nearest_rank(values, 0.50) == 5
    assert ko.nearest_rank(values, 0.95) == 10
    assert ko.nearest_rank([7], 0.95) == 7
    with pytest.raises(ko.BenchmarkError):
        ko.nearest_rank([], 0.95)


def test_pair_order_alternates() -> None:
    assert [ko.pair_order(index) for index in range(6)] == [
        "AB",
        "BA",
        "AB",
        "BA",
        "AB",
        "BA",
    ]


def test_symbol_stratum_failure_is_not_hidden_by_pooled_metric() -> None:
    gate = ko.evaluate_gate(
        measurements(symbol_slow=3),
        record_bytes=[512] * 75,
        controls_ok=True,
    )
    assert gate["timing_gate_passed"] is False
    assert gate["strata"]["file"]["ratio_ok"] is True
    assert gate["strata"]["symbol"]["ratio_ok"] is False


def test_gate_passes_when_both_strata_pass() -> None:
    gate = ko.evaluate_gate(
        measurements(),
        record_bytes=[512] * 75,
        controls_ok=True,
    )
    assert gate["timing_gate_passed"] is True


def test_invalid_evidence_is_not_a_no_go() -> None:
    with pytest.raises(ko.BenchmarkError) as error:
        ko.evaluate_gate(
            measurements()[:-1],
            record_bytes=[512] * 74,
            controls_ok=True,
        )
    assert error.value.code == "pair_count"

    with pytest.raises(ko.BenchmarkError) as error:
        ko.evaluate_gate(
            measurements(),
            record_bytes=[5_000] + [512] * 74,
            controls_ok=True,
        )
    assert error.value.code == "record_limit"

    with pytest.raises(ko.BenchmarkError) as error:
        ko.evaluate_gate(
            measurements(),
            record_bytes=[512] * 75,
            controls_ok=False,
        )
    assert error.value.code == "control_failed"


def test_actual_matching_arms(tmp_path: Path) -> None:
    text = "def run(value: int) -> int:\n    return value + 1\n"
    write_tree(tmp_path, {"src/pkg/mod.py": text})
    repo = Repository(root=tmp_path, strict_source=True)
    selector = KnowledgeSelector(
        path="src/pkg/mod.py",
        local_name="run",
        symbol_kind=SymbolKind.FUNCTION,
        definition_start_line=1,
    )
    before = sorted(path.relative_to(tmp_path) for path in tmp_path.rglob("*"))
    baseline, record = ko.compare_arms(
        repo, selector, source_paths=("src/pkg/mod.py",)
    )
    after = sorted(path.relative_to(tmp_path) for path in tmp_path.rglob("*"))
    assert baseline.path == record.subject.path
    assert baseline.source_digest == record.evidence[0].source_digest
    assert baseline.span == (1, 2)
    assert len(encode_record(record)) <= ko.WIRE_LIMIT_BYTES
    assert decode_record(encode_record(record)) == record
    assert before == after
    assert not list(tmp_path.rglob("*.sqlite*"))


def test_storage_measurement(tmp_path: Path) -> None:
    storage = ko.measure_storage(
        [b"a" * 100, b"b" * 100, b"c" * 100],
        [b"x" * 400, b"y" * 400, b"z" * 400],
    )
    assert storage["baseline"]["rows"] == 3
    assert storage["candidate"]["rows"] == 3
    assert storage["candidate"]["page_size"] == 4_096
    assert storage["candidate"]["marginal_bytes"] >= 0
    assert storage["code_index"] == "NO-GO"
    assert storage["context_cache_integration"] == "NO-GO"


def test_receipt_publication_is_create_once(tmp_path: Path) -> None:
    checkout = tmp_path / "checkout"
    receipts = tmp_path / "receipts"
    checkout.mkdir()
    receipts.mkdir(mode=0o700)
    output = receipts / "knowledge-overhead.json"
    payload = {"evidence_version": 1, "disposition": {"decision": "GO"}}

    target = ko.publish_receipt(output, payload, checkout)
    assert target == output
    assert json.loads(output.read_text(encoding="utf-8")) == payload
    assert not list(receipts.glob(".*.tmp"))

    with pytest.raises(ko.BenchmarkError) as error:
        ko.publish_receipt(output, payload, checkout)
    assert error.value.code == "target_exists"


def test_output_inside_checkout_is_rejected(tmp_path: Path) -> None:
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    with pytest.raises(ko.BenchmarkError) as error:
        ko.publish_receipt(checkout / "receipt.json", {"a": 1}, checkout)
    assert error.value.code == "unsafe_output"


def test_invalid_git_evidence_emits_no_receipt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    checkout = tmp_path / "checkout"
    receipts = tmp_path / "receipts"
    checkout.mkdir()
    receipts.mkdir(mode=0o700)
    output = receipts / "knowledge-overhead.json"

    def missing(_root: Path) -> None:
        raise ko.BenchmarkError("fixture_missing")

    monkeypatch.setattr(ko, "resolve_head_blobs", missing)
    with pytest.raises(ko.BenchmarkError) as error:
        ko.run_benchmark(checkout, output)
    assert error.value.code == "fixture_missing"
    assert not output.exists()
    assert not list(receipts.glob(".*.tmp"))


def test_fixture_matrix_has_fifteen_selectors() -> None:
    blobs = {
        path: Path(path).read_bytes() for path, _names in ko.FIXTURE_SELECTIONS
    }
    specs = ko.build_selectors(blobs)
    assert len(specs) == 15
    assert sum(1 for item in specs if item.stratum == "file") == 5
    assert sum(1 for item in specs if item.stratum == "symbol") == 10
    assert specs[0].local_name is None
    assert all(
        item.local_name for item in specs if item.stratum == "symbol"
    )


def test_fixture_payload_binds_hashes_and_lines() -> None:
    blobs = {
        path: Path(path).read_bytes() for path, _names in ko.FIXTURE_SELECTIONS
    }
    specs = ko.build_selectors(blobs)
    payload = ko._fixture_payload(blobs, specs)
    assert len(payload) == 5
    for item in payload:
        assert len(item["sha256"]) == 64
        assert item["canonical_digest"].startswith("sha256:")
        assert len(item["declarations"]) == 2
        for declaration in item["declarations"]:
            assert declaration["definition_start_line"] >= 1


def test_source_digest_paths_cover_projection_dependencies() -> None:
    required = {
        "src/lean_weave/context/models.py",
        "src/lean_weave/context/policy.py",
        "src/lean_weave/context/retrieval_models.py",
        "src/lean_weave/errors.py",
        "src/lean_weave/logging_setup.py",
    }
    assert required <= set(ko.SOURCE_DIGEST_PATHS)


def test_clean_env_disables_lazy_fetch() -> None:
    assert ko._clean_env()["GIT_NO_LAZY_FETCH"] == "1"


def test_staged_receipt_is_compact(tmp_path: Path) -> None:
    staging = ko._write_staged(tmp_path, "receipt.json", {"b": [1, 2], "a": 1})
    try:
        assert staging.read_text(encoding="utf-8") == '{"a":1,"b":[1,2]}\n'
    finally:
        staging.unlink(missing_ok=True)
