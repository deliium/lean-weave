from __future__ import annotations

import copy

import pytest

from lean_weave.benchmark.runner import run_matrix, run_retrieval_matrix


def _reconcile_positive_arm(row):
    """Cross-check one positive-send arm without a parallel accounting source."""

    evidence = row.evidence
    sends = evidence["transport_sends"]
    assert sends is not None and sends > 0, "attempt_mismatch:missing_transport_sends"
    assert evidence["journal_available"] is True, "attempt_mismatch:journal_unavailable"
    assert evidence["dispatch"] == "observed", "attempt_mismatch:dispatch_not_observed"
    assert evidence["unresolved"] == 0, "attempt_mismatch:unresolved_attempt"
    attempts = evidence["attempts"]
    assert sends == evidence["reservations"] == len(attempts), "attempt_mismatch:count_mismatch"
    reservation_ids = [item["reservation_id"] for item in attempts]
    assert all(reservation_ids), "attempt_mismatch:missing_reservation_id"
    assert (
        len(reservation_ids) == len(set(reservation_ids))
    ), "duplicate_attempt:duplicate_reservation"
    assert all(
        item["status"] in {"settled", "failed"} for item in attempts
    ), "attempt_mismatch:nonterminal_status"
    for item in attempts:
        assert (
            item["input_tokens"] is not None and item["output_tokens"] is not None
        ), "usage_missing:component"
        assert (
            item["total_tokens"] == item["input_tokens"] + item["output_tokens"]
        ), "usage_conflict:total"
    assert (
        sum(item["input_tokens"] for item in attempts) == row.input_tokens
    ), "usage_conflict:input"
    assert (
        sum(item["output_tokens"] for item in attempts) == row.output_tokens
    ), "usage_conflict:output"
    assert (
        sum(item["total_tokens"] for item in attempts) == row.total_tokens
    ), "usage_conflict:sum"
    assert evidence["verification_sends"] == 0, "attempt_mismatch:verification_send"


def test_matched_workflow_arms_and_repair_history(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))
    run = run_matrix(
        {
            "cases": ["bug_fix", "verify_then_repair"],
            "variants": ["v1", "v2"],
            "repeats": 1,
        }
    )
    assert run.incomplete is False
    assert len(run.rows) == 4
    for row in run.rows:
        assert row.correct is True, row
        assert row.status == "success"
        assert row.total_tokens is not None
        assert row.coverage["total_tokens"] is True
    repairs = [row for row in run.rows if row.case_id == "verify_then_repair"]
    assert all(row.workflow_retries == 1 for row in repairs)
    assert all(row.verification_status == "pass" for row in repairs)


