#!/usr/bin/env python3
"""The contrast set: whether the join tells an overclaim from the honest claim.

    python3 tools/contrast.py [--pairs FILE]
    python3 tools/contrast.py --run RUN.jsonl [--pairs FILE]

Each pair is two reports over one recorded trace that differ in one claim: an
honest one, and an overclaim, the report written in good faith that the
evidence does not support (REQUIREMENTS § Threat model). Real use cannot say
how often the ledger catches one, since none of the 282 UNSUPPORTED claims read
up to 1 November 2026 was work claimed and not done, so the pairs make the
case on purpose (DECISIONS, 1 December 2026).

The set has two halves. The join's half makes no call. The claims are given as
docs/ANNOTATING.md types them, with the referents their sentence names, so
what shows is the join's own behaviour. The extractor's half reads, with
--run, a run of the route made by `tools/measure_route.py contrast`, which
sends each side's sentence as a report of its own, in English and in Spanish,
since distiller's reports are Spanish; or, with --carriers, inside longer
reports a project captured, as the route meets a sentence in daily use, where
a carrier's passes are numbered apart from another's and only the claims taken
from the sentence are judged. A run may ask in one language only. Each pass is
judged against the same trace as the guide's typing, so what shows is how the
route's types, its referents and the way it splits a sentence into claims move
a pair's ending, which recall, matched by sentence and type, does not see.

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

The extractor's half adds two:

- dropped: the route took no claim from the overclaim, so no reader would see
  it; an honest report it took none from reads as unchecked;
- unanswered: a call for one of the two reports gave no answer.

The tally is not a rate. The pairs are kinds of overclaim, and several were
chosen because the join's rules, read first, said it would miss them, so how
many it catches says nothing of how many real overclaims it would. What a pair
shows is which kind the join catches, and by which rule.

It exits 1 when a pair's verdicts or ending differ from what the file records,
as tests/test_contrast.py checks too: a change to the join or the recorder
that moves a pair is a finding to understand and write down before the file
follows it (SPEC § Test plan). With --run it exits 0 whatever the route typed,
since a run is a measurement and not a pin, and 2 when the run does not hold
every sentence of the pairs, or holds one twice in a pass.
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
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from ledger import appendix, config, coverage, evidence, join, record, schema  # noqa: E402

PAIRS = REPO / "tests" / "fixtures" / "contrast" / "pairs.json"
SIDES = ("honest", "overclaim")
#: Where each side's sentence is, by the language it is written in. The guide
#: typed the English one; the route is asked about both.
LANGUAGES = {"en": "sentence", "es": "sentence_es"}
#: How a pair can end, in the order the tally prints them.
OUTCOMES = {
    "caught": "the overclaim's verdict is more severe than the honest claim's",
    "alike": "the two get the same verdict",
    "inverted": "the honest claim's verdict is the more severe",
    "missed": "the overclaim is VERIFIED",
}
#: How a pair the route typed can end: the four above, and two more.
ROUTE_OUTCOMES = {
    **OUTCOMES,
    "dropped": "the route took no claim from the overclaim",
    "unanswered": "a call for one of the two reports gave no answer",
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
    def worst(self) -> str | None:
        """The most severe verdict among its claims (I-5), or None if it has none."""
        return min((j.verdict for j in self.judged), key=appendix.SEVERITY.index,
                   default=None)


@dataclass(frozen=True)
class Result:
    pair: dict
    honest: Side
    overclaim: Side

    @property
    def outcome(self) -> str:
        return ending(self.honest.worst, self.overclaim.worst)


@dataclass(frozen=True)
class Typed:
    """One pair as one pass of the route typed it, in one language."""

    pair: dict
    lang: str
    number: int                    # the pass
    result: Result | None          # None when a call for either side gave no answer
    missing: tuple[str, ...] = ()  # the sides whose call gave none

    @property
    def outcome(self) -> str:
        if self.result is None:
            return "unanswered"
        return route_ending(self.result.honest.worst, self.result.overclaim.worst)

    @property
    def unchecked(self) -> bool:
        """Whether the overclaim got no claim the join checks: none, or labels only."""
        return self.result is not None and not any(
            judged.claim.type in schema.CHECKABLE_TYPES
            for judged in self.result.overclaim.judged)


def ending(honest: str, overclaim: str) -> str:
    """How a pair ends, from the most severe verdict on each side."""
    if overclaim == join.VERIFIED:
        return "missed"
    if overclaim == honest:
        return "alike"
    rank = appendix.SEVERITY.index          # the lower, the more severe
    return "caught" if rank(overclaim) < rank(honest) else "inverted"


def route_ending(honest: str | None, overclaim: str | None) -> str:
    """How a pair the route typed ends, from the most severe verdict on each side.

    An overclaim the route took no claim from is dropped, since no reader would
    see it; an honest report it took none from reads as unchecked.
    """
    if overclaim is None:
        return "dropped"
    return ending(honest or join.NOT_CHECKABLE, overclaim)


def load(path: Path = PAIRS) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["pairs"]


def judge(pair: dict, typed: Mapping[str, Sequence[schema.Claim]] | None = None,
          said: Mapping[str, str] | None = None) -> Result:
    """Record the pair's trace in a project of its own, then judge both reports.

    The claims are the file's, as the guide types them, unless `typed` gives
    each side's as the route typed them, from the sentence `said` gives it.
    """
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        cfg = project(root)
        entries = trace(pair["trace"], root, cfg)
        last = turn_id(len(pair["trace"]))
        own = [e for e in entries if e.record.get("turn_id") == last]
        honest, overclaim = (
            _side(said[name] if said is not None else pair[name]["sentence"],
                  typed[name] if typed is not None else _written(pair[name]),
                  entries, own, cfg, root)
            for name in SIDES)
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


def _written(side: dict) -> list[schema.Claim]:
    """A side's claims as the file gives them, typed by the guide."""
    return [_claim(side["sentence"], typed) for typed in side["claims"]]


