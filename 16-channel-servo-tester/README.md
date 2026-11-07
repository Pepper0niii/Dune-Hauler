# 16 Channel Servo Tester (the app)

ESP32 + PCA9685 (16-channel, 12-bit PWM). The ESP32 creates its own Wi-Fi hotspot named
**16 Channel Servo Tester**; open the page from your phone and control everything.

- Wi-Fi name `16 Channel Servo Tester`, default password `servotester` (change it in the Driver tab)
- Page: http://192.168.4.1/ (a captive portal usually opens it for you)
- Wiring: ESP32 `3V3`, `GND`, `GPIO21` (SDA), `GPIO22` (SCL) to the PCA9685; servo power on `V+` from a separate 5-6 V supply

This folder is the app itself. The guides are in the repository's [`docs`](../docs) folder:

| | |
|---|---|
| [Getting started](../docs/GETTING-STARTED.md) | install on a board, step by step |
| [Wiring](../docs/WIRING.md) | diagram and power |
| [User guide](../docs/USER-GUIDE.md) | every tab and setting |
| [Project Clamp add-on](../docs/CLAMP.md) | the arm controller and emulator |
| [Troubleshooting](../docs/TROUBLESHOOTING.md) | when something does not work |
| [Developer notes](../docs/DEVELOPER.md) | architecture, protocol, add-on format, tests |

## Quick commands (Windows, from the repository root)

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\install.ps1   # tools + flash MicroPython + copy the app
powershell -ExecutionPolicy Bypass -File .\tools\deploy.ps1    # copy the app only (after any change)
powershell -ExecutionPolicy Bypass -File .\tools\sim.ps1       # run on the PC with a simulated driver (needs setup.ps1 -Dev)
powershell -ExecutionPolicy Bypass -File .\tools\test.ps1      # automated tests
```

## Folder layout

- `src/` is exactly what gets copied to the board: `main.py`, `app.py`, `engine.py`, `server.py`, `pca9685.py`,
  `store.py`, `util.py`, `www/index.html`, and `www/addons/<id>/` for add-ons
- `dev/` holds the simulator, tests, screenshot generator and the on-board check

## Add-ons

An add-on is a folder `src/www/addons/<id>/` with `addon.json` and `page.html`. The app lists it, serves it at
`/a/<id>`, and installs the profile it ships with once. **Delete** (Profiles tab) removes the page and its profile from
the board; `deploy.ps1` puts them back. The first one is **Project Clamp v18** (`/a/clamp`, channels 0-2: swivel, lift,
claws): see [docs/CLAMP.md](../docs/CLAMP.md). Format details: [docs/DEVELOPER.md](../docs/DEVELOPER.md#add-ons).
