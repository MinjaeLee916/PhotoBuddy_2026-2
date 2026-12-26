"""Site/mode profile and composition evaluation for the shooting flow.

Pure logic except observe(), which reads one frame. Thresholds come from
config/site-default.json (or PB_SITE_PROFILE) and are starting values that
must be measured on site; nothing here claims a tuned or validated threshold.

Detection is a frontal-face Haar cascade, not a pose model: a turned or
covered face counts as "not detected", and body landmarks are not estimated.

[Gemini R22 Patch]
- Hardened validate_profile(): rejects bool values in quality/timing, rejects
  settle_s >= frame_call_s deadlock configs, validates max_retakes_per_shot and
  landmark_max_covered.
- Downscales large images to PB_DETECT_MAX_WIDTH (default 640 px) before Haar
  cascade detection to reduce Raspberry Pi 4 CPU latency while keeping normalized
  coordinates accurate.
"""
from dataclasses import dataclass, field
import json
import math
import os
from pathlib import Path
import threading
from typing import List, Optional, Tuple

from PIL import Image, ImageFilter, ImageStat

BASE_DIR = Path(__file__).resolve().parent
Box = Tuple[float, float, float, float]  # normalized x, y, w, h (top-left origin)


def _is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _check_range(name, pair, low, high):
    if (not isinstance(pair, list) or len(pair) != 2 or
            not all(_is_num(v) for v in pair) or
            not low <= pair[0] <= pair[1] <= high):
        raise ValueError(f"프로필 값 오류: {name}")


def validate_profile(p):
    if not isinstance(p, dict) or not isinstance(p.get("modes"), dict) or not p["modes"]:
        raise ValueError("프로필에 촬영 모드가 없습니다")
    for key, m in p["modes"].items():
        if not isinstance(m, dict) or not isinstance(m.get("label"), str) or not m["label"]:
            raise ValueError(f"프로필 값 오류: {key}.label")
        _check_range(f"{key}.people", m.get("people"), 1, 20)
        if any(not isinstance(n, int) for n in m["people"]):
            raise ValueError(f"프로필 값 오류: {key}.people 정수 필요")
        center = m.get("center")
        if (not isinstance(center, list) or len(center) != 2 or
                not all(_is_num(v) and 0 <= v <= 1 for v in center)):
            raise ValueError(f"프로필 값 오류: {key}.center")
        _check_range(f"{key}.face_height", m.get("face_height"), 0, 1)
        ent, hld = m.get("enter_tolerance", 0), m.get("hold_tolerance", 0)
        if not (_is_num(ent) and _is_num(hld) and 0 < ent <= hld <= 0.5):
            raise ValueError(f"프로필 값 오류: {key} 허용치 (진입 <= 유지)")
    region = p.get("landmark_region")
    if region is not None:
        if (not isinstance(region, list) or len(region) != 4 or
                not all(_is_num(v) for v in region) or
                not 0 <= region[0] < region[2] <= 1 or not 0 <= region[1] < region[3] <= 1):
            raise ValueError("프로필 값 오류: landmark_region은 [x0,y0,x1,y1] 0~1")
    if "landmark_max_covered" in p:
        lmc = p["landmark_max_covered"]
        if not (_is_num(lmc) and 0 <= lmc <= 1):
            raise ValueError("프로필 값 오류: landmark_max_covered")
    q = p.get("quality")
    if (not isinstance(q, dict) or
            not all(_is_num(q.get(k)) for k in ("min_brightness", "max_brightness", "min_sharpness")) or
            not 0 <= q["min_brightness"] < q["max_brightness"] <= 255 or q["min_sharpness"] < 0):
        raise ValueError("프로필 값 오류: quality")
    t = p.get("timing")
    if not isinstance(t, dict):
        raise ValueError("프로필 값 오류: timing")
    for k in ("settle_s", "frame_call_s", "wait_limit_s", "review_s"):
        if not _is_num(t.get(k)) or t[k] < 0:
            raise ValueError(f"프로필 값 오류: timing.{k}")
    if t["frame_call_s"] <= t["settle_s"]:
        raise ValueError("프로필 값 오류: timing.frame_call_s는 settle_s보다 커야 합니다")
    if t["wait_limit_s"] <= 0:
        raise ValueError("프로필 값 오류: timing.wait_limit_s")
    reframes = t.get("max_reframes_per_shot")
    if isinstance(reframes, bool) or not isinstance(reframes, int) or reframes < 0:
        raise ValueError("프로필 값 오류: timing.max_reframes_per_shot")
    retakes = t.get("max_retakes_per_shot")
    if isinstance(retakes, bool) or not isinstance(retakes, int) or retakes < 0:
        raise ValueError("프로필 값 오류: timing.max_retakes_per_shot")
    return p


