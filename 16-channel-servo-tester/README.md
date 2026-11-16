# 16 Channel Servo Tester (the app) - version 3.7.0

ESP32 + PCA9685 (16-channel, 12-bit PWM) + optional PS4 DualShock 4. The ESP32 creates its own Wi-Fi hotspot named
**16 Channel Servo Tester**; open the page from your phone, or drive with the controller.

- Wi-Fi `16 Channel Servo Tester`, password `servotester` the first time; the page then makes you choose your own
- Page: http://192.168.4.1/ (a captive portal usually opens it for you); controller page: `/pad`
- Wiring: ESP32 `3V3`, `GND`, `GPIO21` (SDA), `GPIO22` (SCL) to the PCA9685; servo power on `V+` from a separate supply

This folder is the app itself. Guides: [docs/README.md](../docs/README.md). Overview: [../README.md](../README.md).

## Folder layout

```
src/                     copied to the board by tools\deploy.ps1 (every .py except main.py as .mpy into ROMFS)
  main.py                2 lines: /rom first in sys.path, start.go()
  start.py               Wi-Fi first, watchdog, crash counter, safe mode, then the App
  app.py                 the App: state, messages, boot profile, add-ons, backup (+ the mixins below)
    chmsg.py             channels, scenes, sequences, presets, change_limits
    calib.py             guided calibration, Set HOME, unlock, Reverse
    profiles.py          profiles: save, load, unload, boot
    pad.py               PS4 controller: sticks, buttons, speeds, rumble, light bar
    sec.py               first-setup password, rate limit, phone limit, input screening
    guard.py             memory guard, failsafe, idle, save debounce, [mem] log
    led.py               status LED
  engine.py              channels, Reverse (flip / move_by), motion, 20 ms loop
  limits.py              the ONE place limits change
  server.py              HTTP + WebSocket server, captive DNS, gzip pages
  hub.py, store.py       event hub; safe flash storage
  pca9685.py, util.py    chip driver; MicroPython / PC shims
  www/                   index.html (app), cal.html, pad.html, setup.html, addons/clamp/ (Project Clamp v19)
dev/                     PC only
  sim.py, ds4.py         simulator (fake PCA9685) and fake controller module
  selftest.py, test_*.py 10 test suites (tools\test.ps1)
  board_check.py         runs ON the board: imports, add-ons, limits on real flash, memory -> RESULT : OK
  board_soak.py          load test on the board
  make_screenshots.py    regenerates docs/img/*.png
```

Line counts and what each file does: [code map](../docs/STATS.md#code-map). How the parts talk:
[Architecture](../docs/ARCHITECTURE.md).

## Quick commands (Windows, from the repository root)

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\start.ps1          # the one command: tools + app + check + next step
powershell -ExecutionPolicy Bypass -File .\tools\deploy.ps1         # copy the app after a change (keeps your data)
powershell -ExecutionPolicy Bypass -File .\tools\sim.ps1            # run on the PC (needs setup.ps1 -Dev)
powershell -ExecutionPolicy Bypass -File .\tools\test.ps1           # 10 test suites
```

All scripts: [tools/README.md](../tools/README.md).

## Add-ons

An add-on is a folder `src/www/addons/<id>/` with `addon.json` and `page.html`. The app lists it, serves it at
`/a/<id>`, and installs the profile it ships with once (never over an existing one). **Delete** (Profiles tab) removes
the page and its profile; `deploy.ps1` puts them back. Built in: **Project Clamp v19** (`/a/clamp`):
[docs/CLAMP.md](../docs/CLAMP.md). Format: [docs/DEVELOPER.md](../docs/DEVELOPER.md#add-ons).
