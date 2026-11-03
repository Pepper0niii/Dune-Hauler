# Project-Clamp

A 3D-printed robot arm for an RC car that picks up water bottles and everyday objects.
There are two versions in this repo:

- **v2 (current):** 3 axes (base swivel, arm lift, parallel gripper). Resin-printed, with
  flexible-resin sleeves whose squeeze a camera can read. Files: `cad/clamp_arm_v2.py`, `out_v2/`.
- **v1:** 2 axes with bottle-shaped jaws, printed in PETG. Files: `cad/clamp_arm.py`, `out/`. Its notes are further down.

## v2: three axes, parallel fingers, squeeze sleeves

![v2 gripping a bottle](docs/v2_render.png)

| Axis | Servo (DSServo RDS3225) | How |
|---|---|---|
| Base swivel | in the fixed **pedestal**, shaft up | A 20T pinion drives the 40T ring under the shoulder (2:1), giving ±67° with the 270° servo version. The arm turns on an M8 axle in two 608ZZ bearings, so the servo never carries the arm's tipping load. |
| Arm lift | in the shoulder | Same parallelogram as v1. The gripper stays level through ±45°, giving 141 mm of travel. |
| Grip | in the head, shaft down | Two 1:1 gears, each driving a four-bar linkage, so the fingers stay parallel. Pad-to-pad opening is 0–83 mm, which covers water bottles down to small things. |

### Squeeze sleeves (Siraya Tech Tenacious Flex Black, 70A)

![top view of the fingers: black diamond cells and the gauge ticks](docs/v2_fingers_top.png)

Each finger has a rigid **spine** on top and a slide-on flexible **sleeve** underneath. The sleeve is a
row of four thin-walled diamond cells (0.9 mm walls) behind a flat 1.4 mm skin. It wraps the fingertip and
clicks into a notch on the outside of the finger.

- **Free:** the skin sits **7.0 mm** from the spine's inner edge.
- **Squeezed:** the diamonds flatten and the skin moves toward the spine, with up to about **5.3 mm** of travel.
- **Stiffness:** about **4.6 N per mm** of squeeze per pad (estimated from the 70A modulus). Calibrate it, see below.
- **Scale:** the spine has engraved ticks every **4 mm**, so a camera gets its pixels-per-mm from the part itself.
  Fill the ticks and the spine's top edge with white paint marker for contrast against the black sleeve.
- **Views:** the camera can read squeeze from **above** (spine edge to skin) or from **behind** the gripper,
  where the sleeve's open back end shows the diamonds face-on.

**Calibrate once:** clamp a finger sideways, press a 20 mm dowel into the pad with known weights
(0.5 / 1 / 1.5 / 2 kg), and record the spine-to-skin gap each time. Fit `force = k × (7.0 − gap)`.

**How hard to squeeze:** each pad needs a normal force of roughly `F = m·g / (2·μ)`. With μ ≈ 0.6 for
flexible resin on a PET bottle, a 560 g bottle needs about 4.6 N per pad, which is about 1 mm of
squeeze. Use about 2 mm for a safety margin. A vision loop can close until the skins touch (squeeze > 0.3 mm),
send `C`, then send `S 2` (see the firmware).

### v2 files

```
cad/clamp_arm_v2.py          v2 parametric source (reuses the arm/head/cowl from clamp_arm.py)
out_v2/stl/*.stl             print-ready parts (FLEX_* = Tenacious Flex, everything else tough resin)
out_v2/step_files.zip        every v2 part + full assembly as STEP
out_v2/report.json           collision checks (486 part pairs, 0 collisions), masses, torque, part sizes
viewer/v2.html               3D viewer: swivel / lift / grip sliders, pick cycle, live squeeze readout
firmware/clamp_arm_v2/       Arduino sketch: Y/L/G/C/S serial commands for a vision host
```

```bash
pip install -r cad/requirements.txt
python cad/clamp_arm_v2.py out_v2
```

### v2 key numbers

| | |
|---|---|
| Lift torque, arm level, 500 ml bottle | 15.0 kg·cm with solid resin parts. The servo is rated 25 kg·cm at 6.8 V, so run 6.8 V. |
| Gripper head, everything included | about 212 g |
| Pad-to-pad opening | 0–83 mm. The pads touch at 0, and squeezing past that is limited in firmware. |
| Largest parts | pedestal 102×79×52, shoulder/turntable 80×63×90, main link 127 long. All fit a 143×89 mm plate (Mars class). |

### v2 print (resin)

