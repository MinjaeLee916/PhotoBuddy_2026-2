"""R22 hardware package: profile contract and the no-return-spring power-off rule."""
import os
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

os.environ.update(PB_CAMERA='mock', PB_PRINTER='mock', PB_ESP32_PORT='mock', PB_FRAMING_MODE='mock')
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
import framing
from hardware_profile import PROFILE, snapshot

FIRMWARE = (HERE.parent / 'esp32_firmware/photobuddy_r21/photobuddy_r21.ino').read_text()


def firmware_status_line(**values):
    """Render STATUS exactly as the firmware's printf does (C %d/%.1f == Python %)."""
    fmt = re.search(r'Serial\.printf\("(STATUS [^"]+)\\n"', FIRMWARE).group(1)
    order = ['pan', 'tilt', 'z_est', 'en', 'ref', 'stop', 'op', 'lock']
    defaults = dict(pan=0.0, tilt=0.0, z_est=100.0, en=0, ref=1, stop=0, op=0, lock=1)
    defaults.update(values)
    return fmt % tuple(defaults[k] for k in order)


class ProfileR22Tests(unittest.TestCase):
    def test_revision_and_package(self):
        self.assertTrue(PROFILE['revision'].startswith('R22'))
        self.assertEqual(PROFILE['package']['name'], 'R22')
        self.assertEqual(snapshot()['package'], 'R22')
        self.assertEqual(PROFILE['status'], 'design_baseline_not_physical_acceptance')

    def test_package_keeps_firmware_names_and_constants(self):
        # The R22 manual's first power-on step expects this banner.
        self.assertIn('Serial.println("READY_R21_4")', FIRMWARE)
        self.assertEqual((PROFILE['lock']['lock_deg'], PROFILE['lock']['free_deg'], PROFILE['lock']['settle_ms']), (10, 170, 1000))
        self.assertEqual(PROFILE['end_stops']['command_range_mm'], [0, 200])

    def test_no_return_spring_and_power_rule(self):
        self.assertIs(PROFILE['lock']['return_spring'], False)
        self.assertIn('LOCK=1', PROFILE['power_loss']['power_off_rule'])
        self.assertIn('LOCK=1', snapshot()['power_off_rule'])
        cw = PROFILE['counterweight']
        self.assertLessEqual(max(cw['candidate_kg']), cw['moving_mass_est_kg'], 'counterweight lighter than moving mass')

    def test_bearing_free_lower_drive(self):
        self.assertIn('none', PROFILE['lower_drive']['bearings'])
        self.assertEqual(PROFILE['lower_drive']['drive_pwm_limit'], 80)
        self.assertIn('DRIVE_LEASE=300', FIRMWARE)
        self.assertIn('abs(l)>80', FIRMWARE)

    def test_records_and_manual_exist(self):
        for path in list(PROFILE['records'].values()) + [PROFILE['package']['manual']]:
            with self.subTest(path=path):
                self.assertTrue((ROOT / path).is_file(), path)

    def test_budget_matches_package(self):
        b = PROFILE['fixed_purchase_krw']
        self.assertEqual(b['round1'] + b['round2'] + b['round3'], b['total'])
        self.assertEqual(500000 - b['total'], b['remaining'])
        self.assertEqual(b['remaining'] - b['fourth_order_plan'], b['reserve_after_fourth'])
        self.assertEqual(b['reserve_after_fourth'] - b['planned_extra'], b['reserve_after_extra'])
        self.assertGreaterEqual(b['reserve_after_extra'], 0)


class StatusTests(unittest.TestCase):
    def test_parse_firmware_status_format(self):
        f = framing.parse_status(firmware_status_line(lock=2, op=3, z_est=125.0))
        self.assertEqual((f['lock'], f['op'], f['z_est'], f['ref']), (2, 3, 125.0, 1))

    def test_unparseable_status(self):
        for raw in (None, 'MOCK_OK_STATUS', 'DISCONNECTED', 'STATUS PAN=x', 'STATUS PAN=0.0 LOCK=9 OP=0 REF=0 STOP=0 EN=0',
                    'STATUS PAN=0.0 TILT=0.0 Z_EST=0.0 EN=0 REF=1 STOP=0 OP=0 LIM=0,0,0,0'):
            with self.subTest(raw=raw):
                self.assertIsNone(framing.parse_status(raw))

    def test_power_off_assessment(self):
        cases = [(dict(lock=1, op=0), True), (dict(lock=1, op=2), False), (dict(lock=2, op=0), False),
                 (dict(lock=0, op=0), False), (dict(lock=0, stop=1, ref=0), False)]
        for values, expected in cases:
            with self.subTest(values=values):
                safe, note = framing.power_off_assessment(framing.parse_status(firmware_status_line(**values)))
                self.assertIs(safe, expected); self.assertTrue(note)
        self.assertEqual(framing.power_off_assessment(None)[0], None)

    def test_status_reports_lock_state_from_board(self):
        c = framing.ESP32Controller('mock')
        with patch.object(c, 'send', return_value=firmware_status_line(lock=2)):
            st = c.status()
        self.assertEqual(st['lock_state'], 'free'); self.assertIs(st['power_off_safe'], False)
        self.assertIn('LOCK=2', st['power_off_note'])
        st = framing.ESP32Controller('mock').status()  # mock board: unknown, never "safe"
        self.assertIsNone(st['power_off_safe']); self.assertIsNone(st['lock_state'])


class LockRecoveryTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, PB_LIFT_CALIBRATED='1'); env.start(); self.addCleanup(env.stop)

    def test_failed_height_change_warns_pin_may_be_out(self):
        c = framing.ESP32Controller('mock'); sent = []
        def send(cmd):
            sent.append(cmd)
            if cmd.startswith('Z '): raise RuntimeError('ESP32 응답 불일치 또는 시간 초과')
            return 'OK'
        c.send = send
        with self.assertRaisesRegex(RuntimeError, '복귀 스프링 없음'):
            c.set_height_mm(100)
        self.assertEqual(sent, ['UNLOCK', 'Z 100.0']); self.assertEqual(c.z_mm, 0)

    def test_unverified_axis_refused_before_unlock(self):
        c = framing.ESP32Controller('mock'); c.mock = False; sent = []
        c.send = lambda cmd: sent.append(cmd) or 'OK'
        with patch.dict(os.environ, PB_VERIFIED_AXES='lock'):
            with self.assertRaisesRegex(RuntimeError, '실물 축 시험 미확인'):
                c.set_height_mm(100)
        self.assertEqual(sent, [], 'the pin must not be pulled when Z would be refused')

    def test_lock_command(self):
        c = framing.ESP32Controller('mock'); sent = []
        c.send = lambda cmd: sent.append(cmd) or 'OK_LOCK'
        self.assertEqual(c.lock()['confirmation'], 'timed_not_sensed'); self.assertEqual(sent, ['LOCK'])
        c._stop_latched = True
        with self.assertRaisesRegex(RuntimeError, 'REFERENCE'):
            c.lock()
        self.assertEqual(sent, ['LOCK'])


if __name__ == '__main__':
    unittest.main()
