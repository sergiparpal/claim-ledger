"""tools/contrast.py: the contrast set's pairs, judged as the recorder and the join judge them.

Every pair gets the verdicts and the ending that tests/fixtures/contrast/
pairs.json records. A pair that moves is a change to the join or the recorder,
and the file follows it only once the change is understood and written down
(SPEC § Test plan). What else is tested is what would make the set say
something untrue: a trace recorded otherwise than the recorder records it, a
file stamped so that the mtime test of R-18 reads a trace otherwise than the
log-order test, a report judged with another turn's records as its own, a
pair's ending read off the wrong verdict, and a moved pair not said.
"""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

from ledger import appendix, config, join, schema

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))

import contrast  # noqa: E402


class PairsTest(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
