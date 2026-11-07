# Project Clamp v17 - Design A: with swivel (3 servos)

All 15 STL files are checked watertight. Units: mm.
Rigid parts: **Phrozen TR300**. Silicone parts: **Siraya Tech Tenacious Flex Black 70A**.
Slice them in your resin printer's slicer (Chitubox, Lychee or the printer's own) with your printer and resin profile. Do not hollow anything.

**Pick ONE gripper**: print `tough_resin/` plus EITHER `gripper_silicone/` (pads + long fingers, camera-readable squeeze) OR `gripper_teeth/` (rigid crab claws for 200 ml and 330 ml bottles, 44-66 mm, small things between the tips, no silicone). Both use the same head, knuckles and hardware.

| # | File | Resin | Size (mm) | What it is | Orientation |
|---|---|---|---|---|---|
| 1 | `tough_resin/fit_test.stl` | TR300 | 82.0 × 38.6 × 63.8 | PRINT FIRST - a fork gauge whose disc seats (55.6 mm apart) must take BOTH discs of a servo with the holes lining up, three 3x8x3 bearing pockets (1-3 notches = 8.05/8.15/8.25 mm; v17 uses 2 notches), and a block with a nut pocket + countersink | pre-oriented (x 90°, x 15°), 63.8 mm tall: import as is; supports under the crossbar and the block; none inside the bearing rings |
| 2 | `tough_resin/pedestal.stl` | TR300 | 58.6 × 67.6 × 74.6 | holds the swivel servo's far end in a windowed cup (1 x M3 set screw); 4 x countersunk M3 x 12 to the car | pre-oriented (y -90°, x 15°), 74.6 mm tall: import as is; keep supports out of the cup |
| 3 | `tough_resin/base.stl` | TR300 | 127.0 × 50.3 × 53.9 | shoulder: windowed cup for the lift servo (1 x M3 set screw) + clevis for the follower (S2). Swivel kit: bolted to the swivel servo's output disc (bottom) and centred on its top disc by a collar. Fixed kit: 4 x countersunk M3 x 12 to the car | pre-oriented (y -90°, x 15°), 53.9 mm tall: import as is; keep supports out of the cup and the S2 clevis |
| 4 | `tough_resin/arm.stl` | TR300 | 137.8 × 55.8 × 98.3 | main link, 120 mm between pivots, bent up 20 mm (53° knees) to clear the car: fork on BOTH lift-servo discs (each disc seats in a 20.4 x 1.5 mm recess; 4 x countersunk M3 x 8 through a hub ring), cross piece 15 mm in front of the servo for the wire, I-section beam with diamond windows, G1 boss with 2 x 3x8x3 bearings | pre-oriented (y 30°, x 15°), 98.3 mm tall: import as is; supports off the hub faces and the G1 pockets |
| 5 | `tough_resin/follower.stl` | TR300 | 120.2 × 44.5 × 73.4 | parallel link S2 -> G2, 120 mm, the same 20 mm bend as the arm (keeps the gripper level), I-section with diamond windows, 2 x 3x8x3 bearings in each end | pre-oriented (y 30°, x 15°), 73.4 mm tall: import as is; supports off the bearing pockets |
| 6 | `tough_resin/head.stl` | TR300 | 79.0 × 53.1 × 68.4 | gripper body: windowed cup for the grip servo (1 x M3 set screw), clevis for G1/G2, and a clevis for jaw_right: column with a nut slot above, an 8 mm support below braced by two gussets and a cross plate | pre-oriented (y -90°, x 20°), 68.4 mm tall: import as is; supports off the two small rings at jaw_right's pivot and out of the cup |
| 7 | `gripper_silicone/jaw_left.stl` | TR300 | 92.9 × 50.7 × 69.6 | SILICONE GRIPPER - left claw: knuckle bolted to the grip servo's output disc (4 x countersunk M3 x 12 from below), blade for the silicone | pre-oriented (x 30°), 69.6 mm tall: import as is; supports on the outer face; keep the teeth and the blade groove clean |
| 8 | `gripper_silicone/jaw_right.stl` | TR300 | 94.3 × 50.4 × 69.4 | SILICONE GRIPPER - right claw: one 3x8x3 bearing in the bottom, one in the top of the knuckle (countersunk M3 x 25 up through the head's support into the column's nut) | pre-oriented (x -30°), 69.4 mm tall: import as is; supports on the outer face, none in the bearing pockets or on the teeth |
| 9 | `gripper_silicone/FLEX_left.stl` | Tenacious Flex | 98.0 × 18.4 × 34.9 | SILICONE GRIPPER - one-piece silicone pad + 55 mm finger, left (Tenacious Flex) | UPRIGHT on its flat bottom, NO supports, rafts off |
| 10 | `gripper_silicone/FLEX_right.stl` | Tenacious Flex | 98.0 × 18.4 × 34.9 | SILICONE GRIPPER - one-piece silicone pad + 55 mm finger, right (Tenacious Flex) | UPRIGHT on its flat bottom, NO supports, rafts off |
| 11 | `gripper_teeth/jaw_left.stl` | TR300 | 69.7 × 41.9 × 81.7 | CRAB CLAW - left: a light hollow curved finger (toothed wall + windowed skins); the teeth inside form a 90° V that centres any bottle from 44 to 66 mm (200 ml and 330 ml), and the pointed tips meet to pinch small things; knuckle bolts to the grip servo's output disc (4 x countersunk M3 x 12 from below) | pre-oriented (y 45°), 81.7 mm tall: import as is; supports on the outer face; keep the teeth clean |
| 12 | `gripper_teeth/jaw_right.stl` | TR300 | 70.7 × 41.6 × 82.7 | CRAB CLAW - right, mirror of the left: one 3x8x3 bearing in the bottom, one in the top of the knuckle (countersunk M3 x 25 up through the head's support into the column's nut) | pre-oriented (y 45°), 82.7 mm tall: import as is; supports on the outer face, none in the bearing pockets or on the teeth |
| 13 | `gripper_silicone/jaw_left_spline.stl` | TR300 | 92.9 × 50.7 × 69.6 | OPTION - left claw that fits straight onto the grip servo's 25-tooth output shaft (no metal disc): print it INSTEAD of jaw_left. 1 x countersunk M3 x 12 from below into the shaft | pre-oriented (x 30°), 69.6 mm tall: import as is; supports on the outer face; none inside the spline socket |
| 14 | `gripper_teeth/jaw_left_spline.stl` | TR300 | 69.7 × 41.9 × 82.5 | OPTION - crab claw that fits straight onto the grip servo's 25-tooth output shaft (no metal disc): print it INSTEAD of jaw_left. 1 x countersunk M3 x 12 from below into the shaft | pre-oriented (y 45°), 82.5 mm tall: import as is; supports on the outer face; none inside the spline socket |
| 15 | `tough_resin/spline_test.stl` | TR300 | 38.0 × 13.7 × 10.7 | OPTION - print first if you use a jaw_left_spline: three 25-tooth sockets (1-3 notches = 0.00 / 0.05 / 0.10 mm looser); the claws use 2 notches | pre-oriented (x 20°), 10.7 mm tall: import as is; supports under the bar only; none inside the sockets |

