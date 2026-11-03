# Project Clamp v6 - print kit

Everything to print for the v6 arm. All 16 STL files are checked watertight. Units: mm.

STL is the universal input. Slice these in your resin printer's slicer (Chitubox, Lychee or the printer's own) with your printer and resin profile.

## Parts

| # | File | Qty | Resin | Size (mm) | What it is | Orientation |
|---|---|---|---|---|---|---|
| 1 | `tough_resin/horn_test_disc.stl` | **1** | tough | 29.0 × 29.0 × 3.0 | PRINT FIRST - check it drops onto the servo's metal horn screws | flat on the plate |
| 2 | `tough_resin/pedestal.stl` | **1** | tough | 102.0 × 79.0 × 52.0 | fixed base, bolts to the car, holds the swivel servo + 2x 608 bearings | floor down, tilt 15-30 deg, no supports inside the bearing bore |
| 3 | `tough_resin/yaw_pinion.stl` | **1** | tough | 32.7 × 32.7 × 7.5 | 20T swivel gear on the swivel servo horn | flat, supports off the teeth |
| 4 | `tough_resin/yaw_spacer.stl` | **1** | tough | 11.5 × 11.5 × 18.0 | tube between the two 608 bearings | upright |
| 5 | `tough_resin/base_turntable.stl` | **1** | tough | 80.0 × 63.5 × 89.5 | shoulder + 40T ring gear, holds the lift servo | tilt 30-45 deg, supports off the gear teeth |
| 6 | `tough_resin/main_link.stl` | **1** | tough | 127.0 × 34.0 × 7.0 | driven arm link (on lift servo horn) | tilt 30-45 deg |
| 7 | `tough_resin/follower_link.stl` | **1** | tough | 118.0 × 20.3 × 6.0 | passive arm link | tilt 30-45 deg |
| 8 | `tough_resin/gripper_head.stl` | **1** | tough | 83.0 × 67.0 × 56.0 | head: grip servo deck, pivots, palm | deck top down, tilt 15-30 deg |
| 9 | `tough_resin/servo_cowl.stl` | **1** | tough | 68.3 × 30.8 × 26.0 | cover over the grip servo | open side down |
| 10 | `tough_resin/gear_A_crank.stl` | **1** | tough | 62.4 × 33.7 × 8.0 | gear + crank on the grip servo horn | flat, supports off the teeth |
| 11 | `tough_resin/gear_B_crank.stl` | **1** | tough | 62.4 × 33.7 × 8.0 | gear + crank on the M4 axle | flat, supports off the teeth |
| 12 | `tough_resin/idler_link_x2.stl` | **2** | tough | 50.0 × 10.0 × 6.5 | four-bar idler links (print TWO) | flat |
| 13 | `tough_resin/jaw_left.stl` | **1** | tough | 69.5 × 23.0 × 43.0 | left rigid jaw (blade + spine), silicone slides onto it | tilt 30-45 deg, supports on the outer face, keep the groove clean |
| 14 | `tough_resin/jaw_right.stl` | **1** | tough | 69.5 × 23.0 × 43.0 | right rigid jaw | tilt 30-45 deg, supports on the outer face, keep the groove clean |
| 15 | `flex_resin/FLEX_left.stl` | **1** | Siraya Tech Tenacious Flex Black 70A | 77.0 × 18.4 × 34.9 | one-piece silicone: pad lattice + all-silicone finger, left | UPRIGHT on its flat bottom, NO supports, rafts off |
| 16 | `flex_resin/FLEX_right.stl` | **1** | Siraya Tech Tenacious Flex Black 70A | 77.0 × 18.4 × 34.9 | one-piece silicone: pad lattice + all-silicone finger, right | UPRIGHT on its flat bottom, NO supports, rafts off |

Total: 15 tough-resin pieces (about 307 cm³ of parts, roughly 384 ml with supports) and 2 Tenacious Flex pieces (about 35 cm³, roughly 44 ml).

## Order

1. `horn_test_disc` first. It must drop onto your RDS3225 metal horn screws. If it doesn't, the horn pattern in `cad/clamp_arm.py` (`HORN_PCD`, `HORN_N`) needs changing and the horn parts must be re-exported.
2. The rigid parts, in any order.
3. The two `FLEX_*` pieces last, in Tenacious Flex.

## Fitting the silicone

Slide each `FLEX` piece onto its jaw **from the front**. The bead inside its outer wall runs in the groove along the blade and stops at the closed rear end. That's all it takes.

## Post-processing

- **Tough resin:** tap the **2.5 mm holes with an M3 tap** and the **3.3 mm holes with an M4 tap**. Press the two 608ZZ bearings into the pedestal.
- **Tenacious Flex:** 2–3 min wash (ethanol preferred), dry, then cure 10–15 min **under water**. Don't over-cure.

## Hardware (not printed)

- 3 × DSServo RDS3225 (270° version recommended for the swivel)
- 2 × 608ZZ bearings, 1 × M8×60 bolt, M8 nylock nut, 2 washers
- M4: 3 × M4×20 (arm pivots), 1 × M4×40 (gear-B axle), 4 × M4 + nuts (pedestal to car)
- M3: 12 × M3×12 + nuts (servo ears), 12 × M3×8 (horns), 2 × M3×14 (crank to jaw), 4 × M3×12 (idler links)
- 6.0–6.8 V BEC rated at least 8 A, and an Arduino/ESP32 (`firmware/clamp_arm_v4/clamp_arm_v4.ino`, where `G` = fingertip opening in mm)

## Prompt for the session that runs the printer

```
I have a resin (MSLA) 3D printer. Attached is print_kit_v6.zip with STL files and manifest.json.
1. Unzip it and read manifest.json (quantity, resin type and orientation for each part).
2. Ask me which printer, slicer and resin profiles to use, and confirm the build-plate size.
3. Arrange the parts onto as few plates as fit: tough-resin parts and Tenacious Flex parts on SEPARATE plates.
   Respect quantities (idler_link_x2 = print 2). Do not hollow anything.
4. Tough parts: tilt 30-45 deg and auto-support, with supports off gear teeth, bearing bores and the jaw grooves.
   FLEX_left/FLEX_right: upright on their flat bottom, no supports, rafts off.
5. Slice with my printer and resin profile, show me each plate and its print time, and only send to the printer after I confirm.
6. Print horn_test_disc first as its own quick job.
```
