# Build guide: Dune Hauler clamp arm (v20 FDM, Design B)

From a spool of PLA to a working arm on the car. Allow one day of printing and about two hours of assembly.

![General arrangement](images/general-arrangement-v20.png)

## Contents

1. [Print and check the fit test](#1-print-and-check-the-fit-test)
2. [Print the parts](#2-print-the-parts)
3. [Assemble](#3-assemble)
4. [Mount it on the car](#4-mount-it-on-the-car)
5. [First power-up and calibration](#5-first-power-up-and-calibration)
6. [Hardware](#hardware) · [Tools](#tools) · [Troubleshooting](#troubleshooting)

---

## 1. Print and check the fit test

Every printer prints holes a little differently, so the kit has a fit-test coupon (`print-files/00_fit_test.stl`,
104 × 61.5 × 24 mm, no supports, about 40 min). It lies on the bed the same way the parts do, so its holes come out
like the parts' holes. Each row has the size the parts use **in the middle** (2 notches or dimples), with one step
smaller (1) and one larger (3).

| Feature | Sizes printed | What to check | The parts use |
|---|---|---|---|
| Fork gauge | pads 52.5 mm apart inside | Put both discs on a servo and slide the gauge over them: snug, not forced, and the 4 holes line up with the disc's holes | 52.5 mm |
| Bearing pockets | 8.10 / 8.15 / 8.20 mm (1–3 notches) | Push a 3×8×3 bearing in with a flat screwdriver handle: a firm push, it must not fall out | 8.15 mm |
| Nut pockets | 5.5 / 5.6 / 5.7 mm across flats (1–3 dimples) | An M3 nut drops in and stays | 5.6 mm |
| M3 holes | 3.3 / 3.4 / 3.5 mm (1–3 dimples) | An M3 screw slides through | 3.4 mm |
| Length | crossbar back face to block end drawn 67.00 mm; pad outsides 61.50 mm | Measure with calipers | – |

Our results on a Bambu Lab P1S with PLA: 52.0 mm was too tight (the first gauge broke), so the parts use 52.5;
bearing 8.15, nut 5.6 and M3 3.4 were the best fits. **If the middle size fits on your printer, print every part at
100 %.** If not, change the matching constant at the top of `cad-source/clamp_arm_v20.py` (`FORK_IN`, `NUT_AF`,
`BRG_D`, hole size) and rebuild, or use your slicer's hole compensation.

## 2. Print the parts

Printer: any FDM printer with at least 140 × 140 mm bed and a 0.4 mm nozzle. Material: **PLA** (we used SUNLU PLA Matte
Dual-Color). PLA is fine indoors at 20–25 °C. Every STL is already laid flat: import at 100 %, **do not rotate or scale**.

**Slicer settings** (Bambu Studio / PrusaSlicer / Cura, starting points):

| Setting | Value |
|---|---|
| Layer height | 0.16 mm (0.12 mm for the claws if you want cleaner gear teeth) |
| Walls / perimeters | 4 |
| Top / bottom layers | 5 |
| Infill | 30 % gyroid |
| Supports | Tree (auto), on build plate only where the table says |
| Brim | 5 mm on the arm and the follower |
| Hole / X-Y compensation | Off (the fits already come from the fit test) |

| File | Supports | Notes |
|---|---|---|
| `00_fit_test.stl` | none | Print first |
| `01_car_plate.stl` | none | Flat plate; the 4 insert holes are straight through |
| `02_base.stl` | tree | Block supports inside the servo housing and the S2 clevis |
| `03_arm.stl` | tree | Lies on its side so the layers run along the arm (strongest) |
| `04_follower.stl` | few | Thin standing strip: use the brim |
| `05_head.stl` | tree | Block supports in the servo housing and the bearing pockets |
| `06_claw_left.stl`, `07_claw_right.stl` | little or none | Lie flat, gear axis vertical: keep the teeth clean |

![Parts on the bed](images/car-plate-and-fdm-prints.jpg)

**After printing:** remove supports, clear every hole, bearing pocket and gear tooth with a hobby knife or a pick.
Rock the two claws through their full range by hand: they should mesh with a little play (the teeth are cut 0.25 mm thin
on purpose, about 0.7 mm backlash).

## 3. Assemble

![Exploded view with part numbers](images/exploded-view-v20.png)

Before you start: **centre both servos** (1500 µs, for example with the ESP32 app or any servo tester) and fit both round
discs on each servo with their centre screws.

1. **Bearings.** Press one 3×8×3 bearing into each side of every pivot boss: both ends of the follower (4), the arm's G1
   boss (2), and the right claw's knuckle (one in the bottom, one in the top). Push them straight in against the shoulder
   with a flat screwdriver handle. A drop of CA glue if one is loose.
2. **Car plate inserts.** Press the 4 M3 heat-set inserts (5 mm OD) into the car plate with a soldering iron at about
   220 °C, flush with the top face. Holes are Ø5.0 and Ø4.9 mm; both sizes worked for us.
3. **Base onto the plate.** Screw the base to the plate with **4 × M3 × 12 countersunk** screws into the inserts.
   Do this **before** the lift servo goes in: the front two screws are reached through the Ø7 holes in the lift
   housing's walls.
4. **Lift servo.** Slide it into the base's housing from the front (wire out through the slot next to the idler boss and
   the open front) and tighten the M3 × 8 set screw (nut in the slot) until snug, not tight.
5. **Arm onto the lift servo.** With the servo centred and the arm horizontal, slide the arm's fork over both discs
   (52.5 mm inside: a snug slide). Fix each fork plate to its disc with 4 screws through the hub ring: the servo's own
   2 × 7 mm self-tapping screws for the plastic discs, or countersunk M3 if you use metal disc horns (we switched to metal
   discs later; they fit the same).
6. **Follower.** Drop an M3 nut into the hex pocket on the base's S2 cheek, push an M3 × 20 through the other cheek and
   the follower's bearings, and tighten into the nut. Snug: the bearings turn, the screw does not.
7. **Head – the order matters, the claws only go in this way:**
   1. Drop an M3 nut into each of the two hex pockets on top of the head's bottom plate (stop pins) and one into the
      column's slot.
   2. Slide the grip servo into the head's housing (shaft down, wire out through the slot) and tighten its M3 × 8 set
      screw. Press the output disc onto the spline from below; leave its centre screw out for now.
   3. **Right claw:** slide it in from the front between the column and the bottom plate (bearings in), then push the
      **M3 × 30** axle up from below through the plate, both bearings and the column into the nut.
      (M3 × 25 is too short: the v20 claw gears are 16 mm thick.)
   4. **Left claw:** both claws pointing straight ahead, slide it in from the left side, under the disc, until its gear
      meshes with the right claw's and its 4 holes line up with the disc. Drive the 4 disc screws up through the 4 small
      holes in the bottom plate, then the disc's centre screw through the middle hole.
   5. **Stop pins:** an M3 × 12 up from below into each nut, through the claw's arc slot. The claws stop on these steel
      pins, never on the gear teeth. Check that the claws still swing freely.
8. **Head onto the links.** Nuts in the hex pockets, then M3 × 20 through the head's G1 cheeks and the arm's bearings,
   and through the G2 cheeks and the follower's bearings.
9. Move the arm by hand through its range (servos unpowered). The head must stay level, nothing may rub.

![The assembled arm on the car](images/arm-on-car-v20.jpg)

## 4. Mount it on the car

Our car is a 39 cm "Wild Rider" off-road rock crawler (Teddies, product 977774P). Remove the body shell, the front
bumper and the two front body posts. The plate sits on the flat front deck (about 91 × 61.6 mm), with 58 mm on the deck
and 15 mm sticking out in front.

- **Zip ties** through the two 6 mm channels and down the side notches, around the whole chassis tub (what we used), or
- **4 × M3** through the countersunk side holes into the deck with nuts underneath (the plate is also the drilling
  template), or double-sided foam tape.

Keep the area in front of the car clear: the head and claws swing down to 51.8 mm below the deck top, from about 65 mm
ahead of the deck edge.

![Car plate: top and side](images/car-plate-design.png)

## 5. First power-up and calibration

Do **not** let the servos run their full 270° before calibration: the printed stops protect the parts, but a servo
pushing against a stop overheats.

1. Wire the servos to the PCA9685: **lift on output 1** (app CH2), **grip on output 2** (app CH3), and power them from a
   separate 5–6.8 V supply, never from the ESP32. Wiring: [`electronics` branch](https://github.com/Pepper0niii/Dune-Hauler/tree/electronics).
2. Flash the firmware from [`esp32-control`](https://github.com/Pepper0niii/Dune-Hauler/tree/esp32-control) and open
   the Clamp page.
3. Run the guided calibration for each joint: nudge to each end, mark MIN and MAX just before the printed stop,
   set HOME, save. Both servos are mounted mirrored, so both need **Reverse**.

Our calibrated limits (pulse width, µs) as a starting point:

| Joint | Min | Home | Max |
|---|---|---|---|
| Lift (CH2) | 1250 | 1777 | 1951 |
| Grip (CH3) | 1241 | 1773 | 1835 |

**Never leave the claws squeezing a bottle for a long time.** The grip servo keeps pushing, heats up to over 60 °C and
softens the PLA around it (it happened to us, see [DESIGN.md](DESIGN.md#materials)). Open the claws or switch the joint
off in the app when you stop.

---

## Hardware

| Qty | Item | Where it goes |
|---|---|---|
| 2 | DSServo **RDS3225** digital servo, 25 kg·cm, 270°, with its discs and screws | Lift and grip |
| 8 | Ball bearing **3×8×3 mm** (623ZZ size) | Follower ends (4), arm G1 (2), right claw (2) |
| 4 | M3 brass heat-set insert, 5 mm OD | Car plate |
| 4 | M3 × 12 countersunk (flat head) | Base to car plate |
| 2 | M3 × 12 countersunk + 2 nuts | Claw stop pins |
| 3 | M3 × 20 countersunk + 3 nuts | Hinges S2, G1, G2 |
| 1 | **M3 × 30** countersunk + 1 nut | Right claw axle |
| 2 | M3 × 8 countersunk + 2 nuts | Servo set screws |
| 12 | Servo disc screws (2 × 7 mm self-tapping, come with the servos) or M3 for metal discs | Arm fork (8), left claw (4) |
| 4–6 | Zip ties, 4–5 mm wide | Plate to car |

No washers anywhere: every screw head sits in a printed countersink and every nut in a printed hex pocket. We bought
the bearings, screws, nuts and inserts from Voltaat (Doha); the hardware costs about QAR 65, the two servos about QAR 150.

## Tools

Long Phillips #1 screwdriver (150 mm shaft reaches the base screws next to the servo), 2.5 mm hex key if your screws are
hex, small pliers to hold nuts, soldering iron for the inserts, calipers, hobby knife.

## Troubleshooting

| Problem | Fix |
|---|---|
| Fork does not slide over the servo discs | Your servo + discs are wider than 52 mm, or the printer over-extrudes: raise `FORK_IN` to 52.7 and reprint the arm |
| Bearing falls out | Glue it with a drop of CA, or reprint with `BRG_D` 0.05 mm smaller |
| Claws jam or skip teeth | Clean the teeth; check that both stop pins are in; the claws must stop on the pins, not on the teeth |
| Right claw axle too short | Use M3 × 30 (M3 × 35 also fits) |
| Insert holes too tight (plastic pushes into the threads) | Holes must be about the insert's outside diameter and straight through (Ø4.0 failed for us; Ø4.9–5.0 works) |
| Servo housing deformed | The servo overheated while holding a load: open the claws when idle; print the head in PETG or ASA if you hold loads for long |
