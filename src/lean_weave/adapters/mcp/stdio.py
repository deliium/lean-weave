"""Bounded local stdio wire and pending-request accounting.

The transport owns the process wire: it duplicates stdin/stdout, diverts the
standard descriptors so stray application or child output cannot reach the
protocol channel, and serves the private descriptors with nonblocking bounded
reads and partial writes.

Everything here is Linux pipe/FIFO only. The MCP SDK still owns JSON-RPC
serialization, routing, and cancellation; this module bounds what reaches it.
"""

from __future__ import annotations

import contextlib
import fcntl
import os
import stat
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from functools import partial

import anyio
import mcp_types as types
from mcp.shared.dispatcher import coerce_request_id
from mcp.shared.jsonrpc_dispatcher import cancelled_request_id_from_params
from mcp.shared.message import ServerMessageMetadata, SessionMessage

MAX_FRAME_BYTES = 128 * 1024
READ_CHUNK = 4 * 1024
WRITE_DEADLINE_SECONDS = 5.0
MAX_STRING_ID_BYTES = 128
MAX_SAFE_INTEGER = 2**53 - 1
MAX_OUTSTANDING = 16

_FIXED_ERROR_MESSAGES = {
    types.PARSE_ERROR: "Parse error",
    types.INVALID_REQUEST: "Invalid request",
    types.METHOD_NOT_FOUND: "Method not found",
    types.INVALID_PARAMS: "Invalid params",
    types.INTERNAL_ERROR: "Internal error",
    types.UNSUPPORTED_PROTOCOL_VERSION: "Unsupported protocol version",
}


