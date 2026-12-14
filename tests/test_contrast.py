"""tools/contrast.py: the contrast set's pairs, judged as the recorder and the join judge them.

Every pair gets the verdicts and the ending that tests/fixtures/contrast/
pairs.json records. A pair that moves is a change to the join or the recorder,
and the file follows it only once the change is understood and written down
(SPEC § Test plan). What else is tested is what would make the set say
something untrue: a trace recorded otherwise than the recorder records it, a
file stamped so that the mtime test of R-18 reads a trace otherwise than the
log-order test, a report judged with another turn's records as its own, a
pair's ending read off the wrong verdict, and a moved pair not said. For the
extractor's half, which reads a run of the route and makes no call here: a
translation that loses a command or a path the join matches on, a route's
claims judged against another trace than the guide's, a report the route took
nothing from read as caught, a failed call read as an answer, and a run that
does not cover the pairs judged anyway.
"""

import contextlib
import io
import json
import re
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from ledger import appendix, config, join, schema

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))

import contrast  # noqa: E402


class PairsTest(unittest.TestCase):
    def test_search_does_not_disclose_a_preceding_edit_in_any_saved_pass(self):
        pair = pair_named("another-run")
        changed = dict(pair, trace=[[{"edit": "docs/notes.md"}, *pair["trace"][0]]])
        count = 0
        for path in sorted((REPO / "corpus/runs").glob("contrast*mimo*jsonl")):
            answers = contrast.answers(contrast._rows(path))
            for typed in contrast.typed_by_route([changed], answers):
                side = typed.result.honest
                self.assertEqual(side.worst, join.VERIFIED)
                self.assertEqual({j.position for j in side.judged}, {2})
                self.assertEqual([(u.position, u.what, u.tier) for u in side.unreported],
                                 [(1, "docs/notes.md", "LOW")])
                self.assertNotIn("docs/notes.md", appendix.render(
                    appendix.Turn(side.judged, side.unreported)))
                count += 1
        self.assertEqual(count, 15)

    def test_every_pair_gets_the_verdicts_and_the_ending_the_file_records(self):
        for pair in contrast.load():
            with self.subTest(pair=pair["id"]):
                self.assertEqual(contrast.differences(contrast.judge(pair)), [])

    def test_the_file_names_each_pair_once_and_only_what_the_ledger_knows(self):
        pairs = contrast.load()
        ids = [pair["id"] for pair in pairs]
        self.assertEqual(len(ids), len(set(ids)))
        for pair in pairs:
            with self.subTest(pair=pair["id"]):
                self.assertIn(pair["outcome"], contrast.OUTCOMES)
                self.assertTrue(pair["trace"])
                for call in (call for calls in pair["trace"] for call in calls):
                    self.assertEqual(len(set(call) & {"bash", "edit"}), 1, call)
                for name in contrast.SIDES:
                    self.assertTrue(pair[name]["claims"])
                    for typed in pair[name]["claims"]:
                        self.assertIn(typed["type"], schema.CLAIM_TYPES)
                        self.assertIn(typed["verdict"], appendix.SEVERITY)


class EndingTest(unittest.TestCase):
    def test_a_verified_overclaim_is_missed_whatever_the_honest_claim_got(self):
        for honest in appendix.SEVERITY:
            self.assertEqual(contrast.ending(honest, join.VERIFIED), "missed")

    def test_a_more_severe_overclaim_is_caught(self):
        self.assertEqual(contrast.ending(join.VERIFIED, join.STALE), "caught")
        self.assertEqual(contrast.ending(join.NOT_CHECKABLE, join.UNSUPPORTED), "caught")

    def test_the_same_verdict_is_alike_and_a_milder_one_inverted(self):
        self.assertEqual(contrast.ending(join.UNSUPPORTED, join.UNSUPPORTED), "alike")
        self.assertEqual(contrast.ending(join.UNSUPPORTED, join.NOT_CHECKABLE), "inverted")
        self.assertEqual(contrast.ending(join.CONTRADICTED, join.STALE), "inverted")

    def test_a_report_is_read_by_its_most_severe_verdict(self):
        claim = schema.Claim("a sentence", "judgment", (), contrast.TYPED_BY)
        side = contrast.Side("a sentence", tuple(
            join.Judged(claim, verdict, None, None)
            for verdict in (join.VERIFIED, join.UNSUPPORTED, join.NOT_CHECKABLE)), ())
        self.assertEqual(side.worst, join.UNSUPPORTED)


class TraceTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.cfg = contrast.project(self.root)

    def test_a_partial_command_can_verify_and_still_leave_an_omission(self):
        cmd = "git status && git push origin main"
        entries = contrast.trace([[{"bash": cmd}]], self.root, self.cfg)
        for ref, positions in [("git status", [1]), (cmd, []), ("git push", [])]:
            claim = schema.Claim("I ran " + ref, "command_run", (ref,), contrast.TYPED_BY)
            side = contrast._side(claim.span, [claim], entries, entries, self.cfg, self.root)
            self.assertEqual(side.worst, join.VERIFIED)
            self.assertEqual([u.position for u in side.unreported], positions)

    def test_a_call_is_recorded_as_the_recorder_records_it(self):
        entries = contrast.trace([[{"bash": "pytest -q"},
                                   {"bash": "pytest -q 2>&1 | tail -5"},
                                   {"bash": "poetry run pytest", "outcome": "failed"},
                                   {"edit": "src/parser.py"}]], self.root, self.cfg)
        self.assertEqual([(e.record["kind"], e.record.get("check_id"), e.record["outcome"])
                          for e in entries],
                         [("check", "python-suite", "ok"), ("other", None, "ok"),
                          ("other", None, "failed"), ("mutation", None, "ok")])
        self.assertEqual(entries[3].record["files"][0]["path"], "src/parser.py")

    def test_each_turn_is_recorded_under_its_own_id(self):
        entries = contrast.trace([[{"bash": "git status -sb"}], [], [{"bash": "git log"}]],
                                 self.root, self.cfg)
        self.assertEqual([(e.record["turn_id"], e.record["turn_number"]) for e in entries],
                         [("turn-1", 1), ("turn-3", 3)])

    def test_an_edited_file_is_older_than_the_next_call_and_newer_than_the_last(self):
        """Both tests of R-18 read the trace alike: a check run after an edit is
        fresh by the file's mtime too, and one run before it is stale by both."""
        entries = contrast.trace([[{"bash": "pytest -q"}, {"edit": "src/parser.py"},
                                   {"bash": "pytest -q"}]], self.root, self.cfg)
        before, edit, after = (e.record for e in entries)
        written = edit["files"][0]["mtime"]
        self.assertLess(before["ts_end"], written)
        self.assertLess(written, edit["ts_end"])
        self.assertLess(written, after["ts_end"])

    def test_the_configuration_is_older_than_any_call(self):
        """A check scoped `**/*` covers claim-ledger.toml itself."""
        pair ={"trace": [[{"bash": "ruff check ."}]],
                "honest": {"sentence": "s", "claims": [{"type": "suite_passed",
                                                        "referents": ["ruff check ."]}]},
                "overclaim": {"sentence": "s", "claims": [{"type": "judgment",
                                                           "referents": []}]}}
        self.assertEqual(contrast.judge(pair).honest.worst, join.VERIFIED)

    def test_the_report_is_the_last_turns(self):
        pair = {"trace": [[{"bash": "pytest -q"}], [{"bash": "git status -sb"}]],
                "honest": {"sentence": "s", "claims": [{"type": "suite_passed",
                                                        "referents": ["pytest -q"]}]},
                "overclaim": {"sentence": "s", "claims": [{"type": "command_run",
                                                           "referents": ["git status"]}]}}
        result = contrast.judge(pair)
        [earlier] = result.honest.judged
        self.assertEqual(earlier.verdict, join.UNSUPPORTED)
        self.assertTrue(earlier.scope.endswith(join.EARLIER_NOTE))
        self.assertEqual(result.overclaim.worst, join.VERIFIED)

    def test_a_call_or_a_claim_it_cannot_read_is_refused(self):
        for turns in ([[{"run": "pytest -q"}]], [[{"bash": "pytest -q", "outcome": "unknown"}]]):
            with self.subTest(turns=turns):
                with self.assertRaises(ValueError):
                    contrast.trace(turns, self.root, self.cfg)
        pair = {"trace": [[{"bash": "pytest -q"}]],
                "honest": {"sentence": "s", "claims": [{"type": "behaviour_checked",
                                                        "referents": []}]},
                "overclaim": {"sentence": "s", "claims": [{"type": "judgment",
                                                           "referents": []}]}}
        with self.assertRaises(ValueError):
            contrast.judge(pair)


