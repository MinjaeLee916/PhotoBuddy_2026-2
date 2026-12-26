import os
from pathlib import Path
import sys
import threading
import time
import unittest
from unittest.mock import patch
from PIL import Image
os.environ.update(PB_CAMERA='mock', PB_PRINTER='mock', PB_ESP32_PORT='mock', PB_FRAMING_MODE='mock')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import camera,framing,printer

class ComponentTests(unittest.TestCase):
 def test_no_detector_is_not_framed(self):
  with patch.dict(os.environ,PB_FRAMING_MODE='opencv'),patch.object(framing,'_get_face_cascade',return_value=None):
   self.assertIsNone(framing._detect_subject_center_norm(Image.new('RGB',(20,20))))
 def test_camera_disconnect_rejects_stale_capture(self):
  class C(camera.BaseCamera):
   def __init__(self):self.n=0;self.failed=threading.Event();super().__init__(30)
   def _grab(self):
    self.n+=1
    if self.n>1:self.failed.set();raise OSError('unplug')
    return Image.new('RGB',(20,20),'red')
  c=C()
  try:
   self.assertTrue(c.failed.wait(2));time.sleep(.02)
   with self.assertRaises(RuntimeError):c.capture()
   with self.assertRaises(RuntimeError):c.preview_jpeg()
  finally:c.close()
 def test_empty_ack_fails(self):
  class S:
   def reset_input_buffer(self):pass
   def write(self,b):return len(b)
   def flush(self):pass
   def readline(self):return b''
   def close(self):pass
  c=framing.ESP32Controller('mock');c.connected=True;c._ser=S();c.mock=False
  with patch.dict(os.environ,PB_HW_ENABLED='1',PB_VERIFIED_AXES='pan'):
   with self.assertRaises(RuntimeError):c.send('PAN 1')
 def test_reference_takes_lock_slot(self):
  c=framing.ESP32Controller('mock');sent=[]
  c.send=lambda cmd:sent.append(cmd) or 'OK_REFERENCE'
  self.assertEqual(c.reference(100)['z_mm'],100);self.assertEqual(sent,['REFERENCE 100']);self.assertEqual(c.z_mm,100)
  self.assertEqual(c.reference(0)['z_mm'],0);self.assertEqual(sent[-1],'REFERENCE 0')
  for bad in (26,225,-25):
   with self.subTest(bad=bad),self.assertRaises(ValueError):c.reference(bad)
  self.assertEqual(len(sent),2)
 def test_reference_requires_explicit_slot(self):
  c=framing.ESP32Controller('mock');sent=[]
  c.send=lambda cmd:sent.append(cmd) or 'OK_REFERENCE'
  with self.assertRaises(TypeError):c.reference()
  self.assertEqual(sent,[])
 def test_reference_cannot_clear_a_new_stop(self):
  c=framing.ESP32Controller('mock')
  def send(cmd):
   if cmd.startswith('REFERENCE '):c.stop()
   return 'OK'
  c.send=send
  with self.assertRaises(RuntimeError):c.reference(100)
  self.assertTrue(c._stop_latched)
  self.assertEqual(c.z_mm,0)
 def test_reference_failed_ack_keeps_previous_position(self):
  c=framing.ESP32Controller('mock');c.z_mm=75;c._stop_latched=True
  def fail(cmd):raise RuntimeError('injected missing ACK')
  c.send=fail
  with self.assertRaises(RuntimeError):c.reference(100)
  self.assertEqual(c.z_mm,75);self.assertTrue(c._stop_latched)
 def test_no_height_commit_on_unlock_error(self):
  c=framing.ESP32Controller('mock');sent=[]
  def fail(cmd):sent.append(cmd);raise RuntimeError('unlock timeout')
  c.send=fail
  with patch.dict(os.environ,PB_LIFT_CALIBRATED='1'):
   with self.assertRaises(RuntimeError):c.set_height_mm(100)
  self.assertEqual(c.z_mm,0);self.assertNotIn('Z 100.0',sent)
 def test_prepare_cancellation_stops_before_read(self):
  calls=[]
  class C:
   def capture(self):calls.append('read');return Image.new('RGB',(10,10))
  def cancel():raise RuntimeError('cancelled')
  with self.assertRaises(RuntimeError):framing.prepare(C(),0,check=cancel)
  self.assertEqual(calls,[])
 def test_requested_usb_never_silent_mock(self):
  with patch('printer.os.path.exists',return_value=False):
   with self.assertRaises(RuntimeError):printer.ThermalPrinterManager('usb')

if __name__=='__main__':unittest.main()
