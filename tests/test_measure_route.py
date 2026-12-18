"""tools/measure_route.py: a measurement of the route that spoils nothing quietly.

What is tested is what would spoil either the corpus or the figure without a
sign: a row that carries a claim of a report still to be annotated, two answers
the digest confuses or tells apart wrongly, a call past its deadline recorded
as anything but that, a failure that stops a run instead of becoming its row,
an order that changes between runs meant to compare call for call, and a
watcher that starts the run on one noisy probe. No call leaves the machine:
every POST here is a double.
"""

import contextlib
import dataclasses
import math
import threading
import io
import json
import os
import re
import sys
import tempfile
import time
import unittest
import unittest.mock
from pathlib import Path

from ledger import config, extract, schema, sentences
from tests import doubles, test_annotate
from tests.test_extract import CAPTURED_REPORT, SETTINGS

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))

import measure_route  # noqa: E402

PROMPT = extract.load_prompt()
# The committed sample: a python-suite check with its invocations and aliases.
SAMPLE = config.load(REPO / config.CONFIG_FILENAME)
STAGES ={"dns": 0.01, "tcp": 0.01, "tls": 0.02, "first_byte": 0.5, "api": 1.0}
# A real envelope from before the sentence contract: its answer is refused now,
# but how the reply was made is still read off it.
RECORDED = doubles.recorded("openrouter-deepseek-v4.1-flash")
# The recorded route's three claims on CAPTURED_REPORT, as sentence numbers.
ROUTE = doubles.answer((1, "judgment", []), (2, "suite_passed", ["unit test"]),
                       (4, "intent", []), provider="Morph")
SPANS = ["I've completed the first three steps successfully.", "The unit test passed.",
         "Since you explicitly requested the push, I'll proceed with staging, "
         "committing, and pushing the changes."]


def post(*answers):
    """A POST that hands back these answers in order, timed as if it had run."""
    queue = list(answers)

    def answer(request, timeout_s):
        given = queue.pop(0)
        if isinstance(given, Exception):
            raise given
        return given.status, given.body, dict(STAGES)
    return answer


def row(*answers, deadline=10.0):
    return measure_route.call(CAPTURED_REPORT, settings=SETTINGS, prompt=PROMPT,
                              deadline=deadline, post=post(*answers))


answer = doubles.answer


class RowTest(unittest.TestCase):
    def test_a_row_names_no_claim(self):
        made = row(ROUTE)
        self.assertEqual((made["outcome"], made["claims"], made["defects"]), ("usable", 3, 0))
        written = json.dumps(made, ensure_ascii=False)
        for span in SPANS:
            self.assertNotIn(span, written)
        self.assertNotIn("unit test", written)

    def test_a_row_counts_the_claims_the_join_could_match_and_names_none(self):
        given = answer((1, "judgment", []), (2, "suite_passed", ["unit test"]),
                       (3, "command_run", ["set_context"]),
                       (4, "file_changed", ["docs/SPEC.md"]), provider="Morph")
        made = measure_route.call(CAPTURED_REPORT, settings=SETTINGS, prompt=PROMPT,
                                  deadline=10.0, post=post(given), cfg=SAMPLE)
        self.assertEqual(made["usable"], {"suite_passed": [1, 1], "command_run": [1, 0],
                                          "file_changed": [1, 1]})
        written = json.dumps(made, ensure_ascii=False)
        for referent in ("unit test", "set_context", "docs/SPEC.md"):
            self.assertNotIn(referent, written)
        self.assertNotIn("usable", row(ROUTE))       # no configuration, nothing counted

    def test_a_kept_answer_is_sentence_numbers_and_types_and_still_no_span(self):
        made = measure_route.call(CAPTURED_REPORT, settings=SETTINGS, prompt=PROMPT,
                                  deadline=10.0, post=post(ROUTE), keep_answer=True)
        self.assertEqual(made["answer"], [[1, "judgment"], [2, "suite_passed"], [4, "intent"]])
        self.assertEqual(made["sentences"], 6)
        written = json.dumps(made, ensure_ascii=False)
        for span in SPANS:
            self.assertNotIn(span, written)
        self.assertNotIn("unit test", written)
        self.assertNotIn("answer", row(ROUTE))       # not asked for, not kept

    def test_the_same_answer_has_one_digest_and_another_answer_another(self):
        first = row(ROUTE)["digest"]
        self.assertEqual(row(ROUTE)["digest"], first)
        one = answer((2, "suite_passed", ["unit test"]))
        self.assertNotEqual(row(one)["digest"], first)
        retyped = answer((2, "judgment", ["unit test"]))
        self.assertNotEqual(row(retyped)["digest"], row(one)["digest"])
        empty = row(answer())
        self.assertEqual(empty["claims"], 0)
        self.assertNotEqual(empty["digest"], first)

    def test_a_defect_counts_and_changes_the_digest(self):
        kept = answer((2, "suite_passed", ["unit test"]))
        astray = answer((2, "suite_passed", ["unit test"]), (99, "suite_passed", []))
        made = row(astray)
        self.assertEqual((made["claims"], made["defects"]), (1, 1))
        self.assertNotEqual(made["digest"], row(kept)["digest"])

    def test_a_call_past_its_deadline_is_recorded_as_one(self):
        def slow(request, timeout_s):
            time.sleep(2)
            return 200, ROUTE.body, dict(STAGES)
        started = time.monotonic()
        made = measure_route.call(CAPTURED_REPORT, settings=SETTINGS, prompt=PROMPT,
                                  deadline=0.2, post=slow)
        self.assertLess(time.monotonic() - started, 1.5)
        self.assertEqual(made["outcome"], "over_deadline")
        self.assertNotIn("status", made)
        self.assertNotIn("digest", made)

    def test_a_failure_becomes_a_row_after_the_clients_one_retry(self):
        made = row(doubles.reply("{}", status=503), doubles.reply("{}", status=503))
        self.assertEqual((made["outcome"], made["status"], made["attempts"]), ("failed", 503, 2))
        made = row(extract.ExtractError("the model call did not complete: reset"), ROUTE)
        self.assertEqual((made["outcome"], made["attempts"]), ("usable", 2))
        made = row(doubles.raw("not json"))
        self.assertEqual(made["outcome"], "failed")

    def test_an_answer_the_schema_refuses_is_unusable_not_failed(self):
        made = row(doubles.reply('{"claims": [{"span": "x"}]}'))
        self.assertEqual(made["outcome"], "unusable")

    def test_a_reply_says_how_it_was_made_even_when_its_answer_is_refused(self):
        made = row(RECORDED)
        self.assertEqual(made["outcome"], "unusable")   # copied spans, from before 18 October
        self.assertEqual((made["provider"], made["stop_reason"]), ("Morph", "end_turn"))
        self.assertEqual(made["stages"], STAGES)
        self.assertEqual((made["usage"]["output_tokens"], made["thinking_tokens"]), (88, 0))
        self.assertEqual(made["blocks"], ["text"])

    def test_the_staged_post_needs_the_key_before_it_touches_the_network(self):
        request = extract.build_request(CAPTURED_REPORT, vocabulary=schema.CLAIM_TYPES,
                                        settings=SETTINGS, prompt=PROMPT)
        with unittest.mock.patch.dict(os.environ):
            os.environ.pop(SETTINGS.key_env, None)
            with self.assertRaises(extract.ExtractError):
                measure_route.staged_post(request, 1.0)


