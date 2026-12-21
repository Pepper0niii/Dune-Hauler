# 16 Channel Servo Tester

**Drive up to 16 servos from your phone or a PS4 controller. An ESP32 makes its own Wi-Fi - no app to install, no
internet, no cloud.** Join the hotspot, open `http://192.168.4.1/`, move servos. It is also the controller for the
**Project Clamp** robot arm.

![Version](https://img.shields.io/badge/version-4.1.0-2ea44f)
![Firmware](https://img.shields.io/badge/firmware-MicroPython%201.29%20%2B%20ROMFS%20%2B%20Bluepad32-2b2728)
![Hardware](https://img.shields.io/badge/hardware-ESP32%20%2B%20PCA9685%20%2B%20DualShock%204-0a7bbb)
![Checks](https://img.shields.io/badge/checks-541%20automated%20%2B%20on--board-6f42c1)
![Wi-Fi test](https://img.shields.io/badge/Wi--Fi%20load%20test-0%20drops-2ea44f)

> This is the **`esp32-control` branch** of **[Dune Hauler](https://github.com/Pepper0niii/Dune-Hauler)**, our CCQ graduation project (Fall 2026): the ESP32
> firmware and phone app that drive the arm **and** the car from one PS4 controller. The 3D-printed arm is on
> [`clamp-arm`](https://github.com/Pepper0niii/Dune-Hauler/tree/clamp-arm), the wiring and electronics base on [`electronics`](https://github.com/Pepper0niii/Dune-Hauler/tree/electronics), and the
> project overview, final report and videos on [`main`](https://github.com/Pepper0niii/Dune-Hauler).
>
> **Download this branch:** [esp32-control.zip](https://github.com/Pepper0niii/Dune-Hauler/archive/refs/heads/esp32-control.zip)

<p align="center">
  <img src="docs/img/app-channels.png" width="19%" alt="All 16 channels">
  <img src="docs/img/calibrate.png" width="19%" alt="Guided calibration with Set HOME">
  <img src="docs/img/clamp-phone.png" width="19%" alt="Project Clamp v19 page">
  <img src="docs/img/controller.png" width="19%" alt="PS4 controller page">
  <img src="docs/img/controller-buttons.png" width="19%" alt="Choose the function of every button">
</p>
<p align="center"><sub>Channels &middot; guided calibration &middot; Project Clamp v19 &middot; PS4 controller &middot; choose every button (4.0)</sub></p>

## Start here

| You are... | Read | Time |
|---|---|---|
| **New user** - you have a board and want servos moving | [Getting started](docs/GETTING-STARTED.md), then the [User guide](docs/USER-GUIDE.md) | 15 min |
| **Driving with the PS4 controller** | [PS4 controller](docs/CONTROLLER.md) (buttons, speeds, light colours) | 5 min |
| **A colleague** - you want to know what this is and where it stands | [One-page overview](docs/OVERVIEW.md) | 3 min |
| **A developer** - you will change the code | [Developer notes](docs/DEVELOPER.md) and [Architecture](docs/ARCHITECTURE.md) (diagrams) | 30 min |
| **Looking for a feature or a version** | [Feature list](docs/FEATURES.md), [Versions](docs/VERSIONS.md), [Changelog](CHANGELOG.md) | - |
| **Something is wrong** | [Troubleshooting](docs/TROUBLESHOOTING.md) - a blinking red controller light means "look here" | - |

All documents: [docs/README.md](docs/README.md).

## How it fits together

```mermaid
flowchart LR
    P["Phone browser<br/>(up to 2 with Bluetooth on)"] -- "Wi-Fi hotspot, WPA2<br/>http://192.168.4.1" --> E
    C["PS4 DualShock 4"] -- "Bluetooth Classic" --> E
    subgraph E["ESP32 (MicroPython 1.29 + ROMFS + Bluepad32)"]
        W["Web server + WebSocket"] --> A["App: limits, calibration,<br/>profiles, controller"]
        A --> G["Engine (20 ms loop)"]
    end
    G -- "I2C 400 kHz" --> D["PCA9685<br/>16 channels"]
    D --> S["Servos<br/>(own 6 V supply)"]
```

Everything a phone or the controller does goes through the same checks: every value is clipped to the joint's
min..max, and nothing moves until the joint and the master OUTPUT are on. More diagrams:
[Architecture](docs/ARCHITECTURE.md).

## What it does

| Area | In short | Details |
|---|---|---|
| **Safety** | Everything starts OFF; E-STOP on every page, the PS button and the board's BOOT button; controller lost = all off; failsafe and idle auto-off | [Features](docs/FEATURES.md#safety) |
| **Channels** | 16 channels: servo (&micro;s), PWM %, raw counts or on/off; sliders, fine steps, trim, travel time, angle units, presets | [User guide](docs/USER-GUIDE.md#channels-tab) |
| **Limits + calibration** | Min / Home / Max checked as one set and saved all-or-nothing; guided calibration with **Set HOME here**, Reverse and factory-limit unlock | [User guide](docs/USER-GUIDE.md#calibrate-a-joint) |
| **Motion** | Sync groups, mirrored moves, sweeps, scenes and sequences; reversed joints keep the **same speed on both sides of home** | [Features](docs/FEATURES.md#motion) |
| **Profiles** | Whole setups saved on the board; one loads at power-up | [User guide](docs/USER-GUIDE.md#profiles-tab) |
| **PS4 controller** | Sticks, triggers, D-pad; **5 speeds** (times set in the app), rumble at the limits, glide-to-HOME, light bar = speed, **blinking red = problem**; **4.0: any function on any button, four couplers, unlimited recordings (Record / Play)**; ready to drive without a phone | [Controller](docs/CONTROLLER.md) |
| **Wi-Fi** | Own hotspot with your password, captive portal, compressed pages, memory guard; 0 drops in the 2-phone load test | [Features](docs/FEATURES.md#wi-fi-and-web-app) |
| **Project Clamp** | Add-on page for the v19 arm with its calibrated profile | [Clamp page](docs/CLAMP.md) |

## The PS4 controller at a glance

| Control | Does | | Light bar | Means |
|---|---|---|---|---|
| Left stick &uarr;&darr; | Lift | | blue / cyan / green / yellow / **red** | speed: very slow ... **very fast** |
| L2 / R2, D-pad &larr; &rarr; | Grip open / close | | dim white | joints off (hold SHARE 1 s) |
| D-pad &uarr; &darr;, R1 / L1 | faster / slower (5 levels) | | purple | calibrating |
| &#x2715; | glide to HOME | | white | E-STOP |
| SHARE 1 s | joints ON / OFF | | **blinking red** | **problem**: driver board missing or safe mode |
| PS | E-STOP | | | |
| Circle / Square / Triangle / L3 | right / left / front / back coupler (4.0) | | | |
| R3 (stick click) | Record; a Play button per recording (4.0) | | | |

These are the defaults: every button can be changed on the controller page ([CONTROLLER.md](docs/CONTROLLER.md#choosing-the-buttons-40)).

## In numbers

| | |
|---|---|
| Version | **4.0.0** - 13 releases since 1.0.0 ([Versions](docs/VERSIONS.md)) |
| Code on the board | 19 Python files (4,223 lines) + 5 web pages (1,459 lines, 46 KB sent compressed) |
| Automated checks | **541** in 13 test suites on the PC, plus `board_check.py` on the real board |
| Wi-Fi load test (2 phones + Bluetooth, 4 min) | 0 drops, 233 / 233 pings, 20 / 20 page loads |
| Memory | network memory free stays 17-24 KB under the 2-phone load; Python heap 80 KB, grows only while 16 KB stay free for Wi-Fi |

<p align="center">
  <img src="docs/img/stats-wifi.svg" width="49%" alt="Wi-Fi load test by version">
  <img src="docs/img/stats-tests.svg" width="49%" alt="Automated checks per suite">
</p>

All charts and the code map: [docs/STATS.md](docs/STATS.md) (made by `python tools/stats.py`).

## Versions

```mermaid
timeline
    title 16 Channel Servo Tester
    v1 (Nov 8) : 1.0.0 the servo tester : 1.1.0 add-ons, Project Clamp
    v2 (Nov 11-13) : 2.0.0 limits that never change by accident : 2.0.1 calibration saves, Reverse in calibration
    v3 (Nov 15-16) : 3.0.0 PS4 controller : 3.1.0 Wi-Fi that stays up : 3.2.0 controller-only driving, Set HOME : 3.3.0 same speed both sides : 3.4 - 3.6 speed buttons, 5 speeds, speed colours : 3.7.0 blinking red on problems
    v4 (Nov 24-29) : 4.0.0 choose every button, four couplers, unlimited recordings : 4.1.0 couplers held to press (car optocouplers)
```

Which firmware each version needs and how to update: [docs/VERSIONS.md](docs/VERSIONS.md). Every change in detail:
[CHANGELOG.md](CHANGELOG.md).

## Using it on Dune Hauler

| App channel | PCA9685 output | Connected to | Job |
|---|---|---|---|
| CH2 | 1 | Lift servo (RDS3225) | Raise / lower the arm |
| CH3 | 2 | Grip servo (RDS3225) | Open / close the crab claws |
| CH4 | 3 | Optocoupler U1 (330 Ω) | Car remote **Right** button: steer right |
| CH5 | 4 | Optocoupler U2 (330 Ω) | Car remote **Left** button: steer left |
| CH6 | 5 | Optocoupler U3 (330 Ω) | Car remote **Front** button: drive forward |
| CH7 | 6 | Optocoupler U4 (330 Ω) | Car remote **Back** button: drive backward |

1. Flash and start the app (Quick start below), join the Wi-Fi and open `http://192.168.4.1/`.
2. Open the Clamp page and load the calibrated profile, or calibrate both joints yourself
   ([docs/CLAMP.md](docs/CLAMP.md)). Our limits: lift 1250 / **1777** / 1951 µs, grip 1241 / **1773** / 1835 µs
   (min / **home** / max), both Reverse.
3. Give CH4-CH7 the **Relay / on-off switch** preset (mode *Digital*). On the controller page, card **Couplers**, set them as the four couplers (right, left, front,
   back) and give each one a PS4 button. A coupler "presses" its car button only while you hold the PS4 button, and
   opposite buttons (left + right, front + back) are never pressed together.
4. Pair the DualShock 4 ([docs/CONTROLLER.md](docs/CONTROLLER.md)) and drive.

Wiring for the whole car (battery, buck converter, optocouplers, remote PCB) is on the
[`electronics`](https://github.com/Pepper0niii/Dune-Hauler/tree/electronics) branch.

## What you need

| Part | Notes |
|---|---|
| ESP32 dev board | classic ESP32-WROOM-32 with USB, 4 MB flash (tested: CH340 USB chip) |
| PCA9685 board | the common 16-channel I2C breakout (address 0x40) |
| Servo power supply | sized for your servos (RDS3225: 6.0-6.8 V, 8 A or more). **Never** power servos from the ESP32 or USB |
| PS4 DualShock 4 (optional) | pairs once, then just press PS |
| 4 jumper wires + a USB **data** cable | 3V3, GND, SDA (GPIO21), SCL (GPIO22) - see [docs/WIRING.md](docs/WIRING.md) |

## Quick start (Windows)

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\start.ps1
```

It installs the tools, finds the board, loads the app, checks it on the board and prints the Wi-Fi name, password and
address. A **brand-new board** needs the project firmware once (this erases it):

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\flash.ps1 -ManualBoot
```

(hold **BOOT**, tap **EN**, release BOOT when it says `Connecting...`). Then on your phone: join
**`16 Channel Servo Tester`** (password **`servotester`** the first time), open **http://192.168.4.1/** and choose your
own password. macOS / Linux and every detail: [docs/GETTING-STARTED.md](docs/GETTING-STARTED.md).

No board yet? `tools\setup.ps1 -Dev`, then `tools\sim.ps1` and open http://localhost:8080 - the same app with a
simulated driver.

## Repository layout

```
16-channel-servo-tester/      the app
  src/                        what runs on the ESP32 (19 Python modules - code map in docs/STATS.md)
    www/                      index.html (app), cal.html (calibration), pad.html (controller), setup.html, addons/clamp/
  dev/                        simulator, fake controller, test suites, screenshots, on-board check and load test
firmware/                     ready-to-flash images + how to rebuild them (MicroPython patches, Bluepad32 module)
tools/                        start / flash / deploy / test / sim (PowerShell) + stats.py - see tools/README.md
docs/                         guides, diagrams, statistics, images
CHANGELOG.md                  every change, newest first
```

## Status

**4.1.0 runs on the finished Dune Hauler** (ESP32-WROOM-32 + PCA9685 + two RDS3225 servos + the car's remote PCB on
four optocouplers + a DualShock 4). One driver drives the car and works the arm from the PS4 controller; field-tested in
December 2026. The PC test suites pass, and `board_check.py` passes on the real board. The Wi-Fi drops of 3.0 were found
and fixed in 3.1 (the hotspot's WPA2 re-keying, measured with a second Wi-Fi card). What is and is not verified:
[docs/DEVELOPER.md](docs/DEVELOPER.md#verified--not-verified-v370-2026-11-16).

Note: E-STOP (PS) and SHARE release every coupler, so the car stops with the arm. What the car does when the controller
connection is lost has not been tested on the real car yet; test it on a stand (wheels off the ground) before relying on it.

## Authors

Mohammed Ali Alahmad and Mubarak Al Kuwari, Mechanical Engineering Technology, Community College of Qatar (Fall 2026),
supervised by Dr. Faysal Fayez Eliyan, with thanks to Sultan for his help. Licence: see [LICENSE](LICENSE).
