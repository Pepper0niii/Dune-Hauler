<h1 align="center">Dune Hauler</h1>

<p align="center">
  <b>An off-road RC car turned into a mobile robot that picks up water bottles, carries them and puts them down.</b><br>
  Graduation project · Mechanical Engineering Technology · Community College of Qatar · Fall 2026
</p>

<p align="center">
  <a href="https://www.youtube.com/playlist?list=PLTJ28EFfwLLE"><img src="https://img.shields.io/badge/YouTube-project%20videos-red?logo=youtube" alt="Videos"></a>
  <a href="https://www.youtube.com/watch?v=qf3KHGx51uw"><img src="https://img.shields.io/badge/Watch-project%20overview%20(6%3A50)-ffac28?logo=youtube&logoColor=white" alt="Overview video"></a>
  <a href="report/Dune_Hauler_Final_Report.pdf"><img src="https://img.shields.io/badge/Final%20report-PDF%2C%2051%20pages-8a1538" alt="Final report"></a>
  <a href="https://github.com/Pepper0niii/Dune-Hauler/tree/clamp-arm"><img src="https://img.shields.io/badge/3D%20print%20files-STL%20%2B%20STEP-2ea44f" alt="Print files"></a>
  <a href="https://github.com/Pepper0niii/Dune-Hauler/tree/esp32-control"><img src="https://img.shields.io/badge/firmware-ESP32%20v4.1.0-0a7bbb" alt="Firmware"></a>
</p>

<p align="center">
  <img src="docs/images/dune-hauler-finished.jpg" width="80%" alt="The finished Dune Hauler">
</p>

We took a commercial 39 cm off-road RC car, kept its own drive and steering, and added a **3D-printed two-servo arm**
on the front deck: a parallelogram lift that keeps the gripper level and gear-linked **crab claws** that centre any
bottle from 44 to 66 mm. An **ESP32** with a **PCA9685** servo driver runs the arm, and four **optocouplers** "press" the
buttons of the car's own remote board, so **one driver with one PS4 controller** drives the car and works the arm.

**Everything needed to build it is in this repository:** print files, CAD, wiring, firmware, the full report and videos.

**Status: completed.** Designed, built and tested between October and December 2026; final report, posters and
defense presentation done.

## Watch the whole project in 7 minutes

The **Completed Project Overview** goes through everything in order: the task, taking the RC car apart without
breaking it, twenty versions of the arm, the electronics and the phone app, the switch to one PS4 controller, and the
timed runs.

<p align="center">
  <a href="https://www.youtube.com/watch?v=qf3KHGx51uw"><img src="docs/images/overview-video.jpg" width="80%" alt="Watch the Completed Project Overview on YouTube"></a>
</p>

---

## Contents

