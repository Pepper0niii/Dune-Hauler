# Project Clamp v16 - Design A: with swivel (3 servos)

All 12 STL files are checked watertight. Units: mm.
Rigid parts: **Phrozen TR300**. Silicone parts: **Siraya Tech Tenacious Flex Black 70A**.
Slice them in your resin printer's slicer (Chitubox, Lychee or the printer's own) with your printer and resin profile. Do not hollow anything.

**Pick ONE gripper**: print `tough_resin/` plus EITHER `gripper_silicone/` (pads + long fingers, camera-readable squeeze) OR `gripper_teeth/` (simple rigid toothed bottle clamp, no silicone). Both use the same head, knuckles and hardware.

| # | File | Resin | Size (mm) | What it is | Orientation |
|---|---|---|---|---|---|
| 1 | `tough_resin/fit_test.stl` | TR300 | 69.0 × 56.6 × 22.0 | PRINT FIRST - a fork gauge that must sit flat on BOTH discs of a servo with the holes lining up, three 3x8x3 bearing pockets (1-3 notches = 8.05/8.15/8.25 mm; v16 uses 2 notches), and a block with a nut pocket + countersink | fork pads flat on the plate, on 3-5 mm supports |
| 2 | `tough_resin/pedestal.stl` | TR300 | 66.0 × 56.0 × 57.0 | holds the swivel servo's far end in a windowed cup (1 x M3 set screw); 4 x countersunk M3 x 12 to the car | floor down, tilt 10-15 deg |
| 3 | `tough_resin/base.stl` | TR300 | 49.0 × 46.0 × 123.4 | shoulder: windowed cup for the lift servo (1 x M3 set screw) + clevis for the follower (S2). Swivel kit: bolted to the swivel servo's output disc (bottom) and centred on its top disc by a collar. Fixed kit: 4 x countersunk M3 x 12 to the car | floor down, tilt 10-15 deg, keep supports out of the cup and the clevis |
| 4 | `tough_resin/arm.stl` | TR300 | 118.5 × 24.0 × 61.6 | main link: fork on BOTH lift-servo discs (4 x countersunk M3 x 8 each, in a hub ring) -> I-section beam with diamond windows -> G1 boss with 2 x 3x8x3 bearings | lying flat as exported, tilt 15 deg |
| 5 | `tough_resin/follower.stl` | TR300 | 113.0 × 13.0 × 10.0 | parallel link S2 -> G2 (keeps the gripper level), I-section with diamond windows, 2 x 3x8x3 bearings in each end | lying flat as exported |
| 6 | `tough_resin/head.stl` | TR300 | 64.0 × 53.1 × 75.0 | gripper body: windowed cup for the grip servo (1 x M3 set screw), clevis for G1/G2, and a clevis for jaw_right (column with a nut slot above, thin lower arm below) | cup opening up, tilt 15-30 deg; keep supports off the two small rings at jaw_right's pivot |
| 7 | `gripper_silicone/jaw_left.stl` | TR300 | 92.9 × 56.8 × 51.5 | SILICONE GRIPPER - left claw: knuckle bolted to the grip servo's output disc (4 x countersunk M3 x 12 from below), blade for the silicone | knuckle up, tilt 30 deg, supports on the outer face; keep teeth and the blade groove clean |
| 8 | `gripper_silicone/jaw_right.stl` | TR300 | 94.3 × 56.5 × 51.5 | SILICONE GRIPPER - right claw: one 3x8x3 bearing in the bottom, one in the top of the knuckle (countersunk M3 x 20 up through the head's lower arm into the column's nut) | knuckle up, tilt 30 deg, supports on the outer face, none in the bearing pockets |
| 9 | `gripper_silicone/FLEX_left.stl` | Tenacious Flex | 98.0 × 18.4 × 34.9 | SILICONE GRIPPER - one-piece silicone pad + 55 mm finger, left (Tenacious Flex) | UPRIGHT on its flat bottom, NO supports, rafts off |
| 10 | `gripper_silicone/FLEX_right.stl` | Tenacious Flex | 98.0 × 18.4 × 34.9 | SILICONE GRIPPER - one-piece silicone pad + 55 mm finger, right (Tenacious Flex) | UPRIGHT on its flat bottom, NO supports, rafts off |
| 11 | `gripper_teeth/jaw_left.stl` | TR300 | 101.7 × 39.4 × 42.0 | TOOTHED CLAMP - left jaw: two toothed C-rings for a 65 mm bottle, front tip pinches small things; knuckle bolts to the grip servo's output disc (4 x countersunk M3 x 12 from below) | knuckle up, tilt 30 deg, supports on the outer face; keep the teeth clean |
| 12 | `gripper_teeth/jaw_right.stl` | TR300 | 103.1 × 39.1 × 42.0 | TOOTHED CLAMP - right jaw: one 3x8x3 bearing in the bottom, one in the top of the knuckle (countersunk M3 x 20 up through the head's lower arm into the column's nut) | knuckle up, tilt 30 deg, supports on the outer face, none in the bearing pockets |

