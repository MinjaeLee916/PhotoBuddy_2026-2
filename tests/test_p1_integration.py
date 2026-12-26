"""P1 failure recovery through the real controller, storage and HTTP boundary."""
import copy
import json
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from PIL import Image
from photobuddy.camera import Frame
from photobuddy.core import Observation
from photobuddy.server import App, make_server
from test_p1 import CFG, capturing


class OneIteration:
    def __init__(self): self.calls = 0
    def wait(self, _):
        self.calls += 1
        return self.calls > 1
    def is_set(self): return False


class DispatchFailureTests(unittest.TestCase):
    def dispatch_failure(self, image, thread_patch=None):
        with tempfile.TemporaryDirectory() as tmp:
            app = App(output=tmp)
            capturing(app.session, time.monotonic()-4.6)
            app.frame = Frame(Observation(time.monotonic(), app.session.shot_request[1]), image, image)
            app.stop_event = OneIteration()
            if thread_patch:
                with patch('photobuddy.server.threading.Thread', thread_patch): app.control_loop()
            else: app.control_loop()
            self.assertEqual(app.session.state, 'ERROR')
            self.assertFalse(app.capture_busy)
            app.command({'action':'reset'})
            app.command({'action':'start'})
            self.assertEqual(app.session.state, 'ALIGNING')
            app.stop_event=threading.Event()
            app.close()

    def test_frame_copy_failure_recovers(self):
        class BadCopy:
            def copy(self): raise MemoryError('copy failed')
        self.dispatch_failure(BadCopy())

    def test_storage_thread_start_failure_recovers(self):
        class BadThread:
            def __init__(self, **kwargs): pass
            def start(self): raise RuntimeError('cannot start worker')
        self.dispatch_failure(Image.new('RGB',(8,8)), BadThread)


class LiveCaptureTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        cfg = copy.deepcopy(CFG)
        cfg.update(stable_seconds=.02, countdown_seconds=.02, capture_timeout_seconds=.25)
        self.app = App(output=self.tmp.name,config=cfg)
        self.app.settings.update(x=.5,y=.5)
        self.server = make_server(self.app,0)
        self.http = threading.Thread(target=self.server.serve_forever)
        self.http.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'
        self.app.start()

    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.http.join(3)
        self.app.close(); self.tmp.cleanup()

    def post(self, action):
        req=Request(self.url+'/api/command',data=json.dumps({'action':action}).encode(),
                    headers={'Content-Type':'application/json','X-PhotoBuddy-Token':self.app.token})
        with urlopen(req,timeout=3) as r: return json.load(r)

    def wait_for(self, predicate, timeout=4):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            with urlopen(self.url+'/api/state',timeout=2) as r: state=json.load(r)
            if predicate(state): return state
            time.sleep(.01)
        self.fail('condition not reached: '+repr(state))

    def blocked_capture(self, operation):
        entered=threading.Event(); release=threading.Event()
        original=Image.Image.save
        def delayed(image, target, *args, **kwargs):
            if isinstance(target,Path) and target.suffix=='.tmp':
                entered.set()
                if not release.wait(5): raise TimeoutError('test did not release writer')
            return original(image,target,*args,**kwargs)
        with patch.object(Image.Image,'save',delayed):
            try:
                self.post('start')
                self.assertTrue(entered.wait(3))
                operation()
            finally:
                release.set()
                if self.app.capture_thread: self.app.capture_thread.join(3)
            self.assertFalse(self.app.capture_thread.is_alive())
        self.assertFalse(self.app.capture_busy)
        self.assertIsNone(self.app.session.photo)
        self.assertEqual(list(Path(self.tmp.name).iterdir()),[])

    def test_live_timeout_then_retry(self):
        def expire():
            state=self.wait_for(lambda s:s['state']=='ERROR')
            self.assertIn('제한시간',state['hint'])
            self.assertFalse(any(e['kind']=='shutter' for e in state['events']))
            self.post('reset')
            with self.assertRaises(HTTPError) as error: self.post('start')
            self.assertEqual(error.exception.code,400); error.exception.close()
        self.blocked_capture(expire)
        self.post('start')
        state=self.wait_for(lambda s:s['state']=='PREVIEW')
        with urlopen(self.url+state['photo'],timeout=2) as response:
            self.assertTrue(response.read().startswith(b'\xff\xd8'))

    def test_stop_during_write_remains_latched(self):
        self.blocked_capture(lambda:self.post('stop'))
        self.assertEqual(self.app.session.state,'STOPPED')
        with self.assertRaises(HTTPError) as error: self.post('start')
        self.assertEqual(error.exception.code,400); error.exception.close()

    def test_shutdown_waits_for_active_storage(self):
        closer=None
        def shutdown():
            nonlocal closer
            closer=threading.Thread(target=self.app.close)
            closer.start()
            self.assertTrue(self.app.stop_event.wait(2))
            self.assertTrue(closer.is_alive())
        try:
            self.blocked_capture(shutdown)
        finally:
            if closer: closer.join(3)
        self.assertFalse(closer.is_alive())
        self.assertEqual(self.app.session.state,'STOPPED')

    def test_symlink_loop_returns_404(self):
        name='d'*32+'.jpg'; path=Path(self.tmp.name)/name
        try: path.symlink_to(path)
        except OSError as exc: self.skipTest(str(exc))
        with self.assertRaises(HTTPError) as error: urlopen(self.url+'/photos/'+name,timeout=2)
        self.assertEqual(error.exception.code,404); error.exception.close()

    def test_photo_read_failure_returns_404(self):
        name='e'*32+'.jpg'; path=Path(self.tmp.name)/name; path.write_bytes(b'image')
        with patch.object(Path,'read_bytes',side_effect=PermissionError('denied')):
            with self.assertRaises(HTTPError) as error: urlopen(self.url+'/photos/'+name,timeout=2)
            self.assertEqual(error.exception.code,404); error.exception.close()
