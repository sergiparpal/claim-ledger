#!/usr/bin/env python3
"""What daily use of the ledger has recorded, read back for the questions it raised.

    python3 tools/daily_use.py recording [--root PROJECT] [--transcripts DIR] [SESSION ...]
    python3 tools/daily_use.py latency [--root PROJECT] [--transcripts DIR]
    python3 tools/daily_use.py verdicts [--root PROJECT] [--spans]
    python3 tools/daily_use.py defects [--root PROJECT] [--spans]
    python3 tools/daily_use.py referents [--root PROJECT]
    python3 tools/daily_use.py misplaced [--root PROJECT] [--labels FILE]
    python3 tools/daily_use.py earlier [--root PROJECT] [--since TS] [--labels FILE] [--spans]

`recording` sets every tool call in a session's Claude Code transcript beside
the session's evidence log. A call the recorder's matcher covers that left no
record, or a record no call accounts for, is a hole in the log, and every
verdict above a hole is uninterpretable: this is the phase-0 check of SPEC §
Build order, made for any session. With no SESSION it checks every session
found in both places, and it exits 1 when it finds a hole.

`latency` pairs every Stop the hook ran with the report it captured: how long
the hook took, from the `durationMs` Claude Code writes into the transcript
(the only record of it), and how the turn ended. An empty answer writes nothing
to claims.jsonl and no line to errors.log, and is told from a hook that never
ran only by the appendix in the transcript, `0 verified, 0 unchecked`. The
`x fast` column is a rough guess at how slow the route was: the hook's time
against what the fast run of 17 October 2026 would have taken over the claims
kept, read at 3.2 characters a token. Last, the turns are summed up by the
configuration their session opened with, the sha256 of claim-ledger.toml that
I-8 keeps for each session, so that a turn that left no claim, past the
deadline, empty or refused, counts with the configuration it ran under: how
the turns ended, how many passed the deadline, and how long the answered ones
took, at the median, at the 90th percentile and at most, and for each 1,000
characters of report. Beside each hash stands the route claims.jsonl names for
its turns.

`verdicts` lists the `VERIFIED` claims a person should read, of the two kinds
docs/DECISIONS.md records: a claim verified on one of several referents while
another reaches nothing, and a claim with a negative word in it, which may be
verified by the write it denies. Both are candidates, not findings, and the
negative words are a short list in Spanish and English.

`defects` shows how each span the extractor returned and the report does not
contain differs from the nearest text in the report. Since the sentence
contract of 18 October 2026 the model returns numbers, not text, and a defect
is a number naming no sentence; those are listed as such.

`referents` counts, for each route in claims.jsonl, the checkable claims whose
referents the join could match at all (`usable` in tools/measure_route.py),
judged against PROJECT's configuration as it is now, and how many of the
UNSUPPORTED ones could match nothing. Such a claim stays UNSUPPORTED whatever
the log holds, and recall, matched by sentence and type, does not see it.

`misplaced` counts, for each route in claims.jsonl, the `VERIFIED` claims that
match a pattern the readings of 19 and 20 November 2026 found behind verdicts
that do not hold (docs/DECISIONS.md). `fallback`: a `suite_passed` naming no
check, so verified through the one-check fallback on whatever check the session
ran; since 0.3.9, of 10 December 2026, that check counts against such a claim,
never for it, so `fallback` finds only claims an older join recorded. `earlier`: decided by a record of an earlier turn, which is how a plan's
steps read as verified. R-6 admitted such a record until 0.3.7, of 28 November
2026; since then the join makes such a claim `UNSUPPORTED`, so `earlier` finds
only claims an older join recorded, and on those, the labels 0.3.7 takes away.
A turn's own records are those the join takes for it: of the log as it stood
when the turn ended, those of the prompt the turn answers. A file change in a
turn whose own records hold a `git commit` is left out, as the join leaves it
out, since committing an earlier write is what it says. `alias`: a
`suite_passed` that reached its check only through [checks.aliases], judged
against PROJECT's configuration as it is now. `other-run`: of the records the
claim's referents reach, among those the join was given, several differ in what
they ran, so the command the scope carries may not be the one the claim is
about; runs of the same command are left out, since the scope reads the same
whichever of them it names. `later-pass`: the record that decided passed while
another the referents reach, anywhere in the log before it, failed. That is as
much as the log can show of a claim that tells of a failure and rests on a
later pass; whether the sentence tells of one is a reading's to say.
`fallback` or `earlier` is the count that stands for the patterns, on claims
0.3.7 and 0.3.8 recorded `fallback` alone, and on claims 0.3.9 records neither; `alias` is shown beside it, since of
the 17 claims read by hand that it flagged and the other two did not, 1 did not
hold. `other-run` and `later-pass` are shown beside it too, and are lists to
read rather than counts: on the route of 20 November 2026, `other-run` flags 30
of 441 labels and 4 of those 30 do not hold, against 4 of the 80 labels read at
random (docs/DECISIONS.md, 2 December 2026). With --labels FILE the
patterns are first set against a reading by hand, one JSON object a line,
{"claim_id": ..., "label": ...}: `ok` for a `VERIFIED` that holds, or what is
wrong with one, `plan` for a step still to come, `desc` for a description,
`fallback` or `alias` for a claim verified on a check it does not describe;
and, in the reading of 8 November 2026,
`other-hand` for the result of a program run by hand verified on a check,
`other-run` for one run of a command verified on another, and `neg` for a
claim denying a write verified on a write to the same file; and, in the reading
of 2 December 2026, `later-pass` for a claim that tells of a failure and rests
on a run of the same check or command that passed afterwards. A claim whose
record the log no longer holds is counted apart.

`earlier` lists the claims the join made `UNSUPPORTED` because only a record
of an earlier turn would have verified them: the labels 0.3.7 takes away in
daily use, now that R-6 counts such a record against a claim, never for it.
join.py writes its note after such a claim's scope, so they are read off
claims.jsonl as recorded, and no join is replayed. claims.jsonl does not say
which version recorded a row, so --since TS, the time the project's release
copy moved to 0.3.7, counts only the claims recorded from TS on, and the
`VERIFIED` ones among them, to give the share taken of what an earlier join
would have verified, which is those two together. With --labels FILE each is
set against a reading by hand in `misplaced`'s words, said of the `VERIFIED`
an earlier join would have given it: `ok` for one that would have held, so a
label lost, and any other for one that would not have, so rightly taken.

Transcripts are read from where Claude Code keeps them for PROJECT, or from
--transcripts. Nothing is written anywhere.

`verdicts`, `defects` and `earlier` print the extractor's spans only with
--spans: without it, `verdicts` and `earlier` show claim ids, referents and the
record that decided, and `defects` only the text that changed. A report read beside the extractor's
list is annotated against it (docs/ANNOTATING.md), so ask for the spans on
reports already annotated, or knowingly.
"""

