# Project Clamp v12 - Design A: with swivel (3 servos)

All 8 STL files are checked watertight. Units: mm.
Rigid parts: **Phrozen TR300**. Silicone parts: **Siraya Tech Tenacious Flex Black 70A**.
Slice them in your resin printer's slicer (Chitubox, Lychee or the printer's own) with your printer and resin profile. Do not hollow anything.

| # | File | Resin | Size (mm) | What it is | Orientation |
|---|---|---|---|---|---|
| 1 | `tough_resin/spline_test.stl` | TR300 | 62.0 × 16.0 × 8.0 | PRINT FIRST - 4 servo-shaft sockets at 0.10/0.15/0.20/0.25 mm (1-4 notches); v12 uses 0.15 (2 notches) | sockets up, on 3-5 mm supports, none inside the sockets |
| 2 | `tough_resin/pedestal.stl` | TR300 | 60.0 × 30.0 × 30.5 | holds the swivel servo (2 x M2.5 ear screws); screws to the car with 4 x M2.5 | floor down, tilt 10-15 deg |
| 3 | `tough_resin/base.stl` | TR300 | 65.0 × 49.0 × 37.5 | shoulder cradle for the lift servo (2 x M2.5 ear screws). Swivel kit: spline hub on the swivel servo. Fixed kit: 4 x M2.5 to the car | floor down, tilt 10-15 deg, no supports inside the spline socket |
| 4 | `tough_resin/arm.stl` | TR300 | 172.0 × 98.7 × 53.1 | ONE piece: shoulder hub (on the lift servo spline), swan-neck beam, gripper deck (grip servo, 2 x M2.5) and the pin for jaw_right | lying on its side as exported, tilt 15-30 deg, supports on the flat outer face, none in the socket or on the pin |
| 5 | `tough_resin/jaw_left.stl` | TR300 | 93.0 × 59.3 × 57.0 | left claw: toothed knuckle + 25T spline hub on the grip servo + a lip that holds jaw_right up | knuckle up, tilt 30 deg, supports on the outer face; keep teeth, socket and the blade groove clean |
| 6 | `tough_resin/jaw_right.stl` | TR300 | 94.3 × 56.5 × 51.5 | right claw: toothed knuckle that turns on the arm's printed pin (no screw) | knuckle up, tilt 30 deg, supports on the outer face; keep teeth, bore and the blade groove clean |
| 7 | `flex_resin/FLEX_left.stl` | Tenacious Flex | 98.0 × 18.4 × 34.9 | one-piece silicone: pad lattice + 55 mm finger, left | UPRIGHT on its flat bottom, NO supports, rafts off |
| 8 | `flex_resin/FLEX_right.stl` | Tenacious Flex | 98.0 × 18.4 × 34.9 | one-piece silicone: pad lattice + 55 mm finger, right | UPRIGHT on its flat bottom, NO supports, rafts off |

One of each. Total: about 155 ml of TR300 and 55 ml of Tenacious Flex, including supports.

## 1. Spline test first (10 minutes)

Print `spline_test`, wash and cure it like the real parts, and push each socket onto a servo shaft. v12 is drawn for the **2-notch** socket (0.15 mm). If a different one is the snug push fit, set `SPLINE_CLR` in `cad/clamp_arm_v10.py` (v12 uses it) and run `python cad/clamp_arm_v12.py`.

## 2. Print

The TR300 parts, then the two `FLEX_*` pieces on their own plate (upright, no supports).

## 3. Assembly

1. **Centre every servo** (1500 µs) before anything goes on a shaft.
2. **Swivel:** drop the swivel servo into the pedestal (shaft up), ears on the plate, 2 × M2.5. Push the base's hub straight down onto the shaft with the base pointing forward and fit the servo's centre screw from above, through the floor. Screw the pedestal to the car.
3. **Lift servo:** slide it into the base's plate from the outside (shaft side out) until its ears sit on the plate; 2 × M2.5.
4. **Grip servo:** push it up into the arm's deck from below, ears against the underside of the deck; 2 × M2.5 from below.
5. **Claws:** push jaw_right up onto its pin under the deck. Then push jaw_left up onto the grip servo shaft so the teeth mesh with the two claws mirror-image (pads parallel, about 65 mm apart). Its thin lip slides under jaw_right's teeth and holds it up. Fit the grip servo's centre screw from below.
6. **Arm:** push the arm's hub onto the lift servo shaft with the beam about level, and fit the centre screw.
7. **Silicone:** slide each `FLEX` piece onto its claw's blade **from the front**. The bead runs in the groove and stops at the closed end.

## Post-processing

- **TR300:** wash, remove supports, clear every hole, the spline sockets and the gear teeth with a pick, then cure 15 min dry, no heat.
- **Claws:** after curing, rock them through their full range by hand a few times. They should swing freely with a little play: the teeth are cut 0.25 mm thin each and the knuckles sit 0.3 mm further apart than a tight mesh.
- **Tenacious Flex:** 2–3 min wash (ethanol preferred), then cure 10–15 min under water. Don't over-cure.

## Hardware (not printed)

- 3 × DSServo RDS3225 (270° version recommended)
- **10 × M2.5 screws** (pan or socket head, with a washer under each head):
  - 6 × M2.5 × 10: two diagonal ear screws per servo, self-tapping into the 2.2 mm pilot holes. Drive them gently: TR300 is brittle.
  - 4 × M2.5 × 12: the pedestal to the car (with nuts, or into threads in the car's deck).
- From the servo box: each servo's centre screw (3): lift servo → arm hub, grip servo → jaw_left, swivel servo → base.
- No bearings, nuts in the arm, pins, rods or snap tabs.
- Optional: a little PTFE dry lube or silicone grease on the claw teeth and the jaw_right pin.
- 6.0–6.8 V BEC rated at least 8 A; Arduino/ESP32 with `firmware/clamp_arm_v12/clamp_arm_v12.ino` (set `HAS_SWIVEL = true`)

## Prompt for the session that runs the printer

```
I have a resin (MSLA) 3D printer. Attached is print_kit_v12_with_swivel.zip with STL files and manifest.json.
1. Unzip it and read manifest.json (resin and orientation for each part; one of each).
2. Ask me for my printer, slicer and resin profiles (TR300 for tough_resin/, Tenacious Flex 70A for flex_resin/), and confirm the build-plate size.
3. First job: spline_test only, sockets up on 3-5 mm supports. Wait for my result before the rest.
4. Then put tough_resin parts and flex_resin parts on SEPARATE plates, as few plates as fit. Do not hollow anything.
5. Tough parts: orient as manifest.json says and auto-support, with supports off gear teeth, spline sockets, the pin and the jaw grooves. FLEX parts: upright on the flat bottom, no supports, rafts off.
6. Slice, show me each plate and its print time, and only send to the printer after I confirm.
```
