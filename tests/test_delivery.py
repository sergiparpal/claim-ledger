"""Stop worker, public pipe and independently launched band, all in a private project."""

import fcntl
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch

from tests import test_turn
from tests.test_band import BAND_PY, answer, prompt, system_message
from ledger import calibration, delivery, evidence, transaction

WORKER = Path(__file__).with_name("test_supervisor.py").resolve()
REPORT = "The tests pass."


class DeliveryTest(test_turn.PipelineTest):
    def setUp(self):
        super().setUp()
        self.capture_off()
        self.check(outcome="failed")
        self.transcript = self.root / (test_turn.SESSION + ".jsonl")
        self.slot = self.root / evidence.STATE_DIR / "delivery" / (test_turn.SESSION + ".json")
        self.env = {"PATH": os.environ.get("PATH", ""), "CLAUDE_PROJECT_DIR": str(self.root)}
        self.rows(prompt(prompt_id=test_turn.PROMPT), self.answer_row())

    def answer_row(self, text=REPORT, **changes):
        return {**answer(text), "sessionId": test_turn.SESSION, **changes}

    def rows(self, *rows):
        with self.transcript.open("a", encoding="utf-8") as out:
            for row in rows:
                out.write(json.dumps(row) + "\n")

    def launch(self, stdout=subprocess.PIPE, mode="ok", **changes):
        payload = self.payload(last_assistant_message=REPORT, transcript_path=str(self.transcript))
        payload.update(changes)
        result = subprocess.run([sys.executable, "-IB", str(WORKER)], cwd=self.root,
                                input=json.dumps(payload).encode(), timeout=6, stdout=stdout,
                                stderr=subprocess.PIPE, env=dict(self.env, FAULT=mode))
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        return result.stdout

    def reader(self, *args, code=0):
        result = subprocess.run([sys.executable, "-I", str(BAND_PY), str(self.transcript),
                                 *args], cwd=self.root, timeout=4, capture_output=True, env=self.env)
        self.assertEqual((result.returncode, result.stderr), (code, b""))
        if result.stdout:
            return json.loads(result.stdout)

    def ack(self, item, code=0):
        self.reader("--ack", item["receipt"], code=code)

    def recovered(self):
        view = self.reader("answer")
        self.assertEqual(view["level"], "error")
        self.assertTrue(view.get("recovered"), view)
        self.assertIn("UNKNOWN", view["band"])
        self.assertIn("local summary", view["band"])
        self.assertIn("CONTRADICTED", view["band"])
        self.assertIn("1 failed", view["appendix"])
        self.assertIn("log 1", view["appendix"])
        self.assertIn("local summary", view["appendix"])
        self.assertRegex(view["receipt"], r"^[a-f0-9]{64}$")
        self.assertTrue(self.slot.exists())
        return view

    def missing(self):
        view = self.reader("answer")
        self.assertIsNone(view["appendix"])
        self.assertIn("UNKNOWN", view["band"])
        self.assertEqual(view["level"], "error")
        self.assertNotIn("receipt", view)

    def test_closed_pipe_keeps_private_summary_until_explicit_receipt(self):
        read_fd, fd = os.pipe()
        os.close(read_fd)
        try:
            self.launch(fd)
        finally:
            os.close(fd)
        self.assertFalse(self.reports.exists())
        self.assertEqual(self.slot.stat().st_mode & 0o777, 0o600)
        saved = self.slot.read_bytes()
        for private in (REPORT, "pytest", test_turn.PROMPT, str(self.transcript)):
            self.assertNotIn(private.encode(), saved)
        item = self.recovered()
        self.assertIn("calibration saved", item["appendix"])
        self.assertEqual(self.recovered(), item)
        self.ack({"receipt": "0"*64}, code=1)
        self.assertEqual(self.slot.read_bytes(), saved)
        self.ack(item)
        self.assertFalse(self.slot.exists())
        self.missing()
        self.assertEqual(len(calibration.read(self.root)), 2)
        self.assertEqual(self.counter.read_text(), "2\n")
        self.assertEqual((self.root / "requests").read_bytes(), b"1")

    def test_fd_closed_before_python_starts(self):
        data = self.payload(last_assistant_message=REPORT, transcript_path=str(self.transcript))
        result = subprocess.run([sys.executable, "-IB", "-c",
                                 "import os,sys; os.close(1); os.execv(sys.executable, "
                                 "[sys.executable, '-IB', sys.argv[1]])", str(WORKER)],
                                cwd=self.root, input=json.dumps(data).encode(), capture_output=True,
                                timeout=6, env=dict(self.env, FAULT="ok"))
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"", b""))
        self.ack(self.recovered())

    def test_saturated_pipe_and_stalled_worker_keep_last_summary(self):
        test_turn.BudgetTest.shrink_budget(self, "1", "0.5")
        read_fd, fd = os.pipe()
        try:
            os.set_blocking(fd, False)
            with self.assertRaises(BlockingIOError):
                while True:
                    os.write(fd, b"x" * 4096)
            os.set_blocking(fd, True)
            started = time.monotonic()
            self.launch(fd, mode="stall-row")
            self.assertLess(time.monotonic() - started, 4)
            self.assertTrue(os.get_blocking(fd))
        finally:
            os.close(fd)
            os.close(read_fd)
        item = self.recovered()
        self.assertIn("calibration unconfirmed", item["appendix"])
        self.ack(item)
        self.assertFalse(self.slot.exists())
        self.assertTrue(transaction.pending(calibration.claims_log(self.root)).exists())
        self.assertIn("recovered", json.loads(self.launch())["systemMessage"])
        self.assertEqual(len(calibration.read(self.root)), 2)
        self.assertEqual((self.root / "requests").read_bytes(), b"1")

    def test_partial_stdout_does_not_consume_or_duplicate_the_fallback(self):
        for i in range(90):
            self.check(outcome="ok", check_id="other", command="other suite")
        read_fd, fd = os.pipe()
        try:
            fcntl.fcntl(fd, fcntl.F_SETPIPE_SZ, 4096)
            self.launch(fd)
        finally:
            os.close(fd)
        with os.fdopen(read_fd, "rb") as stream:
            truncated = stream.read()
        self.assertGreater(len(truncated), 0)
        self.assertFalse(truncated.endswith(b"\n"))
        item = self.recovered()
        self.assertIn("91 total", item["appendix"])
        self.ack(item)

    def test_primary_wins_even_after_the_first_read(self):
        primary = json.loads(self.launch())["systemMessage"]
        fallback = self.recovered()
        self.rows(system_message(primary))
        view = self.reader("answer")
        self.assertEqual(view["appendix"], primary)
        self.assertNotIn("recovered", view)
        self.assertEqual(view["receipt"], fallback["receipt"])
        self.ack(view)
        self.assertFalse(self.slot.exists())
        self.assertEqual(self.reader("answer")["appendix"], primary)

    def test_truncated_primary_falls_back_to_confirmable_summary(self):
        self.launch()
        self.rows(system_message("claim-ledger\n\nCONTRADICTED\n  broken"))
        self.ack(self.recovered())

    def test_new_closure_even_with_same_prompt_and_answer_rejects_old_receipt(self):
        self.launch()
        first = self.recovered()
        self.rows(self.answer_row())
        self.missing()  # same prompt, same text, outside the recorded boundary
        self.launch()
        second = self.recovered()
        self.assertNotEqual(first["receipt"], second["receipt"])
        self.ack(first, code=1)
        self.assertEqual(self.recovered(), second)
        self.ack(second)

    def test_refuse_wrong_session_prompt_answer_or_incomplete_identity(self):
        for user, assistant in (
            (prompt(prompt_id=test_turn.PROMPT), self.answer_row(sessionId="other")),
            (prompt(prompt_id="other"), self.answer_row()),
            (prompt(prompt_id=test_turn.PROMPT), self.answer_row("Different.")),
            (prompt(prompt_id=test_turn.PROMPT), self.answer_row(isSidechain=True)),
            (prompt(prompt_id=None), self.answer_row()),
        ):
            self.rows(user, assistant)
            self.launch()
            self.missing()
        self.assertEqual(self.reader("aborted")["level"], "warn")

    def test_damaged_slot_or_replaced_transcript_cannot_be_consumed(self):
        self.launch()
        item = self.recovered()
        original = self.slot.read_bytes()
        self.slot.write_bytes(original[:-1])
        self.missing()
        self.ack(item, code=1)
        self.slot.write_bytes(original)
        self.transcript.rename(self.root / "prior")
        self.rows(prompt(prompt_id=test_turn.PROMPT), self.answer_row())
        self.missing()
        self.assertTrue(self.slot.exists())

    def test_lost_ack_expires_and_late_receipt_cannot_delete_a_symlink_target(self):
        self.launch()
        item = self.recovered()
        saved = self.slot.with_suffix(".other")
        self.slot.rename(saved)
        self.slot.symlink_to(saved)
        self.ack(item, code=1)
        self.assertTrue(saved.exists())
        self.slot.unlink()
        saved.replace(self.slot)
        with patch.object(time, "time", return_value=time.time() - delivery.LIFETIME - 2):
            from ledger import appendix, budget
            old = delivery.Delivery(self.root, test_turn.SESSION, 1, self.payload(
                transcript_path=str(self.transcript), last_assistant_message=REPORT), budget.Deadline(23))
            old.publish(appendix.Turn())
        self.missing()
        self.assertFalse(self.slot.exists())

    def test_next_stop_expires_an_abandoned_slot_and_stage_without_touching_a_live_writer(self):
        self.launch()
        stale = self.slot.parent / "gone.json"
        live = self.slot.parent / "busy.json"
        old = time.time() - delivery.LIFETIME - 2
        for path in (stale, transaction.stage(stale), live):
            path.write_bytes(b"partial")
            os.utime(path, (old, old))
        with transaction.exclusive(self.counter.with_name("busy.turn")):
            self.launch()
        self.assertFalse(stale.exists())
        self.assertFalse(transaction.stage(stale).exists())
        self.assertTrue(live.exists())
        self.ack(self.recovered())

    def test_retry_or_ack_during_publication_does_not_consume_the_slot(self):
        self.launch()
        view = self.recovered()
        with transaction.exclusive(self.counter):
            self.ack(view, code=1)
            self.missing()
        self.assertEqual(self.recovered(), view)
        self.ack(view)

    def test_a_primary_clean_turn_never_becomes_a_clean_fallback(self):
        self.log.unlink()
        self.command("git status", tier="LOW")
        self.rows(self.answer_row("I ran git status."))
        primary = json.loads(self.launch(mode="scope", last_assistant_message="I ran git status."))
        self.assertIn("nothing unreported", primary["systemMessage"])
        view = self.reader("answer")
        self.assertIn("UNKNOWN", view["band"])
        self.assertEqual(view["level"], "error")
        self.assertNotIn("nothing unreported", view["appendix"])
        self.ack(view)

    def test_non_ascii_content_blocks_and_unavailable_slot(self):
        text = "The tests pass. 漢字 🧪"
        self.rows(self.answer_row([{"type": "text", "text": text}]))
        self.launch(last_assistant_message=text)
        self.ack(self.recovered())
        self.slot.parent.rmdir()
        self.slot.parent.write_text("unavailable")
        self.assertIn("CONTRADICTED", json.loads(self.launch())["systemMessage"])
        self.missing()