One of each. Resin including supports: silicone gripper build about 144 ml TR300 + 55 ml Tenacious Flex; toothed clamp build about 121 ml TR300 and no silicone.

## 1. Fit test first (15 minutes)

Print `fit_test`, wash and cure it like the real parts, then:

- **Nut pocket and countersink** (the small block): an M3 nut must drop into the hex pocket and stay, and a countersunk M3 head must sit flush in the cone. If the nut is loose, glue it in when you assemble; if it won't go in, file the pocket.
- **Disc gauge:** put both discs on a servo and slide the gauge over it. Both pads must sit flat on both discs with the holes lining up. If the gap is wrong or the holes don't line up, measure your discs (outer face to outer face, and the hole circle) and set `DISC_FACE` and `DISC_HOLE_R` at the top of `cad/clamp_arm_v13.py` (v16 uses them), then run `python cad/clamp_arm_v16.py`. The 4 gauge holes have the same cones as the parts: try an M3 × 8.
- **Bearing pockets:** push a 3×8×3 into each. v16 is drawn for the **2-notch** pocket (8.15 mm). If that one is too loose or too tight, set `BRG_D` at the top of `cad/clamp_arm_v16.py` to the one that is a firm push.

## 2. Print

The TR300 parts, then the two `FLEX_*` pieces on their own plate (upright, no supports).

## 3. Assembly

1. **Bearings:** press one 3×8×3 into each side of every boss: both ends of the follower and the arm's G1 boss (each boss takes 2), and jaw_right (one into the bottom of the knuckle, one into the top). Push them in straight against the shoulder with a flat screwdriver handle; a drop of CA glue if one is loose.
2. **Centre every servo** (1500 µs), then fit both discs on each one with their centre screws.
3. **Swivel:** screw the pedestal to the car first (4 × M3 × 12, nuts under the car). The swivel servo goes in **output disc down**. Set the base over it: its collar drops onto the top (idler) disc, its bottom arm sits under the output disc. Screw the bottom arm to the output disc from below (4 × M3 × 8), base pointing forward. Then slide the servo's far end into the pedestal's cup and tighten its set screw. The top disc needs no screws: the collar centres it and the bottom disc carries the turning.
4. **Lift servo:** slide its far end into the base's cup and tighten the set screw. Screw the arm's two plates to the two discs (4 × M3 × 8 each, into the hub rings) with the arm horizontal.
5. **Follower:** drop a nut into the hex pocket on the S2 cheek, then push an M3 × 20 through the cone on the other cheek and the follower's bearings, and tighten into the nut. Snug: the bearings turn, the screw doesn't.
6. **Head:** slide the grip servo's far end into the head's cup (shaft down) and tighten its set screw. jaw_right: drop a nut into the slot in the head's column, hold jaw_right between the column and the head's thin lower arm, then push an M3 × 20 up through the lower arm, both bearings and the column, and tighten into the nut. jaw_left: line it up mirror-image to jaw_right (pads parallel, about 65 mm apart) and screw it to the output disc with 4 × M3 × 12 from below.
7. **Head onto the arm:** nuts in the hex pockets, then M3 × 20 through the head's G1 cheeks and the arm's bearings, and through the G2 cheeks and the follower's bearings, nuts.
8. **Silicone gripper only:** slide each `FLEX` piece onto its claw's blade **from the front**. The toothed clamp needs nothing more.

## Post-processing

- **TR300:** wash, remove supports, clear every hole, the bearing pockets and the gear teeth with a pick, then cure 15 min dry, no heat.
- **Claws / jaws:** after curing, rock them through their full range by hand a few times. They should swing freely with a little play: the teeth are cut 0.25 mm thin each and the knuckles sit 0.3 mm further apart than a tight mesh.
- **Tenacious Flex:** 2–3 min wash (ethanol preferred), then cure 10–15 min under water. Don't over-cure.

