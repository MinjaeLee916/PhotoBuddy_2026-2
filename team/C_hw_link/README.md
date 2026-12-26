# team/C_hw_link — 하드웨어 인터페이스 패키지

ESP32 하드웨어를 Python 함수로 다루는 모듈의 개인 개발본이다. 이 폴더는 팀 저장소 루트와 같은 배치이고, 이 README만 이 저장소 전용이다.

- 사용 안내(팀원용): [docs/hw_link.md](docs/hw_link.md)
- 1장 설계서(12/6 회의): [docs/hw_link_design.md](docs/hw_link_design.md)
- 시험: `cd team/C_hw_link && python -m unittest discover -s tests -v` (43건)

## 이 저장소와의 관계
- `config/hardware-r21_4.json`, `firmware/photobuddy_r21/photobuddy_r21.ino`는 `booth/`의 같은 파일과 **똑같아야** 한다. CI(`hw-link` 작업)가 매 push마다 비교한다. 하드웨어 설정을 바꿀 때는 두 곳을 같이 바꾼다.
- `hw_link/esp32_link.py`는 `booth/esp32_link.py`(R22.3)를 가져와 고친 것이다. 바뀐 점: 패키지 안 상대 import, 가짜 보드 연결 구멍(`transport=`), 펌웨어 오류 코드 전달(`.code`), import 때 포트를 열지 않음, 경고 문장에서 부스 주소(`/api/hw/...`) 제거. `booth/`에서 시리얼 쪽을 고치면 여기에도 옮긴다.

## 팀 저장소에서 쓴 결과

- 펌웨어(`.ino`)는 팀 저장소에 그대로 들어갔다.
- 최종 앱의 `hw_link`는 팀원이 앱에 맞게 새로 썼고, 공개 함수 이름은 이 패키지와 같다. 그래서 이 폴더는 시연에 쓴 코드가 아니라 **개인 개발본**이다.