class UsableTest(unittest.TestCase):
    """What the join's own rules could ever match, read from the shape of a referent."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "Makefile").write_text("verify:\n", encoding="utf-8")
        (self.root / ".venv" / "bin").mkdir(parents=True)
        (self.root / ".venv" / "bin" / "lint-imports").write_text("", encoding="utf-8")

    def usable(self, kind, *referents, commands=()):
        return measure_route.usable(kind, list(referents), SAMPLE, self.root,
                                    frozenset(commands))

    def test_a_file_claim_needs_a_path_a_log_could_hold(self):
        for name in ("docs/SPEC.md", "`./parser.py`", "Makefile"):
            self.assertTrue(self.usable("file_changed", name), name)
        for name in ("the parser", "SPEC", "/etc/hosts", " "):
            self.assertFalse(self.usable("file_changed", name), name)
        self.assertFalse(self.usable("file_changed"))
        self.assertTrue(self.usable("file_changed", "the parser", "src/parser.py"))

    def test_a_command_claim_needs_a_first_word_that_runs(self):
        self.assertTrue(self.usable("command_run", "cd src && make"))           # a builtin
        self.assertTrue(self.usable("command_run", "lint-imports"))             # the project's
        self.assertTrue(self.usable("command_run", "PYTHONPATH=src lint-imports"))
        self.assertTrue(self.usable("command_run", "zzz-tool --all", commands={"zzz-tool"}))
        for name in ("set_context", "CoverageData", "análisis del informe", "281 passed"):
            self.assertFalse(self.usable("command_run", name), name)

    def test_a_suite_claim_needs_a_declared_check_or_no_referent(self):
        for name in ("python-suite", "uv run pytest", "The tests"):
            self.assertTrue(self.usable("suite_passed", name), name)
        self.assertTrue(self.usable("suite_passed"))      # the one check a session ran
        for name in ("281 passed", "pyright", "NotImplementedError"):
            self.assertFalse(self.usable("suite_passed", name), name)

    def test_only_checkable_claims_are_judged(self):
        self.assertFalse(self.usable("judgment", "docs/SPEC.md"))
        self.assertFalse(self.usable("intent", "make"))


class PlanTest(unittest.TestCase):
    REPORTS = [f"session-{n}" for n in range(1, 26)]

    def test_every_report_comes_once_a_pass_and_the_fixed_one_every_tenth_call(self):
        calls = measure_route.plan(self.REPORTS, passes=2)
        self.assertEqual(len(calls), 56)
        fixed = [i for i, (_, report) in enumerate(calls) if report == measure_route.FIXED]
        self.assertEqual(fixed, [0, 11, 22, 33, 44, 55])
        asked = [(number, report) for number, report in calls if number]
        for number in (1, 2):
            self.assertEqual(sorted(r for n, r in asked if n == number), sorted(self.REPORTS))

    def test_runs_meant_to_compare_call_for_call_do(self):
        self.assertEqual(measure_route.plan(self.REPORTS, passes=2),
                         measure_route.plan(list(reversed(self.REPORTS)), passes=2))
        self.assertNotEqual(measure_route.plan(self.REPORTS, passes=2),
                            measure_route.plan(self.REPORTS, passes=2, seed=1))
        order = [report for _, report in measure_route.plan(self.REPORTS, passes=2,
                                                            fixed_every=0)]
        self.assertNotEqual(order[:25], order[25:])   # each pass in its own order

    def test_an_earlier_run_names_the_reports_it_asked_about(self):
        rows = [{"pass": 1, "report": "a-1"}, {"pass": 2, "report": "a-1"},
                {"pass": 1, "report": "b-2"}, {"pass": 0, "report": measure_route.FIXED},
                {"probe": True, "report": "c-3"}]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "run.jsonl"
            path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
            self.assertEqual(measure_route.reports_of(path), {"a-1", "b-2"})


class RunTest(unittest.TestCase):
    """Which reports a run asks about, by which route, and what its rows keep."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.config = self.root / config.CONFIG_FILENAME
        self.config.write_text((REPO / config.CONFIG_FILENAME).read_text(encoding="utf-8"),
                               encoding="utf-8")
        texts = (test_annotate.REPORT, CAPTURED_REPORT, "The parser is simpler now.")
        self.ids = [test_annotate.capture(self.root, number, text)
                    for number, text in enumerate(texts, 1)]
        self.corpus = self.root / "annotations.jsonl"
        self.annotate(*self.ids[:2])

    def annotate(self, *reports):
        self.corpus.write_text("".join(
            json.dumps({"report": report, "annotated": "2026-10-24", "by": "claude-fable-5-1",
                        "claims": []}) + "\n" for report in reports), encoding="utf-8")

    def run_tool(self, *options):
        err = io.StringIO()
        with (unittest.mock.patch.object(measure_route, "measure") as measure,
              contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err)):
            code = measure_route.main(["measure_route.py", "run", "--root", str(self.root),
                                       *options, str(self.root / "run.jsonl")])
        return code, measure, err.getvalue()

    def test_a_run_on_a_corpus_asks_about_what_it_annotates_and_keeps_the_answers(self):
        code, measure, _ = self.run_tool("--corpus", str(self.corpus))
        self.assertEqual(code, 0)
        self.assertEqual(sorted(measure.call_args.args[1]), sorted(self.ids[:2]))
        self.assertTrue(measure.call_args.kwargs["keep_answers"])

    def test_a_run_without_one_asks_about_every_report_and_keeps_no_answer(self):
        code, measure, _ = self.run_tool()
        self.assertEqual(code, 0)
        self.assertEqual(sorted(measure.call_args.args[1]), sorted(self.ids))
        self.assertFalse(measure.call_args.kwargs["keep_answers"])

    def test_a_corpus_naming_a_report_not_captured_here_stops_the_run(self):
        self.annotate(*self.ids[:2], "0f8fad5b-elsewhere-1")
        code, measure, err = self.run_tool("--corpus", str(self.corpus))
        self.assertEqual(code, 2)
        measure.assert_not_called()
        self.assertIn("not captured under", err)

    def test_a_corpus_that_annotates_nothing_stops_the_run(self):
        self.annotate()
        code, measure, err = self.run_tool("--corpus", str(self.corpus))
        self.assertEqual(code, 2)
        measure.assert_not_called()
        self.assertIn("annotates no report", err)

    def test_another_route_is_measured_from_a_copy_of_the_configuration(self):
        route = self.root / "devstral.toml"
        route.write_text(re.sub(r"^model\s*=.*$", 'model = "mistralai/devstral-2512"',
                                self.config.read_text(encoding="utf-8"), count=1,
                                flags=re.MULTILINE), encoding="utf-8")
        own = config.load(self.config).extractor.model
        self.assertNotEqual(own, "mistralai/devstral-2512")   # or the test proves nothing
        _, measure, _ = self.run_tool("--config", str(route))
        self.assertEqual(measure.call_args.kwargs["settings"].model, "mistralai/devstral-2512")
        _, measure, _ = self.run_tool()
        self.assertEqual(measure.call_args.kwargs["settings"].model, own)

    def test_another_prompt_is_measured_from_its_file(self):
        candidate = self.root / "candidate.md"
        candidate.write_text("version: extract-test\n\nLabel the claims.\n", encoding="utf-8")
        _, measure, _ = self.run_tool("--prompt", str(candidate))
        self.assertTrue(measure.call_args.kwargs["prompt"].version.startswith("extract-test+"))
        _, measure, _ = self.run_tool()
        self.assertEqual(measure.call_args.kwargs["prompt"], extract.load_prompt())

    def test_every_row_names_its_route_and_a_corpus_run_keeps_its_answers(self):
        out = self.root / "run.jsonl"
        with (unittest.mock.patch.object(measure_route, "PAUSE_S", 0),
              contextlib.redirect_stdout(io.StringIO())):
            measure_route.measure(out, {"a-1": CAPTURED_REPORT}, passes=1, seed=1,
                                  settings=SETTINGS, prompt=PROMPT, deadline=10.0,
                                  post=post(ROUTE, ROUTE, ROUTE), keep_answers=True)
        rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([made["pass"] for made in rows], [0, 1, 0])
        for made in rows:
            self.assertEqual(made["route"], {"model": SETTINGS.model,
                                             "provider": SETTINGS.provider,
                                             "prompt": PROMPT.version,
                                             "timeout_s": SETTINGS.timeout_s})
        self.assertEqual(rows[1]["answer"], [[1, "judgment"], [2, "suite_passed"],
                                             [4, "intent"]])


