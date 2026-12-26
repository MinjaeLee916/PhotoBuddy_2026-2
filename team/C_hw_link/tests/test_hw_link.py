"""hw_link against FakeHW (esp32_link + the simulated R21.4 board). No hardware needed.

Run from the module folder: python -m unittest discover -s tests -v
"""
from pathlib import Path
import re
import sys
import threading
import time
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from hw_link import core as H  # noqa: E402
from hw_link import sim_esp32  # noqa: E402

FIRMWARE = (ROOT / "firmware/photobuddy_r21/photobuddy_r21.ino").read_text()
SPEED = 10  # fake clock x10: lock settle 1 s -> 0.1 s


def sent(link):
    return [line for _, line in link.sim.log if line != "STATUS"]


class FirmwareParityTests(unittest.TestCase):
    """The simulator must not drift from the firmware source it imitates."""

    def test_reply_words_match(self):
        fw = set(re.findall(r'"((?:OK|ERR)_[A-Z_]+)"', FIRMWARE)) - {"ERR_HARDWARE"}  # PWM attach failure: not simulated
        sim = set(re.findall(r'"((?:OK|ERR)_[A-Z_]+)"', (ROOT / "hw_link/sim_esp32.py").read_text()))
        self.assertEqual(fw, sim)

    def test_timing_and_geometry_constants_match(self):
        def const(name):
            return float(re.search(rf"\b{name}\s*=\s*([0-9.]+)f?", FIRMWARE).group(1))
        for name, value in (("LOCK_SETTLE_MS", sim_esp32.LOCK_SETTLE_MS), ("DRIVE_LEASE", sim_esp32.DRIVE_LEASE_MS),
                            ("MOTION_TIMEOUT", sim_esp32.MOTION_TIMEOUT_MS), ("MM_PER_RAD", sim_esp32.MM_PER_RAD),
                            ("LIFT_DEG_AT_Q0", sim_esp32.LIFT_DEG_AT_Q0), ("Q_MAX", sim_esp32.Q_MAX),
                            ("Q_PITCH", sim_esp32.Q_PITCH), ("REF_MATCH_DEG", sim_esp32.REF_MATCH_DEG),
                            ("LOCK_DEG", sim_esp32.LOCK_DEG), ("FREE_DEG", sim_esp32.FREE_DEG)):
            with self.subTest(name=name):
                self.assertEqual(const(name), value)

    def test_status_line_format_matches_printf(self):
        fmt = re.search(r'Serial\.printf\("(STATUS [^"]+)\\n"', FIRMWARE).group(1)
        sim = sim_esp32.SimESP32()
        self.assertEqual(sim.readline().decode().strip(), "READY_R21_4")  # boot banner first, like the board
        sim.write(b"STATUS\n")
        line = sim.readline().decode().strip()
        self.assertEqual(line, fmt % (0.0, 0.0, 0.0, 0, 0, 0, 0, 0))


class StartupTests(unittest.TestCase):
    def test_fresh_board_moves_nothing_until_reference(self):
        link = H.fake_link(SPEED, reference_mm=None)
        st = link.status()
        self.assertFalse(st["referenced"]); self.assertIsNot(st["power_off_safe"], True)
        with self.assertRaises(H.HwRefused) as cm:
            link.drive(40, 40, owner="manual")
        self.assertEqual(cm.exception.code, "lock_required")
        link.reference(100)
        st = link.status()
        self.assertTrue(st["referenced"]); self.assertEqual(st["lock"], "engaged"); self.assertIs(st["power_off_safe"], True)

    def test_limits_come_from_profile(self):
        lim = H.fake_link(SPEED).limits()
        self.assertEqual(lim["z_slots_mm"], [0, 25, 50, 75, 100, 125, 150, 175, 200])
        self.assertEqual((lim["pan_range"], lim["tilt_range"], lim["drive_pwm_max"]), ([-45.0, 45.0], [-20.0, 30.0], 80))


