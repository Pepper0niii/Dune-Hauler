# Getting started

## Quick start (one screen)

1. Plug the ESP32 into the PC with a **data** USB cable.
2. Open PowerShell in this folder and run **one command**:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\tools\start.ps1
   ```

   It installs the tools, finds the board, copies the app, checks it, and prints the next step. If two USB devices
   are plugged in, add `-Port COM5` (the board's port). For a **brand-new board** (no MicroPython on it yet) add
   `-Flash`: that installs MicroPython first and **erases the board**, so it never happens unless you ask.
3. On your phone:

   | | |
   |---|---|
   | **Wi-Fi name** | `16 Channel Servo Tester` |
   | **Password** | `servotester` the first time (afterwards: the one you choose) |
   | **Address** | **http://192.168.4.1/** |

4. The first page asks you to **choose your own Wi-Fi password** (10+ characters, not `servotester`). Save it, rejoin
   the Wi-Fi with the new password, open the address again. Nothing can be switched on before this step.
5. Everything starts **OFF**. The red **E-STOP** is on every page.
6. Optional: pair a **PS4 controller** on the controller page (gamepad icon in the header). From then on, power the
   board and press **PS** - the joints switch on and you can drive without a phone ([CONTROLLER.md](CONTROLLER.md)).

Forgot the password? Switch the board on and **hold BOOT for 5 seconds** within the first 10 seconds: the password goes
back to `servotester` and the setup page comes back.

The rest of this page explains each step in detail.

---

From a bare ESP32 to a working servo tester, step by step. Written for someone who has never flashed a microcontroller.
Allow about 20 minutes the first time. The Windows route is tested on real hardware; macOS and Linux commands are given
at the end and are **untested**.

Contents: [What you need](#1-what-you-need) - [Get the files](#2-get-the-files) - [Wire it](#3-wire-it) -
[Install (Windows)](#4-install-on-windows) - [First connection](#5-first-connection) -
[Updating](#6-updating-later) - [macOS / Linux](#7-macos--linux-untested)

## 1. What you need

- A classic **ESP32-WROOM-32** dev board with a USB port (the tested one has a CH340 USB chip)
- A **PCA9685** 16-channel PWM board and 4 jumper wires (see [WIRING.md](WIRING.md))
- A separate **5-6 V power supply** for the servos
- A USB cable that carries **data**. If the PC never shows a new COM port when you plug the board in, change the cable
- A Windows PC with [Python 3.9 or newer](https://www.python.org/downloads/) (tick **Add python.exe to PATH** in the installer)
- The USB driver for your board's chip, only if Windows does not show a COM port:
  [CH340 / CH341](https://www.wch-ic.com/downloads/CH341SER_EXE.html), or the Silicon Labs CP210x driver for boards marked CP2102

You do not need the hardware wired to flash the board. Flash first, wire after, if you prefer.

## 2. Get the files

The code is on the **`esp32-control`** branch of [github.com/Pepper0niii/Dune-Hauler](https://github.com/Pepper0niii/Dune-Hauler) (public).

**Easiest (ZIP):** download [github.com/Pepper0niii/Dune-Hauler/archive/refs/heads/esp32-control.zip](https://github.com/Pepper0niii/Dune-Hauler/archive/refs/heads/esp32-control.zip)
(or open the repository, switch the branch drop-down to `esp32-control`, click **Code**, then **Download ZIP**). Unzip it
somewhere simple such as `C:\Users\you\Documents\`.

**With git:**

```powershell
git clone --branch esp32-control --single-branch https://github.com/Pepper0niii/Dune-Hauler.git Dune-Hauler-ESP32
cd Dune-Hauler-ESP32
```

Open **PowerShell** in the folder that contains `README.md` and the `tools` folder. (In File Explorer: open the folder,
click the address bar, type `powershell`, press Enter.)

## 3. Wire it

Follow [WIRING.md](WIRING.md). In short: ESP32 `3V3` and `GND` to the PCA9685 `VCC` and `GND`, `GPIO21` to `SDA`,
`GPIO22` to `SCL`. Servo power goes to the green `V+` terminal, never through the ESP32.

## 4. Install on Windows

Allow scripts for this one command by using `-ExecutionPolicy Bypass` (nothing system-wide is changed):

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\start.ps1
```

What it does, in order (it stops with a plain-English message if something is wrong: wrong cable, board not found,
driver missing, port busy):

1. `setup.ps1` creates a private Python environment in `.venv` and installs `esptool` (the flasher) and `mpremote` (copies files) - first run only
2. finds your board's COM port and checks no other program is using it
3. asks the board whether MicroPython is on it (up to 4 tries, a running app does not always answer the first time).
   If it is not there, it stops and tells you to run again with `-Flash`; only then does `flash.ps1` download
   MicroPython (about 1.7 MB) and write it. **Flashing erases the board**, so a board that just did not answer is never wiped.
4. `deploy.ps1` precompiles the program to `.mpy` files (much less memory on the board), copies the app onto the
   board and restarts it (your saved settings and profiles are kept)
5. runs `dev/board_check.py` on the board and prints the Wi-Fi name, password, address and the next step

`install.ps1` still works (it always flashes, then deploys) if you want to start a board from scratch.

### If it sits on `Connecting......`

