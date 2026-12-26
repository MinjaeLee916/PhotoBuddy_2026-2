from __future__ import annotations
import argparse
import io
import json
import logging
import re
import secrets
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from PIL import Image, ImageDraw, ImageOps
from .camera import SimCamera, RealCamera
from .core import Session, Observation, CommandError, number

ROOT=Path(__file__).resolve().parent
LOG=logging.getLogger('photobuddy')

class App:
    def __init__(self, source='sim', model=None, device=0, output='runtime', config=None):
        self.config=config or json.loads((ROOT/'config/r06.json').read_text())
        self.source=source
        self.session=Session(self.config,simulation=source=='sim')
        self.camera=SimCamera() if source=='sim' else RealCamera(source,model,device)
        self.output=Path(output).resolve()
        self.output.mkdir(parents=True,exist_ok=True)
        self.lock=threading.RLock()
        self.stop_event=threading.Event()
        self.settings=dict(x=.68,y=.58,height=.65,people=1,frozen=False)
        self.frame=None
        self.preview=None
        self.camera_error=None
        self.token=secrets.token_urlsafe(32)
        self.threads=[]
        self.capture_busy=False
        self.capture_thread=None
        self.revision=0

    def start(self):
        for target in (self.camera_loop,self.control_loop):
            thread=threading.Thread(target=target,daemon=True)
            self.threads.append(thread)
            thread.start()

    def close(self):
        with self.lock:
            self.stop_event.set()
            self.session.interrupt("서버 종료", "STOPPED")
        for thread in self.threads: thread.join(timeout=2)
        if self.capture_thread:
            self.capture_thread.join(timeout=2)
            if self.capture_thread.is_alive(): LOG.warning("Storage worker still blocked; restart process before reuse")
        # A blocked hardware read must not race a close. Process exit cleans it up.
        if all(not t.is_alive() for t in self.threads): self.camera.close()

    def camera_loop(self):
        frame_id=0
        while not self.stop_event.is_set():
            started=time.monotonic()
            with self.lock:
                state=self.session.snapshot()
                settings=self.settings.copy()
            if not settings['frozen']:
                try:
                    frame_id+=1
                    frame=self.camera.read(frame_id,state,settings)
                    buffer=io.BytesIO()
                    frame.preview.save(buffer,'JPEG',quality=85)
                    with self.lock:
                        self.frame=frame
                        self.preview=buffer.getvalue()
                        self.camera_error=None
                except Exception as exc:
                    LOG.exception('camera read failed')
                    with self.lock:
                        self.camera_error=str(exc)
                        self.frame=None
                    self.stop_event.wait(.5)
            self.stop_event.wait(max(0,.1-(time.monotonic()-started)))

    def control_loop(self):
        while not self.stop_event.wait(.02):
            request=None
            with self.lock:
                frame=self.frame
                self.session.tick(time.monotonic(),frame.observation if frame else None)
                if self.session.shot_request and not self.capture_busy:
                    token,frame_id=self.session.shot_request
                    if frame is None or frame.observation.frame_id!=frame_id:
                        self.session.complete_capture(token,None,'프레임이 변경되었습니다')
                    else:
                        try:
                            request=(token,frame.image.copy())
                            self.capture_busy=True
                        except Exception as exc:
                            LOG.exception('capture frame copy failed')
                            self.session.complete_capture(token,None,str(exc),now=time.monotonic())
            if request:
                # Separate storage worker: stop/timeout requests stay responsive.
                with self.lock:
                    if self.stop_event.is_set():
                        self.capture_busy=False
                        continue
                    try:
                        self.capture_thread=threading.Thread(target=self.save_capture,args=request,daemon=True)
                        self.capture_thread.start()
                    except Exception as exc:
                        LOG.exception('capture worker start failed')
                        self.capture_thread=None
                        self.capture_busy=False
                        self.session.complete_capture(request[0],None,str(exc),now=time.monotonic())

    def save_capture(self, token, image):
        path=self.output/(uuid.uuid4().hex+'.jpg')
        temporary=path.with_suffix(".tmp")
        try:
            image.save(temporary,'JPEG',quality=95)
            temporary.replace(path)
            with self.lock:
                accepted=not self.stop_event.is_set() and self.session.complete_capture(
                    token,'/photos/'+path.name,now=time.monotonic())
            if not accepted: path.unlink(missing_ok=True)
        except Exception as exc:
            with self.lock: self.session.complete_capture(token,None,str(exc),now=time.monotonic())
            path.unlink(missing_ok=True)
        finally:
            try: temporary.unlink(missing_ok=True)
            except OSError: LOG.exception("Could not remove incomplete capture")
            with self.lock: self.capture_busy=False

    def snapshot(self):
        with self.lock:
            self.revision+=1
            data=self.session.snapshot()
            data.update(revision=self.revision,source=self.source,settings=self.settings.copy(),camera_error=self.camera_error,
                        config=self.config,csrf_token=self.token,printer_connected=False)
            return data

    def command(self, data):
        if not isinstance(data,dict): raise CommandError('JSON 객체가 필요합니다')
        action=data.get('action')
        if action=='prepare_print': return self.prepare_print()
        with self.lock:
            if action in ('start','retake') and (self.capture_busy or self.stop_event.is_set()):
                raise CommandError('이전 저장 작업이 끝나지 않았거나 서버가 종료 중입니다. 저장 장치를 확인하세요')
            if action=='simulation':
                if self.source!='sim': raise CommandError('모의 모드 전용입니다')
                settings=self.settings.copy()
                for key in ('x','y','height'):
                    if key in data: settings[key]=number(data[key],.05,.95)
                if 'people' in data:
                    if isinstance(data['people'],bool) or data['people'] not in (0,1,2): raise CommandError('인원은 0, 1, 2입니다')
                    settings['people']=data['people']
                for key in ('frozen','connected'):
                    if key in data and not isinstance(data[key],bool): raise CommandError('true/false가 필요합니다')
                if 'frozen' in data: settings['frozen']=data['frozen']
                self.settings=settings
                if 'connected' in data: self.session.set_connection(data['connected'])
            else: self.session.command(data,time.monotonic())
        return self.snapshot()

    def prepare_print(self):
        with self.lock:
            s=self.session
            if s.state!='PREVIEW' or not s.photo: raise CommandError('촬영 후 미리보기에서 생성하세요')
            if s.print_status=='PREPARING': raise CommandError('이미 생성 중입니다')
            token=s.session_id
            source=self.output/Path(s.photo).name
            s.print_status='PREPARING'
        path=self.output/(uuid.uuid4().hex+'-print.png')
        try:
            with Image.open(source) as image:
                gray=ImageOps.autocontrast(ImageOps.grayscale(image))
                gray=gray.resize((384,round(gray.height*384/gray.width)),Image.Resampling.LANCZOS)
                paper=Image.new('L',(384,gray.height+72),255)
                paper.paste(gray,(0,0))
                ImageDraw.Draw(paper).text((18,gray.height+22),'PHOTOBUDDY / 2026',fill=0)
                paper.convert('1',dither=Image.Dither.FLOYDSTEINBERG).save(path)
            with self.lock:
                if token==s.session_id and s.state=='PREVIEW':
                    s.print_image='/photos/'+path.name
                    s.print_status='READY'
                else: path.unlink(missing_ok=True)
        except Exception:
            with self.lock:
                if token==s.session_id: s.print_status='ERROR'
            path.unlink(missing_ok=True)
            raise
        return self.snapshot()


