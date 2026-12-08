"""Test-only stdio child: real FeatureService with an injected gated provider."""

from __future__ import annotations

import logging
import os
from pathlib import Path

from lean_weave.adapters.mcp.server import run_stdio
from lean_weave.integration import FeatureService, WorkspaceScope
from lean_weave.providers.mock import MockLLMProvider
from tests.integration.support import final_response, plan_response


class GatedProvider(MockLLMProvider):
    def __init__(
        self,
        script,
        entered: str,
        release: str,
        print_stdout: bool,
        sends: str | None = None,
    ):
        super().__init__(script)
        self._entered = entered
        self._release = release
        self._print_stdout = print_stdout
        self._sends = sends
        self._blocked = False

    def complete(self, request):
        if self._sends is not None:
            with open(self._sends, "a", encoding="utf-8") as signal:
                signal.write("send\n")
        if not self._blocked:
            self._blocked = True
            if self._print_stdout:
                # fd 1 is diverted to stderr while serving; this must not reach
                # the JSON-RPC wire.
                print("CHILD_STDOUT_CANARY", flush=True)
            with open(self._entered, "w", encoding="utf-8") as signal:
                signal.write("entered\n")
            with open(self._release, "rb") as barrier:
                barrier.read(1)
        return super().complete(request)


def main() -> None:
    if os.environ.get("LW_TEST_DEBUG") != "1":
        logging.disable(logging.CRITICAL)
    workspace = Path(os.environ["LW_TEST_WORKSPACE"])
    config = Path(os.environ["LW_TEST_CONFIG"])
    grants = frozenset(os.environ["LW_TEST_GRANTS"].split(","))
    mode = os.environ.get("LW_TEST_MODE", "start")
    if mode == "nosend":
        provider = MockLLMProvider([])
    else:
        provider = GatedProvider(
            [plan_response(), final_response()]
            if mode == "start"
            else [final_response()],
            os.environ["LW_TEST_ENTERED"],
            os.environ["LW_TEST_RELEASE"],
            os.environ.get("LW_TEST_PRINT") == "1",
            os.environ.get("LW_TEST_SENDS"),
        )
    service = FeatureService(
        WorkspaceScope(workspace, grants, config), llm_provider=provider
    )
    run_stdio(service, grants)


if __name__ == "__main__":
    main()