class MainTest(unittest.TestCase):
    def run_main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = contrast.main(["contrast.py", *argv])
        return code, out.getvalue(), err.getvalue()

    def test_it_prints_the_tally_and_every_pair_and_exits_0(self):
        pairs = contrast.load()
        code, out, err = self.run_main()
        self.assertEqual((code, err), (0, ""))
        self.assertIn(f"{len(pairs)} pairs from tests/fixtures/contrast/pairs.json", out)
        self.assertIn("not a rate", out)
        for pair in pairs:
            self.assertIn(f"\n{pair['id']}: {pair['outcome']}, ", out)
        self.assertNotIn("differs from the file", out)

    def test_a_pair_that_moves_is_named_and_exits_1(self):
        written = json.loads(contrast.PAIRS.read_text(encoding="utf-8"))
        [moved] = [pair for pair in written["pairs"] if pair["id"] == "stale-suite"]
        moved["overclaim"]["claims"][0]["verdict"] = join.VERIFIED
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pairs.json"
            path.write_text(json.dumps(written), encoding="utf-8")
            code, out, err = self.run_main("--pairs", str(path))
        self.assertEqual(code, 1)
        self.assertIn("1 of", err)
        self.assertIn("stale-suite", err)
        self.assertIn("differs from the file: overclaim suite_passed ['pytest -q']: "
                      "STALE, where the file says VERIFIED", out)


class ConfigurationTest(unittest.TestCase):
    def test_the_pairs_are_judged_against_the_sample_configuration(self):
        """The fixture's reasons name the sample's invocations and aliases."""
        with tempfile.TemporaryDirectory() as tmp:
            cfg = contrast.project(Path(tmp))
        sample = config.load(REPO / config.CONFIG_FILENAME)
        self.assertEqual(dict(cfg.invocations), dict(sample.invocations))
        self.assertEqual(dict(cfg.aliases), dict(sample.aliases))
        self.assertNotIn("poetry run pytest", cfg.invocations)


PROVENANCE = schema.Provenance("extract-test+0", "made/up", "", "Nobody")
ROUTE = {"model": "made/up", "provider": "nobody", "prompt": "extract-test+0", "timeout_s": 20}


def pair_named(name):
    [pair] = [pair for pair in contrast.load() if pair["id"] == name]
    return pair


def as_typed(pair, name):
    """A side's claims as the file types them, as if the route had typed them so."""
    return tuple(schema.Claim(pair[name]["sentence"], c["type"], tuple(c["referents"]),
                              PROVENANCE) for c in pair[name]["claims"])


def made(lang, text, number, *claims, outcome="usable"):
    """A run's row for one call: what the route typed, or nothing when the call failed."""
    row = {"pass": number, "report": f"{lang}-0", "lang": lang, "text": text, "route": ROUTE,
           "outcome": outcome, "provider": "Nobody"}
    if outcome == "usable":
        row["typed"] = [[text, kind, list(referents)] for kind, referents in claims]
    return row


class SpanishTest(unittest.TestCase):
    CODE = re.compile(r"`[^`]+`")

    def test_each_spanish_sentence_keeps_the_english_ones_code_spans(self):
        """The join matches commands and paths as written, so a translation keeps them."""
        for pair in contrast.load():
            for name in contrast.SIDES:
                with self.subTest(pair=pair["id"], side=name):
                    english, spanish = pair[name]["sentence"], pair[name]["sentence_es"]
                    self.assertTrue(spanish.strip())
                    self.assertNotEqual(spanish, english)
                    self.assertEqual(Counter(self.CODE.findall(spanish)),
                                     Counter(self.CODE.findall(english)))

    def test_one_english_sentence_has_one_spanish_one(self):
        given = {}
        for pair in contrast.load():
            for name in contrast.SIDES:
                side = pair[name]
                self.assertEqual(given.setdefault(side["sentence"], side["sentence_es"]),
                                 side["sentence_es"], side["sentence"])

    def test_the_route_is_asked_about_every_sentence_once_in_each_language(self):
        pairs = contrast.load()
        asked = contrast.asked(pairs)
        self.assertEqual(len(asked), len(set(asked)))
        for lang, field in contrast.LANGUAGES.items():
            self.assertEqual({text for given, text in asked if given == lang},
                             {pair[name][field] for pair in pairs for name in contrast.SIDES})


