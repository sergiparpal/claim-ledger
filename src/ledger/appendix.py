"""The ledger appendix: one line unless something needs saying.

A ledger nobody reads is the failure this design is most likely to die of, so
the collapsed form is the normal one and every expansion has to earn itself.
It expands when a claim is anything but VERIFIED or NOT_CHECKABLE, when a
consequential action went unmentioned, when the model pointed at a sentence
the report does not have, or when the turn is UNKNOWN.

Severity order is the one rule here that is shared with the rest of the system
(I-5). It decides which group leads, and it decides what survives the 10,000
character cap the harness puts on a systemMessage: entries go from the least
severe upward, and the line that says how many were dropped is itself never
dropped. CONTRADICTED stands at the head and alone (R-29).

A displayed scope carries the words of the join, with continuation lines
indented (I-4). A scope says "failed", not "exited 1": the exit code is
deliberately not in the log, because the harness's error string is not a stable
format and parsing it is how a CONTRADICTED goes wrong.

NOT_CHECKABLE claims are counted and never listed. Listing opinions back to
their author is noise, and it is the one thing that would make the appendix
read as a critic rather than a record. VERIFIED is counted for the same reason.
The appendix reaches the user through systemMessage and never enters the
model's context: feeding it back teaches the agent which claims get caught,
which is Goodhart by construction.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

from ledger import config, coverage, join, schema

#: Most severe first (I-5). The whole order, in one place: it leads the
#: appendix, and it is what the cap drops from the far end of.
SEVERITY = (join.CONTRADICTED, join.UNKNOWN, join.STALE, join.UNSUPPORTED,
            join.NOT_CHECKABLE, join.VERIFIED)

#: Listed one by one, in this order. The rest are counted in the last line.
LISTED = SEVERITY[:4]
DEFECTS = "EXTRACTION DEFECTS"
TIERS = (config.HUMAN, config.REVIEW)
TURN_ERROR = "TURN UNKNOWN"  # distinct from an individual claim with verdict UNKNOWN
ORDER = (join.CONTRADICTED, TURN_ERROR, *LISTED[1:], *TIERS, DEFECTS)

#: An UNSUPPORTED claim has no record to point at, so it says what was looked for.
NOTHING_FOUND = {
    "suite_passed": "no run of that check in this session",
    "command_run": "no matching command in this session",
    "file_changed": "no record of that file being written in this session",
}

HEAD = "claim-ledger"
LIMIT = 10_000       # the harness's cap on a systemMessage
SPAN_LIMIT = 120     # a span longer than this is elided in its middle
ELLIPSIS = " … "


@dataclass(frozen=True)
class Turn:
    """Everything the appendix has to say about one turn."""

    judged: Sequence[join.Judged] = ()
    unreported: Sequence[coverage.Unreported] = ()
    checks_seen: int = 0
    defects: Sequence[schema.Defect] = ()
    unknown: str | None = None      # the turn itself failed: the reason, in one line
    session: str | None = None
    turn_number: int | None = None


def render(turn: Turn) -> str:
    """Budget whole entries, including the exact cost of reporting omissions."""
    checks = _checks(turn.checks_seen)
    reason = " ".join(turn.unknown.splitlines()) if turn.unknown is not None else None
    if reason is not None and not (turn.judged or turn.unreported or turn.defects):
        line = f"{HEAD} · UNKNOWN · {reason} · {checks}"
        if len(line) > LIMIT:
            return f"{HEAD} · UNKNOWN · {elide(reason)} · {checks}"
        return line

    counts = Counter(j.verdict for j in turn.judged)
    counts.update(u.tier for u in turn.unreported)
    counts[DEFECTS] = len(turn.defects)
    counts[TURN_ERROR] = int(reason is not None)
    trailer = (f"{counts[join.VERIFIED]} verified, {counts[join.NOT_CHECKABLE]} unchecked"
               f" · {checks}")
    groups = [name for name in ORDER if counts[name]]
    low = counts[config.LOW]
    if not groups and not low:
        return f"{HEAD} · {trailer} · nothing unreported"
    if low:
        trailer += f" · {low} LOW-tier action{'s' if low != 1 else ''} not listed"

    # Stop formatting at the first block beyond the cap. One lookahead is
    # enough to name the first omitted item in each group, even for long logs.
    kept: dict[str, list[tuple[str, str]]] = {name: [] for name in groups}
    omitted = {}
    headings = {n: "\n\n" + ("UNREPORTED" if n in TIERS else n) for n in groups}
    if all(t in groups for t in TIERS):
        headings[config.REVIEW] = ""  # one UNREPORTED heading for both tiers
    used = len(HEAD) + sum(map(len, headings.values()))
    if reason is not None:
        # A late failure can coexist with judgments. Reserve its signal too.
        failure = f"\n  {elide(reason)}"
        kept[TURN_ERROR].append((failure, ""))
        used += len(failure)
    for name in groups:
        if name == TURN_ERROR:
            continue
        for block, ref in _blocks(turn, name):
            if used + len(block) > LIMIT:
                omitted[name] = ref
                break
            kept[name].append((block, ref))
            used += len(block)

    # Only the small summary changes when a block comes out. Its numbers can
    # grow a digit, and dropping the first item of a group adds a reference.
    while True:
        tail = _footer(turn, trailer, counts, kept)
        pointers = {n: f"\n  … {n} from {ref}" for n, ref in omitted.items()}
        if used + sum(map(len, pointers.values())) + len(tail) <= LIMIT:
            break
        name = next(n for n in reversed(groups) if n != TURN_ERROR and kept[n])
        block, omitted[name] = kept[name].pop()
        used -= len(block)

    parts = [HEAD]
    for name in groups:
        parts.append(headings[name])
        parts.extend(block for block, _ in kept[name])
        parts.append(pointers.get(name, ""))
    return "".join(parts) + tail


def _footer(turn: Turn, trailer: str, counts: Counter,
            kept: dict[str, list[tuple[str, str]]]) -> str:
    lines = []
    if kept:
        totals = " · ".join(f"{n} {len(blocks)}/{counts[n]}" for n, blocks in kept.items())
        lines.append(f"  Shown/total · {totals}")
    dropped = sum(counts[n] - len(blocks) for n, blocks in kept.items())
    if dropped:
        where = (f"session {turn.session} · turn {turn.turn_number}"
                 if turn.session and turn.turn_number else "turn input only")
        lines.append(f"  Local · {where}")
        trailer += f" · {dropped} entr{'ies' if dropped != 1 else 'y'} dropped to fit"
    return "\n\n" + "\n".join([*lines, trailer])


def _blocks(turn: Turn, name: str) -> Iterator[tuple[str, str]]:
    """In source order, with the original calibration index or log position."""
    if name in LISTED:
        for index, j in enumerate(turn.judged):
            if j.verdict == name:
                scope = j.scope or NOTHING_FOUND.get(j.claim.type, "")
                ref = f"claim {index}"
                if j.position is not None:
                    ref += f" (log {j.position})"
                yield f'\n  "{elide(j.claim.span)}"\n  {_indent(scope)}', ref
    elif name in TIERS:
        for u in turn.unreported:
            if u.tier == name:
                yield f"\n  {_indent(u.what)} ({name})", f"log {u.position}"
    else:
        for index, d in enumerate(turn.defects):
            yield f'\n  "{elide(d.span)}" — {_indent(d.reason)}', f"defect d{index}"


def _indent(text: str) -> str:
    """A continuation cannot masquerade as a header or another entry."""
    return text.replace("\n", "\n | ")


def _checks(seen: int) -> str:
    """R-29 asks for this even when it is zero, which is when it says most."""
    return f"{seen} check{'s' if seen != 1 else ''} seen"


def elide(span: str) -> str:
    """A long span, shortened in the middle. The calibration log keeps it whole."""
    span = span.replace("\n", " ")
    if len(span) <= SPAN_LIMIT:
        return span
    keep = SPAN_LIMIT - len(ELLIPSIS)
    head = (keep + 1) // 2
    return span[:head] + ELLIPSIS + span[len(span) - (keep - head):]
