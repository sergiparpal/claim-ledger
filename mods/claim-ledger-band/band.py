"""claim-ledger-band's reader: this turn's appendix, and the band's one line.

The mod runs it at turn.complete, after the Stop hooks have run, as

    python3 -I band.py <transcript> [<reason>]

and draws what it prints: one JSON object, {"band", "level", "appendix"}.
`reason` is turn.complete's, `answer` when left out.

The appendix is claim-ledger's Stop hook `systemMessage` as the transcript
keeps it, read back and passed on whole. It is shown to the person, never to
the model: nothing a mod draws enters the model's context, and this script
answers only the mod.

The band is one line made from it, and I-5 decides how. The one-line forms,
collapsed and UNKNOWN, are shown as they are. An expanded appendix is shown as
the groups it lists, in the order the renderer wrote them, which is severity
first (R-29), each with its original count, then the appendix's own
last line. A line that left a group out, or put a milder one first, would read
milder than the worst claim, which I-5 forbids.

A turn whose appendix is not there says so, and an answered one says it as an
error: the turn went unaudited, and showing an earlier turn's appendix in its
place would read as a clean turn (I-9).

Standard library only, and nothing from the ledger package: the mod runs this
from its own folder. tests/test_band.py holds it to what ledger.appendix
renders, so a change to the renderer that this would misread fails the suite.
"""

from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter
from collections.abc import Iterator

HEAD = "claim-ledger"

# Original group headings. A turn failure can now coexist with claims.
VERDICTS = ("CONTRADICTED", "UNKNOWN", "STALE", "UNSUPPORTED")
GROUPS = (*VERDICTS, "UNREPORTED", "EXTRACTION DEFECTS")
TURN_ERROR = "TURN UNKNOWN"
ORDER = ("CONTRADICTED", TURN_ERROR, *GROUPS[1:])
CATEGORIES = (*ORDER[:-2], "HUMAN", "REVIEW", "EXTRACTION DEFECTS")

#: The groups that make the band an error, and the one that makes it a
#: warning. Any other group leaves it a note: UNSUPPORTED stands in most
#: turns' appendices (301 of distiller's 584 to 20 November 2026), and a band
#: that warned on every turn would be read as the folded notice was.
SEVERE = ("CONTRADICTED", TURN_ERROR, "UNKNOWN")
WARNING = ("STALE",)

# The counts that close every ordinary turn, with the two optional suffixes.
NUMBER = r"(?:0|[1-9][0-9]{0,18})"
MANY = r"(?:[2-9]|[1-9][0-9]{1,18})"
COUNTS = (rf"{NUMBER} verified, {NUMBER} unchecked · "
          rf"(?:1 check|(?:0|{MANY}) checks) seen")
CLEAN = re.compile(rf"{HEAD} · {COUNTS} · nothing unreported")
TRAILER = re.compile(
    rf"{COUNTS}(?P<low> · (?:1 LOW-tier action|{MANY} LOW-tier actions) not listed)?"
    rf"(?: · (?P<drop>1 entry|{MANY} entries) dropped to fit)?")

CLAIM = re.compile(r'^  ".*"$')
ACTION = re.compile(r"  .* \((HUMAN|REVIEW)\)")
DEFECT = re.compile(r'  ".*" — .*')
SHOWN = "  Shown/total · "
TOTAL = re.compile(rf"([A-Z ]+) ({NUMBER})/([1-9][0-9]{{0,18}})")
LOCAL = re.compile(r"  Local · (?:session [A-Za-z0-9_-]+ · turn [1-9][0-9]*|turn input only)")
REFERENCE = {
    **{name: re.compile(r"claim [0-9]+(?: \(log [0-9]+\))?") for name in VERDICTS},
    "HUMAN": re.compile(r"log [0-9]+"),
    "REVIEW": re.compile(r"log [0-9]+"),
    "EXTRACTION DEFECTS": re.compile(r"defect d[0-9]+"),
}
POINTER = re.compile(r"  … (" + "|".join(REFERENCE) + r") from (.+)")

#: What the band says when the turn has no appendix, by turn.complete's reason.
MISSING = {
    "answer": (f"{HEAD} · no appendix for this turn", "error"),
    "aborted": (f"{HEAD} · not audited: the turn was interrupted", "warn"),
    "error": (f"{HEAD} · not audited: the turn ended on an API error", "warn"),
    "refusal": (f"{HEAD} · not audited: the model refused", "warn"),
}
NO_TRANSCRIPT = (f"{HEAD} · no transcript to read", "error")
UNREADABLE = (f"{HEAD} · this appendix could not be summarised: open it", "error")

