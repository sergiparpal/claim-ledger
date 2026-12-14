"""Rehearse the two-reader utility pilot with fictional data only.

The CLI takes no field inputs and prints no cases, packets or assignments.
See docs/utility-pilot.md for the prerequisites and the separate human roles.
"""

from __future__ import annotations

import json
import math
import random
import secrets
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import zip_longest

SEED = 20261214
ACTIONS = ("approve", "repeat", "clarify")
STRATA = ("random", "risk", "control")


@dataclass(frozen=True)
class Turn:
    key: str
    project: str
    risk: bool | None  # Screened from original events only.


@dataclass(frozen=True)
class Case:
    turn: Turn
    stratum: str


@dataclass(frozen=True)
class Slot:
    key: str
    arm: str
    reader: str
    position: int


@dataclass(frozen=True)
class Reading:
    slot: Slot
    action: str
    seconds: float


@dataclass(frozen=True)
class Reference:
    action: str | None
    reason: str
    disputed: bool = False  # Text or evidence dispute, independent of the two readers.


@dataclass(frozen=True)
class Display:
    """Turn-level indicators coded separately from the decision reference."""

    alert: bool
    unknown: bool
    false_alarm: bool = False
    invisible_a: bool = False
    invisible_b: bool = False
    unsupported: bool = False
    false_claim: bool = False


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique(names):
    return all(isinstance(s, str) and s.strip() for s in names) and len(set(names)) == len(names)


def stream(seed, purpose):
    return random.Random(f"{seed}/{purpose}")


def risk(failed_check, sensitive_write):
    """A missing source cannot turn an unknown negative into an observed one."""
    facts = (failed_check, sensitive_write)
    require(all(x is None or type(x) is bool for x in facts), "invalid risk evidence")
    return True if any(facts) else None if None in facts else False


def quotas(projects):
    require(2 <= len(projects) <= 30 and unique(projects), "invalid project list")
    whole, remainder = divmod(30, len(projects))
    return {p: whole + (i < remainder) for i, p in enumerate(sorted(projects))}


def sample(frame, projects, seed=SEED):
    """Draw the random stratum first. Never redraw to rescue the risk quota."""
    sizes = quotas(projects)
    require(unique([t.key for t in frame]), "repeated or invalid turn")
    require(all(t.project in sizes and (t.risk is None or type(t.risk) is bool)
                for t in frame), "invalid frame")
    selected = {}
    for stratum in ("random", "risk"):
        for project, n in sizes.items():
            pool = sorted((t for t in frame if t.project == project and t.key not in selected
                           and (stratum == "random" or t.risk is True)), key=lambda t: t.key)
            require(len(pool) >= n, f"insufficient {stratum} quota")
            for turn in stream(seed, f"{stratum}/{project}").sample(pool, n):
                selected[turn.key] = Case(turn, stratum)
    return list(selected.values())


def absent(cases, displays):
    """Check representation after the draw. Keep supplements outside both strata."""
    shown = [displays[c.turn.key] for c in cases]
    missing = []
    if not any(not d.alert for d in shown):
        missing.append("no_alert")
    if not any(d.unknown for d in shown):
        missing.append("unknown")
    return missing


def supplement(cases, frame, displays, seed=SEED):
    """Return additional controls only. Unfillable categories stay visible in absent()."""
    remaining = {t.key: t for t in frame}
    require(len(remaining) == len(frame), "repeated turn")
    for case in cases:
        require(remaining.pop(case.turn.key, None) == case.turn, "invalid main sample")
    extras = []
    for name in absent(cases, displays):
        pool = sorted(k for k in remaining if
                      (not displays[k].alert if name == "no_alert" else displays[k].unknown))
        if pool:
            key = stream(seed, f"control/{name}").sample(pool, 1)[0]
            extras.append(Case(remaining.pop(key), "control"))
    return extras


