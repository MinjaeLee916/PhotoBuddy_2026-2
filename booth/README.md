# PhotoBuddy 네컷 부스 실행 안내

현재 소프트웨어는 **R22.3**(펌웨어 R21.4)이고, 하드웨어 기준은 [R23](../docs/hardware-r23/README.md)입니다. 개인 R21.4 핀/명령 계약은 R23 설계에서 유지했습니다. 실제 플래싱 버전은 미확인입니다. 이 부스 앱은 개인 개발본이며, 12/18 시연에는 팀 앱을 썼습니다. 구형 R21.2의 스위치 기반 기준점 절차는 사용하지 않습니다. 폴더 `photobuddy_r21`은 Arduino 빌드 경로이며 내부 펌웨어 버전은 `READY_R21_4`입니다.

## 모의 실행

저장소 루트에서:

```bash
python -m pip install -r booth/requirements.txt
cd booth
PB_CAMERA=mock PB_PRINTER=mock PB_ESP32_PORT=mock PB_FRAMING_MODE=mock python app.py
```

http://127.0.0.1:5000 에 접속합니다. 기본 카메라·프린터는 mock이며 실제 장치는 명시적으로 선택합니다. 얼굴 검출을 모의로 통과시키려면 PB_FRAMING_MODE=mock도 필요합니다.

> **범위:** 모의 실행이 기본입니다. 실물 운전에는 독립적인 전장·기구 검증과 안전조치가 필요합니다. [설계 프로파일](../docs/hardware-r23/design-profile-r23.json)과 [실물 기록](../docs/hardware-r23/as-built-2026-12-18.json)은 런타임 제어 설정의 대체 파일이 아닙니다.

## 실제 카메라와 결과 다운로드

Pi 카메라는 OS의 Picamera2, 얼굴 검출은 OpenCV를 별도로 설치·확인합니다. 검출기 부재와 오래된 프레임은 정렬 성공으로 간주하지 않습니다.

```bash
PB_HOST=0.0.0.0 PB_BASE_URL=http://192.168.4.1:5000 PB_CAMERA=pi PB_PRINTER=usb PB_ESP32_PORT=/dev/serial/by-id/실제장치 PB_FRAMING_MODE=opencv python app.py
```

Pi의 실제 주소로 PB_BASE_URL을 바꾸고 같은 신뢰하는 시연망의 휴대폰에서 QR 다운로드를 확인합니다. 이 설정은 LAN에 서버를 공개합니다. 현재 코드는 사용자 로그인·TLS를 갖춘 상용 서비스가 아닙니다. USB 장치 권한과 실제 경로를 확인하고, 프린터와 화면의 전원을 Pi USB만으로 공급하지 않습니다.

## 실물 제어 조건

| 설정 또는 조건 | 의미 |
|---|---|
| `PB_HW_ENABLED=1` | 실물 제어를 명시적으로 허용 |
| `PB_HW_TOKEN` | 운영자가 지정한 비밀. URL·저장소·로그에 넣지 않음 |
| `PB_VERIFIED_AXES` | 독립 시험으로 확인한 pan,tilt,lift,lock,drive만 쉼표로 지정. 기본 빈 목록 |
| `PB_LIFT_CALIBRATED=1` | 승강 실측·낙하 제한 확인 후 Z 동작 허용 |
| HTTP 조건 | 하드웨어 POST는 localhost 및 X-PhotoBuddy-Token과 X-Hardware-Token 둘 다 필요 |

X-PhotoBuddy-Token은 `/api/status`의 csrf_token입니다. X-Hardware-Token에는 운영자가 정한 PB_HW_TOKEN을 사용합니다. STOP·STATUS는 축 목록과 무관하지만 기존 HTTP 접근·활성화 조건과 연결 상태는 유지합니다. 직접 USB 시리얼 명령에는 호스트 환경변수 제한이 적용되지 않습니다.

축 목록과 환경변수는 계측 결과를 자동 확인하지 않습니다. 팬·틸트는 **MG996R** 기준이고4축 동시 부하는 미승인입니다. D4는5.0V 부근 초도 시험 후 부하 말단에서 판단하며, 모터·서보·인화 전류의 귀환 경로와 정격은 실측합니다. 상세 조건은 [실측 보완 목록](../docs/measurement-plan-r21_4.md)을 따릅니다.

## 수동 기준점과 하드웨어 API

