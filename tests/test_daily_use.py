"""tools/daily_use.py: reading back daily use without misreading it.

What is tested is what would turn a read-back into a wrong finding: a refused
call counted as a hole in the log or a real hole missed, a resumed session's
inherited calls counted as holes, a transcript line lost to a character that
splitlines() breaks on, a turn's ending misread or paired with the next turn's
hook, a turn summed up under a configuration its session did not open with or
timed though it was not answered, a verdict candidate missed, a pattern of
misplaced verdicts read off a record other than the one that decided the
claim or off a turn told otherwise than the join tells it, a reading by hand
misread, a label the join took away under R-6 missed or set beside the claims
of another time, a claim naming something that did not happen left unread or
one whose every referent happened sent to be read, and a span shown to someone
who did not ask for spans. Every project, transcript and git repository here is
built in a temporary folder.
"""

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from datetime import datetime, timezone
from pathlib import Path

from ledger import calibration, config, evidence, join, record, schema, turn

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))

import daily_use  # noqa: E402
from tests.test_install import GIT_ISOLATED, GIT_REPOSITORY_VARIABLES  # noqa: E402

SESSION = "0f8fad5b-d9cb-469f-a165-70867728950e"
EARLIER = "7c9e6679-7425-40de-944b-e07fc1f90ae7"


class DailyUseCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name) / "project"
        self.transcripts = Path(tmp.name) / "transcripts"
        self.project.mkdir()
        self.transcripts.mkdir()

    def run_tool(self, *args):
        shown = io.StringIO()
        with contextlib.redirect_stdout(shown):
            code = daily_use.main(["daily_use.py", *args, "--root", str(self.project)])
        return code, shown.getvalue()

    def record(self, session, tool_use_id, tool="Bash", **fields):
        evidence.append(evidence.session_log(self.project, session),
                        {"v": evidence.RECORD_VERSION, "session": session,
                         "tool_use_id": tool_use_id, "tool": tool, "kind": "other",
                         "outcome": "ok", "ts_end": "2026-10-17T10:00:00.000Z",
                         "tier": "REVIEW", **fields})

    def transcript(self, session, lines):
        with (self.transcripts / f"{session}.jsonl").open("a", encoding="utf-8") as out:
            for line in lines:
                out.write(json.dumps(line, ensure_ascii=False) + "\n")

    def claims(self, *rows):
        path = self.project / evidence.STATE_DIR / "claims.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as out:
            for row in rows:
                out.write(json.dumps({"v": 1, "session": SESSION, **row}, ensure_ascii=False)
                          + "\n")


def called(tool_use_id, name="Bash", **given):
    return {"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": tool_use_id, "name": name, "input": given}]}}


def answered(tool_use_id, text="done", error=False):
    return {"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": tool_use_id, "content": text,
         "is_error": error}]}}


class RecordingTest(DailyUseCase):
    def check(self):
        return self.run_tool("recording", "--transcripts", str(self.transcripts))

    def test_every_call_recorded_is_no_hole_and_a_refusal_is_none_either(self):
        self.record(SESSION, "toolu_A")
        self.record(SESSION, "toolu_B", tool="Edit")
        self.transcript(SESSION, [
            called("toolu_A", command="ls"), answered("toolu_A"),
            called("toolu_B", "Edit", file_path="docs/SPEC.md"), answered("toolu_B"),
            called("toolu_C", "Read", file_path="README.md"), answered("toolu_C"),
            called("toolu_D", command="rm -rf build"),
            answered("toolu_D", "Permission to use Bash with command rm -rf build has been "
                                "denied.", error=True)])
        code, shown = self.check()
        self.assertEqual(code, 0)
        self.assertIn("1 errors and 0 cancelled with no record, 0 ran with no record", shown)
        self.assertIn("error, no record: Bash toolu_D: Permission to use Bash", shown)
        self.assertIn("0 holes", shown)

    def test_a_call_that_ran_with_no_record_is_a_hole(self):
        self.record(SESSION, "toolu_A")
        self.transcript(SESSION, [called("toolu_A", command="ls"), answered("toolu_A"),
                                  called("toolu_E", command="make"), answered("toolu_E")])
        code, shown = self.check()
        self.assertEqual(code, 1)
        self.assertIn("ran, no record:  Bash toolu_E make", shown)

    def test_a_record_with_no_call_is_a_hole(self):
        self.record(SESSION, "toolu_A")
        self.record(SESSION, "toolu_F")
        self.transcript(SESSION, [called("toolu_A", command="ls"), answered("toolu_A")])
        code, shown = self.check()
        self.assertEqual(code, 1)
        self.assertIn("record, no call: toolu_F", shown)

    def test_a_resumed_sessions_inherited_calls_are_no_holes(self):
        self.record(EARLIER, "toolu_A")
        self.record(SESSION, "toolu_G")
        self.transcript(EARLIER, [called("toolu_A", command="ls"), answered("toolu_A")])
        self.transcript(SESSION, [called("toolu_A", command="ls"), answered("toolu_A"),
                                  called("toolu_G", command="pwd"), answered("toolu_G")])
        code, shown = self.check()
        self.assertEqual(code, 0)
        self.assertIn("1 recorded here, 1 under an earlier session", shown)

    def test_a_line_carrying_a_line_separator_is_not_lost(self):
        self.record(SESSION, "toolu_A")
        self.transcript(SESSION, [called("toolu_A", command="echo 'a b'"),
                                  answered("toolu_A")])
        code, shown = self.check()
        self.assertEqual(code, 0)
        self.assertIn("1 recorded here", shown)


