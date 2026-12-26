import json
import tempfile
import threading
import time
import unittest
from pathlib import Path
from urllib.request import urlopen
from urllib.error import HTTPError
from PIL import Image
from photobuddy.core import Session, Observation, CommandError
from photobuddy.server import App, make_server

CFG=json.loads((Path(__file__).parents[1]/'photobuddy/config/r06.json').read_text())
def capturing(s, origin=0):
    s.command({'action':'start'},origin)
    for i in range(47):
        t=origin+i/10
        s.tick(t,Observation(t,i,True,1,.5,.5,.65,True))
    return s.session_id

class P1Tests(unittest.TestCase):
    def test_timeout_invalidates_and_recovers(self):
        s=Session(CFG); token=capturing(s)
        s.tick(120,None)
        self.assertEqual(s.state,'ERROR')
        self.assertGreater(s.session_id,token)
        self.assertIsNone(s.shot_request)
        self.assertFalse(s.complete_capture(token,'/photos/late.jpg'))
        s.command({'action':'reset'},121)
        s.command({'action':'start'},122)
        self.assertEqual(s.state,'ALIGNING')

    def test_deadline_boundary_and_timely_completion(self):
        for offset,accepted in [(-.001,True),(0,False)]:
            s=Session(CFG); token=capturing(s)
            self.assertEqual(s.complete_capture(token,'/photos/ok.jpg',now=s.capture_deadline+offset),accepted)
            self.assertEqual(s.state,'PREVIEW' if accepted else 'ERROR')

    def test_cancelled_result_cannot_change_new_session(self):
        s=Session(CFG); token=capturing(s)
        s.command({'action':'cancel'},5)
        s.command({'action':'start'},6)
        self.assertFalse(s.complete_capture(token,'/photos/old.jpg',now=120))
        self.assertEqual(s.state,'ALIGNING')
        self.assertIsNone(s.photo)

    def test_completion_checks_deadline_without_tick(self):
        s=Session(CFG); token=capturing(s)
        self.assertFalse(s.complete_capture(token,'/photos/late.jpg',now=120))
        self.assertEqual(s.state,'ERROR')

    def test_late_worker_cleanup_and_busy_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            app=App(output=tmp); token=capturing(app.session, time.monotonic()-4.6)
            entered=threading.Event(); release=threading.Event()
            class SlowImage:
                def save(self,path,*a,**kw):
                    entered.set(); release.wait(5)
                    Image.new('RGB',(8,8)).save(path,'JPEG')
            app.capture_busy=True
            worker=threading.Thread(target=app.save_capture,args=(token,SlowImage()))
            worker.start()
            try:
                self.assertTrue(entered.wait(2))
                with app.lock: app.session.tick(app.session.capture_deadline,None)
                app.command({'action':'reset'})
                with self.assertRaises(CommandError): app.command({'action':'start'})
            finally:
                release.set(); worker.join(3)
            self.assertFalse(worker.is_alive())
            self.assertFalse(app.capture_busy)
            self.assertIsNone(app.session.photo)
            self.assertEqual(list(Path(tmp).iterdir()),[])
            app.command({'action':'start'})
            self.assertEqual(app.session.state,'ALIGNING')
            app.close()

    def test_storage_failure_removes_partial_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            app=App(output=tmp);token=capturing(app.session, time.monotonic()-4.6)
            class FailedImage:
                def save(self,path,*args,**kwargs):
                    Path(path).write_bytes(b'partial')
                    raise OSError('disk failed')
            app.capture_busy=True
            app.save_capture(token,FailedImage())
            self.assertEqual(app.session.state,'ERROR')
            self.assertIn('disk failed',app.session.hint)
            self.assertFalse(app.capture_busy)
            self.assertEqual(list(Path(tmp).iterdir()),[])
            app.close()

    def test_shutdown_invalidates_pending_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            app=App(output=tmp);token=capturing(app.session, time.monotonic()-4.6)
            app.close()
            app.save_capture(token,Image.new('RGB',(8,8)))
            self.assertEqual(app.session.state,'STOPPED')
            self.assertIsNone(app.session.photo)
            self.assertEqual(list(Path(tmp).iterdir()),[])

    def test_photo_routes_reject_cross_platform_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            app=App(output=tmp); server=make_server(app,0)
            worker=threading.Thread(target=server.serve_forever);worker.start()
            try:
                # On POSIX this is a literal filename; it must still be rejected.
                bad=['..\\outside.jpg','outside.jpg','C:outside.jpg','%2e%2e%5coutside.jpg']
                for name in bad:
                    try:
                        candidate=Path(tmp)/name
                        if candidate.resolve().parent==Path(tmp): candidate.write_bytes(b'private')
                    except OSError: pass
                    with self.subTest(name=name):
                        with self.assertRaises(HTTPError) as error:
                            urlopen(f'http://127.0.0.1:{server.server_port}/photos/'+name,timeout=2)
                        self.assertEqual(error.exception.code,404);error.exception.close()
                for name in ['a'*32+'.jpg','b'*32+'-print.png']:
                    (Path(tmp)/name).write_bytes(b'valid')
                    with urlopen(f'http://127.0.0.1:{server.server_port}/photos/'+name,timeout=2) as r:
                        self.assertEqual(r.read(),b'valid')
            finally:
                server.shutdown();server.server_close();worker.join();app.close()

    def test_photo_symlink_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)/'photos';app=App(output=output)
            outside=Path(tmp)/'outside.jpg';outside.write_bytes(b'private')
            name='c'*32+'.jpg'
            try: (output/name).symlink_to(outside)
            except OSError as exc: self.skipTest(str(exc))
            server=make_server(app,0);worker=threading.Thread(target=server.serve_forever);worker.start()
            try:
                with self.assertRaises(HTTPError) as error:
                    urlopen(f'http://127.0.0.1:{server.server_port}/photos/'+name,timeout=2)
                self.assertEqual(error.exception.code,404);error.exception.close()
            finally:
                server.shutdown();server.server_close();worker.join();app.close()