기계식 지지·독립 낙하 제한·바퀴 공중 조건에서 운영자가 핀을 실제25mm 슬롯에 배치하고 위치를 확인합니다. 기준점 명령은 승강 서보에도 PWM을 지령하므로 단순한 숫자 초기화가 아닙니다. 영점·방향이 맞지 않으면 구속 상태에서 힘이 발생할 수 있습니다. 위치가 불명확하면 명령을 보내지 않습니다.

| POST API | JSON 예 | 처리 |
|---|---|---|
| `/api/hw/reference` | `{"mm":100}` | 실제 핀을 배치한 슬롯. **mm 필수**, 0~200의25배수 |
| `/api/hw/z` | `{"mm":125}` | 해제→이동→잠금의 ACK 순서. lift와lock 확인 필요 |
| `/api/hw/pan_tilt` | `{"d_pan":2,"d_tilt":0}` | 팬-45~45도, 틸트-20~30도 범위 내 증분 |
| `/api/hw/drive` | `{"left":70,"right":70}` | PWM±80, 각 명령300ms 만료 |
| `/api/hw/lock` | `{}` | 현재 슬롯에서 핀 다시 잠금(높이 변경 실패 뒤). 기준점이 있고 정지 상태가 아닐 때만. lock 확인 필요 |
| `/api/hw/stop` | `{}` 또는 빈 본문 | EN차단·진행 중 동작 중단·기준 무효화. 본문이 비거나 JSON이 아니어도 실행 |
| `/api/hw/reconnect` | `{}` | 시리얼 다시 열기. 옛 연결과 새 연결 모두에 STOP을 보내고 STATUS로 좌표를 맞춤. **정지 상태는 풀지 않음** → 복구는 `reference` |

기준점 요청 예시입니다. 토큰은 운영자가 현재 실행 프로세스에서 준비합니다.

```bash
curl -X POST http://127.0.0.1:5000/api/hw/reference \
  -H 'Content-Type: application/json' \
  -H "X-PhotoBuddy-Token: $PB_CSRF_TOKEN" \
  -H "X-Hardware-Token: $PB_HW_TOKEN" \
  -d '{"mm":100}'
```

호스트 `reference(100)` → 펌웨어 `REFERENCE 100` 순서입니다. `{}`나 `mm` 누락은400이며 실제 명령을 보내지 않습니다. Python의 `reference()`도 위치 인자 없이 호출할 수 없습니다. 기준점 ACK 대기 중 STOP이 발생하면 정지 래치를 유지하고 기준점 성공으로 채택하지 않습니다. STOP은 다른 명령의 ACK(잠금·해제·기준점 1000ms, 승강 최대 약1초)를 기다리지 않고 즉시 전송되며, 이때 응답은 `{"resp":"STOP_SENT"}`이고 대기 중이던 명령이 펌웨어의 `OK_STOP`을 받아 정리합니다.

승강 서보가 이미 위치를 유지 중이면 펌웨어는 **현재 슬롯과 같은 q만** 기준점으로 받고, 다른 슬롯은 `ERR_REFERENCE_MISMATCH`로 거부합니다(서보 미구동, API 503). 승강 중 STOP처럼 슬롯 사이에 멈췄거나 다른 슬롯으로 옮겨야 하면 **먼저 캐리지를 손으로 받친 뒤** 보드를 리셋(EN 버튼·전원)해 서보를 풀고, 손으로 핀을 꽂은 뒤 기준점을 보냅니다. R22는 잠금 복귀 스프링이 없어 서보가 풀리면 캐리지가 균형추만으로 버티며 내려갑니다.

스위치가 없으므로 잠금10도·해제170도 지령 뒤1000ms 대기를 마치면 ACK합니다. 이는 **지령 후 대기 완료**이며 센서로 핀 체결·해제를 확인했다는 뜻이 아닙니다. STATUS의 LOCK=0/1/2는 소프트웨어 상태이고 Z_EST는 추정값입니다. STOP 뒤에는 수동 위치를 다시 확인하고 기준점을 명시해야 합니다.

**R22 전원 차단 규칙(복귀 스프링 없음).** 핀이 빠진 동안 전원이 끊기면 핀이 저절로 들어가지 않고 캐리지가 최대 약206mm(q=-6 칼라까지) 내려갈 수 있습니다. `/api/hw/status`가 펌웨어 STATUS를 해석해 `lock_state`(unknown/engaged/free)와 `power_off_safe`·`power_off_note`를 돌려줍니다. **`power_off_safe`가 true(LOCK=1·OP=0·EN=0)일 때만 S0를 끕니다.** 모의 보드나 상태를 읽지 못하면 null(모름)입니다. 이 값도 지령 후 대기 기준이므로 핀은 눈으로 확인합니다.

