"""Descriptor-relative, no-follow admission for trusted scoped reads.

The integration service must never follow a symlink below a trusted parent
when it descends through routing, cancel-marker, or checkpoint directories.
These helpers keep one vetted directory descriptor open per level and read
only regular, size-bounded leaves.
"""

from __future__ import annotations

import contextlib
import os
import stat
from collections.abc import Iterator, Sequence
from pathlib import Path


class MissingPath(Exception):
    """A checked component or leaf is absent."""


class UnsafePath(Exception):
    """A component or leaf is a link, non-regular, or out of bounds."""


def _validate_name(name: str) -> None:
    if not name or name in {".", ".."} or "/" in name or "\x00" in name:
        raise UnsafePath(name)


@contextlib.contextmanager
def directory_chain(root: Path, parts: Sequence[str] = ()) -> Iterator[int]:
    """Yield a descriptor for ``root/parts...`` without following links."""

    try:
        fd = os.open(
            root,
            os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC,
        )
    except FileNotFoundError as exc:
        raise MissingPath(str(root)) from exc
    except OSError as exc:
        raise UnsafePath(str(root)) from exc
    try:
        for part in parts:
            _validate_name(part)
            try:
                child = os.open(
                    part,
                    os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                    dir_fd=fd,
                )
            except FileNotFoundError as exc:
                raise MissingPath(part) from exc
            except OSError as exc:
                raise UnsafePath(part) from exc
            os.close(fd)
            fd = child
        yield fd
    finally:
        with contextlib.suppress(OSError):
            os.close(fd)


def read_regular_file(dir_fd: int, name: str, *, max_bytes: int) -> bytes:
    """Read one regular leaf relative to ``dir_fd``; never follow or block."""

    _validate_name(name)
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(name, flags, dir_fd=dir_fd)
    except FileNotFoundError as exc:
        raise MissingPath(name) from exc
    except OSError as exc:
        raise UnsafePath(name) from exc
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise UnsafePath(name)
        if info.st_size > max_bytes:
            raise UnsafePath(name)
        chunks: list[bytes] = []
        total = 0
        while total <= max_bytes:
            chunk = os.read(fd, min(65_536, max_bytes + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
        after = os.fstat(fd)
        if (
            after.st_dev != info.st_dev
            or after.st_ino != info.st_ino
            or after.st_size != info.st_size
        ):
            raise UnsafePath(name)
    except OSError as exc:
        raise UnsafePath(name) from exc
    finally:
        with contextlib.suppress(OSError):
            os.close(fd)
    if total > max_bytes:
        raise UnsafePath(name)
    return b"".join(chunks)