from __future__ import annotations

import argparse
import dataclasses
import difflib
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "src"), str(REPO / "tools")]

from ledger import config, evidence, join, record, turn  # noqa: E402
import measure_route  # noqa: E402  the fast run, the yardstick for "x fast"

CHARS_PER_TOKEN = 3.2      # characters of answer per output token, 17 October 2026
HOOK_OVERHEAD_S = 0.1      # the pipeline around the call, as the too-long turns took
NEGATIVE = re.compile(r"(?<!\w)(no|ni|sin|nada|nunca|not|never|nothing|none|without)(?!\w)"
                      r"|n't", re.IGNORECASE)
SIZES = ((0, 3000), (3000, 6000), (6000, 10000), (10000, 1_000_000))
LABELS = ("ok", "plan", "desc", "fallback", "alias",   # what a reading by hand may say
          "other-hand", "other-run", "neg", "later-pass")
FLAGGED = {"fallback", "earlier"}                      # the patterns the count stands on
#: What join.py writes after the scope of a claim that only a record of an
#: earlier turn would verify (R-6), and after no other.
EARLIER_SUFFIX = "; " + join.EARLIER_NOTE


class LabelError(Exception):
    """A reading by hand that cannot be read as one."""


def recording(args) -> int:
    """Every call beside its record. Three kinds of unrecorded call are not holes:
    one recorded under the session this one resumed, whose history its transcript
    carries over; one the harness refused or blocked, which fires no hook (R-44);
    and one cancelled before a result came back. A failed call does fire one, so
    an error with no record is shown with its first line, which tells the two
    apart. A call that ran with no record anywhere, and a record no call
    accounts for, are holes."""
    covered = set(json.loads((REPO / "hooks" / "hooks.json").read_text(encoding="utf-8"))
                  ["hooks"]["PostToolUse"][0]["matcher"].split("|"))
    folder = _transcripts(args)
    logs = sorted((args.root / evidence.STATE_DIR / "sessions").glob("*.jsonl"))
    records, unreadable = {}, {}
    for log in logs:
        try:
            records[log.stem] = {e.record.get("tool_use_id") for e in evidence.read(log)}
        except evidence.EvidenceError as e:
            unreadable[log.stem] = str(e)
    anywhere = set().union(*records.values()) if records else set()
    sessions = args.sessions or sorted(log.stem for log in logs if (folder / log.name).exists())
    holes = 0
    for session in sessions:
        if session in unreadable:
            print(f"{session[:8]}  the log cannot be read: {unreadable[session]}")
            holes += 1
            continue
        if not (folder / f"{session}.jsonl").exists():
            print(f"{session[:8]}  no transcript in {folder}: not checked")
            continue
        # A subagent's calls are recorded too, and its transcript sits beside the session's.
        calls = [call for path in [folder / f"{session}.jsonl",
                                   *sorted((folder / session).rglob("*.jsonl"))]
                 for call in _tool_calls(path)]
        here = records.get(session, set())
        mine = [c for c in calls if c["name"] in covered]
        unrecorded = [c for c in mine if c["id"] not in here]
        carried = [c for c in unrecorded if c["id"] in anywhere]
        ran = [c for c in unrecorded if c["id"] not in anywhere and c["result"] == "ran"]
        erred = [c for c in unrecorded if c["id"] not in anywhere and c["result"] == "error"]
        cancelled = [c for c in unrecorded if c["id"] not in anywhere
                     and c["result"] == "no result"]
        stray = sorted(here - {c["id"] for c in calls})
        tools = ", ".join(f"{name} {n}" for name, n in Counter(c["name"] for c in calls).items())
        print(f"{session[:8]}  {len(calls)} calls ({tools or 'none'}); of the {len(mine)} the "
              f"recorder covers, {len(mine) - len(unrecorded)} recorded here, {len(carried)} "
              f"under an earlier session, {len(erred)} errors and {len(cancelled)} cancelled "
              f"with no record, {len(ran)} ran with no record; "
              f"{len(stray)} records with no call")
        for call in ran:
            print(f"    ran, no record:  {call['name']} {call['id']} {call['summary'][:70]}")
        for call in erred:
            print(f"    error, no record: {call['name']} {call['id']}: {call['error']}")
        for tool_use_id in stray:
            print(f"    record, no call: {tool_use_id}")
        holes += len(ran) + len(stray)
    print(f"\n{len(sessions)} sessions, {holes} holes")
    return 1 if holes else 0