- 카메라를 열지 못해도 서버는 `camera: unavailable` 상태로 뜹니다(R22.3). 촬영은 오류로 막히지만 STOP·LOCK·STATUS·reconnect는 그대로 쓸 수 있습니다. 설정 오타(`PB_CAMERA=pii` 등)는 서버를 시작하지 않습니다.
- 펌웨어의 1줄 거부(`ERR_INTERLOCK`, `ERR_STOPPED`, `ERR_BUSY`, `ERR_LOCK_REQUIRED`, `ERR_*_ARGS`, `ERR_UNKNOWN`, `ERR_REFERENCE_MISMATCH`)는 연결을 유지하고 오류만 돌려줍니다. 시간 초과·형식이 틀린 STATUS·`ERR_HARDWARE`처럼 상태를 알 수 없는 응답은 포트를 닫고, `/api/hw/reconnect`로 다시 엽니다.
- 높이 변경(`/api/hw/z`)이 해제 뒤 실패하면 오류 메시지에 핀이 빠져 있을 수 있다는 경고가 붙습니다. 정지 상태가 아니면 `/api/hw/lock`으로 다시 잠그고, STOP 뒤라면 현재 슬롯으로 `REFERENCE`하거나(슬롯에 있을 때) 캐리지를 받치고 위 리셋 절차를 따릅니다.
- `/api/hw/z`는 해제 전에 lift·lock 축 확인을 먼저 검사합니다. 이전에는 lock만 확인된 상태에서 핀을 뺀 뒤 Z를 거부해 풀린 채 남을 수 있었습니다.
- 기존 [통전 전 승인표](../docs/hardware-current/PhotoBuddy_PrePower_Approval_R22.csv) 17항목은 과거 시험 계획이다. 실물에 맞게 재검토하고 결과는 [조립·시험 기록표](../docs/hardware-current/PhotoBuddy_Assembly_Test_Record_R22.csv)에 남깁니다. 소프트웨어는 이 표의 서명 여부를 확인하지 않습니다.

GPIO는 lift13/lock14/pan26/tilt27, 모터16/17·18/19, EN21입니다. GPIO32·33·25·23은 미사용입니다. 출력물 끝 턱 q=-3/203mm와 명령0~200mm는 다른 경계이며 끝 턱은 감지·전류 차단 장치가 아닙니다.

## 촬영과 오류 복구

2026-10-15 설계도 흐름을 따릅니다.

1. **시작 → 동의**: 분석·저장·QR 안내에 동의해야 세션이 만들어집니다(`consent: true` 없으면 400).
2. **설정**: 촬영 모드(인물·전신·단체)와 프레임을 고릅니다. 모드별 목표(인원, 중심, 얼굴 크기, 허용치)와 장소별 설정(배경 명소 영역, 밝기·선명도 기준, 시간 제한)은 `config/site-default.json`에 있고 `PB_SITE_PROFILE`로 다른 장소 파일을 지정합니다. **모든 수치는 시작값이며 현장 실측이 필요합니다.**
3. **구도 정렬**(`/frame`, 1회 최대3초): 프레임 읽기 → 인물 확인 → 구도 평가(인원·밝기·선명도·얼굴 크기·명소 가림·위치) → 위치만 틀리면 팬·틸트 보정, 그 외는 화면 안내 → 안정화(`settle_s` 동안 움직임 없이 유지)되어야 성공. 사람이 없거나 안내가 필요하면 화면이 안내를 보여주며 반복하고 `wait_limit_s`(기본60초)를 넘으면 세션을 끝냅니다. 팬·틸트가 비활성·STOP·한계 도달이면 움직이지 않고 사용자 안내로 바뀝니다. Z(승강)는 구도 정렬에 쓰지 않습니다.
4. **카운트다운**(첫 컷5초·이후3초): 매초 `/check`로 대상을 다시 확인합니다(진입보다 느슨한 유지 허용치). 벗어나면 음성을 끊고 카운트다운을 취소한 뒤 다시 정렬합니다. 한 컷에 `max_reframes_per_shot`(기본3)회를 넘으면 중단합니다.
5. **촬영**: 플래시와 셔터음(WebAudio, 시작 버튼 터치 때 소리 허용)을 촬영 요청과 같은 순간에 냅니다. 서버가 촬영 프레임을 한 번 더 확인하고, 실패하면 `409 code=reframe`으로 다시 정렬합니다.
6. **미리보기**: 확인 / 다시 찍기. `review_s`(기본5초) 동안 응답이 없으면 확인합니다. 가장 최근 컷만, 컷마다 `max_retakes_per_shot`(기본2)회까지 다시 찍을 수 있고 다시 찍으면 구도 정렬부터 반복합니다.
7. 네 컷 뒤 합성·QR·인쇄 → 90초 뒤 대기 화면.

