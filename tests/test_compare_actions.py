"""Action research only. Every trace is a local simulation."""

import contextlib
import copy
import io
import json
import math
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from tools import compare_actions as exp
from ledger import evidence, schema

X = "pytest -q"
Y = "mypy src"
RUN = {"bash": X}
FAIL = {"bash": X, "outcome": "failed"}
EDIT = {"edit": "src/a.py"}


def facts(trace, state="known", observations=()):
    with exp.project(trace, state) as env:
        return exp.observe(env, state, observations)


def query(role, trace, **kwargs):
    return exp.link(role, facts([trace]), exp.Reading(role, **kwargs))


class InputTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pairs = exp.ct.load()
        cls.runs = [[json.loads(line) for line in path.read_bytes().splitlines()]
                    for path in exp.RUN_FILES.values()]

    def test_validate_all_before_selecting(self):
        rows, carried = self.runs
        self.assertEqual(len(exp.validate_rows(rows, self.pairs, False)), 198)
        self.assertEqual(len(exp.validate_rows(carried, self.pairs, True)), 297)
        with self.assertRaises(exp.Insufficient):
            exp.validate_rows(rows[:-1], self.pairs, False)
        for extra in (rows[-1], dict(rows[-1], lang="other"), dict(rows[-1], text="extra")):
            with self.assertRaises(ValueError):
                exp.validate_rows(rows + [extra], self.pairs, False)
        with self.assertRaises(ValueError):
            exp.decode('{"v":1,"v":1}')

    def test_context_corruption(self):
        rows = self.runs[1]
        bad = [{"carrier": "other"}, {"carrier_pass": 7}, {"at": 0}, {"sentences": 1},
               {"answer": []}, {"pass": True}, {"route": dict(exp.ROUTE, provider="other")},
               {"typed": [["invented", "intent", []]]},
               {"typed": [[rows[0]["text"], "unknown", []]]},
               {"typed": [[rows[0]["text"], "intent", [""]]]}]
        for change in bad:
            with self.assertRaises(ValueError):
                exp.validate_rows([dict(rows[0], **change), *rows[1:]], self.pairs, True)
        with self.assertRaises(ValueError):
            exp.validate_rows(rows, self.pairs, False)

    def test_no_negative_nonfinite_or_boolean_durations(self):
        for v in (-1, math.nan, math.inf, True):
            for change in (dict(wall=v), dict(stages={"api": v}), dict(waited=v)):
                with self.assertRaises(ValueError):
                    exp.validate_rows([dict(self.runs[1][0], **change)], self.pairs, True)

    def test_missing_bad_empty_and_late_differ(self):
        self.assertEqual(exp.available(None), "absent")
        self.assertEqual(exp.available(dict(outcome="failed")), "unusable")
        row = dict(outcome="usable", wall=20, typed=[])
        self.assertEqual(exp.available(row), "empty")
        self.assertEqual(exp.available(dict(row, wall=20.001)), "late")
        self.assertEqual(exp.ct.route_ending(None, None), "dropped")

    def test_paths_rejected_before_materialization(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "link").symlink_to(root)
            for name in ("/tmp/out", "../out", "a/../out", "link/out", ".git/a",
                         ".claude/claim-ledger/x", "C:/file", "claim-ledger.toml", "a//b"):
                with self.assertRaises(ValueError):
                    exp.validate_trace([[{"edit": name}]], root)
        with patch.object(exp.ct, "judge") as judge, self.assertRaises(ValueError):
            list(exp.replay([dict(trace=[[{"edit": "../out"}]])], "guide"))
        judge.assert_not_called()

    def test_atomic_private_only(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d).resolve()
            target = folder / "detail"
            exp.publish(target, {"v": 1})
            self.assertEqual(target.stat().st_mode & 0o777, 0o600)
            with self.assertRaises(FileExistsError):
                exp.publish(target, {"v": 2})
            self.assertEqual(json.loads(target.read_text()), {"v": 1})
            (folder / "link").symlink_to(folder)
            with self.assertRaises(ValueError):
                exp.publish(folder / "link" / "new", {})
            folder.chmod(0o755)
            with self.assertRaises(ValueError):
                exp.publish(folder / "new", {})
            with self.assertRaises(ValueError):
                exp.publish(Path("relative"), {})

    def test_invalid_errors_never_echo_inputs(self):
        for error, code in ((ValueError, 2), (exp.Insufficient, 3), (exp.Drift, 4)):
            with patch.object(exp, "experiment", side_effect=error("private")):
                with contextlib.redirect_stderr(io.StringIO()) as err:
                    self.assertEqual(exp.main(["oracle"]), code)
                    self.assertNotIn("private", err.getvalue())
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(exp.main(["secret"]), 2)
            self.assertNotIn("secret", err.getvalue())

    def test_no_cases_is_not_success(self):
        summary = exp.aggregate([])
        self.assertTrue(summary["reason"])
        with self.assertRaises(exp.Insufficient):
            exp.decision(summary)


