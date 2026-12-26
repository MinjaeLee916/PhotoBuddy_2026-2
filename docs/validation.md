# 검증 기록

> **Historical R06 development-console reference.** Not R23 hardware, R22.3 booth or the final team application. See [current verification](VERIFICATION.md).

2026-11-15 / Linux 개발 환경 / Python 3.12.14 / Pillow 13.0.0

| 항목 | 결과 |
|---|---|
| `python -m unittest discover -s tests -v` | **16개 통과**, 약 18초 |
| `python -m compileall -q photobuddy` | 통과 |
| `node --check photobuddy/web/app.js` | 통과 |
| `python -m pip wheel --no-deps --no-build-isolation .` | wheel 생성 성공 |
| 설치 패키지 리소스 | HTML/CSS/JS·설정 포함 및 App 초기화 확인 |
| 플로차트 SVG | XML 구문 검증 통과 |
| GitHub Actions | Python 3.10/3.12 자동 검사 구성. [원격 실행 결과](https://github.com/MinjaeLee916/PhotoBuddy_2026-2/actions)에서 각 커밋 상태 확인 |

## 자동 검증한 동작

- 10Hz 카메라 입력과 50Hz 제어 루프에서도 기본 위치로부터 정렬·촬영 완료.
- 안정 확인 후 3·2·1 안내 이벤트가 한 번씩 발생하고 한 번만 저장 완료 처리.
- 인물 이탈·다중 인물·영상 정지 시 카운트다운 취소.
- 오래된 영상 이후 새 프레임으로 안정 확인을 다시 시작.
- 정지 이후 늦게 도착한 촬영 결과 배제, 취소 명령으로 정지 상태를 숨기지 않음.
- 승강 중·상승 상태에서 주행 거부, 주행 펄스 제한시간 경과 시 정지.
- 실제 카메라 모드에서 구동 명령 거부.
- NaN·무한대·범위 밖 입력 거부.
- 연결 복구 후 자동 재시작하지 않음.
- HTTP를 통한 기본 모의 정렬 → 사진 저장 → 흑백 파일 생성 → 재촬영.
- 저장 JPEG의 800×600 크기 및 인화용 PNG의 384px 폭·1비트 형식 확인.
- 잘못된 토큰·외부 Origin·잘못된 JSON 명령·파일 경로 요청 거부.

## 아직 검증하지 못한 부분

브라우저 자동 실행을 시도했으나 이 환경에서 Chromium의 로컬 소켓 생성이 거부되어 실행되지 않았습니다. 프런트엔드는 JavaScript 구문 검사까지만 완료했습니다. 화면 배치·버튼 흐름·한국어 음성·효과음은 실제 브라우저 수동 검증이 필요합니다.

USB/Pi 카메라, MediaPipe 모델 추론, Raspberry Pi4 성능, 브라우저 한국어 음성, ESP32·모터·센서·실물 프린터는 검증하지 않았습니다. GitHub Actions의 Python 3.10/3.12 행렬은 실행 설정이며 로컬에서 확인한 Python 버전은 3.12입니다.

## 첫 실행 수동 확인

1. 소리 켜기 → 촬영 시작 → 숫자와 음성, 저장 완료 알림을 확인.
2. 카운트다운 중 인원을 0명 또는 2명으로 바꾸면 취소되는지 확인.
3. 영상 멈춤 체크 후 촬영 취소, 해제 후 다시 촬영.
4. 정지 → 초기화 전 촬영 거부, 초기화 후 새 시작.
5. 사진 저장·재촬영·인화 PNG 다운로드 확인.
6. 스마트폰 폭 화면에서 제어 버튼과 결과가 잘 보이는지 확인.