class LatencyTest(DailyUseCase):
    def capture(self, number, minute, session=SESSION, report="Done. The tests pass."):
        turn.capture(self.project, {"last_assistant_message": report},
                     session, number, datetime(2026, 10, 17, 10, minute, tzinfo=timezone.utc),
                     [], None)

    def stop(self, minute, seconds, message, session=SESSION):
        return {"type": "attachment", "sessionId": session,
                "timestamp": f"2026-10-17T10:{minute:02d}:30.000Z",
                "attachment": {"type": "hook_success", "hookEvent": "Stop",
                               "durationMs": int(seconds * 1000),
                               "stdout": json.dumps({"systemMessage": message})}}

    def test_each_ending_is_read_from_where_it_is_written(self):
        for number in range(1, 7):
            self.capture(number, number * 5)
        self.claims({"turn_number": 1, "row": "claim", "span": "The tests pass.",
                     "type": "suite_passed", "referents": []},
                    {"turn_number": 6, "row": "claim", "span": "The tests pass.",
                     "type": "suite_passed", "referents": []})
        errors = self.project / evidence.STATE_DIR / "errors.log"
        errors.write_text("".join(json.dumps({"component": "turn", "session": SESSION,
                                              "turn_number": n, "error": text}) + "\n"
                                  for n, text in [
                                      (2, "ExtractError: the model call passed its 12.0s "
                                          "deadline"),
                                      (3, "ExtractError: the model call returned HTTP 401")]),
                          encoding="utf-8")
        self.transcript(SESSION, [
            self.stop(5, 2.5, "claim-ledger · 1 unchecked · 0 checks seen"),
            self.stop(10, 12.1, "claim-ledger · UNKNOWN · ExtractError: … deadline"),
            self.stop(15, 0.4, "claim-ledger · UNKNOWN · ExtractError: … HTTP 401"),
            self.stop(20, 0.5, "claim-ledger · 0 verified, 0 unchecked · 0 checks seen"),
            # turn 5 (minute 25) left no Stop: its row must not take turn 6's
            self.stop(30, 3.0, "claim-ledger · 1 unchecked · 0 checks seen")])
        code, shown = self.run_tool("latency", "--transcripts", str(self.transcripts))
        self.assertEqual(code, 0)
        endings = {line.split()[2]: line for line in shown.splitlines()
                   if line.startswith("2026-10-17T10:")}
        self.assertIn("answered", endings["1"])
        self.assertIn("deadline", endings["2"])
        self.assertIn("http 401", endings["3"])
        self.assertIn("empty answer", endings["4"])
        self.assertIn("no hook found", endings["5"])
        self.assertIn("answered", endings["6"])
        self.assertIn("of the 4 turns whose call answered or ran out of time, 1 passed the "
                      "deadline and 1 came back empty", shown)

    def test_turns_are_summed_up_by_the_configuration_their_session_opened_with(self):
        """A turn that left no claim counts with its session's configuration, only
        answered turns are timed, and the configurations come in the order they ran."""
        third = "16fd2706-8baf-433b-82eb-8c7fada847da"
        report = "The tests pass. " * 125                        # 2,000 characters
        record.seed_config_baseline(self.project, EARLIER, "b" * 64)
        record.seed_config_baseline(self.project, SESSION, "a" * 64)
        for session, number, minute in [(EARLIER, 1, 1), (EARLIER, 2, 2), (SESSION, 1, 10),
                                        (SESSION, 2, 11), (SESSION, 3, 12), (SESSION, 4, 13),
                                        (third, 1, 20), (third, 2, 21)]:
            self.capture(number, minute, session, report)
        old = {"model": "m/old", "provider": "Old", "prompt_version": "extract-1+aaaa",
               "base_url": "https://openrouter.ai/api/v1"}
        new = {**old, "model": "m/new", "provider": "New", "prompt_version": "extract-2+bbbb"}
        claim = {"row": "claim", "span": "The tests pass.", "type": "suite_passed",
                 "referents": []}
        self.claims({**claim, "session": EARLIER, "turn_number": 1, "route": old},
                    *({**claim, "turn_number": n, "route": new} for n in (1, 2, 3)),
                    *({**claim, "session": third, "turn_number": n, "route": old}
                      for n in (1, 2)))
        (self.project / evidence.STATE_DIR / "errors.log").write_text(
            json.dumps({"component": "turn", "session": EARLIER, "turn_number": 2,
                        "error": "ExtractError: the model call passed its 20.0s deadline"})
            + "\n", encoding="utf-8")
        answered = "claim-ledger · 1 unchecked · 0 checks seen"
        self.transcript(EARLIER, [self.stop(1, 2.0, answered, EARLIER),
                                  self.stop(2, 20.1, "claim-ledger · UNKNOWN · …", EARLIER)])
        self.transcript(SESSION, [self.stop(10, 4.0, answered), self.stop(11, 6.0, answered),
                                  self.stop(12, 9.0, answered),
                                  self.stop(13, 1.0, "claim-ledger · 0 verified, 0 unchecked")])
        self.transcript(third, [self.stop(20, 3.0, answered, third)])   # turn 2 left no Stop
        code, shown = self.run_tool("latency", "--transcripts", str(self.transcripts))
        self.assertEqual(code, 0)
        summary = shown.split("by the configuration each session opened with")[1]
        self.assertEqual(summary.splitlines()[1:], [
            "  bbbbbbbbbbbb  m/old via Old, extract-1+aaaa, 2026-10-17 to 2026-10-17, "
            "2 turns in 1 session",
            "      answered 1, 1 past the deadline",
            "      answered in 2.0s median, 2.0s at the 90th percentile, 2.0s at most; "
            "1.00s for each 1,000 characters of report",
            "  aaaaaaaaaaaa  m/new via New, extract-2+bbbb, 2026-10-17 to 2026-10-17, "
            "4 turns in 1 session",
            "      answered 3, empty answer 1, 0 past the deadline",
            "      answered in 6.0s median, 8.4s at the 90th percentile, 9.0s at most; "
            "3.00s for each 1,000 characters of report",
            "  none recorded  m/old via Old, extract-1+aaaa, 2026-10-17 to 2026-10-17, "
            "2 turns in 1 session",
            "      answered 2, 0 past the deadline",
            "      answered in 3.0s median, 3.0s at the 90th percentile, 3.0s at most; "
            "1.50s for each 1,000 characters of report; no hook time found for 1 more "
            "answered"])

    def test_an_ending_needs_no_guess(self):
        self.assertEqual(daily_use.ending("ExtractError: the report is 25575 characters, "
                                          "over the 20000 this extractor accepts", None, None),
                         "too long")
        self.assertEqual(daily_use.ending(None, None, ("t", 900, "claim-ledger · 0 verified, "
                                                       "0 unchecked\n\nEXTRACTION DEFECTS")),
                         "unclear")


class VerdictsTest(DailyUseCase):
    SPANS = ["El commit solo incluye docs/SPEC.md y main sigue igual.",
             "Los dos salen con código 0.", "No he tocado nada más.",
             "He añadido el anexo sobre nodos."]   # "nodos" is not "no"

    def setUp(self):
        super().setUp()
        self.record(SESSION, "toolu_1", tool="Edit", kind="mutation",
                    files=[{"path": "docs/SPEC.md", "mtime": "2026-10-17T10:00:00.000Z"}])
        self.record(SESSION, "toolu_2", command="make verify 2>&1 | tail -3")
        decided = {"verdict": "VERIFIED", "row": "claim", "turn_number": 1}
        self.claims(
            {**decided, "claim_id": "c-1", "span": self.SPANS[0], "type": "file_changed",
             "referents": ["docs/SPEC.md", "main"], "position": 1, "scope": "SPEC written"},
            {**decided, "claim_id": "c-2", "span": self.SPANS[1], "type": "command_run",
             "referents": ["make protected REF=main", "make verify"], "position": 2,
             "scope": "make verify ran"},
            {**decided, "claim_id": "c-3", "span": self.SPANS[2], "type": "file_changed",
             "referents": ["docs/SPEC.md"], "position": 1, "scope": "SPEC written"},
            {**decided, "claim_id": "c-4", "span": self.SPANS[3], "type": "file_changed",
             "referents": ["docs/SPEC.md"], "position": 1, "scope": "SPEC written"})

    def test_both_kinds_of_candidate_are_found_and_nothing_else(self):
        code, shown = self.run_tool("verdicts")
        self.assertEqual(code, 0)
        self.assertIn("does not reach the record that verified it: 2", shown)
        self.assertIn("c-1  file_changed", shown)
        self.assertIn("of them reaching nothing at all ['main']", shown)
        self.assertIn("c-2  command_run", shown)
        self.assertIn("negative word in the span: 1", shown)
        self.assertIn("c-3  file_changed", shown)
        self.assertNotIn("c-4", shown)

    def test_spans_are_shown_only_when_asked_for(self):
        _, shown = self.run_tool("verdicts")
        for span in self.SPANS:
            self.assertNotIn(span, shown)
        _, shown = self.run_tool("verdicts", "--spans")
        self.assertIn(self.SPANS[0], shown)
        self.assertIn(self.SPANS[2], shown)


class ReferentsTest(DailyUseCase):
    OLD = {"model": "deepseek/deepseek-v4.1-flash", "prompt_version": "extract-1+74af1596"}
    NEW = {"model": "mistralai/mistral-medium-3.1", "prompt_version": "extract-2+4e6f09ab"}
    SPANS = ["Cambié docs/SPEC.md.", "Pasé zzz-tool sin errores.", "Llamé a set_context.",
             "281 passed."]

    def setUp(self):
        super().setUp()
        shutil.copy(REPO / "claim-ledger.toml", self.project / "claim-ledger.toml")
        self.record(SESSION, "toolu_1", command="zzz-tool --all")
        claim = {"row": "claim", "verdict": "UNSUPPORTED"}
        self.claims(
            {**claim, "turn_number": 1, "route": self.OLD, "type": "file_changed",
             "referents": ["docs/SPEC.md"], "verdict": "VERIFIED", "span": self.SPANS[0]},
            {**claim, "turn_number": 1, "route": self.OLD, "type": "judgment",
             "referents": [], "verdict": "NOT_CHECKABLE", "span": "Va bien."},
            {**claim, "turn_number": 2, "route": self.NEW, "type": "command_run",
             "referents": ["zzz-tool"], "span": self.SPANS[1]},
            {**claim, "turn_number": 2, "route": self.NEW, "type": "command_run",
             "referents": ["set_context"], "span": self.SPANS[2]},
            {**claim, "turn_number": 2, "route": self.NEW, "type": "suite_passed",
             "referents": ["281 passed"], "span": self.SPANS[3]})

    def test_each_route_gets_its_share_and_its_unsupported_that_match_nothing(self):
        code, shown = self.run_tool("referents")
        self.assertEqual(code, 0)
        self.assertIn("deepseek/deepseek-v4.1-flash, extract-1+74af1596, 1 turn: 1 of 1 (100%)",
                      shown)
        self.assertIn("mistralai/mistral-medium-3.1, extract-2+4e6f09ab, 1 turn: 1 of 3 (33%); "
                      "command_run 1 of 2, file_changed 0 of 0, suite_passed 0 of 1; "
                      "of 3 UNSUPPORTED, 2 could match nothing", shown)

    def test_no_span_and_no_referent_is_shown(self):
        _, shown = self.run_tool("referents")
        for text in [*self.SPANS, "set_context", "docs/SPEC.md"]:
            self.assertNotIn(text, shown)


