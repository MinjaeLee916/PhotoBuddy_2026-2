"""PhotoBuddy R22 — 비동기 프레임 버퍼 기반 카메라 모듈.

개선사항:
- 백그라운드 캡처 스레드 + 최신 프레임 캐시 도입으로 /stream(12fps)과
  구도 AI·촬영 간 self._lock 경합 및 CPU 과부하 제거
- Picamera2 RGB888 포맷의 R/B 채널 스왑 대응(PB_CAMERA_SWAP_RB=1 환경변수)
- 안전한 리소스 해제(close) 지원

[Gemini R22 Patch]
- get_camera(kind) 대소문자/공백 정규화 및 잘못된 값에 명확한 ValueError 발생.
- /stream 시청자가 없을 때의 상시 JPEG 리사이즈·인코딩을 생략하는 지연 인코딩 도입
  (최근 2초 이내 preview_jpeg() 요청이 있을 때만 백그라운드 JPEG 생성, 첫 요청 시 즉시 인코딩).

환경변수:
  PB_CAMERA=auto|pi|webcam|mock  (기본: auto)
  PB_CAMERA_SWAP_RB=0|1          (기본: 0, 실물 Pi Cam 3 색감 반전 시 1)
"""
import io
import math
import os
import threading
import time
from typing import Optional

from PIL import Image, ImageDraw


class BaseCamera:
    name = "base"

    def __init__(self, preview_fps: float = 12.0):
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._latest_frame: Optional[Image.Image] = None
        self._latest_jpeg: Optional[bytes] = None
        self._jpeg_frame_at = None
        self._jpeg_width = None
        self._preview_width = 640
        self._preview_active_until = 0.0
        self._frame_at = None
        self._error = "카메라 초기화 중"
        self._max_age = float(os.environ.get("PB_FRAME_MAX_AGE", "0.6"))
        self._interval = 1.0 / max(preview_fps, 1.0)
        self._swap_rb = os.environ.get("PB_CAMERA_SWAP_RB", "0") == "1"
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _grab(self) -> Image.Image:
        raise NotImplementedError

    def _postprocess(self, img: Image.Image) -> Image.Image:
        rgb = img.convert("RGB")
        if self._swap_rb:
            r, g, b = rgb.split()
            rgb = Image.merge("RGB", (b, g, r))
        return rgb

    @staticmethod
    def _encode_preview(frame: Image.Image, width: int) -> bytes:
        prev = frame
        if prev.width > width:
            h = max(1, round(prev.height * width / prev.width))
            prev = prev.resize((width, h), Image.Resampling.BILINEAR)
        buf = io.BytesIO()
        prev.save(buf, "JPEG", quality=70)
        return buf.getvalue()

    def _loop(self):
        while not self._stop.is_set():
            t0 = time.monotonic()
            try:
                frame = self._postprocess(self._grab())
                captured_at = time.monotonic()
                with self._lock:
                    need_jpeg = time.monotonic() <= self._preview_active_until
                    pw = self._preview_width
                jpeg_bytes = self._encode_preview(frame, pw) if need_jpeg else None
                with self._lock:
                    self._latest_frame = frame
                    self._latest_jpeg = jpeg_bytes
                    self._frame_at = captured_at
                    self._jpeg_frame_at = captured_at if jpeg_bytes is not None else None
                    self._jpeg_width = pw if jpeg_bytes is not None else None
                    self._error = None
            except Exception as exc:
                with self._lock:
                    self._error = str(exc)
                time.sleep(0.2)
            elapsed = time.monotonic() - t0
            if elapsed < self._interval:
                time.sleep(self._interval - elapsed)

    def health(self):
        with self._lock:
            age = None if self._frame_at is None else time.monotonic() - self._frame_at
            return {"healthy": not self._error and age is not None and age <= self._max_age,
                    "error": self._error, "age_seconds": age, "backend": self.name}

    def _require_fresh(self):
        if self._stop.is_set() or self._error or self._frame_at is None or time.monotonic()-self._frame_at > self._max_age:
            raise RuntimeError("카메라의 새 프레임이 없습니다")

    def capture(self):
        # Device access has exactly one owner: the background thread.
        with self._lock:
            self._require_fresh()
            return self._latest_frame.copy()

    def preview_jpeg(self, width=640):
        if isinstance(width, bool) or not isinstance(width, int) or width <= 0:
            raise ValueError("미리보기 폭은 양의 정수여야 합니다")
        with self._lock:
            self._require_fresh()
            self._preview_active_until = time.monotonic() + 2.0
            self._preview_width = width
            if (self._latest_jpeg is not None and self._jpeg_width == width and
                    self._jpeg_frame_at == self._frame_at):
                return self._latest_jpeg
            frame = self._latest_frame.copy()
            frame_at = self._frame_at
        jpeg_bytes = self._encode_preview(frame, width)
        with self._lock:
            if self._frame_at == frame_at and self._preview_width == width:
                self._latest_jpeg = jpeg_bytes
                self._jpeg_frame_at = frame_at
                self._jpeg_width = width
        return jpeg_bytes

    def close(self):
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join(timeout=1.5)


