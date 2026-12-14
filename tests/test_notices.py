"""Both receipt stores and both hooks, with no real home, bus or model."""

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from tests import test_delivery, test_turn
from tests.test_band import BAND_PY, band, system_message
from ledger import calibration, notices, transaction


class RedundancyTest(unittest.TestCase):
    def setUp(self):
        self.t = test_delivery.DeliveryTest()
        self.t.setUp()
        self.addCleanup(self.t.doCleanups)
        private = tempfile.TemporaryDirectory()
        self.addCleanup(private.cleanup)
        self.home = Path(private.name).resolve()
        self.t.env["HOME"] = str(self.home)
        self.local = self.t.slot.parent.parent / "unconfirmed"
        self.state = self.home / ".local" / "state"
        self.commands = json.loads((test_turn.REPO / "hooks/hooks.json").read_text())["hooks"]
        command = self.commands["SessionStart"][0]["hooks"][0]
        self.start = command["args"][0].replace("${CLAUDE_PLUGIN_ROOT}", str(test_turn.REPO))

    def remote(self):
        with patch.dict(os.environ, self.t.env, clear=True):
            return notices.directory(self.t.root, "user")

    def run_script(self, script, *args, event="SessionStart", code=0, env=None):
        data = json.dumps({"hook_event_name": event}).encode()
        result = subprocess.run([sys.executable, "-IB", str(script), *args], input=data,
                                capture_output=True, timeout=4, env=env or self.t.env, cwd=self.t.root)
        self.assertEqual((result.returncode, result.stderr), (code, b""))
        if result.stdout:
            return json.loads(result.stdout)

    def start_message(self):
        return self.run_script(self.start)

    def pending(self):
        return self.run_script(BAND_PY, "--notices")

    def confirm(self, token, code=0):
        self.run_script(BAND_PY, "--ack-notices", token, code=code)

    def block_both(self):
        self.local.write_text("unavailable")
        self.state.parent.mkdir()
        self.state.write_text("unavailable")

    def pipe(self, mode="ok", full=False):
        r, fd = os.pipe()
        try:
            if full:
                os.set_blocking(fd, False)
                with self.assertRaises(BlockingIOError):
                    while True:
                        os.write(fd, b"x" * 4096)
                os.set_blocking(fd, True)
            else:
                os.close(r)
                r = None
            self.t.launch(fd, mode=mode)
        finally:
            os.close(fd)
            if r is not None:
                os.close(r)

    def test_one_closure_two_empty_private_copies_one_normal_receipt(self):
        self.assertIsNone(self.start_message())
        self.assertFalse(self.state.exists())
        self.pipe()
        t = self.t
        view = t.recovered()
        token = view["closure"]
        self.assertEqual(self.pending(), [token])
        for directory in (self.local, self.remote()):
            self.assertEqual([p.name for p in directory.iterdir()], [token])
            self.assertEqual(directory.stat().st_mode & 0o777, 0o700)
            self.assertEqual((directory / token).read_bytes(), b"")
            self.assertEqual((directory / token).stat().st_mode & 0o777, 0o600)
        t.reader("--ack", view["receipt"], token)
        self.assertFalse(t.slot.exists())
        self.assertFalse((self.local / token).exists())
        self.assertFalse((self.remote() / token).exists())
        self.assertIsNone(self.start_message())

    def test_project_receipt_and_summary_fail_with_closed_output(self):
        self.local.write_text("blocked")
        self.t.slot.parent.write_text("blocked")
        self.pipe()
        self.t.missing()
        self.t.transcript.unlink()
        token, = self.pending()
        self.assertTrue((self.remote() / token).is_file())
        message = {"systemMessage": "claim-ledger · " + notices.EARLIER + "1"}
        self.assertEqual(self.start_message(), message)
        self.assertEqual(self.start_message(), message)
        self.assertIsNone(self.run_script(self.start, event="Stop"))
        self.confirm(token)
        self.assertIsNone(self.start_message())

    def test_inaccessible_project_reservation_still_has_private_warning(self):
        self.t.counter.parent.rename(self.t.root / "away")
        self.t.counter.parent.write_text("not a directory")
        self.pipe()
        self.assertFalse(self.t.slot.exists())
        self.assertIn(notices.EARLIER, self.start_message()["systemMessage"])
        token, = self.pending()
        self.assertTrue((self.remote() / token).is_file())
        self.confirm(token)

    def test_private_store_blocked_and_full_output_still_use_local_copy(self):
        self.state.parent.mkdir()
        self.state.write_text("blocked")
        self.t.slot.parent.write_text("blocked")
        self.pipe(full=True)
        token, = self.pending()
        self.assertTrue((self.local / token).is_file())
        self.assertIn(notices.EARLIER, self.start_message()["systemMessage"])
        self.confirm(token)
        self.assertIsNone(self.start_message())

    def test_without_band_next_stop_keeps_earlier_notice_separate_and_ack_is_exact(self):
        t = self.t
        self.pipe()
        old, = self.run_script(self.start, "--list")
        t.rows(t.answer_row())
        text = json.loads(t.launch())["systemMessage"]
        self.assertTrue(text.endswith(notices.EARLIER + "1"))
        self.assertNotIn(old, text)
        self.assertLessEqual(len(text), 10000)
        self.assertEqual(band.band(text), band.band(text.split("\n\nDelivery ·")[0]))
        self.assertEqual(self.start_message()["systemMessage"], "claim-ledger · " + notices.EARLIER + "2")
        self.run_script(self.start, "--ack", old)
        self.run_script(self.start, "--ack", old, code=1)
        self.run_script(self.start, "--ack", "../bad", code=2)
        new, = self.pending()
        self.assertNotEqual(new, old)
        self.assertFalse((self.remote() / old).exists())
        self.assertFalse((self.local / old).exists())
        t.rows(system_message(text))
        view = t.reader("answer")
        self.assertEqual(view["closure"], new)
        self.assertEqual(view["appendix"], text)
        t.ack(view)
        self.assertIsNone(self.start_message())

    def test_shared_private_root_cannot_leak_across_projects(self):
        self.t.env["XDG_STATE_HOME"] = str(self.home / "custom")
        self.pipe()
        token, = self.pending()
        self.assertTrue(self.remote().is_relative_to(self.home / "custom"))
        self.assertFalse(self.state.exists())
        other = self.home / "other"
        other.mkdir()
        env = dict(self.t.env, CLAUDE_PROJECT_DIR=str(other))
        self.assertIsNone(self.run_script(self.start, env=env))
        self.assertEqual(self.run_script(BAND_PY, "--notices", env=env), [])
        self.run_script(self.start, "--ack", token, code=1, env=env)
        self.assertEqual(self.pending(), [token])
        self.confirm(token)
        self.assertEqual(self.pending(), [])

    def test_unsafe_user_directory_is_not_used(self):
        self.state.mkdir(parents=True)
        outside = self.home / "redirect"
        outside.mkdir()
        path = self.state / "claim-ledger"
        path.symlink_to(outside, target_is_directory=True)
        self.pipe()
        token, = self.pending()
        self.assertEqual(list(outside.iterdir()), [])
        self.confirm(token)
        path.unlink()
        path.mkdir()
        path.chmod(0o755)
        self.pipe()
        self.assertEqual(list(path.iterdir()), [])
        self.assertEqual(len(self.pending()), 1)

    def test_busy_marker_on_both_stores_is_never_consumed(self):
        with patch.dict(os.environ, self.t.env, clear=True), ExitStack() as locks:
            token = "5" * 32
            count, earlier = notices.collect(self.t.root, locks, "publish", token)
            self.assertEqual((count, earlier), (2, []))
            self.assertIsNone(self.start_message())
            self.assertEqual(self.pending(), [])
            self.confirm(token, code=1)
        self.assertEqual(self.pending(), [token])
        self.confirm(token)

    def test_no_store_no_summary_closed_stdout_attempts_desktop_only_once(self):
        self.block_both()
        self.t.slot.parent.write_text("unavailable")
        self.t.env["DBUS_SESSION_BUS_ADDRESS"] = "unix:path=/synthetic"
        self.pipe("desktop")
        self.assertEqual((self.t.root / "desktop").read_text(), notices.LOST)
        self.assertEqual(self.pending(), [])
        self.assertIsNone(self.start_message())
        self.assertEqual(len(calibration.read(self.t.root)), 2)

    def test_both_stores_fail_desktop_stalls_and_stdout_is_full(self):
        self.block_both()
        self.t.slot.parent.write_text("unavailable")
        self.t.env["DBUS_SESSION_BUS_ADDRESS"] = "unix:path=/synthetic"
        start = time.monotonic()
        self.pipe("desktop-stall", full=True)
        self.assertLess(time.monotonic() - start, 4)
        self.assertEqual((self.t.root / "desktop").read_text(), notices.LOST)
        self.assertEqual(self.pending(), [])
        self.assertEqual(len(calibration.read(self.t.root)), 2)

    def test_both_unwritable_keep_the_primary_and_summary(self):
        self.block_both()
        text = json.loads(self.t.launch())["systemMessage"]
        self.assertIn(notices.LOST, text)
        self.assertIn("CONTRADICTED", band.band(text)[0])
        self.t.ack(self.t.recovered())
        self.assertEqual(self.pending(), [])

    def test_timeout_of_one_store_does_not_cancel_its_peer(self):
        driver = self.home / "slow.py"
        driver.write_text("import runpy,sys,time\n"
                          "if sys.argv[2] == 'project': time.sleep(60)\n"
                          f"runpy.run_path({notices.__file__!r},run_name='__main__')\n")
        token = "1" * 32
        start = time.monotonic()
        with (patch.dict(os.environ, self.t.env, clear=True), ExitStack() as locks,
              patch.object(notices, "__file__", str(driver))):
            self.assertEqual(notices.collect(self.t.root, locks, "publish", token), (1, []))
        self.assertLess(time.monotonic() - start, 2)
        self.assertEqual(self.pending(), [token])
        self.assertTrue((self.remote() / token).exists())
        self.confirm(token)

    def test_two_write_failures_and_an_interrupted_calibration_recover_once(self):
        t = self.t
        self.block_both()
        t.slot.parent.write_text("unavailable")
        t.env["DBUS_SESSION_BUS_ADDRESS"] = "unix:path=/synthetic"
        test_turn.BudgetTest.shrink_budget(t, "2", "0.5")
        self.pipe("desktop-row", full=True)
        self.assertEqual((t.root / "desktop").read_text(), notices.LOST)
        self.assertTrue(transaction.pending(calibration.claims_log(t.root)).exists())
        self.assertEqual(self.pending(), [])
        self.assertIn("recovered", json.loads(t.launch())["systemMessage"])
        self.assertEqual(len(calibration.read(t.root)), 2)
        self.assertEqual((t.root / "requests").read_bytes(), b"1")
        self.assertEqual(t.counter.read_text(), "2\n")

    def test_large_appendix_keeps_the_notice_and_counted_omissions(self):
        t = self.t
        self.pipe()
        for i in range(160):
            t.check(outcome="failed", check_id="other", command="other suite")
        t.rows(t.answer_row())
        text = json.loads(t.launch())["systemMessage"]
        self.assertLessEqual(len(text), 10000)
        self.assertIn("dropped to fit", text)
        self.assertTrue(text.endswith(notices.EARLIER + "1"))
        line, level = band.band(text)
        self.assertEqual(level, "error")
        self.assertIn("CONTRADICTED", line)
        self.assertIn("CHECK FAILURES", line)

    def test_no_local_bus_never_starts_a_program(self):
        for addr in ("", "tcp:host=invalid", "unix:path=/fake;tcp:host=invalid"):
            with patch.dict(os.environ, DBUS_SESSION_BUS_ADDRESS=addr), patch.object(
                    subprocess, "run") as send:
                notices.desktop(0.3)
                send.assert_not_called()