One of each. Resin including supports: silicone gripper build about 158 ml TR300 + 55 ml Tenacious Flex; toothed clamp build about 134 ml TR300 and no silicone.

## 1. Fit test and shrinkage calibration first (15 minutes)

Phrozen doesn't publish a shrinkage figure for TR300, so measure your own. Print `fit_test` exactly as the parts will be printed (as oriented in the file, same layer height, wash and 15 min dry cure), then check it with calipers:

- **Shrinkage, X/Y:** crossbar back face to the end of the block is drawn **62.00 mm**. If you measure M, set the slicer's X and Y scale to 62.00 / M × 100 %.
- **Shrinkage, Z:** the outside of the two gauge pads is drawn **59.60 mm**. If you measure M, set Z scale = 59.60 / M × 100 %.
- **Disc gauge:** built like the real forks: each pad has a 20.4 x 1.5 mm disc seat, and the seats are 55.60 mm apart (your measured disc span). Put both discs on a servo and slide the gauge over them: both discs must drop into the seats with the 4 holes lining up. Try an M3 × 8 in a hole: the head sits flush in the cone.
- **Bearing pockets** (1-3 notches = 8.05 / 8.15 / 8.25 mm): the parts use the **2-notch** pocket. Push a 3×8×3 into each with a flat screwdriver handle and note the one that is a firm push.
- **Nut pockets** (1-3 dimples = 5.6 / 5.7 / 5.8 mm across flats): the parts use **5.7**. A nut must drop in and stay.
- **M3 holes** (1-3 dimples = 3.3 / 3.4 / 3.5 mm): the parts use **3.4**. An M3 screw must slide through.

