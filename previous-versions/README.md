# Previous versions of the clamp arm (v1 → v20)

The arm went through about twenty CAD versions before the final **v20 FDM**. Each version answered a print, a test or a
new requirement. This folder keeps every one of them so the whole development can be followed.

- **Overview:** the table below (one line per version) and the picture gallery.
- **Full engineering notes per version** (what changed, why, measurements, checks): [DESIGN-HISTORY.md](DESIGN-HISTORY.md).
- **Files per version:** one folder each (`v01` … `v19.2`, plus the variants). Click any `.stl` on GitHub to turn it in 3D.
- **CAD source:** every version's Python script is in [`../cad-source/`](../cad-source/) (`clamp_arm_vN.py`; v1 is
  `clamp_arm.py`). Each version imports the one before it.
- **Arduino bench-test sketches** for the versions that changed the control code: [`firmware/`](firmware/).

## Version table

| Version | Idea in one line | Files | Arduino sketch |
|---|---|---|---|
| **v20 FDM (final)** | **v19.1 refitted for FDM from our fit test on the Bambu P1S: fork 52.5 mm, nuts 5.6, bearings 8.15, M3 3.4; every part laid flat; 10 mm car plate. Printed in PLA and tested on the car.** Print files: [`../print-files/`](../print-files/) | [`v20-fdm-final/`](v20-fdm-final/) | [`esp32-control`](https://github.com/Pepper0niii/Dune-Hauler/tree/esp32-control) |
| v20 resin | v19.2 for metal servo disc horns: countersunk M3 × 8 into the discs' threads instead of 2 × 7 self-tapping screws | [`v20-resin-metal-discs/`](v20-resin-metal-discs/) | [`clamp_arm_v19_1`](firmware/clamp_arm_v19_1/) |
| v19.2 swivel | Design C: a compact swivel under the unchanged Design B base (turntable + swivel servo, 16-tooth pinion on a fixed gear) | [`v19.2-compact-swivel/`](v19.2-compact-swivel/) | [`clamp_arm_v19_1`](firmware/clamp_arm_v19_1/) |
| v19.2 | v19.1 with claw gears that mesh properly (teeth cut for the real 24.3 mm axes; play 1.5° instead of 3.8°) | [`v19.2/`](v19.2/) | [`clamp_arm_v19_1`](firmware/clamp_arm_v19_1/) |
| v19.1 | v19 made stiffer: rounded, deeper arm and follower, boxed crab claws with a flatter pocket and 18 mm flat fingertips, 16 mm claw gears | [`v19.1/`](v19.1/) | [`clamp_arm_v19_1`](firmware/clamp_arm_v19_1/) |
| v19 | Rugged: a printed housing round every servo, claws on one rigid C-frame (axes 24.3 mm, 12 teeth), printed hard stops, M3 stop pins, hard firmware limits | [`v19/`](v19/) | [`clamp_arm_v19`](firmware/clamp_arm_v19/) |
| v18.1 | Fitted to the measured servo (52.0 mm with both discs): flat fork plates, the screws reach 3 mm into every disc | [`v18.1/`](v18.1/) | [`clamp_arm_v17`](firmware/clamp_arm_v17/) |
| v18 | Every servo joint uses the servos' own 2 × 7 mm screws (**printed in resin and tested**: a servo driven past its limit damaged the housings and the gear mesh) | [`v18/`](v18/) | [`clamp_arm_v17`](firmware/clamp_arm_v17/) |
| v17 | After printing v16: 120 mm bent links for car clearance, measured discs, braced claw support | [`v17/`](v17/) | [`clamp_arm_v17`](firmware/clamp_arm_v17/) |
| v16 | Re-cut for Voltaat hardware, countersunk M3, **crab claws**, print-ready kits, shrinkage coupon, 3D assembly guide; Design A (swivel) and Design B (fixed) (**printed in resin**) | [`v16/`](v16/) | [`clamp_arm_v16`](firmware/clamp_arm_v16/) |
| v15 | All hardware from one shop, no washers | [`v15/`](v15/) | – |
| v14 | Slim windowed parts, plus a second (toothed) bottle gripper | [`v14/`](v14/) | [`clamp_arm_v14`](firmware/clamp_arm_v14/) |
| v13 | Real RDS3225 servo: parts bolt to its discs, level parallelogram, M3 + 623ZZ bearings | [`v13/`](v13/) | [`clamp_arm_v13`](firmware/clamp_arm_v13/) |
| v12 | Simple build: 5 printed parts, M2.5 screws, loose gearing | [`v12/`](v12/) | [`clamp_arm_v12`](firmware/clamp_arm_v12/) |
| v11 | One pattern language (S-curved diamonds + spiral rosettes) | [`v11/`](v11/) | – |
| v10 | Designed for the TR300 resin printer: joints that fit | [`v10/`](v10/) | [`clamp_arm_v10`](firmware/clamp_arm_v10/) |
| v9 | Snap-fit everything: no bolts, nuts or bearings (**printed**) | [`v09/`](v09/) | – |
| v8 | Longer all-silicone fingers (55 mm) | [`v08/`](v08/) | – |
| v7 | Taller fingers, two builds (with / without swivel) | [`v07/`](v07/) | [`clamp_arm_v7`](firmware/clamp_arm_v7/) |
| v6 | Slide-on silicone, all-silicone fingers, S-curved diamond lattice | [`v06/`](v06/) | – |
| v5 | Intermediate step (script only, no output kept) | – | – |
| v4 | v2 clamp with two tall fingers, one silicone piece per side; first print kit | [`v04/`](v04/) | [`clamp_arm_v4`](firmware/clamp_arm_v4/) |
| v3 | Wide paddle jaws with 40 pressure-mapping grommets | [`v03/`](v03/) | [`clamp_arm_v3`](firmware/clamp_arm_v3/) |
| v2 | Three axes, parallel fingers, squeeze sleeves in flexible resin | [`v02/`](v02/) | [`clamp_arm_v2`](firmware/clamp_arm_v2/) |
| v1 | Two-axis geared bottle gripper, PETG | [`v01/`](v01/) | [`clamp_arm`](firmware/clamp_arm/) |

"–" under Arduino sketch: that version did not change the control code; use the nearest earlier sketch. From v20 FDM
the arm is driven by the ESP32 + PCA9685 firmware.

**What was printed:** v9 (snap-fit test), v16 and v18 in Phrozen TR300 resin (v18 tested on the car; the brittle resin
and an over-driven servo led to v19), the v19 fit test on FDM, and **v20 FDM** in SUNLU PLA (final, three timed runs
and the one-controller field test). The other versions were designed and checked in CAD (collisions, bolt paths,
assembly order, grip range) without being printed.

## What is in a version folder

| File | What it is |
|---|---|
| `viewer.html` | Interactive 3D viewer of that version (rotate, explode, move the joints) |
| `assembly-guide.html` | Animated step-by-step assembly guide (v16 and later) |
| `viewer/*.json` | The 3D meshes and data the two pages load |
| `stl/` | The parts as STL (early versions; later versions' parts are in the viewer data) |
| `report.json`, `assembly_check.json` | Numbers from the CAD checks: sizes, volumes, collisions, screw engagement, grip range |

To open the viewers: download the branch ([clamp-arm.zip](https://github.com/Pepper0niii/Dune-Hauler/archive/refs/heads/clamp-arm.zip)),
then in the version folder run `python -m http.server` and open `http://localhost:8000/viewer.html` (browsers block
pages that load files straight from disk).

## Gallery

### v20 FDM (final): car plate

<p>
  <img src="images/v20_car_plate_side.png" width="48%" alt="v20 FDM (final): car plate">
  <img src="images/v20_car_plate_top.png" width="48%" alt="v20 FDM (final): car plate">
</p>

### v20 (resin, metal discs)

<p>
  <img src="images/v20_m3_disc_screws.png" width="70%" alt="v20 (resin, metal discs)">
</p>

### v19.2

<p>
  <img src="images/v19.2_gear_mesh.png" width="48%" alt="v19.2">
  <img src="images/v19.2_compact_swivel.png" width="48%" alt="v19.2">
</p>

### v19.1

<p>
  <img src="images/v19.1_vs_v19.png" width="48%" alt="v19.1">
  <img src="images/v19.1_claws.png" width="48%" alt="v19.1">
  <img src="images/v19.1_flat_options.png" width="48%" alt="v19.1">
</p>

### v19

<p>
  <img src="images/link_interface_v19.png" width="70%" alt="v19">
</p>

### v18.1

<p>
  <img src="images/v18.1_fit.png" width="70%" alt="v18.1">
</p>

### v18

<p>
  <img src="images/v18_disc_joints.png" width="70%" alt="v18">
</p>

### v17

<p>
  <img src="images/v17_crab.png" width="48%" alt="v17">
  <img src="images/v17_spline_claw.png" width="48%" alt="v17">
</p>

### v16

<p>
  <img src="images/v16_assembly.png" width="48%" alt="v16">
  <img src="images/v16_crab.png" width="48%" alt="v16">
  <img src="images/v16_crab_plan.png" width="48%" alt="v16">
  <img src="images/v16_teeth.png" width="48%" alt="v16">
  <img src="images/v16_crab_light.png" width="48%" alt="v16">
</p>

### v15

<p>
  <img src="images/v15_teeth.png" width="70%" alt="v15">
</p>

### v14

<p>
  <img src="images/v14_silicone.png" width="48%" alt="v14">
  <img src="images/v14_teeth.png" width="48%" alt="v14">
</p>

### v13

<p>
  <img src="images/v13_A.png" width="70%" alt="v13">
</p>

### v12

<p>
  <img src="images/v12_A.png" width="70%" alt="v12">
</p>

### v11

<p>
  <img src="images/v11_A.png" width="48%" alt="v11">
  <img src="images/v11_style_board.png" width="48%" alt="v11">
</p>

### v10

<p>
  <img src="images/v10_A.png" width="70%" alt="v10">
</p>

### v9

<p>
  <img src="images/v9_A.png" width="70%" alt="v9">
</p>

### v8

<p>
  <img src="images/v8_A.png" width="48%" alt="v8">
  <img src="images/v8_B.png" width="48%" alt="v8">
</p>

### v7

<p>
  <img src="images/v7_A.png" width="48%" alt="v7">
  <img src="images/v7_B.png" width="48%" alt="v7">
</p>

### v6

<p>
  <img src="images/v6_render.png" width="70%" alt="v6">
</p>

### v4

<p>
  <img src="images/v4_render.png" width="70%" alt="v4">
</p>

### v3

<p>
  <img src="images/v3_render.png" width="48%" alt="v3">
  <img src="images/v3_jaws_top.png" width="48%" alt="v3">
</p>

### v2

<p>
  <img src="images/v2_render.png" width="48%" alt="v2">
  <img src="images/v2_fingers_top.png" width="48%" alt="v2">
</p>

### v1

<p>
  <img src="images/render.png" width="48%" alt="v1">
  <img src="images/render_open.png" width="48%" alt="v1">
</p>
