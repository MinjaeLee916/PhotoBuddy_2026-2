> 보관용 스냅샷입니다. 현재 실행 지침은 저장소 루트 README와 booth/README를 따르세요.

# 2026년 11월 30일 하드웨어 기준 반영

최신 설계는 HW 패키지 R21.4(스위치 없음: 랙 끝 턱 + 잠금 대기시간) 기준입니다. [현재 기준과 변경점](../../docs/hardware-current/README.md)을 먼저 확인하세요. R21.2 문서는 docs/hardware-history에 보관했습니다. 기존 R21 예산·서보4.8V·100cm FFC 고정 지침은 최신 기준이 대체합니다. 자동 승강의 실물 승인 상태는 아닙니다.

# R21 네컷 부스 통합 업데이트

2026-11-22: 업로드된 R20.3 부스를 하드웨어 R21 기준으로 보완했습니다. [실행 안내](../../booth/README.md) · [분석과 검증](../../docs/r21-integration-analysis.md). 기존 개발 콘솔과 분석 기록은 아래에 보존합니다. 실제 Pi·보드·모터·인쇄 통합 시험 완료를 뜻하지 않습니다.

# 2026 PhotoBuddy

2026-2 메카트로닉스 PhotoBuddy 프로젝트 — 인물 인식, 자동 구도 조정, 촬영 카운트다운, 로봇 제어 및 사진 출력 소프트웨어 개발.

R06 하드웨어 설계를 바탕으로 만든 촬영 로봇 개발 콘솔입니다. **현재 버전은 시뮬레이터와 실제 카메라 관찰 모드**를 제공합니다. Pi–ESP32 통신·실물 모터·프린터 구동은 아직 구현하지 않았습니다.

## 바로 실행

Python 3.10 이상이 필요합니다. 모의 모드는 카메라·ESP32·AI 모델 없이 실행됩니다.

```bash
git clone https://github.com/MinjaeLee916/PhotoBuddy_2026-2.git
cd PhotoBuddy_2026-2
python -m venv .venv
# macOS / Linux
source .venv/bin/activate
# Windows PowerShell에서는: .venv\Scripts\Activate.ps1
python -m pip install -e .
python -m photobuddy.server
```

브라우저에서 **http://127.0.0.1:8080**을 엽니다. 기본적으로 이 컴퓨터에서만 접속할 수 있습니다.

1. `소리 켜기`를 누릅니다. 브라우저의 한국어 음성을 사용하며, 음성이 없거나 브라우저가 제한하면 숫자 화면만 표시될 수 있습니다.
2. `촬영 시작`을 누르면 가상 인물을 팬·틸트로 정렬합니다.
3. 구도가 1.2초 동안 안정되면 **3 → 2 → 1 → 촬영**합니다.
4. 결과를 확인해 저장·재촬영하거나 `인화용 흑백 파일 만들기`를 누릅니다.
5. 촬영 중 인물 위치·인원·영상 멈춤을 바꿔 카운트다운 취소를 실험할 수 있습니다.

원본 JPEG와 인화용 PNG는 실행 위치의 `runtime/`에 저장합니다. 이 폴더는 Git에서 제외되며 자동 삭제되지 않습니다. 보관 기간은 사용자가 관리해야 합니다. `--output <폴더>`로 위치를 바꿀 수 있습니다.

## 구현 범위

| 기능 | 현재 상태 |
|---|---|
| 개발 대시보드, 상태 표시, 수동 조작 | 구현. 브라우저 수동 점검은 아직 필요 |
| 구도 정렬, 안정 판정, 취소 가능한 카운트다운 | 모의 영상으로 자동 검증 |
| “3, 2, 1, 찰칵” 음성·효과음 | 브라우저 코드 구현, 실제 청음 미검증 |
| 사진 저장, 재촬영 | 실제 JPEG 파일 생성·검증 |
| 인화용 파일 | 384px 폭의 1비트 흑백 PNG 생성·검증 |
| USB 카메라 + MediaPipe | 선택 어댑터 구현, 장치·모델 추론 미검증 |
| Raspberry Pi Camera + Picamera2 | 선택 어댑터 구현, Pi4 실기 미검증 |
| 팬·틸트·승강·잠금·주행 | 시뮬레이션만 구현 |
| ESP32 제어 펌웨어·시리얼 연결 | 미구현. [인터페이스 설계](../../docs/hardware-interface.md) |
| 실제 프린터 출력·QR 전송 | 미구현 |

사진은 현재 **분석에 사용한 카메라 프레임**을 저장합니다. 고해상도 스틸 촬영, 자동초점 완료 확인, 센서 노출 시점과 셔터음 동기화는 후속 작업입니다. “찰칵”은 저장 완료 알림입니다.

## 알고리즘

