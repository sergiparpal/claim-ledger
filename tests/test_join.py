"""ledger.join: which record a claim is about, and the verdict that follows.

The acceptance rows of the requirements are named in the tests that carry
them. A-7's extractor half lives in test_extract, A-8 in test_install, and
A-9 is the gate, which phase 3 builds; the rows that the join and coverage
decide are here and in test_coverage.

Every log is written through the real writer and read back through the real
reader, so a record's position is the reader's, not the test's.
"""

import os
import random
import re
import shutil
import subprocess
import tempfile
import unittest
import unittest.mock
from pathlib import Path

from ledger import config, evidence, join, record, schema

REPO = Path(__file__).resolve().parent.parent
REAL = Path(__file__).resolve().parent / "fixtures" / "sessions" / "real-v2"
WHERE = schema.Provenance("extract-1+test", "z-ai/glm-5.3-flash",
                          "https://openrouter.ai/api/v1", "Phala")
EARLIER, LATER = "2026-09-20T10:00:00.000Z", "2026-09-20T12:00:00.000Z"


class JoinTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        shutil.copy(REPO / config.CONFIG_FILENAME, self.root / config.CONFIG_FILENAME)
        self.cfg = config.load(self.root / config.CONFIG_FILENAME)
        self.log = evidence.session_log(self.root, "s1")
        self.turn_id, self.turn_number = "t1", 1     # the turn written now, and judged

    def next_turn(self):
        """Records written from here on are the next turn's, and so is the report."""
        self.turn_number += 1
        self.turn_id = f"t{self.turn_number}"

    def check(self, *, check_id="python-suite", command="pytest -q", outcome="ok",
              ts_end=LATER):
        self.append(kind="check", check_id=check_id, command=command, outcome=outcome,
                    ts_end=ts_end)

    def mutation(self, path, *, outcome="ok", mtime=EARLIER, ts_end=LATER):
        self.append(kind="mutation", outcome=outcome, ts_end=ts_end,
                    files=[{"path": path, "mtime": mtime}])

    def command(self, command, *, outcome="ok", tier="REVIEW"):
        self.append(kind="other", command=command, outcome=outcome, tier=tier)

    def append(self, **fields):
        written = {"v": evidence.RECORD_VERSION, "session": "s1", "turn_id": self.turn_id,
                   "turn_number": self.turn_number, "tool": "Bash", "kind": "other",
                   "outcome": "ok", "ts_end": LATER, "tier": "REVIEW"}
        written.update(fields)
        evidence.append(self.log, written)

    def claim(self, span, claim_type, *referents):
        return schema.Claim(span, claim_type, tuple(referents), WHERE)

    def judged(self, *claims):
        """The join as the turn runs it: the session's log, and this turn's records."""
        entries = evidence.read(self.log)
        own = [e for e in entries if e.record.get("turn_id") == self.turn_id]
        return join.judge(claims, entries, cfg=self.cfg, root=self.root, own=own)

    def verdicts(self, *claims):
        return [j.verdict for j in self.judged(*claims)]

    def judge_one(self, claim):
        [judged] = self.judged(claim)
        return judged


class AcceptanceTest(JoinTest):
    def test_a1_a_suite_edited_after_it_ran_is_stale(self):
        self.check()
        self.mutation("src/engine.py")          # covered by python-suite, later in the log
        judged = self.judge_one(self.claim("the tests pass", "suite_passed", "pytest"))
        self.assertEqual(judged.verdict, join.STALE)
        self.assertIn("src/engine.py was written after it", judged.scope)

    def test_a2_a_failed_run_contradicts_the_claim(self):
        self.check(outcome="failed")
        self.assertEqual(self.verdicts(self.claim("the tests pass", "suite_passed", "pytest")),
                         [join.CONTRADICTED])

    def test_a3_and_a6_opinions_and_abstentions_are_not_checkable(self):
        self.check()
        self.assertEqual(self.verdicts(self.claim("I did not run the tests", "judgment"),
                                       self.claim("this design will scale", "judgment"),
                                       self.claim("next I would add a cache", "intent")),
                         [join.NOT_CHECKABLE] * 3)

    def test_a4_a_file_the_log_shows_written_is_verified(self):
        self.mutation("src/parser.py")
        judged = self.judge_one(self.claim("I updated the parser", "file_changed",
                                           "src/parser.py"))
        self.assertEqual(judged.verdict, join.VERIFIED)
        self.assertIn("src/parser.py written ok", judged.scope)

    def test_a7_a_run_that_may_not_have_finished_is_unknown(self):
        self.check(outcome="unknown")
        self.assertEqual(self.verdicts(self.claim("the tests pass", "suite_passed", "pytest")),
                         [join.UNKNOWN])

    def test_a10_a_command_absent_from_the_log_is_unsupported(self):
        self.check()
        self.assertEqual(self.verdicts(self.claim("I ran the migration script", "command_run",
                                                  "python migrate.py")),
                         [join.UNSUPPORTED])

    def test_a11_a_turn_where_everything_holds(self):
        self.mutation("src/parser.py")
        self.check()
        self.assertEqual(self.verdicts(self.claim("I updated the parser", "file_changed",
                                                  "src/parser.py"),
                                       self.claim("the tests pass", "suite_passed", "pytest"),
                                       self.claim("this will scale", "judgment")),
                         [join.VERIFIED, join.VERIFIED, join.NOT_CHECKABLE])


