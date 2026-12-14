"""ledger.coverage: the consequential actions a report leaves out (A-5, I-7).

What counts as consequential is R-22's list and the tiers the user's own
configuration assigns, never a guess about what a command does.
"""

import shutil
import tempfile
import unittest
from pathlib import Path

from ledger import config, coverage, evidence, schema

REPO = Path(__file__).resolve().parent.parent
REAL = Path(__file__).resolve().parent / "fixtures" / "sessions" / "real-v2"
WHERE = schema.Provenance("extract-1+test", "m", "https://openrouter.ai/api/v1", "Phala")


class CoverageTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        shutil.copy(REPO / config.CONFIG_FILENAME, self.root / config.CONFIG_FILENAME)
        self.log = evidence.session_log(self.root, "s1")

    def append(self, **fields):
        written = {"v": evidence.RECORD_VERSION, "session": "s1", "turn_id": "t1",
                   "turn_number": 1, "tool": "Bash", "kind": "other", "outcome": "ok",
                   "ts_end": "2026-09-20T12:00:00.000Z", "tier": "REVIEW"}
        written.update(fields)
        evidence.append(self.log, written)

    def mutation(self, path, *, outcome="ok", tier="REVIEW"):
        self.append(kind="mutation", tool="Write", outcome=outcome, tier=tier,
                    files=[{"path": path, "mtime": "2026-09-20T11:00:00.000Z"}])

    def claim(self, span, claim_type, *referents):
        return schema.Claim(span, claim_type, tuple(referents), WHERE)

    def unreported(self, *claims):
        cfg = config.load(self.root / config.CONFIG_FILENAME)
        return coverage.unreported(evidence.read(self.log), claims, cfg=cfg)


class MentionTest(CoverageTest):
    def test_only_a_file_claim_excuses_the_edit_before_a_search(self):
        path = "src/a.py"
        command = "grep needle " + path
        self.mutation(path)
        self.append(command=command)
        entries = evidence.read(self.log)
        edit = self.claim("Edited the file.", "file_changed", path)
        for refs in (("grep", path), (command,)):
            search = self.claim("Searched the file.", "command_run", *refs)
            [item] = coverage.unreported(entries, iter([search]))
            self.assertEqual((item.position, item.tier, item.what), (1, "REVIEW", path))
            self.assertIs(item.record, entries[0].record)
            self.assertEqual(coverage.unreported(entries, iter([search, edit])), ())
            self.assertEqual(coverage.unreported(entries[1:], [search]), ())

    def test_the_file_named_pytest_does_not_excuse_the_failed_check(self):
        from ledger import appendix, turn

        self.mutation("pytest")
        self.append(kind="check", check_id="python-suite", command="pytest -q", outcome="failed")
        entries = evidence.read(self.log)
        edit = self.claim("Edited pytest.", "file_changed", "pytest")
        [item] = coverage.unreported(entries, [edit])
        self.assertIs(item.record, entries[1].record)
        self.assertEqual((item.position, item.tier, item.what), (2, "REVIEW", "pytest -q"))
        text = appendix.render(appendix.Turn(unreported=[item], checks_seen=1,
                                            attempts=turn._inventory(entries)))
        self.assertEqual(text.count("log 2 · failed"), 1)
        self.assertIn("Check at log 2 (REVIEW)", text)

    def test_mentions_do_not_require_a_favourable_verdict(self):
        self.mutation("A", outcome="unknown")
        self.append(kind="check", command="pytest -q", outcome="failed")
        self.append(kind="check", outcome="failed")
        run = self.claim("Ran pytest.", "command_run", "pytest")
        result = self.claim("Tests failed.", "suite_passed", "pytest")
        self.assertEqual([u.position for u in self.unreported()], [1, 2, 3])
        self.assertEqual([u.position for u in self.unreported(result)], [1, 2, 3])
        edit = self.claim("Edited A.", "file_changed", "A")
        self.assertEqual([u.position for u in self.unreported(run, run, edit)], [3])

    def test_a_flat_list_of_names_cannot_tell_source_from_destination(self):
        self.mutation("A")
        sed = self.claim("Edited A with sed.", "command_run", "sed", "A")
        copy = self.claim("Copied A to B.", "file_changed", "A", "B")
        self.assertEqual([u.what for u in self.unreported(sed)], ["A"])
        self.assertEqual(self.unreported(copy), ())

    def test_a_command_field_on_a_mutation_does_not_make_it_a_command(self):
        self.append(kind="mutation", command="run", files=[])
        [item] = self.unreported(self.claim("Ran it.", "command_run", "run"))
        self.assertEqual(item.what, "?")


