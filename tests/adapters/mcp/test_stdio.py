"""Wire, admission and CLI integration tests for the local stdio adapter."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import threading
from contextlib import asynccontextmanager, suppress
from pathlib import Path

import anyio
import mcp_types as types
import pytest
from mcp.client import Client
from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters
from mcp.shared.message import ServerMessageMetadata, SessionMessage

from lean_weave.adapters.mcp import stdio
from lean_weave.errors import ProviderError
from lean_weave.integration import FeatureService, WorkspaceScope
from lean_weave.providers.mock import MockLLMProvider
from lean_weave.workflow.session import FeatureSession
from lean_weave.worktree import registry as worktree_registry

from tests.adapters.mcp._wire_probe import APP_CANARY, DESCENDANT_CANARY
from tests.integration.support import (
    git,
    make_config,
    make_parser,
    make_repo,
    plan_response,
)

REPO_ROOT = Path(__file__).parents[3]
CHILD = Path(__file__).with_name("_stdio_child.py")
PROBE = Path(__file__).with_name("_wire_probe.py")
AIR_EXAMPLE = REPO_ROOT / "docs" / "examples" / "jetbrains-air-mcp.json"
AIR_ENTRY = {
    "mcpServers": {
        "lean_weave": {
            "command": "/absolute/path/to/bin/wl",
            "args": [
                "mcp",
                "serve",
                "--workspace",
                "/absolute/path/to/source-checkout",
            ],
        }
    }
}
ALL = frozenset(
    {"read", "start_auto", "start_review", "resume", "approve", "cancel"}
)
KEY = "k" * 16


def _run(coro):
    return anyio.run(lambda: coro)


def _transport_code(action) -> str:
    with pytest.raises(stdio.TransportClosed) as failure:
        action()
    return failure.value.code


# ---------------------------------------------------------------------------
# Descriptor admission
# ---------------------------------------------------------------------------


def test_local_wire_admits_fifos_and_rejects_reversed_access(tmp_path: Path):
    read_fd, write_fd = os.pipe()
    fifo_path = tmp_path / "wire.fifo"
    os.mkfifo(fifo_path)
    fifo_fd = os.open(fifo_path, os.O_RDWR | os.O_NONBLOCK)
    try:
        assert stdio._require_local_wire(read_fd, writable=False) == "fifo"
        assert stdio._require_local_wire(write_fd, writable=True) == "fifo"
        assert stdio._require_local_wire(fifo_fd, writable=False) == "fifo"
        assert stdio._require_local_wire(fifo_fd, writable=True) == "fifo"
        assert (
            _transport_code(
                lambda: stdio._require_local_wire(read_fd, writable=True)
            )
            == "wire_required"
        )
        assert (
            _transport_code(
                lambda: stdio._require_local_wire(write_fd, writable=False)
            )
            == "wire_required"
        )
    finally:
        os.close(read_fd)
        os.close(write_fd)
        os.close(fifo_fd)


def test_local_wire_rejects_regular_and_character_descriptors(tmp_path: Path):
    regular_fd = os.open(tmp_path / "regular.bin", os.O_RDWR | os.O_CREAT)
    devnull_fd = os.open(os.devnull, os.O_RDWR)
    try:
        assert (
            _transport_code(
                lambda: stdio._require_local_wire(regular_fd, writable=False)
            )
            == "wire_required"
        )
        assert (
            _transport_code(
                lambda: stdio._require_local_wire(devnull_fd, writable=True)
            )
            == "wire_required"
        )
        assert (
            _transport_code(
                lambda: stdio._require_local_wire(9999, writable=False)
            )
            == "wire_unavailable"
        )
    finally:
        os.close(regular_fd)
        os.close(devnull_fd)


def test_local_wire_admits_only_connected_unix_streams(tmp_path: Path):
    first, second = socket.socketpair()
    datagram = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
    unconnected = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    internet = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    listener.bind(str(tmp_path / "listen.sock"))
    listener.listen(1)
    try:
        assert stdio._require_local_wire(first.fileno(), writable=False) == "socket"
        assert stdio._require_local_wire(first.fileno(), writable=True) == "socket"
        for rejected in (datagram, unconnected, internet, listener):
            assert (
                _transport_code(
                    lambda rejected=rejected: stdio._require_local_wire(
                        rejected.fileno(), writable=False
                    )
                )
                == "wire_required"
            )
    finally:
        for sock in (first, second, datagram, unconnected, internet, listener):
            sock.close()


# ---------------------------------------------------------------------------
# Transport primitives
# ---------------------------------------------------------------------------


def test_bounded_reader_chunked_frame_and_rejections():
    async def scenario():
        read_fd, write_fd = os.pipe()
        os.set_blocking(read_fd, False)
        try:
            os.write(write_fd, b'{"jsonrpc":"2.0","id":1,')
            os.write(write_fd, b'"method":"ping"}')
            os.write(write_fd, b"\n")
            os.close(write_fd)
            reader = stdio.BoundedPipeReader(read_fd)
            frames = [frame async for frame in reader]
            assert frames == ['{"jsonrpc":"2.0","id":1,"method":"ping"}']
        finally:
            with suppress(OSError):
                os.close(read_fd)
            with suppress(OSError):
                os.close(write_fd)

    anyio.run(scenario)

    for payload, code in (
        (b"\xff\n", "invalid_utf8"),
        (b"{not json}\n", "invalid_frame"),
        (b"\n", "invalid_frame"),
        (b'{"jsonrpc":"2.0","id":1,"method":"ping"}', "unterminated_frame"),
    ):
        async def rejected(payload=payload, code=code):
            read_fd, write_fd = os.pipe()
            os.set_blocking(read_fd, False)
            os.write(write_fd, payload)
            os.close(write_fd)
            try:
                reader = stdio.BoundedPipeReader(read_fd)
                with pytest.raises(stdio.TransportClosed) as failure:
                    async for _ in reader:
                        pass
                assert failure.value.code == code
            finally:
                with suppress(OSError):
                    os.close(read_fd)

        anyio.run(rejected)


def test_bounded_reader_rejects_oversize_frame():
    async def scenario():
        read_fd, write_fd = os.pipe()
        os.set_blocking(read_fd, False)

        def writer():
            try:
                with os.fdopen(write_fd, "wb", closefd=False) as stream:
                    with suppress(OSError):
                        for _ in range((stdio.MAX_FRAME_BYTES // 4096) + 2):
                            stream.write(b"x" * 4096)
            finally:
                with suppress(OSError):
                    os.close(write_fd)

        thread = threading.Thread(target=writer)
        thread.start()
        try:
            reader = stdio.BoundedPipeReader(read_fd)
            with pytest.raises(stdio.TransportClosed) as failure:
                async for _ in reader:
                    pass
            assert failure.value.code == "frame_too_large"
        finally:
            with suppress(OSError):
                os.close(read_fd)
            thread.join(timeout=10)

    anyio.run(scenario)


def test_bounded_writer_partial_writes_and_deadline(monkeypatch):
    async def partial():
        read_fd, write_fd = os.pipe()
        os.set_blocking(write_fd, False)
        received = bytearray()

        def reader():
            try:
                while True:
                    chunk = os.read(read_fd, 65536)
                    if not chunk:
                        return
                    received.extend(chunk)
            finally:
                with suppress(OSError):
                    os.close(read_fd)

        thread = threading.Thread(target=reader)
        thread.start()
        try:
            state = stdio.TransportState()
            writer = stdio.BoundedPipeWriter(write_fd, state)
            payload = "x" * 200_000
            await writer.write(payload)
            os.close(write_fd)
        finally:
            thread.join(timeout=10)
            with suppress(OSError):
                os.close(write_fd)
        assert bytes(received) == b"x" * 200_000

    anyio.run(partial)

    monkeypatch.setattr(stdio, "WRITE_DEADLINE_SECONDS", 0.05)

    async def deadline():
        read_fd, write_fd = os.pipe()
        os.set_blocking(write_fd, False)
        try:
            while True:
                try:
                    os.write(write_fd, b"x" * 4096)
                except BlockingIOError:
                    break
            writer = stdio.BoundedPipeWriter(write_fd, stdio.TransportState())
            with pytest.raises(stdio.TransportClosed) as failure:
                await writer.write("blocked")
            assert failure.value.code == "write_timeout"
        finally:
            with suppress(OSError):
                os.close(read_fd)
            with suppress(OSError):
                os.close(write_fd)

    anyio.run(deadline)


def _request(request_id):
    return SessionMessage(
        types.JSONRPCRequest(jsonrpc="2.0", id=request_id, method="ping")
    )


def _cancel_notification(request_id):
    return SessionMessage(
        types.JSONRPCNotification(
            jsonrpc="2.0",
            method="notifications/cancelled",
            params={"requestId": request_id},
        )
    )


class _FakeInner:
    def __init__(self, items):
        self.items = list(items)
        self.closed = False

    async def receive(self):
        if not self.items:
            raise anyio.EndOfStream
        return self.items.pop(0)

    async def aclose(self):
        self.closed = True


def test_request_stream_bounds_duplicates_and_cancellation():
    async def scenario():
        state = stdio.TransportState()
        inner = _FakeInner([_request(index) for index in range(16)])
        stream = stdio.BoundedRequestStream(inner, state)

        seen = []
        for _ in range(16):
            item = await stream.receive()
            assert isinstance(item, SessionMessage)
            assert isinstance(item.metadata, ServerMessageMetadata)
            seen.append(item.message.id)
        assert seen == list(range(16))

        inner.items.append(_request(16))
        with pytest.raises(stdio.TransportClosed) as overflow:
            await stream.receive()
        assert overflow.value.code == "request_limit"

        state = stdio.TransportState()
        inner = _FakeInner([_request(7), _request("7")])
        stream = stdio.BoundedRequestStream(inner, state)
        first = await stream.receive()
        assert first.message.id == 7
        with pytest.raises(stdio.TransportClosed) as duplicate:
            await stream.receive()
        assert duplicate.value.code == "request_limit"

        state = stdio.TransportState()
        inner = _FakeInner(
            [
                _request(1),
                _cancel_notification(1),
                _cancel_notification(1),
                SessionMessage(
                    types.JSONRPCNotification(
                        jsonrpc="2.0", method="notifications/initialized"
                    )
                ),
                SessionMessage(
                    types.JSONRPCResponse(jsonrpc="2.0", id=99, result={})
                ),
                _request(2),
            ]
        )
        stream = stdio.BoundedRequestStream(inner, state)
        first = await stream.receive()
        cancellation = await stream.receive()
        assert cancellation.message.method == "notifications/cancelled"
        second = await stream.receive()
        assert second.message.id == 2

        state = stdio.TransportState()
        inner = _FakeInner([_request(1), _request(1)])
        stream = stdio.BoundedRequestStream(inner, state)
        item = await stream.receive()
        assert isinstance(item.metadata, ServerMessageMetadata), repr(item.metadata)
        assert item.metadata.on_request_unanswered is not None, repr(item.metadata)
        await item.metadata.on_request_unanswered()
        assert (await stream.receive()).message.id == 1

        for bad in ("x" * 129, 2**53, -(2**53)):
            inner = _FakeInner([_request(bad)])
            stream = stdio.BoundedRequestStream(inner, stdio.TransportState())
            with pytest.raises(stdio.TransportClosed) as invalid:
                await stream.receive()
            assert invalid.value.code == "invalid_request_id"

    anyio.run(scenario)


class _CollectingWriter:
    def __init__(self):
        self.items = []

    async def send(self, item, /):
        self.items.append(item)

    async def aclose(self):
        return None


class _ReleaseRecorder:
    def __init__(self):
        self.released = []

    def release(self, key):
        self.released.append(key)


def test_write_stream_sanitizes_errors_and_releases():
    async def scenario():
        inner = _CollectingWriter()
        requests = _ReleaseRecorder()
        writer = stdio.SanitizingWriteStream(inner, requests)
        await writer.send(
            SessionMessage(
                types.JSONRPCError(
                    jsonrpc="2.0",
                    id=1,
                    error=types.ErrorData(
                        code=types.INTERNAL_ERROR,
                        message="SECRET_DETAIL",
                        data={"leak": True},
                    ),
                )
            )
        )
        sanitized = inner.items[-1].message
        assert sanitized.id == 1
        assert sanitized.error.message == "Internal error"
        assert sanitized.error.data is None
        assert requests.released == [1]

        await writer.send(
            SessionMessage(
                types.JSONRPCError(
                    jsonrpc="2.0",
                    id=2,
                    error=types.ErrorData(
                        code=types.UNSUPPORTED_PROTOCOL_VERSION,
                        message="Unsupported protocol version",
                        data={
                            "supported": ["2026-07-28"],
                            "requested": "1999-01-01",
                        },
                    ),
                )
            )
        )
        supported = inner.items[-1].message
        assert supported.error.data == {"supported": ["2026-07-28"]}
        assert requests.released[-1] == 2

        success = SessionMessage(
            types.JSONRPCResponse(jsonrpc="2.0", id=3, result={"ok": True})
        )
        await writer.send(success)
        assert inner.items[-1] is success
        assert requests.released[-1] == 3

    anyio.run(scenario)


# ---------------------------------------------------------------------------
# Real CLI and injected-service subprocesses
# ---------------------------------------------------------------------------


def _config(tmp_path: Path) -> Path:
    return make_config(tmp_path, make_parser(tmp_path))


def _review_feature(repo: Path, config: Path) -> str:
    service = FeatureService(
        WorkspaceScope(repo, ALL, config), llm_provider=MockLLMProvider([plan_response()])
    )
    result = service.start(
        {"description": "edit a", "mode": "review", "idempotency_key": KEY}
    )
    return result.feature.feature_id


def _interrupted_feature(repo: Path, config: Path) -> str:
    service = FeatureService(
        WorkspaceScope(repo, ALL, config),
        llm_provider=MockLLMProvider([plan_response(), ProviderError("boom")]),
    )
    result = service.start(
        {"description": "edit a", "mode": "auto", "idempotency_key": KEY}
    )
    assert result.feature.status == "interrupted"
    return result.feature.feature_id


def _cli_params(repo: Path, *extra: str) -> StdioServerParameters:
    env = {
        "DEEPSEEK_API_KEY": "",
    }
    if os.environ.get("PYTHONPATH"):
        env["PYTHONPATH"] = os.environ["PYTHONPATH"]
    return StdioServerParameters(
        command=sys.executable,
        args=[
            "-c",
            "from lean_weave.cli import main; main()",
            "mcp",
            "serve",
            "--workspace",
            str(repo),
            *extra,
        ],
        env=env,
        cwd=str(repo.parent),
    )


def _air_params(repo: Path, *, cwd: Path) -> StdioServerParameters:
    """Load the published Air example and substitute only its placeholders."""

    example = json.loads(AIR_EXAMPLE.read_text(encoding="utf-8"))
    assert example == AIR_ENTRY
    entry = example["mcpServers"]["lean_weave"]
    assert set(entry) == {"command", "args"}
    assert entry["args"][:3] == ["mcp", "serve", "--workspace"]
    assert entry["args"][3] == "/absolute/path/to/source-checkout"
    wl = Path(sys.executable).with_name("wl").resolve(strict=True)
    assert os.access(wl, os.X_OK)
    return StdioServerParameters(
        command=str(wl),
        args=[*entry["args"][:3], str(repo)],
        env=_cli_params(repo).env,
        cwd=str(cwd),
    )


@asynccontextmanager
async def _socket_streams(read_socket, write_socket):
    read_writer, read_stream = anyio.create_memory_object_stream(0)
    write_stream, write_reader = anyio.create_memory_object_stream(0)

    async def reader():
        buffer = b""
        async with read_writer:
            while True:
                try:
                    chunk = read_socket.recv(65536)
                except BlockingIOError:
                    await anyio.wait_readable(read_socket)
                    continue
                except OSError:
                    return
                if not chunk:
                    return
                buffer += chunk
                while b"\n" in buffer:
                    line, _, buffer = buffer.partition(b"\n")
                    if not line.strip():
                        continue
                    try:
                        message = types.jsonrpc_message_adapter.validate_json(
                            line, by_name=False
                        )
                    except ValueError as exc:
                        await read_writer.send(exc)
                        continue
                    await read_writer.send(SessionMessage(message))

    async def writer():
        async with write_reader:
            async for item in write_reader:
                data = (
                    item.message.model_dump_json(by_alias=True, exclude_unset=True)
                    + "\n"
                ).encode("utf-8")
                while data:
                    try:
                        written = write_socket.send(data)
                    except BlockingIOError:
                        await anyio.wait_writable(write_socket)
                        continue
                    except OSError:
                        return
                    data = data[written:]

    async with anyio.create_task_group() as tg:
        tg.start_soon(reader)
        tg.start_soon(writer)
        try:
            yield read_stream, write_stream
        finally:
            await read_stream.aclose()
            await write_stream.aclose()
            tg.cancel_scope.cancel()


def _spawn_cli_on_sockets(
    params: StdioServerParameters, in_socket, out_socket
) -> subprocess.Popen:
    env = os.environ.copy()
    env.update(params.env or {})
    return subprocess.Popen(
        [params.command, *params.args],
        stdin=in_socket,
        stdout=out_socket,
        stderr=subprocess.PIPE,
        env=env,
        cwd=params.cwd,
        start_new_session=True,
    )


def _probe_env(**extra: str) -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join(
        value
        for value in (
            str(REPO_ROOT),
            str(REPO_ROOT / "src"),
            os.environ.get("PYTHONPATH", ""),
        )
        if value
    )
    env.update(extra)
    return env


def _run_probe(mode: str, in_fd: int, out_fd: int) -> tuple[dict, bytes]:
    result_read, result_write = os.pipe()
    env = _probe_env(
        LW_PROBE_MODE=mode,
        LW_PROBE_IN_FD=str(in_fd),
        LW_PROBE_OUT_FD=str(out_fd),
        LW_PROBE_RESULT_FD=str(result_write),
    )
    process = subprocess.Popen(
        [sys.executable, str(PROBE)],
        env=env,
        pass_fds=(in_fd, out_fd, result_write),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    os.close(result_write)
    try:
        _, stderr = process.communicate(timeout=30)
        chunks = []
        while True:
            chunk = os.read(result_read, 65536)
            if not chunk:
                break
            chunks.append(chunk)
    finally:
        os.close(result_read)
        if process.poll() is None:
            process.kill()
            process.wait()
    assert process.returncode == 0, (process.returncode, stderr)
    return json.loads(b"".join(chunks)), stderr


@asynccontextmanager
async def _socket_child(params: StdioServerParameters):
    child_in, parent_in = socket.socketpair()
    child_out, parent_out = socket.socketpair()
    child_in.setblocking(False)
    child_out.setblocking(False)
    process = _spawn_cli_on_sockets(params, child_in, child_out)
    child_in.close()
    child_out.close()
    parent_in.setblocking(False)
    parent_out.setblocking(False)
    try:
        async with _socket_streams(parent_out, parent_in) as streams:
            yield streams, parent_in, parent_out, process
    finally:
        with suppress(OSError):
            parent_in.close()
        with suppress(OSError):
            parent_out.close()
        if process.poll() is None:
            process.terminate()
        with suppress(subprocess.TimeoutExpired):
            process.communicate(timeout=5)
        if process.poll() is None:
            process.kill()
            process.communicate()


def test_real_cli_accepts_connected_unix_stream_pair(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    feature_id = _review_feature(repo, config)
    params = _cli_params(repo)
    child_in, parent_in = socket.socketpair()
    child_out, parent_out = socket.socketpair()
    child_in.setblocking(False)
    child_out.setblocking(False)
    process = _spawn_cli_on_sockets(params, child_in, child_out)
    child_in.close()
    child_out.close()
    parent_in.setblocking(False)
    parent_out.setblocking(False)

    async def scenario():
        with anyio.fail_after(30):
            async with _socket_streams(parent_out, parent_in) as (
                read_stream,
                write_stream,
            ):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.discover()
                    assert session.protocol_version == "2026-07-28"
                    tools = await session.list_tools()
                    assert [tool.name for tool in tools.tools] == [
                        "status",
                        "result",
                        "diff",
                        "approval_status",
                    ]
                    status = await session.call_tool(
                        "status", {"feature_id": feature_id}
                    )
                    assert status.is_error is False
                    assert status.structured_content["reason"] == "review_pending"

    try:
        anyio.run(scenario)
    finally:
        parent_in.close()
        parent_out.close()
        if process.poll() is None:
            process.terminate()
        with suppress(subprocess.TimeoutExpired):
            process.communicate(timeout=5)
        if process.poll() is None:
            process.kill()
            process.communicate()


def test_socket_wire_diverts_stdout_and_private_descriptors():
    in_child, in_parent = socket.socketpair()
    out_child, out_parent = socket.socketpair()
    try:
        result, stderr = _run_probe(
            "socket", in_child.fileno(), out_child.fileno()
        )
        assert result["mode"] == "socket"
        assert result["private_fds"] == 2
        assert result["cloexec"] == [True, True]
        assert result["leaked"] == []
        assert stderr.count(APP_CANARY.encode("utf-8")) == 1
        assert stderr.count(DESCENDANT_CANARY.encode("utf-8")) == 1
        out_parent.setblocking(False)
        with suppress(BlockingIOError):
            assert out_parent.recv(65536) == b""
    finally:
        for sock in (in_child, in_parent, out_child, out_parent):
            sock.close()


def test_duplicate_socket_endpoints_are_rejected():
    child, parent = socket.socketpair()
    try:
        result, _ = _run_probe("duplicate", child.fileno(), child.fileno())
        assert result["mode"] == "duplicate"
        assert result["code"] == "wire_required"
    finally:
        child.close()
        parent.close()


def test_mixed_fifo_and_socket_wire_is_rejected():
    read_fd, write_fd = os.pipe()
    child, parent = socket.socketpair()
    try:
        result, _ = _run_probe("mixed", read_fd, child.fileno())
        assert result["mode"] == "mixed"
        assert result["code"] == "wire_required"
    finally:
        os.close(read_fd)
        os.close(write_fd)
        child.close()
        parent.close()


@pytest.mark.parametrize(
    ("mode", "code"),
    [
        ("second_duplicate", "wire_unavailable"),
        ("blocking", "wire_unavailable"),
        ("stdout", "diversion_failed"),
    ],
)
def test_setup_failures_restore_the_original_wire(mode: str, code: str):
    in_child, in_parent = socket.socketpair()
    out_child, out_parent = socket.socketpair()
    try:
        result, _ = _run_probe(mode, in_child.fileno(), out_child.fileno())
    finally:
        in_child.close()
        out_child.close()
        in_parent.close()
        out_parent.close()
    assert result["code"] == code
    assert result["after"]["ids"] == result["before"]["ids"]
    assert result["after"]["flags"] == result["before"]["flags"]
    assert result["after"]["open_count"] == result["before"]["open_count"]


def test_cli_discovers_and_calls_status_against_real_fixture(tmp_path: Path):
    repo = make_repo(tmp_path, name="source checkout")
    config = _config(tmp_path)
    feature_id = _review_feature(repo, config)
    direct = FeatureService(WorkspaceScope(repo, frozenset({"read"})))

    async def scenario():
        params = _air_params(repo, cwd=tmp_path)
        assert params.cwd == str(tmp_path)
        async with Client(params) as client:
            tools = await client.list_tools()
            assert [tool.name for tool in tools.tools] == [
                "status",
                "result",
                "diff",
                "approval_status",
            ]
            assert client.protocol_version == "2026-07-28"
            assert getattr(client.session, "_discover_result", None) is not None
            assert getattr(client.session, "_initialize_result", None) is None

            status = await client.call_tool("status", {"feature_id": feature_id})
            assert status.is_error is False
            assert status.content == []
            assert status.structured_content == direct.status(
                {"feature_id": feature_id}
            ).model_dump(mode="json")
            assert status.structured_content["reason"] == "review_pending"

            result = await client.call_tool(
                "result", {"feature_id": feature_id, "limit": 1}
            )
            assert result.is_error is False
            assert result.content == []
            assert result.structured_content == direct.result(
                {"feature_id": feature_id, "limit": 1}
            ).model_dump(mode="json")

            forbidden = await client.call_tool(
                "start", {"description": "x", "mode": "review"}
            )
            assert forbidden.is_error is True
            assert forbidden.structured_content["code"] == "forbidden"

            missing = await client.call_tool("status", {"feature_id": "abc123"})
            assert missing.is_error is True
            assert missing.structured_content["code"] == "not_found"
            leaked = json.dumps(missing.structured_content)
            assert str(repo) not in leaked
            for marker in ("token", "challenge", "nonce"):
                assert marker not in leaked

            unexpected = await client.call_tool(
                "status", {"feature_id": feature_id, "workspace": str(repo)}
            )
            assert unexpected.is_error is True
            assert unexpected.structured_content["code"] == "invalid_request"

        sibling = tmp_path / "sibling"
        git(repo, "worktree", "add", "-q", "-b", "sibling", str(sibling))

        async with Client(_air_params(sibling, cwd=tmp_path)) as client:
            tools = await client.list_tools()
            assert [tool.name for tool in tools.tools] == [
                "status",
                "result",
                "diff",
                "approval_status",
            ]
            foreign = await client.call_tool("status", {"feature_id": feature_id})
            assert foreign.is_error is True
            assert foreign.structured_content["code"] == "not_found"

        async with Client(_air_params(repo, cwd=sibling)) as client:
            still_bound = await client.call_tool(
                "status", {"feature_id": feature_id}
            )
            assert still_bound.is_error is False
            assert still_bound.structured_content["reason"] == "review_pending"

        unchanged = direct.status({"feature_id": feature_id})
        assert unchanged.status == status.structured_content["status"]
        assert unchanged.reason == "review_pending"

    anyio.run(scenario)


def _child_env(
    repo: Path,
    config: Path,
    grants: frozenset[str],
    *,
    mode: str,
    print_stdout: bool = False,
):
    entered = repo.parent / "entered.fifo"
    release = repo.parent / "release.fifo"
    with suppress(FileExistsError):
        os.mkfifo(entered)
    with suppress(FileExistsError):
        os.mkfifo(release)
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join(
        value
        for value in (
            str(REPO_ROOT),
            str(REPO_ROOT / "src"),
            os.environ.get("PYTHONPATH", ""),
        )
        if value
    )
    env.update(
        {
            "LW_TEST_WORKSPACE": str(repo),
            "LW_TEST_CONFIG": str(config),
            "LW_TEST_GRANTS": ",".join(sorted(grants)),
            "LW_TEST_ENTERED": str(entered),
            "LW_TEST_RELEASE": str(release),
            "LW_TEST_MODE": mode,
            "LW_TEST_PRINT": "1" if print_stdout else "0",
            "LW_TEST_SENDS": str(repo.parent / "sends.log"),
            "DEEPSEEK_API_KEY": "",
        }
    )
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(CHILD)],
        env=env,
        cwd=str(repo.parent),
    )
    return params, entered, release


def _read_fifo(path: Path) -> bytes:
    with open(path, "rb") as barrier:
        return barrier.read()


def _write_fifo(path: Path) -> None:
    with suppress(OSError):
        fd = os.open(path, os.O_WRONLY | os.O_NONBLOCK)
        try:
            os.write(fd, b"1")
        finally:
            os.close(fd)


async def _wait_entered(path: Path, event: anyio.Event) -> None:
    await anyio.to_thread.run_sync(_read_fifo, path)
    event.set()


def _assert_marker(repo: Path, feature_id: str) -> None:
    assert worktree_registry.read_cancel_marker(repo / ".git", feature_id) is not None


def _route_ids(repo: Path) -> tuple[str, ...]:
    return worktree_registry.list_routing_ids(repo / ".git")


def _sends(repo: Path) -> int:
    path = repo.parent / "sends.log"
    if not path.exists():
        return 0
    return path.read_text(encoding="utf-8").count("send")


def _checkpoint_path(repo: Path, feature_id: str) -> Path:
    record = FeatureSession(source_cwd=repo)._manager.lookup(feature_id)
    return (
        Path(record.worktree_root)
        / record.state_dir
        / "workflow"
        / f"{feature_id}.json"
    )


def _managed_worktrees(repo: Path) -> list[str]:
    common = repo / ".git"
    parent = worktree_registry.worktree_parent(repo.resolve(), common)
    if not parent.exists():
        return []
    return sorted(item.name for item in parent.iterdir() if item.is_dir())


def _worktree_porcelain(repo: Path) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), "worktree", "list", "--porcelain"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def _raw_send(connection: socket.socket, payload: dict) -> bool:
    data = (json.dumps(payload) + "\n").encode("utf-8")
    try:
        connection.settimeout(1)
        connection.sendall(data)
    except OSError:
        return False
    finally:
        with suppress(OSError):
            connection.settimeout(0)
    return True


def test_busy_status_cancel_matrix_and_same_key_replay(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    grants = frozenset({"read", "start_review", "resume", "cancel"})
    params, entered, release = _child_env(repo, config, grants, mode="start")

    async def scenario():
        async with Client(params) as client:
            entered_event = anyio.Event()
            start_done = anyio.Event()
            started: dict[str, object] = {}

            async def call_start():
                started["value"] = await client.call_tool(
                    "start",
                    {
                        "description": "edit a",
                        "mode": "review",
                        "idempotency_key": KEY,
                    },
                )
                start_done.set()

            async with anyio.create_task_group() as tg:
                tg.start_soon(_wait_entered, entered, entered_event)
                tg.start_soon(call_start)
                with anyio.fail_after(5):
                    await entered_event.wait()
                    common = repo / ".git"
                    ids = worktree_registry.list_routing_ids(common)
                    assert len(ids) == 1
                    feature_id = ids[0]

                    busy = await client.call_tool(
                        "start",
                        {
                            "description": "other",
                            "mode": "review",
                            "idempotency_key": "j" * 16,
                        },
                    )
                    assert busy.is_error is True
                    assert busy.structured_content["code"] == "busy"
                    assert busy.structured_content["retryable"] is True

                    status = await client.call_tool(
                        "status", {"feature_id": feature_id}
                    )
                    assert status.is_error is False
                    assert status.structured_content["status"] in {
                        "in_progress",
                        "interrupted",
                    }

                    cancel = await client.call_tool(
                        "cancel", {"feature_id": feature_id}
                    )
                    assert cancel.is_error is False
                    assert cancel.structured_content["cancel_requested"] is True
                    _assert_marker(repo, feature_id)
                await anyio.to_thread.run_sync(_write_fifo, release)
                with anyio.fail_after(5):
                    await start_done.wait()
            finished = started["value"]
            assert finished.is_error is False
            assert finished.structured_content["feature"]["status"] in {
                "interrupted",
                "cancelled",
            }
            assert worktree_registry.read_cancel_marker(
                repo / ".git", feature_id
            ) is not None
            snapshot = await client.call_tool(
                "approval_status", {"feature_id": feature_id}
            )
            assert snapshot.structured_content["cancel_requested"] is True

            cancelled = await client.call_tool(
                "resume", {"feature_id": feature_id}
            )
            assert cancelled.is_error is False
            assert cancelled.structured_content["status"] == "cancelled"
            assert worktree_registry.read_cancel_marker(
                repo / ".git", feature_id
            ) is None

            replay = await client.call_tool(
                "start",
                {
                    "description": "edit a",
                    "mode": "review",
                    "idempotency_key": KEY,
                },
            )
            assert replay.is_error is False
            assert replay.structured_content["disposition"] == "duplicate"
            assert replay.structured_content["feature"]["status"] == "cancelled"

    try:
        anyio.run(scenario)
    finally:
        _write_fifo(release)


def test_protocol_cancellation_leaves_no_marker(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    grants = frozenset({"read", "start_review", "resume", "cancel"})
    params, entered, release = _child_env(repo, config, grants, mode="start")

    async def scenario():
        async with Client(params) as client:
            entered_event = anyio.Event()
            async with anyio.create_task_group() as outer:
                outer.start_soon(_wait_entered, entered, entered_event)
                async with anyio.create_task_group() as inner:
                    inner.start_soon(
                        client.call_tool,
                        "start",
                        {
                            "description": "edit a",
                            "mode": "review",
                            "idempotency_key": KEY,
                        },
                    )
                    with anyio.fail_after(5):
                        await entered_event.wait()
                    feature_id = worktree_registry.list_routing_ids(
                        repo / ".git"
                    )[0]
                    assert (
                        worktree_registry.read_cancel_marker(
                            repo / ".git", feature_id
                        )
                        is None
                    )
                    inner.cancel_scope.cancel()
                await anyio.to_thread.run_sync(_write_fifo, release)
                with anyio.fail_after(5):
                    await client.call_tool("status", {"feature_id": feature_id})
                assert (
                    worktree_registry.read_cancel_marker(repo / ".git", feature_id)
                    is None
                )

    try:
        anyio.run(scenario)
    finally:
        _write_fifo(release)


def test_client_wait_expiry_keeps_the_original_call_alive(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    grants = frozenset({"read", "start_review"})
    params, entered, release = _child_env(repo, config, grants, mode="start")

    async def scenario():
        async with _socket_child(params) as (
            (read_stream, write_stream),
            _parent_in,
            _parent_out,
            process,
        ):
            async with ClientSession(read_stream, write_stream) as session:
                await session.discover()
                entered_event = anyio.Event()
                ready = anyio.Event()
                outcome: dict[str, object] = {}

                async def call_start():
                    try:
                        outcome["value"] = await session.call_tool(
                            "start",
                            {
                                "description": "edit a",
                                "mode": "review",
                                "idempotency_key": KEY,
                            },
                        )
                    finally:
                        ready.set()

                async with anyio.create_task_group() as tg:
                    tg.start_soon(_wait_entered, entered, entered_event)
                    tg.start_soon(call_start)
                    with anyio.fail_after(5):
                        await entered_event.wait()
                    feature_id = _route_ids(repo)[0]
                    with anyio.move_on_after(0.2):
                        await ready.wait()
                    assert ready.is_set() is False
                    assert _sends(repo) == 1
                    assert (
                        worktree_registry.read_cancel_marker(
                            repo / ".git", feature_id
                        )
                        is None
                    )
                    assert process.poll() is None
                    await anyio.to_thread.run_sync(_write_fifo, release)
                    with anyio.fail_after(5):
                        await ready.wait()
                finished = outcome["value"]
                assert finished.is_error is False
                assert finished.structured_content["feature"]["status"] == "interrupted"
                status = await session.call_tool(
                    "status", {"feature_id": feature_id}
                )
                assert status.is_error is False
                assert status.structured_content["reason"] == "review_pending"
                assert _route_ids(repo) == (feature_id,)
                assert _sends(repo) == 1

    try:
        anyio.run(scenario)
    finally:
        _write_fifo(release)


def test_input_eof_while_active_exits_cleanly_without_cancel(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    grants = frozenset({"read", "start_review"})
    params, entered, release = _child_env(repo, config, grants, mode="start")

    async def scenario():
        async with _socket_child(params) as (
            (read_stream, write_stream),
            parent_in,
            parent_out,
            process,
        ):
            async with ClientSession(read_stream, write_stream) as session:
                await session.discover()
                entered_event = anyio.Event()

                async def call_start():
                    with suppress(Exception):
                        await session.call_tool(
                            "start",
                            {
                                "description": "edit a",
                                "mode": "review",
                                "idempotency_key": KEY,
                            },
                        )

                async with anyio.create_task_group() as tg:
                    tg.start_soon(_wait_entered, entered, entered_event)
                    tg.start_soon(call_start)
                    with anyio.fail_after(5):
                        await entered_event.wait()
                    feature_id = _route_ids(repo)[0]
                    assert _sends(repo) == 1
                    parent_in.close()
                    await anyio.to_thread.run_sync(_write_fifo, release)
                    with anyio.fail_after(10):
                        while process.poll() is None:
                            await anyio.sleep(0.05)
                    tg.cancel_scope.cancel()
            assert process.returncode == 0
            assert parent_out.fileno() != -1
            assert _route_ids(repo) == (feature_id,)
            assert _sends(repo) == 1
            assert (
                worktree_registry.read_cancel_marker(repo / ".git", feature_id)
                is None
            )

    try:
        anyio.run(scenario)
    finally:
        _write_fifo(release)


def test_broken_output_does_not_admit_a_distinct_start(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    grants = frozenset({"read", "start_review"})
    params, entered, release = _child_env(repo, config, grants, mode="start")

    async def scenario():
        async with _socket_child(params) as (
            (read_stream, write_stream),
            parent_in,
            parent_out,
            process,
        ):
            async with ClientSession(read_stream, write_stream) as session:
                await session.discover()
                entered_event = anyio.Event()

                async def call_start():
                    with suppress(Exception):
                        await session.call_tool(
                            "start",
                            {
                                "description": "edit a",
                                "mode": "review",
                                "idempotency_key": KEY,
                            },
                        )

                async with anyio.create_task_group() as tg:
                    tg.start_soon(_wait_entered, entered, entered_event)
                    tg.start_soon(call_start)
                    with anyio.fail_after(5):
                        await entered_event.wait()
                    feature_id = _route_ids(repo)[0]
                    assert _sends(repo) == 1
                    parent_out.close()
                    assert _raw_send(
                        parent_in,
                        {"jsonrpc": "2.0", "id": 51, "method": "ping"},
                    )
                    await anyio.sleep(0.2)
                    _raw_send(
                        parent_in,
                        {
                            "jsonrpc": "2.0",
                            "id": 52,
                            "method": "tools/call",
                            "params": {
                                "name": "start",
                                "arguments": {
                                    "description": "other",
                                    "mode": "review",
                                    "idempotency_key": "j" * 16,
                                },
                            },
                        },
                    )
                    await anyio.to_thread.run_sync(_write_fifo, release)
                    with anyio.fail_after(10):
                        while process.poll() is None:
                            await anyio.sleep(0.05)
                    tg.cancel_scope.cancel()
            assert _route_ids(repo) == (feature_id,)
            assert _sends(repo) == 1
            assert (
                worktree_registry.read_cancel_marker(repo / ".git", feature_id)
                is None
            )

    try:
        anyio.run(scenario)
    finally:
        _write_fifo(release)


def test_hard_kill_and_keyed_reconnect_do_not_dispatch(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    grants = frozenset({"read", "start_review"})
    params, entered, release = _child_env(repo, config, grants, mode="start")
    feature_id = ""

    async def first_connection():
        nonlocal feature_id
        async with _socket_child(params) as (
            (read_stream, write_stream),
            _parent_in,
            _parent_out,
            process,
        ):
            async with ClientSession(read_stream, write_stream) as session:
                await session.discover()
                entered_event = anyio.Event()

                async def call_start():
                    with suppress(Exception):
                        await session.call_tool(
                            "start",
                            {
                                "description": "edit a",
                                "mode": "review",
                                "idempotency_key": KEY,
                            },
                        )

                async with anyio.create_task_group() as tg:
                    tg.start_soon(_wait_entered, entered, entered_event)
                    tg.start_soon(call_start)
                    with anyio.fail_after(5):
                        await entered_event.wait()
                    feature_id = _route_ids(repo)[0]
                    assert _sends(repo) == 1
                    process.kill()
                    process.wait()
                    tg.cancel_scope.cancel()

    try:
        anyio.run(first_connection)
    finally:
        _write_fifo(release)

    assert _route_ids(repo) == (feature_id,)
    assert _managed_worktrees(repo) == [feature_id]
    assert _sends(repo) == 1
    checkpoint = _checkpoint_path(repo, feature_id)
    assert checkpoint.exists()
    before = checkpoint.read_bytes()
    porcelain = _worktree_porcelain(repo)
    assert (
        str(FeatureSession(source_cwd=repo)._manager.lookup(feature_id).worktree_root)
        in porcelain
    )
    assert (
        worktree_registry.read_cancel_marker(repo / ".git", feature_id) is None
    )

    reconnect_params, _entered, _release = _child_env(
        repo, config, grants, mode="nosend"
    )

    async def reconnect():
        async with _socket_child(reconnect_params) as (
            (read_stream, write_stream),
            _parent_in,
            _parent_out,
            _process,
        ):
            async with ClientSession(read_stream, write_stream) as session:
                await session.discover()
                replay = await session.call_tool(
                    "start",
                    {
                        "description": "edit a",
                        "mode": "review",
                        "idempotency_key": KEY,
                    },
                )
                assert replay.is_error is False
                assert replay.structured_content["disposition"] == "duplicate"
                assert (
                    replay.structured_content["feature"]["feature_id"]
                    == feature_id
                )
                conflict = await session.call_tool(
                    "start",
                    {
                        "description": "edit b",
                        "mode": "review",
                        "idempotency_key": KEY,
                    },
                )
                assert conflict.is_error is True
                assert (
                    conflict.structured_content["code"]
                    == "idempotency_conflict"
                )

    anyio.run(reconnect)
    assert _route_ids(repo) == (feature_id,)
    assert _managed_worktrees(repo) == [feature_id]
    assert _sends(repo) == 1
    assert checkpoint.read_bytes() == before
    assert (
        worktree_registry.read_cancel_marker(repo / ".git", feature_id) is None
    )


def test_child_stdout_cannot_enter_the_wire(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    grants = frozenset({"read", "start_review"})
    params, entered, release = _child_env(
        repo, config, grants, mode="start", print_stdout=True
    )

    async def scenario():
        async with Client(params) as client:
            entered_event = anyio.Event()
            result: dict[str, object] = {}

            async def call_start():
                result["value"] = await client.call_tool(
                    "start",
                    {
                        "description": "edit a",
                        "mode": "review",
                        "idempotency_key": KEY,
                    },
                )

            async with anyio.create_task_group() as tg:
                tg.start_soon(_wait_entered, entered, entered_event)
                tg.start_soon(call_start)
                with anyio.fail_after(5):
                    await entered_event.wait()
                await anyio.to_thread.run_sync(_write_fifo, release)
            value = result["value"]
            assert value.is_error is False
            assert "CHILD_STDOUT_CANARY" not in json.dumps(value.structured_content)

    try:
        anyio.run(scenario)
    finally:
        _write_fifo(release)