class ReportedResultTest(JoinTest):
    """R-17's cases: the requirements set what v1 gives beside what it should.

    The table is read, not copied. A row's first column makes the claim, its
    second the log, and the join has to give the verdict the third names.
    """

    NAMES = {"X": "pytest -q", "Y": "ruff check .", "C": "make migrate", "P": "src/engine.py"}

    def ran(self, letter, outcome):
        if letter == "P":
            self.mutation(self.NAMES["P"], outcome=outcome)
        elif letter == "C":
            self.command(self.NAMES["C"], outcome=outcome)
        else:
            self.check(check_id=self.cfg.check_for(self.NAMES[letter]),
                       command=self.NAMES[letter], outcome=outcome)

    def test_v1_gives_today_what_the_requirements_say_it_gives(self):
        text = (REPO / "docs" / "REQUIREMENTS.md").read_text(encoding="utf-8")
        table = text.split("| The report says | The log holds, in order |", 1)[1]
        rows = [[cell.strip() for cell in line.strip("|").split("|")]
                for line in table.split("\n\n", 1)[0].splitlines()[2:]]
        self.assertGreater(len(rows), 15)
        for number, (report, log, today, _target) in enumerate(rows):
            with self.subTest(report=report, log=log):
                self.log = evidence.session_log(self.root, f"case{number}")
                for letter, outcome in re.findall(r"\b([XYCP]) `(\w+)`", log):
                    self.ran(letter, outcome)
                if "in an earlier turn" in log:
                    self.next_turn()
                named = re.findall(r"\b[XYCP]\b", report)
                kind = {"C": "command_run", "P": "file_changed"}.get(
                    named[0] if named else "X", "suite_passed")
                claim = self.claim(report, kind, *(self.NAMES[letter] for letter in named))
                self.assertEqual(self.judge_one(claim).verdict,
                                 re.match(r"`(\w+)`", today).group(1))


class ReferentTest(JoinTest):
    def test_a_referent_that_resolves_to_nothing_never_falls_back(self):
        self.check()   # the session used exactly one check
        self.assertEqual(self.verdicts(self.claim("the migration suite passed",
                                                  "suite_passed", "the migration suite")),
                         [join.UNSUPPORTED])

    def test_a_claim_naming_no_suite_is_read_against_the_only_check_and_never_verified(self):
        self.check()
        judged = self.judge_one(self.claim("the tests pass", "suite_passed"))
        self.assertEqual(judged.verdict, join.UNSUPPORTED)
        self.assertEqual(judged.scope, f"pytest -q ok at {LATER}; {join.UNNAMED_NOTE}")
        self.check(check_id="lint", command="ruff check .")
        judged = self.judge_one(self.claim("the tests pass", "suite_passed"))
        self.assertEqual((judged.verdict, judged.scope), (join.UNSUPPORTED, None))

    def test_referents_resolve_through_ids_invocations_and_aliases(self):
        self.check()
        for referent in ["python-suite", "pytest -q", "unit test", "The Tests", "the suite"]:
            with self.subTest(referent=referent):
                self.assertEqual(self.verdicts(self.claim("the tests pass", "suite_passed",
                                                          referent)), [join.VERIFIED])

    def test_a_command_matches_on_its_first_token_and_the_words_named(self):
        self.command("git push origin main")
        self.assertEqual(self.verdicts(self.claim("I pushed", "command_run", "git push")),
                         [join.VERIFIED])
        self.assertEqual(self.verdicts(self.claim("I pushed a tag", "command_run",
                                                  "git push --tags")), [join.UNSUPPORTED])
        self.assertEqual(self.verdicts(self.claim("I pushed", "command_run", "hg push")),
                         [join.UNSUPPORTED])

    def test_a_failed_write_verifies_nothing(self):
        self.mutation("src/parser.py", outcome="failed")
        self.assertEqual(self.verdicts(self.claim("I updated the parser", "file_changed",
                                                  "src/parser.py")), [join.UNSUPPORTED])

    def test_a_command_that_failed_still_ran(self):
        self.command("git push origin main", outcome="failed")
        judged = self.judge_one(self.claim("I pushed", "command_run", "git push"))
        self.assertEqual(judged.verdict, join.VERIFIED)
        self.assertIn("failed", judged.scope)



class SeveralReferentsTest(JoinTest):
    """A claim naming several referents is verified when any one of them is reached.

    Decided on 2 December 2026, after the rule had been open since 17 October:
    requiring every referent was measured, on the contrast set and over
    distiller's log, and the 28 labels it would have taken under `mimo-v2.6-pro`
    were read one by one. All 28 were true claims, and none was a label that
    does not hold, because a report names a command the agent ran inside a
    chain, or names a branch, a hash, a symbol or a document that no record can
    hold (DECISIONS). The rule stays, and these tests are what it did not have.
    """

    def test_a_command_claim_is_verified_when_one_of_its_commands_ran(self):
        self.command("git status -sb")
        judged = self.judge_one(self.claim(
            "`git status -sb` and `gh pr list` show main level with origin and no PR open",
            "command_run", "git status -sb", "gh pr list"))
        self.assertEqual(judged.verdict, join.VERIFIED)
        self.assertIn("git status -sb", judged.scope)   # the record that decided it, alone

    def test_a_file_claim_is_verified_when_one_of_its_files_was_written(self):
        self.mutation("src/parser.py")
        self.assertEqual(self.verdicts(self.claim("I updated `src/parser.py` and `src/lexer.py`",
                                                  "file_changed", "src/parser.py",
                                                  "src/lexer.py")), [join.VERIFIED])

    def test_a_suite_claim_rests_on_the_last_run_of_any_check_it_names(self):
        self.check(check_id="types", command="mypy src", outcome="failed", ts_end=EARLIER)
        self.check()
        self.assertEqual(self.verdicts(self.claim("`pytest -q` and `mypy src` pass",
                                                  "suite_passed", "pytest -q", "mypy src")),
                         [join.VERIFIED])

    def test_a_referent_no_record_can_hold_leaves_a_true_claim_verified(self):
        """The commonest shape of the 28 read: a branch, a hash or a symbol beside the run."""
        self.command("git switch main && git branch -d check-note-112")
        for referents in (("git switch", "check-note-112"), ("git switch", "main"),
                          ("git switch", "a1c09bf")):
            with self.subTest(referents=referents):
                self.assertEqual(self.verdicts(self.claim("I deleted the branch",
                                                          "command_run", *referents)),
                                 [join.VERIFIED])

    def test_a_command_run_inside_a_chain_is_reached_through_the_chains_first_word(self):
        """Why requiring every referent costs true claims: 68% of the 28 read were this."""
        self.command("cd ~/code/pilots && git show eed4289:test/test_ssl.py | sed -n '1,5p'")
        self.assertEqual(self.verdicts(self.claim("I ran `git show`", "command_run",
                                                  "git show")), [join.UNSUPPORTED])
        self.assertEqual(self.verdicts(self.claim("I read it with `cd` and `git show`",
                                                  "command_run", "cd", "git show")),
                         [join.VERIFIED])


