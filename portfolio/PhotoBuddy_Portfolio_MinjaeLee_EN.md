# PhotoBuddy — Mechanical Design and Hardware–Software Integration of a Mobile Photo Booth Robot

> **MECHANICAL DESIGN · EMBEDDED CONTROL · ROBOTICS**  
> **Minjae Lee** · Seoul National University · Fall 2026 — Mechatronics Engineering Project (Team 2, four members)  
> **Period**: Fall 2026 course; PhotoBuddy concept development documented from October 11 to December 18 (simulator, fabrication, and integration concentrated between November 15 and December 18)  
> **Portfolio revision**: R8 — December 27, 2026 (public Markdown clarifications; the PDF remains the original dated R8 snapshot)  
> **Development repository**: [github.com/MinjaeLee916/PhotoBuddy_2026-2](https://github.com/MinjaeLee916/PhotoBuddy_2026-2)

| Baseline Category | Version / Scope |
| :--- | :--- |
| **Mechanical design** | HW R22 → R23 (Dec 12 release, Dec 16 corrections) |
| **Embedded firmware (personal baseline)** | ESP32 R21.4 |
| **Personal integration module** | SW R22.3 / `hw_link` |
| **Final demonstration** | Team-integrated application (separate codebase from personal SW R22.3) |

---

## 1. Project Overview and Demonstration Scope

PhotoBuddy is a vision-assisted mobile photo booth robot integrating a two-wheel differential-drive base, a vertical camera lift designed for 200 mm travel with two-axis pan/tilt, a touch display (an iPad in the demonstration), and a Bluetooth thermal printer. The design aims to bring the booth to visitors through operator-controlled driving, rather than requiring them to find a fixed booth or ask a stranger for a photo. **On December 18, the team successfully demonstrated manual camera pan/tilt, voice guidance, eight-shot automatic capture, four-photo selection and composition, QR generation with actual photo download, on-site thermal printing, and advertising/tourist-information screens.** Laptop-controlled chassis motion and person-detection-based automatic pan/tilt were tested before the event but were not demonstrated live. Reliable chassis motion remained unresolved on Demo Day; the lift was assembled with a printed locking pin, but lift motion was not demonstrated and the counterweight was omitted from the demonstration configuration.

- **Key engineering deliverables (design and interface verification)**:
  - **200 mm** — Camera lift travel (*nominal design travel*)
  - **113** — R22 fastener axes geometrically validated (*7 R22 fastener-related design issues resolved*)
  - **50** — R22 CAD parts across 17 print plates (*R22 design output*)
  - **43** — Automated regression tests for the `hw_link` hardware interface and `FakeHW` simulation
- **Capture-to-print workflow**: Start → select frame → eight automatic exposures → select four → compose the photo strip → generate QR and download photos → print. The application used five-second capture countdowns and a reported 24-hour gallery retention setting; expiry was not independently tested. The idle-screen design included course highlights, Building 301 campus wayfinding, nearby restaurants, and corporate advertising.
- **Recorded demonstration timing**: A video filmed after the live session shows one complete workflow in about 80 seconds (one run, not an average).
- **Evidence boundary**: Live results, pre-event tests and CAD/software checks are distinguished in Section 8.1. LLMs (Claude, Gemini) assisted with code authoring/review, design calculations, and CAD scripts; I was responsible for engineering decisions, tolerance assessment, CAD revisions, and on-site hardware integration.

![Final robot front](images/final_robot.jpg)

*Figure 1. Final robot with the iPad screen. Faces are blurred.*

![Capture-to-print steps](images/capture_flow.jpg)

*Figure 2. Capture-to-print steps from the demonstration video: start, frame, countdown, photo selection, QR, and print.*

![Photo strip outputs](images/photo_output.jpg)

*Figure 3. Color strip delivered by QR (left) and thermal print (right).*

---

## 2. System Architecture and Personal Scope

The upper perception and service layer (Raspberry Pi 4) and the embedded motion-control layer (ESP32) are decoupled across a USB serial interface, enabling parallel application development and hardware verification.

| Layer | Components | Role and Interface |
| :--- | :--- | :--- |
| **Upper computing (Pi 4)** | Raspberry Pi 4B (4 GB), Camera Module 3 (CSI/FFC), iPad touch screen (demo), THOUSTA S1 Bluetooth thermal printer | Capture session, face detection/framing evaluation (YuNet reported for team development, exact final implementation unverified), four-photo strip composition, QR gallery, thermal print, ad UI |
| **Embedded motion control (ESP32)** | ESP32 DevKitC WROOM-32D (R21.4 personal firmware baseline) | Control of four servo channels (MG996R: lift, lock, pan, tilt), differential drive (two 12 V 1/90 gear motors + two BTS7960), command interlocks |
| **Power distribution** | 12 V 7 Ah lead-acid battery (ES7-12) design baseline; two XL4015 servo converters; installed fuse | Direct 12 V motor branch and separate 5 V servo/compute rails in the design. Two XL4015 converters were installed; only the pan/tilt branch was used in the live demo (Section 7.1). |

### Final As-Built Configuration

| Subsystem | R23 design | Final build / demo configuration |
| :--- | :--- | :--- |
| Lift and lock | Steel pin or UM22 printed fallback; 0.50–0.55 kg counterweight designed | UM22 printed pin installed; counterweight omitted; no live lift motion |
| Camera head and servo power | Two XL4015 branches (lift/lock and pan/tilt) | Both installed; only pan/tilt branch used in the live demo |
| Drive and support | LD20A/B, LD21 front extension, two printed casters | Revised shaft/hub fabricated and assembled; original deck retained; two ball casters after printed-caster trial |
| Display and printer | Portrait 14-inch display and THOUSTA S1 shelf | iPad UI and THOUSTA S1 printing service |
| Power and wiring | R23 mixed 16/18/22 AWG and LAN cable; 10 A main fuse specified | All manually installed power and signal wiring 16 AWG; main fuse installed; power supply and power-bank trials |

### Personal Contributions (Hardware & Control Integration)

| Area | Deliverables and Engineering Contributions | Verification Status |
| :--- | :--- | :--- |
| **Mechanical design** | Differential-drive base, 200 mm lift and Scotch-yoke lock, two-axis pan/tilt, display/printer mounts, 3 mm corrugated-plastic shell, Dec 12 modular LD20A/B shaft and hub redesign | Dec 8 lift trial assembly; final shaft/hub redesign used in fabrication; actual configuration above |
| **Manufacturing & tolerances** | Top-down master model (PB00), 17 Bambu P1S split print plates, tolerance coupons (`QC-L1–L3`, `QC-U1–U5`), geometric validation of 113 fastener axes, R22 print and fit checks; three R23 assembly manuals (35 steps) and wiring diagram | Seven R22 fastener issues resolved; R23 shaft/hub and body fit review completed at the CAD level |
| **Electronics & procurement** | 12 V→5 V rail separation, signal wiring (earlier switch-removal and 64-wire layout checks; R23 70-entry wiring schedule), Dec 4 procurement baseline (KRW 489,281 / 500,000 cap) | Dec 15 wiring guidebook distributed, swapped limit-switch pins corrected in the earlier revision; all manually installed wiring used 16 AWG; split servo supplies and main fuse installed |
| **Embedded firmware & control** | ESP32 R21.4 firmware (9 commands, 300 ms drive lease, interlocks), Python `hw_link` API, FastAPI driving page, `FakeHW` simulation | 43 automated regression tests (`hw_link`); firmware shared with the team |

> UI, vision, photo composition, and business planning were shared with three teammates. I supplied the ESP32 firmware and Python control interface. The project handoff record reports a teammate's adaptation of the interface for the team app. Final team repository contents, exact API equivalence and flashed firmware were not independently verified for this public release.

---

## 3. Mechanical Design Evolution and Trade-Offs

Each revision followed one structured loop: **functional requirements → kinematics and power sizing → purchased-part and printer constraints → CAD and tolerance validation → control-interface update → test plan**. Explicit version control (`R06 → R23`) kept legacy specifications (300 mm travel, 80 wires, limit-switch homing, 608ZZ bearings) out of the active baseline.

| Date / Version | Engineering Decisions and Problems Resolved | Verification / Output |
| :--- | :--- | :--- |
| **Oct 11 – Nov 15** (Early / R06) | Planned around GeekSeek reference; drafted Nov 5 detailed design (380×320×500 mm body, 200 mm lift). Evaluated 300 mm lift candidate (R06), then converged on one buildable prototype. | Virtual-person simulator for framing and countdown (Nov 15) |
| **Nov 22 – 30** (R21 / R21.2 v2) | Virtual assembly of two-plane compound gear (40T→24T/48T→rack) revealed a **4.5° gear-axis mismatch and 173.10 mm³ volumetric intersection**. | 64-wire check caught swapped limit-switch pins (`TOP=32`/`BOT=33`); wire-gauge selection based on voltage-drop estimates |
| **Dec 1** (R21.3 → R21.4) | Replaced compound gear with a **carriage-mounted direct sector gear + fixed rack** (preserving the nominal displacement ratio). Removed limit/lock switches to simplify wiring; introduced operator referencing. | Four standardized MG996R channels, 9 locking holes, explicit `REFERENCE` command |
| **Dec 2 – 4** (R22 & rev.) | Replaced the 608ZZ bearing design with printed bushings specified as PETG and planned lubrication. Incorporated the 4th procurement: EL-TH6 hubs (later replaced by LD20A/B), ball casters, 60 cm FFC, and a 10 A fuse. | R22 geometric validation of 113 fastener axes (7 issues resolved); lower prints held; QC coupons prioritized |
| **Dec 6 – 16** (R23 / Integration) | Dec 8 lift trial assembly exposed missing nut slots (fixed in CAD). Dec 12 modular **LD20A/B** redesign addressed the 12 mm hex wheel mismatch; selected dry PTFE as the proposed lubricant. The Dec 16 R23 review addressed three fit errors in the design: misplaced LD21 bracket holes, an unreachable display-cradle attachment, and a display opening drawn too low. | `hw_link` + 43 `FakeHW` tests (shared with the team repository through a dedicated branch), R23 assembly manuals and wiring package; iPad adaptation for the demo |
| **Dec 15 – 18** (Final Demo) | Dec 15 integration trial demonstrated capture, QR, and printing. Troubleshot power, drivetrain, and network issues on Dec 17–18; tested a 3D-printed caster arrangement, then finalized the auxiliary support with two ball casters. The revised shaft/hub CAD was used in fabrication and assembly; the two servo supply branches and fuse were installed. Reliable drive operation was not restored by the final demonstration. | Live manual pan/tilt and complete capture-to-print service demonstrated; chassis motion and automatic pan/tilt tested before the event only. Lift motion was excluded and the counterweight was not installed for the demo. |

---

## 4. Camera Lift, Mechanical Lock, and Counterweight Design

The lift design separates guidance (two S45C $\varnothing 10 \times 500\text{ mm}$ rods, 90 mm center spacing, four printed bushings specified as PETG), rack–sector actuation and Scotch-yoke load holding. Dimensions and material choices in this section are design specifications unless stated otherwise.

### 4.1 Kinematic Equivalence: Compound Gear → Direct Sector Gear

Rather than simply swapping gears, the R21.3 redesign eliminated the R21.2 two-plane compound gear's 4.5° axis misalignment and 173.10 mm³ interference while **preserving the magnitude of the nominal displacement ratio**. With gear module $m = 2\text{ mm}$, the 48-tooth pinion pitch radius is $r_{48} = (2 \times 48)/2 = 48\text{ mm}$, yielding:

$$\left|\frac{dq_{\mathrm{old}}}{d\theta}\right| = \frac{40}{24}r_{48} = 80\ \mathrm{mm/rad} = r_{\mathrm{sector}} = \left|\frac{dq_{\mathrm{new}}}{d\theta}\right|$$

This establishes nominal displacement equivalence, not identical rotation direction, friction, backlash, or transmission efficiency.

- **Full stroke & slot indexing**: A carriage-mounted sector gear ($m=2$, $r=80\text{ mm}$, $20^\circ$ pressure angle) directly engages fixed rack UM05 (244 mm length, 18 mm face width, 0.18 mm design backlash). Full 200 mm travel requires $\theta_{200} = 200/80 = 2.5\text{ rad} = 143.24^\circ$. With candidate zero at $10^\circ$, servo angles are $81.6^\circ$ at $q=100\text{ mm}$ and $153.2^\circ$ at $q=200\text{ mm}$ ($\approx 17.9^\circ$ per 25 mm slot; repeatability unmeasured).
- **Camera pose**: With the module base 765 mm above ground, target lens-center height is **1,000–1,200 mm**, with pan $\pm 45^\circ$ and tilt $-20^\circ$ to $+30^\circ$ (lens center aligned to the tilt axis).

![Sector gear model and trial assembly](images/lift_gear.jpg)

*Figure 4. Sector-gear lift model (left) and the December 8 trial assembly (right).*

### 4.2 Scotch-Yoke Lock and Counterweight Trade-Off Analysis

The original design uses an MG996R and a 5.5 mm crank Scotch yoke to translate a nominal $\varnothing 6$ steel pin by **10.7 mm** (widened from 5.5 mm by expanding rotation range) into nine 25 mm-spaced backbone holes ($z = 150 + 25k$, locking at $10^\circ$ with 8 mm engagement; releasing at $170^\circ$ with 2.7 mm clearance). R23 added a printed replacement pin (UM22, nominal Ø5.9 mm; recommended 0.12 mm layers, 100% infill) as a fallback, and **the final prototype used this 3D-printed pin instead of steel**; its strength and wear were not tested.

A $\varnothing 59$ pitch pulley and internal canister ($\varnothing 62 \times 110$) were designed to offset the estimated carriage mass $m = 0.56\text{ kg}$ with a candidate counterweight $m_c = 0.50\text{–}0.55\text{ kg}$. The counterweight was omitted from the demonstration unit. The following theoretical load model is retained as design analysis, not an achieved counterweight performance result:

$$F = (m - m_c)g + (m + m_c)a + F_f, \qquad \tau \approx \frac{0.08 F}{\eta} \text{ [N}\cdot\text{m]}$$

| Configuration ($m = 0.56\text{ kg}$ assumed) | Theoretical Static Net Gravity Load | Static Gravity Reduction |
| :--- | ---: | ---: |
| No counterweight ($m_c = 0$; demo configuration) | **5.49 N** | Baseline, calculated from assumed mass |
| Counterweight $m_c = 0.50\text{ kg}$ | **0.59 N** | ~89% (static gravity only) |
| Counterweight $m_c = 0.55\text{ kg}$ | **0.10 N** | ~98% (static gravity only) |

- **Dynamic trade-off**: The 89–98% reduction applies **strictly to static net gravity load** (excluding friction, acceleration, and efficiency)—not total servo torque. Adding $m_c$ increases the effective accelerated mass $(m + m_c)$ and may introduce additional pulley and guide losses $F_f$; therefore, no stall-torque safety factor was claimed prior to load testing.
- **Safety boundary**: The R22/R23 lift design lacks a return spring and lock-detection switch. The design permits a potential carriage drop of **~206 mm** on power loss while unlocked; this is a design-envelope risk, not a measured fall distance. End stops ($q=-3, 203\text{ mm}$) and stopper collars ($q=-6, 206\text{ mm}$) are not independent fall protection. The printed pin was not qualified as a load-bearing safety component and cannot be assumed equivalent to steel. The personal control design requires the host-side `power_off_safe` criterion (Section 7.2) plus visual confirmation of pin engagement for normal power-off; an appropriately rated mechanical restraint, lock sensing, and independent drop protection are required before further powered lift testing.

---

## 5. Lower Drivetrain, Modular Redesign (LD20A/B), and Stability Analysis

The differential-drive design retains a four-piece half-lapped $312 \times 300 \times 10\text{ mm}$ R22 deck and uses two 12 V geared DC motors with 6 mm D-shafts and two BTS7960 drivers. Ideal kinematics are $v = (v_R + v_L)/2$ and $\omega = (v_R - v_L)/b$ ($b = 0.38\text{ m}$; 85 mm wheels give $0.1\text{ m/s} \approx 22.5\text{ rpm}$). Because the drive is open loop without encoders, closed-loop speed control and odometry are not claimed.

### 5.1 Case Study: Dec 12 Modular Hub Redesign (LD20A / LD20B)

When the delivered 85 mm wheels arrived with an unexpected **12 mm hex socket** incompatible with the printed R22 hub, I localized the redesign to the shaft–hub interface while separating **torque transmission** from **radial load support**:

- **Torque & load-path separation**: Motor torque enters the **LD20A long shaft** via the D6 bore, while the intended radial load path runs through LD20A's $\varnothing 12$ support journal into the **already-printed LD09 flanged sleeve** (18 mm OD / 12.4 mm ID) and **LD06 bushing block**. The nominal diametral clearance is 0.4 mm (0.2 mm radial); R23 CAD clearance analysis reported a minimum gap of 0.18 mm at the shaft–sleeve interface. Both are design results, not as-printed measurements.
- **Distinct fastener roles**:
  - Motor D6 shaft ↔ LD20A: **two M3×8 set screws per shaft**
  - LD20A ↔ LD20B: **hex coupling + M3×16 cross bolt**
  - LD20B ↔ 12 mm hex wheel: **M4×30 bolt**

| Design Requirement | Engineering Response |
| :--- | :--- |
| Compatibility with delivered 12 mm hex wheel | Designed new **LD20B** separate hex hub |
| Coupling to motor D6 output shaft | Designed new **LD20A** long shaft (two M3×8 set screws per shaft) |
| Minimize waste of already-printed parts | Designed to reuse existing **LD06** bushing block and **LD09** flanged sleeve |
| Preserve chassis geometry and track width | Maintained the nominal **380 mm** design track ($\pm 190\text{ mm}$ wheel centers) |
| Protect fabrication and assembly schedule | Localized the wheel-interface redesign to the shaft and hub |

![LD20A/B shaft and hub](images/hub_redesign.jpg)

*Figure 5. LD20A/B redesign: motor, long shaft (dark blue), wheel hub (light blue), and wheel.*

*As-built note*: The robot was assembled with the revised LD20A/B shaft and hub. The dimensions above are CAD values; shaft strength and load sharing were not measured.

### 5.2 Structural & Tip-Over Stability Analysis (LD21)

Forward placement of the display, printer, and steel rods shifted mass forward. Tip-over resistance is governed by the balance between restoring and overturning moments:

$$M_{\mathrm{restoring}} = mgd, \qquad M_{\mathrm{overturning}} = Fh$$

where $d$ is the horizontal distance from the center-of-gravity (CG) ground projection to the tipping edge and $h$ is the height of an external touch or inertial force $F$. The **LD21 front extension plate** was designed to expand the support polygon and increase $d$, but its long print time forced retention of the existing deck. When the auxiliary wheel became overloaded, a 3D-printed caster was used during testing, and the final robot used **two ball casters** instead of the R23 printed-caster plan, in addition to the two drive wheels. Because actual CG and touch forces were not measured, no safety factor is claimed; measuring mass distribution, contact loads, CG, and tipping forces is defined as a priority validation step.

### 5.3 R23 Body Integration and Fit Review

The R23 design added a rod-supported display and printer structure rather than loading the corrugated-plastic front panel directly. Two Ø10 × 500 mm steel rods, PB19-F feet and PB19-T saddles support the PB20-M portrait display cradle (12° tilt) and PB20-P printer shelf. The M5 lift attachment uses PB18-S compression sleeves across the 30 mm shelf box to avoid crushing the panel. The final demo used an iPad rather than the specified portrait monitor.

![R23 model and finished robot](images/r23_model_and_build.jpg)

*Figure 6. R23 full-robot model (left) and the finished robot from behind (right).*

| R23 design issue | Design response |
| :--- | :--- |
| LD17b first stand did not match existing deck holes | Rev2 uses two mounting holes at 40 mm pitch; M4×16 deck fasteners avoid heatsink interference. |
| Three enclosure clash groups in Dec 12 CAD check | 24×26 mm side-wall U-notches; 40×12 mm rear columns; back panel moved outside the deck. |
| Dec 16: PB18-L bracket holes missed LD21 edge holes | Four new bracket holes per LD21 half, 18.5 mm from the wall; four brackets instead of eight. Existing plates could be drilled rather than reprinted. |
| Dec 16: PB20-M attachment was 42 mm above and 19 mm ahead of the shelf edge | Two cable ties replace the upper L-brackets; two Ø5 holes specified in the shelf top. |
| Dec 16: display opening too low | Raised the cutout from 140 to 157 mm above the slant datum. |

These were documented CAD/assembly-plan corrections intended to preserve completed prints. The LD21 extension was not used on the demo robot, so its revised bracket holes and the portrait-display corrections are not claimed as built improvements. The overview 3MF and its renders still show the December 12 geometry; the corrected manuals govern assembly details.

---

## 6. Manufacturing, Tolerances, and Procurement Baseline

### 6.1 Top-Down Parametric CAD & Tolerance Strategy

Using a top-down master skeleton (`PB00`) anchored to the ground datum ($Z = 0$) for the Bambu P1S ($256\text{ mm} \times 256\text{ mm} \times 256\text{ mm}$ build envelope), unconfirmed part dimensions were parameterized for immediate regeneration (`build.py → export.py → check_lower/upper.py`).

- **Virtual validation (R22 design output)**: 50 CAD parts across 17 print plates verified with zero boundary edges and zero non-manifold meshes; 0.2–0.3 mm voxel interference check; **geometric validation of 113 fastener axes** resolved **seven fastener-related design issues** (including missing holes and nut seats).
- **R23 assembly and interface check**: Lower-drive/rod-mount/enclosure CAD reported no printed-part collisions and identified three shell-clash groups (Section 5.3). The upper lift motion, wiring and fold lines were outside its scope. A separate R23 bolt review checked 14 new parts in the assembly and other standalone mounting features.
- **Tolerance coupons & handover**: Earlier fit-check plans specified `QC-L1–L3` and `QC-U1–U5`; R23 introduced `QC-H1/H2` for the 12 mm hex and 6 mm D-shaft and retired the old M8-axle coupon. In R23, deck plates L1–L4 and lift plates U0–U8 remain valid; L0/L5/L6 were retired because they contain obsolete parts.
- **Recommended print settings (PETG) & friction mitigation**: Rack/gear 0.12–0.16 mm / 5 walls / 50%; coupler/pin 0.16 mm / 6 walls / 100% (earlier guidance); deck 4 walls / 30%. R23 specifies LD20A at 0.16 mm / 5 walls / 100% and LD20B at 0.16 mm / 4 walls / 60%. To mitigate PETG bushing friction on S45C $\varnothing 10$ rods without attracting debris or degrading plastic, dry PTFE lubrication was selected over petroleum oils. These are recommended settings, not measured production conditions.

### 6.2 Procurement Baseline (KRW 500,000 Budget Constraint)

The KRW 500,000 budget cap encouraged designing around existing printed parts (LD06/09) and replacing the 608ZZ bearing specification with printed bushings. Removing limit and lock-detection switches also simplified wiring, but traded physical state feedback for explicit operator procedures and introduced unresolved safety risks.

| Procurement Round | Amount (KRW) |
| :--- | ---: |
| 1st round (Oct 16: 14″ display, Camera Module 3, 4× MG996R, ESP32) | 263,530 |
| 2nd round (Nov 6: 2× S45C Ø10 rods, servo extensions, USB cable) | 27,550 |
| 3rd round (Nov 20: 2× motors, 2× BTS7960, 12 V 7 Ah battery, wheels, converters, thermal printer) | 158,313 |
| 4th round (Dec 4: hubs later superseded by LD20A/B, ball casters, 60 cm FFC, 10 A fuse) | 39,888 |
| **Confirmed procurement baseline (Dec 4)** | **489,281** |
| Planned additions (16 AWG wire, spade terminals, shipping) | 9,600 |
| **Plan baseline total (vs. KRW 500,000 cap)** | **498,881** |

> The December 4 procurement baseline totaled KRW 489,281 against a KRW 500,000 budget. Purchases made after that date are not included in this table, and final total spending has not yet been reconciled.

---

## 7. Electronics and Hardware–Software Control Interface

### 7.1 Power Architecture and Quantitative Wiring Checks

- **R23 rail separation**: The R23 wiring design specifies an ES7-12 battery (12 V, 7 Ah, nominal 84 Wh), a 10 A main fuse and toggle switch, direct 12 V feeds to two BTS7960 drivers, EK366 converters for Pi/driver logic and the planned display, and two XL4015 converters (D4A for lift/lock via TS-A; D4B for pan/tilt via TS-B), with a shared ground. **Both XL4015 converters and the main fuse (10 A by design) were installed; only the pan/tilt converter was used in the final demo.**
- **Power-supply trials**: Both a dedicated power supply and a portable power bank were tested.
- **R23 routing and integration plan**: H1 (Ø30) and H2 (Ø40) route wiring between floors; the 60 cm camera FFC connects directly to the Pi, with a planned 250 mm minimum service loop for the moving head. R23 places the Pi at approximately 1,100–1,270 mm above ground and specifies separate TS-A/TS-B terminals, 470–1,000 µF capacitors and common GND. The servo rails were specified for 5.0 V initial adjustment (6.0 V design maximum). Branch fuses F1–F4 were omitted in the design; the S1 printer has its own battery. The final iPad interface differs from the planned powered display.
- **Wiring simplification & pin-map verification**: Removing the limit and lock switches in R21.4 cut the wire list from **80 to 68 entries**; the R23 wiring schedule has **70 entries**. These are design counts, not a count of installed wires. Earlier cross-checks corrected swapped limit-switch pins (`TOP=32`/`BOT=33`).
- **Servo load sequencing and supply sizing**: The four MG996R servos were not driven simultaneously in operation. The personal firmware baseline sequences lift and lock commands; this does not exclude overlap between some servos or holding current. Under the superseded single-converter design, the hypothetical four-servo stall demand (1.4 A assumed per servo) was 5.6 A versus the module's nominal 5 A rating. With the split supply implemented in the final build, the corresponding estimate is 2.8 A per two-servo branch under the same assumption. These are assumed stall-envelope calculations, not measured operating currents or continuous-capacity tests. Energized, stationary servos may still draw holding current.
- **Voltage-drop sizing & as-built wiring**: Based on approximate copper conductor resistance (22 AWG: 0.053 Ω/m; 18 AWG: 0.021 Ω/m; 16 AWG: 0.0132 Ω/m), the estimated drop over a 1 m one-way run (2 m round trip) at 3 A is **0.318 V, 0.126 V, and 0.079 V**, respectively. The final prototype used **16 AWG for all manually installed wiring**, including signal and power interconnects. R23 had specified mixed gauges and a LAN-cable signal route. The estimates exclude connector/contact losses.

### 7.2 Embedded Control Interface (Personal `R21.4` Firmware / `hw_link` Baseline)

These rules describe my R21.4 firmware and `hw_link` code, checked in simulation.

> **Safety boundary**: Firmware and host-side interlocks restrict unsafe command sequences. However, they cannot replace physical lock detection, independent fall protection, or a verified emergency-stop mechanism.

| Command / Public API | Interlock and State-Transition Rules |
| :--- | :--- |
| `REFERENCE q` / `reference()` | Operator visually verifies slot (0, 25, …, 200 mm) and pin engagement, then sets reference explicitly. Automatic homing is prohibited. |
| `UNLOCK` / `LOCK` / `set_height(mm)` | Waits 1,000 ms after $170^\circ/10^\circ$ command. Enforces wheels stopped → `UNLOCK` → `Z` ($2^\circ$ ramp per 15 ms) → `LOCK`. **`LOCK=1` is a logical state indicating post-command wait completion, not physical sensor confirmation.** |
| `DRIVE l r` / `drive(l, r, ms)` | Permits PWM $\pm 80$ (~31%) only with logical `LOCK=1` and valid reference. The firmware disables `EN21` when the 300 ms drive-command lease expires and rejects camera/lift motion while motor drive is enabled. The host coordinates command sequencing; `DRIVE 0 0` clears motor enable without waiting for lease expiry. Physical settling time and stopping distance were not measured. |
| `STOP` / `STATUS` / `claim()` | `STOP` bypasses the normal host command queue, disables motor-drive output upon firmware processing, aborts the active operation, invalidates the reference, and retains the last servo PWM commands. It does not isolate actuator power. Physical stopping time was not measured. The host retains the STOP latch across reconnect; recovery requires an accepted `REFERENCE`. `claim(auto/manual)` arbitrates control ownership. |

- **Normal power-off criterion**: In the R22.3 host and `hw_link` design, `power_off_safe` requires logical `LOCK=1`, `OP=0` (no active firmware operation), and `EN=0` (drive disabled). Actual pin engagement must still be visually confirmed. This is a software/operating criterion, not a safety certification or proof of physical lock engagement. A mid-lift STOP can leave the pin between slots; recovery must account for the unsupported carriage before any board reset.
- **GPIO pin map**: Lift GPIO13 / Lock 14 / Pan 26 / Tilt 27 / Left RPWM16·LPWM17 / Right 18·19 / Shared EN21 (10 kΩ pull-down).
- **Automated interface regression testing**: `FakeHW` mirrors R21.4 firmware rules in Python, running **43 automated regression tests** for the hardware interface. These are simulated software checks, distinct from physical electrical verification.

---

## 8. Verification Scope, Prior Art, Unit Economics, and Lessons

### 8.1 Verification Matrix (Confirmed Evidence vs. Open Limits)

| Area | Confirmed Results (With Evidence) | Remaining Limits and Next Experiments |
| :--- | :--- | :--- |
| **Mechanism & CAD** | R22: 50 CAD parts, 17 print plates, 113 fastener axes checked (7 issues resolved). R23: modular shaft/hub and body fit checks; 35 assembly steps. Lift trial assembly and final revised shaft/hub, printed lock pin and ball casters. | Validate rated retention and independent fall protection before powered lift testing; measure stroke, parallelism, repeatability, actual clearances, part strength and load sharing. |
| **Chassis & Power** | Final 16 AWG wiring, separate servo converters, main fuse, and power-supply/power-bank trials. Only the pan/tilt supply was used in the live demo. Chassis drive tested before the event; reliable operation remained unresolved on Demo Day. | Diagnose Pi power and suspected BTS7960-path faults; measure loaded current/voltage, converter temperature, runtime, CG, support loads and tip-over margin. Verify branch protection and rated terminations. |
| **Control & Safety** | 43 automated `hw_link`/`FakeHW` regression tests in the personal repository. | Measure physical STOP latency/stopping distance and enable cutoff; add wheel encoders for closed-loop velocity control. |
| **Capture & Autonomy** | Live demonstration of manual pan/tilt and capture-to-print service (functional record below). Automatic pan/tilt tested before the event only. | Quantify framing and positioning; develop joint height–distance–tilt optimization and autonomous navigation. |

#### Final demonstration functional record — December 18, 2026

| Function | Verification status |
| :--- | :--- |
| Laptop-controlled manual chassis motion | Pre-event test only; reliable drive not achieved at the final demonstration |
| Manual camera pan/tilt | **Live demonstration successful** |
| Person-detection-based automatic pan/tilt | Pre-event test only; not demonstrated live |
| Voice guidance (TTS) | **Live demonstration successful** |
| Eight-shot automatic capture | **Live demonstration successful** |
| Four-photo selection and composition | **Live demonstration successful** |
| QR generation and actual photo download | **Live demonstration successful** |
| Real-time thermal photo printing | **Live demonstration successful** |
| Advertising and tourist-information screens | **Live demonstration successful** |
| Camera lift motion | Mechanism assembled with printed lock pin; counterweight not installed for demo; lift motion not demonstrated |
| Autonomous navigation | Not implemented as a demonstrated function |

Seven functions were demonstrated live and two were tested before the event only. This is a single-event record, not repeated trials. The exact flashed firmware/application revision, live Pi/peripheral supply routes, installed fuse rating, as-printed material/dimensions, slicer settings, coupon measurements and lubricant use are not established by the available records.

### 8.2 Prior Art & Illustrative Unit Economics (Summary)

- **Published prior-art documents**: [Photo Bot (KR20160071640A)](https://patents.google.com/patent/KR20160071640A/en), filed December 12, 2014 and published June 22, 2016, describes a tourist-photography robot with a wheeled platform, adjustable camera pose, and smartphone control. The [published application PDF](https://patentimages.storage.googleapis.com/c5/c3/e9/63b8387d42fbd0/KR20160071640A.pdf) (pp. 1, 3–5, 7) contains a representative CAD image, claims and drawings; it does not establish physical fabrication, field operation or commercialization. It is cited as a published technical concept, not an existing commercial product. Other patent documents reviewed include [KR101094648B1](https://patents.google.com/patent/KR101094648B1/en) and [Honda's US7756322B2](https://patents.google.com/patent/US7756322B2/en). Joint height–distance–tilt optimization and background-aware pose control remain research candidates; patentability has not been determined.
- **Illustrative unit economics (team presentation proposal)**: Two separate operating models were outlined—(1) a **direct operation model** (free capture/QR, KRW 3,000 thermal prints, KRW 100,000/month local ads) and (2) a **venue subscription model** (KRW 300,000/month per site, swappable theme kits)—not stacked simultaneously. Under direct-operation assumptions (30 groups/day, 50% print rate, 25 days, 4 advertisers), estimated revenue of KRW 1,525,000 minus KRW 600,000 in assumed venue share/consumables yields an **illustrative monthly operating surplus of KRW 925,000 before labor, depreciation, and other unmodeled expenses** (conversion and willingness to pay untested).

### 8.3 Engineering Lessons

1. **Hardware constraints reshape the software interface**: Removing limit and lock switches simplified wiring but introduced explicit referencing, lock-wait states, and drop-risk procedures—demonstrating that mechanics, electronics, and control must be co-designed.
2. **Early measurement and modular redesign protect schedules**: Discovering mismatched 12 mm hex wheels and heatsink clearances underscored the value of tolerance coupons and isolating changes to connecting interfaces (`LD20A/B`) around existing printed parts (`LD06/09`).
3. **Interface-first simulation accelerates parallel integration**: Defining `hw_link` and `FakeHW` ahead of physical assembly allowed firmware and team application work to proceed in parallel without repeated firmware modifications.
4. **Prototype testing and feedback drove design prioritization**: Feedback received while building the lift and the drivetrain taught me to finish the capture-to-print flow first. Field integration revealed power, drive, and print-time bottlenecks. The team delivered a functional capture-to-print service under the KRW 500,000 course procurement constraint while identifying unresolved drivetrain and lift-validation risks.
5. **As-built substitutions need their own validation**: Using a printed pin instead of steel and leaving out the counterweight changed how the lift holds its load, so powered lift trials need a validated lock and independent fall protection first.
6. **A working robot is not yet a product people use**: Preparing the team presentation taught me that who pays, and why, is also a design question. We planned to use the roughly 30-second print wait as advertising time, and learned that venue share, paper, operating labor, and outdoor-operation and advertising rules matter as much as part cost.

### 8.4 Main Deliverables and Evidence

| Source / deliverable | Scope of evidence |
| :--- | :--- |
| [R23 hardware package](https://github.com/MinjaeLee916/PhotoBuddy_2026-2/blob/main/docs/hardware-r23/README.md) and [Dec 16 change log](https://github.com/MinjaeLee916/PhotoBuddy_2026-2/blob/main/docs/hardware-r23/CHANGELOG_R23.md) | Primary design baseline; supersedes R22 for mechanics, assembly and wiring. |
| [R23 bolt list](https://github.com/MinjaeLee916/PhotoBuddy_2026-2/blob/main/docs/hardware-r23/R23_Bolt_Nut_List.csv) and [fastener check](https://github.com/MinjaeLee916/PhotoBuddy_2026-2/blob/main/docs/hardware-r23/Manual/R23_Bolts_and_Holes_Check.md) | Final R23 fastener specifications and geometric checks, not measured fastener installation. |
| [Camera lift](https://github.com/MinjaeLee916/PhotoBuddy_2026-2/blob/main/docs/hardware-r23/Manual/R23_Manual_1_Camera_Lift.pdf), [lower drive](https://github.com/MinjaeLee916/PhotoBuddy_2026-2/blob/main/docs/hardware-r23/Manual/R23_Manual_2_Lower_Drive.pdf), [wiring and body](https://github.com/MinjaeLee916/PhotoBuddy_2026-2/blob/main/docs/hardware-r23/Manual/R23_Manual_3_Wiring_and_Body.pdf) | Three assembly manuals; 35 steps across 41 pages. Dec 16 corrections apply to volumes 1 and 3. |
| [R23 wiring diagram](https://github.com/MinjaeLee916/PhotoBuddy_2026-2/blob/main/docs/hardware-r23/Manual/R23_Wiring_Diagram.pdf) and [70-entry wiring schedule](https://github.com/MinjaeLee916/PhotoBuddy_2026-2/blob/main/docs/hardware-r23/Wiring/PhotoBuddy_Wire_List_R23.csv) | Two servo power branches, pin map and proposed routing. |
| [R23 assembly model and check](https://github.com/MinjaeLee916/PhotoBuddy_2026-2/blob/main/docs/hardware-r23/Assembly/README.md) | Robot overview 3MF, Dec 12 assembly report, clash/clearance/bolt data and render images. Dec 16 corrections are not reflected in every 3MF or render. |
| [R22 historical hardware baseline](https://github.com/MinjaeLee916/PhotoBuddy_2026-2/blob/main/docs/hardware-current/README.md) | Historical R22 metrics and earlier design revisions only. |
| [Hardware profile and procurement baseline](https://github.com/MinjaeLee916/PhotoBuddy_2026-2/blob/main/booth/config/hardware-r21_4.json) | Pin map, nominal lift/lock settings, power limits, and December 4 procurement figures. |
| [ESP32 R21.4 firmware](https://github.com/MinjaeLee916/PhotoBuddy_2026-2/blob/main/booth/esp32_firmware/photobuddy_r21/photobuddy_r21.ino) | Motor lease, command interlocks, STOP behavior, and open-loop servo commands. |
| [Personal hw_link design record](https://github.com/MinjaeLee916/PhotoBuddy_2026-2/blob/main/team/C_hw_link/docs/hw_link_design.md) | Interface design, simulated firmware model, and documented 43-test regression suite. |
| December 8 assembly photos and December 15–18 team integration records | Physical assembly and troubleshooting history. |
| Demonstration video (filmed after the live session) | One complete workflow, about 80 s. |
| [Public CI run #51973590028](https://github.com/MinjaeLee916/PhotoBuddy_2026-2/actions/runs/51973590028) and [verification summary](../docs/VERIFICATION.md) | Seven successful jobs; 43 hw_link, 110 booth, 32 initial-console tests per environment; no physical or final-team-app validation implied. |
| [As-built wiring](../docs/hardware-r23/Wiring/AS_BUILT_WIRING.md) and [as-built profile](../docs/hardware-r23/as-built-2026-12-18.json) | Contributor-reported fabrication and demonstration, distinguished from R23 design. |

Repository links point to my personal development repository, not the team application.
