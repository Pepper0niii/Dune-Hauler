# Versions

The version is the `VERSION` constant in `16-channel-servo-tester/src/app.py`; the app shows it in Driver > System and
the serial log prints it at boot. Every change in detail: [CHANGELOG.md](../CHANGELOG.md).

**Numbering:** major = a new kind of thing (3 = the PS4 controller, 4 = a programmable pad: choose the buttons, couplers, recordings), minor = a feature, patch = a fix. A new major
or a firmware change is called out below; everything else is an app-only update that keeps your settings.

## Timeline

```mermaid
timeline
    title Releases
    section v1 - the servo tester
        1.0.0 (Nov 8) : 16 channels, Wi-Fi hotspot, scenes, sync, profiles
        1.1.0 : add-ons, Project Clamp page, on-board check
    section v2 - safe limits (Nov 11-13)
        2.0.0 : limits as one checked set, guided calibration, own password, safe storage, ROMFS firmware
        2.0.1 : calibration saves into the profile, Reverse in calibration, Clamp step buttons
    section v3 - PS4 controller (Nov 15-16)
        3.0.0 : DualShock 4 over Bluetooth
        3.1.0 : Wi-Fi that stays up
        3.2.0 : no phone needed, rumble, glide HOME, Set HOME
        3.3.0 : same speed both sides of home
        3.4.0 - 3.6.0 : D-pad speed, 5 speeds, light bar = speed
        3.7.0 : blinking red when something is wrong
    section v4 - programmable pad (Nov 24)
        4.0.0 : button assignment, four couplers, unlimited recordings
        4.1.0 (Nov 29) : couplers held to press, optocouplers (Digital mode)
```

## All releases

| Version | Date | Headline | Firmware | Update with |
|---|---|---|---|---|
| **4.1.0** | 2026-11-29 | Couplers press only while held, right/left and front/back never together, work in Digital mode (optocouplers) | PAD (3.1 build) | `deploy.ps1` |
| 4.0.0 | 2026-11-24 | Choose the function of every pad button, four couplers, unlimited recordings | PAD (3.1 build) | `deploy.ps1` |
| 3.7.0 | 2026-11-16 | Light bar blinks red when the driver board is missing or in safe mode | PAD (3.1 build) | `deploy.ps1` |
| 3.6.0 | 2026-11-16 | Light bar shows the speed (red = very fast); E-STOP white, joints off dim white | PAD | `deploy.ps1` |
| 3.5.0 | 2026-11-16 | 5 speed levels, the five times editable in the app | PAD | `deploy.ps1` |
| 3.4.0 | 2026-11-16 | D-pad up / down change the speed | PAD | `deploy.ps1` |
| 3.3.0 | 2026-11-16 | Reversed joints keep the same speed on both sides of home | PAD | `deploy.ps1` |
| 3.2.0 | 2026-11-15 | Controller-only driving, rumble at the limits, glide HOME, Set HOME in calibration | PAD | `deploy.ps1` |
| 3.1.0 | 2026-11-15 | Wi-Fi that stays up: pairing window, memory reserve, WPA2 re-key fix | **PAD rebuilt** | `flash.ps1 -SkipErase` + `deploy.ps1` |
| 3.0.0 | 2026-11-15 | PS4 DualShock 4 over Bluetooth | **new: PAD** | `flash.ps1 -SkipErase` + `deploy.ps1` |
| 2.0.1 | 2026-11-13 | Calibration really saves, Reverse in calibration, finer Clamp buttons | ROMFS | `deploy.ps1` |
| 2.0.0 | 2026-11-11 | Limits that never change by accident, guided calibration, security, safe storage | **new: ROMFS** | `flash.ps1` + `deploy.ps1` |
| 1.1.0 | 2026-11-08 | Add-ons, Project Clamp page, friend-ready docs | stock 1.29 | `deploy.ps1` |
| 1.0.0 | 2026-11-08 | The 16 Channel Servo Tester | stock 1.29 | - |

![Automated checks at each release](img/stats-history.svg)

<sub>Counted by `tools/stats.py` in the git history: the `check(...)` calls in the test files at the last commit of
each version.</sub>

## Firmware images (`firmware/`)

| File | For | What is in it |
|---|---|---|
| `ESP32_SERVO_TESTER_PAD-v1.29.0-romfs-ps4.bin` | **3.0 and later (default)** | MicroPython 1.29 + ROMFS + Bluepad32 `ds4` module; since 3.1: Wi-Fi memory reserve, NVS tuning, hotspot pinned to WPA2-AES |
| `ESP32_SERVO_TESTER-v1.29.0-romfs.bin` | 2.x, or 3.x without a controller (`flash.ps1 -NoPad`) | MicroPython 1.29 + ROMFS, no Bluetooth |
| `ESP32_GENERIC-20260824-v1.29.0.bin` | 1.x, testing only (`flash.ps1 -Stock`) | stock MicroPython; the app runs, with much less free memory |

How to rebuild them: [firmware/BUILD.md](../firmware/BUILD.md).

## How to update a board

```mermaid
flowchart TD
    A["New version in git"] --> B{"Firmware changed?<br/>(see the table)"}
    B -- "no (most updates)" --> D["tools\deploy.ps1<br/>app + pages only"]
    B -- "yes" --> F["tools\flash.ps1 -SkipErase -ManualBoot<br/>(hold BOOT, tap EN)"] --> D
    D --> K["board_check.py ends with RESULT : OK"]
    K --> U["Your settings, profiles and calibration in /data are kept"]
```

- **Back up first** (Driver tab > Backup, or `mpremote fs cp -r :data backup\`). Neither `deploy.ps1` nor
  `flash.ps1 -SkipErase` touches `/data`, but a backup costs nothing.
- `flash.ps1` without `-SkipErase` erases the board: settings, profiles and calibration are gone (restore the backup).
- After a firmware flash the board's NVS tuning values go back to their defaults (heap 80 KB, reserve 16 KB).

## Where each version's work is

| Area | Introduced | Changed in |
|---|---|---|
| Limits rule (`limits.py`) | 2.0.0 | 3.2.0 (Home edit keeps the joint still) |
| Guided calibration (`calib.py`, `cal.html`) | 2.0.0 | 2.0.1, 3.2.0 (Set HOME) |
| PS4 controller (`pad.py`, `pad.html`, `firmware/usermod/ds4`) | 3.0.0 | 3.1 - 3.7 |
| Even speed with Reverse (`engine.move_by`) | 3.3.0 | - |
| Memory guard (`guard.py`) | 2.0.0 | 3.1.0 |
| Compressed pages (`server.py`, `deploy.ps1`) | 3.1.0 | - |