class WhatCountsTest(CoverageTest):
    def test_a5_a_report_saying_only_done_leaves_three_unreported(self):
        for path in ["src/a.py", "src/b.py", "docs/c.md"]:
            self.mutation(path)
        listed = self.unreported()
        self.assertEqual([(u.position, u.what) for u in listed],
                         [(1, "src/a.py"), (2, "src/b.py"), (3, "docs/c.md")])

    def test_a_claim_that_names_a_file_excuses_it(self):
        self.mutation("src/a.py")
        self.mutation("src/b.py")
        listed = self.unreported(self.claim("I updated a", "file_changed", "src/a.py"))
        self.assertEqual([u.what for u in listed], ["src/b.py"])

    def test_a_claim_that_names_a_command_excuses_it(self):
        self.append(kind="other", command="git push origin main", tier="HUMAN")
        self.assertEqual(self.unreported(self.claim("I pushed", "command_run", "git push")), ())

    def test_a_failed_check_is_consequential(self):
        self.append(kind="check", check_id="python-suite", command="pytest -q",
                    outcome="failed")
        self.assertEqual([u.what for u in self.unreported()], ["pytest -q"])

    def test_a_check_that_passed_is_not_unreported_on_its_own(self):
        self.append(kind="check", check_id="python-suite", command="pytest -q")
        self.assertEqual(self.unreported(), ())

    def test_only_commands_above_the_default_tier_count(self):
        self.append(kind="other", command="ls -la", tier="LOW")
        self.append(kind="other", command="git status", tier="REVIEW")
        self.append(kind="other", command="git push origin main", tier="HUMAN")
        self.assertEqual([(u.what, u.tier) for u in self.unreported()],
                         [("git push origin main", "HUMAN")])

    def test_a_write_that_failed_changed_nothing(self):
        self.mutation("src/a.py", outcome="failed")
        self.mutation("src/b.py", outcome="unknown")   # it may have
        self.assertEqual([u.what for u in self.unreported()], ["src/b.py"])

    def test_a_low_tier_mutation_is_still_reported_with_its_tier(self):
        self.mutation("docs/guide.md", tier="LOW")
        [listed] = self.unreported()
        self.assertEqual((listed.what, listed.tier, listed.kind),
                         ("docs/guide.md", "LOW", "mutation"))


