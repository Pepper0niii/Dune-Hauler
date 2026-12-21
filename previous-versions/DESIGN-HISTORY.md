# Design history: every version of the clamp arm (v1 → v20)

The full engineering notes for each version, newest first: what was asked, what changed, the measurements and the
checks run on the CAD model. The overview table is in [README.md](README.md). Paths in the notes point to the version
folders in this directory (`v16/`, `v19.1/`, …), the CAD scripts in [`../cad-source/`](../cad-source/) and the Arduino
bench-test sketches in [`firmware/`](firmware/).

"Not printed or tested" in a heading means that exact version was only designed and checked in CAD; the versions that
were printed are listed in the README.

## v20 FDM (final, printed and tested on the car): v19.1 refitted for our Bambu Lab P1S

**Why.** We moved to a Bambu Lab P1S (FDM, 0.4 mm nozzle, PLA, used at about 20 °C) and printed the v19 fit test on it (2026-11-13):
- **Fork gauge (52.0 mm inside):** too tight; the gauge broke when pushed on, so the length could not be measured. We wanted at least 52.5.
- **Bearing pockets:** the middle size (8.15) is the best fit.
- **Nut pockets:** the smallest (5.6) is best.
- **M3 holes:** the middle size (3.4) is good.
- **Servo screws:** went all the way in on the depth gauge, so v19's 3.3 mm under the head stays.

A first v20 was built on v19; we then chose v19.1 as the design to print, so v20 imports v19.1. The fits are the same either way, because v19.1 keeps v19's joints, hubs, nut and bearing pockets.

