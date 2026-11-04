# Project Clamp v9 - Design A: with swivel (3 servos)

All 15 STL files are checked watertight. Units: mm.
Slice them in your resin printer's slicer (Chitubox, Lychee or the printer's own) with your printer and resin profile.

| # | File | Qty | Resin | Size (mm) | What it is | Orientation |
|---|---|---|---|---|---|---|
| 1 | `tough_resin/spline_test.stl` | **1** | tough | 48.0 × 16.0 × 8.0 | PRINT FIRST - 3 servo-shaft sockets (1/2/3 notches = 0.00/0.05/0.10 mm clearance); pick the one that pushes on snugly | flat on the plate |
| 2 | `tough_resin/pedestal.stl` | **1** | tough | 102.0 × 79.0 × 53.0 | fixed base on the car; swivel servo + plain bore the turntable post snaps into | floor down, tilt 15-30 deg, no supports in the bore |
| 3 | `tough_resin/yaw_pinion.stl` | **1** | tough | 32.7 × 32.7 × 13.0 | 20T swivel gear; spline socket pushes onto the swivel servo shaft | hub down, supports off the teeth and out of the socket |
| 4 | `tough_resin/base_turntable.stl` | **1** | tough | 80.0 × 68.7 × 110.0 | shoulder + 40T ring gear + snap post underneath; holds the lift servo; S2 snap pin | tilt 30-45 deg, supports off the teeth and the post fingers |
| 5 | `tough_resin/main_link.stl` | **1** | tough | 127.0 × 34.0 × 12.5 | driven arm link; spline hub pushes onto the lift servo shaft | tilt 30-45 deg, no supports inside the spline socket |
| 6 | `tough_resin/follower_link.stl` | **1** | tough | 118.0 × 20.3 × 6.0 | passive arm link | tilt 30-45 deg |
| 7 | `tough_resin/gripper_head.stl` | **1** | tough | 83.0 × 80.4 × 56.0 | head: grip servo deck, snap pins for the arm, idlers and gear B, cowl groove | deck top down, tilt 15-30 deg, keep supports off the snap pins |
| 8 | `tough_resin/servo_cowl.stl` | **1** | tough | 67.3 × 28.8 × 28.0 | cover over the grip servo; presses into the deck groove | open side down |
| 9 | `tough_resin/gear_A_crank.stl` | **1** | tough | 62.4 × 33.7 × 13.5 | gear + crank; spline hub pushes onto the grip servo shaft | flat, supports off the teeth and out of the socket |
| 10 | `tough_resin/gear_B_crank.stl` | **1** | tough | 62.4 × 33.7 × 8.0 | gear + crank; snaps up onto the head's 6 mm pin | flat, supports off the teeth |
| 11 | `tough_resin/idler_link_x2.stl` | **2** | tough | 50.0 × 10.0 × 6.5 | four-bar idler links (print TWO) | flat |
| 12 | `tough_resin/jaw_left.stl` | **1** | tough | 69.5 × 23.0 × 53.2 | left rigid jaw with 2 snap pins (crank, idler); the silicone slides onto it | tilt 30-45 deg, supports on the outer face, keep the groove and pins clean |
| 13 | `tough_resin/jaw_right.stl` | **1** | tough | 69.5 × 23.0 × 53.2 | right rigid jaw with 2 snap pins | tilt 30-45 deg, supports on the outer face, keep the groove and pins clean |
| 14 | `flex_resin/FLEX_left.stl` | **1** | Siraya Tech Tenacious Flex Black 70A | 98.0 × 18.4 × 34.9 | one-piece silicone: pad lattice + long finger, left | UPRIGHT on its flat bottom, NO supports, rafts off |
| 15 | `flex_resin/FLEX_right.stl` | **1** | Siraya Tech Tenacious Flex Black 70A | 98.0 × 18.4 × 34.9 | one-piece silicone: pad lattice + long finger, right | UPRIGHT on its flat bottom, NO supports, rafts off |

Total: about 400 ml of tough resin and 55 ml of Tenacious Flex, including supports.

## Order

1. `spline_test` first: push it onto a servo shaft and use the snuggest socket. If none fits, change `SPLINE_CLR` in `cad/clamp_arm_v9.py` and re-export.
2. The rigid parts.
3. The two `FLEX_*` pieces in Tenacious Flex, upright, no supports.

## Fitting the silicone

Slide each `FLEX` piece onto its jaw **from the front**. The bead runs in the groove and stops at the closed end.

## Snap-fit assembly (no tools)

1. Servos: screw the ears into the pilot holes with the servo's own screws. Centre all servos (1500 µs).
2. Push the main link's spline hub onto the lift servo shaft with the arm level, and fit the servo's centre screw. Do the same for gear A on the grip servo and the pinion on the swivel servo.
3. Gear B: slide it in under gear A and push it UP onto the head's 6 mm pin until the barb clicks below it. Mesh it with both cranks pointing forward.
4. Idlers: press each one down onto the palm pins. Jaws: press the crank pin up through the crank and the idler pin down through the idler.
5. Arm: press the main link onto the head's upper pin (G1), and the follower onto the head's lower pin (G2) and the shoulder pin (S2). Swivel: push the turntable's post down into the pedestal until it clicks, with the ring meshed to the pinion.
6. Press the cowl into the deck groove, then slide the silicone pieces onto the jaws.
To take a snap joint apart, pinch the two halves of the barb together and pull.

## Post-processing

- Tough resin: wash and cure fully. Clean any resin out of the slots in the snap pins so they can flex.
- Tenacious Flex: 2–3 min wash (ethanol preferred), then cure 10–15 min under water. Don't over-cure.

## Hardware (not printed)

- 3 × DSServo RDS3225 (270° version recommended for the swivel)
- From the servo box only: each servo's centre screw (holds the printed spline hub) and its 4 ear screws (self-tap into the 2.5 mm pilot holes). The metal horns are not used.
- No bolts, nuts, rods or bearings: every joint is a printed snap fit.
- To fix the base to the car: 4 screws or zip ties through the base holes.
- A dab of grease on the swivel post and the pivot pins (optional).
- 6.0–6.8 V BEC rated at least 8 A; Arduino/ESP32 with `firmware/clamp_arm_v7/clamp_arm_v7.ino` (set `HAS_SWIVEL = true`)

## Prompt for the session that runs the printer

```
I have a resin (MSLA) 3D printer. Attached is print_kit_v9_with_swivel.zip with STL files and manifest.json.
1. Unzip it and read manifest.json (quantity, resin and orientation for each part).
2. Ask me for my printer, slicer and resin profiles, and confirm the build-plate size.
3. Put tough-resin parts and Tenacious Flex parts on SEPARATE plates, as few plates as fit. idler_link_x2 = print 2. Do not hollow anything.
4. Tough parts: tilt 30-45 deg and auto-support, with supports off gear teeth, bearing bores and the jaw grooves. FLEX parts: upright on the flat bottom, no supports, rafts off.
5. Slice, show me each plate and its print time, and only send to the printer after I confirm. Print horn_test_disc first as its own job.
```