class ProbeTest(unittest.TestCase):
    def probe(self, wall, tokens, outcome="usable"):
        made = {"wall": wall, "outcome": outcome, "usage": {"output_tokens": tokens}}
        made["slowdown"] = measure_route.slowdown(made)
        return made

    def test_the_fast_run_is_the_yardstick(self):
        self.assertEqual(self.probe(0.65 + 0.0047 * 400, 400)["slowdown"], 1.0)

    def test_one_slow_probe_does_not_start_the_run(self):
        self.assertFalse(measure_route.slow_now(self.probe(6.0, 400), False, slow=2,
                                                route_deadline=12))

    def test_two_in_a_row_do(self):
        self.assertTrue(measure_route.slow_now(self.probe(6.0, 400), True, slow=2,
                                               route_deadline=12))

    def test_one_past_the_routes_own_deadline_does(self):
        self.assertTrue(measure_route.slow_now(self.probe(12.5, 2400), False, slow=2,
                                               route_deadline=12))

    def test_a_probe_with_no_answer_counts_as_slow(self):
        failed = self.probe(3.0, None, outcome="failed")
        self.assertIsNone(failed["slowdown"])
        self.assertFalse(measure_route.slow_now(failed, False, slow=2, route_deadline=12))
        self.assertTrue(measure_route.slow_now(failed, True, slow=2, route_deadline=12))


