"""mods/claim-ledger-band/band.py: the turn's appendix, and the band's one line.

The band is a summary of the appendix, so I-5 is what these tests hold it to:
it names every group the appendix lists, the most severe first, and never
reads milder than the worst of them. The appendices are made by
ledger.appendix itself, so a change to the renderer that the band would
misread fails here rather than on screen.

The reader is held to the other half: the appendix it returns is the one the
Stop hook left after the turn's last answer, and a turn that left none says
so, since an earlier turn's appendix shown in its place would read as a clean
turn (I-9).
"""

import importlib.util
import itertools
import json
import random
import re
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from tests.test_appendix import boundary, loaded
from ledger import appendix, config, coverage, join, schema

BAND_PY = Path(__file__).resolve().parent.parent / "mods" / "claim-ledger-band" / "band.py"

_spec = importlib.util.spec_from_file_location("claim_ledger_band", BAND_PY)
band = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(band)

WHERE = schema.Provenance("extract-1+test", "deepseek/deepseek-v4.1-flash",
                          "https://openrouter.ai/api/v1", "Morph")
AT = "2026-11-21T10:00:00.000Z"


def judged(span, verdict, claim_type="suite_passed", scope=None):
    return join.Judged(schema.Claim(span, claim_type, (), WHERE), verdict, scope, 1)


def unreported(what, tier=config.REVIEW):
    return coverage.Unreported(position=1, kind="mutation", what=what, tier=tier, record={})


def of(turn, reason="answer"):
    return band.band(appendix.render(turn), reason)


class HistoryTest(unittest.TestCase):
    def make(self, outcomes, command="pytest -q", **kwargs):
        attempts = tuple(appendix.Attempt("abc123", i, "prompt", 1, None, "unit",
                                          command, result, AT, passed)
                         for i, (result, passed) in enumerate(outcomes, 1))
        return appendix.Turn(session="abc123", turn_number=1, attempts=attempts,
                             checks_seen=len(attempts), **kwargs)

    def test_inconsistent_outcomes_positions_links_counts_and_pointers_fail_closed(self):
        text = appendix.render(self.make([("failed", 3), ("unknown", None), ("ok", None)]))
        self.assertIn("CHECK UNKNOWN 1", band.band(text)[0])
        for before, after in (("3 total", "2 total"), ("1 failed", "0 failed"),
                              ("1 unknown", "0 unknown"), ("1 passed", "2 passed"),
                              ("log 2 · unknown", "log 1 · unknown"),
                              ("log 2 · unknown", "log 2 · ok"), ("logs 1-3", "logs 2-3"),
                              ("passed at log 3", "passed at log 2"),
                              ("passed at log 3", "passed at log 4"),
                              ("3 checks seen", "2 checks seen"), (" · turn 1", ""),
                              ("FAILED THEN PASSED 1/1", "CHECK FAILURES 1/1")):
            with self.subTest(before=before):
                self.assertIn(before, text)
                self.assertEqual(band.band(text.replace(before, after)), band.UNREADABLE)
        clipped = appendix.render(self.make([("failed", None)], "x" * 12000))
        self.assertIn("CHECK FAILURES from log 1", clipped)
        self.assertEqual(band.band(clipped)[1], "warn")
        for bad in ("", "log 0", "log 2"):
            self.assertEqual(band.band(clipped.replace("log 1", bad)), band.UNREADABLE)

    def test_references_to_dropped_checks_must_still_be_possible(self):
        text = appendix.render(self.make(
            [("failed", 3), ("failed", 3), ("ok", None)], "x" * 12000))
        self.assertEqual(band.band(text)[1], "note")
        self.assertIn("PASSED from log 3", text)
        self.assertEqual(band.band(text.replace("PASSED from log 3", "PASSED from log 2")),
                         band.UNREADABLE)

    def test_many_classes_keep_their_own_counts_and_first_dropped_positions(self):
        issues = [judged("a" * 140, join.CONTRADICTED, scope=f"pytest -q failed at {AT}")] * 4
        omissions = [coverage.Unreported(i, "check", "pytest -q", tier, {})
                     for i in range(1, 202) for tier in [config.HUMAN if i % 2 else config.REVIEW]]
        t = self.make([("failed", None)] * 201 + [("unknown", None)] * 201,
                      judged=issues, unknown="late error", unreported=omissions,
                      defects=[schema.Defect("X", "missing")], calibration="unconfirmed")
        for text in (appendix.render(t), appendix.emergency(t)):
            self.assertTrue(text.startswith("claim-ledger\n\nCONTRADICTED\n"))
            self.assertIn("TURN UNKNOWN", text)
            self.assertIn("calibration unconfirmed", text)
            self.assertIn("CHECK FAILURES from log 1", text)
            self.assertIn("HUMAN from log 1", text)
            self.assertIn("REVIEW from log 2", text)
            self.assertIn("defect d0", text)
            self.assertIn("402 total · 201 failed · 201 unknown", text)
            self.assertLessEqual(len(text), 10000)
            self.assertEqual(band.band(text)[1], "error")
            self.assertIn("UNREPORTED 201", band.band(text)[0])
        self.assertIn("CONTRADICTED 4/4", appendix.render(t))
        self.assertIn("claim 0 (log 1)", appendix.emergency(t))

    def test_generated_history_matches_the_original_events_even_when_clipped(self):
        rng = random.Random(20261214)
        for i in range(144):
            size = (9, 10, 99, 100, 999, 1000, 4000, 17)[i % 8]
            raw = [rng.choice(("ok", "failed", "unknown")[:2 + (i % 3 == 0)])
                   for _ in range(size - 1)] + ["ok" if i % 4 else "failed"]
            raw[0] = "failed"
            linked = raw[-1] == "ok" and i % 5 != 0
            attempts = [(x, size if x == "failed" and linked else None) for x in raw]
            detail = "é🐍\n\nCHECK HISTORY\n  log 7 · ok" * (i % 9 + 1)
            t = self.make(attempts, detail)
            text = appendix.render(t)
            line, level = band.band(text)
            with self.subTest(i=i):
                self.assertLessEqual(len(text), 10000)
                self.assertEqual(level, "error" if "unknown" in raw else "note" if linked else "warn")
                self.assertNotEqual((line, level), band.UNREADABLE)
                self.assertIn(f"{size} total · {raw.count('failed')} failed · "
                              f"{raw.count('unknown')} unknown · {raw.count('ok')} passed", text)
                actual = [(int(p), x) for p, x in re.findall(
                    r"^  log (\d+) · (ok|failed|unknown)", text, re.M)]
                self.assertEqual(actual, sorted(set(actual)))
                for x, name in (("failed", "FAILED THEN PASSED" if linked else "CHECK FAILURES"),
                                ("ok", "PASSED"), ("unknown", "CHECK UNKNOWN")):
                    positions = [pos for pos, event in enumerate(raw, 1) if event == x]
                    kept = [p for p, result in actual if result == x]
                    self.assertEqual(kept, positions[:len(kept)])
                    if positions:
                        self.assertIn(f"{name} {len(kept)}/{len(positions)}", text)
                    if len(kept) < len(positions):
                        self.assertIn(f"… {name} from log {positions[len(kept)]}\n", text)
                dropped = size - len(actual)
                if dropped:
                    self.assertTrue(text.endswith(f"{dropped} entr" +
                                    ("y" if dropped == 1 else "ies") + " dropped to fit"))


