# Project Clamp v11 - Design A: with swivel (3 servos)

All 16 STL files are checked watertight. Units: mm.
Rigid parts: **Phrozen TR300**. Silicone parts: **Siraya Tech Tenacious Flex Black 70A**.
Slice them in your resin printer's slicer (Chitubox, Lychee or the printer's own) with your printer and resin profile. Do not hollow anything.

| # | File | Resin | Size (mm) | What it is | Orientation |
|---|---|---|---|---|---|
| 1 | `tough_resin/fit_test_A_holes.stl` | TR300 | 96.0 × 28.0 × 6.0 | PRINT FIRST - holes for the test pin at 0.20/0.25/0.30/0.40 mm clearance (1-4 notches), one twist-lock hole, two rail grooves (0.25 / 0.35) | flat on 3-5 mm supports (not straight on the plate: first-layer bleed closes holes) |
| 2 | `tough_resin/fit_test_B_pins.stl` | TR300 | 46.0 × 16.0 × 13.0 | PRINT FIRST - the 6 mm test pin, a twist-lock pin and a rack tongue sample for coupon A | flat, pins up, on 3-5 mm supports |
| 3 | `tough_resin/spline_test.stl` | TR300 | 62.0 × 16.0 × 8.0 | PRINT FIRST - 4 servo-shaft sockets at 0.10/0.15/0.20/0.25 mm (1-4 notches); v10 uses 0.15 (2 notches) | sockets up, on 3-5 mm supports, none inside the sockets |
| 4 | `tough_resin/pedestal.stl` | TR300 | 102.0 × 79.0 × 53.0 | fixed base on the car: swivel servo + plain bore for the turntable post, diamond-lattice floor and deck | floor down, tilt 10-15 deg, keep supports out of the post bore |
| 5 | `tough_resin/yaw_pinion.stl` | TR300 | 32.7 × 32.7 × 13.0 | 20T swivel gear; spline socket pushes onto the swivel servo shaft | hub down as exported, supports off the teeth and out of the socket |
| 6 | `tough_resin/base_turntable.stl` | TR300 | 80.0 × 63.5 × 116.0 | shoulder: diamond-lattice shield walls, 40T ring gear with a spiral rosette, hollow post; holds the lift servo; twist-lock hole for the follower | tilt 30-45 deg, supports off the ring teeth and the post groove |
| 7 | `tough_resin/main_link.stl` | TR300 | 123.0 × 32.2 × 12.5 | driven arm link: leaf shape, diamond lattice, raised rim; spline hub pushes onto the lift servo; twist-lock hole at the head | flat as exported, pivot holes vertical, supports on the flat face only |
| 8 | `tough_resin/follower_link.stl` | TR300 | 120.5 × 26.0 × 15.3 | passive arm link: leaf shape, diamond lattice, raised rim; twist-lock hole at the head, twist-lock pin into the shoulder | flat as exported, pivot holes vertical, supports on the flat face only |
| 9 | `tough_resin/gripper_head.stl` | TR300 | 90.3 × 81.6 × 56.5 | head: one broad diamond-lattice deck, shield cheeks, two dovetail rails underneath, two twist-lock pins for the arm, cowl groove | deck top down as exported, tilt 10-15 deg, no supports in the rail grooves or on the twist-lock lugs |
| 10 | `tough_resin/servo_cowl.stl` | TR300 | 66.1 × 27.6 × 28.0 | diamond-lattice cover over the grip servo; slips into the deck groove | open side down |
| 11 | `tough_resin/grip_pinion.stl` | TR300 | 36.0 × 36.0 × 13.5 | 16T module-2 pinion with a rosette web; spline hub pushes onto the grip servo shaft and drives both racks | hub down as exported, supports off the teeth and out of the socket |
| 12 | `tough_resin/rack_jaw_left.stl` | TR300 | 122.0 × 95.5 × 54.5 | left jaw: rack + dovetail tongue + diamond-lattice arm + silicone blade in ONE part | tilt 30-45 deg with the tongue up, supports on the outer jaw face only; keep teeth, tongue and groove clean |
| 13 | `tough_resin/rack_jaw_right.stl` | TR300 | 82.0 × 95.5 × 54.5 | right jaw: rack + dovetail tongue + diamond-lattice arm + silicone blade in ONE part | tilt 30-45 deg with the tongue up, supports on the outer jaw face only; keep teeth, tongue and groove clean |
| 14 | `flex_resin/FLEX_left.stl` | Tenacious Flex | 98.0 × 18.4 × 34.9 | one-piece silicone: pad lattice + 55 mm finger, left | UPRIGHT on its flat bottom, NO supports, rafts off |
| 15 | `flex_resin/FLEX_right.stl` | Tenacious Flex | 98.0 × 18.4 × 34.9 | one-piece silicone: pad lattice + 55 mm finger, right | UPRIGHT on its flat bottom, NO supports, rafts off |
| 16 | `flex_resin/FLEX_swivel_clip.stl` | Tenacious Flex | 22.0 × 22.0 × 5.8 | silicone retaining ring for the swivel post (replaces the v9 barbs) | flat, lugs up, NO supports |

One of each. Total: about 413 ml of TR300 and 56 ml of Tenacious Flex, including supports.

## 1. Fit test first (one small plate, about 20 min)