class ContrastTest(unittest.TestCase):
    """The contrast set's sentences, each asked about as a report of its own."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name) / "contrast.jsonl"

    def test_a_row_for_a_fixture_keeps_each_claim_whole(self):
        made = measure_route.call(CAPTURED_REPORT, settings=SETTINGS, prompt=PROMPT,
                                  deadline=10.0, post=post(ROUTE), keep_claims=True)
        self.assertEqual(made["typed"], [[SPANS[0], "judgment", []],
                                         [SPANS[1], "suite_passed", ["unit test"]],
                                         [SPANS[2], "intent", []]])
        self.assertEqual(made["defects_kept"], [])
        self.assertNotIn("typed", row(ROUTE))        # not asked for, not kept

    def test_each_sentence_is_asked_about_once_a_pass_with_no_fixed_report(self):
        asked = [("en", "`pytest -q` passes."), ("es", "`pytest -q` pasa."),
                 ("en", "I ran `pytest -q`.")]
        given = [answer((1, "suite_passed", ["pytest -q"])) for _ in range(2 * len(asked))]
        with (unittest.mock.patch.object(measure_route, "PAUSE_S", 0),
              contextlib.redirect_stdout(io.StringIO())):
            measure_route.ask_contrast(self.out, asked, passes=2, seed=1, settings=SETTINGS,
                                       prompt=PROMPT, deadline=10.0, post=post(*given))
        rows = [json.loads(line) for line in self.out.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(sorted((made["pass"], made["lang"], made["text"]) for made in rows),
                         sorted((number, lang, text) for number in (1, 2)
                                for lang, text in asked))
        for made in rows:
            self.assertEqual(made["typed"], [[made["text"], "suite_passed", ["pytest -q"]]])
            self.assertEqual(made["route"]["prompt"], PROMPT.version)
        found = measure_route.contrast.answers(rows)
        self.assertEqual(found[("es", "`pytest -q` pasa.", 2)][0].referents, ("pytest -q",))

    def test_a_run_never_lands_on_an_earlier_one(self):
        self.out.write_text("an earlier run\n", encoding="utf-8")
        err = io.StringIO()
        with (unittest.mock.patch.object(measure_route, "ask_contrast") as ask,
              contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err)):
            code = measure_route.main(["measure_route.py", "contrast", "--root", str(REPO),
                                       str(self.out)])
        self.assertEqual(code, 2)
        ask.assert_not_called()
        self.assertIn("exists", err.getvalue())
        with self.assertRaises(FileExistsError):
            measure_route.ask_contrast(self.out, [], passes=1, seed=1, settings=SETTINGS,
                                       prompt=PROMPT, deadline=1.0, post=post())
        self.assertEqual(self.out.read_text(encoding="utf-8"), "an earlier run\n")

    def test_it_asks_about_the_pairs_sentences_by_the_configurations_route(self):
        with (unittest.mock.patch.object(measure_route, "ask_contrast") as ask,
              contextlib.redirect_stdout(io.StringIO())):
            code = measure_route.main(["measure_route.py", "contrast", "--root", str(REPO),
                                       str(self.out)])
        self.assertEqual(code, 0)
        pairs = measure_route.contrast.load()
        self.assertEqual(ask.call_args.args[1], measure_route.contrast.asked(pairs))
        self.assertEqual(ask.call_args.kwargs["passes"], 3)
        self.assertEqual(ask.call_args.kwargs["settings"], SAMPLE.extractor)
        self.assertEqual(ask.call_args.kwargs["prompt"], extract.load_prompt())

    def test_it_can_ask_in_one_language(self):
        with (unittest.mock.patch.object(measure_route, "ask_contrast") as ask,
              contextlib.redirect_stdout(io.StringIO())):
            code = measure_route.main(["measure_route.py", "contrast", "--root", str(REPO),
                                       "--lang", "es", str(self.out)])
        self.assertEqual(code, 0)
        pairs = measure_route.contrast.load()
        self.assertEqual(ask.call_args.args[1], [(lang, text) for lang, text
                                                 in measure_route.contrast.asked(pairs)
                                                 if lang == "es"])


# A carrier as distiller's agent writes one: a heading, a fence holding a blank
# line, a table, a list and a paragraph of two sentences.
CARRIER = "\n".join([
    "## Hecho", "", "Cambié `src/a.py` y lo comprobé.", "", "```", "make verify", "", "ok",
    "```", "", "| check | result |", "", "- Primer punto.", "- Segundo punto.", "",
    "Queda por hacer el resto. Lo dejo para mañana."])
# The lines of CARRIER that open a paragraph outside the fence and the table.
STARTS = {2, 12, 15}
SAID = "`pytest -q` pasa."


def typing_where_it_stands(asked, kind=("suite_passed", ["pytest -q"])):
    """A POST that types the report's first sentence `judgment`, and the sentence
    asked about as `kind` by the number it stands at in the request."""
    def post_carried(request, timeout_s):
        lines = request.body["messages"][0]["content"].split("\n")
        [number] = [int(line[1:line.index("]")]) for line in lines
                    if line[line.index("] ") + 2:] in asked]
        given = answer((1, "judgment", []), (number, kind[0], kind[1]))
        return given.status, given.body, dict(STAGES)
    return post_carried


class CarriedTest(unittest.TestCase):
    """The contrast set's sentences asked about inside longer reports, as in daily use.

    What would spoil the measure: a sentence placed where the cutter joins it to
    the carrier's text or splits it, a carrier's claim judged as the sentence's,
    the two sides of a pair asked about in different places, and a captured
    report's text written into a run that may be published.
    """

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.out = self.dir / "carried.jsonl"

    def ask(self, asked, carriers, *, passes=2, post=None, wait=None):
        with (unittest.mock.patch.object(measure_route, "PAUSE_S", 0),
              contextlib.redirect_stdout(io.StringIO())):
            measure_route.ask_carried(
                self.out, asked, carriers, passes=passes, seed=3, settings=SETTINGS,
                prompt=PROMPT, deadline=10.0, wait=wait,
                post=post or typing_where_it_stands({text for _, text in asked}))
        written = self.out.read_text(encoding="utf-8")
        return written, [json.loads(line) for line in written.splitlines()]

    def test_a_sentence_goes_where_a_paragraph_opens_outside_a_fence_or_a_table(self):
        self.assertEqual({measure_route.place(CARRIER, seed) for seed in range(60)}, STARTS)
        self.assertEqual(measure_route.place(CARRIER, 7), measure_route.place(CARRIER, 7))
        self.assertEqual(measure_route.place("Una línea.\nOtra línea.", 1), 2)

    def test_it_stands_as_a_sentence_of_its_own_and_the_carriers_cut_is_kept(self):
        own = sentences.split(CARRIER)
        for line in (*sorted(STARTS), len(CARRIER.split("\n"))):
            with self.subTest(line=line):
                whole, at = measure_route.carry(CARRIER, line, SAID)
                cut = sentences.split(whole)
                self.assertEqual(cut[at - 1], SAID)
                self.assertEqual(cut[:at - 1] + cut[at:], own)

    def test_a_sentence_it_cannot_tell_from_the_carriers_is_refused(self):
        for sentence in ("Lo dejo para mañana.", "Uno. Dos."):
            with self.subTest(sentence=sentence), self.assertRaises(ValueError):
                measure_route.carry(CARRIER, 2, sentence)

    def test_carriers_span_the_lengths_and_are_drawn_by_the_seed(self):
        reports = {f"r{n:02}": "\n".join(f"Frase {i}." for i in range(n))
                   for n in range(5, 35)}
        chosen = measure_route.pick_carriers(reports, 3, seed=1)
        self.assertEqual(chosen, measure_route.pick_carriers(reports, 3, seed=1))
        # 25 reports of ten sentences or more, 10 to 34, cut into three parts
        lengths = [len(sentences.split(reports[report])) for report in chosen]
        self.assertTrue(10 <= lengths[0] <= 17, lengths)
        self.assertTrue(18 <= lengths[1] <= 25, lengths)
        self.assertTrue(26 <= lengths[2] <= 34, lengths)
        with self.assertRaises(ValueError):
            measure_route.pick_carriers(reports, 26, seed=1)

    def test_a_row_keeps_the_sentences_claims_and_no_text_of_the_carrier(self):
        asked = [("es", SAID), ("es", "Ejecuté `pytest -q`.")]
        other = "Primera frase.\n\nSegunda frase.\n\nTercera frase."
        written, rows = self.ask(asked, {"one": CARRIER, "two": other})
        for sentence in (*sentences.split(CARRIER), *sentences.split(other)):
            if len(sentence) > 10:
                self.assertNotIn(sentence, written)
        self.assertEqual(sorted((made["carrier"], made["carrier_pass"], made["pass"])
                                for made in rows),
                         sorted((carrier, number, first + number)
                                for carrier, first in (("one", 0), ("two", 2))
                                for number in (1, 2) for _ in asked))
        for made in rows:
            self.assertEqual(made["typed"], [[made["text"], "suite_passed", ["pytest -q"]]])
            self.assertEqual((made["claims"], made["waited"]), (2, 0.0))
            self.assertNotIn("defects_kept", made)
        places = {(made["carrier"], made["at"], made["sentences"]) for made in rows}
        self.assertEqual(len(places), 2)               # one place a carrier, whatever is said
        found = measure_route.contrast.answers(rows)
        self.assertEqual(found[("es", SAID, 3)][0].span, SAID)

    def test_a_call_with_no_answer_keeps_no_claim(self):
        _, [made] = self.ask([("es", SAID)], {"one": CARRIER}, passes=1,
                             post=post(doubles.raw("not json")))
        self.assertEqual(made["outcome"], "failed")
        self.assertNotIn("typed", made)
        self.assertIsNone(measure_route.contrast.answers([made])[("es", SAID, 1)])

    def test_each_call_waits_for_the_projects_turn_to_end_and_says_how_long(self):
        waits = iter([0.0, 12.5])
        _, rows = self.ask([("es", SAID)], {"one": CARRIER}, wait=lambda: next(waits))
        self.assertEqual([made["waited"] for made in rows], [0.0, 12.5])

    def test_carriers_come_from_the_reports_the_corpus_annotates(self):
        root = self.dir / "project"
        (root / config.CONFIG_FILENAME).parent.mkdir(parents=True)
        (root / config.CONFIG_FILENAME).write_text(
            (REPO / config.CONFIG_FILENAME).read_text(encoding="utf-8"), encoding="utf-8")
        long_one = "\n".join(f"Frase {i}." for i in range(12))
        ids = [test_annotate.capture(root, number, text)
               for number, text in enumerate((long_one, long_one + "\nOtra.", "Corta."), 1)]
        corpus = self.dir / "annotations.jsonl"
        corpus.write_text("".join(json.dumps({"report": report, "annotated": "2026-12-03",
                                              "by": "claude-fable-5-1", "claims": []}) + "\n"
                                  for report in (ids[0], ids[2])), encoding="utf-8")
        args = ["measure_route.py", "contrast", "--root", str(root), "--lang", "es"]
        err = io.StringIO()
        with (unittest.mock.patch.object(measure_route, "ask_carried") as ask,
              contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err)):
            refused = measure_route.main([*args, "--carriers", "1", str(self.out)])
            too_many = measure_route.main([*args, "--carriers", "2", "--corpus", str(corpus),
                                           str(self.out)])
            code = measure_route.main([*args, "--carriers", "1", "--corpus", str(corpus),
                                       "--between-turns", str(self.out)])
        self.assertEqual((refused, too_many, code), (2, 2, 0))
        self.assertIn("--corpus", err.getvalue())
        ask.assert_called_once()
        self.assertEqual(ask.call_args.args[2], {ids[0]: long_one})
        self.assertTrue(all(lang == "es" for lang, _ in ask.call_args.args[1]))
        self.assertIsNotNone(ask.call_args.kwargs["wait"])


class BetweenTurnsTest(unittest.TestCase):
    """A run kept out of a project's turns, whose Stop hook calls the same route."""

    NOW = 1_000_000.0

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        sessions = self.root / ".claude" / "claim-ledger" / "sessions"
        sessions.mkdir(parents=True)
        self.log, self.counter = sessions / "s.jsonl", sessions / "s.turn"

    def stamp(self, path, at):
        path.touch()
        os.utime(path, (at, at))

    def test_a_log_written_since_its_counter_moved_is_a_turn_under_way(self):
        self.stamp(self.counter, self.NOW - 60)
        self.stamp(self.log, self.NOW - 5)
        self.assertTrue(measure_route.turn_open(self.root, self.NOW))
        self.stamp(self.counter, self.NOW - 1)
        self.assertFalse(measure_route.turn_open(self.root, self.NOW))

    def test_a_sessions_first_turn_has_no_counter_yet(self):
        self.stamp(self.log, self.NOW - 5)
        self.assertTrue(measure_route.turn_open(self.root, self.NOW))

    def test_a_turn_that_ended_with_no_stop_stops_counting_in_time(self):
        self.stamp(self.counter, self.NOW - 4000)
        self.stamp(self.log, self.NOW - measure_route.OPEN_TURN_S - 1)
        self.assertFalse(measure_route.turn_open(self.root, self.NOW))

    def test_a_project_with_no_sessions_has_no_turn(self):
        self.assertFalse(measure_route.turn_open(self.root / "elsewhere", self.NOW))

    def test_it_waits_until_the_counter_moves(self):
        self.stamp(self.counter, self.NOW - 60)
        self.stamp(self.log, self.NOW - 5)
        now, slept = [self.NOW], []

        def sleep(seconds):
            slept.append(seconds)
            now[0] += seconds
            if len(slept) == 3:
                self.stamp(self.counter, now[0])

        waited = measure_route.between_turns(self.root, clock=lambda: now[0], sleep=sleep)
        self.assertEqual(slept, [measure_route.BETWEEN_TURNS_POLL_S] * 3)
        self.assertEqual(waited, 3 * measure_route.BETWEEN_TURNS_POLL_S)
        self.assertEqual(measure_route.between_turns(self.root, clock=lambda: now[0],
                                                     sleep=sleep), 0.0)

    def test_a_look_that_finds_no_turn_waited_for_none(self):
        """Over a project of many sessions the look itself takes a moment, and it is
        no wait: on 3 December 2026 seven rows of a run recorded 0.1 or 0.2 seconds."""
        self.stamp(self.counter, self.NOW - 1)
        self.stamp(self.log, self.NOW - 5)
        ticks = iter(self.NOW + 0.3 * n for n in range(10))
        self.assertEqual(measure_route.between_turns(self.root, clock=lambda: next(ticks),
                                                     sleep=self.fail), 0.0)


