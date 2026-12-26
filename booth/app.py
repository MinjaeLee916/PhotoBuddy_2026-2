"""PhotoBuddy booth for hardware R22 (R21.4 firmware). Hardware is disabled until explicitly enabled.

[Gemini R22 Patch]
- POST /api/hw/stop executes immediately even with an empty/non-JSON request body.
- Added POST /api/hw/reconnect for operator serial recovery without server restart.
- LAN security boundary: non-local clients cannot read csrf_token from /api/status,
  cannot call /api/hw/status, and cannot POST kiosk mutations unless PB_ALLOW_LAN_CONTROL=1.
  (QR download /p/<sid>, /photos/<sid>/<name>, /qr/<sid>.png remain accessible on LAN.)
- Duplicate print submission protection per session (pass {"reprint": true} to reprint).
- /stream tolerates brief camera initialization or transient frame hiccups before closing.
"""
import atexit
import io
import math
import os
import re
import secrets
import shutil
import socket
import subprocess
import threading
import time
import uuid
from pathlib import Path
import qrcode
from flask import Flask, Response, abort, jsonify, render_template, request, send_file, send_from_directory
from PIL import Image
from hardware_profile import snapshot as hardware_snapshot
import composition
import framing
from camera import UnavailableCamera, get_camera
from composer import FRAME_COLORS, LAYOUTS, compose, compose_for_print
from printer import ThermalPrinterManager
BASE_DIR=Path(__file__).resolve().parent
PHOTO_DIR=Path(os.environ.get('PB_PHOTO_DIR', BASE_DIR/'photos'))
PHOTO_DIR.mkdir(parents=True,exist_ok=True)
PORT=int(os.environ.get('PB_PORT','5000')); SHOTS=4; FIRST_COUNTDOWN=5; COUNTDOWN=3
MAX_SESSIONS=max(1,int(os.environ.get('PB_MAX_SESSIONS','100')))
SID_RE=re.compile(r'^[0-9a-f]{12}$')
app=Flask(__name__);app.json.ensure_ascii=False
app.config['MAX_CONTENT_LENGTH']=4096
def open_camera(kind):
    """A missing camera must not take the hardware STOP/LOCK/STATUS endpoints down with it."""
    try:return get_camera(kind)
    except RuntimeError as e:
        print(f'[camera] 촬영 불가 상태로 시작 — 하드웨어 STOP/LOCK/STATUS는 사용 가능: {e}')
        return UnavailableCamera(e)
camera=open_camera(os.environ.get('PB_CAMERA','mock'))
printer=ThermalPrinterManager(os.environ.get('PB_PRINTER','mock'))
atexit.register(camera.close);atexit.register(framing.shutdown)
_guard=threading.RLock();_busy=False;_sessions={};_csrf=secrets.token_urlsafe(32)

class WorkError(RuntimeError):pass
class NotReady(WorkError):
    """Subject/composition no longer acceptable: the client reframes this shot instead of ending the session."""
    def __init__(self,ev):
        super().__init__(ev.hint);self.evaluation=ev.to_dict()

def _is_local_request():
    return request.remote_addr in ('127.0.0.1','::1')

def _kiosk_write_allowed():
    return _is_local_request() or os.environ.get('PB_ALLOW_LAN_CONTROL')=='1'

def lan_ip():
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
            s.connect(('8.8.8.8',80));return s.getsockname()[0]
    except OSError:pass
    try:
        for ip in subprocess.check_output(['hostname','-I'],text=True,timeout=1.5).split():
            if re.fullmatch(r'\d{1,3}(\.\d{1,3}){3}',ip) and not ip.startswith('127.'):return ip
    except (OSError,subprocess.SubprocessError):pass
    return '127.0.0.1'

def public_base():
    explicit=os.environ.get('PB_BASE_URL')
    return explicit.rstrip('/') if explicit else f'http://{lan_ip()}:{PORT}'

def session_dir(sid):
    if not SID_RE.fullmatch(sid):abort(404)
    return PHOTO_DIR/sid

def session(sid):
    d=session_dir(sid)
    if not d.is_dir() or sid not in _sessions:abort(404)
    s=_sessions[sid]
    if s['cancelled']:raise WorkError('세션 취소됨')
    return d,s

@app.before_request
def protect_writes():
    if request.method=='POST':
        if not _kiosk_write_allowed():abort(403)
        if request.headers.get('X-PhotoBuddy-Token')!=_csrf:abort(403)
        if request.path.startswith('/api/hw/'):
            if not _is_local_request():abort(403)
            if os.environ.get('PB_HW_ENABLED')!='1' or not os.environ.get('PB_HW_TOKEN'):abort(403)
            if not secrets.compare_digest(request.headers.get('X-Hardware-Token',''),os.environ['PB_HW_TOKEN']):abort(403)

