"""2026-12-08: THOUSTA S1 인화기 — 모델 선택, 블루투스(rfcomm)·파일 백엔드, 인쇄 폭."""
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

os.environ.update(PB_CAMERA='mock', PB_PRINTER='mock', PB_ESP32_PORT='mock', PB_FRAMING_MODE='mock')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import printer


def _wait(mgr, job_id, timeout=5.0):
    end = time.time() + timeout
    while time.time() < end:
        j = mgr.get_job(job_id)
        if j and j['status'] in ('done', 'error'):
            return j
        time.sleep(0.02)
    raise AssertionError('print job did not finish')


class PrinterS1Tests(unittest.TestCase):
    def test_default_model_is_s1(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop('PB_PRINTER_MODEL', None)
            mgr = printer.ThermalPrinterManager('mock')
        self.assertEqual(mgr.model, 's1')
        self.assertIn('S1', printer.PRINTER_MODELS['s1']['name'])
        self.assertIn('5V', printer.PRINTER_MODELS['s1']['power'])

    def test_unknown_model_raises(self):
        with self.assertRaises(ValueError):
            printer.ThermalPrinterManager('mock', model='x9')

    def test_auto_prefers_usb_then_bluetooth_rfcomm(self):
        with patch('printer.os.path.exists', side_effect=lambda p: p in ('/dev/usb/lp0', '/dev/rfcomm0')):
            self.assertEqual(printer.ThermalPrinterManager('auto').active_backend, 'usb')
        with patch('printer.os.path.exists', side_effect=lambda p: p == '/dev/rfcomm0'):
            self.assertEqual(printer.ThermalPrinterManager('auto').active_backend, 'bt')
            self.assertEqual(printer.ThermalPrinterManager('bt').active_backend, 'bt')

    def test_auto_without_device_raises_and_never_picks_file_or_ttl(self):
        with patch('printer.os.path.exists', side_effect=lambda p: p == '/dev/serial0'):
            with self.assertRaises(RuntimeError):
                printer.ThermalPrinterManager('auto')
        with patch('printer.os.path.exists', return_value=False):
            with self.assertRaises(RuntimeError):
                printer.ThermalPrinterManager('bt')

    def test_file_backend_saves_one_bit_image_for_phone_app(self):
        with tempfile.TemporaryDirectory() as d:
            with patch.dict(os.environ, {'PB_PRINTER_SPOOL': d}):
                mgr = printer.ThermalPrinterManager('file')
            self.assertEqual(mgr.active_backend, 'file')
            job = mgr.submit(Image.new('RGB', (600, 900), (255, 255, 255)))
            done = _wait(mgr, job['job_id'])
            self.assertEqual(done['status'], 'done')
            self.assertIn('앱', done['message'])
            saved = Path(done['spool_file'])
            self.assertTrue(saved.is_file())
            with Image.open(saved) as im:
                self.assertEqual(im.mode, '1')
                self.assertEqual(im.width, 384)

    def test_width_override(self):
        with tempfile.TemporaryDirectory() as d:
            with patch.dict(os.environ, {'PB_PRINTER_SPOOL': d, 'PB_PRINTER_WIDTH_PX': '360'}):
                mgr = printer.ThermalPrinterManager('file')
            job = mgr.submit(Image.new('RGB', (600, 900), (200, 200, 200)))
            with Image.open(_wait(mgr, job['job_id'])['spool_file']) as im:
                self.assertEqual(im.width, 360)

    def test_bt_backend_sends_smaller_chunks(self):
        sent = []

        class FakeSerial:
            def __init__(self, *a, **k): pass
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def write(self, b): sent.append(b)
            def flush(self): pass

        with patch('printer.os.path.exists', side_effect=lambda p: p == '/dev/rfcomm0'):
            mgr = printer.ThermalPrinterManager('bt')
        import serial
        with patch.object(serial, 'Serial', FakeSerial), patch.dict(printer.CHUNK_GAP_S, {'bt': 0}):
            job = mgr.submit(Image.new('RGB', (384, 100), (0, 0, 0)))
            done = _wait(mgr, job['job_id'])
        self.assertEqual(done['status'], 'done', done)
        rasters = [c for c in sent if c.startswith(printer.GS + b'v0')]
        self.assertTrue(rasters)
        self.assertTrue(all(c[6] <= 24 for c in rasters))  # rows per chunk (low byte of height)


if __name__ == '__main__':
    unittest.main()