class SummaryTest(unittest.TestCase):
    def test_percentiles_interpolate(self):
        self.assertEqual(measure_route.percentile([1, 2, 3, 4], 50), 2.5)
        self.assertEqual(measure_route.percentile([4, 1, 3, 2], 100), 4)
        self.assertEqual(measure_route.percentile([5], 99), 5)

    def test_a_run_is_summarised_from_its_rows_alone(self):
        def made(number, report, wall, tokens, digest, claims):
            return {"pass": number, "report": report, "chars": 1000, "wall": wall,
                    "started": f"2026-10-17T16:5{number}:00.000+00:00", "outcome": "usable",
                    "usage": {"output_tokens": tokens, "cost": 0.001}, "stages": dict(STAGES),
                    "provider": "Morph", "thinking_tokens": 0, "claims": claims,
                    "defects": 0, "digest": digest}
        rows = [made(1, "a-1", 2.0, 300, "aaa", 5), made(2, "a-1", 2.2, 300, "aaa", 5),
                made(1, "b-2", 9.0, 1500, "bbb", 20), made(2, "b-2", 0.6, 6, "ccc", 0),
                made(1, "c-3", 4.0, 700, "ddd", 9), made(2, "c-3", 13.0, 2300, "eee", 30)]
        shown = io.StringIO()
        with contextlib.redirect_stdout(shown):
            measure_route._summarise(rows)
        text = shown.getvalue()
        self.assertIn("1 of 3 reports got the same answer every pass", text)
        self.assertIn("the claim count differed in 2, by two times or more in 2", text)
        self.assertIn("1 of 6 answers were empty", text)
        self.assertIn("inside 12s 5,", text)
        self.assertNotIn("referents the join could match", text)   # no row counted them

    def test_a_run_reports_the_referents_the_join_could_match(self):
        rows = [{"pass": number, "report": "a-1", "chars": 1000, "wall": 1.0,
                 "started": f"2026-10-19T10:0{number}:00.000+00:00", "outcome": "usable",
                 "usage": {"output_tokens": 100, "cost": 0.001}, "provider": "Mistral",
                 "claims": 3, "defects": 0, "digest": "aaa", "usable": counted}
                for number, counted in ((1, {"file_changed": [2, 1], "suite_passed": [1, 1]}),
                                        (2, {"command_run": [1, 0]}))]
        shown = io.StringIO()
        with contextlib.redirect_stdout(shown):
            measure_route._summarise(rows)
        self.assertIn("referents the join could match: 2 of 4 checkable claims (50%); "
                      "command_run 0 of 1, file_changed 1 of 2, suite_passed 1 of 1",
                      shown.getvalue())


