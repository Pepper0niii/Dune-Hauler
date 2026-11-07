# 16 Channel Servo Tester

ESP32 + PCA9685 (16-channel, 12-bit PWM). The ESP32 creates its own Wi-Fi hotspot named
**16 Channel Servo Tester**; open the web page from your phone and control everything.

- Wi-Fi name: `16 Channel Servo Tester`, default password `servotester` (changeable in the Driver tab)
- Page: http://192.168.4.1/ (a captive portal usually opens it automatically)

## Wiring
| PCA9685 | ESP32 |
|---|---|
| VCC | 3V3 |
| GND | GND (also common with the servo supply) |
| SDA | GPIO21 |
| SCL | GPIO22 |
| OE (optional) | any GPIO, set it in the Driver tab (HIGH = outputs off) |
| V+ | separate 5-6 V servo supply |

Pins, I2C address (default 0x40), frequency and chip options are all configurable in the Driver tab.

## Features
- 16 channels, each with an ON/OFF toggle, name, live gauge, slider, fine step buttons and exact value entry
- Modes per channel: servo pulse (us), PWM duty %, raw 12-bit counts, digital on/off
- Per-channel min / max limits, home position, reverse, trim, travel-time (speed limit), phase delay, angle calibration
- Sync groups (move together by percentage, mirror members), group sweeps with wave stagger
- Auto sweep (triangle / sine / saw / square), ESC calibration helper
- Scenes (saved poses with transition time) and sequences (scene playlists, loop)
- Profiles (full setup), servo presets (built-in + your own), boot profile
- Driver: PWM frequency 24-1526 Hz, oscillator calibration, totem-pole/open-drain, invert, OE behaviour,
  sleep, software reset, I2C scan, failsafe when the phone disconnects
- Everything is stored in the ESP flash (survives power cycles); backup/restore as a JSON file
- Master OUTPUT switch and big E-STOP

## Install (Windows, from the repo root, PowerShell)
```
powershell -ExecutionPolicy Bypass -File .\tools\install.ps1 -Port COM5   # setup + flash MicroPython + deploy
powershell -ExecutionPolicy Bypass -File .\tools\deploy.ps1  -Port COM5   # code/UI only (after edits)
```
The board needs BOOT held while esptool says "Connecting..." when flashing.

## Develop without hardware
```
.venv\Scripts\python dev\sim.py        # http://localhost:8080 with a simulated PCA9685
.venv\Scripts\python dev\selftest.py   # automated end-to-end test
```
