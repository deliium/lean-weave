"""Wire, admission and CLI integration tests for the local stdio adapter."""

from __future__ import annotations

import json
import os
import sys
import threading
from contextlib import suppress
from pathlib import Path

import anyio
import mcp_types as types
import pytest
from mcp.client import Client
from mcp.client.stdio import StdioServerParameters
from mcp.shared.message import ServerMessageMetadata, SessionMessage

from lean_weave.adapters.mcp import stdio
from lean_weave.errors import ProviderError
from lean_weave.integration import FeatureService, WorkspaceScope
from lean_weave.providers.mock import MockLLMProvider
from lean_weave.worktree import registry as worktree_registry

from tests.integration.support import (
    make_config,
    make_parser,
    make_repo,
    plan_response,
)

REPO_ROOT = Path(__file__).parents[3]
CHILD = Path(__file__).with_name("_stdio_child.py")
ALL = frozenset(
    {"read", "start_auto", "start_review", "resume", "approve", "cancel"}
)
KEY = "k" * 16


def _run(coro):
    return anyio.run(lambda: coro)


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


def test_cli_discovers_and_calls_status_against_real_fixture(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    feature_id = _review_feature(repo, config)

    async def scenario():
        params = _cli_params(repo)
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
            assert status.structured_content["reason"] == "review_pending"
            forbidden = await client.call_tool(
                "start", {"description": "x", "mode": "review"}
            )
            assert forbidden.is_error is True
            assert forbidden.structured_content["code"] == "forbidden"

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
    os.mkfifo(entered)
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