class MockCamera(BaseCamera):
    """부품 도착 전 테스트용 가짜 카메라 (움직이는 사람 실루엣 + 시각)."""
    name = "mock"

    def __init__(self, size=(1280, 720)):
        self.size = size
        self.t0 = time.time()
        from composer import _font
        self.font = _font(44)
        super().__init__(preview_fps=12.0)

    def _grab(self):
        w, h = self.size
        t = time.time() - self.t0
        img = Image.new("RGB", (w, h), (38, 44, 62))
        d = ImageDraw.Draw(img)
        cx = w / 2 + math.sin(t * 0.7) * w * 0.18
        cy = h * 0.56
        r = h * 0.17
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(240, 175, 130))
        d.ellipse([cx - r * 0.5, cy - r * 2.1, cx + r * 0.5, cy - r * 1.1], fill=(240, 175, 130))
        d.text((w * 0.08, 28), "MOCK CAMERA (R22)", fill=(255, 255, 255), font=self.font)
        d.text((w * 0.08, h - 78), time.strftime("%H:%M:%S"), fill=(200, 210, 230), font=self.font)
        return img


class WebcamCamera(BaseCamera):
    """USB 웹캠 또는 노트북 내장 카메라 (OpenCV)."""
    name = "webcam"

    def __init__(self, index=0, size=(1280, 720)):
        import cv2
        self.cv2 = cv2
        self.cap = cv2.VideoCapture(index)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, size[0])
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, size[1])
        ok, _ = self.cap.read()
        if not ok:
            self.cap.release()
            raise RuntimeError("웹캠을 열 수 없음")
        super().__init__(preview_fps=12.0)

    def _grab(self):
        ok, frame = self.cap.read()
        if not ok:
            raise RuntimeError("웹캠 프레임 읽기 실패")
        return Image.fromarray(self.cv2.cvtColor(frame, self.cv2.COLOR_BGR2RGB))

    def close(self):
        super().close()
        self.cap.release()


class PiCamera(BaseCamera):
    """라즈베리파이 Camera Module 3 (picamera2)."""
    name = "pi"

    def __init__(self, size=(1536, 864)):
        from picamera2 import Picamera2
        if not Picamera2.global_camera_info():
            raise RuntimeError("연결된 파이 카메라 없음")
        self.cam = Picamera2()
        config = self.cam.create_video_configuration(
            main={"size": size, "format": "RGB888"},
            buffer_count=4,
        )
        self.cam.configure(config)
        self.cam.start()
        try:
            from libcamera import controls
            self.cam.set_controls({"AfMode": controls.AfModeEnum.Continuous})
        except Exception:
            pass
        time.sleep(1.0)
        super().__init__(preview_fps=12.0)

    def _grab(self):
        return self.cam.capture_image("main")

    def close(self):
        super().close()
        try:
            self.cam.stop()
        except Exception:
            pass


class UnavailableCamera:
    """No camera could be opened. Every frame request fails (never a mock image), but
    the server keeps running so STOP/LOCK/STATUS stay reachable: R22 has no lock
    return spring, so losing the web controls because of a camera fault is worse."""
    name = "unavailable"

    def __init__(self, reason):
        self.reason = str(reason)

    def health(self):
        return {"healthy": False, "error": self.reason, "age_seconds": None, "backend": self.name}

    def capture(self):
        raise RuntimeError("카메라를 사용할 수 없습니다: " + self.reason)

    def preview_jpeg(self, width=640):
        raise RuntimeError("카메라를 사용할 수 없습니다: " + self.reason)

    def close(self):
        pass


def get_camera(kind: str = "auto") -> BaseCamera:
    key = (kind or "auto").strip().lower()
    orders = {
        "auto": [PiCamera, WebcamCamera],
        "pi": [PiCamera],
        "webcam": [WebcamCamera],
        "mock": [MockCamera],
    }
    if key not in orders:
        raise ValueError(f"알 수 없는 카메라 종류: {kind!r} (auto|pi|webcam|mock 중 선택)")
    last_error = None
    for cls in orders[key]:
        try:
            cam = cls()
            print(f"[camera] 사용 중: {cam.name}")
            return cam
        except Exception as e:
            last_error = e
            print(f"[camera] {cls.name} 사용 불가: {e}")
    raise RuntimeError(f"카메라를 열 수 없음: {last_error}")