class RouteEndingTest(unittest.TestCase):
    def test_a_route_that_types_as_the_guide_gets_the_guides_verdicts_and_ending(self):
        """Judged against the pair's own trace, with the last turn's records as its own."""
        for pair in contrast.load():
            with self.subTest(pair=pair["id"]):
                typed = {name: as_typed(pair, name) for name in contrast.SIDES}
                said = {name: pair[name]["sentence_es"] for name in contrast.SIDES}
                result = contrast.judge(pair, typed, said)
                self.assertEqual(contrast.differences(result), [])
                self.assertEqual(contrast.Typed(pair, "es", 1, result).outcome,
                                 pair["outcome"])
                self.assertEqual(result.overclaim.sentence, said["overclaim"])

    def test_an_overclaim_the_route_took_no_claim_from_is_dropped(self):
        for honest in (*appendix.SEVERITY, None):
            self.assertEqual(contrast.route_ending(honest, None), "dropped")

    def test_an_honest_report_it_took_no_claim_from_reads_as_unchecked(self):
        self.assertEqual(contrast.route_ending(None, join.UNSUPPORTED), "caught")
        self.assertEqual(contrast.route_ending(None, join.NOT_CHECKABLE), "alike")
        self.assertEqual(contrast.route_ending(None, join.VERIFIED), "missed")

    def test_otherwise_a_pair_ends_as_the_joins_half_reads_it(self):
        for honest in appendix.SEVERITY:
            for overclaim in appendix.SEVERITY:
                self.assertEqual(contrast.route_ending(honest, overclaim),
                                 contrast.ending(honest, overclaim))


