"""Synthetic blind capture/score protocol tests (no real holdout)."""

from __future__ import annotations

import json
import shutil
import textwrap
from pathlib import Path

import pytest

from benchmarks import release_blind_capture as capture
from benchmarks import release_blind_score as score


def _suite(n_cases: int = 12, heavy: int = 8, repos: int = 3) -> dict:
    cases = []
    for index in range(n_cases):
        repo = f"repo-{index % repos}"
        files = [f"{repo}/a.py", f"{repo}/b.py"]
        cases.append(
            {
                "id": f"case-{index:02d}",
                "repository": repo,
                "snapshot": {
                    "commit": f"{index % repos:040x}",
                    "tree": f"{index % repos + 100:040x}",
                    "inventory_digest": score.sha256_bytes(repo.encode("utf-8")),
                    "origin": f"https://example.test/{repo}",
                },
                "stratum": ["retrieval", "dependency", "edit"][index % 3],
                "dependency_heavy": index < heavy,
                "relevant_files": files,
                "relevant_symbols": [
                    {
                        "path": f"{repo}/a.py",
                        "qualified_name": f"symbol_{index}",
                        "definition_start_line": 1,
                        "end_line": 2,
                    }
                ],
                "required_dependencies": [
                    {"path": f"{repo}/a.py", "start_line": 1, "end_line": 2},
                    {"path": f"{repo}/b.py", "start_line": 1, "end_line": 3},
                ]
                if index < heavy
                else [{"path": f"{repo}/a.py", "start_line": 1, "end_line": 1}],
                "edit_anchor": {"path": f"{repo}/a.py", "start_line": 1, "end_line": 1},
                "file_digests": {
                    path: score.sha256_bytes(path.encode("utf-8")) for path in files
                },
                "file_line_counts": {path: 10 for path in files},
            }
        )
    return {
        "schema": "lw-blind-suite-v1",
        "attestations": {
            "origin": "invented-public-fixtures",
            "license": "test-only",
            "independence": "independent-author-and-reviewer",
            "review": "reviewed-by-test-suite",
        },
        "cases": cases,
    }


def test_validate_suite_thresholds():
    assert score.validate_suite(_suite()) == []
    assert "insufficient_cases" in score.validate_suite(_suite(n_cases=5))
    assert "insufficient_repositories" in score.validate_suite(_suite(repos=2))
    assert "insufficient_dependency_heavy" in score.validate_suite(_suite(heavy=3))
    empty = _suite()
    empty["cases"][0]["relevant_files"] = []
    empty["cases"][0]["required_dependencies"] = []
    empty["cases"][0]["dependency_heavy"] = False
    assert "empty_file_denominator" in score.validate_suite(empty)


def test_capture_rejects_oracle_keys(tmp_path):
    spec = {
        "case_id": "c1",
        "request": "edit helper",
        "edit_target": "pkg/a.py",
        "oracle": {"required_dependencies": []},
        "arms": [],
    }
    path = tmp_path / "spec.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    with pytest.raises(ValueError, match="oracle_leak"):
        capture.run_synthetic_capture(path, tmp_path / "out.json")


def test_capture_and_score_pass(tmp_path):
    source_a = "class Anchor:\n    pass\n"
    source_b = "def helper():\n    return 1\n"
    spec = {
        "case_id": "c1",
        "request": "extend Anchor",
        "edit_target": "pkg/a.py",
        "fixture_digest": "sha256:" + "a" * 64,
        "arms": [
            {
                "arm": "v1",
                "status": "ok",
                "setup_ms": 1.0,
                "materialize_ms": 2.0,
                "estimated_input_tokens": 10,
                "delivered_units": [
                    {"path": "pkg/a.py", "start_line": 1, "end_line": 2, "text": source_a},
                    {"path": "pkg/b.py", "start_line": 1, "end_line": 2, "text": source_b},
                ],
            },
            {
                "arm": "v2",
                "status": "ok",
                "setup_ms": 1.5,
                "materialize_ms": 2.5,
                "estimated_input_tokens": 12,
                "delivered_units": [
                    {"path": "pkg/a.py", "start_line": 1, "end_line": 2, "text": source_a},
                    {"path": "pkg/b.py", "start_line": 1, "end_line": 2, "text": source_b},
                ],
            },
        ],
    }
    spec_path = tmp_path / "spec.json"
    spec_path.write_text(json.dumps(spec), encoding="utf-8")
    capture_path = tmp_path / "capture.json"
    payload = capture.run_synthetic_capture(spec_path, capture_path)
    assert payload["records"]
    assert "oracle" not in json.dumps(payload)

    labels = {
        "relevant_files": ["pkg/a.py", "pkg/b.py"],
        "required_dependencies": [
            {"path": "pkg/a.py", "start_line": 1, "end_line": 2},
            {"path": "pkg/b.py", "start_line": 1, "end_line": 2},
        ],
        "edit_anchor": {"path": "pkg/a.py", "start_line": 1, "end_line": 1},
    }
    scored = score.score_pair(capture=payload, labels=labels)
    assert scored["ok"] is True
    assert scored["gates"]["v2_zero_required_misses"] is True


