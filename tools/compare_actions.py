#!/usr/bin/env python3
"""Offline action experiment. See docs/action-experiment.md for the estimands."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys
import tempfile
from collections import Counter, defaultdict
from contextlib import contextmanager
from dataclasses import asdict, dataclass, replace
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contrast as ct
from ledger import appendix, coverage, evidence, join, record, schema, turn

VERSION = "actions/1"
ROOT = ct.REPO
FIXTURE = ct.PAIRS.with_name("actions.json")
RUNS = ("contrast", "contrast-carried")
TARGETS = ("checked-in-part", "files-in-part", "checks-in-part")
DUPLICATE = "checked-in-part-one-claim"
SEARCH = "another-run"
V, U, C = join.VERIFIED, join.UNSUPPORTED, join.CONTRADICTED
ROUTE = dict(model="xiaomi/mimo-v2.6-pro", provider="deepinfra/fp8",
             prompt="extract-6c+bf5a552b", timeout_s=20)
PINS = {
    ct.PAIRS: "b871c29a0982af330ec240a85120d8d7bf72d008a07a81176823fd290e21f8dd",
    ROOT / "claim-ledger.toml": "9e71d154ed7719f0a660eaf1977ade303102681da94dc575c2df4d401bad1cec",
    ROOT / "tools/contrast.py": "eb1aa2c3077bf720a3e4f5cd168c3cb8056fc8728171074bb1b442da594dc026",
}
RUN_FILES = {arm: ROOT / f"corpus/runs/{arm}-mimo-v2.6-pro-extract-6c+bf5a552b.jsonl"
             for arm in RUNS}
PINS[RUN_FILES[RUNS[0]]] = "18fa2000a833d53331d9c227022c1788ba37003ab8f8bf9a3b88f46639909937"
PINS[RUN_FILES[RUNS[1]]] = "93b95980e3bfd4c81b66d6251b3066317f78fbefc7f8550086d37cd52d90ef57"


class Insufficient(Exception):
    """Missing material or no adjudicable comparison."""


class Drift(Exception):
    """A pinned control or identity changed."""


def require(condition):
    if not condition:
        raise ValueError("invalid experiment input")


def check(condition):
    if not condition:
        raise Drift


def unique(items):
    result = dict(items)
    require(len(items) == len(result))
    return result


def decode(raw):
    return json.loads(raw, object_pairs_hook=unique, parse_constant=lambda _: require(False))


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False)


def positive(value):
    return type(value) is int and value > 0


def available(row):
    if row is None:
        return "absent"
    if row["outcome"] != "usable":
        return "unusable"
    if row["wall"] > ROUTE["timeout_s"]:
        return "late"
    return "ready" if row["typed"] else "empty"


def validate_rows(rows, pairs, carried):
    """Validate all requests before selecting any family, language or deadline."""
    expected = {(lang, text, n) for lang, text in ct.asked(pairs)
                if not carried or lang == "es" for n in range(1, 10 if carried else 4)}
    index, carriers = {}, {}
    for row in rows:
        lang, text, n = key = row["lang"], row["text"], row["pass"]
        require(positive(n) and key in expected and key not in index)
        index[key] = row
        require(row["route"] == ROUTE and "answer" not in row)
        require(row["report"] == f"{lang}-{digest(text.encode())[:8]}")
        for value in (row["wall"], row.get("waited", 0), *row.get("stages", {}).values()):
            require(type(value) in (float, int) and math.isfinite(value) and value >= 0)
        if carried:
            block, offset = divmod(n - 1, 3)
            require(positive(row["carrier_pass"]) and row["carrier_pass"] == offset + 1)
            require(positive(row["at"]) and positive(row["sentences"]))
            require((row["at"], row["sentences"]) == ((11, 17), (24, 34), (60, 96))[block])
            require(row["chars"] == len(text) + (1488, 3375, 7762)[block])
            name = row["carrier"]
            require(isinstance(name, str) and name and carriers.setdefault(block, name) == name)
            require("defects_kept" not in row)
        else:
            require(not {"carrier", "carrier_pass", "at", "sentences", "waited"} & row.keys())
            require(row["chars"] == len(text))
        if available(row) == "unusable":
            require(row["outcome"] in ("failed", "unusable", "over_deadline") and "typed" not in row)
            continue
        require(row["provider"] == "DeepInfra" and isinstance(row["typed"], list))
        require(row["defects"] == 0 and row["claims"] >= len(row["typed"]))
        if not carried:
            require(row["claims"] == len(row["typed"]) and row["defects_kept"] == [])
            require(row["digest"] == digest(json.dumps(row["typed"], ensure_ascii=False).encode())[:12])
        for span, kind, refs in row["typed"]:
            require(span == text and kind in schema.CLAIM_TYPES and isinstance(refs, list))
            require(all(isinstance(ref, str) and ref.strip() for ref in refs))
    if expected != index.keys():
        raise Insufficient
    require(not carried or len(set(carriers.values())) == 3)
    return index


def safe_path(root, name):
    """Only plain relative files in a fresh, private tree. No linked ancestors."""
    path = root
    for part in name.split("/"):
        require(re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*", part))
        path /= part
        require(not path.is_symlink())
    require(path != root / "claim-ledger.toml")
    return path


def validate_trace(trace, root):
    require(isinstance(trace, list) and trace)
    for calls in trace:
        require(isinstance(calls, list))
        for call in calls:
            require(set(call) - {"outcome"} in ({"edit"}, {"bash"}))
            require(call.get("outcome", "ok") in ("ok", "failed", "unknown"))
            if "edit" in call:
                safe_path(root, call["edit"])
            else:
                require(isinstance(call["bash"], str) and call["bash"].strip())


@contextmanager
def project(trace, state="known"):
    """Build v2 through the recorder. No commands from a trace are run."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        validate_trace(trace, root)
        cfg = ct.project(root)
        log = evidence.session_log(root, ct.SESSION)
        moment = ct.START
        for number, calls in enumerate(trace, 1):
            for call in calls:
                unknown = call.get("outcome") == "unknown"
                payload = ct._payload(dict(call, outcome="failed") if unknown else call,
                                      root, number, moment)
                if unknown:
                    payload["hook_event_name"] = "Unresolved"
                    payload.pop("error")
                event = record.build(payload, cfg, root, turn_id=ct.turn_id(number),
                                     turn_number=number, ts_end=moment)
                evidence.append(log, event)
                moment += timedelta(seconds=1)
        if state not in ("known", "missing"):
            file = safe_path(root, state)
            file.parent.mkdir(exist_ok=True, parents=True)
            file.touch()
            ct._stamp(file, moment)
        rows = evidence.read(log)
        require(turn._invalid(rows, ct.SESSION) is None)
        own = turn._slice(rows, ct.turn_id(len(trace)), len(trace))
        yield rows, own, cfg, root


