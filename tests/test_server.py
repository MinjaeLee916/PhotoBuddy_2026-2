import io
import json
import tempfile
import threading
import time
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from PIL import Image
from photobuddy.server import App, make_server

class ServerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.app=App(output=self.tmp.name)
        self.server=make_server(self.app,0)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.url=f'http://127.0.0.1:{self.server.server_port}'
        self.app.start()
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.app.close();self.tmp.cleanup()
    def get(self,path):
        with urlopen(self.url+path,timeout=3) as r: return r.read()
    def post(self,data,token=True,origin=None):
        headers={'Content-Type':'application/json'}
        if token: headers['X-PhotoBuddy-Token']=self.app.token
        if origin: headers['Origin']=origin
        request=Request(self.url+'/api/command',data=json.dumps(data).encode(),headers=headers)
        with urlopen(request,timeout=3) as r: return json.load(r)
    def wait_for(self,state,timeout=20):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            result=json.loads(self.get('/api/state'))
            if result['state']==state:return result
            time.sleep(.05)
        self.fail(f'timeout waiting for {state}: {result}')
    def test_complete_capture_and_print(self):
        self.post({'action':'start'})
        result=self.wait_for('PREVIEW')
        with Image.open(io.BytesIO(self.get(result['photo']))) as image:
            self.assertEqual(image.size,(800,600))
            self.assertEqual(image.format,'JPEG')
        printed=self.post({'action':'prepare_print'})
        self.assertEqual(printed['print_status'],'READY')
        with Image.open(io.BytesIO(self.get(printed['print_image']))) as image:
            self.assertEqual(image.width,384)
            self.assertEqual(image.mode,'1')
        self.post({'action':'retake'})
        result=self.wait_for('PREVIEW')
        self.assertNotEqual(result['photo'],printed['photo'])
    def test_frozen_input_then_stop_cannot_save(self):
        self.post({'action':'simulation','x':.5,'y':.5})
        self.post({'action':'start'})
        self.wait_for('COUNTDOWN')
        self.post({'action':'simulation','frozen':True})
        self.wait_for('ALIGNING',2)
        self.post({'action':'stop'})
        self.post({'action':'simulation','frozen':False})
        time.sleep(.1)
        self.assertEqual(self.app.session.state,'STOPPED')
        self.assertIsNone(self.app.session.photo)
    def test_api_security_and_validation(self):
        for data,kwargs,expected in [({'action':'start'},{'token':False},403),
                ({'action':'start'},{'origin':'https://untrusted.example'},403),
                ({'action':'jog','pan':99,'tilt':0},{},400),
                ([],{},400),({'action':['start']},{},400)]:
            with self.assertRaises(HTTPError) as caught:self.post(data,**kwargs)
            self.assertEqual(caught.exception.code,expected)
            caught.exception.close()
        with self.assertRaises(HTTPError) as caught:self.get('/photos/../../pyproject.toml')
        self.assertEqual(caught.exception.code,404)
        caught.exception.close()
        self.assertFalse(self.app.session.estop)

if __name__=='__main__': unittest.main()
