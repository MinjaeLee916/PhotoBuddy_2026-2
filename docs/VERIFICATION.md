# Verification and demonstration record

The [public snapshot CI run #51973590028](https://github.com/MinjaeLee916/PhotoBuddy_2026-2/actions/runs/51973590028) on commit 58f5160 passed all seven jobs.

| Test group | Tests per environment | Boundary |
| --- | ---: | --- |
| hw_link | 43 | Python hardware interface and simulated ESP32 |
| Booth | 110 | Personal application and host/firmware regressions |
| Initial console | 32 | R06 simulator regressions |
| ESP32 | Build passed | Compiler only |

Python 3.10 and 3.12 jobs passed. Counts are from execution logs; do not count matrix runs as independent tests or infer physical performance. [Current workflow runs](https://github.com/MinjaeLee916/PhotoBuddy_2026-2/actions).

## Physical prototype — December 18

| Function | Evidence status |
| --- | --- |
| Manual pan/tilt, TTS, eight captures, four-photo selection/composition, QR download, printing, advertising/information | Reported successful live demonstration |
| Laptop-controlled chassis and automatic pan/tilt | Pre-event tests only; reliable drive unresolved on Demo Day |
| Lift | Assembled, no live lift motion; printed pin, counterweight omitted |
| Autonomous driving | Not implemented |

The approximately 80 s video was recorded after the live session: one run, not an average. The final team application and exact flashed revision are not independently verified here. See the [portfolio](../portfolio/PhotoBuddy_Portfolio_MinjaeLee_EN.md).

R22 fastener/CAD counts and [R23 static check report](hardware-r23/Assembly/Assembly_Check_v2/Check_Report.md) are design evidence. The [measurement plan](measurement-plan-r21_4.md) and [record sheet](measurement-record-r21_4.csv) are planned, not completed measurements. Remaining work includes mechanical load/fit/material validation, electrical measurements and protection ratings, reliable driving, physical lock feedback and independent lift restraint. No physical safety approval is claimed.