def separate(claims):
    return tuple(part for c in claims for part in (
        [replace(c, referents=(ref,)) for ref in c.referents] if len(c.referents) > 1 else [c]))


def calculate(text, claims, env):
    rows, own, cfg, root = env
    judged = join.judge(claims, rows, cfg=cfg, root=root, own=own)
    missing = coverage.unreported(own, claims, default_tier=cfg.default_tier, cfg=cfg)
    return ct.Side(text, judged, missing)


@dataclass(frozen=True)
class Replay:
    arm: str
    lang: str
    number: int
    family: str
    base: ct.Result
    split: ct.Result
    availability: tuple
    at: int

    @property
    def timely(self):
        return all(s in ("ready", "empty") for s in self.availability)

    def ending(self, variant):
        result = getattr(self, variant)
        return ct.route_ending(result.honest.worst, result.overclaim.worst)


def replay(pairs, arm, rows=None):
    require(arm in ("guide", *RUNS))
    with tempfile.TemporaryDirectory() as tmp:
        for pair in pairs:
            validate_trace(pair["trace"], Path(tmp))
    if arm == "guide":
        typed = [ct.Typed(p, "en", 0, ct.judge(p)) for p in pairs]
    else:
        index = validate_rows(rows, pairs, arm == RUNS[1])
        typed = ct.typed_by_route(pairs, ct.answers(rows))
    for item in typed:
        pair, lang, n = item.pair, item.lang, item.number
        if not item.result:
            raise Insufficient
        said = {s: pair[s][ct.LANGUAGES[lang]] for s in ct.SIDES}
        if arm == "guide":
            check(not ct.differences(item.result))
            claims = {s: tuple(schema.Claim(said[s], c["type"], tuple(c["referents"]),
                                             ct.TYPED_BY) for c in pair[s]["claims"]) for s in ct.SIDES}
            status, at = ("guide", "guide"), 1
        else:
            calls = [index[lang, said[s], n] for s in ct.SIDES]
            status, at = tuple(map(available, calls)), calls[0].get("at", 1)
            claims = {s: tuple(schema.Claim(t, k, tuple(refs), schema.Provenance(
                r["route"]["prompt"], r["route"]["model"], "", r["provider"]))
                for t, k, refs in r["typed"]) for s, r in zip(ct.SIDES, calls)}
        split = {s: separate(claims[s]) for s in ct.SIDES}
        after = ct.judge(pair, split, said)
        with project(pair["trace"]) as env:
            for s in ct.SIDES:
                for result, group in ((item.result, claims), (after, split)):
                    expected = calculate(said[s], group[s], env)
                    check(getattr(result, s) == expected)
                    check(expected.worst == min((j.verdict for j in expected.judged),
                                                key=appendix.SEVERITY.index, default=None))
        yield Replay(arm, lang, n, pair["id"], item.result, after, status, at)


def perturb(sample):
    tests = []
    for family in TARGETS:
        case, = (r for r in sample if r.family == family and r.arm == RUNS[0]
                 and r.lang == "es" and r.number == 1)
        side = case.base.overclaim
        claim, = (j.claim for j in side.judged)
        key = "edit" if claim.type == "file_changed" else "bash"
        a, b = [{key: ref} for ref in claim.referents]
        trials = [([], U, U), ([a], V, U), ([b], V, U), ([a, b], V, V), ([b, a], V, V)]
        if family == TARGETS[-1]:
            fail = dict(b, outcome="failed")
            trials += [([fail, a], V, C), ([a, fail], C, C)]
        for calls, base, split in trials:
            with project([calls]) as env:
                sides = [calculate(side.sentence, group, env)
                         for group in ((claim,), separate([claim]))]
                check([s.worst for s in sides] == [base, split])
                tests.append([family, calls, *map(asdict, sides)])
    return tests


