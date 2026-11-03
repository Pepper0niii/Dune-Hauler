# Project Clamp v4 - print kit

Everything to print for the v4 arm. All 16 STL files are checked watertight. Units: mm.

STL is the universal input. Your resin printer needs these **sliced** in its slicer (Chitubox, Lychee or the printer's own),
using your printer and resin profile. Slicing makes the .ctb / .goo / .pwmx file the printer reads.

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
| 13 | `tough_resin/finger_left.stl` | **1** | tough | 114.5 × 23.0 × 43.0 | left finger: blade + 40 mm thin finger core | tilt 30-45 deg, supports on the outer face only |
| 14 | `tough_resin/finger_right.stl` | **1** | tough | 114.5 × 23.0 × 43.0 | right finger | tilt 30-45 deg, supports on the outer face only |
| 15 | `flex_resin/FLEX_left.stl` | **1** | Siraya Tech Tenacious Flex Black 70A | 95.2 × 18.4 × 34.9 | one-piece silicone pad + finger, left | UPRIGHT on its flat bottom, NO supports, rafts off |
| 16 | `flex_resin/FLEX_right.stl` | **1** | Siraya Tech Tenacious Flex Black 70A | 95.2 × 18.4 × 34.9 | one-piece silicone pad + finger, right | UPRIGHT on its flat bottom, NO supports, rafts off |

Total: 17 tough-resin pieces (about 313 cm³ of parts, roughly 391 ml of resin with supports) and
2 Tenacious Flex pieces (about 45 cm³, roughly 57 ml).

Longest parts: `main_link` is 127 mm, `follower_link` 118 mm and each finger 114.5 mm. On a small plate, angle them diagonally.

## Order

1. `horn_test_disc`: check it against your RDS3225 metal horn before printing the rest. If the holes don't line up, the horn pattern in `cad/clamp_arm.py` (`HORN_PCD`, `HORN_N`) needs changing and the parts with horn holes must be re-exported.
2. The rigid parts, in any order. Gears go flat, with supports kept off the teeth.
3. The two `FLEX_*` pieces last, in Tenacious Flex, after swapping the vat.

## Post-processing

- **Tough resin:** wash and cure per your resin. Then tap the **2.5 mm holes with an M3 tap** and the **3.3 mm holes with an M4 tap**. Press-fit the two 608ZZ bearings into the pedestal.
- **Tenacious Flex:** short wash, 2–3 min (ethanol preferred). Dry, then cure 10–15 min **under water**. Don't over-cure, or it gets stiff.

## Hardware (not printed)

- 3 × DSServo RDS3225 (270° version recommended for the swivel)
- 2 × 608ZZ bearings, 1 × M8×60 bolt, M8 nylock nut, 2 washers
- M4: 3 × M4×20 (arm pivots), 1 × M4×40 (gear-B axle), 4 × M4 + nuts to mount the pedestal on the car
- M3: 12 × M3×12 + nuts (servo ears), 12 × M3×8 (horns), 2 × M3×14 (crank to finger), 4 × M3×12 (idler links)
- 6.0–6.8 V BEC rated at least 8 A, and an Arduino/ESP32 (`firmware/clamp_arm_v4/clamp_arm_v4.ino`)

## Prompt for the session that runs the printer

```
I have a resin (MSLA) 3D printer. Attached is print_kit_v4.zip with STL files and manifest.json.
1. Unzip it and read manifest.json (quantity, resin type and orientation for each part).
2. Tell me which printer, slicer and resin profiles you need from me, and confirm the build-plate size.
3. Arrange the parts onto as few plates as fit: tough-resin parts and Tenacious Flex parts on SEPARATE plates.
   Respect quantities (idler_link_x2 = print 2). Do not hollow anything.
4. Tough parts: tilt 30-45 deg and auto-support, with supports off gear teeth, bearing bores and slots.
   FLEX_left/FLEX_right: upright on their flat bottom, no supports, rafts off.
5. Slice with my printer and resin profile, show me each plate and its print time, and only send to the printer after I confirm.
6. Print horn_test_disc first as its own quick job.
```