class OrderingTests(unittest.TestCase):
    def setUp(self):
        self.link = H.fake_link(SPEED)
        self.link.claim("auto")

    def test_raw_controller_would_fail_this_order(self):
        # Why hw_link exists: right after a DRIVE the firmware refuses UNLOCK (EN=1 for 300 ms).
        c = self.link._c
        c.drive(60, 60)
        with self.assertRaisesRegex(RuntimeError, "ERR_INTERLOCK"):
            c.set_height_mm(150)

    def test_wheels_then_height_then_angles(self):
        self.link.drive(60, 60)
        self.assertEqual(self.link.set_height(150)["z_mm"], 150)
        self.assertEqual(self.link.pan_tilt(10, -5), {"pan": 10.0, "tilt": -5.0})
        self.assertEqual(sent(self.link)[1:], ["DRIVE 60 60", "DRIVE 0 0", "UNLOCK", "Z 150.0", "LOCK", "PAN 10.0", "TILT -5.0"])
        st = self.link.status()
        self.assertEqual((st["z_mm"], st["lock"], st["pan"], st["tilt"]), (150.0, "engaged", 10.0, -5.0))

    def test_pan_tilt_is_absolute_and_skips_unchanged_axis(self):
        self.link.pan_tilt(10, 0)
        self.link.pan_tilt(10, 5)
        self.assertEqual(sent(self.link)[1:], ["PAN 10.0", "TILT 5.0"])

    def test_drive_for_duration_keeps_lease_alive_then_stops(self):
        r = self.link.drive(40, 40, ms=600)
        cmds = sent(self.link)[1:]
        self.assertGreaterEqual(r["commands"], 5)
        self.assertEqual(cmds[-1], "DRIVE 0 0"); self.assertEqual(set(cmds[:-1]), {"DRIVE 40 40"})
        self.assertFalse(self.link.status()["driving"])
        self.assertGreater(self.link.status()["sim_pose"]["x_m"], 0.05)

    def test_single_drive_expires_after_lease(self):
        self.link.drive(50, -50)
        self.assertTrue(self.link.status()["driving"])
        time.sleep(0.35 / SPEED + 0.02)
        self.assertFalse(self.link.status()["driving"])

    def test_bad_values_send_nothing(self):
        before = len(self.link.sim.log)
        for call in (lambda: self.link.set_height(110), lambda: self.link.set_height(225),
                     lambda: self.link.pan_tilt(50, 0), lambda: self.link.pan_tilt(0, -25),
                     lambda: self.link.drive(90, 0), lambda: self.link.drive(1.5, 0),
                     lambda: self.link.drive(40, 40, ms=5000)):
            with self.subTest(), self.assertRaises(H.HwRefused) as cm:
                call()
            self.assertEqual(cm.exception.code, "args")
        self.assertEqual(len(self.link.sim.log), before)


class DirectionTests(unittest.TestCase):
    def test_per_wheel_sign_from_bench_test(self):
        from unittest.mock import patch
        link = H.fake_link(SPEED)
        with patch.dict("os.environ", PB_DRIVE_SIGN="1,-1"):
            link.drive(40, 30, owner="manual")
        self.assertEqual(sent(link)[-1], "DRIVE 40 -30")
        with patch.dict("os.environ", PB_DRIVE_SIGN="2,1"), self.assertRaises(ValueError):
            H.drive_signs()


class OwnerTests(unittest.TestCase):
    def test_laptop_cannot_drive_during_auto_but_can_stop(self):
        link = H.fake_link(SPEED)
        link.drive(30, 30, owner="manual")
        link.claim("auto")
        self.assertIn("DRIVE 0 0", sent(link), "handing over stops the wheels")
        with self.assertRaises(H.HwRefused) as cm:
            link.drive(30, 30, owner="manual")
        self.assertEqual(cm.exception.code, "not_owner")
        link.stop()
        self.assertTrue(link.status()["stopped"])


