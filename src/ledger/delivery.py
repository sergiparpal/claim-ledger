"""One private, replaceable Stop summary per session for the standalone band.

The worker knows the request. Only the band reads transcript content. The
fingerprint and the file boundary must both match before the band can use
this slot. The session's .turn.lock serializes replacement and receipt.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import re
import stat
import subprocess
import time
from pathlib import Path

from ledger import appendix, evidence, notices, transaction

REASON = "Primary delivery unconfirmed · local summary"
LIFETIME = 300  # seconds, also checked by the separately installed reader


def register(root, locks, clock, warnings):
    """Use one closure id for both receipts and all summary generations."""
    closure = None
    armed, prior = 0, []
    try:
        transaction.check(clock)
        closure = os.urandom(16).hex()
        armed, prior = notices.collect(root, locks, "publish", closure,
                                       min(notices.STORE_SECONDS, clock.remaining()))
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
        pass  # Both ordinary paths remain available.
    if prior:
        warnings.append(notices.EARLIER + str(len(prior)))
    if not armed:
        warnings.append(notices.LOST)
        notices.desktop(clock.remaining())
    return closure


def remind(root, locks, clock, warnings):
    """An interrupted reservation has an existing id. Do not register a new one."""
    try:
        _, prior = notices.collect(root, locks, seconds=min(notices.STORE_SECONDS, clock.remaining()))
        if prior:
            warnings.append(notices.EARLIER + str(len(prior)))
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
        pass


def _expire(directory, clock):
    """Bound housekeeping. Abandoned slots need no timer or background writer."""
    cutoff = time.time() - LIFETIME
    with os.scandir(directory) as entries:
        for i, entry in enumerate(entries):
            if i >= 32 or clock.remaining() < 1:
                return
            match = re.fullmatch(r"([A-Za-z0-9_-]+)\.json", entry.name)
            if not match:
                match = re.fullmatch(r"\.([A-Za-z0-9_-]+)\.json\.stage", entry.name)
            if not match:
                continue
            try:
                if entry.stat(follow_symlinks=False).st_mtime >= cutoff:
                    continue
                counter = directory.parent / "sessions" / (match[1] + ".turn")
                with transaction.exclusive(counter):
                    path = Path(entry.path)
                    info = path.lstat()
                    if stat.S_ISREG(info.st_mode) and info.st_mtime < cutoff:
                        transaction.remove(path, clock)
            except OSError:
                continue  # active session or a simultaneous acknowledgement


class Delivery:
    def __init__(self, root, session, number, payload, clock, *, closure=None):
        self.clock = clock
        self.number = number
        self.last = None
        self.transcript = Path(payload["transcript_path"])
        if not self.transcript.is_absolute() or self.transcript.name != session + ".jsonl":
            raise ValueError("unidentifiable transcript")
        prompt = payload.get("prompt_id")
        report = payload.get("last_assistant_message")
        if not (isinstance(prompt, str) and prompt and isinstance(report, str) and report):
            raise ValueError("unidentifiable answer")
        self.nonce = closure or os.urandom(16).hex()
        identity = [self.nonce, str(self.transcript), session, prompt, report]
        self.binding = hashlib.sha256(json.dumps(identity).encode()).hexdigest()
        directory = root / evidence.STATE_DIR / "delivery"
        if directory.resolve() != root.resolve() / evidence.STATE_DIR / "delivery":
            raise ValueError("redirected delivery directory")
        self.path = directory / (session + ".json")
        transaction.check(clock)
        directory.mkdir(mode=0o700, exist_ok=True)
        _expire(directory, clock)

    def publish(self, result):
        """Keep only counts and pointers, even on a clean audit or a raw error."""
        transaction.check(self.clock)
        info = self.transcript.stat()
        if not stat.S_ISREG(info.st_mode):
            return
        summary = appendix.emergency(dataclasses.replace(result, unknown=REASON))
        boundary = [info.st_dev, info.st_ino, info.st_size]
        if (summary, boundary) == self.last:
            return
        body = json.dumps(dict(v=1, nonce=self.nonce, binding=self.binding, turn=self.number,
                               boundary=boundary, expires=time.time() + LIFETIME,
                               summary=summary)).encode("ascii")
        digest = hashlib.sha256(body).hexdigest().encode("ascii")
        transaction.replace(self.path, digest + b"\n" + body, self.clock)
        self.last = summary, boundary
