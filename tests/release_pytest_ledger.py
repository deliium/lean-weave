"""Pytest plugin that records exact collection and outcome ledgers for release evidence."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import pytest

log = logging.getLogger("lean_weave.release_pytest_ledger")

_SCHEMA = "lw-pytest-ledger-v1"
_COLLECTION: list[str] = []
_OUTCOMES: dict[str, dict[str, Any]] = {}
_COLLECTION_ERRORS: list[str] = []
_DUPLICATE_REPORTS: list[str] = []


def _reset() -> None:
    global _COLLECTION, _OUTCOMES, _COLLECTION_ERRORS, _DUPLICATE_REPORTS
    _COLLECTION = []
    _OUTCOMES = {}
    _COLLECTION_ERRORS = []
    _DUPLICATE_REPORTS = []


def pytest_configure(config) -> None:
    _reset()
    log.info("release_pytest_ledger_configured")


def pytest_addoption(parser) -> None:
    parser.addoption(
        "--release-ledger-output",
        action="store",
        default=None,
        help="Write release evidence pytest ledger JSON to this path",
    )


def pytest_collection_finish(session) -> None:
    global _COLLECTION
    _COLLECTION = [item.nodeid for item in session.items]
    seen: set[str] = set()
    for nodeid in _COLLECTION:
        if nodeid in seen:
            raise pytest.UsageError(f"duplicate_nodeid:{nodeid}")
        seen.add(nodeid)
    log.info("collection_finish count=%s", len(_COLLECTION))


def pytest_collectreport(report) -> None:
    if report.failed:
        nodeid = getattr(report, "nodeid", "") or "<collection>"
        _COLLECTION_ERRORS.append(nodeid)
        log.error("collection_error nodeid=%s", nodeid)


def pytest_runtest_logreport(report) -> None:
    entry = _OUTCOMES.setdefault(report.nodeid, {})
    phase = str(report.when)
    if phase in entry:
        _DUPLICATE_REPORTS.append(f"{report.nodeid}:{phase}")
        log.error("duplicate_report nodeid=%s phase=%s", report.nodeid, phase)
    entry[phase] = report.outcome
    wasxfail = getattr(report, "wasxfail", None)
    if wasxfail is not None:
        marks = entry.setdefault("wasxfail", {})
        marks[phase] = True
    log.debug(
        "runtest_logreport nodeid=%s when=%s outcome=%s wasxfail=%s",
        report.nodeid,
        phase,
        report.outcome,
        wasxfail is not None,
    )


def pytest_sessionfinish(session, exitstatus) -> None:
    output = getattr(session.config.option, "release_ledger_output", None)
    if not output:
        return
    payload: dict[str, Any] = {
        "schema": _SCHEMA,
        "exitstatus": int(exitstatus),
        "collection": list(_COLLECTION),
        "collection_errors": list(_COLLECTION_ERRORS),
        "duplicate_reports": list(_DUPLICATE_REPORTS),
        "outcomes": {
            nodeid: dict(entry) for nodeid, entry in _OUTCOMES.items()
        },
    }
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    log.info("ledger_written path=%s count=%s", path.name, len(_COLLECTION))
