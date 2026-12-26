"""Simulated ESP32 running the R21.4 firmware logic (the brain of FakeHW).

A line-by-line Python port of handleLine()/service() in
esp32_firmware/photobuddy_r21/photobuddy_r21.ino, exposed as a serial-like object
(write/readline/reset_input_buffer/flush/close) so hw_link talks to it through the
same esp32_link code it uses for the real board. Interlocks, error codes, the 300 ms
drive lease, the 1000 ms lock settle and the 2 deg/15 ms lift ramp are reproduced;
`speed` > 1 runs the clock faster for tests.

The pose (x, y, heading) is a made-up kinematic estimate for UI/state-machine work
(VMAX_MPS and TRACK_M are placeholders, not measurements). Like the real firmware,
nothing here senses the pin, the servo power or the actual carriage height.
"""
import math
import threading
import time

LOCK_DEG, FREE_DEG = 10.0, 170.0
LOCK_SETTLE_MS, DRIVE_LEASE_MS, MOTION_TIMEOUT_MS = 1000, 300, 2000
MM_PER_RAD, LIFT_DEG_AT_Q0, LIFT_DIR = 80.0, 10.0, 1.0
Q_MAX, Q_PITCH, REF_MATCH_DEG = 200.0, 25.0, 0.5
LOCK_UNKNOWN, LOCK_ENGAGED, LOCK_FREE = 0, 1, 2
TICK_MS = 5
VMAX_MPS = 0.25   # placeholder wheel speed at PWM 80
TRACK_M = 0.38    # wheel spacing from the R22 CAD (lower drive is being redesigned)


def lift_angle(q):
    return LIFT_DEG_AT_Q0 + LIFT_DIR * q / MM_PER_RAD * 180.0 / math.pi


