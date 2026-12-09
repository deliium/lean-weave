"""Trusted interactive review approval for the local MCP operator.

This module is deliberately SDK-free and is never imported by the MCP server
dispatch path. It only presents the public review challenge on the operator's
controlling terminal and calls the existing service decision exactly once.

TTY checks prove the operator launched a foreground terminal process. They are
not authentication: a same-user agent that controls the terminal is outside
this trust boundary.
"""

from __future__ import annotations

import json
import os
import termios
from collections.abc import Mapping
from typing import Any

from lean_weave.integration.contracts import FeatureStatus, ServiceError
from lean_weave.logging_setup import get_logger

log = get_logger("adapters.mcp.approval")

MAX_CONFIRMATION_BYTES = 256


class ApprovalError(Exception):
    """Fixed approval refusal; never carries challenge material or input."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def _open_tty() -> int:
    try:
        fd = os.open("/dev/tty", os.O_RDWR | os.O_NOCTTY)
    except OSError as exc:
        raise ApprovalError("tty_unavailable") from exc
    if not os.isatty(fd):
        os.close(fd)
        raise ApprovalError("tty_unavailable")
    return fd


def _require_foreground(fd: int) -> None:
    try:
        foreground = os.tcgetpgrp(fd)
    except OSError as exc:
        raise ApprovalError("tty_unavailable") from exc
    if foreground != os.getpgrp():
        raise ApprovalError("foreground_required")


def _flush_input(fd: int) -> None:
    try:
        termios.tcflush(fd, termios.TCIFLUSH)
    except termios.error as exc:
        raise ApprovalError("flush_failed") from exc


def _write_all(fd: int, text: str) -> None:
    data = memoryview(text.encode("ascii"))
    try:
        while data:
            written = os.write(fd, data)
            if written <= 0:
                raise OSError("short write")
            data = data[written:]
    except OSError as exc:
        raise ApprovalError("display_failed") from exc


def render_challenge(challenge: Any) -> str:
    """Render only execution-relevant review fields as ASCII-safe JSON."""

    payload = {
        "feature_id": challenge.feature_id,
        "goal": challenge.goal,
        "testing": challenge.testing,
        "tasks": [
            {
                "id": task.id,
                "title": task.title,
                "description": task.description,
                "files": list(task.files),
                "depends_on": list(task.depends_on),
            }
            for task in challenge.tasks
        ],
    }
    body = json.dumps(
        payload,
        ensure_ascii=True,
        indent=2,
        sort_keys=True,
    )
    return "Lean Weave review\n" + body + "\n"


def read_confirmation(fd: int, feature_id: str) -> bool:
    """Read one 256-byte line and require the exact ASCII confirmation."""

    expected = f"approve {feature_id}".encode("ascii")
    data = bytearray()
    while True:
        if len(data) > MAX_CONFIRMATION_BYTES:
            raise ApprovalError("input_too_large")
        try:
            chunk = os.read(fd, MAX_CONFIRMATION_BYTES + 1 - len(data))
        except OSError as exc:
            raise ApprovalError("input_eof") from exc
        if not chunk:
            raise ApprovalError("input_eof")
        data.extend(chunk)
        if b"\n" in data:
            break
        if len(data) > MAX_CONFIRMATION_BYTES:
            raise ApprovalError("input_too_large")
    line = bytes(data).split(b"\n", 1)[0]
    if len(line) > MAX_CONFIRMATION_BYTES:
        raise ApprovalError("input_too_large")
    if line != expected:
        log.info("[Mcp.approval] outcome=declined")
        return False
    return True


def _decision_request(challenge: Any, feature_id: str) -> Mapping[str, Any]:
    return {
        "feature_id": feature_id,
        "decision": "approve",
        "plan_digest": challenge.plan_digest,
        "token": challenge.token,
    }


def run_approval(service: Any, feature_id: str) -> FeatureStatus:
    """Present the challenge on /dev/tty and decide exactly once."""

    fd = _open_tty()
    try:
        _require_foreground(fd)
        try:
            challenge = service.review_challenge({"feature_id": feature_id})
        except ServiceError as exc:
            log.warning("[Mcp.approval] outcome=refused stage=challenge")
            raise ApprovalError(f"service_{exc.code}") from None
        _write_all(fd, render_challenge(challenge))
        _require_foreground(fd)
        _flush_input(fd)
        _write_all(fd, f"\nType approve {feature_id} to accept: ")
        if not read_confirmation(fd, feature_id):
            raise ApprovalError("declined")
        _require_foreground(fd)
        try:
            status = service.decide_review(_decision_request(challenge, feature_id))
        except ServiceError as exc:
            log.warning("[Mcp.approval] outcome=refused stage=decision")
            raise ApprovalError(f"service_{exc.code}") from None
        try:
            _write_all(
                fd,
                "\n"
                f"status={status.status} reason={status.reason} "
                f"next_action={status.next_action}\n",
            )
        except ApprovalError as exc:
            if exc.code != "display_failed":
                raise
            log.warning(
                "[Mcp.approval] outcome=decision_result_display_failed"
            )
            raise ApprovalError("decision_result_display_failed") from None
        log.info("[Mcp.approval] outcome=decided")
        return status
    finally:
        os.close(fd)


__all__ = [
    "ApprovalError",
    "MAX_CONFIRMATION_BYTES",
    "_flush_input",
    "_open_tty",
    "_require_foreground",
    "read_confirmation",
    "render_challenge",
    "run_approval",
]
