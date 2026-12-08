"""Bounded local stdio wire and pending-request accounting.

The transport owns the process wire: it duplicates stdin/stdout, diverts the
standard descriptors so stray application or child output cannot reach the
protocol channel, and serves the private descriptors with nonblocking bounded
reads and partial writes.

Everything here is Linux-local: inherited FIFOs or the distinct connected Unix
stream sockets an OpenCode-style launcher assigns to fd 0/1. The MCP SDK still
owns JSON-RPC serialization, routing, and cancellation; this module bounds what
reaches it.
"""

from __future__ import annotations

import contextlib
import fcntl
import os
import socket
import stat
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from functools import partial
from typing import Literal

import anyio
import mcp_types as types
from mcp.shared.dispatcher import coerce_request_id
from mcp.shared.jsonrpc_dispatcher import cancelled_request_id_from_params
from mcp.shared.message import ServerMessageMetadata, SessionMessage

from lean_weave.logging_setup import get_logger

log = get_logger("adapters.mcp.stdio")

WireKind = Literal["fifo", "socket"]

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


def _require_connected_unix_stream(fd: int) -> None:
    """Inspect a close-on-exec duplicate; never bind, connect or transfer it."""

    try:
        duplicate = _dup_above_std(fd)
    except OSError as exc:
        raise TransportClosed("wire_unavailable") from exc
    try:
        probe = socket.socket(fileno=duplicate)
    except OSError as exc:
        with contextlib.suppress(OSError):
            os.close(duplicate)
        raise TransportClosed("wire_unavailable") from exc
    try:
        if probe.family != socket.AF_UNIX:
            raise TransportClosed("wire_required")
        try:
            if probe.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) != socket.SOCK_STREAM:
                raise TransportClosed("wire_required")
            if probe.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN):
                raise TransportClosed("wire_required")
            probe.getpeername()
        except OSError as exc:
            raise TransportClosed("wire_required") from exc
    finally:
        probe.close()


def _require_local_wire(fd: int, *, writable: bool) -> WireKind:
    """Validate one inherited descriptor and report its local wire kind."""

    try:
        info = os.fstat(fd)
        flags = fcntl.fcntl(fd, fcntl.F_GETFL)
    except OSError as exc:
        raise TransportClosed("wire_unavailable") from exc
    access = flags & os.O_ACCMODE
    permitted = (os.O_WRONLY, os.O_RDWR) if writable else (os.O_RDONLY, os.O_RDWR)
    if access not in permitted:
        raise TransportClosed("wire_required")
    if stat.S_ISFIFO(info.st_mode):
        return "fifo"
    if stat.S_ISSOCK(info.st_mode):
        _require_connected_unix_stream(fd)
        return "socket"
    raise TransportClosed("wire_required")


def _admit_local_wire() -> WireKind:
    """Admit FIFO/FIFO or the observed pair of distinct connected Unix streams."""

    kind_in = _require_local_wire(0, writable=False)
    kind_out = _require_local_wire(1, writable=True)
    if kind_in != kind_out:
        raise TransportClosed("wire_required")
    if kind_in == "socket":
        try:
            source = os.fstat(0)
            target = os.fstat(1)
        except OSError as exc:
            raise TransportClosed("wire_unavailable") from exc
        if (source.st_dev, source.st_ino) == (target.st_dev, target.st_ino):
            raise TransportClosed("wire_required")
    return kind_in


def _saved_descriptor(fd: int) -> tuple[int, int]:
    return (fcntl.fcntl(fd, fcntl.F_GETFL), fcntl.fcntl(fd, fcntl.F_GETFD))


def _dup_private(fd: int) -> int:
    return _dup_above_std(fd)


def _restore_standard_wire(
    private: list[int],
    redirected: set[int],
    saved: tuple[tuple[int, int], tuple[int, int]],
) -> None:
    """Restore only replaced descriptors, flags and every private duplicate."""

    for index, fd in enumerate((0, 1)):
        if fd in redirected and index < len(private):
            with contextlib.suppress(OSError):
                os.dup2(private[index], fd)
    for index, duplicate in enumerate(private[:2]):
        with contextlib.suppress(OSError):
            fcntl.fcntl(duplicate, fcntl.F_SETFL, saved[index][0])
    for index, fd in enumerate((0, 1)):
        if fd not in redirected:
            continue
        with contextlib.suppress(OSError):
            fcntl.fcntl(fd, fcntl.F_SETFD, saved[index][1])
        with contextlib.suppress(OSError):
            fcntl.fcntl(fd, fcntl.F_SETFL, saved[index][0])
    for duplicate in private:
        with contextlib.suppress(OSError):
            os.close(duplicate)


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
    kind = _admit_local_wire()
    log.debug("[Mcp.stdio] op=open outcome=start kind=%s", kind)
    try:
        saved = (_saved_descriptor(0), _saved_descriptor(1))
    except OSError as exc:
        raise TransportClosed("wire_unavailable") from exc
    private: list[int] = []
    redirected: set[int] = set()
    try:
        try:
            private_in = _dup_private(0)
            private.append(private_in)
            private_out = _dup_private(1)
            private.append(private_out)
        except OSError as exc:
            raise TransportClosed("wire_unavailable") from exc
        try:
            os.set_blocking(private_in, False)
            os.set_blocking(private_out, False)
        except OSError as exc:
            raise TransportClosed("wire_unavailable") from exc
        try:
            devnull = os.open(os.devnull, os.O_RDONLY)
        except OSError as exc:
            raise TransportClosed("diversion_failed") from exc
        try:
            try:
                os.dup2(devnull, 0)
                redirected.add(0)
            finally:
                os.close(devnull)
            os.dup2(2, 1)
            redirected.add(1)
        except OSError as exc:
            raise TransportClosed("diversion_failed") from exc
        state = TransportState()
        log.debug("[Mcp.stdio] op=open outcome=ready kind=%s", kind)
        try:
            yield (
                BoundedPipeReader(private_in),
                BoundedPipeWriter(private_out, state),
                state,
            )
        finally:
            state.close()
            log.debug("[Mcp.stdio] op=open outcome=closing kind=%s", kind)
    finally:
        _restore_standard_wire(private, redirected, saved)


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