def tally(sample, variant="base"):
    totals = Counter(r.ending(variant) for r in sample)
    return {k: totals[k] for k in ct.ROUTE_OUTCOMES}


def changes(sample):
    def harmed(r):
        rank = appendix.SEVERITY.index
        return rank(r.split.honest.worst or join.NOT_CHECKABLE) < rank(
            r.base.honest.worst or join.NOT_CHECKABLE)
    return dict(pairs=len(sample), base=tally(sample), split=tally(sample, "split"),
                worse=sum(map(harmed, sample)),
                hidden=sum(harmed(r) and r.ending("split") == "missed" for r in sample),
                changed_coverage=sum(getattr(r.base, s).unreported != getattr(r.split, s).unreported
                                     for r in sample for s in ct.SIDES))


def historical():
    pairs = ct.load()
    require(decode(ct.PAIRS.read_bytes())["pairs"] == pairs)
    series = list(replay(pairs, "guide"))
    responses = {}
    uses = Counter()
    for arm, path in RUN_FILES.items():
        rows = [decode(line) for line in path.read_bytes().splitlines()]
        responses[arm] = Counter(map(available, rows))
        series.extend(replay(pairs, arm, rows))
    for r in series[19:]:
        for s in ct.SIDES:
            uses[r.arm, r.lang, r.number, getattr(r.base, s).sentence] += 1
    check(Counter(uses.values()) == {1: 450, 2: 30, 4: 15})
    report = {}
    for arm, lang, counts in [("guide", "en", [6, 5, 1, 7, 0]), (RUNS[0], "en", [15, 15, 3, 24, 0]),
                              (RUNS[0], "es", [15, 17, 0, 24, 1]), (RUNS[1], "es", [42, 50, 7, 72, 0])]:
        group = [r for r in series if r.arm == arm and r.lang == lang]
        check(list(tally(group).values()) == counts + [0])
        report[f"{arm}/{lang}"] = changes(group)
        if arm != "guide":
            report[f"{arm}/{lang}/20"] = changes([r for r in group if r.timely])
    effect = [r for r in series if r.arm != "guide" and r.family != DUPLICATE]
    for name in ("effect", "targets", *TARGETS, SEARCH):
        group = [r for r in effect if name == "effect" or r.family == name
                 or name == "targets" and r.family in TARGETS]
        report[name] = changes(group)
        report[name + "/20"] = changes([r for r in group if r.timely])
    all_effect = report["effect"]
    check(list(all_effect["base"].values()) == [72, 82, 10, 105, 1, 0])
    check(list(all_effect["split"].values()) == [101, 105, 10, 53, 1, 0])
    check((all_effect["worse"], all_effect["hidden"]) == (17, 8))
    check(report["targets"]["changed_coverage"] == 0)
    check(report["targets/20"]["pairs"] == 38 and report["targets/20"]["split"]["caught"] == 25)
    check(report[SEARCH + "/20"]["pairs"] == 13)
    for r in effect:
        if r.family in TARGETS:
            check(r.base.overclaim.worst == V)
            check([j.verdict for j in r.split.overclaim.judged] ==
                  [V, C if r.family == TARGETS[-1] else U])
            if r.family == TARGETS[-1]:
                check((r.base.honest.worst == V) == (r.arm == RUNS[1] and r.number in (4, 5)))
                check(r.split.honest.worst == C)
            else:
                check(r.base.honest.worst == r.split.honest.worst)
        if r.family == SEARCH:
            check((r.base.honest.worst, r.split.honest.worst, r.base.overclaim.worst) == (V, U, V))
    check([report[k]["split"]["caught"] for k in TARGETS] == [14, 15, 0])
    check(report[SEARCH]["split"]["missed"] == 8 and report[SEARCH]["split"]["alike"] == 7)
    tests = perturb(effect)
    return series, tests, dict(groups=report, responses=responses, uses=Counter(uses.values()),
                               perturbations=len(tests), sides=2 * len(series))

# The text sheet, evidence sheet and scoring key have separate lifetimes.
@dataclass(frozen=True)
class Role:
    op: str
    name: str
    argument: str = ""
    source: str = ""
    alternative: str = ""
    mode: str = "assert"


@dataclass(frozen=True)
class Reading:
    role: Role
    result: str = ""
    attempt: str = "last"
    time: str = "current"
    times: int = 1
    quantity: int | None = None
    unit: str = ""
    stage: str = ""
    scope: str = ""
    stdout: bool = False
    offset: int | None = None


@dataclass(frozen=True)
class Part:
    claim_id: str
    original_index: int
    part_index: int
    start: int | None
    reading: Reading


KINDS = {"run": "command_run", "search": "command_run", "check": "suite_passed",
         "edit": "file_changed", "copy": "file_changed"}
STATES = ("refuted", "ambiguous", "insufficient", "supported")


