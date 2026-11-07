# Project Clamp v18 add-on

A separate page inside the servo tester that drives the **Project Clamp** bottle-gripping robot arm, with a live
**emulator** (side and top view) so you can see what the arm is doing, or practise, before any servo moves.
It is an *add-on*: a folder you can delete without touching the rest of the app.

Open it from the banner at the top of the **Channels** tab, from **Profiles > Add-ons**, or directly at
**http://192.168.4.1/a/clamp**.

![Emulator on a phone](img/clamp-phone.png)

## What it assumes about the arm

The geometry and limits are ported from the arm's firmware sketch (`clamp_arm_v17.ino`) on the `Clamp-Arm` branch of this
repository, so the numbers match it.

| Joint | PCA9685 channel | Notes |
|---|---|---|
| **Swivel** | 0 | Design A only. Optional: tick *Swivel servo fitted* in Setup |
| **Lift** (arm up/down) | 1 | Range -31 deg (down) to +29 deg (up). Pick position -28.6, carry +10 |
| **Claws** (grip) | 2 | Opening in mm, limited by the claw design |

The app numbers channels 00-15, so these are the first three cards on the Channels tab. Servo model assumed: RDS3225
class, 270 deg range (switchable to 180 deg in Setup). Claw pads: silicone (default) or the "crab" claws. Bottle presets:
200 ml, 330 ml, can.

If your arm is wired differently, move the servos to channels 0-2 or edit the profile in the main app (channel names,
limits and calibration are all ordinary channel settings).

## Using it

![Controls](img/clamp-phone-controls.png)

1. **Practice first.** With the joint switches OFF the emulator moves but no servo does. Try every move.
2. **Header:** the **OUTPUT** switch and **E-STOP** work exactly like in the main app. Output must be on for any
   real movement.
3. **Joints:** each of the three joints has its own switch. Turning one on takes a **two-tap confirm** so a stray tap
   cannot make the arm move. While a joint is live the page shows **LIVE**.
4. **Arm angle:** a slider plus one-tap chips for the named positions (for example pick and carry).
5. **Claws:** slider in mm, bottle size chips, an optional *squeeze*, and **Grab the bottle / Release**.
6. **Moves:** one-tap sequences: **Home**, **Ready to pick**, **Pick up bottle** (a full cycle), **Put down**,
   **Reset bottle**, and **Stop move**.
7. The emulator has a simple bottle with physics: it is picked, carried, released and falls, so you can see whether
   a grip would hold. This is an illustration, not a measurement of your real arm.

![Desktop layout](img/clamp-desktop.png)

## Setup and calibration

Open the *Setup & calibration* section on the page.

- **Servo range:** 270 deg or 180 deg. This sets the pulse-to-angle calibration of the channels
- **Gripper:** silicone pads or crab claws
- **Swivel fitted:** show or hide the swivel joint (remembered in the browser)
- **Apply to the board:** writes limits, speeds and angle calibration to channels 0-2. The joints are turned OFF while
  it does this
- **Save as profile:** stores the current setup as a profile in the main app
- **Trim:** per-joint microsecond offsets (lift level, claws, swivel). Use them so the real arm matches what the
  emulator shows, for example so "level" is really level

The first time the board sees the add-on it installs a profile called **Project Clamp v18** with these values:
channel 0 swivel 833-2167 us, channel 1 lift 1270-1715 us, channel 2 claws 1411-1607 us, 50 Hz.

## First run with the real arm

This is what the page looks like the first time it opens (all joints off, practice mode):

![First run](img/clamp-first-run.png)

1. Servo supply **off**. Power the ESP32, join the Wi-Fi, open `/a/clamp`.
2. Practice in the emulator with all joints off.
3. Press **Apply to the board** in Setup (it also makes sure joints are off).
4. Supply on. Turn **OUTPUT** on, then turn on the **lift** joint only (confirm tap). Move in small steps.
5. Check level and the two limits by eye. Use **Trim** until level reads level.
6. Then claws (with nothing in them), then a full **Pick up bottle** cycle with the arm clear of obstacles.
7. Keep a hand on **E-STOP** or the supply switch.

**Status:** the page and its logic were tested on the simulator and the files were deployed and checked on a real
ESP32. It has **not** yet been tried with the real arm and servos, so treat the first session as calibration: the
limits come from the firmware sketch and the servo datasheet, not from your particular build.

## Deleting and restoring

*Profiles > Add-ons > Delete* (tap twice to confirm) removes the add-on's page **and** its profile from the board. The
rest of the app keeps working.

To bring it back, run `tools\deploy.ps1` again (Windows) or copy the `www/addons/clamp` folder to the board. The profile
is installed again, once. Delete the folder from `16-channel-servo-tester/src/www/addons/` in the repository if you
never want it deployed.

## Making your own add-on

Copy the `clamp` folder, change `addon.json` and `page.html`. The format is explained in
[DEVELOPER.md](DEVELOPER.md#add-ons).
