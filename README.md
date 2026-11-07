# ESP32 Servo Tester - 16-channel PCA9685 controller you run from your phone

An ESP32 creates its own Wi-Fi hotspot and serves a phone-friendly web app that controls **everything on a PCA9685
16-channel, 12-bit PWM driver**: servos, ESCs, LEDs, motor drivers, relays. No internet, no app store, no cloud.
Join the hotspot, open `http://192.168.4.1/`, and move servos.

> This is the **`ESP-Web-Apps` branch** of the [Project-Clamp](https://github.com/Pepper0niii/Dune-Hauler) repository. It holds only the ESP32 software.
> The 3D-printed robot arm is the [`Clamp-Arm`](https://github.com/Pepper0niii/Dune-Hauler/tree/Clamp-Arm) branch, the voice-controlled
> robot is the [`AI-Robot`](https://github.com/Pepper0niii/Dune-Hauler/tree/AI-Robot) branch, and the guide to all of them is on
> [`main`](https://github.com/Pepper0niii/Dune-Hauler).

<p align="center">
  <img src="docs/img/app-channels.png" width="23%" alt="Channels tab">
  <img src="docs/img/app-sync.png" width="23%" alt="Sync groups">
  <img src="docs/img/app-scenes.png" width="23%" alt="Scenes and sequences">
  <img src="docs/img/clamp-phone.png" width="23%" alt="Project Clamp emulator add-on">
</p>

## What it does

- **16 channels**, each with an ON/OFF toggle, name, live gauge, slider, fine-step buttons and exact value entry
- **Min / max limits**, home position, reverse, trim, travel-time (speed limit), angle calibration per channel
- **Sync groups**: channels move together by percentage of travel, with mirroring, wave sweeps and auto-sweep
- **Scenes and sequences**: save poses, play them back in order with transition and hold times
- **Profiles**: save and delete whole setups; one can load automatically at power-up. Everything is stored in the ESP flash
- **Servo presets** (SG90, MG996R, digital 333 Hz, ESC, LED dimmer, relay ...) plus your own
- **Driver control**: PWM frequency 24-1526 Hz, oscillator calibration, output stage, sleep, I2C scan, failsafe
- **Master OUTPUT switch and E-STOP** always on screen; everything powers up **OFF**
- **Add-ons**: separate, deletable pages. The first one is **Project Clamp v18**, a controller for the clamp robot arm
  with a live emulator ([docs/CLAMP.md](docs/CLAMP.md))

## What you need

| Part | Notes |
|---|---|
| ESP32 dev board | classic **ESP32-WROOM-32** with USB (tested: CH340 USB chip, 4 MB flash) |
| PCA9685 16-channel PWM board | the common I2C breakout (address 0x40) |
| Servo power supply | 5-6 V, sized for your servos (a BEC or bench supply). **Never** power servos from the ESP32 or USB |
| 4 jumper wires | 3V3, GND, SDA, SCL |
| USB **data** cable | many cables only charge |
| A phone or laptop | to use the web app |

## Quick start

**1. Wire it** - see [docs/WIRING.md](docs/WIRING.md): ESP32 `3V3`, `GND`, `GPIO21` (SDA), `GPIO22` (SCL) to the PCA9685, servo supply to `V+`.

**2. Flash and install (Windows, PowerShell, from this folder):**

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\install.ps1
```

It installs the tools, downloads MicroPython, flashes the board and copies the app. If the board does not enter flashing
mode by itself, hold its **BOOT** button while it says `Connecting...`. macOS / Linux commands and every detail:
[docs/GETTING-STARTED.md](docs/GETTING-STARTED.md).

**3. Use it:** on your phone join Wi-Fi **`16 Channel Servo Tester`** (password **`servotester`**), then open
**http://192.168.4.1/**. Change the password in the Driver tab.

No board yet? Try it on your PC with a simulated driver: `powershell -File .\tools\sim.ps1` then open http://localhost:8080
(after `tools\setup.ps1 -Dev`).

## Documentation

| | |
|---|---|
| [Getting started](docs/GETTING-STARTED.md) | download, flash, install, first connection (Windows, macOS, Linux) |
| [Wiring](docs/WIRING.md) | diagram, power, safety |
| [User guide](docs/USER-GUIDE.md) | every tab and setting explained |
| [Project Clamp add-on](docs/CLAMP.md) | the robot-arm controller and emulator |
| [Troubleshooting](docs/TROUBLESHOOTING.md) | flashing, Wi-Fi, PCA9685, power problems |
| [Developer notes](docs/DEVELOPER.md) | architecture, protocol, add-on format, tests (for contributors, and for future you) |
| [Changelog](CHANGELOG.md) | what changed in each version |

## Repository layout

```
16-channel-servo-tester/   the app
  src/                     what runs on the ESP32 (MicroPython)
    main.py  app.py  engine.py  server.py  pca9685.py  store.py  util.py
    www/index.html         the web app (one self-contained file)
    www/addons/clamp/      the Project Clamp add-on (deletable)
  dev/                     simulator, tests, screenshot and on-board check scripts
tools/                     setup / flash / deploy / repl / sim / test scripts (PowerShell)
docs/                      guides and images
```

## Status

Version 1.1.0. The firmware runs on a real ESP32 with a PCA9685 detected on the bus; the web app, add-on system and
deploy scripts were tested on that board and on the PC simulator (67 automated checks). Servo motion with real loads has
not been tested yet. See the [changelog](CHANGELOG.md).
