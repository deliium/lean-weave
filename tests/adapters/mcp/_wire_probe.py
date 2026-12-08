"""Test-only descriptor probe for local MCP wire admission and rollback.

The probe is launched with wire endpoints already open. It installs them on
fd 0/1 and then either serves one transport (checking stdout diversion and
descriptor inheritance) or injects one setup failure and snapshots the result.
Every outcome is written as one JSON line to ``LW_PROBE_RESULT_FD`` so the test
parent never has to parse stderr for machine-readable state.
"""

from __future__ import annotations

import fcntl
import json
import os
import socket
import stat
import subprocess
import sys
import time
from contextlib import suppress

import anyio

from lean_weave.adapters.mcp import stdio

APP_CANARY = "PROBE_APP_STDOUT_CANARY"
DESCENDANT_CANARY = "PROBE_DESCENDANT_STDOUT_CANARY"


def _emit(payload: dict[str, object]) -> None:
    result_fd = int(os.environ["LW_PROBE_RESULT_FD"])
    data = (json.dumps(payload) + "\n").encode("utf-8")
    while data:
        written = os.write(result_fd, data)
        data = data[written:]


def _identity(fd: int) -> list[int]:
    info = os.fstat(fd)
    return [info.st_dev, info.st_ino]


def _snapshot() -> dict[str, object]:
    return {
        "ids": [_identity(0), _identity(1)],
        "flags": [
            fcntl.fcntl(0, fcntl.F_GETFL),
            fcntl.fcntl(0, fcntl.F_GETFD),
            fcntl.fcntl(1, fcntl.F_GETFL),
            fcntl.fcntl(1, fcntl.F_GETFD),
        ],
        "open_count": len(os.listdir("/proc/self/fd")),
    }


def _install_wire(in_fd: int, out_fd: int) -> None:
    os.dup2(in_fd, 0)
    os.dup2(out_fd, 1)
    with suppress(OSError):
        os.close(in_fd)
    with suppress(OSError):
        os.close(out_fd)


def _socket_inodes(fds: list[int]) -> set[int]:
    inodes = set()
    for fd in fds:
        info = os.fstat(fd)
        if stat.S_ISSOCK(info.st_mode):
            inodes.add(info.st_ino)
    return inodes


def _descendant_socket_links(pid: int) -> list[str]:
    links = []
    with suppress(OSError):
        for name in os.listdir(f"/proc/{pid}/fd"):
            with suppress(OSError):
                link = os.readlink(f"/proc/{pid}/fd/{name}")
                if link.startswith("socket:["):
                    links.append(link)
    return links


def _probe_descendant(private: list[int]) -> list[str]:
    ready_read, ready_write = os.pipe()
    script = (
        "import os, time;"
        f" print({DESCENDANT_CANARY!r}, flush=True);"
        " os.write(int(os.environ['LW_PROBE_READY_FD']), b'1');"
        " time.sleep(1)"
    )
    env = os.environ.copy()
    env["LW_PROBE_READY_FD"] = str(ready_write)
    descendant = subprocess.Popen(
        [sys.executable, "-c", script],
        env=env,
        pass_fds=(ready_write,),
        close_fds=True,
    )
    os.close(ready_write)
    try:
        os.read(ready_read, 1)
        leaked = _descendant_socket_links(descendant.pid)
    finally:
        os.close(ready_read)
        with suppress(subprocess.TimeoutExpired):
            descendant.wait(timeout=5)
        if descendant.poll() is None:
            descendant.kill()
            descendant.wait()
    wire = {f"socket:[{inode}]" for inode in _socket_inodes(private)}
    return [link for link in leaked if link in wire]


def _serve_socket_wire() -> dict[str, object]:
    async def scenario() -> dict[str, object]:
        async with stdio.open_transport() as (reader, writer, state):
            private = [reader._fd, writer._fd]
            cloexec = [
                bool(fcntl.fcntl(fd, fcntl.F_GETFD) & fcntl.FD_CLOEXEC)
                for fd in private
            ]
            print(APP_CANARY, flush=True)
            leaked = _probe_descendant(private)
            return {
                "mode": "socket",
                "private_fds": len(private),
                "cloexec": cloexec,
                "leaked": leaked,
            }

    return anyio.run(scenario)


def _attempt_open(mode: str | None = None) -> str | None:
    async def attempt() -> None:
        restore = _install_failure(mode) if mode is not None else (lambda: None)
        try:
            async with stdio.open_transport():
                return None
        finally:
            restore()

    try:
        anyio.run(attempt)
    except stdio.TransportClosed as exc:
        return exc.code
    return None


def _install_failure(mode: str):
    if mode == "second_duplicate":
        original = stdio._dup_private
        calls = {"count": 0}

        def failing(fd: int) -> int:
            calls["count"] += 1
            if calls["count"] == 2:
                raise OSError("injected duplicate failure")
            return original(fd)

        stdio._dup_private = failing
        return lambda: setattr(stdio, "_dup_private", original)

    if mode == "blocking":
        original = os.set_blocking
        calls = {"count": 0}

        def failing(fd: int, blocking: bool) -> None:
            calls["count"] += 1
            if calls["count"] == 2:
                raise OSError("injected nonblocking failure")
            original(fd, blocking)

        os.set_blocking = failing
        return lambda: setattr(os, "set_blocking", original)

    if mode == "stdout":
        original = os.dup2
        state = {"failed": False}

        def failing(source: int, target: int) -> None:
            if target == 1 and not state["failed"]:
                state["failed"] = True
                raise OSError("injected stdout diversion failure")
            original(source, target)

        os.dup2 = failing
        return lambda: setattr(os, "dup2", original)

    raise SystemExit(f"unknown probe mode: {mode}")


def _failure_mode(mode: str) -> dict[str, object]:
    before = _snapshot()
    code = _attempt_open(mode)
    after = _snapshot()
    return {
        "mode": mode,
        "code": code,
        "before": before,
        "after": after,
    }


def main() -> None:
    mode = os.environ["LW_PROBE_MODE"]
    in_fd = int(os.environ["LW_PROBE_IN_FD"])
    out_fd = int(os.environ["LW_PROBE_OUT_FD"])
    if mode == "duplicate":
        os.dup2(in_fd, 0)
        os.dup2(in_fd, 1)
        with suppress(OSError):
            os.close(in_fd)
        with suppress(OSError):
            os.close(out_fd)
        _emit({"mode": "duplicate", "code": _attempt_open()})
        return
    if mode == "mixed":
        os.dup2(in_fd, 0)
        os.dup2(out_fd, 1)
        with suppress(OSError):
            os.close(in_fd)
        with suppress(OSError):
            os.close(out_fd)
        _emit({"mode": "mixed", "code": _attempt_open()})
        return
    _install_wire(in_fd, out_fd)
    if mode == "socket":
        _emit(_serve_socket_wire())
        return
    _emit(_failure_mode(mode))


if __name__ == "__main__":
    main()