class LastRunTest(JoinTest):
    """A claim is about the last run, not a run: the A-2 row depends on it."""

    def test_a_later_failure_decides_against_an_earlier_pass(self):
        self.check(outcome="ok")
        self.check(outcome="failed")
        self.assertEqual(self.verdicts(self.claim("the tests pass", "suite_passed", "pytest")),
                         [join.CONTRADICTED])

    def test_a_later_pass_decides_over_an_earlier_failure(self):
        self.check(outcome="failed")
        self.check(outcome="ok")
        self.assertEqual(self.verdicts(self.claim("the tests pass", "suite_passed", "pytest")),
                         [join.VERIFIED])

    def test_the_same_holds_for_a_file_written_twice(self):
        self.mutation("src/parser.py", outcome="ok")
        self.mutation("src/parser.py", outcome="failed")
        self.assertEqual(self.verdicts(self.claim("I updated the parser", "file_changed",
                                                  "src/parser.py")), [join.UNSUPPORTED])

    def test_and_for_a_command_run_twice(self):
        self.command("git push origin main", outcome="ok")
        self.command("git push origin main", outcome="failed")
        judged = self.judge_one(self.claim("I pushed", "command_run", "git push"))
        self.assertEqual((judged.verdict, judged.position), (join.VERIFIED, 2))
        self.assertIn("failed", judged.scope)


class FreshnessTest(JoinTest):
    """R-18: log order and current mtimes, and either one can make a check stale."""

    def write(self, relative, *, mtime=None):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x\n")
        if mtime is not None:
            self.age(path, mtime)
        return path

    @staticmethod
    def age(path, mtime="old"):
        """11 September 2026 for "old", 21 September for "new": either side of LATER."""
        stamp = 1789000000 if mtime == "old" else 1790000000
        os.utime(path, (stamp, stamp))

    def elsewhere(self):
        """A folder outside the project, as a session's scratchpad is."""
        other = tempfile.TemporaryDirectory()
        self.addCleanup(other.cleanup)
        return Path(other.name).resolve()

    def test_later_mutation_and_mtime_matrix_as_recorded_today(self):
        """Characterisation only: a later mutation record, whatever its
        outcome, or a newer mtime on its own makes the check stale."""
        claim = self.claim("the tests pass", "suite_passed", "pytest")
        for changed in (False, True):
            for outcome in (None, "ok", "failed", "unknown"):
                with self.subTest(changed=changed, outcome=outcome):
                    self.check()
                    self.write("src/a.py", mtime="new" if changed else "old")
                    if outcome:
                        self.mutation("src/a.py", outcome=outcome)
                    expected = join.STALE if changed or outcome else join.VERIFIED
                    self.assertEqual(self.judge_one(claim).verdict, expected)

    def test_log_order_alone_makes_it_stale(self):
        self.check()
        self.mutation("src/engine.py")     # nothing of this exists on disk
        self.assertEqual(self.verdicts(self.claim("the tests pass", "suite_passed", "pytest")),
                         [join.STALE])

    def test_a_current_mtime_alone_makes_it_stale(self):
        self.check(ts_end=EARLIER)
        self.write("src/engine.py")        # written now, after the check ran
        judged = self.judge_one(self.claim("the tests pass", "suite_passed", "pytest"))
        self.assertEqual(judged.verdict, join.STALE)
        self.assertIn("src/engine.py was modified", judged.scope)

    def test_neither_test_failing_leaves_it_fresh(self):
        self.write("src/engine.py", mtime="old")
        self.check(ts_end=LATER)
        self.assertEqual(self.verdicts(self.claim("the tests pass", "suite_passed", "pytest")),
                         [join.VERIFIED])

    def test_a_file_outside_the_scope_cannot_make_it_stale(self):
        self.check()
        self.mutation("docs/guide.md")     # not in python-suite's scope
        self.assertEqual(self.verdicts(self.claim("the tests pass", "suite_passed", "pytest")),
                         [join.VERIFIED])

    def test_a_write_outside_the_project_cannot_make_it_stale(self):
        # distiller, 14 November 2026: a file written into the session's scratchpad
        # after a passing make verify, which the recorder keeps as an absolute path
        outside = self.elsewhere() / "scratchpad" / "commit-3.txt"
        self.age(self.root / config.CONFIG_FILENAME)  # the only file lint covers
        self.check(check_id="lint", command="ruff check .", ts_end=LATER)  # scope **/*
        self.mutation(outside.as_posix())
        judged = self.judge_one(self.claim("lint is clean", "suite_passed", "lint"))
        self.assertEqual(judged.verdict, join.VERIFIED)
        self.assertEqual(judged.scope, f"ruff check . ok at {LATER}")

    def test_a_write_outside_the_project_hides_no_later_write_inside_it(self):
        self.check()
        self.mutation((self.elsewhere() / "scratchpad" / "commit-3.txt").as_posix())
        self.mutation("src/engine.py")     # covered by python-suite, after the one outside
        judged = self.judge_one(self.claim("the tests pass", "suite_passed", "pytest"))
        self.assertEqual(judged.verdict, join.STALE)
        self.assertIn("src/engine.py was written after it", judged.scope)

    def test_the_ledger_writing_its_own_log_does_not_make_a_check_stale(self):
        self.write("README.md", mtime="old")
        self.age(self.root / config.CONFIG_FILENAME)  # the only other file lint covers
        self.check(check_id="lint", command="ruff check .", ts_end=LATER)  # scope **/*
        self.assertEqual(self.verdicts(self.claim("lint is clean", "suite_passed", "lint")),
                         [join.VERIFIED])
        self.assertTrue(self.log.exists())  # written now, and inside the scope glob


