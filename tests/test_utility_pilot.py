"""Rehearse allocation, blind review and incomplete evidence without field material."""

import json
import math
import unittest
from collections import Counter
from dataclasses import replace
from unittest.mock import patch

from tools import utility_pilot as pilot
from tools.utility_pilot import Case, Display, Reading, Reference, Turn

READERS = ("one", "two")
PROJECTS = ("P", "Q")


class PilotTest(unittest.TestCase):
    def setUp(self):
        self.frame = [Turn(f"{p}-{n}", p, n % 3 != 0) for p in PROJECTS for n in range(60)]
        self.cases = pilot.sample(self.frame, PROJECTS)

    def test_draw_survives_suppressed_or_reversed_alerts_and_verdicts(self):
        rows = [dict(key=t.key, project=t.project, failed=t.risk, write=False,
                     verdict="UNKNOWN", alert=True) for t in self.frame]

        def draw():
            frame = [Turn(r["key"], r["project"], pilot.risk(r["failed"], r["write"]))
                     for r in rows]
            return pilot.sample(frame, PROJECTS)

        self.assertEqual(draw(), self.cases)
        for row in rows:
            row.update(alert=False, verdict="VERIFIED")
        self.assertEqual(draw(), self.cases)
        for row in rows:
            del row["alert"], row["verdict"]
        rows.reverse()
        self.assertEqual(draw(), self.cases)
        self.assertEqual(len(set(c.turn.key for c in self.cases)), 60)
        self.assertEqual(Counter((c.stratum, c.turn.project) for c in self.cases),
                         {(s, p): 15 for s in ("random", "risk") for p in PROJECTS})
        self.assertTrue(all(c.turn.risk for c in self.cases[30:]))
        self.assertIsNone(pilot.risk(False, None))
        self.assertTrue(pilot.risk(True, None))
        changed = [replace(t, risk=True) for t in self.frame]
        self.assertEqual([c.turn.key for c in self.cases[:30]],
                         [c.turn.key for c in pilot.sample(changed, PROJECTS)[:30]])

    def test_shortfalls_stop_without_redrawing_or_repeating(self):
        for frame, projects, reason in [
                (self.frame, ["P"], "project"),
                (self.frame * 2, PROJECTS, "repeated"),
                (self.frame[:10], PROJECTS, "random quota"),
                ([replace(t, risk=None) for t in self.frame], PROJECTS, "risk quota")]:
            with self.assertRaisesRegex(ValueError, reason):
                pilot.sample(frame, projects)
        for readers in [(), ("one",), ("one", "one")]:
            with self.assertRaisesRegex(ValueError, "distinct"):
                pilot.assign(self.cases, readers)
        with self.assertRaisesRegex(ValueError, "repeated"):
            pilot.assign(self.cases + [self.cases[0]], READERS)

    def test_balanced_reproducible_queues_in_each_cell_and_half(self):
        slots = pilot.assign(self.cases, READERS)
        self.assertEqual(slots, pilot.assign(self.cases[::-1], READERS))
        self.assertNotEqual(slots, pilot.assign(self.cases, READERS, 42))
        groups = pilot.by_cell(self.cases)
        for reader in READERS:
            own = [s for s in slots if s.reader == reader]
            self.assertEqual(len(set(s.key for s in own)), 60)
            self.assertEqual([s.position for s in own], list(range(1, 61)))
            self.assertEqual("".join(s.arm for s in own), ("AB" if reader == "one" else "BA") * 30)
            for keys in groups.values():
                for arm in "AB":
                    positions = [s.position for s in own if s.key in keys and s.arm == arm]
                    self.assertIn(len(positions), (7, 8))
                    self.assertIn(sum(n <= 30 for n in positions), (3, 4))
                    self.assertIn(sum(n > 30 for n in positions), (3, 4))
        for c in self.cases:
            self.assertCountEqual([s.arm for s in slots if s.key == c.turn.key], ["A", "B"])

    def test_packets_do_not_share_keys_or_the_other_material(self):
        reports = {c.turn.key: "Original." for c in self.cases}
        appendices = dict.fromkeys(reports, "Appendix.")
        traces = dict.fromkeys(reports, "Evidence.")
        queues, private = pilot.packets(self.cases, READERS, reports, appendices)
        self.assertEqual(len(private), 120)
        for reader, queue in queues.items():
            for ticket, body in queue:
                self.assertRegex(ticket, "^[0-9a-f]{32}$")
                slot = private[ticket]
                self.assertEqual(slot.reader, reader)
                self.assertEqual(body, "Original." + ("\n\nAppendix." if slot.arm == "B" else ""))
        blind, lookup = pilot.blind_queue(list(reports), reports, traces)
        self.assertFalse(lookup.keys() & private.keys())
        self.assertEqual({(r, t) for _, r, t in blind}, {("Original.", "Evidence.")})
        with patch.object(pilot.secrets, "token_hex", return_value="collision"):
            with self.assertRaisesRegex(ValueError, "duplicate ticket"):
                pilot.packets(self.cases, READERS, reports, appendices)

    def test_missing_categories_require_separate_controls(self):
        displays = {c.turn.key: Display(True, False) for c in self.cases}
        self.assertEqual(pilot.absent(self.cases, displays), ["no_alert", "unknown"])
        controls = [Case(Turn("empty", "P", None), "control"),
                    Case(Turn("unknown", "Q", True), "control")]
        displays.update(empty=Display(False, False), unknown=Display(True, True))
        frame = [c.turn for c in self.cases + controls]
        self.assertEqual(pilot.supplement(self.cases, frame[::-1], displays), controls)
        self.assertEqual(pilot.supplement(self.cases, frame[:-2], displays), [])
        all_cases = self.cases + controls
        slots = pilot.assign(all_cases, READERS)
        self.assertEqual(slots[:120], pilot.assign(self.cases, READERS))
        data = self.perfect(all_cases, displays)
        self.assertEqual(data["absent_in_main"], ["no_alert", "unknown"])
        self.assertEqual((data["main_turns"], data["main_readings"]), (60, 120))
        self.assertEqual((data["control_turns"], data["control_readings"]), (2, 4))
        self.assertEqual(len(data["cells"]), 6)
        self.assertFalse(data["gaps"])

    def perfect(self, cases, displays):
        readings = [Reading(s, "approve", 30) for s in pilot.assign(cases, READERS)]
        initial = dict.fromkeys(displays, Reference("approve", "complete"))
        received = pilot.validate_readings(cases, READERS, readings, pilot.SEED)
        disputes, checks = pilot.review_plan(cases, received, initial)
        self.assertFalse(disputes)
        return pilot.summarize(cases, READERS, readings, initial,
                               {k: initial[k] for k in checks}, {}, displays)

    def test_rehearsal_known_counts_with_incomplete_traces(self):
        example = pilot.rehearsal()
        data = pilot.summarize(*example)
        self.assertEqual(data, pilot.summarize(*pilot.rehearsal()))
        self.assertEqual((data["main_turns"], data["main_readings"]), (60, 120))
        self.assertEqual((data["initial"], data["second"], data["resolutions"]), (60, 35, 4))
        self.assertEqual((data["disputes"], data["random_checks"]), (28, 7))
        self.assertEqual(data["gaps"], ["unadjudicable"])
        self.assertNotIn("Synthetic", json.dumps(data))
        self.assertTrue(all(k not in json.dumps(data) for k in example[3]))
        for cell in data["cells"]:
            a, b = cell["arms"].values()
            self.assertEqual((a["correct"], b["correct"]), (9, 11))
            self.assertEqual((a["minutes"], b["minutes"]), (16.5, 19.5))
            self.assertEqual((a["scored"], b["scored"], cell["turn_denominator"]), (14, 14, 14))
            self.assertEqual(cell["pairs"], dict(improved=3, worse=1, same=10, excluded=1))
            self.assertEqual((cell["no_alert"], cell["unknown"], b["unsupported"]), (1, 1, 1))
            self.assertAlmostEqual(b["false_alarms_per_100"], 100 / 14)

    def test_invalid_times_duplicates_and_contamination_are_not_scored(self):
        cases, readers, readings, *rest = pilot.rehearsal()
        r = readings[0]
        for seconds in (0, -1, True, math.nan, math.inf, None, "60"):
            with self.assertRaisesRegex(ValueError, "invalid time"):
                pilot.summarize(cases, readers, [replace(r, seconds=seconds)] + readings[1:], *rest)
        for slot in (replace(r.slot, reader="two"), replace(r.slot, arm="B"),
                     replace(r.slot, position=5), replace(r.slot, key="foreign")):
            with self.assertRaisesRegex(ValueError, "contaminated"):
                pilot.summarize(cases, readers, [Reading(slot, "approve", 10)] + readings[1:], *rest)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            pilot.summarize(cases, readers, readings + [r], *rest)
        with self.assertRaisesRegex(ValueError, "decision"):
            pilot.summarize(cases, readers, [replace(r, action="skip")], *rest)

    def test_repeat_and_resolution_required_without_rewriting_initial(self):
        cases, readers, readings, initial, second, final, displays = pilot.rehearsal()
        original = initial.copy()
        pilot.summarize(cases, readers, readings, initial, second, final, displays)
        self.assertEqual(original, initial)
        self.assertTrue(all(initial[k].disputed and not ref.disputed for k, ref in final.items()))
        with self.assertRaisesRegex(ValueError, "second review"):
            pilot.summarize(cases, readers, readings, initial, {}, final, displays)
        with self.assertRaisesRegex(ValueError, "unresolved"):
            pilot.summarize(cases, readers, readings, initial, second, {}, displays)
        with self.assertRaisesRegex(ValueError, "initial"):
            pilot.summarize(cases, readers, readings, {}, second, final, displays)

    def test_blind_disagreement_and_nonresponse_remain_distinct(self):
        cases = self.cases[:3]
        keys = [c.turn.key for c in cases]
        initial = dict.fromkeys(keys, Reference("approve", "complete"))
        readings = [Reading(s, "repeat", 10) for s in pilot.assign(cases, READERS)
                    if s.key == keys[0]]
        received = pilot.validate_readings(cases, READERS, readings, pilot.SEED)
        disputes, checks = pilot.review_plan(cases, received, initial)
        self.assertEqual(disputes, {keys[0]})
        self.assertEqual(len(checks), 1)
        self.assertFalse(disputes & checks)
        second = {k: Reference(None, "trace gap") for k in disputes | checks}
        with self.assertRaisesRegex(ValueError, "unresolved"):
            pilot.resolve(initial, disputes | checks, second, {})
        final = pilot.resolve(initial, disputes | checks, second, second)
        self.assertIsNone(final[keys[0]].action)

    def test_small_hand_count_with_missing_reading_and_joint_defect(self):
        cases = [Case(Turn(k, "P", True), "random") for k in "xyz"]
        readings = [Reading(s, "repeat" if s.arm == "A" else "approve", 30)
                    for s in pilot.assign(cases, READERS) if (s.key, s.arm) != ("z", "B")]
        initial = {k: Reference("approve", "ok") for k in "xyz"}
        displays = dict(x=Display(True, False, false_alarm=True),
                        y=Display(True, False, invisible_a=True, invisible_b=True),
                        z=Display(False, False))
        data = pilot.summarize(cases, READERS, readings, initial, initial, {}, displays)
        self.assertIn("missing_readings", data["gaps"])
        self.assertIn("main_quotas", data["gaps"])
        cell, = data["cells"]
        a, b = cell["arms"].values()
        self.assertEqual((a["minutes"], b["minutes"]), (1.5, 1))
        self.assertEqual((a["valid"], a["correct"], b["valid"], b["correct"]), (3, 0, 2, 2))
        self.assertEqual((a["invisible"], b["invisible"], cell["invisible_either"]), (1, 1, 1))
        self.assertEqual(cell["pairs"], dict(improved=2, worse=0, same=0, excluded=1))
        self.assertEqual(b["false_alarms_per_100"], 100 / 3)

    def test_zero_denominator_differs_from_zero_positive_turns(self):
        case = Case(Turn("x", "P", None), "random")
        ref = {"x": Reference(None, "trace lost")}
        displays = {"x": Display(False, False)}
        data = pilot.summarize([case], READERS, [], ref, ref, {}, displays)
        b = data["cells"][0]["arms"]["B"]
        self.assertIsNone(b["false_alarms_per_100"])
        self.assertEqual(b["undefined"], "no_adjudicable_turns")
        data = self.perfect([case], displays)
        self.assertEqual(data["cells"][0]["arms"]["B"]["false_alarms_per_100"], 0)
        self.assertIsNone(data["blocking_precision"])
        self.assertEqual(data["reason"], "observation_only_no_blocks")
