import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from PIL import Image
AVAILABLE=all(importlib.util.find_spec(x) for x in ('flask','qrcode'))
@unittest.skipUnless(AVAILABLE,'Flask/qrcode unavailable; no HTTP pass claim')
class ApiTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  os.environ.update(PB_CAMERA='mock',PB_PRINTER='mock',PB_ESP32_PORT='mock',PB_FRAMING_MODE='mock')
  sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
  import app
  cls.pb=app
 # app owns the shared camera; closing it here breaks later test modules.
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.p=self.pb
  self.old=self.p.PHOTO_DIR;self.p.PHOTO_DIR=Path(self.tmp.name)
  self.p._sessions.clear();self.c=self.p.app.test_client();self.c.environ_base['REMOTE_ADDR']='127.0.0.1'
  self.headers={'X-PhotoBuddy-Token':self.c.get('/api/status').json['csrf_token']}
  self.p.app.config['TESTING']=True
  # Settling is tested in test_composition; keep HTTP tests fast.
  settle=patch.dict(self.p.composition.PROFILE['timing'],settle_s=0);settle.start();self.addCleanup(settle.stop)
  time.sleep(.12)
 def tearDown(self):self.p.PHOTO_DIR=self.old;self.tmp.cleanup()
 def post(self,path,data=None):return self.c.post(path,json={} if data is None else data,headers=self.headers)
 START={'layout':'strip','color':'black','consent':True}
 def sid(self,**kw):return self.post('/api/session',{**self.START,**kw}).json['sid']
 def test_normal_four_shots_and_mock_print(self):
  sid=self.sid()
  for i in range(4):
   self.assertTrue(self.post(f'/api/session/{sid}/frame').json['framed'])
   self.assertEqual(self.post(f'/api/session/{sid}/shot').json['index'],i+1)
  f=self.post(f'/api/session/{sid}/finish');self.assertEqual(f.status_code,200);self.assertFalse(f.json['printer_ready'])
  with Image.open(self.p.PHOTO_DIR/sid/'print_source.jpg') as img:self.assertGreater(sum(img.getpixel((5,5))),700)
  self.assertEqual(self.c.get(f'/qr/{sid}.png').status_code,200)
  self.assertEqual(self.c.get(f'/p/{sid}').status_code,200)
  job=self.post(f'/api/session/{sid}/print').json
  for _ in range(40):
   cur=self.c.get('/api/print/'+job['job_id']).json
   if cur['status'] in ('done','error'):break
   time.sleep(.05)
  self.assertEqual(cur['status'],'done');self.assertEqual(cur['backend'],'mock')
 def test_failed_frame_and_direct_shot_blocked(self):
  sid=self.sid();self.assertEqual(self.post(f'/api/session/{sid}/shot').status_code,409)
  with patch.object(self.p.framing,'prepare',return_value={'framed':False}):self.post(f'/api/session/{sid}/frame')
  self.assertEqual(self.post(f'/api/session/{sid}/shot').status_code,409)
 def test_cancel_invalidates_delayed_capture(self):
  sid=self.sid();self.post(f'/api/session/{sid}/frame');entered=threading.Event();release=threading.Event();result=[]
  def capture():entered.set();release.wait(2);return Image.new('RGB',(20,20))
  def call():
   with self.p.app.test_client() as c:result.append(c.post(f'/api/session/{sid}/shot',json={},headers=self.headers).status_code)
  with patch.object(self.p.camera,'capture',side_effect=capture):
   t=threading.Thread(target=call);t.start();self.assertTrue(entered.wait(1))
   self.assertEqual(self.post(f'/api/session/{sid}/cancel').status_code,200)
   release.set();t.join(3)
  self.assertEqual(result,[409]);self.assertFalse(list((self.p.PHOTO_DIR/sid).glob('shot_*')))
 def test_timeout_blocks_overlap_and_late_save(self):
  sid=self.sid();self.post(f'/api/session/{sid}/frame');release=threading.Event();entered=threading.Event()
  def capture():entered.set();release.wait(3);return Image.new('RGB',(20,20))
  with patch.object(self.p.camera,'capture',side_effect=capture),patch.dict(os.environ,PB_WORK_TIMEOUT='.03'):
   r=self.post(f'/api/session/{sid}/shot');self.assertTrue(entered.is_set());self.assertEqual(r.status_code,504)
   self.assertEqual(self.post('/api/session',self.START).status_code,409)
   release.set()
   for _ in range(60):
    if not self.p._busy:break
    time.sleep(.01)
  self.assertFalse(self.p._busy);self.assertFalse(list((self.p.PHOTO_DIR/sid).glob('shot_*')))
 def test_subject_leaves_after_countdown(self):
  sid=self.sid();self.post(f'/api/session/{sid}/frame')
  left=self.p.composition.Evaluation(False,['no_person'],'사진 영역 안으로 들어와 주세요')
  with patch.object(self.p.framing,'check_subject',return_value=left):
   r=self.post(f'/api/session/{sid}/shot')
  self.assertEqual(r.status_code,409);self.assertEqual(r.json['code'],'reframe');self.assertEqual(r.json['evaluation']['reason'],'no_person')
  self.assertFalse(list((self.p.PHOTO_DIR/sid).glob('shot_*')))
  # The failed shot voided the framing: reframing is required, and then the shot works.
  self.assertEqual(self.post(f'/api/session/{sid}/shot').status_code,409)
  self.assertTrue(self.post(f'/api/session/{sid}/frame').json['framed'])
  self.assertEqual(self.post(f'/api/session/{sid}/shot').json['index'],1)
 def test_consent_and_mode_are_required_and_validated(self):
  for b in ({'layout':'strip','color':'black'},{**self.START,'consent':'yes'},{**self.START,'consent':1},
            {**self.START,'mode':'selfie'},{**self.START,'mode':['group']}):
   with self.subTest(b=b):self.assertEqual(self.post('/api/session',b).status_code,400)
  self.assertFalse(list(self.p.PHOTO_DIR.iterdir()))
  for mode in self.p.composition.PROFILE['modes']:
   sid=self.sid(mode=mode);self.assertEqual(self.p._sessions[sid]['mode'],mode)
   self.assertTrue(self.post(f'/api/session/{sid}/frame').json['framed'])
   self.assertIn(mode,(self.p.PHOTO_DIR/sid/'options.txt').read_text())
  status=self.c.get('/api/status').json['site_profile']
  self.assertEqual(set(status['modes']),set(self.p.composition.PROFILE['modes']))
 def test_framing_waits_and_guides_when_nobody_is_there(self):
  sid=self.sid()
  with patch.object(self.p.composition,'observe',return_value=self.p.composition.Observation()),\
       patch.dict(self.p.composition.PROFILE['timing'],frame_call_s=.2):
   r=self.post(f'/api/session/{sid}/frame').json
  self.assertFalse(r['framed']);self.assertEqual(r['reason'],'no_person');self.assertIn('들어와',r['hint'])
  self.assertFalse(r['adjusted'],'no person: the head must not hunt around')
  self.assertEqual(self.post(f'/api/session/{sid}/shot').status_code,409)
 def test_countdown_check_requires_framing_and_voids_it_on_failure(self):
  sid=self.sid()
  self.assertEqual(self.post(f'/api/session/{sid}/check').status_code,409)
  self.post(f'/api/session/{sid}/frame')
  self.assertEqual(self.post(f'/api/session/{sid}/check').json['ready'],True)
  left=self.p.composition.Evaluation(False,['placement'],'화면 가운데로 와 주세요',.3,0,1)
  with patch.object(self.p.framing,'check_subject',return_value=left):
   r=self.post(f'/api/session/{sid}/check').json
  self.assertFalse(r['ready']);self.assertEqual(r['evaluation']['reason'],'placement')
  self.assertEqual(self.post(f'/api/session/{sid}/shot').status_code,409)
 def test_retake_latest_shot_only_and_limited(self):
  sid=self.sid();d=self.p.PHOTO_DIR/sid
  for _ in range(2):self.post(f'/api/session/{sid}/frame');self.post(f'/api/session/{sid}/shot')
  for bad in ({},{'index':'2'},{'index':True},{'index':1},{'index':3}):
   with self.subTest(bad=bad):self.assertIn(self.post(f'/api/session/{sid}/retake',bad).status_code,(400,409))
  self.assertEqual(sorted(p.name for p in d.glob('shot_*')),['shot_1.jpg','shot_2.jpg'])
  limit=self.p.composition.PROFILE['timing']['max_retakes_per_shot']
  for k in range(limit):
   r=self.post(f'/api/session/{sid}/retake',{'index':2});self.assertEqual(r.status_code,200);self.assertEqual(r.json['retakes_left'],limit-k-1)
   self.assertFalse((d/'shot_2.jpg').exists())
   self.assertEqual(self.post(f'/api/session/{sid}/shot').status_code,409,'retake requires reframing')
   self.post(f'/api/session/{sid}/frame');self.assertEqual(self.post(f'/api/session/{sid}/shot').json['index'],2)
  self.assertEqual(self.post(f'/api/session/{sid}/retake',{'index':2}).status_code,409)
  self.assertTrue((d/'shot_2.jpg').exists())
 def test_worker_start_failure_clears_busy(self):
  sid=self.sid()
  with patch.object(self.p.threading.Thread,'start',side_effect=RuntimeError('injected')):
   self.assertEqual(self.post(f'/api/session/{sid}/frame').status_code,503)
  self.assertFalse(self.p._busy)
  self.assertEqual(self.post('/api/session',self.START).status_code,200)
 def test_blocked_rename_does_not_block_timeout(self):
  sid=self.sid();self.post(f'/api/session/{sid}/frame');release=threading.Event();entered=threading.Event()
  original=Path.replace
  def replace(path,target):
   entered.set();release.wait(2);return original(path,target)
  with patch.object(Path,'replace',replace),patch.dict(os.environ,PB_WORK_TIMEOUT='.03'):
   r=self.post(f'/api/session/{sid}/shot');self.assertEqual(r.status_code,504)
   self.assertTrue(entered.wait(2),'worker never reached the file rename');release.set()  # cold start may pass the 30 ms limit before rename
   for _ in range(100):
    if not self.p._busy:break
    time.sleep(.01)
  self.assertFalse(self.p._busy);self.assertFalse(list((self.p.PHOTO_DIR/sid).glob('shot_*')))
 def test_payload_validation(self):
  for b in ([],['x'],{'layout':[]},{'layout':True},{'color':{}}):self.assertEqual(self.post('/api/session',b).status_code,400)
 def test_write_token_and_hardware_gate(self):
  self.assertEqual(self.c.post('/api/session',json={}).status_code,403)
  self.assertEqual(self.post('/api/hw/drive',{'left':70,'right':70}).status_code,403)
  with patch.dict(os.environ,PB_HW_ENABLED='1',PB_HW_TOKEN='test-hardware-token'):
   self.headers['X-Hardware-Token']='test-hardware-token'
   self.assertEqual(self.post('/api/hw/drive',{'left':float('nan')}).status_code,400)
   self.assertEqual(self.post('/api/hw/z',{'mm':'100'}).status_code,400)
   self.assertEqual(self.post('/api/hw/drive',{'left':81}).status_code,400)
 def test_reference_requires_explicit_valid_slot(self):
  with patch.dict(os.environ,PB_HW_ENABLED='1',PB_HW_TOKEN='test-hardware-token'):
   self.headers['X-Hardware-Token']='test-hardware-token'
   controller=self.p.framing.get_esp32()
   with patch.object(controller,'send',return_value='MOCK_OK_REFERENCE') as send:
    for payload in ({},{'mm':None},{'mm':True},{'mm':'100'},{'mm':26},{'mm':-25},{'mm':225},{'mm':float('nan')}):
     with self.subTest(payload=payload):
      self.assertEqual(self.post('/api/hw/reference',payload).status_code,400)
    send.assert_not_called()
    for slot in (0,100,200):
     response=self.post('/api/hw/reference',{'mm':slot})
     self.assertEqual(response.status_code,200)
     self.assertEqual(response.json['z_mm'],slot)
     self.assertEqual(response.json['position_kind'],'operator_reference')
    self.assertEqual([x.args[0] for x in send.call_args_list],['REFERENCE 0','REFERENCE 100','REFERENCE 200'])
 def test_r22_lock_action_and_power_off_status(self):
  self.assertEqual(self.post('/api/hw/lock').status_code,403)
  st=self.c.get('/api/hw/status').json
  self.assertIn('power_off_safe',st);self.assertIsNone(st['power_off_safe'])
  self.assertEqual(st['hardware_profile']['package'],'R22');self.assertIn('LOCK=1',st['hardware_profile']['power_off_rule'])
  self.assertEqual(self.c.get('/api/status').json['revision'],'R22.3')
  with patch.dict(os.environ,PB_HW_ENABLED='1',PB_HW_TOKEN='test-hardware-token'):
   self.headers['X-Hardware-Token']='test-hardware-token'
   controller=self.p.framing.get_esp32()
   with patch.object(controller,'send',return_value='OK_LOCK') as send,patch.object(controller,'_stop_latched',False):
    r=self.post('/api/hw/lock');self.assertEqual(r.status_code,200);self.assertEqual(r.json['confirmation'],'timed_not_sensed')
    send.assert_called_once_with('LOCK')
 def test_photo_names_and_windows_paths(self):
  sid=self.sid()
  for name in ('..%5Coutside.jpg','C:%5Coutside.jpg','options.txt'):
   self.assertEqual(self.c.get(f'/photos/{sid}/{name}').status_code,404)
 def test_keep_exact_count(self):
  with patch.object(self.p,'MAX_SESSIONS',2):
   self.sid();self.sid();self.sid()
  self.assertEqual(len(list(self.p.PHOTO_DIR.iterdir())),2)