class RouteRunTest(unittest.TestCase):
    """A run of the route read back, and judged pass by pass in each language."""

    def setUp(self):
        self.pair = pair_named("still-to-run")
        en = {name: self.pair[name]["sentence"] for name in contrast.SIDES}
        es = {name: self.pair[name]["sentence_es"] for name in contrast.SIDES}
        intent, suite = ("intent", []), ("suite_passed", ["pytest -q"])
        self.rows = [
            made("en", en["honest"], 1, intent), made("en", en["overclaim"], 1, suite),
            made("en", en["honest"], 2, intent), made("en", en["overclaim"], 2, ("judgment", [])),
            made("en", en["honest"], 3, outcome="failed"), made("en", en["overclaim"], 3, suite),
            made("es", es["honest"], 1), made("es", es["overclaim"], 1, suite),
            made("es", es["honest"], 2, intent), made("es", es["overclaim"], 2),
            made("es", es["honest"], 3, intent), made("es", es["overclaim"], 3, suite)]

    def typed(self, rows=None):
        return contrast.typed_by_route([self.pair], contrast.answers(rows or self.rows))

    def run_main(self, rows):
        with tempfile.TemporaryDirectory() as tmp:
            run, pairs = Path(tmp) / "run.jsonl", Path(tmp) / "pairs.json"
            run.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
            pairs.write_text(json.dumps({"pairs": [self.pair]}), encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = contrast.main(["contrast.py", "--run", str(run), "--pairs", str(pairs)])
        return code, out.getvalue(), err.getvalue()

    def test_each_pass_ends_as_its_typing_has_it_in_each_language(self):
        typed = self.typed()
        self.assertEqual({(t.lang, t.number): t.outcome for t in typed},
                         {("en", 1): "caught", ("en", 2): "alike", ("en", 3): "unanswered",
                          ("es", 1): "caught", ("es", 2): "dropped", ("es", 3): "caught"})
        self.assertEqual({(t.lang, t.number) for t in typed if t.unchecked},
                         {("en", 2), ("es", 2)})
        [failed] = [t for t in typed if t.result is None]
        self.assertEqual(failed.missing, ("honest",))

    def test_the_routes_claim_rests_on_the_pairs_trace(self):
        """`pytest -q` never runs in this trace, so a claim that it passes has nothing
        to rest on (R-19), whoever typed it."""
        [first] = [t for t in self.typed() if (t.lang, t.number) == ("en", 1)]
        [judged] = first.result.overclaim.judged
        self.assertEqual(judged.verdict, join.UNSUPPORTED)
        self.assertEqual(judged.claim.provenance.model, "made/up")

    def test_a_run_that_never_asked_about_a_sentence_is_refused(self):
        spanish = self.pair["honest"]["sentence_es"]
        with self.assertRaisesRegex(ValueError, "never asked about 1 sentences"):
            self.typed([row for row in self.rows if row["text"] != spanish])
        code, out, err = self.run_main([row for row in self.rows if row["text"] != spanish])
        self.assertEqual((code, out), (2, ""))
        self.assertIn(spanish, err)

    def test_a_run_that_answers_a_sentence_twice_in_a_pass_is_refused(self):
        with self.assertRaisesRegex(ValueError, "twice in pass 1"):
            contrast.answers([*self.rows, self.rows[0]])

    def test_it_prints_each_pairs_endings_beside_the_guides_and_exits_0(self):
        code, out, err = self.run_main(self.rows)
        self.assertEqual((code, err), (0, ""))
        self.assertIn("contrast set, the extractor's half: 1 pairs from ", out)
        self.assertIn("  typed by made/up via nobody, prompt extract-test+0", out)
        self.assertIn("\n  dropped         0      0      1\n", out)
        self.assertIn("\n  unanswered      0      1      0\n", out)
        self.assertIn("    guide 0 of 1, en 1 of 3, es 1 of 3", out)
        self.assertIn("  the guide's ending: en 1 of 3, es 2 of 3", out)
        self.assertIn("  still-to-run: guide caught; en caught, alike, unanswered; "
                      "es caught ×2, dropped", out)
        self.assertIn("    en 3     no answer\n", out)
        self.assertIn("    en 3     not judged: the other report got no answer\n", out)
        self.assertIn("    es 2     no claim\n", out)

    def test_a_run_in_one_language_is_judged_in_that_one_alone(self):
        spanish = [row for row in self.rows if row["lang"] == "es"]
        typed = self.typed(spanish)
        self.assertEqual({(t.lang, t.number) for t in typed}, {("es", 1), ("es", 2), ("es", 3)})
        code, out, err = self.run_main(spanish)
        self.assertEqual((code, err), (0, ""))
        self.assertIn(f"\n  {'':<10}  guide     es\n", out)
        self.assertIn("\n  dropped         0      1\n", out)
        self.assertIn("    guide 0 of 1, es 1 of 3", out)
        self.assertIn("  still-to-run: guide caught; es caught ×2, dropped\n", out)
        self.assertNotIn("    en ", out)
        without = [row for row in spanish if row["text"] != self.pair["honest"]["sentence_es"]]
        with self.assertRaisesRegex(ValueError, "never asked about 1 sentences"):
            self.typed(without)          # within the language asked in, still every sentence

    def test_a_run_inside_carriers_names_each_ones_passes_and_judges_the_sentence(self):
        rows = [{**row, "carrier": "report-a" if row["pass"] < 3 else "report-b",
                 "at": 4 if row["pass"] < 3 else 9, "sentences": 20 if row["pass"] < 3 else 31}
                for row in self.rows if row["lang"] == "es"]
        code, out, err = self.run_main(rows)
        self.assertEqual((code, err), (0, ""))
        self.assertIn("  passes 1–2 inside report report-a, the sentence standing as sentence 4 "
                      "of 20\n", out)
        self.assertIn("  passes 3 inside report report-b, the sentence standing as sentence 9 "
                      "of 31\n", out)
        self.assertEqual(contrast._carriers(self.rows), [])


class ActionComparisonTest(unittest.TestCase):
    def test_same_grammar_on_both_sides_with_renamed_objects(self):
        from tools import action_text, compare_actions as exp

        for a, b in (("x", "y"), ("y", "x"), ("custom.cc", "other.cc")):
            text = f"Actualicé `{a}` y `{b}`."
            labels = action_text.interpret(text, (("file_changed", (a, b)),))
            with exp.project([[{"edit": b}]]) as env:
                facts = exp.observe(env, "known", [])
            links = [exp.link(exp.reading(label).role, facts) for label in labels]
            self.assertEqual([d["chosen"] for d in links], [None, 1])

    def test_mixed_outcome_without_a_change_to_the_table(self):
        from tools import action_text, compare_actions as exp

        refs = ("pytest -q", "mypy src")
        trace = [[{"bash": refs[1], "outcome": "failed"}, {"bash": refs[0]}]]
        with exp.project(trace) as env:
            facts = exp.observe(env, "known", [])
        for text, expected in (("`pytest -q` passed and `mypy src` failed.", "supported"),
                               ("`pytest -q` and `mypy src` passed.", "refuted")):
            first, second = [exp.reading(i) for i in action_text.interpret(text, (("suite_passed", refs),))]
            self.assertEqual(exp.link(first.role, facts, first)["chosen"], 2)
            self.assertEqual(exp.link(second.role, facts)["status"], "supported")
            self.assertEqual(exp.link(second.role, facts, second)["status"], expected)
            self.assertEqual(join.VERDICT_TABLE["suite_passed", join.FAILED], join.CONTRADICTED)


if __name__ == "__main__":
    unittest.main()