def body():
    b=request.get_json(silent=True)
    if not isinstance(b,dict):raise ValueError('JSON 객체 필요')
    return b

def number(v,low,high):
    if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not low<=v<=high:
        raise ValueError('범위 내 유한 숫자 필요')
    return v

@app.errorhandler(ValueError)
def bad_input(e):return jsonify(error=str(e)),400
@app.errorhandler(NotReady)
def not_ready(e):return jsonify(error=str(e),code='reframe',evaluation=e.evaluation),409
@app.errorhandler(WorkError)
def work_error(e):return jsonify(error=str(e)),409
@app.errorhandler(RuntimeError)
def device_error(e):return jsonify(error=str(e)),503

# Serialize camera, storage and hardware work; a timed-out worker retains busy
# until it really exits. Never start overlapping work to 'recover' a stuck device.
def work(sid, fn):
    global _busy
    with _guard:
        d,s=session(sid)
        if _busy:raise WorkError('이전 작업 처리 중')
        _busy=True; generation=s['generation']
    done=threading.Event();alive=threading.Event();alive.set();result={}
    def valid():
        if not alive.is_set() or s['cancelled'] or s['generation']!=generation:raise WorkError('기한 만료 또는 취소된 작업')
    def save(img,name):
        tmp=d/(uuid.uuid4().hex+'.tmp')
        try:
            img.save(tmp,format='JPEG',quality=92)
            with _guard: valid()
            # Filesystem rename may block too. Never hold the state guard over I/O.
            destination=d/name
            tmp.replace(destination)
            try:
                with _guard: valid()
            except WorkError:
                destination.unlink(missing_ok=True)
                raise
        finally:tmp.unlink(missing_ok=True)
    def run():
        global _busy
        try:result['value']=fn(valid,save)
        except Exception as exc:result['error']=exc
        finally:
            with _guard:_busy=False
            done.set()
    try: threading.Thread(target=run,daemon=True).start()
    except Exception:
        with _guard: _busy=False
        raise RuntimeError("작업 스레드 시작 실패")
    if not done.wait(float(os.environ.get('PB_WORK_TIMEOUT','10'))):
        with _guard:alive.clear();s['generation']+=1;s['prepared']=None
        return jsonify(error='작업 제한시간 초과 — 정리 중에는 새 작업 차단'),504
    if 'error' in result:raise result['error']
    return jsonify(result['value'])

def cleanup_old_sessions(keep=MAX_SESSIONS):
    dirs=sorted((p for p in PHOTO_DIR.iterdir() if p.is_dir() and SID_RE.fullmatch(p.name)),key=lambda p:p.stat().st_mtime)
    for d in dirs[:-keep] if keep else dirs:
        shutil.rmtree(d);_sessions.pop(d.name,None)

@app.get('/')
def index():return render_template('index.html',shots=SHOTS,first_countdown=FIRST_COUNTDOWN,countdown=COUNTDOWN,layouts=LAYOUTS,colors=FRAME_COLORS,modes=composition.modes(),timing=composition.PROFILE['timing'],csrf=_csrf if _kiosk_write_allowed() else '')
@app.get('/api/status')
def status():
    payload=dict(camera=camera.name,camera_health=camera.health(),printer=printer.active_backend,printer_model=printer.model,base_url=public_base(),busy=_busy,revision='R22.3',hardware_profile=hardware_snapshot(),site_profile=composition.profile_summary())
    if _kiosk_write_allowed():
        payload['csrf_token']=_csrf
    return jsonify(**payload)
@app.get('/stream')
def stream():
    if not _kiosk_write_allowed():abort(403)
    def frames():
        misses=0
        max_misses=max(1,int(os.environ.get('PB_STREAM_RETRY_COUNT','25')))
        while True:
            try:
                jpg=camera.preview_jpeg(640)
                misses=0
            except RuntimeError:
                misses+=1
                if misses>=max_misses:return
                time.sleep(.1)
                continue
            yield b'--frame\r\nContent-Type: image/jpeg\r\n\r\n'+jpg+b'\r\n';time.sleep(.08)
    return Response(frames(),mimetype='multipart/x-mixed-replace; boundary=frame',headers={'Cache-Control':'no-store'})
