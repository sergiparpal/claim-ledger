"""Aggregate recall and the evidence for a decision. No report identifiers leave here."""

from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date
from fractions import Fraction

import annotate
import measure_recall as legacy
import measurement
import recall_matching
from ledger import schema, sentences, turn

PASSES = tuple(range(1, legacy.PASSES + 1))
OUTCOMES = ("usable", "over_deadline", "failed", "unusable")
INPUT_ERRORS = (ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError,
                RecursionError, OSError, legacy.MeasureError, annotate.AnnotateError, turn.TurnError)


def ratio(hits, total):
    return {"numerator": hits, "denominator": total, "value": hits / total if total else None,
            "reason": None if total else "zero_denominator"}


def require(ok, reason):
    if not ok:
        raise Invalid(reason)


class Invalid(ValueError):
    """Only fixed, public reason codes may be used here."""


def parse(raw):
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), "duplicate_key")
        return obj

    value = json.loads(raw, object_pairs_hook=unique)
    json.dumps(value, allow_nan=False)
    require(isinstance(value, dict), "expected_object")
    return value


def positive_number(x, *, zero=False):
    return type(x) in (int, float) and math.isfinite(x) and (x >= 0 if zero else x > 0)


def named(value):
    return isinstance(value, str) and bool(value.strip())


def identifier(value):
    return named(value) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", value)


@dataclass
class Checks:
    errors: list = field(default_factory=list)
    failures: set = field(default_factory=set)
    gaps: set = field(default_factory=set)

    def combine(self, other):
        self.errors.extend(other.errors)
        self.failures.update(other.failures)
        self.gaps.update(other.gaps)

    def result(self):
        state = ("error" if self.errors else "fail" if self.failures else
                 "inconclusive" if self.gaps else "pass")
        return {"status": state, "errors": self.errors, "failures": sorted(self.failures),
                "gaps": sorted(self.gaps)}


def decision(technical, historical, effective, integrity, scope):
    operational = Checks()
    operational.combine(integrity)
    if scope != "historical":
        operational.combine(effective)
    combined = Checks()
    for part in (technical, historical, operational):
        combined.combine(part)
    code = {"pass": 0, "fail": 1, "error": 2, "inconclusive": 3}[combined.result()["status"]]
    return dict(technical=technical.result(), historical=historical.result(),
                operational={**operational.result(), "effective": effective.result(),
                             "integrity": integrity.result()}, code=code)


def annotations(path):
    entries = legacy.read(path)
    if not entries:
        return entries, {}
    rows = [parse(line) for line in path.read_bytes().splitlines()]
    require(all(identifier(r["report"]) and "version" not in r for r in rows),
            "invalid_annotation")
    return entries, {r["report"]: r for r in rows}


def provenance(rows, human, plan, checks):
    role = "anchor" if human else "annotator"
    model = plan.get("annotator", {})
    for row in rows.values():
        by = row.get("by")
        if not named(by) or by.lower() in ("none", "unknown", "n/a"):
            checks.gaps.add(role + "_identity_missing")
        elif human:
            if not by.isalpha() or not by.isupper():
                checks.gaps.add("initials_unconfirmed")
        elif plan:
            if not all(named(model.get(k)) for k in ("model", "version")):
                checks.gaps.add("annotator_version_missing")
            elif by != model["model"] + " " + model["version"]:
                # annotate_model signs a versioned model id followed by its CLI.
                signed = by.partition(" via ")[0]
                if signed == model["model"]:
                    checks.gaps.add("annotator_version_missing")
                elif signed != model["model"] + "-" + model["version"]:
                    checks.failures.add("annotator_signature_mismatch")
        if not row.get("annotated"):
            checks.gaps.add(role + "_date_missing")
        else:
            when = date.fromisoformat(row["annotated"])
            if plan.get("frozen_at") and when > measurement.instant(plan["frozen_at"]).date():
                checks.failures.add(role + "_after_freeze")