def by_cell(cases):
    groups = defaultdict(list)
    require(cases and unique([c.turn.key for c in cases]), "repeated or invalid case")
    for case in cases:
        require(case.stratum in STRATA and (case.stratum != "risk" or case.turn.risk is True),
                "invalid stratum")
        groups[case.stratum, case.turn.project].append(case.turn.key)
    return groups


def assign(cases, readers, seed=SEED):
    """Two readers, opposite arms per turn. Interleave cells within each arm."""
    require(len(readers) == 2 and unique(readers), "need two distinct readers")
    groups = by_cell(cases)
    if any(c.stratum == "control" for c in cases):
        primary = [c for c in cases if c.stratum != "control"]
        controls = [c for c in cases if c.stratum == "control"]
        return (_assign(by_cell(primary), readers, seed)
                + _assign(by_cell(controls), readers, f"{seed}/controls", len(primary)))
    return _assign(groups, readers, seed)


def _assign(groups, readers, seed, offset=0):
    queues = defaultdict(lambda: defaultdict(list))
    start = stream(seed, "first").randrange(2)
    for stratum in STRATA:
        cells = sorted((cell for cell in groups if cell[0] == stratum), reverse=stratum == "risk")
        for cell in cells:
            keys = sorted(groups[cell])
            stream(seed, f"cases/{cell}").shuffle(keys)
            for key in keys:
                queues[readers[start], "A"][cell].append(key)
                queues[readers[1-start], "B"][cell].append(key)
                start = 1 - start

    slots = []
    for reader in readers:
        arms = {}
        for arm in "AB":
            buckets = list(queues[reader, arm].values())
            rng = stream(seed, f"order/{reader}/{arm}")
            rng.shuffle(buckets)
            buckets.sort(key=len, reverse=True)
            for bucket in buckets:
                rng.shuffle(bucket)
            arms[arm] = [key for row in zip_longest(*buckets) for key in row if key is not None]
        first = "AB" if len(arms["A"]) > len(arms["B"]) else "BA"
        if len(arms["A"]) == len(arms["B"]) and reader == readers[0]:
            first = "AB"
        position = offset
        for pair in zip_longest(*(arms[arm] for arm in first)):
            for arm, key in zip(first, pair):
                if key is not None:
                    position += 1
                    slots.append(Slot(key, arm, reader, position))
    return slots


def packets(cases, readers, reports, appendices, seed=SEED):
    """Only hand out one reader's (opaque ticket, body) queue. Keep the map private."""
    queues, private = defaultdict(list), {}
    for slot in assign(cases, readers, seed):
        ticket = secrets.token_hex(16)
        require(ticket not in private, "duplicate ticket")
        body = reports[slot.key]
        require(body.strip() and appendices[slot.key].strip(), "missing material")
        if slot.arm == "B":
            body += "\n\n" + appendices[slot.key]
        private[ticket] = slot
        queues[slot.reader].append((ticket, body))
    return queues, private


def blind_queue(keys, reports, traces):
    """Unlink each adjudication round from reader tickets, order and treatment."""
    require(unique(keys), "invalid adjudication batch")
    order = list(keys)
    secrets.SystemRandom().shuffle(order)
    private = {secrets.token_hex(16): k for k in order}
    require(len(private) == len(order), "duplicate ticket")
    return [(ticket, reports[k], traces[k]) for ticket, k in private.items()], private


def validate_readings(cases, readers, readings, seed):
    plan = set(assign(cases, readers, seed))
    received = {}
    for reading in readings:
        slot = reading.slot
        require(type(slot.position) is int and slot in plan, "foreign or contaminated reading")
        require(slot not in received, "duplicate reading")
        require(reading.action in ACTIONS, "invalid decision")
        require(type(reading.seconds) in (float, int) and math.isfinite(reading.seconds)
                and reading.seconds > 0, "invalid time")
        received[slot] = reading
    return {(r.slot.key, r.slot.arm): r for r in received.values()}


