"""Private delivery receipts. SessionStart works even without the optional mod.

One short-lived child per store keeps a stalled mount from blocking its
peer. Only the worker creates markers, after the project's ignore check.
Readers never treat successful stdout or desktop output as a receipt.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import re
import select
import stat
import subprocess
import sys
import time
from contextlib import ExitStack
from pathlib import Path

if __name__ == "__main__":
    sys.path[0] = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

from ledger import supervisor, transaction  # noqa: E402

TOKEN = re.compile(r"[0-9a-f]{32}")
BATCH = 32
STORE_SECONDS = 0.5
DESKTOP_SECONDS = 0.3
EARLIER = "Delivery · earlier audits without band confirmation: "
LOST = "Delivery · no durable receipt marker for this audit"


def directory(root, store, create=False):
    """Only empty random filenames leave the project. Reject redirected stores."""
    root = root.resolve()
    if store == "project":
        path = root / ".claude" / "claim-ledger" / "unconfirmed"
        if path.resolve() != path:
            raise ValueError("redirected project directory")
        if create:
            path.mkdir(mode=0o700, exist_ok=True)
        return path
    home = os.environ.get("HOME")
    base = os.environ.get("XDG_STATE_HOME") or (home and os.path.join(home, ".local", "state"))
    if not base or not Path(base).is_absolute():
        raise ValueError("no private state root")
    parent = Path(base)
    if parent.resolve() != parent or parent.is_relative_to(root):
        raise ValueError("unsuitable private state root")
    if create:
        parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = parent.lstat()
    if info.st_uid != os.getuid() or info.st_mode & 0o022:
        raise ValueError("unsafe private state root")
    for name in ("claim-ledger", "unconfirmed", hashlib.sha256(os.fsencode(root)).hexdigest()):
        parent = parent / name
        if create:
            parent.mkdir(mode=0o700, exist_ok=True)
        info = parent.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("unsafe private directory")
    return parent


def unlocked(path, remove=False):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            info = os.fstat(fd)
            if (not stat.S_ISREG(info.st_mode) or info.st_size or info.st_uid != os.getuid()
                    or info.st_mode & 0o077 or not os.path.samestat(info, path.lstat())):
                return False
            if remove:
                path.unlink()
            return True
        finally:
            os.close(fd)
    except OSError:
        return False


def _scan(path):
    ids = []
    with os.scandir(path) as entries:
        for entry in entries:
            if TOKEN.fullmatch(entry.name) and unlocked(Path(entry.path)):
                ids.append(entry.name)
                if len(ids) == BATCH:
                    break
    return ids


def _store(root, store, operation, token):
    """Report one small atomic frame. Hold the new lock until the worker exits."""
    armed = False
    ids = []
    with ExitStack() as locks:
        try:
            path = directory(root, store, operation == "publish")
            if operation == "ack":
                if unlocked(path / token, remove=True):
                    ids = [token]
            else:
                if operation == "publish":
                    try:
                        locks.enter_context(transaction.marker(path / token, None))
                        armed = True
                    except OSError:
                        pass  # A read-only directory can still hold earlier receipts.
                ids = _scan(path)
        except (OSError, RuntimeError, ValueError):
            pass
        os.write(1, json.dumps([armed, ids]).encode("ascii"))
        if armed:
            os.read(0, 1)


def _close(child):
    child.stdin.close()
    child.stdout.close()
    try:
        child.wait(timeout=0.05)
    except subprocess.TimeoutExpired:
        child.kill()
        try:
            child.wait(timeout=0.05)
        except subprocess.TimeoutExpired:
            pass  # The kernel can defer a kill. The lock stays with the child.


def collect(root, locks, operation="list", token="", seconds=STORE_SECONDS):
    """Run both stores concurrently against one deadline, including startup."""
    if operation not in ("list", "publish", "ack") or (
            operation != "list" and not TOKEN.fullmatch(token)):
        raise ValueError("invalid notice operation")
    end = time.monotonic() + seconds
    children = {}
    ready = set()
    armed = 0
    for store in ("user", "project"):
        if time.monotonic() >= end:
            break
        try:
            child = subprocess.Popen(
                [sys.executable, "-IB", __file__, "--store", store, operation, token],
                env={**{k: os.environ[k] for k in ("HOME", "XDG_STATE_HOME") if k in os.environ},
                     "CLAUDE_PROJECT_DIR": str(root)},
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        except OSError:
            continue
        locks.callback(_close, child)
        children[child.stdout.fileno()] = child
    while children and (left := end - time.monotonic()) > 0:
        readable, _, _ = select.select(list(children), [], [], left)
        for fd in readable:
            children.pop(fd)
            try:
                written, ids = json.loads(os.read(fd, 2048))
                if (type(written) is bool and type(ids) is list and len(ids) <= BATCH
                        and all(isinstance(t, str) and TOKEN.fullmatch(t) for t in ids)):
                    armed += written
                    ready.update(ids)
            except (OSError, TypeError, ValueError):
                continue
    for child in children.values():
        child.kill()
    ready.discard(token if operation == "publish" else "")
    return armed, sorted(ready)[:BATCH]


def _desktop_command():
    if os.access("/usr/bin/notify-send", os.X_OK):
        return ["/usr/bin/notify-send", "claim-ledger", LOST]
    return ["/usr/bin/gdbus", "call", "--session", "--dest", "org.freedesktop.Notifications",
            "--object-path", "/org/freedesktop/Notifications", "--method",
            "org.freedesktop.Notifications.Notify", "claim-ledger", "0", "",
            "claim-ledger", LOST, "[]", "{}", "5000"]


def desktop(seconds):
    """Send only a fixed warning to a local desktop, with no shell or project PATH."""
    address = os.environ.get("DBUS_SESSION_BUS_ADDRESS", "")
    if seconds <= 0 or not re.fullmatch(r"unix:[^;]+", address):
        return
    try:
        subprocess.run(_desktop_command(), env={"DBUS_SESSION_BUS_ADDRESS": address, "LANG": "C.UTF-8"},
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=min(seconds, DESKTOP_SECONDS))
    except (OSError, subprocess.TimeoutExpired):
        pass


def main(args):
    project = os.environ.get("CLAUDE_PROJECT_DIR")
    if not project or not os.path.isabs(project):
        return 0 if not args else 1
    root = Path(project)
    if len(args) == 4 and args[0] == "--store":
        _, store, operation, token = args
        if (store in ("project", "user") and operation in ("list", "publish", "ack")
                and (operation == "list" or TOKEN.fullmatch(token))):
            _store(root, store, operation, token)
            return 0
        return 2
    with ExitStack() as locks:
        if not args:
            event = json.load(sys.stdin)
            if not isinstance(event, dict) or event.get("hook_event_name") != "SessionStart":
                return 0
            _, ids = collect(root, locks)
            if ids:
                supervisor._deliver("claim-ledger · " + EARLIER + str(len(ids)), time.monotonic() + 1)
            return 0
        if args == ["--list"]:
            print(json.dumps(collect(root, locks)[1]))
            return 0
        if len(args) == 2 and args[0] == "--ack" and TOKEN.fullmatch(args[1]):
            return 0 if collect(root, locks, "ack", args[1])[1] else 1
        return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (OSError, RuntimeError, ValueError):
        sys.exit(1 if sys.argv[1:] else 0)
