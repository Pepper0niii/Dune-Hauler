# Troubleshooting

Find your symptom. Items are ordered from most to least likely.

- [Installing and flashing](#installing-and-flashing)
- [Copying the app (deploy)](#copying-the-app-deploy)
- [Wi-Fi and the web page](#wi-fi-and-the-web-page)
- [PCA9685 and servos](#pca9685-and-servos)
- [PS4 controller](#ps4-controller)
- [Starting over](#starting-over)

## Installing and flashing

**"running scripts is disabled on this system"** (red PowerShell text)
Run the scripts the way the docs show, with `powershell -ExecutionPolicy Bypass -File .\tools\<name>.ps1`. That
allows one script for one run and changes nothing permanently. A similar error that mentions a *profile* file at the top
of the output is harmless.

**"Python ... is not installed"** or `python` is not recognised
Install Python 3.9+ from python.org and tick **Add python.exe to PATH**. Open a *new* PowerShell window afterwards.

**`start.ps1` (or another script) says BOARD NOT FOUND**
No ESP32 USB port is visible. Use a **data** USB cable (charge-only cables are common), plug straight into the PC,
and install the USB driver if Windows shows no COM port at all (see below).

**It says DRIVER NOT FOUND**
Windows sees a USB device but has no driver for it (yellow "!" in Device Manager). Install the driver for the chip next
to the board's USB socket: Silicon Labs **CP210x** (silabs.com, "USB to UART bridge VCP drivers") or WCH **CH340 /
CH9102** (wch-ic.com, CH341SER). Unplug and replug the board, run the command again.

**It says PORT BUSY**
Another program has the COM port open: close Thonny, the Arduino IDE, PuTTY, any serial monitor or an open
`repl.ps1` window, then run the command again.

**It says BOARD NOT RESPONDING or "The board does not answer after flashing"**
Press **EN** (reset) on the board once, wait 3 seconds, run the command again. Check the cable is firmly in.

**`start.ps1` says the board "did not answer as MicroPython"**
The app on the board was busy. Press **EN** once and run it again. Only if this is a **brand-new** board (never set
up) run `tools\start.ps1 -Flash`: that installs MicroPython and erases the board, so it is never done automatically.

**`deploy.ps1` says COMPILE FAILED**
A Python file has a syntax error (shown above the message). Nothing was copied, the board keeps the old version.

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
Only with `flash.ps1 -Stock`. The normal project firmware (`firmware\ESP32_SERVO_TESTER-v1.29.0-romfs.bin`) is in the
repository and needs no download. For `-Stock`: download `ESP32_GENERIC-20260824-v1.29.0.bin` from
micropython.org/download/ESP32_GENERIC/ into the `firmware` folder.

**Flashing stops part-way: "No more data to read from the serial port"**
The board reset itself during the write - nearly always power or the USB link. Unplug the servos' power (or the
PCA9685) while flashing, use a short data cable straight into the laptop (no hub or dock), and do not touch the board
until it says "Hash of data verified". Then put the board in download mode again (hold BOOT, tap EN, release BOOT) and
flash again with `tools\flash.ps1 -SkipErase -ManualBoot`. Your settings are not affected: they live in a separate area.
A half-written firmware only makes the board restart in a loop ("No bootable app partitions") until it is flashed.

**Serial log says "romfs not used ... loading the app from the file system"**
The board has stock MicroPython, or the code was never written to its ROMFS area. It works, but with much less free
memory. Flash the project firmware once (`tools\flash.ps1 -SkipErase -ManualBoot`), then `tools\deploy.ps1`.

## Copying the app (deploy)

**"could not enter raw REPL" / "failed to access COM5"**
- Tap **EN** (reset), wait 3 seconds, run `deploy.ps1` again. Right after a reset the board is busy.
- Make sure no other program has the port open.
- Check MicroPython is on the board: run `tools\repl.ps1`; you should see a `>>>` prompt (press Ctrl+C if it is
  busy; Ctrl+] exits).

**"COPY FAILED" / "N file(s) failed to copy"**
Same causes as above. Run `deploy.ps1` again; it is safe to repeat.

**The board keeps restarting after deploy**
Open `tools\repl.ps1` and press Ctrl+C then Ctrl+D to see the error message the program prints.

## Wi-Fi and the web page

**I cannot see the `16 Channel Servo Tester` network**
- Wait about 10 seconds after power-up.
- Some phones only show 2.4 GHz networks when the 5 GHz toggle or "Wi-Fi 6" setting is off; the ESP32 is 2.4 GHz only.
- You may have changed the name or made it *hidden* in the Driver tab. Re-flashing (see "Starting over") restores defaults.

**Wi-Fi keeps dropping and coming back, or will not connect (fixed in 3.1)**
- Make sure the board has 3.1 or newer (Driver > System shows the version) **and** the 3.1 firmware
  (`tools\flash.ps1 -SkipErase -ManualBoot`, then `tools\deploy.ps1`). Version 3.0 had two causes: the controller
  search ran all the time and took the radio, and the hotspot re-keyed its WPA2 security every ~60 s with an 8 s
  outage each time. Both are fixed; measured: 0 drops in a 2-phone test.
- **"Does not connect" after a password change:** the phone remembers the old password. *Forget* the network
  "16 Channel Servo Tester" on the phone and join again with the current password.
- While **Pair a new controller** is counting down, Wi-Fi is slow on purpose (Bluetooth is searching). It stops by
  itself after 60 s or when a controller connects.

**It asks for a password and `servotester` does not work**
You (or someone) already did the first setup and chose a new password. Forgot it? Switch the board off and on, then
**hold the BOOT button for 5 seconds** within the first 10 seconds after power-up. The password goes back to
`servotester` and the first-setup page comes back. (Your channels, limits and profiles are kept.)

**Every page shows "First setup" / I cannot switch anything on**
The board is locked until a new Wi-Fi password is chosen (10 to 63 plain characters, typed twice, not
`servotester`). Only E-STOP and "OUTPUT off" work until then. This also happens after *Factory reset* and after the
BOOT-button password reset. Backup export / import are refused while locked.

**"Too many phones connected (max 3)" / the page will not connect on a 4th device**
The board serves at most 3 phones at once - **2 when Bluetooth (the controller) is running**, to keep memory for
Wi-Fi. Close the page on another phone. A phone that went to sleep is dropped
after about 20 seconds without a sign of life when someone else needs its place.

**"Too many commands - slow down"**
A phone sent more than about 30 commands per second (for example a stuck script). The extra commands are dropped;
normal use never hits this. E-STOP is never limited.

**The password is refused in the Driver tab**
Same rules as the first setup: at least 10 characters, plain letters / digits / symbols, not `servotester`. There is
no "open network" option any more: the hotspot is always WPA2.

**Connected, but the page does not open**
- Go to exactly `http://192.168.4.1/` (type `http://`; some browsers search instead).
- Turn mobile data off. Phones sometimes send traffic over mobile data because the hotspot has no internet.
  When the phone asks "Stay connected?", say yes.
- Turn off a VPN or "private DNS" while using the tester.

**The page opens but values do not change / "disconnected" banner**
The live connection (WebSocket) dropped. Reload the page. Keep the phone close; if the board resets while servos move,
see the power section below.

**Read the blue D2 LED first.** Slow blink: no device has joined the hotspot yet (join "16 Channel Servo Tester").
Double blink: your device joined Wi-Fi but the page is not open (open http://192.168.4.1/, and turn mobile data off
or use "stay connected" if the phone keeps leaving). Solid: the board is fine. Triple fast blink: the page works but
the PCA9685 is not found (check power, SDA/SCL, address on the Driver tab).

**Computer with two Wi-Fi adapters:** Windows may drop the board's hotspot because it has no internet. If the LED shows
a slow blink while your computer says "connected", reconnect the adapter to the board's network and keep
"Connect automatically" on. Opening the page again after a reset also fixes a stalled web server.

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

## PS4 controller

**The light bar blinks red**
Something is wrong on the board: the **PCA9685 driver board is not found** (power, SDA / SCL wires, address) or the
board started in **safe mode** after crashing three times. Open the app: the Driver tab shows the driver status and
the event log says what happened. The light goes back to the speed colour as soon as the driver answers again.

**The controller does not connect**
- A controller paired before: press **PS** once and wait a few seconds.
- A new controller (or after *Forget*): tap **Pair a new controller** on the controller page, then hold
  **SHARE + PS** until the light bar flashes fast, within the window (60 s).
- The page says "no Bluetooth firmware": flash the controller firmware (`tools\flash.ps1 -SkipErase -ManualBoot`).
- *Controller on* must be **On** on the controller page.

**The controller is connected but nothing moves**
- Light bar **dim white**: the joints are off. Hold **SHARE** for 1 second.
- Light bar **white**: E-STOP was pressed (PS, a page, or the BOOT button). Hold SHARE for 1 second.
- Light bar **purple**: a calibration is running; the controller can only E-STOP until it ends.
- Check *Which joint* on the controller page (left stick = CH2 and L2 / R2 = CH3 for Project Clamp).

**It moves too fast or too slow**
Press D-pad **&uarr;** / **&darr;** (or R1 / L1): five levels, shown on the light bar from blue (very slow) to red (very
fast). Change the five times on the controller page.

**The joint slows down near one end**
Turn on Driver tab > **Movement > Reversed joints: same speed all the way** (on by default since 3.3).

**HOME (&#x2715;) is too fast or too slow**
Change *HOME speed* on the controller page (seconds for a full min-max travel, default 3).

**A button does the wrong thing, or nothing (4.0)**
Every button can be given another function: open the controller page, card **Buttons**, and look at the button. A
function you moved is *freed* from its old button (the page said so). *Reset the buttons to the defaults* puts the
original map back (recordings come off their buttons, the recordings stay). L3 / R3 are stick **clicks**: if the
back coupler or Record fires while you drive, move them to another button.

**A car button stays pressed / the coupler does not let go (4.1)**
Couplers are pressed only while the button is held. Right + left or front + back together release both. If an opto
coupler still flickers, its channel is in *Servo* mode: set the *Relay / on-off switch* preset (Digital).

**A coupler does not move (4.0)**
The button gives a short buzz and nothing moves when the coupler's channel is off, not chosen, or the joints are off
(E-STOP switches the couplers off too; hold **SHARE** 1 s). Check the channel in the card **Couplers**; a coupler goes
to the min or max of that channel's calibration, so calibrate it first (an uncalibrated channel uses the wide factory
range). Two couplers cannot share a channel.

**Record or Play is refused (4.0)**
- Short buzz + "switch the joints on first": hold **SHARE** 1 s.
- Long weak buzz + "Not enough flash space": the board keeps 24 KB of flash for its settings; delete a recording you
  do not need on the controller page (the page shows the flash left). The old recordings are never touched.
- "nothing moved - not saved": the arm did not move between the two presses of Record.
- Play needs the controller connected (it is the controller that stops it) and a recording that is not damaged.

**A recording stopped by itself (4.0)**
A recording ends after 400 points or 5 minutes (long strong buzz; what was recorded is saved). Playback ends at the end
of the path, or earlier on any Play button, E-STOP, a lost controller, a joint switched off or a calibration; the
arm stays where it is.

**The replay is not exactly what I did (4.0)**
It goes through the normal limits: a limit changed after recording clips the replay. Moves are kept every 0.1 s, and
only the lift / grip / right-stick joints are recorded (not the couplers).

**Everything switched off by itself**
The controller was lost (out of range, flat battery, no signal for 1 s): that is an E-STOP on purpose. Reconnect and
hold SHARE for 1 second.

## Starting over

- **Soft reset of the app's data:** *Driver > Factory reset* (download a backup in *Profiles* first). It also deletes the
  controller settings (button map, coupler channels) and **every recording**, and the backup file does not contain
  those: there is no way back, so only reset when you accept that.
- **Lost Wi-Fi password:** hold **BOOT** for 5 seconds right after power-up (see above). Nothing else is erased.
- **Full reset (board misbehaving):** run `tools\flash.ps1` (erases everything, installs MicroPython),
  then `tools\start.ps1`.
- **Just reload the program after editing it:** `tools\deploy.ps1`.

Still stuck? Note what the PowerShell window said and what the Driver tab shows, and ask whoever shared the project, or
open the REPL (`tools\repl.ps1`) and copy the error text.

## The board keeps restarting / the LED does a long-short flash

That is **safe mode** (3 crashes in a row at start-up). Open the page, read the red banner and the Event log, then
fix the cause.

If the serial output shows `WiFi Out of Memory`, `no memory for i2c master bus` or `OSError: -202 / -203`, the board
ran out of memory while starting. v2.0.0 avoids this by copying the program as precompiled `.mpy` files: run
`tools\deploy.ps1` again (do not copy `.py` files by hand; an old `app.py` on the board is used instead of `app.mpy`). After 30 seconds of running normally the crash counter resets. A freeze longer than 20 seconds
reboots the board by itself (watchdog); the reason of the last start is shown under Driver > System.
