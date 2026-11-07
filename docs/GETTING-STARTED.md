# Getting started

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

The code is on the **`ESP-Web-Apps`** branch of `github.com/Pepper0niii/Dune-Hauler`. The repository is private, so you
need to be added as a collaborator by its owner first.

**Easiest (ZIP):** open the repository on GitHub, switch the branch drop-down to `ESP-Web-Apps`, click **Code**, then
**Download ZIP**. Unzip it somewhere simple such as `C:\Users\you\Documents\`. Or ask we for a ready-made ZIP.

**With git:**

```powershell
git clone --branch ESP-Web-Apps --single-branch https://github.com/Pepper0niii/Dune-Hauler.git Project-Clamp-ESP
cd Project-Clamp-ESP
```

Open **PowerShell** in the folder that contains `README.md` and the `tools` folder. (In File Explorer: open the folder,
click the address bar, type `powershell`, press Enter.)

## 3. Wire it

Follow [WIRING.md](WIRING.md). In short: ESP32 `3V3` and `GND` to the PCA9685 `VCC` and `GND`, `GPIO21` to `SDA`,
`GPIO22` to `SCL`. Servo power goes to the green `V+` terminal, never through the ESP32.

## 4. Install on Windows

First time only, allow scripts for this one command by using `-ExecutionPolicy Bypass` (nothing system-wide is changed):

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\install.ps1
```

What it does, in order:

1. `setup.ps1` creates a private Python environment in `.venv` and installs `esptool` (the flasher) and `mpremote` (copies files)
2. `flash.ps1` finds your board's COM port, downloads MicroPython (about 1.7 MB) and writes it to the board. **This erases the board.**
3. It stops and asks you to tap the **EN** button on the board, then press Enter
4. `deploy.ps1` copies the app onto the board and restarts it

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
5. Everything starts **OFF**. Open the **Driver** tab and check that the status shows the PCA9685 on address `0x40`
   (use **I2C scan** if it does not).
6. Back on **Channels**, tap the ON toggle of channel 0, switch **OUTPUT** on in the header, and move the slider.

Do the first move with a servo that is not attached to anything. Then read the [User guide](USER-GUIDE.md).

Change the Wi-Fi password in **Driver > Wi-Fi** before you share the device.

## 6. Updating later

If the code on GitHub changes, download the new ZIP (or `git pull`) and run `deploy.ps1` again. Your channels,
profiles, scenes and settings live in the board's `/data` folder and are kept. Re-flashing MicroPython (`flash.ps1`)
erases them.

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
for f in $(find . -type f ! -name main.py ! -name '*.pyc' ! -path '*__pycache__*'); do
  mpremote connect $PORT fs cp "$f" ":${f#./}"
done
mpremote connect $PORT fs cp main.py :main.py
mpremote connect $PORT reset
```

On Linux, if the port is "permission denied", run `sudo usermod -aG dialout $USER`, then log out and in.