def reference(args, plan, checks):
    corpus, labels = annotations(args.corpus)
    require(corpus, "empty_corpus")
    anchor, people = annotations(args.anchor)
    reports, _ = annotate.find_reports([args.root])
    texts = {r.report_id: r.text for r in reports}
    if plan.get("frozen_at"):
        frozen = measurement.instant(plan["frozen_at"])
        for report in reports:
            if report.report_id not in corpus:
                continue
            if report.captured is None:
                checks.gaps.add("capture_date_missing")
            elif report.captured > frozen:
                checks.failures.add("capture_after_freeze")
            header, _ = turn.read_capture(report.path)
            if "backfill_reports.py" in header.get("note", ""):
                checks.failures.add("rebuilt_capture")
    cuts, marked = {}, {}
    for key, entry in corpus.items():
        if key not in texts:
            # Keep the frozen denominator even when placement is impossible.
            cuts[key] = None
            marked[key] = [legacy.Marked(frozenset(), kind) for _, kind in entry.claims]
            checks.gaps.add("capture_unavailable")
            continue
        cuts[key] = sentences.split(texts[key])
        marked[key] = legacy.marked(entry, texts[key], cuts[key], args.corpus)
    available = {k: v for k, v in corpus.items() if k in texts}
    pairs = legacy.anchored(anchor, available, texts, (args.anchor, args.corpus))
    forward, reverse = legacy.agree(pairs)
    agreement = dict(reports=len(pairs), outside_reference=len(set(anchor) - set(corpus)),
                     annotator=ratio(forward.found, forward.checkable),
                     human=ratio(reverse.found, reverse.checkable))
    if not pairs:
        checks.gaps.add("no_matching_anchor")
    elif not forward.checkable or not reverse.checkable:
        checks.gaps.add("undefined_agreement")
    if len(corpus) < legacy.REPORTS_AT_LEAST:
        checks.failures.add("fewer_than_50_reports")
    provenance(labels, False, plan, checks)
    provenance(people, True, plan, checks)
    if not plan:
        checks.gaps.update(("historical_replay", "no_predeclaration"))
    else:
        validate_plan(plan, checks, corpus, args, anchor)
    return texts, cuts, marked, agreement


def validate_plan(plan, checks, corpus, args, anchor):
    for key in ("real", "isolated", "complete", "unseen"):
        if key not in plan:
            checks.gaps.add(key + "_missing")
        else:
            require(type(plan[key]) is bool, "invalid_attestation")
            if not plan[key]:
                checks.failures.add(key + "_required")
    for key, path in (("corpus", args.corpus), ("anchor", args.anchor),
                      ("guide", legacy.REPO / "docs" / "ANNOTATING.md")):
        if key not in plan or (key == "anchor" and not anchor):
            checks.gaps.add(key + "_unconfirmed")
        else:
            require(plan[key] == measurement.file_digest(path), key + "_changed")
    if set(anchor) - set(corpus):
        checks.gaps.add("anchor_outside_reference")
    if "passes" not in plan:
        checks.gaps.add("passes_not_declared")
    else:
        require(plan["passes"] == list(PASSES) and all(type(n) is int for n in plan["passes"]),
                "invalid_pass_plan")
    if not plan.get("frozen_at"):
        checks.gaps.add("freeze_missing")
    else:
        measurement.instant(plan["frozen_at"])
    model = plan.get("annotator", {})
    if not all(named(x) for x in (plan.get("family"), model.get("family"))):
        checks.gaps.add("family_missing")
    elif plan["family"].strip().casefold() == model["family"].strip().casefold():
        checks.failures.add("same_family")
    if not named(plan.get("model")):
        checks.gaps.add("model_missing")
    elif named(model.get("model")) and plan["model"].casefold() == model["model"].casefold():
        checks.failures.add("same_model")
    if not plan.get("candidate") or not plan.get("requests"):
        checks.gaps.add("request_plan_missing")
    else:
        require(measurement.fingerprint(plan["candidate"])
                and set(plan["requests"]) == set(corpus)
                and all(map(measurement.fingerprint, plan["requests"].values())),
                "invalid_request_plan")