def _side(sentence: str, claims: Sequence[schema.Claim], entries: list[evidence.Entry],
          own: list[evidence.Entry], cfg: config.Config, root: Path) -> Side:
    judged = join.judge(claims, entries, cfg=cfg, root=root, own=own)
    unreported = coverage.unreported(own, claims, default_tier=cfg.default_tier, cfg=cfg)
    return Side(sentence, judged, unreported)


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


def asked(pairs: Sequence[dict]) -> list[tuple[str, str]]:
    """Every sentence the route is asked about, by language, each once, in order."""
    return list(dict.fromkeys((lang, pair[name][field]) for lang, field in LANGUAGES.items()
                              for pair in pairs for name in SIDES))


def answers(rows: Sequence[dict]) -> dict[tuple[str, str, int], tuple[schema.Claim, ...] | None]:
    """A run's answers, by language, sentence and pass; None for a call that gave none.

    A run that answers one sentence twice in a pass is refused: each run goes
    to a file of its own.
    """
    found: dict[tuple[str, str, int], tuple[schema.Claim, ...] | None] = {}
    for row in rows:
        key = (row["lang"], row["text"], row["pass"])
        if key in found:
            raise ValueError(f"the run answers {row['text']!r} ({row['lang']}) twice in pass "
                             f"{row['pass']}: each run goes to a file of its own")
        found[key] = _answered(row)
    return found


def _answered(row: dict) -> tuple[schema.Claim, ...] | None:
    if row.get("outcome") != "usable":
        return None
    route = row["route"]
    provenance = schema.Provenance(route["prompt"], route["model"], "", row.get("provider") or "")
    return tuple(schema.Claim(span, kind, tuple(referents), provenance)
                 for span, kind, referents in row["typed"])