- [Watch the whole project in 7 minutes](#watch-the-whole-project-in-7-minutes)
- [Videos](#videos)
- [Final report](#final-report)
- [Defense presentation](#defense-presentation)
- [Posters and graphics](#posters-and-graphics)
- [Repository map: what is in each branch](#repository-map)
- [How it works](#how-it-works)
- [Results](#results)
- [Build your own](#build-your-own)
- [Bill of materials](#bill-of-materials)
- [Lessons learned and further work](#lessons-learned-and-further-work)
- [Team](#team)
- [Honorable mention: AI promo videos](#honorable-mention-ai-promo-videos)

## Videos

All videos are in one playlist: **[Dune Hauler Graduation project - CCQ Fall 2026](https://www.youtube.com/playlist?list=PLTJ28EFfwLLE)**.
Start with the overview; the others follow the project as it happened, from the first gripper test to one controller
for everything.

| | Video | What it shows |
|---|---|---|
| <a href="https://www.youtube.com/watch?v=qf3KHGx51uw"><img src="docs/images/overview-video.jpg" width="200"></a> | **[Completed Project Overview](https://www.youtube.com/watch?v=qf3KHGx51uw)** (6:50) | **The whole project in one video** (start here) |
| <a href="https://www.youtube.com/watch?v=FFJaIS__-Mc"><img src="https://img.youtube.com/vi/FFJaIS__-Mc/mqdefault.jpg" width="200"></a> | [Video 1](https://www.youtube.com/watch?v=FFJaIS__-Mc) (6:44) | Vehicle operation |
| <a href="https://www.youtube.com/watch?v=NQhXm3hXNm4"><img src="https://img.youtube.com/vi/NQhXm3hXNm4/mqdefault.jpg" width="200"></a> | [Video 2](https://www.youtube.com/watch?v=NQhXm3hXNm4) (5:29) | Components and disassembly |
| <a href="https://www.youtube.com/watch?v=5vGh2NjCp7I"><img src="https://img.youtube.com/vi/5vGh2NjCp7I/mqdefault.jpg" width="200"></a> | [Video 3](https://www.youtube.com/watch?v=5vGh2NjCp7I) (2:46) | Bottle pick-up, transport and release (timed run) |
| <a href="https://www.youtube.com/watch?v=-bbulnNbVGI"><img src="https://img.youtube.com/vi/-bbulnNbVGI/mqdefault.jpg" width="200"></a> | [Gripper 1st test](https://www.youtube.com/watch?v=-bbulnNbVGI) (0:32) | First gripper prototype |
| <a href="https://www.youtube.com/watch?v=fQyj5nMDKWQ"><img src="https://img.youtube.com/vi/fQyj5nMDKWQ/mqdefault.jpg" width="200"></a> | [Update 2.1](https://www.youtube.com/watch?v=fQyj5nMDKWQ) (1:11) | Design fixes and improvements |
| <a href="https://www.youtube.com/watch?v=HNTvclTDzE4"><img src="https://img.youtube.com/vi/HNTvclTDzE4/mqdefault.jpg" width="200"></a> | [Update 2.2](https://www.youtube.com/watch?v=HNTvclTDzE4) (0:45) | Adding the base, new material and printer |
| <a href="https://www.youtube.com/watch?v=J_Ek6LKKmF0"><img src="https://img.youtube.com/vi/J_Ek6LKKmF0/mqdefault.jpg" width="200"></a> | [Update 2.3](https://www.youtube.com/watch?v=J_Ek6LKKmF0) (0:45) | Whole mechanism gripping a 200 ml bottle, PS4-controlled |
| <a href="https://www.youtube.com/watch?v=vfIutyboSyA"><img src="https://img.youtube.com/vi/vfIutyboSyA/mqdefault.jpg" width="200"></a> | [Update 2.4](https://www.youtube.com/watch?v=vfIutyboSyA) (4:50) | Control and phone app |
| <a href="https://www.youtube.com/watch?v=6JSmVhDYcQc"><img src="https://img.youtube.com/vi/6JSmVhDYcQc/mqdefault.jpg" width="200"></a> | [Update 3.0](https://www.youtube.com/watch?v=6JSmVhDYcQc) (0:44) | Car and clamp on one controller |

## Final report

**[Dune_Hauler_Final_Report.pdf](report/Dune_Hauler_Final_Report.pdf)** (51 pages) ·
editable Word version: [Dune_Hauler_Final_Report.docx](report/Dune_Hauler_Final_Report.docx)

*Dune Hauler – Project Clamp: reverse engineering and payload adaptation of a commercial RC off-road car for
water-bottle pick-and-place.* METE 4399 Graduation Project, December 2026. Chapters: introduction, literature review,
car selection, reverse engineering of the car and its transmitter, design of the manipulator (calculations and FEA),
prototyping and manufacturing, control system, testing and results, final status and conclusion.

## Defense presentation

The slides for the graduation defense (22 December 2026) are in the **[`presentation`](presentation)** folder:
**[the presentation](presentation/Dune_Hauler_Defense_Presentation.pdf)** (19 slides, about 10 minutes),
[a version with 6 backup slides](presentation/Dune_Hauler_Defense_Presentation_with_Backup_Slides.pdf) for questions,
the [speaker script](presentation/Speaker_Script.md), and an
[editable PowerPoint in the CCQ style](presentation/Dune_Hauler_Defense_CCQ_Style.pptx).

## Posters and graphics

Four print-ready graduation posters (85 × 200 cm), the QR codes for the videos and this repository, and the project
logo are in the **[`poster`](poster)** folder.

## Repository map

The project is split into **branches**, one per subsystem. Switch branches with the drop-down at the top left of the
file list, or use the links below. Each branch has its own README, can be downloaded on its own as a ZIP, and keeps its **full commit history**
(click the commit count on the branch page) so you can follow how each part was developed, step by step.

| Branch | What is inside | Download |
|---|---|---|
| **[`main`](https://github.com/Pepper0niii/Dune-Hauler)** (this page) | Project overview, videos, final report (PDF + Word), defense presentation, posters, QR codes and logo, bill of materials | [main.zip](https://github.com/Pepper0niii/Dune-Hauler/archive/refs/heads/main.zip) |
| **[`clamp-arm`](https://github.com/Pepper0niii/Dune-Hauler/tree/clamp-arm)** | The 3D-printed arm and car plate: **print-ready STL files**, STEP solids for SolidWorks, the parametric CAD source, build guide, design notes, FEA | [clamp-arm.zip](https://github.com/Pepper0niii/Dune-Hauler/archive/refs/heads/clamp-arm.zip) |
| **[`clamp-arm-detailed`](https://github.com/Pepper0niii/Dune-Hauler/tree/clamp-arm-detailed)** | My **full design log of the arm**: every version v1 → v20 with renders, CAD scripts, STL/STEP output, 3D viewers, animated assembly guides, Arduino test sketches and the measurements and checks behind each change (large: about 1.5 GB) | [clamp-arm-detailed.zip](https://github.com/Pepper0niii/Dune-Hauler/archive/refs/heads/clamp-arm-detailed.zip) |
| **[`electronics`](https://github.com/Pepper0niii/Dune-Hauler/tree/electronics)** | **Electrical diagram**, connections, optocoupler wiring to the car remote, parts list, printed electronics base (STL + STEP) and its assembly guide | [electronics.zip](https://github.com/Pepper0niii/Dune-Hauler/archive/refs/heads/electronics.zip) |
| **[`esp32-control`](https://github.com/Pepper0niii/Dune-Hauler/tree/esp32-control)** | **ESP32 firmware** (MicroPython) and phone web app: 16-channel servo control, calibration, PS4 DualShock 4 over Bluetooth, car control through the optocouplers; ready-to-flash images and one-click Windows scripts | [esp32-control.zip](https://github.com/Pepper0niii/Dune-Hauler/archive/refs/heads/esp32-control.zip) |
| **[`analog-servo-tester`](https://github.com/Pepper0niii/Dune-Hauler/tree/analog-servo-tester)** | Side tool: a 3D-printed box holding two analog servo testers with adjustable hard stops, used to test the arm's servos safely; designs v1 "Clamp Duo" to v12 "Kelvin" | [analog-servo-tester.zip](https://github.com/Pepper0niii/Dune-Hauler/archive/refs/heads/analog-servo-tester.zip) |
| **[`promo-videos`](https://github.com/Pepper0niii/Dune-Hauler/tree/promo-videos)** | Three short AI-generated promo videos (honorable mention, see the end of this page) | [promo-videos.zip](https://github.com/Pepper0niii/Dune-Hauler/archive/refs/heads/promo-videos.zip) |

With git: `git clone --branch clamp-arm --single-branch https://github.com/Pepper0niii/Dune-Hauler.git` (change the
branch name for the others).

## How it works

```mermaid
flowchart LR
    PS4["PS4 DualShock 4"] -. "Bluetooth" .-> ESP["ESP32<br/>firmware 4.1.0"]
    PHONE["Phone web app<br/>192.168.4.1"] -. "Wi-Fi" .-> ESP
    ESP -- "I2C" --> PCA["PCA9685<br/>servo driver"]
    PCA --> LIFT["Lift servo<br/>RDS3225"]
    PCA --> GRIP["Grip servo<br/>RDS3225"]
    PCA --> OPTO["4 optocouplers"]
    OPTO --> REM["Car remote PCB"]
    REM -. "2.4 GHz radio" .-> CAR["Car: drive + steering"]
    BAT["7.2 V NiMH + one switch"] --> CAR
    BAT --> BUCK["Buck 5 V"]
    BUCK --> ESP
    BUCK --> PCA
```

### 1. The car

A 39 cm "Wild Rider" off-road rock crawler (about 1.15 kg, 7.4 V pack, 2.4 GHz pistol-grip remote, 189 QAR). We
removed the body shell, front bumper and front posts and inspected the car without breaking it open. Opening the
remote showed that the steering wheel and trigger only press **four on/off push-switches** (K1–K4 on board XX-326T):
full left / centre / full right, full forward / stop / full reverse. That finding is what made one-controller driving
simple.

<p align="center">
  <img src="docs/images/rc-car-as-bought.jpg" width="90%" alt="The RC car as sold and with the body shell lifted">
</p>
<p align="center"><sub>The car as sold (left) and with the body shell lifted to show the chassis (right)</sub></p>

<p align="center">
  <img src="docs/images/car-with-arm-cad.png" width="90%" alt="CAD model of the car with its main parts and the arm">
</p>
<p align="center"><sub>Simplified CAD model of the car with its main parts (C1–C10) and the arm (M): about 394 × 255 mm, 230 mm wheelbase, 205 mm track, deck about 100 mm above the ground</sub></p>

### 2. The arm (`clamp-arm` branch)

- **Lift:** a parallelogram four-bar, 120 mm links, driven by one RDS3225 servo (25 kg·cm). The gripper head stays
  level through the whole −31° to +27° range and reaches 47.8 mm below deck level to pick bottles off the floor.
- **Gripper:** two crab claws on meshing 12-tooth gears (module 2, 16 mm thick) driven by a second RDS3225. The curved
  pocket centres any bottle from 44 to 66 mm and holds it by shape as well as friction.
- **Protection:** printed hard stops just outside the software limits, steel stop pins for the claws.
- **Mounting:** a 10 mm PLA plate with four heat-set inserts, zip-tied to the chassis: no permanent change to the car.
- **Design:** about twenty parametric CAD versions (Python, build123d). The final **v20 FDM** was re-fitted from a fit
  test on our Bambu Lab P1S and printed in PLA. Seven printed parts, about 0.25 kg of filament.
- **Numbers:** 11.1 kg·cm lift torque needed with a full 330 ml bottle → factor of safety ≈ 2.25. FEA: every part
  carries less than a sixth of PLA's design strength. Tipping margin ≈ 2.3 with the arm level and a full bottle.

<p align="center">
  <img src="docs/images/general-arrangement-v20.png" width="49%" alt="General arrangement drawing">
  <img src="docs/images/exploded-view-v20.png" width="49%" alt="Exploded view">
</p>

### 3. Electronics (`electronics` branch)

One Duratrax 7.2 V NiMH pack and **one switch** power everything. An LM2596 buck converter gives 5 V to the ESP32
and the servo rail. The PCA9685 drives the two servos on outputs 1–2, and on outputs 3–6 it lights four PC817
optocouplers (through 330 Ω resistors) wired across the remote's four buttons. The remote PCB runs from the ESP32's
3.3 V rail. Everything sits on a 3D-printed PETG base behind the arm.

<p align="center">
  <img src="docs/images/electrical-diagram.jpg" height="420" alt="Electrical diagram">
  <img src="docs/images/electronics-on-car-top.jpg" height="420" alt="Electronics on the car">
</p>

### 4. Control (`esp32-control` branch)

The ESP32 makes its **own Wi-Fi hotspot** and serves a phone app at `192.168.4.1`: live arm drawing, hold-to-move
buttons, per-joint on/off, guided calibration and an always-visible **E-STOP**. A **PS4 DualShock 4** connects over
Bluetooth: left stick lifts, L2/R2 open and close the claws, five speed levels shown on the light bar, rumble at the
limits, PS = emergency stop. Since firmware 4.1.0 any PS4 button can be assigned to **drive forward / back and steer
left / right**; a car "button" is pressed only while the PS4 button is held, and opposite directions are never pressed
together. Every output starts off, every pulse is clipped to the calibrated range, and a lost controller stops
everything.

<p align="center"><img src="docs/images/web-app-screens.jpg" width="80%" alt="Phone web app"></p>

## Results

Competition task: move three full 330 ml bottles, one at a time, from point A to point B as fast as possible.

| Run | Route | Best lap | Mean lap | Lap spread (std. dev.) | Total |
|---|---|---|---|---|---|
| Test 1 (first trial) | 3 m straight | 41.78 s | 61.72 s | 23.9 s | 3:05.17 |
| Test 2 | 3 m straight | 28.09 s | 34.77 s | 8.2 s | **1:44.30** |
| Test 3 | 5 m with a 90° turn | 27.54 s | 35.35 s | **7.0 s** | 1:46.05 |

- **43.7 % faster** from Test 1 to Test 2; Test 3 was almost as fast on a route two-thirds longer (0.28 m/s per lap).
- All nine bottles delivered, none dropped in transport, no tipping or stalling.
- These runs used two controllers (car and arm). After the single-controller integration, a field test with **one
  driver and one PS4 controller** worked very well; the timed runs have not been repeated yet.

<p align="center"><img src="docs/images/lap-times.png" width="80%" alt="Lap times"></p>

## Build your own

1. **Buy the parts** in the [bill of materials](#bill-of-materials) (a similar four-switch RC car works too).
2. **Print the arm** from [`clamp-arm/print-files`](https://github.com/Pepper0niii/Dune-Hauler/tree/clamp-arm/print-files):
   fit test first, then the car plate, base, arm, follower, head and two claws in PLA.
   Guide: [clamp-arm/docs/ASSEMBLY.md](https://github.com/Pepper0niii/Dune-Hauler/blob/clamp-arm/docs/ASSEMBLY.md).
3. **Assemble the arm** (bearings, servos, links, then the head in the documented order) and zip-tie the plate to the
   front deck.
4. **Print the electronics base** and **wire** the battery, switch, buck converter, ESP32, PCA9685, optocouplers and
   remote PCB: [`electronics`](https://github.com/Pepper0niii/Dune-Hauler/tree/electronics).
5. **Flash the firmware** with one PowerShell command and join the ESP32's Wi-Fi:
   [`esp32-control`](https://github.com/Pepper0niii/Dune-Hauler/tree/esp32-control) → "Quick start".
6. **Calibrate** both joints in the app, set CH4–CH7 as the four car couplers, pair the PS4 controller.
7. **Test on a stand** (wheels off the ground), then drive.

## Bill of materials

| # | Item | Qty | Approx. cost (QAR) |
|---|---|---|---|
| 1 | Teddies 39 cm off-road RC car ("Wild Rider" rock crawler, product 977774P) | 1 | 189 |
| 2 | DSServo RDS3225 digital servo, 25 kg·cm, 270° | 2 | 150 |
| 3 | ESP32 development board (ESP-WROOM-32) | 1 | 39 |
| 4 | PCA9685 16-channel PWM servo driver | 1 | 29 |
| 5 | LM2596 buck converter, 3 A, set to 5 V | 1 | 12 |
| 6 | Duratrax 7.2 V NiMH battery, 1600 mAh (a 3S LiPo was used during testing) | 1 | (owned) |
| 7 | PS4 DualShock 4 controller | 1 | (owned, ≈ 220) |
| 8 | PC817 optocouplers + 330 Ω resistors | 4 | – |
| 9 | 3×8×3 mm ball bearings | 8 | 24 |
| 10 | M3 countersunk screws and nuts (8, 12, 20, 30 mm) | set | 25 |
| 11 | M3 brass heat-set inserts, 5 mm OD | 4+ | 15 |
| 12 | PLA filament (arm, ≈ 0.35 kg incl. supports) and PETG (electronics base) | – | 30 |
| 13 | Wires, servo extensions, mini breadboards, switch, zip ties | – | 20 |
| | **Spent by the team** (without owned items) | | **≈ 533** |

Most electronics and hardware were bought from Voltaat (Doha). Detailed lists: arm hardware in the
[clamp-arm build guide](https://github.com/Pepper0niii/Dune-Hauler/blob/clamp-arm/docs/ASSEMBLY.md#hardware),
electronics in the [electronics README](https://github.com/Pepper0niii/Dune-Hauler/tree/electronics#parts-list).

## Lessons learned and further work

- **Materials:** our first arm in TR300 resin was strong but brittle (2.2 % elongation) and broke at the first bump.
  PLA worked well, but a grip servo left squeezing a bottle reached 63.8 °C and softened its PLA housing. Check
  elongation at break and heat limits, and never leave a servo holding a load.
- **Fit test first:** one 40-minute coupon set every critical fit of the FDM kit (fork 52.5 mm, bearings 8.15 mm,
  nuts 5.6 mm, M3 holes 3.4 mm).
- **Hard stops plus software limits:** a servo driven past its range once broke a resin prototype.
- **Further work:** a grip hold-time limit and better servo cooling; a 2–3 mm fillet at the arm's fork (highest FEA
  stress); a rubber/TPU liner in the claws; a fuse and a tested fail-safe for the car channels; repeat the timed runs
  with one controller; more runs for statistics.

## Team

| | |
|---|---|
| **Mohammed Ali Alahmad** | Mechanical Engineering Technology, CCQ |
| **Mubarak Al Kuwari** | Mechanical Engineering Technology, CCQ |
| Supervisor | Dr. Faysal Fayez Eliyan |
| Reviewer | Dr. Nadhir |

We thank our supervisor for his guidance, Dr. Nadhir for reviewing our progress, the Mechanical Engineering
Technology program at CCQ, and Sultan for his help with the earlier resin-printed version of
the arm, which this project continued and adapted for FDM printing.

**Licence:** designs, drawings and documentation under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/),
code under the MIT licence; see [LICENSE](LICENSE). You may build, change and share it; please credit Dune Hauler.

## Honorable mention: AI promo videos

As an experiment we also made three one-minute promo videos with **Higgsfield AI**, generated from a single prompt. They
were not used in the project submission, but they were fun to make, so they have their own playlist
([Promo Videos](https://www.youtube.com/playlist?list=PLAFpftFo5vTM)) and branch ([`promo-videos`](https://github.com/Pepper0niii/Dune-Hauler/tree/promo-videos)).

| <a href="https://www.youtube.com/watch?v=wstoWqirqUw"><img src="https://img.youtube.com/vi/wstoWqirqUw/mqdefault.jpg" width="240"></a> | <a href="https://www.youtube.com/watch?v=uj3xH3U2iH8"><img src="https://img.youtube.com/vi/uj3xH3U2iH8/mqdefault.jpg" width="240"></a> | <a href="https://www.youtube.com/watch?v=Ut_kyfgrfpk"><img src="https://img.youtube.com/vi/Ut_kyfgrfpk/mqdefault.jpg" width="240"></a> |
|:---:|:---:|:---:|
| [1 · Mechanical Generations](https://www.youtube.com/watch?v=wstoWqirqUw) (1:00) | [2 · Electronics](https://www.youtube.com/watch?v=uj3xH3U2iH8) (1:00) | [3 · ESP32 Web App](https://www.youtube.com/watch?v=Ut_kyfgrfpk) (0:58) |

---

<p align="center"><sub>Dune Hauler · Mohammed Ali Alahmad &amp; Mubarak Al Kuwari · Community College of Qatar · Fall 2026</sub></p>