def validate_row(row, cut):
    route = row["route"]
    require(isinstance(route, dict) and positive_number(route.get("timeout_s"))
            and all(named(route.get(k)) for k in ("model", "provider", "prompt")),
            "invalid_route")
    require(positive_number(row["wall"], zero=True), "invalid_wall")
    require(row["outcome"] in OUTCOMES, "invalid_outcome")
    if row["outcome"] != "usable":
        require("answer" not in row, "unexpected_answer")
        return []
    require("answer" in row, "answer_not_kept")
    count = row["sentences"]
    require(type(count) is int and count >= 0 and (cut is None or count == len(cut)),
            "incompatible_cut")
    require(isinstance(row["answer"], list)
            and all(isinstance(item, list) and len(item) == 2 and type(item[0]) is int
                    and 1 <= item[0] <= count and item[1] in schema.CLAIM_TYPES
                    for item in row["answer"]), "invalid_answer")
    defects = row.get("defects", 0)
    require(type(defects) is int and defects >= 0, "invalid_defects")
    if "claims" in row:
        require(type(row["claims"]) is int and row["claims"] == len(row["answer"]),
                "claim_count")
    kinds = Counter(kind for _, kind in row["answer"])
    for kind, pair in row.get("usable", {}).items():
        require(kind in legacy.CHECKABLE and isinstance(pair, list) and len(pair) == 2
                and all(type(n) is int for n in pair) and 0 <= pair[1] <= pair[0] == kinds[kind],
                "invalid_referent_counts")
    return [legacy.Marked(frozenset({n}), kind) for n, kind in row["answer"]]


@dataclass
class Batch:
    rows: dict = field(default_factory=dict)
    technical: Checks = field(default_factory=Checks)
    integrity: Checks = field(default_factory=Checks)
    duplicates: int = 0
    outside: int = 0
    received: int = 0
    independent: int = 0


def planned_observation(row, plan, declared, integrity):
    obs = row["observation"]
    key = row["report"]
    expected = "simulation" if plan["scope"] == "simulation" else "live"
    if row.get("plan") != declared or row.get("planned_passes") != 3:
        integrity.gaps.add("plan_unconfirmed")
    if obs["source"] == "live" and row["outcome"] == "usable":
        effective = row.get("provider")
        requested = row["route"]["provider"].split("/")[0]
        if not named(effective) or not named(row.get("effective_model")):
            integrity.gaps.add("effective_route_unknown")
        elif (requested.casefold() != effective.casefold()
              or row["effective_model"] != row["route"]["model"]):
            integrity.failures.add("effective_route_mismatch")
    if obs["source"] != expected:
        integrity.gaps.add("source_unconfirmed")
    if plan.get("frozen_at") and measurement.instant(row["started"]) <= (
            measurement.instant(plan["frozen_at"])):
        integrity.failures.add("not_frozen_before_run")
    require(plan.get("model", row["route"]["model"]) == row["route"]["model"]
            and plan.get("candidate", obs["candidate"]) == obs["candidate"]
            and plan.get("requests", {}).get(key, obs["request"])
            == obs["request"], "wrong_candidate_or_request")