## Hardware (not printed)

- 3 × DSServo RDS3225, each with its two round metal discs (output disc on the spline, idler disc on the other side)
- **Everything else comes from ONE online shop: [Voltaat](https://www.voltaat.com), Doha (delivers in Qatar). About QAR 33 + delivery:**
  - 8 × [Ball Bearing 3×8×3 mm](https://www.voltaat.com/products/3x8x3-ball-bearing) (VT-1666), QAR 3 each.
  - 3 × [M3 Stainless Steel Phillips Flat Head Screws – 5 Pcs, **8 mm**](https://www.voltaat.com/products/m3-stainless-steel-phillips-flat-head-screws-5-pcs?variant=48690528158013) (VT-4025), QAR 1 per pack.
  - 2 × the same, **12 mm** ([variant](https://www.voltaat.com/products/m3-stainless-steel-phillips-flat-head-screws-5-pcs?variant=48690528190781), VT-4026).
  - 1 × the same, **20 mm** ([variant](https://www.voltaat.com/products/m3-stainless-steel-phillips-flat-head-screws-5-pcs?variant=48690528256317), VT-4028).
  - 3 × [Hex Nuts Kit – 5 Pcs, **M3**](https://www.voltaat.com/products/m2-m3-m4-nut-5-pcs?variant=39571347964006) (VT-1327), QAR 1 per pack.
- **No washers, no other screw type.** Every screw is a countersunk (flat-head) M3; every head sits in a printed cone and every nut in a printed hex pocket. No screw head or nut ever touches a bearing: printed rings press the bearings' inner rings.
- **Tool from [Al Annabi Electronics](https://alannabi.qa) (Salwa Road, Doha):** a long Phillips #1, e.g. the [Stanley Phillips screwdriver PH1 × 150 mm](https://alannabi.qa/product/stanley-powerful-phillips-screwdriver-ph1x150mm/), QR 16. Its long shaft reaches the car screws next to the servo cup. Also pliers to hold a nut. (Al Annabi has no ball bearings or loose M3 screws, and its M3–M6 screw-and-washer kit is out of stock, so the hardware comes from Voltaat.)
- **Screws** (27) **and nuts** (11) by job:
  - 12 × M3 × 8: printed parts to the servo discs, 4 per disc (both lift discs and the swivel servo's bottom (output) disc). Each part has 4 holes; they line up with 4 alternate holes of the disc.
  - 4 × M3 × 12: jaw_left to the grip servo's output disc, from below.
  - 3 × M3 × 20 + 3 nuts: the hinges S2, G1, G2. The head sits flush in the cone on one cheek; the nut drops into the hex pocket on the other cheek.
  - 1 × M3 × 20 + 1 nut: jaw_right. Up from below through the head's lower arm and jaw_right's bearings into a nut in the slot in the head's column.
  - 3 × M3 × 8 + 3 nuts: one set screw per servo cup (nut in the slot, screw presses on the case). Snug, not tight.
  - 4 × M3 × 12 + 4 nuts: the pedestal to the car (heads in the floor's cones, nuts under the car).
- From the servo box: each disc's own centre screw.
- Optional: a little PTFE dry lube or silicone grease on the claw teeth.
- 6.0–6.8 V BEC rated at least 8 A; Arduino/ESP32 with `firmware/clamp_arm_v16/clamp_arm_v16.ino` (set `HAS_SWIVEL = true`, and `TEETH = true` if you fit the toothed clamp)

## Prompt for the session that runs the printer

```
I have a resin (MSLA) 3D printer. Attached is print_kit_v16_with_swivel.zip with STL files and manifest.json.
1. Unzip it and read manifest.json (resin and orientation for each part; one of each).
2. Ask me for my printer, slicer and resin profiles (TR300 for tough_resin/, Tenacious Flex 70A for flex_resin/), and confirm the build-plate size.
3. First job: fit_test only, on 3-5 mm supports. Wait for my result before the rest.
4. Print tough_resin/ plus the gripper folder I choose. TR300 parts and FLEX parts go on SEPARATE plates, as few plates as fit. Do not hollow anything.
5. Tough parts: orient as manifest.json says and auto-support, with supports off gear teeth, bearing pockets, disc faces and the jaw grooves. FLEX parts: upright on the flat bottom, no supports, rafts off.
6. Slice, show me each plate and its print time, and only send to the printer after I confirm.
```