```mermaid
flowchart TD
    A[촬영 시작] --> B[구도 정렬]
    B --> C{1명 감지·구도·잠금 정상}
    C -->|아니요| B
    C -->|예| D[1.2초 안정 확인]
    D --> E{조건 유지}
    E -->|아니요| B
    E -->|예| F[3·2·1 안내]
    F --> G{조건 유지}
    G -->|아니요·영상 지연| B
    G -->|예| H[프레임 저장]
    H --> I[결과 확인]
    I -->|재촬영| B
    I -->|인화 파일| J[흑백 PNG 생성]
```

정지·연결 단절은 촬영 세션을 무효화합니다. 저장 작업이 늦게 끝나도 이전 세션의 사진을 새 결과로 채택하지 않습니다. 정지 후에는 초기화와 새 촬영 명령이 필요합니다.

[알고리즘 이미지](../../docs/flowchart.svg) · [소프트웨어 구조](../../docs/architecture.md) · [R06 연동 준비](../../docs/hardware-interface.md) · [검증 기록](../../docs/validation.md) · [상세 코드 분석과 개선 계획](../../docs/software-analysis-r01.md) · [P1 수정·재검증 기록](../../docs/p1-verification-r2.md)

## 실제 카메라 관찰 모드

먼저 [공식 Pose Landmarker 문서](https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker/python)에서 `pose_landmarker_lite.task` 모델을 준비합니다. 모델 파일은 저장소에 포함하지 않습니다. 라이브러리 wheel은 OS·CPU·Python 조합에 따라 지원이 다릅니다. 아래 경로는 구현했지만 이 개발 환경에서는 실제 카메라와 추론 모델로 검증하지 못했습니다.

```bash
python -m pip install -e '.[vision]'
python -m photobuddy.server --source webcam --device 0 --model /path/to/pose_landmarker_lite.task
```

Pi Camera는 Raspberry Pi OS의 Picamera2 설치가 필요합니다. [공식 카메라 문서](https://www.raspberrypi.com/documentation/accessories/camera-software.html)와 [Picamera2 설치 안내](https://github.com/raspberrypi/picamera2#installation)를 먼저 확인하세요. 시스템 Picamera2를 사용하는 경우 가상환경을 `--system-site-packages`로 만들고, 해당 Pi OS·Python에서 MediaPipe가 설치되는지 확인해야 합니다.

```bash
python -m photobuddy.server --source picamera2 --model /path/to/pose_landmarker_lite.task
```

이 모드에서는 사람이 카메라·인물 위치를 수동으로 조정합니다. 전신 모드는 머리 기준점·어깨·손목·골반·발목·발끝, 상반신 모드는 머리 기준점·어깨·손목·골반의 가시성을 확인합니다. 감지된 인원이 1명일 때만 진행하며, 신원 추적이나 화면 밖 인원 검출은 보장하지 않습니다. 두 명까지 추정하는 모델의 검출 결과를 사용합니다.

## 개발·검증

```bash
python -m unittest discover -s tests -v
python -m compileall -q photobuddy
# Node.js가 있는 경우 프런트엔드 문법 검사
node --check photobuddy/web/app.js
```

- `photobuddy/core.py`: 시간·관측값을 입력받는 촬영 상태 머신, 구동 제한.
- `photobuddy/camera.py`: 합성 카메라, USB/Picamera2 어댑터.
- `photobuddy/server.py`: 로컬 HTTP API, 영상·제어·저장 작업.
- `photobuddy/web/`: 외부 CDN 없이 동작하는 HTML/CSS/JavaScript.
- `photobuddy/config/r06.json`: 설계 기반 후보값. 실물 보정값이 아님.
- `tests/`: 타이밍, 중단, 입력 검증, HTTP, 이미지 출력 검증.

## 저장소와 자동 검사

개발 저장소: [MinjaeLee916/PhotoBuddy_2026-2](https://github.com/MinjaeLee916/PhotoBuddy_2026-2)

`main`에 개발 콘솔, 설정, 테스트, 설계 문서를 함께 관리합니다. `.github/workflows/tests.yml`은 push와 pull request 시 Python 3.10/3.12에서 자동 검사를 실행하도록 설정했습니다. 실행 결과는 [Actions](https://github.com/MinjaeLee916/PhotoBuddy_2026-2/actions)에서 확인하세요. 실제 카메라·모터·프린터 검증은 별도로 진행해야 합니다.

## 프로젝트 배경

이전 [GeekSeek 로봇 해커톤 프로젝트](https://github.com/robotic-us/1st-robot-hackathon_geekseek)를 참고한 새 구현입니다. 이전 저장소의 코드·음성 파일·사진을 복사하지 않았습니다. R06 설계 기준은 `PhotoBuddy_Hardware_Master_Plan_R06_20261113.docx` 및 R06 구매 계획을 바탕으로 정리했습니다. 하드웨어 문서 원본은 포함하지 않습니다.
