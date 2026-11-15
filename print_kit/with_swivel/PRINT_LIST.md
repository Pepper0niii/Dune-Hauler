# Project Clamp v20 FDM - Design A: with swivel (3 servos)

12 STL files, all checked watertight. Units: mm.
Printer: Bambu Lab P1S, 0.4 mm nozzle. Material: PLA. Every file is already laid flat for FDM: import at 100 %, do not rotate or scale.

**Print `tough_resin/fit_test.stl` first** and check it (below) before printing the parts.
Gripper: print `gripper_teeth/` (crab claws). The silicone gripper needs flexible material and is not set up for FDM.

| # | File | Size on bed (mm) | What it is | Supports |
|---|---|---|---|---|
| 1 | `tough_resin/fit_test.stl` | 104.0 × 61.5 × 24.0 | FIT TEST, print first: fork gauge (inside 52.5), bearing pockets 8.10 / 8.15 / 8.20, nut pockets 5.5 / 5.6 / 5.7, M3 holes 3.3 / 3.4 / 3.5 (1-3 notches or dimples; 2 = the size the parts use) | none needed (bores bridge); brim off |
| 2 | `tough_resin/arm.stl` | 139.0 × 61.8 × 47.5 | main link: fork on both lift-servo discs (inside 52.5), G1 boss with 2 bearings | lies on its side (layers along the arm); tree supports; brim 5 mm |
| 3 | `tough_resin/follower.stl` | 133.0 × 35.1 × 10.0 | parallel link S2 -> G2, 2 bearings in each end | few; brim 5 mm (thin standing strip) |
| 4 | `tough_resin/head.stl` | 67.0 × 55.4 × 75.9 | gripper body: grip-servo housing, G1/G2 clevis, column and bottom plate for jaw_right's axle | tree supports; block them in the servo housing and the bearing pockets |
| 5 | `tough_resin/base.stl` | 123.7 × 46.0 × 52.0 | shoulder: lift-servo housing, S2 clevis, bumper stop; fixed kit: 4 x M3 x 12 to the car (or the v20 car plate) | tree supports; block them in the servo housing and the S2 clevis |
| 6 | `tough_resin/pedestal.stl` | 66.0 × 56.0 × 57.8 | Design A only: swivel-servo housing, 4 x M3 x 12 to the car | tree supports; block them in the servo housing |
| 7 | `gripper_teeth/jaw_left.stl` | 104.7 × 36.4 × 20.0 | CRAB CLAW left (bolts to the grip servo's disc); lies flat, gear axis vertical | little or none; keep teeth clean |
| 8 | `gripper_teeth/jaw_right.stl` | 105.6 × 36.4 × 20.0 | CRAB CLAW right (2 bearings, M3 x 35 axle); lies flat, gear axis vertical | little or none; keep teeth clean |
| 9 | `gripper_silicone/jaw_left.stl` | 102.8 × 35.1 × 51.5 | silicone gripper, left rigid jaw (not recommended on FDM) | little or none; keep teeth clean |
| 10 | `gripper_silicone/jaw_right.stl` | 102.5 × 34.9 × 51.5 | silicone gripper, right rigid jaw (not recommended on FDM) | little or none; keep teeth clean |
| 11 | `gripper_silicone/FLEX_left.stl` | 98.2 × 18.2 × 34.9 | silicone pad for flexible resin: does not print on FDM without TPU; skip | little or none; keep teeth clean |
| 12 | `gripper_silicone/FLEX_right.stl` | 98.2 × 18.2 × 34.9 | silicone pad for flexible resin: does not print on FDM without TPU; skip | little or none; keep teeth clean |

## Suggested Bambu Studio settings (starting points)

- Bambu PLA Basic (or your PLA) profile, 0.16 mm layers (0.12 mm for the claws if you want cleaner teeth).
- Walls 4, top/bottom 5, infill 30 % gyroid. Supports: tree (auto), on build plate only where the table says so.
- No X-Y hole compensation: the fits below already come from your fit test on this printer.

## Fit test (v20)

Prints lying down, the way the parts lie, so its bores and nut pockets come out like the parts' bores.
- **Fork gauge:** pads 52.5 mm apart inside. Fit both discs on a servo and slide the gauge over them: snug, not forced. The 4 holes line up with the disc's holes.
- **Bearing pockets** (1-3 notches = 8.10 / 8.15 / 8.20): the parts use 2 notches (8.15).
- **Nut pockets** (1-3 dimples = 5.5 / 5.6 / 5.7): the parts use 5.6.
- **M3 holes** (1-3 dimples = 3.3 / 3.4 / 3.5): the parts use 3.4.
- **Length:** crossbar back face to the end of the nut block is drawn 67.00 mm; the pads' outsides 61.50 mm.

## Measurements and fits

| Interface | Printed | Takes | Note |
|---|---|---|---|
| Fork plates on the discs | flat, inside faces 52.5 apart | servo + both discs 52.0 across (measured) | FDM: 52.0 broke the v19 gauge; plates pull 0.25 mm in when the disc screws are tightened |
| Bearing pocket | Ø8.15 x 3.0 deep, 0.4 mm lead-in | 3x8x3 bearing, Ø8.00 x 3 | FDM, measured: middle size; fit_test notches 8.10 / 8.15 / 8.20 |
| Bore between bearings | Ø6.6 | outer ring ID ~6.7 | clears the shields, stops the outer rings |
| Inner-ring rings | Ø4.2 x 0.2 high | inner ring ~Ø4.4-5 | press only the inner ring |
| Side gap at every pivot | 0.2 mm |  | moving part never rubs the cheek |
| M3 clearance hole | Ø3.4 | M3 screw Ø3.0 | FDM, measured: middle size; fit_test rows 3.3 / 3.4 / 3.5 |
| Countersink | Ø6.3 top, 90° | flat head Ø5.5-6.0 | head sits flush |
| Nut pocket | 5.6 across flats x 2.6 deep | M3 nut 5.5 AF x 2.4 | FDM, measured: fit_test rows 5.5 / 5.6 / 5.7 |
| Gear mesh | teeth 0.25 thin, centres +0.3 |  | about 0.7 mm backlash |
| Disc screw holes (every disc joint) | Ø2.6 through, Ø5.4 counterbore, flat seat | the servo's 2 x 7 self-tapping screws | 3.3 mm of plastic under the head, 3.7 mm into the 4 mm disc (if the 7 mm is under the head) |
| Claw stop pins | M3 x 12 shank in a 3.4 mm arc slot | M3 screw Ø3.0 | 0.2 mm play: the claw stops on the screw, not on the gear teeth |
| Servo housing | inside 20.4 wide x 41.0 along the shaft, walls 2.4 | RDS3225 case 40 x 20 x 40.5 | wire leaves through the slot on the idler-boss side and the open front |
| Claw gears | module 2, 12 teeth, 16 mm thick |  | v19: 11 mm; the knuckles and the head's bottom plate moved 5 mm down |

Assembly steps and hardware are v19.1's (`README.md`, v19.1 and v19 sections): the right claw's axle is an M3 × 35 (30 also fits), the claw stop pins and the car screws M3 × 12 (14 also works), stop pins go in last. One difference: the arm's plates sit 0.25 mm off each disc until the 2 × 7 screws pull them on.