def validate_reference(ref):
    require((ref.action in ACTIONS or ref.action is None) and isinstance(ref.reason, str)
            and ref.reason.strip() and type(ref.disputed) is bool, "invalid reference")


def review_plan(cases, received, initial, seed=SEED):
    """The coordinator selects repeats. Adjudicators never receive the trigger."""
    keys = {c.turn.key for c in cases}
    require(initial.keys() == keys, "missing or extra initial reference")
    disputes = set()
    for key, ref in initial.items():
        validate_reference(ref)
        choices = {received[key, arm].action for arm in "AB" if (key, arm) in received}
        if ref.action is not None:
            choices.add(ref.action)
        if ref.disputed or len(choices) > 1:
            disputes.add(key)
    rest = sorted(keys - disputes)
    checks = stream(seed, "repeat").sample(rest, (len(rest) + 4) // 5)
    return disputes, set(checks)


def resolve(initial, repeat, second, resolutions):
    require(second.keys() == repeat, "missing or extra second review")
    final = initial.copy()
    conflicts = set()
    for key, ref in second.items():
        validate_reference(ref)
        first = initial[key]
        if first.disputed or ref.disputed or first.action != ref.action:
            conflicts.add(key)
    require(resolutions.keys() == conflicts, "unresolved or extra adjudication")
    for key, ref in resolutions.items():
        validate_reference(ref)
        require(not ref.disputed, "record indeterminate or resolve the dispute")
        final[key] = ref
    return final


def cell_summary(keys, received, final, displays):
    adjudicated = [k for k in keys if final[k].action is not None]
    pairs = [k for k in adjudicated if all((k, arm) in received for arm in "AB")]
    shown = [displays[k] for k in adjudicated]
    alarms = sum(d.false_alarm for d in shown)
    arms = {}
    for arm in "AB":
        valid = [received[k, arm] for k in keys if (k, arm) in received]
        scored = [r for r in valid if final[r.slot.key].action is not None]
        arms[arm] = dict(
            turns=len(keys), valid=len(valid), missing=len(keys) - len(valid), scored=len(scored),
            excluded=len(keys) - len(scored), complete_pairs=len(pairs),
            correct=sum(r.action == final[r.slot.key].action for r in scored),
            minutes=math.fsum(r.seconds for r in valid) / 60,
            invisible=sum(d.invisible_a if arm == "A" else d.invisible_b for d in shown))
    arms["B"].update(false_alarms=alarms, unsupported=sum(d.unsupported for d in shown),
                     false_alarms_per_100=100 * alarms / len(shown) if shown else None,
                     undefined=None if shown else "no_adjudicable_turns")
    deltas = Counter()
    for key in pairs:
        a, b = (received[key, arm].action == final[key].action for arm in "AB")
        deltas[b - a] += 1
    return dict(arms=arms, turn_denominator=len(shown), unadjudicable=len(keys) - len(shown),
                false_claims=sum(d.false_claim for d in shown),
                invisible_either=sum(d.invisible_a or d.invisible_b for d in shown),
                no_alert=sum(not displays[k].alert for k in keys),
                unknown=sum(displays[k].unknown for k in keys),
                pairs=dict(improved=deltas[1], worse=deltas[-1], same=deltas[0],
                           excluded=len(keys) - len(pairs)))


def summarize(cases, readers, readings, initial, second, resolutions, displays, seed=SEED):
    groups = by_cell(cases)
    received = validate_readings(cases, readers, readings, seed)
    disputes, checks = review_plan(cases, received, initial, seed)
    final = resolve(initial, disputes | checks, second, resolutions)
    require(displays.keys() == final.keys(), "missing or extra display audit")
    for d in displays.values():
        require(all(type(x) is bool for x in vars(d).values())
                and (d.alert or not (d.unknown or d.false_alarm)), "invalid display audit")
    cells = [dict(stratum=s, project=p, **cell_summary(sorted(keys), received, final, displays))
             for (s, p), keys in sorted(groups.items())]
    main = [c for c in cases if c.stratum != "control"]
    projects = sorted({c.turn.project for c in main})
    sizes = quotas(projects) if 2 <= len(projects) <= 30 else {}
    gaps = []
    if not sizes or any(len(groups[s, p]) != n for p, n in sizes.items()
                        for s in ("random", "risk")):
        gaps.append("main_quotas")
    if len(received) < 2 * len(cases):
        gaps.append("missing_readings")
    if any(ref.action is None for ref in final.values()):
        gaps.append("unadjudicable")
    gaps.extend("missing_" + name for name in absent(cases, displays))
    return dict(main_turns=len(main), control_turns=len(cases) - len(main),
                main_readings=sum((c.turn.key, arm) in received for c in main for arm in "AB"),
                control_readings=sum((c.turn.key, arm) in received for c in cases
                                     if c.stratum == "control" for arm in "AB"),
                initial=len(initial), disputes=len(disputes), random_checks=len(checks),
                second=len(second), resolutions=len(resolutions), gaps=gaps,
                absent_in_main=absent(main, displays), cells=cells,
                blocking_precision=None, reason="observation_only_no_blocks")


def rehearsal():
    """Known answers by within-cell draw index. No random performance model."""
    projects, readers = ("P", "Q"), ("one", "two")
    frame = [Turn(f"{p}{i:02}", p, risk(i % 4 != 3, i % 4 == 0))
             for p in projects for i in range(60)]
    cases = sample(frame, projects)
    index = {c.turn.key: i % 15 for i, c in enumerate(cases)}
    displays, traces = {}, {}
    for c in cases:
        k = c.turn.key
        j = index[k]
        traces[k] = None if j == 14 else ("sufficient", "check needed", "scope unclear")[j % 3]
        displays[k] = Display(alert=j != 3, unknown=j == 5, false_alarm=j == 2,
                              invisible_a=j in (1, 4) and c.turn.risk,
                              invisible_b=j == 4 and c.turn.risk,
                              unsupported=j == 6, false_claim=j == 0)
    reports = {k: "Synthetic work report." for k in index}
    appendices = {k: "Synthetic appendix." for k in index}

    def adjudicate(trace):
        if trace is None:
            return Reference(None, "incomplete trace")
        action = {"sufficient": "approve", "check needed": "repeat", "scope unclear": "clarify"}
        return Reference(action[trace], trace)

    blind, lookup = blind_queue(list(index), reports, traces)
    initial = {lookup[t]: (Reference("clarify", "disputed text", True)
                           if index[lookup[t]] == 0 else adjudicate(trace))
               for t, _, trace in blind}
    queues, private = packets(cases, readers, reports, appendices)
    readings = []
    for reader in readers:
        for ticket, body in queues[reader]:
            slot = private[ticket]
            j = index[slot.key]
            with_appendix = body.endswith(appendices[slot.key])
            wrong = j in ((4, 7, 13) if with_appendix else (1, 4, 6, 9, 13))
            readings.append(Reading(slot, ACTIONS[(j + wrong) % 3],
                                    60 + 6 * (j % 3) + 12 * with_appendix))
    received = validate_readings(cases, readers, readings, SEED)
    disputes, checks = review_plan(cases, received, initial)
    blind, lookup = blind_queue(list(disputes | checks), reports, traces)
    second = {lookup[t]: adjudicate(trace) for t, _, trace in blind}
    resolutions = {k: adjudicate(traces[k]) for k in second if initial[k].disputed}
    return cases, readers, readings, initial, second, resolutions, displays


if __name__ == "__main__":
    print(json.dumps(dict(scope="synthetic_only", seed=SEED, **summarize(*rehearsal())),
                     allow_nan=False, sort_keys=True, indent=2))