def latency(args) -> int:
    runs = _stop_runs(_transcripts(args))
    errors = _errors(args.root)
    kept = _kept(args.root)
    headers = []
    for path in sorted((args.root / evidence.STATE_DIR / turn.REPORTS).glob("*.md")):
        try:
            headers.append(turn.read_capture(path)[0])
        except turn.TurnError as e:
            print(f"skipped: {e}")
    captures = defaultdict(list)
    for header in headers:
        captures[header["session"]].append(header["captured"])
    turns = []
    for header in headers:
        session, number = header["session"], int(header["turn_number"])
        captured, chars = header["captured"], int(header["report_chars"])
        # The hook's run for this turn ends after its capture and before the next one's.
        later = [c for c in captures[session] if c > captured]
        until = min(later) if later else "~"
        run = next((r for r in runs.get(session, []) if captured <= r[0] < until), None)
        what = kept.get((session, number))
        turns.append({"captured": captured, "session": session, "turn": number,
                      "chars": chars, "seconds": run[1] / 1000 if run else None,
                      "ended": ending(errors.get((session, number)), what, run),
                      "claims": what["claims"] if what else 0,
                      "defects": what["defects"] if what else 0,
                      "kept_chars": what["chars"] if what else 0,
                      "route": what["route"] if what else None})
    print(f"{'captured UTC':16}  {'session':8} {'n':>2} {'chars':>6} {'hook s':>6}  "
          f"{'ended':14} {'claims':>6} {'defects':>7} {'x fast':>6}")
    for t in sorted(turns, key=lambda t: t["captured"]):
        print(f"{t['captured'][:16]:16}  {t['session'][:8]} {t['turn']:>2} {t['chars']:>6} "
              f"{_seconds(t['seconds']):>6}  {t['ended']:14} {t['claims']:>6} "
              f"{t['defects']:>7} {_times_fast(t):>6}")
    print("\nended: " + ", ".join(f"{k} {n}" for k, n in Counter(t["ended"] for t in turns)
                                   .most_common()))
    reached = [t for t in turns if t["ended"] in ("answered", "empty answer", "deadline")]
    print(f"of the {len(reached)} turns whose call answered or ran out of time, "
          f"{sum(1 for t in reached if t['ended'] == 'deadline')} passed the deadline and "
          f"{sum(1 for t in reached if t['ended'] == 'empty answer')} came back empty")
    days = defaultdict(list)
    for t in reached:
        days[t["captured"][:10]].append(t)
    for day, those in sorted(days.items()):
        answered = [t["seconds"] for t in those if t["ended"] == "answered" and t["seconds"]]
        print(f"  {day}: {len(those):>2} turns, "
              f"{sum(1 for t in those if t['ended'] == 'deadline'):>2} past the deadline, "
              f"{sum(1 for t in those if t['ended'] == 'empty answer')} empty; answered in "
              + (f"{statistics.median(answered):.1f}s median" if answered else "-"))
    for low, high in SIZES:
        those = [t for t in reached if low <= t["chars"] < high]
        sized = f"{low}-{high - 1}" if high < SIZES[-1][1] else f"{low} or more"
        print(f"  reports of {sized:>11} characters: {len(those):>2} turns, "
              f"{sum(1 for t in those if t['ended'] == 'deadline'):>2} past the deadline")
    _by_configuration(args.root, turns)
    return 0


def _by_configuration(root: Path, turns: Sequence[Mapping]) -> None:
    """The turns summed up by the configuration their session opened with (I-8).

    A turn that left no claim, past the deadline, empty or refused, names no
    route, so the session's opening hash, not a claim's route, is what groups
    the turns; the routes shown beside it are those its answered turns named.
    """
    groups = defaultdict(list)
    for t in turns:
        groups[record.read_config_baseline(root, t["session"])].append(t)
    print(f"\nby the configuration each session opened with, the sha256 of "
          f"{config.CONFIG_FILENAME} (I-8):")
    for digest, those in sorted(groups.items(),
                                key=lambda kv: min(t["captured"] for t in kv[1])):
        those = sorted(those, key=lambda t: t["captured"])
        routes = list(dict.fromkeys(t["route"] for t in those if t["route"]))
        sessions = len({t["session"] for t in those})
        print(f"  {digest[:12] if digest else 'none recorded'}  "
              f"{'; '.join(routes) or 'no claim kept'}, "
              f"{those[0]['captured'][:10]} to {those[-1]['captured'][:10]}, "
              f"{len(those)} turn{'s' if len(those) != 1 else ''} in {sessions} "
              f"session{'s' if sessions != 1 else ''}")
        ended = Counter(t["ended"] for t in those)
        late = ended.pop("deadline", 0)
        print("      " + ", ".join([f"{k} {n}" for k, n in ended.most_common()]
                                   + [f"{late} past the deadline"]))
        answered = [t for t in those if t["ended"] == "answered"]
        timed = [t for t in answered if t["seconds"]]
        untimed = len(answered) - len(timed)
        if not timed:
            if untimed:
                print(f"      no hook time found for the {untimed} answered")
            continue
        seconds = [t["seconds"] for t in timed]
        per = [t["seconds"] / t["chars"] * 1000 for t in timed if t["chars"]]
        print(f"      answered in {statistics.median(seconds):.1f}s median, "
              f"{measure_route.percentile(seconds, 90):.1f}s at the 90th percentile, "
              f"{max(seconds):.1f}s at most"
              + (f"; {statistics.median(per):.2f}s for each 1,000 characters of report"
                 if per else "")
              + (f"; no hook time found for {untimed} more answered" if untimed else ""))


def ending(error: str | None, kept: Mapping | None, run: tuple | None) -> str:
    """How a turn's extraction ended, from what the ledger and the transcript hold."""
    if error:
        code = re.search(r"HTTP (\d{3})", error)
        if "deadline" in error:
            return "deadline"
        if code:
            return f"http {code.group(1)}"
        if "characters, over the" in error:
            return "too long"
        return "unknown"
    if kept:
        return "answered"
    if run is None:
        return "no hook found"
    if "0 verified, 0 unchecked" in run[2] and "EXTRACTION DEFECTS" not in run[2]:
        return "empty answer"
    return "unclear"


