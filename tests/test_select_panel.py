"""A synthetic freeze, independent contrasts and a round trip through F4."""

import contextlib
import io
import json
import random
import stat
from unittest.mock import patch

from tests import doubles
from tests.test_measure_recall import MeasureTestCase, REPO, asked, at, capture

import measure_route as route
import select_panel as panel

COMMAND, FILE, CHECK = "command_run", "file_changed", "suite_passed"


def write_rows(path, rows):
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


class PanelTest(MeasureTestCase):
    def setUp(self):
        super().setUp()
        self.labels = {capture(self.project, n, "Ran it."): [("Ran it.", COMMAND)]
                       for n in range(3, 53)}
        self.write(self.corpus, "Marker v2", self.labels)
        self.write(self.anchor, "AB", dict(sorted(self.labels.items())[:2]))
        self.rows = []
        for n, key in route.plan(list(self.labels), passes=3):
            row = asked(n, key, [(1, COMMAND)], cut=1 if n else 6)
            row.update(chars=7 if n else 442, attempts=1)
            self.rows.append(row)
        self.nov = self.tmp / "nov"
        write_rows(self.nov, self.rows)
        self.args = ["--root", str(self.project), "--corpus", str(self.corpus),
                     "--november", str(self.nov)]
        self.selection, self.manifest = self.tmp / "panel", self.tmp / "design"

    def cli(self, *args, error=None, command="select"):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = panel.main([command, *self.args, *map(str, args)])
        for marker in (str(self.tmp), "Ran it.", "Marker", next(iter(self.labels))):
            self.assertNotIn(marker, out.getvalue() + err.getvalue())
        if error:
            self.assertEqual((code, out.getvalue(), err.getvalue().strip()), (2, "", error))
        else:
            self.assertEqual((code, err.getvalue()), (0, ""))
            return json.loads(out.getvalue())

    def test_ties_at_both_boundaries_do_not_use_secondary_scores(self):
        variation = dict.fromkeys(reversed(range(21)), 10)
        variation[12] = variation[13] = variation[14] = variation[15] = 0
        deficit = dict.fromkeys(variation, 5)
        deficit[16] = 6
        self.assertEqual(panel.mixed(variation, deficit), [*range(12), 16, 12, 13, 14])

    def test_signature_is_a_set_but_occurrences_are_not(self):
        def batch(types):
            return {"x": ({"answer": [[1, t] for t in types]}, [at(1, t) for t in types])}

        runs = [batch([COMMAND] * 4), batch([FILE] * 2), batch(["intent"])]
        labels = {"x": [at(1, t) for t in [COMMAND, FILE, FILE, FILE, CHECK, "judgment"]]}
        v, d = panel.scores(labels, runs, [(0, 1), (0, 2), (1, 2)])
        self.assertEqual((v["x"], d["x"]), (4, 2))
        v, d = panel.scores(labels, [batch([])] * 3, [(0, 1), (0, 2), (1, 2)])
        self.assertEqual((v["x"], d["x"]), (0, 5))

    def test_default_no_files_and_permutations_preserve_selection(self):
        before = set(self.tmp.iterdir())
        first = self.cli()
        self.assertEqual(set(self.tmp.iterdir()), before)
        for row in self.rows:
            row["answer"] += [[1, "intent"], [1, COMMAND]]
            row["claims"] = 3
        self.write(self.corpus, "Marker v2", {k: v * 2 for k, v in self.labels.items()})
        write_rows(self.nov, self.rows)
        original = self.cli("--panel", self.selection)
        rng = random.Random(12)
        rng.shuffle(self.rows)
        for row in self.rows:
            rng.shuffle(row["answer"])
        write_rows(self.nov, self.rows)
        self.write(self.corpus, "Marker v2", {k: v * 2 for k, v in reversed(self.labels.items())})
        other = self.tmp / "other"
        permuted = self.cli("--panel", other)
        self.assertEqual(self.selection.read_bytes(), other.read_bytes())
        for data in (original, permuted):
            self.assertEqual(first["manifest"]["panel_sha256"], data["manifest"]["panel_sha256"])
            self.assertEqual(data["november"]["full"]["deficit"], 0)
        self.assertNotEqual(original["manifest"]["inputs"], permuted["manifest"]["inputs"])

    def test_rotation_and_audit_are_distinct_reproducible_draws(self):
        expanded = self.tmp / "expanded"
        m = self.cli("--expanded", expanded, "--panel", self.selection)["manifest"]
        self.assertEqual(m, self.cli()["manifest"])
        self.assertEqual(m["scope"], "partial_exploration")
        self.assertEqual(len(route.reports_of(expanded) - route.reports_of(self.selection)), 4)
        self.assertTrue(expanded.read_bytes().startswith(self.selection.read_bytes()))
        second = self.cli("--cycle", 1)["manifest"]
        self.assertNotEqual(m["expanded_sha256"], second["expanded_sha256"])
        self.assertEqual(m["panel_sha256"], second["panel_sha256"])
        for n, count in [(0, 0), (1, 1), (5, 1), (6, 2), (20, 4)]:
            picked = panel.audit_discards(range(n), m["design"])
            self.assertEqual(len(set(picked)), count)
            self.assertEqual(picked, panel.audit_discards(list(reversed(range(n))), m["design"]))
        self.cli("--rotate", 35, error="invalid_sample")
        self.cli("--audit-percent", 101, error="invalid_design")

    def test_private_atomic_files_and_no_replacement(self):
        self.cli("--panel", self.selection, "--manifest", self.manifest)
        for path in (self.selection, self.manifest):
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        expected = b"".join((json.dumps({"pass": 1, "report": key}) + "\n").encode()
                            for key in sorted(self.labels)[:16])
        self.assertEqual(self.selection.read_bytes(), expected)
        self.cli("--panel", self.selection, error="output_exists")
        with self.assertRaises(FileExistsError):
            panel.publish(self.selection, b"overwrite")
        self.assertEqual(self.selection.read_bytes(), expected)
        before = set(self.tmp.iterdir())
        with patch("select_panel.os.fsync", side_effect=OSError("private")):
            self.cli("--panel", self.tmp / "failed", error="invalid_input_or_output")
        self.assertEqual(set(self.tmp.iterdir()), before)

    def test_validate_before_filtering(self):
        i = next(i for i, row in enumerate(self.rows) if row["pass"])
        for changes, error in [
                ({"pass": False}, "invalid_pass"), ({"version": 22}, "unknown_version"),
                ({"v": 1}, "unknown_version"), ({"sentences": 2}, "incompatible_cut"),
                ({"answer": [[True, FILE]]}, "invalid_answer"),
                ({"answer": [[2, FILE]]}, "invalid_answer"),
                ({"answer": [[1, "mistype"]]}, "invalid_answer"),
                ({"context": "different"}, "mixed_variants"),
                ({"route": dict(self.rows[i]["route"], model="other")}, "mixed_variants"),
                ({"wall": -1}, "invalid_wall"), ({"usage": {"cost": -1}}, "invalid_cost")]:
            with self.subTest(error=error):
                rows = self.rows.copy()
                rows[i] = dict(rows[i], **changes)
                write_rows(self.nov, rows)
                self.cli(error=error)
        for row, error in [(dict(self.rows[0], report="ordinary"), "invalid_probe"),
                           (dict(self.rows[0], chars=4), "invalid_probe"),
                           (self.rows[0], "wrong_probe_count"),
                           (self.rows[i], "duplicate_request"),
                           (dict(self.rows[i], report="extra"), "extra_request"),
                           (dict(self.rows[i], report="extra", version=3), "unknown_version")]:
            write_rows(self.nov, self.rows + [row])
            self.cli(error=error)
        self.nov.write_text('{"private":')
        self.cli(error="invalid_row")

    def test_no_trimming_short_or_inconsistent_corpus(self):
        self.write(self.corpus, "Marker v2", dict(list(self.labels.items())[:15]))
        self.cli(error="insufficient_corpus")
        self.labels[next(iter(self.labels))] = [("Text outside the capture", COMMAND)]
        self.write(self.corpus, "Marker v2", self.labels)
        self.cli(error="invalid_input_or_output")

    def test_absence_failure_and_usable_empty_are_distinct(self):
        row = self.rows.pop(1)
        write_rows(self.nov, self.rows)
        self.cli(error="missing_request")
        del row["answer"]
        write_rows(self.nov, self.rows + [row])
        self.cli(error="answer_not_kept")
        write_rows(self.nov, self.rows + [dict(row, outcome="failed")])
        self.cli(error="unusable_response")
        write_rows(self.nov, self.rows + [dict(row, claims=0, answer=[], wall=99)])
        self.assertEqual(self.cli()["november"]["full"]["changes"], 2)

    def test_frozen_before_contrast_and_reused_control(self):
        control, context = self.tmp / "control", self.tmp / "context"
        before = self.cli("--manifest", self.manifest)
        rows = [r for r in self.rows if r["pass"]]
        write_rows(control, [dict(r, usage={"cost": 0.00001}) for r in rows if r["pass"] == 1])
        write_rows(context, [dict(r, answer=[[1, CHECK]], wall=100) for r in rows])
        self.assertEqual(before, self.cli())
        args = ["--manifest", self.manifest, "--control", control, "--context", context]
        dec = self.cli(*args, command="contrast")["december"]
        sample = dec["samples"]["panel"]
        self.assertEqual((sample["changes"], sample["deficit"]), (96, 0))
        self.assertEqual((sample["missing_costs"], sample["known_usd"]), (48, 0.0002))
        self.assertEqual(dec["historical"]["panel"]["passes"][3]["lost"], 16)
        self.manifest.write_text("{}")
        self.cli(*args, command="contrast", error="invalid_input_or_output")
        self.manifest.write_text(json.dumps(dict(before["manifest"], version=2)))
        self.cli(*args, command="contrast", error="changed_manifest")

    def test_lost_hits_are_occurrences_even_at_equal_totals(self):
        a, b = at(1, COMMAND), at(2, FILE)
        runs = [{"k": ({}, [claim])} for claim in (a, b)]
        passes = panel.historical(["k"], {"k": [a, a, b, b]}, runs)["passes"]
        self.assertEqual([p["hits"] for p in passes], [2, 2])
        self.assertEqual(passes[1]["lost"], 2)

    def test_partial_sign_reverses_when_complement_is_included(self):
        labels = {key: [at(1, COMMAND)] for key in range(3)}
        runs = [{key: ({}, labels[key] if key in found else []) for key in labels}
                for found in ({0}, {1, 2})]
        for keys, expected in [([0], -1), ([1, 2], 2), (range(3), 1)]:
            control, context = panel.historical(keys, labels, runs)["passes"]
            self.assertEqual(context["hits"] - control["hits"], expected)

    def test_same_reports_through_transport_and_strict_decision(self):
        self.cli("--panel", self.selection)
        ids = route.reports_of(self.selection)
        saved = self.tmp / "observations"
        calls = []

        def post(request, timeout):
            calls.append(1)
            return 200, doubles.answer((1, COMMAND, ["x"])).body, {}

        args = ["measure_route.py", "run", "--passes", "3", "--root", str(self.project),
                "--corpus", str(self.corpus), "--same-reports", str(self.selection),
                "--config", str(REPO / "claim-ledger.toml"), str(saved)]
        with contextlib.redirect_stdout(io.StringIO()), patch.object(route, "PAUSE_S", 0):
            self.assertEqual(route.main(args, post=post), 0)
        rows = list(map(json.loads, saved.read_bytes().splitlines()))
        self.assertEqual(len(calls), 54)
        self.assertEqual([(r["pass"], r["report"]) for r in rows], route.plan(list(ids), passes=3))
        self.assertTrue(all(r["answer"] == [[1, COMMAND]] for r in rows))
        self.assertEqual(route.reports_of(saved), ids)
        subset = self.tmp / "subset"
        self.write(subset, "Marker v2", {k: self.labels[k] for k in ids})
        corpus = panel.Corpus.load(self.project, subset)
        self.assertEqual(len(panel.load_run(saved, corpus, 3, probes=6)), 3)
        changed = self.tmp / "changed"
        write_rows(changed, rows[:-1] + [dict(rows[-1], answer=[])])
        with self.assertRaises(panel.audit.Invalid):
            panel.load_run(changed, corpus, 3, probes=6)
        for size, total in [(16, 54), (20, 67), (81, 269)]:
            self.assertEqual(len(route.plan(list(range(size)), passes=3)), total)

        def evaluate(expected):
            code, out, err = self.tool("recall", "--strict", str(saved))
            self.assertEqual((code, err), (expected, ""))
            return json.loads(out)["candidates"][0]

        full = evaluate(3)
        self.assertEqual(full["probes"], 6)
        self.assertEqual(full["technical"]["status"], "pass")
        self.assertIn("missing_rows", full["operational"]["integrity"]["gaps"])
        self.assertFalse(full["operational"]["effective"]["failures"])
        for p in full["passes"]:
            self.assertEqual((p["G"], p["U"], p["H"], p["reports"]["missing"]), (50, 16, 16, 34))
        self.write(self.corpus, "Marker v2", {k: self.labels[k] for k in ids})
        reduced = evaluate(1)
        self.assertIn("fewer_than_50_reports", reduced["operational"]["failures"])
        self.assertNotIn("missing_rows", reduced["operational"]["gaps"])
        self.assertEqual(reduced["historical"]["status"], "pass")
        write_rows(saved, rows + [rows[1]])
        self.assertEqual(evaluate(2)["technical"]["errors"][0]["reason"], "duplicate_request")
