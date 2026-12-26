# As-built wiring record — December 2026

**실제 제작 기록이며 재제작·통전 승인 지침이 아니다.** R23 [설계 결선도](../Manual/R23_Wiring_Diagram.pdf) 및 [70항목 배선표](PhotoBuddy_Wire_List_R23.csv)와 구분한다. 최종 시연 당시 모든 전압·전류·보호 정격을 측정한 기록은 확보되지 않았다.

## Electrical topology (reported build)

The diagram shows the electrical relationship, not physical cable order or an approved schematic. The loads were wired in parallel; the prototype used module input terminals as physical pass-through points.

```mermaid
flowchart TD
    BAT["12 V battery (design)"] --> F["Main fuse installed; rating unverified"]
    F --> SW["Switch / 12 V distribution"]
    SW --> BL["BTS7960 L"]
    SW --> BR["BTS7960 R"]
    SW --> X1["XL4015 A"]
    SW --> X2["XL4015 B"]
    SW --> DC["5 V converter (tested route)"]
    BL --> ML["Left DC motor"]
    BR --> MR["Right DC motor"]
    X1 --> SL["Lift / lock servos"]
    X2 --> SP["Pan / tilt servos"]
    DC -.-> PI["Pi 4: final supply route unverified"]
    ALT["External supply / power bank tested"] -.-> PI
    PI -->|USB| ESP["ESP32 (reported)"]
    PI -->|FFC| CAM["Camera"]
    PI -.->|Bluetooth, reported team workflow| PR["S1 printer, internal battery"]
    ESP --> SIG["Signal distribution / breadboard"]
```

Common signal ground was intended; the two converter positive outputs were not joined. The graphic does not confirm the final Pi supply path or every connection.

| Item | R23 design | Reported final build |
| --- | --- | --- |
| 12 V distribution | T+/T− terminals | Module input-terminal daisy chain (electrical parallel) |
| Servo rails | XL4015 A/B, nominal 5 V, TS-A/TS-B | Two converters installed; pan/tilt branch demonstrated live |
| Signal distribution | LAN harness | Breadboard |
| BTS logic VCC | Converter D1 | ESP32 5 V via breadboard, as recorded; capability unverified |
| Hand-made wires | Mixed AWG / LAN | All hand-made power and signal wires 16 AWG; factory leads not measured |
| Display | 14-inch monitor | iPad |
| Printer | Pi USB in design | Bluetooth thermal printing demonstrated by team; exact implementation not audited |
| Protection | 10 A main fuse in R23 design | Main fuse installed; actual rating unverified |

## Personal firmware pin contract (R21.4)

| Function | GPIO |
| --- | --- |
| Left RPWM / LPWM | 16 / 17 |
| Right RPWM / LPWM | 18 / 19 |
| Common motor enable | 21 |
| Lift / lock | 13 / 14 |
| Pan / tilt | 26 / 27 |

The personal firmware and design pin map agree. The exact revision flashed to the final robot is not established.

## Unverified safety limits

- Pass-through terminals and multiple-conductor terminations need component-rated connections, strain relief, insulation and cumulative-current review. Wire gauge alone does not establish terminal or breadboard ratings.
- Servo rail load, converter thermal capacity, main/branch protection, common-ground paths and USB/VBUS backfeed require measurement and review.
- The lift lacks physical lock feedback and independent fall protection. It used a printed pin of unverified strength; the counterweight was omitted. The loaded carriage must be mechanically supported before work or power changes. A logical lock status cannot verify pin engagement.
- STOP disables drive output upon firmware processing and retains the last servo PWM commands; it is not a hard emergency-stop or a general authorization to remove power.

See [as-built profile](../as-built-2026-12-18.json), [measurement plan](../../measurement-plan-r21_4.md), and [verification summary](../../VERIFICATION.md).
