"""Drive page routes over FakeHW. Skipped when fastapi/httpx are not installed."""
import importlib.util
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
AVAILABLE = all(importlib.util.find_spec(m) for m in ("fastapi", "httpx"))


@unittest.skipUnless(AVAILABLE, "fastapi/httpx not installed")
class DrivePageTests(unittest.TestCase):
    def setUp(self):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient
        from hw_link import drive_page
        import hw_link
        self.link = hw_link.fake_link(speed=10)
        app = FastAPI()
        app.include_router(drive_page.make_router(lambda: self.link))
        self.drive_page = drive_page
        # TestClient's peer is "testclient"; the real check is exercised in test_lan_client_refused.
        self.local = TestClient(app, client=("127.0.0.1", 50000))
        self.lan = TestClient(app, client=("192.168.4.20", 50000))
        env = patch.dict(os.environ, {"PB_HW": "fake"}); env.start(); self.addCleanup(env.stop)
        os.environ.pop("PB_HW_TOKEN", None)

    def test_page_and_status(self):
        self.assertIn("운전", self.local.get("/drive").text)
        st = self.local.get("/hw/status").json()
        self.assertEqual((st["mode"], st["owner"], st["lock"]), ("fake", "manual", "engaged"))
        self.assertEqual(st["limits"]["drive_pwm_max"], 80)

    def test_drive_and_refusals(self):
        self.assertEqual(self.local.post("/hw/drive", json={"left": 40, "right": 40}).status_code, 200)
        self.assertEqual(self.local.post("/hw/drive", json={"left": 99, "right": 0}).status_code, 409)
        self.assertEqual(self.local.post("/hw/drive", json={"left": "40", "right": 0}).status_code, 422)
        self.link.claim("auto")
        r = self.local.post("/hw/drive", json={"left": 40, "right": 40})
        self.assertEqual((r.status_code, r.json()["code"]), (409, "not_owner"))

    def test_stop_needs_no_body_and_reference_recovers(self):
        self.assertEqual(self.local.post("/hw/stop").status_code, 200)
        r = self.local.post("/hw/drive", json={"left": 40, "right": 40})
        self.assertEqual((r.status_code, r.json()["code"]), (409, "stopped"))
        self.assertEqual(self.local.post("/hw/reference", json={"mm": 100}).status_code, 200)
        self.assertEqual(self.local.post("/hw/drive", json={"left": 40, "right": 40}).status_code, 200)

    def test_operator_can_take_back_a_stuck_auto_session(self):
        self.link.claim("auto")
        self.assertEqual(self.local.post("/hw/claim", json={"owner": "manual"}).json(), {"owner": "manual"})
        self.assertEqual(self.local.post("/hw/drive", json={"left": 30, "right": 30}).status_code, 200)
        self.assertEqual(self.local.post("/hw/claim", json={"owner": "root"}).status_code, 422)
        self.assertEqual(self.lan.post("/hw/claim", json={"owner": "manual"}).status_code, 403)

    def test_lock_and_reconnect_routes(self):
        for path in ("/hw/lock", "/hw/reconnect"):
            self.assertEqual(self.lan.post(path).status_code, 403, path)
        self.assertEqual(self.local.post("/hw/lock").status_code, 200)
        r = self.local.post("/hw/reconnect")
        self.assertEqual((r.status_code, r.json()["connected"]), (200, True))
        self.assertEqual(self.local.post("/hw/drive", json={"left": 30, "right": 30}).json()["code"], "stopped")
        self.assertEqual(self.local.post("/hw/reference", json={"mm": 100}).status_code, 200)

    def test_error_body_carries_operator_action(self):
        self.local.post("/hw/stop")
        body = self.local.post("/hw/drive", json={"left": 30, "right": 30}).json()
        self.assertEqual(body["code"], "stopped"); self.assertIn("기준점", body["operator_action"])

    def test_example_app_for_A(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
        import fastapi_app
        from fastapi.testclient import TestClient
        import hw_link.core as core
        core._reset_for_tests(); self.addCleanup(core._reset_for_tests)
        with patch.dict(os.environ, {"PB_FAKE_SPEED": "10"}):
            c = TestClient(fastapi_app.app, client=("127.0.0.1", 50000))
            r = c.post("/session/start", json={"shot": "upper"})
            self.assertEqual((r.status_code, r.json()["status"]["owner"]), (200, "auto"))
            self.assertEqual(c.post("/hw/drive", json={"left": 30, "right": 30}).json()["code"], "not_owner")
            self.assertEqual(c.post("/session/end").json(), {"owner": "manual"})
            c.post("/hw/stop")
            r = c.post("/session/start", json={"shot": "full"})
            self.assertEqual((r.status_code, r.json()["code"]), (409, "stopped"))
            self.assertEqual(core.get_link().owner, "manual", "failed start hands the robot back")
            self.assertEqual(c.post("/session/start", json={"shot": "selfie"}).status_code, 422)

    def test_lan_client_refused(self):
        for method, path in (("get", "/hw/status"), ("post", "/hw/stop"), ("post", "/hw/drive")):
            with self.subTest(path=path):
                self.assertEqual(getattr(self.lan, method)(path, **({"json": {"left": 1, "right": 1}} if path == "/hw/drive" else {})).status_code, 403)

    def test_token_and_real_mode_rules(self):
        with patch.dict(os.environ, {"PB_HW_TOKEN": "t0k"}):
            self.assertEqual(self.local.get("/hw/status").status_code, 403)
            self.assertEqual(self.local.get("/hw/status", headers={"X-Hardware-Token": "t0k"}).status_code, 200)
        with patch.dict(os.environ, {"PB_HW": "real"}):
            self.assertEqual(self.local.get("/hw/status").status_code, 403, "real hardware without a token")

    def test_routes_are_sync(self):
        import inspect
        for route in self.drive_page.make_router(lambda: self.link).routes:
            with self.subTest(route=route.path):
                self.assertFalse(inspect.iscoroutinefunction(route.endpoint), "blocking hw calls must not run on the event loop")


if __name__ == "__main__":
    unittest.main()