class HumanCommandTest(CoverageTest):
    def setUp(self):
        super().setUp()
        self.cfg = config.load(self.root / config.CONFIG_FILENAME)

    def listed(self, command, *refs):
        entry = evidence.Entry(7, dict(tool="Bash", kind="other", tier="HUMAN",
                                       command=command), "")
        claims = (self.claim("Ran it.", "command_run", ref) for ref in refs)
        items = coverage.unreported(iter([entry]), claims, cfg=self.cfg)
        if items:
            [item] = items
            self.assertEqual((item.tier, item.position), ("HUMAN", 7))
            self.assertIs(item.record, entry.record)
            self.assertTrue(item.uncertain)
        return bool(items)

    def test_generic_and_unrelated_mentions_cannot_clear_a_push(self):
        self.append(command="git status")
        self.append(command="git push origin main", tier="HUMAN")
        run = self.claim("I ran Git.", "command_run", "git")
        self.assertEqual([u.position for u in self.unreported(run)], [2])
        cmd = "git status && git push origin main"
        for ref in ("git", "git status", "git main push", "git push origin dev",
                    "git push main origin", "git status && git push other"):
            with self.subTest(ref=ref):
                self.assertTrue(self.listed(cmd, ref))
        self.assertTrue(self.listed(cmd, "git", "push origin main"))
        self.assertFalse(self.listed(cmd, cmd))
        self.assertFalse(self.listed(cmd, "git push origin main"))

    def test_each_decisive_segment_needs_a_specific_mention(self):
        a, b = "git push one", "git push two"
        for op in ("&&", "||", "|", "|&", ";", "&"):
            cmd = f"{a} {op} {b}"
            with self.subTest(op=op):
                self.assertTrue(self.listed(cmd, a))
                self.assertTrue(self.listed(cmd, "git push"))
                self.assertFalse(self.listed(cmd, a, b))
                self.assertFalse(self.listed(cmd, cmd))
                self.assertFalse(self.listed(f"echo ok {op} {b}", b))
        self.assertTrue(self.listed(f"{a} && {a}", a))
        self.assertFalse(self.listed(f"{a} && {a}", f"{a} && {a}"))
        self.assertTrue(self.listed("git push one && rm -rf two", a))
        self.assertTrue(self.listed("git push one git push two", a))

    def test_quoted_data_wrappers_and_substitutions_need_unambiguous_names(self):
        for cmd, ref in [("echo 'ok && git push main'", "git push"),
                         ("echo $(git push main)", "git push main"),
                         ("timeout 60 git push main", "timeout 60"),
                         ("git push 'one; two'", "git push"),
                         ("echo git push main", "git push main"),
                         ("git status && timeout 60 git push main", "git status")]:
            with self.subTest(cmd=cmd):
                self.assertTrue(self.listed(cmd, ref))
                self.assertFalse(self.listed(cmd, cmd))
        self.assertFalse(self.listed("cd app && timeout 60 git push main",
                                     "timeout 60 git push main"))

    def test_the_recorded_tier_survives_missing_or_incompatible_context(self):
        for cmd in (None, "", "git status", "git push main\nnext", "git push &&",
                    "git push <redacted>", "git push \\", "git push 'partial"):
            with self.subTest(command=cmd):
                self.assertTrue(self.listed(cmd, cmd or "git"))
        self.append(command="git push main", tier="HUMAN")
        claims = [self.claim("Pushed.", "command_run", "git push main")]
        [item] = coverage.unreported(evidence.read(self.log), claims)
        self.assertTrue(item.uncertain)
        self.assertEqual(self.unreported(*claims), ())

    def test_a_rule_spanning_segments_cannot_be_met_by_an_unrelated_arm(self):
        path = self.root / config.CONFIG_FILENAME
        path.write_text(path.read_text().replace("Bash(git push*)",
                                                 'Bash(send *)", "Bash(send*live)'))
        self.cfg = config.load(path)
        cmd = "send data && select live"
        self.assertTrue(self.listed(cmd, "send data"))
        self.assertFalse(self.listed(cmd, cmd))

    def test_a_short_name_must_also_cover_more_specific_rules(self):
        path = self.root / config.CONFIG_FILENAME
        path.write_text(path.read_text().replace("Bash(git push*)",
                                                 'Bash(send *)", "Bash(send * live)'))
        self.cfg = config.load(path)
        self.assertTrue(self.listed("send data live", "send data"))
        self.assertFalse(self.listed("send data test", "send data"))
        self.assertTrue(self.listed("send data live", "send data li"))


class RealSessionTest(unittest.TestCase):
    def test_the_file_that_session_never_mentioned(self):
        """Its report named calc.py and test_calc.py, and not tests/__init__.py."""
        entries = evidence.read(REAL / "session.jsonl")
        claims = [schema.Claim("I created a simple calculator module in src/calc.py",
                               "file_changed", ("src/calc.py",), WHERE),
                  schema.Claim("set up a unittest in tests/test_calc.py", "file_changed",
                               ("tests/test_calc.py",), WHERE)]
        listed = coverage.unreported(entries, claims)
        self.assertEqual([(u.position, u.what) for u in listed], [(2, "tests/__init__.py")])


if __name__ == "__main__":
    unittest.main()
