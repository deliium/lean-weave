"""Test-only approval child: fresh service with an injected final response."""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import lean_weave.adapters.mcp.approval as approval_module
from lean_weave.adapters.mcp.approval import ApprovalError, run_approval
from lean_weave.integration import FeatureService, WorkspaceScope
from lean_weave.providers.mock import MockLLMProvider
from lean_weave.workflow import lifecycle
from tests.integration.support import final_response


def _install_expiry_seam() -> None:
    """Test-only clock: fresh during challenge, expired after confirmation."""

    if os.environ.get("LW_TEST_APPROVAL_EXPIRE_AFTER_CONFIRM") != "1":
        return
    issued = int(time.time())
    lifecycle._review_now_seconds = lambda: issued
    real_read = approval_module.read_confirmation

    def read_then_expire(fd: int, feature_id: str) -> bool:
        accepted = real_read(fd, feature_id)
        lifecycle._review_now_seconds = (
            lambda: issued + lifecycle.REVIEW_TOKEN_LIFETIME_SECONDS
        )
        return accepted

    approval_module.read_confirmation = read_then_expire


def main() -> None:
    _install_expiry_seam()
    service = FeatureService(
        WorkspaceScope(
            Path(os.environ["LW_TEST_WORKSPACE"]),
            frozenset({"approve", "resume"}),
            Path(os.environ["LW_TEST_CONFIG"]),
        ),
        llm_provider=MockLLMProvider([final_response()]),
    )
    try:
        status = run_approval(service, os.environ["LW_TEST_FEATURE_ID"])
    except ApprovalError as exc:
        print(f"APPROVAL_ERROR:{exc.code}", file=sys.stderr, flush=True)
        raise SystemExit(1)
    print(f"APPROVAL_OK:{status.status}", flush=True)


if __name__ == "__main__":
    main()