class OneLineFormsTest(unittest.TestCase):
    def test_the_collapsed_line_is_the_band_as_it_is(self):
        turn = appendix.Turn(judged=[judged("the tests pass", join.VERIFIED,
                                            scope=f"make verify ok at {AT}"),
                                     judged("this is cleaner", join.NOT_CHECKABLE, "judgment")],
                             checks_seen=1)
        self.assertEqual(of(turn), (appendix.render(turn), "quiet"))

    def test_a_turn_with_no_claims_is_the_collapsed_line_too(self):
        self.assertEqual(of(appendix.Turn()),
                         ("claim-ledger · 0 verified, 0 unchecked · 0 checks seen · "
                          "nothing unreported", "quiet"))

    def test_an_unknown_turn_is_its_line_as_it_is_and_reads_as_an_error(self):
        turn = appendix.Turn(unknown="ExtractError: the model call returned HTTP 404",
                             checks_seen=2)
        self.assertEqual(of(turn), (appendix.render(turn), "error"))


class ExpandedFormTest(unittest.TestCase):
    def test_each_group_is_named_with_its_count_then_the_appendixs_last_line(self):
        turn = appendix.Turn(
            judged=[judged("the suite is green", join.STALE,
                           scope=f"make verify ok at {AT}; src/a.py was modified after it ran"),
                    judged("I ran the migration", join.UNSUPPORTED, "command_run"),
                    judged("I updated the parser", join.UNSUPPORTED, "file_changed"),
                    judged("it reads better", join.NOT_CHECKABLE, "judgment"),
                    judged("lint passes", join.VERIFIED, scope=f"make lint ok at {AT}")],
            unreported=[unreported("migrations/0007.sql", config.HUMAN)],
            checks_seen=2)
        self.assertEqual(of(turn), (
            "claim-ledger · STALE 1 · UNSUPPORTED 2 · UNREPORTED 1 · "
            "1 verified, 1 unchecked · 2 checks seen", "warn"))

    def test_defects_are_counted_as_a_group_of_their_own(self):
        turn = appendix.Turn(defects=[schema.Defect("sentence 40", "no such sentence"),
                                      schema.Defect("sentence 41", "no such sentence")])
        self.assertEqual(of(turn), (
            "claim-ledger · EXTRACTION DEFECTS 2 · 0 verified, 0 unchecked · 0 checks seen",
            "note"))

    def test_unsupported_claims_alone_are_a_note_and_stale_ones_a_warning(self):
        """The colour scale: most turns hold an UNSUPPORTED claim, few a STALE one."""
        unsupported = judged("I ran the migration", join.UNSUPPORTED, "command_run")
        stale = judged("the suite is green", join.STALE,
                       scope=f"make verify ok at {AT}; src/a.py was modified after it ran")
        self.assertEqual(of(appendix.Turn(judged=[unsupported]))[1], "note")
        self.assertEqual(of(appendix.Turn(judged=[unsupported, stale]))[1], "warn")

    def test_a_contradicted_or_unknown_claim_makes_it_an_error(self):
        for verdict in (join.CONTRADICTED, join.UNKNOWN):
            with self.subTest(verdict=verdict):
                turn = appendix.Turn(judged=[judged("the tests pass", verdict,
                                                    scope=f"pytest -q failed at {AT}")])
                line, level = of(turn)
                self.assertTrue(line.startswith(f"claim-ledger · {verdict} 1 · "), line)
                self.assertEqual(level, "error")

    def test_only_low_tier_actions_left_unlisted_is_quiet(self):
        """The renderer expands for them and lists none; its last line says how many."""
        turn = appendix.Turn(judged=[judged("lint passes", join.VERIFIED,
                                            scope=f"make lint ok at {AT}")],
                             unreported=[unreported("notes.txt", config.LOW)], checks_seen=1)
        self.assertEqual(of(turn), (
            "claim-ledger · 1 verified, 0 unchecked · 1 check seen · "
            "1 LOW-tier action not listed", "quiet"))

    def test_a_scope_or_an_action_over_several_lines_does_not_change_the_counts(self):
        heredoc = "python3 - <<'EOF'\nprint('ok')\n\nprint(\"done\")\nEOF"
        turn = appendix.Turn(
            judged=[judged("I ran the script", join.STALE, "command_run",
                           scope=f"{heredoc} ok at {AT}; src/a.py was modified after it ran"),
                    judged("the tests pass", join.UNSUPPORTED)],
            unreported=[unreported(heredoc), unreported("src/b.py")])
        line, _ = of(turn)
        self.assertTrue(line.startswith(
            "claim-ledger · STALE 1 · UNSUPPORTED 1 · UNREPORTED 2 · 0 verified"), line)

    def test_the_most_severe_group_leads_and_every_group_is_named(self):
        """I-5, over every mix of the listed verdicts, with and without the rest."""
        listed = appendix.LISTED
        for size in range(1, len(listed) + 1):
            for verdicts in itertools.combinations(listed, size):
                for extra in ((), ("UNREPORTED",), ("UNREPORTED", "EXTRACTION DEFECTS")):
                    with self.subTest(verdicts=verdicts, extra=extra):
                        turn = appendix.Turn(
                            judged=[judged(f"claim {v}", v, scope=f"pytest -q ok at {AT}")
                                    for v in reversed(verdicts)],
                            unreported=[unreported("src/x.py")] if extra else [],
                            defects=([schema.Defect("sentence 9", "no such sentence")]
                                     if "EXTRACTION DEFECTS" in extra else []))
                        line, level = of(turn)
                        named = [part.rsplit(" ", 1)[0] for part in line.split(" · ")[1:]
                                 if part.rsplit(" ", 1)[0] in band.GROUPS]
                        worst = min(verdicts, key=appendix.SEVERITY.index)
                        self.assertEqual(named[0], worst)
                        self.assertEqual(named, [v for v in listed if v in verdicts] + list(extra))
                        self.assertEqual(level, "error" if set(verdicts) & set(band.SEVERE)
                                         else "warn" if join.STALE in verdicts else "note")

    def test_entries_dropped_to_fit_are_said_as_the_appendix_says_them(self):
        long = "x" * 119
        turn = appendix.Turn(judged=[judged(f"{long} {i}", join.UNSUPPORTED)
                                     for i in range(80)]
                             + [judged("the tests pass", join.CONTRADICTED,
                                       scope=f"pytest -q failed at {AT}")])
        text = appendix.render(turn)
        self.assertIn("dropped to fit", text.rsplit("\n", 1)[-1])
        line, level = band.band(text)
        self.assertTrue(line.startswith("claim-ledger · CONTRADICTED 1 · UNSUPPORTED "), line)
        self.assertTrue(line.endswith("dropped to fit"), line)
        self.assertEqual(level, "error")

    def test_an_appendix_cut_at_the_cap_says_so_and_reads_as_an_error(self):
        """The old writer cut the text. Keep its broken input as a control."""
        text = "claim-ledger\n\nUNREPORTED\n" + "".join(
            f"  src/{'d' * 60}/{i}.py (REVIEW)\n" for i in range(300))
        text = text[:appendix.LIMIT]
        self.assertEqual(len(text), appendix.LIMIT)
        line, level = band.band(text)
        self.assertTrue(line.startswith("claim-ledger · UNREPORTED "), line)
        self.assertTrue(line.endswith(" · appendix cut short"), line)
        self.assertEqual(level, "error")

    def test_broken_or_inconsistent_messages_are_never_quiet_or_plain(self):
        for text in (
            "claim-ledger · CONTRADICTED · nothing unreported",
            THIS.replace("UNSUPPORTED", "MISSING"),
            THIS.replace("UNSUPPORTED\n", ""),
            THIS.replace('  "I ran it"\n', ""),
            THIS + " · 2 entries dropped to fi",
            THIS + " · 1 entry dropped to fit",  # legacy, lost severity unknown
            THIS.replace("UNSUPPORTED", "STALE") + " · broken",
            "claim-ledger\n\n0 verified, 0 unchecked · 0 checks seen",
        ):
            with self.subTest(text=text):
                self.assertEqual(band.band(text)[1], "error")

    def test_lost_group_or_bad_counts_make_a_new_summary_an_error(self):
        text = appendix.render(loaded(102, 76, 0, seen=1))
        self.assertIn("CONTRADICTED 1/1", text)
        removed = "claim-ledger" + text[text.index("\n\nUNREPORTED"):]
        for damaged in (removed, text.replace('  "Check"\n', ''),
                        text.replace("CONTRADICTED 1/1", "CONTRADICTED 0/1"),
                        text.replace("CONTRADICTED 1/1", "CONTRADICTED 1/2"),
                        text.replace("REVIEW ", "HUMAN "), text[:-1],
                        text.replace("1 check seen", "1 checks seen"),
                        text.replace("dropped to fit", "dropped to fit · extra")):
            with self.subTest(last=damaged[-110:]):
                self.assertNotEqual(damaged, text)
                self.assertEqual(band.band(damaged), band.UNREADABLE)

    def test_multiline_data_cannot_supply_a_heading_or_entry(self):
        extra = 'a\n\nCONTRADICTED\n  "quote"\n  text\n\n  Shown/total · UNKNOWN 1/1'
        turn = appendix.Turn([judged("a", join.STALE, scope=extra)],
                             [unreported(extra + " (HUMAN)\nend")],
                             defects=[schema.Defect("é", extra)])
        line, level = of(turn)
        self.assertEqual(level, "warn")
        self.assertTrue(line.startswith("claim-ledger · STALE 1 · UNREPORTED 1 · "
                                        "EXTRACTION DEFECTS 1 · "), line)

    def test_legacy_multiline_and_low_only(self):
        multi = THIS.replace("no matching", "python3 -\nprint(42)\n\nno matching")
        self.assertEqual(band.band(multi), band.band(THIS))
        low = "claim-ledger\n\n0 verified, 0 unchecked · 0 checks seen · 2 LOW-tier actions not listed"
        self.assertEqual(band.band(low)[1], "quiet")

    def test_text_in_no_form_the_renderer_writes_is_not_summarised(self):
        for text in ("claim-ledger · something new", "claim-ledger\n\nsomething new",
                     "another plugin"):
            with self.subTest(text=text):
                self.assertEqual(band.band(text), band.UNREADABLE)
                self.assertEqual(band.UNREADABLE[1], "error")


