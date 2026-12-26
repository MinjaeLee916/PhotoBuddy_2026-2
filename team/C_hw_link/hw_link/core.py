"""hw_link core: the HwLink class, its errors and the process-wide link.

Firmware ordering rules live here, so callers do not need to know them: wheels only
while locked, lift only while unlocked, no angle/lift command while the wheels are
enabled (the firmware keeps EN=1 for 300 ms after each DRIVE). Errors come as
HwRefused(code) / HwStopped / HwLinkLost. Everything is synchronous and blocking
(up to ~3.5 s for set_height): call it from a plain `def` route or a worker thread,
never directly inside `async def`.

Thread safety: every motion call runs under one lock, and the owner is checked
inside it, so a laptop command can never slip in after claim("auto"). stop() takes
no lock: it is sent at once even while set_height waits for the 1 s lock settle.

The serial protocol, immediate STOP and reconnect come from esp32_link.py (copied
from PhotoBuddy_2026-2 R22.3). FakeHW is the same code talking to sim_esp32.SimESP32,
so ordering mistakes fail the same way they would on the real board.
"""
import logging
import os
import threading
import time
from typing import Optional

from . import esp32_link
from .esp32_link import ESP32Controller, UNLOCKED_WARNING
from .hardware_profile import PROFILE
from .sim_esp32 import SimESP32

log = logging.getLogger("hw_link")

LEASE_S = 0.3          # firmware DRIVE_LEASE
KEEPALIVE_S = 0.1      # resend interval while a drive must continue
MAX_DRIVE_MS = 3000    # longest single drive(ms=...) request
SERVO_SETTLE_S = 0.3   # MG996R ~0.17 s/60 deg at 5 V; pan/tilt ACK is sent before the move ends
OWNERS = ("manual", "auto")


def drive_signs():
    """PB_DRIVE_SIGN="1,-1": per-wheel direction fix found in the first-power test (manual 9.1 step 6).
    The R22 lower drive is being redesigned (motor-shaft hubs), so a mirrored motor mount is likely."""
    raw = os.environ.get("PB_DRIVE_SIGN", "1,1").split(",")
    if len(raw) != 2 or any(v.strip() not in ("1", "-1") for v in raw):
        raise ValueError("PB_DRIVE_SIGN은 '1,1' 형식(각 1 또는 -1)")
    return int(raw[0]), int(raw[1])


_FIRMWARE_CODES = {
    "ERR_INTERLOCK": "interlock", "ERR_LOCK_REQUIRED": "lock_required", "ERR_BUSY": "busy",
    "ERR_REFERENCE_MISMATCH": "reference_mismatch", "ERR_UNKNOWN": "unknown",
    "ERR_REFERENCE_ARGS": "args", "ERR_DRIVE_ARGS": "args", "ERR_Z_ARGS": "args", "ERR_ANGLE_ARGS": "args",
}

# Manual 12/4 (power_loss.stop_mid_lift): the servos go limp on a board reset, so the
# carriage must be held BEFORE resetting; the pin may sit between slots.
PIN_OUT_ACTION = ("잠금 핀이 빠져 있을 수 있음: 보드를 리셋하기 전에 캐리지를 손으로 받치고, "
                  "핀을 가까운 슬롯 구멍에 끼운 뒤 그 슬롯으로 기준점 설정(reference)")
_ACTIONS = {
    "stopped": "잠금 핀이 슬롯 구멍에 들어가 있는지 확인한 뒤 그 슬롯으로 기준점 설정(reference)",
    "link_lost": "USB 케이블·ESP32 전원 확인 후 재연결(reconnect). 정지 상태는 유지된다",
    "reference_mismatch": "보드 위치와 고른 슬롯이 다름: 핀이 실제로 꽂힌 슬롯을 다시 확인",
    "not_owner": "자동 촬영 중에는 노트북 운전이 막힘. 촬영이 끝나면(claim('manual')) 다시 가능",
}