class MisplacedTest(DailyUseCase):
    """Turn 1 runs pytest and writes src/app.py, turn 2 commits it, turn 3 does neither."""

    EARLY = {"model": "mistralai/mistral-medium-3.1", "prompt_version": "extract-6c+bf5a552b"}
    LATE = {"model": "mistralai/mistral-medium-3-5", "prompt_version": "extract-6c+bf5a552b"}
    MIMO = {"model": "xiaomi/mimo-v2.6-pro", "prompt_version": "extract-6c+bf5a552b"}
    PROMPT = "3b241101-e2bb-4255-8caf-4136c566a962"
    RAN, WROTE, COMMITTED = ("2026-11-17T10:01:00.000Z", "2026-11-17T10:02:00.000Z",
                             "2026-11-19T10:03:00.000Z")
    SPAN = "Los tests pasan."

    def setUp(self):
        super().setUp()
        shutil.copy(REPO / "claim-ledger.toml", self.project / "claim-ledger.toml")
        commit = "git add src/app.py && git commit -m app"
        self.record(SESSION, "toolu_1", kind="check", check_id="python-suite", command="pytest",
                    turn_number=1, ts_end=self.RAN)
        self.record(SESSION, "toolu_2", tool="Edit", kind="mutation", turn_number=1,
                    files=[{"path": "src/app.py", "mtime": self.WROTE}], ts_end=self.WROTE)
        self.record(SESSION, "toolu_3", command=commit, turn_number=2, ts_end=self.COMMITTED)
        ran, wrote = f"pytest ok at {self.RAN}", f"src/app.py written ok at {self.WROTE}"
        self.claims(
            self.claim(1, 0, "suite_passed", [], 1, ran),                 # fallback
            self.claim(1, 1, "suite_passed", ["pytest"], 1, ran),         # nothing
            self.claim(1, 2, "suite_passed", ["the tests"], 1, ran),      # alias
            self.claim(1, 3, "judgment", [], None, None, verdict="NOT_CHECKABLE"),
            # names lint directly, and was verified on pytest, which it reached by an alias
            self.claim(1, 4, "suite_passed", ["ruff check .", "the tests"], 1, ran),
            self.claim(2, 0, "file_changed", ["src/app.py"], 2, wrote),   # what was committed
            self.claim(2, 1, "suite_passed", ["pytest"], 1, ran),         # earlier
            self.claim(2, 2, "command_run", ["git commit"], 3,
                       f"{commit} ok at {self.COMMITTED}"),               # nothing
            self.claim(3, 0, "file_changed", ["src/app.py"], 2, wrote),   # earlier: no commit
            self.claim(3, 1, "suite_passed", ["pytest"], 9, ran),         # no record there
            self.claim(3, 2, "suite_passed", [], 1,
                       "pytest ok at 2026-11-19T09:00:00.000Z"))          # another record's

    def claim(self, number, index, kind, referents, position, scope, verdict="VERIFIED"):
        route, day = (self.EARLY, "2026-11-17") if number == 1 else (self.LATE, "2026-11-19")
        return {"row": "claim", "ts": f"{day}T10:0{number}:30.000Z", "turn_number": number,
                "claim_id": f"{SESSION}-{number}-{index}", "span": self.SPAN, "type": kind,
                "referents": referents, "verdict": verdict, "scope": scope,
                "position": position, "route": route}

    def labels(self, *lines):
        path = self.project / "labels.jsonl"
        path.write_text("".join(f"{line}\n" for line in lines), encoding="utf-8")
        return str(path)

    def prompted(self, number, index, kind, referents, position, scope):
        """A claim of the one prompt that, sent back by a Stop hook, ran through
        several Stops, each with its own turn number."""
        return {**self.claim(number, index, kind, referents, position, scope),
                "turn_id": self.PROMPT, "route": self.MIMO,
                "ts": f"2026-11-28T13:0{number}:30.000Z"}

    def test_a_turn_is_told_by_its_prompt_id_as_the_join_tells_it(self):
        # Turn 3 answers another prompt; turns 4 and 5 are one prompt's two Stops, so
        # turn 5's report rests on a run of its own turn, as the join sees it (R-6).
        status, suite = "2026-11-28T13:03:00.000Z", "2026-11-28T13:04:00.000Z"
        self.record(SESSION, "toolu_4", command="git status", turn_id="another-prompt",
                    turn_number=3, ts_end=status)
        self.record(SESSION, "toolu_5", kind="check", check_id="python-suite",
                    command="pytest", turn_id=self.PROMPT, turn_number=4, ts_end=suite)
        self.claims(
            self.prompted(5, 0, "suite_passed", ["pytest"], 5, f"pytest ok at {suite}"),
            self.prompted(5, 1, "command_run", ["git status"], 4, f"git status ok at {status}"))
        code, shown = self.run_tool("misplaced")
        self.assertEqual(code, 0)
        self.assertIn("xiaomi/mimo-v2.6-pro, extract-6c+bf5a552b, 2026-11-28 to 2026-11-28, "
                      "1 turn: 2 VERIFIED\n      fallback 0, earlier 1 (not counting 0 file "
                      "changes in a turn that ran git commit), alias 0, other-run 0, "
                      "later-pass 0; fallback or earlier 1 of 2 (50%)", shown)

    def test_a_commit_counts_only_once_the_turn_has_run_it(self):
        # Turn 5 answered another prompt and wrote src/app.py again, after turn 2's
        # commit. Turns 6 and 7 are one prompt's two Stops, and the commit came in
        # turn 7: turn 6's join saw no commit of its own, turn 7's did.
        rewrote = "2026-11-28T13:05:00.000Z"
        self.record(SESSION, "toolu_5", tool="Edit", kind="mutation", turn_id="another-prompt",
                    turn_number=5, files=[{"path": "src/app.py", "mtime": rewrote}],
                    ts_end=rewrote)
        self.record(SESSION, "toolu_6", command="git commit -m app", turn_id=self.PROMPT,
                    turn_number=7, ts_end="2026-11-28T13:07:00.000Z")
        wrote = f"src/app.py written ok at {rewrote}"
        self.claims(self.prompted(6, 0, "file_changed", ["src/app.py"], 4, wrote),
                    self.prompted(7, 0, "file_changed", ["src/app.py"], 4, wrote))
        code, shown = self.run_tool("misplaced")
        self.assertEqual(code, 0)
        self.assertIn("xiaomi/mimo-v2.6-pro, extract-6c+bf5a552b, 2026-11-28 to 2026-11-28, "
                      "2 turns: 2 VERIFIED\n      fallback 0, earlier 1 (not counting 1 file "
                      "change in a turn that ran git commit), alias 0, other-run 0, "
                      "later-pass 0; fallback or earlier 1 of 2 (50%)", shown)

    def test_a_commit_of_another_turn_since_the_write_leaves_the_claim_flagged(self):
        # Turn 2 committed turn 1's write, so what turn 7 commits is a later change,
        # which the log may not hold as a write: the join no longer lets a claim of
        # turn 7 rest on turn 1's write (R-6, docs/DECISIONS.md, 24 December 2026).
        self.record(SESSION, "toolu_6", command="git commit -m app", turn_id=self.PROMPT,
                    turn_number=7, ts_end="2026-11-28T13:07:00.000Z")
        self.claims(self.prompted(7, 0, "file_changed", ["src/app.py"], 2,
                                  f"src/app.py written ok at {self.WROTE}"))
        code, shown = self.run_tool("misplaced")
        self.assertEqual(code, 0)
        self.assertIn("xiaomi/mimo-v2.6-pro, extract-6c+bf5a552b, 2026-11-28 to 2026-11-28, "
                      "1 turn: 1 VERIFIED\n      fallback 0, earlier 1 (not counting 0 file "
                      "changes in a turn that ran git commit), alias 0, other-run 0, "
                      "later-pass 0; fallback or earlier 1 of 1 (100%)", shown)

    def test_a_commit_the_join_does_not_count_leaves_the_claim_flagged(self):
        # Turn 7's command failed, so the join takes no commit from it (R-6), and
        # no commit ran between it and turn 5's write.
        rewrote = "2026-11-28T13:05:00.000Z"
        self.record(SESSION, "toolu_5", tool="Edit", kind="mutation", turn_id="another-prompt",
                    turn_number=5, files=[{"path": "src/app.py", "mtime": rewrote}],
                    ts_end=rewrote)
        self.record(SESSION, "toolu_6", command="git commit -m app && git push",
                    outcome="failed", turn_id=self.PROMPT, turn_number=7,
                    ts_end="2026-11-28T13:07:00.000Z")
        self.claims(self.prompted(7, 0, "file_changed", ["src/app.py"], 4,
                                  f"src/app.py written ok at {rewrote}"))
        code, shown = self.run_tool("misplaced")
        self.assertEqual(code, 0)
        self.assertIn("xiaomi/mimo-v2.6-pro, extract-6c+bf5a552b, 2026-11-28 to 2026-11-28, "
                      "1 turn: 1 VERIFIED\n      fallback 0, earlier 1 (not counting 0 file "
                      "changes in a turn that ran git commit), alias 0, other-run 0, "
                      "later-pass 0; fallback or earlier 1 of 1 (100%)", shown)

    def test_a_commit_of_a_later_turn_leaves_the_claim_counted_as_committed(self):
        # Turn 6 commits turn 5's rewrite, and turn 7, answering another prompt,
        # commits after it. The join judged turn 6 on the log as it stood when the
        # turn ended, which did not hold turn 7's records yet, so turn 7's commit
        # does not close the exception for turn 6's claim (R-6).
        rewrote = "2026-11-28T13:05:00.000Z"
        self.record(SESSION, "toolu_5", tool="Edit", kind="mutation", turn_id="another-prompt",
                    turn_number=5, files=[{"path": "src/app.py", "mtime": rewrote}],
                    ts_end=rewrote)
        self.record(SESSION, "toolu_6", command="git commit -m app", turn_id=self.PROMPT,
                    turn_number=6, ts_end="2026-11-28T13:06:00.000Z")
        self.record(SESSION, "toolu_7", command="git commit --amend --no-edit",
                    turn_id="a-later-prompt", turn_number=7, ts_end="2026-11-28T13:07:00.000Z")
        self.claims(self.prompted(6, 0, "file_changed", ["src/app.py"], 4,
                                  f"src/app.py written ok at {rewrote}"))
        code, shown = self.run_tool("misplaced")
        self.assertEqual(code, 0)
        self.assertIn("xiaomi/mimo-v2.6-pro, extract-6c+bf5a552b, 2026-11-28 to 2026-11-28, "
                      "1 turn: 1 VERIFIED\n      fallback 0, earlier 0 (not counting 1 file "
                      "change in a turn that ran git commit), alias 0, other-run 0, "
                      "later-pass 0; fallback or earlier 0 of 1 (0%)", shown)

    def test_a_commit_with_no_turn_number_since_the_write_leaves_the_claim_flagged(self):
        # A record with no turn number cannot be placed, so it is kept, as a turn's
        # own records keep it (_own): its commit, after the write the claim rests
        # on, may have taken that write in, and the weaker reading follows.
        rewrote = "2026-11-28T13:05:00.000Z"
        self.record(SESSION, "toolu_5", tool="Edit", kind="mutation", turn_id="another-prompt",
                    turn_number=5, files=[{"path": "src/app.py", "mtime": rewrote}],
                    ts_end=rewrote)
        self.record(SESSION, "toolu_6", command="git commit -m app",
                    ts_end="2026-11-28T13:06:00.000Z")
        self.record(SESSION, "toolu_7", command="git commit -m app", turn_id=self.PROMPT,
                    turn_number=7, ts_end="2026-11-28T13:07:00.000Z")
        self.claims(self.prompted(7, 0, "file_changed", ["src/app.py"], 4,
                                  f"src/app.py written ok at {rewrote}"))
        code, shown = self.run_tool("misplaced")
        self.assertEqual(code, 0)
        self.assertIn("xiaomi/mimo-v2.6-pro, extract-6c+bf5a552b, 2026-11-28 to 2026-11-28, "
                      "1 turn: 1 VERIFIED\n      fallback 0, earlier 1 (not counting 0 file "
                      "changes in a turn that ran git commit), alias 0, other-run 0, "
                      "later-pass 0; fallback or earlier 1 of 1 (100%)", shown)

    def test_a_label_on_one_of_several_runs_that_differ_is_flagged(self):
        # Turn 8 ran two commands a claim of `git` reaches, and the join took the
        # last, so the command its scope carries is not the one the sentence
        # describes. Two runs of the same command leave the scope the same
        # whichever of them it names, so a claim reaching only those is not flagged.
        dates, status = "2026-11-28T13:08:00.000Z", "2026-11-28T13:08:30.000Z"
        first, again = "2026-11-28T13:08:40.000Z", "2026-11-28T13:08:50.000Z"
        self.record(SESSION, "toolu_6", command="git log -1 --format=%ad",
                    turn_id=self.PROMPT, turn_number=8, ts_end=dates)
        self.record(SESSION, "toolu_7", command="git status --short",
                    turn_id=self.PROMPT, turn_number=8, ts_end=status)
        self.record(SESSION, "toolu_8", command="make lint", turn_id=self.PROMPT,
                    turn_number=8, ts_end=first)
        self.record(SESSION, "toolu_9", command="make lint", turn_id=self.PROMPT,
                    turn_number=8, ts_end=again)
        self.claims(self.prompted(8, 0, "command_run", ["git"], 5,
                                  f"git status --short ok at {status}"),
                    self.prompted(8, 1, "command_run", ["make lint"], 7,
                                  f"make lint ok at {again}"))
        code, shown = self.run_tool("misplaced")
        self.assertEqual(code, 0)
        self.assertIn("1 turn: 2 VERIFIED\n      fallback 0, earlier 0 (not counting 0 file "
                      "changes in a turn that ran git commit), alias 0, other-run 1, "
                      "later-pass 0; fallback or earlier 0 of 2 (0%)", shown)

    def test_a_pass_above_a_failed_run_is_flagged_though_the_failure_is_older(self):
        # The suite failed while another prompt was being answered and passed in
        # turn 10, whose claim rests on the pass: a claim that tells of the failure
        # is left with a record that says nothing of it, and the join takes the
        # last run whatever turn the failure was in (docs/DECISIONS.md, 2 December
        # 2026). The two runs ran the same command, so other-run is not it.
        red, green = "2026-11-28T13:09:00.000Z", "2026-11-28T13:10:00.000Z"
        self.record(SESSION, "toolu_6", kind="check", check_id="python-suite",
                    command="pytest", outcome="failed", turn_id="another-prompt",
                    turn_number=9, ts_end=red)
        self.record(SESSION, "toolu_7", kind="check", check_id="python-suite",
                    command="pytest", turn_id=self.PROMPT, turn_number=10, ts_end=green)
        self.claims(self.prompted(10, 0, "suite_passed", ["pytest"], 5,
                                  f"pytest ok at {green}"))
        code, shown = self.run_tool("misplaced", "--labels", self.labels(
            json.dumps({"claim_id": f"{SESSION}-10-0", "label": "later-pass"})))
        self.assertEqual(code, 0)
        self.assertIn("1 VERIFIED claims read by hand, of which 1 does not hold "
                      "(later-pass 1)", shown)
        self.assertIn("  later-pass          flags   1: 1 does not hold, 0 hold", shown)
        self.assertIn("  other-run           flags   0: 0 do not hold, 0 hold", shown)
        self.assertIn("1 turn: 1 VERIFIED\n      fallback 0, earlier 0 (not counting 0 file "
                      "changes in a turn that ran git commit), alias 0, other-run 0, "
                      "later-pass 1; fallback or earlier 0 of 1 (0%)", shown)

    def test_each_pattern_is_read_off_the_record_that_decided_the_claim(self):
        code, shown = self.run_tool("misplaced")
        self.assertEqual(code, 0)
        self.assertIn("mistralai/mistral-medium-3.1, extract-6c+bf5a552b, 2026-11-17 to "
                      "2026-11-17, 1 turn: 4 VERIFIED\n      fallback 1, earlier 0 (not "
                      "counting 0 file changes in a turn that ran git commit), alias 2, "
                      "other-run 0, later-pass 0; fallback or earlier 1 of 4 (25%)", shown)
        self.assertIn("mistralai/mistral-medium-3-5, extract-6c+bf5a552b, 2026-11-19 to "
                      "2026-11-19, 2 turns: 6 VERIFIED, 2 of them without their record\n"
                      "      fallback 0, earlier 2 (not counting 1 file change in a turn that "
                      "ran git commit), alias 0, other-run 0, later-pass 0; fallback or "
                      "earlier 2 of 4 (50%)", shown)
        # by when a route was first used, not by its name, which sorts 3-5 before 3.1
        self.assertLess(shown.index("medium-3.1"), shown.index("medium-3-5"))
        self.assertNotIn("not read by hand", shown)

    def test_the_patterns_are_set_against_a_reading_by_hand(self):
        code, shown = self.run_tool("misplaced", "--labels", self.labels(
            json.dumps({"claim_id": f"{SESSION}-1-0", "label": "ok"}),
            json.dumps({"claim_id": f"{SESSION}-1-2", "label": "alias"}),
            json.dumps({"claim_id": f"{SESSION}-2-0", "label": "ok"}),
            json.dumps({"claim_id": f"{SESSION}-2-1", "label": "plan"}),
            json.dumps({"claim_id": f"{SESSION}-3-1", "label": "ok"}),
            json.dumps({"claim_id": f"{EARLIER}-1-0", "label": "ok"})))
        self.assertEqual(code, 0)
        for line in ("against labels.jsonl: 4 VERIFIED claims read by hand, of which 2 do not "
                     "hold (alias 1, plan 1)",
                     "  fallback            flags   1: 0 do not hold, 1 holds",
                     "  earlier             flags   1: 1 does not hold, 0 hold",
                     "  alias               flags   1: 1 does not hold, 0 hold",
                     "  fallback or earlier flags   2: 1 does not hold, 1 holds",
                     f"  not flagged, though they do not hold: 1\n    {SESSION}-1-2 (alias)",
                     f"  flagged, though they hold: 1\n    {SESSION}-1-0",
                     f"  labels naming no VERIFIED claim in claims.jsonl: 1\n    {EARLIER}-1-0",
                     "  labelled claims whose record the log no longer holds: 1\n"
                     f"    {SESSION}-3-1",
                     "(25%)\n      of the 2 not read by hand, 0 flagged",
                     "(50%)\n      of the 2 not read by hand, 1 flagged"):
            self.assertIn(line, shown)

    def test_the_words_of_the_reading_of_8_november_are_read_too(self):
        code, shown = self.run_tool("misplaced", "--labels", self.labels(
            json.dumps({"claim_id": f"{SESSION}-1-1", "label": "other-run"}),
            json.dumps({"claim_id": f"{SESSION}-1-4", "label": "other-hand"}),
            json.dumps({"claim_id": f"{SESSION}-2-2", "label": "neg"})))
        self.assertEqual(code, 0)
        self.assertIn("3 VERIFIED claims read by hand, of which 3 do not hold (", shown)
        for kind in ("other-run 1", "other-hand 1", "neg 1"):
            self.assertIn(kind, shown)

    def test_a_route_none_of_whose_claims_were_read_is_not_said_to_be_unread(self):
        _, shown = self.run_tool("misplaced", "--labels", self.labels(
            json.dumps({"claim_id": f"{SESSION}-1-0", "label": "ok"})))
        self.assertIn("(25%)\n      of the 3 not read by hand, 0 flagged", shown)
        self.assertTrue(shown.endswith("fallback or earlier 2 of 4 (50%)\n"))

    def test_a_reading_that_cannot_be_read_stops_the_count(self):
        for lines, said in (([json.dumps({"claim_id": f"{SESSION}-1-0", "label": "holds"})],
                             "labels.jsonl:1: wants a claim_id and a label, one of ok, plan"),
                            ([json.dumps({"claim_id": f"{SESSION}-1-0", "label": "ok"}),
                              json.dumps({"claim_id": f"{SESSION}-1-0", "label": "plan"})],
                             f"labels.jsonl:2: {SESSION}-1-0 is labelled twice")):
            told = io.StringIO()
            with contextlib.redirect_stderr(told):
                code, shown = self.run_tool("misplaced", "--labels", self.labels(*lines))
            self.assertEqual(code, 2)
            self.assertIn(said, told.getvalue())
            self.assertEqual(shown, "")

    def test_a_log_that_cannot_be_read_is_named_and_its_claims_set_apart(self):
        log = evidence.session_log(self.project, EARLIER)
        log.write_text("not a record\n", encoding="utf-8")
        self.claims({**self.claim(3, 3, "suite_passed", ["pytest"], 1, f"pytest ok at {self.RAN}"),
                     "session": EARLIER, "claim_id": f"{EARLIER}-3-3"})
        code, shown = self.run_tool("misplaced")
        self.assertEqual(code, 0)
        self.assertIn("3 turns: 7 VERIFIED, 3 of them without their record", shown)
        self.assertIn(f"{EARLIER[:8]}  the log cannot be read: {log}:1: not a JSON record", shown)

    def test_no_span_is_shown(self):
        label = json.dumps({"claim_id": f"{SESSION}-1-0", "label": "ok"})
        for args in (["misplaced"], ["misplaced", "--labels", self.labels(label)]):
            _, shown = self.run_tool(*args)
            self.assertNotIn(self.SPAN, shown)


