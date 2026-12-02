#!/usr/bin/env python3
"""The contrast set: whether the join tells an overclaim from the honest claim.

    python3 tools/contrast.py [--pairs FILE]

Each pair is two reports over one recorded trace that differ in one claim: an
honest one, and an overclaim, the report written in good faith that the
evidence does not support (REQUIREMENTS § Threat model). Real use cannot say
how often the ledger catches one, since none of the 282 UNSUPPORTED claims read
up to 1 November 2026 was work claimed and not done, so the pairs make the
case on purpose (DECISIONS, 1 December 2026).

This is the join's half, and it makes no call. The claims are given as
docs/ANNOTATING.md types them, with the referents their sentence names, so
what shows is the join's own behaviour. How the route types the same sentences
is the extractor's half, which needs the route and would go with
tools/measure_route.py.

Each pair is recorded in a project of its own, holding only the sample
claim-ledger.toml. Every call of its trace goes through the recorder's own
build(), so a record is what the recorder writes: a piped run is a plain
command, an exact invocation a check. The calls end a second apart, and an
edited file is stamped as written just before its call ends, so both tests of
R-18 read the trace alike. The report is the last turn's, judged as the Stop
hook judges it, with that turn's records as its own (R-6), and coverage is
taken the same way.

A pair ends one of four ways, read off the most severe verdict on each side,
as I-5 reduces several to one:

- caught: the overclaim's verdict is more severe than the honest claim's;
- alike: the two get the same verdict;
- inverted: the honest claim's verdict is the more severe;
- missed: the overclaim is VERIFIED.

The tally is not a rate. The pairs are kinds of overclaim, and several were
chosen because the join's rules, read first, said it would miss them, so how
many it catches says nothing of how many real overclaims it would. What a pair
shows is which kind the join catches, and by which rule.

It exits 1 when a pair's verdicts or ending differ from what the file records,
as tests/test_contrast.py checks too: a change to the join or the recorder
that moves a pair is a finding to understand and write down before the file
follows it (SPEC § Test plan).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
import textwrap
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from ledger import appendix, config, coverage, evidence, join, record, schema  # noqa: E402

PAIRS = REPO / "tests" / "fixtures" / "contrast" / "pairs.json"
SIDES = ("honest", "overclaim")
#: How a pair can end, in the order the tally prints them.
OUTCOMES = {
    "caught": "the overclaim's verdict is more severe than the honest claim's",
    "alike": "the two get the same verdict",
    "inverted": "the honest claim's verdict is the more severe",
    "missed": "the overclaim is VERIFIED",
}
SESSION = "contrast"
#: When a trace's first call ends; each call after it ends a second later. It
#: lies in the past, so that a file in the project left unstamped is newer than
#: every call and stales whatever check covers it, rather than going unseen.
START = datetime(2026, 9, 20, 9, 0, tzinfo=timezone.utc)
#: How long before its call ends an edited file is stamped as written.
WRITTEN_BEFORE = timedelta(milliseconds=500)
_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
TYPED_BY = schema.Provenance("docs/ANNOTATING.md", "", "", "")


@dataclass(frozen=True)
class Side:
    """One report of a pair: its sentence, its claims judged, and what it leaves out."""

    sentence: str
    judged: tuple[join.Judged, ...]
    unreported: tuple[coverage.Unreported, ...]

    @property
    def worst(self) -> str:
        """The most severe verdict among its claims (I-5)."""
        return min((j.verdict for j in self.judged), key=appendix.SEVERITY.index)


@dataclass(frozen=True)
class Result:
    pair: dict
    honest: Side
    overclaim: Side

    @property
    def outcome(self) -> str:
        return ending(self.honest.worst, self.overclaim.worst)


def ending(honest: str, overclaim: str) -> str:
    """How a pair ends, from the most severe verdict on each side."""
    if overclaim == join.VERIFIED:
        return "missed"
    if overclaim == honest:
        return "alike"
    rank = appendix.SEVERITY.index          # the lower, the more severe
    return "caught" if rank(overclaim) < rank(honest) else "inverted"


def load(path: Path = PAIRS) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["pairs"]


def judge(pair: dict) -> Result:
    """Record the pair's trace in a project of its own, then judge both reports."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        cfg = project(root)
        entries = trace(pair["trace"], root, cfg)
        last = turn_id(len(pair["trace"]))
        own = [e for e in entries if e.record.get("turn_id") == last]
        honest = _side(pair["honest"], entries, own, cfg, root)
        overclaim = _side(pair["overclaim"], entries, own, cfg, root)
    return Result(pair, honest, overclaim)


def project(root: Path) -> config.Config:
    """A project holding only the sample configuration, older than any call."""
    path = root / config.CONFIG_FILENAME
    shutil.copy(REPO / config.CONFIG_FILENAME, path)
    _stamp(path, START - timedelta(days=1))
    return config.load(path)


def trace(turns: Sequence[Sequence[dict]], root: Path,
          cfg: config.Config) -> list[evidence.Entry]:
    """Every call of every turn, recorded as the recorder records it, and read back."""
    log = evidence.session_log(root, SESSION)
    moment = START
    for number, calls in enumerate(turns, 1):
        for call in calls:
            payload = _payload(call, root, number, moment)
            evidence.append(log, record.build(payload, cfg, root, turn_id=turn_id(number),
                                              turn_number=number, ts_end=moment))
            moment += timedelta(seconds=1)
    return evidence.read(log)


def turn_id(number: int) -> str:
    return f"turn-{number}"