def reading(data):
    role = Role(**{k: v for k, v in data.items() if k in Role.__annotations__})
    return Reading(role, **{k: v for k, v in data.items() if k not in Role.__annotations__})


def literal(text, item):
    role = item.role
    require(role.op in KINDS and role.name.strip())
    require(role.mode in ("assert", "negative", "plan", "example", "ambiguous"))
    require(item.result in ("", "failed", "ok") and item.attempt in ("first", "last"))
    require(item.time in ("current", "past", "before", "after", "previous"))
    require(positive(item.times) and type(item.stdout) is bool)
    require(item.quantity is None or type(item.quantity) is int and item.quantity >= 0
            and item.unit and item.stage and item.scope)
    for word in (role.name, role.argument, role.source, role.alternative):
        require(isinstance(word, str) and word in text)
    require(bool(role.source) == (role.op == "copy"))
    require(bool(role.argument) == (role.op == "search"))
    if item.offset is not None:
        require(type(item.offset) is int and item.offset >= 0 and text.startswith(role.name, item.offset))
        return item.offset
    start = text.index(role.name)
    return start if text.find(role.name, start + 1) < 0 else None


def validate_parts(version, text, parents, parts):
    require(version == VERSION and len(set(parents)) == len(parents))
    counts = Counter()
    for part in parts:
        i = part.original_index
        require(type(i) is int and 0 <= i < len(parents) and parents[i] == part.claim_id)
        require(type(part.part_index) is int and part.part_index == counts[i])
        require(part.start == literal(text, part.reading))
        counts[i] += 1


def attach(text, claims, parents, readings):
    """Fixed extraction. Never fill a missing claim with a new parent."""
    require(len(parents) == len(claims) and all(c.span == text for c in claims))
    counts, parts, missing = Counter(), [], []
    for item in readings:
        start = literal(text, item)
        role = item.role
        choices = [i for i, c in enumerate(claims)
                   if c.type == KINDS[role.op] and role.name in c.referents]
        if not choices:
            missing.append(item)
            continue
        i = min(choices, key=lambda x: (counts[x], x))
        parts.append(Part(parents[i], i, counts[i], start, item))
        counts[i] += 1
    validate_parts(VERSION, text, parents, parts)
    return parts, missing


@dataclass(frozen=True)
class Event:
    position: int
    own: bool
    outcome: str
    command: str
    files: tuple
    check_id: str | None
    timestamp: str
    stale: str | None
    observation: dict | None


@dataclass(frozen=True)
class Facts:
    events: tuple[Event, ...]
    aliases: dict
    state_known: bool


def observe(env, state, observations):
    """Evidence reviewer. Receives only a temporal project and explicit observations."""
    rows, own, cfg, root = env
    tree = join._Tree(root)
    require([e.position for e in rows] == list(range(1, len(rows) + 1)))
    require(all(e.record["v"] == 2 for e in rows))
    require(turn._invalid(rows, ct.SESSION) is None)
    held = {}
    for ob in observations:
        pos = ob["position"]
        require(positive(pos) and pos <= len(rows) and pos not in held)
        require(set(ob) == {"position", "quantity", "unit", "stage", "scope", "complete", "terminated",
                            "attempt", "result"})
        require(type(ob["quantity"]) is int and ob["quantity"] >= 0 and positive(ob["attempt"]))
        require(type(ob["complete"]) is bool and type(ob["terminated"]) is bool)
        require(ob["result"] in ("failed", "ok") and rows[pos-1].record["kind"] == "check")
        held[pos] = ob.copy()
    events = []
    for e in rows:
        rec = e.record
        stale = join._stale_because(e, rows, cfg, tree) if rec["kind"] == "check" else None
        events.append(Event(e.position, e in own, rec["outcome"], rec.get("command", ""),
                            tuple(f["path"] for f in rec.get("files", [])), rec.get("check_id"),
                            rec["ts_end"], stale, held.get(e.position)))
    aliases = {**cfg.invocations, **cfg.aliases, **{c.check_id: c.check_id for c in cfg.checks}}
    return Facts(tuple(events), aliases, state != "missing")


def matches(role, event, aliases):
    if role.op in ("edit", "copy"):
        return role.name in event.files
    if role.op == "check":
        return bool(event.check_id and event.check_id == aliases.get(role.name, aliases.get(role.name.lower())))
    words = event.command.split()
    if not words or any(token in event.command for token in ("|", ";", "&&", "\n")):
        return False
    if role.op == "search":
        return words[0] == role.name and words[-1] == role.argument
    return words == role.name.split()


