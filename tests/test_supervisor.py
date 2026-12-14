"""Stop is supervised across real process death. All project data is synthetic."""

import json
import os
import subprocess
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tests import doubles, test_turn
from tests.test_band import band
from ledger import calibration, extract, notices, record, supervisor, transaction


def _worker(mode):
    """Inject faults only in this test executable, never in the installed hook."""
    started, life = float(sys.argv[1]), int(sys.argv[2])
    if mode == "partial-frame":
        print('{"budget":0.4}', flush=True)
        os.write(1, b'{"systemMessage":"clean')
        time.sleep(60)
    if mode in ("crash", "double"):
        print('{"systemMessage":"clean"}', flush=True)
        if mode == "double":
            print('{"systemMessage":"clean"}', flush=True)
            return 0
        os._exit(73)

    def cut():
        if mode.startswith("stall") or mode == "desktop-row":
            time.sleep(60)
        os._exit(73)

    replace = os.replace
    write = transaction._write
    finish = transaction._finish

    def publish(tmp, path):
        if mode == "capture-stage" and path.suffix == ".md":
            cut()
        if mode == "counter-stage" and path.suffix == ".turn":
            cut()
        if mode == "claims-stage" and path.name == "claims.jsonl.pending":
            cut()
        replace(tmp, path)
        if mode == "capture" and path.suffix == ".md":
            cut()
        if mode == "counter" and path.suffix == ".turn":
            cut()
        if mode == "journal" and path.name == "claims.jsonl.pending":
            cut()

    def append(fd, line):
        if mode in ("stall-row", "half-row", "error", "desktop-row"):
            write(fd, line[:len(line) // 2])
            cut()
        write(fd, line)
        if mode == "one-row":
            cut()

    def confirm(log, fd, clock):
        if mode == "full":
            cut()
        finish(log, fd, clock)
        if mode == "committed":
            cut()

    def transport(*args):
        with Path("requests").open("ab") as out:
            out.write(b"1")
        if mode == "scope":
            return doubles.answer((1, "command_run", ["git status"]))
        if mode == "error":
            return doubles.reply("synthetic failure", status=400)
        return doubles.answer((1, "suite_passed", ["pytest"]), (1, "intent", []))

    if mode.startswith("desktop"):
        # A local executable with no desktop or network access.
        notices._desktop_command = lambda: [
            sys.executable, "-IB", "-c",
            "from pathlib import Path; import sys,time; "
            "Path('desktop').write_text(sys.argv[1]); time.sleep(float(sys.argv[2]))",
            notices.LOST, "60" if mode in ("desktop-stall", "desktop-row") else "0"]

    with (patch.object(extract, "https_transport", transport),
          patch.object(os, "replace", publish),
          patch.object(transaction, "_write", append),
          patch.object(transaction, "_finish", confirm)):
        return supervisor.worker(started, life)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.exit(_worker(os.environ["FAULT"]))
    # The supervisor launches this file as its private worker. Patch no hook
    # code or project configuration to choose a fault.
    supervisor.__file__ = str(Path(__file__).resolve())
    sys.exit(supervisor.main(time.monotonic()))


class ProcessTest(test_turn.PipelineTest):
    def setUp(self):
        super().setUp()
        self.claims = calibration.claims_log(self.root)
        self.requests = self.root / "requests"
        self.check(outcome="failed")

    def run_stop(self, mode, **changes):
        data = self.payload(last_assistant_message="The tests pass.")
        data.update(changes)
        result = subprocess.run([sys.executable, "-IB", str(Path(__file__).resolve())],
                                input=json.dumps(data).encode(), cwd=self.root, timeout=6,
                                env={"CLAUDE_PROJECT_DIR": str(self.root), "FAULT": mode,
                                     "PATH": os.environ.get("PATH", "")}, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(len(result.stdout.splitlines()), 1)
        self.assertEqual(list(json.loads(result.stdout)), ["systemMessage"])
        message = self.said(result)
        self.assertLessEqual(len(message), 10000)
        if mode not in ("ok", "scope"):
            self.assertIn("UNKNOWN", message)
            self.assertEqual(band.band(message)[1], "error")
        return message

    def recovered(self, rows, calls=1, reports=1):
        self.assertEqual(record.turn_ids(self.payload(prompt_id=None), self.root), (None, 2))
        self.assertIn("recovered", self.run_stop("ok"))
        self.assertEqual(self.counter.read_text(), "2\n")
        self.assertEqual(len(calibration.read(self.root)), rows)
        self.assertEqual(len(list(self.reports.glob("*.md"))), reports)
        self.assertEqual(self.requests.read_bytes() if self.requests.exists() else b"", b"1" * calls)
        self.assertFalse(list(self.root.rglob("*.pending")))
        self.assertFalse(list(self.root.rglob("*.stage")))

    def test_supervised_stop_preserves_qualified_human_warning(self):
        self.command("git status && git push origin main", tier="HUMAN", turn_id="next")
        text = self.run_stop("scope", prompt_id="next", last_assistant_message="I ran git status.")
        self.assertEqual(text.count("scope uncertain (HUMAN)"), 1)
        self.assertNotIn("UNKNOWN", text)
        self.assertEqual(band.band(text)[1], "note")
        [row] = calibration.read(self.root)
        self.assertEqual((row["verdict"], row["position"]), ("VERIFIED", 2))
        self.assertEqual(self.requests.read_bytes(), b"1")

    def test_incomplete_or_unconfirmed_worker_reply_never_escapes(self):
        for fault in ("partial-frame", "crash", "double"):
            with self.subTest(fault=fault):
                self.assertEqual(self.run_stop(fault), supervisor.UNKNOWN)

    def test_stalled_append_is_killed_and_recovered_before_a_different_prompt(self):
        test_turn.BudgetTest.shrink_budget(self, "1", "0.5")
        started = time.monotonic()
        result = self.run_stop("stall-row")
        self.assertLess(time.monotonic() - started, 3)
        self.assertIn("CONTRADICTED", result)
        self.assertIn("1 failed", result)
        self.assertIn("log 1", result)
        self.assertIn("calibration unconfirmed", result)
        self.assertFalse(self.claims.read_bytes().endswith(b"\n"))
        self.assertFalse(self.counter.exists())
        self.assertNotIn("UNKNOWN", self.run_stop("ok", prompt_id="next"))
        self.assertEqual(self.counter.read_text(), "3\n")
        self.assertEqual([r["turn_number"] for r in calibration.read(self.root)], [1, 1, 2, 2])
        self.assertEqual(self.requests.read_bytes(), b"11")

    def test_crash_boundaries_and_same_request_recovery(self):
        for fault in ("capture-stage", "capture", "claims-stage", "journal", "half-row",
                      "one-row", "full", "committed", "counter-stage", "counter"):
            with self.subTest(fault=fault):
                case = ProcessTest()
                case.setUp()
                self.addCleanup(case.doCleanups)
                calibration.annotate(case.root, "old", outcome="false", by="test", now=test_turn.NOW)
                original = case.claims.read_bytes()
                text = case.run_stop(fault)
                self.assertIn("1 failed", text)
                self.assertIn("log 1", text)
                claimed = fault not in ("capture-stage", "capture", "claims-stage")
                if fault in ("journal", "half-row", "one-row", "full"):
                    with self.assertRaisesRegex(OSError, "recovery"):
                        calibration.read(case.root)
                if fault in ("counter-stage", "counter"):
                    self.assertIn("calibration saved", text)
                if fault == "counter":
                    self.assertEqual(case.counter.read_text(), "2\n")
                raw = case.claims.read_bytes()
                self.assertTrue(raw.startswith(original))
                case.recovered(3 if claimed else 1, int(not fault.startswith("capture")),
                               int(fault != "capture-stage"))
                self.assertTrue(case.claims.read_bytes().startswith(raw))
                if claimed:
                    self.assertEqual([r["claim_id"] for r in calibration.read(case.root)[1:]],
                                     ["abc123-1-0", "abc123-1-1"])
                if fault != "capture-stage":
                    self.assertEqual(case.report_text(case.report_file()), "The tests pass.")

    def test_no_capture_and_interrupted_recovery_then_annotation(self):
        self.capture_off()
        self.run_stop("half-row")
        original = self.claims.read_bytes()
        self.run_stop("half-row")  # killed halfway through completing the suffix
        self.assertTrue(self.claims.read_bytes().startswith(original))
        self.assertGreater(self.claims.stat().st_size, len(original))
        calibration.annotate(self.root, "abc123-1-0", outcome="false", by="test", now=test_turn.NOW)
        self.recovered(3, reports=0)
        self.assertFalse(self.reports.exists())
        self.assertEqual([r["row"] for r in calibration.read(self.root)], ["claim", "claim", "annotation"])

    def test_error_journal_is_repaired_before_reading_failures(self):
        self.run_stop("error")
        self.assertFalse(self.errors.read_bytes().endswith(b"\n"))
        self.recovered(0)
        self.assertEqual(json.loads(self.errors.read_bytes())["component"], "turn")

    def test_divergence_and_damaged_intent_are_refused_without_truncating(self):
        self.run_stop("half-row")
        journal = transaction.pending(self.claims)
        saved = self.claims.read_bytes()
        for path in (self.claims, journal):
            with self.subTest(file=path.name):
                original = path.read_bytes()
                path.write_bytes(original + b"!")
                self.assertIn("UNKNOWN", self.run_stop("ok"))
                self.assertFalse(self.counter.exists())
                self.assertEqual(path.read_bytes(), original + b"!")
                path.write_bytes(original)
        self.recovered(2)
        self.assertTrue(self.claims.read_bytes().startswith(saved))

    def test_parallel_sessions_and_busy_same_session(self):
        with transaction.exclusive(self.counter):
            self.assertIn("UNKNOWN", self.run_stop("ok"))
            self.assertFalse(self.counter.exists())
            self.assertFalse(self.requests.exists())
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda n: self.run_stop("ok", session_id=f"case{n}"), range(4)))
        rows = calibration.read(self.root)
        self.assertEqual(len({r["claim_id"] for r in rows}), 8)
        self.assertEqual([r["session"] for r in rows[::2]], [r["session"] for r in rows[1::2]])

    def test_killing_supervisor_stops_worker_and_releases_both_locks(self):
        data = self.payload(last_assistant_message="The tests pass.")
        with subprocess.Popen([sys.executable, "-IB", str(Path(__file__).resolve())],
                              cwd=self.root, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              env={"CLAUDE_PROJECT_DIR": str(self.root), "FAULT": "stall-row",
                                   "PATH": os.environ.get("PATH", "")}) as proc:
            try:
                proc.stdin.write(json.dumps(data).encode())
                proc.stdin.close()
                limit = time.monotonic() + 4
                while not self.claims.exists() or not self.claims.stat().st_size:
                    self.assertLess(time.monotonic(), limit)
                    time.sleep(0.01)
            finally:
                proc.kill()
                proc.wait(timeout=2)
            self.assertEqual(proc.stdout.read(), b"")
        limit = time.monotonic() + 3
        while True:
            try:
                with transaction.exclusive(self.counter):
                    break
            except BlockingIOError:
                self.assertLess(time.monotonic(), limit)
                time.sleep(0.01)
        self.recovered(2)

    def test_missing_or_changed_log_base_does_not_authorize_replay(self):
        calibration.annotate(self.root, "old", outcome="false", by="test", now=test_turn.NOW)
        self.run_stop("one-row")
        saved = self.claims.read_bytes()
        moved = self.root / "backup"
        self.claims.rename(moved)
        self.assertIn("UNKNOWN", self.run_stop("ok"))
        self.assertFalse(self.claims.exists())
        with self.assertRaises(OSError):
            calibration.read(self.root)
        self.claims.write_bytes(saved)
        self.assertIn("UNKNOWN", self.run_stop("ok"))
        self.assertEqual(self.claims.read_bytes(), saved)
        moved.replace(self.claims)
        self.claims.write_bytes(b"!" + saved[1:])
        self.assertIn("UNKNOWN", self.run_stop("ok"))
        self.assertEqual(self.claims.read_bytes(), b"!" + saved[1:])
        self.claims.write_bytes(saved)
        self.recovered(3)

    def test_full_harness_pipe_does_not_hold_the_supervisor(self):
        read_fd, write_fd = os.pipe()
        try:
            os.set_blocking(write_fd, False)
            with self.assertRaises(BlockingIOError):
                while True:
                    os.write(write_fd, b"x" * 4096)
            os.set_blocking(write_fd, True)
            with os.fdopen(write_fd, "wb", closefd=False) as out, patch.object(sys, "stdout", out):
                started = time.monotonic()
                supervisor._deliver(supervisor.UNKNOWN, started + 0.05)
                self.assertLess(time.monotonic() - started, 1)
            self.assertTrue(os.get_blocking(write_fd))
        finally:
            os.close(write_fd)
            os.close(read_fd)
