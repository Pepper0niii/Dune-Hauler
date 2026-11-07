# Project-Clamp

## ESP32 programs (branch `ESP-Web-Apps`, MicroPython)

This branch holds the ESP32 firmware and web apps for Project Clamp.

### Board
- ESP32-WROOM-32 (classic ESP32), 4 MB flash, CH340 USB-serial (VID 1A86 / PID 7523)
- Shipped with Espressif AT firmware; replaced by MicroPython (see docs/ESP-NOTES.md)

### Layout
- `src/`      files copied onto the board (main.py, ...)
- `tools/`    Windows PowerShell helpers (setup, flash, deploy, repl)
- `docs/`     notes about the board

### Quick start (Windows, PowerShell)
```
.\tools\setup.ps1              # create .venv and install esptool + mpremote
.\tools\flash.ps1 -Port COM5   # flash MicroPython (hold BOOT while it says Connecting...)
.\tools\deploy.ps1 -Port COM5  # copy src/ to the board and reset
.\tools\repl.ps1 -Port COM5    # open the MicroPython REPL
```