def verdicts(args) -> int:
    rows = [row for row in _claim_rows(args.root) if row.get("row") == "claim"
            and row.get("verdict") == "VERIFIED"]
    logs: dict[str, list] = {}
    partial = []
    for row in rows:
        if row["type"] not in ("command_run", "file_changed") or len(row["referents"]) < 2:
            continue
        if row["session"] not in logs:
            try:
                logs[row["session"]] = evidence.read(
                    evidence.session_log(args.root, row["session"]))
            except evidence.EvidenceError as e:
                print(f"  skipped: {e}")
                logs[row["session"]] = []
        before = [e for e in logs[row["session"]] if e.position <= row["position"]]
        if not before or before[-1].position != row["position"]:
            continue                       # the log no longer holds what decided it
        names = join.names_command if row["type"] == "command_run" else join.names_path
        unreached = [r for r in row["referents"] if not names([r], before[-1].record)]
        if unreached:
            nowhere = [r for r in unreached if not any(names([r], e.record) for e in before)]
            partial.append((row, unreached, nowhere))
    print(f"VERIFIED on one referent while another does not reach the record that "
          f"verified it: {len(partial)}")
    for row, unreached, nowhere in partial:
        print(f"  {row['claim_id']}  {row['type']}  referents {row['referents']}; not "
              f"reached {unreached}" + (f", of them reaching nothing at all {nowhere}"
                                        if nowhere else ""))
        _show(row, args.spans)
    negated = [row for row in rows if NEGATIVE.search(row["span"])]
    print(f"\nVERIFIED with a negative word in the span: {len(negated)}")
    for row in negated:
        print(f"  {row['claim_id']}  {row['type']}  referents {row['referents']}")
        _show(row, args.spans)
    return 0


def referents(args) -> int:
    cfg = config.load(args.root / config.CONFIG_FILENAME)
    commands = measure_route.recorded_commands(args.root)
    routes = defaultdict(list)
    for row in _claim_rows(args.root):
        if row.get("row") == "claim" and row.get("type") in measure_route.CHECKABLE:
            route = row.get("route") or {}
            routes[(route.get("model", "?"), route.get("prompt_version", "?"))].append(row)
    print(f"checkable claims whose referents the join could match, against "
          f"{config.CONFIG_FILENAME} as it is now")
    for (model, prompt), rows in sorted(routes.items()):
        matches = [measure_route.usable(row["type"], row.get("referents") or [], cfg,
                                        args.root, commands) for row in rows]
        turns = {(row["session"], row["turn_number"]) for row in rows}
        cells = [f"{kind} {sum(m for row, m in zip(rows, matches) if row['type'] == kind)} of "
                 f"{sum(1 for row in rows if row['type'] == kind)}"
                 for kind in measure_route.CHECKABLE]
        unsupported = [m for row, m in zip(rows, matches) if row.get("verdict") == "UNSUPPORTED"]
        print(f"  {model}, {prompt}, {len(turns)} turn{'s' if len(turns) != 1 else ''}: "
              f"{sum(matches)} of {len(rows)} "
              f"({sum(matches) / len(rows):.0%}); {', '.join(cells)}; of {len(unsupported)} "
              f"UNSUPPORTED, {unsupported.count(False)} could match nothing")
    return 0


def misplaced(args) -> int:
    cfg = config.load(args.root / config.CONFIG_FILENAME)
    labels = _hand_labels(args.labels) if args.labels else None
    judged, unreadable = _misplacement(args.root, cfg)
    if labels is not None:
        _calibrate(judged, labels, args.labels)
        print()
    routes = defaultdict(list)
    for row, found in judged:
        route = row.get("route") or {}
        routes[(route.get("model", "?"), route.get("prompt_version", "?"))].append((row, found))
    print(f"VERIFIED claims by route, and those that match a pattern; alias judged against "
          f"{config.CONFIG_FILENAME} as it is now")
    for (model, prompt), group in sorted(routes.items(), key=lambda kv: min(
            str(row.get("ts", "")) for row, _ in kv[1])):
        known = [found for _, found in group if found is not None]
        turns = {(row["session"], row["turn_number"]) for row, _ in group}
        days = sorted(str(row.get("ts", ""))[:10] for row, _ in group)
        count = Counter(pattern for found in known for pattern in found)
        flagged = sum(1 for found in known if found & FLAGGED)
        print(f"  {model}, {prompt}, {days[0]} to {days[-1]}, {len(turns)} "
              f"turn{'s' if len(turns) != 1 else ''}: {len(group)} VERIFIED"
              + (f", {len(group) - len(known)} of them without their record"
                 if len(known) < len(group) else ""))
        if not known:
            continue
        print(f"      fallback {count['fallback']}, earlier {count['earlier']} (not counting "
              f"{count['committed']} file change{'s' if count['committed'] != 1 else ''} in a "
              f"turn that ran git commit), alias {count['alias']}, "
              f"other-run {count['other-run']}, later-pass {count['later-pass']}; "
              f"fallback or earlier {flagged} of {len(known)} ({flagged / len(known):.0%})")
        unread = [found for row, found in group
                  if found is not None and labels is not None and row["claim_id"] not in labels]
        if unread and len(unread) < len(known):     # some of this route was read
            print(f"      of the {len(unread)} not read by hand, "
                  f"{sum(1 for found in unread if found & FLAGGED)} flagged")
    for session, error in sorted(unreadable.items()):
        print(f"  {session[:8]}  the log cannot be read: {error}")
    return 0


