import json
import unittest
from pathlib import Path
from photobuddy.core import Session, Observation, CommandError
CFG = json.loads((Path(__file__).parents[1] / 'photobuddy/config/r06.json').read_text())
def obs(t, frame=None, **kw):
    values = dict(timestamp=t, frame_id=round(t*100) if frame is None else frame,
                  detected=True, people=1, height=.65, visible=True)
    values.update(kw)
    return Observation(**values)
class CoreTests(unittest.TestCase):
    def setUp(self): self.s = Session(CFG)
    def begin_countdown(self):
        self.s.command({'action':'start'}, 0)
        for i in range(15): self.s.tick(i/10, obs(i/10))
        self.assertEqual(self.s.state, 'COUNTDOWN')
    def test_capture_once_after_stable_countdown(self):
        self.begin_countdown()
        for i in range(15,47): self.s.tick(i/10, obs(i/10))
        self.assertEqual(self.s.state, 'CAPTURING')
        token, _ = self.s.shot_request
        self.assertTrue(self.s.complete_capture(token, '/photos/test.jpg'))
        self.assertFalse(self.s.complete_capture(token, '/photos/duplicate.jpg'))
        self.assertEqual([e['value'] for e in self.s.events if e['kind']=='countdown'], [3,2,1])
        self.assertEqual(self.s.state, 'PREVIEW')
    def test_out_of_frame_cancels_countdown(self):
        self.begin_countdown()
        self.s.tick(1.5, obs(1.5, visible=False))
        self.assertEqual(self.s.state, 'ALIGNING')
        self.assertIsNone(self.s.countdown_start)
        self.assertEqual(self.s.events[-1]['kind'], 'cancel_audio')
    def test_frozen_frame_cancels_countdown(self):
        self.begin_countdown()
        self.s.tick(2.1, obs(1.4))
        self.assertEqual(self.s.state, 'ALIGNING')
    def test_stale_gap_restarts_settling(self):
        self.s.command({'action':'start'}, 0)
        self.s.tick(0, obs(0))
        self.s.tick(1, obs(0))
        self.s.tick(1.3, obs(1.3))
        self.assertEqual(self.s.state, 'SETTLING')
    def test_stop_invalidates_pending_capture(self):
        self.begin_countdown()
        self.s.tick(4.3, obs(4.3))
        token = self.s.session_id
        self.s.command({'action':'stop'}, 4.4)
        self.assertFalse(self.s.complete_capture(token, '/photos/late.jpg'))
        self.assertEqual(self.s.state, 'STOPPED')
        with self.assertRaises(CommandError): self.s.command({'action':'start'}, 5)
    def test_cancel_does_not_hide_latched_stop(self):
        self.s.command({'action':'stop'},0)
        self.s.command({'action':'cancel'},1)
        self.assertEqual(self.s.state,'STOPPED')
    def test_lift_drive_interlock(self):
        self.s.command({'action':'lift','height':25}, 0)
        with self.assertRaises(CommandError): self.s.command({'action':'drive','speed':.05}, .1)
        for i in range(21): self.s.tick(i/10, obs(i/10))
        self.assertEqual(self.s.lift, 25)
        self.assertTrue(self.s.locked)
        with self.assertRaises(CommandError): self.s.command({'action':'drive','speed':.05}, 3)
    def test_drive_deadman(self):
        self.s.command({'action':'drive','speed':.05}, 0)
        self.s.tick(.5, None)
        self.assertEqual(self.s.drive, 0)
    def test_real_mode_rejects_actuation(self):
        s = Session(CFG, simulation=False)
        for cmd in ({'action':'jog','pan':0,'tilt':0}, {'action':'lift','height':0},
                    {'action':'drive','speed':0}, {'action':'lock','locked':True}):
            with self.assertRaises(CommandError): s.command(cmd, 0)
    def test_inputs_rejected_atomically(self):
        for value in [float('nan'), float('inf'), True, '1', 91]:
            with self.assertRaises(CommandError): self.s.command({'action':'jog','pan':1,'tilt':value}, 0)
            self.assertEqual(self.s.pan, 0)
    def test_multiple_people_prevent_capture(self):
        self.begin_countdown()
        self.s.tick(1.5, obs(1.5, people=2))
        self.assertEqual(self.s.state, 'ALIGNING')
    def test_disconnect_does_not_auto_resume(self):
        self.begin_countdown()
        self.s.set_connection(False)
        self.s.set_connection(True)
        self.assertEqual(self.s.state, 'ERROR')
        self.s.command({'action':'reset'}, 2)
        self.assertEqual(self.s.state, 'IDLE')
    def test_camera_10hz_controller_50hz_reaches_default_target(self):
        self.s.command({'action':'start'}, 0)
        frame=None
        for i in range(751):
            t=i*.02
            if i%5==0:
                frame=obs(t,cx=.68-self.s.pan/100,cy=.58-self.s.tilt/100)
            self.s.tick(t,frame)
            if self.s.state=='CAPTURING':break
        self.assertEqual(self.s.state,'CAPTURING')
        self.assertLess(abs(self.s.error_x),.06)
if __name__ == '__main__': unittest.main()