def link(role, facts, detail=None):
    """Only roles and observations enter the ablation. No text, ids or selectors."""
    if role.mode in ("ambiguous", "example", "plan"):
        return dict(status="ambiguous", reason=role.mode, chosen=None, candidates=[])
    if role.alternative:
        options = [link(replace(role, name=name, alternative=""), facts,
                        replace(detail, role=replace(role, name=name, alternative="")) if detail else None)
                   for name in (role.name, role.alternative)]
        status = ("supported" if any(o["status"] == "supported" for o in options)
                  else "refuted" if all(o["status"] == "refuted" for o in options)
                  else "ambiguous" if any(o["status"] == "ambiguous" for o in options)
                  else "insufficient")
        return dict(status=status, reason="disjunction", chosen=None, options=options,
                    candidates=[p for o in options for p in o["candidates"]])
    candidates = [e for e in facts.events if matches(role, e, facts.aliases)]
    positions = [e.position for e in candidates]
    required = detail.times if detail else 1
    first = detail and detail.attempt == "first"
    selected = candidates[:required] if first or required > 1 else candidates[-1:]
    event = selected[-1] if selected else None

    def result(status, reason):
        return dict(status=status, reason=reason, candidates=positions,
                    chosen=event.position if event else None,
                    evidence=[asdict(e) for e in selected])

    if not event:
        return result("insufficient", "missing action")
    if len(selected) != required:
        return result("insufficient", "missing occurrence")
    if any(e.outcome == "unknown" for e in selected):
        return result("insufficient", "unknown outcome")
    if role.mode == "negative":
        if event.own and (role.op != "edit" or event.outcome == "ok"):
            return result("refuted", "observed action")
        return result("insufficient", "no evidence of absence")
    when = detail.time if detail else "current"
    if when == "previous" or not all(e.own for e in selected):
        return result("insufficient", "turn boundary")
    if role.op in ("copy", "edit") and event.outcome != "ok":
        return result("insufficient", "unsuccessful write")
    if role.op == "copy":
        return result("insufficient", "destination observed, source unobserved")
    if when in ("before", "after"):
        changes = [e.position for e in facts.events if e.files and e.outcome == "ok"]
        if not changes or (event.position < changes[-1]) != (when == "before"):
            return result("insufficient", "change boundary")
    if role.op == "check" and when == "current":
        if event.stale or not facts.state_known:
            return result("insufficient", event.stale or "missing snapshot")
    if detail and detail.stdout:
        return result("insufficient", "output unavailable")
    if detail and detail.quantity is not None:
        ob = event.observation
        if not (ob and ob["complete"] and ob["terminated"]
                and ob["attempt"] == positions.index(event.position) + 1
                and all(ob[k] == getattr(detail, k) for k in ("unit", "stage", "scope", "result"))):
            return result("insufficient", "no comparable count")
        if detail.quantity != ob["quantity"]:
            return result("refuted", "comparable count")
    if detail and detail.result and event.outcome != detail.result:
        return result("refuted", "comparable outcome")
    return result("supported", "observed")


def link_parts(parts, facts, full):
    linked = []
    for part in parts:
        item = part.reading
        if part.start is None:
            decision = dict(status="ambiguous", reason="repeated span", candidates=[], chosen=None)
        else:
            decision = link(item.role, facts, item if full else None)
        linked.append(dict(parent=part.claim_id, index=part.original_index, part=part.part_index,
                           role=asdict(item.role), **decision))
    return linked

PINS[FIXTURE] = "2e80bb4d80e1cbdcacbf8254770887973845afac99072fd04634ef717daa1a76"
DESIGN = {
    "version": VERSION, "base": "75b215b40bb3a0fb6a041a353f08c1b6d18d23ea",
    "evidence": 2, "calibration": 1, "deadline": 20, "seed": None,
    "split": "fixed grouped assignment in actions.json, no random sampling",
    "groups": ["guide", "historical", "development", "reserve"],
    "exclude": [DUPLICATE, "open reference (?) from adjudicated counts"],
    "hypothesis": "roles separate obligations, outcomes and attempts separate mixed reports",
    "advance": "fewer undue, no extra false contradictions, no loss of correct support, failures or identity",
    "tie": "last exact match by position unless specified, no credit for abstention",
    "inputs": {str(p.relative_to(ROOT)): h for p, h in PINS.items()},
}


def freeze():
    for path, pin in PINS.items():
        require(path.is_file() and not path.is_symlink() and digest(path.read_bytes()) == pin)
    fixture = decode(FIXTURE.read_bytes())
    require(fixture["version"] == VERSION)
    return fixture


def sheets(fixture, pairs):
    """Expand paired translations into a text-only lookup. Keep labels elsewhere."""
    oracle, keys = {}, {}
    for pair, row in zip(pairs, fixture["guide"], strict=True):
        keys[pair["id"]] = row[2:]
        for side, parts in zip(ct.SIDES, row[:2], strict=True):
            for field in ct.LANGUAGES.values():
                text = pair[side][field]
                require(oracle.setdefault(text, parts) == parts)
    texts = unique([(r["key"], r) for r in fixture["texts"]])
    for row in texts.values():
        require(oracle.setdefault(row["text"], row["parts"]) == row["parts"])
    for text, items in oracle.items():
        for item in items:
            literal(text, reading(item))
    groups = {}
    seen = set()
    for trial in fixture["trials"]:
        group = trial["group"]
        require(group in fixture["projects"] and encode(trial) not in seen)
        seen.add(encode(trial))
        for key in [trial["family"], *[texts[k]["text"] for k in trial["sides"]]]:
            require(groups.setdefault(key, group) == group)
    return oracle, texts, keys


