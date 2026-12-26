# hw_link — 하드웨어 인터페이스 사용 안내

Pi에서 ESP32(바퀴·승강·잠금·팬·틸트)로 가는 **유일한 길**이다. 다른 모듈은 `hw_link`만 부르고, ESP32 명령어나 "잠금 상태에서만 바퀴" 같은 순서 규칙은 몰라도 된다.

- 지금(12/5~6): 하드웨어 없이 **Fake**로 개발한다. 기본값이라 설정할 것이 없다.
- 12/7~: 같은 코드에 `PB_HW=real`만 바꾸면 실물로 간다.

## 1. 5분 시작

```bash
pip install -r requirements.txt             # Fake만 쓸 거면 생략 가능(표준 라이브러리만으로 돈다)
python -m hw_link demo                      # 손님 흐름을 Fake로 실행하고 단계별 시간 출력
python examples/a_workflow_fake.py full     # 앱용 예제: 구도 맞추기 반복까지
python -m hw_link serve                     # 운전 페이지 http://127.0.0.1:8000/drive (방향키·Space)
python -m unittest discover -s tests -v     # 43건
```

Windows PowerShell에서 환경변수: `$env:PB_FAKE_SPEED="5"; python -m hw_link demo`. macOS/Linux: `PB_FAKE_SPEED=5 python -m hw_link demo`.

**Fake가 하는 일:** 펌웨어(.ino)의 명령 처리를 Python으로 그대로 옮긴 가짜 ESP32에 진짜 `hw_link` 코드가 명령을 보낸다. 그래서 순서를 틀리면 실물과 **같은 오류**가 나고, 걸리는 시간(잠금 1초, 승강 램프, 바퀴 300 ms 만료)도 같다. 가짜 위치(`sim_pose`: x, y, 방향)도 준다. 단, 바퀴 속도는 가정값이라 "얼마나 가는지"는 실물과 다르다.

## 2. 역할별로 볼 것

### 앱 통합 (FastAPI·촬영 흐름)

```python
import hw_link
hw = hw_link.get_link()                     # 프로세스당 1개 (PB_HW=fake|real)

def guest_session(shot):                    # FastAPI 라우트는 반드시 `def` (async def 금지)
    hw.claim("auto")                        # ① 손님 시작: 노트북 운전 차단
    try:
        hw.set_height(HEIGHT_MM[shot])      # ② 높이는 샷 종류마다 "한 번" (표에서)
        while (move := next_move(framing_error(find_people(preview_frame()), shot))):
            hw.drive(*move)                 # ③ 반복은 바퀴만: drive(l, r, ms=300) 같은 짧은 이동
        hw.pan_tilt(pan, tilt)              # ④ 미세 조정. 서보 도착까지 기다린 뒤 반환
        ...                                 # ⑤ 촬영 ×4 → 화면·인쇄
    except (hw_link.HwStopped, hw_link.HwLinkLost) as e:
        show("operator", {"msg": e.operator_action})   # 사람이 할 일이 문장으로 들어 있다
    except hw_link.HwRefused as e:
        log.error(e.to_dict())              # 값·순서 버그 (code: args, interlock …)
    finally:
        hw.claim("manual")                  # ⑥ 끝: 노트북 운전 다시 허용 (실패해도 넘어감)
```

전체 동작 예: [`examples/a_workflow_fake.py`](../examples/a_workflow_fake.py), FastAPI 연결 예: [`examples/fastapi_app.py`](../examples/fastapi_app.py).

- **`stop()`은 비상정지 전용이다.** 부르면 기준점이 풀려서 운영자가 핀을 확인하고 다시 설정해야 한다. 바퀴만 멈출 땐 `drive(0, 0)`.
- **FastAPI:** `hw_link`를 부르는 라우트는 `def`(스레드에서 실행). `async def` 안에서 부르면 잠금 대기 1초 동안 서버 전체와 비상정지까지 멈춘다. uvicorn은 `workers=1`(시리얼 포트는 한 프로세스만 연다).
- **운전 페이지 붙이기:** `app.include_router(hw_link.drive_page.make_router())` 한 줄.
- 여러 스레드에서 불러도 된다. 움직임 명령은 한 번에 하나씩 처리되고, `stop()`만 줄을 서지 않고 즉시 나간다.

