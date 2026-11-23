# Project Clamp v20 - Design A: with swivel (3 servos)

All 12 STL files are checked watertight. Units: mm.
Rigid parts: **Phrozen TR300**. Silicone parts: **Siraya Tech Tenacious Flex Black 70A**.
Slice them in your resin printer's slicer (Chitubox, Lychee or the printer's own) with your printer and resin profile. Do not hollow anything.

**Pick ONE gripper**: print `tough_resin/` plus EITHER `gripper_silicone/` (pads + long fingers, camera-readable squeeze) OR `gripper_teeth/` (rigid crab claws for 200 ml and 330 ml bottles, 44-66 mm, small things between the tips, no silicone). Both use the same head, knuckles and hardware.

| # | File | Resin | Size (mm) | What it is | Orientation |
|---|---|---|---|---|---|
| 1 | `tough_resin/fit_test.stl` | TR300 | 106.0 × 38.5 × 63.2 | OPTIONAL (not needed if your printing is already accurate) - a fork gauge whose flat pads (inside faces 52.0 mm apart, your measured servo + discs) must slide over BOTH discs of a servo with the holes lining up (Ø2.6 holes for the servo's 2 x 7 screws), three 3x8x3 bearing pockets (1-3 notches = 8.05/8.15/8.25 mm; v18.1 uses 2 notches), and a block with a nut pocket + countersink The half ring at the far end is a SCREW DEPTH GAUGE: five holes on the disc's 14 mm circle with 2.6 / 3.0 / 3.3 / 3.6 / 4.0 mm of plastic under the head; sit it flat on a real disc and drive the servo's own 2 x 7 screws to find the right depth. | pre-oriented (x 90°, x 15°), 63.2 mm tall: import as is; supports under the crossbar and the block; none inside the bearing rings |
| 2 | `tough_resin/pedestal.stl` | TR300 | 57.8 × 67.6 × 74.6 | holds the swivel servo in a housing that wraps its whole case (back wall, side walls, and a plate over each disc face with a slot for the boss; 1 x M3 set screw); 4 x countersunk M3 x 12 to the car | pre-oriented (y -90°, x 15°), 74.6 mm tall: import as is; keep supports out of the cup |
| 3 | `tough_resin/base.stl` | TR300 | 123.7 × 56.4 × 60.8 | shoulder: housing for the lift servo (wraps its whole case; the wire leaves through the slot on the +y plate and the open front; 1 x M3 set screw) + clevis for the follower (S2) + a bumper block under the front-bottom corner (the printed stop at +29 deg). Swivel kit: bolted to the swivel servo's output disc (bottom) with 4 of the servo's own 2 x 7 screws (3.3 mm of plastic under each head). Fixed kit: 4 x countersunk M3 x 12 to the car, the front two through Ø7 holes in the lift housing's walls | pre-oriented (y -90°, x 15°), 60.8 mm tall: import as is; keep supports out of the cup and the S2 clevis |
| 4 | `tough_resin/arm.stl` | TR300 | 138.1 × 56.1 × 98.3 | main link, 120 mm between pivots, bent up 24 mm with every corner rounded (24 mm radius, no sharp knees), 23 mm deep in the middle (v19: 16), 8 mm flanges: fork on BOTH lift-servo discs (plates sit flat on the discs, inside faces 52.0 mm apart; 4 countersunk M3 x 8 through each hub ring into the METAL disc's M3 threads, heads flush in countersinks), G1 pivot boss with 2 bearings | pre-oriented (y 30°, x 15°), 98.3 mm tall: import as is; supports off the hub faces and the G1 pockets |
| 5 | `tough_resin/follower.stl` | TR300 | 120.2 × 43.2 × 73.4 | parallel link S2 -> G2, 120 mm, bent up 20 mm with rounded corners (the arm is 24; the two stay parallel so the gripper stays level), 18.5 mm deep in the middle (v19: 11), slim near the base where it meets the bumper stop, I-section with 7 mm flanges, 2 x 3x8x3 bearings in each end | pre-oriented (y 30°, x 15°), 73.4 mm tall: import as is; supports off the bearing pockets |
| 6 | `tough_resin/head.stl` | TR300 | 75.9 × 62.4 × 72.5 | gripper body, one rigid C frame: housing for the grip servo (wraps its whole case, 1 x M3 set screw), clevis for G1/G2, a tall back plate tying the housing to a top bridge and an 8 mm bottom plate (5 mm lower than v19, under the 16 mm gears), and the column (nut slot, with a rib to the back plate) + bottom plate that hold jaw_right's axle at both ends (M3 x 35 from below; 30 also fits); two M3 x 12 stop pins (screws up from below into nuts in the bottom plate) and five holes in the plate under jaw_left so a screwdriver reaches its disc screws | pre-oriented (y -90°, x 20°), 72.5 mm tall: import as is; supports off the two small rings at jaw_right's pivot and out of the cup |
| 7 | `gripper_silicone/jaw_left.stl` | TR300 | 95.2 × 54.8 × 69.7 | SILICONE GRIPPER - left claw: knuckle bolted to the grip servo's METAL output disc with 4 countersunk M3 x 8 (from below, into the disc's M3 threads), blade for the silicone Gear teeth 16 mm wide (v19: 11; 12 teeth, module 2, 25°, axes 24.3 mm apart); an arc slot rides on an M3 stop pin in the head's bottom plate: the open/close stop. | pre-oriented (x 30°), 69.7 mm tall: import as is; supports on the outer face; keep the teeth and the blade groove clean |
| 8 | `gripper_silicone/jaw_right.stl` | TR300 | 95.2 × 54.4 × 69.4 | SILICONE GRIPPER - right claw: one 3x8x3 bearing in the bottom, one in the top of the knuckle (countersunk M3 x 35 up through the head's bottom plate into the column's nut) Gear teeth 16 mm wide (v19: 11; 12 teeth, module 2, 25°, axes 24.3 mm apart); an arc slot rides on an M3 stop pin in the head's bottom plate: the open/close stop. | pre-oriented (x -30°), 69.4 mm tall: import as is; supports on the outer face, none in the bearing pockets or on the teeth |
| 9 | `gripper_silicone/FLEX_left.stl` | Tenacious Flex | 98.0 × 18.4 × 34.9 | SILICONE GRIPPER - one-piece silicone pad + 55 mm finger, left (Tenacious Flex) | UPRIGHT on its flat bottom, NO supports, rafts off |
| 10 | `gripper_silicone/FLEX_right.stl` | Tenacious Flex | 98.0 × 18.4 × 34.9 | SILICONE GRIPPER - one-piece silicone pad + 55 mm finger, right (Tenacious Flex) | UPRIGHT on its flat bottom, NO supports, rafts off |
| 11 | `gripper_teeth/jaw_left.stl` | TR300 | 82.8 × 41.5 × 88.4 | CRAB CLAW - left: a stiff curved finger, v19's height (z -12..3), now a closed box (2.4 mm wall all round, 3 mm pocket wall, five ribs, 2.6 mm top and bottom skins with S-diamond windows, every hollow cell open so resin drains); inside, a FLATTER POCKET holds the bottle (no square V): a straight ramp into a round seat, 14 mm deep, low grip ridges along it, for 200 ml (46-50 mm) and 330 ml (58-61 mm) bottles; it ends in an 18 mm FLAT FINGERTIP (10 mm longer than v19) for boxes and small things; it centres any bottle from 44 to 66 mm, and the flat fingertips meet to pinch small things; knuckle bolts to the grip servo's METAL output disc with 4 countersunk M3 x 8 (from below, into the disc's M3 threads) Gear teeth 16 mm wide (v19: 11; 12 teeth, module 2, 25°, axes 24.3 mm apart); an arc slot rides on an M3 stop pin in the head's bottom plate: the open/close stop. | pre-oriented (y 45°), 88.4 mm tall: import as is; supports on the outer face; keep the pocket, the flat fingertip and the gear teeth clean |
| 12 | `gripper_teeth/jaw_right.stl` | TR300 | 82.9 × 41.1 × 89.3 | CRAB CLAW - right, mirror of the left: one 3x8x3 bearing in the bottom, one in the top of the knuckle (countersunk M3 x 35 up through the head's bottom plate into the column's nut) Gear teeth 16 mm wide (v19: 11; 12 teeth, module 2, 25°, axes 24.3 mm apart); an arc slot rides on an M3 stop pin in the head's bottom plate: the open/close stop. | pre-oriented (y 45°), 89.3 mm tall: import as is; supports on the outer face, none in the bearing pockets or on the teeth |

One of each. Resin including supports: silicone gripper build about 215 ml TR300 + 55 ml Tenacious Flex; crab-claw build about 213 ml TR300 and no silicone.

## 1. Optional: fit test and shrinkage calibration (skip it if your prints are already accurate)

Phrozen doesn't publish a shrinkage figure for TR300, so measure your own. Print `fit_test` exactly as the parts will be printed (as oriented in the file, same layer height, wash and 15 min dry cure), then check it with calipers:

- **Shrinkage, X/Y:** crossbar back face to the end of the block is drawn **62.00 mm**. If you measure M, set the slicer's X and Y scale to 62.00 / M × 100 %.
- **Shrinkage, Z:** the outside of the two gauge pads is drawn **59.00 mm**. If you measure M, set Z scale = 59.00 / M × 100 %.
- **v20, metal discs: use the disc gauge to check the span.** Put the two METAL discs on the lift servo and slide the gauge over them: the parts assume 52.0 mm across the servo and both discs, as measured with the plastic discs. If the metal discs make it tighter or looser, tell me the measurement before printing the arm. The gauge's holes are still Ø2.6 (the plastic discs' screws): an M3 will not pass, which is expected.
- **Disc gauge:** built like the real fork: two flat pads whose inside faces are 52.00 mm apart (your measured servo + both discs). Put both discs on a servo and slide the gauge over them: it should go on snugly, with a little flex at most, and the 4 holes line up. Drop one of the servo's 2 × 7 screws through each hole: it must reach the disc's hole without touching the sides (don't screw it in here).
- **Screw depth gauge** (only for the swivel servo's plastic disc in v20; the half ring at the far end, five holes with 2.6 / 3.0 / 3.3 / 3.6 / 4.0 mm of plastic under the head): sit it flat on a real servo disc, drive the servo's own 2 × 7 screws into the holes and note which depths bite well and still let the head sit flat. The parts use **3.3 mm**; if the 3.0 mm hole is clearly better, tell me and the constant `UNDER_HEAD` is changed. The 2.6 mm hole is for information only: with 7 mm under the head the tip would come out of the disc by 0.4 mm and meet the housing plate.
- **Bearing pockets** (1-3 notches = 8.05 / 8.15 / 8.25 mm): the parts use the **2-notch** pocket. Push a 3×8×3 into each with a flat screwdriver handle and note the one that is a firm push.
- **Nut pockets** (1-3 dimples = 5.6 / 5.7 / 5.8 mm across flats): the parts use **5.7**. A nut must drop in and stay.
- **M3 holes** (1-3 dimples = 3.3 / 3.4 / 3.5 mm): the parts use **3.4**. An M3 screw must slide through.

If everything matches the drawn sizes, print the kit at 100 %. If not, the calculator in the assembly guide (`viewer/assembly_v18.1.html`) turns your measurements into slicer scales and pocket sizes, plus a one-line note you can send to have the kit re-exported.

## 2. Print

**The STLs are pre-oriented for a resin printer:** tilted, with every blind pocket opening upward (no suction cups), lowest point at z = 0. Import them without rotating, add auto supports (medium), and follow the support note in the table. The two `FLEX_*` pieces go on their own plate (upright, no supports).

## Measurements and fits

| Interface | Printed | Takes | Note |
|---|---|---|---|
| Fork plates on the discs | flat, inside faces 52.0 apart | servo + both discs 52.0 across (measured) | plates sit flat on the discs; slide on with a little flex at most |
| Bearing pocket | Ø8.15 x 3.0 deep, 0.4 mm lead-in | 3x8x3 bearing, Ø8.00 x 3 | light press; fit_test 1-3 notches = 8.05 / 8.15 / 8.25 |
| Bore between bearings | Ø6.6 | outer ring ID ~6.7 | clears the shields, stops the outer rings |
| Inner-ring rings | Ø4.2 x 0.2 high | inner ring ~Ø4.4-5 | press only the inner ring |
| Side gap at every pivot | 0.2 mm |  | moving part never rubs the cheek |
| M3 clearance hole | Ø3.4 | M3 screw Ø3.0 | fit_test rows: 3.3 / 3.4 / 3.5 |
| Countersink | Ø6.3 top, 90° | flat head Ø5.5-6.0 | head sits flush |
| Nut pocket | 5.7 across flats x 2.6 deep | M3 nut 5.5 AF x 2.4 | fit_test rows: 5.6 / 5.7 / 5.8 |
| Claw stop pins | M3 x 12 shank in a 3.4 mm arc slot | M3 screw Ø3.0 | 0.2 mm play: the claw stops on the screw, not on the gear teeth |
| Servo housing | inside 20.4 wide x 41.0 along the shaft, walls 2.4 | RDS3225 case 40 x 20 x 40.5 | wire leaves through the slot on the idler-boss side and the open front |
| Claw gears | module 2, 12 teeth, 16 mm thick |  | v19: 11 mm; the knuckles and the head's bottom plate moved 5 mm down |
| Gear mesh | teeth cut for the 24.3 mm axes (profile shift +0.077), 0.15 thin per gear |  | about 0.3 mm backlash (v19.1: 0.8) |
| Disc screw holes, lift and grip servos (metal discs) | Ø3.4 through, Ø6.3 x 90° countersink | M3 x 8 countersunk into the disc's M3 thread | arm 4.9 mm head to disc: 3.1 mm into the disc; claw 4.5: 3.5 mm |
| Disc screw holes, swivel servo (Design A, plastic disc) | Ø2.6 through, Ø5.4 counterbore | the servo's 2 x 7 self-tapping screws | unchanged from v19.2 |

## 3. Assembly

1. **Bearings:** press one 3×8×3 into each side of every boss: both ends of the follower and the arm's G1 boss (each boss takes 2), and jaw_right (one into the bottom of the knuckle, one into the top). Push them in straight against the shoulder with a flat screwdriver handle; a drop of CA glue if one is loose.
2. **Centre every servo** (1500 µs), then fit both discs on each one with their centre screws.
3. **Swivel:** screw the pedestal to the car first (4 × M3 × 12, nuts under the car). The swivel servo goes in **output disc down**. Set the base over it: its collar drops onto the top (idler) disc, its bottom arm sits under the output disc. Screw the bottom arm to the output disc from below (4 of the swivel servo's 2 × 7 screws), base pointing forward. Then slide the servo into the pedestal's housing (open end first, wire out through the slot on the top plate) and tighten its set screw. The top disc needs no screws: the collar centres it and the bottom disc carries the turning.
4. **Lift servo:** slide it into the base's housing (the wire leaves through the slot on the +y plate, next to the idler boss, and out of the open front) and tighten the set screw. Screw the arm's two plates to the two discs with the arm horizontal: the plates sit flat on the discs (inside faces 52.0 mm apart: a snug slide, at most a little flex), then 4 countersunk M3 × 8 through each hub ring into the metal disc (8 in all).
5. **Follower:** drop a nut into the hex pocket on the S2 cheek, then push an M3 × 20 through the cone on the other cheek and the follower's bearings, and tighten into the nut. Snug: the bearings turn, the screw doesn't.
6. **Head** (the order matters: the claws can only go in this way). (a) Drop an M3 nut into each of the two hex pockets on top of the head's bottom plate (stop pins) and one into the column's slot. (b) Slide the grip servo into the head's housing (shaft down, wire out through the slot on the top plate) and tighten its set screw; press the output disc onto the spline from below and leave its centre screw out for now. (c) jaw_right: slide it in from the front between the column and the bottom plate (bearings in), then push the M3 × 35 up from below through the plate, both bearings and the column, into the nut. (d) jaw_left: both claws pointing straight ahead, slide it in from the left side, under the disc, until its gear meshes with jaw_right's and its 4 holes line up with the disc. Drive 4 countersunk M3 × 8 up through the 4 small holes in the bottom plate, then the disc's centre screw through the middle hole and the claw. (e) Stop pins: an M3 × 12 up from below into each nut, through the claw's arc slot. Snug; the claws must still swing freely.
7. **Head onto the arm:** nuts in the hex pockets, then M3 × 20 through the head's G1 cheeks and the arm's bearings, and through the G2 cheeks and the follower's bearings, nuts.
8. **Silicone gripper only:** slide each `FLEX` piece onto its claw's blade **from the front**. The crab claws need nothing more.

The 3D assembly guide (`viewer/assembly_v19.1.html`) shows every one of these steps with each screw, nut and bearing in place.

## Post-processing

- **TR300:** wash, remove supports, clear every hole, the bearing pockets and the gear teeth with a pick, then cure 15 min dry, no heat.
- **Claws / jaws:** after curing, rock them through their full range by hand a few times. They should swing freely with a little play: the teeth are cut 0.25 mm thin each and the knuckles sit 0.3 mm further apart than a tight mesh.
- **Tenacious Flex:** 2–3 min wash (ethanol preferred), then cure 10–15 min under water. Don't over-cure.

## Hardware (not printed)

- 3 × DSServo RDS3225. Lift and grip servos: **metal disc horns** (the standard 25T aluminium discs, 4 holes threaded M3 on a 14 mm circle) on the output and idler sides. Swivel servo: its own round plastic discs and bag of small screws
- **Everything else comes from ONE online shop: [Voltaat](https://www.voltaat.com), Doha (delivers in Qatar). About QAR 34 + delivery:**
  - 8 × [Ball Bearing 3×8×3 mm](https://www.voltaat.com/products/3x8x3-ball-bearing) (VT-1666), QAR 3 each.
  - 3 × [M3 Stainless Steel Phillips Flat Head Screws – 5 Pcs, **8 mm**](https://www.voltaat.com/products/m3-stainless-steel-phillips-flat-head-screws-5-pcs?variant=48690528158013) (VT-4025), QAR 1 per pack.
  - 2 × the same, **12 mm** ([variant](https://www.voltaat.com/products/m3-stainless-steel-phillips-flat-head-screws-5-pcs?variant=48690528190781), VT-4026).
  - 1 × the same, **20 mm** ([variant](https://www.voltaat.com/products/m3-stainless-steel-phillips-flat-head-screws-5-pcs?variant=48690528256317), VT-4028).
  - 1 × the same, **35 mm** ([product page](https://www.voltaat.com/products/m3-stainless-steel-phillips-flat-head-screws-5-pcs), pick 35 mm; 30 mm also fits but was sold out on 2026-11-13), QAR 1 per pack.
  - 3 × [Hex Nuts Kit – 5 Pcs, **M3**](https://www.voltaat.com/products/m2-m3-m4-nut-5-pcs?variant=39571347964006) (VT-1327), QAR 1 per pack.
- **No washers.** Every bought screw is a countersunk (flat-head) M3: its head sits in a printed cone and every nut in a printed hex pocket. The lift and grip servos' disc screws are countersunk M3 × 8 too (into the metal discs' threads). No screw head or nut ever touches a bearing: printed rings press the bearings' inner rings.
- **Tool from [Al Annabi Electronics](https://alannabi.qa) (Salwa Road, Doha):** a long Phillips #1, e.g. the [Stanley Phillips screwdriver PH1 × 150 mm](https://alannabi.qa/product/stanley-powerful-phillips-screwdriver-ph1x150mm/), QR 16. Its long shaft reaches the car screws next to the servo cup. Also pliers to hold a nut. (Al Annabi has no ball bearings or loose M3 screws, and its M3–M6 screw-and-washer kit is out of stock, so the hardware comes from Voltaat.)
- **Screws** (25) **and nuts** (13) by job:
  - 12 × M3 × 8 (countersunk): the arm and the left claw to the **metal** discs, 4 per disc (grip servo 4, lift servo 8 (both discs)). Each part has 4 Ø3.4 holes with countersinks, lined up with the disc's threaded holes (14 mm circle). The screw goes about 3.0 mm (arm) / 3.4 mm (claw) into the disc's thread (disc taken as 4 mm thick). A drop of medium threadlocker; snug, the thread is in metal now.
  - 4 × 2 × 7 mm self-tapping round head, **the small screws that come with the swivel servo** (not bought): the swivel base to its plastic output disc, from below, through 4 Ø2.6 holes with 3.3 mm of plastic under each head (unchanged).
  - 3 × M3 × 20 + 3 nuts: the hinges S2, G1, G2. The head sits flush in the cone on one cheek; the nut drops into the hex pocket on the other cheek.
  - 1 × M3 × 35 + 1 nut: jaw_right. Up from below through the head's bottom plate and jaw_right's bearings into a nut in the slot in the head's column.
  - 3 × M3 × 8 + 3 nuts: one set screw per servo housing (nut in the slot, screw presses on the case). Snug, not tight.
  - 2 × M3 × 12 + 2 nuts: the claw stop pins. The nuts go into the two hex pockets on top of the head's bottom plate BEFORE the claws; the screws go up from below LAST, into each claw's arc slot.
  - 4 × M3 × 12 + 4 nuts: the pedestal to the car (heads in the floor's cones, nuts under the car).
- With the metal discs: each disc's own centre screw (into the servo shaft), and from the swivel servo's box its 2 × 7 disc screws.
- Optional: a little PTFE dry lube or silicone grease on the claw teeth.
- 6.0–6.8 V BEC rated at least 8 A; Arduino/ESP32 with `firmware/clamp_arm_v19_1/clamp_arm_v19_1.ino` (v19's hard-coded lift and grip limits; its `D` command uses the claws' grip table) (set `HAS_SWIVEL = true`, and `TEETH = true` if you fit the crab claws; then `D 59` closes on a 330 ml bottle and `D 48` on a 200 ml bottle)

## Prompt for the session that runs the printer

```
I have a resin (MSLA) 3D printer. Attached is print_kit_v20_with_swivel.zip with STL files and manifest.json.
1. Unzip it and read manifest.json (resin and orientation for each part; one of each).
2. Ask me for my printer, slicer and resin profiles (TR300 for tough_resin/, Tenacious Flex 70A for flex_resin/), and confirm the build-plate size.
3. The fit test is optional: skip it if my prints are already accurate; otherwise print it first on 3-5 mm supports and wait for my result.
4. Print tough_resin/ plus the gripper folder I choose. TR300 parts and FLEX parts go on SEPARATE plates, as few plates as fit. Do not hollow anything.
5. Tough parts are pre-oriented: keep their orientation and auto-support (medium), with supports off gear teeth, bearing pockets, disc faces and the jaw grooves. Apply the X/Y and Z scale I give you from the fit test. FLEX parts: upright on the flat bottom, no supports, rafts off.
6. Slice, show me each plate and its print time, and only send to the printer after I confirm.
```
