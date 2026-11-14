# 16 Channel Servo Tester

**Control a PCA9685 16-channel servo / PWM driver from your phone. The ESP32 makes its own Wi-Fi - no app, no
internet, no cloud.** Join the hotspot, open `http://192.168.4.1/`, move servos. It is also the controller for the
**Project Clamp** robot arm.

![Version](https://img.shields.io/badge/version-3.0.0-2ea44f)
![MicroPython](https://img.shields.io/badge/MicroPython-1.29%20%2B%20ROMFS-2b2728)
![Hardware](https://img.shields.io/badge/hardware-ESP32%20%2B%20PCA9685-0a7bbb)
![Tests](https://img.shields.io/badge/tests-8%20suites%20%2B%20on--board%20check-6f42c1)

> This is the **`ESP-Web-Apps` branch** of [Project-Clamp](https://github.com/Pepper0niii/Dune-Hauler): only the ESP32
> software. The 3D-printed arm is on [`Clamp-Arm`](https://github.com/Pepper0niii/Dune-Hauler/tree/Clamp-Arm), the
> voice robot on [`AI-Robot`](https://github.com/Pepper0niii/Dune-Hauler/tree/AI-Robot), and the overview on
> [`main`](https://github.com/Pepper0niii/Dune-Hauler).

<p align="center">
  <img src="docs/img/app-channels.png" width="19%" alt="All 16 channels">
  <img src="docs/img/app-channel-settings.png" width="19%" alt="Channel limits and settings">
  <img src="docs/img/calibrate.png" width="19%" alt="Guided calibration">
  <img src="docs/img/clamp-phone.png" width="19%" alt="Project Clamp v19 page">
  <img src="docs/img/setup.png" width="19%" alt="First setup: your own Wi-Fi password">
</p>
<p align="center"><sub>Channels &middot; limits &middot; guided calibration &middot; Project Clamp v19 &middot; first setup</sub></p>

## Why it is safe to point at real hardware

- **Everything starts OFF.** Nothing moves until you switch a channel ON *and* the master OUTPUT on. **E-STOP** is on
  every page, and the board's BOOT button can be a hardware E-STOP.
- **Limits that never change by accident.** Min / Home / Max are whole numbers, changed by name, checked as one set
  (`factory min <= min <= home <= max <= factory max`) and saved all-or-nothing. A bad value is refused with a reason;
  the page only shows what the board confirmed. Every pulse is clipped to the limits, trim included.
- **Guided calibration, buttons only.** The joint goes slowly to neutral, you nudge it 1 or 5 &micro;s at a time to each
  end and tap *This is the MAX / MIN* (saved 5 &micro;s inside, so the servo never presses on its stop). The factory
  limits can be **unlocked** in the same tool, with a double confirmation. Cancel restores everything.
- **Safe storage.** Every save is written to a temporary file, read back and compared, then swapped in; a damaged file
  is restored from its backup copy automatically.
- **Your own Wi-Fi password** at first setup (WPA2 only, 10+ characters), at most 3 phones, rate-limited commands,
  every input checked on the board. A watchdog, a crash counter with safe mode and memory guards keep it running.

## Features

| | |
|---|---|
| **Channels** | 16 channels: servo (&micro;s), PWM %, raw counts or on/off. Live gauge, slider, fine steps, exact entry, name, reverse, trim, travel time (speed), angle calibration, presets (SG90, MG996R, 333 Hz digital, ESC, LED, relay ... and your own) |
| **Sync** | Channels move together by percentage of travel, with mirroring, wave sweeps and auto-sweep |
| **Scenes** | Save poses and play them back as sequences with transition and hold times |
| **Profiles** | Whole setups saved on the board; one can load at power-up; shows what you changed since loading |
| **Driver** | PWM 24-1526 Hz, oscillator calibration, output stage, sleep, I2C scan, failsafe, idle auto-off, event log |
| **PS4 controller** | v3: a DualShock 4 over Bluetooth drives the joints next to the phone app - sticks in speed or position mode, L2/R2 grip, D-pad steps, PS = E-STOP, light bar + buzz at limits ([docs/CONTROLLER.md](docs/CONTROLLER.md)) |
| **Add-ons** | Separate, deletable pages. Built in: **Project Clamp v19** ([docs/CLAMP.md](docs/CLAMP.md)) - big hold-to-move Lift / Grip buttons, live drawing of the arm, its own safe profile |

## Project Clamp v19

The add-on controls the v19 arm (Design B: lift + crab claws). Since v3 its built-in profile holds the limits
**calibrated on the real arm** (downloaded from the board on 2026-11-15); both servos turn the other way, so both have
*Reverse* on:

| Joint | Factory limits | Min | Home | Max | |
|---|---|---|---|---|---|
| Lift (CH2) | 1300-1920 &micro;s | 1305 | 1500 (arm level) | 1915 | reversed, full speed |
| Grip (CH3) | 997-1877 &micro;s | 1002 | 1500 (claws in the middle) | 1872 | reversed, full speed |

Calibrate again whenever the arm changes: it always moves slowly, and saving also updates the loaded profile.

## What you need

| Part | Notes |
|---|---|
| ESP32 dev board | classic ESP32-WROOM-32 with USB, 4 MB flash (tested: CH340 USB chip) |
| PCA9685 board | the common 16-channel I2C breakout (address 0x40) |
| Servo power supply | sized for your servos (RDS3225: 6.0-6.8 V, 8 A or more). **Never** power servos from the ESP32 or USB |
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

## Under the hood

- **PS4 controller in one short path.** Bluepad32 (Bluetooth Classic) is built into the firmware as a small C module
  that keeps only the latest report; `pad.py` reads it 50 times a second and calls the same `set_value()` as a phone.
- **MicroPython 1.29 + ROMFS.** The project firmware ([firmware/BUILD.md](firmware/BUILD.md)) runs the app's compiled
  code straight from a flash partition, and starts with an 80 KB Python heap. On the real board with the hotspot up:
  **82 KB Python memory and 83 KB Wi-Fi memory free** (stock MicroPython: 44 KB / ~26 KB, which failed a 3-phone load test).
- **Small messages, no polling.** An event hub announces changes; the 16 channels travel in four small messages;
  page loads are built one message at a time; each phone's send queue is capped.
- **One self-contained web page** per screen (no frameworks, no CDN), served by a hand-written async HTTP + WebSocket
  server with a captive portal.

## Documentation

| | |
|---|---|
| [Getting started](docs/GETTING-STARTED.md) | flash, install, first connection (Windows, macOS, Linux) |
| [Wiring](docs/WIRING.md) | diagram, power, safety |
| [User guide](docs/USER-GUIDE.md) | every tab and setting, calibration, unlocking factory limits |
| [PS4 controller](docs/CONTROLLER.md) | pairing, buttons, speed / position mode, safety |
| [Project Clamp](docs/CLAMP.md) | the v19 arm page, its profile and how the numbers were chosen |
| [Troubleshooting](docs/TROUBLESHOOTING.md) | flashing, Wi-Fi, PCA9685, power, memory |
| [Developer notes](docs/DEVELOPER.md) | architecture, protocol, firmware, memory, tests, what is verified |
| [Changelog](CHANGELOG.md) | what changed in each version |

## Repository layout

```
16-channel-servo-tester/
  src/          what runs on the ESP32: main.py (2 lines), start.py, app.py, limits.py, calib.py, sec.py, ...
    www/        index.html (the app), cal.html (calibration), pad.html (PS4 controller), setup.html, addons/clamp/
  dev/          simulator, tests, screenshots, board_check.py, board_soak.py (load test on the board)
firmware/       project firmware (MicroPython 1.29 + ROMFS, v3 + Bluepad32 / ds4 module) and how to rebuild it
tools/          start / flash / deploy / test / sim ... (PowerShell)
docs/           guides and images
```

## Status

**Version 3.0.0** adds the PS4 controller: all 9 test suites pass on the PC, including 68 controller checks with a
simulated DualShock 4 (`dev/test_pad.py`). See the changelog for what has been checked on the real board.
**Version 2.0.0:** all 8 test suites passed on the PC (`tools\test.ps1`); `dev/board_check.py` passes on the real
ESP32, and the board ran a 3-phone load test without a memory error. Not yet verified: real servo motion and turning
direction on the arm, and use from a real phone over the hotspot. Details in [docs/DEVELOPER.md](docs/DEVELOPER.md#verified--not-verified-handoff-2026-11-11-v200-incl-the-memory-work).