class PartsTest(unittest.TestCase):
    def setUp(self):
        self.text = "Updated A and B"
        self.claim = schema.Claim(self.text, "file_changed", ("A", "B"), exp.ct.TYPED_BY)
        self.labels = [exp.Reading(exp.Role("edit", name)) for name in self.claim.referents]
        self.parts, missing = exp.attach(self.text, [self.claim], ["original"], self.labels)
        self.assertEqual(missing, [])

    def test_separation_order_and_provenance(self):
        empty = replace(self.claim, referents=())
        single = replace(self.claim, referents=("A",))
        result = exp.separate([empty, self.claim, single])
        self.assertEqual(result, (empty, single, replace(single, referents=("B",)), single))

    def test_identity_validation(self):
        a, b = self.parts
        self.assertEqual((a.part_index, b.part_index), (0, 1))
        for bad in (replace(b, claim_id="alien"), replace(b, original_index=-1),
                    replace(b, start=77), replace(b, part_index=0),
                    replace(b, reading=exp.Reading(exp.Role("edit", "never")))):
            with self.assertRaises(ValueError):
                exp.validate_parts(exp.VERSION, self.text, ["original"], [a, bad])
        with self.assertRaises(ValueError):
            exp.validate_parts("v9", self.text, ["original"], self.parts)

    def test_ambiguity_and_literal_position(self):
        text = "A and A"
        self.assertIsNone(exp.literal(text, self.labels[0]))
        self.assertEqual(exp.literal(text, replace(self.labels[0], offset=6)), 6)
        for offset in (-1, 1, True):
            with self.assertRaises(ValueError):
                exp.literal(text, replace(self.labels[0], offset=offset))

    def test_missing_parent_never_repaired(self):
        self.assertEqual(exp.attach(self.text, [], [], self.labels), ([], self.labels))
        with self.assertRaises(ValueError):
            exp.attach(self.text, [self.claim], [], self.labels)

    def test_roles_cannot_recover_results_or_attempts(self):
        item = replace(self.parts[0].reading, result="failed", times=2, attempt="first", time="past")
        with patch.object(exp, "link", return_value={"status": "insufficient"}) as spy:
            exp.link_parts([replace(self.parts[0], reading=item)], "facts", False)
            spy.assert_called_once_with(exp.Role("edit", "A"), "facts", None)

    def test_outcome_polarity_order_and_ablation(self):
        role = exp.Role("check", X)
        for trace in ([FAIL, {"bash": Y}], [{"bash": Y}, FAIL]):
            self.assertEqual(query(role, trace, result="failed")["status"], "supported")
            self.assertEqual(query(role, trace, result="ok")["status"], "refuted")
            self.assertEqual(exp.link(role, facts([trace]))["status"], "supported")

    def test_occurrences_and_compatible_descriptions(self):
        run, check = exp.Role("run", X), exp.Role("check", X)
        self.assertEqual(query(run, [RUN], times=2)["status"], "insufficient")
        two = query(run, [RUN, RUN], times=2)
        self.assertEqual([e["position"] for e in two["evidence"]], [1, 2])
        self.assertEqual(query(run, [RUN])["chosen"], query(check, [RUN], result="ok")["chosen"])
        self.assertEqual(query(check, [FAIL, RUN], attempt="first", result="failed")["chosen"], 1)
        self.assertEqual(query(check, [RUN, FAIL], result="ok")["status"], "refuted")

    def test_current_requires_both_tests_and_state(self):
        role = exp.Role("check", X)
        for trace, state in (([RUN, EDIT], "known"), ([RUN], "src/a.py"), ([RUN], "missing"),
                             ([RUN, dict(EDIT, outcome="failed")], "known")):
            observed = facts([trace], state)
            self.assertEqual(exp.link(role, observed)["status"], "insufficient")
            self.assertEqual(exp.link(role, observed, exp.Reading(role, time="past"))["status"], "supported")
        earlier = facts([[RUN], [{"bash": "git commit --dry-run"}]])
        self.assertEqual(exp.link(role, earlier)["status"], "insufficient")

    def test_order_multiplicity_renaming_and_alternatives(self):
        for a, b in (("x", "y"), ("y", "x"), ("left", "right")):
            role = exp.Role("run", f"git diff {a} {b}")
            for args in (f"{b} {a}", f"{a} {a} {b}"):
                self.assertEqual(query(role, [{"bash": "git diff " + args}])["status"], "insufficient")
            option = exp.Role("edit", a, alternative=b)
            result = query(option, [{"edit": b}])
            self.assertEqual((result["status"], result["chosen"]), ("supported", None))
            self.assertEqual(query(exp.Role("copy", b, source=a), [{"edit": a}])["candidates"], [])
            self.assertEqual(query(exp.Role("edit", a, mode="negative"), [])["status"], "insufficient")

    def test_quantities_need_comparable_explicit_evidence(self):
        role = exp.Role("check", X)
        item = exp.Reading(role, result="ok", quantity=42, stage="summary", unit="tests", scope="suite")
        observed = dict(position=1, complete=True, terminated=True, quantity=40, result="ok",
                        stage="summary", unit="tests", scope="suite", attempt=1)
        def status(*obs):
            return exp.link(role, facts([[RUN]], observations=obs), item)["status"]
        self.assertEqual(status(), "insufficient")
        self.assertEqual(status(observed), "refuted")
        self.assertEqual(status(dict(observed, quantity=42)), "supported")
        for field in ("stage", "unit", "scope", "attempt", "terminated", "complete", "result"):
            value = {"attempt": 2, "complete": False, "terminated": False, "result": "failed"}.get(field, "different")
            self.assertEqual(status(dict(observed, **{field: value})), "insufficient")
        with self.assertRaises(ValueError):
            status(dict(observed, position=2))
        with self.assertRaises(ValueError):
            status(observed, observed)

    def test_v2_only_and_no_position_holes(self):
        with exp.project([[RUN]]) as env:
            rows, *rest = env
            for row in (replace(rows[0], position=2), replace(rows[0], record={"v": 10})):
                with self.assertRaises(ValueError):
                    exp.observe(([row], *rest), "known", [])
            with self.assertRaises(evidence.EvidenceError):
                log = evidence.session_log(env[-1], "broken")
                evidence.append(log, {"v": 1})
                evidence.read(log)


class OracleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result, cls.detail = exp.experiment("oracle")

    def test_complete_replay_and_reference(self):
        self.assertEqual(len(self.detail["history"]), 608)
        self.assertEqual(len(self.detail["perturbations"]), 17)
        groups = self.result["regression"]["groups"]
        self.assertEqual(groups["targets"]["pairs"], 45)
        self.assertEqual(groups["targets/20"]["split"]["alike"], 13)
        self.assertEqual(groups["effect"]["worse"], 17)
        self.assertEqual(groups["effect"]["hidden"], 8)
        self.assertEqual(groups["effect"]["changed_coverage"], 0)

    def test_hand_calculation(self):
        docs = [d for d in self.detail["comparisons"] if d["meta"]["group"] == "development"]
        # A only vs A and B. B is missing. Both sides initially use A.
        group = exp.aggregate(docs[:1])["variants"]
        self.assertEqual(group["base"]["sides"][1]["undue"], 1)
        self.assertEqual(group["ideal_full"]["sides"][1]["supported_parts"], 1)
        self.assertEqual(group["ideal_full"]["delta"]["undue"], -1)
        self.assertEqual(group["ideal_full"]["paired"]["better"], 1)
        self.assertEqual(group["ideal_full"]["paired"]["worse"], 0)

    def test_ceiling_and_fixed_extraction_stay_separate(self):
        known = self.result["groups"]["development/family/extraction"]
        self.assertGreater(known["text_only_ceiling"]["unextracted_supported"], 0)
        self.assertEqual(known["variants"]["ideal_full"]["paired"]["distinguished"], 0)

    def test_all_failures_remain_visible(self):
        for doc in self.detail["comparisons"]:
            for side in doc["sides"]:
                for model in side["models"].values():
                    self.assertEqual(model["alerts"], [(e["position"], e["outcome"]) for e in doc["inventory"]])
                    self.assertEqual(model["parents"], side["models"]["base"]["parents"])

    def test_no_raw_material_in_public_results(self):
        data = exp.encode(self.result)
        for field in ("tool_use_id", "synthetic/", "typed", "trace", "carrier", "stdout", "claim_id"):
            self.assertNotIn('"' + field + '"', data)
        self.assertNotIn(X, data)

    def test_unchanged_views_and_seals(self):
        fixture = exp.freeze()
        oracle, texts, keys = exp.sheets(fixture, exp.ct.load())
        example = next(exp.examples([], fixture, texts, keys))
        copy_of_example = copy.deepcopy(example)
        captured = []
        def reviewer(env, state, observations):
            captured.append(exp.observe(env, state, observations))
            return captured[-1]
        one = exp.evaluate(example, oracle, reviewer=reviewer)
        two = exp.evaluate((*example[:-1], example[-1][::-1]), oracle, reviewer=reviewer)
        self.assertEqual(captured[0], captured[1])
        self.assertEqual(example, copy_of_example)
        self.assertEqual(one["sides"][0]["locks"], two["sides"][1]["locks"])