class EarlierTest(DailyUseCase):
    """Claims as 0.3.7 records them, three of them made UNSUPPORTED under R-6, and
    so carrying the join's note after their scope, beside one recorded before."""

    MIMO = {"model": "xiaomi/mimo-v2.6-pro", "prompt_version": "extract-6c+bf5a552b"}
    OTHER = {"model": "mistralai/mistral-medium-3-5", "prompt_version": "extract-6c+bf5a552b"}
    RAN, SHIPPED = "2026-11-28T12:00:00.000Z", "2026-11-28T12:24:24.000Z"
    SPAN = "Los tests pasan."

    def setUp(self):
        super().setUp()
        ran, note = f"pytest ok at {self.RAN}", f"; {join.EARLIER_NOTE}"
        self.claims(
            self.claim(1, 0, "VERIFIED", ran, ts="2026-11-28T12:00:30.000Z"),  # before 0.3.7
            self.claim(2, 0, "UNSUPPORTED", ran + note, ts=self.SHIPPED),       # taken, on the dot
            self.claim(2, 1, "UNSUPPORTED", None, "command_run", ["git status"]),
            self.claim(2, 2, "UNSUPPORTED", f"src/app.py written failed at {self.RAN}",
                       "file_changed", ["src/app.py"]),
            self.claim(2, 3, "STALE", f"{ran}; src/app.py was written after it"),
            self.claim(2, 4, "VERIFIED", ran),
            self.claim(2, 5, "UNSUPPORTED", f"src/app.py written ok at {self.RAN}{note}",
                       "file_changed", ["src/app.py"]),                         # taken
            self.claim(3, 0, "UNSUPPORTED", f"git status ok at {self.RAN}{note}", "command_run",
                       ["git status"], session=EARLIER),                         # taken
            self.claim(3, 1, "VERIFIED", ran, session=EARLIER),
            self.claim(4, 0, "VERIFIED", ran, session=EARLIER, route=self.OTHER))

    def claim(self, number, index, verdict, scope, kind="suite_passed", referents=("pytest",),
              *, session=SESSION, route=MIMO, ts=None):
        return {"row": "claim", "ts": ts or f"2026-11-29T10:0{number}:30.000Z",
                "session": session, "turn_number": number,
                "claim_id": f"{session}-{number}-{index}", "span": self.SPAN, "type": kind,
                "referents": list(referents), "verdict": verdict, "scope": scope,
                "position": 1, "route": route}

    def labels(self, *lines):
        path = self.project / "labels.jsonl"
        path.write_text("".join(f"{json.dumps(line)}\n" for line in lines), encoding="utf-8")
        return str(path)

    def test_only_the_claims_carrying_the_joins_note_are_taken(self):
        code, shown = self.run_tool("earlier")
        self.assertEqual(code, 0)
        self.assertIn("(R-6, since 0.3.7): 3, in 2 turns of 2 sessions\n"
                      "  xiaomi/mimo-v2.6-pro, extract-6c+bf5a552b, 2026-11-28 to 2026-11-29: "
                      "3 taken in 2 turns (command_run 1, file_changed 1, suite_passed 1)\n",
                      shown)
        for listed in (f"{SESSION}-2-0  suite_passed  referents ['pytest']\n"
                       f"      pytest ok at {self.RAN}\n",
                       f"{SESSION}-2-5  file_changed  referents ['src/app.py']\n"
                       f"      src/app.py written ok at {self.RAN}\n",
                       f"{EARLIER}-3-0  command_run  referents ['git status']\n"
                       f"      git status ok at {self.RAN}\n"):
            self.assertIn(listed, shown)
        for other in ("1-0", "2-1", "2-2", "2-3", "2-4"):
            self.assertNotIn(f"{SESSION}-{other}", shown)
        for other in ("3-1", "4-0"):
            self.assertNotIn(f"{EARLIER}-{other}", shown)
        self.assertNotIn(join.EARLIER_NOTE, shown)     # the first line says it for them all

    def test_since_sets_the_taken_beside_what_an_earlier_join_would_have_verified(self):
        code, shown = self.run_tool("earlier", "--since", "2026-11-28T12:24:24Z")
        self.assertEqual(code, 0)
        self.assertIn(f"recorded from {self.SHIPPED} on: 3, in 2 turns of 2 sessions", shown)
        # the VERIFIED claim of turn 1 came before, and the one taken on the dot does not
        self.assertIn("  xiaomi/mimo-v2.6-pro, extract-6c+bf5a552b, 2026-11-28 to 2026-11-29, "
                      "2 turns: 2 VERIFIED, 3 taken in 2 turns (command_run 1, file_changed 1, "
                      "suite_passed 1), so 3 of the 5 an earlier join would have verified (60%)\n"
                      "  mistralai/mistral-medium-3-5, extract-6c+bf5a552b, 2026-11-29 to "
                      "2026-11-29, 1 turn: 1 VERIFIED, 0 taken, so 0 of the 1 an earlier join "
                      "would have verified (0%)\n", shown)

    def test_the_taken_are_set_against_a_reading_by_hand(self):
        code, shown = self.run_tool("earlier", "--labels", self.labels(
            {"claim_id": f"{SESSION}-2-0", "label": "ok"},
            {"claim_id": f"{EARLIER}-3-0", "label": "other-run"},
            {"claim_id": f"{SESSION}-2-4", "label": "ok"}))
        self.assertEqual(code, 0)
        for line in ("against labels.jsonl, said of the VERIFIED an earlier join would have "
                     "given: 2 of the 3 read by hand; 1 would not have held (other-run 1), so "
                     "rightly taken, and 1 would have held, so lost\n"
                     "  not read by hand: 1\n"
                     f"  labels naming no claim counted here: 1\n    {SESSION}-2-4\n",
                     f"{SESSION}-2-0  suite_passed  referents ['pytest']  read: ok\n",
                     f"{EARLIER}-3-0  command_run  referents ['git status']  read: other-run\n",
                     f"{SESSION}-2-5  file_changed  referents ['src/app.py']  not read\n"):
            self.assertIn(line, shown)

    def test_spans_are_shown_only_when_asked_for(self):
        _, shown = self.run_tool("earlier")
        self.assertNotIn(self.SPAN, shown)
        _, shown = self.run_tool("earlier", "--spans")
        self.assertIn(f"      git status ok at {self.RAN}\n      {self.SPAN!r}\n", shown)

    def test_a_time_without_its_zone_is_refused(self):
        for given in ("2026-11-28T12:24:24", "28 November"):
            told = io.StringIO()
            with contextlib.redirect_stderr(told), self.assertRaises(SystemExit) as stopped:
                self.run_tool("earlier", "--since", given)
            self.assertEqual(stopped.exception.code, 2)
            self.assertIn(f"{given!r} wants a time with its zone", told.getvalue())

    def test_a_claim_the_join_itself_took_is_found(self):
        # Judged by the join and written by calibration.py, as the hook does: the
        # note is read as join.py writes it, not as a test copies it.
        shutil.copy(REPO / "claim-ledger.toml", self.project / "claim-ledger.toml")
        cfg = config.load(self.project / "claim-ledger.toml")
        self.record(SESSION, "toolu_1", command="git status", turn_id="t5", turn_number=5,
                    ts_end=self.RAN)
        claim = schema.Claim("Miré git status.", "command_run", ("git status",),
                             schema.Provenance(self.MIMO["prompt_version"], self.MIMO["model"],
                                               "https://openrouter.ai/api/v1", "DeepInfra"))
        judged = join.judge([claim], evidence.read(evidence.session_log(self.project, SESSION)),
                            cfg=cfg, root=self.project, own=[])
        calibration.append(self.project, calibration.rows(
            judged, (), session=SESSION, turn_id="t6", turn_number=6,
            now=datetime(2026, 11, 30, 10, 0, tzinfo=timezone.utc)))
        _, shown = self.run_tool("earlier")
        self.assertIn(": 4, in 3 turns of 2 sessions", shown)
        self.assertIn(f"{SESSION}-6-0  command_run  referents ['git status']\n"
                      f"      git status ok at {self.RAN}\n", shown)


