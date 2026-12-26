"""Bench and demo tool:  python -m hw_link <command>

    python -m hw_link status
    python -m hw_link shell              # interactive, one connection (bench tests on 12/7~)
    python -m hw_link serve [--port 8000]  # laptop drive page only (A's app mounts the router)
    python -m hw_link demo               # the guest flow against FakeHW, with timings

One-shot commands (reference/drive/height/pantilt/stop/lock) open the port, act and close.
The ESP32 is not reset on open (DTR held low) and the link reads STATUS first, so the board
keeps its reference between commands. Only one program can hold the port: stop the booth
server before using this on the real robot.
"""
import argparse
import json
import logging
import os
import shlex
import sys
import time

from . import core

SHELL_HELP = """명령 (괄호는 생략 가능):
  status                      상태
  ref <mm>                    기준점: 핀을 손으로 꽂은 슬롯 (0,25,...,200)
  drive <l> <r> [ms]          바퀴 PWM -80..80, ms 생략 시 300 ms 한 번
  height <mm>                 승강 (바퀴 정지 -> UNLOCK -> Z -> LOCK)
  pt <pan> <tilt>             팬·틸트 절대각
  stop                        비상정지 (복구: 핀 확인 후 ref)
  lock                        높이 변경 실패 뒤 현재 슬롯에서 다시 잠금
  claim auto|manual           권한 (shell은 현재 권한으로 명령을 보냄)
  reconnect                   시리얼 재연결 (정지 상태 유지)
  log on|off                  hw_link 로그 표시
  quit"""


def _print(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2, default=str))


def _num(s):
    return float(s) if "." in s else int(s)


def run_command(hw, words):
    """One shell/one-shot command -> result dict. Raises HwError for refusals."""
    cmd, args = words[0].lower(), [_num(w) if w.lstrip("-").replace(".", "", 1).isdigit() else w for w in words[1:]]
    owner = hw.owner
    if cmd == "status":
        return {**hw.status(), "limits": hw.limits()}
    if cmd in ("ref", "reference"):
        return hw.reference(*args)
    if cmd == "drive":
        return hw.drive(args[0], args[1], ms=args[2] if len(args) > 2 else None, owner=owner)
    if cmd == "height":
        return hw.set_height(args[0], owner=owner)
    if cmd in ("pt", "pantilt"):
        return hw.pan_tilt(args[0], args[1], owner=owner)
    if cmd == "stop":
        return hw.stop()
    if cmd == "lock":
        return hw.lock()
    if cmd == "claim":
        return hw.claim(args[0])
    if cmd == "reconnect":
        return hw.reconnect()
    raise ValueError(f"모르는 명령: {cmd}")


def shell(hw):
    print(f"hw_link shell — {hw.mode} 모드, 권한 {hw.owner}. help 로 명령 보기, Ctrl+C = 비상정지")
    while True:
        try:
            line = input("hw> ").strip()
        except EOFError:
            return
        except KeyboardInterrupt:
            print("\n비상정지"); _safe(hw, ["stop"]); continue
        if not line:
            continue
        words = shlex.split(line)
        if words[0] in ("quit", "exit", "q"):
            return
        if words[0] == "help":
            print(SHELL_HELP); continue
        if words[0] == "log":
            logging.getLogger("hw_link").setLevel(logging.INFO if words[1:] == ["on"] else logging.WARNING)
            continue
        try:
            _safe(hw, words)
        except KeyboardInterrupt:
            print("\n비상정지"); _safe(hw, ["stop"])


def _safe(hw, words):
    try:
        _print(run_command(hw, words))
        return True
    except core.HwError as exc:
        _print(exc.to_dict())
    except (ValueError, IndexError, TypeError) as exc:
        print(f"입력 오류: {exc}. help 참고")
    return False


def demo(speed):
    """The demo guest flow (team pipeline 1-7) on FakeHW, printing what each step costs."""
    hw = core.fake_link(speed=speed)
    t0 = time.monotonic()

    def step(label, fn):
        t = time.monotonic()
        r = fn()
        print(f"{(time.monotonic() - t0) * speed:6.2f}s  {label:<34} {(time.monotonic() - t) * speed:5.2f}s  {r}")

    print("FakeHW 손님 흐름 (실제 시간으로 환산)")
    step("노트북 방향키 운전 1초", lambda: hw.drive(50, 50, ms=1000, owner="manual"))
    step("손님 시작: claim('auto')", lambda: hw.claim("auto"))
    step("전신 → 높이 50 mm", lambda: hw.set_height(50))
    for i, (l, r) in enumerate([(30, -30), (40, 40), (-20, 20)], 1):
        step(f"구도 맞추기 {i}: 바퀴 {l},{r} 0.3초", lambda l=l, r=r: hw.drive(l, r, ms=300))
    step("팬·틸트 10°, 5°", lambda: hw.pan_tilt(10, 5))
    step("팬·틸트 미세 12°, 5°", lambda: hw.pan_tilt(12, 5))
    step("촬영 끝: claim('manual')", lambda: hw.claim("manual"))
    st = hw.status()
    print(f"끝: z {st['z_mm']} mm, 팬 {st['pan']}°, 틸트 {st['tilt']}°, 잠금 {st['lock']}, "
          f"전원 차단 가능 {st['power_off_safe']}, 모의 위치 {st['sim_pose']}")


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m hw_link", description="PhotoBuddy hw_link 시험 도구 (PB_HW=fake|real)")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("shell")
    s = sub.add_parser("serve"); s.add_argument("--port", type=int, default=int(os.environ.get("PB_PORT", "8000")))
    d = sub.add_parser("demo"); d.add_argument("--speed", type=float, default=1.0, help="가짜 시계 배속")
    sub.add_parser("stop")
    sub.add_parser("lock")
    r = sub.add_parser("reference"); r.add_argument("mm", type=int)
    dr = sub.add_parser("drive"); dr.add_argument("left", type=int); dr.add_argument("right", type=int)
    dr.add_argument("ms", type=int, nargs="?")
    h = sub.add_parser("height"); h.add_argument("mm", type=int)
    pt = sub.add_parser("pantilt"); pt.add_argument("pan", type=float); pt.add_argument("tilt", type=float)
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(name)s %(levelname)s %(message)s")

    if a.cmd == "demo":
        return demo(a.speed)
    if a.cmd == "serve":
        from .drive_page import serve
        print(f"운전 페이지: http://127.0.0.1:{a.port}/drive  (노트북: ssh -L {a.port}:127.0.0.1:{a.port} pi@<Pi주소>)")
        return serve(a.port)
    hw = core.get_link()
    try:
        if a.cmd == "shell":
            return shell(hw)
        words = {"status": ["status"], "stop": ["stop"], "lock": ["lock"],
                 "reference": ["ref", str(getattr(a, "mm", ""))],
                 "height": ["height", str(getattr(a, "mm", ""))],
                 "pantilt": ["pt", str(getattr(a, "pan", "")), str(getattr(a, "tilt", ""))],
                 "drive": ["drive", str(getattr(a, "left", "")), str(getattr(a, "right", ""))]
                 + ([str(a.ms)] if getattr(a, "ms", None) is not None else [])}[a.cmd]
        return 0 if _safe(hw, words) else 1
    finally:
        core.close_link()


if __name__ == "__main__":
    sys.exit(main())
