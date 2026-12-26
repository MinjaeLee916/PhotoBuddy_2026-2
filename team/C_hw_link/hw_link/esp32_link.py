"""[hw_link vendored copy of PhotoBuddy_2026-2 booth/esp32_link.py @ R22.3 acfdbdb]
Changes: transport= injection for the simulated ESP32 (FakeHW), simulated links skip the
real-hardware env gates, _FirmwareRejected carries the firmware code, no port is opened at import,
close() keeps the reference (STOP only mid-motion), set_height_mm skips an already locked slot
and a refused UNLOCK carries no pin-out warning.

ESP32 serial link for hardware R22 (R21.4 firmware: no switches, timed lock confirmation).

Line protocol (115200 bps, one command -> one ACK line):
  PAN/TILT/Z/LOCK/UNLOCK/REFERENCE/DRIVE/STOP/STATUS, see docs/hardware-current.

ACKs are not physical settling feedback. R22 has no lock return spring: while
the pin is out, a power loss lets the carriage drop, so power may be removed
only when STATUS reports LOCK=1 and OP=0 (power_off_assessment).

[Gemini R22 Patch]
- Deterministic firmware rejections (ERR_INTERLOCK, ERR_STOPPED, ERR_BUSY,
  ERR_LOCK_REQUIRED, ERR_*_ARGS, ERR_UNKNOWN) keep the serial link open instead
  of permanently disconnecting the controller.
- Added reconnect() for operator recovery after a genuine link drop.
- Added _sync_from_board() on connect to sync pan/tilt/z/stop_latched from STATUS.
- move_pan_tilt() sends only axes with non-zero delta, pre-checks axis approval
  before moving either axis, and re-checks _stop_latched between PAN and TILT.
"""
from .hardware_profile import require_axis, snapshot as hardware_snapshot
import math
import glob
import os
import threading
import time
from typing import Optional

PAN_LIMITS = (-45.0, 45.0)   # head limits enforced on the host; firmware checks the same range
TILT_LIMITS = (-20.0, 30.0)

# Single-line deterministic firmware refusals: nothing moved and the serial
# stream remains synchronized, so the transport must NOT be closed.
DETERMINISTIC_FIRMWARE_ERRORS = frozenset((
    "ERR_REFERENCE_MISMATCH",
    "ERR_REFERENCE_ARGS",
    "ERR_INTERLOCK",
    "ERR_STOPPED",
    "ERR_BUSY",
    "ERR_LOCK_REQUIRED",
    "ERR_DRIVE_ARGS",
    "ERR_Z_ARGS",
    "ERR_ANGLE_ARGS",
    "ERR_UNKNOWN",
))


class _StoppedDuringExchange(RuntimeError):
    """The command was interrupted by a STOP; the serial stream is still in sync."""


class _FirmwareRejected(RuntimeError):
    """Firmware refused the command and nothing moved; the serial stream is in sync."""

    def __init__(self, message, code=None):
        super().__init__(message)
        self.code = code


LOCK_STATES = {0: "unknown", 1: "engaged", 2: "free"}
# hw_link: booth URLs (/api/hw/...) removed; the operator step is HwError.operator_action.
UNLOCKED_WARNING = "잠금 핀이 빠져 있을 수 있습니다(R22는 복귀 스프링 없음). 전원을 끄지 마세요"


def parse_status(raw):
    """Parse 'STATUS PAN=.. TILT=.. Z_EST=.. EN=.. REF=.. STOP=.. OP=.. LOCK=..' or return None."""
    if not isinstance(raw, str) or not raw.startswith("STATUS "):
        return None
    fields = {}
    expected = {"pan", "tilt", "z_est", "en", "ref", "stop", "op", "lock"}
    for item in raw[7:].split():
        key, sep, value = item.partition("=")
        key = key.lower()
        if not sep or key not in expected or key in fields:
            return None
        try:
            if key in {"pan", "tilt", "z_est"}:
                n = float(value)
                if not math.isfinite(n):
                    return None
            else:
                n = int(value)
        except (ValueError, OverflowError):
            return None
        fields[key] = n
    if set(fields) != expected:
        return None
    if (any(fields[k] not in (0, 1) for k in ("en", "ref", "stop")) or
            fields["op"] not in range(5) or fields["lock"] not in LOCK_STATES or
            not PAN_LIMITS[0] <= fields["pan"] <= PAN_LIMITS[1] or
            not TILT_LIMITS[0] <= fields["tilt"] <= TILT_LIMITS[1] or
            not 0 <= fields["z_est"] <= 200):
        return None
    return fields


