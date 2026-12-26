"""Regression tests for Gemini R22 SW patches (P0, P1, P2)."""
import copy
import importlib.util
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
import camera
import composition
import esp32_link
import framing
import printer


def _reference_encode_escpos_raster(bw_img, chunk_rows=48):
    """Original nested-loop bit packer kept here solely to verify byte-exact parity."""
    w, h = bw_img.size
    pad_w = ((w + 7) // 8) * 8
    if pad_w != w:
        canvas = Image.new("1", (pad_w, h), 1)
        canvas.paste(bw_img, (0, 0))
        bw_img = canvas
        w = pad_w
    bytes_per_row = w // 8
    pixels = bw_img.load()
    chunks = [b"\x1b@\x1ba\x01"]
    for y0 in range(0, h, chunk_rows):
        bh = min(chunk_rows, h - y0)
        header = b"\x1dv0\x00" + bytes([bytes_per_row & 0xFF, (bytes_per_row >> 8) & 0xFF, bh & 0xFF, (bh >> 8) & 0xFF])
        data = bytearray(bytes_per_row * bh)
        idx = 0
        for y in range(y0, y0 + bh):
            for bx in range(bytes_per_row):
                bval = 0
                x_base = bx * 8
                for bit in range(8):
                    if pixels[x_base + bit, y] == 0:
                        bval |= (1 << (7 - bit))
                data[idx] = bval
                idx += 1
        chunks.append(header + bytes(data))
    chunks.append(b"\n\n\n\n")
    return chunks


class _FakeSerial:
    def __init__(self, replies):
        self.replies = list(replies)
        self.writes = []
        self.closed = False

    def reset_input_buffer(self): pass
    def write(self, data):
        self.writes.append(data.decode("ascii").strip())
        return len(data)
    def flush(self): pass
    def readline(self):
        if not self.replies:
            return b""
        return (self.replies.pop(0) + "\n").encode("ascii")
    def close(self):
        self.closed = True


class Esp32PatchTests(unittest.TestCase):
    def _ctl(self, replies):
        c = esp32_link.ESP32Controller("mock")
        c.mock = False
        c.connected = True
        c._ser = _FakeSerial(replies)
        return c

    def test_deterministic_firmware_errors_keep_serial_open(self):
        for err in ("ERR_INTERLOCK", "ERR_STOPPED", "ERR_BUSY", "ERR_LOCK_REQUIRED", "ERR_ANGLE_ARGS"):
            with self.subTest(err=err):
                c = self._ctl([err, "STATUS PAN=0.0 TILT=0.0 Z_EST=0.0 EN=0 REF=0 STOP=0 OP=0 LOCK=0"])
                ser = c._ser
                with patch.dict(os.environ, PB_HW_ENABLED="1", PB_VERIFIED_AXES="pan,tilt,lift,lock,drive"):
                    with self.assertRaisesRegex(RuntimeError, err):
                        c.lock()
                    self.assertTrue(c.connected)
                    self.assertFalse(ser.closed)
                    self.assertTrue(c.send("STATUS").startswith("STATUS "))

    def test_single_axis_move_pan_tilt_respects_per_axis_approval(self):
        c = self._ctl(["OK_TILT"])
        with patch.dict(os.environ, PB_HW_ENABLED="1", PB_VERIFIED_AXES="tilt"):
            self.assertEqual(c.move_pan_tilt(0, 5), (0.0, 5.0))
        self.assertEqual(c._ser.writes, ["TILT 5.0"])

        c2 = self._ctl(["OK_PAN"])
        with patch.dict(os.environ, PB_HW_ENABLED="1", PB_VERIFIED_AXES="pan"):
            self.assertEqual(c2.move_pan_tilt(5, 0), (5.0, 0.0))
        self.assertEqual(c2._ser.writes, ["PAN 5.0"])

        # Both axes requested while tilt is unverified -> refuses BEFORE sending PAN.
        c3 = self._ctl(["OK_PAN", "OK_TILT"])
        with patch.dict(os.environ, PB_HW_ENABLED="1", PB_VERIFIED_AXES="pan"):
            with self.assertRaisesRegex(RuntimeError, "tilt"):
                c3.move_pan_tilt(5, 5)
        self.assertEqual(c3._ser.writes, [])
        self.assertEqual(c3.pan_deg, 0.0)

    def test_stop_between_pan_and_tilt_blocks_tilt(self):
        c = esp32_link.ESP32Controller("mock")
        sent = []
        def send(cmd):
            sent.append(cmd)
            if cmd.startswith("PAN "):
                c._stop_latched = True
            return "OK_" + cmd.split()[0]
        c.send = send
        with self.assertRaisesRegex(RuntimeError, "정지"):
            c.move_pan_tilt(5, 5)
        self.assertEqual(sent, ["PAN 5.0"])
        self.assertEqual(c.pan_deg, 5.0)
        self.assertEqual(c.tilt_deg, 0.0)

    def test_sync_from_board_restores_coordinates(self):
        c = self._ctl(["STATUS PAN=12.5 TILT=-5.0 Z_EST=150.0 EN=0 REF=1 STOP=1 OP=0 LOCK=1"])
        self.assertTrue(c._sync_from_board())
        self.assertEqual((c.pan_deg, c.tilt_deg, c.z_mm), (12.5, -5.0, 150.0))
        self.assertTrue(c._stop_latched)

    def test_reconnect_clears_stale_handle(self):
        c = esp32_link.ESP32Controller("mock")
        ser = _FakeSerial([])
        c._ser = ser
        c.connected = True
        res = c.reconnect()
        self.assertTrue(ser.closed)
        self.assertFalse(res["connected"])


class FramingAndCompositionPatchTests(unittest.TestCase):
    def test_bystander_too_many_never_moves_head(self):
        ctl = framing.get_esp32()
        ctl.pan_deg = ctl.tilt_deg = 0.0
        ctl._stop_latched = False
        class Cam:
            def capture(self): return Image.new("RGB", (64, 36))
        obs_two = composition.Observation(faces=[(0.7, 0.3, 0.1, 0.2), (0.82, 0.3, 0.1, 0.2)], brightness=128, sharpness=50)
        with patch.object(composition, "observe", return_value=obs_two),              patch.object(ctl, "move_pan_tilt", wraps=ctl.move_pan_tilt) as mv:
            r = framing.prepare(Cam(), 0, timeout_s=0.35, mode="portrait")
        self.assertFalse(r["framed"])
        self.assertEqual(r["reason"], "too_many")
        mv.assert_not_called()

    def test_pan_tilt_direction_env_inverts_step(self):
        ctl = framing.get_esp32()
        ctl.pan_deg = ctl.tilt_deg = 0.0
        ctl._stop_latched = False
        class Cam:
            def capture(self): return Image.new("RGB", (64, 36))
        seq = [
            composition.Observation(faces=[(0.7 - 0.056, 0.3, 0.1125, 0.2)], brightness=128, sharpness=50),
            composition.Observation(faces=[(0.5 - 0.056, 0.3, 0.1125, 0.2)], brightness=128, sharpness=50),
        ]
        with patch.dict(os.environ, PB_PAN_DIR="-1", PB_TILT_DIR="-1"),              patch.dict(composition.PROFILE["timing"], settle_s=0.05, frame_call_s=1.0),              patch.object(composition, "observe", side_effect=lambda i, m: seq.pop(0) if len(seq) > 1 else seq[0]),              patch.object(ctl, "move_pan_tilt", wraps=ctl.move_pan_tilt) as mv:
            r = framing.prepare(Cam(), 0, mode="portrait")
        self.assertTrue(r["framed"])
        self.assertGreater(mv.call_args_list[0].args[0], 0, "PB_PAN_DIR=-1 must invert pan sign")

    def test_validate_profile_rejects_bool_and_settle_deadlock(self):
        base = copy.deepcopy(composition.PROFILE)
        p1 = copy.deepcopy(base); p1["timing"]["settle_s"] = True
        p2 = copy.deepcopy(base); p2["timing"]["settle_s"] = 1.0; p2["timing"]["frame_call_s"] = 1.0
        p3 = copy.deepcopy(base); p3["timing"].pop("max_retakes_per_shot", None)
        p4 = copy.deepcopy(base); p4["quality"]["min_brightness"] = False
        for bad in (p1, p2, p3, p4):
            with self.assertRaises(ValueError):
                composition.validate_profile(bad)


class CameraAndPrinterPatchTests(unittest.TestCase):
    def test_get_camera_case_insensitive_and_invalid_raises_value_error(self):
        c = camera.get_camera(" MOCK ")
        try:
            self.assertEqual(c.name, "mock")
            time.sleep(0.15)
            jpg = c.preview_jpeg(320)
            self.assertTrue(jpg.startswith(b"\xff\xd8"))
        finally:
            c.close()
        with self.assertRaises(ValueError):
            camera.get_camera("unknown_cam")

    def test_printer_auto_never_silently_falls_back_to_ttl(self):
        def exists(path):
            return path == "/dev/serial0"
        with patch("printer.os.path.exists", side_effect=exists):
            with self.assertRaises(RuntimeError):
                printer.ThermalPrinterManager("auto")
            mgr = printer.ThermalPrinterManager("ttl")
            self.assertEqual(mgr.active_backend, "ttl")

    def test_fast_escpos_raster_matches_reference_byte_for_byte(self):
        # Test both aligned (384) and non-aligned (381) widths with varied patterns
        for w in (384, 381):
            img = Image.new("RGB", (w, 130), (240, 240, 240))
            d = ImageDraw.Draw(img)
            d.rectangle([10, 10, 120, 90], fill=(20, 20, 20))
            d.ellipse([150, 20, 310, 110], fill=(100, 100, 100))
            bw = printer.prepare_thermal_bitmap(img, width=w)
            fast = printer.encode_escpos_raster(bw, chunk_rows=48, heat_limit_esc7=False)
            ref = _reference_encode_escpos_raster(bw, chunk_rows=48)
            self.assertEqual(fast, ref)
            self.assertGreater(printer.black_density_ratio(bw), 0.05)


FLASK_AVAILABLE = all(importlib.util.find_spec(x) for x in ("flask", "qrcode"))


@unittest.skipUnless(FLASK_AVAILABLE, "Flask/qrcode unavailable")
class AppPatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import app
        cls.pb = app

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = self.pb.PHOTO_DIR
        self.pb.PHOTO_DIR = Path(self.tmp.name)
        self.pb._sessions.clear()
        self.c = self.pb.app.test_client()
        self.c.environ_base["REMOTE_ADDR"] = "127.0.0.1"
        self.headers = {"X-PhotoBuddy-Token": self.c.get("/api/status").json["csrf_token"]}
        self.settle = patch.dict(self.pb.composition.PROFILE["timing"], settle_s=0)
        self.settle.start()
        self.addCleanup(self.settle.stop)
        time.sleep(0.12)

    def tearDown(self):
        self.pb.PHOTO_DIR = self.old
        self.tmp.cleanup()

    def test_hw_stop_accepts_empty_body(self):
        with patch.dict(os.environ, PB_HW_ENABLED="1", PB_HW_TOKEN="tok"):
            h = {**self.headers, "X-Hardware-Token": "tok"}
            r = self.c.post("/api/hw/stop", data=b"", headers=h)
            self.assertEqual(r.status_code, 200)

    def test_lan_client_cannot_read_csrf_or_hw_status_or_post(self):
        lan_c = self.pb.app.test_client()
        lan_c.environ_base["REMOTE_ADDR"] = "192.168.4.25"
        st = lan_c.get("/api/status").json
        self.assertNotIn("csrf_token", st)
        self.assertEqual(lan_c.get("/api/hw/status").status_code, 403)
        self.assertEqual(lan_c.post("/api/session", json={"layout": "strip", "color": "white", "consent": True}, headers=self.headers).status_code, 403)

    def test_duplicate_print_blocked_until_reprint_flag(self):
        sid = self.c.post("/api/session", json={"layout": "strip", "color": "white", "consent": True}, headers=self.headers).json["sid"]
        for _ in range(4):
            self.c.post(f"/api/session/{sid}/frame", json={}, headers=self.headers)
            self.c.post(f"/api/session/{sid}/shot", json={}, headers=self.headers)
        self.c.post(f"/api/session/{sid}/finish", json={}, headers=self.headers)
        r1 = self.c.post(f"/api/session/{sid}/print", json={}, headers=self.headers)
        self.assertEqual(r1.status_code, 200)
        # Immediate double-tap blocked (queued/printing)
        self.assertEqual(self.c.post(f"/api/session/{sid}/print", json={}, headers=self.headers).status_code, 409)
        for _ in range(30):
            if self.c.get("/api/print/" + r1.json["job_id"]).json["status"] == "done":
                break
            time.sleep(0.05)
        # Completed session duplicate blocked without reprint=true, allowed with reprint=true
        self.assertEqual(self.c.post(f"/api/session/{sid}/print", json={}, headers=self.headers).status_code, 409)
        self.assertEqual(self.c.post(f"/api/session/{sid}/print", json={"reprint": True}, headers=self.headers).status_code, 200)


if __name__ == "__main__":
    unittest.main()
