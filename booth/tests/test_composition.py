"""Composition evaluation and the framing loop (wait/guide, adjust, settle).

Uses synthetic observations; thresholds are the profile's starting values and
these tests do not claim they are right for a real site.
"""
import copy
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw

os.environ.update(PB_CAMERA='mock', PB_PRINTER='mock', PB_ESP32_PORT='mock', PB_FRAMING_MODE='mock')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import composition
import framing

C = composition
P = C.PROFILE


def face(cx, cy, h, w=None):
    w = h * 0.5625 if w is None else w
    return (cx - w / 2, cy - h / 2, w, h)


def obs(*faces, brightness=128, sharpness=50):
    return C.Observation(faces=list(faces), brightness=brightness, sharpness=sharpness)


class ProfileTests(unittest.TestCase):
    def test_default_profile_valid_and_marked_untested(self):
        self.assertEqual(P['status'], 'untested_thresholds')
        self.assertEqual(set(P['modes']), {'portrait', 'full_body', 'group'})
        for m in P['modes'].values():
            self.assertLessEqual(m['enter_tolerance'], m['hold_tolerance'])

    def test_invalid_profiles_rejected(self):
        bad = []
        p = copy.deepcopy(P); p['modes']['portrait']['enter_tolerance'] = .2; p['modes']['portrait']['hold_tolerance'] = .1; bad.append(p)
        p = copy.deepcopy(P); p['landmark_region'] = [.5, .1, .4, .3]; bad.append(p)
        p = copy.deepcopy(P); p['modes']['group']['people'] = [3, 2]; bad.append(p)
        p = copy.deepcopy(P); p['modes'] = {}; bad.append(p)
        p = copy.deepcopy(P); p['quality']['min_brightness'] = 300; bad.append(p)
        for b in bad:
            with self.subTest(b=b.get('modes', {}).keys()), self.assertRaises(ValueError):
                C.validate_profile(b)

    def test_site_profile_file_selected_by_env(self):
        p = copy.deepcopy(P); p['site'] = 'riverside'; p['landmark_region'] = [.6, .1, .95, .5]
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'site.json'; path.write_text(json.dumps(p))
            with patch.dict(os.environ, PB_SITE_PROFILE=str(path)):
                self.assertEqual(C.load_profile()['site'], 'riverside')