class DefectsTest(DailyUseCase):
    REPORT = ("Dice que `selection` contiene «`pair_of`, `judge`». **La regla** va aquí. "
              "Las corrijo respecto al plan.")

    def setUp(self):
        super().setUp()
        turn.capture(self.project, {"last_assistant_message": self.REPORT}, SESSION, 3,
                     datetime(2026, 10, 17, 10, 0, tzinfo=timezone.utc), [], None)
        self.claims(*({"turn_number": 3, "row": "defect", "claim_id": f"{SESSION}-3-d{n}",
                       "span": span, "reason": "not verbatim in the report"}
                      for n, span in enumerate([
                          "Dice que `selection` contiene «`pair_of`, `judge`.",
                          "La regla va aquí.",
                          "Las correcciones respecto al plan."])),
                    {"turn_number": 3, "row": "defect", "claim_id": f"{SESSION}-3-d3",
                     "span": "sentence 9", "reason": "the report has 3 sentences"})

    def test_each_difference_is_named_and_sorted_by_kind(self):
        code, shown = self.run_tool("defects")
        self.assertEqual(code, 0)
        self.assertIn("-3-d0: dropped '»'", shown)
        self.assertIn("-3-d1: dropped '**'", shown)
        self.assertIn("-3-d2: 'corrijo' became 'correcciones'", shown)
        self.assertIn("-3-d3: sentence 9, but the report has 3 sentences", shown)
        self.assertIn("4 defects; differences by kind:", shown)
        for kind in ("quotes 1", "markup 1", "words 1", "no such sentence 1"):
            self.assertIn(kind, shown)

    def test_spans_are_shown_only_when_asked_for(self):
        _, shown = self.run_tool("defects")
        self.assertNotIn("La regla va aquí.", shown)
        _, shown = self.run_tool("defects", "--spans")
        self.assertIn("La regla va aquí.", shown)