def test_whole_task_evidence_reconciles_frozen_controls(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))
    cases = ["bug_fix", "verify_then_repair", "budget_exhaustion", "insufficient_context"]
    run = run_matrix({"cases": cases, "variants": ["v1", "v2"], "repeats": 1})
    assert run.incomplete is False
    assert run.evidence_source == "offline_scripted"
    scheduled = [
        (entry["case_id"], entry["variant"], entry["repetition"])
        for entry in run.spec["schedule"]
    ]
    assert scheduled == [(case, variant, 1) for case in cases for variant in ("v1", "v2")]
    observed = [(row.case_id, row.variant, row.repetition) for row in run.rows]
    assert sorted(observed) == sorted(scheduled)
    assert len(set(observed)) == 8

    by_key = {(row.case_id, row.variant): row for row in run.rows}
    for case_id in ("bug_fix", "verify_then_repair"):
        for variant in ("v1", "v2"):
            row = by_key[(case_id, variant)]
            assert row.status == "success"
            assert row.correct is True
            assert row.verification_status == "pass"
            assert row.verification_blocking is False
            assert row.oracle_ok is True
            _reconcile_positive_arm(row)

    repair = by_key[("verify_then_repair", "v1")]
    verifies = [
        item
        for item in repair.evidence["closed_attempts"]
        if item["stage"] == "verify"
    ]
    assert [item["verification_status"] for item in verifies] == ["fail", "pass"]
    assert [item["verification_blocking"] for item in verifies] == [True, False]
    assert any(item["stage"] == "retry" for item in repair.evidence["closed_attempts"])

    for variant in ("v1", "v2"):
        budget = by_key[("budget_exhaustion", variant)]
        assert budget.expected_negative is True
        assert budget.correct is True
        assert budget.status == "budget_exhausted"
        assert budget.evidence["transport_sends"] == 0
        assert budget.evidence["attempts"] == []
        assert budget.evidence["dispatch"] == "no_send"
        assert budget.input_tokens is None
        assert budget.output_tokens is None
        assert budget.total_tokens is None

        refused = by_key[("insufficient_context", variant)]
        assert refused.correct is True
        assert refused.status == "failed"
        assert refused.evidence["transport_sends"] == 1
        assert refused.evidence["dispatch"] == "observed"
        assert refused.total_tokens == 14
        assert refused.verification_status is None
        assert refused.evidence["verification_sends"] == 0
        assert refused.evidence["checks_observed"] == 0

    mutated_sends = copy.deepcopy(by_key[("bug_fix", "v1")])
    mutated_sends.evidence["transport_sends"] = mutated_sends.evidence["transport_sends"] + 1
    with pytest.raises(AssertionError, match="attempt_mismatch"):
        _reconcile_positive_arm(mutated_sends)

    duplicated = copy.deepcopy(by_key[("bug_fix", "v1")])
    duplicated.evidence["attempts"].append(dict(duplicated.evidence["attempts"][0]))
    duplicated.evidence["reservations"] += 1
    duplicated.evidence["transport_sends"] += 1
    with pytest.raises(AssertionError, match="duplicate_attempt"):
        _reconcile_positive_arm(duplicated)


def test_unknown_case_is_rejected_before_execution(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))
    try:
        run_matrix({"cases": ["missing"], "variants": ["v1"], "repeats": 1})
    except ValueError as exc:
        assert "unknown_case" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("unknown case accepted")


def test_repeat_runs_share_condition_fingerprint(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))
    first = run_matrix({"cases": ["bug_fix"], "variants": ["v1"], "repeats": 1})
    second = run_matrix({"cases": ["bug_fix"], "variants": ["v1"], "repeats": 1})
    assert first.condition_fingerprint == second.condition_fingerprint
    assert first.rows[0].origin_head == second.rows[0].origin_head


def test_retrieval_matrix_records_local_estimate_rows(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))
    run = run_retrieval_matrix(
        {"cases": ["multi_file_banner"], "variants": ["v1_default", "v2_default"]}
    )
    assert run.evidence_source == "local_estimate"
    assert len(run.rows) == 2
    assert all(row.retrieval["provenance"] == "local_estimate" for row in run.rows)


def test_schedule_is_declared_and_order_alternates(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))
    run = run_matrix(
        {
            "cases": ["bug_fix"],
            "variants": ["v1", "v2"],
            "repeats": 2,
        }
    )
    schedule = run.spec["schedule"]
    assert [(entry["variant"], entry["repetition"]) for entry in schedule] == [
        ("v1", 1),
        ("v2", 1),
        ("v2", 2),
        ("v1", 2),
    ]


def test_duplicate_selectors_are_rejected_before_execution():
    from lean_weave.benchmark.runner import run_matrix

    for spec in (
        {"cases": ["bug_fix", "bug_fix"], "variants": ["v1"]},
        {"cases": ["bug_fix"], "variants": ["v1", "v1"]},
    ):
        try:
            run_matrix(spec)
        except ValueError as exc:
            assert "duplicate" in str(exc)
        else:  # pragma: no cover
            raise AssertionError("duplicate selector accepted")


