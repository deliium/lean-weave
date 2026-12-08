"""Test-only OpenCode host and loopback scripted chat provider.

The module starts the installed OpenCode V2 server in a disposable checkout,
points a custom OpenAI-compatible provider at a local scripted endpoint, and
exposes bounded ``opencode run``/``mcp list`` helpers. It deliberately contains
no product dependency, HTTP service, or OpenCode SDK import.
"""

from __future__ import annotations

import contextlib
import json
import os
import secrets
import signal
import socket
import subprocess
import threading
import time
from copy import deepcopy
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPO_ROOT = Path(__file__).parents[3]
ALLOWED_ENV = (
    "PATH",
    "LANG",
    "LC_ALL",
    "TERM",
    "TMPDIR",
    "SHELL",
)
MAX_PROVIDER_BODY = 1024 * 1024
MAX_PROVIDER_REQUESTS = 32


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def _clean_env(scratch: Path) -> dict[str, str]:
    env = {key: os.environ[key] for key in ALLOWED_ENV if key in os.environ}
    env.update(
        {
            "HOME": str(scratch / "home"),
            "XDG_CONFIG_HOME": str(scratch / "home" / ".config"),
            "XDG_DATA_HOME": str(scratch / "home" / ".local" / "share"),
            "XDG_CACHE_HOME": str(scratch / "home" / ".cache"),
            "XDG_STATE_HOME": str(scratch / "home" / ".local" / "state"),
            "PYTHONDONTWRITEBYTECODE": "1",
            "FIXTURE_API_KEY": "fixture-key",
            "DEEPSEEK_API_KEY": "",
        }
    )
    return env


def tracked_example() -> dict:
    path = REPO_ROOT / "docs" / "examples" / "opencode.jsonc"
    return json.loads(path.read_text(encoding="utf-8"))


def example_config(
    *,
    command: list[str],
    workspace: Path,
    provider_port: int,
    environment: dict[str, str] | None = None,
    extra_permissions: list[dict] | None = None,
    server_overrides: dict | None = None,
) -> dict:
    config = deepcopy(tracked_example())
    server = config["mcp"]["servers"]["lean_weave"]
    server["command"] = list(command)
    server["disabled"] = False
    if environment:
        server["environment"] = dict(environment)
    if server_overrides:
        server.update(server_overrides)
    config["providers"] = {
        "fixture": {
            "env": ["FIXTURE_API_KEY"],
            "package": "@opencode/ai/providers/openai-compatible",
            "settings": {"baseURL": f"http://127.0.0.1:{provider_port}/v1"},
            "models": {"fixture": {"name": "Fixture"}},
        }
    }
    if extra_permissions:
        config["agents"]["lean-weave-client"]["permissions"].extend(
            [dict(item) for item in extra_permissions]
        )
    return config