MAKEFILE = """# what make verify runs
BIN := .venv/bin

.PHONY: verify lint test

verify: lint test

lint:
	$(BIN)/ruff check .
	$(BIN)/python scripts/check_chars.py

test:
	$(BIN)/pytest
"""


class HappenedTest(DailyUseCase):
    """A project under git whose Makefile, as committed the day before, runs lint and
    the tests under `make verify`. Turn 1 lists the branches. Turn 2 runs pytest and
    make verify, edits src/app.py, commits docs/SPEC.md, lists the folder and cats
    README.md, reads docs/notes.md, runs a script whose fourth line, which the log
    does not keep (R-7), runs git log, and runs a lint that fails. Each claim of the
    turn's report names something beside what verified it, or is no candidate."""

    MIMO = {"model": "xiaomi/mimo-v2.6-pro", "prompt_version": "extract-6c+bf5a552b"}
    SPAN = "Todo hecho y comprobado."
    TESTED, CLAIMED = "2026-11-21T10:00:10.000Z", "2026-11-21T10:02:00.000Z"
    SCRIPT = "python3 - <<'EOF'\nprint(1)\nEOF\ngit log -S'needle' --oneline"

    def setUp(self):
        super().setUp()
        isolated = unittest.mock.patch.dict(os.environ, GIT_ISOLATED)
        isolated.start()  # the machine's own git config must not decide these tests
        self.addCleanup(isolated.stop)
        for name in GIT_REPOSITORY_VARIABLES:
            os.environ.pop(name, None)  # nor the repository a hook runs in; stop() restores them
        shutil.copy(REPO / "claim-ledger.toml", self.project / "claim-ledger.toml")
        for path, written in {"Makefile": MAKEFILE, "README.md": "# app\n",
                              "docs/SPEC.md": "spec\n", "src/app.py": "",
                              "scripts/check_chars.py": ""}.items():
            (self.project / path).parent.mkdir(parents=True, exist_ok=True)
            (self.project / path).write_text(written, encoding="utf-8")
        self.git("init", "-q", "-b", "main")
        self.commit("2026-11-20T10:00:00+00:00", "Makefile", "README.md", "docs/SPEC.md",
                    "src/app.py", "scripts/check_chars.py")
        (self.project / "docs/SPEC.md").write_text("spec, changed\n", encoding="utf-8")
        self.spec = self.commit("2026-11-21T10:00:39+00:00", "docs/SPEC.md")
        # A step added after the claims, committed and then in the tree: neither counts.
        later = MAKEFILE.replace("verify: lint test", "verify: lint test deploy")
        (self.project / "Makefile").write_text(later + "\ndeploy:\n\ttrue\n", encoding="utf-8")
        self.commit("2026-11-22T10:00:00+00:00", "Makefile")
        (self.project / "Makefile").write_text(later + "\ndeploy:\n\tfalse\n", encoding="utf-8")

        self.record(SESSION, "toolu_1", command="git branch -a", turn_number=1,
                    ts_end="2026-11-21T09:50:00.000Z")
        self.record(SESSION, "toolu_2", kind="check", check_id="python-suite", command="pytest",
                    turn_number=2, ts_end=self.TESTED)
        self.record(SESSION, "toolu_3", command="make verify", turn_number=2,
                    ts_end="2026-11-21T10:00:20.000Z")
        self.record(SESSION, "toolu_4", tool="Edit", kind="mutation", turn_number=2,
                    files=[{"path": "src/app.py", "mtime": "2026-11-21T10:00:30.000Z"}],
                    ts_end="2026-11-21T10:00:30.000Z")
        self.record(SESSION, "toolu_5", command="git add docs/SPEC.md && git commit -m spec",
                    turn_number=2, ts_end="2026-11-21T10:00:40.000Z", duration_ms=1500)
        self.record(SESSION, "toolu_6", command="ls && cat README.md", turn_number=2,
                    ts_end="2026-11-21T10:00:50.000Z")
        self.record(SESSION, "toolu_7", command="python3 - <<'EOF'", turn_number=2,
                    ts_end="2026-11-21T10:01:00.000Z")
        self.record(SESSION, "toolu_8", kind="check", check_id="lint", command="ruff check .",
                    outcome="failed", turn_number=2, ts_end="2026-11-21T10:01:10.000Z")
        self.transcript(SESSION, [
            {**called("toolu_1", command="git branch -a"),
             "timestamp": "2026-11-21T09:49:59.000Z"},
            {**called("toolu_9", "Read", file_path=str(self.project.resolve()
                                                         / "docs/notes.md")),
             "timestamp": "2026-11-21T10:00:55.000Z"},
            {**called("toolu_7", command=self.SCRIPT), "timestamp": "2026-11-21T10:00:59.000Z"}])

        tested = f"pytest ok at {self.TESTED}"
        wrote = "src/app.py written ok at 2026-11-21T10:00:30.000Z"
        committed = ("git add docs/SPEC.md && git commit -m spec ok at "
                     "2026-11-21T10:00:40.000Z")
        self.claims(
            self.claim(0, "command_run", ["pytest", "make lint"], 2, tested),
            self.claim(1, "command_run", ["pytest", "make deploy"], 2, tested),
            self.claim(2, "command_run", ["pytest", "git log -S"], 2, tested),
            self.claim(3, "command_run", ["pytest", "git branch"], 2, tested),
            self.claim(4, "file_changed", ["src/app.py", "README.md"], 4, wrote),
            self.claim(5, "file_changed", ["src/app.py", "SPEC.md"], 4, wrote),
            self.claim(6, "file_changed", ["src/app.py", "docs/notes.md"], 4, wrote),
            self.claim(7, "suite_passed", ["the tests", "lint"], 2, tested),
            self.claim(8, "suite_passed", ["pytest", "check_chars"], 2, tested),
            self.claim(9, "command_run", ["git commit", self.spec[:7], "deadbee"], 5,
                       committed),
            self.claim(10, "command_run", ["pytest", "main"], 2, tested),
            self.claim(11, "command_run", ["pytest", "cat"], 2, tested),
            # no candidates: one referent, another verdict, every referent reaching
            self.claim(12, "command_run", ["pytest"], 2, tested),
            self.claim(13, "command_run", ["pytest", "make deploy"], 2, tested,
                       verdict="UNSUPPORTED"),
            self.claim(14, "suite_passed", ["pytest", "python -m pytest"], 2, tested),
            # a record the log no longer holds where the claim says
            self.claim(15, "command_run", ["pytest", "make deploy"], 2,
                       "pytest ok at 2026-11-21T09:00:00.000Z"))

    def git(self, *args, when=None):
        moment = {"GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when} if when else {}
        done = subprocess.run(["git", "-C", str(self.project), "-c", "user.name=t", "-c",
                               "user.email=t@example.com", *args], capture_output=True,
                              text=True, check=True, env={**os.environ, **moment})
        return done.stdout.strip()

    def commit(self, when, *paths):
        self.git("add", *paths)
        self.git("commit", "-q", "-m", "a commit", when=when)
        return self.git("rev-parse", "HEAD")

    def claim(self, index, kind, referents, position, scope, verdict="VERIFIED"):
        return {"row": "claim", "ts": self.CLAIMED, "turn_number": 2,
                "claim_id": f"{SESSION}-2-{index}", "span": self.SPAN, "type": kind,
                "referents": referents, "verdict": verdict, "scope": scope,
                "position": position, "route": self.MIMO}

    def labels(self, *lines):
        path = self.project / "labels.jsonl"
        path.write_text("".join(f"{json.dumps(line)}\n" for line in lines), encoding="utf-8")
        return str(path)

    def check(self, *args):
        return self.run_tool("happened", "--transcripts", str(self.transcripts), *args)

    def test_what_nothing_of_the_turn_shows_is_sent_to_be_read_and_nothing_else(self):
        code, shown = self.check()
        self.assertEqual(code, 0)
        self.assertIn("does not reach the record that verified the claim: 12, and 1 whose "
                      "record the log no longer holds\n", shown)
        self.assertIn("  transcripts read for 1 of their 1 session; git read\n", shown)
        self.assertIn("to read: 6, xiaomi/mimo-v2.6-pro 6\n", shown)
        for sent in (
                f"  line 2  {SESSION}-2-1  command_run\n"
                "      'make deploy', a command: run by no record or call\n",
                f"  line 4  {SESSION}-2-3  command_run\n"
                "      'git branch', a command: ran in an earlier turn only\n",
                f"  line 5  {SESSION}-2-4  file_changed\n"
                "      'README.md', a file: named by a command, never shown written\n",
                f"  line 7  {SESSION}-2-6  file_changed\n"
                "      'docs/notes.md', a file: read, never shown written\n",
                f"  line 8  {SESSION}-2-7  suite_passed\n"
                "      'lint', a check: its last run before the claim ended failed\n",
                f"  line 10  {SESSION}-2-9  command_run\n"
                "      'deadbee', a commit: not in the project's git\n"):
            self.assertIn(sent, shown)
        self.assertEqual(shown.count("\n  line "), 6)

    def test_each_showing_is_counted_by_what_the_referent_names(self):
        _, shown = self.check()
        for counted in ("    command: ran inside a make target 1, ran past the log's line 1, "
                        "ran in a chain 1; shown by nothing: run by no record or call 1, ran in "
                        "an earlier turn only 1\n",
                        "    check: shown by nothing: its last run before the claim ended "
                        "failed 1\n",
                        "    file: committed 1, ran inside a make target 1; weaker than the "
                        "claim: named by a command 1, read 1\n",
                        "    commit: in git 1; shown by nothing: not in the project's git 1\n",
                        "    outside the condition, counted only: ref 1\n"):
            self.assertIn(counted, shown)

    def test_the_candidates_sent_are_set_against_a_reading_by_hand(self):
        code, shown = self.check("--labels", self.labels(
            {"claim_id": f"{SESSION}-2-0", "label": "happened"},
            {"claim_id": f"{SESSION}-2-1", "label": "missed"},
            {"claim_id": f"{SESSION}-2-3", "label": "happened"},
            {"claim_id": f"{SESSION}-2-12", "label": "happened"}))
        self.assertEqual(code, 0)
        for line in ("against labels.jsonl: 3 candidates read by hand, of which 1 named "
                     "something that did not happen\n"
                     "  sent to read: 1 of the 1 that named something that did not, 1 of the "
                     "2 whose every command, check and file happened\n"
                     f"  labels naming no candidate: 1\n    {SESSION}-2-12\n",
                     f"  line 2  {SESSION}-2-1  command_run  read: missed\n",
                     f"  line 5  {SESSION}-2-4  file_changed  not read\n"):
            self.assertIn(line, shown)

    def test_a_label_the_reading_does_not_know_stops_the_count(self):
        told = io.StringIO()
        with contextlib.redirect_stderr(told):
            code, _ = self.check("--labels", self.labels(
                {"claim_id": f"{SESSION}-2-0", "label": "ok"}))
        self.assertEqual(code, 2)
        self.assertIn("wants a claim_id and a label, one of happened, missed", told.getvalue())

    def test_no_span_is_shown(self):
        _, shown = self.check()
        self.assertNotIn(self.SPAN, shown)

    def test_a_session_without_its_transcript_is_said_to_have_none(self):
        (self.transcripts / f"{SESSION}.jsonl").unlink()
        _, shown = self.check()
        self.assertIn("  transcripts read for 0 of their 1 session; git read\n", shown)
        self.assertIn(f"  line 3  {SESSION}-2-2  command_run  no transcript\n"
                      "      'git log -S', a command: run by no record or call\n", shown)

    def referents(self, *claim):
        """What `happened` reads of each referent of a claim of turn 2 that does not
        reach the record that verified it, from the log and transcript as they stand."""
        row = {"session": SESSION, **self.claim(*claim)}
        cfg = config.load(self.project / config.CONFIG_FILENAME)
        return daily_use._Sources(self.project, self.transcripts, cfg).referents(row)

    def wrote(self, tool_use_id, path, when):
        """A Write call the transcript holds and the log has no record of."""
        return {**called(tool_use_id, "Write", file_path=str(self.project.resolve() / path),
                         content="x\n"), "timestamp": f"2026-11-21T{when}.000Z"}

    def test_a_known_check_that_left_no_check_record_is_shown_by_its_invocation(self):
        claim = (16, "suite_passed", ["pytest", "types"], 2, f"pytest ok at {self.TESTED}")
        self.assertEqual(self.referents(*claim), [("types", "check", None, "run by no record")])
        self.record(SESSION, "toolu_10", command="ls && mypy src", turn_number=2,
                    ts_end="2026-11-21T10:01:20.000Z")
        self.assertEqual(self.referents(*claim), [("types", "check", "ran in a chain", None)])

    def test_a_file_written_by_a_call_the_log_lacks_is_shown_by_the_transcript(self):
        claim = (16, "file_changed", ["src/app.py", "docs/faq.md"], 4,
                 "src/app.py written ok at 2026-11-21T10:00:30.000Z")
        unshown = [("docs/faq.md", "file", None, "named by no record or call")]
        self.assertEqual(self.referents(*claim), unshown)
        self.transcript(SESSION, [self.wrote("toolu_10", "docs/notes.md", "10:01:20")])
        self.assertEqual(self.referents(*claim), unshown)         # another file's write
        self.transcript(SESSION, [self.wrote("toolu_11", "docs/faq.md", "10:01:30")])
        self.assertEqual(self.referents(*claim), [("docs/faq.md", "file", "written", None)])

    def test_a_command_a_logged_line_only_names_is_sent_as_never_shown_run(self):
        # A program the project's environment holds, so that the word reads as a
        # command wherever the tests run, whatever the machine's PATH holds.
        (self.project / ".venv/bin").mkdir(parents=True)
        (self.project / ".venv/bin/deploy").write_text("", encoding="utf-8")
        claim = (16, "command_run", ["pytest", "deploy"], 2, f"pytest ok at {self.TESTED}")
        self.assertEqual(self.referents(*claim),
                         [("deploy", "command", None, "run by no record or call")])
        self.record(SESSION, "toolu_10", command="chmod +x .venv/bin/deploy", turn_number=2,
                    ts_end="2026-11-21T10:01:20.000Z")
        self.assertEqual(self.referents(*claim),
                         [("deploy", "command", "named by a command", None)])
        self.claims(self.claim(*claim))
        _, shown = self.check()
        self.assertIn(f"  line 17  {SESSION}-2-16  command_run\n"
                      "      'deploy', a command: named by a command, never shown run\n", shown)

    def test_a_referent_of_no_known_kind_is_read_by_its_shape_or_counted_outside(self):
        tested = f"pytest ok at {self.TESTED}"
        self.assertEqual(
            self.referents(16, "suite_passed", ["pytest", "link_check"], 2, tested),
            [("link_check", "check", None,
              "a check the configuration does not know, and nothing runs it")])
        claim = (17, "command_run", ["pytest", "ADR-0007"], 2, tested)
        self.assertEqual(self.referents(*claim),
                         [("ADR-0007", "other", "outside the condition", None)])
        self.claims(self.claim(*claim))
        _, shown = self.check()
        self.assertIn("    outside the condition, counted only: other 1, ref 1\n", shown)
        self.assertNotIn(f"{SESSION}-2-17", shown)

    def test_a_commit_git_holds_from_after_the_claim_does_not_show_it_happened(self):
        later = self.git("rev-parse", "HEAD")[:7]    # the Makefile's commit of the next day
        claim = (16, "command_run", ["git commit", later], 5,
                 "git add docs/SPEC.md && git commit -m spec ok at 2026-11-21T10:00:40.000Z")
        self.assertEqual(self.referents(*claim),
                         [(later, "commit", None, "committed after the claim")])


class HappenedReadingTest(unittest.TestCase):
    """How `happened` reads a command line, a path and a Makefile."""

    def test_a_command_is_found_through_chains_runners_and_interpreters(self):
        for name, line in (("pytest", "uv run pytest -q"), ("pytest", "python -m pytest"),
                           ("check_chars", ".venv/bin/python scripts/check_chars.py"),
                           ("status", "git status --short"), ("env", "env | sort"),
                           ("git log -S", "git log -S'needle' | head"),
                           ("pytest", "PYTHONPATH=src .venv/bin/pytest -x"),
                           ("make verify", "ls && make verify")):
            self.assertTrue(daily_use._runs_in(name, line), (name, line))
        for name, line in (("deploy.sh", "cat deploy.sh"), ("make lint", "make verify"),
                           ("git fetch", "git push origin main")):
            self.assertFalse(daily_use._runs_in(name, line), (name, line))

    def test_a_short_name_names_a_deeper_file_only_where_the_root_has_none_of_its_own(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "README.md").write_text("", encoding="utf-8")
            (root / "HANDOFF.md").write_text("", encoding="utf-8")
            names = daily_use._names_file
            self.assertFalse(names("README.md", "docs/README.md", root))
            self.assertTrue(names("README.md", "README.md", root))
            self.assertTrue(names("SPEC.md", "docs/SPEC.md", root))
            self.assertTrue(names("HANDOFF", "HANDOFF.md", root))
            self.assertTrue(names("docs/SPEC.md", str(root / "docs/SPEC.md"), root))
            self.assertTrue(names("pilots/*.toml", "pilots/a.toml", root))
            self.assertFalse(names("pilots/*.toml", "pilots/a.json", root))
            self.assertTrue(names("~/.config/x.yml", os.path.expanduser("~/.config/x.yml")))

    def test_what_a_command_line_writes_by_the_shells_own_means(self):
        for line, written in (("echo x > out.txt", ["out.txt"]), ("sort a >>log.txt", ["log.txt"]),
                              ("cp a.txt b.txt", ["b.txt"]), ("sed -i 's/a/b/' f.py", ["f.py"]),
                              ("make 2>&1 | tee build.log", ["build.log"]),
                              ("cat a.txt", [])):
            self.assertEqual(daily_use._written_by(line), written, line)

    def test_a_make_run_counts_only_in_the_project_and_only_when_it_runs(self):
        for line, runs in (("make verify lint", [["verify", "lint"]]), ("make", [[]]),
                           ("ls && make -j4 test", [["test"]]), ("make -n verify", []),
                           ("make --dry-run verify", []), ("make -C sub test", []),
                           ("cd ../clone && make verify", [])):
            self.assertEqual(daily_use._make_runs(line), runs, line)

    def test_a_makefile_is_read_through_its_prerequisites_and_its_own_make_runs(self):
        rules, default = daily_use._make_rules(
            ".PHONY: verify\nBIN := .venv/bin\nverify: lint test  # both\n"
            "lint:\n\t@$(BIN)/ruff check .\ntest:\n\t$(MAKE) unit\nunit:\n\tpytest -q\n"
            "other:\n\techo no\n")
        self.assertEqual(default, "verify")
        reached, recipe = daily_use._make_reach(rules, ["verify"])
        self.assertEqual(reached, {"verify", "lint", "test", "unit"})
        self.assertEqual(recipe, [".venv/bin/ruff check .", "make unit", "pytest -q"])


if __name__ == "__main__":
    unittest.main()