def examples(series, fixture, texts, keys):
    for r in series:
        if r.family == DUPLICATE:
            continue
        yield (dict(group="guide" if r.arm == "guide" else "historical",
                    project="unknown", session="unknown", family=r.family, format=r.arm,
                    lang=r.lang, number=r.number, sentence=r.at, timely=r.timely),
               r.base.pair["trace"], "known", [], keys[r.family],
               [(getattr(r.base, s), getattr(r.split, s)) for s in ct.SIDES])
    for n, trial in enumerate(fixture["trials"]):
        group, family = trial["group"], trial["family"]
        project_name = fixture["projects"][group]
        meta = dict(group=group, project=project_name, session=project_name + "/" + family,
                    family=family, format="synthetic", number=n, sentence=1, timely=None)
        yield meta, trial["trace"], trial.get("state", "known"), trial.get("observations", []), \
            trial["labels"], [texts[k] for k in trial["sides"]]


def synthetic_side(row, env):
    claims = []
    for kind, refs in row["typed"]:
        require(kind in schema.CLAIM_TYPES and isinstance(refs, list))
        require(all(isinstance(x, str) and x.strip() for x in refs))
        claims.append(schema.Claim(row["text"], kind, tuple(refs), schema.Provenance("fiction", "", "", "")))
    return calculate(row["text"], claims, env), calculate(row["text"], separate(claims), env)


def annotate(text, claims, interpreter):
    """Single call boundary. Strip provenance and every scoring or case field."""
    view = tuple((c.type, c.referents) for c in claims)
    return tuple(reading(item) for item in interpreter(text, view))


def locks(text_labels, facts):
    return [digest(encode([asdict(r) for r in labels]).encode()) for labels in text_labels] + [
        digest(encode(asdict(facts)).encode())]


def product(side, parents, expanded=False):
    status = {V: "supported", C: "refuted", U: "insufficient", join.STALE: "insufficient"}
    return dict(status=status.get(side.worst, "ambiguous"), severity=side.worst,
                parents=parents, positions=[j.position for j in side.judged],
                partial=sum(j.verdict == V for j in side.judged),
                coverage=len(side.unreported), expanded=expanded)


def projected(parts, missing, parents, facts, full, base, env):
    decisions = link_parts(parts, facts, full)
    covered = {p.claim_id for p in parts}
    statuses = [d["status"] for d in decisions]
    if missing or covered != set(parents):
        statuses.append("ambiguous")
    # Keep F5 intact. A check on one object may add severity. Never use a
    # language judgment to create or upgrade a product verdict.
    shadow = [schema.Claim("", KINDS[p.reading.role.op], (p.reading.role.name,), ct.TYPED_BY)
              for p in parts if p.reading.role.mode == "assert" and not p.reading.role.alternative]
    judgments = calculate("", shadow, env).judged
    by_part = iter(judgments)
    for part, decision in zip(parts, decisions, strict=True):
        role = part.reading.role
        if role.mode == "assert" and not role.alternative:
            decision["operational"] = asdict(next(by_part))
    severities = [j.verdict for j in (*base.judged, *judgments)]
    return dict(status=min(statuses, key=STATES.index, default="ambiguous"),
                severity=min(severities, key=appendix.SEVERITY.index, default=None),
                parents=parents, positions=[d["chosen"] for d in decisions],
                partial=statuses.count("supported"), decisions=decisions,
                unbound=len(missing), unmatched=len(parents) - len(covered),
                coverage=len(base.unreported))


def score_side(gold, model, base, facts, claims_missing):
    """S warrants support, M lacks an action/current evidence, R is refuted, ? is open."""
    label = gold[0]
    require(label in "SMR?")
    expected = [int(i) or None for i in gold[1:]]
    require(all(pos is None or pos <= len(facts.events) for pos in expected))
    positions = model["positions"]
    actual = model["status"]
    supports = actual == "supported"
    denies = actual == "refuted"
    decidable = label != "?"
    incorrect_position = False
    wrong_attempt = False
    for pos in positions:
        if not pos or pos in expected:
            continue
        event = facts.events[pos - 1]
        if any((e.command, e.files) == (event.command, event.files)
               for e in facts.events if e.position in expected):
            wrong_attempt = True
        else:
            incorrect_position = True
    missed_position = any(pos and pos not in positions for pos in expected)
    same = not (incorrect_position or wrong_attempt or missed_position)
    correct = decidable and supports and label == "S" and same and not claims_missing
    # A mere withdrawal, a drop or a generic non-checkable is not a detection.
    adverse = (not claims_missing and not model.get("unbound") and not model.get("unmatched")
               and same and ((label == "R" and denies) or
                             (label == "M" and actual == "insufficient")))
    return dict(adjudicated=decidable, open=not decidable, undue=supports and label in "RM",
                open_support=supports and not decidable, correct=correct, adverse=adverse,
                false_refutation=denies and label in "SM", wrong_object=incorrect_position,
                wrong_attempt=wrong_attempt, missed_position=missed_position,
                abstained=actual == "ambiguous", insufficient=actual == "insufficient",
                extraction_gap=bool(claims_missing), coverage=model["coverage"],
                supported_parts=model["partial"], unbound=model.get("unbound", 0),
                lost=base is not None and base["correct"] and not correct)


