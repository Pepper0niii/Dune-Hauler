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
  <img src="docs/img/clamp-phone.png" width="23%" alt="Project Clamp v19 add-on">
</p>

## What it does

- **16 channels**, each with an ON/OFF toggle, name, live gauge, slider, fine-step buttons and exact value entry
- **Min / home / max limits that never change by accident** (whole numbers, checked and confirmed by the board, factory limits),
  **guided button-only calibration**, reverse, trim, travel-time (speed limit), angle calibration per channel
- **Sync groups**: channels move together by percentage of travel, with mirroring, wave sweeps and auto-sweep
- **Scenes and sequences**: save poses, play them back in order with transition and hold times
- **Profiles**: save and delete whole setups; one can load automatically at power-up. Everything is stored in the ESP flash
- **Servo presets** (SG90, MG996R, digital 333 Hz, ESC, LED dimmer, relay ...) plus your own
- **Driver control**: PWM frequency 24-1526 Hz, oscillator calibration, output stage, sleep, I2C scan, failsafe
- **Master OUTPUT switch and E-STOP** always on screen; everything powers up **OFF**
- **Secure by default**: you choose the Wi-Fi password at first setup, WPA2 only, at most 3 phones
- **Add-ons**: separate, deletable pages. The built-in one is **Project Clamp v19**, a simple controller for the clamp
  robot arm with its own profile and a live view ([docs/CLAMP.md](docs/CLAMP.md))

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

**2. One command (Windows, PowerShell, from this folder):**

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\start.ps1
```

It installs the tools, finds the board, copies the app, checks it on the board and prints the next step. A brand-new
board (no MicroPython yet) needs `-Flash` added once (that erases the board). If the board does not enter flashing mode
by itself, hold its **BOOT** button while it says `Connecting...`. Every detail and macOS / Linux:
[docs/GETTING-STARTED.md](docs/GETTING-STARTED.md).

**3. Use it:** on your phone join Wi-Fi **`16 Channel Servo Tester`** (password **`servotester`** the first time), open
**http://192.168.4.1/** and choose your own Wi-Fi password when the page asks.

No board yet? Try it on your PC with a simulated driver: `powershell -File .\tools\sim.ps1` then open http://localhost:8080
(after `tools\setup.ps1 -Dev`).

## Documentation

| | |
|---|---|
| [Getting started](docs/GETTING-STARTED.md) | download, flash, install, first connection (Windows, macOS, Linux) |
| [Wiring](docs/WIRING.md) | diagram, power, safety |
| [User guide](docs/USER-GUIDE.md) | every tab and setting explained |
| [Project Clamp add-on](docs/CLAMP.md) | the Project Clamp v19 arm controller and its profile |
| [Troubleshooting](docs/TROUBLESHOOTING.md) | flashing, Wi-Fi, PCA9685, power problems |
| [Developer notes](docs/DEVELOPER.md) | architecture, protocol, add-on format, tests (for contributors, and for future you) |
| [Changelog](CHANGELOG.md) | what changed in each version |

## Repository layout

```
16-channel-servo-tester/   the app
  src/                     what runs on the ESP32 (MicroPython)
    main.py  app.py  chmsg.py  limits.py  calib.py  sec.py  engine.py  server.py  store.py ...
    www/index.html         the web app (one self-contained file); www/cal.html, www/setup.html
    www/addons/clamp/      the Project Clamp add-on (deletable)
  dev/                     simulator, tests, screenshot and on-board check scripts
tools/                     setup / flash / deploy / repl / sim / test scripts (PowerShell)
docs/                      guides and images
```

## Status

**Version 2.0.0** of the 16 Channel Servo Tester (see the [changelog](CHANGELOG.md) for what changed from v1.x). All
automated tests pass on the PC (`tools\test.ps1`) and `dev/board_check.py` passes on the real ESP32. Servo motion with
real loads and the real arm's turning direction have not been tested yet.
