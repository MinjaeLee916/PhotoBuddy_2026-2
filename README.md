# PhotoBuddy

사람이 있는 곳으로 가서 네 컷 사진을 찍어 주는 이동형 촬영 로봇입니다. 서울대학교 2026년 2학기 메카트로닉스 수업의 4인 팀 프로젝트이고, 이 저장소는 **이민제의 개인 개발 저장소**(하드웨어 설계, ESP32 펌웨어, Python 제어 모듈, 부스 앱 개발본)입니다.

> **English summary.** PhotoBuddy is a mobile photo-booth robot built by a four-person team at Seoul National University (Fall 2026). This is Minjae Lee's personal development repository: R23 mechanical and wiring package, ESP32 firmware, a Python hardware interface with a simulated ESP32, and a booth app prototype. Start with the **[engineering portfolio (PDF)](portfolio/PhotoBuddy_Portfolio_MinjaeLee_EN.pdf)** or its [Markdown version](portfolio/PhotoBuddy_Portfolio_MinjaeLee_EN.md).

![R23 전체 모델(왼쪽)과 완성한 로봇의 뒷모습(오른쪽)](portfolio/images/r23_model_and_build.jpg)

## 현재 기준

| 항목 | 버전 |
|---|---|
| 하드웨어 | **R23** (2026-12-12, 12/16 정정) |
| 펌웨어 | ESP32 R21.4 |
| 부스 앱(개인 개발본) | R22.3 |

12/18 시연에는 별도의 팀 앱을 썼습니다. 팀 앱 코드는 이 저장소에 없습니다.

**시연 결과:** 수동 팬·틸트, 음성 안내, 8장 자동 촬영, 4장 선택·합성, QR 내려받기, 감열 인쇄, 광고·안내 화면이 동작했습니다. 바퀴 주행과 자동 팬·틸트는 행사 전 시험만 했고, 승강은 시연하지 않았습니다.

## 먼저 읽기

| 목적 | 문서 |
|---|---|
| 프로젝트 전체 (영문) | [포트폴리오 PDF](portfolio/PhotoBuddy_Portfolio_MinjaeLee_EN.pdf) · [Markdown](portfolio/PhotoBuddy_Portfolio_MinjaeLee_EN.md) |
| 하드웨어 R23, 최종 로봇과 다른 점 | [R23 안내](docs/hardware-r23/README.md) · [변경 내역](docs/hardware-r23/CHANGELOG_R23.md) · [출력 목록](docs/hardware-r23/PRINT_LIST_R23.csv) |
| 조립 (35단계) | [1 카메라 승강부](docs/hardware-r23/Manual/R23_Manual_1_Camera_Lift.pdf) · [2 하단 구동부](docs/hardware-r23/Manual/R23_Manual_2_Lower_Drive.pdf) · [3 배선과 차체](docs/hardware-r23/Manual/R23_Manual_3_Wiring_and_Body.pdf) |
| 배선 | **[실제 배선](docs/hardware-r23/Wiring/AS_BUILT_WIRING.md)** · [R23 설계 결선도](docs/hardware-r23/Manual/R23_Wiring_Diagram.pdf) · [설계 배선표 70선](docs/hardware-r23/Wiring/PhotoBuddy_Wire_List_R23.csv) |
| 부스 앱 설치와 실행 | [부스 실행 안내](booth/README.md) |
| 하드웨어 제어 모듈 `hw_link` | [사용 안내](team/C_hw_link/docs/hw_link.md) · [설계서](team/C_hw_link/docs/hw_link_design.md) |
| 제어 규칙과 통전 절차 | [R22 기준 문서](docs/hardware-current/README.md) (펌웨어 동작은 R23도 같음) |

## 하드웨어 없이 실행

Python 3.10 이상이 필요합니다. 저장소 루트에서 실행합니다(Linux·macOS 셸).

```bash
python -m pip install -r booth/requirements.txt
cd booth
PB_CAMERA=mock PB_PRINTER=mock PB_ESP32_PORT=mock PB_FRAMING_MODE=mock python app.py
```

브라우저에서 **http://127.0.0.1:5000** 을 엽니다. 배치·색상 선택 → 구도 확인 → 카운트다운 촬영 4장 → 합성·QR·인쇄 요청 순서입니다. 모의 실행은 실제 용지를 출력하지 않습니다.

## 실물을 움직이기 전에

- **핀이 빠진 채 전원이 꺼지면 카메라 캐리지가 떨어질 수 있습니다.** 잠금 복귀 스프링, 잠금 감지 스위치, 별도의 낙하 방지 장치가 없습니다.
- 전원은 `/api/hw/status`의 `power_off_safe`가 true이고 핀이 끼워진 것을 **눈으로 확인한 뒤** 끕니다.
- `LOCK`·`UNLOCK` 응답은 서보 명령 뒤 대기가 끝났다는 뜻이며, 핀이 실제로 움직였다는 확인이 아닙니다.
- 기준점은 자동으로 잡히지 않습니다. 핀을 끼운 높이(0~200 mm, 25 mm 간격)를 사람이 확인하고 `POST /api/hw/reference`에 `{"mm":100}`처럼 넣습니다.
- 실물 명령은 활성화 설정, 로컬 접근, 토큰, 축별 확인이 모두 있어야 동작합니다. [실물 제어 조건](booth/README.md#실물-제어-조건)을 먼저 읽으세요.

핀 배치: 승강 13 · 잠금 14 · 팬 26 · 틸트 27 · 왼쪽 모터 16/17 · 오른쪽 모터 18/19 · 공통 EN 21.

## 저장소 구조

| 경로 | 내용 |
|---|---|
| `portfolio/` | 영문 포트폴리오와 사진(얼굴은 모두 모자이크) |
| `docs/hardware-r23/` | **최신 하드웨어**: 조립 설명서, 결선도, 새 부품 STL, 재단도, 조립 모델, CAD 코드 |
| `booth/` | Flask 네 컷 부스 앱 개발본 |
| `booth/esp32_firmware/photobuddy_r21/` | ESP32 펌웨어 R21.4 (폴더 이름은 빌드 경로라 유지) |
| `booth/config/hardware-r21_4.json` | 하드웨어 설정값 |
| `team/C_hw_link/` | `hw_link` 제어 모듈, 방향키 운전 페이지, 가짜 ESP32, 시험 |
| `docs/hardware-current/` | R22 기준 제어 규칙과 통전 승인표 |
| `docs/measurement-plan-r21_4.md` | 실측으로 확정할 값과 순서 |
| `docs/hardware-history/`, `docs/history/`, `docs/sw-patches/`, `docs/validation/` | 이전 판과 검토 기록 |
| `photobuddy/`, `tests/` | 초기(R06) 개발 콘솔과 회귀 시험. 실물용이 아님 |

## 검사

```bash
python -m unittest discover -s tests -v
python -m unittest discover -s booth/tests -p 'test_*.py' -v
node booth/tests/ui-contract.cjs
(cd team/C_hw_link && python -m pip install -r requirements.txt && python -m unittest discover -s tests -v)
```

[GitHub Actions](https://github.com/MinjaeLee916/PhotoBuddy_2026-2/actions)가 Python 3.10·3.12 시험과 ESP32 빌드를 돌립니다. 이 검사는 소프트웨어만 확인하며 실제 모터·전기·인쇄 시험을 대신하지 않습니다.

## AI 도구 사용

코드 작성과 검토에 LLM을 활용했습니다. 자세한 범위는 [포트폴리오](portfolio/PhotoBuddy_Portfolio_MinjaeLee_EN.md) 1장에 있습니다.
