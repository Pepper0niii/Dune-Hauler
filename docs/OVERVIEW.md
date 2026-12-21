# One-page overview

_For a colleague who wants to know what this is, how far it is, and how to try it. Version 4.0.0, 2026-11-24._

## What it is

A small ESP32 board that **drives up to 16 servos** through a PCA9685 driver board. You control it from **any phone
browser** (the ESP32 makes its own Wi-Fi hotspot; nothing to install, no internet) or from a **PS4 DualShock 4** over
Bluetooth. It is the controller of **Project Clamp**, a 3D-printed robot arm (lift + crab-claw grip), and also works
as a general servo tester for any project.

<p align="center">
  <img src="img/clamp-phone.png" width="24%" alt="Clamp page">
  <img src="img/app-channels.png" width="24%" alt="Channels">
  <img src="img/controller.png" width="24%" alt="Controller page">
</p>

## Why it is built this way

| Choice | Reason |
|---|---|
| ESP32 makes its own Wi-Fi | works anywhere (workshop, outdoors), no router, no account, nothing leaves the board |
| Everything starts OFF, E-STOP everywhere | it drives real hardware that can break itself or pinch a finger |
| Limits checked as one set, saved all-or-nothing | a typo must never let a servo press against its printed stop |
| Guided calibration with buttons | find each joint's real ends without touching the arm |
| PS4 controller | hands-on driving with feel: rumble at the limits, speed shown on the light bar |
| Every button can be chosen, recordings are small files (4.0) | the same pad works for other arms; a recording is a few hundred bytes, so there can be many |
| MicroPython with a custom firmware | easy to change; the firmware keeps memory for Wi-Fi and Bluetooth |

## Status (2026-11-24)

| | |
|---|---|
| Runs on | the team's ESP32-WROOM-32 + PCA9685 + Project Clamp v19 arm + DualShock 4 (3.7.0; **4.0.0 is tested on the PC and not yet deployed**) |
| Tested | 541 automated checks in 13 suites on a PC simulator; on-board check after every change up to 3.7; Wi-Fi load test on the real board (3.1) |
| Wi-Fi | 0 drops in a 4-minute 2-phone load test with Bluetooth on (3.0 had drops every ~60 s; fixed in 3.1) |
| Open points | a long soak test with real phones; macOS / Linux install is untested; see [Developer notes](DEVELOPER.md#verified--not-verified-v400-2026-11-24) |

## Try it in 5 minutes without hardware

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\setup.ps1 -Dev
powershell -ExecutionPolicy Bypass -File .\tools\sim.ps1
```

Then open http://localhost:8080 - the same app with a simulated driver board.

## With the real board

1. Power the servos from their own supply, plug the ESP32 into USB.
2. On the phone: join **16 Channel Servo Tester**, open **http://192.168.4.1/**.
3. Or press **PS** on the paired controller: the joints switch on by themselves after power-up, the light bar shows
   the speed (red = fastest), **blinking red = something is wrong**.

## Where things are

| Need | Go to |
|---|---|
| The code that runs on the board | `16-channel-servo-tester/src/` ([code map](STATS.md#code-map)) |
| How it works, with diagrams | [Architecture](ARCHITECTURE.md) |
| What changed when | [Versions](VERSIONS.md), [Changelog](../CHANGELOG.md) |
| Every feature | [Features](FEATURES.md) |
| Numbers and charts | [Statistics](STATS.md) |
| The arm itself (CAD, prints) | [`clamp-arm` branch](https://github.com/Pepper0niii/Dune-Hauler/tree/clamp-arm) |

## Working on it together

- Change Python in `16-channel-servo-tester/src/`, run `tools\test.ps1` (all suites must pass), then `tools\deploy.ps1`
  and `board_check.py` on a real board. Details: [Developer notes](DEVELOPER.md).
- Keep features small: the board has about 40 KB of free Python memory, and simple settings should cost bytes, not
  kilobytes.
- Never change a joint's limits by hand in a file: use the app or the calibration (they check the whole set).
