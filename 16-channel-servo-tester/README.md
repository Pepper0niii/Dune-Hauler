# 16 Channel Servo Tester (the app) - version 2.0.0

ESP32 + PCA9685 (16-channel, 12-bit PWM). The ESP32 creates its own Wi-Fi hotspot named
**16 Channel Servo Tester**; open the page from your phone and control everything.

- Wi-Fi name `16 Channel Servo Tester`, password `servotester` the first time; the page then makes you choose your own
- Page: http://192.168.4.1/ (a captive portal usually opens it for you)
- Wiring: ESP32 `3V3`, `GND`, `GPIO21` (SDA), `GPIO22` (SCL) to the PCA9685; servo power on `V+` from a separate 5-6 V supply

This folder is the app itself. The guides are in the repository's [`docs`](../docs) folder:

| | |
|---|---|
| [Getting started](../docs/GETTING-STARTED.md) | install on a board, step by step |
| [Wiring](../docs/WIRING.md) | diagram and power |
| [User guide](../docs/USER-GUIDE.md) | every tab and setting |
| [Project Clamp add-on](../docs/CLAMP.md) | the Project Clamp v19 arm controller |
| [Troubleshooting](../docs/TROUBLESHOOTING.md) | when something does not work |
| [Developer notes](../docs/DEVELOPER.md) | architecture, protocol, add-on format, tests |

## Quick commands (Windows, from the repository root)

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\start.ps1     # the one command: tools + copy the app + check + next step
powershell -ExecutionPolicy Bypass -File .\tools\start.ps1 -Flash   # brand-new board: install MicroPython first (erases it)
powershell -ExecutionPolicy Bypass -File .\tools\deploy.ps1    # copy the app only (compiles to .mpy; after any change)
powershell -ExecutionPolicy Bypass -File .\tools\sim.ps1       # run on the PC with a simulated driver (needs setup.ps1 -Dev)
powershell -ExecutionPolicy Bypass -File .\tools\test.ps1      # automated tests
```

## Folder layout

- `src/` is what gets copied to the board (every `.py` except `main.py` as precompiled `.mpy`): `main.py`, `app.py`,
  `chmsg.py`, `limits.py`, `calib.py`, `sec.py`, `engine.py`, `server.py`, `store.py` and helpers, `www/index.html`,
  `www/cal.html`, `www/setup.html`, and `www/addons/<id>/` for add-ons
- `dev/` holds the simulator, tests, screenshot generator and the on-board check

## Add-ons

An add-on is a folder `src/www/addons/<id>/` with `addon.json` and `page.html`. The app lists it, serves it at
`/a/<id>`, and installs the profile it ships with once. **Delete** (Profiles tab) removes the page and its profile from
the board; `deploy.ps1` puts them back. The built-in one is **Project Clamp v19** (`/a/clamp`, Design B: lift on CH2, crab-claw
grip on CH3, CH1 unused): see [docs/CLAMP.md](../docs/CLAMP.md). Format details: [docs/DEVELOPER.md](../docs/DEVELOPER.md#add-ons).