@app.post('/api/session')
def new_session():
    b=body();layout=b.get('layout','strip');color=b.get('color','white');mode=b.get('mode',composition.default_mode())
    if not isinstance(layout,str) or not isinstance(color,str) or layout not in LAYOUTS or color not in FRAME_COLORS:raise ValueError('레이아웃 또는 색상 오류')
    if not isinstance(mode,str) or mode not in composition.PROFILE['modes']:raise ValueError('촬영 모드 오류')
    if b.get('consent') is not True:raise ValueError('촬영·저장 안내에 동의해야 시작할 수 있어요')
    with _guard:
        if _busy:raise WorkError('이전 작업 처리 중')
        cleanup_old_sessions(MAX_SESSIONS-1)
        sid=uuid.uuid4().hex[:12];d=session_dir(sid);d.mkdir()
        (d/'options.txt').write_text(f'{layout}\n{color}\n{mode}\nconsent {time.strftime("%Y-%m-%dT%H:%M:%S")}\n',encoding='utf-8')
        _sessions[sid]={'generation':0,'cancelled':False,'prepared':None,'layout':layout,'color':color,'mode':mode,'retakes':{},'print_job_id':None,'finalized':False}
    return jsonify(sid=sid)
@app.post('/api/session/<sid>/cancel')
def cancel(sid):
    with _guard:
        d,s=session(sid);s['generation']+=1;s['cancelled']=True;s['prepared']=None
    return jsonify(cancelled=True)
@app.post('/api/session/<sid>/frame')
def prepare_frame(sid):
    def run(valid,save):
        d,s=session(sid);s['prepared']=None
        result=framing.prepare(camera,len(list(d.glob('shot_*.jpg'))),check=valid,mode=s['mode'])
        with _guard:
            valid()
            if result['framed']:s['prepared']=time.monotonic()
        return result
    return work(sid,run)
@app.post('/api/session/<sid>/shot')
def take_shot(sid):
    def run(valid,save):
        d,s=session(sid);prepared=s['prepared'];s['prepared']=None
        if prepared is None or time.monotonic()-prepared>20:raise WorkError('촬영 전 구도 정렬 필요')
        index=len(list(d.glob('shot_*.jpg')))
        if index>=SHOTS:raise WorkError('이미 네 장 촬영됨')
        img=camera.capture();valid()
        ev=framing.check_subject(img,s['mode'])
        if not ev.ok:raise NotReady(ev)
        invalidate_outputs(d,s)
        name=f'shot_{index+1}.jpg';save(img,name)
        return {'index':index+1,'url':f'/photos/{sid}/{name}?v={uuid.uuid4().hex}'}
    return work(sid,run)
@app.post('/api/session/<sid>/check')
def countdown_check(sid):
    """One-frame recheck during the countdown (hold tolerance). Failure voids the framing."""
    def run(valid,save):
        d,s=session(sid)
        if s['prepared'] is None:raise WorkError('촬영 전 구도 정렬 필요')
        img=camera.capture();valid()
        ev=framing.check_subject(img,s['mode'])
        with _guard:
            valid()
            if not ev.ok:s['prepared']=None
        return {'ready':ev.ok,'hint':ev.hint,'evaluation':ev.to_dict()}
    return work(sid,run)
def invalidate_outputs(d,s):
    """Invalidate both derived images whenever their shot set changes or recomposes."""
    s['finalized']=False
    for name in ('final.jpg','print_source.jpg'):
        (d/name).unlink(missing_ok=True)

@app.post('/api/session/<sid>/retake')
def retake(sid):
    """Discard the latest shot so it can be taken again (preview -> retake)."""
    b=body()
    def run(valid,save):
        d,s=session(sid);index=b.get('index')
        if isinstance(index,bool) or not isinstance(index,int):raise ValueError('사진 번호 필요')
        count=len(list(d.glob('shot_*.jpg')))
        if index!=count or index<1:raise WorkError('가장 최근 사진만 다시 찍을 수 있어요')
        used=s['retakes'].get(index,0)
        if used>=composition.PROFILE['timing']['max_retakes_per_shot']:raise WorkError('이 사진은 더 다시 찍을 수 없어요')
        with _guard:
            valid();invalidate_outputs(d,s)
            (d/f'shot_{index}.jpg').unlink();s['retakes'][index]=used+1;s['prepared']=None
        return {'index':index,'remaining_shots':SHOTS-index+1,'retakes_left':composition.PROFILE['timing']['max_retakes_per_shot']-used-1}
    return work(sid,run)