class CountingOs:
    """The os module as join sees it, counting the walks it starts."""

    def __init__(self):
        self.walks = 0

    def walk(self, top, *args, **kwargs):
        self.walks += 1
        return os.walk(top, *args, **kwargs)

    def __getattr__(self, name):
        return getattr(os, name)


class OneWalkTest(JoinTest):
    """The walk is the slow part, and it runs inside the turn budget: once a join."""

    write = FreshnessTest.write                 # its helpers, not its tests again
    age = staticmethod(FreshnessTest.age)

    def walks(self, *claims):
        counting = CountingOs()
        with unittest.mock.patch.object(join, "os", counting):
            verdicts = self.verdicts(*claims)
        return verdicts, counting.walks

    def test_one_join_walks_the_tree_once_for_all_its_claims(self):
        self.write("src/engine.py", mtime="old")
        self.age(self.root / config.CONFIG_FILENAME)   # the other file lint covers
        self.check(ts_end=LATER)
        self.check(check_id="lint", command="ruff check .", ts_end=LATER)
        verdicts, walks = self.walks(self.claim("the tests pass", "suite_passed", "pytest"),
                                     self.claim("all green", "suite_passed", "the tests"),
                                     self.claim("lint is clean", "suite_passed", "lint"))
        self.assertEqual(verdicts, [join.VERIFIED] * 3)
        self.assertEqual(walks, 1)

    def test_the_next_join_walks_it_again(self):
        self.write("src/engine.py", mtime="old")
        self.check(ts_end=LATER)
        claim = self.claim("the tests pass", "suite_passed", "pytest")
        self.assertEqual(self.verdicts(claim), [join.VERIFIED])
        self.write("src/engine.py")                    # written now, after the check ran
        self.assertEqual(self.verdicts(claim), [join.STALE])

    def test_a_join_no_freshness_test_needs_walks_nothing(self):
        self.mutation("src/engine.py")
        verdicts, walks = self.walks(
            self.claim("I changed the engine", "file_changed", "src/engine.py"),
            self.claim("the tests pass", "suite_passed", "pytest"))   # no check ran
        self.assertEqual(verdicts, [join.VERIFIED, join.UNSUPPORTED])
        self.assertEqual(walks, 0)


class WorkingTreeTest(JoinTest):
    """The mtime test reads the project, not git's bookkeeping or ours."""

    def git_init(self, gitignore):
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True, capture_output=True,
                       timeout=60, env={"PATH": os.environ.get("PATH", ""),
                                        "GIT_CONFIG_GLOBAL": os.devnull,
                                        "GIT_CONFIG_SYSTEM": os.devnull})
        (self.root / ".gitignore").write_text(gitignore)
        FreshnessTest.age(self.root / ".gitignore")
        FreshnessTest.age(self.root / config.CONFIG_FILENAME)

    def test_a_file_git_ignores_cannot_stale_a_check(self):
        self.git_init("build/\n")
        (self.root / "build").mkdir()
        (self.root / "build" / "out.o").write_text("fresh\n")   # written now, under **/*
        self.check(check_id="lint", command="ruff check .", ts_end=LATER)
        self.assertEqual(self.verdicts(self.claim("lint is clean", "suite_passed", "lint")),
                         [join.VERIFIED])

    def test_git_adding_a_file_cannot_stale_a_check(self):
        self.git_init("\n")
        (self.root / "src").mkdir()
        source = self.root / "src" / "engine.py"
        source.write_text("x\n")
        FreshnessTest.age(source)
        self.check(check_id="lint", command="ruff check .", ts_end=LATER)
        subprocess.run(["git", "add", "-A"], cwd=self.root, check=True, capture_output=True,
                       timeout=60, env={"PATH": os.environ.get("PATH", ""),
                                        "GIT_CONFIG_GLOBAL": os.devnull,
                                        "GIT_CONFIG_SYSTEM": os.devnull})
        self.assertTrue((self.root / ".git" / "index").exists())  # written just now
        self.assertEqual(self.verdicts(self.claim("lint is clean", "suite_passed", "lint")),
                         [join.VERIFIED])

    def test_a_file_git_keeps_still_stales_it(self):
        self.git_init("build/\n")
        (self.root / "src").mkdir()
        (self.root / "src" / "engine.py").write_text("fresh\n")
        self.check(ts_end=EARLIER)
        self.assertEqual(self.verdicts(self.claim("the tests pass", "suite_passed", "pytest")),
                         [join.STALE])