class EvaluateTests(unittest.TestCase):
    def reasons(self, o, mode='portrait', phase='enter', profile=None):
        return C.evaluate(o, mode, phase, profile).issues

    def test_good_portrait(self):
        ev = C.evaluate(obs(face(.5, .4, .2)), 'portrait')
        self.assertTrue(ev.ok); self.assertEqual(ev.reason, 'ok'); self.assertEqual(ev.people, 1)

    def test_each_issue(self):
        self.assertEqual(self.reasons(None), ['no_person'])
        self.assertEqual(self.reasons(obs()), ['no_person'])
        self.assertIn('too_many', self.reasons(obs(face(.4, .4, .2), face(.6, .4, .2))))
        self.assertIn('too_few', self.reasons(obs(face(.5, .4, .15)), 'group'))
        self.assertIn('too_dark', self.reasons(obs(face(.5, .4, .2), brightness=20)))
        self.assertIn('too_bright', self.reasons(obs(face(.5, .4, .2), brightness=240)))
        self.assertIn('blur', self.reasons(obs(face(.5, .4, .2), sharpness=1)))
        self.assertIn('size_small', self.reasons(obs(face(.5, .4, .05))))
        self.assertIn('size_large', self.reasons(obs(face(.5, .4, .5))))
        self.assertIn('placement', self.reasons(obs(face(.75, .4, .2))))

    def test_modes_use_their_own_targets(self):
        # Same face: fine for a portrait, too large and too low for full body.
        o = obs(face(.5, .4, .2))
        self.assertTrue(C.evaluate(o, 'portrait').ok)
        self.assertIn('size_large', self.reasons(o, 'full_body'))
        self.assertTrue(C.evaluate(obs(face(.5, .22, .07)), 'full_body').ok)
        self.assertTrue(C.evaluate(obs(face(.42, .4, .12), face(.58, .4, .12)), 'group').ok)

    def test_group_placement_uses_centroid(self):
        self.assertTrue(C.evaluate(obs(face(.3, .4, .12), face(.7, .4, .12)), 'group').ok)
        self.assertIn('placement', self.reasons(obs(face(.6, .4, .12), face(.85, .4, .12)), 'group'))

    def test_hysteresis_between_enter_and_hold(self):
        m = P['modes']['portrait']
        off = (m['enter_tolerance'] + m['hold_tolerance']) / 2
        o = obs(face(.5 + off, .4, .2))
        self.assertFalse(C.evaluate(o, 'portrait', 'enter').ok)
        self.assertTrue(C.evaluate(o, 'portrait', 'hold').ok)

    def test_landmark_visibility(self):
        p = copy.deepcopy(P); p['landmark_region'] = [.45, .2, .75, .6]
        self.assertAlmostEqual(C.landmark_covered([face(.5, .4, .2)], p['landmark_region']), .55, delta=.01)
        self.assertIn('landmark', self.reasons(obs(face(.5, .4, .2)), profile=p))
        # Partly overlapping (16 %) stays under landmark_max_covered (25 %).
        self.assertTrue(C.evaluate(obs(face(.5, .4, .2)), 'portrait', profile={**p, 'landmark_region': [.55, .05, .95, .6]}).ok)
        p['landmark_region'] = [.8, .05, .98, .3]
        self.assertTrue(C.evaluate(obs(face(.5, .4, .2)), 'portrait', profile=p).ok)

    def test_mock_observation_satisfies_every_mode(self):
        for mode in P['modes']:
            with self.subTest(mode=mode):
                self.assertTrue(C.evaluate(C.mock_observation(mode), mode).ok)

    def test_unknown_mode_or_phase(self):
        with self.assertRaises(ValueError): C.evaluate(obs(), 'selfie')
        with self.assertRaises(ValueError): C.evaluate(obs(), 'portrait', 'later')


class ImageQualityTests(unittest.TestCase):
    def test_brightness_and_sharpness_proxies(self):
        flat = Image.new('RGB', (640, 360), (128, 128, 128))
        dark = Image.new('RGB', (640, 360), (10, 10, 10))
        edges = Image.new('RGB', (640, 360), (128, 128, 128))
        d = ImageDraw.Draw(edges)
        for x in range(0, 640, 16):
            d.rectangle([x, 0, x + 7, 359], fill=(250, 250, 250))
        bf, sf = C.image_quality(flat); bd, _ = C.image_quality(dark); _, se = C.image_quality(edges)
        self.assertAlmostEqual(bf, 128, delta=1); self.assertLess(bd, 20)
        self.assertLess(sf, 1); self.assertGreater(se, P['quality']['min_sharpness'])

    def test_no_detector_is_not_framed(self):
        with patch.dict(os.environ, PB_FRAMING_MODE='opencv'), patch.object(C, 'get_face_cascade', return_value=None):
            self.assertIsNone(C.observe(Image.new('RGB', (20, 20)), 'portrait'))
            self.assertFalse(framing.check_subject(Image.new('RGB', (20, 20)), 'portrait').ok)


class Cam:
    def __init__(self): self.reads = 0
    def capture(self):
        self.reads += 1
        return Image.new('RGB', (32, 18))


