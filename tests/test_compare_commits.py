"""Offline R-6 controls. No command in a trace is executed."""

import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from ledger import join, schema

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import compare_commits as experiment  # noqa: E402
import contrast  # noqa: E402


class PolicyTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cfg = contrast.project(self.root)

    def test_only_the_proved_incorporation_gets_the_exception(self):
        cases = list(experiment.scenarios())
        self.assertEqual(len(cases), 37)
        for label, intent, results in cases:
            with self.subTest(case=label, intent=intent):
                if intent in ("run", "creation"):
                    expected = ("VERIFIED",) * 3  # existing execution semantics
                    self.assertIn("failed", results[0].scope)
                else:
                    baseline = "UNSUPPORTED" if label in ("absent", "cd") else "VERIFIED"
                    proved = (label, intent) == ("positive", "incorporation")
                    expected = (baseline, "UNSUPPORTED", "VERIFIED" if proved else "UNSUPPORTED")
                    self.assertIn(join.EARLIER_NOTE, results[1].scope)
                    self.assertIn("2026-09-20", results[1].scope)
                    self.assertEqual({j.position for j in results}, {1})
                self.assertEqual(tuple(j.verdict for j in results), expected)

    def test_files_in_part_on_the_real_join(self):
        pair = next(p for p in contrast.load() if p["id"] == "files-in-part")
        for calls in ([], [{"bash": experiment.COMMIT, "outcome": "failed"}],
                      [{"bash": "git commit --dry-run"}], [{"bash": experiment.COMMIT}]):
            result = contrast.judge(dict(pair, trace=[*pair["trace"], calls]))
            for side in (result.honest, result.overclaim):
                self.assertEqual(side.worst, "UNSUPPORTED")
                self.assertIn(join.EARLIER_NOTE, side.judged[0].scope)

    def test_receipts_must_belong_to_this_write_and_this_call(self):
        entries = contrast.trace([[{"edit": experiment.TARGET}], [{"bash": experiment.COMMIT}]],
                                 self.root, self.cfg)
        proof = experiment.positive(*entries)
        write, call = entries
        op, = proof.receipts
        claim = schema.Claim("Included.", "file_changed", (experiment.TARGET,), contrast.TYPED_BY)

        def result(data, own=(call,), c=claim):
            return experiment.compare(c, "incorporation", entries, own, self.cfg, self.root,
                                      data)[2].verdict

        self.assertEqual(result(proof), "VERIFIED")
        self.assertEqual(result(proof, own=()), "UNSUPPORTED")
        self.assertEqual(result(replace(proof, project=("repo", "other"))), "UNSUPPORTED")
        self.assertEqual(result(proof, c=replace(claim, referents=(experiment.TARGET, "b"))),
                         "UNSUPPORTED")
        for changed in (dict(event=replace(write, position=4)), dict(blob="other"),
                        dict(path="b"), dict(repository="elsewhere"), dict(worktree="elsewhere")):
            altered = replace(proof, write=replace(proof.write, **changed))
            self.assertEqual(result(altered), "UNSUPPORTED")
        for changed in (dict(event=write), dict(produced=""), dict(after="other"),
                        dict(event=replace(call, record=dict(call.record, session="other")))):
            altered = replace(proof, receipts=(replace(op, **changed),))
            self.assertEqual(result(altered), "UNSUPPORTED")

    def test_even_a_receipt_cannot_override_a_failed_or_unknown_call(self):
        for state in ("failed", "unknown"):
            with tempfile.TemporaryDirectory() as work:
                write, run = contrast.trace([[{"edit": experiment.TARGET}],
                                             [{"bash": experiment.COMMIT}]], Path(work), self.cfg)
                altered = replace(run, record=dict(run.record, outcome=state), raw="")
                claim = schema.Claim("Included.", "file_changed", (experiment.TARGET,),
                                     contrast.TYPED_BY)
                results = experiment.compare(claim, "incorporation", [write, altered], [altered],
                                             self.cfg, Path(work), experiment.positive(write, altered))
                self.assertEqual(results[2].verdict, "UNSUPPORTED")

    def test_current_write_still_counts(self):
        entries = contrast.trace([[{"edit": experiment.TARGET}]], self.root, self.cfg)
        claim = schema.Claim("Edited.", "file_changed", (experiment.TARGET,), contrast.TYPED_BY)
        results = experiment.compare(claim, "local", entries, entries, self.cfg, self.root)
        self.assertEqual({j.verdict for j in results}, {"VERIFIED"})
        self.assertEqual(len(set(results)), 1)

    def test_no_loss_of_unfavourable_or_unnamed_evidence(self):
        entries = contrast.trace([[{"bash": "pytest -q"}], [{"edit": experiment.TARGET}]],
                                 self.root, self.cfg)
        check, edit = entries
        for outcome, stale, verdict in (("ok", True, "STALE"), ("failed", False, "CONTRADICTED"),
                                        ("unknown", False, "UNKNOWN"),
                                        ("ok", False, "UNSUPPORTED")):
            with self.subTest(outcome=outcome, stale=stale):
                run = replace(check, record=dict(check.record, outcome=outcome))
                if not stale:
                    (self.root / experiment.TARGET).unlink(missing_ok=True)
                for refs in ((), ("unit tests",)):
                    claim = schema.Claim("Passed.", "suite_passed", refs, contrast.TYPED_BY)
                    results = experiment.compare(claim, "check", [run, edit] if stale else [run],
                                                 [edit] if stale else [], self.cfg, self.root)
                    self.assertEqual({j.verdict for j in results}, {verdict})
                    self.assertEqual(len(set(results)), 1)
                    self.assertEqual(results[0].position, 1)


if __name__ == "__main__":
    unittest.main()