### 카메라·인식
- `hw_link`를 직접 부르지 않는다. 앱이 부른다.
- `pan_tilt()`는 **서보가 도착한 뒤(0.3초)** 반환하므로 반환 직후 `capture()` 해도 된다. `drive(ms=…)`도 바퀴가 멈춘 뒤 반환한다.
- 바퀴는 엔코더가 없다. 실제로 얼마나 움직였는지는 카메라의 다음 프레임이 유일한 정보다. 구도 루프는 "조금 움직임 → 다시 봄" 반복이다.

### 화면·인쇄
- 운영자 화면에 쓸 값: `status()`의 `stopped`, `connected`, `last_error.operator_action`, `power_off_safe`.
- 모든 오류의 `to_dict()`는 `{"error", "code", "pin_may_be_out", "operator_action"}`. **`operator_action`을 그대로 띄우면 된다**(한국어 문장, 없으면 null).
- **인화기(2026-12-08 변경)**: 인화기는 THOUSTA S1(USB-C 5V/1A, 내장 배터리)이다. hw_link(ESP32)와는 상관이 없고, Pi에서 `booth/printer.py`가 다룬다. 전용 7.4V 컨버터 D3와 그 12V 분기는 없어졌다. S1이 USB로 받는지 블루투스로 받는지는 아직 모른다(`config/hardware-r21_4.json`의 `printer.link`). 인쇄 중에도 `status()`·STOP은 그대로 쓴다.

## 3. 함수

| 함수 | 입력 | 반환 | 시간 |
|---|---|---|---|
| `drive(l, r, ms=None)` | PWM 정수 −80~80. `ms` 없으면 한 번(300 ms 뒤 자동 정지), 있으면 그동안 계속 후 정지(≤ 3000) | `{left, right, …}` | `ms` |
| `stop()` | — | `{resp}` | 즉시 |
| `set_height(mm)` | `limits()["z_slots_mm"]` 중 하나(0, 25, …, 200) | `{z_mm, took_s, skipped}` | 약 2~3.5초. 이미 그 슬롯에 잠겨 있으면 핀을 빼지 않고 바로 끝(`skipped: true`) |
| `pan_tilt(pan, tilt, settle=True)` | 절대각. 팬 −45~45, 틸트 −20~30 | `{pan, tilt}` | 0.3초 + 서보 |
| `status()` | — | 아래 표. **예외 없음** | 수 ms |
| `claim(owner)` | `"auto"` / `"manual"` | `{owner}` | 즉시 |
| `limits()` | — | 슬롯·각도 범위·PWM 상한 등(설정 JSON에서) | 즉시 |
| `reference(q)` | 운영자: 핀을 손으로 꽂은 슬롯 | `{z_mm}` | 1초 |
| `lock()` | 운영자: 높이 변경 실패 뒤 현재 슬롯에서 다시 잠금 | `{resp}` | 1초 |
| `reconnect()` | 운영자: USB 재연결(정지 상태는 유지) | — | 수백 ms |

움직이는 함수는 `owner="auto"`가 기본이다. 노트북 운전 페이지는 `owner="manual"`로 부른다.

### `status()` 필드

| 필드 | 뜻 |
|---|---|
| `mode`, `owner` | `fake`/`real`, `auto`/`manual` |
| `connected` | ESP32와 통신 중 |
| `referenced`, `stopped` | 기준점 설정됨 / 비상정지 상태 |
| `lock` | `engaged`(잠김) · `free`(풀림) · `unknown` — 지령 기준, 센서 아님 |
| `driving`, `moving` | 바퀴 드라이버 켜짐 / hw_link가 명령 처리 중 |
| `z_mm`, `pan`, `tilt` | 지령값 기준 추정(센서 아님) |
| `power_off_safe`, `power_off_note` | 전원 꺼도 되는지(LOCK=1·동작 없음·모터 꺼짐). **그래도 핀은 눈으로 확인** |
| `last_error` | 마지막 오류의 `to_dict()`, 기준점 설정 시 지워짐 |
| `sim_pose` | Fake에서만: 가짜 위치 |