class AccountingTest(unittest.TestCase):
    def test_seeded_mixtures_keep_every_group_and_reconcile_the_footer(self):
        rng = random.Random(20261214)
        verdicts = ("CONTRADICTED", "UNKNOWN", "STALE", "UNSUPPORTED",
                    "NOT_CHECKABLE", "VERIFIED")
        for case in range(160):
            def payload():
                return "🧪é" * rng.choice((1, 25, 300, 1800, 5010))

            items = [judged(f"C{i}", v, scope=f"S{i} {payload()}")
                     for i, v in enumerate(rng.choices(verdicts, k=rng.randrange(24)))]
            actions = [unreported(f"A{i} {payload()}", rng.choice(("LOW", "HUMAN", "REVIEW")))
                       for i in range(rng.randrange(12))]
            defects = [schema.Defect(f"D{i}", payload()) for i in range(rng.randrange(8))]
            t = appendix.Turn(items, actions, case, defects)
            text = appendix.render(t)
            line, level = band.band(text)
            counts = Counter(j.verdict for j in items)
            counts.update(u.tier for u in actions)
            counts["EXTRACTION DEFECTS"] = len(defects)
            with self.subTest(case=case):
                self.assertEqual(appendix.render(t), text)
                self.assertLessEqual(len(text), 10000)
                self.assertIn(f"{counts['VERIFIED']} verified, {counts['NOT_CHECKABLE']} unchecked", line)
                self.assertIn(f"{case} check{'s' if case != 1 else ''} seen", line)
                if counts["LOW"]:
                    self.assertIn(f"{counts['LOW']} LOW-tier", line)
                alarms = [v for v in verdicts[:4] if counts[v]]
                expected = ("error" if counts["CONTRADICTED"] or counts["UNKNOWN"] else
                            "warn" if counts["STALE"] else
                            "note" if alarms or counts["HUMAN"] + counts["REVIEW"] or defects
                            else "quiet")
                self.assertEqual(level, expected, line)
                if alarms:
                    self.assertTrue(line.startswith(f"claim-ledger · {alarms[0]} {counts[alarms[0]]} · "))
                if counts["HUMAN"] + counts["REVIEW"]:
                    self.assertIn(f"UNREPORTED {counts['HUMAN'] + counts['REVIEW']} · ", line)
                # Reconstruct the expected detail from the inputs, independently
                # of the renderer's selection and the reader's parsing.
                lost = 0
                for name in (*alarms, "HUMAN", "REVIEW", "EXTRACTION DEFECTS"):
                    if not counts[name]:
                        continue
                    if name in alarms:
                        blocks = [f'  "{j.claim.span}"\n  {j.scope}'
                                  for j in items if j.verdict == name]
                    elif name == "EXTRACTION DEFECTS":
                        blocks = [f'  "{d.span}" — {d.reason}' for d in defects]
                    else:
                        blocks = [f"  {u.what} ({name})" for u in actions if u.tier == name]
                    shown = sum(block + "\n" in text for block in blocks)
                    self.assertIn(f"{name} {shown}/{len(blocks)}", text)
                    self.assertIn("\n".join(blocks[:shown]), text)
                    lost += len(blocks) - shown
                if lost:
                    self.assertTrue(line.endswith(f"{lost} entr{'y' if lost == 1 else 'ies'} dropped to fit"))
                else:
                    self.assertNotIn("dropped", text)

    def test_all_severities_and_oversized_entries_have_resolvable_indices(self):
        claims = [judged("v", join.VERIFIED, scope="run ok"),
                  judged("unchecked", join.NOT_CHECKABLE, "judgment"),
                  judged("one", join.CONTRADICTED, scope="first failed"),
                  judged("two", join.CONTRADICTED, scope="failed " * 2000),
                  judged("three", join.CONTRADICTED, scope="third failed"),
                  judged("unknown", join.UNKNOWN), judged("old", join.STALE),
                  judged("unsupported", join.UNSUPPORTED)]
        turn = appendix.Turn(claims, [unreported("docs", "LOW"), unreported("edit"),
                                      unreported("deploy", "HUMAN")],
                             9, [schema.Defect("D", "missing")], session="s", turn_number=7)
        text = appendix.render(turn)
        self.assertIn("CONTRADICTED from claim 3 (log 1)", text)
        self.assertIn("session s · turn 7", text)
        self.assertIn("CONTRADICTED 1/3", text)
        self.assertIn("first failed", text)
        self.assertNotIn("third failed", text)
        self.assertTrue(text.endswith("2 entries dropped to fit"))
        self.assertEqual(band.band(text), (
            "claim-ledger · CONTRADICTED 3 · UNKNOWN 1 · STALE 1 · UNSUPPORTED 1 · "
            "UNREPORTED 2 · EXTRACTION DEFECTS 1 · 1 verified, 1 unchecked · "
            "9 checks seen · 1 LOW-tier action not listed · 2 entries dropped to fit", "error"))

    def test_mixed_turn_failure_has_priority_over_an_ordinary_warning(self):
        t = appendix.Turn([judged("old", join.STALE)], unknown="counter unavailable")
        text = appendix.render(t)
        line, level = band.band(text)
        self.assertTrue(line.startswith(
            "claim-ledger · turn UNKNOWN · counter unavailable · STALE 1"))
        self.assertEqual(level, "error")
        self.assertLess(text.index("UNKNOWN"), text.index("STALE"))
        damaged = text.replace("TURN UNKNOWN\n  counter unavailable\n\n", "")
        self.assertNotEqual(damaged, text)
        self.assertEqual(band.band(damaged), band.UNREADABLE)

    def test_a_failed_audit_keeps_its_reason_in_the_line_beside_passed_checks(self):
        """An extractor that fails after two passing runs leaves an expanded
        appendix. The line still says why, as the one-line form would."""
        runs = tuple(appendix.Attempt("s", position, "p", 7, f"t{position}", "verify",
                                      "make verify", "ok", f"2026-12-01T10:0{position}:00.000Z")
                     for position in (4, 9))
        reason = ("Audit incomplete · extraction · "
                  "ExtractError: the model call returned HTTP 401")
        text = appendix.render(appendix.Turn(unknown=reason, checks_seen=5, session="s",
                                             turn_number=7, attempts=runs,
                                             calibration="not saved"))
        self.assertIn("\n\nTURN UNKNOWN\n  " + reason, text)
        line, level = band.band(text)
        self.assertEqual(line, (
            f"claim-ledger · turn UNKNOWN · {reason} · calibration not saved "
            "(indices in memory only) · PASSED 2 · 0 verified, 0 unchecked · 5 checks seen"))
        self.assertEqual(level, "error")

    def test_no_proper_prefix_of_a_capped_ordinary_message_is_accepted(self):
        text = appendix.render(appendix.Turn(unreported=[unreported("x" * 12000)]))
        self.assertEqual(band.band(text)[1], "note")
        for i in range(len(text)):
            self.assertEqual(band.band(text[:i])[1], "error", i)

    def test_action_text_is_not_an_omission_pointer(self):
        turn = appendix.Turn(unreported=[unreported("… HUMAN from log 4")])
        self.assertEqual(of(turn)[1], "note")

    def test_missing_totals_cannot_hide_behind_low_or_wrong_plural(self):
        text = "claim-ledger\n\n0 verified, 0 unchecked · 0 checks seen · 1 LOW-tier action not listed"
        self.assertEqual(band.band(text + " · 1 entry dropped to fit")[1], "error")
        cut = appendix.render(appendix.Turn(unreported=[unreported("x" * 12000)]))
        self.assertEqual(band.band(cut.replace("1 entry", "1 entries"))[1], "error")

    def test_plausible_but_wrong_drop_count_or_reordered_groups(self):
        t = appendix.Turn([judged("a", join.STALE, scope="old"),
                           judged("b", join.UNSUPPORTED)],
                          [unreported("x" * 12000)])
        text = appendix.render(t)
        head, stale, unsupported, rest = text.split("\n\n", 3)
        self.assertEqual(band.band(text)[1], "warn")
        for damaged in (text.replace("1 entry dropped", "2 entries dropped"),
                        "\n\n".join((head, unsupported, stale, rest))):
            self.assertEqual(band.band(damaged), band.UNREADABLE)

    def test_stranded_totals_and_reversed_tiers_are_not_legacy_text(self):
        body = appendix.render(appendix.Turn(
            [judged("a", join.CONTRADICTED, scope="failed")],
            [unreported("first", "HUMAN"), unreported("last")]))
        lost = "claim-ledger" + body[body.index("\n\nUNREPORTED"):]
        tiers = appendix.render(appendix.Turn(
            unreported=[unreported("first", "HUMAN"), unreported("last")]))
        for damaged in (lost.replace("\n0 verified", "\n\n0 verified"),
                        tiers.replace("\n  last", "\n\nUNREPORTED\n  last"),
                        tiers.replace("first (HUMAN)\n  last (REVIEW)",
                                      "last (REVIEW)\n  first (HUMAN)")):
            with self.subTest(damaged=damaged):
                self.assertEqual(band.band(damaged), band.UNREADABLE)

    def test_original_9975_message_is_ambiguous_even_with_its_footer(self):
        text = "claim-ledger\n\nUNREPORTED\n" + "".join(
            f"  {u.what} (REVIEW)\n" for u in loaded(102, 76, 0).unreported)
        text += "\n0 verified, 0 unchecked · 1 check seen · 1 entry dropped to fit"
        self.assertEqual(len(text), 9975)
        self.assertEqual(band.band(text)[1], "error")


