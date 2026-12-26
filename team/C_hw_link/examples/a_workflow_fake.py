"""Example for A: one guest session against FakeHW, with B and A stand-ins.

    python examples/a_workflow_fake.py [full|upper] [--speed 5]

What it shows (replace the stand-ins with the real modules):
  - claim("auto") at the start and claim("manual") in `finally`
  - height ONCE per shot type from a table, then a loop on wheels only, then pan/tilt
  - stop() is never used for normal stopping
  - error handling: HwStopped / HwLinkLost -> operator screen with e.operator_action;
    HwRefused -> a bug in the order or the values (log it)

The "people" position and find_people() here are fake: they read the simulated robot pose,
which uses placeholder wheel speeds. Only the call pattern carries over to the robot.
"""
import argparse
import math
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hw_link import HwLinkLost, HwRefused, HwStopped, fake_link  # noqa: E402

SHOT = {  # A's table: height once per shot type; distance is the framing target
    "full": {"height_mm": 50, "distance_m": 2.0, "tilt": 5},
    "upper": {"height_mm": 150, "distance_m": 1.2, "tilt": -5},
}
PEOPLE = [(2.6, 0.9), (2.8, 1.3)]   # fake guests (world metres); group centroid is the target


# --- vision stand-in: where is the group relative to the robot? -------------------------
def find_people(hw):
    pose = hw.status()["sim_pose"]
    cx = sum(p[0] for p in PEOPLE) / len(PEOPLE)
    cy = sum(p[1] for p in PEOPLE) / len(PEOPLE)
    dx, dy = cx - pose["x_m"], cy - pose["y_m"]
    bearing = (math.degrees(math.atan2(dy, dx)) - pose["heading_deg"] + 180) % 360 - 180
    return {"bearing_deg": bearing, "distance_m": math.hypot(dx, dy)}


# --- app stand-ins: framing_error / next_move --------------------------------------
def framing_error(people, shot):
    return {"turn_deg": people["bearing_deg"], "dist_m": people["distance_m"] - SHOT[shot]["distance_m"]}


def next_move(err):
    """One short wheel move, or None when the residual is small enough for pan/tilt."""
    turn, dist = err["turn_deg"], err["dist_m"]
    if abs(turn) > 8:                       # spin in place; +turn = target on the left
        ms = int(min(1000, max(120, abs(turn) * 25)))
        return (-30, 30, ms) if turn > 0 else (30, -30, ms)
    if abs(dist) > 0.10:                    # straight in/out
        ms = int(min(1500, max(120, abs(dist) * 6000)))
        return (40, 40, ms) if dist > 0 else (-40, -40, ms)
    return None


def guest_session(hw, shot, log=print, max_moves=15):
    t0 = time.monotonic()
    scale = hw.sim.speed if hw.sim else 1.0

    def say(msg):
        log(f"{(time.monotonic() - t0) * scale:6.2f}s  {msg}")

    hw.claim("auto")
    try:
        r = hw.set_height(SHOT[shot]["height_mm"])
        say(f"높이 {r['z_mm']} mm ({r['took_s']} s)")
        for i in range(max_moves):
            err = framing_error(find_people(hw), shot)
            move = next_move(err)
            if move is None:
                break
            l, r_, ms = move
            hw.drive(l, r_, ms=ms)
            say(f"바퀴 {i + 1}: 오차 {err['turn_deg']:+.1f}°, {err['dist_m']:+.2f} m → drive({l}, {r_}, ms={ms})")
        else:
            say("구도를 못 맞춤 → 화면: '조금 옮겨 주세요'")
            return {"ok": False, "reason": "framing"}
        pan = max(-45, min(45, find_people(hw)["bearing_deg"]))
        hw.pan_tilt(round(pan, 1), SHOT[shot]["tilt"])
        say(f"팬·틸트 {pan:+.1f}°, {SHOT[shot]['tilt']}° (서보 도착 대기 포함)")
        say("B: capture() ×4  →  D: show/upload/print")
        return {"ok": True, "status": hw.status()}
    except (HwStopped, HwLinkLost) as e:
        say(f"운영자 화면: {e.operator_action}")
        return {"ok": False, "reason": e.code, "operator_action": e.operator_action}
    except HwRefused as e:
        say(f"순서·값 버그(로그 남기기): {e.code} {e}")
        return {"ok": False, "reason": e.code}
    finally:
        hw.claim("manual")


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("shot", nargs="?", default="full", choices=sorted(SHOT))
    p.add_argument("--speed", type=float, default=1.0, help="가짜 시계 배속 (출력 시간은 실제 시간으로 환산)")
    a = p.parse_args(argv)
    hw = fake_link(speed=a.speed)
    try:
        result = guest_session(hw, a.shot)
        st = hw.status()
        print(f"결과 {result['ok']}: 위치 {st['sim_pose']}, 권한 {st['owner']}, 전원 차단 가능 {st['power_off_safe']}")
        return result
    finally:
        hw.close()


if __name__ == "__main__":
    main()