def _misplacement(root: Path, cfg: config.Config) -> tuple[list[tuple[dict, set[str] | None]],
                                                             dict[str, str]]:
    """Every VERIFIED claim with the patterns it matches, or with None when the log
    no longer holds the record that decided it; and the logs that cannot be read.

    The record at the claim's position is the one that decided it only if its
    end time is the one the claim's scope carries: a log replaced since would
    otherwise lend the claim a stranger's record.
    """
    unaliased = dataclasses.replace(cfg, aliases={})
    logs: dict[str, list[evidence.Entry]] = {}
    positions: dict[str, dict[int, evidence.Entry]] = {}
    turns: dict[tuple, list[evidence.Entry]] = {}
    unreadable: dict[str, str] = {}
    judged = []
    for row in _claim_rows(root):
        if row.get("row") != "claim" or row.get("verdict") != "VERIFIED":
            continue
        session = row.get("session")
        if session not in logs:
            try:
                logs[session] = evidence.read(evidence.session_log(root, session))
            except evidence.EvidenceError as e:
                logs[session], unreadable[str(session)] = [], str(e)
            positions[session] = {e.position: e for e in logs[session]}
        decided = positions[session].get(row.get("position"))
        if decided is None or str(decided.record.get("ts_end")) not in str(row.get("scope")):
            judged.append((row, None))
            continue
        turn_of = (session, row.get("turn_id"), row.get("turn_number"))
        if turn_of not in turns:
            turns[turn_of] = _own(logs[session], row.get("turn_id"), row["turn_number"])
        before = [e for e in logs[session] if e.position <= decided.position]
        judged.append((row, _patterns(row, decided, cfg, unaliased, turns[turn_of], before)))
    return judged, unreadable


def _own(entries: Sequence[evidence.Entry], turn_id: str | None,
         number: int) -> list[evidence.Entry]:
    """A turn's own records, as the join took them (R-6).

    The join was given the log as it stood when the turn ended, every record
    numbered up to the turn's own number, and turn.py's _slice picked the turn's
    records out of it by the prompt they answer, or by number where the harness
    gave no prompt id. A record with no number cannot be placed, so it is kept.
    A prompt a Stop hook sent back runs through several Stops, so a later Stop's
    own records include the earlier Stops' of that prompt.
    """
    seen = [e for e in entries if not isinstance(e.record.get("turn_number"), int)
            or e.record["turn_number"] <= number]
    if turn_id is not None:
        return [e for e in seen if e.record.get("turn_id") == turn_id]
    return [e for e in seen if e.record.get("turn_id") is None
            and e.record.get("turn_number") == number]


def _patterns(row: Mapping, decided: evidence.Entry, cfg: config.Config,
              unaliased: config.Config, own: Sequence[evidence.Entry],
              before: Sequence[evidence.Entry]) -> set[str]:
    """The patterns a VERIFIED claim matches, given the record that decided it, its
    turn's own records, and the log up to that record."""
    found = set()
    record = decided.record
    referents = row.get("referents") or []
    if row.get("type") == "suite_passed":
        if not referents:
            found.add("fallback")        # named nothing: the join's one-check fallback
        elif (record.get("check_id") in join.check_ids_for(referents, cfg)[0]
              and record.get("check_id") not in join.check_ids_for(referents, unaliased)[0]):
            found.add("alias")
    mine = {entry.position for entry in own}
    if decided.position not in mine:
        # A file change in a turn that committed says what the commit took in,
        # and an earlier write is what it took in: the exception R-6 keeps.
        committed = any(join.names_command(["git commit"], entry.record) for entry in own)
        found.add("committed" if row.get("type") == "file_changed" and committed
                  else "earlier")
    if row.get("type") in ("command_run", "suite_passed"):
        # The join takes the last record its referents reach, of those it was
        # given, so where several differ in what they ran, the command the scope
        # carries may not be the one the claim is about. Runs of the same command
        # are left out: the scope reads the same whichever of them it names.
        reached = _reached(row, own if decided.position in mine else before, cfg, decided)
        if len({_ran(entry) for entry in reached}) > 1:
            found.add("other-run")
    if record.get("outcome") == "ok" and any(
            entry.record.get("outcome") == "failed"
            for entry in _reached(row, before, cfg, decided)):
        found.add("later-pass")
    return found


def _ran(entry: evidence.Entry) -> str:
    """What a record says was run, as a scope would name it."""
    return str(entry.record.get("command") or entry.record.get("check_id"))


def _reached(row: Mapping, entries: Sequence[evidence.Entry], cfg: config.Config,
             decided: evidence.Entry) -> list[evidence.Entry]:
    """The records a claim's referents reach, as the join's own matchers reach them.

    A `suite_passed` that named no check reached its record through the one-check
    fallback, so what it reaches is every run of the check its label rests on.
    """
    referents = row.get("referents") or []
    kind = row.get("type")
    if kind == "command_run":
        return [e for e in entries if join.names_command(referents, e.record)]
    if kind == "file_changed":
        return [e for e in entries if join.names_path(referents, e.record)]
    if kind == "suite_passed":
        wanted = (join.check_ids_for(referents, cfg)[0] if referents
                  else {decided.record.get("check_id")})
        return [e for e in entries if e.record.get("kind") == "check"
                and e.record.get("check_id") in wanted]
    return []