class HwError(RuntimeError):
    """Base class. `code` says what happened; `operator_action` says what a person must do."""
    code = "error"

    def __init__(self, message, code=None, pin_may_be_out=False):
        super().__init__(message)
        if code:
            self.code = code
        self.pin_may_be_out = pin_may_be_out

    @property
    def operator_action(self) -> Optional[str]:
        """What a person must do now (shown on A's screen and the drive page), or None."""
        if self.pin_may_be_out:
            return PIN_OUT_ACTION
        return _ACTIONS.get(self.code)

    def to_dict(self) -> dict:
        return {"error": str(self), "code": self.code, "pin_may_be_out": self.pin_may_be_out,
                "operator_action": self.operator_action}


class HwRefused(HwError):
    """Order, range or permission problem. Nothing moved (unless pin_may_be_out); the link stays up."""
    code = "refused"


class HwStopped(HwError):
    """Emergency stop is latched. Recover by seating the pin and calling reference(q)."""
    code = "stopped"


class HwLinkLost(HwError):
    """Serial link is gone or answered ambiguously. Call reconnect(); the STOP stays latched."""
    code = "link_lost"


class HwLink:
    """One robot. Build it with get_link() (or fake_link() in tests), not directly."""

    def __init__(self, controller: ESP32Controller, sim: Optional[SimESP32] = None):
        self._c = controller
        self.sim = sim
        self._scale = sim.speed if sim else 1.0   # fake clock may run faster in tests
        self._owner = "manual"
        self._lock = threading.Lock()             # one motion at a time; stop() never waits on it
        self._lease_until = 0.0
        self._last_error: Optional[dict] = None

    # --- info ------------------------------------------------------------
    @property
    def mode(self) -> str:
        return "fake" if self.sim else ("mock" if self._c.mock else "real")

    @property
    def owner(self) -> str:
        return self._owner

    def limits(self) -> dict:
        return {"z_slots_mm": list(PROFILE["reference"]["q_slots_mm"]),
                "pan_range": list(esp32_link.PAN_LIMITS), "tilt_range": list(esp32_link.TILT_LIMITS),
                "drive_pwm_max": PROFILE["lower_drive"]["drive_pwm_limit"],
                "drive_lease_ms": int(LEASE_S * 1000), "max_drive_ms": MAX_DRIVE_MS,
                "servo_settle_s": SERVO_SETTLE_S}

    def status(self) -> dict:
        """Board state for screens and logs. Never raises."""
        base = {"mode": self.mode, "owner": self._owner, "moving": self._lock.locked(),
                "last_error": self._last_error}
        try:
            st = self._c.status()
        except Exception as exc:
            return {**base, "connected": False, "error": str(exc), "power_off_safe": None}
        fw = st.get("firmware") or {}
        out = {**base, "connected": st["connected"], "referenced": bool(fw.get("ref")) if fw else None,
               "stopped": st["stop_latched"] or bool(fw.get("stop")), "lock": st["lock_state"],
               "busy_op": fw.get("op"), "driving": bool(fw.get("en")) if fw else None,
               "z_mm": fw.get("z_est", st["z_mm"]), "pan": fw.get("pan", st["pan_deg"]),
               "tilt": fw.get("tilt", st["tilt_deg"]), "position_kind": "commanded_estimate",
               "power_off_safe": st["power_off_safe"], "power_off_note": st["power_off_note"]}
        if self.sim:
            out["sim_pose"] = self.sim.snapshot()["pose"]
        return out

    # --- ownership: the laptop page drives only while the app has not claimed the robot ---
    def claim(self, owner: str) -> dict:
        """"auto" when a guest session starts (laptop driving is refused), "manual" when it ends.
        Changing owner stops the wheels first."""
        if owner not in OWNERS:
            raise self._fail(HwRefused(f"owner는 {OWNERS} 중 하나", "args"))
        with self._lock:
            if owner != self._owner:
                try:
                    self._wheels_off()
                except HwError:
                    pass  # stopped or link lost: the 300 ms firmware lease stops the wheels anyway,
                    #       and the hand-over must still happen (else the laptop stays locked out)
                log.info("owner %s -> %s", self._owner, owner)
                self._owner = owner
        return {"owner": owner}

    def _check_owner(self, owner):
        if owner != self._owner:
            raise self._fail(HwRefused(f"지금은 {self._owner} 모드라 {owner} 명령을 받지 않습니다", "not_owner"))

    # --- the five functions -------------------------------------------------
    def drive(self, left: int, right: int, ms: Optional[float] = None, owner: str = "auto") -> dict:
        """Wheel PWM -80..80 (integers). ms=None: one command, the firmware stops the wheels
        300 ms later unless called again. ms=500: keep driving 0.5 s, then stop (blocks)."""
        self._check_owner(owner)              # fast refusal without waiting for a running move
        lim = self.limits()["drive_pwm_max"]
        for v in (left, right):
            if isinstance(v, bool) or not isinstance(v, int) or abs(v) > lim:
                raise self._fail(HwRefused(f"PWM은 -{lim}~{lim} 정수", "args"))
        if ms is not None and (isinstance(ms, bool) or not isinstance(ms, (int, float))
                               or not 0 < ms <= MAX_DRIVE_MS):
            raise self._fail(HwRefused(f"ms는 0~{MAX_DRIVE_MS}", "args"))
        with self._lock:
            self._check_owner(owner)          # authoritative: claim() may have run meanwhile
            if ms is None:
                return self._send_drive(left, right)
            log.info("drive %d %d for %s ms", left, right, ms)
            end = time.monotonic() + ms / 1000 / self._scale
            sent = 0
            try:
                while True:
                    self._send_drive(left, right); sent += 1
                    left_s = end - time.monotonic()
                    if left_s <= 0:
                        break
                    time.sleep(min(KEEPALIVE_S / self._scale, left_s))
            finally:
                if not self._c._stop_latched:
                    try:
                        self._send_drive(0, 0)
                    except HwError:
                        pass  # the firmware lease stops the wheels anyway
            return {"left": left, "right": right, "ms": ms, "commands": sent}

    def stop(self) -> dict:
        """EMERGENCY stop: wheels, lift and lock moves abort; the board needs reference(q) afterwards.
        To stop only the wheels, call drive(0, 0)."""
        log.warning("STOP requested")
        self._lease_until = 0.0
        return self._call(self._c.stop)

    def set_height(self, mm: int, owner: str = "auto") -> dict:
        """Carriage to slot `mm` (one of limits()['z_slots_mm']): wheels off -> UNLOCK -> Z -> LOCK.
        Takes ~2-3.5 s. Call once per shot type, not inside a framing loop.
        Already locked in that slot: returns at once with skipped=True (the pin stays in)."""
        self._check_owner(owner)
        if isinstance(mm, bool) or mm not in self.limits()["z_slots_mm"]:  # False == 0 in Python
            raise self._fail(HwRefused(f"높이는 {self.limits()['z_slots_mm']} 중 하나", "args"))
        t0 = time.monotonic()
        with self._lock:
            self._check_owner(owner)
            log.info("set_height %s mm", mm)
            self._wheels_off()
            r = self._call(self._c.set_height_mm, float(mm))
        took = round((time.monotonic() - t0) * self._scale, 2)
        log.info("height %s mm in %.2f s%s", r["z_mm"], took, " (already there)" if r.get("skipped") else "")
        return {"z_mm": r["z_mm"], "took_s": took, "skipped": bool(r.get("skipped"))}

    def pan_tilt(self, pan: float, tilt: float, owner: str = "auto", settle: bool = True) -> dict:
        """Absolute head angles (pan -45..45, tilt -20..30 deg). Returns after the servos
        have had SERVO_SETTLE_S to arrive (settle=False returns at the ACK)."""
        self._check_owner(owner)
        (plo, phi), (tlo, thi) = esp32_link.PAN_LIMITS, esp32_link.TILT_LIMITS
        for v, lo, hi, name in ((pan, plo, phi, "pan"), (tilt, tlo, thi, "tilt")):
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
                raise self._fail(HwRefused(f"{name}은 {lo}~{hi}도", "args"))
        with self._lock:
            self._check_owner(owner)
            self._wheels_off()
            p, t = self._call(self._c.move_pan_tilt, pan - self._c.pan_deg, tilt - self._c.tilt_deg)
        if settle:
            time.sleep(SERVO_SETTLE_S / self._scale)
        return {"pan": p, "tilt": t}

    # --- operator -------------------------------------------------------------
    def reference(self, slot_mm: int) -> dict:
        """Operator: the pin is seated by hand in slot q (power-on, or after a STOP)."""
        if isinstance(slot_mm, bool) or slot_mm not in self.limits()["z_slots_mm"]:
            raise self._fail(HwRefused(f"기준점은 {self.limits()['z_slots_mm']} 중 하나", "args"))
        with self._lock:
            log.info("reference %s mm", slot_mm)
            r = self._call(self._c.reference, float(slot_mm))
        self._last_error = None
        return r

    def lock(self) -> dict:
        """Re-seat the pin at the current slot after a failed height change (not after a STOP)."""
        with self._lock:
            return self._call(self._c.lock)

    def reconnect(self) -> dict:
        log.warning("reconnect")
        return self._call(self._c.reconnect)

    def close(self):
        self._c.close()

    # --- internals -------------------------------------------------------------
    def _send_drive(self, left, right):
        try:
            sl, sr = drive_signs()
        except ValueError as exc:  # PB_DRIVE_SIGN typo: a refusal, not a raw 500
            raise self._fail(HwRefused(str(exc), "args")) from exc
        r = self._call(self._c.drive, left * sl, right * sr)
        self._lease_until = time.monotonic() + LEASE_S / self._scale if (left or right) else 0.0
        return r

    def _wheels_off(self):
        """The firmware refuses LOCK/UNLOCK/Z/PAN/TILT while EN=1 (300 ms after a DRIVE)."""
        if time.monotonic() < self._lease_until:
            self._send_drive(0, 0)

    def _fail(self, err: HwError) -> HwError:
        self._last_error = err.to_dict()
        log.warning("%s: %s", err.code, err)
        return err

    def _call(self, fn, *args):
        try:
            return fn(*args)
        except ValueError as exc:
            raise self._fail(HwRefused(str(exc), "args")) from exc
        except RuntimeError as exc:
            raise self._fail(self._classify(exc)) from exc

    def _classify(self, exc):
        pin_out = UNLOCKED_WARNING in str(exc)
        e = exc
        while e is not None:
            code = getattr(e, "code", None)
            if code == "ERR_STOPPED":
                return HwStopped(str(exc), pin_may_be_out=pin_out)
            if code in _FIRMWARE_CODES:
                return HwRefused(str(exc), _FIRMWARE_CODES[code], pin_out)
            e = e.__cause__
        if not self._c.connected and not self._c.mock:
            return HwLinkLost(str(exc), pin_may_be_out=pin_out)
        if self._c._stop_latched:
            return HwStopped(str(exc), pin_may_be_out=pin_out)
        return HwRefused(str(exc), "blocked", pin_out)