def inventory(path, texts, cuts, plan, technical):
    batches = {n: Batch() for n in PASSES}
    probes = 0
    declared = measurement.digest(plan) if plan else None
    requests = {}
    variant = None
    seen, replicas = set(), set()
    missing = sum(cut is None for cut in cuts.values())
    for batch in batches.values():
        if missing:
            batch.technical.errors.append(dict(reason="missing_capture", count=missing))
    for line, raw in enumerate(path.read_bytes().splitlines(), 1):
        batch = None
        try:
            row = parse(raw)
            number, key = row["pass"], row["report"]
            require(type(number) is int and number in (0, *PASSES), "invalid_pass")
            batch = batches.get(number)
            if batch:
                batch.received += 1
            require(identifier(key), "invalid_report")
            require((number == 0) == (key == "fixed-442"), "invalid_probe")
            if batch:
                if key not in cuts:
                    batch.outside += 1
                    batch.integrity.gaps.add("partial_selection")
                if (number, key) in seen:
                    batch.duplicates += 1
                    raise Invalid("duplicate_request")
                seen.add((number, key))
            require(key not in cuts or cuts[key] is not None, "unscorable_capture")
            answer = validate_row(row, cuts.get(key))
            if batch is None:
                require(row.get("chars") == 442 and row.get("sentences", 6) == 6,
                        "invalid_probe")
            require("v" not in row, "unknown_version")
            version = row.get("version")
            if "version" in row:
                require(type(version) is int and version == 1, "unknown_version")
                require(row["outcome"] != "usable" or "defects" in row, "missing_defects")
                text = texts.get(key)
                if batch is None:
                    from tests.test_extract import CAPTURED_REPORT
                    text = CAPTURED_REPORT
                measurement.validate(row, text)
                obs = row["observation"]
                require(obs["replica"] not in replicas, "repeated_replica")
                replicas.add(obs["replica"])
                require(requests.setdefault(key, obs["request"]) == obs["request"],
                        "mixed_requests")
                recorded = measurement.recorded(row)
                if batch:
                    if not recorded:
                        batch.integrity.gaps.add("attempts_unverified")
                    elif obs["source"] == "cache":
                        batch.integrity.gaps.add("cached_observation")
                    if plan:
                        planned_observation(row, plan, declared, batch.integrity)
            else:
                require("observation" not in row and "id" not in row, "missing_version")
                if batch:
                    batch.integrity.gaps.add("legacy_identity_and_positions")
            identity = measurement.digest([version, row["route"], row.get("context"),
                                           row.get("control"), row.get("variant"),
                                           row.get("series"),
                                           row.get("observation", {}).get("candidate")])
            if variant is None:
                variant = identity
            require(variant == identity, "mixed_variants")
            if batch is None:
                probes += 1
            elif key in cuts:
                if version and recorded and obs["source"] != "cache":
                    batch.independent += 1
                if "defects" not in row and row["outcome"] == "usable":
                    batch.integrity.gaps.add("defects_missing")
                batch.rows[key] = row, answer
        except INPUT_ERRORS as exc:
            target = batch.technical if batch else technical
            target.errors.append(dict(line=line, reason=str(exc) if isinstance(exc, Invalid)
                                      else "invalid_row"))
    if not seen:
        technical.errors.append(dict(reason="no_captured_pass"))
    return batches, probes