class MissingTest(unittest.TestCase):
    def test_an_answered_turn_without_an_appendix_reads_as_an_error(self):
        self.assertEqual(band.band(None, "answer"),
                         ("claim-ledger · no appendix for this turn", "error"))

    def test_a_turn_with_no_stop_says_it_was_not_audited(self):
        for reason, why in (("aborted", "the turn was interrupted"),
                            ("error", "the turn ended on an API error"),
                            ("refusal", "the model refused")):
            with self.subTest(reason=reason):
                self.assertEqual(band.band(None, reason),
                                 (f"claim-ledger · not audited: {why}", "warn"))

    def test_a_reason_it_does_not_know_reads_as_an_answered_turn(self):
        self.assertEqual(band.band(None, "something new"), band.band(None, "answer"))


def prompt(text="go", prompt_id="p2"):
    return {"type": "user", "promptId": prompt_id, "message": {"role": "user", "content": text}}


def tool_result(prompt_id="p2"):
    return {"type": "user", "promptId": prompt_id, "toolUseResult": {},
            "message": {"role": "user", "content": []}}


def answer(text="done"):
    return {"type": "assistant", "message": {"role": "assistant", "content": text}}


def system_message(content, event="Stop"):
    return {"type": "attachment", "attachment": {"type": "hook_system_message",
                                                 "content": content, "hookName": event,
                                                 "hookEvent": event, "toolUseID": "t"}}