@dataclass
class ScriptedProvider:
    """Ordered tool-call/text script for the loopback chat endpoint."""

    steps: list[dict] = field(default_factory=list)
    title_text: str = "Fixture session"
    final_text: str = "done"
    requests: list[dict] = field(default_factory=list)
    tool_calls: list[dict] = field(default_factory=list)
    _server: ThreadingHTTPServer | None = None
    _thread: threading.Thread | None = None
    _port: int = 0

    @property
    def port(self) -> int:
        return self._port

    @property
    def request_count(self) -> int:
        return len(self.requests)

    def start(self) -> int:
        provider = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):  # noqa: D401 - silence test server
                return None

            def do_POST(self):  # noqa: N802 - stdlib handler name
                if self.path != "/v1/chat/completions":
                    self.send_error(404)
                    return
                length = int(self.headers.get("content-length", "0"))
                if length > MAX_PROVIDER_BODY:
                    self.send_error(413)
                    return
                try:
                    body = json.loads(self.rfile.read(length))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    self.send_error(400)
                    return
                if len(provider.requests) >= MAX_PROVIDER_REQUESTS:
                    self.send_error(429)
                    return
                provider._handle(self, body)

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server = server
        self._port = int(server.server_address[1])
        self._thread = threading.Thread(target=server.serve_forever, daemon=True)
        self._thread.start()
        return self._port

    def stop(self) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
        if self._thread is not None:
            self._thread.join(timeout=5)
            self._thread = None

    def _handle(self, handler: BaseHTTPRequestHandler, body: dict) -> None:
        tools = [
            str(item.get("function", {}).get("name"))
            for item in body.get("tools") or []
        ]
        messages = body.get("messages") or []
        roles = [str(message.get("role")) for message in messages]
        last_role = roles[-1] if roles else None
        self.requests.append(
            {
                "tools": tools,
                "roles": roles,
                "last_role": last_role,
                "stream": bool(body.get("stream")),
            }
        )
        steps = self.steps
        if not tools:
            self._respond(handler, text=self.title_text)
            return
        if not steps:
            self._respond(handler, text=self.final_text)
            return
        step = steps.pop(0)
        if step.get("kind") == "tool":
            name = str(step["name"])
            arguments = step.get("arguments") or {}
            self.tool_calls.append({"name": name, "arguments": arguments})
            self._respond(handler, tool_call=(name, arguments))
            return
        self._respond(handler, text=str(step.get("text", self.final_text)))

    def _respond(
        self,
        handler: BaseHTTPRequestHandler,
        *,
        text: str | None = None,
        tool_call: tuple[str, dict] | None = None,
    ) -> None:
        handler.send_response(200)
        handler.send_header("Content-Type", "text/event-stream")
        handler.end_headers()
        base = {
            "id": "chatcmpl-fixture",
            "object": "chat.completion.chunk",
            "created": 0,
            "model": "fixture",
        }
        usage = {
            "prompt_tokens": 1,
            "completion_tokens": 1,
            "total_tokens": 2,
        }

        def send(chunk: dict) -> None:
            handler.wfile.write(
                ("data: " + json.dumps(chunk, separators=(",", ":")) + "\n\n").encode()
            )
            handler.wfile.flush()

        if tool_call is not None:
            name, arguments = tool_call
            delta = {
                "role": "assistant",
                "tool_calls": [
                    {
                        "index": 0,
                        "id": "call_fixture",
                        "type": "function",
                        "function": {
                            "name": name,
                            "arguments": json.dumps(arguments, separators=(",", ":")),
                        },
                    }
                ],
            }
            send({**base, "choices": [{"index": 0, "delta": delta, "finish_reason": None}]})
            send(
                {
                    **base,
                    "choices": [{"index": 0, "delta": {}, "finish_reason": "tool_calls"}],
                    "usage": usage,
                }
            )
        else:
            send(
                {
                    **base,
                    "choices": [
                        {
                            "index": 0,
                            "delta": {"role": "assistant", "content": text or ""},
                            "finish_reason": None,
                        }
                    ],
                }
            )
            send(
                {
                    **base,
                    "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
                    "usage": usage,
                }
            )
        handler.wfile.write(b"data: [DONE]\n\n")
        handler.wfile.flush()