@app.post('/api/session/<sid>/finish')
def finish(sid):
    def run(valid,save):
        d,s=session(sid);paths=sorted(d.glob('shot_*.jpg'))
        if len(paths)!=SHOTS:raise WorkError('사진 네 장 필요')
        imgs=[]
        for p in paths:
            with Image.open(p) as img:imgs.append(img.convert('RGB'))
        invalidate_outputs(d,s)
        save(compose(imgs,s['layout'],s['color']),'final.jpg')
        save(compose_for_print(imgs,s['layout']),'print_source.jpg')
        with _guard:
            valid();s['finalized']=True
        return {'photo_url':f'/photos/{sid}/final.jpg?v={uuid.uuid4().hex}','qr_url':f'/qr/{sid}.png','download_url':f'{public_base()}/p/{sid}','printer_ready':printer.active_backend!='mock'}
    return work(sid,run)
@app.post('/api/session/<sid>/print')
def print_session(sid):
    raw_b=request.get_json(silent=True)
    reprint=isinstance(raw_b,dict) and raw_b.get('reprint') is True
    def run(valid,save):
        d,s=session(sid);src=d/'print_source.jpg'
        if not s.get('finalized') or not src.is_file():raise WorkError('인쇄 전 합성 필요')
        prev_id=s.get('print_job_id')
        if prev_id:
            prev=printer.get_job(prev_id)
            if prev and prev['status'] in ('queued','printing'):
                raise WorkError('이미 인쇄가 진행 중이에요')
            if not reprint:
                raise WorkError('이 세션은 이미 인쇄를 요청했어요. 오류·기록 만료도 실제 용지 확인 후 reprint=true 필요')
        with Image.open(src) as im:
            with _guard:
                valid()
                job=printer.submit(im,save_preview_path=None)
                s['print_job_id']=job['job_id']
                return job
    return work(sid,run)
@app.after_request
def no_photo_cache(response):
    if request.path.startswith(('/photos/','/p/','/qr/','/api/')):
        response.headers['Cache-Control']='no-store'
    return response

@app.get('/api/print/<job_id>')
def print_status(job_id):
    job=printer.get_job(job_id)
    if not job:abort(404)
    return jsonify(job)
@app.get('/photos/<sid>/<name>')
def photo(sid,name):
    if not re.fullmatch(r'(shot_[1-4]\.jpg|final\.jpg|print_source\.jpg)',name):abort(404)
    d=session_dir(sid);p=d/name
    try:
        if p.resolve().parent!=d.resolve():abort(404)
    except (OSError,RuntimeError):abort(404)
    if name in ('final.jpg','print_source.jpg') and sid in _sessions and not _sessions[sid].get('finalized'):
        abort(404)
    return send_from_directory(d,name,max_age=0,conditional=False)
@app.get('/qr/<sid>.png')
def qr(sid):
    if (not (session_dir(sid)/'final.jpg').exists() or
            (sid in _sessions and not _sessions[sid].get('finalized'))):abort(404)
    buf=io.BytesIO();qrcode.make(f'{public_base()}/p/{sid}').save(buf,'PNG');buf.seek(0)
    return send_file(buf,mimetype='image/png')
@app.get('/p/<sid>')
def download_page(sid):
    if (not (session_dir(sid)/'final.jpg').exists() or
            (sid in _sessions and not _sessions[sid].get('finalized'))):abort(404)
    return render_template('download.html',sid=sid)
@app.get('/api/hw/status')
def hw_status():
    if not _is_local_request():abort(403)
    return jsonify(framing.get_esp32().status())
@app.post('/api/hw/<action>')
def hardware(action):
    global _busy
    c=framing.get_esp32()
    # STOP must never fail on an empty or non-JSON body.
    if action=='stop':
        with _guard:
            for s in _sessions.values(): s['generation']+=1;s['prepared']=None
        return jsonify(c.stop())
    b=body()
    with _guard:
        if _busy: raise WorkError('이전 작업 처리 중')
        _busy=True
    try: return hardware_action(action,b,c)
    finally:
        with _guard: _busy=False

def hardware_action(action,b,c):
    if action=='z':return jsonify(c.set_height_mm(number(b.get('mm'),0,200)))
    if action=='pan_tilt':
        p,t=c.move_pan_tilt(number(b.get('d_pan',0),-90,90),number(b.get('d_tilt',0),-50,50));return jsonify(pan_deg=p,tilt_deg=t)
    if action=='drive':return jsonify(c.drive(number(b.get('left',0),-80,80),number(b.get('right',0),-80,80)))
    if action=='stop':return jsonify(c.stop())
    if action=='lock':return jsonify(c.lock())
    if action=='reconnect':return jsonify(c.reconnect())
    if action=='reference':
        if 'mm' not in b:
            raise ValueError('실제로 핀을 배치한 기준점 mm를 명시하세요')
        return jsonify(c.reference(number(b['mm'],0,200)))
    abort(404)
if __name__=='__main__':app.run(host=os.environ.get('PB_HOST','127.0.0.1'),port=PORT,threaded=True)