def figures(batch, reference):
    stats = Counter()
    types = {kind: Counter(reference=0, extracted=0, spurious=0)
             for kind in schema.CLAIM_TYPES}
    causes = Counter(dict.fromkeys((*OUTCOMES[1:], "late"), 0))
    for key, labels in reference.items():
        g = sum(x.type in legacy.CHECKABLE for x in labels)
        stats["G"] += g
        for claim in labels:
            types[claim.type]["reference"] += 1
        if key not in batch.rows:
            stats["missing_G"] += g
            continue
        row, answer = batch.rows[key]
        obs = row.get("observation")
        stats["legacy"] += obs is None
        if obs:
            stats["cached"] += obs["source"] == "cache"
        if row["outcome"] != "usable":
            causes[row["outcome"]] += 1
            continue
        timely = row["wall"] <= row["route"]["timeout_s"]
        causes["late"] += int(not timely)
        tally, missed = legacy.score(labels, answer)
        stats.update(U=g, T=g * timely, H=tally.found, Ht=tally.found * timely,
                     usable=1, on_time=int(timely), empty=int(not answer),
                     empty_late=int(not answer and not timely),
                     annotated_empty=int(not answer and bool(labels)),
                     defects=row.get("defects", 0), N=tally.extracted, misses=len(missed),
                     unmarked=tally.unmarked, retyped=tally.retyped,
                     missing_referents=int("usable" not in row))
        for kind, counts in types.items():
            subset = [x for x in answer if x.type == kind]
            part, _ = legacy.score([x for x in labels if x.type == kind], subset)
            counts.update(extracted=len(subset), spurious=part.unmarked + part.retyped)
            if kind in legacy.CHECKABLE:
                total, matched = row.get("usable", {}).get(kind, [0, 0])
                counts.update(U=part.checkable, H=part.found, T=part.checkable * timely,
                              Ht=part.found * timely, misses=part.checkable - part.found,
                              referents=total, matchable=matched)
    s = stats
    g, u, t, h, ht = (s[k] for k in ("G", "U", "T", "H", "Ht"))
    count, present = len(reference), len(batch.rows)
    require(0 <= t <= u <= g and 0 <= ht <= h <= u and ht <= t and h - ht <= u - t
            and g - ht == (g - u) + (u - t) + (t - ht) and s["misses"] == u - h
            and present == s["on_time"] + sum(causes.values()), "unreconciled")
    checkable = sum((types[k] for k in legacy.CHECKABLE), Counter())
    reports = dict(planned=count, received=batch.received, present=present,
                   missing=count - present, partial=bool(batch.outside),
                   duplicates=batch.duplicates, outside=batch.outside, usable=s["usable"],
                   on_time=s["on_time"], late=causes["late"], empty=s["empty"],
                   annotated_empty=s["annotated_empty"], empty_late=s["empty_late"],
                   no_answer=present - s["usable"], unknown_causes=dict(causes),
                   legacy=s["legacy"], independent=batch.independent, cached=s["cached"],
                   without_referent_counts=s["missing_referents"])
    metrics = dict(recall=ratio(h, u), effective=ratio(ht, g), weighted=ratio(t, g),
                   quality=ratio(ht, t), availability=ratio(s["on_time"], count),
                   answered=ratio(s["usable"], count),
                   unknown=ratio(sum(causes.values()), present),
                   spurious=ratio(s["unmarked"] + s["retyped"], s["N"]),
                   checkable_spurious=ratio(checkable["spurious"], checkable["extracted"]),
                   referents=ratio(checkable["matchable"], checkable["referents"]))
    walls = [r["wall"] for r, _ in batch.rows.values()
             if r.get("observation", {}).get("source") != "cache"]
    times = dict(count=len(walls), minimum=min(walls, default=None), maximum=max(walls, default=None),
                 reason=None if walls else "no_recorded_times")
    deadline = next((r["route"]["timeout_s"] for r, _ in batch.rows.values()), None)
    return dict(timeout_s=deadline, wall=times, G=g, U=u, T=t, H=h, Ht=ht, late_hits=h - ht,
                minimum=(9 * g + 9) // 10 if g else None,
                losses=dict(unavailable=g - u, missing=s["missing_G"], late=u - t,
                            missed=t - ht), misses=s["misses"], unmarked=s["unmarked"],
                retyped=s["retyped"], defects=s["defects"], by_type=types,
                reports=reports, metrics=metrics)


def assess(batch, data):
    historical, effective = Checks(), Checks()
    reports = data["reports"]
    if batch.technical.errors:
        for part in (batch.integrity, historical, effective):
            part.gaps.add("invalid_input")
    if reports["missing"]:
        gap = "missing_rows" if reports["present"] else "missing_pass"
        batch.integrity.gaps.add(gap)
        historical.gaps.add(gap)
        effective.gaps.add(gap)
    if not data["U"]:
        historical.gaps.add("undefined_recall")
    elif 10 * data["H"] < 9 * data["U"]:
        historical.failures.add("recall_below_90")
    spurious = data["metrics"]["spurious"]
    if not spurious["denominator"]:
        historical.gaps.add("undefined_spurious")
    elif 10 * spurious["numerator"] > spurious["denominator"]:
        historical.failures.add("spurious_above_10")
    if data["defects"]:
        historical.failures.add("invalid_spans")
    if not data["G"]:
        effective.gaps.add("undefined_effective")
    # Even perfect missing answers could not repair this shortfall.
    elif 10 * (data["Ht"] + data["losses"]["missing"]) < 9 * data["G"]:
        effective.failures.add("effective_below_90")
    return batch.technical, historical, effective, batch.integrity