class SimESP32:
    def __init__(self, speed=1.0):
        self.speed = float(speed)
        self._t0 = time.monotonic()
        self._now = 0  # simulated ms already processed
        self.cv = threading.Condition()
        self.out = []
        self.log = []  # (sim ms, line received)
        # firmware globals
        self.referenced = self.stopped = self.enabled = False
        self.lift_driven = False
        self.lift_deg, self.z_estimate, self.pan, self.tilt, self.target_z = LIFT_DEG_AT_Q0, 0.0, 0.0, 0.0, 0.0
        self.lock_state = LOCK_UNKNOWN
        self.op = 0
        self.op_at = self.last_step = self.last_drive = 0
        self.pwm = (0, 0)
        self.pose = {"x_m": 0.0, "y_m": 0.0, "heading_deg": 0.0}
        self.closed = False
        self._emit("READY_R21_4")  # boot banner (flushed by the host on connect)

    # --- clock -------------------------------------------------------------
    def _millis(self):
        return int((time.monotonic() - self._t0) * 1000 * self.speed)

    def _advance(self):
        target = self._millis()
        while self._now < target:
            step = min(TICK_MS, target - self._now)
            self._integrate_pose(step)
            self._now += step
            self._service()

    def _integrate_pose(self, dt_ms):
        if not self.enabled:
            return
        vl, vr = (p / 80.0 * VMAX_MPS for p in self.pwm)
        v, w = (vl + vr) / 2, (vr - vl) / TRACK_M
        h = math.radians(self.pose["heading_deg"])
        dt = dt_ms / 1000.0
        self.pose["x_m"] += v * math.cos(h) * dt
        self.pose["y_m"] += v * math.sin(h) * dt
        self.pose["heading_deg"] = (self.pose["heading_deg"] + math.degrees(w * dt)) % 360

    def _emit(self, line):
        self.out.append(line)

    # --- firmware port -----------------------------------------------------
    def _zero_drive(self):
        self.enabled = False
        self.pwm = (0, 0)

    def _halt(self):
        self._zero_drive()
        self.stopped = True
        self.referenced = False
        if self.op:
            if self.op != 3:
                self.lock_state = LOCK_UNKNOWN
            self.op = 0
            self._emit("ERR_ABORTED")

    @staticmethod
    def _numeric(text):
        try:
            a = float(text)
        except ValueError:
            return None
        # strtof: leading whitespace allowed, nothing may follow the number
        return a if math.isfinite(a) and text and not text[-1].isspace() else None

    @staticmethod
    def _slot(a):
        return 0 <= a <= Q_MAX and abs(a / Q_PITCH - round(a / Q_PITCH)) <= .001

    def _handle(self, line):
        now = self._now
        if line == "STOP":
            self._halt(); self._emit("OK_STOP"); return
        if line == "STATUS":
            self._emit("STATUS PAN=%.1f TILT=%.1f Z_EST=%.1f EN=%d REF=%d STOP=%d OP=%d LOCK=%d" % (
                self.pan, self.tilt, self.z_estimate, self.enabled, self.referenced, self.stopped, self.op, self.lock_state))
            return
        if self.op:
            self._emit("ERR_BUSY"); return
        if line.startswith("REFERENCE") and (len(line) == 9 or line[9] == " "):
            a = self._numeric(line[10:]) if len(line) > 9 else None
            if len(line) == 9 or a is None or not self._slot(a):
                self._emit("ERR_REFERENCE_ARGS"); return
            if self.lift_driven and abs(lift_angle(a) - self.lift_deg) > REF_MATCH_DEG:
                self._emit("ERR_REFERENCE_MISMATCH"); return
            self._zero_drive()
            self.z_estimate = self.target_z = a
            self.lift_deg = lift_angle(a); self.lift_driven = True
            self.lock_state = LOCK_UNKNOWN
            self.stopped = False; self.referenced = False
            self.op, self.op_at = 4, now
            return
        if self.stopped:
            self._emit("ERR_STOPPED"); return
        if line in ("LOCK", "UNLOCK"):
            if not self.referenced or self.enabled:
                self._emit("ERR_INTERLOCK"); return
            self.op, self.op_at = (1 if line == "UNLOCK" else 2), now
            self.lock_state = LOCK_UNKNOWN
            return
        if line.startswith("DRIVE "):
            parts = line[6:].split(" ")
            try:
                if len(parts) != 2 or any(p != p.strip() or not p for p in parts):
                    raise ValueError
                l, r = int(parts[0]), int(parts[1])
            except ValueError:
                self._emit("ERR_DRIVE_ARGS"); return
            if abs(l) > 80 or abs(r) > 80:
                self._emit("ERR_DRIVE_ARGS"); return
            if not self.referenced or self.lock_state != LOCK_ENGAGED:
                self._zero_drive(); self._emit("ERR_LOCK_REQUIRED"); return
            self._zero_drive()
            self.pwm = (l, r); self.enabled = bool(l or r)
            self.last_drive = now
            self._emit("OK_DRIVE"); return
        if line.startswith("Z "):
            a = self._numeric(line[2:])
            if a is None or not self._slot(a):
                self._emit("ERR_Z_ARGS"); return
            if not self.referenced or self.lock_state != LOCK_FREE or self.enabled:
                self._emit("ERR_INTERLOCK"); return
            self.target_z = a; self.op = 3; self.op_at = self.last_step = now
            return
        if line.startswith("PAN ") or line.startswith("TILT "):
            p = line[0] == "P"
            a = self._numeric(line[4 if p else 5:])
            lo, hi = (-45, 45) if p else (-20, 30)
            if a is None or a < lo or a > hi or self.enabled:
                self._emit("ERR_ANGLE_ARGS"); return
            if p:
                self.pan = a; self._emit("OK_PAN")
            else:
                self.tilt = a; self._emit("OK_TILT")
            return
        self._emit("ERR_UNKNOWN")

    def _service(self):
        now = self._now
        if self.enabled and (now - self.last_drive >= DRIVE_LEASE_MS or self.lock_state != LOCK_ENGAGED):
            self._zero_drive()
        if not self.op:
            return
        if now - self.op_at > MOTION_TIMEOUT_MS:
            self._halt(); return
        if self.op in (1, 2, 4):
            if now - self.op_at >= LOCK_SETTLE_MS:
                self.lock_state = LOCK_FREE if self.op == 1 else LOCK_ENGAGED
                if self.op == 4:
                    self.referenced = True; self._emit("OK_REFERENCE")
                else:
                    self._emit("OK_UNLOCK" if self.op == 1 else "OK_LOCK")
                self.op = 0
            return
        if self.lock_state != LOCK_FREE:
            self._halt(); return
        target = lift_angle(self.target_z)
        if now - self.last_step >= 15:
            self.last_step = now
            diff = target - self.lift_deg
            if abs(diff) <= .2:
                self.lift_deg = target; self.z_estimate = self.target_z; self.op = 0
                self._emit("OK_Z"); return
            self.lift_deg += max(-2.0, min(2.0, diff))

    # --- serial-like interface used by esp32_link ---------------------------
    def reset_input_buffer(self):
        with self.cv:
            self._advance()
            self.out.clear()

    def write(self, data):
        with self.cv:
            self._advance()
            for line in data.decode("ascii").splitlines():
                self.log.append((self._now, line))
                if len(line) >= 80:
                    self._halt(); self._emit("ERR_LINE_LENGTH")
                elif line:
                    self._handle(line)
            self.cv.notify_all()
        return len(data)

    def flush(self):
        pass

    def readline(self, timeout=2.5):
        deadline = time.monotonic() + timeout
        with self.cv:
            while True:
                self._advance()
                if self.out:
                    return (self.out.pop(0) + "\n").encode("ascii")
                if time.monotonic() >= deadline:
                    return b""
                self.cv.wait(0.002)

    def close(self):
        self.closed = True

    def snapshot(self):
        with self.cv:
            self._advance()
            return {"pose": dict(self.pose), "pwm": self.pwm, "enabled": self.enabled,
                    "lift_deg": round(self.lift_deg, 2), "op": self.op, "lock_state": self.lock_state}
