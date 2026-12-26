# PhotoBuddy

**Mechanical Design & Hardware–Software Integration of a Mobile Photo Booth Robot**

Seoul National University · Mechatronics · Fall 2026 · Four-person team

[한국어](README_KO.md) · [Engineering portfolio (PDF)](portfolio/PhotoBuddy_Portfolio_MinjaeLee_EN.pdf) · [Portfolio and evidence notes](portfolio/PhotoBuddy_Portfolio_MinjaeLee_EN.md)

[![CI](https://github.com/MinjaeLee916/PhotoBuddy_2026-2/actions/workflows/tests.yml/badge.svg)](https://github.com/MinjaeLee916/PhotoBuddy_2026-2/actions/workflows/tests.yml)

PhotoBuddy explores bringing a photo booth to visitors through a mobile platform and adjustable camera. This public repository presents **Minjae Lee's mechanical design, electrical integration, ESP32 firmware and Python hardware-interface development**, not the final team's application.

![R23 CAD model and fabricated robot](portfolio/images/r23_model_and_build.jpg)

## Engineering highlights

| Deliverable | Scope |
| --- | --- |
| **200 mm** | Nominal camera lift travel; rack/sector gear and mechanical lock, not a measured live stroke |
| **113 fastener axes** | R22 geometric checks; seven fastener-related design issues addressed |
| **50 CAD parts / 17 print plates** | R22 design output, not a count of parts fabricated |
| **35 assembly steps** | R23 documentation across three manuals |
| **43 regression tests** | Personal `hw_link` interface and simulation; not physical validation |

My work included the camera lift and locking mechanism, LD20A/B drivetrain redesign, CAD and assembly-fit reviews, power distribution, firmware and the host–MCU interface.

## Demonstration and limits

On December 18, the team demonstrated manual pan/tilt, voice guidance, eight-shot capture, four-photo selection/composition, QR download, thermal printing and advertising/tourist-information screens. Laptop-controlled driving and automatic pan/tilt were tested before the event only. Reliable chassis motion remained unresolved on Demo Day. The assembled lift used a printed locking pin, with the counterweight omitted; lift motion was not demonstrated. Autonomous driving was not implemented.

![Photo strips from the demonstration](portfolio/images/photo_output.jpg)

The personal booth prototype in this repository uses a four-shot workflow. The final team app is a separate codebase and is not included here.

## Explore the project

| Area | Start here |
| --- | --- |
| Portfolio | [PDF, R8 snapshot](portfolio/PhotoBuddy_Portfolio_MinjaeLee_EN.pdf) · [Markdown and public-release clarifications](portfolio/PhotoBuddy_Portfolio_MinjaeLee_EN.md) |
| R23 mechanical design | [Hardware overview](docs/hardware-r23/README.md) · [Revision history](docs/hardware-r23/CHANGELOG_R23.md) · [Assembly models and checks](docs/hardware-r23/Assembly/README.md) |
| Assembly documentation | [Camera lift](docs/hardware-r23/Manual/R23_Manual_1_Camera_Lift.pdf) · [Lower drive](docs/hardware-r23/Manual/R23_Manual_2_Lower_Drive.pdf) · [Wiring and body](docs/hardware-r23/Manual/R23_Manual_3_Wiring_and_Body.pdf) |
| Electronics | [R23 design wiring](docs/hardware-r23/Manual/R23_Wiring_Diagram.pdf) · [As-built record](docs/hardware-r23/Wiring/AS_BUILT_WIRING.md) |
| Software | [ESP32 R21.4](booth/esp32_firmware/photobuddy_r21/photobuddy_r21.ino) · [Python hardware interface](team/C_hw_link/README.md) · [Booth prototype](booth/README.md) |
| Evidence and scope | [Documentation index](docs/README.md) · [CAD source scope](docs/hardware-r23/Source/README.md) · [Verification](docs/VERIFICATION.md) |

**Baseline:** R23 mechanical/electrical design (December 12, corrected December 16); personal ESP32 firmware R21.4 and software R22.3. [Actual build profile](docs/hardware-r23/as-built-2026-12-18.json) is separate from the [R23 design profile](docs/hardware-r23/design-profile-r23.json) and the legacy runtime profile. The actual flashed revision is unverified.

## Run the software without hardware

Python 3.10+; Linux/macOS shell. From the repository root:

```bash
python -m pip install -r booth/requirements.txt
cd booth
PB_CAMERA=mock PB_PRINTER=mock PB_ESP32_PORT=mock PB_FRAMING_MODE=mock python app.py
```

Open http://127.0.0.1:5000. Mock mode does not move a robot or print paper. See the [booth guide](booth/README.md).

## Verification and safety

The [initial public CI run](https://github.com/MinjaeLee916/PhotoBuddy_2026-2/actions/runs/51973590028) passed seven jobs: Python 3.10/3.12, 43 hardware-interface tests, 110 booth tests, 32 initial-console tests per environment and the ESP32 build. These are software checks, not physical or final-team-app validation.

**Course/research prototype only.** The CAD, historical wiring and command interlocks are not approved construction or operating instructions. The lift lacks physical lock feedback and independent fall protection. A loaded carriage must be mechanically supported before work or power changes. Logical `LOCK=1` and `power_off_safe` do not prove physical pin engagement; STOP is not a physical emergency-stop circuit. See the [as-built limitations](docs/hardware-r23/Wiring/AS_BUILT_WIRING.md).

Some original CAD inputs and print plates are not published. [Source notes](docs/hardware-r23/Source/README.md) explain reproducibility limits.

## Attribution

This is a four-person course project. The public repository focuses on my own engineering work; the final team application is not distributed here. LLMs (Claude and Gemini) assisted with design calculations, CAD scripts, code and review, as disclosed in the portfolio. The original development history is kept separately; this repository is a curated public snapshot. No blanket reuse license or authorization for third-party/team assets is implied.
