# PS4 controller

Drive the joints with a **PS4 DualShock 4** over Bluetooth, next to (or instead of) the phone app. Every limit, Reverse
and calibration still applies: the controller moves the joints exactly like the buttons in the app. Version 3.7.0.

<p align="center">
  <img src="img/controller.png" width="32%" alt="Controller page: status and pairing">
  <img src="img/controller-settings.png" width="32%" alt="Controller page: speeds and settings">
</p>

Needs the project firmware with Bluetooth (`ESP32_SERVO_TESTER_PAD-...bin`, the default of `tools\flash.ps1`). The
settings are on the controller page: the gamepad icon in the app's header, or `http://192.168.4.1/pad`.

## Day to day: no phone needed

1. Power the board (the boot profile loads; joints come up **off**).
2. Press **PS** on the controller. It connects and the joints switch **on** by themselves (first connection after
   power-up only; setting *Joints ON when the controller connects after power-up*).
3. Drive. The light bar shows the speed.

After an **E-STOP** or a **lost controller**, the joints stay off until you hold **SHARE** for 1 second.

## Pairing a new controller (once)

1. On the controller page tap **Pair a new controller**. A window opens for 60 s (setting 15-300 s).
2. On the controller hold **SHARE + PS** until the light bar flashes fast.
3. The window closes by itself when the controller connects. From then on, **PS** alone reconnects it.

While the window is open the Wi-Fi is slow (Bluetooth searches on the same radio), which is why the search no longer
runs all the time (3.1). *Forget paired controllers* removes every pairing.

## Buttons

| Control | Does |
|---|---|
| **Left stick** &uarr; &darr; | Lift (joint set on the page, default CH2) |
| **L2 / R2** | Grip open / close (default CH3); both together = no move |
| **Right stick** &uarr; &darr; | any channel you choose (default none) |
| **D-pad &uarr; / &darr;** | **faster / slower** (one level per press) |
| **D-pad &larr; / &rarr;** | grip one step (D-pad step, default 5 &micro;s); holding repeats |
| **R1 / L1** | faster / slower (same as D-pad &uarr; / &darr;) |
| **&#x2715; Cross** | glide to HOME (speed: *HOME speed*); moving a stick takes that joint back |
| **OPTIONS** | speed mode &harr; position mode |
| **SHARE** held 1 s | joints ON (and OUTPUT) / joints OFF |
| **PS** | **E-STOP** - every output off; works always, also during calibration |

**Speed mode** (default): push further = faster, let go = the joint stays. **Position mode**: the stick is the place
between home and the end, let go = back to home.

## The five speeds

| Level | Light bar | Full sweep (default) |
|---|---|---|
| 0 very slow | blue | 8 s |
| 1 slow | cyan | 4 s |
| 2 normal | green | 2 s |
| 3 fast | yellow | 1 s |
| 4 very fast | **red** | 0.5 s |

"Full sweep" = from min to max with the stick pushed all the way. Change the five times on the controller page
(0.1-60 s each). At the slowest / fastest level another press gives a longer buzz instead of a step.

## Light bar

```mermaid
flowchart LR
    E["blinking RED<br/>something is wrong"] --- S["white<br/>E-STOP"] --- C["purple<br/>calibrating"] --- O["dim white<br/>joints off"] --- L["blue to red<br/>speed level"]
```

Left wins over right. **Blinking red** = the servo driver board (PCA9685) is not found or the board is in safe mode:
open the app (Driver tab and event log) or see [Troubleshooting](TROUBLESHOOTING.md). Solid red is only the fastest
speed.

## Rumble

| When | Feel |
|---|---|
| Controller connects | short buzz |
| Pushing a joint into its min or max | **keeps rumbling** as long as you push (also if it was already there); stops within 0.25 s of letting go |
| Speed level changed | short tick; at the end of the scale a longer buzz |
| OPTIONS (mode) | short buzz |
| SHARE: joints on / off | long / medium buzz |
| PS (E-STOP) | strong buzz |

## Settings on the controller page

| Setting | Default | |
|---|---|---|
| Controller on | on | off = ignored, as if disconnected |
| Sticks move the joint by | Speed | or Position |
| Speed level | normal | also with D-pad &uarr;&darr; / R1 / L1 |
| Full sweep time per level | 8 / 4 / 2 / 1 / 0.5 s | 0.1-60 s each, stored in 20 bytes |
| Dead zone | 10 % | stick movement ignored around the centre |
| D-pad step | 5 &micro;s | grip step per press |
| &#x2715; HOME speed | 3 s | seconds for a full min-max travel |
| Joints ON when the controller connects after power-up | on | off = SHARE 1 s every time |
| Which joint (left stick, L2/R2, right stick) + invert | CH2, CH3, none | |

Reversed joints move at the same real speed on both sides of home (Driver tab > Movement, on by default).

## Safety

- Controller **lost** (out of range, flat battery, or no new report for 1 s) = **every output off**, like an E-STOP.
- After that, or after PS, nothing moves until SHARE is held 1 s (or a phone switches the joints on).
- While a joint is being calibrated the controller can only E-STOP.
- Buttons already held at the moment of connecting do nothing.
- With Bluetooth on the board takes at most 2 phones (memory).

## How it works (for developers)

`firmware/usermod/ds4/ds4.c` runs Bluepad32 in its own task and keeps only the **latest** report. `pad.py` reads it
50 times a second (`pad_step`), turns sticks and buttons into `engine.move_by()` / `set_value()` calls (the same path
as a phone), and sends rumble and colour back. Diagrams: [Architecture](ARCHITECTURE.md#4-the-ps4-controller-path).
Tests with a simulated controller: `dev/test_pad.py` (`dev/ds4.py` is the fake module).