def fake_link(speed: float = 1.0, reference_mm: Optional[int] = 100) -> HwLink:
    """FakeHW: the real hw_link code against a simulated R21.4 board.
    reference_mm=None starts like a freshly powered board (nothing moves until reference)."""
    sim = SimESP32(speed=speed)
    link = HwLink(ESP32Controller(transport=sim), sim)
    if reference_mm is not None:
        link.reference(reference_mm)
    return link


_link = None
_link_lock = threading.Lock()


def get_link() -> HwLink:
    """One link per process (the serial port can be opened only once).
    PB_HW=fake (default) | real. Fake options: PB_FAKE_REFERENCE=100|none, PB_FAKE_SPEED=1."""
    global _link
    with _link_lock:
        if _link is None:
            mode = os.environ.get("PB_HW", "fake").strip().lower()
            if mode == "fake":
                ref = os.environ.get("PB_FAKE_REFERENCE", "100")
                speed = float(os.environ.get("PB_FAKE_SPEED", "1"))
                _link = fake_link(speed=speed, reference_mm=None if ref.lower() == "none" else int(ref))
            elif mode == "real":
                _link = HwLink(ESP32Controller())
            else:
                raise ValueError("PB_HW는 fake 또는 real")
            log.info("hw_link %s mode", _link.mode)
        return _link


def close_link():
    """Close the process-wide link (app shutdown, CLI exit). The next get_link() opens a new one."""
    global _link
    with _link_lock:
        if _link is not None:
            _link.close()
        _link = None


_reset_for_tests = close_link