한계: 감지기는 정면 얼굴 Haar 캐스케이드이며 자세 모델이 아닙니다. 얼굴이 돌아가거나 가려지면 '사람 없음'으로 봅니다. 신체 범위와 명소 가림은 얼굴 크기로 추정합니다. 선명도는 경계 강도 표준편차이며 초점 구동 확인이 아닙니다. OpenCV 5.x에는 Haar 캐스케이드가 없으므로 4.x가 필요합니다(없으면 `no_detector`, 촬영 불가). 셔터음은 촬영 요청 순간에 내며 실제 노출 시각과의 지연은 측정하지 않았습니다. 숫자 음성·셔터음은 브라우저 지원과 스피커를 현장에서 확인해야 합니다. 설계도의 향후 항목(03 본체 이동 후보, 04 선호도 학습)은 구현하지 않았습니다.

취소·기본10초 작업 제한시간은 이전 세대의 늦은 저장을 막습니다. worker가 실제 종료되기 전에는 새 작업을 차단하고 Python 스레드를 강제 종료하지 않습니다. 영구 정지한 I/O는 현장 상태 확인 후 프로세스 재시작이 필요합니다. 재시작 후 과거 세션은 조회·다운로드만 가능합니다.

인쇄는 세션마다 한 번 요청하면 끝입니다. 두 번째 요청부터는 서버가 `{"reprint": true}`를 요구합니다(오류·결과 불확실·기록 만료 포함, 인쇄 중이면 그래도 거부). 화면은 첫 인쇄 뒤 버튼을 "한 장 더 인쇄"(완료) 또는 "용지 확인 후 다시 인쇄"(오류·불확실)로 바꾸고 이 값을 보냅니다. 다시 찍으면 합성본이 지워지므로 `finish`를 다시 해야 다운로드·QR·인쇄가 됩니다.

### 인화기: THOUSTA 라벨 프린터 S1 (2026-12-08 확정)

인화기는 **THOUSTA S1**(83×83×44mm, 150g, USB-C 5V/1A, 내장 배터리 1200mAh, 57mm 감열지)입니다. 이전 계획의 58mm 패널형 T7-US(7.4V)와 달리 전용 7.4V 컨버터(D3)가 필요 없습니다. **S1이 PC·Pi와 어떻게 통신하는지는 아직 확인하지 않았습니다.** 그래서 세 가지 방법을 다 넣었습니다. 위에서부터 차례로 확인합니다.

| 순서 | 확인 | 되면 | 설정 |
|---|---|---|---|
| 1 | Pi에 USB-C로 꽂고 `lsusb`, `ls /dev/usb/lp*` | `/dev/usb/lp0`가 생긴다 | `PB_PRINTER=usb` (또는 `auto`) |
| 2 | `bluetoothctl`로 페어링 → `sudo rfcomm bind 0 <MAC> 1` | `/dev/rfcomm0`가 생기고 시험 인쇄가 나온다 | `PB_PRINTER=bt` (또는 `auto`) |
| 3 | 1·2가 다 안 됨(휴대폰 전용 앱만 됨) | — | `PB_PRINTER=file`: 인쇄용 흑백 이미지를 `print_spool/`에 저장. 직원이 휴대폰 S1 앱으로 인쇄. 손님 QR 다운로드는 그대로 |

인쇄 폭 384점(48mm)은 58mm급 감열 프린터의 일반값입니다. S1 시험 인쇄에서 좌우가 잘리거나 남으면 `PB_PRINTER_WIDTH_PX`로 맞춥니다. 칼선이 있는 57×30 **라벨지**를 쓰면 4컷 띠가 라벨 사이 틈에서 잘리므로 **연속 감열지 롤**(3차 구매 57×30 롤)을 씁니다.

인쇄는 화이트 원본·384px디더링·ESC/POS 큐를 사용합니다. mock 완료는 실제 인쇄가 아니고, 실물도 데이터 전송 후 용지를 확인해야 합니다. USB 오류 뒤 자동 TTL 재전송은 하지 않습니다. 이미 전송한 출력은 촬영 취소로 철회되지 않습니다. 화이트 배경이 전원 과전류를 보장하지는 않습니다.

## 코드 구성