**What v20 changes** (`../cad-source/clamp_arm_v20.py`, imports v19.1; nothing else is edited):
- **Arm fork 52.5 mm inside** (each plate 0.25 mm further out). The screw seats in the hub rings stay where they were, so the servo's 2 × 7 screws reach 3.7 mm into the discs as in v19.1 (3.05 mm of plastic under each head, plus the 0.25 mm the plate pulls in when tightened). The hub's hole fillers now start at the plate's inside face (v18's started at the disc face and would have left 0.25 mm posts in the gap). The swivel base's plates (Design A) follow.
- **Nut pockets 5.6** across flats everywhere (hinges, set-screw slots, the column, the claw stop pins).
- **Bearings 8.15, M3 holes 3.4:** unchanged, now measured on FDM.
- **Print kit for FDM:** [`../print-files/`](../print-files/) holds v20, each STL laid flat: the base on its floor, the fit test on its flat bottom, the crab claws flat with the gear axis vertical (the walls form the teeth), the arm on its side (139 × 61.8 × 47.5, layers along the arm; v19.1's deep curved arm would otherwise stand 89 mm tall with layers across it), the rest by least steep overhang. The swivel base (Design A, 124 mm tall with its column) lies on its front face: 123.7 × 46 × 52, layers along the column (on its floor it would stand on 317 mm² with layers across the column). Folder names (`tough_resin/` etc.) are kept so the scripts still work. The v19.1 resin kit is in git history and `v19.1/`.
- **New fit test.** The v19 coupon stood up, so its holes printed vertical (rounder than the parts' horizontal bores). Its fork gauge hung on a 5 × 7 mm crossbar printed across the layers, and that crossbar sat 2 mm inside the servo case's front face (280 mm³ overlap with the servo model), so it could not slide fully on. The v20 coupon lies like the parts (bores horizontal). Its fork gauge is a short copy of the arm's fork: 4.5 mm pads, 52.5 mm inside, joined by a 16 × 8 mm crossbar 15 mm in front of the servo. Each row has the parts' size in the middle: bearings 8.10 / 8.15 / 8.20, nuts 5.5 / 5.6 / 5.7, M3 holes 3.3 / 3.4 / 3.5 (1-3 notches or dimples). Length check: crossbar back face to block end 67.00 mm, pad outsides 61.50 mm. 104 × 61.5 × 24 mm on the bed.
- **CAD for SolidWorks:** [`../step/`](../step/) has every part as its own STEP (one solid each, assembly coordinates), from `../cad-source/export_parts_step_v20.py`.

**Checks** (numbers in `v20-fdm-final/report.json`, `v20-fdm-final/assembly_check.json`):
- `python cad/check_interface.py clamp_arm_v20`: LINK INTERFACE OK, 24 passed, 0 failed. Nothing is inside 52.0 at the fork, and the plates' faces are within its 0.6 mm probe; S1/S2/G1/G2, 120 / 40 mm, 10.0 / 10.4 mm and the M3 paths are unchanged.
- Collision sweep: 1030 pairs, 13 overlaps > 1 mm³ = 0 real + 12 at the printed stops + 1 silicone pad squeeze (as v19.1).
- Bolt paths: 0 of 62 blocked. Screw engagement (7 mm under the head): 3.7 mm on all 16 disc screws.
- Crab-claw grip: 31 of 31 sizes pass; bottles 44-66 mm held with at least 3° to spare; the firmware's grip table (largest difference 0.000°) and fingertip point match the CAD.
- `python cad/check_assembly_v20.py`: 9 fitting steps, 27 screwdriver paths, 4 stops; problems: none.
- Every kit STL watertight; every part fits the 256 mm bed as oriented. Steep overhang (mm², as oriented): arm 2464, follower 1473, head 3674, base 3339, claws 1066 / 1075, fit test 326.
- **Car plate** rechecked against the v19.1 links (`../cad-source/check_car_plate_v20.py` now imports v20): 0 collisions over 61 angles; the deeper follower comes to 1.6 mm above the plate at the printed bottom stop (-33.25°) and 2.2 mm at the firmware limit (-31°) (v19: 4.2). Keep-out zone in front of the car: from 64.9 mm ahead of the deck edge, down to 51.8 mm below the deck top.

**Our print of Design B (2026-11-15):** worked after some fitting. The right claw's axle had to be an M3 × 30: the M3 × 25 the team used before no longer fits, because v19.1's claw gears are 16 mm thick (v19: 11). Any change to the hardware a print needs is to be told to the team before printing.

**Design A (swivel) notes:** the pedestal's 4 car screws sit at x -64 / -10, y ±22 (54 × 44 mm), not at the fixed base's pattern, so the Design B car plate does not take it. The pedestal puts S1 60.9 mm higher above the car deck than the fixed base (pedestal floor at z -111.9 vs -51.0); the head's lowest point (printed stop) is then 0.9 mm below the pedestal floor, and the claws' centre at the pick angle 24.5 mm above it. Extra hardware for A: a third RDS3225, 4 × 2 × 7 servo screws (base to the swivel disc), M3 × 8 set screw + M3 nut (pedestal cup), 4 × M3 × 12 countersunk + nuts (pedestal to car). Firmware `clamp_arm_v19_1`: `HAS_SWIVEL = true`, swivel servo on pin 8, -90..90°. **Car plate for A:** `../cad-source/car_plate_v20_swivel.py` → `v20-fdm-final/car_plate/car_plate_v20_swivel_PRINT.stl` / `.step`: the Design B plate (10 mm, zip-tie channels, optional M3 to the deck) with 4.9 mm inserts at the pedestal's pattern, 70 × 88 mm; the pedestal sticks 14 mm past the deck's front edge so 56 mm of plate rests on the deck. Checked: pedestal floor fully on the plate, overlap 0, 4 of 4 screw paths clear.

**Result:** printed in SUNLU PLA on the P1S, assembled with light fitting and tested on the car (three timed runs, then the one-controller field test). The servo housings' clearances (0.2 mm per side) are still the resin values and fitted well.

## v20 FDM car plate (printed and used on the car)

**What it is.** A plate between the v19 Design B fixed base and the car, for our Bambu Lab P1S in PLA (used at about 20 °C, so PLA is fine). The car is a "Wild Rider" remote-control rock crawler, with the body, front bumper and front body posts removed. The base sits on the flat part of the chassis deck in front of the round cap, with the arm pointing forward.

**Car, as measured by the team with calipers (hand sketch):** about 39 × 25 cm overall; flat deck about 91 mm wide and about 61.6 mm long from the round cap forward. A rectangular part was not measured, so the plate is kept toward the front. These numbers are not checked against the car.

**The plate** (`images/v20_car_plate_top.png`): 73 × 88 × 10 mm, 59.5 cm³ solid. The team first asked for about 15 mm, then left the thickness to judgment (more than 4 mm). 10 mm keeps the insert holes and the screw tips inside the plate, is still very stiff, and lifts the claws 5 mm less.
- **Base to plate:** 4 heat-set M3 inserts at the base's car-screw positions (x -37.5, y ±16; x -14, y ±18). our inserts are 5 mm wide; the first print's Ø4.0 holes were too small (plastic pushed into the threads). The holes are now straight through at one size, as a test: Ø5.0 at (-37.5, -16) and (-14, +18), Ø4.9 at (-37.5, +16) and (-14, -18). Keep whichever size works. `v20-fdm-final/car_plate/car_plate_v20.step` is the plate as a solid for SolidWorks. The base's own countersunk M3 × 12 screws go in from the top as before.
- **Plate to car**, choose one or combine: (1) two 6 mm zip-tie channels across the top behind the base, with notches down the side edges, so ties wrap the whole chassis tub; (2) 4 countersunk M3 through holes in the side wings (y ±37) to screw into the deck with nuts below (the plate is also the drilling template); (3) double-sided foam tape on the flat underside.
- **Placement:** 58 mm rests on the deck, 15 mm sticks out past the deck's front edge. The front edge is at x = +6 in base coordinates with a 3 mm top chamfer, because the follower dips below the floor line from x = 10.5 forward at the lowest angle.

**Checks** (`../cad-source/check_car_plate_v20.py`, numbers in `v20-fdm-final/car_plate/report.json`):
- STL watertight; plate and base overlap 0 mm³ (they only touch); 4 of 4 base screw paths clear in the base floor and the plate.
- Arm, follower, head and both crab claws at 61 angles (every 1° from -31 to +27, plus the printed stops at -33.25 and +29): 0 collisions with the plate; closest is the follower, 4.2 mm above the plate top at -33.25°.
- **Keep-out zone in front of the car** (`images/v20_car_plate_side.png`): from 67.5 mm to 260 mm ahead of the deck's front edge, the head and claws swing down to 51.8 mm below the deck top. Between the deck edge and 75 mm, car parts may rise only as high as the table in the report allows (for example 4.9 mm at 60 mm). Nothing in front of the car is modelled. The team has already run the arm on this car without the plate; the plate only raises the arm, so it moves further from the car's front.
- **Ground:** the lowest point of the head is 61.8 mm below the plate top (51.8 mm below the deck top). The claws sit 10 mm higher than in our test without the plate; if they no longer reach, lower the pick angle in the firmware (limit -31°).

**Result:** the first print's Ø4.0 insert holes were too small (plastic pushed into the threads); the revised plate with Ø5.0 / Ø4.9 holes (both worked) is the one on the car. The arm itself is unchanged v19 (resin fits), so `check_interface.py` and the v19 checks still apply to it.

## v20 (resin, metal discs): metal servo discs, M3 screws (designed, not printed)

![v20 disc screws vs v19.2](images/v20_m3_disc_screws.png)

- Source: `../cad-source/v20-resin-metal-discs/clamp_arm_v20.py`, built on v19.2. **One change: the disc-screw holes of the two Design B servo joints.** Firmware: `firmware/clamp_arm_v19_1/` (unchanged). Data: `v20-resin-metal-discs/`. Print lists: `../cad-source/make_print_kit_docs_v20.py`. Checks: `../cad-source/check_assembly_v20.py`, `../cad-source/check_interface.py clamp_arm_v20`. Picture: `../cad-source/make_m3_figure_v20.py`. Viewer pages: `v20-resin-metal-discs/viewer.html`, `v20-resin-metal-discs/assembly-guide.html`.
- **Nothing has been printed or tested at v20.** The checks below are geometry checks.

**The ask:** The team replaced the round plastic discs (the adapters between the servo and the printed parts) on the **lift servo** (the arm) and the **grip servo** (the left claw's gear) with the standard **metal disc horns**, whose holes are threaded M3. So the holes in the printed parts are M3 now, not holes for the servos' small self-tapping screws. The housing and everything else stays as in v19.2.

| Joint | v19.2 (plastic disc) | v20 (metal disc) |
|---|---|---|
| Arm fork, both plates, on the lift servo (8 screws) | Ø2.6 hole, Ø5.4 counterbore, 2 × 7 self-tapping, 3.7 mm into the disc | **Ø3.4 hole, Ø6.3 × 90° countersink flush with the hub ring, countersunk M3 × 8, 3.0 mm into the disc's thread** (measured on the built arm; 4.9 mm from head top to disc) |
| Left claw on the grip servo, both grippers (4 screws) | Ø2.6 hole, Ø5.8 pocket from below, flat seat 3.3 mm under the disc | **Ø3.4 hole, Ø6.3 pocket from below, countersink 4.5 mm under the disc, countersunk M3 × 8, 3.4 mm into the disc's thread** |
| Swivel base on the swivel servo (Design A only) | 2 × 7 self-tapping | unchanged (the team changed the two Design B joints) |

- **The parts' outsides do not change:** the hub rings, the fork (52.0 mm inside), the hole circle (14 mm), the claw's knuckle and the disc's centre screw are v19.2's. The link interface check passes unchanged.
- **Hardware:** 12 more countersunk M3 × 8 (Voltaat VT-4025, the same screw as the set screws): 4 for the claw, 8 for the arm. The servos' 2 × 7 screws are only needed for the swivel (Design A). A drop of medium threadlocker on each: the thread is in metal now.
- **Measure before printing (not in the model):** (1) **across the lift servo with both metal discs on**: the fork assumes 52.0 mm, as measured with the plastic discs; the `fit_test` fork gauge checks it (its holes are still Ø2.6, so an M3 won't pass: expected). (2) **The metal disc's thickness**: taken as 4 mm, like the plastic disc. The screws stop 3.0 / 3.4 mm in; with a disc thinner than that and a through thread, the tip comes out behind the disc, where the servo case is 1.5 mm away.
- **As in v19.2,** each claw screw sits near the edge of the knuckle, so its head seat is open on the outer side for part of its circle (picture, top right). The head still seats on the rest of the cone.
- Left crab claw 19.20 cm³ (v19.2: 19.44), arm 18.85 (18.89): the larger holes. In the print kits only the arm and the two left-claw STLs changed.

### Checks

- **1,030 part pairs** across the arm's travel, both grippers, both builds: **0 unexpected collisions**; the same 13 deliberate overlaps as v19.2 (12 one step past a printed stop, 1 the silicone pads squeezing). Disc contact: 0 overlap between the arm or the claws and the servo discs.
- **62 screw paths: 0 blocked** (the 12 M3 × 8: shank from the countersink to the disc face, and room for the head and a screwdriver).
- **Screw engagement**, measured on the built parts: claw 4 × 3.4 mm, arm 8 × 3.0 mm into the metal disc (disc taken as 4 mm); swivel 4 × 3.7 mm (unchanged).
- **Assembly** (`../cad-source/check_assembly_v20.py`): 9 of 9 fitting steps possible, 27 of 27 screwdriver paths clear (including the 12 M3 × 8: from below through the claw's pockets, and from outside onto the arm's hubs), 4 of 4 claw stops engaging.
- **Link joints** (`../cad-source/check_interface.py clamp_arm_v20`): LINK INTERFACE OK, 24 of 24 measurements.
- **Crab-claw grip:** 31 of 31 sizes pass, bottles 44-66 mm held with at least 3° to spare; the firmware's grip table and fingertip point match the CAD. Gear mesh as v19.2 (complete from -59.5° to +19.5°).
- Every STL in both kits is watertight.
- **Could not check:** strength, the metal discs' real thickness and span, and fits on a print.

---

---

## v19.2: the claw gears mesh properly (not printed or tested)

![Claw gears: v19.1 vs v19.2](images/v19.2_gear_mesh.png)

- Source: `../cad-source/clamp_arm_v19_2.py`, built on v19.1. **One change: the claw gear teeth.** Firmware: `firmware/clamp_arm_v19_1/` (unchanged; the grip angles and fingertip point still match the CAD). Data: `v19.2/`. Print lists: `../cad-source/make_print_kit_docs_v19_1.py v19.2`. Checks: `../cad-source/check_assembly_v19_2.py`, `../cad-source/check_interface.py clamp_arm_v19_2`. Picture: `../cad-source/make_gear_figure_v19_2.py`.
- **Nothing has been printed or tested at v19.2.** The numbers below are geometry checks.

**The ask:** "the gearing of the two claws, there is so much empty space in them. I need to mesh properly."

**Why there was room:** since v12 the teeth were cut for the nominal 24.0 mm between the claw axes (module 2 × 12 teeth), then **both** thinned 0.25 mm each **and** the axes set 0.3 mm further apart (24.3) so resin teeth would not bind (v9 bound with 0.24 mm). The two allowances added up: **0.80 mm of free play** at the pitch circle, **3.8°** of the claws (about 7 mm of wobble at the fingertips), and the tooth tips stood 0.80 mm off the other gear's roots.

**What v19.2 does:** the axes stay at 24.3 mm (so the head, pivots, stop pins, grip angles and firmware are v19.1's) and the teeth are **cut for 24.3 mm**: an equal positive **profile shift (x = +0.077)** on both gears, solved from the centre distance, makes the teeth taller and thicker so they reach into each other's roots; then each is thinned only **0.15 mm** (v19.1: 0.25) for the resin.

| Claw gears (module 2, 12 teeth, 25°, 16 mm, axes 24.3 mm) | v19.1 | v19.2 |
|---|---|---|
| Free play of the claws | 3.8° | **1.5°** |
| Play at the pitch circle (total) | 0.80 mm | **0.32 mm** (still 1.3 × v9's 0.24 mm, which bound) |
| Tip-to-root gap | 0.80 mm | **0.49 mm** (0.25 × module, the standard) |
| Contact ratio (how much of the time two teeth carry load) | 1.19 | **1.28** |
| Tip / root radius | 14.00 / 9.50 | 14.15 / 9.65 |
| Teeth overlap anywhere from -60° to +20° | none | **none** |

- **After a test print:** if the claws bind, raise `GEAR_BL` in `../cad-source/clamp_arm_v19_2.py` (0.15 per gear; 0.20 gives 2.0° of play) and rebuild. If they are still loose, lower it (0.10 gives 1.0°).
- Crab claws 19.44 + 20.75 cm³ (v19.1: 19.36 + 20.65); nothing else changed. In the print kits only the four claw STLs changed.

### Checks

- **1,030 part pairs** across the arm's travel, both grippers, both builds: **0 unexpected collisions**; 13 overlaps, all deliberate, the same 13 as v19.1 (12 one step past a printed stop, 1 the silicone pads squeezing).
- **62 screw paths: 0 blocked.** All 16 disc screws 3.7 mm into the disc.
- **Assembly** (`../cad-source/check_assembly_v19_2.py`): running at the time of this commit; result in the next commit.
- **Link joints** (`../cad-source/check_interface.py clamp_arm_v19_2`): LINK INTERFACE OK, 24 of 24 measurements.
- **Gear mesh** (2D, every 2.5° from -60° to +20°): play 1.48-1.53°, no overlap. From the built claws: teeth complete from -59.5° to +19.5°.
- **Crab-claw grip:** 31 of 31 sizes pass; every bottle from 44 to 66 mm is held with at least 3° to spare (unchanged). The firmware's grip table and fingertip point match the CAD.
- Every STL in both kits is watertight.
- **Could not check:** strength, and whether 0.15 mm per tooth is the right amount for the TR300 (resin teeth print fat; that is a test print).

---
## v19.2 compact swivel (Design C, not printed or tested)

![Compact swivel, side and top](images/v19.2_compact_swivel.png)

**Why.** Design A hangs the swivel servo upright *under* the arm: the base reaches down round both of the servo's discs to a pedestal, so the base is 124 mm tall, the lift axis S1 sits 111.9 mm above the car (Design B: 51.0) and it needs its own car plate. The team asked for a compact swivel that fits the v19.1 / v20 parts and the v20 car plate.

**How it works.** Four printed parts go between the **unchanged Design B fixed base** and the car:

| Part | What it is | Size (mm), PLA | Print |
|---|---|---|---|
| `ring` | fixed to the car: a 4 mm flange with the fixed base's 4 car screws, a 16-tooth gear (module 2, 25°, 10.5 wide) and a Ø16 centre post with a heat-set insert on top | 53 × 53 × 21.5, 17.9 cm³ | flange on the bed, no supports |
| `turntable` | turns: a 10 mm deck the base screws onto (4 heat-set inserts, 4.9 mm, at the base's pattern), a Ø16.5 bore on the post, and a housing for the swivel servo behind the base | 80 × 50 × 39, 38.8 cm³ | deck on the bed, housing up |
| `pinion` | 16 teeth, screwed to the swivel servo's output disc with the servo's own 4 × 2 × 7 screws (3.3 mm under the heads, 3.7 mm into the disc, as every other disc joint) | Ø35.8 × 10, 6.0 cm³ | screw-head side down |
| `cap` | Ø30 × 2.9 washer screwed into the post: holds the turntable down when the arm tips it | 2.0 cm³ | flat |

- The swivel servo stands upright, output disc **down**, behind the base (shaft at x −56.7, y −10). Its pinion rolls round the fixed gear: a servo turn of φ turns the arm by φ, **in the same direction as Design A**, so `firmware/clamp_arm_v19_1/` works as it is: `HAS_SWIVEL = true`, swivel servo on pin 8, `YAW_DIR = -1`, −90..+90°.
- The turntable rests on the fixed gear's top face (the thrust face) and turns on the post; the cap stops it lifting. End play 0.2 mm (one layer): if the cap binds, sand the post top; grease the gear top, the post and the cap.
- Stack (S1 = 0): fixed base floor −51.0 = turntable top; turntable deck −61.0..−51.0; gears −71.5..−61.0; flange −75.5..−71.5 = car plate top.

**Heights.** S1 is **75.5 mm** above the car plate top: 24.5 mm more than Design B (51.0), **36.4 mm less than Design A** (111.9). The claws' lowest reach moves up by the same 24.5 mm compared with Design B.

**Fits the parts you have.**
- **Fixed base (v19.1 / v20 Design B):** unchanged. Its 4 × M3 × 12 countersunk go into the turntable's inserts (screw tips 2 mm above the pinion).
- **v20 Design B car plate:** unchanged. The ring's 4 screws are at the base's pattern (x −37.5 / −14, y ±16 / ±18), so they go into the plate's existing inserts (M3 × 12: 8 mm into the plate). Without the plate, screw the ring to the car with M3 nuts underneath, as the fixed base was.
- Arm, follower, head, claws: unchanged; the link interface (S1, S2, G1, G2) is not touched.

**Assembly.**
1. Ring onto the car plate (4 × M3 × 12 countersunk). Heat-set insert into the post top. Inserts into the turntable's 4 holes.
2. Swivel servo to centre (1500 µs). Drop it into the housing from the top (wire out of the slot in the +y end wall), disc through the deck.
3. Turntable upside down: screw the pinion onto the output disc (4 × 2 × 7). Set screw (M3 × 8 + nut in the slot of the back boss) onto the case.
4. Turntable onto the post with the arm pointing straight ahead and the teeth meshed. Cap on, M3 × 8 countersunk into the post insert.
5. Fixed base onto the turntable (its 4 × M3 × 12 into the inserts), then the arm as for Design B.

**Extra hardware** (on top of Design B): a third RDS3225 (its own 4 × 2 × 7 disc screws), 5 heat-set M3 inserts (4 in the turntable, 1 in the post), 4 × M3 × 12 countersunk (ring to plate; the base reuses its own 4), 1 × M3 × 8 countersunk (cap), 1 × M3 × 8 + 1 M3 nut (set screw), grease.

**Checks** (`python cad/swivel_compact_v19_2.py`, numbers in `v19.2-compact-swivel/report.json`; arm and base from `clamp_arm_v20`):
- Every part a valid solid; every STL watertight.
- In place at swivel 0°: car plate, ring, cap, turntable, pinion, fixed base, lift servo and swivel servo: **0 overlaps** (28 pairs).
- Gear mesh in 2D every 1° from −95 to +95°: **0 mm² overlap**, gap 0.36 mm all the way (backlash only, never out of mesh). Turning the pinion the wrong way overlaps 9 mm² at 5°, so the 1:1 same-direction sense is right.
- Swivel sweep in 3D at −90, −60, −30, 0, 30, 60, 90°: turntable, base, lift servo, swivel servo and pinion against car plate, ring and cap: **0 overlaps**.
- Arm, follower, head and both crab claws over the lift travel (−31..+27° every 2°, plus the printed stops −33.25° and +29°) against the turntable, the swivel servo and the pinion: **0 overlaps**. Closest: the follower, 1.6 mm above the turntable top at −33.25° (the same as on the v20 car plate: the turntable's front edge copies the plate's).
- Screw paths: **17 of 17 clear** (base into the inserts, ring into the plate, cap into the post, 4 disc screws through the pinion, a screwdriver from above onto each base screw).
- **Keep-out on the car:** the swivel servo and pinion sweep a circle of **R 52.3 mm** round the swivel axis (x −26, y 0), from 4.5 mm above the plate top (14.5 above the deck) upward. At ±90° they reach y ±52 (the deck is about 91 mm wide) and at 0° x −78 (11 mm behind the plate). Nothing on the car is modelled: check that the round cap behind the deck stays out of that circle.

**Not done:** nothing printed. Strength not analysed (rough figure: the servo's full 25 kg·cm stall puts 153 N on the 16-tooth teeth, about 21 MPa root stress in PLA). The servo's mounting ears are not modelled (as in every v19 housing). The new v19.2 claws were not part of the arm sweep: they change only the gear teeth, inside the head.

## v19.1: v19 made stiffer (not printed or tested)

![v19.1 vs v19](images/v19.1_vs_v19.png)

![Crab claws: v19's V vs v19.1](images/v19.1_claws.png)

- Source: `../cad-source/clamp_arm_v19_1.py`, built on v19. Firmware: `firmware/clamp_arm_v19_1/` (v19's sketch, same limits; the `D` command reads the claws' grip angles from a table, and the fingertip point moved with the longer tips). Data: `v19.1/`. Print lists: `../cad-source/make_print_kit_docs_v19_1.py`. Checks: `../cad-source/check_assembly_v19_1.py`, `../cad-source/check_interface.py clamp_arm_v19_1`.
- **Nothing has been printed or tested at v19.1, and strength was not analysed.** The checks below are geometry checks.

our asks:

| # | Ask | What v19.1 does |
|---|---|---|
| 1 | Arms more resistant to bending, round not square | The arm and the follower keep v19's bend (arm rises 24 mm, follower 20) but every corner is a **24 mm-radius curve**: no sharp knees. They are **deepest in the middle**, where a pin-jointed link bends most: arm **23 mm** (v19: 16), follower **18.5 mm** (v19: 11). Flanges **8 / 7 mm** wide (v19: 5 / 4), 3 mm deep, webs 3.2 / 3.0 mm (v19: 2.4 / 2.0), fewer and smaller windows. In-plane bending stiffness goes up roughly 2-3 times from the depth alone. The ends keep v19's size, and the joints are v19's (fixed interface). |
| 2 | Claws reach lower | **Kept at v19's height** (finger z -12..3). A first v19.1 draft made the claws 20 mm taller; the team then found the v19 claws had been fitted upside down (on top of the servo instead of below it), so the original height is right. |
| 3 | Thicker gears, tougher against overload | The claw gears are **16 mm thick** (v19: 11): both knuckles run z -8..8, and the head's bottom plate moved 5 mm down with them. Same module 2, 12 teeth, 25°, same axes, so the grip, the claw stops and the firmware are unchanged. The claws still stop on the M3 stop pins, not on the teeth. |
| 4 | Claws stiffer, no thin points | Each finger is a **closed box**: 2.4 mm wall all round, a 3 mm wall behind the grip ridges (v19: 2.0), **five ribs** between them, 2.6 mm top and bottom skins (v19: 1.8), an 11 mm neck to the knuckle (v19: 6), **no windows in the gear hub**. About 18 cm³ a claw (v19: 10). Every hollow cell of the finger has a window through both skins, so resin drains (the first v19.1 claws had 3 sealed cells each). |
| 5 | Remove the square shape that holds the bottle; make it a curve, then flatter, so the edge can hold things | The 90° V is gone. Each claw's inside is a **flatter pocket**: a **straight ramp** from the back into a **round seat** (radius 28 mm, **14 mm deep**; the V was 26 deep), with low grip ridges (0.8 mm) along it. The fingertips are **10 mm longer: an 18 mm flat edge** on each claw for boxes and small things, so the claws are 10 mm longer (claw 106 mm long). Pivots, gears, stops and firmware limits are unchanged. Grip angles come from the claws' real outline (`cradle_grip`); the firmware's `D` command uses a table of them. A first round, two-step cradle was drawn but not built. |

**Why not completely flat:** the claws turn about pivots behind the bottle, so they close like scissors. With a flat inside, the closing claws push a round bottle out forward; only the pocket's front wall keeps it in. The three options drawn for the team are in `images/v19.1_flat_options.png`; the team chose the one above. How far the claws would have to open before a held bottle slips out: 59 mm bottle **6.3°** (v19's V: 6.5°), 66 mm **4.0°** (V: 3.7°), 48 mm **8.8°** (V: 11.0°).

- **Printed stops kept.** The deeper links were tuned in 2D against the real base so that the links still meet each other at **-33.25°** (bottom stop, as v19) and the follower meets the **bumper block at +29.75°** (v19: +29.25), now **3.5°** before it could reach the lift servo (v19: 1.25°). Firmware limits stay -31..+27.
- **Hardware:** the right claw's axle is now **M3 × 35** (30 also fits; on 2026-11-13 Voltaat showed 30 mm sold out and 35 mm in stock). **M3 × 12** was also sold out that day: **14 mm** works for the claw stop pins and the car screws.
- **Heavier:** arm 18.89 cm³ (v19: 15.61), follower 9.01 (5.45), crab claws 19.36 + 20.65 (9.79 + 10.59). TR300 per build: swivel 165 cm³ with silicone claws / 163 with crab claws (v19: 155 / 136), fixed 139 / 137 (129 / 110). Lift torque, arm level: 11.1 kg·cm with crab claws and a 330 ml bottle, 17.0 with silicone claws and a 500 ml bottle (servo rated 25).
- **Print sizes** (Design B, as oriented): arm 138.1 × 56.1 × 98.3, follower 120.2 × 43.2 × 73.4, head 75.9 × 62.4 × 72.5, crab claws 82.8 × 41.4 × 88.3 and 82.8 × 40.9 × 89.2 mm.

### Checks

- **1,030 part pairs** across the arm's travel (lift -34..+30° in 7 poses, swivel -90/0/90, claws from the open stop to the close stop, stop pins included), both grippers, both builds: **0 unexpected collisions**. 13 overlaps, all deliberate: 12 one step past a printed stop (the stops engaging: links at -34°, follower on the bumper at +30°, claw slots on the pins), 1 the silicone pads squeezing.
- **62 screw paths: 0 blocked.** All 16 disc screws 3.7 mm into the disc (7 mm under the head).
- **Assembly** (`../cad-source/check_assembly_v19_1.py`): 9 of 9 fitting steps possible, 27 of 27 screwdriver paths clear, 4 of 4 claw stops engaging.
- **Link joints** (`../cad-source/check_interface.py clamp_arm_v19_1`): LINK INTERFACE OK, 24 of 24 measurements.
- **Crab-claw grip:** 31 of 31 sizes (40-70 mm, 1 mm steps) pass the grip check (the bottle touches both pockets, nothing else, and slides in through the open claws). Every bottle from 44 to 66 mm is held with at least 3° to spare before it could slip out forward (44 mm 9.5°, 48 mm 8.8°, 59 mm 6.3°, 66 mm 4.0°). The firmware's grip table and fingertip point match the CAD.
- Gear mesh complete from -60.0° to +20.0°.
- Every STL in both kits is watertight.
- **Could not check:** strength of anything, and real fits on a print.

---

## v19: v18.1 made rugged (not printed or tested)

- Source: `../cad-source/clamp_arm_v19.py`, built on **v18.1** (v18's 55.6 mm span was wrong). Firmware: `firmware/clamp_arm_v19/` (new). Data: `v19/`. Print lists: `../cad-source/make_print_kit_docs_v19.py`.
- **Nothing has been printed or tested at v19, and strength was not verified.** The checks below are geometry checks.

**Checked and completed in a second round.** v19 was rebuilt from its own source (the STL and STEP files came out identical to the ones first committed), its firmware was compiled, and every part was tested for whether it can actually be put together. That found two design faults, both fixed:

- **The claws could not be fitted into the first v19 head.** Each printed Ø5.6 stop post stood in a closed arc slot in its claw with 0.2 mm of play, with the column (right claw) or the servo disc (left claw) above and the 8 mm bottom plate below, so a claw could not move in any direction by even 1 mm. And the left claw's 4 disc screws had solid plate under them: no screwdriver could reach them.
- **Fix:** the stop posts are now **M3 × 12 countersunk screws**, put in from below **last**, through the plate into a nut in a hex pocket on top of it. Same stop angles and play; the claws stop on steel instead of a resin post. **Five holes in the plate** under the left claw (4 × Ø5.6 for its disc screws, Ø6.8 for the disc's centre screw, which now goes in last through a Ø6.4 hole in the claw). The plate is **trimmed 10 mm in front of the claw axes**, so the crab finger can slide over it. Order: the right claw slides in from the front, the left claw from the left side (its gear meshes as it arrives), then the screws.
- **Second fault, Design B base:** the lift servo's new housing has walls right above the two front car screws, so they could not be put in or driven (the v18.1 cup only held the servo's far end). **Fix:** a Ø7 hole through both walls above each of them; the base is screwed to the car before the servo goes in.
- **Assembly check** (`../cad-source/check_assembly_v19.py`, new): 9 of 9 fitting steps can be done (all three servos into their housings, the swivel servo + discs + base into the pedestal, the arm onto the lift discs, both claws for both grippers), 27 of 27 screwdriver paths are clear (every disc screw, stop pin and car screw), 4 of 4 stops engage (crab open stop: 0 mm³ 0.3° before, 0.61 mm³ 0.4° past on the left claw, 0 on the right one, so the servo-driven claw stops first).
- **Firmware** compiled on a PC with a stand-in for the Arduino libraries, both gripper settings: out-of-range commands are clamped (`L -90` → −31°, `L 90` → +27°, `G 500` → the open limit, `D 30` → the close limit). Not compiled with the Arduino toolchain itself.
- **Hardware added:** 2 × M3 × 12 and 2 nuts (the stop pins).

**What failed on the printed v18:** the lift servo's housing, the grip servo's housing and the claw gear mesh were damaged by an overturned servo (commanded past its limits; it never stalled by itself). The teeth slipped because the two claws were tied together weakly with their axes far apart, and let go when fully open.

| # | Ask | What v19 does |
|---|---|---|
| 1 | Housing for every servo | Lift, grip and swivel servos slide into a pocket that wraps the whole case: back wall, two side walls the full length of the case, and a plate over each disc face. Walls are 2.4 mm (v18: 2.0). Fit: 0.2 mm per side across the width, 0.25 mm along the shaft. The housing is part of the structure (the base, the head and the pedestal). No door: the servo slides in from the front and a set screw holds it. |
| 2 | Wire exit | A U-slot (15 mm wide) in the plate on the idler-boss side, next to the boss, open to the front; the output side has an 11 mm boss slot. Under the discs the plates are only 1.2 mm thick: the real servo leaves 1.5 mm between case and disc (thick 2.4 mm plates sit behind the discs). |
| 3 | Claws on one rigid frame | The head is a C: a tall back plate ties the grip-servo housing to a top bridge and an 8 mm bottom plate. jaw_right's axle is held at both ends: a column from the top bridge (with a rib to the back plate) and the bottom plate. Claw axes **24.3 mm** apart (v18: 30.3). Teeth: module 2, **12 teeth, 25°, 11 mm wide** (v18: 15 teeth, 20°, 8 mm): root-section proxy (width x thickness squared) +46 %. All 15 bottle sizes 44-66 mm still pass. |
| 4 | Open margin | The tooth sector is 44..172° (v18: 32..148°). Built claws: teeth complete from **-60° to +20°** (v18: only down to **-32.5°**, 2.5° past the old open angle, which is why they let go). Open is still -30° (92.7 mm tip to tip). The printed open stop is -38° (111.3 mm). At -45° no tooth is missing and nothing overlaps. |
| 5 | Disc screws | **3.3 mm of plastic under every head** (v18.1: 4.0), hub rings 12.25 mm (v18: 11). Measured on the built solids, all 16 screws: seat to disc face 3.3 mm, gap 0.0, so a 2 × 7 screw with 7 mm **under the head** goes **3.7 mm** into the 4 mm disc. If the 7 mm **includes** the 1.6 mm head: 2.1 mm. Ø2.6 hole kept. See "The screw question". |
| 6 | Bend | See "Bend". |
| 7 | Printed stops | Claws: an arc slot in each claw rides on an M3 × 12 stop pin, screwed up through the head's bottom plate after the claws are in, at -38° (open) and +4.63° (close; the fingertips are still 1.9 mm apart). The right claw's slots are 1° longer, so the servo-driven left claw stops first. Silicone claws: -17.0° / +16.9°. Lift: arm meets follower rim on rim at -33.25° (as in v18); at the top a 3 mm bumper block under the lift housing's front-bottom corner stops the follower at +29.0°, 1.5° before it would reach the servo case (+30.5°). |
| 8 | Firmware limits | `firmware/clamp_arm_v19/clamp_arm_v19.ino`: constants, applied to the angle and again to the pulse. Lift **-31..+27°**. Grip crab **-30..+3.83°**, silicone **-12..+14.45°**. `Y`, `L`, `G`, `D`, `C`, `S`, `P` and 115200 baud are unchanged. |

### What to print (Design B, no swivel)

- From `print_kit/no_swivel/`: `tough_resin/` (`arm`, `follower`, `head`, `base`) plus **one** gripper folder: `gripper_teeth/` (crab claws) or `gripper_silicone/` (claws + the two `FLEX` pads). `fit_test` is optional. Set `HAS_SWIVEL = false` (and `TEETH = true` for the crab claws) in `firmware/clamp_arm_v19/clamp_arm_v19.ino`.
- **Sizes against v18.1** (as oriented for printing): the arm is 138.1 × 55.8 × 98.3 mm (v18.1: 137.6 × 55.8 × 98.2) and the follower is unchanged, so the longest part needs the same room. The base is 66.8 × 56.4 × 60.8 (v18.1: 66.8 × 50.3 × 53.9), the head 75.9 × 62.4 × 72.5 (77.2 × 53.1 × 68.4), the claws 2-4 mm longer. Check the plate layout for the base and the head.
- Resin: about 170 ml of TR300 (plus 55 ml of Tenacious Flex for the silicone gripper). Hardware per `PRINT_LIST.md`: 12 of the servos' own 2 × 7 screws, M3 × 8 ×2, × 12 ×6, × 20 ×3, × 25 ×1, 12 nuts, 8 bearings.

### The screw question

- **The "extra 2 mm":** the v18 model had exactly 4.00 mm from head seat to disc face (measured), so it is not in the model's stack. It is in the model's disc position: v17/v18 used a 55.6 mm span, the real servo is 52.0 mm, so each plate sat 1.8 mm off its disc. 4.0 + 1.8 = 5.8, and 7 - 5.8 = **1.2 mm**, which is the "about 1 mm" measured. That also says the 7 mm is **under the head**. v18.1 fixed the span (4.0 plastic, 3.0 mm of thread).
- **Even v18.1 did not reach far enough on our print.** The model cannot show why (screw length, disc hole depth and finish are not in it). v19 goes to 3.3 mm (3.7 mm of thread) and `fit_test` gets a **screw depth gauge**: a half ring that sits flat on a real disc with five holes of 2.6 / 3.0 / 3.3 / 3.6 / 4.0 mm of plastic under the head. (Optional: skip it if you print without test prints.) Drive the servo's own screws into it; the constant `UNDER_HEAD` in `../cad-source/clamp_arm_v19.py` is the one number to change. Do not go below 3.0 mm by changing the constant alone: with 7 mm under the head, 2.6 mm of plastic lets the tip come out of the disc's inner face by 0.4 mm, and only 0.3 mm of gap sits above the housing plate. If the 2.6 hole is the only one that works, the housing plate would have to change too.

### Bend

- Reading confirmed: "20 % longer" = the arm's rise **20 -> 24 mm**, links still 120 mm.
- **Both links at 24 mm do not work:** the arm's far end lands on the follower's flat top at **-20.5°**, above the -28.6° pick angle (a different knee run does not change this). So the **arm is 24 mm and the follower stays 20 mm** (`ARM_RISE`, `FOLLOWER_RISE`). Lowest travel angle: **-33.25°** (arm meets follower), as in v18.1. Firmware lowest: -31°. Knee 58° on the arm. Setting `FOLLOWER_RISE = 24` gives the literal reading (lowest -20.5°).

### Checks

- **1,030 part pairs** across the arm's travel (lift -34..+30° in 7 poses, swivel -90/0/90, claws from the open stop to the close stop, the stop pins included), both grippers, both builds: **0 unexpected collisions**. 13 overlaps, all deliberate: 12 are poses one step past a stop (the stops engaging), 1 is the silicone pads squeezing at their closed end. At +30.0° the follower touches the bumper block and **not** the lift servo.
- **62 screw paths: 0 blocked.** Thread engagement for all 16 disc screws: 3.7 mm (7 mm under the head), table in `v19/report.json` (`screw_engagement`).
- **Assembly:** 9 of 9 fitting steps possible, 27 of 27 screwdriver paths clear, 4 of 4 stops engaging (`v19/assembly_check.json`).
- 15 of 15 bottle sizes pass the crab-claw grip check (angles 1.11° for 44 mm to -16.51° for 66 mm).
- Every STL in both kits is watertight (the arm failed once with hub ring 12.5 mm = the plate's own radius; 12.25 fixed it).
- Firmware: not compiled with the Arduino toolchain. A host build with a small shim (both gripper settings) held every pulse inside the limits for extreme commands, and reproduced the CAD numbers (tip gap 92.7 mm at -30°, claw angles for 44 / 59 / 66 mm).
- **Could not check:** strength of anything (housing walls, slot ends, stop pins, gears: no load test, no analysis), the wire exit position on a real servo, the servo's length along the shaft with calipers (**40.5 mm is from the DS3225 sheet**, no RDS3225 dual-shaft sheet was found; the plan assumed 40.5 + 0.5 mm of play), the two screw readings above, and fits on a print.
- **Heavier:** head 45.83 cm³ (v18.1: 25.3), TR300 per build: swivel 155 cm³ with silicone claws / 136 with crab claws (v18.1: 122 / 102), fixed 129 / 110 (104 / 84). Lift torque (arm level, 500 ml bottle, silicone claws) 16.9 kg·cm (servo rated 25).

---

## v18.1: fitted to the servo as measured (52 mm)

![v18.1](images/v18.1_fit.png)

- Source: `../cad-source/clamp_arm_v18_1.py`, built on v18. Firmware: `firmware/clamp_arm_v17/` (unchanged).

**The problem in v18:** the lift servo with both discs measures **52.0 mm** across, but v17 and v18 used the seller drawing's 55.6 mm. So the arm's fork was 3.6 mm too wide: each plate sat 1.8 mm away from its disc, and the servo's 7 mm screws only reached 1.2 mm into the disc. v16 (51.6 mm) fitted with a little flex.

**v18.1:**

- **Span 52.0 mm** on all three servos (same servo, same discs). The arm's fork, the head (grip servo) and the swivel base all follow.
- **Flat plates, like v16:** the arm's plates and the swivel base's bottom plate sit flat on the discs, with no recess, so nothing has to spread over the discs. The plates' inside faces are **52.0 mm** apart: a snug slide, a little flex at most.
- **Swivel collar:** the base's collar on the top disc is back to v16's 1.2 mm.
- **Screws:** every disc joint still uses the servos' own **2 × 7 mm self-tapping screws**, with 4 mm of plastic under each head, **3 mm into the disc**, heads flush. That is 16 with swivel and 12 without.
- **Arm width at the hubs:** **63.2 mm** (v18: 66.8, v16: 61.6).
- **Fit test:** the disc gauge has flat pads 52.0 mm apart. Slide it over a servo with both discs on before printing the rest. The Z calibration length (outside of the pads) is now **59.00 mm**.
- **Swivel build:** the arm sits 3.6 mm lower on the car than v18, with the same pick angle (−28.6°). If the claws touch the ground, trim `PICK_DEG` in the firmware.

### Checks

- Exported first without the clash checks (the files were wanted fast); the checks were then run on the same design:
  - 868 part pairs across the arm's travel, both grippers and both builds: **0 collisions**.
  - 62 screw paths: **0 blocked**. That covers every disc screw's path and head room.
  - The discs touch the plates without overlapping them (disc contact check: 0 overlap).
- 15 bottle sizes from 44 to 66 mm pass the crab-claw grip check.
- Every STL is watertight.

- **TR300:**

  | Build | Silicone gripper | Crab claws |
  |---|---|---|
  | Swivel | 122 cm³ | 102 cm³ |
  | Fixed | 104 cm³ | 84 cm³ |

---

## v18: every servo joint takes the servos' own screws

*Superseded by v18.1: v18's fork was drawn for a 55.6 mm span; the real servo is 52.0 mm.*

![v18](images/v18_disc_joints.png)

- Source: `../cad-source/clamp_arm_v18.py`, built on v17. Firmware: `firmware/clamp_arm_v17/` (unchanged).

**Why:** each RDS3225 comes with round **plastic** discs and small **2 × 7 mm self-tapping screws** (round head; the thread cuts its own way into the disc's holes, which sit on a 14 mm circle). v17 was drawn for bought countersunk M3 screws into metal discs: the left claw had 9 mm of plastic under each head, so a 7 mm screw couldn't reach, and the M3 screws would not fit the plastic disc's small holes anywhere.

**Now every part that bolts to a servo disc is cut the same way:**

- a **Ø2.6 mm** hole through the printed part, so the thread only bites the disc and the screw clamps the part tight;
- the head sits on a flat seat with **4 mm of plastic** under it, so the screw cuts **3 mm into the 4 mm disc**;
- a Ø5.4 mm counterbore takes the head (up to Ø5 × 1.6 mm), flush with the outside.

| Joint | Screws from the servo's bag |
|---|---|
| Left claw (`jaw_left`) on the grip servo, from below | 4 |
| Arm on both lift-servo discs | 8 (4 per disc) |
| Base on the swivel servo's output disc (Design A) | 4 |
| **Total** | **16 with swivel, 12 without** |

- **To fit them:** the arm's and the swivel's hub rings are 1 mm thicker (so the heads sit flush) and 1 mm wider (Ø22, wall round the counterbores). The pedestal floor is 1 mm lower, keeping its gap under the swivel hub.
- **Same parts otherwise:** same claws, same arm, same mesh between the claws. Volumes: arm 16.01 cm³, crab left claw 10.63 cm³, silicone left claw 20.35 cm³.
- **Shopping:** the bought M3 × 8 are now only the set screws (3 with swivel, 2 without: 1 pack), and the M3 × 12 only fix the arm to the car (1 pack).
- **Dropped:** the v17 option with the claw straight on the servo's teeth (`jaw_left_spline.stl`, `spline_test.stl`).
- **Strength:** the most loaded joint is the claw at full servo torque (25 kg·cm): about 90 N on each of its 4 screws, well within a 2 mm screw in a plastic disc. Turn each screw until the head is down, then stop: the thread is in plastic.

### Checks

- 868 part pairs across the arm's travel, both grippers and both builds: **0 collisions**.
- 62 screw paths: **0 blocked**. For every one of the 16 disc screws this checks both the path from the seat to the disc and the room for its head.
- 15 bottle sizes from 44 to 66 mm pass the crab-claw grip check.
- Every STL is watertight.
- **TR300:**

  | Build | Silicone gripper | Crab claws |
  |---|---|---|
  | Swivel | 122 cm³ | 103 cm³ |
  | Fixed | 104 cm³ | 85 cm³ |

---

## v17: fixes from printing v16

![v17](images/v17_crab.png)

- Source: `../cad-source/clamp_arm_v17.py`, built on v16. Firmware: `firmware/clamp_arm_v17/`.

### 1. Car clearance: longer, bent links

- **Links:** arm and follower are **120 mm** between pivots (v16: 100).
- **Bend:** both have the same shape-C bend:
  - straight for 15 mm;
  - a **53.1° knee** up 20 mm;
  - a flat top 20 mm above the pivot line, from 30 to 90 mm;
  - the same knee back down.
- **Why they can't touch:** each link is the other one shifted 40 mm, so the head stays level.
- **Pick angle:** **-28.6°**, which puts the claws at exactly v16's pick height.
- **Reach at the pick** (lift axis to the centre of a 330 ml bottle): **206.7 mm** (v16: 183.3 mm).
- **Lift torque**, arm level:
  - **10.2 kg·cm** with the crab claws and a 330 ml bottle;
  - 16.5 kg·cm with the silicone gripper and a 500 ml bottle;
  - the servo is rated 25 kg·cm.
- **Clearance:** underside of the follower at the pick pose, by distance out from the base pivot:

  | Out from the pivot | v16 | v17 | Higher by |
  |---|---|---|---|
  | 30 mm | -67.7 mm | -45.5 mm | +22.2 mm |
  | 45 mm | -78.2 mm | -48.0 mm | +30.2 mm |
  | 60 mm | -88.7 mm | -56.2 mm | +32.5 mm |
  | 75 mm | -100.5 mm | -64.4 mm | +36.1 mm |

- **Arm travel:** -31° to +29° (v16: ±45°). The firmware enforces it.
  - Below about −33° the knee near the head turns vertical and the two links meet.
  - Above about +31° the follower's first knee reaches the lift servo.
  - Pick (−28.6°) and carry (+10°) are inside the range.

### 2. Servo discs as measured

- **Discs:** Ø20 × 4 mm, outer faces **55.6 mm** apart (v16 assumed 51.6).
- **Fork plates:** every plate that sits on a disc has a **Ø20.4 × 1.5 mm recess**, so the disc seats in it. That covers the arm's two plates, the swivel fork's bottom plate and its top collar.
- **Hub:** 2.6 mm thick, so each M3 × 8 goes **3.4 mm** into the 4 mm disc.
- **Grip and swivel servos:** moved to suit.
- **`fit_test` disc gauge:** rebuilt the same way. Its pad outsides (**59.6 mm**) are the new Z calibration length.

### 3. The broken claw support

- The support under jaw_right (the claw on bearings) is now **8 mm thick** (v16: 3.5).
- It has a wide root on the cheek, two gussets underneath, and a cross plate that ties both cheeks together.
- Its screw is now **M3 × 25**: one 5-piece pack of 25 mm from Voltaat ([VT-4524](https://www.voltaat.com/products/m3-stainless-steel-phillips-flat-head-screws-5-pcs?variant=51415734583613)).

### 4. Wire clearance

- The front cross piece of the arm's fork is **15 mm** in front of the lift servo (v16: 6 mm), and above the servo's top.
- The wire leaves the front of the servo straight out.

### Option: left claw straight on the servo's teeth (no metal disc)

*Dropped in v18; the files are no longer in the kits.*

![spline claw](images/v17_spline_claw.png)

`jaw_left_spline.stl` is in both gripper folders, for the silicone claw and the crab claw. It is the same left claw with the metal disc built in. Print it **instead of** `jaw_left.stl`.

- **Socket:** a Ø20 × 4 mm hub with a **25-tooth socket** that fits straight onto the grip servo's output shaft.
  - The RDS3225 has a standard 25T servo spline. The socket is drawn at 5.92 mm over the teeth and 5.30 mm at the roots, plus 0.05 mm per side.
- **Same height:** the hub fills exactly the space the disc used to. Its top sits on the same shoulder of the shaft, so the claw keeps its height and meshes with jaw_right as before.
- **One screw:** a countersunk M3 × 12 from below into the shaft's centre hole replaces the 4 × M3 × 12 into the disc.
- **The stub on the servo's other side** stays free: nothing of the head is within 12 mm of it.
- **`spline_test.stl`** (in `tough_resin/`): three sockets, 0.00 / 0.05 / 0.10 mm looser (1–3 notches). Print it first and push each onto the bare shaft. The claws use 2 notches; if another one fits better, change the size in the script and re-export.
- **Checks:**
  - the bare shaft sits in the socket with 0 contact;
  - the screw path is clear;
  - 41 checks of the claw against the head, the other claw (and the right silicone pad) and the servo over the whole travel: **0 collisions**.
- **Volumes:** 12.79 cm³ (crab) and 22.45 cm³ (silicone).

### Checks

- 868 part pairs across the arm's travel, both grippers and both builds: **0 collisions**.
- 42 screw paths: **0 blocked**.
- 15 bottle sizes from 44 to 66 mm pass the crab-claw grip check.
- Every STL is watertight.
- **TR300:**

  | Build | Silicone gripper | Crab claws |
  |---|---|---|
  | Swivel | 121 cm³ | 102 cm³ |
  | Fixed | 104 cm³ | 84 cm³ |

---

## v16: one online shop (Voltaat), countersunk screws, no washers

![v16 with crab claws](images/v16_crab.png)

v16 is re-cut for hardware that can be ordered online. All of it comes from [Voltaat](https://www.voltaat.com) (Doha, delivers in Qatar), about QAR 33:

| Item | Swivel build | Fixed build | Link | Price |
|---|---|---|---|---|
| Ball bearing 3 × 8 × 3 mm (VT-1666) | 8 | 8 | [3x8x3 ball bearing](https://www.voltaat.com/products/3x8x3-ball-bearing) | QAR 3 each |
| M3 flat-head (countersunk) screws, 8 mm, 5-pc pack (VT-4025) | 3 packs | 2 packs | [M3 flat head, 8 mm](https://www.voltaat.com/products/m3-stainless-steel-phillips-flat-head-screws-5-pcs?variant=48690528158013) | QAR 1 a pack |
| Same, 12 mm (VT-4026) | 2 packs | 2 packs | [12 mm](https://www.voltaat.com/products/m3-stainless-steel-phillips-flat-head-screws-5-pcs?variant=48690528190781) | QAR 1 a pack |
| Same, 20 mm (VT-4028) | 1 pack | 1 pack | [20 mm](https://www.voltaat.com/products/m3-stainless-steel-phillips-flat-head-screws-5-pcs?variant=48690528256317) | QAR 1 a pack |
| M3 hex nuts, 5-pc pack (VT-1327) | 3 packs | 2 packs | [M3 nuts](https://www.voltaat.com/products/m2-m3-m4-nut-5-pcs?variant=39571347964006) | QAR 1 a pack |

Tool: a long Phillips #1, for example the [Stanley PH1 × 150 mm](https://alannabi.qa/product/stanley-powerful-phillips-screwdriver-ph1x150mm/) from Al Annabi Electronics (QR 16). Al Annabi stocks no ball bearings and no loose M3 screws or nuts, and its M3 screw-and-washer kit is out of stock, so all the hardware comes from Voltaat.

### Crab claws for 200 ml and 330 ml bottles

![crab claws on a 330 ml and a 200 ml bottle](images/v16_crab.png)

![crab claws from above](images/v16_crab_plan.png)

The toothed gripper is now a pair of crab claws: two curved pincer fingers with teeth along the inside and pointed tips that meet. Inside each finger the teeth form a 90° V, the standard shape for gripping round parts (two V-shaped fingers facing each other, like a machinist's V-block). The bottle is held on four lines and centred, so one claw shape fits both sizes.

- **Each claw:** one curved finger, built light. The finger is hollow:
  - the toothed wall (3.3 mm) and the fingertip run its full 15 mm height;
  - they are joined by 1.8 mm top and bottom skins cut with S-diamond windows, and four slim posts along the curved back;
  - the palm and the gear disc have the same windows.

  Each claw is **11.0 cm³ (about 13 g of TR300)**, down from 24.4 cm³. The whole crab-claw build needs 92 cm³ of TR300, less than the silicone build (111 cm³). No rings, ribs or second level.

  ![light crab claw](images/v16_crab_light.png)
- **Sizes:** it centres anything from 44 to 66 mm. That covers 200 ml bottles (46–50 mm), 330 ml bottles (58–61 mm) and 65 mm cans. The tips pinch anything smaller and meet when fully closed (claw angle +5.34°).
- **Open:** -30°, about 93 mm between the tips.
- **Firmware:** `D 48` grips a 200 ml bottle and `D 59` a 330 ml bottle. It closes to the diameter minus 0.8 mm per side so the teeth bite.

  | Bottle | Claw angle | Tip gap |
  |---|---|---|
  | 44 mm | +1.1° | 11.3 mm |
  | 46 mm | -0.6° | 15.9 mm |
  | 48 mm | -2.3° | 20.5 mm |
  | 50 mm | -4.0° | 25.0 mm |
  | 58 mm | -10.4° | 42.4 mm |
  | 59 mm | -11.2° | 44.5 mm |
  | 60 mm | -12.0° | 46.6 mm |
  | 61 mm | -12.7° | 48.6 mm |
  | 65 mm | -15.7° | 56.5 mm |
  | 66 mm | -16.4° | 58.4 mm |

- **Checks:**
  - Every size from 44 to 66 mm touches both faces of both V's.
  - Nothing else of either claw touches the bottle.
  - The bottle slides in through the open jaws.
  - 762 part pairs, **0 collisions**; 42 screw paths, **0 blocked**.

### Ready to print: measurements, shrinkage, assembly guide

![assembly guide, step 6](images/v16_assembly.png)

- **3D assembly guide** (`v16/assembly-guide.html`): every step animated, with each bearing, screw and nut drawn at its real size and place. It also has the parts list, the fits table and a shrinkage calculator.
- **Shrinkage:** Phrozen doesn't publish a TR300 shrinkage figure, so `fit_test` is now a calibration coupon. Crossbar to block end is drawn 62.00 mm (X/Y); outside of the gauge pads is 56.60 mm (Z). Measure, then set the slicer scale to drawn / measured × 100 %.
- **Fit choices on the coupon:** bearing pockets 8.05 / 8.15 / 8.25, nut pockets 5.6 / 5.7 / 5.8, M3 holes 3.3 / 3.4 / 3.5. The parts use the middle size of each. Use the one that fits and re-export.
- **Polish:**
  - 0.4 mm lead-in chamfer on every bearing pocket.
  - Inner-ring rings reduced to Ø4.2, so they clear the bearing shields.
  - A vent through the swivel base floor, so it can't form a suction cup.
- **Pre-oriented STLs:** each file is tilted, with every blind pocket opening upward and its lowest point at z = 0. Import them as they are and auto-support them.

  | File | Tilt | Height |
  |---|---|---|
  | `tough_resin/fit_test.stl` | x 90°, x 15° | 60.4 mm |
  | `tough_resin/arm.stl` | y 30°, x 15° | 87.3 mm |
  | `tough_resin/follower.stl` | y 30°, x 15° | 63.8 mm |
  | `tough_resin/head.stl` | y -90°, x 20° | 68.4 mm |
  | `tough_resin/base.stl` | y -90°, x 15° | 53.9 mm |
  | `tough_resin/pedestal.stl` | y -90°, x 15° | 74.6 mm |
  | `gripper_silicone/jaw_left.stl` | x 30° | 69.6 mm |
  | `gripper_silicone/jaw_right.stl` | x -30° | 69.4 mm |
  | `gripper_teeth/jaw_left.stl` (crab claw) | y 45° | 81.7 mm |
  | `gripper_teeth/jaw_right.stl` (crab claw) | y 45° | 82.7 mm |

- **Fits:**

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
  | Disc gauge, inside | 51.60 | servo disc face to disc face | must match your servo |
  | Gear mesh | teeth 0.25 thin, centres +0.3 |  | about 0.7 mm backlash |

- **Checks:** 754 part pairs, **0 collisions**; 42 screw paths, **0 blocked**.

### What changed

- **Bearings: 3 × 8 × 3 instead of 623ZZ.** Each hinge boss is now 10 mm wide (two 3 mm bearings and a 4 mm shoulder) instead of 14.
- **No washers, and nothing metal touches a bearing.** The 3 × 8 × 3's inner ring is smaller than an M3 nut, so printed 4.4 mm rings on the cheeks press only the inner rings.
  - **Hinges** (S2, G1, G2): a countersunk M3 × 20 sits flush in a printed cone on one cheek and threads into a nut in a hex pocket on the other.
  - **Right claw:** now a clevis like the hinges. One bearing sits in the bottom of its knuckle and one in the top. A thin printed arm of the head runs under it, so a printed ring presses each inner ring. The M3 × 20 goes up from below into a nut in the column.
- **Every screw is a countersunk M3 in one of three lengths:**

  | Job | Screw | Swivel build | Fixed build |
  |---|---|---|---|
  | Printed parts to the servo discs (hub rings keep the tip 3 mm into the disc) | M3 × 8 | 12 | 8 |
  | Set screws in the servo cups | M3 × 8 | 3 | 2 |
  | Left claw to the grip servo's disc | M3 × 12 | 4 | 4 |
  | Base or pedestal to the car | M3 × 12 | 4 | 4 |
  | Hinges and right claw | M3 × 20 | 4 | 4 |
  | **Total screws** | | **27** | **22** |
  | **Nuts** | | **11** | **10** |

- **Swivel servo upside down** (output disc at the bottom). The base screws to the output disc from below, before the servo slides into the pedestal. On the top disc it only sits in a centring collar, so there are no screws you can't reach. Firmware: `firmware/clamp_arm_v16/` (`YAW_DIR = -1`).
- **Fixed base:** the four car holes are moved out from under the servo cup, so a straight screwdriver reaches them.
- **Fix for v14 and v15:** the arm's G1 boss and both ends of the follower had their bolt bore plugged by the link's 2 mm web. v16 cuts the bores after joining the link. If you printed a v14 or v15 arm or follower, drill each boss through with a 3.5 mm bit.
- **Checks:** 754 part pairs, **0 collisions**, for both grippers and both builds. **42 screw paths** checked through the parts they pass, **0 blocked**. Every STL is watertight.
- **Resin** is about the same as v15:

  | Build | Silicone gripper | Toothed clamp |
  |---|---|---|
  | Swivel | 111 cm³ | 92 cm³ |
  | Fixed | 94 cm³ | 75 cm³ |

- **`fit_test`:** three 3 × 8 × 3 pockets (8.05 / 8.15 / 8.25 mm), a countersink and a nut pocket. The disc gauge has the same 4 countersunk holes as the parts.

---

## v15: one shop, no washers

![v15](images/v15_teeth.png)

Everything comes from SmartQat (Gulf Market, Gharaffa, Doha):

| Item | Qty | Link | Price |
|---|---|---|---|
| M3 socket-head screw + nut box, 340 pcs, 4–25 mm | 1 | [Screw and nuts box M3 (340 PC)](https://smartqat.com/collections/3d-printer-spare-parts-qatar/products/screw-and-nuts-box-m3) | QAR 45 |
| 623ZZ bearing, 3 × 10 × 4 mm | 8 | [Ball Bearing 623ZZ 3x10x4mm](https://smartqat.com/products/ball-bearing-624zz-3x10x4mm-qatar) | QAR 5 each |

### What changed in the hardware

- **No washers anywhere.**
  - **Hinges** (S2, G1, G2): each cheek has a printed boss. One boss has a counterbore the bolt head sits in; the other has a hex pocket that holds the nut, so you don't need a wrench on it.
  - **Right claw:** a second M3 nut, run up to the bolt head, is the spacer that presses the bearings' inner rings.
- **Only five screw lengths,** all in the box. All four hinge bolts are now M3 × 25 (v14's right claw used × 20).

  | Job | Screw | Swivel build | Fixed build |
  |---|---|---|---|
  | Printed parts to the servo discs | M3 × 6 | 16 | 8 |
  | Set screws in the servo cups | M3 × 8 | 3 | 2 |
  | Left claw to the grip servo's disc | M3 × 10 | 4 | 4 |
  | Base or pedestal to the car | M3 × 12 | 4 | 4 |
  | Hinges | M3 × 25 | 4 | 4 |
  | **Total screws** | | **31** | **22** |
  | **Nuts** | | **12** | **11** |

- **`fit_test`** gains a nut pocket and a head counterbore, so you can check both before printing the rest.
- **Checks:** 754 part pairs, **0 collisions**, for both grippers and both builds. Every STL is watertight.
- **Resin:** TR300 is about the same as v14:

  | Build | Silicone gripper | Toothed clamp |
  |---|---|---|
  | Swivel | 110 cm³ | 91 cm³ |
  | Fixed | 94 cm³ | 75 cm³ |

---

## v14: slim, windowed, two grippers

| Toothed bottle clamp | Silicone gripper |
|---|---|
| ![teeth](images/v14_teeth.png) | ![silicone](images/v14_silicone.png) |

### What changed

- **Thinner, and hollowed with one window language.** Every part uses S-curved diamond windows, down to the small follower link.

  | Part | v13 | v14 |
  |---|---|---|
  | Fork plates | 5 mm | 3.5 mm |
  | Servo cups | 3 mm walls | 2 mm walls, windows in every wall |
  | Clevis cheeks | 3 mm | 2.5 mm |
  | Pivot bosses | | 2.5 mm walls around the bearings |
  | Arm and follower | solid | I-sections: a solid rim around a windowed web |
  | Floors | 4 mm | 3 mm, with windows |
  | Pedestal | solid block | two thin legs |

- **Sized for the real load.** A full 500 ml bottle is 0.56 kg.
  - **Arm beam:** 5.7 MPa at three times that load.
  - **Shoulder fork:** 6.6 MPa even with the servo stalled.
  - **Follower link:** 1.4 MPa.
  - **For scale:** TR300 breaks at about 60 MPa.

### Resin per part (cm³)

| Part | v13 | v14 |
|---|---|---|
| arm | 27.1 | **11.4** |
| follower | 11.0 | **6.1** |
| head | 30.2 | **19.1** |
| base (swivel / fixed) | 30.1 / 24.4 | **19.4 / 15.5** |
| pedestal | 25.2 | **12.5** |
| silicone claws, each | 21.8–22.7 | **20.0–20.6** (the blade must keep its size for the silicone) |
| toothed jaws, each | – | **10.3–11.0** |

### Resin per build (TR300, cm³)

| Build | Silicone gripper | Toothed clamp |
|---|---|---|
| A, with swivel | **109** (v13: 168) | **90** |
| B, no swivel | **93** (v13: 137) | **74** |

### The two grippers

Both use the same head, knuckles, bearings and screws.

- **Silicone** (`gripper_silicone/`): the pads and 55 mm fingers, with a squeeze the camera can read.
- **Toothed clamp** (`gripper_teeth/`): simple and rigid, made for bottles.
  - **Shape:** each jaw is two C-shaped rings of teeth (1.3 mm teeth, 3.2 mm apart), 31 mm apart vertically and joined by three ribs.
  - **Grip:** together the jaws wrap about 240° of a 65 mm bottle. The teeth bite the label, so the bottle can't slide down.
  - **Small things:** the front ends meet to pinch them.
  - **Opening:** 0–86 mm at the tips.
  - **Firmware:** set `TEETH = true`.

### Checks

- **Collisions:** 754 part pairs, **0 collisions**, for BOTH grippers and both builds.
  - **Grip:** 5 claw angles each, plus the bottle.
  - **Arm:** −45°, −35°, 0°, +25° and +45°.
  - **Swivel:** −90°, 0° and +90°, with the arm down.
- **Disc joints:** all sit face-to-face (0 mm³).
- **STLs:** every file is watertight.
- **Lift torque:** 14.8 kg·cm with a bottle, against a servo rating of 25.
- **The collision checks now run in 3 worker processes.** An earlier run filled memory and crashed the machine.

Print `fit_test` first, as in v13 (disc gauge plus 623ZZ pockets).

---

## v13: real servo, real hardware, level gripper

![v13 lifted and swivelled, gripper still level](images/v13_A.png)

### The servo, as it really is

Source: the seller's dimension drawing on the [kitsguru RDS3225 page](https://kitsguru.com/products/rds3225-180-degree-servo-motor), and the disc size from [Mathaelectronics](https://www.mathaelectronics.com/product/aluminum-metal-servo-arm-25t-metal-horns-round-type-disc/).

- **Body:** the RDS3225 is a plain 40 × 20 × 40 mm box with **no ears**. Its shaft is 10 mm from one end.
- **Discs:** a round metal disc sits on the 25T output spline. A matching disc sits on the idler shaft on the opposite face, on the same axis.
- **Disc faces:** the two outer faces are about 51.6 mm apart (55.6 mm bracket assembly minus 2 × 2 mm of bracket).
- **v13 never touches the spline.** Moving parts bolt to the discs with 4 M3 screws. Every printed interface has 8 holes on a 14 mm circle, so the disc can go on the spline in any position.
- **The shoulder and the swivel use both discs**, so each servo carries its load on both of its bearings.
- **Servo bodies sit in printed cups** that hold their far end, each with one M3 set screw.

### Hardware from Doha

Both items are from [SmartQat](https://smartqat.com/collections/bearings-springs) (Gulf Market, Gharaffa, Doha):

| Item | Qty | Price |
|---|---|---|
| 623ZZ bearing, 3 × 10 × 4 mm | 8 | QAR 5 each |
| M3 socket-head screw + nut box, 340 pieces, 4–25 mm | 1 | QAR 45 |

- **Every passive pivot is the same joint.** An M3 bolt passes through **two 623ZZ** pressed into the moving part. The bolt clamps only the bearings' inner rings between two printed cheeks, and a nut closes it.
- **The joints:**
  - **S2:** base to follower.
  - **G1:** arm to head.
  - **G2:** follower to head.
  - **jaw_right:** turns on two bearings, with the nut trapped in the head's column.
- **Screw count:**

  | Build | M3 screws | Nuts |
  |---|---|---|
  | A (swivel) | 31 | 11 |
  | B (fixed) | 22 | 10 |

  `PRINT_LIST.md` gives every length.

### Parts

| Part | What it is |
|---|---|
| `arm` | a fork bolted to both lift-servo discs, a beam, and the G1 boss with 2 bearings |
| `follower` | the parallel bar, 2 bearings in each end; it keeps the gripper level |
| `head` | grip-servo cup, the G1/G2 clevis, and the column for jaw_right |
| `jaw_left`, `jaw_right` | v12's claws with the loose mesh (0.25 mm thin teeth, centres 0.3 mm apart). jaw_left bolts to the grip servo's output disc. |
| `base` | lift-servo cup and the S2 clevis. Swivel kit: a fork bolted to both swivel-servo discs. Fixed kit: 4 holes to the car. |
| `pedestal` | swivel build only: a cup for the swivel servo's far end, screwed to the car |
| `fit_test` | print first |
| `FLEX_left`, `FLEX_right` | the same silicone pads and fingers |

- **TR300 resin:**

  | Build | v13 | v12 | v9 |
  |---|---|---|---|
  | A (swivel) | **168 cm³** | 118 | 314 |
  | B (fixed) | **137 cm³** | 100 | 201 |

- **Lift torque:** 15.2 kg·cm with a 500 ml bottle, against the servo's 25.
- **Checks:** 447 part pairs, **0 collisions**, across both builds.
  - **Grip:** 5 claw angles, plus the bottle.
  - **Lift:** −45°, −35°, 0°, +25° and +45°.
  - **Swivel:** −90°, 0° and +90°, with the arm fully down.
  - **Disc joints:** all three sit face-to-face on their discs (0 mm³ overlap).
  - **STLs:** every file is watertight.

### Before printing everything

The disc numbers come from the drawing and seller listings, not from your servo. Print `fit_test` first:

- **Disc gauge:** a fork that must sit flat on both discs of a servo with its holes lining up. If it doesn't, measure the face-to-face distance and the hole circle, set `DISC_FACE` and `DISC_HOLE_R` at the top of `../cad-source/clamp_arm_v13.py`, and re-run it.
- **Bearing pockets:** three pockets at 10.05, 10.15 and 10.25 mm. v13 uses 10.15; pick the one that holds a 623ZZ with a firm push.

---

## v12: simple, screwed together, loose gears

![v12 holding a bottle](images/v12_A.png)

| | v9 (what we printed) | v12 |
|---|---|---|
| TR300 parts, swivel build | 13 | **5**: arm, jaw_left, jaw_right, base, pedestal |
| TR300 parts, fixed build | 10 | **4**: arm, jaw_left, jaw_right, base |
| Silicone parts | 2 | 2 (the same pads and fingers) |
| Joints | 9 snap joints | **one printed pin** (jaw_right) and the servo shafts |
| Gears | 4 (2 grip + 2 swivel) | **2 toothed claw knuckles**, nothing else |
| Hardware | none (snap fits) | **10 × M2.5** (8 for the fixed build) + each servo's centre screw |
| TR300 resin, swivel build | 314 cm³ | **118 cm³** (−62 %) |
| TR300 resin, fixed build | 201 cm³ | **100 cm³** (−50 %) |

### What changed

- **Gripper:**
  - **Two claws, each one piece.** A claw is a toothed knuckle, a talon-shaped arm and the blade the silicone slides onto.
  - **Left claw:** sits on the grip servo's spline.
  - **Right claw:** turns on a printed pin under the deck. The left claw's thin lip holds it up, so it needs no screw.
  - **The two knuckles mesh directly.** Gears, idlers, racks and rails are all gone.
- **The friction fix:** v9's gears were cut with only 0.12 mm backlash per gear and no extra room between centres, and resin teeth print fat.
  - **Thinner teeth:** v12 cuts each knuckle's teeth 0.25 mm thinner.
  - **Wider spacing:** it sets the knuckles 0.3 mm further apart. That's about 0.7 mm of total backlash, roughly 3× v9.
  - **Other clearances:** the pin has 0.35 mm radial clearance, with 0.35–0.4 mm gaps above and below the claw.
  - **The cost:** the pads can wobble about ±1.3 mm when nothing is in the grip. It disappears once they squeeze.
- **Arm:** one swan-neck piece from the shoulder hub to the gripper deck. The parallelogram follower link is gone.
  - **The gripper is level at the pick angle (−35°)** and tips up as the arm rises: at +10° it holds a bottle tilted 45°.
  - If you want it level all the way up, one extra link can be added back later.
- **Swivel:** the base sits straight on the swivel servo's spline.
  - **Gone:** the ring gear, pinion, post and silicone clip.
  - **Range:** ±90°.
  - **The catch:** the servo's own output bearings carry the arm, so swing with the bottle held low.
- **Hardware:** M2.5 throughout.
  - **Servo ears:** 2 diagonal screws per servo into 2.2 mm pilot holes.
  - **Car mounting:** 4 screws to the car.
  - **Servo outputs:** each servo's own centre screw holds its printed spline hub.
- **Look:** a swan-neck arm, talon-shaped claws and a few large S-curved diamond windows (the silicone's motif). No busy lattices.
- **Grip range:**

  | | Range |
  |---|---|
  | Pad opening | 36–87 mm |
  | Fingertip opening | 0–116 mm |
  | Pad force | about 20 N each, at the servo's full torque |

  The pads are parallel at a 65 mm bottle and tilt a little either side.

### Checks

- **Collisions:** 311 part pairs, 0 collisions, across both builds.
  - **Grip:** fully open, −6°, bottle, +7° and fingertips pressed.
  - **Arm:** −45°, −35°, 0°, +25° and +45°.
  - **Swivel:** −90°, 0° and +90°.
- **Silicone on the claws:** 0.00 mm³ overlap.
- **STLs:** every file is watertight.
- **Lift torque:** 15.8 kg·cm with a 500 ml bottle, against a servo rating of 25.
- **Print `spline_test` first.** v12 is drawn for its 2-notch socket (0.15 mm).

---

## v11: one pattern language, full shapes

![v11 close-up](images/v11_A.png)

You picked style C from this board (`images/v11_style_board.png`):

![style board](images/v11_style_board.png)

| Part | v10 | v11 |
|---|---|---|
| Arm links | bowed "bone" bars with Voronoi holes | **leaf-shaped bodies** (32 mm and 26 mm wide), a diamond field in the web and a 4 mm rim standing proud on the outer face |
| Head deck | an H of narrow strips | **one broad deck** spanning both rails, with a diamond field around the servo and cowl |
| Head cheeks | struts with a window | **shield-shaped plates** with diamonds |
| Rails | T-section | full 12 mm plates with diamond windows |
| Jaw arms | 16 mm flange, a few holes | **28 → 16 mm wing-shaped flange** with a long diamond lattice. The jaw spines carry a row of diamond windows. |
| Cowl | 4 slots | diamond lattice on both sides |
| Base walls (both builds) | struts with slots | **full shield-shaped plate, cheek and rear wall** with diamond fields |
| Floors, pedestal deck | Voronoi | diamonds |
| Turntable ring gear | 5 spokes | **crossing-spiral rosette**, cut through the floor where no wall stands |
| Grip pinion | 6 round holes | rosette web |

- **Rules for every pattern:**
  - Webs of at least 3 mm.
  - Solid rims of 3–4.5 mm.
  - Every window corner rounded, because TR300 is notch-sensitive.
  - Every pocket open, so no resin traps.
- **Mechanics are v10's:** the rack-and-pinion gripper, twist-lock pins, flex-clip swivel and resin fits are unchanged.
- **Print the fit-test coupons first**, as in v10.
- **Resin use:** full shapes cost material. TR300 for design A is 307 cm³ (v10: 287, v9: 314) and for design B 211 cm³ (v10: 186).
- **Lift torque:** 16.9 kg·cm with a 500 ml bottle, against a servo rating of 25.
- **Checks:** 455 part pairs, 0 collisions, across grip, arm (−45°, 0°, +45°) and swivel (±67°) in both builds.
  - **Fixed shoulder floor:** trimmed to the cheek face, so the wider follower clears it at full arm-down.
  - **STLs:** every file is watertight.

---

## v10: made for TR300, joints that fit

![v10 gripper close-up](images/v10_A.png)

### The material

Phrozen TR300 datasheet, 30 min UV cure:

| Tensile | Elongation at break | Modulus | Notched Izod | Hardness | Density | HDT |
|---|---|---|---|---|---|---|
| 59.9 MPa | 3.9 % | 3444 MPa | 22.1 J/m | 80 Shore D | 1.17 g/cm³ | 160 °C |

- **Strong and stiff but brittle:** it breaks at 3.9 % stretch.
- **Why the v9 snap barbs failed:** a barb has to bend 1.5–3 % to click in. That's most of TR300's limit, before counting print error, so the barbs either cracked or didn't close.
- **v10 rule:** no printed TR300 feature flexes during assembly. Wherever something must bend, it's Tenacious Flex.
- **Skip the heat post-cure:** it drops the elongation to about 2.6 %.
- **Your 15 min cure is fine.** Cure dry, not under water.

### Why resin fits come out tight

- **Holes print small, pins print big.** Light bleeds past the edge of each layer and the resin shrinks as it cures.
- **Thick walls shrink holes more.** More material contracts around them, so a hole in a big boss closes more than the same hole in a thin plate.
- **First layers close holes.** They are over-exposed, so a hole printed straight on the plate gets smaller. Print on supports.
- **Hole direction matters.** Holes standing upright in the slicer come out round. Holes lying flat go slightly oval, and support marks make it worse.
- **Leftover resin glues joints.** Resin left in a hole cures solid during post-cure. Clear every hole with a pick after the wash, before curing.

### v10 fits

| Fit | v9 | v10 |
|---|---|---|
| Moving pins, radial | 0.10 mm (hole = pin + 0.2) | **0.30 mm** (hole = pin + 0.6) |
| Axial play at pivots | 0.20 mm | 0.30 mm |
| Rack tongue in rail, per side | n/a | 0.30 mm |
| Swivel post in bore | snap post | 0.20 mm, plain |
| Servo spline sockets | 0.05 mm | **0.15 mm** |
| Gear backlash, gripper | 0.20 mm per gear | 0.20 mm on the pinion + 0.20 mm on each rack |
| Cowl in deck groove | 0.05 mm press | 0.10 mm slip |
| Servo ear pilot holes | 2.5 mm | 2.6 mm |
| Swivel gears | 0.12 mm per gear | unchanged (0.24 mm total is enough at module 1.5) |

Your printer and exposure decide the real numbers, so **print `fit_test_A_holes`, `fit_test_B_pins` and `spline_test` first**.

**Coupon A:**
- **Pin holes:** four holes for the 6 mm pin at 0.20, 0.25, 0.30 and 0.40 mm, marked with 1–4 notches.
- **Twist-lock hole:** one, matching the arm pivots.
- **Rail grooves:** two, at 0.25 and 0.35 mm.

**Coupon B:**
- **Test pin:** the 6 mm pin for coupon A's holes.
- **Twist-lock pin:** one, to try in the twist-lock hole.
- **Rack tongue:** one sample, to slide in the rail grooves.

`PRINT_LIST.md` says which value to change in `../cad-source/clamp_arm_v10.py` if your result is different.

### Joints (all printed, no hardware)

| Joint | v9 | v10 |
|---|---|---|
| **Gripper** | four-bar: 2 gears, 2 idlers, 8 snap pins | **rack and pinion**: a 16-tooth module-2 pinion on the grip servo drives two racks in opposite directions. Each rack, its arm and its jaw are **one part** with a dovetail tongue, sliding in a rail under the deck. |
| **Arm pivots G1, G2, S2** | 5 mm snap pins with barbs | **6 mm twist-lock pins.** Two lugs pass through two keyways with the link held straight up (90°). The working range is ±45°, so the lugs can't line up with the keyways again. |
| **Swivel** | four-finger snap post | **plain 16 mm post** in a plain bore. A **Tenacious Flex clip** stretches over the post end from below. |
| **Servo outputs** | 25T spline hubs | same hubs at 0.15 mm, held by each servo's centre screw |

- **Why rack and pinion:**
  - **v9 couldn't be assembled.** Its gripper idler sat between the jaw tab and the palm and needed to go in from two directions at once.
  - **The gripper goes together one way:**
    1. Slide the racks into the rails from the ends, flush with the rail ends (the centre position).
    2. Push the pinion up between them onto the servo shaft.
    3. Fit the centre screw.
  - **The jaws move in a straight line:** fingertip gap = 39.5 + 2·s and the pinion turns s/16 rad. The firmware's grip mapping is linear.
- **Swivel clip:**
  - **Fits the access hole:** it's Ø22 mm and passes through the 25 mm hole under the pedestal.
  - **No drag:** it sits with 0.1 mm play, so the rubber adds no friction. The arm's weight keeps the turntable down, and the clip only stops it lifting off.
- **No resin traps:** every pocket is open, including the pedestal hub's annular slot and the head's cross ties.

### Lighter and stronger where it counts

Volume of tough resin per part. Fit tests are not included.

| Part | v9 | v10 |
|---|---|---|
| Main link | 17.3 | **12.4** (Voronoi web, thick bosses only at the joints) |
| Follower link | 8.8 | **6.7** |
| Pedestal | 79.1 | **69.4** (Voronoi floor and deck, open hub slot) |
| Swivel turntable | 84.9 | **75.6** (5-spoke ring gear, 5.5 mm tooth face, Voronoi floor) |
| Fixed shoulder | 56.2 | **50.0** (windows in every strut) |
| Head + cowl | 64.8 | **62.2** (T-section rails, Voronoi cheeks, open cross ties, 1.8 mm cowl) |
| Gripper moving parts | 49.7 | **55.0** (pinion + two rack-jaws, vs 2 gears + 2 idlers + 2 jaws) |
| **Total, design A** | **313.9** | **286.8 cm³ (−8.6 %)** |
| **Total, design B** | **201.3** | **186.3 cm³ (−7.5 %)** |

- **The jaws are slightly heavier on purpose.**
  - **The stall load:** at full stall the servo pushes each rack with up to about 76 N. The left jaw reaches 93 mm across the pinion.
  - **The new arm shape:** each arm is an L-section, a 3 mm upright web plus a horizontal Voronoi flange 16 mm wide at the rack, deep in the squeeze direction.
  - **The result:** a stalled servo now loads the arm root to about half of TR300's tensile strength. A normal 2 mm squeeze is about 10 %.
- **Spine windows:** the spines have windows through them. Their top and bottom chords carry the squeeze.
- **Lift torque:** 16.5 kg·cm with a 500 ml bottle, against a servo rating of 25. The jaws sit 6 mm further forward than in v9.

### Checks and files

- **Collisions:** 455 part pairs, 0 collisions, across grip, arm and swivel positions in both builds.
  - **Grip:** fully open, bottle at 65 mm, centre, and fully closed with the tips 3.5 mm past touching.
  - **Arm:** −45°, 0° and +45°.
  - **Swivel:** ±67°.
- **Silicone on the jaws:** 0.00 mm³ overlap.
- **STLs:** every file is watertight.
- **Firmware:** `firmware/clamp_arm_v10/clamp_arm_v10.ino`.
  - **Build switch:** `HAS_SWIVEL = false` for design B.
  - **Grip command:** `G <mm>` is the fingertip gap.
  - **Before assembly:** centre the grip servo, then fit the pinion with both racks flush with their rail ends.

---

## v9: snap-fit everything

![v9 gripper close-up](images/v9_A.png)

| Joint | v8 | v9 |
|---|---|---|
| Arm pivots G1, G2, S2 | M4 bolts | 5 mm snap pins built into the head and shoulder cheeks, with a 1 mm collar as the spacer |
| Finger four-bar (4 joints) | M3 bolts | 4 mm snap pins built into the jaws (crank pin up, idler pin down) and the palm |
| Gear B axle | M4×40 bolt | 6 mm snap pin hanging from the head column. Gear B slides in under gear A and pushes up until it clicks. |
| Swivel | M8 bolt + 2 × 608ZZ + spacer | 16 mm four-finger snap post under the turntable, in a plain 20 mm-long bore in the pedestal. The ring gear sits on the hub top as the thrust face. Grease it lightly. |
| Servo outputs | metal horns + 12 M3 screws | printed 25T spline hubs on the main link, gear A and the pinion, held by each servo's own centre screw |
| Servo ears | M3 screws + nuts | the screws from the servo box, self-tapped into 2.5 mm pilot holes |
| Servo cowl | tape | presses into a groove in the deck |

- **How a snap pin works:** a slotted pin (male) with a barb at the tip. The slot lets the barb squeeze through the plain hole (female, 0.2 mm larger than the pin),
  then it springs open behind the part. The joint still rotates. Tines are 8–10 mm long, so the resin flexes only about 1.5 %.
  To take a joint apart, pinch the barb and pull.
- **Non-printed parts left:** the servos and the screws in their box, plus whatever holds the base to the car (4 screws or zip ties).
- **Print `spline_test` first.** It has three servo-shaft sockets (1, 2 and 3 notches = 0.00, 0.05 and 0.10 mm clearance). Use the snuggest one that
  pushes on. If none fits, set `SPLINE_CLR` (or `SPLINE_OD` / `SPLINE_ROOT`) in `../cad-source/clamp_arm_v9.py` and re-export. The 25T spline size is assumed, not measured.
- **Checks:** 574 part pairs across both builds with the new pins, hubs and post, 0 collisions. All print files are watertight.
  The cowl presses into its groove with 0.05 mm of grip per side.
- **Firmware:** unchanged, `firmware/clamp_arm_v7/` (`HAS_SWIVEL = false` for design B). Centre the servos before pushing the hubs on.

---

## v8: longer fingers, two builds

![v8 design A pinching a small cube](images/v8_A.png)

- **Fingers:** all silicone, **55 mm past the rigid jaw** (v6: 34 mm). The height is back to the low taper, 19.5 mm at the root
  to 11 mm at the tip. They're 17 mm thick at the root, which takes the bending, and 8 mm at the tip, which stays thin for small things.
  - **Holes:** three S-curved diamond cells near the tip on the inner face, and slots along the middle of the root.
  - **Stiffness:** a 1 N pinch bends the tip about 3.16 mm, fine for light objects. The tips stand 1 mm proud, so they meet first.
- **Pad:** S-curved diamond lattice, about 6.0 N/mm. The silicone slides onto the jaw from the front.
- **Builds:** A has the swivel (3 servos, pedestal, about 384 ml tough resin). B has no swivel (2 servos, fixed shoulder, 4 × M3, about 249 ml).
  Both use about 55 ml of Tenacious Flex.
- **Checks:** 574 part pairs across both builds, 0 collisions. Silicone-on-jaw overlap: 0.0 mm³.
  Lift torque is 15.6 kg·cm with a 500 ml bottle.
- **Firmware:** `firmware/clamp_arm_v7/` (set `HAS_SWIVEL = false` for design B). `../cad-source/make_print_kit_docs.py` rebuilds the print lists.

---

## v7: taller fingers, two builds

![v7 design A pinching a small cube](images/v7_A.png)

| | Design A: with swivel | Design B: no swivel |
|---|---|---|
| Servos | 3 (swivel, lift, grip) | 2 (lift, grip) |
| Mounting | pedestal on the car, ±67° swivel | fixed shoulder bolts to the car, 4 × M3 |
| Extra parts | pedestal, turntable, pinion, spacer, 2 × 608ZZ, M8 bolt | none |
| Resin (approx.) | 384 ml tough + 56 ml Tenacious Flex | 249 ml tough + 56 ml Tenacious Flex |

- **Fingers:** all silicone, **34.9 mm tall all the way to the tip** (v6 tapered from 19.5 to 10.5) and 38 mm past the blade.
  Each has **3 S-curved diamond cells** on the inner face and **4 slots** along the middle of the spine. The slots sit where they
  cost almost no bending stiffness. A 1 N pinch bends the tip about 1.51 mm, stiffer than v6 despite more holes.
- **Pad:** S-curved diamond lattice, about 6.0 N/mm (from the `../cad-source/lattice_fe.py` beam model). The silicone slides onto the jaw from the front.
- **Checks:** 574 part pairs across both builds, 0 collisions. Silicone-on-jaw overlap: 0.0 mm³.
  Lift torque is 15.7 kg·cm with a 500 ml bottle.
- **Firmware:** `firmware/clamp_arm_v7/`. Set `HAS_SWIVEL = false` for design B.

---

## v6: slide-on silicone, all-silicone fingers, S-curved diamond lattice

![v6 pinching a small cube](images/v6_render.png)

Everything to print is in **`print_kit/`** (and `print_kit_v6.zip`). See `print_kit/PRINT_LIST.md`.

- **Rigid jaw (tough resin):** the plain v2-style blade and spine, with no finger core. A groove with a 45° lower face runs along
  the blade's outer face. It's open at the front and closed at the rear.
- **Silicone piece (Tenacious Flex 70A), one per side:**
  - **Fitting:** slide it onto the blade from the front. Its bead runs in the groove and stops at the closed end. The spine overhangs and
    the silicone floor under the blade stop it moving up or down.
  - **Pad:** four **S-curved diamond** cells, about 6.0 N/mm with 5.1 mm of travel. One more cell continues across the bridge.
  - **Finger:** all silicone, 34 mm past the blade, 12 mm thick at the root tapering to 8 mm. The root is solid for stiffness, then two
    diamond cells sit near the tip where it touches things (about 3.1 N/mm), then a solid fingertip. A 1 N pinch bends the tip about
    1.8 mm, which suits light objects. The tips stand 1 mm proud, so they meet first.
  - **Printing:** it prints standing up on its flat bottom with no supports. All walls are vertical and at least 1.0 mm.
- **Why S-curves:** straight diamond walls get squashed end-on. A beam model of the pattern (`../cad-source/lattice_fe.py`) puts the
  v4 pad at **about 22 N/mm**. My earlier hand estimate of 2.9 N/mm ignored that and was wrong. Curving each wall into a
  symmetric S makes it bend instead, so the v6 pad is about 3.6× softer and the servo can push it most of the way through its travel.
- **Checks:** 534 part pairs across all three axes, 0 collisions. Silicone-on-jaw overlap: 0.0 mm³.
  Lift torque is 15.5 kg·cm with a 500 ml bottle.
- **Firmware:** `firmware/clamp_arm_v4/`, where `G` is the fingertip opening (0–81 mm).

---

## v4: v2 clamp + two tall fingers, one silicone piece per side

![v4 pinching a small cube with the fingertips](images/v4_render.png)

**What stays from v2:** everything except the two fingers and their sleeves. That's the pedestal, swivel gears, turntable, lift links,
head, cowl, the gears with 40 mm cranks, and the idlers.

**What's new:**
- **Rigid finger (tough resin):** the v2 blade and spine, plus a knuckle and a thin finger core (3.5 mm thick, 18 → 9 mm
  tall) that runs **49 mm past the clamp pad**.
- **One flexible piece per side (Tenacious Flex 70A):**
  - **Pad:** three large diamond cells, about 2.9 N per mm with 5.1 mm of travel.
  - **Bridge:** a solid section over the knuckle.
  - **Finger:** three smaller diamond cells (about 2.4 N per mm, 1.5 mm of travel) and a solid fingertip pad.
  - **Fingertips first:** the fingertip skin stands 1 mm proud of the pad skin, so the tips meet first and pinch small things.
- **Printable:** the piece is an open-top U-channel with a flat bottom. Every wall is vertical and at least 1.0 mm, so it **prints standing
  up with no supports**. Its flat bottom is the lowest point of the gripper, so the fingertips touch the floor first.
- **Fitting:** push it up onto the finger from below. A 45° bead clicks into a groove on the blade and the finger core, and the
  spine overhangs stop it at the top.
- **Reading it:** from above, the open cell tops show the diamonds flattening. The spine edge with 4 mm ticks is the zero line for the pad.

| | |
|---|---|
| Fingertip opening | 0–81 mm (pads 2 mm wider) |
| Lift torque, arm level, 500 ml bottle | 15.7 kg·cm (servo 25 kg·cm at 6.8 V) |
| Gripper head, all in | 256 g |
| Checks | 534 part pairs across all three axes, 0 collisions. Silicone-on-finger overlap: 0.0 mm³. |

**Print:** `v04/stl/finger_left/right` in tough resin, and `FLEX_left/right` in Tenacious Flex, upright on the flat bottom with
no supports. Wash 2–3 min (ethanol preferred) and cure 10–15 min under water.
**Firmware:** `firmware/clamp_arm_v4/` has the same commands as v2. `G` is now the fingertip opening in mm.

---

## v3: pressure-mapping grommet jaws

![v3 gripping a ball](images/v3_render.png)

**What changed from v2:** only the gripper. The pedestal, swivel gears, turntable, links,
head and cowl are the v2 parts.

- **Wide jaws:** each jaw is a 65 × 45 mm honeycomb paddle (about 29 cm² of gripping face) on a 60 mm crank. Free
  grommet tips open from 0 to **113 mm** (v2: 83 mm).
- **20 grommets per jaw**, in Siraya Tech **Tenacious Flex 70A**. Each one is a hollow ring (Ø10, 1.1 mm wall) with a flat
  8 mm contact cap. Two barbed feet snap through a 6.7 mm slot in the jaw's front plate.
- **Pressure display:** a 1.4 mm strip runs from the inside of each ring's cap back through the jaw. When free, it sits
  flush with the jaw's outer face. When the ring squashes, the strip pokes out by exactly the squeeze. The 40 strips
  on the jaw backs are a pin-art pressure map: a bottle lights up the middle columns, a ball a round blob, and a box
  all 20. The top row's open ring ends show the oval squash directly from above, and the outer top edge has 4 mm ticks for scale.
- **Stiffness:** about 1 N per mm per grommet (estimated, thin-ring theory with E = 10 MPa from the data sheet), with up to
  5 mm of travel. Grip ≈ k × the sum of all strip protrusions. When every grommet bottoms out, the fingers stop at a
  safe distance, so squeezing with nothing in the jaws can't crash the cranks.
- Lift torque is 15.9 kg·cm with a 500 ml bottle (servo: 25 kg·cm at 6.8 V).
- The grip servo can push about 20–30 N per jaw depending on opening. A bottle (4 grommets per jaw) can use the full
  5 mm of travel. A box (all 20) stalls the servo at about 1.3 mm. The strips show where it stopped.
- Checked: 566 part pairs across all three axes, 0 collisions. Grommet-in-jaw fit: 0.08 mm³ overlap per grommet.

![v3 jaws from above: squeezed grommets and their strips](images/v3_jaws_top.png)

### Material study: why the grommet looks like this

| Tenacious Flex 70A (Siraya data sheet) | Value | Design response |
|---|---|---|
| Hardness, modulus | 70A, 10 MPa | Rubber-like, so the ring wall **bends** to give mm of travel. |
| Elongation, tensile | 140 %, 5 MPa | Snap-fit barbs work. Every inside corner is filleted against tearing. |
| Flexible-resin rules (Siraya design guide) | walls ≥ 1.0 mm, holes ≥ 1.0 mm, overhangs ≥ 45°, thin bellows "shift between layers" | No bellows. All walls are 1.1 mm and all gaps 1.0 mm, in a **constant profile through the height**: no overhangs and no supports. |
| Printing | thicker supports (1.2 mm tips), layers ≥ 80 µm, resin 25–35 °C, flat sharp-edged base | Grommets print **flat on the plate with no supports**. They're only 9 mm tall, so 44 of them print fast. |
| Post-processing | 2–3 min wash (ethanol preferred), 10–25 min UV under water | Short wash, then a 10–15 min cure under water. Don't over-cure, or they get stiffer. |
| Water uptake | 2 % in 24 h | The slot fit has 0.05 mm per side, so slight swelling still snaps in. |

**Calibrate once:** push one grommet with a 20 mm dowel and 100 / 200 / 300 / 400 g weights, and record how far
the strip pokes out each time. Fit `k`. Expect roughly 1 N/mm.

The v2 sleeves use 0.9 mm cell walls, slightly under the 1.0 mm guideline. If they tear or print poorly, set
`CELL_T = 1.0` in `../cad-source/clamp_arm_v2.py`.

### v3 files

```
cad/clamp_arm_v3.py          v3 source (reuses v2/v1 modules)
v03/stl/                  new parts: jaw_left, jaw_right, gear_A/B_crank_60, idler_link_60_x2, FLEX_grommet_x40
v03/step_files.zip        new parts + full v3 assembly (with all 40 grommets) as STEP
v03/report.json           collision checks, grommet fit, stiffness, masses, torque
viewer/v3.html               3D viewer: each grommet deforms and its strip slides out; bottle / ball / box
firmware/clamp_arm_v3/       same serial commands as v2 (G = free tip-to-tip mm, S = squeeze mm per side)
```

### v3 print and assembly

- **Jaws, cranks, idlers:** tough resin. Tilt and support as in v2. The slots must stay clean and sharp, so
  keep supports off the jaw's front plate.
- **Grommets:** print **44** (40 + 4 spares) in Tenacious Flex, flat on the plate, rafts off, no supports.
- **Fitting:** push each grommet's feet into its slot until the barbs click behind the front plate. The strip has to enter the
  matching slot in the outer plate. If a strip sticks out at rest, the grommet isn't fully seated.
- **Mounting:** cranks and idlers bolt up exactly as in v2 (M3×14 crank → jaw tab, M3×12 idler → tab, M3×12 idler → palm).
- **Servo zero:** with the cranks pointing straight forward (1500 µs), the free tips are 4 mm apart.

---

## v2: three axes, parallel fingers, squeeze sleeves

![v2 gripping a bottle](images/v2_render.png)

| Axis | Servo (DSServo RDS3225) | How |
|---|---|---|
| Base swivel | in the fixed **pedestal**, shaft up | A 20T pinion drives the 40T ring under the shoulder (2:1), giving ±67° with the 270° servo version. The arm turns on an M8 axle in two 608ZZ bearings, so the servo never carries the arm's tipping load. |
| Arm lift | in the shoulder | Same parallelogram as v1. The gripper stays level through ±45°, giving 141 mm of travel. |
| Grip | in the head, shaft down | Two 1:1 gears, each driving a four-bar linkage, so the fingers stay parallel. Pad-to-pad opening is 0–83 mm, which covers water bottles down to small things. |

### Squeeze sleeves (Siraya Tech Tenacious Flex Black, 70A)

![top view of the fingers: black diamond cells and the gauge ticks](images/v2_fingers_top.png)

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
v02/stl/*.stl             print-ready parts (FLEX_* = Tenacious Flex, everything else tough resin)
v02/step_files.zip        every v2 part + full assembly as STEP
v02/report.json           collision checks (486 part pairs, 0 collisions), masses, torque, part sizes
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

![assembly](images/render.png)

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
top of `../cad-source/clamp_arm.py` if they differ:

| Parameter | Value | What |
|---|---|---|
| `SERVO_L/W/H` | 40 / 20 / 40.5 | case |
| `FLANGE_DX/DY` | 49.5 / 10 | ear hole spacing |
| `FLANGE_Z` | 26.5 | ear underside above the case bottom |
| `SHAFT_FROM_END` | 10 | shaft axis to the near end of the case |
| `HORN_FACE` | 7.0 | case top to the horn's outer face |
| `HORN_PCD`, `HORN_N` | 14, 4 | horn screw circle |
