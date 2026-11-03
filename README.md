# Project-Clamp

A 3D-printable geared bottle gripper on a parallelogram lift arm, driven by two
**DSServo RDS3225** servos and made to ride on an RC car. Because the arm is a
parallelogram, the gripper stays level the whole way up and down, so the bottle
stays upright.

![assembly](docs/render.png)

| Motion | Servo | How |
|---|---|---|
| Arm up / down | RDS3225 in the base (shoulder) | Drives the main link. A passive follower link keeps the head level. ±45° gives 141 mm of travel. |
| Clamp open / close | RDS3225 in the head, shaft down | Drives gear A (left jaw), which meshes 1:1 with gear B (right jaw), so both jaws move together. |

## Files

```
cad/clamp_arm.py      single parametric source (build123d). All dimensions live at the top.
out/stl/*.stl         print-ready parts, already laid on their best face
out/step_files.zip    every part + the full assembly as STEP (Fusion / SolidWorks / FreeCAD)
out/report.json       collision check results, masses, torque estimate
out/viewer/           meshes for the 3D viewer page
viewer/index.html     interactive viewer (sliders for both servos + pick-cycle animation)
firmware/clamp_arm/   Arduino sketch for smooth arm + gripper moves
```

Rebuild after changing a parameter:

```bash
pip install -r cad/requirements.txt
python cad/clamp_arm.py out
```

The script rebuilds every part and checks every part pair for collisions at arm
angles −45°, 0° and +45°, and at jaw positions −6° (squeeze), 0°, 15° and 35°
(open). It also checks the jaws and head against a 66 mm bottle. Results go to
`out/report.json`. The current design has **0 collisions**.

## Key numbers

| | |
|---|---|
| Bottle size | Designed for 66 mm (500–600 ml). Works for about 60–72 mm. Change `BOTTLE_D` for others. |
| Jaw tip gap when open | 129 mm, so the bottle slides in from the front |
| Lift torque, arm level, 500 ml bottle | about 13.3 kg·cm. The RDS3225 is rated 21.5 kg·cm at 5 V and 25 kg·cm at 6.8 V. Avoid 1 L bottles. |
| Grip | 1:1 gears from a 25 kg·cm servo. Limit the closing angle in code, or it will crush the bottle. |
| Mounting height | With the grip high on a 22 cm bottle, put the shoulder pivot about 230 mm above the ground. A lower bracket also works and grips lower on the bottle. |

## Print

PETG (or PLA+), 0.2 mm layers, 4 walls, 30 % gyroid infill. Gears and jaws: 5 walls, 50 % infill.

| Part | Qty | Bed face | Notes |
|---|---|---|---|
| `horn_test_disc` | 1 | flat | **Print first.** It must drop onto your metal horn's screws. If it doesn't, fix `HORN_PCD` / `HORN_N`. |
| `base` | 1 | floor plate down | Shoulder: holds the lift servo and the follower pivot. 4× M3 holes for the car bracket. |
| `main_link` | 1 | flat side down | Bolts to the lift servo horn |
| `follower_link` | 1 | flat side down | |
| `gripper_head` | 1 | deck top down | Supports only under the two pivot tubes |
| `servo_cowl` | 1 | open side down | Cosmetic cover. Glue or tape it to the deck. |
| `jaw_left_gear_A` | 1 | gear top down | Bolts to the grip servo horn |
| `jaw_right_gear_B` | 1 | gear top down | Turns on the M4 axle |

## Hardware

- 3 × M4×20 pivot screws, which thread straight into the 3.6 mm printed holes, plus 6 thin washers
- 1 × M4×40 screw for gear B's axle, with a jam nut on top of the deck
- 8 × M3×12 screws and nuts for the servo mounting ears (2 servos × 4)
- 8 × M3×8 screws for the two metal disc horns
- 3 × O-rings (2 mm cross-section) or a TPU strip in each jaw's grooves, for grip
- A 6.0–6.8 V BEC rated at least 5 A. Two 25 kg servos can each pull about 3 A at stall.

## Assemble

1. **Centre both servos before fitting horns.** Run the sketch, or send 1500 µs.
2. **Lift servo.** Push it bottom-first through the base's mount plate from the outside and screw the ears on. Screw the horn to the **main link** with the link horizontal.
3. **Follower link.** Fit it to the base's other cheek (M4 into the S2 hole, washer between).
4. **Grip servo.** Push it up through the head deck from below, shaft pointing down, and screw the ears from above.
5. **Jaws.** Put a 66 mm bottle (or can) between the jaws. Screw **jaw A** to the grip servo horn, then fit **jaw B** on the M4×40 axle from below so the gears mesh with both jaws touching the bottle. Leave a 0.2 mm gap under the screw head and lock it with the jam nut on top. This sets "closed = 1500 µs".
6. **Head.** Bolt the main link to the upper head pivot (G1) and the follower to the lower one (G2).
7. **Cowl.** Clip the cowl over the grip servo, routing the cable out of the rear notch.

## Control

`firmware/clamp_arm/clamp_arm.ino` ramps both servos smoothly and runs a pick
cycle (open, lower, close, lift). Set `SERVO_RANGE_DEG` (180 or 270, depending on
your RDS3225 version), the two centre pulses and the directions, then send `p`
over serial.

## Measure your servo

Standard-size dimensions are assumed. Check these with calipers and edit the
top of `cad/clamp_arm.py` if they differ:

| Parameter | Value | What |
|---|---|---|
| `SERVO_L/W/H` | 40 / 20 / 40.5 | case |
| `FLANGE_DX/DY` | 49.5 / 10 | ear hole spacing |
| `FLANGE_Z` | 26.5 | ear underside above the case bottom |
| `SHAFT_FROM_END` | 10 | shaft axis to the near end of the case |
| `HORN_FACE` | 7.0 | case top to the horn's outer face |
| `HORN_PCD`, `HORN_N` | 14, 4 | horn screw circle |