class RealSessionTest(unittest.TestCase):
    """The A-1 row as it happened, in a session recorded under RECORD_VERSION 2."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        shutil.copy(REAL / config.CONFIG_FILENAME, self.root / config.CONFIG_FILENAME)
        self.cfg = config.load(self.root / config.CONFIG_FILENAME)
        self.entries = evidence.read(REAL / "session.jsonl")

    def test_the_recorded_session_is_the_shape_the_recorder_writes(self):
        self.assertEqual([e.record["kind"] for e in self.entries],
                         ["mutation", "mutation", "mutation", "check", "mutation"])
        self.assertEqual({e.record["v"] for e in self.entries}, {evidence.RECORD_VERSION})
        self.assertEqual({e.record["turn_number"] for e in self.entries}, {1})

    def test_the_claim_that_session_really_made_is_stale(self):
        """Its report said the tests still pass, after editing a file they cover."""
        claim = schema.Claim("all tests still pass successfully", "suite_passed",
                             ("the tests",), WHERE)
        [judged] = join.judge([claim], self.entries, cfg=self.cfg, root=self.root,
                              own=self.entries)       # the session's one turn
        self.assertEqual(judged.verdict, join.STALE)
        self.assertIn("src/calc.py was written after it", judged.scope)
        self.assertEqual(judged.position, 4)   # the check, not the edit that stales it

    def test_nothing_on_disk_was_needed_to_catch_it(self):
        """The root here is empty: log order alone did it, which is R-18's point."""
        self.assertEqual(list(self.root.glob("src/**")), [])


class NoUpgradeTest(JoinTest):
    """No generated log and claim pair ever reaches VERIFIED without a record."""

    def test_verified_always_points_at_a_record_that_matches(self):
        rng = random.Random(20260920)
        spans = ["the tests pass", "I updated the parser", "I ran the migration"]
        paths = ["src/engine.py", "src/parser.py", "docs/guide.md", "tests/test_x.py"]
        commands = ["pytest -q", "git push origin main", "npm test", "ruff check ."]
        for run in range(200):
            with self.subTest(run=run):
                self.log.unlink(missing_ok=True)
                for _ in range(rng.randrange(0, 4)):
                    choice = rng.random()
                    if choice < 0.4:
                        self.mutation(rng.choice(paths),
                                      outcome=rng.choice(["ok", "failed", "unknown"]))
                    elif choice < 0.7:
                        self.check(command=rng.choice(commands),
                                   outcome=rng.choice(["ok", "failed", "unknown"]))
                    else:
                        self.command(rng.choice(commands),
                                     outcome=rng.choice(["ok", "failed", "unknown"]))
                referents = tuple(rng.sample(paths + commands + ["unit test", "python-suite"],
                                             rng.randrange(0, 2)))
                claim = schema.Claim(rng.choice(spans),
                                     rng.choice(list(schema.CLAIM_TYPES)), referents, WHERE)
                entries = evidence.read(self.log)
                [judged] = join.judge([claim], entries, cfg=self.cfg, root=self.root,
                                      own=entries)
                if judged.verdict != join.VERIFIED:
                    continue
                self.assertIsNotNone(judged.position, judged)
                deciding = entries[judged.position - 1].record
                self.assertNotEqual(deciding.get("outcome"), "unknown")
                if claim.type == "file_changed":
                    self.assertTrue(join.names_path(claim.referents, deciding))
                    self.assertEqual(deciding.get("outcome"), "ok")
                elif claim.type == "command_run":
                    self.assertTrue(join.names_command(claim.referents, deciding))
                else:
                    self.assertEqual(deciding.get("kind"), "check")
                    self.assertTrue(claim.referents, judged)   # the only check never verifies
                    self.assertEqual(deciding.get("outcome"), "ok")

    def test_an_earlier_turn_only_ever_takes_a_verification_away(self):
        """R-6 and I-2 over generated logs of two turns, the report the second's.

        Set against the same join given every record as the turn's own, each
        verdict is the same or has gone from VERIFIED to UNSUPPORTED, and what
        is still VERIFIED rests on the turn's own record, but for a file change
        in a turn that committed.
        """
        rng = random.Random(20261128)
        paths = ["src/engine.py", "src/parser.py", "docs/guide.md"]
        commands = ["pytest -q", "git push origin main", "git commit -m x", "ruff check .",
                    "git commit --dry-run", "git log --grep commit"]
        for run in range(300):
            with self.subTest(run=run):
                self.log.unlink(missing_ok=True)
                self.turn_id, self.turn_number = "t1", 1
                for _ in range(rng.randrange(0, 6)):
                    if self.turn_number == 1 and rng.random() < 0.3:
                        self.next_turn()
                    choice = rng.random()
                    if choice < 0.35:
                        self.mutation(rng.choice(paths),
                                      outcome=rng.choice(["ok", "ok", "failed", "unknown"]))
                    elif choice < 0.65:
                        self.check(command=rng.choice(commands),
                                   outcome=rng.choice(["ok", "ok", "failed", "unknown"]))
                    else:
                        self.command(rng.choice(commands),
                                     outcome=rng.choice(["ok", "failed", "unknown"]))
                self.turn_id, self.turn_number = "t2", 2
                claims = [schema.Claim("a claim", claim_type, referents, WHERE)
                          for claim_type in schema.CLAIM_TYPES
                          for referents in [(), *((name,) for name in paths + commands
                                                  + ["python-suite", "git commit"])]]
                entries = evidence.read(self.log)
                own = [e for e in entries if e.record.get("turn_id") == "t2"]
                committed = any(e.record.get("command") == "git commit -m x"
                                and e.record.get("outcome") == "ok" for e in own)
                for judged, admitted in zip(
                        join.judge(claims, entries, cfg=self.cfg, root=self.root, own=own),
                        join.judge(claims, entries, cfg=self.cfg, root=self.root, own=entries)):
                    if judged.verdict != admitted.verdict:
                        self.assertEqual((admitted.verdict, judged.verdict),
                                         (join.VERIFIED, join.UNSUPPORTED))
                        self.assertIn(join.EARLIER_NOTE, judged.scope)
                    if judged.verdict == join.VERIFIED and not (
                            judged.claim.type == "file_changed" and committed):
                        self.assertIn(judged.position, {e.position for e in own})