class StopTests(unittest.TestCase):
    def run_bg(self, fn):
        box = {}
        def target():
            try:
                box["result"] = fn()
            except Exception as exc:
                box["error"] = exc
        t = threading.Thread(target=target, daemon=True)
        t.start()
        return t, box

    def wait_for(self, link, line):
        end = time.monotonic() + 2
        while line not in sent(link):
            self.assertLess(time.monotonic(), end, line)
            time.sleep(0.002)

    def test_stop_during_unlock_then_reference_same_slot_recovers(self):
        link = H.fake_link(1)  # real timing: STOP must cut into the 1 s settle
        link.claim("auto")
        t, box = self.run_bg(lambda: link.set_height(150))
        self.wait_for(link, "UNLOCK")
        t0 = time.monotonic()
        link.stop()
        self.assertLess(time.monotonic() - t0, 0.2, "STOP waited for the UNLOCK settle")
        t.join(2)
        err = box["error"]
        self.assertIsInstance(err, H.HwStopped); self.assertTrue(err.pin_may_be_out)
        self.assertIn("받치", err.to_dict()["operator_action"])
        self.assertNotIn("Z 150.0", sent(link))
        with self.assertRaises(H.HwStopped):
            link.drive(30, 30)
        link.reference(100)  # carriage never left slot 100
        self.assertFalse(link.status()["stopped"])

    def test_stop_between_slots_needs_board_reset(self):
        link = H.fake_link(SPEED)
        link.claim("auto")
        t, box = self.run_bg(lambda: link.set_height(200))
        self.wait_for(link, "Z 200.0")
        time.sleep(0.03)  # sim ~300 ms into the ramp: between slots
        link.stop()
        t.join(2)
        self.assertIsInstance(box["error"], H.HwStopped)
        with self.assertRaises(H.HwRefused) as cm:
            link.reference(100)
        self.assertEqual(cm.exception.code, "reference_mismatch")

    def test_status_never_raises_after_link_loss(self):
        link = H.fake_link(SPEED)
        link.close()
        st = link.status()
        self.assertFalse(st["connected"]); self.assertIsNone(st["power_off_safe"])
        with self.assertRaises(H.HwLinkLost):
            link.drive(30, 30, owner="manual")


    def test_stop_cuts_a_long_drive(self):
        link = H.fake_link(1)
        link.claim("auto")
        t, box = self.run_bg(lambda: link.drive(40, 40, ms=2000))
        self.wait_for(link, "DRIVE 40 40")
        t0 = time.monotonic()
        link.stop()
        self.assertLess(time.monotonic() - t0, 0.2)
        t.join(1)
        self.assertFalse(t.is_alive(), "drive loop kept running after STOP")
        self.assertIsInstance(box["error"], H.HwStopped)

    def test_close_keeps_the_reference(self):
        # One-shot CLI commands open, act and close: closing must not clear the board reference.
        link = H.fake_link(SPEED)
        link.close()
        self.assertNotIn("STOP", sent(link))
        self.assertTrue(link.sim.referenced); self.assertFalse(link.sim.stopped)

    def test_close_during_a_height_change_still_stops(self):
        link = H.fake_link(1)
        link.claim("auto")
        t, box = self.run_bg(lambda: link.set_height(150))
        self.wait_for(link, "UNLOCK")
        link.close()
        t.join(2)
        self.assertIn("STOP", sent(link))
        self.assertIsInstance(box["error"], H.HwError)


class ReviewFixTests(unittest.TestCase):
    """External review 12/5: P1-1 and P1-4."""

    def test_same_slot_skips_the_unlock(self):
        link = H.fake_link(SPEED)   # locked at 100
        link.claim("auto")
        r = link.set_height(100)
        self.assertTrue(r["skipped"]); self.assertNotIn("UNLOCK", sent(link))
        self.assertFalse(link.set_height(125)["skipped"])
        self.assertIn("UNLOCK", sent(link))

    def test_refused_unlock_gives_no_pin_out_warning(self):
        link = H.fake_link(SPEED, reference_mm=None)   # fresh board: UNLOCK is refused
        link.claim("auto")
        with self.assertRaises(H.HwRefused) as cm:
            link.set_height(100)
        self.assertEqual(cm.exception.code, "interlock")
        self.assertFalse(cm.exception.pin_may_be_out)

    def test_bool_is_not_a_slot(self):
        link = H.fake_link(SPEED)
        link.claim("auto")
        for call in (lambda: link.set_height(False), lambda: link.reference(False)):
            with self.assertRaises(H.HwRefused) as cm:
                call()
            self.assertEqual(cm.exception.code, "args")

    def test_drive_sign_typo_is_a_refusal(self):
        from unittest.mock import patch
        link = H.fake_link(SPEED)
        with patch.dict("os.environ", {"PB_DRIVE_SIGN": "1,x"}):
            with self.assertRaises(H.HwRefused) as cm:
                link.drive(30, 30, owner="manual")
            self.assertEqual(cm.exception.code, "args")