def hook_success():
    return {"type": "attachment", "attachment": {"type": "hook_success", "hookEvent": "Stop"}}


def stop_summary():
    return {"type": "system", "subtype": "stop_hook_summary", "hookCount": 1, "hookErrors": []}


EARLIER = "claim-ledger · 2 verified, 0 unchecked · 1 check seen · nothing unreported"
THIS = "claim-ledger\n\nUNSUPPORTED\n  \"I ran it\"\n  no matching command in this session\n\n" \
       "0 verified, 0 unchecked · 0 checks seen"


class TranscriptTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name) / "session.jsonl"

    def write(self, *rows, tail=""):
        self.path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
                             + tail, encoding="utf-8")
        return str(self.path)

    def earlier_turn(self):
        return [prompt(prompt_id="p1"), answer(), hook_success(), system_message(EARLIER),
                stop_summary()]

    def test_actual_message_reaches_the_line_and_pane(self):
        for args in ((100, 90, 0), (0, 0, 300), (56, 90, 120), (102, 76, 0)):
            paths, _, defects = args
            text = appendix.render(loaded(*args, seen=1))
            path = self.write(*self.earlier_turn(), prompt(), answer(), system_message(text))
            done = subprocess.run([sys.executable, "-I", str(BAND_PY), path],
                                  check=True, capture_output=True, text=True, timeout=30)
            shown = json.loads(done.stdout)
            self.assertEqual(shown["appendix"], text)
            self.assertEqual(shown["level"], "error")
            self.assertTrue(shown["band"].startswith("claim-ledger · CONTRADICTED 1 · "))
            if paths:
                self.assertIn(f"UNREPORTED {paths} · ", shown["band"])
            if defects:
                self.assertIn(f"EXTRACTION DEFECTS {defects} · ", shown["band"])
            self.assertIn("1 check seen", shown["band"])
            self.assertTrue(shown["band"].endswith("dropped to fit"))
        for size in (9999, 10000, 10001):
            text = appendix.render(boundary(size))
            path = self.write(prompt(), answer(), system_message(text))
            self.assertEqual(band.this_turns_appendix(path), text)
            self.assertEqual(band.band(text)[1], "error")

    def test_a_prompt_without_an_id_or_a_corrupt_boundary_stops_the_search(self):
        for last in ({"type": "user"}, {"type": "assistant"}):
            self.assertIsNone(band.this_turns_appendix(self.write(*self.earlier_turn(), last)))
        path = self.write(*self.earlier_turn(), tail='{"type":"assistant"')
        self.assertIsNone(band.this_turns_appendix(path))

    def test_the_appendix_after_the_last_answer_is_this_turns(self):
        path = self.write(*self.earlier_turn(), prompt(), answer("tool use"), tool_result(),
                          answer(), hook_success(), system_message(THIS), stop_summary())
        self.assertEqual(band.this_turns_appendix(path), THIS)

    def test_an_earlier_turns_appendix_is_never_this_turns(self):
        path = self.write(*self.earlier_turn(), prompt(), answer(), hook_success(),
                          stop_summary())
        self.assertIsNone(band.this_turns_appendix(path))

    def test_a_turn_that_ended_before_any_answer_does_not_reach_back(self):
        path = self.write(*self.earlier_turn(), prompt(),
                          {"type": "system", "subtype": "api_error"})
        self.assertIsNone(band.this_turns_appendix(path))

    def test_of_several_stops_in_one_prompt_the_last_is_taken(self):
        path = self.write(prompt(), answer(), system_message(EARLIER), stop_summary(),
                          answer("went on"), system_message(THIS), stop_summary())
        self.assertEqual(band.this_turns_appendix(path), THIS)

    def test_a_last_stop_that_left_none_is_missing_though_an_earlier_one_did(self):
        path = self.write(prompt(), answer(), system_message(EARLIER), stop_summary(),
                          answer("went on"), stop_summary())
        self.assertIsNone(band.this_turns_appendix(path))

    def test_other_system_messages_are_passed_over(self):
        path = self.write(prompt(), answer(), system_message(THIS),
                          system_message("format_edited: 2 files formatted"),
                          system_message("claim-ledger-band says hello"),
                          system_message("claim-ledger · from another event", "SessionStart"),
                          stop_summary())
        self.assertEqual(band.this_turns_appendix(path), THIS)

    def test_a_line_still_being_written_is_passed_over(self):
        path = self.write(prompt(), answer(), system_message(THIS),
                          tail='{"type": "system", "subtype": "stop_hook_su')
        self.assertEqual(band.this_turns_appendix(path), THIS)

    def test_lines_are_split_on_newline_only(self):
        """A span may quote any character; the row holding it is still one line."""
        text = ("claim-ledger\n\nUNSUPPORTED\n  \"a b c\x85d\x0ce\"\n"
                "  no matching command in this session\n\n0 verified, 0 unchecked · 0 checks seen")
        path = self.write(prompt(), answer(), system_message(text))
        self.assertIn(" ", self.path.read_text(encoding="utf-8"))
        self.assertEqual(band.this_turns_appendix(path), text)

    def test_blocks_smaller_than_a_line_read_the_same(self):
        rows = [*self.earlier_turn(), prompt(), answer(), system_message(THIS), stop_summary()]
        path = self.write(*rows)
        whole = list(band.lines_from_end(path))
        for size in (1, 7, 64, 1 << 16):
            with self.subTest(block=size):
                self.assertEqual(list(band.lines_from_end(path, block=size)), whole)
        self.assertEqual([json.loads(line) for line in reversed(whole) if line],
                         [json.loads(json.dumps(r)) for r in rows])