### 오류

| 예외 / `code` | 언제 | 누가 무엇을 |
|---|---|---|
| `HwRefused` `args` | 범위 밖 값, 슬롯 아닌 높이 | 앱에서 값 고침 |
| `HwRefused` `interlock`, `lock_required`, `busy`, `blocked`, `unknown` | 순서가 펌웨어 규칙에 어긋남 | 보통 hw_link가 막아 주므로 생기면 하드웨어 담당에게 알림 |
| `HwRefused` `not_owner` | 자동 촬영 중 노트북 운전, 또는 그 반대 | `claim` 확인 |
| `HwRefused` `reference_mismatch` | 기준점 슬롯이 보드 위치와 다름 | 운영자: 핀이 꽂힌 슬롯 재확인 |
| `HwStopped` `stopped` | 비상정지 상태 | 운영자: 핀 확인 후 `reference(q)` |
| `HwLinkLost` `link_lost` | USB 끊김·응답 이상 | 운영자: 케이블 확인 후 `reconnect()` |

`pin_may_be_out=True`이면(높이 변경 중 멈춤) **전원을 끄지 말고, 보드를 리셋하기 전에 캐리지를 손으로 받친다**(설명서 12/4 표지). `operator_action`에 이 문장이 들어 있다.

## 4. 환경변수

| 변수 | 기본 | 뜻 |
|---|---|---|
| `PB_HW` | `fake` | `real`이면 실물 |
| `PB_FAKE_REFERENCE` | `100` | Fake 시작 슬롯. `none`이면 갓 켠 보드처럼 기준점 없음 |
| `PB_FAKE_SPEED` | `1` | Fake 시계 배속(시험용) |
| `PB_DRIVE_SIGN` | `1,1` | 바퀴 방향 뒤집기(첫 주행 시험에서 결정, 예 `1,-1`) |
| `PB_HW_TOKEN` | — | 운전 페이지 비밀값. 실물에서는 필수 |
| `PB_ESP32_PORT` | auto | `/dev/serial/by-id/...` |
| `PB_HW_ENABLED`, `PB_VERIFIED_AXES`, `PB_LIFT_CALIBRATED` | — | 실물 안전 게이트: 시험 통과한 축만 켠다 (`pan,tilt,lift,lock,drive`) |
| `PB_HW_PROFILE` | `config/hardware-r21_4.json` | 다른 하드웨어 설정(Plan B 축소판) |

## 5. 운전 페이지 (노트북)

- **접속:** Pi에서 서버 실행 → 노트북에서 `ssh -L 8000:127.0.0.1:8000 pi@<Pi주소>` → 노트북 브라우저 `http://127.0.0.1:8000/drive`. 하드웨어 명령은 Pi 자신에게서 온 요청만 받는다(Wi-Fi의 다른 기기 차단).
- **조작:** 방향키·WASD(누르는 동안 0.1초마다 전송, 떼면 정지), 화면 버튼(터치), Space·빨간 버튼 = 비상정지.
- **자동으로 멈추는 경우:** 창을 벗어나거나 통신이 끊기면 펌웨어가 300 ms 뒤 스스로 멈춘다.
- **자동 촬영 중:** 운전이 막힌다. 앱이 멈춘 채 "자동"으로 남았으면 운영자 칸의 "수동으로 되돌리기"를 누른다.
- **복구 버튼(운영자 칸):** "현재 슬롯 다시 잠금" = 높이 변경이 실패해 핀이 빠진 채일 때. "ESP32 재연결" = USB가 끊겼을 때. 재연결 뒤와 비상정지 뒤에는 핀을 눈으로 확인하고 "기준점 설정"을 누른다.
- 토큰 칸에 글자를 칠 때는 방향키·WASD가 운전으로 가지 않는다. Space(비상정지)는 어디서든 된다.

