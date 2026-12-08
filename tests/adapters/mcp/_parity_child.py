"""Test-only child for direct-service vs MCP/terminal workflow parity."""

from __future__ import annotations

import hashlib
import importlib
import json
import os
import re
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
    if kind == "plan":
        return [plan_completion(manifest)]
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


_V1_HEADER = re.compile(
    r"^--- (?P<path>\S+):(?P<start>\d+)-(?P<end>\d+) "
    r"digest=(?P<digest>\S+) kind=\S+(?: symbol=.*)? ---$",
    re.MULTILINE,
)
_V2_HEADER = re.compile(
    r"^=== (?P<path>\S+):(?P<start>\d+)-(?P<end>\d+) "
    r"(?P<digest>\S+) (?P<kind>\S+) ===$",
    re.MULTILINE,
)


def _parse_source_blocks(text: str) -> list[dict]:
    """Parse exact V1 excerpt and V2 fragment blocks from rendered text."""

    blocks: list[dict] = []
    if "SOURCE EXCERPTS (untrusted)" in text:
        for match in _V1_HEADER.finditer(text):
            start = match.end()
            if text[start : start + 1] == "\n":
                start += 1
            stop = text.find("\n--- end excerpt ---", start)
            if stop < 0:
                continue
            blocks.append(
                {
                    "format": "v1",
                    "path": match.group("path"),
                    "start": int(match.group("start")),
                    "end": int(match.group("end")),
                    "digest": match.group("digest"),
                    "text": text[start:stop],
                }
            )
    if "<source_fragments>" in text:
        matches = list(_V2_HEADER.finditer(text))
        for index, match in enumerate(matches):
            start = match.end()
            if text[start : start + 1] == "\n":
                start += 1
            candidates = [
                text.find("\n<editable_revisions>", start),
                text.find("\n</source_fragments>", start),
            ]
            if index + 1 < len(matches):
                candidates.append(matches[index + 1].start() - 1)
            stops = [value for value in candidates if value >= 0]
            if not stops:
                continue
            blocks.append(
                {
                    "format": "v2",
                    "path": match.group("path"),
                    "start": int(match.group("start")),
                    "end": int(match.group("end")),
                    "digest": match.group("digest"),
                    "text": text[start : min(stops)],
                }
            )
    return blocks


def _expected_block(snapshot: str, start: int, end: int, fmt: str) -> str | None:
    lines = snapshot.split("\n")
    if snapshot.endswith("\n"):
        lines.pop()
    if start < 1 or end < start or end > len(lines):
        return None
    if fmt == "v1":
        return "\n".join(lines[start - 1 : end])
    kept = snapshot.splitlines(keepends=True)
    return "".join(kept[start - 1 : end])


def _coverage(requests, spec, snapshot):
    result = []
    for request in requests:
        text = "\n".join(_strings(request))
        blocks = _parse_source_blocks(text)
        entry = {}
        for path, marker in spec.items():
            candidates = [block for block in blocks if block["path"] == path]
            source = snapshot.get(path)
            valid = []
            if source is not None:
                for block in candidates:
                    expected = _expected_block(
                        source, block["start"], block["end"], block["format"]
                    )
                    if expected is None or block["text"] != expected:
                        continue
                    if marker not in block["text"]:
                        continue
                    valid.append(block)
            entry[path] = {
                "path": bool(candidates),
                "source": bool(valid),
                "matched": bool(valid),
                "digests": sorted(
                    {
                        hashlib.sha256(block["text"].encode("utf-8")).hexdigest()
                        for block in valid
                    }
                ),
            }
        result.append(entry)
    return result


def _patch_targets(script, offset: int) -> list[dict]:
    targets = []
    for index, step in enumerate(script):
        if not isinstance(step, dict):
            continue
        choices = step.get("choices") or []
        if not choices:
            continue
        message = choices[0].get("message") or {}
        for call in message.get("tool_calls") or []:
            function = call.get("function") or {}
            if function.get("name") != "apply_patch":
                continue
            try:
                arguments = json.loads(function.get("arguments") or "{}")
            except (TypeError, ValueError):
                continue
            targets.append(
                {"ordinal": offset + index + 1, "path": arguments.get("path")}
            )
    return targets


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
    baseline = ContentShadow.from_tree(origin)
    snapshot_files = {
        path: baseline.text(path) for path in spec if path in baseline.files
    }
    shadow = ContentShadow.from_tree(origin)
    script = _script(kind, manifest, shadow)
    planned = {
        "service": len(script),
        "serve": min(1, len(script)),
        "approve": max(0, len(script) - 1),
    }
    targets = {
        "service": _patch_targets(script, 0),
        "serve": _patch_targets(script[:1], 0),
        "approve": _patch_targets(script[1:], 1),
    }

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
                "planned_sends": planned["service"],
                "patch_targets": targets["service"],
                "sends": transport.send_count,
                "coverage": _coverage(transport.requests, spec, snapshot_files),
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
                    "planned_sends": planned["serve"],
                    "patch_targets": targets["serve"],
                    "sends": transport.send_count,
                    "coverage": _coverage(
                        transport.requests, spec, snapshot_files
                    ),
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
                    "planned_sends": planned["approve"],
                    "patch_targets": targets["approve"],
                    "sends": transport.send_count,
                    "coverage": _coverage(
                        transport.requests, spec, snapshot_files
                    ),
                }
            )
        return code

    raise SystemExit(f"unsupported mode: {mode}")


if __name__ == "__main__":
    sys.exit(main_child())