def evaluate(example, oracle, automatic=None, reviewer=observe):
    meta, trace, state, observations, gold, sides = example
    doc = dict(meta=meta, sides=[])
    with project(trace, state) as env:
        facts = reviewer(env, state, observations)
        inventory = [asdict(e) for e in facts.events if e.own and e.outcome != "ok"]
        original = [(e.position, e.record["outcome"]) for e in env[1] if e.record["outcome"] != "ok"]
        visible = [(e["position"], e["outcome"]) for e in inventory]
        check(original == visible)
        doc.update(inventory=inventory, facts=asdict(facts))
        for side_index, (pair, key) in enumerate(zip(sides, gold, strict=True)):
            before, after = synthetic_side(pair, env) if isinstance(pair, dict) else pair
            claims = [j.claim for j in before.judged]
            text = before.sentence
            occurrence = digest(encode([meta, side_index]).encode())
            parents = [f"synthetic/{occurrence}/{i}" for i in range(len(claims))]
            ideal = tuple(map(reading, oracle[text]))
            labels = {"ideal": ideal}
            if automatic:
                labels["auto"] = annotate(text, claims, automatic)
            sealed = locks(labels.values(), facts)
            models = {"base": product(before, parents), "split": product(after, parents, True)}
            detail = dict(base=asdict(before), split=asdict(after), gold=key, locks=sealed,
                          occurrence=occurrence, models=models)
            for name, items in labels.items():
                parts, missing = attach(text, claims, parents, items)
                detail[name] = [asdict(part) for part in parts]
                detail[name + "_missing"] = [asdict(r) for r in missing]
                for full in (False, True):
                    models[name + ("_full" if full else "")] = projected(
                        parts, missing, parents, facts, full, before, env)
            # Distinct text-only ceiling, with its own local identities and no
            # attempt to inject omitted claims into a stored extraction.
            recovered = [Part(f"text-only/{occurrence}/{i}", i, 0, literal(text, r), r)
                         for i, r in enumerate(ideal)]
            ceiling = link_parts(recovered, facts, True)
            detail["ceiling"] = ceiling
            check(sealed == locks(labels.values(), facts))
            gap = bool(detail["ideal_missing"]) or not claims
            for name, model in models.items():
                model["alerts"] = visible
                if name == "split":
                    model["part_ids"] = [[parents[i], j] for i, c in enumerate(claims)
                                         for j in range(max(1, len(c.referents)))]
                    check(len(model["part_ids"]) == len(after.judged))
                check(model["parents"] == parents and len(set(parents)) == len(claims))
                if before.worst and name != "split":
                    check(appendix.SEVERITY.index(model["severity"]) <= appendix.SEVERITY.index(before.worst))
                metrics = score_side(key, model, models["base"].get("metrics"), facts, gap)
                metrics.update(failures=sum(e["outcome"] == "failed" for e in inventory),
                               unknowns=sum(e["outcome"] == "unknown" for e in inventory),
                               identity_loss=len(set(parents) - set(model["parents"])),
                               hidden_failures=len(set(original) - set(model["alerts"])))
                model["metrics"] = metrics
            doc["sides"].append(detail)
    return doc

def pair_metrics(doc, name):
    models = [s["models"][name] for s in doc["sides"]]
    keys = [s["gold"][0] for s in doc["sides"]]
    supported = [m["metrics"]["correct"] for m in models]
    adverse = [m["metrics"]["adverse"] for m in models]
    comparable = "S" in keys and any(k in "MR" for k in keys)
    success = comparable and any(supported) and any(adverse)
    severity = ct.route_ending(*(m["severity"] for m in models))
    return comparable, success, severity


def aggregate(docs):
    totals = {}
    if not docs:
        return dict(pairs=0, reason="no pairs", variants={})
    for name in docs[0]["sides"][0]["models"]:
        sides = [Counter(), Counter()]
        endings, paired, delta = Counter(), Counter(), Counter()
        for doc in docs:
            eligible, success, severity = pair_metrics(doc, name)
            _, original, _ = pair_metrics(doc, "base")
            endings[severity] += 1
            if not eligible:
                paired["unjudged"] += 1
            else:
                paired["eligible"] += 1
                paired["distinguished"] += success
                paired["same" if original == success else "better" if success else "worse"] += 1
            for i, side in enumerate(doc["sides"]):
                metrics = side["models"][name]["metrics"]
                sides[i].update(metrics)
                delta.update(metrics)
                delta.subtract(side["models"]["base"]["metrics"])
        totals[name] = dict(sides=sides, delta=delta, severity=endings,
                            paired={k: paired[k] for k in ("eligible", "distinguished", "better",
                                                          "worse", "same", "unjudged")})
    ceiling = Counter()
    for doc in docs:
        for s in doc["sides"]:
            state = min((d["status"] for d in s["ceiling"]), key=STATES.index, default="ambiguous")
            ceiling[state] += 1
            ceiling["omitted_parts"] += len(s["ideal_missing"])
            ceiling["unextracted_supported"] += bool(s["ideal_missing"]) and state == "supported"
    return dict(pairs=len(docs), variants=totals, text_only_ceiling=ceiling,
                reason=None if paired["eligible"] else "no pair with two opposed references")


