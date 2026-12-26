# PhotoBuddy

[English](README.md) · [영문 포트폴리오 PDF](portfolio/PhotoBuddy_Portfolio_MinjaeLee_EN.pdf)

서울대학교 2026년 2학기 메카트로닉스 4인 팀 프로젝트. 이동형 사진 부스와 카메라 자세 조정 기구를 개발했다. 이 저장소는 이민제의 개인 하드웨어·펌웨어·제어 인터페이스 개발 산출물을 공개한 것이다. 최종 팀 앱은 포함하지 않는다.

![R23 CAD와 제작물](portfolio/images/r23_model_and_build.jpg)

## 주요 설계 성과

- 공칭 200 mm 카메라 승강 행정, 랙–섹터기어 및 스카치요크 잠금 기구.
- R22 CAD 부품 50종, 출력판 17개, 체결축 113개 검토 및 문제 7건 수정.
- R23 LD20A/B 구동축 재설계, 정적 조립 검사, 조립설명서 3권·35단계.
- ESP32 R21.4 펌웨어, Python `hw_link` 및 43개 자동 회귀 시험.

수치는 설계 또는 소프트웨어 검증 성과이며 실측 성능을 뜻하지 않는다.

## 최종 시연 (12월 18일)

수동 팬·틸트, TTS, 8장 촬영, 4장 선택·합성, QR 다운로드, 감열 인화, 광고·관광 안내는 현장에서 작동했다. 차체 수동 구동 및 자동 팬·틸트는 사전 시험만 진행했으며 현장 정상 주행 문제는 미해결이었다. 승강부는 출력 잠금 핀으로 조립했으나 균형추를 설치하지 않았고 승강은 시연하지 않았다. 자율주행은 미구현이다.

## 자료 안내

- [R23 하드웨어 설계](docs/hardware-r23/README.md) · [실제 배선 기록](docs/hardware-r23/Wiring/AS_BUILT_WIRING.md)
- [개인 부스 앱](booth/README.md) · [하드웨어 제어 인터페이스](team/C_hw_link/README.md)
- [검증 결과](docs/VERIFICATION.md) · [자료 탐색](docs/README.md)
- [영문 포트폴리오 원고 및 공개본 정정 안내](portfolio/PhotoBuddy_Portfolio_MinjaeLee_EN.md)

실물 없이 모의 실행하는 방법은 [영문 README](README.md#run-the-software-without-hardware)를 참고한다. 이 프로젝트는 수업용 시제품이며, 전장·잠금·낙하방지·구동 안정성에 관한 제작/운전 승인을 받은 제품이 아니다. 소프트웨어 정지와 논리 잠금 상태가 물리적 안전을 보장하지 않는다.

설계·코드·검토에는 LLM을 활용했다. 개인 기여 및 팀 작업 범위는 포트폴리오에 명시되어 있다.
