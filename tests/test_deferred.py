"""Loss of both delivery paths, using isolated Stop and band processes."""

import fcntl
import hashlib
import json
import os
import subprocess
import sys
import time
import unittest
from contextlib import ExitStack

from tests import test_delivery, test_turn
from tests.test_band import BAND_PY, system_message
from ledger import budget, calibration, transaction


class DeferredTest(unittest.TestCase):
    def setUp(self):
        self.t = test_delivery.DeliveryTest()
        self.t.setUp()
        self.addCleanup(self.t.doCleanups)
        self.directory = self.t.slot.parent.parent / "unconfirmed"

    def run_reader(self, *args, code=0):
        result = subprocess.run([sys.executable, "-I", str(BAND_PY), *args],
                                env={"PATH": os.environ.get("PATH", "")}, cwd=self.t.root,
                                capture_output=True, timeout=3)
        self.assertEqual((result.returncode, result.stderr), (code, b""))
        if result.stdout:
            return json.loads(result.stdout)

    def pending(self):
        return self.run_reader("--notices")

    def confirm(self, *ids, code=0):
        self.run_reader("--ack-notices", *ids, code=code)

    def disconnected(self, **changes):
        read_fd, fd = os.pipe()
        os.close(read_fd)
        try:
            self.t.launch(fd, **changes)
        finally:
            os.close(fd)

    def test_closed_stdout_and_unwritable_summary_leave_one_private_notice(self):
        t = self.t
        t.slot.parent.write_text("unavailable")
        self.disconnected()
        t.missing()
        t.transcript.unlink()  # a later project opening need not resume that session
        token, = self.pending()
        self.assertRegex(token, "^[0-9a-f]{32}$")
        marker = self.directory / token
        self.assertEqual(marker.stat().st_mode & 0o777, 0o600)
        self.assertEqual(marker.read_bytes(), b"")
        self.assertEqual(self.pending(), [token])
        self.assertFalse(t.reports.exists())
        self.confirm(token)
        self.assertEqual(self.pending(), [])
        self.assertFalse(marker.exists())
        self.assertEqual(len(calibration.read(t.root)), 2)

    def test_full_pipe_without_summary_and_interrupted_write(self):
        t = self.t
        test_turn.BudgetTest.shrink_budget(t, "1", "0.5")
        t.slot.parent.write_text("unavailable")
        read_fd, fd = os.pipe()
        try:
            os.set_blocking(fd, False)
            with self.assertRaises(BlockingIOError):
                while True:
                    os.write(fd, b"x" * 4096)
            os.set_blocking(fd, True)
            start = time.monotonic()
            t.launch(fd, mode="stall-row")
            self.assertLess(time.monotonic() - start, 4)
        finally:
            os.close(fd)
            os.close(read_fd)
        t.missing()
        token, = self.pending()
        self.assertTrue(transaction.pending(calibration.claims_log(t.root)).exists())
        self.assertIn("recovered", json.loads(t.launch())["systemMessage"])
        self.assertEqual(self.pending(), [token])
        self.confirm(token)
        self.assertEqual(len(calibration.read(t.root)), 2)
        self.assertEqual((t.root / "requests").read_bytes(), b"1")
        self.assertEqual(t.counter.read_text(), "2\n")

    def test_missing_prompt_and_wrong_transcript_never_supply_a_detail(self):
        t = self.t
        self.disconnected(prompt_id=None)
        t.missing()
        first, = self.pending()
        self.disconnected(transcript_path=str(t.root / "other.jsonl"))
        t.missing()
        self.assertEqual(len(self.pending()), 2)
        self.confirm(first)
        remaining, = self.pending()
        self.assertNotEqual(first, remaining)
        self.confirm(first, code=1)
        self.assertEqual(self.pending(), [remaining])

    def test_missing_session_can_only_raise_a_generic_notice(self):
        self.disconnected(session_id=None)
        self.t.missing()
        self.assertFalse(self.t.slot.exists())
        token, = self.pending()
        self.confirm(token)
        self.assertEqual(self.pending(), [])

    def test_primary_receipt_binds_closure_and_exact_generation(self):
        t = self.t
        primary = json.loads(t.launch())["systemMessage"]
        view = t.recovered()
        self.assertEqual(self.pending(), [view["closure"]])
        t.rows(system_message(primary))
        full = t.reader("answer")
        self.assertEqual(full["closure"], view["closure"])
        t.reader("--ack", full["receipt"], "0" * 32, code=1)
        self.assertTrue(t.slot.exists())
        self.assertEqual(self.pending(), [view["closure"]])
        t.reader("--ack", full["receipt"], full["closure"])
        self.assertFalse(t.slot.exists())
        self.assertEqual(self.pending(), [])

    def test_same_prompt_and_answer_get_separate_ids_and_independent_receipts(self):
        t = self.t
        self.disconnected()
        old = t.recovered()
        t.rows(t.answer_row())
        self.disconnected()
        new = t.recovered()
        self.assertNotEqual(old["closure"], new["closure"])
        self.assertCountEqual(self.pending(), [old["closure"], new["closure"]])
        t.ack(old, code=1)
        self.confirm(old["closure"])
        self.assertEqual(self.pending(), [new["closure"]])
        self.assertEqual(t.recovered(), new)
        t.ack(new)
        self.assertEqual(self.pending(), [])

    def test_five_minute_expiry_does_not_confirm_a_notice(self):
        t = self.t
        self.disconnected()
        original = t.recovered()
        item = json.loads(t.slot.read_bytes().split(b"\n", 1)[1])
        item["expires"] = time.time() - 1
        raw = json.dumps(item).encode("ascii")
        t.slot.write_bytes(hashlib.sha256(raw).hexdigest().encode() + b"\n" + raw)
        t.missing()
        self.assertFalse(t.slot.exists())
        self.assertEqual(self.pending(), [original["closure"]])
        self.confirm(original["closure"])

    def test_busy_or_damaged_markers_and_invalid_receipts_do_not_delete_anything(self):
        t = self.t
        self.disconnected()
        token, = self.pending()
        marker = self.directory / token
        with marker.open("rb") as stream:
            fcntl.flock(stream, fcntl.LOCK_EX)
            self.assertEqual(self.pending(), [])
            self.confirm(token, code=1)
        self.confirm(token, "../outside", code=2)
        self.assertTrue(marker.exists())
        saved = self.directory / "saved"
        marker.rename(saved)
        marker.symlink_to(saved)
        self.assertEqual(self.pending(), [])
        self.confirm(token, code=1)
        self.assertTrue(saved.exists())
        marker.unlink()
        marker.write_text("bad")
        self.assertEqual(self.pending(), [])
        marker.unlink()
        saved.rename(marker)
        self.assertEqual(self.pending(), [token])

    def test_redirected_notice_directory_does_not_disable_either_existing_channel(self):
        t = self.t
        target = t.root / "outside"
        target.mkdir()
        self.directory.symlink_to(target, target_is_directory=True)
        self.assertIn("CONTRADICTED", json.loads(t.launch())["systemMessage"])
        t.ack(t.recovered())
        self.assertEqual(self.pending(), [])
        self.assertEqual(list(target.iterdir()), [])

    def test_project_batch_is_bounded_and_only_confirms_returned_ids(self):
        t = self.t
        with ExitStack() as locks:
            self.directory.mkdir(mode=0o700)
            for i in range(35):
                locks.enter_context(transaction.marker(self.directory / f"{i:032x}", budget.Deadline(23)))
            self.assertEqual(self.pending(), [])
        ids = self.pending()
        self.assertEqual(len(ids), 32)
        self.confirm(*ids)
        rest = self.pending()
        self.assertEqual(len(rest), 3)
        self.assertFalse(set(ids).intersection(rest))
        self.confirm(*rest)
        self.assertEqual(self.pending(), [])