def make_server(app,port=8080):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,fmt,*args): LOG.debug(fmt,*args)
        def respond(self,code,data,kind='application/json; charset=utf-8'):
            if isinstance(data,dict): data=json.dumps(data,ensure_ascii=False,allow_nan=False).encode()
            self.send_response(code)
            self.send_header('Content-Type',kind)
            self.send_header('Content-Length',str(len(data)))
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' blob:; connect-src 'self'; frame-ancestors 'none'")
            self.end_headers()
            try: self.wfile.write(data)
            except (BrokenPipeError,ConnectionResetError): pass
        def allowed_host(self):
            return self.headers.get('Host') in {f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'}
        def do_GET(self):
            if not self.allowed_host(): return self.respond(403,{'error':'localhost에서 접속하세요'})
            path=urlparse(self.path).path
            if path=='/api/state': return self.respond(200,app.snapshot())
            if path=='/api/frame':
                with app.lock: preview=app.preview
                return self.respond(200,preview,'image/jpeg') if preview else self.respond(503,{'error':'카메라 준비 중'})
            static={'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript'),'/style.css':('style.css','text/css')}
            if path in static:
                name,kind=static[path]
                return self.respond(200,(ROOT/'web'/name).read_bytes(),kind)
            if path.startswith('/photos/'):
                name=path.removeprefix('/photos/')
                if re.fullmatch(r'[0-9a-f]{32}(?:\.jpg|-print\.png)',name):
                    try:
                        file=(app.output/name).resolve()
                        if file.parent==app.output and file.is_file():
                            return self.respond(200,file.read_bytes(),'image/png' if name.endswith('.png') else 'image/jpeg')
                    except (OSError,RuntimeError):
                        # Missing/unreadable files and symlink loops are unavailable.
                        LOG.debug('photo unavailable',exc_info=True)
            return self.respond(404,{'error':'없음'})
        def do_POST(self):
            if not self.allowed_host(): return self.respond(403,{'error':'잘못된 Host'})
            origin=self.headers.get('Origin')
            if origin and origin not in {f'http://127.0.0.1:{self.server.server_port}',f'http://localhost:{self.server.server_port}'}:
                return self.respond(403,{'error':'같은 출처에서 요청하세요'})
            if self.headers.get('X-PhotoBuddy-Token')!=app.token: return self.respond(403,{'error':'잘못된 요청 토큰'})
            if self.path!='/api/command': return self.respond(404,{'error':'없음'})
            if self.headers.get('Content-Type','').split(';')[0]!='application/json': return self.respond(415,{'error':'JSON만 허용합니다'})
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 0<length<=8192: raise CommandError('요청 크기 오류')
                self.connection.settimeout(3)
                data=json.loads(self.rfile.read(length))
                result=app.command(data)
                return self.respond(200,result)
            except (CommandError,ValueError,UnicodeError) as exc: return self.respond(400,{'error':str(exc)})
            except Exception:
                LOG.exception('command failed')
                return self.respond(500,{'error':'처리 실패. 서버 로그를 확인하세요'})
    return ThreadingHTTPServer(('127.0.0.1',port),Handler)


def main():
    parser=argparse.ArgumentParser(description='PhotoBuddy development dashboard, localhost only')
    parser.add_argument('--source',choices=['sim','webcam','picamera2'],default='sim')
    parser.add_argument('--model',type=Path)
    parser.add_argument('--device',type=int,default=0)
    parser.add_argument('--port',type=int,default=8080)
    parser.add_argument('--output',default='runtime')
    args=parser.parse_args()
    logging.basicConfig(level=logging.INFO,format='%(levelname)s %(message)s')
    try: app=App(args.source,args.model,args.device,args.output)
    except (ImportError,ValueError,RuntimeError,OSError) as exc: parser.exit(1,f'시작 실패: {exc}\n')
    server=make_server(app,args.port)
    app.start()
    LOG.info('PhotoBuddy: http://127.0.0.1:%s — source=%s; physical motors disabled',args.port,args.source)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close(); app.close()

if __name__=='__main__': main()