def _calibrate(judged: Sequence[tuple[dict, set[str] | None]], labels: Mapping[str, str],
               path: Path) -> None:
    """How the patterns fare on the claims a person read."""
    labelled = [(row, found, labels[row["claim_id"]]) for row, found in judged
                if row["claim_id"] in labels]
    stray = sorted(set(labels) - {row["claim_id"] for row, _, _ in labelled})
    lost = [row for row, found, _ in labelled if found is None]
    read = [(found, label, row) for row, found, label in labelled if found is not None]
    wrong = Counter(label for _, label, _ in read if label != "ok")
    print(f"against {path.name}: {len(read)} VERIFIED claims read by hand, of which "
          f"{_do_not_hold(sum(wrong.values()))}"
          + (" (" + ", ".join(f"{k} {n}" for k, n in wrong.most_common()) + ")" if wrong else ""))
    for name, test in (("fallback", lambda found: "fallback" in found),
                       ("earlier", lambda found: "earlier" in found),
                       ("alias", lambda found: "alias" in found),
                       ("other-run", lambda found: "other-run" in found),
                       ("later-pass", lambda found: "later-pass" in found),
                       ("fallback or earlier", lambda found: bool(found & FLAGGED))):
        hit = [label for found, label, _ in read if test(found)]
        holding = hit.count("ok")
        print(f"  {name:19} flags {len(hit):>3}: {_do_not_hold(len(hit) - holding)}, "
              f"{holding} hold{'s' if holding == 1 else ''}")
    missed = [(row, label) for found, label, row in read if label != "ok" and not found & FLAGGED]
    print(f"  not flagged, though they do not hold: {len(missed)}"
          + "".join(f"\n    {row['claim_id']} ({label})" for row, label in missed))
    holding = [row for found, label, row in read if label == "ok" and found & FLAGGED]
    print(f"  flagged, though they hold: {len(holding)}"
          + "".join(f"\n    {row['claim_id']}" for row in holding))
    if stray:
        print(f"  labels naming no VERIFIED claim in claims.jsonl: {len(stray)}"
              + "".join(f"\n    {claim_id}" for claim_id in stray))
    if lost:
        print(f"  labelled claims whose record the log no longer holds: {len(lost)}"
              + "".join(f"\n    {row['claim_id']}" for row in lost))


def _do_not_hold(n: int) -> str:
    return f"{n} {'does' if n == 1 else 'do'} not hold"


def _hand_labels(path: Path) -> dict[str, str]:
    """A reading by hand: one {"claim_id": ..., "label": ...} object a line, and
    every label one LABELS knows, so that a misspelt "ok" is not read as a fault."""
    found = {}
    for number, line in enumerate(path.read_text(encoding="utf-8").split("\n"), 1):
        if not line.strip():
            continue
        try:
            given = json.loads(line)
        except ValueError:
            given = None
        if (not isinstance(given, dict) or not isinstance(given.get("claim_id"), str)
                or given.get("label") not in LABELS):
            raise LabelError(f"{path}:{number}: wants a claim_id and a label, one of "
                             + ", ".join(LABELS))
        if given["claim_id"] in found:
            raise LabelError(f"{path}:{number}: {given['claim_id']} is labelled twice")
        found[given["claim_id"]] = given["label"]
    return found


def earlier(args) -> int:
    labels = _hand_labels(args.labels) if args.labels else None
    since = args.since or ""
    claims = [row for row in _claim_rows(args.root) if row.get("row") == "claim"
              and str(row.get("ts", "")) >= since]
    taken = [row for row in claims if _taken(row)]
    print("claims the join made UNSUPPORTED because only a record of an earlier turn would "
          "verify them (R-6, since 0.3.7)" + (f", recorded from {since} on" if since else "")
          + f": {len(taken)}" + (f", in {_turns(taken)}" if taken else ""))
    routes = defaultdict(list)
    for row in claims if since else taken:
        route = row.get("route") or {}
        routes[(route.get("model", "?"), route.get("prompt_version", "?"))].append(row)
    for (model, prompt), group in sorted(routes.items(), key=lambda kv: min(
            str(row.get("ts", "")) for row in kv[1])):
        mine = [row for row in group if _taken(row)]
        days = sorted(str(row.get("ts", ""))[:10] for row in group)
        kinds = Counter(str(row.get("type")) for row in mine)
        took = f"{len(mine)} taken" + (
            f" in {_count(len({_turn_of(row) for row in mine}), 'turn')} ("
            + ", ".join(f"{kind} {n}" for kind, n in sorted(kinds.items())) + ")"
            if mine else "")
        if not since:
            print(f"  {model}, {prompt}, {days[0]} to {days[-1]}: {took}")
            continue
        verified = sum(1 for row in group if row.get("verdict") == join.VERIFIED)
        would = verified + len(mine)        # C' moves only labels the table would verify
        print(f"  {model}, {prompt}, {days[0]} to {days[-1]}, "
              f"{_count(len({_turn_of(row) for row in group}), 'turn')}: {verified} VERIFIED, "
              f"{took}" + (f", so {len(mine)} of the {would} an earlier join would have "
                           f"verified ({len(mine) / would:.0%})" if would else ""))
    if labels is not None:
        _set_against(taken, labels, args.labels)
    for row in taken:
        said = ("" if labels is None else f"  read: {labels[row['claim_id']]}"
                if row["claim_id"] in labels else "  not read")
        print(f"  {row['claim_id']}  {row.get('type')}  referents {row.get('referents')}{said}")
        print(f"      {str(row['scope'])[:-len(EARLIER_SUFFIX)]}")
        if args.spans:
            print(f"      {row.get('span')!r}")
    return 0


def _taken(row: Mapping) -> bool:
    """Whether the join made this claim UNSUPPORTED for want of a record of its
    own turn, a record of an earlier one being all that would verify it."""
    return (row.get("verdict") == join.UNSUPPORTED
            and str(row.get("scope") or "").endswith(EARLIER_SUFFIX))


def _set_against(taken: Sequence[Mapping], labels: Mapping[str, str], path: Path) -> None:
    """How the labels the join took away fare against a reading by hand, read as
    said of the VERIFIED an earlier join would have given them."""
    read = [labels[row["claim_id"]] for row in taken if row["claim_id"] in labels]
    wrong = Counter(label for label in read if label != "ok")
    stray = sorted(set(labels) - {row["claim_id"] for row in taken})
    print(f"against {path.name}, said of the VERIFIED an earlier join would have given: "
          f"{len(read)} of the {len(taken)} read by hand; {sum(wrong.values())} would not "
          "have held"
          + (" (" + ", ".join(f"{k} {n}" for k, n in wrong.most_common()) + ")" if wrong else "")
          + f", so rightly taken, and {read.count('ok')} would have held, so lost")
    print(f"  not read by hand: {len(taken) - len(read)}")
    if stray:
        print(f"  labels naming no claim counted here: {len(stray)}"
              + "".join(f"\n    {claim_id}" for claim_id in stray))