- **Rigid parts:** tough or engineering resin. Tilt 30–45° and auto-support, keeping supports off gear teeth,
  bearing bores and pad channels. Print solid (don't hollow): these are small, loaded parts.
- **Holes:** **2.5 mm** holes are for an M3 tap and **3.3 mm** holes for an M4 tap. Resin takes threads well with
  a hand tap. **3.2 / 4.2 mm** holes are clearance. The bearing bores are 22.05 mm, so press the 608s in square.
- **Sleeves (`FLEX_sleeve_left/right`):** Tenacious Flex. Print upright with the open back end on the plate,
  with light supports. Under-cure slightly so the walls stay springy. Slide each one on from the fingertip until the lip clicks into the notch.
- Print `horn_test_disc` first and check it against your servo horn.

| Part | Qty | Resin |
|---|---|---|
| `pedestal` | 1 | tough. Bolts to the car with 4× M4. |
| `yaw_pinion`, `yaw_spacer` | 1 each | tough |
| `base_turntable` | 1 | tough (shoulder + 40T ring + axle boss) |
| `main_link`, `follower_link` | 1 each | tough |
| `gripper_head`, `servo_cowl` | 1 each | tough (head now has a palm plate under the gears) |
| `gear_A_crank`, `gear_B_crank` | 1 each | tough |
| `idler_link_x2` | **2** | tough |
| `finger_left`, `finger_right` | 1 each | tough |
| `FLEX_sleeve_left`, `FLEX_sleeve_right` | 1 each | **Tenacious Flex 70A** |

### v2 hardware

- 3 × RDS3225. Get the **270°** version for the swivel (±67°). The 180° version gives ±45°.
- 2 × 608ZZ bearings, 1 × M8×60 bolt, M8 nylock nut, 2 washers
- M4: 3 × M4×20 arm pivots (tapped), 1 × M4×40 gear-B axle from under the palm (tapped into the column), 4 × M4 to the car
- M3: 12 × M3×12 + nuts (servo ears), 12 × M3×8 (three horns), 2 × M3×14 (crank → finger), 4 × M3×12 (idler links)
- 6.0–6.8 V BEC rated **at least 8 A** (three 25 kg servos)

### v2 assembly order

1. Centre all three servos (1500 µs) before fitting horns or gears.
2. **Pedestal:** press in both 608s. Drop the yaw servo in shaft-up and screw the ears. Screw the pinion to its horn.
3. **Shoulder:** fit the lift servo and links as in v1. Push the M8 bolt down through the shoulder floor, then through
   the top bearing, the spacer and the bottom bearing. Fit a washer and nylock nut from underneath, tight enough
   to remove axial play but still letting it turn freely. Mesh the ring with the pinion with the arm pointing straight ahead.
4. **Head:** fit the grip servo. Fit the two idler links to the palm (M3×12 from above). Fit gear B on its M4 axle,
   which goes up through the palm and the gear into the column, then fit gear A to the servo horn. Both cranks should
   point straight forward at 1500 µs.
5. **Fingers:** bolt each finger to its crank (M3×14 down into the tab) and its idler (M3×12 down through the tab
   into the idler). Slide the sleeves on.
6. Bolt the links to the head (G1 upper = main link, G2 lower = follower).

### v2 control

`firmware/clamp_arm_v2/clamp_arm_v2.ino` takes simple serial commands that a vision/AI host
(Raspberry Pi, Jetson, laptop) can send: `Y <deg>` swivel, `L <deg>` lift, `G <mm>` pad opening,
`C` to mark contact, `S <mm>` to squeeze each pad past contact, and `P` for a demo pick. It converts
mm to the four-bar crank angle and the swivel angle to servo angle (2:1).

---

## v1: two-axis bottle gripper (PETG)

A 3D-printable geared bottle gripper on a parallelogram lift arm, driven by two
**DSServo RDS3225** servos and made to ride on an RC car. Because the arm is a
parallelogram, the gripper stays level the whole way up and down, so the bottle
stays upright.

![assembly](docs/render.png)

| Motion | Servo | How |
|---|---|---|
| Arm up / down | RDS3225 in the base (shoulder) | Drives the main link. A passive follower link keeps the head level. ±45° gives 141 mm of travel. |
| Clamp open / close | RDS3225 in the head, shaft down | Drives gear A (left jaw), which meshes 1:1 with gear B (right jaw), so both jaws move together. |

### Files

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

### Key numbers

| | |
|---|---|
| Bottle size | Designed for 66 mm (500–600 ml). Works for about 60–72 mm. Change `BOTTLE_D` for others. |
| Jaw tip gap when open | 129 mm, so the bottle slides in from the front |
| Lift torque, arm level, 500 ml bottle | about 13.3 kg·cm. The RDS3225 is rated 21.5 kg·cm at 5 V and 25 kg·cm at 6.8 V. Avoid 1 L bottles. |
| Grip | 1:1 gears from a 25 kg·cm servo. Limit the closing angle in code, or it will crush the bottle. |
| Mounting height | With the grip high on a 22 cm bottle, put the shoulder pivot about 230 mm above the ground. A lower bracket also works and grips lower on the bottle. |

### Print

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

### Hardware

- 3 × M4×20 pivot screws, which thread straight into the 3.6 mm printed holes, plus 6 thin washers
- 1 × M4×40 screw for gear B's axle, with a jam nut on top of the deck
- 8 × M3×12 screws and nuts for the servo mounting ears (2 servos × 4)
- 8 × M3×8 screws for the two metal disc horns
- 3 × O-rings (2 mm cross-section) or a TPU strip in each jaw's grooves, for grip
- A 6.0–6.8 V BEC rated at least 5 A. Two 25 kg servos can each pull about 3 A at stall.

### Assemble

1. **Centre both servos before fitting horns.** Run the sketch, or send 1500 µs.
2. **Lift servo.** Push it bottom-first through the base's mount plate from the outside and screw the ears on. Screw the horn to the **main link** with the link horizontal.
3. **Follower link.** Fit it to the base's other cheek (M4 into the S2 hole, washer between).
4. **Grip servo.** Push it up through the head deck from below, shaft pointing down, and screw the ears from above.
5. **Jaws.** Put a 66 mm bottle (or can) between the jaws. Screw **jaw A** to the grip servo horn, then fit **jaw B** on the M4×40 axle from below so the gears mesh with both jaws touching the bottle. Leave a 0.2 mm gap under the screw head and lock it with the jam nut on top. This sets "closed = 1500 µs".
6. **Head.** Bolt the main link to the upper head pivot (G1) and the follower to the lower one (G2).
7. **Cowl.** Clip the cowl over the grip servo, routing the cable out of the rear notch.

### Control

`firmware/clamp_arm/clamp_arm.ino` ramps both servos smoothly and runs a pick
cycle (open, lower, close, lift). Set `SERVO_RANGE_DEG` (180 or 270, depending on
your RDS3225 version), the two centre pulses and the directions, then send `p`
over serial.

### Measure your servo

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
