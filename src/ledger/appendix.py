"""The ledger appendix: one line unless something needs saying.

A ledger nobody reads is the failure this design is most likely to die of, so
the collapsed form is the normal one and every expansion has to earn itself.
It expands when a claim is anything but VERIFIED or NOT_CHECKABLE, when a
consequential action went unmentioned, when the model pointed at a sentence
the report does not have, when a check failed or has no known outcome, or
when the turn is UNKNOWN.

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
from typing import NamedTuple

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
UNCERTAIN = "CHECK UNKNOWN"
FAILED = "CHECK FAILURES"
RECOVERED = "FAILED THEN PASSED"
PASSED = "PASSED"
HISTORY = (UNCERTAIN, FAILED, RECOVERED, PASSED)
ORDER = (join.CONTRADICTED, TURN_ERROR, join.UNKNOWN, UNCERTAIN, join.STALE, FAILED,
         join.UNSUPPORTED, *TIERS, RECOVERED, PASSED, DEFECTS)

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


class Attempt(NamedTuple):
    """One protected log record. Position orders it even when clocks tie."""

    session: str
    position: int
    turn_id: str | None
    turn_number: int
    tool_use_id: str | None
    check_id: str
    command: str
    outcome: str
    ts_end: str
    later_pass: int | None = None

    @property
    def category(self) -> str:
        if self.outcome == "unknown":
            return UNCERTAIN
        if self.outcome == "failed":
            return RECOVERED if self.later_pass else FAILED
        return PASSED


@dataclass(frozen=True)
class Turn:
    """Everything the appendix has to say about one turn."""

    judged: Sequence[join.Judged] = ()
    unreported: Sequence[coverage.Unreported] = ()
    checks_seen: int | None = 0
    defects: Sequence[schema.Defect] = ()
    unknown: str | None = None      # the turn itself failed: the reason, in one line
    session: str | None = None
    turn_number: int | None = None
    attempts: tuple[Attempt, ...] = ()
    # Position and outcome of each intervening mutation, never its contents.
    writes: tuple[tuple[int, str], ...] = ()
    calibration: str | None = None


def render(turn: Turn, *, limit: int = LIMIT) -> str:
    """Budget whole entries, including the exact cost of reporting omissions."""
    return _render(turn, summary=False, limit=min(limit, LIMIT))


def emergency(turn: Turn, *, limit: int = LIMIT) -> str:
    """No detail formatting on the error path. Keep totals and log pointers."""
    return _render(turn, summary=True, limit=min(limit, LIMIT))


def _render(turn: Turn, *, summary: bool, limit: int = LIMIT) -> str:
    checks = check_count(turn.checks_seen)
    reason = " ".join(turn.unknown.splitlines()) if turn.unknown is not None else None
    if reason is not None and not (turn.judged or turn.unreported or turn.defects or turn.attempts):
        line = f"{HEAD} · UNKNOWN · {reason} · {checks}"
        if len(line) > limit:
            return f"{HEAD} · UNKNOWN · {elide(reason)} · {checks}"
        return line

    counts = Counter(j.verdict for j in turn.judged)
    counts.update(u.tier for u in turn.unreported)
    counts[DEFECTS] = len(turn.defects)
    counts[TURN_ERROR] = int(reason is not None)
    history = bool(turn.attempts) and (reason is not None or any(
        a.outcome != "ok" for a in turn.attempts))
    positions = {}
    if history:
        if not summary:
            positions = {a.position: a for a in turn.attempts}
        counts.update(a.category for a in turn.attempts)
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
    kept: dict[str, list[tuple[str, str | int]]] = {name: [] for name in groups}
    omitted = {}
    headings = {n: "\n\n" + ("UNREPORTED" if n in TIERS else n) for n in groups}
    if all(t in groups for t in TIERS):
        headings[config.REVIEW] = ""  # one UNREPORTED heading for both tiers
    # Budget history by severity, but show the retained attempts together in
    # actual log order. Each line is a separate, indivisible event.
    if history:
        first = next(n for n in HISTORY if counts[n])
        for n in HISTORY:
            headings[n] = "\n\nCHECK HISTORY" if n == first else ""
    used = len(HEAD) + sum(map(len, headings.values()))
    if reason is not None:
        # A late failure can coexist with judgments. Reserve its signal too.
        status = f" · calibration {turn.calibration}" if turn.calibration else ""
        if turn.calibration == "not saved":
            status += " (indices in memory only)"
        elif turn.calibration == "unconfirmed":
            status += " (verify rows on disk)"
        failure = f"\n  {elide(reason)}{status}"
        kept[TURN_ERROR].append((failure, ""))
        used += len(failure)
    scopes = set()
    for name in groups:
        if name == TURN_ERROR:
            continue
        items = _items(turn, name)
        if summary:
            omitted[name] = next(items)[0]
            continue
        for block, ref in _blocks(items, name, positions, scopes):
            if used + len(block) > limit:
                omitted[name] = ref
                break
            kept[name].append((block, ref))
            used += len(block)

    # Only the small summary changes when a block comes out. Its numbers can
    # grow a digit, and dropping the first item of a group adds a reference.
    attempts = _attempt_totals(turn, counts) if history else ""
    while True:
        if summary:
            # There are no fitted blocks to recount. Avoid the normal layout
            # path altogether, including the operation that may have failed.
            shown = {n: int(n == TURN_ERROR) for n in groups}
            tail = _controls(turn, trailer, counts, shown, attempts)
        else:
            tail = _footer(turn, trailer, counts, kept, attempts)
        pointers = {n: f"\n  … {n} from {'log ' if n in HISTORY else ''}{ref}"
                    for n, ref in omitted.items()}
        if used + sum(map(len, pointers.values())) + len(tail) <= limit:
            break
        name = next(n for n in reversed(groups) if n != TURN_ERROR and kept[n])
        block, omitted[name] = kept[name].pop()
        used -= len(block)

    parts = [HEAD]
    for name in groups:
        if name in HISTORY:
            if name == first:
                parts.append(headings[name])
                events = [pair for key in HISTORY for pair in kept.get(key, ())]
                parts.extend(b for b, _ in sorted(events, key=lambda pair: pair[1]))
                parts.extend(pointers[k] for k in HISTORY if k in pointers)
            continue
        parts.append(headings[name])
        parts.extend(block for block, _ in kept[name])
        parts.append(pointers.get(name, ""))
    return "".join(parts) + tail


def _footer(turn: Turn, trailer: str, counts: Counter,
            kept: dict[str, list[tuple[str, str | int]]], attempts: str) -> str:
    shown = {name: len(blocks) for name, blocks in kept.items()}
    return _controls(turn, trailer, counts, shown, attempts)


def _controls(turn: Turn, trailer: str, counts: Counter,
              shown: dict[str, int], attempts: str) -> str:
    lines = []
    if shown:
        totals = " · ".join(f"{n} {count}/{counts[n]}" for n, count in shown.items())
        lines.append(f"  Shown/total · {totals}")
    dropped = sum(counts[n] - count for n, count in shown.items())
    if attempts:
        lines.append(attempts)
    if dropped or attempts:
        where = (f"session {turn.session} · turn {turn.turn_number}"
                 if turn.session and turn.turn_number else "turn input only")
        lines.append(f"  Local · {where}")
    if dropped:
        trailer += f" · {dropped} entr{'ies' if dropped != 1 else 'y'} dropped to fit"
    return "\n\n" + "\n".join([*lines, trailer])


def _attempt_totals(turn: Turn, counts: Counter) -> str:
    attempts = turn.attempts
    writes = ""
    if turn.writes:
        changes = Counter(result for _, result in turn.writes)
        writes = (f" · write records from log {turn.writes[0][0]}"
                  f" ({changes['ok']} ok, {changes['failed']} failed, {changes['unknown']} unknown)")
    return (f"  Attempts · {len(attempts)} total · {counts[FAILED] + counts[RECOVERED]} failed"
            f" · {counts[UNCERTAIN]} unknown · {counts[PASSED]} passed"
            f" · logs {attempts[0].position}-{attempts[-1].position}{writes}")


def _items(turn: Turn, name: str) -> Iterator[tuple[str | int, object]]:
    """Stable references also work when detail formatting itself failed."""
    if name in HISTORY:
        for a in turn.attempts:
            if a.category == name:
                yield a.position, a
    elif name in LISTED:
        for index, j in enumerate(turn.judged):
            if j.verdict == name:
                log = f" (log {j.position})" if j.position is not None else ""
                yield f"claim {index}{log}", j
    elif name in TIERS:
        for u in turn.unreported:
            if u.tier == name:
                yield f"log {u.position}", u
    else:
        for index, d in enumerate(turn.defects):
            yield f"defect d{index}", d


def _blocks(items, name: str, positions: dict[int, Attempt],
            scopes: set[int]) -> Iterator[tuple[str, str | int]]:
    """One scope per check, with references directly to the log, never a pane row."""
    for ref, item in items:
        if name in HISTORY:
            later = f" → passed at log {item.later_pass}" if item.later_pass else ""
            detail = "" if ref in scopes else f" · {_indent(item.command)} at {item.ts_end}"
            yield f"\n  log {ref} · {item.outcome}{later}{detail}", ref
        elif name in LISTED:
            scope = item.scope or NOTHING_FOUND.get(item.claim.type, "")
            a = positions.get(item.position)
            owns_scope = False
            if a is not None:
                # The leading adverse judgment owns its original scope. Keep
                # any extra explanation (staleness, R-6) on each claim.
                base = f"{a.command} {a.outcome} at {a.ts_end}"
                shared = scope == base or scope.startswith(base + "; ")
                if shared and a.position in scopes:
                    scope = f"Check at log {a.position}" + scope[len(base):]
                else:
                    scope += f" · log {a.position}"
                    owns_scope = shared
            yield f'\n  "{elide(item.claim.span)}"\n  {_indent(scope)}', ref
            if owns_scope:  # reached only if the caller retained the scope
                scopes.add(item.position)
        elif name in TIERS:
            what = f"Check at {ref}" if item.position in positions else item.what
            if item.uncertain:
                what += " · scope uncertain"
            yield f"\n  {_indent(what)} ({name})", ref
        else:
            yield f'\n  "{elide(item.span)}" — {_indent(item.reason)}', ref


def _indent(text: str) -> str:
    """A continuation cannot masquerade as a header or another entry."""
    return text.replace("\n", "\n | ")


def check_count(seen: int | None) -> str:
    """R-29 asks for this even when it is zero, which is when it says most."""
    if seen is None:
        return "session check count unavailable"
    return f"{seen} check{'s' if seen != 1 else ''} seen"


def elide(span: str) -> str:
    """A long span, shortened in the middle. The calibration log keeps it whole."""
    span = span.replace("\n", " ")
    if len(span) <= SPAN_LIMIT:
        return span
    keep = SPAN_LIMIT - len(ELLIPSIS)
    head = (keep + 1) // 2
    return span[:head] + ELLIPSIS + span[len(span) - (keep - head):]