def worst(passes):
    result = {}
    for key in ("recall", "spurious", "effective", "unknown", "availability",
                "weighted", "quality"):
        rates = {p["pass"]: p["metrics"][key] for p in passes}
        known = {n: Fraction(r["numerator"], r["denominator"]) for n, r in rates.items()
                 if r["denominator"] and (key != "effective" or
                                         not passes[n - 1]["reports"]["missing"])}
        pick = max if key in ("spurious", "unknown") else min
        number = pick(known, key=known.get) if known else None
        result[key] = {"pass": number, "rate": rates.get(number),
                       "inconclusive": sorted(set(rates) - set(known))}
    peak = max(passes, key=lambda p: p["defects"])
    result["defects"] = {"pass": peak["pass"], "count": peak["defects"]}
    return result


def candidate(path, texts, cuts, marked, plan, common, scope):
    technical = Checks()
    batches, probes = inventory(path, texts, cuts, plan, technical)
    passes = []
    combined = technical, Checks(), Checks(), Checks()
    for number, batch in batches.items():
        batch.integrity.combine(common)
        data = figures(batch, marked)
        one = recall_matching.diagnostic(marked, batch.rows, cuts)
        spurious = data["metrics"]["spurious"]
        surplus = spurious["denominator"] - one["matched"]
        one.update(T=data["T"], spurious=ratio(surplus, spurious["denominator"]),
                   delta=surplus - spurious["numerator"])
        require(0 <= one["Mt"] <= one["Bt"] <= min(one["T"], one["B"])
                and one["Mt"] <= data["Ht"] and one["M"] <= min(data["H"], one["B"])
                and one["delta"] >= 0, "invalid_matching")
        data["one_to_one"] = one
        parts = assess(batch, data)
        for total, part in zip(combined, parts):
            total.combine(part)
        passes.append({"pass": number, **data, **decision(*parts, scope)})
    return dict(passes=passes, probes=probes, worst=worst(passes), **decision(*combined, scope))


def invalid(reason):
    gap = Checks(gaps={"not_evaluated"})
    return decision(Checks(errors=[dict(reason=reason)]), gap, gap, gap, "historical")


def audit(args, out):
    result = {"version": 1, "time_unit": "seconds", "criterion": "phase-1/2026-12-14",
              "scope": None if args.plan else "historical",
              "candidates": []}
    try:
        require(not args.spans, "spans_are_private")
        plan = parse(args.plan.read_bytes()) if args.plan else {}
        if args.plan:
            require(plan.get("scope") in ("simulation", "future"), "invalid_scope")
            result["scope"] = plan["scope"]
            require(type(plan.get("version")) is int and plan["version"] == 1, "invalid_plan")
        common = Checks()
        texts, cuts, marked, result["agreement"] = reference(args, plan, common)
        for path in args.runs:
            try:
                entry = candidate(path, texts, cuts, marked, plan, common, result["scope"])
            except INPUT_ERRORS as exc:
                entry = invalid(str(exc) if isinstance(exc, Invalid) else "invalid_run")
            result["candidates"].append(entry)
        codes = {entry["code"] for entry in result["candidates"]}
        code = next(n for n in (2, 1, 3, 0) if n in codes)
    except INPUT_ERRORS as exc:
        result.update(invalid(str(exc) if isinstance(exc, Invalid) else "invalid_reference"))
        code = 2
    result.update(code=code, strict=args.strict,
                  effective_required=result["scope"] in ("simulation", "future"))
    print(json.dumps(result, sort_keys=True, allow_nan=False), file=out)
    return code if args.strict or code == 2 else 0
