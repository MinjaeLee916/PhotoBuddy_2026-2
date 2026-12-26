"""Framing loop before the shutter: read frame -> evaluate -> adjust pan/tilt or guide -> settle.

Composition rules live in composition.py; the serial link to the ESP32 lives in
esp32_link.py (its public names are re-exported here for existing callers).

[Gemini R22 Patch]
- Suppresses automatic pan/tilt movement when too_many or too_few people are detected
  so bystanders never drag the camera head away.
- Adds configurable pan/tilt direction signs (PB_PAN_DIR / PB_TILT_DIR = +1 or -1,
  or hardware profile head.pan_dir / head.tilt_dir) for bench calibration.
"""
import os
import time
from typing import Optional, Tuple

import composition
import hardware_profile
from esp32_link import (  # noqa: F401  (re-exported)
    ESP32Controller, LOCK_STATES, PAN_LIMITS, TILT_LIMITS, UNLOCKED_WARNING,
    get_esp32, parse_status, power_off_assessment,
)
from esp32_link import _esp32

__all__ = [
    'prepare', 'check_subject', 'subject_ready', 'shutdown',
    'ESP32Controller', 'LOCK_STATES', 'PAN_LIMITS', 'TILT_LIMITS', 'UNLOCKED_WARNING',
    'get_esp32', 'parse_status', 'power_off_assessment',
]

_get_face_cascade = composition.get_face_cascade


def _axis_dir(env_key: str, profile_key: str) -> float:
    """Return +1.0 or -1.0 for pan/tilt sign calibration (default +1.0)."""
    raw = os.environ.get(env_key)
    if raw is not None and raw.strip() != "":
        try:
            val = int(raw.strip())
        except ValueError as exc:
            raise RuntimeError(f"{env_key}는 1 또는 -1 이어야 합니다") from exc
        if val not in (-1, 1):
            raise RuntimeError(f"{env_key}는 1 또는 -1 이어야 합니다")
        return float(val)
    head = hardware_profile.PROFILE.get("head") or {}
    val = head.get(profile_key, 1)
    if val not in (-1, 1):
        raise RuntimeError(f"head.{profile_key}는 1 또는 -1 이어야 합니다")
    return float(val)


def _detect_subject_center_norm(img) -> Optional[Tuple[float, float]]:
    """Center of the largest detected face (kept for diagnostics and older callers)."""
    if os.environ.get("PB_FRAMING_MODE", "auto").lower() == "mock":
        return (0.5, 0.45)
    clf = _get_face_cascade()
    if clf is None:
        return None
    faces = composition.detect_faces(img, clf)
    if not faces:
        return None
    x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
    return (x + w / 2.0, y + h / 2.0)


def _bounded_step(current, step, limits):
    """Step clipped so the target stays inside the calibrated head limits."""
    return min(max(current + step, limits[0]), limits[1]) - current


def _result(framed, ev, mode, adjusted, motion, motion_note, reason=None, hint=None):
    out = {
        "framed": framed,
        "adjusted": adjusted,
        "mode": mode,
        "reason": reason or (ev.reason if ev else "no_frame"),
        "hint": hint or (ev.hint if ev else "카메라 영상을 확인하고 있어요"),
        "evaluation": ev.to_dict() if ev else None,
        "motion": "auto" if motion else "guide_only",
        "pan": _esp32.pan_deg,
        "tilt": _esp32.tilt_deg,
        "esp32": "connected" if _esp32.connected else ("mock" if _esp32.mock else "disconnected"),
    }
    if motion_note:
        out["motion_note"] = motion_note
    out["note"] = out["hint"]
    return out


def prepare(camera, shot_index: int, timeout_s: Optional[float] = None, check=None, mode: Optional[str] = None) -> dict:
    """One bounded framing attempt before the countdown.

    read frame -> person? -> evaluate -> (adjust pan/tilt | guide user) -> settle.
    Returns framed=True only after the composition stayed acceptable (hold
    tolerance) with no head motion for settle_s. Otherwise returns the current
    reason and a hint; the caller repeats the call (wait / guide loop) up to the
    profile's wait limit. Z is not used for framing (lift not calibrated).
    """
    mode = mode or composition.default_mode()
    timing = composition.PROFILE["timing"]
    timeout_s = timing["frame_call_s"] if timeout_s is None else timeout_s
    settle_s = timing["settle_s"]
    pan_dir = _axis_dir("PB_PAN_DIR", "pan_dir")
    tilt_dir = _axis_dir("PB_TILT_DIR", "tilt_dir")
    t0 = time.monotonic()
    adjusted = False
    motion = True
    motion_note = None
    stable_since = None
    ev = None

    while time.monotonic() - t0 < timeout_s:
        if check: check()
        img = camera.capture()
        obs = composition.observe(img, mode)
        if obs is None:
            return _result(False, None, mode, adjusted, motion, motion_note,
                           reason="no_detector", hint="인물 감지기를 사용할 수 없어요 — 운영자 확인 필요")
        ev = composition.evaluate(obs, mode, "hold" if stable_since is not None else "enter")
        if ev.ok:
            now = time.monotonic()
            if stable_since is None:
                stable_since = now
            if now - stable_since >= settle_s:
                return _result(True, ev, mode, adjusted, motion, motion_note)
            time.sleep(0.1)
            continue
        stable_since = None
        # Only track automatically when the detected people count matches the mode.
        count_ok = "too_many" not in ev.issues and "too_few" not in ev.issues
        if "placement" in ev.issues and count_ok and motion:
            step_pan = _bounded_step(_esp32.pan_deg, max(-6.0, min(6.0, -pan_dir * ev.dx * 25.0)), PAN_LIMITS)
            step_tilt = _bounded_step(_esp32.tilt_deg, max(-4.0, min(4.0, -tilt_dir * ev.dy * 18.0)), TILT_LIMITS)
            if abs(step_pan) < 0.05 and abs(step_tilt) < 0.05:
                motion, motion_note = False, "팬/틸트 한계 도달"
            else:
                if check: check()
                try:
                    _esp32.move_pan_tilt(step_pan, step_tilt)
                    adjusted = True
                    time.sleep(0.25)
                    continue
                except RuntimeError as exc:  # disabled, STOP latched, link lost: guide instead
                    motion, motion_note = False, str(exc)
        time.sleep(0.15)

    if ev is not None and ev.ok:
        return _result(False, ev, mode, adjusted, motion, motion_note,
                       reason="settling", hint="좋아요. 그대로 있어 주세요")
    return _result(False, ev, mode, adjusted, motion, motion_note)


def shutdown():
    _esp32.close()


def check_subject(img, mode: Optional[str] = None) -> "composition.Evaluation":
    """Countdown / shutter-time check with the looser hold tolerance."""
    mode = mode or composition.default_mode()
    obs = composition.observe(img, mode)
    if obs is None:
        return composition.Evaluation(False, ["no_detector"], "인물 감지기를 사용할 수 없어요")
    return composition.evaluate(obs, mode, "hold")


def subject_ready(img, mode: Optional[str] = None) -> bool:
    return check_subject(img, mode).ok