class TeamSafetyTests(unittest.TestCase):
    """Things A and the drive page rely on when they run in different threads."""

    def test_laptop_command_waiting_on_the_lock_is_refused_after_claim(self):
        link = H.fake_link(SPEED)
        box = {}
        with link._lock:                                  # a motion is in progress
            t = threading.Thread(target=lambda: box.setdefault("r", self._try(link)), daemon=True)
            t.start()
            time.sleep(0.05)                              # laptop passed the fast check, now waits
            link._owner = "auto"                          # claim("auto") completes meanwhile
        t.join(2)
        self.assertEqual(getattr(box["r"], "code", None), "not_owner")
        self.assertNotIn("DRIVE 40 40", sent(link))

    @staticmethod
    def _try(link):
        try:
            return link.drive(40, 40, owner="manual")
        except H.HwError as exc:
            return exc

    def test_hand_back_works_even_when_the_link_is_lost(self):
        link = H.fake_link(SPEED)
        link.claim("auto")
        link.drive(40, 40)
        link.close()
        self.assertEqual(link.claim("manual"), {"owner": "manual"})

    def test_status_reports_last_error_until_reference(self):
        link = H.fake_link(SPEED)
        self.assertIsNone(link.status()["last_error"])
        link.stop()
        with self.assertRaises(H.HwStopped):
            link.drive(30, 30, owner="manual")
        last = link.status()["last_error"]
        self.assertEqual(last["code"], "stopped"); self.assertIn("기준점", last["operator_action"])
        link.reference(100)
        self.assertIsNone(link.status()["last_error"])

    def test_every_error_code_has_an_action_or_is_a_caller_bug(self):
        for code in ("stopped", "link_lost", "reference_mismatch", "not_owner"):
            self.assertTrue(H.HwError("x", code).operator_action, code)
        self.assertIsNone(H.HwRefused("x", "args").operator_action)   # the app fixes the call, no operator

    def test_public_api(self):
        import hw_link
        for name in ("get_link", "fake_link", "HwError", "HwRefused", "HwStopped", "HwLinkLost"):
            self.assertTrue(hasattr(hw_link, name), name)
        for name in ("drive", "stop", "set_height", "pan_tilt", "status", "claim", "limits", "reference"):
            self.assertTrue(callable(getattr(hw_link.HwLink, name)), name)


class ToolTests(unittest.TestCase):
    """The bench CLI and the example A can copy."""

    def setUp(self):
        from unittest.mock import patch
        env = patch.dict("os.environ", {"PB_HW": "fake", "PB_FAKE_SPEED": str(SPEED)})
        env.start(); self.addCleanup(env.stop)
        H._reset_for_tests(); self.addCleanup(H._reset_for_tests)

    def cli(self, *argv, stdin=None):
        import contextlib, io
        from unittest.mock import patch
        from hw_link.__main__ import main
        out = io.StringIO()
        with contextlib.redirect_stdout(out), patch("builtins.input", side_effect=stdin or [EOFError()]), \
                patch("logging.basicConfig"):
            code = main(list(argv))
        return code, out.getvalue()

    def test_one_shot_commands(self):
        code, out = self.cli("status")
        self.assertEqual(code, 0); self.assertIn('"referenced": true', out)
        self.assertEqual(self.cli("height", "125")[0], 0)
        code, out = self.cli("height", "110")
        self.assertEqual(code, 1); self.assertIn('"code": "args"', out)
        code, out = self.cli("drive", "30", "30", "0")   # ms=0 is an error, not a silent 300 ms pulse
        self.assertEqual(code, 1); self.assertIn('"code": "args"', out)

    def test_shell_session_and_ctrl_c_is_stop(self):
        code, out = self.cli("shell", stdin=["ref 100", "drive 30 30 200", "pt 5 -3", KeyboardInterrupt(),
                                             "status", "nonsense", "quit"])
        self.assertIn('"pan": 5', out)
        self.assertIn("비상정지", out)
        self.assertIn('"stopped": true', out)
        self.assertIn("모르는 명령", out)

    def test_demo_runs(self):
        code, out = self.cli("demo", "--speed", str(SPEED))
        self.assertIn("claim('manual')", out); self.assertIn("전원 차단 가능 True", out)

    def test_example_workflow_converges_and_hands_back(self):
        sys.path.insert(0, str(ROOT / "examples"))
        import a_workflow_fake as ex
        logs = []
        hw = H.fake_link(SPEED)
        for shot in ("full", "upper"):
            r = ex.guest_session(hw, shot, log=logs.append)
            self.assertTrue(r["ok"], logs)
            self.assertEqual(hw.owner, "manual")
            self.assertTrue(r["status"]["lock"] == "engaged")

    def test_example_workflow_reports_operator_action_on_stop(self):
        sys.path.insert(0, str(ROOT / "examples"))
        import a_workflow_fake as ex
        hw = H.fake_link(SPEED)
        hw.stop()
        r = ex.guest_session(hw, "full", log=lambda _m: None)
        self.assertEqual(r["reason"], "stopped"); self.assertTrue(r["operator_action"])
        self.assertEqual(hw.owner, "manual")


if __name__ == "__main__":
    unittest.main()