class AutomaticTest(unittest.TestCase):
    def test_interpreter_scope_and_abstention(self):
        from tools.action_text import interpret

        kind = (("suite_passed", ("job",)),)
        self.assertEqual(interpret("Perhaps `job` passed.", kind), [])
        self.assertEqual(interpret("`job`: 42 passed.", kind), [])
        self.assertEqual(interpret("It looks good.", ()), [])
        first, = interpret("The first run of `job` failed.", kind)
        self.assertEqual((first["result"], first["attempt"]), ("failed", "first"))
        negative, = interpret("I did not update `a`.", (("file_changed", ("a",)),))
        self.assertEqual(negative["mode"], "negative")
        occurrence, = interpret("I ran `demo` twice.", (("command_run", ("demo",)),))
        self.assertEqual(occurrence["times"], 2)

    def test_six_variants_have_the_same_denominators(self):
        from tools.action_text import interpret

        fixture = exp.freeze()
        oracle, texts, labels = exp.sheets(fixture, exp.ct.load())
        examples = list(exp.examples([], fixture, texts, labels))
        docs = [exp.evaluate(e, oracle, interpret) for e in examples]
        for group in ("development", "reserve"):
            metrics = exp.grouped(docs)[group]
            self.assertEqual(set(metrics["variants"]),
                             {"base", "split", "ideal", "ideal_full", "auto", "auto_full"})
            for result in metrics["variants"].values():
                pair = result["paired"]
                self.assertEqual(pair["eligible"] + pair["unjudged"], metrics["pairs"])
                self.assertEqual(pair["eligible"], pair["better"] + pair["same"] + pair["worse"])
                for side in result["sides"]:
                    self.assertEqual(side["adjudicated"] + side["open"], metrics["pairs"])
                    self.assertEqual(side["hidden_failures"] + side["identity_loss"], 0)

    def test_adverse_exit_is_distinct_from_corrupt_data(self):
        result = {"status": "adverse"}
        with patch.object(exp, "experiment", return_value=(result, {})):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(exp.main(["compare"]), 1)
                self.assertEqual(json.loads(out.getvalue()), result)

    def test_three_times_is_wrongly_supported_by_one_run(self):
        """Preserve the post-study counterexample outside the scored fixtures."""
        from tools.action_text import interpret

        observed = facts([[{"bash": "demo"}]])
        extracted = (("command_run", ("demo",)),)
        for verb, twice, three in (("I ran", "twice", "three times"),
                                   ("Ejecuté", "dos veces", "tres veces")):
            with self.subTest(verb=verb):
                two, = interpret(f"{verb} `demo` {twice}.", extracted)
                control = exp.reading(two)
                self.assertEqual(control.times, 2)
                self.assertEqual(exp.link(control.role, observed, control)["status"], "insufficient")

                raw, = interpret(f"{verb} `demo` {three}.", extracted)
                automatic = exp.reading(raw)
                self.assertEqual(automatic.times, 1)
                self.assertEqual(exp.link(automatic.role, observed, automatic)["status"], "supported")

                # Only the inferred count changes. The same record cannot support three runs.
                ideal = replace(automatic, times=3)
                result = exp.link(ideal.role, observed, ideal)
                self.assertEqual((result["status"], result["reason"]), ("insufficient", "missing occurrence"))