def test_score_detects_dependency_gap_and_incomplete_pair(tmp_path):
    capture_payload = {
        "case_id": "c2",
        "records": [
            {
                "arm": "v1",
                "status": "ok",
                "spans": [
                    {
                        "path": "pkg/a.py",
                        "start_line": 1,
                        "end_line": 2,
                        "text_digest": "sha256:" + "1" * 64,
                        "byte_len": 10,
                    }
                ],
                "context_bytes": 10,
            },
            {
                "arm": "v2",
                "status": "ok",
                "spans": [
                    {
                        "path": "pkg/a.py",
                        "start_line": 1,
                        "end_line": 1,
                        "text_digest": "sha256:" + "1" * 64,
                        "byte_len": 4,
                    }
                ],
                "context_bytes": 4,
            },
        ],
    }
    labels = {
        "relevant_files": ["pkg/a.py"],
        "required_dependencies": [
            {"path": "pkg/a.py", "start_line": 1, "end_line": 2},
        ],
        "edit_anchor": {"path": "pkg/a.py", "start_line": 1, "end_line": 1},
    }
    scored = score.score_pair(capture=capture_payload, labels=labels)
    assert scored["ok"] is False
    assert "dependency_gate_failed" in scored["reason_codes"]

    incomplete = {
        "case_id": "c3",
        "records": [capture_payload["records"][0]],
    }
    scored2 = score.score_pair(capture=incomplete, labels=labels)
    assert "pair_incomplete" in scored2["reason_codes"]


def test_union_spans_and_map_only_negative():
    spans = [
        {"path": "a.py", "start_line": 1, "end_line": 2, "text_digest": "d"},
        {"path": "a.py", "start_line": 3, "end_line": 4, "text_digest": "d"},
    ]
    merged = score.union_spans(spans)
    assert merged == [
        {"path": "a.py", "start_line": 1, "end_line": 4, "text_digest": "d"}
    ]
    # Map-only "coverage" without delivered spans does not satisfy intervals.
    assert (
        score.interval_covered([], path="a.py", start_line=1, end_line=1) is False
    )