If everything matches the drawn sizes, print the kit at 100 %. If not, the calculator in the assembly guide (`viewer/assembly_v17.html`) turns your measurements into slicer scales and pocket sizes, plus a one-line note you can send to have the kit re-exported.

## Option: left claw straight on the servo's teeth (no metal disc)

`jaw_left_spline.stl` (in both gripper folders) is the same left claw with the metal disc built in: a 20 x 4 mm hub with a 25-tooth socket that fits straight onto the grip servo's output shaft. Print it **instead of** `jaw_left.stl` if you'd rather not use the disc.

- **Fit:** the RDS3225 output is a standard 25-tooth servo spline (5.9-6.0 mm over the teeth). First print `spline_test` and push each socket onto the bare shaft. The claw uses the 2-notch socket; if the 1- or 3-notch one fits better, tell me and I'll re-export the claw with that size.
- **Height:** the hub's top face sits on the same shoulder of the shaft as the disc did, so the claw is at the same height and meshes with jaw_right exactly as before.
- **Fitting:** take both discs off the grip servo, centre it (1500 µs), and push the claw on at the tooth nearest to straight ahead. Fix it with 1 × countersunk M3 × 12 from below into the shaft's own screw hole (it replaces the 4 × M3 × 12 into the disc), then trim `GRIP_ZERO_US` in the firmware.
- **Other side:** the stub on top of the grip servo stays free; nothing in the head touches it.

## 2. Print

**The STLs are pre-oriented for a resin printer:** tilted, with every blind pocket opening upward (no suction cups), lowest point at z = 0. Import them without rotating, add auto supports (medium), and follow the support note in the table. The two `FLEX_*` pieces go on their own plate (upright, no supports).

## Measurements and fits

| Interface | Printed | Takes | Note |
|---|---|---|---|
| Bearing pocket | Ø8.15 x 3.0 deep, 0.4 mm lead-in | 3x8x3 bearing, Ø8.00 x 3 | light press; fit_test 1-3 notches = 8.05 / 8.15 / 8.25 |
| Bore between bearings | Ø6.6 | outer ring ID ~6.7 | clears the shields, stops the outer rings |
| Inner-ring rings | Ø4.2 x 0.2 high | inner ring ~Ø4.4-5 | press only the inner ring |
| Side gap at every pivot | 0.2 mm |  | moving part never rubs the cheek |
| M3 clearance hole | Ø3.4 | M3 screw Ø3.0 | fit_test rows: 3.3 / 3.4 / 3.5 |
| Countersink | Ø6.3 top, 90° | flat head Ø5.5-6.0 | head sits flush |
| Nut pocket | 5.7 across flats x 2.6 deep | M3 nut 5.5 AF x 2.4 | fit_test rows: 5.6 / 5.7 / 5.8 |
| Servo cup | 40.4 x 20.4 | RDS3225 case 40 x 20 | 0.2 mm per side |
| Gear mesh | teeth 0.25 thin, centres +0.3 |  | about 0.7 mm backlash |
| Disc seat in each fork plate | Ø20.4 x 1.5 deep, floors 55.60 apart | servo disc Ø20 x 4, outer faces 55.6 apart | disc seats in the plate; fork inside 52.6 |
| Hub under the disc screws | 4.6 mm under the head | M3 x 8 flat head | tip 3.4 mm into the 4 mm disc |