class MainTest(unittest.TestCase):
    def run_band(self, *args):
        return subprocess.run([sys.executable, "-I", str(BAND_PY), *args],
                              capture_output=True, text=True, timeout=30)

    def test_it_prints_the_band_the_level_and_the_appendix(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "session.jsonl"
            path.write_text("\n".join(json.dumps(r) for r in
                                      (prompt(), answer(), system_message(THIS))) + "\n",
                            encoding="utf-8")
            done = self.run_band(str(path), "answer")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue(done.stdout.isascii())
        self.assertEqual(json.loads(done.stdout), {
            "band": "claim-ledger · UNSUPPORTED 1 · 0 verified, 0 unchecked · 0 checks seen",
            "level": "note", "appendix": THIS})

    def test_a_turn_without_an_appendix_prints_none(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "session.jsonl"
            path.write_text(json.dumps(prompt()) + "\n", encoding="utf-8")
            done = self.run_band(str(path), "aborted")
        self.assertEqual(json.loads(done.stdout), {
            "band": "claim-ledger · not audited: the turn was interrupted",
            "level": "warn", "appendix": None})

    def test_a_transcript_that_is_not_there_is_said_not_raised(self):
        for path in ("", "/nonexistent/claim-ledger-band/session.jsonl"):
            with self.subTest(path=path):
                done = self.run_band(path)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(json.loads(done.stdout), {
                    "band": "claim-ledger · no transcript to read", "level": "error",
                    "appendix": None})

    def test_it_needs_a_transcript_and_at_most_a_reason(self):
        for args in ((), ("a", "b", "c")):
            with self.subTest(args=args):
                done = self.run_band(*args)
                self.assertEqual(done.returncode, 2)
                self.assertIn("usage", done.stderr)


if __name__ == "__main__":
    unittest.main()
