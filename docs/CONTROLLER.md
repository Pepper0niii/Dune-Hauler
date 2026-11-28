# PS4 controller

Drive the joints with a **PS4 DualShock 4** over Bluetooth, next to (or instead of) the phone app. Every limit, Reverse
and calibration still applies: the controller moves the joints exactly like the buttons in the app. Version 4.0.0.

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

These are the **default** buttons. Since 4.0 every button can be given another function (next section).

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
| **Circle / Square / Triangle / L3** (hold) | right / left / front / back **coupler** (4.0; held to press since 4.1) |
| **R3** (stick click) | **Record** (4.0) |

L3 and R3 are clicks of the sticks: if you click one by accident while driving, move the function to another button.

**Speed mode** (default): push further = faster, let go = the joint stays. **Position mode**: the stick is the place
between home and the end, let go = back to home.

## Choosing the buttons (4.0)

<p align="center">
  <img src="img/controller-buttons.png" width="32%" alt="Controller page: choose each button's function">
  <img src="img/controller-couplers.png" width="32%" alt="Controller page: coupler channels">
  <img src="img/controller-recordings.png" width="32%" alt="Controller page: recordings">
</p>

On the controller page, card **Buttons**: every button has a list of the functions. Pick one and it works at once, no
restart, no reflash; it is saved with the other controller settings and survives a power cycle.

- **Functions:** E-STOP, joints on / off (SHARE hold), HOME, speed / position, slower, faster, grip step -, grip step +,
  the four couplers, Record, and **Play** for each saved recording (they appear in the list as you record).
- **One function per button.** If you pick a button that already has a function, that function is **freed** (it ends up
  on no button) and the page says so ("Circle: Right coupler freed from ... (now on no button)"). A function may sit on
  several buttons (slower is on L1 and D-pad down by default).
- **E-STOP can never be left without a button.** Taking it off its last button is refused. To move it, give it a second
  button first, then change the old one.
- **Reset the buttons to the defaults** puts today's map back (recordings come off their buttons; the recordings
  themselves stay).
- Functions that are new in 4.0 start on buttons nothing else uses (Circle, Square, Triangle, L3, R3). A new recording
  starts on no button: put it on one.

## Couplers (4.0)

Four servo couplers: **right, left, front, back**. Default channels: the first four unused after the clamp's own
joints (lift CH2, grip CH3), in that order: **right CH4, left CH5, front CH6, back CH7** (PCA9685 board pins 3, 4, 5, 6:
the app counts from 1, the board from 0). Change the channel of each on the controller page, card **Couplers** (no
reflash; one channel cannot be used by two couplers).

**Hold to press (4.1):** while the button is held the coupler is at its channel's **max** end (pressed); let go and it
goes to the **min** end (released). Right + left, or front + back, held together = **both released**. For
**optocouplers** set the channel to the *Relay / on-off switch* preset (mode *Digital*): held = output fully on,
released = fully off. For servos that push a button, calibrate min = resting, max = pressing. E-STOP, a lost controller
and SHARE 1 s release every coupler; a button already down at that moment does nothing until pressed again. A coupler moves only its own channel
(never the other joints or its sync-group mates), switches on with the joints (SHARE 1 s) and off with E-STOP. If its
channel is off, the button gives a short buzz and does nothing.

## Recording and playing (4.0)

1. Joints on, then press the **Record** button (default R3): rumble, the phone shows **REC Rec 1**, the arm's pose is
   the first point.
2. Move the arm. Every change of the **arm joints** (the joints chosen on the page for the left stick, L2 / R2 and the
   right stick: lift and grip for the clamp) is kept with its timing (pauses too).
3. Press **Record** again: rumble, saved as **Rec 1**, then **Rec 2** ... (name it on the page).

Press a **Play** button (put one on a button first): the arm **eases** to the first point (HOME speed, no jump), then
replays the path with the original timing. The phone shows **PLAY** and the name. Any Play button, **E-STOP**, a lost
controller, a joint switched off or calibration **stops** it; the arm stays where it is. Playback goes through the
normal limit clipping, so a limit changed since the recording clips the replay. **Couplers are not recorded.**

Each recording is its own small file in `/data` (`rec<N>.json`, about 250 bytes for 14 poses of lift + grip over 8 s;
about 18 bytes per point, packed as differences), so the number of recordings is limited only by the flash. Only the
recording being played or made is in memory. The page lists them with **Play, Rename, Delete** and the flash left.

Recordings and the button map are **not** in the app's backup download, and a *Factory reset* or a full erase
(`flash.ps1` without `-SkipErase`) deletes them. A normal `deploy.ps1` keeps them.

Limits: one recording ends by itself after **400 points or 5 minutes** (long strong buzz; the part so far is saved).
When the flash is nearly full a new recording is **refused** at the start (long weak buzz and a message), or when it is
too big to save at the end; the old recordings are never touched. Nothing moved = not saved. E-STOP, a lost controller
or a joint switched off while recording drops the take.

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
| Record starts / is saved (and when a playback starts / ends) | short / medium buzz |
| A recording hit its length limit | long strong buzz |
| Record or Play refused (joints off, no flash space, nothing to play) | long weak buzz, or a short one |
| A coupler button that cannot move (channel off or none) | short buzz |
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
Tests with a simulated controller: `dev/test_pad.py` (`dev/ds4.py` is the fake module). 4.0 added `padmap.py` (the
button -> function map and the couplers) and `rec.py` (record / play); tests `dev/test_assign.py`,
`dev/test_coupler.py`, `dev/test_rec.py`.
