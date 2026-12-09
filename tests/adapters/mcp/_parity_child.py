"""Test-only child for direct-service vs MCP/terminal workflow parity."""

from __future__ import annotations

import hashlib
import importlib
import json
import os
import re
import sys
import time
from pathlib import Path

from lean_weave.benchmark.fixtures import load_manifest
from lean_weave.benchmark.offline import (
    ContentShadow,
    ScriptedTransport,
    _stage_hint,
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
    if kind == "repair_exhausted":
        # One retry that completes without another patch; verification fails
        # again and the workflow terminates as failed/retry_exhausted.
        return [
            plan_completion(manifest),
            tool_completion(shadow, "src/marker.py", "VALUE =\n", call_id="c1"),
            final_completion("broke"),
            final_completion("still broken"),
        ]
    return success_script(manifest, shadow)


def _serve_argv(origin: Path, config: Path) -> list[str]:
    return [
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


def _read_frame_bytes(text: str) -> int:
    """One received line's wire bytes: reader strips exactly one LF."""

    return len(text.encode("utf-8")) + 1


def _write_frame_bytes(text: str) -> int:
    """One writer call's wire bytes; serialized framing is already included."""

    return len(text.encode("utf-8"))


def _compact_bytes(value) -> int:
    """Application payload baseline: compact UTF-8 JSON."""

    return len(
        json.dumps(
            value,
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")
    )


_KNOWN_TOOL_NAMES = frozenset(
    {"start", "status", "result", "diff", "resume", "cancel", "approval_status"}
)


class _WireAccounting:
    """In-memory field-only wire accounting; never retains frame bodies."""

    def __init__(self) -> None:
        self.operations: dict[str, dict] = {}
        self.setup: dict[str, dict] = {}
        self.notifications = 0
        self.unmatched_replies = 0
        self.duplicate_replies = 0
        self._pending: dict[tuple[str, object], dict] = {}

    @staticmethod
    def _row() -> dict:
        return {
            "requests": 0,
            "request_bytes": 0,
            "reply_bytes": 0,
            "request_payload_bytes": 0,
            "request_payload_known": 0,
            "reply_payload_bytes": 0,
            "reply_payload_known": 0,
            "round_trip_ms": [],
        }

    def _bucket(self, label: str, setup: bool) -> dict:
        return (self.setup if setup else self.operations).setdefault(
            label, self._row()
        )

    def observe_request(self, text: str) -> None:
        wire = _read_frame_bytes(text)
        try:
            message = json.loads(text)
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.notifications += 1
            return
        if not isinstance(message, dict) or "method" not in message:
            self.notifications += 1
            return
        if "id" not in message:
            self.notifications += 1
            return
        method = message["method"]
        params = message.get("params")
        if not isinstance(params, dict):
            params = {}
        if method in {"server/discover", "initialize"}:
            label, setup = "server/discover", True
        elif method == "tools/list":
            label, setup = "tools/list", True
        elif method == "tools/call":
            name = params.get("name")
            label = f"tools/call:{name}" if name in _KNOWN_TOOL_NAMES else "tools/call:other"
            setup = False
        else:
            label, setup = f"method:{method}", False
        row = self._bucket(label, setup)
        row["requests"] += 1
        row["request_bytes"] += wire
        if method == "tools/call":
            arguments = params.get("arguments")
            row["request_payload_bytes"] += _compact_bytes(
                arguments if isinstance(arguments, dict) else {}
            )
            row["request_payload_known"] += 1
        key = (type(message["id"]).__name__, message["id"])
        if key in self._pending:
            self.duplicate_replies += 1
            return
        self._pending[key] = {
            "label": label,
            "setup": setup,
            "started": time.monotonic(),
        }

    def observe_reply(self, text: str) -> None:
        wire = _write_frame_bytes(text)
        try:
            message = json.loads(text)
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.notifications += 1
            return
        if not isinstance(message, dict) or "id" not in message:
            self.notifications += 1
            return
        key = (type(message["id"]).__name__, message["id"])
        pending = self._pending.pop(key, None)
        if pending is None:
            self.unmatched_replies += 1
            return
        row = self._bucket(pending["label"], pending["setup"])
        row["reply_bytes"] += wire
        result = message.get("result")
        if isinstance(result, dict) and "structuredContent" in result:
            row["reply_payload_bytes"] += _compact_bytes(result["structuredContent"])
            row["reply_payload_known"] += 1
        row["round_trip_ms"].append(
            int((time.monotonic() - pending["started"]) * 1000)
        )

    def snapshot(self) -> dict:
        def project(rows: dict[str, dict]) -> dict[str, dict]:
            payload = {}
            for label, row in sorted(rows.items()):
                clean = {
                    key: value
                    for key, value in row.items()
                    if key not in {"request_payload_known", "reply_payload_known"}
                }
                if row["request_payload_known"]:
                    clean["request_overhead_bytes"] = (
                        row["request_bytes"] - row["request_payload_bytes"]
                    )
                else:
                    clean["request_payload_bytes"] = None
                    clean["request_overhead_bytes"] = None
                if row["reply_payload_known"]:
                    clean["reply_overhead_bytes"] = (
                        row["reply_bytes"] - row["reply_payload_bytes"]
                    )
                else:
                    clean["reply_payload_bytes"] = None
                    clean["reply_overhead_bytes"] = None
                payload[label] = clean
            return payload

        operations = project(self.operations)
        setup = project(self.setup)
        unfinalized = len(self._pending)
        totals = {"request_bytes": 0, "reply_bytes": 0}
        for group in (operations, setup):
            for row in group.values():
                totals["request_bytes"] += row["request_bytes"]
                totals["reply_bytes"] += row["reply_bytes"]
        return {
            "schema_version": 1,
            "operations": operations,
            "setup": setup,
            "notifications": self.notifications,
            "unmatched_replies": self.unmatched_replies,
            "duplicate_replies": self.duplicate_replies,
            "unmatched_requests": unfinalized,
            "totals": totals,
        }


def _install_wire_tap() -> _WireAccounting:
    # Optional-dependency import: the MCP SDK lives in the ``mcp`` extra, so it
    # is only imported when the measured lane explicitly asks for a tap.
    from lean_weave.adapters.mcp import stdio

    meter = _WireAccounting()
    original_read = stdio.BoundedPipeReader._read_frame
    original_write = stdio.BoundedPipeWriter.write

    async def read_frame(self):
        text = await original_read(self)
        if text is not None:
            meter.observe_request(text)
        return text

    async def write(self, text):
        await original_write(self, text)
        meter.observe_reply(text)

    stdio.BoundedPipeReader._read_frame = read_frame
    stdio.BoundedPipeWriter.write = write
    return meter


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
    wire = (
        _install_wire_tap()
        if os.environ.get("LW_PARITY_MEASURE_WIRE") == "1"
        and mode in {"serve", "inspect"}
        else None
    )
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
                "send_labels": [
                    _stage_hint(body) for body in transport.requests
                ],
                "coverage": _coverage(transport.requests, spec, snapshot_files),
            }
        )
        return 0

    if mode in {"serve", "inspect"}:
        if mode == "serve":
            steps = [script[0]]
            planned_sends = planned["serve"]
            patch_targets = targets["serve"]
        else:
            # Read-only reconnect: no provider script may ever be dispatched.
            steps = []
            planned_sends = 0
            patch_targets = []
        transport = ScriptedTransport(steps)
        install_gateway_transport(_Monkey(), transport)
        code = 0
        try:
            main(_serve_argv(origin, config))
        except SystemExit as exc:
            code = int(exc.code or 0)
        finally:
            payload = {
                "mode": mode,
                "planned_sends": planned_sends,
                "patch_targets": patch_targets,
                "sends": transport.send_count,
                "send_labels": [
                    _stage_hint(body) for body in transport.requests
                ],
                "coverage": _coverage(
                    transport.requests, spec, snapshot_files
                ),
            }
            if wire is not None:
                payload["wire"] = wire.snapshot()
            _write_evidence(payload)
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
                    "send_labels": [
                        _stage_hint(body) for body in transport.requests
                    ],
                    "coverage": _coverage(
                        transport.requests, spec, snapshot_files
                    ),
                }
            )
        return code

    raise SystemExit(f"unsupported mode: {mode}")


if __name__ == "__main__":
    sys.exit(main_child())
