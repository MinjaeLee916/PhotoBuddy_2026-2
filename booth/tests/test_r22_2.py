"""R22.2 regressions through telemetry, command, image and profile boundaries."""
import copy,io,os,sys,threading,time,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
os.environ.update(PB_CAMERA='mock',PB_PRINTER='mock',PB_ESP32_PORT='mock',PB_FRAMING_MODE='mock')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import camera,composition,esp32_link
STATUS='STATUS PAN=12.5 TILT=-5.0 Z_EST=100.0 EN=0 REF=1 STOP=0 OP=0 LOCK=1'
class Serial:
 def __init__(self,replies):self.replies=list(replies);self.writes=[];self.closed=False
 def reset_input_buffer(self):pass
 def write(self,data):self.writes.append(data.decode().strip());return len(data)
 def flush(self):pass
 def readline(self):return (self.replies.pop(0)+'\n').encode() if self.replies else b''
 def close(self):self.closed=True
def controller(replies):
 c=esp32_link.ESP32Controller('mock');c.mock=False;c.connected=True;c._ser=Serial(replies);return c
class LinkTests(unittest.TestCase):
 def test_bad_status_is_unknown_not_safe(self):
  for raw in (STATUS.replace('PAN=12.5','PAN=999.0'),STATUS.replace('TILT=-5.0','TILT=nan'),STATUS.replace('Z_EST=100.0','Z_EST=inf'),STATUS.replace('OP=0','OP=-1'),STATUS.replace('REF=1','REF=2'),STATUS.replace('EN=0','EN=0.5'),STATUS+' LOCK=1',STATUS.replace(' TILT=-5.0','')):
   with self.subTest(raw=raw):
    self.assertIsNone(esp32_link.parse_status(raw));self.assertIsNone(esp32_link.power_off_assessment(esp32_link.parse_status(raw))[0])
 def test_moving_motors_never_report_power_off_safe(self):
  self.assertIs(esp32_link.power_off_assessment(esp32_link.parse_status(STATUS.replace('EN=0','EN=1')))[0],False)
 def test_board_status_cannot_clear_local_stop(self):
  c=controller([STATUS]);c._stop_latched=True
  self.assertTrue(c._sync_from_board());self.assertTrue(c._stop_latched);self.assertEqual(c.pan_deg,12.5)
 def test_bad_status_closes_link(self):
  c=controller([STATUS.replace('PAN=12.5','PAN=999.0')]);ser=c._ser
  with self.assertRaises(RuntimeError):c.send('STATUS')
  self.assertFalse(c.connected);self.assertTrue(ser.closed)
 def test_reconnect_stops_new_board_and_requires_reference(self):
  c=controller(['OK_STOP']);old=c._ser;new=Serial([STATUS,'OK_STOP',STATUS.replace('STOP=0','STOP=1').replace('REF=1','REF=0')])
  def connect():
   c._ser=new;c.connected=True;self.assertTrue(c._sync_from_board())
  with patch.object(c,'_connect',side_effect=connect):result=c.reconnect()
  self.assertTrue(old.closed);self.assertTrue(result['stop_latched']);self.assertEqual(new.writes,['STATUS','STOP','STATUS'])
 def test_queued_reference_is_refused_after_stop(self):
  c=controller([]);errors=[];entered=threading.Event();go=threading.Event()
  class DelayedLock:
   def __enter__(self):entered.set();go.wait(2)
   def __exit__(self,*args):pass
  c._lock=DelayedLock()
  def reference():
   try:c.send('REFERENCE 100')
   except RuntimeError as exc:errors.append(str(exc))
  with patch.dict(os.environ,PB_HW_ENABLED='1',PB_VERIFIED_AXES='lift,lock'):
   t=threading.Thread(target=reference);t.start();self.assertTrue(entered.wait(1))
   # stop() publishes these before waiting for the serial exchange lock.
   with c._state_lock:c._stop_generation+=1;c._stop_latched=True
   go.set();t.join(2)
  self.assertFalse(t.is_alive());self.assertTrue(errors);self.assertEqual(c._ser.writes,[]);self.assertTrue(c.connected)
class CameraTests(unittest.TestCase):
 def test_auto_does_not_invent_mock_after_real_cameras_fail(self):
  with patch.object(camera,'PiCamera',side_effect=RuntimeError('absent')),patch.object(camera,'WebcamCamera',side_effect=RuntimeError('absent')),patch.object(camera,'MockCamera') as mock:
   camera.PiCamera.name='pi';camera.WebcamCamera.name='webcam'
   with self.assertRaises(RuntimeError):camera.get_camera('auto')
   mock.assert_not_called()
 def test_preview_cache_does_not_relabel_wrong_width_or_old_frame(self):
  c=camera.BaseCamera.__new__(camera.BaseCamera);c._lock=threading.Lock();c._stop=threading.Event();c._error=None;c._max_age=1
  c._frame_at=time.monotonic();c._latest_frame=Image.new('RGB',(640,360),'blue')
  c._latest_jpeg=c._encode_preview(Image.new('RGB',(640,360),'red'),640)
  c._preview_width=320;c._jpeg_width=640;c._jpeg_frame_at=c._frame_at-0.1
  with Image.open(io.BytesIO(c.preview_jpeg(320))) as image:
   self.assertEqual(image.width,320);self.assertGreater(image.getpixel((0,0))[2],200)
  c._stop.set()
  with self.assertRaises(RuntimeError):c.capture()
class ProfileTests(unittest.TestCase):
 def test_invalid_deadlines_and_mode_types(self):
  for key,value in [('max_reframes_per_shot',True),('max_reframes_per_shot',-1),('wait_limit_s',0),('frame_call_s',0)]:
   p=copy.deepcopy(composition.PROFILE);p['timing'][key]=value
   if key=='frame_call_s':p['timing']['settle_s']=0
   with self.subTest(key=key),self.assertRaises(ValueError):composition.validate_profile(p)
  for value in (None,[],{'modes':{'portrait':None}}):
   with self.assertRaises(ValueError):composition.validate_profile(value)
  p=copy.deepcopy(composition.PROFILE);p['modes']['portrait']['people']=[1.5,2]
  with self.assertRaises(ValueError):composition.validate_profile(p)
if __name__=='__main__':unittest.main()
