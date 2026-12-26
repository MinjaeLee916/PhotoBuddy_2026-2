# PhotoBuddy HW R23 (2026-12-12, 12/16 정정)

R22 + 12/12 변경을 하나로 합친 하드웨어 패키지입니다. 무엇이 바뀌었는지는 `CHANGELOG_R23.md`를 보세요.

**12/16 정정:** 오류 점검으로 LD21 브래킷 구멍 추가, PB20-M 위 끝은 케이블타이, 재단도 모니터 구멍 위치, 설명서 1·3권 일부, 옛 문서 표시를 고쳤습니다. `CHANGELOG_R23.md` 10장.

## 최종 로봇과 다른 점 (12/18 시연 기준)

이 패키지는 12/16 정정 설계입니다. [설계 프로파일](design-profile-r23.json)과 [실제 제작·시연 프로파일](as-built-2026-12-18.json)을 구분합니다. 설계 문서와 출력 권장값은 실물 제작·운전 승인이나 실제 적용값이 아닙니다.

| 항목 | R23 설계 | 최종 로봇 |
|---|---|---|
| 앞쪽 보조 바퀴 | 앞 연장판 LD21 + 출력 캐스터 | LD21은 쓰지 않고 원래 데크 유지, 볼캐스터 2개 |
| 화면 | 14인치 세로 모니터 | iPad |
| 전선 | 16·18·22 AWG와 LAN선 | 직접 만든 배선은 신호선까지 모두 16 AWG |
| 잠금 핀 | Ø6 강철 핀 또는 출력 핀 UM22 | 출력 핀 |
| 평형추 | 0.50~0.55 kg | 달지 않음 |
| 서보 전원 | XL4015 2개 | 2개 모두 설치, 시연에는 팬·틸트용 1개만 사용 |

시연에서 승강은 움직이지 않았고, 주행은 행사 전 시험만 했으며 현장 정상 주행 문제는 미해결이었습니다.

배선도 설계와 다릅니다. **실제 배선은 [Wiring/AS_BUILT_WIRING.md](Wiring/AS_BUILT_WIRING.md)에 기록했습니다. 재제작 지침은 아닙니다.**

> **깃허브에 없는 것:** 용량 때문에 R22에서 바뀌지 않은 부품 STL(`Camera_Lift/STL`, `Lower_Drive/STL`, 약 315MB), P1S 출력판(`*/P1S_Plates`, .3mf), CAD 계산 캐시(`Source/out`), 옛 설명서(`Manual/Archive`), 카메라 승강부 원본 조립 `Camera_Lift_Assembly_q100.3mf`(53MB)는 올리지 않았습니다. 전부 들어 있는 원본 zip은 제작자가 따로 보관합니다. 조립 모델은 이 폴더의 [`Assembly/`](Assembly/README.md)에 있습니다.

## 먼저 볼 것 (순서대로)

1. `Manual/R23_Manual_1_Camera_Lift.pdf` : 카메라 이동부(승강부) 11단계
2. `Manual/R23_Manual_2_Lower_Drive.pdf` : 하단 구동부 11단계
3. `Manual/R23_Manual_3_Wiring_and_Body.pdf` : 결선 및 차체(단프라) 조립 13단계
4. `Wiring/AS_BUILT_WIRING.md` : 최종 로봇의 실제 배선
5. `Manual/R23_Wiring_Diagram.pdf` : 전체 결선도 1장 + 상세 결선도 + 배선표 70선 (설계)

설명서는 A4 가로입니다. 나사 그림이 실제 크기라서 **"실제 크기 / 100%"**로 인쇄하세요.

## 폴더

| 폴더 | 들어 있는 것 |
|---|---|
| `Camera_Lift/P1S_Plates` | 승강부 출력판 U0~U8 (.3mf, R22 그대로) · *깃허브에 없음* |
| `Camera_Lift/STL` | 승강부 부품 STL (R22 그대로) · *깃허브에 없음* |
| `Camera_Lift/STL_New` | UM22 출력 잠금 핀 (임시) |
| `Lower_Drive/P1S_Plates` | 데크 출력판 L1~L4 (R22 그대로) · *깃허브에 없음* |
| `Lower_Drive/STL` | 하단 R22 부품 중 지금도 쓰는 것 · *깃허브에 없음* |
| `Lower_Drive/STL_New` | LD20A·LD20B·QC-H1·QC-H2·LD21L·LD21R·LD17b rev2 |
| `Body/STL_New` | 철봉 발·마운트(PB19), 모니터 받침판·인화기 선반(PB20), 전장판(PB16), 단프라 소품(PB18) |
| `Body/PB17_S1_Cradle` | 인화기 받침 (R22 그대로) |
| `Body/Drawings` | 단프라 재단도 |
| `Wiring` | 실제 배선 문서, 설계 배선표 CSV, 결선 그림 |
| [Firmware](Firmware/README.md), [Budget](Budget/README.md), `Review`, `Manual/Records` | 펌웨어 원본 링크, 구매 집계, 과거 CAD 검토 및 R23 기록표. R22 원본 설명서·기록표는 [이전 설계 폴더](../hardware-current/README.md)에 일원화 |
| [Source](Source/README.md) | R22/R23 CAD 생성·검사·설명서 코드 및 재현 범위 |
| `Obsolete.md` | 이제 쓰지 않는 부품 목록 (파일은 R22 폴더에만 있음) |

## 출력 목록 (요약)

- **새로 뽑기:** QC-H1·H2 → LD20A ×2(+예비 2), LD20B ×2 → LD21L·R → 앞 캐스터 한 벌(LD11~14, LD18) → PB19-F L·R, PB19-T L·R → PB20-M, PB20-P → PB18-W, PB18-L ×4, PB18-S. 필요하면 UM22, PB16-A·B, PB18-SW·G.
- **다시 뽑기:** LD17b rev2 ×2 (첫 버전은 데크 구멍과 안 맞음).
- **그대로:** 이미 뽑은 R22 부품 전부 (데크, LD05, LD06, LD09, 뒤 캐스터, LD15, LD16, 승강부 UM01~UM21, PB17 받침).
- 출력 설정은 `PRINT_LIST_R23.csv`에 있습니다.

## 좌표

로봇 기준: x 오른쪽(+), y 뒤쪽(+), z 지면에서 위. 바퀴축 y 0, z 42.5. 단프라 규격 페이지의 "상자" 좌표는 y + 125, z - 30.