Many cheap ESP32 boards cannot put themselves into flashing mode. Do it by hand: **hold the BOOT button** (sometimes
labelled IO0) while the dots appear, and keep holding until you see `Writing at ...`, then let go. If that does not
catch it, use the fully manual version:

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\install.ps1 -ManualBoot
```

It counts down 5 seconds. In that time: hold **BOOT**, tap **EN** once, and keep holding BOOT until the writing starts.

### Choosing the port or speed yourself

`install.ps1`, `flash.ps1` and `deploy.ps1` auto-detect the board. If you have several USB serial devices plugged in
they stop and tell you; list them and pick one:

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\ports.ps1
powershell -ExecutionPolicy Bypass -File .\tools\install.ps1 -Port COM5
```

The default speed is a slow, reliable 115200 baud. If flashing works and you want it faster add `-Baud 460800`.

### Running the steps separately

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\setup.ps1      # tools only
powershell -ExecutionPolicy Bypass -File .\tools\flash.ps1      # erase + write MicroPython
powershell -ExecutionPolicy Bypass -File .\tools\deploy.ps1     # copy the app (run this again after any change)
powershell -ExecutionPolicy Bypass -File .\tools\repl.ps1       # open the board's Python prompt (Ctrl+] to leave)
```

You only ever flash MicroPython once per board. After that, `deploy.ps1` is all you need.

## 5. First connection

1. Power the board (USB is enough for the Wi-Fi and the web app; servos need their own supply).
2. On your phone, open Wi-Fi settings and join **`16 Channel Servo Tester`**, password **`servotester`**.
3. The phone may say "no internet". Stay connected. Some phones pop up the page by themselves.
4. Open a browser and go to **http://192.168.4.1/**
5. **First setup:** the page asks for a new Wi-Fi password (10 to 63 plain characters, typed twice, not
   `servotester`). Until you save one, only E-STOP works. After saving, the board restarts its Wi-Fi: join
   `16 Channel Servo Tester` again with the new password and open http://192.168.4.1/ again.
6. Everything starts **OFF**. Open the **Driver** tab and check that the status shows the PCA9685 on address `0x40`
   (use **I2C scan** if it does not).
7. Back on **Channels**, tap the ON toggle of channel 0, switch **OUTPUT** on in the header, and move the slider.
8. For a real joint (an arm, a gripper), run the **guided calibration** before driving it fast: it finds the real ends
   with buttons and lets you set the home ([User guide](USER-GUIDE.md#calibrate-a-joint)).

Do the first move with a servo that is not attached to anything. Then read the [User guide](USER-GUIDE.md).

You can change the Wi-Fi password later in **Driver > Wi-Fi** (same rules: 10+ characters, not the default). The
hotspot is always WPA2 protected, takes at most 3 phones at a time (2 while the controller's Bluetooth runs), and
never joins your home network. A phone that saved an old password keeps failing to join: *forget* the network on the
phone and join again.

## 6. Updating later

If the code on GitHub changes, download the new ZIP (or `git pull`) and run `deploy.ps1` again. Your channels,
profiles, scenes and settings live in the board's `/data` folder and are kept. Only some versions also need new
firmware (3.0 and 3.1 did): [VERSIONS.md](VERSIONS.md) says which; then run `flash.ps1 -SkipErase -ManualBoot` first,
which keeps `/data`. `flash.ps1` **without** `-SkipErase` erases everything (download a backup first, Driver tab; the backup does not
contain the controller's button map or the recordings of 4.0).

## 7. macOS / Linux (untested)

> These commands mirror what the Windows scripts do but have **not been run** on a Mac or Linux machine. If something
> differs, [TROUBLESHOOTING.md](TROUBLESHOOTING.md) and the esptool / mpremote documentation are the fallback.

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt

# find the port: macOS /dev/cu.usbserial-* or /dev/cu.wchusbserial*, Linux /dev/ttyUSB0 (add yourself to the dialout group)
PORT=/dev/ttyUSB0

# flash MicroPython (hold BOOT while it connects, or add: --before no-reset)
curl -L -o ESP32_GENERIC-20260824-v1.29.0.bin https://micropython.org/resources/firmware/ESP32_GENERIC-20260824-v1.29.0.bin
esptool --port $PORT erase-flash
esptool --port $PORT --baud 115200 write-flash 0x1000 ESP32_GENERIC-20260824-v1.29.0.bin

# tap EN, then copy the app (directories first, main.py last)
cd 16-channel-servo-tester/src
mpremote connect $PORT fs mkdir :www; mpremote connect $PORT fs mkdir :data
mpremote connect $PORT fs mkdir :www/addons; mpremote connect $PORT fs mkdir :www/addons/clamp
# the Python modules go as precompiled .mpy (pip install mpy-cross==1.29.0.post2), the rest as they are
for f in *.py; do [ "$f" = main.py ] && continue
  python -m mpy_cross -march=xtensawin -o "/tmp/${f%.py}.mpy" "$f" && mpremote connect $PORT fs cp "/tmp/${f%.py}.mpy" ":${f%.py}.mpy"
done
for f in $(find www -type f); do mpremote connect $PORT fs cp "$f" ":$f"; done
mpremote connect $PORT fs cp main.py :main.py
mpremote connect $PORT reset
```

On Linux, if the port is "permission denied", run `sudo usermod -aG dialout $USER`, then log out and in.
