# Troubleshooting

Find your symptom. Items are ordered from most to least likely.

- [Installing and flashing](#installing-and-flashing)
- [Copying the app (deploy)](#copying-the-app-deploy)
- [Wi-Fi and the web page](#wi-fi-and-the-web-page)
- [PCA9685 and servos](#pca9685-and-servos)
- [Starting over](#starting-over)

## Installing and flashing

**"running scripts is disabled on this system"** (red PowerShell text)
Run the scripts the way the docs show, with `powershell -ExecutionPolicy Bypass -File .\tools\<name>.ps1`. That
allows one script for one run and changes nothing permanently. A similar error that mentions a *profile* file at the top
of the output is harmless.

**"Python ... is not installed"** or `python` is not recognised
Install Python 3.9+ from python.org and tick **Add python.exe to PATH**. Open a *new* PowerShell window afterwards.

**No COM port appears when the board is plugged in** (nothing new in `tools\ports.ps1`, Device Manager shows nothing)
1. Try another USB **data** cable. Charge-only cables are very common.
2. Plug straight into the PC, not into a hub.
3. Install the driver for your board's USB chip (CH340 / CH341, or CP210x). The chip is the small square IC next to the
   USB socket.

**`install.ps1`/`flash.ps1` says several ports were found**
Run `tools\ports.ps1`, then pass the right one: `-Port COM5`.

**Stuck on `Connecting......` or "Failed to connect"**
The board is not in flashing mode. Hold **BOOT** (IO0) while the dots run until `Writing at` appears. If it still fails,
use the manual routine: `tools\flash.ps1 -ManualBoot`, then within 5 seconds hold **BOOT**, tap **EN**, keep holding
BOOT until writing starts.

**Flashing starts and then fails / "Write timeout" / garbled output**
Almost always the cable or USB port. Use a short cable straight into the PC and keep the slow default
`-Baud 115200`. Close anything else using the port (Thonny, a serial monitor, Arduino IDE).

**"Permission denied" or "could not open port"**
Another program holds the port. Close serial monitors, other terminals, Thonny, and any previous `repl.ps1` window.

**Download of MicroPython fails**
No internet, or a firewall. Download `ESP32_GENERIC-20260824-v1.29.0.bin` from micropython.org/download/ESP32_GENERIC/
and put it in a `firmware` folder in the repo; `flash.ps1` uses it if it is already there.

## Copying the app (deploy)

**"could not enter raw REPL" / "failed to access COM5"**
- Tap **EN** (reset), wait 3 seconds, run `deploy.ps1` again. Right after a reset the board is busy.
- Make sure no other program has the port open.
- Check MicroPython is on the board: run `tools\repl.ps1`; you should see a `>>>` prompt (press Ctrl+C if it is
  busy; Ctrl+] exits).

**"N file(s) failed to copy"**
Same causes as above. Run `deploy.ps1` again; it is safe to repeat.

**The board keeps restarting after deploy**
Open `tools\repl.ps1` and press Ctrl+C then Ctrl+D to see the error message the program prints.

## Wi-Fi and the web page

**I cannot see the `16 Channel Servo Tester` network**
- Wait about 10 seconds after power-up.
- Some phones only show 2.4 GHz networks when the 5 GHz toggle or "Wi-Fi 6" setting is off; the ESP32 is 2.4 GHz only.
- You may have changed the name or made it *hidden* in the Driver tab. Re-flashing (see "Starting over") restores defaults.

**It asks for a password and `servotester` does not work**
Either you changed it in the Driver tab, or it was shorter than 8 characters (the board then falls back to
`servotester`). If it is lost, [start over](#starting-over).

**Connected, but the page does not open**
- Go to exactly `http://192.168.4.1/` (type `http://`; some browsers search instead).
- Turn mobile data off. Phones sometimes send traffic over mobile data because the hotspot has no internet.
  When the phone asks "Stay connected?", say yes.
- Turn off a VPN or "private DNS" while using the tester.

**The page opens but values do not change / "disconnected" banner**
The live connection (WebSocket) dropped. Reload the page. Keep the phone close; if the board resets while servos move,
see the power section below.

## PCA9685 and servos

**Driver tab says the PCA9685 is not found**
- Check the four wires: `3V3`, `GND`, `GPIO21` to `SDA`, `GPIO22` to `SCL`. A swapped SDA/SCL is the most common mistake.
- Press **I2C scan** in the Driver tab. If it lists another address (for example `0x41`), set that address in
  *Driver > I2C*.
- Make sure the PCA9685 board's own `VCC` logic supply is powered (3V3 from the ESP32 is fine).

**The slider moves but the servo does not**
Check in this order: header **OUTPUT** is on; the **channel's ON toggle** is on; the servo supply is on and wired to
`V+` / `GND` of the PCA9685; the servo plug is the right way round; the channel's min / max are not squeezed to nothing;
the PWM frequency is 50 Hz (Driver tab); the channel *Mode* is servo.

**The servo jitters, buzzes or hums**
- Weak supply: use a stronger 5-6 V source and add a capacitor across `V+` / `GND`.
- A value beyond the servo's real range: narrow *min / max* until the horn stops pushing on its end stop.
- A different frequency than 50 Hz selected for an analogue servo.

**The ESP32 resets or the Wi-Fi drops when servos move**
The servos are pulling the supply down, or are powered through the ESP32. They need their own supply with a shared
ground. See [WIRING.md](WIRING.md).

**A servo moves to an unexpected end when switched on**
Everything starts off, so nothing moves until you enable the channel; at that moment the servo goes to the channel's
current value. Set *Home* and use **travel time** so the move is slow, and set the slider where you want the servo
*before* switching the channel on.

**Angles in degrees look wrong**
They come from each channel's *Angle calibration* (`a0`, `a1`, `sa`). Measure the two pulse widths for two known angles
and enter them; or work in µs.

## Starting over

- **Soft reset of the app's data:** *Driver > Factory reset* (download a backup in *Profiles* first).
- **Full reset (lost password, board misbehaving):** run `tools\flash.ps1` (erases everything, installs MicroPython),
  then `tools\deploy.ps1`.
- **Just reload the program after editing it:** `tools\deploy.ps1`.

Still stuck? Note what the PowerShell window said and what the Driver tab shows, and ask whoever shared the project, or
open the REPL (`tools\repl.ps1`) and copy the error text.