class TransportClosed(Exception):
    """Connection-local transport shutdown with a fixed diagnostic code."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


@dataclass
class TransportState:
    closed: bool = False

    def close(self) -> None:
        self.closed = True


def _dup_above_std(fd: int) -> int:
    duplicate = fcntl.fcntl(fd, fcntl.F_DUPFD_CLOEXEC, 3)
    if duplicate <= 2:
        os.close(duplicate)
        raise OSError("duplicate landed in the standard descriptor range")
    return duplicate


def _require_pipe(fd: int) -> None:
    try:
        mode = os.fstat(fd).st_mode
    except OSError as exc:
        raise TransportClosed("wire_unavailable") from exc
    if not stat.S_ISFIFO(mode):
        raise TransportClosed("wire_required")


class BoundedPipeReader:
    """Nonblocking, bounded frame reader used as the SDK stdin stream."""

    def __init__(self, fd: int) -> None:
        self._fd = fd
        self._buffer = b""
        self._eof = False

    def __aiter__(self) -> AsyncIterator[str]:
        return self._iterate()

    async def _iterate(self) -> AsyncIterator[str]:
        while True:
            frame = await self._read_frame()
            if frame is None:
                return
            yield frame

    async def _read_frame(self) -> str | None:
        while b"\n" not in self._buffer:
            if len(self._buffer) > MAX_FRAME_BYTES:
                raise TransportClosed("frame_too_large")
            if self._eof:
                if self._buffer:
                    raise TransportClosed("unterminated_frame")
                return None
            await anyio.wait_readable(self._fd)
            try:
                chunk = os.read(self._fd, READ_CHUNK)
            except BlockingIOError:
                continue
            except OSError as exc:
                raise TransportClosed("read_failed") from exc
            if not chunk:
                self._eof = True
                continue
            self._buffer += chunk
        frame, _, rest = self._buffer.partition(b"\n")
        if len(frame) > MAX_FRAME_BYTES:
            raise TransportClosed("frame_too_large")
        self._buffer = rest
        try:
            text = frame.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise TransportClosed("invalid_utf8") from exc
        if not text.strip():
            raise TransportClosed("invalid_frame")
        try:
            types.jsonrpc_message_adapter.validate_json(text, by_name=False)
        except Exception as exc:  # noqa: BLE001 - fixed transport diagnostic
            raise TransportClosed("invalid_frame") from exc
        return text

    async def aclose(self) -> None:
        return None


class BoundedPipeWriter:
    """Nonblocking partial-write stream with one total deadline per frame."""

    def __init__(self, fd: int, state: TransportState) -> None:
        self._fd = fd
        self._state = state

    async def write(self, text: str) -> None:
        if self._state.closed:
            raise TransportClosed("admissions_closed")
        data = memoryview(text.encode("utf-8"))
        with anyio.move_on_after(WRITE_DEADLINE_SECONDS) as scope:
            while data:
                try:
                    written = os.write(self._fd, data)
                except BlockingIOError:
                    await anyio.wait_writable(self._fd)
                    continue
                except (BrokenPipeError, OSError) as exc:
                    self._state.close()
                    raise TransportClosed("write_failed") from exc
                if written <= 0:
                    self._state.close()
                    raise TransportClosed("write_failed")
                data = data[written:]
                if data:
                    await anyio.wait_writable(self._fd)
        if scope.cancelled_caught:
            self._state.close()
            raise TransportClosed("write_timeout")

    async def flush(self) -> None:
        return None

    async def aclose(self) -> None:
        return None


@asynccontextmanager
async def open_transport() -> AsyncIterator[
    tuple[BoundedPipeReader, BoundedPipeWriter, TransportState]
]:
    """Claim the process wire and serve it from private nonblocking descriptors."""

    if sys.platform != "linux":
        raise TransportClosed("unsupported_platform")
    _require_pipe(0)
    _require_pipe(1)
    try:
        flags_in = fcntl.fcntl(0, fcntl.F_GETFL)
        flags_out = fcntl.fcntl(1, fcntl.F_GETFL)
    except OSError as exc:
        raise TransportClosed("wire_unavailable") from exc
    try:
        private_in = _dup_above_std(0)
        private_out = _dup_above_std(1)
    except OSError as exc:
        raise TransportClosed("wire_unavailable") from exc
    try:
        os.set_blocking(private_in, False)
        os.set_blocking(private_out, False)
        try:
            devnull = os.open(os.devnull, os.O_RDONLY)
            try:
                os.dup2(devnull, 0)
            finally:
                os.close(devnull)
            os.dup2(2, 1)
        except OSError as exc:
            raise TransportClosed("diversion_failed") from exc
        state = TransportState()
        try:
            yield (
                BoundedPipeReader(private_in),
                BoundedPipeWriter(private_out, state),
                state,
            )
        finally:
            state.close()
    finally:
        with contextlib.suppress(OSError):
            os.dup2(private_in, 0)
        with contextlib.suppress(OSError):
            os.dup2(private_out, 1)
        with contextlib.suppress(OSError):
            fcntl.fcntl(0, fcntl.F_SETFL, flags_in)
        with contextlib.suppress(OSError):
            fcntl.fcntl(1, fcntl.F_SETFL, flags_out)
        with contextlib.suppress(OSError):
            os.close(private_in)
        with contextlib.suppress(OSError):
            os.close(private_out)


def _valid_request_id(value: object) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, str):
        try:
            return len(value.encode("utf-8")) <= MAX_STRING_ID_BYTES
        except UnicodeEncodeError:
            return False
    if isinstance(value, int):
        return abs(value) <= MAX_SAFE_INTEGER
    return False


class BoundedRequestStream:
    """SDK receive stream with a bounded outstanding-request table."""

    def __init__(self, inner: object, state: TransportState) -> None:
        self._inner = inner
        self._state = state
        self._outstanding: dict[object, None] = {}
        self._cancelled: set[object] = set()

    @property
    def last_context(self):
        return getattr(self._inner, "last_context", None)

    async def receive(self) -> SessionMessage | Exception:
        while True:
            if self._state.closed:
                raise TransportClosed("admissions_closed")
            try:
                item = await self._inner.receive()  # type: ignore[attr-defined]
            except anyio.EndOfStream:
                raise
            if isinstance(item, Exception):
                raise TransportClosed("invalid_input")
            message = item.message
            if isinstance(message, types.JSONRPCRequest):
                if not _valid_request_id(message.id):
                    raise TransportClosed("invalid_request_id")
                key = coerce_request_id(message.id)
                if key in self._outstanding or len(self._outstanding) >= MAX_OUTSTANDING:
                    raise TransportClosed("request_limit")
                self._outstanding[key] = None
                metadata = ServerMessageMetadata(
                    on_request_unanswered=partial(self._release_unanswered, key)
                )
                return SessionMessage(message, metadata=metadata)
            if isinstance(message, types.JSONRPCNotification):
                if message.method != "notifications/cancelled":
                    continue
                request_id = cancelled_request_id_from_params(message.params)
                if request_id is None:
                    continue
                key = coerce_request_id(request_id)
                if key in self._outstanding and key not in self._cancelled:
                    self._cancelled.add(key)
                    return item
                continue
            # Unsolicited responses are not valid here: this server sends none.
            continue

    def release(self, key: object) -> None:
        self._outstanding.pop(key, None)
        self._cancelled.discard(key)

    async def _release_unanswered(self, key: object) -> None:
        self.release(key)

    def __aiter__(self) -> "BoundedRequestStream":
        return self

    async def __anext__(self) -> SessionMessage | Exception:
        try:
            return await self.receive()
        except anyio.EndOfStream:
            raise StopAsyncIteration from None

    async def aclose(self) -> None:
        await self._inner.aclose()  # type: ignore[attr-defined]

    async def __aenter__(self) -> "BoundedRequestStream":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> bool:
        await self.aclose()
        return False


def _sanitize_error(message: types.JSONRPCError) -> types.JSONRPCError:
    code = message.error.code
    data = None
    if code == types.UNSUPPORTED_PROTOCOL_VERSION:
        raw = message.error.data
        if isinstance(raw, dict):
            supported = raw.get("supported")
            if isinstance(supported, list) and all(
                isinstance(item, str) for item in supported
            ):
                data = {"supported": list(supported)}
    return types.JSONRPCError(
        jsonrpc="2.0",
        id=message.id,
        error=types.ErrorData(
            code=code,
            message=_FIXED_ERROR_MESSAGES.get(code, "Internal error"),
            data=data,
        ),
    )


class SanitizingWriteStream:
    """SDK write stream delegate with fixed JSON-RPC errors and slot release."""

    def __init__(self, inner: object, requests: BoundedRequestStream) -> None:
        self._inner = inner
        self._requests = requests

    async def send(self, item: SessionMessage, /) -> None:
        message = item.message
        outgoing = item
        if isinstance(message, types.JSONRPCError):
            outgoing = SessionMessage(
                _sanitize_error(message), metadata=item.metadata
            )
        await self._inner.send(outgoing)  # type: ignore[attr-defined]
        if isinstance(message, (types.JSONRPCResponse, types.JSONRPCError)):
            if message.id is not None:
                self._requests.release(coerce_request_id(message.id))

    async def aclose(self) -> None:
        await self._inner.aclose()  # type: ignore[attr-defined]

    async def __aenter__(self) -> "SanitizingWriteStream":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> bool:
        await self.aclose()
        return False


__all__ = [
    "BoundedPipeReader",
    "BoundedPipeWriter",
    "BoundedRequestStream",
    "MAX_FRAME_BYTES",
    "MAX_OUTSTANDING",
    "SanitizingWriteStream",
    "TransportClosed",
    "TransportState",
    "open_transport",
]
