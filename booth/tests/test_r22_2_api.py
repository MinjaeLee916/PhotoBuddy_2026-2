"""Real Flask regressions. Skipped rather than using a stub HTTP implementation."""
import importlib.util,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
AVAILABLE=all(importlib.util.find_spec(k) for k in ('flask','qrcode'))
@unittest.skipUnless(AVAILABLE,'Flask/qrcode unavailable; HTTP regression unverified')
class R222ApiTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  os.environ.update(PB_CAMERA='mock',PB_PRINTER='mock',PB_ESP32_PORT='mock',PB_FRAMING_MODE='mock')
  import app
  cls.p=app
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.old=self.p.PHOTO_DIR;self.p.PHOTO_DIR=Path(self.tmp.name)
  self.p._sessions.clear();self.c=self.p.app.test_client();self.c.environ_base['REMOTE_ADDR']='127.0.0.1'
  self.headers={'X-PhotoBuddy-Token':self.c.get('/api/status').json['csrf_token']}
  self.sid=self.post('/api/session',{'consent':True}).json['sid'];self.d=self.p.PHOTO_DIR/self.sid
  for k in range(1,5):Image.new('RGB',(64,64),'blue').save(self.d/f'shot_{k}.jpg')
  self.assertEqual(self.post(f'/api/session/{self.sid}/finish').status_code,200)
 def tearDown(self):self.p.PHOTO_DIR=self.old;self.tmp.cleanup()
 def post(self,path,data=None):return self.c.post(path,json=data or {},headers=self.headers)
 def test_retake_invalidates_composites_download_and_print(self):
  self.assertEqual(self.post(f'/api/session/{self.sid}/retake',{'index':4}).status_code,200)
  self.assertFalse((self.d/'final.jpg').exists());self.assertFalse((self.d/'print_source.jpg').exists())
  self.assertEqual(self.post(f'/api/session/{self.sid}/print').status_code,409)
  self.assertEqual(self.c.get(f'/p/{self.sid}').status_code,404)
  self.assertEqual(self.c.get(f'/qr/{self.sid}.png').status_code,404)
  Image.new('RGB',(64,64),'red').save(self.d/'shot_4.jpg')
  self.assertEqual(self.post(f'/api/session/{self.sid}/finish').status_code,200)
  r=self.c.get(f'/photos/{self.sid}/final.jpg');self.assertEqual(r.status_code,200);r.close()
 def test_incomplete_finish_cannot_print_or_download_partial_output(self):
  with patch.object(self.p,'compose_for_print',side_effect=RuntimeError('injected')):
   self.assertEqual(self.post(f'/api/session/{self.sid}/finish').status_code,503)
  self.assertEqual(self.post(f'/api/session/{self.sid}/print').status_code,409)
  self.assertEqual(self.c.get(f'/photos/{self.sid}/final.jpg').status_code,404)
 def test_error_or_evicted_job_needs_explicit_reprint(self):
  self.p._sessions[self.sid]['print_job_id']='previous'
  for previous in (None,{'status':'error'},{'status':'done'}):
   with patch.object(self.p.printer,'get_job',return_value=previous),patch.object(self.p.printer,'submit',return_value={'job_id':'new','status':'queued'}) as submit:
    self.assertEqual(self.post(f'/api/session/{self.sid}/print').status_code,409);submit.assert_not_called()
    self.assertEqual(self.post(f'/api/session/{self.sid}/print',{'reprint':True}).status_code,200)
 def test_active_print_cannot_be_forced_with_reprint(self):
  self.p._sessions[self.sid]['print_job_id']='active'
  for status in ('queued','printing'):
   with patch.object(self.p.printer,'get_job',return_value={'status':status}),patch.object(self.p.printer,'submit') as submit:
    self.assertEqual(self.post(f'/api/session/{self.sid}/print',{'reprint':True}).status_code,409);submit.assert_not_called()
 def test_missing_camera_keeps_server_and_hardware_status_up(self):
  from camera import UnavailableCamera
  with patch.object(self.p,'get_camera',side_effect=RuntimeError('absent')):
   cam=self.p.open_camera('pi')
  self.assertIsInstance(cam,UnavailableCamera)
  with patch.object(self.p,'camera',cam):
   st=self.c.get('/api/status').json
   self.assertEqual(st['camera'],'unavailable');self.assertFalse(st['camera_health']['healthy'])
   self.assertEqual(self.c.get('/api/hw/status').status_code,200)
   sid=self.post('/api/session',{'consent':True}).json['sid']
   r=self.post(f'/api/session/{sid}/frame');self.assertGreaterEqual(r.status_code,500);self.assertIn('카메라',r.json['error'])
   self.assertFalse(list((self.p.PHOTO_DIR/sid).glob('shot_*')))
  with patch.object(self.p,'get_camera',side_effect=ValueError('bad kind')),self.assertRaises(ValueError):
   self.p.open_camera('typo')  # a configuration error still stops the server
 def test_photo_responses_are_not_cached(self):
  response=self.c.get(f'/photos/{self.sid}/final.jpg')
  self.assertEqual(response.status_code,200)
  self.assertEqual(response.headers['Cache-Control'],'no-store');response.close()
 def test_lan_qr_reader_cannot_access_live_camera(self):
  lan=self.p.app.test_client();lan.environ_base['REMOTE_ADDR']='192.168.4.25'
  self.assertEqual(lan.get('/stream').status_code,403)
  self.assertEqual(lan.get(f'/p/{self.sid}').status_code,200)
  r=lan.get(f'/photos/{self.sid}/final.jpg');self.assertEqual(r.status_code,200);r.close()
if __name__=='__main__':unittest.main()
