import os,re,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from hardware_profile import PROFILE,require_axis,snapshot
class HardwareProfileTests(unittest.TestCase):
 def test_default_unverified_and_status_stop_remain_available(self):
  with patch.dict(os.environ,PB_VERIFIED_AXES=''):
   for c in ['PAN 1','TILT 1','Z 25','LOCK','UNLOCK','REFERENCE','DRIVE 1 1']:
    with self.subTest(c=c),self.assertRaises(RuntimeError):require_axis(c)
   require_axis('STOP');require_axis('STATUS');self.assertEqual(snapshot()['verified_axes'],[])
 def test_axes_independent_and_lift_requires_lock(self):
  with patch.dict(os.environ,PB_VERIFIED_AXES='pan'):
   require_axis('PAN 1')
   with self.assertRaises(RuntimeError):require_axis('TILT 1')
  with patch.dict(os.environ,PB_VERIFIED_AXES='lift'):
   with self.assertRaises(RuntimeError):require_axis('Z 25')
  with patch.dict(os.environ,PB_VERIFIED_AXES='lift,lock'):require_axis('Z 25')
 def test_typo_not_silently_accepted(self):
  with patch.dict(os.environ,PB_VERIFIED_AXES='all'):
   with self.assertRaises(RuntimeError):require_axis('PAN 1')
 def test_firmware_and_profile_pin_contract(self):
  s=(Path(__file__).resolve().parents[1]/'esp32_firmware/photobuddy_r21/photobuddy_r21.ino').read_text()
  extract=lambda key:[int(x) for x in re.search(key+r'\[\]=\{([^}]+)',s).group(1).split(',')]
  p=PROFILE['pins']
  self.assertEqual(extract('SERVO_PINS'),[p[k] for k in ['lift','lock','pan','tilt']])
  self.assertEqual(extract('MOTOR_PINS'),[p[k] for k in ['left_rpwm','left_lpwm','right_rpwm','right_lpwm']])
  self.assertEqual(int(re.search(r'\bPIN_EN=(\d+)',s).group(1)),p['motor_enable'])
  # R21.4: no switch inputs in firmware or profile.
  for name in ['TOP','BOT','LOCKED','FREE']:self.assertIsNone(re.search(r'\b'+name+r'=\d+',s))
  for key in ['top','bottom','locked','free']:self.assertNotIn(key,p)
  self.assertFalse(PROFILE['switches']['installed'])
 def test_firmware_lift_and_lock_constants_match_profile(self):
  s=(Path(__file__).resolve().parents[1]/'esp32_firmware/photobuddy_r21/photobuddy_r21.ino').read_text()
  num=lambda name:float(re.search(r'\b'+name+r'=([-\d.]+)f?\s*[,;]',s).group(1))
  L,K=PROFILE['lift'],PROFILE['lock']
  self.assertEqual(num('MM_PER_RAD'),L['mm_per_rad']);self.assertEqual(num('LIFT_DEG_AT_Q0'),L['deg_at_q0'])
  self.assertEqual(num('LIFT_DIR'),L['direction']);self.assertEqual(num('Q_PITCH'),L['slot_pitch_mm'])
  self.assertEqual(num('LOCK_DEG'),K['lock_deg']);self.assertEqual(num('FREE_DEG'),K['free_deg'])
  self.assertEqual(num('LOCK_SETTLE_MS'),K['settle_ms'])
  import math
  for q in (100,200):self.assertAlmostEqual(L['deg_at_q0']+L['direction']*math.degrees(q/L['mm_per_rad']),L['deg_at_q%d'%q],places=1)
  # Scotch yoke: crank 5.5 mm must retract the pin past its 8 mm engagement.
  stroke=5.5*(math.cos(0)-math.cos(math.radians(K['free_deg']-K['lock_deg'])))
  self.assertGreater(stroke,8.0+2.0)
 def test_bench_marks_do_not_claim_physical_approval(self):
  with patch.dict(os.environ,PB_VERIFIED_AXES='pan,tilt,lift,lock,drive'):
   self.assertEqual(snapshot()['status'],'design_baseline_not_physical_acceptance')
   self.assertFalse(snapshot()['servo_supply']['four_servo_load_approved'])
