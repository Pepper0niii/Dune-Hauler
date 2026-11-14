# PS4 controller (v3)

Version 3 of the 16 Channel Servo Tester drives the joints with a **PS4 DualShock 4** over Bluetooth. Phones keep
working at the same time. Every rule from v2 still applies: the joints never leave their saved min..max, Reverse and
calibration are respected, and E-STOP works from the controller, the app and the BOOT button.

<p><img src="img/controller.png" width="300" alt="Controller page, connected"> <img src="img/controller-settings.png" width="300" alt="Controller settings"></p>

## Pairing

1. Open the app, tap the controller icon at the top (or go to `http://192.168.4.1/pad`) and tap **Pair a new
   controller**. A 60-second pairing window opens.
2. On the controller hold **SHARE + PS** until the light bar flashes fast. After a few seconds it turns orange: paired.
   The window closes by itself as soon as it connects.
3. Next time just press **PS** - no pairing window needed.
4. *Forget paired controllers* clears the list (pair again with the button + SHARE + PS).

Why a window (v3.1): searching for new controllers uses the same radio as the Wi-Fi. Measured on the board, with the
search always on only 2 of 47 pings got through. Outside the window the board only listens for controllers it knows,
which costs the Wi-Fi almost nothing.

## Buttons

| Button | What it does |
|---|---|
| **PS** | **E-STOP**: every output off. Works always, also during a calibration. |
| **SHARE** held 1 s | Joints **ON** (and OUTPUT on) - or joints OFF. After an E-STOP or a lost controller this is how you start again. |
| Left stick up / down | Lift (CH2) |
| **L2 / R2** | Grip (CH3): L2 opens, R2 closes. Press deeper = faster (speed mode) or further (position mode). |
| Right stick up / down | not used (choose a joint in the app if you want) |
| D-pad up / down | Lift one step (5 us, set in the app); hold to repeat |
| D-pad left / right | Grip one step |
| **Cross** | HOME: the joints go to neutral |
| **OPTIONS** | Speed <-> Position mode |
| **L1 / R1** | Slower / faster (full range in 4 s / 2 s / 1 s) |

**Speed mode** (green light): stick = speed, let go = the joint stays where it is.
**Position mode** (blue light): stick = position between neutral and the end, let go = the joint glides back to neutral.

Light bar: green = speed, blue = position, orange = joints off, purple = a calibration is running, red = E-STOP.
A short buzz means a joint reached its limit.

## Safety

- **Controller lost = E-STOP.** Bluetooth gone, battery flat, out of range or no report for 1 second: all outputs off.
  When it comes back, nothing moves until you hold SHARE for 1 s.
- Connecting never switches anything on, and a button that is already held while connecting does nothing.
- During a calibration the controller only watches (purple light); PS still stops everything.
- A live controller counts as a phone for the "failsafe" setting, so you can drive with the phone app closed.

## Settings (app page `/pad`)

Controller on/off, pairing, speed / position, speed level, dead zone (%), D-pad step (us), and which joint each stick
and the L2/R2 pair drives (with an *invert* box). Settings are saved on the board (`pad.json`). If a joint moves the
wrong way, use **Reverse direction** in its calibration instead of *invert*: that fixes the app, the Clamp page and the
controller together.

## How it works (for developers)

    PS4 --Bluetooth Classic--> Bluepad32 (C, core 0) --> ds4 module: latest report only
        --> pad.py pad_step() (Python, 50 times a second) --> eng.set_value() --> PCA9685

MicroPython itself only does Bluetooth Low Energy, and a DualShock 4 is Bluetooth Classic, so v3 needs the project
firmware with Bluepad32 built in (`firmware/ESP32_SERVO_TESTER_PAD-v1.29.0-romfs-ps4.bin`, see `firmware/BUILD.md`).
On the v2 firmware the app runs as before and the controller page says the firmware has no controller support.
Tests: `dev/test_pad.py` plays a fake controller (`dev/ds4.py`) against the real app.