| 단위 | 파일 | 역할 |
|---|---|---|
| 서버 | `app.py` | Flask 화면·세션 API(동의, 구도, 카운트다운 확인, 촬영, 다시 찍기, 합성, QR, 인쇄)와 하드웨어 API |
| 구도 정렬 | `framing.py` | 촬영 전 정렬 루프(대기·안내, 팬·틸트 보정, 안정화), 촬영 시점 재확인 |
| 구도 평가 | `composition.py`, `config/site-default.json` | 장소·모드 설정, 얼굴 감지·밝기·선명도, 구도 판정 |
| ESP32 통신 | `esp32_link.py` | 시리얼 명령·ACK, 즉시 STOP, 기준점·높이·재잠금, STATUS 해석과 전원 차단 판정 |
| 하드웨어 설정 | `hardware_profile.py`, `config/hardware-r21_4.json` | R22 하드웨어 사실값, 축별 시험 확인(PB_VERIFIED_AXES) |
| 카메라 | `camera.py` | Pi 카메라·웹캠·모의 카메라, 최신 프레임 캐시(미리보기 JPEG는 보는 화면이 있을 때만 생성), 카메라 없음 상태 |
| 합성·인쇄 | `composer.py`, `printer.py` | 네컷 합성, 감열 인쇄 큐(THOUSTA S1: USB·블루투스·파일) |
| 화면 | `templates/`, `static/` | 동의→모드·프레임→촬영(카운트다운 감시·셔터음·미리보기)→결과 |
| 펌웨어 | `esp32_firmware/photobuddy_r21/` | ESP32 R21.4 펌웨어(R22에서 그대로 사용) |

## 환경변수 (R22.2~R22.3 추가분)

| 변수 | 기본 | 의미 |
|---|---|---|
| `PB_CAMERA` | `mock` | `auto`는 Pi→웹캠만 시도하고 **모의 카메라로 넘어가지 않음**. 모의 영상은 `mock`으로 명시 |
| `PB_PRINTER` | `mock` | `auto`는 USB(`/dev/usb/lp0`) → 블루투스(`/dev/rfcomm0`) 순서로만 탐지. `file`(휴대폰 앱 인쇄용 저장)과 TTL(`/dev/serial0`, T7-US 전용)은 명시 |
| `PB_PRINTER_MODEL` | `s1` | `s1`(THOUSTA S1) 또는 `t7us`(이전 계획 패널 프린터) |
| `PB_PRINTER_BT` | `/dev/rfcomm0` | 블루투스 SPP 장치 |
| `PB_PRINTER_SPOOL` | `booth/print_spool` | `file` 모드 저장 폴더 |
| `PB_PRINTER_WIDTH_PX` | `384` | 인쇄 폭(점). S1 실물로 확인 |
| `PB_PRINTER_ESC7` | `0` | `1`이면 ESC 7 가열 도트 제한 명령을 보냄. 실물 지원·발열은 별도 확인 |
| `PB_ALLOW_LAN_CONTROL` | 없음 | `1`이면 LAN 단말도 화면 조작·`/stream` 허용. 기본은 LAN에서 QR 다운로드(`/p`, `/photos`, `/qr`)만. 하드웨어 API는 항상 localhost 전용 |
| `PB_PAN_DIR`, `PB_TILT_DIR` | `1` | 자동 구도 보정 방향 부호(1 또는 -1). 벤치에서 방향이 반대면 바꿈 |
| `PB_DETECT_MAX_WIDTH` | `640` | 얼굴 검출 전에 줄이는 폭(px). Pi 4 부하 감소 |
| `PB_STREAM_RETRY_COUNT` | `25` | `/stream`이 프레임 없음을 몇 번(0.1초 간격) 견딘 뒤 끊을지 |

인원이 모드와 맞지 않으면(`too_many`·`too_few`) 팬·틸트를 움직이지 않습니다. 지나가는 사람을 따라가지 않게 하기 위함입니다. 패치 내역 원문은 [공개 검증 및 범위 요약](../docs/VERIFICATION.md)에 있습니다.

## 검사와 문서

```bash
python -m unittest discover -s booth/tests -p 'test_*.py' -v
node booth/tests/ui-contract.cjs
```

API 의존성이 없으면 skip되므로 skip 수를 확인합니다. [현재 하드웨어](../docs/hardware-current/README.md) · [실측 보완](../docs/measurement-plan-r21_4.md) · [공개 검증 및 범위 요약](../docs/VERIFICATION.md) · [공개 검증 및 범위 요약](../docs/VERIFICATION.md).
