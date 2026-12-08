"""Test-only approval child: fresh service with an injected final response."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from lean_weave.adapters.mcp.approval import ApprovalError, run_approval
from lean_weave.integration import FeatureService, WorkspaceScope
from lean_weave.providers.mock import MockLLMProvider
from tests.integration.support import final_response


def main() -> None:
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