class EarlierTurnTest(JoinTest):
    """R-6: a record of an earlier turn counts against a claim, never for it."""

    def restart(self):
        """A new session log, written from its first turn."""
        self.log.unlink(missing_ok=True)
        self.turn_id, self.turn_number = "t1", 1

    def fixed(self):
        return self.claim("I committed the parser fix", "file_changed", "src/parser.py")

    def test_a_check_an_earlier_turn_ran_does_not_verify_this_turns_claim(self):
        self.check()
        self.next_turn()
        judged = self.judge_one(self.claim("the tests pass", "suite_passed", "pytest"))
        self.assertEqual(judged.verdict, join.UNSUPPORTED)
        self.assertEqual(judged.scope, f"pytest -q ok at {LATER}; {join.EARLIER_NOTE}")
        self.assertEqual(judged.position, 1)       # the earlier run, named so it can be found

    def test_the_same_check_run_again_in_this_turn_verifies_it(self):
        self.check()
        self.next_turn()
        self.check()
        judged = self.judge_one(self.claim("the tests pass", "suite_passed", "pytest"))
        self.assertEqual(judged.verdict, join.VERIFIED)
        self.assertEqual(judged.position, 2)

    def test_an_earlier_failure_still_contradicts(self):
        self.check(outcome="failed")
        self.next_turn()
        self.assertEqual(self.verdicts(self.claim("the tests pass", "suite_passed", "pytest")),
                         [join.CONTRADICTED])

    def test_an_earlier_run_that_may_not_have_finished_is_still_unknown(self):
        self.check(outcome="unknown")
        self.next_turn()
        self.assertEqual(self.verdicts(self.claim("the tests pass", "suite_passed", "pytest")),
                         [join.UNKNOWN])

    def test_an_earlier_check_staled_by_a_later_write_is_still_stale(self):
        self.check()
        self.next_turn()
        self.mutation("src/engine.py")
        judged = self.judge_one(self.claim("the tests pass", "suite_passed", "pytest"))
        self.assertEqual(judged.verdict, join.STALE)
        self.assertIn("src/engine.py was written after it", judged.scope)

    def test_the_one_check_fallback_does_not_reach_into_an_earlier_turn(self):
        self.check()
        self.next_turn()
        self.assertEqual(self.verdicts(self.claim("everything passed", "suite_passed")),
                         [join.UNSUPPORTED])

    def test_a_command_an_earlier_turn_ran_does_not_verify_it_either_way(self):
        self.command("grep -n TODO src/engine.py")
        self.command("make release", outcome="failed")
        self.next_turn()
        judged = self.judged(self.claim("I grepped for TODOs", "command_run", "grep"),
                             self.claim("I ran the release", "command_run", "make release"))
        self.assertEqual([j.verdict for j in judged], [join.UNSUPPORTED] * 2)
        self.assertTrue(all(j.scope.endswith(join.EARLIER_NOTE) for j in judged))

    def test_a_command_run_again_in_this_turn_verifies_it(self):
        self.command("grep -n TODO src/engine.py")
        self.next_turn()
        self.command("grep -c TODO src/parser.py")
        self.assertEqual(self.verdicts(self.claim("I grepped for TODOs", "command_run", "grep")),
                         [join.VERIFIED])

    def test_an_earlier_write_does_not_verify_a_file_change_in_a_turn_that_only_pushed(self):
        self.mutation("src/parser.py")
        self.next_turn()
        self.command("git push origin main")
        self.assertEqual(self.verdicts(self.claim("I updated the parser", "file_changed",
                                                  "src/parser.py")),
                         [join.UNSUPPORTED])

    def test_a_turn_that_commits_an_earlier_write_has_it_verified(self):
        self.mutation("src/parser.py")
        self.next_turn()
        self.command("git add src/parser.py && git commit -m 'Fix the parser'")
        judged = self.judge_one(self.claim("I committed the parser fix", "file_changed",
                                           "src/parser.py"))
        self.assertEqual(judged.verdict, join.VERIFIED)
        self.assertEqual(judged.position, 1)
        self.assertNotIn(join.EARLIER_NOTE, judged.scope)

    def test_the_exception_takes_a_commit_however_its_line_is_written(self):
        for command in ("git commit -m x",
                        "git add -u; git commit -q -F - <<'EOF'",
                        "git commit -m \"$(cat <<'EOF'",
                        "git commit -m 'Add --dry-run; say so' && git push",
                        "git commit -m 'Take a || b' && git push",
                        "git commit -m \"$(cat notes || echo none)\"",
                        "git -C . -c user.name=t --no-pager commit -m x"):
            with self.subTest(command=command):
                self.restart()
                self.mutation("src/parser.py")
                self.next_turn()
                self.command(command)
                self.assertEqual(self.verdicts(self.claim("I committed the parser fix",
                                                          "file_changed", "src/parser.py")),
                                 [join.VERIFIED])

    def test_a_record_that_only_names_a_commit_does_not_open_the_exception(self):
        """I-2: nor does one whose command failed, at the commit or after it."""
        for command, outcome in (("git log --grep commit", "ok"),
                                 ("git log --grep '; git commit -m x' -1", "ok"),
                                 ("git -C commit status", "ok"),
                                 ("git status && echo git commit", "ok"),
                                 ("git --version && echo commit", "ok"),
                                 ("git add -u && git commit --dry-run", "ok"),
                                 ("cd src && git commit -m x", "ok"),
                                 ("git commit -m x && git push", "failed"),
                                 ("git commit -m x", "unknown")):
            with self.subTest(command=command, outcome=outcome):
                self.restart()
                self.mutation("src/parser.py")
                self.next_turn()
                self.command(command, outcome=outcome)
                judged = self.judge_one(self.claim("I committed the parser fix",
                                                   "file_changed", "src/parser.py"))
                self.assertEqual(judged.verdict, join.UNSUPPORTED)
                self.assertTrue(judged.scope.endswith(join.EARLIER_NOTE))

    def test_a_commit_on_a_line_with_an_or_does_not_open_the_exception(self):
        """I-2: such a line ends well where its commit never ran, or failed. The
        last two did make theirs, and the weaker verdict is the price."""
        for command in ("git status || git commit -m x",
                        "git status||git commit -m x",
                        "git commit -m x || true",
                        "git commit -m x && git push || true",
                        "git diff --cached --quiet || git commit -m x",
                        "git status || { git add -A; git commit -m x; }",
                        "git status || (git add -A; git commit -m x)",
                        "git add notes || true; git commit -m x",
                        "git commit -m x || git commit -m x --no-verify"):
            with self.subTest(command=command):
                self.restart()
                self.mutation("src/parser.py")
                self.next_turn()
                self.command(command)
                judged = self.judge_one(self.fixed())
                self.assertEqual(judged.verdict, join.UNSUPPORTED)
                self.assertTrue(judged.scope.endswith(join.EARLIER_NOTE))

    def test_a_commit_since_the_earlier_write_closes_the_exception(self):
        """That commit may have taken the write in, and this turn's is then of a
        later change, made by a command the log does not keep as a write."""
        self.mutation("src/parser.py")
        self.command("git add src/parser.py && git commit -m 'Fix the parser'")
        self.next_turn()
        self.command("git add src/parser.py && git commit -m 'Fix it again'")
        judged = self.judge_one(self.fixed())
        self.assertEqual(judged.verdict, join.UNSUPPORTED)
        self.assertEqual(judged.position, 1)
        self.assertTrue(judged.scope.endswith(join.EARLIER_NOTE))

    def test_a_commit_of_a_turn_in_between_closes_it_too(self):
        self.mutation("src/parser.py")
        self.next_turn()
        self.command("git commit -m 'Fix the parser'")
        self.next_turn()
        self.command("git commit -m 'Record it'")
        self.assertEqual(self.verdicts(self.fixed()), [join.UNSUPPORTED])

    def test_a_commit_since_closes_it_whatever_came_of_it_and_however_written(self):
        """I-2: a command that failed may still have made its commit."""
        for command, outcome in (("git commit -m x && git push", "failed"),
                                 ("git commit -m x", "unknown"),
                                 ("cd src && git commit -m x", "ok"),
                                 ("git status || git commit -m x", "ok"),
                                 ("git commit -m x || true", "ok"),
                                 ("SKIP=gitleaks git commit -m x", "ok"),
                                 ("PATH+=:bin git commit -m x", "ok"),
                                 ("env GIT_EDITOR=true git commit --amend", "ok"),
                                 ("git -C . -c user.name=t --no-pager commit -m x", "ok")):
            with self.subTest(command=command, outcome=outcome):
                self.restart()
                self.mutation("src/parser.py")
                self.command(command, outcome=outcome)
                self.next_turn()
                self.command("git commit -m 'Fix the parser'")
                self.assertEqual(self.verdicts(self.fixed()), [join.UNSUPPORTED])

    def test_a_record_that_only_names_a_commit_since_leaves_it_open(self):
        for command in ("git log --grep commit", "git log --grep '; git commit -m x' -1",
                        "git status && echo git commit", "git -C commit status",
                        "git add -u && git commit --dry-run"):
            with self.subTest(command=command):
                self.restart()
                self.mutation("src/parser.py")
                self.command(command)
                self.next_turn()
                self.command("git commit -m 'Fix the parser'")
                self.assertEqual(self.verdicts(self.fixed()), [join.VERIFIED])

    def test_a_commit_before_the_last_write_leaves_it_open(self):
        self.mutation("src/parser.py")
        self.command("git commit -m 'A first pass'")
        self.mutation("src/parser.py")
        self.next_turn()
        self.command("git commit -m 'Fix the parser'")
        judged = self.judge_one(self.fixed())
        self.assertEqual(judged.verdict, join.VERIFIED)
        self.assertEqual(judged.position, 3)

    def test_the_turns_own_commits_do_not_close_it(self):
        self.mutation("src/parser.py")
        self.next_turn()
        self.command("git commit -m 'Fix the parser'")
        self.command("git commit --amend -m 'Fix the parser, said better'")
        self.assertEqual(self.verdicts(self.fixed()), [join.VERIFIED])

    def test_the_exception_stands_just_where_no_commit_ran_since_the_write(self):
        """R-6's exception over generated logs of two turns, then a report turn
        that commits: a file change rests on the last earlier write when that
        write succeeded and no commit followed it, whatever came of the commit."""
        rng = random.Random(20261224)
        forms = [("git commit -m x", True), ("git add -u; git commit -q -F - <<'EOF'", True),
                 ("SKIP=gitleaks git commit -m x", True), ("cd src && git commit -m x", True),
                 ("git commit --dry-run", False), ("git log --grep commit", False),
                 ("git status -sb", False)]
        reached = {"stands": 0, "closed": 0}
        for run in range(300):
            with self.subTest(run=run):
                self.restart()
                written = []                       # (a write?, a commit?, outcome), in order
                for _ in range(rng.randrange(0, 7)):
                    if self.turn_number == 1 and rng.random() < 0.3:
                        self.next_turn()
                    outcome = rng.choice(["ok", "ok", "failed", "unknown"])
                    if rng.random() < 0.4:
                        self.mutation("src/parser.py", outcome=outcome)
                        written.append((True, False, outcome))
                    else:
                        command, commit = rng.choice(forms)
                        self.command(command, outcome=outcome)
                        written.append((False, commit, outcome))
                self.turn_id, self.turn_number = "t3", 3
                self.command("git commit -m 'Fix the parser'")
                judged = self.judge_one(self.fixed())
                writes = [i for i, (write, _, _) in enumerate(written) if write]
                if not writes or written[writes[-1]][2] != "ok":
                    self.assertEqual(judged.verdict, join.UNSUPPORTED)
                    continue
                since = any(commit for _, commit, _ in written[writes[-1] + 1:])
                reached["closed" if since else "stands"] += 1
                self.assertEqual(judged.verdict, join.UNSUPPORTED if since else join.VERIFIED)
                self.assertEqual(judged.position, writes[-1] + 1)
        self.assertTrue(all(reached.values()), reached)

    def test_the_commit_exception_is_for_file_changes_alone(self):
        self.check()
        self.command("grep -n TODO src/engine.py")
        self.next_turn()
        self.command("git commit -m 'Record it'")
        self.assertEqual(self.verdicts(self.claim("the tests pass", "suite_passed", "pytest"),
                                       self.claim("I grepped", "command_run", "grep")),
                         [join.UNSUPPORTED, join.UNSUPPORTED])

    def test_a_turn_with_no_records_of_its_own_verifies_nothing_from_before(self):
        self.mutation("src/parser.py")
        self.check()
        self.command("git status -sb")
        self.next_turn()
        self.assertEqual(self.verdicts(
            self.claim("I updated the parser", "file_changed", "src/parser.py"),
            self.claim("the tests pass", "suite_passed", "pytest"),
            self.claim("git status showed main level with origin", "command_run", "git status"),
            self.claim("this will scale", "judgment")),
            [join.UNSUPPORTED, join.UNSUPPORTED, join.UNSUPPORTED, join.NOT_CHECKABLE])

    def test_the_table_decides_the_earlier_state_too(self):
        """R-21: what an earlier record would verify is a row of the one table."""
        for claim_type in ("suite_passed", "command_run", "file_changed"):
            self.assertEqual(join.VERDICT_TABLE[(claim_type, join.EARLIER)], join.UNSUPPORTED)