def power_off_assessment(fields):
    """R22 power-off rule from parsed STATUS: safe only when locked and idle."""
    if fields is None:
        return None, "펌웨어 상태를 읽지 못함 — 전원 차단 가능 여부 모름"
    if fields["lock"] == 1 and fields["op"] == 0 and fields["en"] == 0:
        return True, "잠금 지령 완료·동작 없음·모터 꺼짐 — 핀을 눈으로 확인한 뒤 전원 차단"
    if fields["en"]:
        return False, "주행 모터 활성(EN=1) — 정지와 핀 체결을 확인하세요"
    if fields["op"]:
        return False, "펌웨어 동작 중 — 끝날 때까지 전원 유지"
    if fields["lock"] == 2:
        return False, "잠금 풀림(LOCK=2) — 전원을 끄면 캐리지가 내려갈 수 있음"
    return False, "잠금 상태 모름(LOCK=0) — 핀을 눈으로 확인하고 REFERENCE/LOCK 후 차단"


class ESP32Controller:
    """명시 mock과 실물 연결 실패를 구분하는 시리얼 래퍼."""

    def __init__(self, port: Optional[str] = None, baud: int = 115200, transport=None):
        # transport: a serial-like object (the simulated ESP32). Simulated links skip the
        # real-hardware gates (PB_HW_ENABLED, PB_VERIFIED_AXES, PB_LIFT_CALIBRATED).
        self._transport = transport
        self.simulated = transport is not None
        self.port_cfg = "sim" if transport is not None else (port or os.environ.get("PB_ESP32_PORT", "auto"))
        self.baud = baud
        self._lock = threading.RLock()        # one command/ACK exchange at a time
        self._write_lock = threading.Lock()   # serial writes; STOP may cut in mid-exchange
        self._exchange_active = False         # guarded by _write_lock
        self._inflight_stops = 0              # STOPs written during the active exchange
        self._motion_lock = threading.Lock()
        self._state_lock = threading.Lock()
        self._stop_generation = 0
        self._stop_latched = False
        self.mock = self.port_cfg == "mock"
        self._ser = None
        self.connected = False
        self.pan_deg = 0.0
        self.tilt_deg = 0.0
        self.z_mm = 0.0
        self._connect()

    def _find_port(self) -> Optional[str]:
        if self.port_cfg == "mock":
            return None
        if self.port_cfg != "auto":
            return self.port_cfg if os.path.exists(self.port_cfg) else None
        for pattern in ("/dev/serial/by-id/*CH9102*", "/dev/serial/by-id/*USB*", "/dev/ttyUSB*", "/dev/ttyACM*"):
            found = sorted(glob.glob(pattern))
            if found:
                return found[0]
        return None

    def _connect(self):
        if self._transport is not None:
            self._ser = self._transport
            self.connected = True
            if not self._sync_from_board():
                self._ser = None
                self.connected = False
                self._stop_latched = True
            return
        port = self._find_port()
        if not port:
            print("[esp32] mock" if self.mock else "[esp32] 장치 미연결 — 구동 차단")
            return
        try:
            import serial
            ser = serial.Serial()
            ser.port = port
            ser.baudrate = self.baud
            ser.write_timeout = 1.0
            ser.timeout = 2.5  # UNLOCK/LOCK/Z 응답 제한시간
            ser.dtr = False    # 연결 시 ESP32 자동 리셋 방지
            ser.rts = False
            ser.open()
            time.sleep(0.35)
            ser.reset_input_buffer()  # R21 부팅 배너 비우기
            self._ser = ser
            self.connected = True
            print(f"[esp32] 연결됨: {port} @ {self.baud} bps")
            if not self._sync_from_board():
                raise RuntimeError("초기 STATUS 검증 실패 — 구동 차단")
        except Exception as e:
            print(f"[esp32] 연결 실패({e}) — 실물 구동 차단")
            if self._ser is not None:
                try: self._ser.close()
                except Exception: pass
            self._ser = None
            self.connected = False
            self._stop_latched = True

    def _sync_from_board(self) -> bool:
        """Query STATUS right after connecting so host coordinates match an already-powered board."""
        if not self.connected or self._ser is None:
            return False
        try:
            raw = self.send("STATUS")
        except Exception as exc:
            print(f"[esp32] 초기 STATUS 동기화 생략({exc})")
            return False
        fields = parse_status(raw)
        if not fields:
            return False
        with self._state_lock:
            if "pan" in fields:
                self.pan_deg = float(fields["pan"])
            if "tilt" in fields:
                self.tilt_deg = float(fields["tilt"])
            if "z_est" in fields:
                self.z_mm = float(fields["z_est"])
            # Board status must never release an operator STOP. Only REFERENCE may do so.
            self._stop_latched = self._stop_latched or bool(fields["stop"])
        return True

    def reconnect(self) -> dict:
        """Close any stale serial handle and attempt to reconnect cleanly."""
        # Stop the old board before waiting on an ongoing motion exchange.
        # Reconnect never issues REFERENCE, so it cannot silently resume a stopped run.
        try:
            self.stop()
        except RuntimeError:
            pass  # The link may already be absent; stop again on the new link below.
        with self._motion_lock:
            with self._lock:
                with self._write_lock:
                    self._exchange_active = False
                    self._inflight_stops = 0
                    if self._ser is not None:
                        try:
                            self._ser.close()
                        except Exception:
                            pass
                    self._ser = None
                    self.connected = False
                self._connect()
                if self.connected:
                    try:
                        self.send("STOP")
                        if not self._sync_from_board():
                            raise RuntimeError("재연결 STATUS 검증 실패")
                    except RuntimeError:
                        if self._ser is not None:
                            self._ser.close()
                        self._ser = None
                        self.connected = False
                        raise
        return {"connected": self.connected, "mock": self.mock,
                "pan_deg": self.pan_deg, "tilt_deg": self.tilt_deg,
                "z_mm": self.z_mm, "stop_latched": self._stop_latched}

    def send(self, cmd: str) -> str:
        if cmd not in ("STATUS", "STOP") and not self.mock and not self.simulated and os.environ.get("PB_HW_ENABLED") != "1":
            raise RuntimeError("실물 제어 비활성")
        if not self.mock and not self.simulated and cmd not in ("STATUS", "STOP"):
            require_axis(cmd)
        expected = "OK_" + cmd.split()[0]
        with self._state_lock:
            generation = self._stop_generation
        with self._lock:
            if self.mock and not self.connected:
                return "MOCK_" + expected
            if not self.connected or self._ser is None:
                raise RuntimeError("ESP32 미연결")
            ser = self._ser
            try:
                ser.reset_input_buffer()
                with self._write_lock:
                    # A queued command must not run after STOP, even if firmware would
                    # accept REFERENCE and clear its stopped flag.
                    with self._state_lock:
                        if cmd not in ("STOP", "STATUS") and (
                                generation != self._stop_generation or
                                (self._stop_latched and not cmd.startswith("REFERENCE "))):
                            raise _StoppedDuringExchange("정지 후 명령 차단 — 기준점 재설정 필요")
                    ser.write((cmd.strip() + "\n").encode("ascii"))
                    ser.flush()
                    self._exchange_active = True
                response = self._readline(ser)
                with self._write_lock:
                    self._exchange_active = False
                    stops, self._inflight_stops = self._inflight_stops, 0
                if stops:
                    # A STOP was written while we waited. Firmware order is
                    # <our reply or ERR_ABORTED> ... OK_STOP (one per STOP).
                    # Consume them here so no later command reads a stale OK_STOP.
                    self._drain_stop_acks(ser, stops, first=response)
                    if response != expected:
                        raise _StoppedDuringExchange("명령 처리 중 정지됨: " + repr(response))
                    return response
                if response == "ERR_REFERENCE_MISMATCH":
                    # Definite firmware rejection, nothing moved: transport stays valid.
                    raise _FirmwareRejected(
                        "리프트 서보가 이미 다른 위치를 유지 중이라 기준점을 거부했습니다 — "
                        "현재 슬롯만 재기준 가능, 다른 슬롯은 보드 리셋 후 손으로 핀을 꽂고 다시 시도하세요",
                        code=response)
                if response in DETERMINISTIC_FIRMWARE_ERRORS:
                    # Definite firmware rejection (single-line reply, nothing moved): keep transport open.
                    raise _FirmwareRejected(f"펌웨어가 명령을 거부함({response}) — 연결 유지", code=response)
                valid = parse_status(response) is not None if cmd == "STATUS" else response == expected
                if not valid:
                    raise RuntimeError("ESP32 응답 불일치 또는 시간 초과: " + repr(response))
                return response
            except (_StoppedDuringExchange, _FirmwareRejected):
                raise
            except Exception as exc:
                # Close ambiguous transport; delayed ACK must not acknowledge another move.
                with self._write_lock:
                    self._exchange_active = False
                    self._inflight_stops = 0
                    self.connected = False
                    try: ser.close()
                    except Exception: pass
                    self._ser = None
                raise RuntimeError(str(exc)) from exc

    @staticmethod
    def _readline(ser) -> str:
        return ser.readline().decode("ascii", errors="strict").strip()

    def _drain_stop_acks(self, ser, stops, first):
        seen = 1 if first == "OK_STOP" else 0
        while seen < stops:
            line = self._readline(ser)
            if not line:
                raise RuntimeError("STOP 응답 시간 초과")
            if line == "OK_STOP":
                seen += 1

    @staticmethod
    def _number(value, low, high):
        if isinstance(value,bool): raise ValueError("숫자 필요")
        n=float(value)
        if not math.isfinite(n) or not low <= n <= high: raise ValueError("범위 밖 숫자")
        return n

    def move_pan_tilt(self, d_pan, d_tilt):
        with self._motion_lock:
            dp = self._number(d_pan, -90, 90)
            dt = self._number(d_tilt, -50, 50)
            p = self._number(self.pan_deg + dp, *PAN_LIMITS)
            t = self._number(self.tilt_deg + dt, *TILT_LIMITS)
            if self._stop_latched:
                raise RuntimeError("정지 후 재시작 필요")
            send_pan = dp != 0.0
            send_tilt = dt != 0.0
            # Pre-check both requested axes before moving either one so single-axis
            # bench tests (PB_VERIFIED_AXES=pan or tilt) work cleanly and partial moves
            # never happen when the second axis is unverified.
            if not self.mock and not self.simulated:
                if send_pan:
                    require_axis(f"PAN {p:.1f}")
                if send_tilt:
                    require_axis(f"TILT {t:.1f}")
            if send_pan:
                self.send(f"PAN {p:.1f}")
                self.pan_deg = p
            if send_tilt:
                if self._stop_latched:
                    raise RuntimeError("정지 후 재시작 필요")
                self.send(f"TILT {t:.1f}")
                self.tilt_deg = t
            return self.pan_deg, self.tilt_deg

    def reference(self, slot_mm):
        """Reference the explicitly selected, manually occupied slot.

        The ACK means the firmware commanded and waited; it does not sense a pin.
        A STOP arriving during the exchange must remain latched.
        """
        q = self._number(slot_mm, 0, 200)
        if q % 25:
            raise ValueError("잠금 슬롯 25mm 단위 필요")
        with self._motion_lock:
            with self._state_lock:
                stop_generation = self._stop_generation
            self.send(f"REFERENCE {q:.0f}")
            with self._state_lock:
                if self._stop_generation != stop_generation:
                    raise RuntimeError("기준점 처리 중 정지됨 — 수동 위치를 다시 확인하세요")
                self.z_mm = q
                self._stop_latched = False
            return {"z_mm": q, "position_kind": "operator_reference"}

    def set_height_mm(self, target_mm):
        target=self._number(target_mm,0,200)
        if target % 25: raise ValueError("잠금 슬롯 25mm 단위 필요")
        if not self.simulated and os.environ.get("PB_LIFT_CALIBRATED") != "1":
            raise RuntimeError("승강 실측·낙하 제한 검증 후 PB_LIFT_CALIBRATED=1 필요")
        if not self.mock and not self.simulated:
            for cmd in ("UNLOCK", f"Z {target:.1f}", "LOCK"):
                require_axis(cmd)  # refuse before the pin is pulled, not halfway through
        with self._motion_lock:
            if self._stop_latched: raise RuntimeError("정지 후 재시작 필요")
            fields = parse_status(self.send("STATUS"))
            if (fields and fields["ref"] == 1 and fields["stop"] == 0 and fields["op"] == 0
                    and fields["lock"] == 1 and abs(fields["z_est"] - target) < 0.5):
                # Already locked in this slot: pulling the pin would only open the no-spring drop window.
                self.z_mm = target
                return {"z_mm": target, "skipped": True, "position_kind": "commanded_estimate"}
            try:
                r_unlock=self.send("UNLOCK")
            except _FirmwareRejected:
                raise  # the board refused UNLOCK: the pin never moved, so no pin-out warning
            except Exception as exc:
                raise RuntimeError(f"{exc} — {UNLOCKED_WARNING}") from exc
            try:
                if self._stop_latched: raise RuntimeError("정지됨")
                r_z=self.send(f"Z {target:.1f}")
                self.z_mm=target  # commanded estimate, never an encoder measurement
                if self._stop_latched: raise RuntimeError("정지됨")
                r_lock=self.send("LOCK")
            except Exception as exc:
                raise RuntimeError(f"{exc} — {UNLOCKED_WARNING}") from exc
            return {"z_mm":self.z_mm,"unlock":r_unlock,"z":r_z,"lock":r_lock,
                    "position_kind":"commanded_estimate"}

    def lock(self):
        """Re-engage the pin at the current slot (e.g. after a failed height change).

        The firmware refuses unless referenced, idle and not stopped; after a STOP
        use REFERENCE <current slot> instead. OK_LOCK is a timed wait, not sensing.
        """
        with self._motion_lock:
            if self._stop_latched:
                raise RuntimeError("정지 후에는 LOCK 대신 현재 슬롯으로 REFERENCE 하세요")
            return {"resp": self.send("LOCK"), "confirmation": "timed_not_sensed"}

    def drive(self,left_pwm,right_pwm):
        lv=self._number(left_pwm,-80,80);rv=self._number(right_pwm,-80,80)
        if lv != int(lv) or rv != int(rv): raise ValueError("정수 PWM 필요")
        if self._stop_latched: raise RuntimeError("정지 후 재시작 필요")
        return {"left":int(lv),"right":int(rv),"resp":self.send(f"DRIVE {int(lv)} {int(rv)}"),
                "lease_ms":300}

    def stop(self):
        """Latch STOP and put it on the wire immediately.

        If another command is waiting for its ACK (LOCK/UNLOCK/REFERENCE wait
        LOCK_SETTLE_MS, Z up to ~1 s), STOP is written without waiting for that
        exchange; the waiting sender consumes the firmware's OK_STOP.
        """
        with self._state_lock:
            self._stop_generation += 1
            self._stop_latched = True
        with self._write_lock:
            if self._exchange_active and self._ser is not None:
                try:
                    self._ser.write(b"STOP\n")
                    self._ser.flush()
                    self._inflight_stops += 1
                    return {"resp": "STOP_SENT", "delivery": "interrupted_inflight_command"}
                except Exception:
                    pass  # fall back to a normal exchange, which reports the failure
        return {"resp":self.send("STOP")}

    def status(self):
        raw=self.send("STATUS") if self.connected or self.mock else "DISCONNECTED"
        fields=parse_status(raw)
        safe,note=power_off_assessment(fields)
        return {"connected":self.connected,"mock":self.mock,"pan_deg":self.pan_deg,
                "tilt_deg":self.tilt_deg,"z_mm":self.z_mm,"position_kind":"commanded_estimate",
                "raw":raw,"firmware":fields,
                "lock_state":LOCK_STATES[fields["lock"]] if fields else None,
                "power_off_safe":safe,"power_off_note":note,
                "stop_latched":self._stop_latched,"hardware_profile":hardware_snapshot()}

    def close(self):
        """Close the port. STOP is sent only if a motion is still running: STOP clears the
        firmware reference (halt()), so a clean close must not send it, or every one-shot CLI
        command would leave the board needing REFERENCE. Wheels stop on the 300 ms lease."""
        if self._motion_lock.locked() or self._exchange_active:
            try:
                self.stop()
            except Exception:
                pass  # link already gone: nothing more to do here
        with self._motion_lock:
            with self._lock:
                with self._write_lock:
                    if self._ser is not None:
                        try:
                            self._ser.close()
                        except Exception:
                            pass
                    self._ser = None
                    self.connected = False


_esp32 = None  # opened on first use, never at import


def get_esp32() -> ESP32Controller:
    global _esp32
    if _esp32 is None:
        _esp32 = ESP32Controller()
    return _esp32