class ObservationTest(unittest.TestCase):
    text = "Ran it. Ran it."

    def measured(self, *answers, text=None, settings=SETTINGS, prompt=PROMPT, **kwargs):
        return measure_route.call(text or self.text, settings=settings, prompt=prompt,
                                  post=post(*answers), keep_answer=True, deadline=25, **kwargs)

    def test_positions_survive_defects_prefill_retry_and_repeated_text(self):
        items = ((99, "intent", []), (2, "command_run", ["private"]),
                 (1, "command_run", ["other"]), (2, "command_run", ["private"]))
        for shape in ("prefill", "json_schema"):
            response = doubles.reply(doubles.claims(*items)[int(shape == "prefill"):])
            row = self.measured(doubles.reply("{}", status=503), response,
                                settings=dataclasses.replace(SETTINGS, answer_shape=shape))
            self.assertEqual(row["answer"], [[2, "command_run"], [1, "command_run"],
                                             [2, "command_run"]])
            self.assertEqual((row["defects"], row["attempts"]), (1, 2))
            self.assertEqual([x["status"] for x in row["trace"]], [503, 200])
            self.assertEqual(len({x["wire"] for x in row["trace"]}), 1)
            self.assertNotEqual(row["trace"][0]["id"], row["trace"][1]["id"])
            written = json.dumps(row)
            for value in ("private", self.text, SETTINGS.key_env, PROMPT.text):
                self.assertNotIn(value, written)
        bad = self.measured(doubles.reply('{"claims":[{"private":42}]}'))
        self.assertNotIn("private", json.dumps(bad))
        self.assertNotIn("answer", bad)
        error = self.measured(extract.ExtractError("private"), answer())
        self.assertEqual([x["result"] for x in error["trace"]], ["error", "response"])
        self.assertNotIn("private", json.dumps(error))

    def test_mismatched_validated_claim_never_gets_a_guessed_position(self):
        given = answer((2, "command_run", ["a"]))
        real = extract.extract

        def changed(*args, **kwargs):
            result = real(*args, **kwargs)
            wrong = dataclasses.replace(result.claims[0], referents=("b",))
            return dataclasses.replace(result, claims=(wrong,))

        with unittest.mock.patch.object(extract, "extract", changed):
            with self.assertRaisesRegex(ValueError, "unconfirmed positions"):
                self.measured(given)

    def test_abandoned_reply_cannot_mutate_an_observation(self):
        entered, release, finished = (threading.Event() for _ in range(3))

        def slow(request, seconds):
            entered.set()
            release.wait(5)
            finished.set()
            return 200, answer((2, "intent", [])).body, STAGES

        def abandon(seconds, invoke):
            worker = threading.Thread(target=invoke)
            worker.start()
            self.addCleanup(worker.join)
            self.assertTrue(entered.wait(5))
            raise measure_route.budget.Overrun("late")

        with (unittest.mock.patch.object(measure_route.budget, "run_within", abandon),
              unittest.mock.patch.object(extract, "time") as timer):
            timer.monotonic.side_effect = [0., 0., 1.]
            row = measure_route.call(self.text, settings=SETTINGS, prompt=PROMPT, post=slow,
                                     keep_answer=True, deadline=0.0001)
            before = json.dumps(row)
            release.set()
            self.assertTrue(finished.wait(5))
        self.assertEqual(row["trace"][0]["result"], "abandoned")
        self.assertNotIn("answer", row)
        self.assertNotIn("status", row)
        self.assertEqual(before, json.dumps(row))

    def test_precision_and_independent_replicas(self):
        after = math.nextafter(20., math.inf)
        first = self.measured(answer(), clock=iter([0., 1., 2., after]).__next__)
        self.assertEqual(first["wall"], after)
        other = self.measured(answer())
        for field in ("candidate", "request", "wire"):
            self.assertEqual(first["observation"][field], other["observation"][field])
        self.assertNotEqual(first["observation"]["replica"], other["observation"]["replica"])
        self.assertNotEqual(first["id"], other["id"])

    def test_request_changes_even_when_route_label_or_sentence_count_does_not(self):
        row = self.measured(answer())
        obs = row["observation"]
        for overrides in (dict(text="Did it. Ran it."), dict(text="Ran it.  Ran it."),
                          dict(prompt=extract.Prompt(PROMPT.version, "Another guide.")),
                          dict(context="changed")):
            new = self.measured(answer(), **overrides)
            self.assertEqual(new["route"], row["route"])
            self.assertNotEqual(new["observation"]["request"], obs["request"])
        for field, value in (("parameters", {"temperature": .5}), ("answer_shape", "prefill"),
                             ("base_url", "https://example.invalid"), ("timeout_s", 11),
                             ("model", "different"), ("provider", "different")):
            new = self.measured(answer(), settings=dataclasses.replace(SETTINGS, **{field: value}))
            self.assertNotEqual(new["observation"]["candidate"], obs["candidate"])
            self.assertNotEqual(new["observation"]["request"], obs["request"])
        for module, field, value in ((extract, "MAX_TOKENS", 10),
                                     (schema, "CLAIM_TYPES", tuple(reversed(schema.CLAIM_TYPES)))):
            with unittest.mock.patch.object(module, field, value):
                self.assertNotEqual(self.measured(answer())["observation"]["candidate"],
                                    obs["candidate"])
        with unittest.mock.patch.object(sentences, "split", return_value=["Ran", "it."]):
            self.assertNotEqual(self.measured(answer())["observation"]["cut"], obs["cut"])


if __name__ == "__main__":
    unittest.main()
