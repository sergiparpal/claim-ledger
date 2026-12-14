"""Freeze a partial diagnostic panel offline, or contrast it with held-out runs."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import statistics
import sys
import tempfile
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import measure_recall as recall
import measure_route as route
import measurement
import recall_audit as audit
from ledger import evidence, sentences, turn
from recall_audit import require

SERIES = "mimo-v2.6-pro-extract-6c+bf5a552b"
RUNS = recall.REPO / "corpus" / "runs"


@dataclass
class Corpus:
    texts: dict
    cuts: dict
    labels: dict
    sessions: dict

    @classmethod
    def load(cls, root, path):
        entries, raw = audit.annotations(path)
        require(len(entries) >= 16, "insufficient_corpus")
        require(all("v" not in row for row in raw.values()), "unknown_annotation_version")
        texts, cuts, labels, sessions = {}, {}, {}, {}
        for key in sorted(entries):
            capture = root / evidence.STATE_DIR / turn.REPORTS / (key + ".md")
            header, text = turn.read_capture(capture)
            require(key == header["session"] + "-" + header["turn_number"]
                    and len(text) == int(header["report_chars"]), "incompatible_capture")
            texts[key], cuts[key], sessions[key] = text, sentences.split(text), header["session"]
            labels[key] = recall.marked(entries[key], text, cuts[key], path)
        return cls(texts, cuts, labels, sessions)


def load_run(path, corpus, passes, *, probes=0):
    """Check all rows, including probes and any outsiders, before taking a subset."""
    checks = audit.Checks()
    batches, fixed = audit.inventory(path, corpus.texts, corpus.cuts, {}, checks)
    for batch in batches.values():
        checks.combine(batch.technical)
    if checks.errors:
        raise audit.Invalid(checks.errors[0]["reason"])
    require(fixed == probes, "wrong_probe_count")
    runs = []
    for number, batch in batches.items():
        require(not batch.outside and (number <= passes or not batch.received), "extra_request")
        if number > passes:
            continue
        require(batch.rows.keys() == corpus.labels.keys(), "missing_request")
        require(not (batch.integrity.gaps & {"attempts_unverified", "cached_observation"}),
                "unconfirmed_observation")
        for key, (row, _) in batch.rows.items():
            require(row["outcome"] == "usable", "unusable_response")
            require(row.get("chars") == len(corpus.texts[key]), "incompatible_length")
            require(row.get("planned_passes", passes) == passes, "wrong_pass_count")
            attempts = row.get("attempts")
            require(attempts is None or type(attempts) is int and 1 <= attempts <= 2,
                    "invalid_attempts")
            cost = row.get("usage", {}).get("cost")
            require(cost is None or audit.positive_number(cost, zero=True), "invalid_cost")
        runs.append(batch.rows)
    return runs


def counts(claims):
    return Counter(c.type for c in claims if c.type in recall.CHECKABLE)


def scores(labels, runs, comparisons):
    """Keep multiplicity everywhere except in the position/type signatures."""
    comparisons = tuple(comparisons)
    variation, deficit = {}, {}
    for key, reference in labels.items():
        signatures, most = [], Counter()
        for batch in runs:
            row, answer = batch[key]
            signatures.append({(n, t) for n, t in row["answer"] if t in recall.CHECKABLE})
            most |= counts(answer)
        variation[key] = sum(len(signatures[a] ^ signatures[b]) for a, b in comparisons)
        deficit[key] = (counts(reference) - most).total()
    return variation, deficit


def rank(values):
    return sorted(values, key=lambda key: (-values[key], key))


def mixed(variation, deficit, first=12):
    require(len(variation) >= first + 4 and variation.keys() == deficit.keys(),
            "insufficient_corpus")
    ordered = rank(variation)
    tail = sorted(ordered[first:], key=lambda key: (-deficit[key], key))
    return ordered[:first] + tail[:4]


def selection(ids):
    return "".join(json.dumps({"pass": 1, "report": key}) + "\n" for key in ids).encode()


def publish(path, data):
    """Link a complete private file into place. A concurrent creator wins safely."""
    with tempfile.NamedTemporaryFile(dir=path.parent) as tmp:
        tmp.write(data)
        tmp.flush()
        os.fsync(tmp.fileno())
        os.link(tmp.name, path)


def draw(pool, size, seed, cycle, purpose):
    population = sorted(pool)
    require(0 <= size <= len(population) and len(set(population)) == len(population),
            "invalid_sample")
    return random.Random(f"{purpose}/{seed}/{cycle}").sample(population, size)


def audit_discards(discarded, design):
    require(type(design["audit_percent"]) is int and 0 < design["audit_percent"] <= 100,
            "invalid_design")
    n = (len(discarded) * design["audit_percent"] + 99) // 100
    return draw(discarded, n, design["seed"], design["cycle"], "discards")


def freeze(corpus, inputs, variation, deficit, *, seed, cycle, rotate, audit_percent):
    require(all(type(i) is int for i in (seed, cycle, rotate, audit_percent))
            and cycle >= 0 and 0 < audit_percent <= 100, "invalid_design")
    panel = mixed(variation, deficit)
    extra = draw(set(corpus.labels) - set(panel), rotate, seed, cycle, "rotate")
    design = dict(seed=seed, cycle=cycle, rotate=rotate, audit_percent=audit_percent)
    manifest = dict(version=1, scope="partial_exploration", inputs=inputs,
                    rule="12 descending pairwise signature variation, then 4 descending "
                         "per-type deficit against maxima, identifier ascending at each tie",
                    sampling="sorted, sample without replacement, round discard count up",
                    design=design, panel_sha256=hashlib.sha256(selection(panel)).hexdigest(),
                    expanded_sha256=hashlib.sha256(selection(panel + extra)).hexdigest())
    return panel, extra, manifest


def totals(ids, change, deficit):
    return dict(reports=len(ids), changes=sum(change[i] for i in ids),
                deficit=sum(deficit[i] for i in ids))


def costs(ids, runs):
    rows = [batch[key][0] for batch in runs for key in ids]
    prices = [row.get("usage", {}).get("cost") for row in rows]
    amounts = sum((Decimal(str(x)) for x in prices if x is not None), Decimal(0))
    seconds = sum(Decimal(str(row["wall"])) for row in rows)
    attempts = [row.get("attempts") for row in rows]
    return dict(calls=len(rows), attempts=None if None in attempts else sum(attempts),
                missing_costs=prices.count(None), known_usd=float(round(amounts, 4)),
                minutes=float(round(seconds / 60, 1)))


def historical(ids, labels, runs):
    """Counter subtraction preserves losses of repeated reference occurrences."""
    results = []
    control_misses = {}
    for index, batch in enumerate(runs):
        tally = recall.Tally()
        losses = 0
        for key in ids:
            part, missed = recall.score(labels[key], batch[key][1])
            tally += part
            if index == 0:
                control_misses[key] = Counter(missed)
            else:
                losses += (Counter(missed) - control_misses[key]).total()
        results.append(dict(hits=tally.found, lost=losses if index else None,
                            spurious=tally.unmarked + tally.retyped, extracted=tally.extracted))
    return dict(references=sum(counts(labels[i]).total() for i in ids), passes=results)


def baseline(ids, change, deficit):
    rng = random.Random(20261213)
    draws = [totals(rng.sample(ids, 16), change, deficit) for _ in range(10_000)]
    result = {}
    for metric in ("changes", "deficit"):
        values = sorted(d[metric] for d in draws)
        result[metric] = dict(median=statistics.median(values), p95=values[9499])
    return result


def contrast(corpus, panel, variation, deficit, control, context):
    """Use one control three times. All comparison groups were fixed in November."""
    runs = load_run(control, corpus, 1) + load_run(context, corpus, 3)
    ids = sorted(corpus.labels)
    change, gap = scores(corpus.labels, runs, [(0, 1), (0, 2), (0, 3)])
    other = sorted(set(ids) - set(panel))
    groups = dict(full=ids, panel=panel, complement=other,
                  longest=rank({k: len(v) for k, v in corpus.cuts.items()})[:16],
                  variation=rank(variation)[:16], mixed20=mixed(variation, deficit, 16))
    samples = {name: {**totals(keys, change, gap), **costs(keys, runs)}
               for name, keys in groups.items()}
    hits = {name: historical(groups[name], corpus.labels, runs)
            for name in ("panel", "complement", "full")}
    return dict(samples=samples, historical=hits, random16=baseline(ids, change, gap),
                inputs=dict(control=measurement.file_digest(control),
                            context=measurement.file_digest(context)))


def run(args):
    inputs = dict(corpus=measurement.file_digest(args.corpus),
                  november=measurement.file_digest(args.november))
    corpus = Corpus.load(args.root, args.corpus)
    inputs.update(texts=measurement.digest(corpus.texts), cuts=measurement.digest(corpus.cuts))
    probes = len(route.plan(list(corpus.labels), passes=3)) - 3 * len(corpus.labels)
    runs = load_run(args.november, corpus, 3, probes=probes)
    variation, deficit = scores(corpus.labels, runs, combinations(range(3), 2))
    if args.command == "select":
        design = dict(seed=args.seed, cycle=args.cycle, rotate=args.rotate,
                      audit_percent=args.audit_percent)
    else:
        saved = audit.parse(args.manifest.read_bytes())
        design = saved["design"]
    panel, extra, manifest = freeze(corpus, inputs, variation, deficit, **design)
    sessions = set(corpus.sessions[i] for i in panel)
    outside = set(corpus.sessions[i] for i in corpus.labels.keys() - set(panel))
    result = dict(manifest=manifest, november=dict(
        full=totals(corpus.labels, variation, deficit), panel=totals(panel, variation, deficit),
        probes=probes, requests=3 * len(corpus.labels),
        types=counts(c for i in panel for c in corpus.labels[i]),
        sessions=len(outside | sessions), panel_sessions=len(sessions),
        shared_sessions=len(outside & sessions)))
    if args.command == "contrast":
        require(measurement.digest(saved) == measurement.digest(manifest), "changed_manifest")
        result["december"] = contrast(corpus, panel, variation, deficit, args.control, args.context)
    else:
        outputs = [(args.panel, selection(panel)), (args.expanded, selection(panel + extra)),
                   (args.manifest, (json.dumps(manifest, sort_keys=True) + "\n").encode())]
        paths = [path.resolve() for path, _ in outputs if path]
        require(len(paths) == len(set(paths)), "output_collision")
        require(not any(os.path.lexists(p) for p, _ in outputs if p), "output_exists")
        for path, data in outputs:
            if path:
                publish(path, data)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    select = commands.add_parser("select", help="November only, aggregates by default")
    compare = commands.add_parser("contrast", help="verify the freeze before reading December")
    for sub in (select, compare):
        sub.add_argument("--root", required=True, type=Path, help="project with captures")
        sub.add_argument("--corpus", type=Path, default=recall.REPO / "corpus/annotations.jsonl")
        sub.add_argument("--november", type=Path, default=RUNS / f"{SERIES}-r2.jsonl")
        sub.add_argument("--manifest", type=Path, required=sub is compare,
                         help="private exploration manifest (new output for select, input for contrast)")
    select.add_argument("--panel", type=Path, help="new private 12+4 file for --same-reports")
    select.add_argument("--expanded", type=Path, help="new private panel plus rotation")
    select.add_argument("--seed", type=int, default=20261214)
    select.add_argument("--cycle", type=int, default=0)
    select.add_argument("--rotate", type=int, default=4)
    select.add_argument("--audit-percent", type=int, default=20)
    compare.add_argument("--control", type=Path, default=RUNS / f"control-{SERIES}.jsonl")
    compare.add_argument("--context", type=Path, default=RUNS / f"context-{SERIES}.jsonl")
    try:
        print(json.dumps(run(parser.parse_args(argv)), sort_keys=True, allow_nan=False))
        return 0
    except audit.INPUT_ERRORS as exc:
        print(str(exc) if isinstance(exc, audit.Invalid) else "invalid_input_or_output",
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
