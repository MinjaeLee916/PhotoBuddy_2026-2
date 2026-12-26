"""Camera boundary. Real inputs are observation-only; no motor IO exists here."""
from dataclasses import dataclass
from pathlib import Path
import time
from PIL import Image, ImageDraw
from .core import Observation

@dataclass
class Frame:
    observation: Observation
    image: Image.Image
    preview: Image.Image


def decorate(image, observation):
    preview = image.copy()
    d = ImageDraw.Draw(preview)
    w, h = image.size
    d.rectangle((w*.465,h*.465,w*.535,h*.535), outline='#d3ef89', width=2)
    d.line((w*.5-8,h*.5,w*.5+8,h*.5), fill='#d3ef89', width=1)
    d.line((w*.5,h*.5-8,w*.5,h*.5+8), fill='#d3ef89', width=1)
    if observation.detected:
        cx,cy = observation.cx*w, observation.cy*h
        d.ellipse((cx-5,cy-5,cx+5,cy+5), fill='#a3bfff')
    return preview

class SimCamera:
    def read(self, frame_id, state, settings):
        x = settings['x'] - state['pan']/100
        y = settings['y'] - state['tilt']/100 - state['lift']/1500
        height = settings['height']
        w,h=800,600
        image=Image.new('RGB',(w,h),'#25382f')
        d=ImageDraw.Draw(image)
        for yy in range(h):
            mix=yy/h
            d.line((0,yy,w,yy), fill=(int(30+20*mix),int(49+15*mix),int(43+8*mix)))
        d.rectangle((0,460,w,h),fill='#253a31')
        for xx in range(-400,1300,160): d.line((400,320,xx,600), fill='#31463b')
        for yy in (480,520,570): d.line((0,yy,w,yy),fill='#31463b')
        people=settings['people']
        if people:
            for shift in ([0] if people==1 else [-.16,.16]):
                cx=(x+shift)*w
                top=(y-height/2)*h
                size=height*h
                # Stylized mannequin: synthetic scene, never a real face.
                d.ellipse((cx-size*.32,top+size*.97,cx+size*.32,top+size*1.06),fill='#172c23')
                skin='#c8ba98'; cloth='#b6d291'; pants='#647c71'
                d.ellipse((cx-size*.09,top,cx+size*.09,top+size*.18),fill=skin)
                d.rounded_rectangle((cx-size*.16,top+size*.21,cx+size*.16,top+size*.57),radius=18,fill=cloth)
                for side in (-1,1):
                    d.line((cx+side*size*.13,top+size*.26,cx+side*size*.23,top+size*.56),fill=cloth,width=max(5,int(size*.065)))
                    d.ellipse((cx+side*size*.23-size*.035,top+size*.54,cx+side*size*.23+size*.035,top+size*.61),fill=skin)
                    d.line((cx+side*size*.08,top+size*.56,cx+side*size*.12,top+size*.96),fill=pants,width=max(7,int(size*.1)))
                    d.rounded_rectangle((cx+side*size*.12-size*.07,top+size*.94,cx+side*size*.12+size*.07,top+size),radius=6,fill='#d9dfc8')
        d.text((24,22),'PHOTOBUDDY / SYNTHETIC CAMERA',fill='#d4dfcb')
        visible=(.02<x-height*.2 and x+height*.2<.98 and .02<y-height/2 and y+height/2<.98)
        observation=Observation(time.monotonic(),frame_id,people>0,people,x,y,height,visible)
        return Frame(observation,image,decorate(image,observation))

    def close(self): pass

class RealCamera:
    def __init__(self, backend, model, device=0):
        if not model or not Path(model).is_file():
            raise ValueError('--model에 다운로드한 Pose Landmarker .task 파일이 필요합니다')
        import mediapipe as mp
        from mediapipe.tasks import python
        from mediapipe.tasks.python import vision
        self.mp=mp
        self.detector=vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=str(model)),
            running_mode=vision.RunningMode.VIDEO, num_poses=2,
            min_pose_detection_confidence=.6,min_pose_presence_confidence=.6,min_tracking_confidence=.6))
        self.backend=backend
        self.cap=None
        try:
            if backend=='picamera2':
                from picamera2 import Picamera2
                self.cap=Picamera2()
                # Picamera2 RGB888 gives BGR bytes, as used by OpenCV.
                self.cap.configure(self.cap.create_preview_configuration(main={'size':(640,480),'format':'RGB888'}))
                self.cap.start()
            else:
                import cv2
                self.cap=cv2.VideoCapture(device)
                if not self.cap.isOpened(): raise RuntimeError('USB 카메라를 열 수 없습니다')
                self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,640)
                self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT,480)
        except Exception:
            self.close()
            raise
        self.last_ms=-1

    def read(self, frame_id, state, settings):
        timestamp=time.monotonic()
        if self.backend=='picamera2':
            array=self.cap.capture_array('main')
        else:
            ok,array=self.cap.read()
            if not ok: raise RuntimeError('카메라 프레임을 읽지 못했습니다')
        rgb=array[:,:,::-1].copy()
        milliseconds=max(self.last_ms+1,int(timestamp*1000))
        self.last_ms=milliseconds
        result=self.detector.detect_for_video(self.mp.Image(image_format=self.mp.ImageFormat.SRGB,data=rgb),milliseconds)
        people=len(result.pose_landmarks)
        values={}
        if people:
            ids=[0,11,12,15,16,23,24]
            if state['mode']=='full_body': ids += [27,28,31,32]
            landmarks=[result.pose_landmarks[0][i] for i in ids]
            left,right=min(p.x for p in landmarks),max(p.x for p in landmarks)
            top,bottom=min(p.y for p in landmarks),max(p.y for p in landmarks)
            top-=.1*(bottom-top) # reserve margin above nose; heuristic, needs camera tuning
            visible=all(p.visibility>=.65 and p.presence>=.65 for p in landmarks)
            visible=visible and left>=.02 and right<=.98 and top>=.02 and bottom<=.98
            values=dict(cx=(left+right)/2,cy=(top+bottom)/2,height=bottom-top,visible=visible)
        observation=Observation(timestamp,frame_id,people>0,people,**values)
        image=Image.fromarray(rgb)
        return Frame(observation,image,decorate(image,observation))

    def close(self):
        if self.cap is not None:
            if self.backend=='picamera2': self.cap.stop(); self.cap.close()
            else: self.cap.release()
        self.detector.close()