def load_profile(path=None):
    path = Path(path or os.environ.get("PB_SITE_PROFILE") or BASE_DIR / "config/site-default.json")
    return validate_profile(json.loads(path.read_text(encoding="utf-8")))


PROFILE = load_profile()


def modes():
    return {k: m["label"] for k, m in PROFILE["modes"].items()}


def default_mode():
    return next(iter(PROFILE["modes"]))


def profile_summary():
    return {"site": PROFILE["site"], "label": PROFILE["label"], "status": PROFILE["status"],
            "modes": modes(), "landmark_region": PROFILE["landmark_region"], "timing": PROFILE["timing"]}


@dataclass
class Observation:
    faces: List[Box] = field(default_factory=list)
    brightness: float = 128.0
    sharpness: float = 100.0
    synthetic: bool = False


@dataclass
class Evaluation:
    ok: bool
    issues: List[str]
    hint: str
    dx: float = 0.0
    dy: float = 0.0
    people: int = 0

    @property
    def reason(self):
        return self.issues[0] if self.issues else "ok"

    def to_dict(self):
        return {"ok": self.ok, "reason": self.reason, "issues": list(self.issues), "hint": self.hint,
                "dx": round(self.dx, 3), "dy": round(self.dy, 3), "people": self.people}


HINTS = {
    "no_person": "사진 영역 안으로 들어와 주세요",
    "too_few": "모두 화면 안으로 모여 주세요",
    "too_many": "촬영 인원이 많아요. 단체 모드를 고르거나 인원을 줄여 주세요",
    "too_dark": "너무 어두워요. 밝은 쪽으로 옮기거나 조명을 확인해 주세요",
    "too_bright": "빛이 너무 강해요. 역광을 피해 주세요",
    "blur": "잠시 움직이지 말아 주세요",
    "size_small": "조금 더 가까이 와 주세요",
    "size_large": "한 걸음 뒤로 가 주세요",
    "landmark": "배경 명소가 가려져요. 옆으로 조금 비켜 주세요",
    "placement": "화면 가운데로 와 주세요",
    "ok": "좋아요. 그대로 있어 주세요",
}


def _subject_box(faces):
    """Estimated body extent from face boxes (no pose model): ~3 face widths wide, down to the frame bottom."""
    x0 = min(f[0] + f[2] / 2 - 1.5 * f[2] for f in faces)
    x1 = max(f[0] + f[2] / 2 + 1.5 * f[2] for f in faces)
    y0 = min(f[1] for f in faces)
    return max(0.0, x0), max(0.0, y0), min(1.0, x1), 1.0


def landmark_covered(faces, region):
    if not region or not faces:
        return 0.0
    sx0, sy0, sx1, sy1 = _subject_box(faces)
    lx0, ly0, lx1, ly1 = region
    iw = max(0.0, min(sx1, lx1) - max(sx0, lx0))
    ih = max(0.0, min(sy1, ly1) - max(sy0, ly0))
    return iw * ih / ((lx1 - lx0) * (ly1 - ly0))


def evaluate(obs: Optional[Observation], mode: str, phase: str = "enter", profile=None) -> Evaluation:
    """phase 'enter' uses the tight tolerance to accept framing; 'hold' the looser one
    while settling/counting down, so small sway does not cancel a countdown (hysteresis)."""
    p = profile or PROFILE
    if mode not in p["modes"]:
        raise ValueError("알 수 없는 촬영 모드")
    if phase not in ("enter", "hold"):
        raise ValueError("phase는 enter 또는 hold")
    m, q = p["modes"][mode], p["quality"]
    faces = list(obs.faces) if obs else []
    n = len(faces)
    if n == 0:
        return Evaluation(False, ["no_person"], HINTS["no_person"])
    issues = []
    lo, hi = m["people"]
    if n < lo:
        issues.append("too_few")
    elif n > hi:
        issues.append("too_many")
    if obs.brightness < q["min_brightness"]:
        issues.append("too_dark")
    elif obs.brightness > q["max_brightness"]:
        issues.append("too_bright")
    if obs.sharpness < q["min_sharpness"]:
        issues.append("blur")
    hmin, hmax = m["face_height"]
    if any(f[3] < hmin for f in faces):
        issues.append("size_small")
    elif any(f[3] > hmax for f in faces):
        issues.append("size_large")
    if landmark_covered(faces, p.get("landmark_region")) > p.get("landmark_max_covered", 1.0):
        issues.append("landmark")
    cx = sum(f[0] + f[2] / 2 for f in faces) / n
    cy = sum(f[1] + f[3] / 2 for f in faces) / n
    dx, dy = cx - m["center"][0], cy - m["center"][1]
    tol = m["enter_tolerance"] if phase == "enter" else m["hold_tolerance"]
    if abs(dx) > tol or abs(dy) > tol:
        issues.append("placement")
    hint = HINTS[issues[0]] if issues else HINTS["ok"]
    return Evaluation(not issues, issues, hint, dx, dy, n)