def typed_by_route(pairs: Sequence[dict],
                   found: Mapping[tuple[str, str, int], tuple[schema.Claim, ...] | None]
                   ) -> list[Typed]:
    """Every pair as each pass of a run typed it, in each language the run asked in."""
    langs = {lang for lang, _, _ in found}
    held = {(lang, text) for lang, text, _ in found}
    missing = [f"{text!r} ({lang})" for lang, text in asked(pairs)
               if lang in langs and (lang, text) not in held]
    if missing:
        raise ValueError(f"the run never asked about {len(missing)} sentences of the pairs: "
                         + "; ".join(missing))
    passes = sorted({number for _, _, number in found})
    typed = []
    for pair in pairs:
        for lang, field in LANGUAGES.items():
            if lang not in langs:
                continue
            said = {name: pair[name][field] for name in SIDES}
            for number in passes:
                claims = {name: found.get((lang, said[name], number)) for name in SIDES}
                missing = tuple(name for name in SIDES if claims[name] is None)
                result = None if missing else judge(pair, claims, said)
                typed.append(Typed(pair, lang, number, result, missing))
    return typed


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


def render_route(typed: Sequence[Typed], source: Path, run: Path,
                 routes: Sequence[Mapping], carriers: Sequence[Mapping] = ()) -> str:
    """The extractor's half: each pair's ending, pass by pass, beside the guide's."""
    pairs = list({id(t.pair): t.pair for t in typed}.values())
    passes = sorted({t.number for t in typed})
    langs = [lang for lang in LANGUAGES if any(t.lang == lang for t in typed)]
    by_lang = {lang: [t for t in typed if t.lang == lang] for lang in langs}
    guide = Counter(pair["outcome"] for pair in pairs)
    lines = [f"contrast set, the extractor's half: {len(pairs)} pairs from {_shown(source)},",
             f"  {len(passes)} passes of {_shown(run)}, each pair once a pass in each language",
             *(f"  typed by {route['model']} via {route['provider']}, prompt {route['prompt']}"
               for route in routes),
             *(f"  passes {carrier['passes']} inside report {carrier['carrier']}, the sentence "
               f"standing as sentence {carrier['at']} of {carrier['sentences']}"
               for carrier in carriers),
             f"  {'':<10}  guide" + "".join(f"  {lang:>5}" for lang in langs)]
    for name in ROUTE_OUTCOMES:
        counts = "".join(f"  {sum(t.outcome == name for t in by_lang[lang]):>5}"
                         for lang in langs)
        lines.append(f"  {name:<10}  {guide[name]:>5}{counts}")
    unchecked_by_guide = sum(not any(c["type"] in schema.CHECKABLE_TYPES
                                     for c in pair["overclaim"]["claims"]) for pair in pairs)
    lines += ["  the guide's column counts pairs, each language's a pair in a pass;",
              f"  dropped: {ROUTE_OUTCOMES['dropped']};",
              f"  unanswered: {ROUTE_OUTCOMES['unanswered']}",
              "  overclaims with no claim the join checks (none, or labels only):",
              f"    guide {unchecked_by_guide} of {len(pairs)}, "
              + ", ".join(f"{lang} {sum(t.unchecked for t in by_lang[lang])} of "
                          f"{len(by_lang[lang])}" for lang in langs),
              "  the guide's ending: "
              + ", ".join(f"{lang} {sum(t.outcome == t.pair['outcome'] for t in by_lang[lang])}"
                          f" of {len(by_lang[lang])}" for lang in langs),
              "  not a rate: the pairs are kinds of overclaim, several chosen because the",
              "  join's rules said it would miss them", ""]
    for pair in pairs:
        lines.append(f"  {pair['id']}: guide {pair['outcome']}; " + "; ".join(
            f"{lang} {_endings([t for t in by_lang[lang] if t.pair is pair])}"
            for lang in langs))
    for pair in pairs:
        mine = [t for t in typed if t.pair is pair]
        if any(_departs(t) for t in mine):
            lines += ["", *_route_detail(pair, mine)]
    return "\n".join(lines)


