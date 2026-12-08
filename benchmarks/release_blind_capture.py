#!/usr/bin/env python3
"""Label-free blind capture worker for V2 release evidence.

The capture process receives only task text, edit target, pinned repository,
arm config and an opaque case ID. It must never open oracle labels.

Synthetic mode is for protocol tests. Installed mode invokes an isolated
``python -I -B`` worker against the verified wheel (or an explicit stub).
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Mapping, Sequence

log = logging.getLogger("lean_weave.release_blind_capture")

try:
    from lean_weave.app import AppContext, create_code_index, create_context_packer
    from lean_weave.code_index import CodeIndex
    from lean_weave.config.models import (
        AppConfig,
        ContextConfig,
        DependencyCoverageConfig,
    )
    from lean_weave.context.packing_models import PackRequest
    from lean_weave.context.provider import DeterministicContextProvider
    from lean_weave.schemas import FeaturePlan, FeatureState, ImplementationTask, Stage

    HAS_PRODUCT = True
except ImportError:  # pragma: no cover - stdlib-only extract path
    HAS_PRODUCT = False


def _configure_logging() -> None:
    selected = (
        os.getenv("LEAN_WEAVE_LOG_LEVEL") or os.getenv("LOG_LEVEL") or "INFO"
    ).upper()
    level = getattr(logging, selected, logging.INFO)
    if not isinstance(level, int):
        level = logging.INFO
    logging.basicConfig(level=level, format="%(levelname)s %(name)s: %(message)s")


def sha256_bytes(payload: bytes) -> str:
    return "sha256:" + hashlib.sha256(payload).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def _load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("json_root_not_object")
    return data


BLIND_REPEATS = 3
ARMS = ("v1", "v2")
SCHEDULE_SCHEMA = "lw-blind-schedule-v1"
CAPTURE_INDEX_SCHEMA = "lw-blind-capture-index-v1"
CAPTURE_SEAL_SCHEMA = "lw-blind-capture-seal-v1"


def canonical_digest(payload: Mapping[str, Any] | list[Any] | str) -> str:
    if isinstance(payload, str):
        encoded = payload.encode("utf-8")
    else:
        encoded = json.dumps(
            payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True
        ).encode("utf-8")
    return sha256_bytes(encoded)


def canonical_messages_bytes(messages: Sequence[Mapping[str, Any]]) -> int:
    payload = {"messages": list(messages)}
    return len(
        json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("utf-8")
    )


def conservative_input_tokens(messages: Sequence[Mapping[str, Any]]) -> int:
    payload = {"messages": list(messages)}
    return len(
        json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("utf-8")
    ) + 64


def expected_slots(start_arm: str, repeats: int = BLIND_REPEATS) -> list[dict[str, Any]]:
    """Return the preregistered alternating arm order for one case."""

    if start_arm not in ARMS:
        raise ValueError("schedule_arm_invalid")
    other = "v2" if start_arm == "v1" else "v1"
    slots: list[dict[str, Any]] = []
    for repeat in range(1, repeats + 1):
        order = (start_arm, other) if repeat in (1, 3) else (other, start_arm)
        for ordinal, arm in enumerate(order, start=1):
            slots.append({"repeat": repeat, "ordinal": ordinal, "arm": arm})
    return slots


def validate_schedule(
    schedule: Mapping[str, Any], suite: Mapping[str, Any]
) -> list[str]:
    """Validate the frozen alternating schedule against the label-free suite."""

    errors: list[str] = []
    if schedule.get("schema") != SCHEDULE_SCHEMA:
        errors.append("schedule_invalid")
    if schedule.get("repeats") != BLIND_REPEATS:
        errors.append("schedule_repeat_count")
    cases = schedule.get("cases")
    if not isinstance(cases, list) or not cases:
        return list(dict.fromkeys([*errors, "schedule_invalid"]))
    suite_cases = suite.get("cases")
    if not isinstance(suite_cases, list):
        return list(dict.fromkeys([*errors, "schedule_invalid"]))
    suite_ids = [str(item.get("id")) for item in suite_cases if isinstance(item, dict)]
    case_ids = [str(item.get("case_id")) for item in cases if isinstance(item, dict)]
    if len(set(case_ids)) != len(case_ids):
        errors.append("schedule_duplicate_case")
    if case_ids != suite_ids:
        errors.append("schedule_case_set_mismatch")
    for item in cases:
        if not isinstance(item, dict):
            errors.append("schedule_invalid")
            continue
        if item.get("start_arm") not in ARMS:
            errors.append("schedule_arm_invalid")
    return list(dict.fromkeys(errors))


def _case_spec_matches_suite(case: Mapping[str, Any], suite_case: Mapping[str, Any]) -> list[str]:
    errors: list[str] = []
    if str(case.get("case_id")) != str(suite_case.get("id")):
        errors.append("suite_case_mismatch")
    expected_request = suite_case.get("request_digest")
    if isinstance(expected_request, str):
        observed = sha256_bytes(str(case.get("request") or "").encode("utf-8"))
        if observed != expected_request:
            errors.append("suite_request_mismatch")
    expected_snapshot = suite_case.get("snapshot_digest")
    if isinstance(expected_snapshot, str):
        declared = case.get("fixture_digest")
        files = [str(item) for item in (case.get("fixture_files") or [])]
        fixture_root = Path(str(case.get("fixture_root") or ""))
        observed = (
            fixture_inventory_digest(fixture_root, files)
            if files and fixture_root.is_dir()
            else str(declared or "")
        )
        if observed != expected_snapshot:
            errors.append("suite_snapshot_mismatch")
    return errors


def _slot_records(records: Sequence[Mapping[str, Any]]) -> set[tuple[int, int, str]]:
    return {
        (int(item.get("repeat", 0)), int(item.get("ordinal", 0)), str(item.get("arm")))
        for item in records
    }


def validate_capture_slots(
    records: Sequence[Mapping[str, Any]], start_arm: str
) -> list[str]:
    expected = {
        (slot["repeat"], slot["ordinal"], slot["arm"]) for slot in expected_slots(start_arm)
    }
    observed = _slot_records(records)
    errors: list[str] = []
    if observed != expected:
        errors.append("pair_incomplete")
    if len(observed) != len(records):
        errors.append("pair_incomplete")
    return errors


def _repeat_groups(
    records: Sequence[Mapping[str, Any]],
) -> dict[tuple[int, str], list[Mapping[str, Any]]]:
    grouped: dict[tuple[int, str], list[Mapping[str, Any]]] = {}
    for record in records:
        key = (int(record.get("repeat", 0)), str(record.get("arm")))
        grouped.setdefault(key, []).append(record)
    return grouped


def _repeat_signature(record: Mapping[str, Any]) -> str:
    payload = {
        "status": record.get("status"),
        "spans": record.get("spans") or [],
        "messages_digest": canonical_digest(record.get("messages") or []),
        "context_bytes": record.get("context_bytes"),
        "canonical_message_bytes": record.get("canonical_message_bytes"),
        "estimated_input_tokens": record.get("estimated_input_tokens"),
    }
    return canonical_digest(payload)


def compare_repeat_parity(records: Sequence[Mapping[str, Any]]) -> list[str]:
    """Same-arm repeats must agree; attempt-specific timings need not."""

    errors: list[str] = []
    for arm in ARMS:
        signatures = {
            _repeat_signature(record)
            for record in records
            if str(record.get("arm")) == arm
        }
        if len(signatures) > 1:
            errors.append("capture_nondeterministic")
    return errors


def _materialize_fixture(source: Path, destination: Path, files: Sequence[str]) -> Path:
    destination.mkdir(parents=True, exist_ok=False)
    for relative in files:
        source_path = source / relative
        if source_path.is_symlink() or not source_path.is_file():
            raise ValueError(f"fixture_file_invalid:{relative}")
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source_path.read_bytes())
    return destination


def validate_isolation_observation(
    observation: Mapping[str, Any], *, expected_role: str
) -> list[str]:
    """Local copy of the workload isolation contract for capture slots."""

    errors: list[str] = []
    if observation.get("role") != expected_role:
        errors.append("namespace_role_mismatch")
    if not isinstance(observation.get("launcher_digest"), str):
        errors.append("namespace_launcher_mismatch")
    parent = observation.get("parent_namespace")
    child = observation.get("child_namespace")
    if not isinstance(parent, str) or not isinstance(child, str) or parent == child:
        errors.append("namespace_unchanged")
    if observation.get("external_interfaces"):
        errors.append("namespace_external_interface")
    if observation.get("external_routes"):
        errors.append("namespace_external_route")
    if observation.get("parent_listener_reachable") is not False:
        errors.append("namespace_parent_listener_reachable")
    if observation.get("cache_ownership_compatible") is not True:
        errors.append("namespace_ownership_incompatible")
    if observation.get("private_scratch") is not True:
        errors.append("namespace_scratch_unsafe")
    if observation.get("credentials_present"):
        errors.append("namespace_credentials_present")
    if observation.get("workload_exit") != 0:
        errors.append("namespace_workload_failed")
    return errors


def _message_text(messages: Sequence[Mapping[str, Any]]) -> str:
    parts: list[str] = []
    for message in messages:
        content = message.get("content")
        if isinstance(content, str):
            parts.append(content)
        elif isinstance(content, list):
            for item in content:
                if isinstance(item, Mapping) and isinstance(item.get("text"), str):
                    parts.append(str(item["text"]))
    return "\n".join(parts)


def verify_message_correspondence(
    messages: Sequence[Mapping[str, Any]],
    delivered_units: Sequence[Mapping[str, Any]],
) -> list[str]:
    """Every delivered unit must be present in the rendered message envelope."""

    rendered = _message_text(messages)
    if not rendered:
        return ["message_projection_missing"]
    errors: list[str] = []
    cursor = 0
    for unit in delivered_units:
        text = str(unit.get("text") or "")
        if not text:
            errors.append("message_projection_missing")
            continue
        position = rendered.find(text, cursor)
        if position < 0:
            escaped = json.dumps(text, ensure_ascii=True)[1:-1]
            position = rendered.find(escaped, cursor)
        if position < 0:
            errors.append("message_projection_mismatch")
            continue
        cursor = position + 1
    return errors


def verify_source_spans(
    source_root: Path, delivered_units: Sequence[Mapping[str, Any]]
) -> list[str]:
    """Verify each delivered interval against pinned source bytes."""

    errors: list[str] = []
    for unit in delivered_units:
        path = source_root / str(unit.get("path"))
        if path.is_symlink() or not path.is_file():
            errors.append("fixture_changed")
            continue
        lines = path.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n").split("\n")
        if lines and lines[-1] == "":
            lines.pop()
        start = int(unit.get("start_line", 0))
        end = int(unit.get("end_line", 0))
        if start < 1 or end < start or end > len(lines):
            errors.append("source_interval_invalid")
            continue
        expected = "\n".join(lines[start - 1 : end])
        if expected != str(unit.get("text") or ""):
            errors.append("fixture_changed")
    return errors


def enforce_scope_and_budgets(
    *,
    delivered_units: Sequence[Mapping[str, Any]],
    allowed_files: Sequence[str],
    context_bytes: int,
    input_tokens: int | None,
    max_context_bytes: int | None,
    max_input_tokens: int | None,
) -> list[str]:
    errors: list[str] = []
    allowed = set(allowed_files)
    if allowed:
        for unit in delivered_units:
            if str(unit.get("path")) not in allowed:
                errors.append("scope_or_budget_violation")
                break
    if max_context_bytes is not None and context_bytes > int(max_context_bytes):
        errors.append("scope_or_budget_violation")
    if (
        max_input_tokens is not None
        and input_tokens is not None
        and int(input_tokens) > int(max_input_tokens)
    ):
        errors.append("scope_or_budget_violation")
    return errors


def assert_no_oracle(payload: Mapping[str, Any]) -> None:
    forbidden = {
        "oracle",
        "labels",
        "required_dependencies",
        "relevant_files",
        "relevant_symbols",
        "expected_spans",
    }
    hits = forbidden.intersection(payload)
    if hits:
        raise ValueError(f"oracle_leak:{sorted(hits)}")


def extract_delivered_spans(
    units: Sequence[Mapping[str, Any]], source_root: Path | None = None
) -> list[dict[str, Any]]:
    """Normalize delivered source units into path/start/end/digest records."""

    spans: list[dict[str, Any]] = []
    for unit in units:
        path = str(unit["path"])
        start = int(unit["start_line"])
        end = int(unit["end_line"])
        text = str(unit.get("text") or "")
        source_digest = None
        if source_root is not None:
            source_path = source_root / path
            if source_path.is_file() and not source_path.is_symlink():
                source_digest = sha256_file(source_path)
        spans.append(
            {
                "path": path,
                "start_line": start,
                "end_line": end,
                "text_digest": sha256_bytes(text.encode("utf-8")),
                "source_digest": source_digest,
                "byte_len": len(text.encode("utf-8")),
            }
        )
    return spans


def symbol_ids_from_source(path: str, source: str) -> list[tuple[str, str, int]]:
    """Return (path, qualified_name, definition_start_line) for top-level defs."""

    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    found: list[tuple[str, str, int]] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            found.append((path, node.name, int(node.lineno)))
    return found


def _symbols_for_unit(
    source_root: Path, path: str, start_line: int, end_line: int
) -> list[list[Any]]:
    source_path = source_root / path
    if not source_path.is_file() or source_path.is_symlink():
        return []
    try:
        source = source_path.read_text(encoding="utf-8")
        tree = ast.parse(source)
    except (OSError, SyntaxError, UnicodeError):
        return []
    found: list[list[Any]] = []
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        node_start = int(node.lineno)
        node_end = int(getattr(node, "end_lineno", node_start))
        if node_end < start_line or node_start > end_line:
            continue
        body = getattr(node, "body", [])
        header_end = node_start
        if body:
            header_end = max(node_start, int(getattr(body[0], "lineno", node_start)) - 1)
        encoded = [path, node.name, node_start, header_end]
        if encoded not in found:
            found.append(encoded)
    return found


def fixture_inventory_digest(root: Path, relative_files: Sequence[str]) -> str:
    """Digest a declared fixture file inventory for before/after checks."""

    rows: list[dict[str, str]] = []
    for relative in sorted(relative_files):
        path = root / relative
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"fixture_file_invalid:{relative}")
        rows.append({"path": relative, "digest": sha256_file(path)})
    return sha256_bytes(
        json.dumps(rows, sort_keys=True, separators=(",", ":")).encode("utf-8")
    )


def capture_arm(
    *,
    case_id: str,
    arm: str,
    request: str,
    edit_target: str,
    fixture_root: Path,
    fixture_digest: str,
    delivered_units: Sequence[Mapping[str, Any]],
    status: str,
    estimated_input_tokens: int | None,
    setup_ms: float,
    materialize_ms: float,
    messages: Sequence[Mapping[str, Any]] | None = None,
    repeat: int | None = None,
    ordinal: int | None = None,
    config_digest: str | None = None,
) -> dict[str, Any]:
    """Build a label-free capture record for one arm attempt."""

    log.info("capture_arm case=%s arm=%s status=%s", case_id, arm, status)
    assert_no_oracle(
        {
            "case_id": case_id,
            "arm": arm,
            "request": request,
            "edit_target": edit_target,
        }
    )
    spans = extract_delivered_spans(delivered_units, source_root=fixture_root)
    file_ids: list[str] = []
    symbol_ids: list[list[Any]] = []
    for unit in delivered_units:
        path = str(unit["path"])
        if path not in file_ids:
            file_ids.append(path)
        for encoded in _symbols_for_unit(
            fixture_root,
            path,
            int(unit.get("start_line", 0)),
            int(unit.get("end_line", 0)),
        ):
            if encoded not in symbol_ids:
                symbol_ids.append(encoded)
    context_bytes = sum(int(item["byte_len"]) for item in spans)
    canonical_message_bytes = None
    if messages is not None:
        canonical_message_bytes = canonical_messages_bytes(messages)
    return {
        "case_id": case_id,
        "arm": arm,
        "repeat": repeat,
        "ordinal": ordinal,
        "config_digest": config_digest,
        "request_digest": sha256_bytes(request.encode("utf-8")),
        "edit_target": edit_target,
        "fixture_root_digest": fixture_digest,
        "fixture_exists": fixture_root.is_dir(),
        "status": status,
        "spans": spans,
        "file_ids": file_ids,
        "symbol_ids": symbol_ids,
        "messages": list(messages) if messages is not None else None,
        "context_bytes": context_bytes,
        "canonical_message_bytes": canonical_message_bytes,
        "estimated_input_tokens": estimated_input_tokens,
        "timing_ms": {
            "setup": setup_ms,
            "materialize": materialize_ms,
            "total": setup_ms + materialize_ms,
        },
    }


def _context_config_from_mapping(config: Mapping[str, Any] | None) -> Any:
    if not HAS_PRODUCT:
        raise RuntimeError("product_unavailable")
    mapping = dict(config or {})
    if mapping.get("schema") == "lw-context-config-v1" and isinstance(
        mapping.get("context"), Mapping
    ):
        mapping = dict(mapping["context"])
    context_config = ContextConfig.model_validate(mapping)
    coverage = context_config.dependency_coverage
    if not coverage.enabled:
        context_config = context_config.model_copy(
            update={
                "dependency_coverage": DependencyCoverageConfig(
                    enabled=True,
                    max_depth=coverage.max_depth,
                    max_definitions=coverage.max_definitions,
                    max_tokens=coverage.max_tokens,
                )
            }
        )
    return context_config


def deliver_units_from_installed(
    *,
    arm: str,
    fixture_root: Path,
    request: str,
    edit_target: str,
    config: Mapping[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], str, float, float, list[dict[str, Any]]]:
    """Run production V1 implement / V2 L1 packer calls in-process."""

    if not HAS_PRODUCT:
        raise RuntimeError("product_unavailable")
    setup_started = time.monotonic()
    context_config = _context_config_from_mapping(config)
    if arm == "v1":
        provider = DeterministicContextProvider(fixture_root, context_config=context_config)
        state = FeatureState(
            feature_id="blind-capture",
            stage=Stage.IMPLEMENT,
            request=request,
            plan=FeaturePlan(
                goal=request,
                settings={"testing": False, "logging": "verbose", "docs": False},
                tasks=[
                    ImplementationTask(
                        id="t1",
                        title="blind",
                        description=request,
                        files=[edit_target],
                    )
                ],
            ),
            active_task_id="t1",
        )
        setup_ms = (time.monotonic() - setup_started) * 1000.0
        materialize_started = time.monotonic()
        bundle = provider.build("implement", state)
        materialize_ms = (time.monotonic() - materialize_started) * 1000.0
        units = [
            {
                "path": item.path,
                "start_line": int(item.start_line),
                "end_line": int(item.end_line),
                "text": item.text,
            }
            for item in bundle["pack"].excerpts
        ]
        messages = [dict(item) for item in bundle.get("messages") or []]
        return units, "ok", setup_ms, materialize_ms, messages

    if arm == "v2":
        app = AppContext(AppConfig(context=context_config), None)
        cache_base = Path(tempfile.mkdtemp(prefix="lw-blind-cache-"))
        index = create_code_index(app, workspace_root=fixture_root, cache_base=cache_base)
        if isinstance(index, CodeIndex):
            index.build()
        packer = create_context_packer(
            app, workspace_root=fixture_root, cache_base=cache_base
        )
        setup_ms = (time.monotonic() - setup_started) * 1000.0
        materialize_started = time.monotonic()
        result, _session = packer.open_task(
            PackRequest(
                task_id="t1",
                query=request,
                task_specification=request,
                system_instructions="Use only supplied source.",
                level="l1",
                required_paths=(edit_target,),
            )
        )
        materialize_ms = (time.monotonic() - materialize_started) * 1000.0
        pack = result.pack
        if pack is None:
            return [], "refused", setup_ms, materialize_ms, []
        units = [
            {
                "path": item.path,
                "start_line": int(item.start_line),
                "end_line": int(item.end_line),
                "text": item.text,
            }
            for item in pack.fragments
            if str(getattr(item, "kind", "")) != "map"
        ]
        messages = [dict(item) for item in pack.messages]
        status = "ok" if units else "refused"
        return units, status, setup_ms, materialize_ms, messages

    raise ValueError(f"unknown_arm:{arm}")


def _invoke_worker(
    *,
    python: str,
    arm_spec: Mapping[str, Any],
    fixture_root: Path,
    request: str,
    edit_target: str,
) -> dict[str, Any]:
    stub = arm_spec.get("worker_stub")
    payload = {
        "arm": arm_spec["arm"],
        "fixture_root": str(fixture_root),
        "request": request,
        "edit_target": edit_target,
        "config": arm_spec.get("config") or {},
    }
    with tempfile.TemporaryDirectory() as tmp:
        spec_path = Path(tmp) / "arm.json"
        out_path = Path(tmp) / "units.json"
        spec_path.write_text(json.dumps(payload), encoding="utf-8")
        if stub:
            argv = [python, "-I", "-B", str(stub), str(spec_path), str(out_path)]
        else:
            argv = [
                python,
                "-I",
                "-B",
                str(Path(__file__).resolve()),
                "--worker",
                "--arm-spec",
                str(spec_path),
                "--worker-output",
                str(out_path),
            ]
        completed = subprocess.run(
            argv,
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env={key: value for key, value in os.environ.items() if key != "PYTHONPATH"},
        )
        if completed.returncode != 0 or not out_path.is_file():
            log.error("worker_failed code=%s", completed.returncode)
            raise RuntimeError("installed_worker_failed")
        return _load_json(out_path)


def run_worker(arm_spec_path: Path, output: Path) -> dict[str, Any]:
    """Installed-wheel worker entry: product imports required unless stubbed upstream."""

    spec = _load_json(arm_spec_path)
    assert_no_oracle(spec)
    units, status, setup_ms, materialize_ms, messages = deliver_units_from_installed(
        arm=str(spec["arm"]),
        fixture_root=Path(str(spec["fixture_root"])),
        request=str(spec["request"]),
        edit_target=str(spec["edit_target"]),
        config=spec.get("config") if isinstance(spec.get("config"), dict) else {},
    )
    canonical_bytes = canonical_messages_bytes(messages) if messages else None
    estimated_tokens = conservative_input_tokens(messages) if messages else None
    payload = {
        "status": status,
        "delivered_units": units,
        "messages": messages,
        "canonical_message_bytes": canonical_bytes,
        "estimated_input_tokens": estimated_tokens,
        "setup_ms": setup_ms,
        "materialize_ms": materialize_ms,
    }
    output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return payload


def run_synthetic_capture(spec_path: Path, output: Path) -> dict[str, Any]:
    """Execute a synthetic capture spec (no product imports required)."""

    spec = _load_json(spec_path)
    assert_no_oracle(spec)
    if "oracle" in spec or "labels" in (spec.get("meta") or {}):
        raise ValueError("oracle_leak")
    started = time.monotonic()
    records = []
    for arm_spec in spec.get("arms") or []:
        units = arm_spec.get("delivered_units") or []
        record = capture_arm(
            case_id=str(spec["case_id"]),
            arm=str(arm_spec["arm"]),
            request=str(spec["request"]),
            edit_target=str(spec["edit_target"]),
            fixture_root=Path(str(spec.get("fixture_root") or ".")),
            fixture_digest=str(spec.get("fixture_digest") or "sha256:" + "0" * 64),
            delivered_units=units,
            status=str(arm_spec.get("status") or "ok"),
            estimated_input_tokens=arm_spec.get("estimated_input_tokens"),
            setup_ms=float(arm_spec.get("setup_ms") or 0.0),
            materialize_ms=float(arm_spec.get("materialize_ms") or 0.0),
        )
        records.append(record)
    payload = {
        "schema": "lw-blind-capture-v1",
        "case_id": spec["case_id"],
        "records": records,
        "duration_ms": int((time.monotonic() - started) * 1000),
        "input_digest": sha256_file(spec_path),
        "runtime_mode": "synthetic",
        "synthetic": True,
        "release_capable": False,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError("duplicate_capture")
    output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    log.info("capture_done case=%s arms=%s", spec["case_id"], len(records))
    return payload


def run_scheduled_capture(
    spec_path: Path,
    suite_path: Path,
    config_path: Path,
    schedule_path: Path,
    cases_root: Path,
    *,
    python: str | None = None,
    allow_stub: bool = False,
    namespace_observations: Mapping[str, Path] | None = None,
    wheel_path: Path | None = None,
    wheel_sha256: str | None = None,
) -> dict[str, Any]:
    """Capture one scheduled case as three paired repeats under one schedule."""

    spec = _load_json(spec_path)
    suite = _load_json(suite_path)
    schedule = _load_json(schedule_path)
    assert_no_oracle(spec)
    errors = validate_schedule(schedule, suite)
    if errors:
        raise ValueError(errors[0])
    case_id = str(spec.get("case_id"))
    suite_case = next(
        (item for item in suite.get("cases") or [] if str(item.get("id")) == case_id),
        None,
    )
    if suite_case is None:
        raise ValueError("suite_case_missing")
    errors = _case_spec_matches_suite(spec, suite_case)
    if errors:
        raise ValueError(errors[0])
    entry = next(
        (item for item in schedule["cases"] if str(item.get("case_id")) == case_id),
        None,
    )
    if entry is None:
        raise ValueError("schedule_case_missing")
    for arm_spec in spec.get("arms") or []:
        if arm_spec.get("worker_stub") and not allow_stub:
            raise ValueError("worker_stub_not_release_capable")
    if spec.get("worker_stub") and not allow_stub:
        raise ValueError("worker_stub_not_release_capable")
    if not allow_stub:
        if wheel_path is None or not wheel_sha256:
            raise ValueError("installed_wheel_unverified")
        if (
            not wheel_path.is_file()
            or wheel_path.is_symlink()
            or sha256_file(wheel_path) != wheel_sha256
        ):
            raise ValueError("installed_wheel_unverified")
    fixture_root = Path(str(spec["fixture_root"])).resolve()
    relative_files = [str(item) for item in (spec.get("fixture_files") or [])]
    allowed_files = [
        str(item) for item in (suite_case.get("allowed_readable") or relative_files)
    ]
    max_context_bytes = suite_case.get("max_context_bytes")
    max_input_tokens = suite_case.get("max_input_tokens")
    observations = dict(namespace_observations or {})
    interpreter = python or sys.executable
    config_bytes = config_path.read_bytes()
    config_digest = sha256_bytes(config_bytes)
    records: list[dict[str, Any]] = []
    for slot in expected_slots(str(entry["start_arm"])):
        role = (
            f"capture:{slot['arm']}:r{slot['repeat']}:o{slot['ordinal']}"
        )
        observation_path = observations.get(role)
        if observation_path is None:
            raise ValueError("namespace_observation_missing")
        observation = _load_json(Path(observation_path))
        observation_errors = validate_isolation_observation(
            observation, expected_role=role
        )
        if observation_errors:
            raise ValueError(observation_errors[0])
        scratch = Path(tempfile.mkdtemp(prefix="lw-blind-slot-"))
        try:
            materialized = _materialize_fixture(
                fixture_root, scratch / "fixture", relative_files
            )
            fixture_before = fixture_inventory_digest(materialized, relative_files)
            arm_config = (spec.get("arm_config") or {}).get(slot["arm"]) or {}
            worker = _invoke_worker(
                python=interpreter,
                arm_spec={
                    "arm": slot["arm"],
                    "config": arm_config,
                    **(
                        {"worker_stub": str(spec["worker_stub"])}
                        if allow_stub and spec.get("worker_stub")
                        else {}
                    ),
                },
                fixture_root=materialized,
                request=str(spec["request"]),
                edit_target=str(spec["edit_target"]),
            )
            units = [
                dict(item) for item in (worker.get("delivered_units") or [])
            ]
            messages = worker.get("messages")
            if not isinstance(messages, list) or not messages:
                raise ValueError("measurement_incomplete")
            message_list = [dict(item) for item in messages]
            expected_canonical = canonical_messages_bytes(message_list)
            if worker.get("canonical_message_bytes") != expected_canonical:
                raise ValueError("measurement_incomplete")
            estimated_tokens = worker.get("estimated_input_tokens")
            if not isinstance(estimated_tokens, int):
                raise ValueError("measurement_incomplete")
            if estimated_tokens != conservative_input_tokens(message_list):
                raise ValueError("measurement_incomplete")
            span_errors = verify_source_spans(materialized, units)
            span_errors.extend(verify_message_correspondence(message_list, units))
            context_bytes = sum(
                len(str(item.get("text") or "").encode("utf-8")) for item in units
            )
            span_errors.extend(
                enforce_scope_and_budgets(
                    delivered_units=units,
                    allowed_files=allowed_files,
                    context_bytes=context_bytes,
                    input_tokens=estimated_tokens,
                    max_context_bytes=max_context_bytes,
                    max_input_tokens=max_input_tokens,
                )
            )
            if span_errors:
                raise ValueError(span_errors[0])
            fixture_after = fixture_inventory_digest(materialized, relative_files)
            if fixture_before != fixture_after:
                raise ValueError("fixture_changed")
            if not allow_stub and (
                wheel_path is None
                or not wheel_path.is_file()
                or sha256_file(wheel_path) != wheel_sha256
            ):
                raise ValueError("installed_wheel_unverified")
            record = capture_arm(
                case_id=case_id,
                arm=slot["arm"],
                request=str(spec["request"]),
                edit_target=str(spec["edit_target"]),
                fixture_root=materialized,
                fixture_digest=fixture_after,
                delivered_units=units,
                status=str(worker.get("status") or "ok"),
                estimated_input_tokens=estimated_tokens,
                setup_ms=float(worker.get("setup_ms") or 0.0),
                materialize_ms=float(worker.get("materialize_ms") or 0.0),
                messages=message_list,
                repeat=slot["repeat"],
                ordinal=slot["ordinal"],
                config_digest=config_digest,
            )
            record["scope_paths"] = sorted(
                {str(item.get("path")) for item in units}
            )
            record["namespace_role"] = role
            record["observation_digest"] = sha256_file(Path(observation_path))
            records.append(record)
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
    payload = {
        "schema": "lw-blind-capture-v1",
        "case_id": case_id,
        "records": records,
        "suite_digest": sha256_file(suite_path),
        "schedule_digest": sha256_file(schedule_path),
        "config_digest": config_digest,
        "wheel_sha256": wheel_sha256,
        "input_digest": sha256_file(spec_path),
        "runtime_mode": "installed-wheel",
        "synthetic": bool(allow_stub),
        "release_capable": not allow_stub,
    }
    errors = validate_capture_slots(records, str(entry["start_arm"]))
    errors.extend(compare_repeat_parity(records))
    if errors:
        raise ValueError(errors[0])
    cases_root.mkdir(parents=True, exist_ok=True)
    target = cases_root / f"{case_id}.json"
    if target.exists():
        raise FileExistsError("duplicate_capture")
    target.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    log.info("scheduled_capture_done case=%s slots=%s", case_id, len(records))
    return payload


def seal_capture_index(
    *,
    cases_root: Path,
    suite_path: Path,
    schedule_path: Path,
    output: Path,
    seal_output: Path,
    run_id: str,
    artifact_id: str,
    custodian_disposition: str = "sealed",
    config_digest: str | None = None,
    commit: str | None = None,
    tree: str | None = None,
    wheel_sha256: str | None = None,
    allow_synthetic: bool = False,
) -> dict[str, Any]:
    """Rehash scheduled captures in frozen order and seal the index."""

    suite = _load_json(suite_path)
    schedule = _load_json(schedule_path)
    errors = validate_schedule(schedule, suite)
    if errors:
        raise ValueError(errors[0])
    suite_digest = sha256_file(suite_path)
    schedule_digest = sha256_file(schedule_path)
    entries: list[dict[str, Any]] = []
    for item in schedule["cases"]:
        case_id = str(item["case_id"])
        path = cases_root / f"{case_id}.json"
        if not path.is_file():
            raise ValueError("pair_incomplete")
        capture = _load_json(path)
        if str(capture.get("case_id")) != case_id:
            raise ValueError("capture_nondeterministic")
        if capture.get("runtime_mode") != "installed-wheel":
            raise ValueError("installed_wheel_unverified")
        if capture.get("release_capable") is not True and not allow_synthetic:
            raise ValueError("installed_wheel_unverified")
        if capture.get("suite_digest") != suite_digest:
            raise ValueError("holdout_invalid")
        if capture.get("schedule_digest") != schedule_digest:
            raise ValueError("holdout_invalid")
        if config_digest is not None and capture.get("config_digest") != config_digest:
            raise ValueError("scope_or_budget_violation")
        if wheel_sha256 is not None and capture.get("wheel_sha256") != wheel_sha256:
            raise ValueError("installed_wheel_unverified")
        records = capture.get("records") or []
        for record in records:
            if not isinstance(record, dict):
                raise ValueError("capture_nondeterministic")
            if not isinstance(record.get("canonical_message_bytes"), int):
                raise ValueError("measurement_incomplete")
            if not isinstance(record.get("estimated_input_tokens"), int):
                raise ValueError("measurement_incomplete")
        slot_errors = validate_capture_slots(records, str(item["start_arm"]))
        slot_errors.extend(compare_repeat_parity(records))
        if slot_errors:
            raise ValueError(slot_errors[0])
        entries.append(
            {
                "case_id": case_id,
                "relative": path.resolve().relative_to(cases_root.parent.resolve()).as_posix(),
                "sha256": sha256_file(path),
            }
        )
    index = {
        "schema": CAPTURE_INDEX_SCHEMA,
        "run_id": run_id,
        "artifact_id": artifact_id,
        "commit": commit,
        "tree": tree,
        "wheel_sha256": wheel_sha256,
        "suite_digest": suite_digest,
        "schedule_digest": schedule_digest,
        "config_digest": config_digest,
        "custodian_disposition": custodian_disposition,
        "cases": entries,
    }
    if output.exists():
        raise FileExistsError("duplicate_capture_index")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(index, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    seal = {
        "schema": CAPTURE_SEAL_SCHEMA,
        "run_id": run_id,
        "artifact_id": artifact_id,
        "commit": commit,
        "tree": tree,
        "wheel_sha256": wheel_sha256,
        "index_relative": output.name,
        "index_sha256": sha256_file(output),
        "custodian_disposition": custodian_disposition,
        "suite_digest": index["suite_digest"],
        "schedule_digest": index["schedule_digest"],
        "config_digest": config_digest,
        "synthetic": bool(allow_synthetic),
    }
    if seal_output.exists():
        raise FileExistsError("duplicate_capture_seal")
    seal_output.write_text(json.dumps(seal, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    log.info("capture_index_sealed cases=%s", len(entries))
    return index


def run_installed_capture(
    spec_path: Path,
    output: Path,
    *,
    python: str,
    allow_stub: bool = False,
) -> dict[str, Any]:
    """Capture from an installed interpreter via isolated worker subprocesses."""

    spec = _load_json(spec_path)
    assert_no_oracle(spec)
    if not allow_stub:
        for arm_spec in spec.get("arms") or []:
            if arm_spec.get("worker_stub"):
                raise ValueError("worker_stub_not_release_capable")
    fixture_root = Path(str(spec["fixture_root"])).resolve()
    relative_files = [str(item) for item in (spec.get("fixture_files") or [])]
    before = (
        fixture_inventory_digest(fixture_root, relative_files)
        if relative_files
        else str(spec.get("fixture_digest") or "")
    )
    started = time.monotonic()
    records = []
    for arm_spec in spec.get("arms") or []:
        worker = _invoke_worker(
            python=python,
            arm_spec=arm_spec,
            fixture_root=fixture_root,
            request=str(spec["request"]),
            edit_target=str(spec["edit_target"]),
        )
        record = capture_arm(
            case_id=str(spec["case_id"]),
            arm=str(arm_spec["arm"]),
            request=str(spec["request"]),
            edit_target=str(spec["edit_target"]),
            fixture_root=fixture_root,
            fixture_digest=before or str(spec.get("fixture_digest") or ""),
            delivered_units=worker.get("delivered_units") or [],
            status=str(worker.get("status") or "ok"),
            estimated_input_tokens=worker.get("estimated_input_tokens"),
            setup_ms=float(worker.get("setup_ms") or 0.0),
            materialize_ms=float(worker.get("materialize_ms") or 0.0),
        )
        records.append(record)
    after = (
        fixture_inventory_digest(fixture_root, relative_files)
        if relative_files
        else before
    )
    if relative_files and before != after:
        raise RuntimeError("fixture_changed")
    payload = {
        "schema": "lw-blind-capture-v1",
        "case_id": spec["case_id"],
        "records": records,
        "duration_ms": int((time.monotonic() - started) * 1000),
        "input_digest": sha256_file(spec_path),
        "fixture_digest_before": before,
        "fixture_digest_after": after,
        "runtime_mode": "installed-wheel",
        "synthetic": False,
        "release_capable": False,
        "legacy": True,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError("duplicate_capture")
    output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    log.info("installed_capture_done case=%s arms=%s", spec["case_id"], len(records))
    return payload


def main(argv: Sequence[str] | None = None) -> int:
    _configure_logging()
    parser = argparse.ArgumentParser(prog="release_blind_capture")
    parser.add_argument("--spec", default=None, help="Label-free capture specification JSON")
    parser.add_argument("--output", default=None)
    parser.add_argument("--mode", choices=("synthetic", "installed"), default="synthetic")
    parser.add_argument("--python", default=None, help="Installed interpreter for --mode installed")
    parser.add_argument("--worker", action="store_true")
    parser.add_argument("--arm-spec", default=None)
    parser.add_argument("--worker-output", default=None)
    parser.add_argument("--suite", default=None)
    parser.add_argument("--config", default=None)
    parser.add_argument("--schedule", default=None)
    parser.add_argument("--cases-root", default=None)
    parser.add_argument("--seal-index", action="store_true")
    parser.add_argument("--capture-seal", default=None)
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--artifact-id", default=None)
    parser.add_argument("--commit", default=None)
    parser.add_argument("--tree", default=None)
    parser.add_argument("--wheel-sha256", default=None)
    parser.add_argument("--wheel", default=None)
    parser.add_argument("--config-digest", default=None)
    parser.add_argument("--namespace-observation", action="append", default=[])
    args = parser.parse_args(list(argv) if argv is not None else None)
    try:
        if args.worker:
            if not args.arm_spec or not args.worker_output:
                raise ValueError("worker_args_missing")
            run_worker(Path(args.arm_spec).resolve(), Path(args.worker_output).resolve())
            print(json.dumps({"ok": True, "mode": "worker"}, sort_keys=True))
            return 0
        if args.seal_index:
            if not all(
                item is not None
                for item in (
                    args.cases_root,
                    args.suite,
                    args.schedule,
                    args.output,
                    args.capture_seal,
                    args.run_id,
                    args.artifact_id,
                )
            ):
                raise ValueError("seal_index_args_missing")
            seal_capture_index(
                cases_root=Path(args.cases_root).resolve(),
                suite_path=Path(args.suite).resolve(),
                schedule_path=Path(args.schedule).resolve(),
                output=Path(args.output).resolve(),
                seal_output=Path(args.capture_seal).resolve(),
                run_id=str(args.run_id),
                artifact_id=str(args.artifact_id),
                commit=args.commit,
                tree=args.tree,
                wheel_sha256=args.wheel_sha256,
                config_digest=args.config_digest,
            )
            print(json.dumps({"ok": True, "mode": "seal-index"}, sort_keys=True))
            return 0
        if not args.spec or not args.output:
            raise ValueError("spec_and_output_required")
        if args.mode == "synthetic":
            run_synthetic_capture(Path(args.spec).resolve(), Path(args.output).resolve())
        else:
            if not args.python:
                raise ValueError("python_required_for_installed_mode")
            if args.suite and args.config and args.schedule and args.cases_root:
                observations: dict[str, Path] = {}
                for spec_value in args.namespace_observation or []:
                    role, _, raw_path = str(spec_value).partition("=")
                    if not role or not raw_path:
                        raise ValueError("namespace_observation_invalid")
                    observations[role] = Path(raw_path).resolve()
                run_scheduled_capture(
                    Path(args.spec).resolve(),
                    Path(args.suite).resolve(),
                    Path(args.config).resolve(),
                    Path(args.schedule).resolve(),
                    Path(args.cases_root).resolve(),
                    python=str(args.python),
                    namespace_observations=observations,
                    wheel_path=Path(args.wheel).resolve() if args.wheel else None,
                    wheel_sha256=args.wheel_sha256,
                )
            else:
                run_installed_capture(
                    Path(args.spec).resolve(),
                    Path(args.output).resolve(),
                    python=str(args.python),
                )
    except Exception as exc:  # noqa: BLE001
        log.error("capture_failed reason=%s", exc)
        print(json.dumps({"ok": False, "error": str(exc)}, sort_keys=True))
        return 1
    print(json.dumps({"ok": True}, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