class OpenCodeHost:
    """Disposable OpenCode server bound to one checkout and one provider."""

    def __init__(
        self,
        checkout: Path,
        config: dict,
        provider: ScriptedProvider,
        scratch: Path,
    ) -> None:
        self.checkout = checkout
        self.config = config
        self.provider = provider
        self.scratch = scratch
        self.port = 0
        self._password = secrets.token_urlsafe(32)
        self._process: subprocess.Popen | None = None
        self._log = scratch / "opencode-serve.log"

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def start(self) -> None:
        self.scratch.mkdir(parents=True, exist_ok=True)
        (self.scratch / "home").mkdir(parents=True, exist_ok=True)
        if self.provider._server is None:
            self.provider.start()
        self.config = deepcopy(self.config)
        self.port = free_port()
        env = _clean_env(self.scratch)
        env["FIXTURE_API_KEY"] = "fixture-key"
        env["OPENCODE_PASSWORD"] = self._password
        (self.checkout / "opencode.jsonc").write_text(
            json.dumps(self.config, indent=2) + "\n", encoding="utf-8"
        )
        log = self._log.open("a", encoding="utf-8")
        try:
            self._process = subprocess.Popen(
                [
                    "opencode",
                    "serve",
                    "--hostname",
                    "127.0.0.1",
                    "--port",
                    str(self.port),
                ],
                cwd=str(self.checkout),
                env=env,
                stdout=log,
                stderr=log,
                start_new_session=True,
            )
        finally:
            log.close()
        self._wait_connected(env)

    def _wait_connected(self, env: dict[str, str]) -> None:
        deadline = time.monotonic() + 15
        last = ""
        while time.monotonic() < deadline:
            if self._process is not None and self._process.poll() is not None:
                raise AssertionError(
                    "OpenCode server exited during startup: "
                    + self._log_tail()
                )
            try:
                result = subprocess.run(
                    ["opencode", "mcp", "list", "--server", self.url],
                    cwd=str(self.checkout),
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                last = (result.stdout + result.stderr).strip()
                if "connected" in last:
                    return
            except subprocess.TimeoutExpired:
                last = "mcp list timed out"
            time.sleep(0.25)
        raise AssertionError(
            f"OpenCode MCP server did not connect: {last}\n{self._log_tail()}"
        )

    def _log_tail(self, limit: int = 4000) -> str:
        try:
            data = self._log.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""
        return data[-limit:]

    def cli_env(self) -> dict[str, str]:
        env = _clean_env(self.scratch)
        env["FIXTURE_API_KEY"] = "fixture-key"
        env["OPENCODE_PASSWORD"] = self._password
        return env

    def run(self, prompt: str, timeout: float = 120) -> tuple[list[dict], dict]:
        env = self.cli_env()
        result = subprocess.run(
            [
                "opencode",
                "run",
                "--server",
                self.url,
                "--agent",
                "lean-weave-client",
                "--model",
                "fixture/fixture",
                "--format",
                "json",
                prompt,
            ],
            cwd=str(self.checkout),
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        events = []
        for line in result.stdout.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                events.append({"type": "unparsed", "text": line[:200]})
        evidence = {
            "returncode": result.returncode,
            "stderr": result.stderr[-4000:],
            "events": events,
        }
        if result.returncode != 0:
            raise AssertionError(
                f"opencode run failed ({result.returncode}): {result.stderr[-2000:]}"
            )
        return events, evidence

    def stop(self) -> None:
        if self._process is None:
            return
        if self._process.poll() is None:
            with contextlib.suppress(ProcessLookupError, OSError):
                os.killpg(os.getpgid(self._process.pid), signal.SIGTERM)
        try:
            self._process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            with contextlib.suppress(ProcessLookupError, OSError):
                os.killpg(os.getpgid(self._process.pid), signal.SIGKILL)
            self._process.wait(timeout=10)
        self._process = None

    def close(self) -> None:
        self.stop()
        self.provider.stop()


def tool_events(events: list[dict]) -> list[dict]:
    return [
        event
        for event in events
        if event.get("type") == "tool_use"
        and isinstance(event.get("part"), dict)
    ]


def text_events(events: list[dict]) -> list[str]:
    return [
        str(event.get("part", {}).get("text", ""))
        for event in events
        if event.get("type") == "text"
    ]


def step_usage(events: list[dict]) -> dict:
    total = {"input": 0, "output": 0, "reasoning": 0}
    for event in events:
        if event.get("type") != "step_finish":
            continue
        tokens = event.get("part", {}).get("tokens") or {}
        for key in total:
            total[key] += int(tokens.get(key) or 0)
    return total
