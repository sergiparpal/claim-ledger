"""Offline evaluation on synthetic annotations. No saved corpus or network needed."""

import json
import math

from tests.test_measure_recall import MeasureTestCase, REPO, ROUTE, asked, capture

import measurement
import measure_recall

COMMAND = "command_run"
RIGHT = [(1, COMMAND)]
LATE = math.nextafter(12., math.inf)


class AuditTest(MeasureTestCase):
    def prepare(self, size=81, *, weights=None, kind=COMMAND):
        self.texts = {capture(self.project, n, f"I ran x{n}."): f"I ran x{n}."
                      for n in range(3, size + 3)}
        weights = weights or [1] * size
        labels = {key: [(text, kind)] * w
                  for (key, text), w in zip(self.texts.items(), weights)}
        self.write(self.corpus, "Marker v2", labels)
        self.write(self.anchor, "AB", dict(list(labels.items())[:3]))
        self.variant = {"route": ROUTE, "context": "plain", "deadline_s": 150,
                        "retryable": [503]}
        candidate = measurement.digest(self.variant)
        self.plan = dict(version=1, scope="simulation", passes=[1, 2, 3],
                         real=True, isolated=True, complete=True, unseen=True,
                         frozen_at="2026-10-25T00:00:00Z", model=ROUTE["model"], family="A",
                         annotator=dict(model="Marker", version="v2", family="B"),
                         corpus=measurement.file_digest(self.corpus),
                         anchor=measurement.file_digest(self.anchor),
                         guide=measurement.file_digest(REPO / "docs" / "ANNOTATING.md"),
                         candidate=candidate, requests={
                             k: measurement.request_id(candidate, t, measurement.digest(t))
                             for k, t in self.texts.items()})

    def rows(self, case=lambda n, i: {}):
        rows = []
        declared = measurement.digest(self.plan)
        for n in range(1, 4):
            for i, (key, text) in enumerate(self.texts.items()):
                options = case(n, i)
                if options is None:
                    continue
                row = asked(n, key, options.pop("answer", RIGHT), cut=1, **options)
                row["started"] = "2026-10-26T00:00:00Z"
                replica = measurement.digest([n, i])
                wire = measurement.digest(text)
                trace = dict(attempt=1, id=measurement.digest([replica, 1]), wire=wire,
                             budget_s=150, wall=row["wall"], result="error")
                if row["outcome"] == "usable":
                    trace.update(status=200, response=measurement.digest(row["answer"]),
                                 result="response")
                row.update(series=measurement.digest(1), planned_passes=3, plan=declared,
                           trace=[trace], attempts=1)
                measurement.bind(row, text, self.variant, wire, replica, "simulation")
                rows.append(row)
        return rows

    def evaluate(self, rows, expected, *, plan=True, strict=True):
        run, manifest = self.tmp / "rows", self.tmp / "plan"
        run.write_text(rows if isinstance(rows, str) else
                       "".join(json.dumps(r) + "\n" for r in rows))
        manifest.write_text(json.dumps(self.plan))
        flags = ["--strict" if strict else "--json"]
        if plan:
            flags.extend(["--plan", str(manifest)])
        code, result, err = self.tool("recall", *flags, str(run))
        self.assertEqual(err, "")
        for secret in ("Marker", "I ran", "private", str(self.project), next(iter(self.texts))):
            self.assertNotIn(secret, result)
        data = json.loads(result)
        entry = data["candidates"][0] if data["candidates"] else data
        self.assertEqual((code, data["code"]), (expected if strict else 0, expected),
                         (entry["technical"], entry["operational"], entry["historical"]))
        self.assertEqual(data["scope"], "simulation" if plan else "historical")
        return entry

    def test_six_historical_examples_and_empty_answers(self):
        self.prepare()
        for mode, expected in enumerate([81, 0, 1, 0, 0, 0, 0]):
            def case(n, i):
                if (mode == 1 and n > 1) or (mode == 2 and i) or mode == 4:
                    return dict(outcome="over_deadline", wall=20)
                if mode == 3:
                    return dict(wall=20)
                if mode in (5, 6):
                    return dict(answer=[(1, "judgment")] if mode == 5 else [])
                return {}
            with self.subTest(mode=mode):
                rows = self.rows(case)
                entry = self.evaluate(rows, int(mode != 0))
                code, text, err = self.tool("recall", str(self.tmp / "rows"))
                self.assertEqual((code, err), (0, ""))
                self.assertEqual("  clears the phase-1 threshold" in text.splitlines(), mode < 4)
                self.assertEqual(entry["technical"]["status"], "pass")
                self.assertEqual(entry["historical"]["status"],
                                 ("pass", "inconclusive", "pass", "pass", "inconclusive",
                                  "fail", "fail")[mode])
                self.assertEqual(entry["operational"]["status"], "fail" if mode else "pass")
                rate = entry["worst"]["effective"]["rate"]
                self.assertEqual((rate["numerator"], rate["denominator"]), (expected, 81))
                if mode:
                    self.assertIn("effective_below_90", entry["operational"]["failures"])
                if mode in (1, 3, 4):
                    self.assertIsNone(entry["passes"][1]["metrics"]["quality"]["value"])
                if mode in (4, 6):
                    self.assertIsNone(entry["passes"][1]["metrics"]["spurious"]["value"])

    def test_partial_availability_and_the_worst_pass(self):
        self.prepare(100)
        for option, usable in ((dict(outcome="failed"), 90), (dict(wall=LATE), 100)):
            entry = self.evaluate(self.rows(lambda n, i: option.copy() if i >= 90 else {}), 0)
            p = entry["passes"][0]
            self.assertEqual((p["H"], p["U"], p["Ht"], p["G"]), (usable, usable, 90, 100))
        entry = self.evaluate(self.rows(lambda n, i: dict(wall=LATE)
                                        if n == 3 and i >= 89 else {}), 1)
        self.assertEqual(entry["worst"]["effective"]["pass"], 3)
        self.assertEqual(entry["historical"]["status"], "pass")
        self.prepare(100, weights=[21] + [1] * 99)
        p = self.evaluate(self.rows(lambda n, i: {} if i else dict(wall=LATE)), 1)["passes"][0]
        self.assertEqual(p["metrics"]["availability"]["value"], .99)
        self.assertEqual((p["Ht"], p["G"]), (99, 120))

    def test_integer_thresholds_and_distinct_worst_passes(self):
        for hits, total, expected in ((917, 1019, 1), (918, 1019, 0), (669, 744, 1)):
            self.prepare(50, weights=[hits - 48, total - hits] + [1] * 48)
            for late in (True, False):
                entry = self.evaluate(self.rows(lambda n, i: {} if i != 1 else
                                                dict(wall=LATE) if late else dict(answer=[])),
                                      expected)
                p = entry["passes"][0]
                self.assertEqual((p["Ht"], p["G"], p["minimum"]),
                                 (hits, total, 918 if total == 1019 else 670))
                self.assertEqual(p["historical"]["status"],
                                 "pass" if late or not expected else "fail")
        self.prepare(50)
        for extras in (10, 11):
            rows = self.rows(lambda n, i: dict(answer=RIGHT * (51 - extras)
                                               + [(1, "intent")] * extras) if not i else {})
            p = self.evaluate(rows, int(extras > 10))["passes"][0]
            self.assertEqual(p["metrics"]["spurious"]["denominator"], 100)
            self.assertEqual(p["metrics"]["checkable_spurious"]["value"], 0)
        rows = self.rows(lambda n, i: dict(defects=1) if n == 1 and not i else
                         dict(answer=[]) if n == 2 and i < 10 else
                         dict(answer=RIGHT + [(1, "judgment")]) if n == 3 else {})
        entry = self.evaluate(rows, 1)
        self.assertEqual([entry["worst"][k]["pass"] for k in ("defects", "recall", "spurious")],
                         [1, 2, 3])
        self.assertEqual(len(entry["historical"]["failures"]), 3)

    def test_missing_evidence_and_concurrent_failures(self):
        self.prepare(100)
        self.evaluate(self.rows()[:-1], 3)
        self.evaluate(self.rows()[:200], 3)
        p = self.evaluate(self.rows(lambda n, i: None if n == 2 else
                                    dict(wall=LATE) if n == 3 and i >= 89 else {}), 1)
        self.assertIn("missing_pass", p["operational"]["gaps"])
        self.assertIn("effective_below_90", p["operational"]["failures"])
        self.prepare(50, kind="intent")
        entry = self.evaluate(self.rows(lambda n, i: dict(answer=[(1, "intent")])), 3)
        self.assertIsNone(entry["passes"][0]["metrics"]["effective"]["value"])

    def test_a12_and_no_retroactive_approval(self):
        self.prepare(49)
        self.evaluate(self.rows(), 1)
        self.prepare(50)
        rows = self.rows()
        self.evaluate(rows, 0)
        self.evaluate(rows, 3, plan=False)
        for key, value in (("family", "b"), ("complete", False), ("unseen", False),
                           ("isolated", False), ("real", False), ("frozen_at", "2026-10-27T00:00Z")):
            saved = self.plan[key]
            self.plan[key] = value
            self.evaluate(rows, 1)
            self.plan[key] = saved
        del self.plan["annotator"]["version"]
        self.evaluate(rows, 3)
        self.anchor.unlink()
        self.assertIn("no_matching_anchor", self.evaluate(rows, 3)["operational"]["gaps"])
        self.corpus.write_text(self.corpus.read_text().replace('"Marker v2"', '""'))
        self.plan["corpus"] = measurement.file_digest(self.corpus)
        self.assertIn("annotator_identity_missing",
                      self.evaluate(rows, 3)["operational"]["gaps"])

    def test_malformed_rows_and_duplicates_are_safe_technical_failures(self):
        self.prepare(50)
        rows = self.rows()
        bare = asked(1, next(iter(self.texts)), RIGHT, cut=1)
        for change in ({"pass": True}, {"pass": 0}, {"pass": 4}, {"report": "../private"},
                       {"version": 2}, {"wall": -1}, {"wall": math.inf}, {"wall": math.nan},
                       {"wall": False}, {"sentences": 2}, {"answer": None}, {"answer": []},
                       {"answer": [[True, COMMAND]]}, {"answer": [[2, COMMAND]]},
                       {"answer": [[0, COMMAND]]}, {"route": dict(ROUTE, timeout_s=True)},
                       {"route": dict(ROUTE, model="private")}, {"context": "private"}):
            self.evaluate([{**bare, **change}, bare | {"pass": 2}], 2, plan=False)
        del bare["answer"]
        self.evaluate([bare], 2)
        self.evaluate('{"private":', 2)
        self.evaluate([{'pass': 0, 'report': 'fixed-442'}], 2)
        bad = self.evaluate(rows + rows[:1], 2)
        self.assertEqual(bad["passes"][0]["reports"]["duplicates"], 1)
        self.assertEqual(bad["technical"]["errors"][0]["line"], 151)
        outside = asked(2, "outside", RIGHT, cut=1)
        self.assertEqual(self.evaluate(rows + [outside], 2)["passes"][1]["reports"]["outside"], 1)
        self.evaluate(rows + [outside, outside], 2)

    def test_exact_deadlines_empty_answers_and_legacy_gaps(self):
        self.prepare(50)
        for limit in (12, 20):
            rows = [asked(1, key, [], cut=1, wall=limit if i == 0 else
                          math.nextafter(float(limit), math.inf)) for i, key in enumerate(self.texts)]
            for r in rows:
                r["route"] = dict(ROUTE, timeout_s=limit)
            p = self.evaluate(rows, 1, plan=False, strict=False)["passes"][0]
            self.assertEqual((p["T"], p["U"], p["Ht"]), (1, 50, 0))
            self.assertEqual((p["reports"]["empty"], p["reports"]["empty_late"]), (50, 49))
            self.assertIn("legacy_identity_and_positions", p["operational"]["gaps"])

    def test_capacity_one_does_not_replace_the_historical_rule(self):
        self.prepare(50, weights=[2] * 50)
        p = self.evaluate(self.rows(), 0)["passes"][0]
        self.assertEqual((p["H"], p["one_to_one"]["M"]), (100, 50))
        self.prepare(50)
        p = self.evaluate(self.rows(lambda n, i: dict(answer=RIGHT * 5)), 0)["passes"][0]
        self.assertEqual(p["one_to_one"]["delta"], 200)
        self.assertEqual(p["one_to_one"]["spurious"]["value"], .8)

    def test_from_simulated_route_cli_through_legacy_and_strict_scoring(self):
        import contextlib
        import io
        from unittest.mock import patch

        import measure_route
        from ledger import config, extract
        from tests import doubles

        self.prepare(50)
        path = REPO / config.CONFIG_FILENAME
        settings = config.load(path).extractor
        self.plan = measurement.plan(
            self.texts, settings, extract.load_prompt(), 150., self.corpus, self.anchor,
            scope="simulation", frozen_at="2026-10-25T00:00:00Z", family="A",
            annotator=self.plan["annotator"], real=True, isolated=True, complete=True, unseen=True)
        manifest, saved = self.tmp / "plan", self.tmp / "saved"
        manifest.write_text(json.dumps(self.plan))

        def respond(request, timeout):
            return 200, doubles.answer((1, COMMAND, ["x"])).body, {}

        args = ["measure_route.py", "run", "--passes", "3", "--root", str(self.project),
                "--corpus", str(self.corpus), "--plan", str(manifest), "--config", str(path),
                str(saved)]
        with (contextlib.redirect_stdout(io.StringIO()), patch.object(measure_route, "PAUSE_S", 0),
              patch.object(measure_route, "_now", return_value="2026-10-26T00:00:00Z")):
            self.assertEqual(measure_route.main(args, post=respond), 0)
        code, text, err = self.tool("recall", str(saved))
        self.assertEqual((code, err), (0, ""))
        self.assertIn("  clears the phase-1 threshold", text.splitlines())
        rows = list(map(json.loads, saved.read_text().splitlines()))
        entry = self.evaluate(rows, 0)
        self.assertEqual(entry["probes"], 16)
        self.assertEqual(entry["passes"][1]["reports"]["independent"], 50)
        self.assertEqual(entry, self.evaluate(rows, 0))
        _, grouped = measure_recall._passes(saved)
        self.assertEqual(len(grouped[3]), 50)
        self.plan["scope"] = "future"
        manifest.write_text(json.dumps(self.plan))
        code, text, err = self.tool("recall", "--strict", "--plan", str(manifest), str(saved))
        self.assertEqual((code, err), (3, ""))
        self.assertIn("source_unconfirmed", text)

    def test_cached_and_copied_observations_cannot_complete_a_series(self):
        self.prepare(50)
        rows = self.rows()
        for row in rows:
            row["observation"]["source"] = "cache"
            del row["id"]
            row["id"] = measurement.digest(row)
        entry = self.evaluate(rows, 3)
        self.assertEqual(entry["passes"][1]["reports"]["independent"], 0)
        rows = self.rows()
        self.evaluate(rows[:100] + [dict(row, **{"pass": 3}) for row in rows[:50]], 2)
        for key in ("series", "wall", "started", "answer", "report"):
            bad = dict(rows[0], **{key: "private"})
            self.evaluate([bad, *rows[1:]], 2)
        for key in ("request", "candidate", "text", "cut", "replica", "wire"):
            bad = dict(rows[0], observation=dict(rows[0]["observation"], **{key: "0" * 64}))
            self.evaluate([bad, *rows[1:]], 2)
        self.plan["requests"][rows[0]["report"]] = "0" * 64
        self.evaluate(rows, 2)

    def test_missing_capture_keeps_frozen_counts_but_invalidates_scoring(self):
        from ledger import evidence, turn
        self.prepare(50)
        key = next(iter(self.texts))
        path = self.project / evidence.STATE_DIR / turn.REPORTS / (key + ".md")
        path.rename(self.tmp / "unavailable")
        entry = self.evaluate(self.rows(), 2)
        p = entry["passes"][1]
        self.assertEqual((p["G"], p["H"], p["T"]), (50, 49, 49))
        self.assertIn("capture_unavailable", p["operational"]["gaps"])

    def test_incomplete_plan_or_provenance_never_certifies(self):
        self.prepare(50)
        for key in ("family", "frozen_at", "passes", "real", "isolated", "complete", "unseen"):
            value = self.plan.pop(key)
            self.evaluate(self.rows(), 3)
            self.plan[key] = value
        self.plan["version"] = 2
        self.evaluate(self.rows(), 2)
        self.plan["version"] = 1
        self.plan["passes"] = [True, 2, 3]
        self.evaluate(self.rows(), 2)
        self.plan["passes"] = [1, 2, 3]
        self.anchor.write_text(self.anchor.read_text().replace('"AB"', '"unknown"'))
        self.plan["anchor"] = measurement.file_digest(self.anchor)
        self.assertIn("anchor_identity_missing", self.evaluate(self.rows(), 3)["operational"]["gaps"])
        self.anchor.write_text(self.anchor.read_text().replace('"unknown"', '"a name"'))
        self.plan["anchor"] = measurement.file_digest(self.anchor)
        self.assertIn("initials_unconfirmed", self.evaluate(self.rows(), 3)["operational"]["gaps"])
        self.prepare(50)
        self.corpus.write_text(self.corpus.read_text().replace('"2026-10-24"', 'null', 1))
        self.plan["corpus"] = measurement.file_digest(self.corpus)
        self.assertIn("annotator_date_missing", self.evaluate(self.rows(), 3)["operational"]["gaps"])

    def test_partial_selection_validates_even_rows_outside_the_reference(self):
        self.prepare(50)
        raw = [asked(n, key, RIGHT, cut=1) for n in (1, 2, 3) for key in self.texts]
        outside = asked(1, "other-1", RIGHT, cut=1)
        p = self.evaluate(raw + [outside], 3, plan=False)["passes"][0]
        self.assertTrue(p["reports"]["partial"])
        self.assertEqual((p["reports"]["outside"], p["reports"]["present"]), (1, 50))
        self.evaluate(raw + [dict(outside, answer=None)], 2, plan=False)
        self.evaluate(raw + [dict(outside, report="fixed-442")], 2, plan=False)
        self.evaluate(raw + [dict(outside, **{"pass": 0})], 2, plan=False)
        self.evaluate(raw + [dict(outside, **{"pass": 0, "report": "fixed-442"})],
                      2, plan=False)

    def test_causes_and_referents_have_separate_denominators(self):
        self.prepare(50)
        causes = ["over_deadline", "unusable", "failed"]
        rows = self.rows(lambda n, i: dict(outcome=causes[i]) if i < 3 else
                         dict(usable={COMMAND: [1, 0]}, wall=LATE if i == 3 else 12.))
        p = self.evaluate(rows, 0)["passes"][0]
        self.assertEqual((p["G"], p["H"], p["Ht"]), (50, 47, 46))
        self.assertEqual(p["metrics"]["referents"]["denominator"], 47)
        self.assertEqual(p["metrics"]["referents"]["value"], 0)
        self.assertEqual(p["reports"]["unknown_causes"], dict.fromkeys(causes + ["late"], 1))
        self.assertEqual(p["metrics"]["unknown"]["value"], 4 / 50)
        self.assertEqual((p["losses"]["unavailable"], p["late_hits"]), (3, 1))
