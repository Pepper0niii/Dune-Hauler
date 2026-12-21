# Dune Hauler – Clamp Arm (mechanical)

**The 3D-printed robotic arm of [Dune Hauler](https://github.com/Pepper0niii/Dune-Hauler): a two-servo parallelogram lift
with gear-synchronised crab claws that picks up 200 ml and 330 ml water bottles (44–66 mm) from the floor and carries
them on an RC rock crawler.** Final version: **v20 FDM, Design B** (fixed base), printed in PLA on a Bambu Lab P1S.

> **Download this branch:** [clamp-arm.zip](https://github.com/Pepper0niii/Dune-Hauler/archive/refs/heads/clamp-arm.zip)
> · Project overview, final report and videos: [`main`](https://github.com/Pepper0niii/Dune-Hauler)
> · Firmware: [`esp32-control`](https://github.com/Pepper0niii/Dune-Hauler/tree/esp32-control)
> · Wiring: [`electronics`](https://github.com/Pepper0niii/Dune-Hauler/tree/electronics)

<p align="center">
  <img src="docs/images/arm-pla.jpg" height="300" alt="The printed v20 FDM arm">
  <img src="docs/images/exploded-view-v20.png" height="300" alt="Exploded view">
</p>

Tip: GitHub shows every `.stl` file in 3D. Click any file in [`print-files/`](print-files/) to spin it around.

## What is in this branch

| Folder | Contents |
|---|---|
| [`print-files/`](print-files/) | **Print-ready STL files**, numbered in print order, already laid flat for FDM. Import at 100 %, do not rotate or scale. |
| [`step/`](step/) | The same parts as **STEP solids** (one solid per file, in assembly coordinates) to open in SolidWorks, Fusion 360, FreeCAD… |
| [`cad-source/`](cad-source/) | The **parametric CAD** (Python, build123d) that generates every part, with the fit and assembly checks |
| [`docs/ASSEMBLY.md`](docs/ASSEMBLY.md) | **Step-by-step build guide**: printing, hardware, assembly order, first power-up |
| [`docs/DESIGN.md`](docs/DESIGN.md) | Design decisions, calculations, FEA, materials and the version history (v1 → v20) |
| [`docs/images/`](docs/images/) | Drawings, renders and photos used in the guides |
| [`previous-versions/`](previous-versions/) | **Every earlier version, v1 → v20**: 3D viewers, assembly guides, STL / report data, renders, Arduino test sketches and the [full design history](previous-versions/DESIGN-HISTORY.md) |

## The parts

| # | File | What it is | Size on the bed (mm) | Volume |
|---|---|---|---|---|
| 0 | `00_fit_test.stl` | **Print first.** Fit-test coupon: fork gauge, bearing / nut / M3 hole rows | 104.0 × 61.5 × 24.0 | 17.5 cm³ |
| P1 | `01_car_plate.stl` | 10 mm plate that fixes the arm to the car deck: 4 heat-set M3 inserts, zip-tie channels | 73.0 × 88.0 × 10.0 | 59.2 cm³ |
| P2 | `02_base.stl` | Shoulder: houses the lift servo, carries the follower pivot (S2) and the top bumper stop | 52.0 × 46.0 × 66.8 | 22.7 cm³ |
| P3 | `03_arm.stl` | Main link, 120 mm pivot to pivot, forks over both lift-servo discs (prints on its side) | 139.0 × 61.8 × 47.5 | 18.7 cm³ |
| P4 | `04_follower.stl` | Parallel link, 120 mm, two bearings at each end: keeps the head level | 133.0 × 35.1 × 10.0 | 9.0 cm³ |
| P5 | `05_head.stl` | Rigid C-frame: houses the grip servo and both claw axles, two M3 stop pins | 67.0 × 55.4 × 75.9 | 46.4 cm³ |
| P6 | `06_claw_left.stl` | Crab claw, left: bolts to the grip-servo disc | 104.7 × 36.4 × 20.0 | 19.4 cm³ |
| P7 | `07_claw_right.stl` | Crab claw, right: turns on 2 bearings and an M3 × 30 axle | 105.6 × 36.4 × 20.0 | 20.6 cm³ |

About **0.25 kg of PLA** for one arm with supports. Every STL is checked watertight and fits a 256 × 256 mm bed.

## Key numbers

| | |
|---|---|
| Lift mechanism | Parallelogram four-bar, 120 mm links (arm bent up 24 mm, follower 20 mm); the head stays level at every angle |
| Lift range | −31° to +27° (software limits); printed hard stops at −33.25° and about +29.75° |
| Reach below the deck | Claws reach 47.8 mm below the car-deck level at the lower limit: picks bottles off the floor |
| Gripper | Two crab claws on meshing gears: module 2, 12 teeth, 25° pressure angle, 16 mm thick; open stop −38° |
| Bottles | Any bottle from **44 to 66 mm** is centred and held with at least 3° of claw travel to spare |
| Servos | 2 × DSServo **RDS3225** digital, 25 kg·cm, 270° (lift on PCA9685 output 1, grip on output 2) |
| Lift torque needed | 11.1 kg·cm (CAD) with a full 330 ml bottle → factor of safety ≈ **2.25** |
| Strength (FEA) | Highest stress in any part ≤ 5.5 MPa with a full bottle → safety factor 4.0 – 8.0 on 35 MPa PLA |
| Mass | Arm with plate ≈ 0.34 kg |

## Design iterations (v1 → v20)

The arm was not designed in one go: it went through about twenty versions, each one changed after a print, a test or a
new requirement. All of them are kept in [`previous-versions/`](previous-versions/) (files, 3D viewers and renders for
each version) and explained in detail in [DESIGN-HISTORY.md](previous-versions/DESIGN-HISTORY.md). The complete design
log, with every image, the STEP assemblies of each version and the resin print kits, is on the
[`clamp-arm-detailed`](https://github.com/Pepper0niii/Dune-Hauler/tree/clamp-arm-detailed) branch.

| Version | Idea in one line | Files | Arduino sketch |
|---|---|---|---|
| **v20 FDM (final)** | **v19.1 refitted for FDM from our fit test on the Bambu P1S: fork 52.5 mm, nuts 5.6, bearings 8.15, M3 3.4; every part laid flat; 10 mm car plate. Printed in PLA and tested on the car.** Print files: [`../print-files/`](print-files/) | [`v20-fdm-final/`](previous-versions/v20-fdm-final/) | [`esp32-control`](https://github.com/Pepper0niii/Dune-Hauler/tree/esp32-control) |
| v20 resin | v19.2 for metal servo disc horns: countersunk M3 × 8 into the discs' threads instead of 2 × 7 self-tapping screws | [`v20-resin-metal-discs/`](previous-versions/v20-resin-metal-discs/) | [`clamp_arm_v19_1`](previous-versions/firmware/clamp_arm_v19_1/) |
| v19.2 swivel | Design C: a compact swivel under the unchanged Design B base (turntable + swivel servo, 16-tooth pinion on a fixed gear) | [`v19.2-compact-swivel/`](previous-versions/v19.2-compact-swivel/) | [`clamp_arm_v19_1`](previous-versions/firmware/clamp_arm_v19_1/) |
| v19.2 | v19.1 with claw gears that mesh properly (teeth cut for the real 24.3 mm axes; play 1.5° instead of 3.8°) | [`v19.2/`](previous-versions/v19.2/) | [`clamp_arm_v19_1`](previous-versions/firmware/clamp_arm_v19_1/) |
| v19.1 | v19 made stiffer: rounded, deeper arm and follower, boxed crab claws with a flatter pocket and 18 mm flat fingertips, 16 mm claw gears | [`v19.1/`](previous-versions/v19.1/) | [`clamp_arm_v19_1`](previous-versions/firmware/clamp_arm_v19_1/) |
| v19 | Rugged: a printed housing round every servo, claws on one rigid C-frame (axes 24.3 mm, 12 teeth), printed hard stops, M3 stop pins, hard firmware limits | [`v19/`](previous-versions/v19/) | [`clamp_arm_v19`](previous-versions/firmware/clamp_arm_v19/) |
| v18.1 | Fitted to the measured servo (52.0 mm with both discs): flat fork plates, the screws reach 3 mm into every disc | [`v18.1/`](previous-versions/v18.1/) | [`clamp_arm_v17`](previous-versions/firmware/clamp_arm_v17/) |
| v18 | Every servo joint uses the servos' own 2 × 7 mm screws (**printed in resin and tested**: a servo driven past its limit damaged the housings and the gear mesh) | [`v18/`](previous-versions/v18/) | [`clamp_arm_v17`](previous-versions/firmware/clamp_arm_v17/) |
| v17 | After printing v16: 120 mm bent links for car clearance, measured discs, braced claw support | [`v17/`](previous-versions/v17/) | [`clamp_arm_v17`](previous-versions/firmware/clamp_arm_v17/) |
| v16 | Re-cut for Voltaat hardware, countersunk M3, **crab claws**, print-ready kits, shrinkage coupon, 3D assembly guide; Design A (swivel) and Design B (fixed) (**printed in resin**) | [`v16/`](previous-versions/v16/) | [`clamp_arm_v16`](previous-versions/firmware/clamp_arm_v16/) |
| v15 | All hardware from one shop, no washers | [`v15/`](previous-versions/v15/) | – |
| v14 | Slim windowed parts, plus a second (toothed) bottle gripper | [`v14/`](previous-versions/v14/) | [`clamp_arm_v14`](previous-versions/firmware/clamp_arm_v14/) |
| v13 | Real RDS3225 servo: parts bolt to its discs, level parallelogram, M3 + 623ZZ bearings | [`v13/`](previous-versions/v13/) | [`clamp_arm_v13`](previous-versions/firmware/clamp_arm_v13/) |
| v12 | Simple build: 5 printed parts, M2.5 screws, loose gearing | [`v12/`](previous-versions/v12/) | [`clamp_arm_v12`](previous-versions/firmware/clamp_arm_v12/) |
| v11 | One pattern language (S-curved diamonds + spiral rosettes) | [`v11/`](previous-versions/v11/) | – |
| v10 | Designed for the TR300 resin printer: joints that fit | [`v10/`](previous-versions/v10/) | [`clamp_arm_v10`](previous-versions/firmware/clamp_arm_v10/) |
| v9 | Snap-fit everything: no bolts, nuts or bearings (**printed**) | [`v09/`](previous-versions/v09/) | – |
| v8 | Longer all-silicone fingers (55 mm) | [`v08/`](previous-versions/v08/) | – |
| v7 | Taller fingers, two builds (with / without swivel) | [`v07/`](previous-versions/v07/) | [`clamp_arm_v7`](previous-versions/firmware/clamp_arm_v7/) |
| v6 | Slide-on silicone, all-silicone fingers, S-curved diamond lattice | [`v06/`](previous-versions/v06/) | – |
| v5 | Intermediate step (script only, no output kept) | – | – |
| v4 | v2 clamp with two tall fingers, one silicone piece per side; first print kit | [`v04/`](previous-versions/v04/) | [`clamp_arm_v4`](previous-versions/firmware/clamp_arm_v4/) |
| v3 | Wide paddle jaws with 40 pressure-mapping grommets | [`v03/`](previous-versions/v03/) | [`clamp_arm_v3`](previous-versions/firmware/clamp_arm_v3/) |
| v2 | Three axes, parallel fingers, squeeze sleeves in flexible resin | [`v02/`](previous-versions/v02/) | [`clamp_arm_v2`](previous-versions/firmware/clamp_arm_v2/) |
| v1 | Two-axis geared bottle gripper, PETG | [`v01/`](previous-versions/v01/) | [`clamp_arm`](previous-versions/firmware/clamp_arm/) |

**Printed:** v9, v16 and v18 in resin (TR300), the v19 fit test, and the final v20 FDM in PLA. The others were designed
and checked in CAD only. Pictures of every version: [previous-versions/README.md](previous-versions/README.md#gallery).

<p>
  <img src="previous-versions/images/v2_render.png" width="24%" alt="v2">
  <img src="previous-versions/images/v13_A.png" width="24%" alt="v13">
  <img src="previous-versions/images/v16_crab.png" width="24%" alt="v16">
  <img src="previous-versions/images/v19.1_vs_v19.png" width="24%" alt="v19 vs v19.1">
</p>
<p><sub>v2 · v13 · v16 · v19 vs v19.1</sub></p>

## Quick start

1. **Print the fit test** (`00_fit_test.stl`) and check it against your servo, bearings, nuts and screws
   ([Assembly guide, step 1](docs/ASSEMBLY.md#1-print-and-check-the-fit-test)). If it fits, print everything else at 100 %.
2. **Print P1–P7** in PLA: 0.16 mm layers, 4 walls, 30 % gyroid, tree supports ([print settings](docs/ASSEMBLY.md#2-print-the-parts)).
3. **Buy the hardware** ([list](docs/ASSEMBLY.md#hardware)): 2 servos, 8 bearings 3×8×3, M3 countersunk screws and
   nuts, 4 heat-set inserts. About QAR 200 with the servos.
4. **Assemble** in the order of the [assembly guide](docs/ASSEMBLY.md#3-assemble) (the order matters for the head).
5. **Wire and calibrate** with the [`esp32-control`](https://github.com/Pepper0niii/Dune-Hauler/tree/esp32-control) firmware
   before the servos are allowed to move the full range.

## Change the design

Every part comes from the Python scripts in [`cad-source/`](cad-source/) (build123d). The final version is
`clamp_arm_v20.py`, which builds on `clamp_arm_v19_1.py` → `clamp_arm_v19.py` → … → `clamp_arm.py` (each version
imports the one before it, so keep them all). The car plate is `car_plate_v20.py`.

```bash
cd cad-source
pip install -r requirements.txt trimesh networkx    # build123d 0.13, shapely
python clamp_arm_v20.py                # builds every part, runs the collision / bolt-path / grip checks (≈ 35 min)
python make_print_kit_docs_v20.py      # print list for the kit
python export_parts_step_v20.py        # one STEP file per part
python check_interface.py clamp_arm_v20 && python check_assembly_v20.py
python car_plate_v20.py && python check_car_plate_v20.py
```

The scripts write into `out_v20/`, `print_kit/` and `out_v20_car_plate/` next to `cad-source/`. Every size that the fit
test sets (fork 52.5 mm, bearing pocket 8.15 mm, nut pocket 5.6 mm, M3 hole 3.4 mm) is a named constant at the top of
`clamp_arm_v20.py`, so you can re-fit the kit to another printer.

## Extras in the CAD source (not built)

- **Design A** (`car_plate_v20_swivel.py` and the swivel parts in `clamp_arm_v20.py`): a third servo turns the whole arm ±90°.
- **v19.2** (`clamp_arm_v19_2.py`): claw gears re-cut for the exact 24.3 mm axis distance (1.5° play instead of 3.8°).
- **Compact swivel / Design C** (`swivel_compact_v19_2.py`): a swivel stage that goes under the existing Design B base.
- **v20 for metal disc horns, resin** ([`cad-source/v20-resin-metal-discs/`](cad-source/v20-resin-metal-discs/)): v19.2
  with countersunk M3 into metal servo discs. Its script is also called `clamp_arm_v20.py`, so copy it into
  `cad-source/` (replacing the FDM one) to run it.

## Authors

Mohammed Ali Alahmad and Mubarak Al Kuwari, Mechanical Engineering Technology, Community College of Qatar (Fall 2026),
supervised by Dr. Faysal Fayez Eliyan. The earlier resin-printed generation of the arm was finished with Sultan's help;
this project continued it and adapted it for FDM. Licence: see [LICENSE](LICENSE).