## 3. Assembly

1. **Bearings:** press one 3×8×3 into each side of every boss: both ends of the follower and the arm's G1 boss (each boss takes 2), and jaw_right (one into the bottom of the knuckle, one into the top). Push them in straight against the shoulder with a flat screwdriver handle; a drop of CA glue if one is loose.
2. **Centre every servo** (1500 µs), then fit both discs on each one with their centre screws.
3. **Swivel:** screw the pedestal to the car first (4 × M3 × 12, nuts under the car). The swivel servo goes in **output disc down**. Set the base over it: its collar drops onto the top (idler) disc, its bottom arm sits under the output disc. Screw the bottom arm to the output disc from below (4 × M3 × 8), base pointing forward. Then slide the servo's far end into the pedestal's cup and tighten its set screw. The top disc needs no screws: the collar centres it and the bottom disc carries the turning.
4. **Lift servo:** slide its far end into the base's cup and tighten the set screw. Screw the arm's two plates to the two discs with the arm horizontal: each disc drops into the 20.4 mm recess on the inside of its plate, then 4 × M3 × 8 through the hub ring.
5. **Follower:** drop a nut into the hex pocket on the S2 cheek, then push an M3 × 20 through the cone on the other cheek and the follower's bearings, and tighten into the nut. Snug: the bearings turn, the screw doesn't.
6. **Head:** slide the grip servo's far end into the head's cup (shaft down) and tighten its set screw. jaw_right: drop a nut into the slot in the head's column, hold jaw_right between the column and the head's thick support, then push an M3 × 25 up through the support, both bearings and the column, and tighten into the nut. jaw_left: line it up mirror-image to jaw_right (pads parallel, about 65 mm apart) and screw it to the output disc with 4 × M3 × 12 from below.
7. **Head onto the arm:** nuts in the hex pockets, then M3 × 20 through the head's G1 cheeks and the arm's bearings, and through the G2 cheeks and the follower's bearings, nuts.
8. **Silicone gripper only:** slide each `FLEX` piece onto its claw's blade **from the front**. The toothed clamp needs nothing more.

The 3D assembly guide (`viewer/assembly_v17.html`) shows every one of these steps with each screw, nut and bearing in place.

## Post-processing

- **TR300:** wash, remove supports, clear every hole, the bearing pockets and the gear teeth with a pick, then cure 15 min dry, no heat.
- **Claws / jaws:** after curing, rock them through their full range by hand a few times. They should swing freely with a little play: the teeth are cut 0.25 mm thin each and the knuckles sit 0.3 mm further apart than a tight mesh.
- **Tenacious Flex:** 2–3 min wash (ethanol preferred), then cure 10–15 min under water. Don't over-cure.

## Hardware (not printed)

