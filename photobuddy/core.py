from __future__ import annotations

import math
from dataclasses import dataclass, asdict


class CommandError(ValueError):
    pass


def number(value, low, high):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise CommandError("유한한 숫자가 필요합니다")
    if not low <= value <= high:
        raise CommandError(f"허용 범위: {low} ~ {high}")
    return float(value)


@dataclass(frozen=True)
class Observation:
    timestamp: float
    frame_id: int
    detected: bool = False
    people: int = 0
    cx: float = 0.5
    cy: float = 0.5
    height: float = 0.0
    visible: bool = False
    camera_ready: bool = True


class Session:
    """Deterministic, I/O-free control. Caller serializes command/tick access."""

    ACTIVE = {"ALIGNING", "SETTLING", "COUNTDOWN"}

    def __init__(self, config, simulation=True):
        self.cfg = config
        self.simulation = simulation
        self.state = "IDLE"
        self.mode = "full_body"
        self.pan = self.tilt = self.lift = 0.0
        self.locked = True if simulation else None
        self.drive = 0.0
        self.estop = False
        self.connected = True
        self.pending_height = 0.0
        self.stable_since = self.countdown_start = self.align_start = None
        self.last_tick = None
        self.observation = None
        self.last_frame = -1
        self.last_frame_time = None
        self.error_x = self.error_y = 0.0
        self.hint = "촬영을 시작하거나 수동 조작으로 점검하세요"
        self.events = []
        self.event_id = 0
        self.session_id = 0
        self.shot_request = None
        self.capture_deadline = None
        self.photo = None
        self.print_image = None
        self.print_status = "IDLE"
        self.last_audio_number = None

    def event(self, kind, **data):
        self.event_id += 1
        self.events.append(dict(id=self.event_id, kind=kind, session_id=self.session_id, **data))
        self.events = self.events[-100:]

    def interrupt(self, reason, state="IDLE"):
        self.session_id += 1  # invalidate already queued capture completions
        self.shot_request = None
        self.capture_deadline = None
        self.stable_since = self.countdown_start = None
        self.state, self.hint = state, reason
        self.drive = 0
        if self.print_status == "PREPARING":
            self.print_status = "IDLE"
        self.event("cancel_audio")

    def command(self, cmd, now):
        action = cmd.get("action")
        if not isinstance(action, str):
            raise CommandError("명령 이름은 문자열이어야 합니다")
        if action == "stop":
            self.estop = True
            self.interrupt("정지 상태입니다. 원인을 확인한 뒤 초기화하세요", "STOPPED")
            return
        if action == "reset":
            if not self.connected:
                raise CommandError("연결 상태부터 복구하세요")
            self.estop = False
            self.interrupt("초기화 완료. 자동으로 움직임을 재개하지 않습니다")
            return
        if action == "cancel":
            if self.estop:
                self.interrupt("정지가 유지됩니다. 원인을 확인한 뒤 초기화하세요", "STOPPED")
                return
            if not self.connected:
                self.interrupt("연결 복구 후 초기화하세요", "ERROR")
                return
            self.interrupt("작업 취소")
            return
        if self.estop or not self.connected:
            raise CommandError("정지/연결 상태를 먼저 복구하세요")
        if action in ("start", "retake"):
            if self.state not in {"IDLE", "PREVIEW"}:
                raise CommandError("대기 또는 미리보기 상태에서 시작하세요")
            if self.simulation and (self.drive != 0 or self.locked is not True):
                raise CommandError("정지 및 높이 잠금이 필요합니다")
            self.session_id += 1
            self.photo = self.print_image = None
            self.print_status = "IDLE"
            self.state, self.align_start = "ALIGNING", now
            self.stable_since = self.countdown_start = None
            self.hint = "구도를 맞추고 있어요" if self.simulation else "관찰 모드: 카메라/인물 위치를 수동으로 조정하세요"
            return
        if action == "mode":
            if self.state not in {"IDLE", "PREVIEW"}:
                raise CommandError("촬영을 취소한 뒤 모드를 바꾸세요")
            if cmd.get("mode") not in self.cfg["modes"]:
                raise CommandError("알 수 없는 촬영 모드")
            self.mode = cmd["mode"]
            return
        if action == "accept":
            if self.state != "PREVIEW":
                raise CommandError("사진을 먼저 촬영하세요")
            self.interrupt("촬영 완료. 다음 촬영을 시작할 수 있어요")
            return
        if action in {"jog", "lift", "drive", "lock"}:
            if not self.simulation:
                raise CommandError("실물 모터 미연결: 이 버전은 실제 구동을 지원하지 않습니다")
            if self.state not in {"IDLE", "PREVIEW"}:
                raise CommandError("수동 동작은 촬영 취소 후 실행하세요")
            if action == "jog":
                if self.locked is not True or self.drive:
                    raise CommandError("주행 정지 및 잠금 후 헤드를 조정하세요")
                p = number(cmd.get("pan"), *self.cfg["pan_limits_deg"])
                t = number(cmd.get("tilt"), *self.cfg["tilt_limits_deg"])
                self.pan, self.tilt = p, t
            elif action == "lift":
                height = number(cmd.get("height"), 0, 300)
                if height not in self.cfg["lift_slots_mm"]:
                    raise CommandError("25mm 잠금 위치만 사용할 수 있습니다")
                if self.drive:
                    raise CommandError("주행 중 승강할 수 없습니다")
                self.pending_height = height
                self.locked = False
                self.state = "LIFTING"
                self.hint = "모의 승강 중: 자동 잠금은 실물 검증되지 않았습니다"
            elif action == "lock":
                if not isinstance(cmd.get("locked"), bool):
                    raise CommandError("잠금 값은 true/false여야 합니다")
                if self.drive:
                    raise CommandError("주행 중 잠금을 변경할 수 없습니다")
                self.locked = cmd["locked"]
            else:
                speed = number(cmd.get("speed"), -0.1, 0.1)
                if speed and (self.lift > 1 or self.locked is not True):
                    raise CommandError("카메라 하강 및 잠금 후 주행하세요")
                self.drive = speed
                self.drive_deadline = now + 0.4
            return
        raise CommandError("알 수 없는 명령")

    def set_connection(self, connected):
        self.connected = connected
        if not connected:
            self.interrupt("모의 통신 단절: 동작을 중단했습니다", "ERROR")

    def framing(self, obs, now, tolerance):
        if obs is None or now - obs.timestamp > self.cfg["frame_timeout_seconds"] or now < obs.timestamp:
            return False, "최신 영상이 없습니다"
        if not obs.camera_ready:
            return False, "카메라가 준비되지 않았습니다"
        if not obs.detected or obs.people != 1:
            return False, "촬영 대상 1명이 필요합니다"
        mode = self.cfg["modes"][self.mode]
        self.error_x, self.error_y = obs.cx - mode["center_x"], obs.cy - mode["center_y"]
        if not obs.visible:
            return False, "필요한 신체 부위가 프레임 안에 보이도록 조정하세요"
        if not mode["height_min"] <= obs.height <= mode["height_max"]:
            return False, "촬영 거리를 조정하세요"
        if self.simulation and (not self.locked or self.drive):
            return False, "카메라 잠금과 주행 정지가 필요합니다"
        if abs(self.error_x) > tolerance or abs(self.error_y) > tolerance:
            return False, "구도 보정 중" if self.simulation else "수동으로 구도를 맞춰 주세요"
        return True, "좋아요. 그대로 있어 주세요"

    def tick(self, now, observation):
        dt = min(max(now - self.last_tick, 0), 0.15) if self.last_tick is not None else 0
        self.last_tick = now
        if self.drive and now >= self.drive_deadline:
            self.drive = 0
        if self.estop or not self.connected:
            return
        if self.state == "LIFTING":
            delta = self.pending_height - self.lift
            step = self.cfg["lift_speed_mm_s"] * dt
            self.lift += max(-step, min(step, delta))
            if abs(delta) <= step:
                self.lift, self.locked, self.state = self.pending_height, True, "IDLE"
                self.hint = "모의 높이 이동·잠금 완료"
            return
        self.observation = observation
        if self.expire_capture(now):
            return
        if self.state not in self.ACTIVE:
            return
        # Even when the producer freezes, stale frames cancel a countdown.
        tolerance = self.cfg["framing_exit_error"] if self.state == "COUNTDOWN" else self.cfg["framing_enter_error"]
        valid, hint = self.framing(observation, now, tolerance)
        self.hint = hint
        if now - self.align_start > self.cfg["alignment_timeout_seconds"]:
            self.interrupt("정렬 제한시간 초과. 위치를 확인하고 다시 시작하세요", "ERROR")
            return
        if not valid:
            if self.state == "COUNTDOWN":
                self.event("cancel_audio")
            self.state, self.stable_since, self.countdown_start = "ALIGNING", None, None
        if observation is None or observation.frame_id == self.last_frame:
            return
        control_dt = min(max(now - self.last_frame_time, 0), .15) if self.last_frame_time is not None else 0
        self.last_frame_time = now
        self.last_frame = observation.frame_id
        if not valid:
            self.state, self.stable_since = "ALIGNING", None
            usable = observation.detected and observation.people == 1 and observation.camera_ready and 0 <= now - observation.timestamp <= self.cfg["frame_timeout_seconds"]
            if usable and self.simulation:
                gain = self.cfg["control_gain_deg_per_error_s"]
                limit = self.cfg["head_speed_deg_s"] * control_dt
                for axis, error in (("pan", self.error_x), ("tilt", self.error_y)):
                    correction = max(-limit, min(limit, gain * error * control_dt))
                    low, high = self.cfg[f"{axis}_limits_deg"]
                    setattr(self, axis, max(low, min(high, getattr(self, axis) + correction)))
            return
        if self.state == "ALIGNING":
            self.state, self.stable_since = "SETTLING", now
        if self.state == "SETTLING" and now - self.stable_since >= self.cfg["stable_seconds"]:
            self.state, self.countdown_start, self.last_audio_number = "COUNTDOWN", now, None
        if self.state == "COUNTDOWN":
            remaining = self.cfg["countdown_seconds"] - (now - self.countdown_start)
            if remaining <= 0:
                self.state = "CAPTURING"
                self.capture_deadline = now + self.cfg.get("capture_timeout_seconds", 10)
                self.shot_request = (self.session_id, observation.frame_id)
                self.hint = "사진을 저장하고 있어요"
            else:
                value = math.ceil(remaining)
                if value != self.last_audio_number:
                    self.last_audio_number = value
                    self.event("countdown", value=value)

    def expire_capture(self, now):
        if self.state == "CAPTURING" and self.capture_deadline is not None and now >= self.capture_deadline:
            self.interrupt("사진 저장 제한시간 초과. 저장 장치를 확인하고 초기화하세요", "ERROR")
            return True
        return False

    def complete_capture(self, token, photo, error=None, now=None):
        if token != self.session_id or self.state != "CAPTURING":
            return False
        if now is not None and self.expire_capture(now):
            return False
        self.shot_request = None
        self.capture_deadline = None
        if error:
            self.interrupt("사진 저장 실패: " + error, "ERROR")
        else:
            self.photo, self.state, self.hint = photo, "PREVIEW", "사진을 확인하세요"
            self.event("shutter")  # completion feedback, not exposure synchronization
        return True

    def snapshot(self):
        countdown = None
        if self.state == "COUNTDOWN":
            countdown = max(1, math.ceil(self.cfg["countdown_seconds"] - (self.last_tick - self.countdown_start)))
        return dict(state=self.state, mode=self.mode, session_id=self.session_id,
                    countdown=countdown,
                    pan=round(self.pan, 2), tilt=round(self.tilt, 2), lift=round(self.lift, 1),
                    locked=self.locked, drive=self.drive, estop=self.estop, connected=self.connected,
                    error_x=round(self.error_x, 3), error_y=round(self.error_y, 3), hint=self.hint,
                    photo=self.photo, print_image=self.print_image, print_status=self.print_status,
                    observation=asdict(self.observation) if self.observation else None,
                    events=self.events[-20:], simulation=self.simulation,
                    physical_motion_enabled=False, height_feedback="simulated" if self.simulation else "unavailable")