class PrepareTests(unittest.TestCase):
    """framing.prepare with scripted observations; head motion is the mock controller."""

    def setUp(self):
        self.ctl = framing.get_esp32()
        self.ctl.pan_deg = self.ctl.tilt_deg = 0.0
        self.ctl._stop_latched = False
        t = patch.dict(P['timing'], settle_s=.3, frame_call_s=1.0)
        t.start(); self.addCleanup(t.stop)

    def script(self, *observations):
        seq = list(observations)
        def observe(img, mode):
            return seq.pop(0) if len(seq) > 1 else seq[0]
        return patch.object(C, 'observe', side_effect=observe)

    def test_framed_only_after_settling(self):
        with self.script(obs(face(.5, .4, .2))):
            t0 = time.monotonic(); r = framing.prepare(Cam(), 0, mode='portrait')
        self.assertTrue(r['framed']); self.assertGreaterEqual(time.monotonic() - t0, .3)
        self.assertFalse(r['adjusted']); self.assertEqual(r['motion'], 'auto')

    def test_flapping_subject_never_settles(self):
        good, bad = obs(face(.5, .4, .2)), obs(face(.9, .4, .2))
        seq = [good, bad] * 50
        with patch.object(C, 'observe', side_effect=lambda img, mode: seq.pop(0)), \
             patch.object(self.ctl, 'move_pan_tilt'):
            r = framing.prepare(Cam(), 0, mode='portrait', timeout_s=.6)
        self.assertFalse(r['framed'])

    def test_off_center_moves_head_then_settles(self):
        with self.script(obs(face(.7, .4, .2)), obs(face(.6, .4, .2)), obs(face(.5, .4, .2))), \
             patch.object(self.ctl, 'move_pan_tilt', wraps=self.ctl.move_pan_tilt) as move:
            r = framing.prepare(Cam(), 0, mode='portrait')
        self.assertTrue(r['framed']); self.assertTrue(r['adjusted'])
        self.assertEqual(move.call_count, 2)
        self.assertLess(move.call_args_list[0].args[0], 0, 'subject right of target -> pan negative (existing convention)')

    def test_no_person_waits_without_moving(self):
        with self.script(obs()), patch.object(self.ctl, 'move_pan_tilt') as move:
            r = framing.prepare(Cam(), 0, mode='portrait', timeout_s=.4)
        self.assertFalse(r['framed']); self.assertEqual(r['reason'], 'no_person'); move.assert_not_called()

    def test_user_issues_are_guided_not_moved(self):
        with self.script(obs(face(.5, .4, .05))), patch.object(self.ctl, 'move_pan_tilt') as move:
            r = framing.prepare(Cam(), 0, mode='portrait', timeout_s=.4)
        self.assertEqual(r['reason'], 'size_small'); self.assertIn('가까이', r['hint']); move.assert_not_called()

    def test_motion_failure_falls_back_to_guidance(self):
        with self.script(obs(face(.8, .4, .2))), \
             patch.object(self.ctl, 'move_pan_tilt', side_effect=RuntimeError('실물 제어 비활성')) as move:
            r = framing.prepare(Cam(), 0, mode='portrait', timeout_s=.4)
        self.assertFalse(r['framed']); self.assertEqual(r['motion'], 'guide_only')
        self.assertEqual(r['reason'], 'placement'); self.assertEqual(move.call_count, 1, 'no retry storm')
        self.assertIn('비활성', r['motion_note'])

    def test_head_limit_is_never_exceeded(self):
        self.ctl.pan_deg = 44.0
        with self.script(obs(face(.1, .4, .2))), patch.object(self.ctl, 'move_pan_tilt', wraps=self.ctl.move_pan_tilt) as move:
            r = framing.prepare(Cam(), 0, mode='portrait', timeout_s=.5)
        self.assertEqual(self.ctl.pan_deg, 45.0); self.assertEqual(move.call_count, 1)
        self.assertEqual(r['motion'], 'guide_only'); self.assertIn('한계', r['motion_note'])

    def test_no_detector_returns_at_once(self):
        cam = Cam()
        with patch.object(C, 'observe', return_value=None):
            r = framing.prepare(cam, 0, mode='portrait')
        self.assertEqual(r['reason'], 'no_detector'); self.assertEqual(cam.reads, 1)


if __name__ == '__main__':
    unittest.main()