- 3 × DSServo RDS3225, each with its two round metal discs (output disc on the spline, idler disc on the other side)
- **Everything else comes from ONE online shop: [Voltaat](https://www.voltaat.com), Doha (delivers in Qatar). About QAR 34 + delivery:**
  - 8 × [Ball Bearing 3×8×3 mm](https://www.voltaat.com/products/3x8x3-ball-bearing) (VT-1666), QAR 3 each.
  - 3 × [M3 Stainless Steel Phillips Flat Head Screws – 5 Pcs, **8 mm**](https://www.voltaat.com/products/m3-stainless-steel-phillips-flat-head-screws-5-pcs?variant=48690528158013) (VT-4025), QAR 1 per pack.
  - 2 × the same, **12 mm** ([variant](https://www.voltaat.com/products/m3-stainless-steel-phillips-flat-head-screws-5-pcs?variant=48690528190781), VT-4026).
  - 1 × the same, **20 mm** ([variant](https://www.voltaat.com/products/m3-stainless-steel-phillips-flat-head-screws-5-pcs?variant=48690528256317), VT-4028).
  - 1 × the same, **25 mm** ([variant](https://www.voltaat.com/products/m3-stainless-steel-phillips-flat-head-screws-5-pcs?variant=51415734583613), VT-4524).
  - 3 × [Hex Nuts Kit – 5 Pcs, **M3**](https://www.voltaat.com/products/m2-m3-m4-nut-5-pcs?variant=39571347964006) (VT-1327), QAR 1 per pack.
- **No washers, no other screw type.** Every screw is a countersunk (flat-head) M3; every head sits in a printed cone and every nut in a printed hex pocket. No screw head or nut ever touches a bearing: printed rings press the bearings' inner rings.
- **Tool from [Al Annabi Electronics](https://alannabi.qa) (Salwa Road, Doha):** a long Phillips #1, e.g. the [Stanley Phillips screwdriver PH1 × 150 mm](https://alannabi.qa/product/stanley-powerful-phillips-screwdriver-ph1x150mm/), QR 16. Its long shaft reaches the car screws next to the servo cup. Also pliers to hold a nut. (Al Annabi has no ball bearings or loose M3 screws, and its M3–M6 screw-and-washer kit is out of stock, so the hardware comes from Voltaat.)
- **Screws** (27) **and nuts** (11) by job:
  - 12 × M3 × 8: printed parts to the servo discs, 4 per disc (both lift discs and the swivel servo's bottom (output) disc). Each part has 4 holes; they line up with 4 alternate holes of the disc.
  - 4 × M3 × 12: jaw_left to the grip servo's output disc, from below.
  - 3 × M3 × 20 + 3 nuts: the hinges S2, G1, G2. The head sits flush in the cone on one cheek; the nut drops into the hex pocket on the other cheek.
  - 1 × M3 × 25 + 1 nut: jaw_right. Up from below through the head's thick support and jaw_right's bearings into a nut in the slot in the head's column.
  - 3 × M3 × 8 + 3 nuts: one set screw per servo cup (nut in the slot, screw presses on the case). Snug, not tight.
  - 4 × M3 × 12 + 4 nuts: the pedestal to the car (heads in the floor's cones, nuts under the car).
- From the servo box: each disc's own centre screw.
- Optional: a little PTFE dry lube or silicone grease on the claw teeth.
- 6.0–6.8 V BEC rated at least 8 A; Arduino/ESP32 with `firmware/clamp_arm_v17/clamp_arm_v17.ino` (set `HAS_SWIVEL = true`, and `TEETH = true` if you fit the toothed clamp; then `D 59` closes on a 330 ml bottle and `D 48` on a 200 ml bottle)

## Prompt for the session that runs the printer

```
I have a resin (MSLA) 3D printer. Attached is print_kit_v17_with_swivel.zip with STL files and manifest.json.
1. Unzip it and read manifest.json (resin and orientation for each part; one of each).
2. Ask me for my printer, slicer and resin profiles (TR300 for tough_resin/, Tenacious Flex 70A for flex_resin/), and confirm the build-plate size.
3. First job: fit_test only, on 3-5 mm supports. Wait for my result before the rest.
4. Print tough_resin/ plus the gripper folder I choose. TR300 parts and FLEX parts go on SEPARATE plates, as few plates as fit. Do not hollow anything.
5. Tough parts are pre-oriented: keep their orientation and auto-support (medium), with supports off gear teeth, bearing pockets, disc faces and the jaw grooves. Apply the X/Y and Z scale I give you from the fit test. FLEX parts: upright on the flat bottom, no supports, rafts off.
6. Slice, show me each plate and its print time, and only send to the printer after I confirm.
```