def test_blind_receipt_create_once(tmp_path):
    capture_path = tmp_path / "capture.json"
    labels_path = tmp_path / "labels.json"
    capture_path.write_text(
        json.dumps(
            {
                "case_id": "c",
                "records": [
                    {
                        "arm": "v1",
                        "status": "ok",
                        "spans": [
                            {
                                "path": "a.py",
                                "start_line": 1,
                                "end_line": 1,
                                "text_digest": "sha256:" + "1" * 64,
                                "byte_len": 1,
                            }
                        ],
                    },
                    {
                        "arm": "v2",
                        "status": "ok",
                        "spans": [
                            {
                                "path": "a.py",
                                "start_line": 1,
                                "end_line": 1,
                                "text_digest": "sha256:" + "1" * 64,
                                "byte_len": 1,
                            }
                        ],
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    labels_path.write_text(
        json.dumps(
            {
                "relevant_files": ["a.py"],
                "required_dependencies": [
                    {"path": "a.py", "start_line": 1, "end_line": 1}
                ],
                "edit_anchor": {"path": "a.py", "start_line": 1, "end_line": 1},
            }
        ),
        encoding="utf-8",
    )
    out = tmp_path / "blind-receipt.json"
    args = [
        "score",
        "--capture",
        str(capture_path),
        "--labels",
        str(labels_path),
        "--output",
        str(out),
        "--run-id",
        "sha256:" + "a" * 64,
        "--artifact-id",
        "sha256:" + "b" * 64,
        "--suite-digest",
        "sha256:" + "c" * 64,
        "--schedule-digest",
        "sha256:" + "e" * 64,
    ]
    # Legacy single-pair scoring is no longer release-capable.
    assert score.main(args) == 2
    assert not out.exists()


def test_installed_capture_subprocess_stub(tmp_path):
    fixture = tmp_path / "fixture"
    fixture.mkdir()
    (fixture / "a.py").write_text("def anchor():\n    return 1\n", encoding="utf-8")
    stub = tmp_path / "stub_worker.py"
    stub.write_text(
        textwrap.dedent(
            """\
            import json, sys
            from pathlib import Path
            spec = json.loads(Path(sys.argv[1]).read_text())
            out = Path(sys.argv[2])
            text = "def anchor():\\n    return 1\\n"
            out.write_text(
                json.dumps(
                    {
                        "status": "ok",
                        "setup_ms": 1.0,
                        "materialize_ms": 2.0,
                        "delivered_units": [
                            {
                                "path": "a.py",
                                "start_line": 1,
                                "end_line": 2,
                                "text": text,
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            """
        ),
        encoding="utf-8",
    )
    spec = {
        "case_id": "installed-1",
        "request": "edit anchor",
        "edit_target": "a.py",
        "fixture_root": str(fixture),
        "fixture_files": ["a.py"],
        "arms": [
            {"arm": "v1", "worker_stub": str(stub)},
            {"arm": "v2", "worker_stub": str(stub)},
        ],
    }
    spec_path = tmp_path / "spec.json"
    spec_path.write_text(json.dumps(spec), encoding="utf-8")
    out = tmp_path / "capture.json"
    python = shutil.which("python3") or "python3"
    payload = capture.run_installed_capture(spec_path, out, python=python, allow_stub=True)
    assert payload["runtime_mode"] == "installed-wheel"
    assert len(payload["records"]) == 2
    assert payload["fixture_digest_before"] == payload["fixture_digest_after"]


def test_installed_capture_rejects_stub_without_internal_seam(tmp_path):
    spec = {"case_id": "c", "request": "r", "edit_target": "a.py", "arms": [{"arm": "v1", "worker_stub": "/nope"}]}
    spec_path = tmp_path / "spec.json"
    spec_path.write_text(json.dumps(spec), encoding="utf-8")
    with pytest.raises(ValueError, match="worker_stub_not_release_capable"):
        capture.run_installed_capture(spec_path, tmp_path / "out.json", python="python3")


def test_scheduled_release_capture_requires_verified_wheel(tmp_path):
    spec_path, suite, config, schedule = _scheduled_fixture(tmp_path)
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    spec.pop("worker_stub")
    spec_path.write_text(json.dumps(spec), encoding="utf-8")
    with pytest.raises(ValueError, match="installed_wheel_unverified"):
        capture.run_scheduled_capture(
            spec_path,
            suite,
            config,
            schedule,
            tmp_path / "cases",
            python=shutil.which("python3"),
        )


def test_expected_slots_cover_both_alternating_orders():
    first = [(item["repeat"], item["ordinal"], item["arm"]) for item in capture.expected_slots("v1")]
    second = [(item["repeat"], item["ordinal"], item["arm"]) for item in capture.expected_slots("v2")]
    assert first == [
        (1, 1, "v1"), (1, 2, "v2"),
        (2, 1, "v2"), (2, 2, "v1"),
        (3, 1, "v1"), (3, 2, "v2"),
    ]
    assert second[0][2] == "v2"
    assert first != second
    assert len(first) == 6


def test_schedule_validation_requires_exact_case_set():
    suite = _suite()
    schedule = {
        "schema": capture.SCHEDULE_SCHEMA,
        "repeats": 3,
        "cases": [
            {"case_id": item["id"], "start_arm": "v1"} for item in suite["cases"]
        ],
    }
    assert capture.validate_schedule(schedule, suite) == []
    schedule["repeats"] = 2
    assert "schedule_repeat_count" in capture.validate_schedule(schedule, suite)
    schedule["repeats"] = 3
    schedule["cases"].pop()
    assert "schedule_case_set_mismatch" in capture.validate_schedule(schedule, suite)
    schedule["cases"].append({"case_id": schedule["cases"][0]["case_id"], "start_arm": "v1"})
    assert "schedule_duplicate_case" in capture.validate_schedule(schedule, suite)


def test_capture_slots_and_parity():
    records = [
        {"repeat": repeat, "ordinal": ordinal, "arm": arm, "status": "ok", "spans": [], "context_bytes": 1}
        for repeat, ordinal, arm in [
            (1, 1, "v1"), (1, 2, "v2"),
            (2, 1, "v2"), (2, 2, "v1"),
            (3, 1, "v1"), (3, 2, "v2"),
        ]
    ]
    assert capture.validate_capture_slots(records, "v1") == []
    assert capture.compare_repeat_parity(records) == []
    records[2]["context_bytes"] = 2
    assert "capture_nondeterministic" in capture.compare_repeat_parity(records)
    records.pop()
    assert "pair_incomplete" in capture.validate_capture_slots(records, "v1")


def _scheduled_fixture(tmp_path):
    fixture = tmp_path / "fixture"
    fixture.mkdir()
    source = "def anchor():\n    return 1\n"
    (fixture / "a.py").write_text(source, encoding="utf-8")
    stub = tmp_path / "stub_worker.py"
    stub.write_text(
        "import json, sys\n"
        "from pathlib import Path\n"
        "out = Path(sys.argv[2])\n"
        "messages = [{'role': 'user', 'content': 'def anchor():\\n    return 1'}]\n"
        "canonical = len(json.dumps({'messages': messages}, sort_keys=True, "
        "separators=(',', ':'), ensure_ascii=True).encode('utf-8'))\n"
        "out.write_text(json.dumps({'status': 'ok', 'messages': messages, "
        "'canonical_message_bytes': canonical, 'estimated_input_tokens': canonical + 64, "
        "'delivered_units': ["
        "{'path': 'a.py', 'start_line': 1, 'end_line': 2, 'text': 'def anchor():\\n    return 1'}"
        "]}))\n",
        encoding="utf-8",
    )
    suite = {
        "schema": "lw-blind-suite-v1",
        "cases": [{"id": "case-1", "repository": "repo-1"}],
    }
    suite_path = tmp_path / "suite.json"
    suite_path.write_text(json.dumps(suite), encoding="utf-8")
    schedule_path = tmp_path / "schedule.json"
    schedule_path.write_text(
        json.dumps(
            {
                "schema": capture.SCHEDULE_SCHEMA,
                "repeats": 3,
                "cases": [{"case_id": "case-1", "start_arm": "v1"}],
            }
        ),
        encoding="utf-8",
    )
    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps({"profile": "frozen"}), encoding="utf-8")
    spec = {
        "case_id": "case-1",
        "request": "edit anchor",
        "edit_target": "a.py",
        "fixture_root": str(fixture),
        "fixture_files": ["a.py"],
        "worker_stub": str(stub),
    }
    spec_path = tmp_path / "spec.json"
    spec_path.write_text(json.dumps(spec), encoding="utf-8")
    return spec_path, suite_path, config_path, schedule_path


def _namespace_observations(tmp_path):
    observations = {}
    for arm in ("v1", "v2"):
        for repeat in (1, 2, 3):
            for ordinal in (1, 2):
                role = f"capture:{arm}:r{repeat}:o{ordinal}"
                path = tmp_path / f"ns-{arm}-r{repeat}-o{ordinal}.json"
                path.write_text(
                    json.dumps(
                        {
                            "role": role,
                            "launcher_digest": "sha256:" + "a" * 64,
                            "parent_namespace": "net:[1]",
                            "child_namespace": f"net:[{repeat}{ordinal}]",
                            "external_interfaces": [],
                            "external_routes": [],
                            "parent_listener_reachable": False,
                            "cache_ownership_compatible": True,
                            "private_scratch": True,
                            "credentials_present": False,
                            "workload_exit": 0,
                        }
                    ),
                    encoding="utf-8",
                )
                observations[role] = path
    return observations


def test_scheduled_capture_and_seal(tmp_path):
    spec, suite, config, schedule = _scheduled_fixture(tmp_path)
    cases = tmp_path / "cases"
    observations = _namespace_observations(tmp_path)
    with pytest.raises(ValueError, match="worker_stub_not_release_capable"):
        capture.run_scheduled_capture(
            spec,
            suite,
            config,
            schedule,
            cases,
            python=shutil.which("python3"),
            namespace_observations=observations,
        )
    with pytest.raises(ValueError, match="namespace_observation_missing"):
        capture.run_scheduled_capture(
            spec,
            suite,
            config,
            schedule,
            cases,
            python=shutil.which("python3"),
            allow_stub=True,
        )
    payload = capture.run_scheduled_capture(
        spec,
        suite,
        config,
        schedule,
        cases,
        python=shutil.which("python3"),
        allow_stub=True,
        namespace_observations=observations,
    )
    assert len(payload["records"]) == 6
    assert payload["release_capable"] is False
    assert payload["records"][0]["observation_digest"].startswith("sha256:")
    index_path = tmp_path / "capture-index.json"
    seal_path = tmp_path / "capture-seal.json"
    index = capture.seal_capture_index(
        cases_root=cases,
        suite_path=suite,
        schedule_path=schedule,
        output=index_path,
        seal_output=seal_path,
        run_id="sha256:" + "1" * 64,
        artifact_id="sha256:" + "2" * 64,
        allow_synthetic=True,
    )
    assert len(index["cases"]) == 1
    seal = json.loads(seal_path.read_text(encoding="utf-8"))
    assert seal["index_sha256"] == capture.sha256_file(index_path)
    # Create-once behaviour.
    with pytest.raises(FileExistsError):
        capture.seal_capture_index(
            cases_root=cases,
            suite_path=suite,
            schedule_path=schedule,
            output=index_path,
            seal_output=tmp_path / "other-seal.json",
            run_id="sha256:" + "1" * 64,
            artifact_id="sha256:" + "2" * 64,
            allow_synthetic=True,
        )


def test_symbol_recall_gate():
    source = "def helper():\n    return 1\n"
    capture_payload = {
        "case_id": "sym",
        "records": [
            {
                "arm": "v1",
                "status": "ok",
                "spans": [
                    {
                        "path": "a.py",
                        "start_line": 1,
                        "end_line": 2,
                        "text_digest": capture.sha256_bytes(source.encode("utf-8")),
                        "byte_len": len(source),
                    }
                ],
                "symbol_ids": [["a.py", "helper", 1]],
                "context_bytes": len(source),
                "timing_ms": {"total": 3.0},
            },
            {
                "arm": "v2",
                "status": "ok",
                "spans": [
                    {
                        "path": "a.py",
                        "start_line": 2,
                        "end_line": 2,
                        "text_digest": capture.sha256_bytes(b"    return 1\n"),
                        "byte_len": 4,
                    }
                ],
                "symbol_ids": [],
                "context_bytes": 4,
                "timing_ms": {"total": 4.0},
            },
        ],
    }
    labels = {
        "relevant_files": ["a.py"],
        "relevant_symbols": [
            {"path": "a.py", "qualified_name": "helper", "start_line": 1}
        ],
        "required_dependencies": [
            {"path": "a.py", "start_line": 1, "end_line": 1}
        ],
        "edit_anchor": {"path": "a.py", "start_line": 1, "end_line": 1},
    }
    scored = score.score_pair(capture=capture_payload, labels=labels)
    assert scored["ok"] is False
    assert "recall_gate_failed" in scored["reason_codes"]
    assert scored["latency"]["count"] == 2


def test_validate_suite_rejects_bad_labels():
    suite = _suite()
    labels = {
        "cases": [
            {
                "id": item["id"],
                "relevant_files": item["relevant_files"],
                "relevant_symbols": item["relevant_symbols"],
                "required_dependencies": item["required_dependencies"],
                "edit_anchor": item["edit_anchor"],
                "dependency_heavy": item["dependency_heavy"],
            }
            for item in suite["cases"]
        ]
    }
    assert score.validate_suite(suite, labels) == []
    missing = {"cases": labels["cases"][:-1]}
    assert "label_case_set_mismatch" in score.validate_suite(suite, missing)
    malformed = json.loads(json.dumps(labels))
    del malformed["cases"][0]["edit_anchor"]
    assert "edit_anchor_invalid" in score.validate_suite(suite, malformed)
    duplicate = json.loads(json.dumps(labels))
    duplicate["cases"][0]["relevant_files"] = ["a.py", "a.py"]
    assert "duplicate_file_id" in score.validate_suite(suite, duplicate)


def test_validate_suite_rejects_missing_snapshot_and_attestations():
    suite = _suite()
    del suite["attestations"]
    suite["cases"][0].pop("snapshot")
    errors = score.validate_suite(suite)
    assert "attestations_missing" in errors
    assert "snapshot_invalid" in errors


def test_rank_all_delivered_files_before_relevance():
    spans = [
        {"path": "b.py", "start_line": 1, "end_line": 1},
        {"path": "a.py", "start_line": 1, "end_line": 1},
    ]
    ranked = score.rank_covered_files(spans, ["a.py"])
    assert ranked == ["b.py", "a.py"]
    assert score.precision_at_k(ranked, {"a.py"}, 5) == 0.2


def test_validate_capture_index_rejects_missing_measurements(tmp_path):
    suite_path, schedule_path, labels_path, cases, index_path, seal_path = (
        _strict_score_fixture(tmp_path)
    )
    index = json.loads(index_path.read_text(encoding="utf-8"))
    target = cases / "case-01.json"
    payload = json.loads(target.read_text(encoding="utf-8"))
    payload["records"][0].pop("messages")
    payload["records"][0].pop("canonical_message_bytes")
    target.write_text(json.dumps(payload), encoding="utf-8")
    index["cases"][1]["sha256"] = score.sha256_file(target)
    index_path.write_text(json.dumps(index), encoding="utf-8")
    errors, _captures = score.validate_capture_index(
        index,
        suite_path=suite_path,
        schedule_path=schedule_path,
        evidence_root=tmp_path,
        config_digest="sha256:" + "f" * 64,
    )
    assert "measurement_incomplete" in errors


def _write_scheduled_captures(tmp_path, suite, schedule, suite_path, schedule_path):
    cases = tmp_path / "cases"
    cases.mkdir()
    for item, slot in zip(suite["cases"], schedule["cases"]):
        case_id = item["id"]
        repo = item["repository"]
        spans = [
            {
                "path": f"{repo}/a.py",
                "start_line": 1,
                "end_line": 2,
                "text_digest": "sha256:" + "1" * 64,
                "source_digest": item["file_digests"][f"{repo}/a.py"],
                "byte_len": 10,
            },
            {
                "path": f"{repo}/b.py",
                "start_line": 1,
                "end_line": 3,
                "text_digest": "sha256:" + "2" * 64,
                "source_digest": item["file_digests"][f"{repo}/b.py"],
                "byte_len": 20,
            },
        ]
        records = []
        slots = sorted(
            capture.expected_slots(slot["start_arm"]),
            key=lambda item: (item["repeat"], item["ordinal"]),
        )
        for slot_item in slots:
            messages = [{"role": "user", "content": f"{case_id}:{slot_item['arm']}"}]
            canonical_bytes = len(
                json.dumps(
                    {"messages": messages},
                    sort_keys=True,
                    separators=(",", ":"),
                    ensure_ascii=True,
                ).encode("utf-8")
            )
            records.append(
                {
                    "case_id": case_id,
                    "arm": slot_item["arm"],
                    "repeat": slot_item["repeat"],
                    "ordinal": slot_item["ordinal"],
                    "status": "ok",
                    "spans": spans,
                    "symbol_ids": [
                        [f"{repo}/a.py", f"symbol_{suite['cases'].index(item)}", 1]
                    ],
                    "messages": messages,
                    "context_bytes": 30,
                    "canonical_message_bytes": canonical_bytes,
                    "estimated_input_tokens": canonical_bytes + 64,
                    "scope_paths": [f"{repo}/a.py", f"{repo}/b.py"],
                    "namespace_role": (
                        f"capture:{slot_item['arm']}:r{slot_item['repeat']}:"
                        f"o{slot_item['ordinal']}"
                    ),
                    "observation_digest": "sha256:" + "3" * 64,
                }
            )
        path = cases / f"{case_id}.json"
        path.write_text(
            json.dumps(
                {
                    "schema": "lw-blind-capture-v1",
                    "case_id": case_id,
                    "runtime_mode": "installed-wheel",
                    "release_capable": True,
                    "suite_digest": score.sha256_file(suite_path),
                    "schedule_digest": score.sha256_file(schedule_path),
                    "config_digest": "sha256:" + "f" * 64,
                    "wheel_sha256": "sha256:" + "e" * 64,
                    "records": records,
                }
            ),
            encoding="utf-8",
        )
    return cases


def _strict_score_fixture(tmp_path):
    suite = _suite()
    schedule = {
        "schema": capture.SCHEDULE_SCHEMA,
        "repeats": 3,
        "cases": [
            {"case_id": item["id"], "start_arm": "v1" if index % 2 == 0 else "v2"}
            for index, item in enumerate(suite["cases"])
        ],
    }
    suite_path = tmp_path / "suite.json"
    suite_path.write_text(json.dumps(suite), encoding="utf-8")
    schedule_path = tmp_path / "schedule.json"
    schedule_path.write_text(json.dumps(schedule), encoding="utf-8")
    labels = {
        "cases": [
            {
                "id": item["id"],
                "relevant_files": item["relevant_files"],
                "required_dependencies": item["required_dependencies"],
                "edit_anchor": item["edit_anchor"],
                "dependency_heavy": item["dependency_heavy"],
            }
            for item in suite["cases"]
        ]
    }
    labels_path = tmp_path / "labels.json"
    labels_path.write_text(json.dumps(labels), encoding="utf-8")
    cases = _write_scheduled_captures(
        tmp_path, suite, schedule, suite_path, schedule_path
    )
    index_path = tmp_path / "capture-index.json"
    seal_path = tmp_path / "capture-seal.json"
    capture.seal_capture_index(
        cases_root=cases,
        suite_path=suite_path,
        schedule_path=schedule_path,
        output=index_path,
        seal_output=seal_path,
        run_id="sha256:" + "a" * 64,
        artifact_id="sha256:" + "b" * 64,
        commit="c" * 40,
        tree="d" * 40,
        wheel_sha256="sha256:" + "e" * 64,
        config_digest="sha256:" + "f" * 64,
    )
    return suite_path, schedule_path, labels_path, cases, index_path, seal_path


def test_release_score_creates_receipt_once(tmp_path):
    suite_path, schedule_path, labels_path, cases, index_path, seal_path = (
        _strict_score_fixture(tmp_path)
    )
    labels = json.loads(labels_path.read_text(encoding="utf-8"))
    nonce = "synthetic-nonce"
    commitment = score.commit_oracle(labels, nonce)
    score_out = tmp_path / "score.json"
    receipt = tmp_path / "blind-receipt.json"
    args = [
        "score",
        "--capture",
        str(index_path),
        "--labels",
        str(labels_path),
        "--output",
        str(receipt),
        "--run-id",
        "sha256:" + "a" * 64,
        "--artifact-id",
        "sha256:" + "b" * 64,
        "--commit",
        "c" * 40,
        "--tree",
        "d" * 40,
        "--wheel-sha256",
        "sha256:" + "e" * 64,
        "--suite-digest",
        score.sha256_file(suite_path),
        "--schedule-digest",
        score.sha256_file(schedule_path),
        "--suite",
        str(suite_path),
        "--schedule",
        str(schedule_path),
        "--seal",
        str(seal_path),
        "--score-output",
        str(score_out),
        "--evidence-root",
        str(tmp_path),
        "--config-digest",
        "sha256:" + "f" * 64,
        "--oracle-nonce",
        nonce,
        "--expected-oracle-commitment",
        commitment,
    ]
    assert score.main(args) == 0, receipt.read_text(encoding="utf-8")
    assert receipt.is_file()
    # Create-once output.
    assert score.main(args) == 1


def test_validate_capture_index_and_score_index(tmp_path):
    suite_path, schedule_path, labels_path, cases, index_path, seal_path = _strict_score_fixture(tmp_path)
    suite = json.loads(suite_path.read_text(encoding="utf-8"))
    schedule = json.loads(schedule_path.read_text(encoding="utf-8"))
    index = json.loads(index_path.read_text(encoding="utf-8"))
    errors, captures = score.validate_capture_index(
        index,
        suite_path=suite_path,
        schedule_path=schedule_path,
        evidence_root=tmp_path,
    )
    assert errors == []
    assert len(captures) == 12
    labels = json.loads(labels_path.read_text(encoding="utf-8"))
    scored = score.score_index(captures, labels)
    assert scored["ok"] is True, scored
    assert scored["cases"] == 12
    assert scored["arms"]["v1"]["repeats"] == 36

    # Missing slot -> pair_incomplete.
    first = cases / "case-00.json"
    payload = json.loads(first.read_text(encoding="utf-8"))
    payload["records"].pop()
    first.write_text(json.dumps(payload), encoding="utf-8")
    errors, _ = score.validate_capture_index(
        index,
        suite_path=suite_path,
        schedule_path=schedule_path,
        evidence_root=tmp_path,
    )
    assert "output_digest_mismatch" in errors or "pair_incomplete" in errors


def test_score_cli_requires_sealed_verified_index(tmp_path):
    suite_path, schedule_path, labels_path, cases, index_path, seal_path = _strict_score_fixture(tmp_path)
    receipt = tmp_path / "blind-receipt.json"
    score_out = tmp_path / "score.json"
    labels = json.loads(labels_path.read_text(encoding="utf-8"))
    nonce = "synthetic-nonce"
    commitment = score.commit_oracle(labels, nonce)
    args = [
        "score",
        "--capture",
        str(index_path),
        "--labels",
        str(labels_path),
        "--output",
        str(receipt),
        "--run-id",
        "sha256:" + "a" * 64,
        "--artifact-id",
        "sha256:" + "b" * 64,
        "--suite-digest",
        score.sha256_file(suite_path),
        "--schedule-digest",
        score.sha256_file(schedule_path),
        "--suite",
        str(suite_path),
        "--schedule",
        str(schedule_path),
        "--seal",
        str(seal_path),
        "--score-output",
        str(score_out),
        "--evidence-root",
        str(tmp_path),
        "--config-digest",
        "sha256:" + "f" * 64,
        "--commit",
        "c" * 40,
        "--tree",
        "d" * 40,
        "--wheel-sha256",
        "sha256:" + "e" * 64,
        "--oracle-nonce",
        nonce,
        "--expected-oracle-commitment",
        commitment,
    ]
    assert score.main(args) == 0, receipt.read_text(encoding="utf-8")
    payload = json.loads(receipt.read_text(encoding="utf-8"))
    assert set(payload["envelope"]["output_hashes"]) == {
        "capture_index",
        "capture_seal",
        "score_result",
    }
    assert payload["envelope"]["config_digest"] == "sha256:" + "f" * 64
    assert payload["envelope"]["status"] == "pass"
    assert receipt.read_bytes().endswith(b"\n")

    # Tampered capture bytes fail rehashing even with a valid seal.
    target = cases / "case-01.json"
    target.write_text(target.read_text(encoding="utf-8") + " ", encoding="utf-8")
    receipt2 = tmp_path / "blind-receipt-2.json"
    score_out2 = tmp_path / "score-2.json"
    args[args.index(str(receipt))] = str(receipt2)
    args[args.index(str(score_out))] = str(score_out2)
    assert score.main(args) == 1
    failed = json.loads(receipt2.read_text(encoding="utf-8"))
    assert failed["envelope"]["status"] == "fail"
    assert "output_digest_mismatch" in failed["envelope"]["reason_codes"]


def test_capture_index_seal_mismatch_rejected(tmp_path):
    suite_path, schedule_path, labels_path, cases, index_path, seal_path = _strict_score_fixture(tmp_path)
    seal = json.loads(seal_path.read_text(encoding="utf-8"))
    seal["index_sha256"] = "sha256:" + "0" * 64
    seal_path.write_text(json.dumps(seal), encoding="utf-8")
    receipt = tmp_path / "blind-receipt.json"
    assert (
        score.main(
            [
                "score",
                "--capture",
                str(index_path),
                "--labels",
                str(labels_path),
                "--output",
                str(receipt),
                "--run-id",
                "sha256:" + "a" * 64,
                "--artifact-id",
                "sha256:" + "b" * 64,
                "--suite-digest",
                score.sha256_file(suite_path),
                "--schedule-digest",
                score.sha256_file(schedule_path),
                "--suite",
                str(suite_path),
                "--schedule",
                str(schedule_path),
                "--seal",
                str(seal_path),
                "--score-output",
                str(tmp_path / "score.json"),
                "--evidence-root",
                str(tmp_path),
                "--config-digest",
                "sha256:" + "c" * 64,
            ]
        )
        == 1
    )
    payload = json.loads(receipt.read_text(encoding="utf-8"))
    assert "holdout_invalid" in payload["envelope"]["reason_codes"]


def test_scope_budget_correspondence_and_source_checks(tmp_path):
    source_root = tmp_path / "src"
    source_root.mkdir()
    (source_root / "a.py").write_text("def anchor():\n    return 1\n", encoding="utf-8")
    unit = {
        "path": "a.py",
        "start_line": 1,
        "end_line": 2,
        "text": "def anchor():\n    return 1",
    }
    assert capture.verify_source_spans(source_root, [unit]) == []
    assert "fixture_changed" in capture.verify_source_spans(
        source_root, [{**unit, "text": "def other():\n    return 2"}]
    )
    assert "source_interval_invalid" in capture.verify_source_spans(
        source_root, [{**unit, "end_line": 99}]
    )
    assert capture.enforce_scope_and_budgets(
        delivered_units=[unit],
        allowed_files=["a.py"],
        context_bytes=10,
        input_tokens=10,
        max_context_bytes=10,
        max_input_tokens=10,
    ) == []
    assert "scope_or_budget_violation" in capture.enforce_scope_and_budgets(
        delivered_units=[unit],
        allowed_files=["b.py"],
        context_bytes=11,
        input_tokens=11,
        max_context_bytes=10,
        max_input_tokens=10,
    )
    messages = [{"role": "user", "content": "context:\ndef anchor():\n    return 1\nend"}]
    assert capture.verify_message_correspondence(messages, [unit]) == []
    assert "message_projection_mismatch" in capture.verify_message_correspondence(
        messages, [{**unit, "text": "missing body"}]
    )
    assert "message_projection_missing" in capture.verify_message_correspondence(
        [], [unit]
    )
    observation_role = "capture:v1:r1:o1"
    assert capture.validate_isolation_observation(
        json.loads(
            (_namespace_observations(tmp_path)[observation_role]).read_text(
                encoding="utf-8"
            )
        ),
        expected_role=observation_role,
    ) == []
    observation = json.loads(
        (_namespace_observations(tmp_path)[observation_role]).read_text(
            encoding="utf-8"
        )
    )
    observation["parent_listener_reachable"] = True
    assert "namespace_parent_listener_reachable" in capture.validate_isolation_observation(
        observation, expected_role=observation_role
    )


def test_oracle_commitment_binds_nonce_and_labels():
    labels = {"cases": [{"id": "c1", "relevant_files": ["a.py"]}]}
    first = score.commit_oracle(labels, "nonce-1")
    assert first == score.commit_oracle(labels, "nonce-1")
    assert first != score.commit_oracle(labels, "nonce-2")
    assert first != score.commit_oracle({"cases": []}, "nonce-1")


def test_symbol_header_coverage_requires_the_full_interval():
    source = "def helper(\n    value: int,\n) -> int:\n    return value\n"
    capture_payload = {
        "case_id": "sym-full",
        "records": [
            {
                "arm": "v1",
                "status": "ok",
                "spans": [
                    {
                        "path": "a.py",
                        "start_line": 1,
                        "end_line": 4,
                        "text_digest": capture.sha256_bytes(source.encode("utf-8")),
                        "byte_len": len(source),
                    }
                ],
                "symbol_ids": [["a.py", "helper", 1, 3]],
                "context_bytes": len(source),
                "timing_ms": {"total": 3.0},
            },
            {
                "arm": "v2",
                "status": "ok",
                "spans": [
                    {
                        "path": "a.py",
                        "start_line": 1,
                        "end_line": 4,
                        "text_digest": capture.sha256_bytes(source.encode("utf-8")),
                        "byte_len": len(source),
                    }
                ],
                "symbol_ids": [["a.py", "helper", 1, 3]],
                "context_bytes": len(source),
                "timing_ms": {"total": 4.0},
            },
        ],
    }
    labels = {
        "relevant_files": ["a.py"],
        "relevant_symbols": [
            {"path": "a.py", "qualified_name": "helper", "start_line": 1, "end_line": 3}
        ],
        "required_dependencies": [{"path": "a.py", "start_line": 3, "end_line": 3}],
        "edit_anchor": {"path": "a.py", "start_line": 1, "end_line": 1},
    }
    scored = score.score_pair(capture=capture_payload, labels=labels)
    assert scored["ok"] is True, scored

    # A partial header (line 2 only) must not count the symbol as covered.
    partial = json.loads(json.dumps(capture_payload))
    for record in partial["records"]:
        record["spans"][0]["end_line"] = 2
    scored_partial = score.score_pair(capture=partial, labels=labels)
    assert "dependency_gate_failed" in scored_partial["reason_codes"]
    assert scored_partial["arms"]["v2"]["symbol_recall_at_5"] == 0.0


def test_blind_cli_help_forms():
    for argv in (
        ["--help"],
        ["validate-suite", "--help"],
        ["score", "--help"],
        ["verify-signature", "--help"],
        ["retire-corpus", "--help"],
    ):
        with pytest.raises(SystemExit) as excinfo:
            score.main(argv)
        assert excinfo.value.code == 0
    for argv in (
        ["--help"],
        ["--worker", "--help"],
        ["--seal-index", "--help"],
    ):
        with pytest.raises(SystemExit) as excinfo:
            capture.main(argv)
        assert excinfo.value.code == 0


def test_retire_corpus_create_once(tmp_path):
    marker = tmp_path / "retired.json"
    assert score.main(["retire-corpus", "--marker", str(marker)]) == 0
    assert json.loads(marker.read_text(encoding="utf-8"))["retired"] is True
    assert score.main(["retire-corpus", "--marker", str(marker)]) == 1


def test_verify_signature_cli(tmp_path):
    openssl = shutil.which("openssl")
    if openssl is None:
        pytest.skip("openssl unavailable")
    message = tmp_path / "message.bin"
    message.write_bytes(b"blind-receipt")
    # Generate a throwaway Ed25519 keypair when supported.
    key = tmp_path / "key.pem"
    pub = tmp_path / "pub.pem"
    sig = tmp_path / "msg.sig"
    gen = __import__("subprocess").run(
        [openssl, "genpkey", "-algorithm", "Ed25519", "-out", str(key)],
        check=False,
        stdout=__import__("subprocess").PIPE,
        stderr=__import__("subprocess").PIPE,
    )
    if gen.returncode != 0:
        pytest.skip("openssl Ed25519 unavailable")
    __import__("subprocess").run(
        [openssl, "pkey", "-in", str(key), "-pubout", "-out", str(pub)],
        check=True,
        stdout=__import__("subprocess").PIPE,
        stderr=__import__("subprocess").PIPE,
    )
    signed = __import__("subprocess").run(
        [
            openssl,
            "pkeyutl",
            "-sign",
            "-inkey",
            str(key),
            "-rawin",
            "-in",
            str(message),
            "-out",
            str(sig),
        ],
        check=False,
        stdout=__import__("subprocess").PIPE,
        stderr=__import__("subprocess").PIPE,
    )
    if signed.returncode != 0:
        pytest.skip("openssl rawin sign unavailable")
    assert (
        score.main(
            [
                "verify-signature",
                "--openssl",
                openssl,
                "--public-key",
                str(pub),
                "--message",
                str(message),
                "--signature",
                str(sig),
            ]
        )
        == 0
    )
    sig.write_bytes(b"bad")
    assert (
        score.main(
            [
                "verify-signature",
                "--openssl",
                openssl,
                "--public-key",
                str(pub),
                "--message",
                str(message),
                "--signature",
                str(sig),
            ]
        )
        == 1
    )