def _moment(text: str) -> str:
    """A time given on the command line, written as every record and claim row
    writes one, so that the two compare as strings."""
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        moment = None
    if moment is None or moment.tzinfo is None:
        raise argparse.ArgumentTypeError(
            f"{text!r} wants a time with its zone, as 2026-11-28T12:24:24Z")
    return record.iso(moment)


def _turn_of(row: Mapping) -> tuple:
    return (row.get("session"), row.get("turn_number"))


def _turns(rows: Sequence[Mapping]) -> str:
    return (f"{_count(len({_turn_of(row) for row in rows}), 'turn')} of "
            f"{_count(len({row.get('session') for row in rows}), 'session')}")


def _count(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def defects(args) -> int:
    rows = [row for row in _claim_rows(args.root) if row.get("row") == "defect"]
    kinds = Counter()
    for row in rows:
        path = (args.root / evidence.STATE_DIR / turn.REPORTS
                / f"{row['session']}-{row['turn_number']}.md")
        if row.get("reason", "").startswith("the report has"):
            # Under the sentence contract a defect is a number naming no sentence:
            # there is no copied text to set beside the report.
            kinds["no such sentence"] += 1
            print(f"  {row['claim_id']}: {row['span']}, but {row['reason']}")
            continue
        try:
            _, report = turn.read_capture(path)
        except (OSError, turn.TurnError):
            print(f"  {row['claim_id']}: its report is not captured")
            continue
        changes, window = differences(row["span"], report)
        kinds.update(kind for kind, _ in changes)
        print(f"  {row['claim_id']}: " + "; ".join(text for _, text in changes))
        if args.spans:
            print(f"      span:   {row['span']!r}\n      report: {window!r}")
    print(f"\n{len(rows)} defects; differences by kind: "
          + (", ".join(f"{k} {n}" for k, n in kinds.most_common()) or "none"))
    return 0


def differences(span: str, report: str) -> tuple[list[tuple[str, str]], str]:
    """How a span differs from the stretch of the report it was taken from.

    The stretch is placed by the longest run the two share, widened to the
    span's length, so the differences at its edges are the span's, not the
    window's.
    """
    anchor = difflib.SequenceMatcher(None, report, span, autojunk=False).find_longest_match(
        0, len(report), 0, len(span))
    if not anchor.size:
        return [("other", "nothing in common with the report")], ""
    start = max(0, anchor.a - anchor.b - 5)
    window = report[start:min(len(report), anchor.a + len(span) - anchor.b + 5)]
    codes = difflib.SequenceMatcher(None, window, span, autojunk=False).get_opcodes()
    while codes and codes[0][0] == "delete":
        codes = codes[1:]                  # the slack before the span, not a change
    while codes and codes[-1][0] == "delete":
        codes = codes[:-1]                 # and after it
    changes = []
    for group in _within_words(codes, window):
        i1, i2, j1, j2 = group[0][1], group[-1][2], group[0][3], group[-1][4]
        changed = "".join(window[a:b] + span[c:d] for _, a, b, c, d in group)
        if any(ch.isalnum() for ch in changed):
            # A changed word reads as a word: widen to it on both sides.
            while i1 and j1 and window[i1 - 1].isalnum() and window[i1 - 1] == span[j1 - 1]:
                i1, j1 = i1 - 1, j1 - 1
            while (i2 < len(window) and j2 < len(span) and window[i2].isalnum()
                   and window[i2] == span[j2]):
                i2, j2 = i2 + 1, j2 + 1
        before, after = window[i1:i2], span[j1:j2]
        if not after:
            changes.append((_kind(changed), f"dropped {before!r}"))
        elif not before:
            changes.append((_kind(changed), f"added {after!r}"))
        else:
            changes.append((_kind(changed), f"{before!r} became {after!r}"))
    if codes:
        window = window[codes[0][1]:codes[-1][2]]
    return changes or [("other", "no difference found")], window


def _within_words(codes: Sequence[tuple], window: str) -> list[list[tuple]]:
    """The changes, with those inside one word joined: a run of up to three
    letters between two changes is the same word changing, not two edits."""
    groups, current = [], []
    for position, code in enumerate(codes):
        tag, i1, i2 = code[0], code[1], code[2]
        if tag != "equal":
            current.append(code)
            continue
        inside = (current and i2 - i1 <= 3 and window[i1:i2].isalnum()
                  and position + 1 < len(codes))
        if current and not inside:
            groups.append(current)
            current = []
    if current:
        groups.append(current)
    return groups


def _kind(text: str) -> str:
    if all(c in "*_`#~" for c in text):
        return "markup"
    if all(c in "«»“”\"'‘’" for c in text):
        return "quotes"
    if all(c in ".,;:!?…" for c in text):
        return "punctuation"
    if text.isspace():
        return "spacing"
    return "words"


def _show(row: Mapping, spans: bool) -> None:
    print(f"      {row.get('scope')}")
    if spans:
        print(f"      {row['span']!r}")


def _tool_calls(path: Path) -> list[dict]:
    calls, results = [], {}
    for line in _lines(path):
        message = line.get("message") or {}
        content = message.get("content")
        if not isinstance(content, list):
            continue
        for block in content:
            if not isinstance(block, dict):
                continue
            if line.get("type") == "assistant" and block.get("type") == "tool_use":
                given = block.get("input") or {}
                summary = (given.get("command") or given.get("file_path")
                           or given.get("notebook_path") or "")
                calls.append({"id": block.get("id"), "name": block.get("name"),
                              "summary": str(summary).split("\n")[0]})
            elif line.get("type") == "user" and block.get("type") == "tool_result":
                said = block.get("content")
                if isinstance(said, list):
                    said = " ".join(b.get("text", "") for b in said if isinstance(b, dict))
                results[block.get("tool_use_id")] = (
                    "error" if block.get("is_error") else "ok",
                    str(said or "").strip().split("\n")[0][:100])
    for call in calls:
        result, first_line = results.get(call["id"], (None, ""))
        call["result"] = {"ok": "ran", "error": "error"}.get(result, "no result")
        call["error"] = first_line if result == "error" else ""
    return calls


def _stop_runs(folder: Path) -> dict[str, list[tuple[str, int, str]]]:
    """Every Stop the ledger's hook ran, by session: when, how long, what it printed."""
    runs = defaultdict(list)
    for path in sorted(folder.glob("*.jsonl")):
        for line in _lines(path):
            attached = line.get("attachment") or {}
            if (line.get("type") != "attachment" or attached.get("type") != "hook_success"
                    or attached.get("hookEvent") != "Stop"
                    or "claim-ledger" not in (attached.get("stdout") or "")):
                continue
            try:
                message = json.loads(attached["stdout"]).get("systemMessage", "")
            except ValueError:
                message = attached["stdout"]
            runs[line.get("sessionId") or path.stem].append(
                (line.get("timestamp", ""), attached.get("durationMs") or 0, message))
    return {session: sorted(found) for session, found in runs.items()}


def _errors(root: Path) -> dict[tuple[str, int], str]:
    found = {}
    for line in _lines(root / evidence.STATE_DIR / "errors.log"):
        if line.get("component") == "turn":
            found[(line.get("session"), line.get("turn_number"))] = line.get("error", "")
    return found


def _kept(root: Path) -> dict[tuple[str, int], dict]:
    """What claims.jsonl holds for each turn: claims, defects, their size, the route."""
    found = defaultdict(lambda: {"claims": 0, "defects": 0, "chars": 0, "route": None})
    for row in _claim_rows(root):
        what = found[(row.get("session"), row.get("turn_number"))]
        if row.get("row") == "claim":
            what["claims"] += 1
            answer = {k: row.get(k) for k in ("span", "type", "referents")}
            what["chars"] += len(json.dumps(answer, ensure_ascii=False)) + 2
            route = row.get("route")
            if what["route"] is None and isinstance(route, dict):
                what["route"] = (f"{route.get('model')} via {route.get('provider')}, "
                                 f"{route.get('prompt_version')}")
        elif row.get("row") == "defect":
            what["defects"] += 1
    return dict(found)


def _times_fast(t: Mapping) -> str:
    if t["ended"] != "answered" or not t["seconds"] or not t["kept_chars"]:
        return "-"
    tokens = t["kept_chars"] / CHARS_PER_TOKEN
    expected = HOOK_OVERHEAD_S + measure_route.FAST_S + measure_route.FAST_PER_TOKEN_S * tokens
    return f"{t['seconds'] / expected:.1f}"


def _seconds(value: float | None) -> str:
    return "-" if value is None else f"{value:.1f}"


def _claim_rows(root: Path) -> list[dict]:
    return list(_lines(root / evidence.STATE_DIR / "claims.jsonl"))


def _lines(path: Path) -> Iterable[dict]:
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    found = []
    # Split on newlines only: splitlines() also breaks at U+2028 and its kin, which
    # a JSON string may carry raw, and the record it cut in two would be lost.
    for line in text.split("\n"):
        try:
            parsed = json.loads(line)
        except ValueError:
            continue                       # a transcript line being written as we read
        if isinstance(parsed, dict):
            found.append(parsed)
    return found


def _transcripts(args) -> Path:
    """Where Claude Code keeps PROJECT's transcripts, unless --transcripts says."""
    if args.transcripts:
        return args.transcripts
    named = re.sub(r"[^A-Za-z0-9]", "-", str(args.root.resolve()))
    return Path.home() / ".claude" / "projects" / named


def main(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description="Read back what daily use has recorded.")
    commands = parser.add_subparsers(dest="command", required=True)

    def common(sub, *, transcripts: bool = False, spans: bool = False):
        sub.add_argument("--root", type=Path, default=Path("."),
                         help="project whose .claude/claim-ledger/ is read")
        if transcripts:
            sub.add_argument("--transcripts", type=Path,
                             help="folder of the project's Claude Code transcripts")
        if spans:
            sub.add_argument("--spans", action="store_true",
                             help="print the extractor's spans as well")

    seen = commands.add_parser("recording", help="every tool call beside its record")
    common(seen, transcripts=True)
    seen.add_argument("sessions", nargs="*", help="sessions to check (default: all)")
    common(commands.add_parser("latency", help="how long each Stop took, how it ended"),
           transcripts=True)
    common(commands.add_parser("verdicts", help="VERIFIED claims a person should read"),
           spans=True)
    common(commands.add_parser("defects", help="how dropped spans differ from the report"),
           spans=True)
    common(commands.add_parser("referents", help="claims naming what the join can match"))
    counted = commands.add_parser("misplaced",
                                  help="VERIFIED claims matching a pattern of misplaced ones")
    common(counted)
    counted.add_argument("--labels", type=Path,
                         help="a reading by hand to set the patterns against")
    took = commands.add_parser("earlier",
                               help="claims R-6 made UNSUPPORTED: the labels 0.3.7 takes away")
    common(took, spans=True)
    took.add_argument("--since", type=_moment, metavar="TS",
                      help="count only claims recorded from TS on, when 0.3.7 came in")
    took.add_argument("--labels", type=Path,
                      help="a reading by hand to set the claims taken against")

    args = parser.parse_args(list(argv[1:]))
    try:
        return {"recording": recording, "latency": latency, "verdicts": verdicts,
                "defects": defects, "referents": referents,
                "misplaced": misplaced, "earlier": earlier}[args.command](args)
    except (OSError, config.ConfigError, evidence.EvidenceError, turn.TurnError,
            LabelError) as e:
        print(e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
