# Project Clamp v15 - Design A: with swivel (3 servos)

All 12 STL files are checked watertight. Units: mm.
Rigid parts: **Phrozen TR300**. Silicone parts: **Siraya Tech Tenacious Flex Black 70A**.
Slice them in your resin printer's slicer (Chitubox, Lychee or the printer's own) with your printer and resin profile. Do not hollow anything.

**Pick ONE gripper**: print `tough_resin/` plus EITHER `gripper_silicone/` (pads + long fingers, camera-readable squeeze) OR `gripper_teeth/` (simple rigid toothed bottle clamp, no silicone). Both use the same head, knuckles and hardware.

| # | File | Resin | Size (mm) | What it is | Orientation |
|---|---|---|---|---|---|
| 1 | `tough_resin/fit_test.stl` | TR300 | 69.0 × 56.6 × 22.0 | PRINT FIRST - a fork gauge that must sit flat on BOTH discs of a servo with the holes lining up, and three 623ZZ pockets (1-3 notches = 10.05/10.15/10.25 mm); v14 uses 2 notches | fork pads flat on the plate, on 3-5 mm supports |
| 2 | `tough_resin/pedestal.stl` | TR300 | 66.0 × 56.0 × 55.5 | holds the swivel servo's far end in a windowed cup (1 x M3 set screw); 4 x M3 to the car | floor down, tilt 10-15 deg |
| 3 | `tough_resin/base.stl` | TR300 | 48.1 × 46.0 × 121.9 | shoulder: windowed cup for the lift servo (1 x M3 set screw) + clevis for the follower (S2). Swivel kit: a fork on BOTH swivel-servo discs. Fixed kit: 4 x M3 to the car | floor down, tilt 10-15 deg, keep supports out of the cup and the clevis |
| 4 | `tough_resin/arm.stl` | TR300 | 119.6 × 24.0 × 58.6 | main link: fork on BOTH lift-servo discs (4 x M3 each) -> I-section beam with diamond windows -> G1 boss with 2 x 623ZZ | lying flat as exported, tilt 15 deg |
| 5 | `tough_resin/follower.stl` | TR300 | 115.2 × 15.2 × 14.0 | parallel link S2 -> G2 (keeps the gripper level), I-section with diamond windows, 2 x 623ZZ in each end | lying flat as exported |
| 6 | `tough_resin/head.stl` | TR300 | 65.1 × 53.1 × 76.1 | gripper body: windowed cup for the grip servo (1 x M3 set screw), clevis for G1/G2, column for jaw_right with a nut slot | cup opening up, tilt 15-30 deg |
| 7 | `gripper_silicone/jaw_left.stl` | TR300 | 92.9 × 56.8 × 51.5 | SILICONE GRIPPER - left claw: knuckle bolted to the grip servo's output disc (4 x M3 x 10), blade for the silicone | knuckle up, tilt 30 deg, supports on the outer face; keep teeth and the blade groove clean |
| 8 | `gripper_silicone/jaw_right.stl` | TR300 | 94.3 × 56.5 × 51.5 | SILICONE GRIPPER - right claw on 2 x 623ZZ (M3 x 16 from below into the head's trapped nut) | knuckle up, tilt 30 deg, supports on the outer face |
| 9 | `gripper_silicone/FLEX_left.stl` | Tenacious Flex | 98.0 × 18.4 × 34.9 | SILICONE GRIPPER - one-piece silicone pad + 55 mm finger, left (Tenacious Flex) | UPRIGHT on its flat bottom, NO supports, rafts off |
| 10 | `gripper_silicone/FLEX_right.stl` | Tenacious Flex | 98.0 × 18.4 × 34.9 | SILICONE GRIPPER - one-piece silicone pad + 55 mm finger, right (Tenacious Flex) | UPRIGHT on its flat bottom, NO supports, rafts off |
| 11 | `gripper_teeth/jaw_left.stl` | TR300 | 101.7 × 39.4 × 42.0 | TOOTHED CLAMP - left jaw: two toothed C-rings for a 65 mm bottle, front tip pinches small things; knuckle bolts to the grip servo's output disc (4 x M3 x 10) | knuckle up, tilt 30 deg, supports on the outer face; keep the teeth clean |
| 12 | `gripper_teeth/jaw_right.stl` | TR300 | 103.1 × 39.1 × 42.0 | TOOTHED CLAMP - right jaw on 2 x 623ZZ (M3 x 16 from below into the head's trapped nut) | knuckle up, tilt 30 deg, supports on the outer face |

One of each. Resin including supports: silicone gripper build about 143 ml TR300 + 55 ml Tenacious Flex; toothed clamp build about 119 ml TR300 and no silicone.

## 1. Fit test first (15 minutes)

Print `fit_test`, wash and cure it like the real parts, then:

- **Nut pocket and head counterbore** (the small block): an M3 nut must drop into the hex pocket and stay, and a screw head must sit flush in the counterbore. If the nut is loose, glue it in when you assemble; if it won't go in, file the pocket.
- **Disc gauge:** put both discs on a servo and slide the gauge over it. Both pads must sit flat on both discs with the holes lining up. If the gap is wrong or the holes don't line up, measure your discs (outer face to outer face, and the hole circle) and set `DISC_FACE` and `DISC_HOLE_R` at the top of `cad/clamp_arm_v13.py` (v15 uses them), then run `python cad/clamp_arm_v15.py`.
- **Bearing pockets:** push a 623ZZ into each. v15 is drawn for the **2-notch** pocket (10.15 mm). If that one is too loose or too tight, set `BRG_D` to the one that is a firm push.

## 2. Print

The TR300 parts, then the two `FLEX_*` pieces on their own plate (upright, no supports).

## 3. Assembly

1. **Bearings:** press two 623ZZ into each end of the follower, two into the arm's G1 boss, two into jaw_right. Push them in straight with a flat bolt head; a drop of CA glue if one is loose.
2. **Centre every servo** (1500 µs), then fit both discs on each one with their centre screws.
3. **Swivel:** bolt the base's floor to the swivel servo's top disc and the base's bottom fork arm to its bottom disc (4 × M3 × 6 each; reach the top screws from the side with an L-key), base pointing forward. Slide the servo's far end into the pedestal's cup, tighten its set screw, and screw the pedestal to the car.
4. **Lift servo:** slide its far end into the base's cup and tighten the set screw. Bolt the arm's two plates to the two discs (4 × M3 × 6 each) with the arm horizontal.
5. **Follower:** drop a nut into the hex pocket on the S2 cheek, then push an M3 × 25 through the counterbore on the other cheek and the follower's bearings, and tighten into the nut. Snug: the bearings turn, the bolt doesn't.
6. **Head:** slide the grip servo's far end into the head's cup (shaft down) and tighten its set screw. jaw_right: hold it under its column. Run a nut all the way up an M3 × 25 to its head, drop a second nut into the column's slot, then push the bolt up through jaw_right's bearings and tighten into it. jaw_left: line it up mirror-image to jaw_right (pads parallel, about 65 mm apart) and bolt it to the output disc with 4 × M3 × 10 from below.
7. **Head onto the arm:** nuts in the hex pockets, then M3 × 25 through the head's G1 cheeks and the arm's bearings, and through the G2 cheeks and the follower's bearings, nuts.
8. **Silicone gripper only:** slide each `FLEX` piece onto its claw's blade **from the front**. The toothed clamp needs nothing more.

## Post-processing

- **TR300:** wash, remove supports, clear every hole, the bearing pockets and the gear teeth with a pick, then cure 15 min dry, no heat.
- **Claws / jaws:** after curing, rock them through their full range by hand a few times. They should swing freely with a little play: the teeth are cut 0.25 mm thin each and the knuckles sit 0.3 mm further apart than a tight mesh.
- **Tenacious Flex:** 2–3 min wash (ethanol preferred), then cure 10–15 min under water. Don't over-cure.

## Hardware (not printed)

- 3 × DSServo RDS3225, each with its two round metal discs (output disc on the spline, idler disc on the other side)
- **Everything else comes from ONE shop: SmartQat, Gulf Market, Gharaffa, Doha:**
  - 1 × [Screw and nuts box M3 (340 PC)](https://smartqat.com/collections/3d-printer-spare-parts-qatar/products/screw-and-nuts-box-m3), QAR 45. It has every length below and the nuts.
  - 8 × [Ball Bearing 623ZZ 3x10x4mm](https://smartqat.com/products/ball-bearing-624zz-3x10x4mm-qatar), QAR 5 each.
- **No washers.** The printed parts have a pocket for every bolt head and nut.
- **Screws** (31) **and nuts** (12) by job:
  - 16 × M3 × 6: printed parts to the servo discs, 4 per disc (both lift discs and both swivel discs). Use 4 of the 8 holes.
  - 4 × M3 × 10: jaw_left to the grip servo's output disc, from below.
  - 3 × M3 × 25 + 3 nuts: the hinges S2, G1, G2. The head sits in the counterbore on one cheek; the nut drops into the hex pocket on the other cheek.
  - 1 × M3 × 25 + 2 nuts: jaw_right. One nut runs up against the bolt head as a spacer; the other drops into the slot in the head's column.
  - 3 × M3 × 8 + 3 nuts: one set screw per servo cup (nut in the slot, screw presses on the case). Snug, not tight.
  - 4 × M3 × 12 + 4 nuts: the pedestal to the car.
- From the servo box: each disc's own centre screw.
- Optional: a little PTFE dry lube or silicone grease on the claw teeth.
- 6.0–6.8 V BEC rated at least 8 A; Arduino/ESP32 with `firmware/clamp_arm_v14/clamp_arm_v14.ino` (unchanged in v15) (set `HAS_SWIVEL = true`, and `TEETH = true` if you fit the toothed clamp)

## Prompt for the session that runs the printer

```
I have a resin (MSLA) 3D printer. Attached is print_kit_v15_with_swivel.zip with STL files and manifest.json.
1. Unzip it and read manifest.json (resin and orientation for each part; one of each).
2. Ask me for my printer, slicer and resin profiles (TR300 for tough_resin/, Tenacious Flex 70A for flex_resin/), and confirm the build-plate size.
3. First job: fit_test only, on 3-5 mm supports. Wait for my result before the rest.
4. Print tough_resin/ plus the gripper folder I choose. TR300 parts and FLEX parts go on SEPARATE plates, as few plates as fit. Do not hollow anything.
5. Tough parts: orient as manifest.json says and auto-support, with supports off gear teeth, bearing pockets, disc faces and the jaw grooves. FLEX parts: upright on the flat bottom, no supports, rafts off.
6. Slice, show me each plate and its print time, and only send to the printer after I confirm.
```
