"""Stop's only public writer. Keep project I/O and extraction in a child."""

from __future__ import annotations

import json
import os
import select
import signal
import subprocess
import sys
import time

TURN_LIMIT = 23.0
# A non-BMP character takes twelve ASCII bytes in an escaped JSON string.
MAX_FRAME = 12 * 10_000 + 128
INTERRUPTED = "Audit incomplete · Stop worker interrupted or turn budget expired"
UNKNOWN = f"claim-ledger · UNKNOWN · {INTERRUPTED} · session check count unavailable"


def _receive(child, started):
    """Accept one complete reply from a successful worker within the same clock."""
    deadline = started + TURN_LIMIT
    fallback = UNKNOWN
    reply = None
    buf = bytearray()
    fd = child.stdout.fileno()
    os.set_blocking(fd, False)
    try:
        while (left := deadline - time.monotonic()) > 0:
            if not select.select([fd], [], [], left)[0]:
                break
            block = os.read(fd, 65536)
            if not block:
                if reply and not buf and child.wait(timeout=max(0, deadline - time.monotonic())) == 0:
                    if time.monotonic() < deadline:
                        return reply
                break
            buf.extend(block)
            while b"\n" in buf:
                line, _, buf = buf.partition(b"\n")
                if reply is not None or len(line) > MAX_FRAME:
                    return fallback
                frame = json.loads(line)
                if not isinstance(frame, dict) or len(frame) != 1:
                    return fallback
                key, value = next(iter(frame.items()))
                if key == "budget" and type(value) in (float, int) and 0 < value <= TURN_LIMIT:
                    deadline = min(deadline, started + value)
                elif isinstance(value, str) and 0 < len(value) <= 10_000:
                    if key == "fallback" and "UNKNOWN" in value:
                        fallback = value
                    elif key == "systemMessage":
                        reply = value
                    else:
                        return fallback
                else:
                    return fallback
            if len(buf) > MAX_FRAME:
                break
    except (OSError, ValueError, RecursionError, subprocess.TimeoutExpired):
        pass
    return fallback


def supervise(command, started):
    """Do not wait for a stuck writer, even during process cleanup."""
    read_fd, life = os.pipe()
    try:
        try:
            child = subprocess.Popen([*command, str(started), str(read_fd)], pass_fds=(read_fd,),
                                     start_new_session=True, stdout=subprocess.PIPE,
                                     stderr=subprocess.DEVNULL)
        finally:
            os.close(read_fd)
        try:
            return _receive(child, started)
        finally:
            if child.poll() is None:
                try:
                    os.killpg(child.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                try:
                    child.wait(timeout=0.1)
                except subprocess.TimeoutExpired:
                    pass  # A kernel wait can defer SIGKILL. Locks stay with the writer.
            child.stdout.close()
    finally:
        os.close(life)


def _deliver(message, until):
    """Bound backpressure on the harness pipe. Never restart a partial frame."""
    if sys.stdout is None:  # fd 1 was closed before Python started
        return
    fd = sys.stdout.fileno()
    data = memoryview((json.dumps({"systemMessage": message}) + "\n").encode("ascii"))
    blocking = os.get_blocking(fd)
    os.set_blocking(fd, False)
    try:
        while data and (left := until - time.monotonic()) > 0:
            if not select.select([], [fd], [], left)[1]:
                return
            try:
                written = os.write(fd, data)
            except BlockingIOError:
                continue
            if not written:
                return
            data = data[written:]
    finally:
        os.set_blocking(fd, blocking)


def main(started):
    try:
        message = supervise([sys.executable, "-I", "-B", __file__], started)
    except Exception:
        message = UNKNOWN
    try:
        _deliver(message, min(started + TURN_LIMIT + 4, time.monotonic() + 1))
    except (OSError, ValueError):
        pass  # The band can acknowledge a worker summary independently.
    return 0


def worker(started, read_fd):
    import threading

    os.set_inheritable(read_fd, False)

    def watch_parent():
        # If the harness kills the supervisor, abandon the transaction as well.
        os.read(read_fd, 1)
        if os.getpgrp() == os.getpid():
            os.killpg(os.getpid(), signal.SIGKILL)
        os._exit(1)

    threading.Thread(target=watch_parent, daemon=True).start()
    from ledger import turn

    def notify(key, value):
        print(json.dumps({key: value}), flush=True)

    return turn.main(started=started, notify=notify)


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
    sys.exit(worker(float(sys.argv[1]), int(sys.argv[2])))