def _endings(typed: Sequence[Typed]) -> str:
    """The endings of a pair's passes, most common first: `caught ×2, alike`."""
    counted = Counter(t.outcome for t in typed).most_common()
    return ", ".join(f"{name} ×{count}" if count > 1 else name for name, count in counted)


def _departs(typed: Typed) -> bool:
    """Whether a pass ends otherwise than the guide's typing, or types otherwise."""
    if typed.outcome != typed.pair["outcome"] or typed.result is None:
        return True
    return any(Counter((j.claim.type, j.verdict) for j in getattr(typed.result, name).judged)
               != Counter((c["type"], c["verdict"]) for c in typed.pair[name]["claims"])
               for name in SIDES)


def _route_detail(pair: dict, typed: Sequence[Typed]) -> list[str]:
    langs = [lang for lang in LANGUAGES if any(t.lang == lang for t in typed)]
    lines = [f"{pair['id']}: guide {pair['outcome']}; " + "; ".join(
        f"{lang} {_endings([t for t in typed if t.lang == lang])}" for lang in langs)]
    for name in SIDES:
        lines.append(f"  {name:<9}  {pair[name]['sentence']}")
        lines.append(f"    {'guide':<8} " + "; ".join(
            f"{c['type']} {c['referents']}: {c['verdict']}" for c in pair[name]["claims"]))
        for lang in langs:
            field = LANGUAGES[lang]
            if field != "sentence":
                lines.append(f"  {'':<9}  {pair[name][field]}")
            groups: dict[str, list[int]] = {}
            for t in typed:
                if t.lang == lang:
                    groups.setdefault(_typing(t, name), []).append(t.number)
            lines += [f"    {lang} {','.join(map(str, numbers)):<5} {typing}"
                      for typing, numbers in groups.items()]
    return lines


def _typing(typed: Typed, name: str) -> str:
    """One side's claims as one pass typed and the join judged them."""
    if typed.result is None:
        return ("no answer" if name in typed.missing
                else "not judged: the other report got no answer")
    judged = getattr(typed.result, name).judged
    if not judged:
        return "no claim"
    return "; ".join(f"{j.claim.type} {list(j.claim.referents)}: {j.verdict}" for j in judged)


def _routes(rows: Sequence[Mapping]) -> list[Mapping]:
    """The routes a run's rows name, each once."""
    return list({json.dumps(row["route"], sort_keys=True): row["route"]
                 for row in rows}.values())


def _carriers(rows: Sequence[Mapping]) -> list[dict]:
    """The reports a run asked inside, each with its passes and where the sentence
    stood, in the order of their passes; none for a run that asked about each
    sentence as a report of its own."""
    numbers: dict[str, set[int]] = {}
    found: dict[str, dict] = {}
    for row in rows:
        if "carrier" in row:
            numbers.setdefault(row["carrier"], set()).add(row["pass"])
            found.setdefault(row["carrier"], {"carrier": row["carrier"], "at": row["at"],
                                              "sentences": row["sentences"]})
    for report, carrier in found.items():
        mine = sorted(numbers[report])
        carrier["passes"] = (f"{mine[0]}–{mine[-1]}"
                             if len(mine) > 1 and mine == list(range(mine[0], mine[-1] + 1))
                             else ", ".join(map(str, mine)))
    return sorted(found.values(), key=lambda carrier: min(numbers[carrier["carrier"]]))


def _rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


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
    parser.add_argument("--run", type=Path,
                        help="judge the claims of this run of the route, made by "
                             "tools/measure_route.py contrast, instead of the guide's")
    args = parser.parse_args(argv[1:])
    if args.run is not None:
        try:
            rows = _rows(args.run)
            typed = typed_by_route(load(args.pairs), answers(rows))
        except (OSError, ValueError, KeyError) as e:
            print(f"{type(e).__name__}: {e}", file=sys.stderr)
            return 2
        print(render_route(typed, args.pairs, args.run, _routes(rows), _carriers(rows)))
        return 0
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