# --- frame reading -------------------------------------------------------

_CASCADE_LOCK = threading.Lock()
_FACE_CASCADE = None
_CASCADE_INIT_DONE = False


def get_face_cascade():
    """HaarCascade XML을 최초 1회만 메모리에 캐싱한다."""
    global _FACE_CASCADE, _CASCADE_INIT_DONE
    if _CASCADE_INIT_DONE:
        return _FACE_CASCADE
    with _CASCADE_LOCK:
        if not _CASCADE_INIT_DONE:
            try:
                import cv2
                clf = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
                _FACE_CASCADE = clf if not clf.empty() else None
            except Exception:
                _FACE_CASCADE = None
            _CASCADE_INIT_DONE = True
    return _FACE_CASCADE


def detect_faces(img, cascade=None) -> Optional[List[Box]]:
    """Normalized face boxes, or None when no detector is available (not the same as zero faces)."""
    clf = cascade if cascade is not None else get_face_cascade()
    if clf is None:
        return None
    try:
        import cv2
        import numpy as np
        max_w = max(160, int(os.environ.get("PB_DETECT_MAX_WIDTH", "640")))
        work_img = img.convert("RGB")
        scale = 1.0
        if work_img.width > max_w:
            scale = max_w / work_img.width
            new_h = max(1, round(work_img.height * scale))
            work_img = work_img.resize((max_w, new_h), Image.Resampling.BILINEAR)
        arr = cv2.cvtColor(np.array(work_img), cv2.COLOR_RGB2GRAY)
        min_px = max(18, round(36 * scale))
        found = clf.detectMultiScale(arr, scaleFactor=1.15, minNeighbors=4, minSize=(min_px, min_px))
        H, W = arr.shape[:2]
        return [(float(x) / W, float(y) / H, float(w) / W, float(h) / H) for (x, y, w, h) in found]
    except Exception:
        return None


def image_quality(img):
    """Mean luma (0-255) and edge-strength std as a sharpness/focus proxy on a 320 px copy."""
    gray = img.convert("L")
    if gray.width > 320:
        gray = gray.resize((320, max(1, round(gray.height * 320 / gray.width))))
    brightness = ImageStat.Stat(gray).mean[0]
    edges = gray.filter(ImageFilter.FIND_EDGES)
    if edges.width > 4 and edges.height > 4:
        edges = edges.crop((2, 2, edges.width - 2, edges.height - 2))  # filter border is a false edge
    sharpness = ImageStat.Stat(edges).stddev[0]
    return brightness, sharpness


def mock_observation(mode, profile=None):
    """PB_FRAMING_MODE=mock: a subject that satisfies the mode, for UI/API tests without a detector."""
    m = (profile or PROFILE)["modes"][mode]
    n = m["people"][0]
    h = sum(m["face_height"]) / 2
    w = h * 0.5625  # 16:9 frame, square face
    cx, cy = m["center"]
    span = w * 1.6
    faces = [(cx + (i - (n - 1) / 2) * span - w / 2, cy - h / 2, w, h) for i in range(n)]
    return Observation(faces=faces, synthetic=True)


def observe(img, mode) -> Optional[Observation]:
    if os.environ.get("PB_FRAMING_MODE", "auto").lower() == "mock":
        return mock_observation(mode)
    faces = detect_faces(img)
    if faces is None:
        return None  # no detector: never report "framed"
    brightness, sharpness = image_quality(img)
    return Observation(faces=faces, brightness=brightness, sharpness=sharpness)
