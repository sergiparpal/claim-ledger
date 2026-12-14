"""Recoverable local Stop writes on POSIX. Locks are held by the writer itself.

A published journal is a commitment to finish exactly those bytes. Never
truncate a log, assume a failed write wrote zero bytes, or take a path from
a journal. An abandoned staging file has no authority.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
from contextlib import contextmanager
from pathlib import Path


def check(clock):
    if clock is not None and clock.expired():
        raise TimeoutError("turn budget ran out during persistence")


def _sync(directory):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def stage(path):
    return path.with_name("." + path.name + ".stage")


def pending(path):
    return path.with_name(path.name + ".pending")


def remove(path, clock=None):
    check(clock)
    path.unlink()
    _sync(path.parent)


@contextmanager
def exclusive(path, *, wait=False):
    """Serialize a session without holding the shared log across extraction."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_name(path.name + ".lock").open("ab") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX if wait else fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


@contextmanager
def marker(path, clock):
    """Publish an empty file under lock. A later reader can skip live writers."""
    check(clock)
    tmp = stage(path)
    with os.fdopen(os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as out:
        try:
            fcntl.flock(out, fcntl.LOCK_EX | fcntl.LOCK_NB)
            os.fsync(out.fileno())
            check(clock)
            os.replace(tmp, path)
            _sync(path.parent)
        except Exception:
            tmp.unlink(missing_ok=True)
            raise
        yield


def replace(path: Path, data: bytes, clock=None):
    """Under the destination's lock, publish only a completely synced file."""
    tmp = stage(path)
    try:
        _stage(tmp, data, clock)
        check(clock)
        os.replace(tmp, path)
        _sync(path.parent)
    except Exception:
        if clock is None or not clock.expired():
            tmp.unlink(missing_ok=True)
        raise


def _stage(tmp, data, clock):
    check(clock)
    tmp.unlink(missing_ok=True)
    with os.fdopen(os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as out:
        check(clock)
        out.write(data)
        out.flush()
        os.fsync(out.fileno())


def prepare(path, payload, clock):
    digest = hashlib.sha256(payload).hexdigest().encode("ascii")
    replace(pending(path), digest + b"\n" + payload, clock)


def intent(path):
    try:
        raw = pending(path).read_bytes()
    except FileNotFoundError:
        return None
    digest, _, payload = raw.partition(b"\n")
    if not payload or hashlib.sha256(payload).hexdigest().encode("ascii") != digest:
        raise OSError(f"{path.name} has a damaged transaction")
    return payload


def reservation(counter):
    payload = intent(counter)
    if payload is None:
        return None
    number, fingerprint = json.loads(payload)
    if type(number) is not int or number < 1 or not isinstance(fingerprint, str):
        raise OSError("invalid turn reservation")
    return number, fingerprint


@contextmanager
def snapshot(log):
    """Refuse an uncommitted batch even when its last physical line is whole."""
    if pending(log).exists() and not log.exists():
        raise OSError(f"{log.name} transaction base missing")
    with log.open("rb") as stream:
        fcntl.flock(stream, fcntl.LOCK_SH)
        if pending(log).exists():
            raise OSError(f"{log.name} needs transaction recovery")
        yield stream


def _identity(fd, offset):
    stat = os.fstat(fd)
    if stat.st_size < offset or offset < 0:
        raise OSError("transaction base truncated")
    tail = os.pread(fd, min(offset, 4096), max(0, offset - 4096))
    if offset and not tail.endswith(b"\n"):
        raise OSError("incomplete line before transaction")
    return [stat.st_dev, stat.st_ino, offset, hashlib.sha256(tail).hexdigest()]


def _write(fd, data):
    if os.write(fd, data) != len(data):
        raise OSError("short append, transaction pending")


def _finish(log, fd, clock):
    check(clock)
    os.fsync(fd)
    remove(pending(log), clock)


def _recover(log, fd, clock):
    check(clock)
    stage(pending(log)).unlink(missing_ok=True)
    payload = intent(log)
    if payload is None:
        return
    header, _, batch = payload.partition(b"\n")
    identity = json.loads(header)
    if not isinstance(identity, list) or len(identity) != 4 or type(identity[2]) is not int:
        raise OSError("invalid transaction header")
    offset = identity[2]
    if _identity(fd, offset) != identity or not batch.endswith(b"\n"):
        raise OSError(f"{log.name} transaction base changed")
    size = os.fstat(fd).st_size - offset
    if size > len(batch) or os.pread(fd, size, offset) != batch[:size]:
        raise OSError(f"{log.name} transaction tail diverged")
    if size < len(batch):
        check(clock)
        _write(fd, batch[size:])
    _finish(log, fd, clock)


def recover(log, clock=None):
    if pending(log).exists() or stage(pending(log)).exists():
        # A missing original is a conflict. Never create it during recovery.
        fd = os.open(log, os.O_RDWR | os.O_APPEND)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            _recover(log, fd, clock)
        finally:
            os.close(fd)


def append(log, lines, clock=None):
    """Publish a complete JSONL batch. Concurrent sessions share only this lock."""
    if not lines:
        return
    check(clock)
    log.parent.mkdir(parents=True, exist_ok=True)
    if pending(log).exists() and not log.exists():
        raise OSError(f"{log.name} transaction base missing")
    with log.open("a+b") as stream:
        fd = stream.fileno()
        fcntl.flock(fd, fcntl.LOCK_EX)
        _recover(log, fd, clock)
        base = _identity(fd, os.fstat(fd).st_size)
        prepare(log, json.dumps(base).encode("ascii") + b"\n" + b"".join(lines), clock)
        for line in lines:
            check(clock)
            _write(fd, line)
        _finish(log, fd, clock)