Print `fit_test_A_holes`, `fit_test_B_pins` and `spline_test` together, wash, and cure them **the same way you will cure the real parts** (TR300: 15 min, dry, no heat). Then:

| Test | v10 is drawn for | If it is too tight | If it is loose |
|---|---|---|---|
| 6 mm pin in holes 1-4 notches (0.20/0.25/0.30/0.40) | **3 notches** (0.30) turns freely (a little play is normal) | if only 4 notches turns: set `CLR_ROT = 0.40` | if 2 notches already turns freely: set `CLR_ROT = 0.25` |
| twist-lock pin in the keyed hole | drops in, turns 90°, can't pull out | clean the keyways, then raise `CLR_ROT` | it's fine: the lugs carry the load, not the fit |
| tongue in rail groove 1 notch (0.25) / 2 notches (0.35) | slides in **both**; snug in 1, free in 2 (v10 uses 0.30) | set `CLR_SLIDE = 0.35` | set `CLR_SLIDE = 0.25` |
| spline sockets 1-4 notches (0.10/0.15/0.20/0.25) | **2 notches** pushes on firmly | set `SPLINE_CLR` to the snug one | set `SPLINE_CLR` to the snug one |

If you change a value, edit it near the top of `cad/clamp_arm_v10.py` (v11 uses the same fits), run `python cad/clamp_arm_v11.py`, and use the new kit. Your printer and exposure set the real numbers.

## 2. Print

The TR300 parts, then the `FLEX_*` pieces in Tenacious Flex on their own plate (upright, no supports).

## 3. Assembly (no tools except a screwdriver for the servo screws)

1. **Servos:** screw the ears into the pilot holes with the servo's own screws. Centre all servos (1500 µs) before you put anything on a shaft.
2. **Gripper:** slide the right rack's tongue into the front rail and the left rack's tongue into the rear rail, from either end. Line each rack up flush with the end of its rail (that is the centre position, fingertips 39.5 mm apart). Then push `grip_pinion` UP between the two racks onto the grip servo shaft (the straight teeth slide in axially) and fit the servo's centre screw from below.
3. **Silicone:** slide each `FLEX` piece onto its jaw blade **from the front**. The bead runs in the groove and stops at the closed end.
4. **Arm:** push the main link's spline hub onto the lift servo with the arm level, and fit the centre screw. Twist-locks: hold the **link pointing straight up (90° from level)**, push its keyed hole over the head's pin so the two lugs pass the keyways, then lower the arm. In use the arm only moves ±45°, so the lugs never line up with the keyways again. Do G1 (main link), G2 (follower), then the follower's own pin into the shoulder the same way.
5. **Swivel:** put the yaw pinion on the swivel servo. Lower the turntable straight down, post into the pedestal bore, with the ring gear meshed on the pinion. From underneath, stretch the silicone clip over the end of the post until it drops into the groove (lugs facing you). Pull the lugs to remove it.
6. Slip the cowl into the deck groove.

To take a twist-lock apart: raise the link to vertical and pull.

## Post-processing

- **TR300:** wash, dry completely, then cure **15 min, dry (not under water), no heat**. Phrozen's data: 59.9 MPa tensile but only 3.9 % elongation, so it is strong and stiff but brittle. That is why v10 has no snap barbs. Heat post-curing makes it more brittle (2.6 %), so skip it.
- Remove supports after washing and before curing, while the resin is a little softer. Clean every hole, groove and spline with a pick before you cure.
- **Tenacious Flex:** 2–3 min wash (ethanol preferred), then cure 10–15 min under water. Don't over-cure.

## Hardware (not printed)

- 3 × DSServo RDS3225 (270° version recommended for the swivel)
- From the servo box only: each servo's centre screw (holds the printed spline hub) and its 4 ear screws (self-tap into the 2.6 mm pilot holes). The metal horns are not used.
- No bolts, nuts, rods, bearings or metal pins. Pivots are printed twist-lock pins, the gripper slides on printed dovetail rails, the swivel is held by the printed silicone clip.
- To fix the base to the car: 4 screws or zip ties through the base holes.
- Optional: a little PTFE dry lube or silicone grease on the rails and pins.
- 6.0–6.8 V BEC rated at least 8 A; Arduino/ESP32 with `firmware/clamp_arm_v10/clamp_arm_v10.ino` (unchanged in v11) (set `HAS_SWIVEL = true`)

## Prompt for the session that runs the printer

```
I have a resin (MSLA) 3D printer. Attached is print_kit_v11_with_swivel.zip with STL files and manifest.json.
1. Unzip it and read manifest.json (resin and orientation for each part; one of each).
2. Ask me for my printer, slicer and resin profiles (TR300 for tough_resin/, Tenacious Flex 70A for flex_resin/), and confirm the build-plate size.
3. First job: fit_test_A_holes, fit_test_B_pins and spline_test only, flat on 3-5 mm supports. Wait for my fit results before the rest.
4. Then put tough_resin parts and flex_resin parts on SEPARATE plates, as few plates as fit. Do not hollow anything.
5. Tough parts: tilt as manifest.json says and auto-support, with supports off gear teeth, rail grooves, rack tongues, twist-lock pins, spline sockets and the jaw grooves. FLEX parts: upright on the flat bottom, no supports, rafts off.
6. Slice, show me each plate and its print time, and only send to the printer after I confirm.
```