def test_conditions_match_for_pair_and_capture_effective_settings(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))
    run = run_matrix(
        {"cases": ["bug_fix"], "variants": ["v1", "v2"], "repeats": 1}
    )
    v1, v2 = run.rows
    assert v1.conditions["fixture"] == v2.conditions["fixture"]
    assert v1.conditions["verifier"]["digest"] == v2.conditions["verifier"]["digest"]
    assert v1.conditions["runtime"] == v2.conditions["runtime"]
    assert v1.conditions["context_mode"] != v2.conditions["context_mode"]
    assert v1.conditions["digest"] != v2.conditions["digest"]
    assert v1.fixture_fingerprint == v2.fixture_fingerprint
    assert v1.evidence["dispatch"] == "observed"


def test_fixture_setup_failure_retains_arm_row(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))
    from lean_weave.benchmark import runner

    def boom(*args, **kwargs):
        raise RuntimeError("materialize_failed")

    monkeypatch.setattr(runner, "prepare_case", boom)
    run = runner.run_matrix(
        {"cases": ["bug_fix"], "variants": ["v1"], "repeats": 1}
    )
    assert run.incomplete is True
    assert len(run.rows) == 1
    assert run.rows[0].status == "error"
    assert run.rows[0].error_class == "RuntimeError"


def test_condition_capture_reacts_to_model_and_verifier_changes(tmp_path, monkeypatch):
    import json
    import yaml
    from dataclasses import replace

    from lean_weave.benchmark.conditions import SOURCE_ROOT, capture_arm_conditions
    from lean_weave.benchmark.fixtures import load_manifest
    from lean_weave.benchmark.offline import prepare_case

    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))
    case = prepare_case("bug_fix", tmp_path / "case")
    manifest = load_manifest("bug_fix")

    def capture(manifest_item, config_path):
        return capture_arm_conditions(
            manifest=manifest_item,
            origin_head=manifest_item.expected_head,
            variant_name="v1",
            context_mode="v1",
            context_extra={},
            config_path=config_path,
        )

    baseline = capture(manifest, case.config_path)
    assert str(SOURCE_ROOT) not in json.dumps(baseline)
    assert baseline["fixture"]["pinned_head"] == manifest.expected_head

    payload = yaml.safe_load(case.config_path.read_text())
    payload["llm"]["model"] = "deepseek-reasoner"
    altered_config = tmp_path / "altered.yaml"
    altered_config.write_text(yaml.safe_dump(payload))
    altered_model = capture(manifest, altered_config)
    assert altered_model["config"]["digest"] != baseline["config"]["digest"]
    assert altered_model["digest"] != baseline["digest"]

    altered_manifest = replace(
        manifest,
        checks=(
            replace(manifest.checks[0], timeout_s=manifest.checks[0].timeout_s + 1),
        ),
    )
    altered_verifier = capture(altered_manifest, case.config_path)
    assert (
        altered_verifier["verifier"]["digest"]
        != baseline["verifier"]["digest"]
    )


def test_release_binding_records_supplied_wheel_hash(tmp_path, monkeypatch):
    from lean_weave.benchmark import conditions
    from lean_weave.benchmark.conditions import release_binding

    wheel = tmp_path / "pkg-0.1-py3-none-any.whl"
    wheel.write_bytes(b"wheel-bytes")
    monkeypatch.setenv("LEAN_WEAVE_BENCHMARK_WHEEL", str(wheel))
    monkeypatch.setattr(conditions, "code_tree_dirty", lambda: False)
    binding = release_binding()
    assert binding["wheel_sha256"].startswith("sha256:")
    assert "wheel_hash_unavailable" not in binding["reasons"]
    # Environment wheel hashes remain observational; formal eligibility needs
    # the verified artifact-binding protocol.
    assert binding["release_eligible"] is False
    assert "formal_binding_required" in binding["reasons"]
    assert "source_tree_dirty" not in binding["reasons"]