## 6. 실물 시험 계획 (12/7~)

`PB_VERIFIED_AXES`는 "이 축은 움직여도 된다"는 운영자의 명시적 허용이다. **그 단계에서 시험할 축만** 넣는다. 기준점(`ref`)은 lift·lock이 모두 있어야 보내지고, 높이(`height`)는 `PB_LIFT_CALIBRATED=1`도 필요하다.

```bash
# 설명서 9.1 3~5단계: 바퀴는 띄우고 모터 커넥터는 뺀 채, 승강·잠금·머리만
PB_HW=real PB_HW_ENABLED=1 PB_VERIFIED_AXES=lift,lock,pan,tilt PB_LIFT_CALIBRATED=1 python -m hw_link shell
hw> status             # connected true, referenced false
hw> ref 100            # 캐리지를 손으로 100 mm 슬롯에 두고 핀을 꽂고 서보를 연결한 뒤
hw> height 125         # 25 mm씩, 양끝(0·200)에서 서보 끝단 전압 4.8 V 이상 확인
hw> pt 10 0
hw> help               # Ctrl+C = 비상정지
```

```bash
# 9.1 6단계: 잠금 상태에서 모터 커넥터 연결, 바퀴 축 추가
PB_HW=real PB_HW_ENABLED=1 PB_VERIFIED_AXES=lift,lock,pan,tilt,drive PB_LIFT_CALIBRATED=1 python -m hw_link shell
hw> drive 30 30        # 한 번: 300 ms 뒤 저절로 멈추는지
hw> drive 30 30 500    # 0.5초 전진. 바퀴 방향이 반대면 quit 후 PB_DRIVE_SIGN=1,-1 처럼 다시
```

한 줄씩 따로 실행해도 기준점은 유지된다(프로그램이 끝날 때 STOP을 보내지 않음, 움직이는 중일 때만 보냄):

```bash
python -m hw_link reference 100
python -m hw_link height 125
```

부스·팀 서버가 켜져 있으면 포트를 못 연다(한 프로그램만). 결과는 `Manual/Records/PhotoBuddy_Assembly_Test_Record_R22.csv`에 적는다.

## 7. 파일

| 경로 | 내용 |
|---|---|
| `hw_link/__init__.py` | 공개 API (`get_link`, `HwRefused` …) |
| `hw_link/core.py` | `HwLink`: 순서 처리, 권한, 오류 분류 |
| `hw_link/esp32_link.py` | 시리얼 프로토콜, 즉시 STOP, 재연결, STATUS 검사 (PhotoBuddy_2026-2 R22.3에서 가져옴) |
| `hw_link/sim_esp32.py` | Fake의 두뇌: 펌웨어를 옮긴 가짜 ESP32 |
| `hw_link/drive_page.py`, `hw_link/static/drive.html` | 노트북 운전 페이지 (FastAPI 라우터) |
| `hw_link/__main__.py` | `python -m hw_link` 시험 도구 |
| `config/hardware-r21_4.json` | 하드웨어 설정 (슬롯·각도·PWM 상한·남은 항목). 펌웨어와 함께 바뀜 |
| `firmware/photobuddy_r21/` | ESP32 펌웨어 원본. 시험이 Fake와 같은지 검사 |
| `examples/` | 앱용 예제 2개 |
| `tests/` | 43건 |
| `docs/hw_link_design.md` | 1장 설계서 |

## 8. 아직 모르는 것
인화기 S1의 통신 방식(USB·블루투스·앱 전용)과 인쇄 폭. 실물 보드·서보·모터 동작, 바퀴 실제 속도, Wi-Fi/SSH 지연에서의 조작감, `ERR_HARDWARE`(PWM 초기화 실패, Fake에 없음). 펌웨어에 센서가 없어서 핀 체결·서보 전원·실제 높이는 소프트웨어가 모른다. Fake도 마찬가지다.
