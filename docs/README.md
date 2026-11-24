# Documentation

Everything about the 16 Channel Servo Tester (version 4.0.0), grouped by who it is for. Start at the top of your
group; each page links on to the next one.

## New user - get it running and use it

| Page | What is in it |
|---|---|
| [Getting started](GETTING-STARTED.md) | flash, install, first connection (Windows; macOS / Linux untested) |
| [Wiring](WIRING.md) | diagram, servo power, safety before first power-up |
| [User guide](USER-GUIDE.md) | every tab and setting, guided calibration, Set HOME, profiles |
| [PS4 controller](CONTROLLER.md) | pairing, every button, the 5 speeds, light colours, rumble |
| [Project Clamp](CLAMP.md) | the v19 arm page, its profile and current calibration |
| [Troubleshooting](TROUBLESHOOTING.md) | flashing, Wi-Fi, PCA9685, controller, blinking red light |

## Colleague - what is this and where does it stand

| Page | What is in it |
|---|---|
| [Overview](OVERVIEW.md) | one page: what it is, status, how to try it, where things are |
| [Features](FEATURES.md) | every feature by area, with the version that brought it |
| [Versions](VERSIONS.md) | release timeline, which firmware each needs, how to update |
| [Statistics](STATS.md) | code size, checks, page sizes, memory and Wi-Fi measurements (charts) |

## Developer - change the code

| Page | What is in it |
|---|---|
| [Developer notes](DEVELOPER.md) | repository map, runtime model, protocol, tests, pitfalls, verified / not verified |
| [Architecture](ARCHITECTURE.md) | diagrams: system, modules, a tap from phone to servo, the controller path, boot, storage, light bar |
| [Firmware build](../firmware/BUILD.md) | rebuilding the MicroPython + Bluepad32 image, patches, NVS tuning |
| [Tools](../tools/README.md) | every script in `tools/` |
| [ESP32 notes](ESP-NOTES.md) | the tested board and numbers worth remembering |
| [Changelog](../CHANGELOG.md) | every change, newest first |

## Images

`img/*.png` are made by `16-channel-servo-tester/dev/make_screenshots.py` (simulator + Chrome), `img/stats-*.svg` by
`tools/stats.py`, `img/wiring.svg` by hand. The diagrams in the pages are Mermaid, drawn by GitHub.