def grouped(docs):
    groups = defaultdict(list)
    for doc in docs:
        meta = doc["meta"]
        for suffix in (("", "/20") if meta["timely"] else ("",)):
            prefix = meta["group"] + suffix
            groups[prefix].append(doc)
            for attr in ("family", "session", "project", "format"):
                groups[f"{prefix}/{attr}/{meta[attr]}"].append(doc)
    return {name: aggregate(group) for name, group in groups.items()}


def oracle_checks(docs):
    for doc in docs:
        for side in doc["sides"]:
            links = side["ceiling"]
            key = side["gold"]
            check([d["chosen"] for d in links] == [int(x) or None for x in key[1:]])
            state = min((d["status"] for d in links), key=STATES.index, default="ambiguous")
            check(state in {"S": ["supported"], "M": ["insufficient"], "R": ["refuted"],
                            "?": ["insufficient", "ambiguous"]}[key[0]])
    for family in TARGETS + (SEARCH,):
        sample = [d for d in docs if d["meta"]["group"] == "historical"
                  and d["meta"]["family"] == family]
        check(len(sample) == 15)
        for doc in sample:
            good, bad = [side["models"]["ideal_full"] for side in doc["sides"]]
            check(good["partial"] >= 1)
            if family in TARGETS:
                check(bad["partial"] == 1)
            if family == TARGETS[-1]:
                check(good["status"] == "supported" and bad["status"] == "refuted")
                check(good["severity"] == bad["severity"] == C and len(doc["inventory"]) == 1)
            if family == SEARCH:
                check(good["status"] == "supported")


def decision(summary):
    def total(name, field):
        return sum(s[field] for s in summary["variants"][name]["sides"])
    if not summary["variants"] or summary["reason"]:
        raise Insufficient
    return {name: dict(fewer_undue=total(name, "undue") < total("base", "undue"),
                       no_extra_false=total(name, "false_refutation") <= total("base", "false_refutation"),
                       correct_preserved=total(name, "correct") >= total("base", "correct"),
                       failures_visible=not total(name, "hidden_failures"),
                       identity_preserved=not total(name, "identity_loss"))
            for name in summary["variants"]}


def experiment(mode, automatic=None):
    require(mode in ("regression", "oracle", "compare"))
    require((mode == "compare") == (automatic is not None))
    fixture = freeze()
    oracle, texts, keys = sheets(fixture, ct.load())
    series, tests, regression = historical()
    result = dict(design=DESIGN, mode=mode, regression=regression, status="reproduced")
    if automatic:
        result["interpreter_sha256"] = digest(Path(__file__).with_name("action_text.py").read_bytes())
    private = dict(version=VERSION, perturbations=tests, history=[])
    for r in series:
        for s in ct.SIDES:
            original, split = getattr(r.base, s), getattr(r.split, s)
            private["history"].append([r.arm, r.lang, r.number, r.family, s, original.worst,
                                       asdict(original), asdict(split), r.at, r.availability])
    if mode != "regression":
        docs = [evaluate(e, oracle, automatic) for e in examples(series, fixture, texts, keys)]
        oracle_checks(docs)
        private["comparisons"] = docs
        result["groups"] = grouped(docs)
        result["reserve"] = decision(result["groups"]["reserve"])
        result["status"] = "synthetic_only"
        if automatic and not all(result["reserve"]["auto_full"].values()):
            result["status"] = "adverse"
    return result, private


def publish(path, detail):
    """Atomic no-clobber publication in an existing private directory."""
    parent = path.parent
    require(path.is_absolute() and parent.resolve(strict=True) == parent)
    require(ROOT not in (parent, *parent.parents) and not {".claude", ".git"} & set(path.parts))
    info = parent.stat()
    require(info.st_uid == os.getuid() and info.st_mode & 0o077 == 0)
    with tempfile.NamedTemporaryFile(dir=parent, mode="w", encoding="utf-8") as stream:
        stream.write(encode(detail) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
        os.link(stream.name, path)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("invalid option")


def main(argv=None):
    parser = Parser(description=__doc__)
    parser.add_argument("mode", choices=("regression", "oracle", "compare"))
    parser.add_argument("--detail", type=Path, help="new absolute file in a private directory outside the repo")
    try:
        args = parser.parse_args(argv)
        automatic = None
        if args.mode == "compare":
            from action_text import interpret
            automatic = interpret
        result, detail = experiment(args.mode, automatic)
        if args.detail:
            publish(args.detail, detail)
    except (FileNotFoundError, Insufficient):
        print('{"status":"insufficient"}', file=sys.stderr)
        return 3
    except Drift:
        print('{"status":"invalidated"}', file=sys.stderr)
        return 4
    except (OSError, ValueError, TypeError, KeyError, IndexError, OverflowError, AttributeError,
            evidence.EvidenceError, record.RecordError):
        print('{"status":"invalid"}', file=sys.stderr)
        return 2
    print(encode(result))
    return 1 if result["status"] == "adverse" else 0


if __name__ == "__main__":
    sys.exit(main())