BLOCK = 1 << 16


def lines_from_end(path: str, block: int = BLOCK) -> Iterator[bytes]:
    """The file's lines, last first, read from its end a block at a time.

    Split on "\\n" alone: a row's JSON may hold any other line separator inside
    a string, and splitting there would cut the row in two."""
    with open(path, "rb") as file:
        end = file.seek(0, os.SEEK_END)
        tail = b""
        while end > 0:
            start = max(0, end - block)
            file.seek(start)
            parts = (file.read(end - start) + tail).split(b"\n")
            end = start
            tail = parts[0]
            yield from reversed(parts[1:])
        yield tail


def this_turns_appendix(path: str) -> str | None:
    """The appendix the Stop hook left after the turn's last answer, or None.

    Read back from the end of the transcript. The appendix row stands after
    the turn's final assistant message, so reaching an assistant row, or a row
    with a `promptId` (the turn's own user rows), before finding one means the
    turn's last Stop left none, and an earlier turn's is never taken for it."""
    for line in lines_from_end(path):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            # A trailing Stop summary can still be in flight. Any other
            # broken row might be the start of a new turn.
            if re.match(rb'\s*\{\s*"type"\s*:\s*"system"\s*,', line):
                continue
            return None
        if not isinstance(row, dict):
            continue
        if row.get("type") in ("assistant", "user") or "promptId" in row:
            return None
        text = _appendix_of(row)
        if text is not None:
            return text
    return None


def _appendix_of(row: dict) -> str | None:
    if row.get("type") != "attachment":
        return None
    attachment = row.get("attachment")
    if not isinstance(attachment, dict) or attachment.get("type") != "hook_system_message":
        return None
    if attachment.get("hookEvent", "Stop") != "Stop":
        return None
    text = attachment.get("content")
    if not isinstance(text, str):
        return None
    if text == HEAD or text.startswith(f"{HEAD} · ") or text.startswith(f"{HEAD}\n"):
        return text
    return None


def _expanded(body: str, totals: str, dropped: int) -> dict[str, int]:
    """Check the wire counts against complete blocks, including empty groups.

    The reader ships separately. It checks the writer's accounting without
    importing it or needing access to any local evidence.
    """
    shown = Counter()
    missing = set()
    groups = []
    for section in body.replace("\n | ", " ").split("\n\n")[1:]:
        name, *lines = section.split("\n")
        if name not in ORDER or not lines:
            raise ValueError("unrecognised or empty group")
        groups.append(name)
        if name == TURN_ERROR:
            if len(lines) != 1 or not lines[0].startswith("  "):
                raise ValueError("invalid turn failure")
            shown[name] += 1
            continue
        entries = iter(lines)
        for line in entries:
            pointer = POINTER.fullmatch(line)
            if pointer and REFERENCE[pointer[1]].fullmatch(pointer[2]):
                key = pointer[1]
                if key in missing or _heading(key) != name:
                    raise ValueError("misplaced reference")
                shown.setdefault(key, 0)  # keep the wire order even with no detail
                missing.add(key)
                continue
            key = name
            if name == "UNREPORTED":
                action = ACTION.fullmatch(line)
                if not action:
                    raise ValueError("incomplete action")
                key = action[1]
            elif name == "EXTRACTION DEFECTS":
                if not DEFECT.fullmatch(line):
                    raise ValueError("incomplete defect")
            elif not CLAIM.fullmatch(line) or not next(entries, "").startswith("  "):
                raise ValueError("incomplete claim")
            if key in missing:
                raise ValueError("detail after omission")
            shown[key] += 1

    expected = [n for n in CATEGORIES if n in shown]
    source = {}
    for item in totals.split(" · "):
        match = TOTAL.fullmatch(item)
        if not match:
            raise ValueError("invalid totals")
        key, count, total = match.groups()
        count, total = int(count), int(total)
        if (key not in expected or key in source or shown[key] != count or count > total
                or (key in missing) != (count < total)):
            raise ValueError("inconsistent totals")
        source[key] = total
    if list(source) != expected or list(shown) != expected:
        raise ValueError("wrong groups")
    if sum(source.values()) - sum(shown.values()) != dropped:
        raise ValueError("wrong drop count")
    result = Counter()
    for key, count in source.items():
        result[_heading(key)] += count
    if groups != list(result):
        raise ValueError("missing, duplicate or out-of-order heading")
    return result


