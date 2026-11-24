# Tools

Windows PowerShell scripts for the 16 Channel Servo Tester, plus one Python script for the docs. Run them from the
repository root: `powershell -ExecutionPolicy Bypass -File .\tools\<name>.ps1`. Every script that talks to the board
finds the port by itself; add `-Port COM5` to choose it.

```mermaid
flowchart LR
    setup["setup.ps1<br/>tools (-Dev: + test tools)"] --> start["start.ps1<br/>the one command"]
    start --> flash["flash.ps1<br/>firmware (new board)"]
    start --> deploy["deploy.ps1<br/>app + pages"]
    deploy --> check["board_check.py<br/>RESULT : OK"]
    setup --> sim["sim.ps1<br/>PC simulator"]
    setup --> test["test.ps1<br/>13 test suites"]
```

| Script | What it does | Changes the board? |
|---|---|---|
| `start.ps1` | **The one command:** installs the tools, finds the board, flashes MicroPython only if missing, deploys, runs the on-board check, prints Wi-Fi name / password / address. `-Flash` forces a fresh firmware, `-ManualBoot` for boards without auto-reset | app (firmware only if missing or `-Flash`) |
| `flash.ps1` | Writes the firmware. Default: the PS4 firmware `ESP32_SERVO_TESTER_PAD-...`; `-NoPad` the v2 one, `-Stock` stock MicroPython. **Erases the board** unless `-SkipErase` (keeps `/data`). `-ManualBoot`: hold BOOT, tap EN | firmware |
| `deploy.ps1` | Compiles the Python to `.mpy`, writes it into the ROMFS flash partition, gzips and copies the pages and add-ons, restarts the board. Keeps settings, profiles, calibration | app |
| `install.ps1` | Tools, then flash, then deploy, in one go (older one-shot; `start.ps1` is preferred) | firmware + app |
| `setup.ps1` | Creates `.venv` with esptool and mpremote; `-Dev` adds the simulator / test / screenshot tools | no |
| `sim.ps1` | Runs the app on the PC with a simulated PCA9685: http://localhost:8080 | no |
| `test.ps1` | Runs the 13 automated test suites (needs `setup.ps1 -Dev`) | no |
| `repl.ps1` | Opens the board's console (boot log, errors). Leave with Ctrl-X | no (interrupts the app) |
| `ports.ps1` | Lists COM ports, to find the ESP32 | no |
| `_common.ps1` | Shared helpers for the scripts above (not run directly) | - |
| `stats.py` | Counts code, checks and page sizes, draws `docs/img/stats-*.svg` and writes `docs/STATS.md`: `python tools/stats.py` | no |

After any change to the Python in `16-channel-servo-tester/src/`: `test.ps1`, then `deploy.ps1`, then on the board

```powershell
.venv\Scripts\mpremote connect COM5 run 16-channel-servo-tester\dev\board_check.py
```

which must end with `RESULT  : OK`.