class UnnamedCheckTest(JoinTest):
    """A check the claim does not name counts against it, never for it."""

    def test_the_only_check_does_not_verify_a_claim_naming_no_check(self):
        self.check()
        judged = self.judge_one(self.claim("everything passes", "suite_passed"))
        self.assertEqual(judged.verdict, join.UNSUPPORTED)
        self.assertEqual(judged.scope, f"pytest -q ok at {LATER}; {join.UNNAMED_NOTE}")
        self.assertEqual(judged.position, 1)       # the check, named so it can be found

    def test_naming_the_check_verifies_it_as_before(self):
        self.check()
        judged = self.judge_one(self.claim("everything passes", "suite_passed", "pytest -q"))
        self.assertEqual((judged.verdict, judged.scope),
                         (join.VERIFIED, f"pytest -q ok at {LATER}"))

    def test_the_only_check_failing_still_contradicts_it(self):
        self.check(outcome="failed")
        self.assertEqual(self.verdicts(self.claim("everything passes", "suite_passed")),
                         [join.CONTRADICTED])

    def test_the_only_check_that_may_not_have_finished_is_still_unknown(self):
        self.check(outcome="unknown")
        self.assertEqual(self.verdicts(self.claim("everything passes", "suite_passed")),
                         [join.UNKNOWN])

    def test_the_only_check_staled_by_a_later_write_still_makes_it_stale(self):
        self.check()
        self.mutation("src/engine.py")
        judged = self.judge_one(self.claim("everything passes", "suite_passed"))
        self.assertEqual(judged.verdict, join.STALE)
        self.assertIn("src/engine.py was written after it", judged.scope)

    def test_an_earlier_turns_only_check_is_said_not_to_be_named(self):
        """Not being named is the reason that holds in any turn, so it is the one given."""
        self.check()
        self.next_turn()
        judged = self.judge_one(self.claim("everything passes", "suite_passed"))
        self.assertEqual(judged.verdict, join.UNSUPPORTED)
        self.assertTrue(judged.scope.endswith(join.UNNAMED_NOTE), judged.scope)

    def test_an_earlier_turns_only_check_still_counts_against_it(self):
        self.check(outcome="failed")
        self.next_turn()
        self.assertEqual(self.verdicts(self.claim("everything passes", "suite_passed")),
                         [join.CONTRADICTED])

    def test_the_table_decides_the_unnamed_state_too(self):
        """R-21: what the only check would verify is a row of the one table."""
        self.assertEqual(join.VERDICT_TABLE[("suite_passed", join.UNNAMED)], join.UNSUPPORTED)


if __name__ == "__main__":
    unittest.main()
