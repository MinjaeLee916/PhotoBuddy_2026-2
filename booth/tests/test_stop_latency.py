"""Host STOP must reach the board while another command waits for its ACK.

FakeFirmwareSerial reproduces the R21.4 firmware's serial timing: LOCK/UNLOCK/
REFERENCE/Z reply only after a settle time, and a STOP received meanwhile
answers ERR_ABORTED then OK_STOP. This is a timing model, not hardware proof.
"""
import os
from pathlib import Path
import sys
import threading
import time
import unittest
from unittest.mock import patch

os.environ.update(PB_CAMERA='mock', PB_PRINTER='mock', PB_ESP32_PORT='mock', PB_FRAMING_MODE='mock')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import framing

SETTLE_S = 1.0
TIMED = ('REFERENCE', 'UNLOCK', 'LOCK', 'Z')


class FakeFirmwareSerial:
    def __init__(self, settle=SETTLE_S, reject_reference=False):
        self.settle = settle
        self.reject_reference = reject_reference
        self.cv = threading.Condition()
        self.out = []
        self.pending = None  # (deadline, reply)
        self.writes = []     # (monotonic time, line)
        self.closed = False

    def reset_input_buffer(self):
        with self.cv:
            self.out.clear()

    def write(self, data):
        for line in data.decode('ascii').splitlines():
            self._handle(line)
        return len(data)

    def flush(self):
        pass

    def _handle(self, line):
        with self.cv:
            self.writes.append((time.monotonic(), line))
            word = line.split()[0]
            if line == 'STOP':
                if self.pending:
                    self.pending = None
                    self.out.append('ERR_ABORTED')
                self.out.append('OK_STOP')
            elif self.pending:
                self.out.append('ERR_BUSY')
            elif word == 'REFERENCE' and self.reject_reference:
                self.out.append('ERR_REFERENCE_MISMATCH')
            elif word in TIMED:
                self.pending = (time.monotonic() + self.settle, 'OK_' + word)
            elif word == 'STATUS':
                self.out.append('STATUS PAN=0.0 TILT=0.0 Z_EST=0.0 EN=0 REF=0 STOP=1 OP=0 LOCK=0')
            else:
                self.out.append('OK_' + word)
            self.cv.notify_all()

    def readline(self, timeout=2.5):
        deadline = time.monotonic() + timeout
        with self.cv:
            while True:
                now = time.monotonic()
                if self.pending and now >= self.pending[0]:
                    self.out.append(self.pending[1])
                    self.pending = None
                if self.out:
                    return (self.out.pop(0) + '\n').encode('ascii')
                if now >= deadline:
                    return b''
                wake = min(deadline, self.pending[0]) if self.pending else deadline
                self.cv.wait(max(0.0, wake - now))

    def close(self):
        self.closed = True

    def first_write(self, prefix):
        for t, line in self.writes:
            if line.startswith(prefix):
                return t
        return None


class StopLatencyTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, PB_HW_ENABLED='1', PB_VERIFIED_AXES='pan,tilt,lift,lock,drive',
                         PB_LIFT_CALIBRATED='1')
        env.start()
        self.addCleanup(env.stop)

    def controller(self, **kw):
        c = framing.ESP32Controller('mock')
        c.mock = False
        c.connected = True
        c._ser = FakeFirmwareSerial(**kw)
        return c

    def run_bg(self, fn):
        box = {}
        def target():
            try:
                box['result'] = fn()
            except Exception as exc:  # captured for the assertion below
                box['error'] = exc
        t = threading.Thread(target=target, daemon=True)
        t.start()
        return t, box

    def wait_for_write(self, ser, prefix):
        end = time.monotonic() + 1
        while ser.first_write(prefix) is None:
            self.assertLess(time.monotonic(), end, 'command never written: ' + prefix)
            time.sleep(0.005)

    def test_stop_reaches_board_during_reference_settle(self):
        c = self.controller()
        ser = c._ser
        c.z_mm = 75.0
        t, box = self.run_bg(lambda: c.reference(100))
        self.wait_for_write(ser, 'REFERENCE')
        t0 = time.monotonic()
        resp = c.stop()
        self.assertLess(time.monotonic() - t0, 0.2, 'stop() waited for the REFERENCE ACK')
        self.assertLess(ser.first_write('STOP') - ser.first_write('REFERENCE'), 0.3)
        self.assertEqual(resp['resp'], 'STOP_SENT')
        t.join(2)
        self.assertFalse(t.is_alive())
        self.assertIsInstance(box.get('error'), RuntimeError)
        self.assertLess(time.monotonic() - t0, 0.5, 'reference kept waiting for full settle')
        self.assertTrue(c._stop_latched)
        self.assertEqual(c.z_mm, 75.0)
        # Stream stays in sync: no stale OK_STOP / ERR_ABORTED is read by the next command.
        self.assertTrue(c.connected)
        self.assertFalse(ser.closed)
        self.assertTrue(c.send('STATUS').startswith('STATUS '))

    def test_stop_during_unlock_prevents_lift_move(self):
        c = self.controller()
        ser = c._ser
        t, box = self.run_bg(lambda: c.set_height_mm(100))
        self.wait_for_write(ser, 'UNLOCK')
        t0 = time.monotonic()
        c.stop()
        self.assertLess(time.monotonic() - t0, 0.2)
        t.join(2)
        self.assertIsInstance(box.get('error'), RuntimeError)
        self.assertIsNone(ser.first_write('Z '))
        self.assertIsNone(ser.first_write('LOCK'))
        self.assertTrue(c.connected)

    def test_stop_written_after_reply_is_consumed_by_sender(self):
        c = self.controller()
        ser = c._ser
        real = c._readline
        fired = []
        def readline_then_stop(s):
            line = real(s)
            if not fired:
                fired.append(1)
                c.stop()  # lands after the reply was read, before the exchange closes
            return line
        with patch.object(c, '_readline', side_effect=readline_then_stop):
            self.assertEqual(c.send('PAN 1.0'), 'OK_PAN')
        self.assertEqual([l for _, l in ser.writes], ['PAN 1.0', 'STOP'])
        self.assertTrue(c.connected)
        self.assertTrue(c.send('STATUS').startswith('STATUS '))

    def test_idle_stop_is_a_normal_acknowledged_exchange(self):
        c = self.controller()
        self.assertEqual(c.stop(), {'resp': 'OK_STOP'})
        self.assertTrue(c.connected)

    def test_reference_mismatch_is_reported_without_moving_or_disconnecting(self):
        c = self.controller(reject_reference=True)
        c.z_mm = 50.0
        c._stop_latched = True
        with self.assertRaisesRegex(RuntimeError, '보드 리셋'):
            c.reference(100)
        self.assertEqual(c.z_mm, 50.0)
        self.assertTrue(c._stop_latched)
        self.assertTrue(c.connected)
        self.assertTrue(c.send('STATUS').startswith('STATUS '))


if __name__ == '__main__':
    unittest.main()
