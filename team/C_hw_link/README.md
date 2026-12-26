# hw_link — 하드웨어 인터페이스 패키지

ESP32 하드웨어를 Python 함수로 다루는 모듈의 개인 개발본이다. 이 폴더는 팀 저장소 루트와 같은 배치이고, 이 README만 이 저장소 전용이다.

- 사용 안내(팀원용): [docs/hw_link.md](docs/hw_link.md)
- 1장 설계서(12/6 회의): [docs/hw_link_design.md](docs/hw_link_design.md)
- 시험: `cd team/C_hw_link && python -m unittest discover -s tests -v` (43건)

## 이 저장소와의 관계
- `config/hardware-r21_4.json`, `firmware/photobuddy_r21/photobuddy_r21.ino`는 `booth/`의 같은 파일과 **똑같아야** 한다. CI(`hw-link` 작업)가 매 push마다 비교한다. 하드웨어 설정을 바꿀 때는 두 곳을 같이 바꾼다.
- `hw_link/esp32_link.py`는 `booth/esp32_link.py`(R22.3)를 가져와 고친 것이다. 바뀐 점: 패키지 안 상대 import, 가짜 보드 연결 구멍(`transport=`), 펌웨어 오류 코드 전달(`.code`), import 때 포트를 열지 않음, 경고 문장에서 부스 주소(`/api/hw/...`) 제거. `booth/`에서 시리얼 쪽을 고치면 여기에도 옮긴다.

## 팀 저장소에서 쓴 결과

- 개인 R21.4 펌웨어와 제어 인터페이스를 팀에 전달했다. 최종 팀 앱 원본 및 실제 플래싱 버전은 이 공개 저장소에서 검증할 수 없다.
- 이 폴더는 **개인 개발·독립 배포본**이다. 기존 경로는 실행·CI 호환성을 위해 유지한다. [검증 범위](../../docs/VERIFICATION.md)를 참고한다.
