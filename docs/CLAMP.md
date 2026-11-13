# Project Clamp v19 add-on

The 16 Channel Servo Tester (v2.0.0) ships with one add-on: a simple control page for the **Project Clamp v19** arm,
**Design B** (no swivel): a lift servo and a grip servo with the **crab (toothed) claws**. Open it from the banner on
the Channels tab, or go to `http://192.168.4.1/a/clamp`.

Everything on the page acts on the real board. There is no simulator or demo mode in it.

## Wiring

| Board channel | Joint | Servo |
|---|---|---|
| CH1 | not used (it was the swivel on Design A) | - |
| CH2 | Lift (arm) | RDS3225, 270 deg |
| CH3 | Grip (crab claws) | RDS3225, 270 deg |

## The built-in profile "Project Clamp v19"

Installed once, the first time the board starts with the add-on. Load it with the button on the Clamp page (or from
the Profiles tab). Loading a profile always switches every output OFF first.

| Joint | Min | Home | Max | Travel |
|---|---|---|---|---|
| Lift (CH2) | 1300 us | 1500 us (arm level) | 1700 us | about +/-27 deg |
| Grip (CH3) | 1402 us | 1500 us (middle of the claw travel) | 1625 us | about -13 / +17 deg |

The **factory limits are the same numbers**. Nothing (typing, presets, calibration) can set a limit outside them -
except a calibration with **Unlock factory limits** (see the user guide), which moves them to where you mark the ends.

**Speed: full speed in normal use, slow in calibration.** Both joints have travel time **0** (the servo's own top
speed); the UP / DOWN / OPEN / CLOSE hold buttons then cover the whole range in about half a second and stop the
moment you let go. Calibration ignores the travel time and always moves slowly: 80 us per second to neutral, then
1 or 5 us per tap. Each joint on the page has **Step** buttons (1 / 2 / 5 / 10 / 20 / 50 us, default 5) for how far
one tap goes; holding repeats that step every 120 ms. To slow normal use down again, set *Travel time full range* in the joint's Settings (e.g. 1.0 s)
and *Save changes* on the Profiles tab. (The app never changes a servo's torque: that comes from the servo and its
supply voltage, 6.0-6.8 V for the RDS3225.)

How the numbers were chosen (from `cad/clamp_arm_v19.py` and `firmware/clamp_arm_v19/clamp_arm_v19.ino` on the CAD
branch; 2000 us / 270 deg = 7.41 us per degree):

- Lift: v19 allows -31..+27 deg and the printed stops are at -33.25 and +29 deg. The lift range is kept symmetric
  (+/-27 deg, +/-200 us) so that it stays at least 2 deg inside the printed stops **even if the servo turns the other
  way** from what the design assumes. Cost: the arm only goes down to -27 deg (the v19 pick pose is -28.6 deg).
- Grip: the servos were assembled at 1500 us with the claws in the middle of their designed travel. "Middle" can mean
  the middle of the firmware range (-30..+3.83 deg) or of the printed stops (-38..+4.63 deg), 3.6 deg apart. The
  limits are the range that is safe under both readings and both turning directions: always at least 0.8 deg inside
  a printed stop. Cost: about 4 deg less opening, or 3.6 deg less closing, depending on which reading is true. Bottles
  from about 46 to 66 mm still fit.

**The turning direction is not confirmed on the real arm.** The page assumes "+ us = lift up" and "+ us = claws close"
(the v19 design). Before normal use, run the guided calibration for each joint (Calibrate buttons): the joint goes
slowly to its neutral (home, 1500 us), you nudge it with **+1 / +5 us** buttons (tap, or hold to repeat) until it is at
its end and tap **This is the MAX**, then the same with **-1 / -5 us** for the MIN. Each limit is saved 5 us back toward
neutral, neutral itself never changes, and it can never go outside the factory limits above. A big STOP bar is always
visible and Cancel puts the old limits back. You see the direction and find the real ends without touching the arm.
If a joint goes the wrong way (DOWN on UP, CLOSE on OPEN), tap **Reverse direction** on the calibration page first:
the joint does not move, the buttons just swap direction. It is saved with the limits and in the profile.

## The page

- **Live view:** a side drawing of the arm at the position the board is **commanding** (there are no sensors, so it
  is not a measurement).
- **Lift UP / DOWN, Grip OPEN / CLOSE:** big press-and-hold buttons. While your finger is down the page sends a small
  step (the joint's **Step** setting, 1-50 us) every 120 ms; when you let go it tells the board to stop
  where the arm is. If the phone or the Wi-Fi drops, the steps stop arriving and the arm stops within one step.
- **HOME:** both joints go back to their home position (1500 us).
- **ON/OFF switch per joint** and the **OUTPUT** switch in the header.
- **E-STOP:** the big red bar at the bottom, always visible. It switches every output OFF.
- **Calibrate:** opens the guided calibration for that joint (`/cal?i=1` lift, `/cal?i=2` grip).

## Safety behaviour

- The move buttons are disabled, with the reason shown at the top, when: the page is not connected, the PCA9685 driver
  is missing, OUTPUT is off, or that joint is OFF.
- A move in progress ends at once on E-STOP, when its joint is switched off, when OUTPUT goes off, or when the
  connection drops.
- The board clips every pulse to the joint's min..max (trim included), so a bad command cannot drive past a limit.
- Everything powers up OFF.

## Older profile

Boards that ran v1.x may still have the "Project Clamp v18" profile. It is not used by this page; delete it on the
Profiles tab if you do not need it.
