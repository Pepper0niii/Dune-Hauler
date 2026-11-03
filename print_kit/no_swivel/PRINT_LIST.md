# Project Clamp v7 - Design B: no swivel (2 servos, fixed base)

All 13 STL files are checked watertight. Units: mm.
Slice them in your resin printer's slicer (Chitubox, Lychee or the printer's own) with your printer and resin profile.

| # | File | Qty | Resin | Size (mm) | What it is | Orientation |
|---|---|---|---|---|---|---|
| 1 | `tough_resin/horn_test_disc.stl` | **1** | tough | 29.0 × 29.0 × 3.0 | PRINT FIRST - must drop onto the servo's metal horn screws | flat on the plate |
| 2 | `tough_resin/base_fixed.stl` | **1** | tough | 80.0 × 46.0 × 81.5 | shoulder that bolts straight to the car (4x M3), holds the lift servo | floor down, tilt 15-30 deg |
| 3 | `tough_resin/main_link.stl` | **1** | tough | 127.0 × 34.0 × 7.0 | driven arm link (on the lift servo horn) | tilt 30-45 deg |
| 4 | `tough_resin/follower_link.stl` | **1** | tough | 118.0 × 20.3 × 6.0 | passive arm link | tilt 30-45 deg |
| 5 | `tough_resin/gripper_head.stl` | **1** | tough | 83.0 × 67.0 × 56.0 | head: grip servo deck, pivots, palm | deck top down, tilt 15-30 deg |
| 6 | `tough_resin/servo_cowl.stl` | **1** | tough | 68.3 × 30.8 × 26.0 | cover over the grip servo | open side down |
| 7 | `tough_resin/gear_A_crank.stl` | **1** | tough | 62.4 × 33.7 × 8.0 | gear + crank on the grip servo horn | flat, supports off the teeth |
| 8 | `tough_resin/gear_B_crank.stl` | **1** | tough | 62.4 × 33.7 × 8.0 | gear + crank on the M4 axle | flat, supports off the teeth |
| 9 | `tough_resin/idler_link_x2.stl` | **2** | tough | 50.0 × 10.0 × 6.5 | four-bar idler links (print TWO) | flat |
| 10 | `tough_resin/jaw_left.stl` | **1** | tough | 69.5 × 23.0 × 43.0 | left rigid jaw; the silicone slides onto it | tilt 30-45 deg, supports on the outer face, keep the groove clean |
| 11 | `tough_resin/jaw_right.stl` | **1** | tough | 69.5 × 23.0 × 43.0 | right rigid jaw | tilt 30-45 deg, supports on the outer face, keep the groove clean |
| 12 | `flex_resin/FLEX_left.stl` | **1** | Siraya Tech Tenacious Flex Black 70A | 81.0 × 18.4 × 34.9 | one-piece silicone: pad lattice + tall finger, left | UPRIGHT on its flat bottom, NO supports, rafts off |
| 13 | `flex_resin/FLEX_right.stl` | **1** | Siraya Tech Tenacious Flex Black 70A | 81.0 × 18.4 × 34.9 | one-piece silicone: pad lattice + tall finger, right | UPRIGHT on its flat bottom, NO supports, rafts off |

Total: about 249 ml of tough resin and 56 ml of Tenacious Flex, including supports.

## Order

1. `horn_test_disc` first: check it against your RDS3225 metal horn.
2. The rigid parts.
3. The two `FLEX_*` pieces in Tenacious Flex, upright, no supports.

## Fitting the silicone

Slide each `FLEX` piece onto its jaw **from the front**. The bead runs in the groove and stops at the closed end.

## Post-processing

- Tough resin: tap the **2.5 mm holes M3** and the **3.3 mm holes M4**.
- Tenacious Flex: 2–3 min wash (ethanol preferred), then cure 10–15 min under water. Don't over-cure.

## Hardware (not printed)

- 2 × DSServo RDS3225
- 4 × M3 + nuts (fixed shoulder to car)
- M4: 3 × M4×20 (arm pivots), 1 × M4×40 (gear-B axle)
- M3: 8 × M3×12 + nuts (servo ears), 8 × M3×8 (horns), 2 × M3×14 (crank to jaw), 4 × M3×12 (idler links)
- 6.0–6.8 V BEC rated at least 6 A, and an Arduino/ESP32 with `firmware/clamp_arm_v7/clamp_arm_v7.ino` (set `HAS_SWIVEL = false`)

## Prompt for the session that runs the printer

```
I have a resin (MSLA) 3D printer. Attached is print_kit_v7_no_swivel.zip with STL files and manifest.json.
1. Unzip it and read manifest.json (quantity, resin and orientation for each part).
2. Ask me for my printer, slicer and resin profiles, and confirm the build-plate size.
3. Put tough-resin parts and Tenacious Flex parts on SEPARATE plates, as few plates as fit. idler_link_x2 = print 2. Do not hollow anything.
4. Tough parts: tilt 30-45 deg and auto-support, with supports off gear teeth, bearing bores and the jaw grooves. FLEX parts: upright on the flat bottom, no supports, rafts off.
5. Slice, show me each plate and its print time, and only send to the printer after I confirm. Print horn_test_disc first as its own job.
```