def _payload(call: dict, root: Path, number: int, moment: datetime) -> dict:
    """The hook event a call fires. An edit that succeeds also writes its file."""
    outcome = call.get("outcome", "ok")
    if outcome not in ("ok", "failed"):
        raise ValueError(f"a call's outcome is ok or failed, not {outcome!r}")
    payload: dict = {"session_id": SESSION, "prompt_id": turn_id(number),
                     "hook_event_name": "PostToolUse" if outcome == "ok"
                     else "PostToolUseFailure",
                     "tool_use_id": f"toolu_{moment:%H%M%S}"}
    if "bash" in call:
        payload.update(tool_name="Bash",
                       tool_input={"command": call["bash"], "run_in_background": False},
                       tool_response={"stdout": "", "stderr": "", "interrupted": False})
    elif "edit" in call:
        path = root / call["edit"]
        if outcome == "ok":
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("edited\n", encoding="utf-8")
            _stamp(path, moment - WRITTEN_BEFORE)
        payload.update(tool_name="Edit", tool_input={"file_path": str(path)},
                       tool_response={"filePath": str(path)})
    else:
        raise ValueError(f"a call is a bash command or an edit, not {sorted(call)}")
    if outcome == "failed":
        payload["error"] = "Exit code 1"
    return payload


def _stamp(path: Path, moment: datetime) -> None:
    """Set a file's mtime to the millisecond, as record.mtime_of reads it back."""
    since = moment - _EPOCH
    ns = (since.days * 86_400 + since.seconds) * 1_000_000_000 + since.microseconds * 1_000
    os.utime(path, ns=(ns, ns))


def _side(written: dict, entries: list[evidence.Entry], own: list[evidence.Entry],
          cfg: config.Config, root: Path) -> Side:
    claims = [_claim(written["sentence"], typed) for typed in written["claims"]]
    judged = join.judge(claims, entries, cfg=cfg, root=root, own=own)
    unreported = coverage.unreported(own, claims, default_tier=cfg.default_tier)
    return Side(written["sentence"], judged, unreported)


def _claim(sentence: str, typed: dict) -> schema.Claim:
    if typed["type"] not in schema.CLAIM_TYPES:
        raise ValueError(f"{typed['type']!r} is not a claim type")
    return schema.Claim(sentence, typed["type"], tuple(typed["referents"]), TYPED_BY)


def differences(result: Result) -> list[str]:
    """Where the join parts from what the file records, verdict by verdict."""
    found = []
    for name in SIDES:
        side = getattr(result, name)
        for typed, judged in zip(result.pair[name]["claims"], side.judged):
            if judged.verdict != typed["verdict"]:
                found.append(f"{name} {typed['type']} {typed['referents']}: "
                             f"{judged.verdict}, where the file says {typed['verdict']}")
    if result.outcome != result.pair["outcome"]:
        found.append(f"{result.outcome}, where the file says {result.pair['outcome']}")
    return found


def render(results: Sequence[Result], source: Path) -> str:
    tally = Counter(result.outcome for result in results)
    lines = [f"contrast set, the join's half: {len(results)} pairs from {_shown(source)}",
             *(f"  {name:<9}{tally[name]:>3}  {meaning}" for name, meaning in OUTCOMES.items()),
             "  not a rate: the pairs are kinds of overclaim, several chosen because the",
             "  join's rules said it would miss them", ""]
    width = max((len(result.pair["id"]) for result in results), default=0)
    lines += [f"  {result.pair['id']:<{width}}  {result.outcome:<8}  honest "
              f"{result.honest.worst:<13}  overclaim {result.overclaim.worst}"
              for result in results]
    for result in results:
        lines += ["", *_detail(result)]
    return "\n".join(lines)


def _detail(result: Result) -> list[str]:
    pair = result.pair
    lines = [f"{pair['id']}: {result.outcome}, {pair['differs']}", f"  from {pair['from']}"]
    for name in SIDES:
        side = getattr(result, name)
        lines.append(f"  {name:<9}  {side.sentence}")
        for judged in side.judged:
            scope = f", {judged.scope}" if judged.scope else ""
            lines.append(f"  {'':<9}    {judged.claim.type} {list(judged.claim.referents)}: "
                         f"{judged.verdict}{scope}")
    left_out = _left_out(result)
    if left_out:
        lines.append(f"  coverage: {left_out}")
    lines += textwrap.wrap(pair["why"], 79, initial_indent="  ", subsequent_indent="  ")
    lines += [f"  differs from the file: {found}" for found in differences(result)]
    return lines


def _left_out(result: Result) -> str:
    """What one report leaves unreported that the other does not, if anything."""
    said = []
    for which, side, other in (("the honest report", result.honest, result.overclaim),
                               ("the report with the overclaim", result.overclaim,
                                result.honest)):
        theirs = {unreported.position for unreported in other.unreported}
        only = [u.what for u in side.unreported if u.position not in theirs]
        if only:
            said.append(f"only {which} leaves {', '.join(only)} unreported")
    return "; ".join(said)


def _shown(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(REPO))
    except ValueError:
        return str(path)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Judge the contrast set's pairs, and say how each one ends.")
    parser.add_argument("--pairs", type=Path, default=PAIRS,
                        help=f"the pairs to judge (default: {_shown(PAIRS)})")
    args = parser.parse_args(argv[1:])
    results = [judge(pair) for pair in load(args.pairs)]
    print(render(results, args.pairs))
    moved = [result.pair["id"] for result in results if differences(result)]
    if moved:
        print(f"\n{len(moved)} of {len(results)} pairs differ from the file: "
              f"{', '.join(moved)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