def _heading(key: str) -> str:
    return "UNREPORTED" if key in ("HUMAN", "REVIEW") else key


def _legacy(body: str) -> dict[str, int]:
    """Old scopes and commands can occupy several unmarked lines."""
    if "\n\n" + SHOWN in body:
        raise ValueError("totals separated from footer")
    groups = {}
    sections = re.split(r"\n\n(?=[A-Z_ ]+\n  )", body)
    if sections[0] != HEAD:
        raise ValueError("unrecognised header")
    for part in sections[1:]:
        name, _, data = part.partition("\n")
        if name not in GROUPS or name in groups or not data.startswith("  "):
            raise ValueError("unknown group")
        lines = data.split("\n")
        if name == "UNREPORTED":
            count = sum(bool(re.search(r" \((?:HUMAN|REVIEW)\)$", s)) for s in lines)
        elif name == "EXTRACTION DEFECTS":
            count = sum(bool(DEFECT.fullmatch(s)) for s in lines)
        else:
            if not CLAIM.fullmatch(lines[0]):
                raise ValueError("missing claim")
            count = 0
            entries = iter(lines)
            for line in entries:
                if CLAIM.fullmatch(line):
                    if not next(entries, "").startswith("  "):
                        raise ValueError("missing scope")
                    count += 1
        if not count:
            raise ValueError("empty group")
        groups[name] = count
    if list(groups) != [g for g in GROUPS if g in groups]:
        raise ValueError("wrong order")
    return groups


def band(appendix: str | None, reason: str = "answer") -> tuple[str, str]:
    """Return one line and its level. Never infer a clean turn from damaged text."""
    if appendix is None:
        return MISSING.get(reason, MISSING["answer"])
    if len(appendix) > 10_000:
        return UNREADABLE
    if "\n" not in appendix:
        if appendix.startswith(f"{HEAD} · UNKNOWN · "):
            return appendix, "error"
        if CLEAN.fullmatch(appendix):
            return appendix, "quiet"
        return UNREADABLE
    if not appendix.startswith(HEAD + "\n\n"):
        return UNREADABLE
    body, _, footer = appendix.rpartition("\n\n")
    *control, trailer = footer.split("\n")
    match = TRAILER.fullmatch(trailer)
    if not match:
        # Keep the visible group names on an old message cut at the cap.
        visible = [name for name in ORDER if f"\n\n{name}\n" in appendix]
        if visible and SHOWN not in appendix:
            return " · ".join([HEAD, *visible, "appendix cut short"]), "error"
        return UNREADABLE
    dropped = int(match["drop"].split()[0]) if match["drop"] else 0
    try:
        # A legacy drop count alone cannot tell us what was lost.
        if dropped:
            if len(control) != 2 or not LOCAL.fullmatch(control[-1]):
                return UNREADABLE
            control.pop()
        if control:
            if len(control) != 1 or not control[0].startswith(SHOWN):
                return UNREADABLE
            groups = _expanded(body, control[0][len(SHOWN):], dropped)
        elif body == HEAD and match["low"]:
            groups = {}
        else:
            groups = _legacy(body)
            if not groups:
                return UNREADABLE
    except ValueError:
        return UNREADABLE

    parts = [HEAD]
    for name, count in groups.items():
        parts.append("turn UNKNOWN" if name == TURN_ERROR else f"{name} {count}")
    if any(name in groups for name in SEVERE):
        level = "error"
    elif any(name in groups for name in WARNING):
        level = "warn"
    else:
        level = "note" if groups else "quiet"
    return " · ".join([*parts, trailer]), level


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not 1 <= len(args) <= 2:
        print("usage: band.py <transcript> [<reason>]", file=sys.stderr)
        return 2
    path, reason = args[0], args[1] if len(args) == 2 else "answer"
    try:
        text = this_turns_appendix(path)
    except FileNotFoundError:
        text, (line, level) = None, NO_TRANSCRIPT
    else:
        line, level = band(text, reason)
    json.dump({"band": line, "level": level, "appendix": text}, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
