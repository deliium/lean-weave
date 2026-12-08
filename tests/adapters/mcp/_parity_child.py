"""Test-only child for direct-service vs MCP/terminal workflow parity."""

from __future__ import annotations

import importlib
import json
import os
import sys
from pathlib import Path

from lean_weave.benchmark.fixtures import load_manifest
from lean_weave.benchmark.offline import (
    ContentShadow,
    ScriptedTransport,
    final_completion,
    install_gateway_transport,
    plan_completion,
    success_script,
    tool_completion,
)
from lean_weave.cli import main
from lean_weave.integration import FeatureService, WorkspaceScope

ALL = frozenset({"read", "start_auto", "start_review", "resume", "approve", "cancel"})
KEY = "k" * 16


class _Monkey:
    def setattr(self, target: str, value) -> None:
        module_name, attribute = target.rsplit(".", 1)
        setattr(importlib.import_module(module_name), attribute, value)


def _script(kind: str, manifest, shadow):
    if kind == "repair":
        return [
            plan_completion(manifest),
            tool_completion(shadow, "src/marker.py", "VALUE =\n", call_id="c1"),
            final_completion("broke"),
            tool_completion(shadow, "src/marker.py", "VALUE = 2\n", call_id="c2"),
            final_completion("repaired"),
        ]
    return success_script(manifest, shadow)


def _strings(value):
    if isinstance(value, str):
        yield value
        yield value.replace('\\"', '"')
        try:
            parsed = json.loads(value)
        except (TypeError, ValueError):
            return
        if isinstance(parsed, (dict, list)):
            yield from _strings(parsed)
    elif isinstance(value, dict):
        for item in value.values():
            yield from _strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item)


def _coverage(requests, spec):
    result = []
    for request in requests:
        delivered = list(_strings(request))
        result.append(
            {
                path: {
                    "path": any(path in item for item in delivered),
                    "source": any(marker in item for item in delivered),
                }
                for path, marker in spec.items()
            }
        )
    return result


def _write_evidence(payload) -> None:
    path = os.environ["LW_PARITY_EVIDENCE"]
    with open(path, "w", encoding="utf-8") as stream:
        json.dump(payload, stream, sort_keys=True)
        stream.write("\n")


def main_child() -> int:
    mode = os.environ["LW_PARITY_MODE"]
    origin = Path(os.environ["LW_PARITY_ORIGIN"])
    config = Path(os.environ["LW_PARITY_CONFIG"])
    case_id = os.environ["LW_PARITY_CASE"]
    kind = os.environ.get("LW_PARITY_SCRIPT", "success")
    spec = json.loads(os.environ.get("LW_PARITY_COVERAGE", "{}"))
    manifest = load_manifest(case_id)
    shadow = ContentShadow.from_tree(origin)
    script = _script(kind, manifest, shadow)

    if mode == "service":
        transport = ScriptedTransport(script)
        install_gateway_transport(_Monkey(), transport)
        service = FeatureService(WorkspaceScope(origin, ALL, config))
        started = service.start(
            {
                "description": manifest.request,
                "mode": "review",
                "idempotency_key": KEY,
            }
        ).feature
        if kind != "plan":
            challenge = service.review_challenge(
                {"feature_id": started.feature_id}
            )
            service.decide_review(
                {
                    "feature_id": started.feature_id,
                    "decision": "approve",
                    "plan_digest": challenge.plan_digest,
                    "token": challenge.token,
                }
            )
        _write_evidence(
            {
                "mode": mode,
                "feature_id": started.feature_id,
                "sends": transport.send_count,
                "coverage": _coverage(transport.requests, spec),
            }
        )
        return 0

    if mode == "serve":
        transport = ScriptedTransport([script[0]])
        install_gateway_transport(_Monkey(), transport)
        code = 0
        try:
            main(
                [
                    "mcp",
                    "serve",
                    "--workspace",
                    str(origin),
                    "--operator-config",
                    str(config),
                    "--allow-start",
                    "--allow-resume",
                    "--allow-cancel",
                ]
            )
        except SystemExit as exc:
            code = int(exc.code or 0)
        finally:
            _write_evidence(
                {
                    "mode": mode,
                    "sends": transport.send_count,
                    "coverage": _coverage(transport.requests, spec),
                }
            )
        return code

    if mode == "approve":
        feature_id = os.environ["LW_PARITY_FEATURE"]
        transport = ScriptedTransport(script[1:])
        install_gateway_transport(_Monkey(), transport)
        code = 0
        try:
            main(
                [
                    "mcp",
                    "approve",
                    feature_id,
                    "--workspace",
                    str(origin),
                    "--operator-config",
                    str(config),
                ]
            )
        except SystemExit as exc:
            code = int(exc.code or 0)
        finally:
            _write_evidence(
                {
                    "mode": mode,
                    "feature_id": feature_id,
                    "sends": transport.send_count,
                    "coverage": _coverage(transport.requests, spec),
                }
            )
        return code

    raise SystemExit(f"unsupported mode: {mode}")


if __name__ == "__main__":
    sys.exit(main_child())
