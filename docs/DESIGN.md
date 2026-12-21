# Design notes: Dune Hauler clamp arm

The engineering behind the arm: requirements, concept choices, calculations, structural analysis, materials and the
version history. The full write-up is Chapters 5 and 6 of the
[final report](https://github.com/Pepper0niii/Dune-Hauler/blob/main/report/Dune_Hauler_Final_Report.pdf).

## Requirements

| Requirement | Target | How the design meets it |
|---|---|---|
| Bottle range | 200 ml (46–50 mm) and 330 ml (58–61 mm) bottles | The claw pocket centres any bottle from 44 to 66 mm |
| Gripper attitude | Bottle stays upright while lifted | Parallelogram links keep the head level |
| Lift torque | Below the servo rating with FoS ≥ 2 | 11.1 kg·cm needed vs 25 kg·cm rated |
| Mounting | Removable, no permanent change to the car | 10 mm PLA plate with heat-set inserts and zip ties |
| Over-travel protection | A servo cannot drive the arm into itself | Printed hard stops plus software limits |
| Manufacture | Printable at home, common hardware | PLA on a Bambu Lab P1S; M3 screws, nuts, 3×8×3 bearings |
| Control | Fine, repeatable control by one operator | ESP32 + PCA9685, calibrated limits, PS4 controller |

## Concept selection

**Gripper.** Two grippers were printed and bench-tested first: a gear-coupled two-jaw gripper (Prototype A) and a
rack-and-pinion parallel gripper (Prototype B). The rack's travel was too short for a 66 mm bottle. The final crab
claws keep Prototype A's best idea (one servo drives two jaws through meshing gears) and replace its thin fingers with
stiff curved claws whose pocket holds the bottle by shape as well as friction.

![Early gripper prototypes](images/early-gripper-prototypes.jpg)

In v19.1 the square V-shaped seat became a straight ramp into a round seat (radius 28 mm, 14 mm deep) with low grip
ridges, and the fingertips grew by 10 mm into an 18 mm flat edge for boxes and small objects. A fully flat inside does
not work: the claws close like scissors about pivots behind the bottle and would push a round bottle out forward.

![Claw pocket: v19 vs v19.1](images/crab-claws-v19-vs-v19.1.png)

**Lift.** A parallelogram four-bar was chosen over a single pivot arm because the head translates without rotating,
so the bottle stays upright and the claws always meet it square. Slide, lead-screw and scissor lifts were rejected for
mass and complexity. The lift servo turns the main arm (120 mm, S1 → G1); a parallel follower (120 mm, S2 → G2) joins
the base to the head. Both links are bent upward (arm 24 mm, follower 20 mm) to clear the car's front.

![Links: v19 vs v19.1](images/links-v19-vs-v19.1.png)

## Version history

| Version | Main change | Why / result |
|---|---|---|
| **v20 FDM (final)** | v19.1 refitted for FDM: fork 52.5 mm, nut pockets 5.6 mm, bearing pockets 8.15 mm, M3 holes 3.4 mm; every part laid flat; new 10 mm car plate | From our FDM fit test. Printed, assembled and tested on the car |
| v19.1 | Rounded, deeper arm (23 mm) and follower (18.5 mm); boxed claws with a flatter round pocket and 18 mm fingertips; claw gears 11 → 16 mm | Bending stiffness, tougher gears, grip on small objects |
| v19 | A printed housing round every servo; both claws on one rigid C-frame (axes 24.3 mm apart); printed hard stops; firmware limits | Fix for the v18 failure |
| v18.1 | Fork refitted to the measured servo width (52.0 mm across both discs) | The servo screws reached only ~1 mm into the discs |
| v18 | Re-cut for the servos' own discs and 2 × 7 mm screws | Printed in resin and tested; a servo driven past its limit damaged the housings and the gear mesh |
| v17 | 120 mm links bent up 20 mm, braced claw support | Car clearance after the v16 test |
| v16 | All hardware from one Doha shop; Design A (swivel) and Design B (fixed) | Buyable parts; Design B chosen as the simpler build |
| v13–v15 | Parts bolt to the real RDS3225's discs, level parallelogram, two gripper options | First complete arm layouts |
| v1–v12 | Geared grippers, silicone fingers, snap fits, lattice patterns | Concept exploration |

## Calculations

**Lift torque, arm horizontal (worst case)**

| Item | Mass (kg) | Moment arm (m) | Moment (N·m) |
|---|---|---|---|
| 330 ml bottle (full) | 0.34 | 0.20 | 0.67 |
| Gripper assembly (head, grip servo, claws, screws) | 0.16 | 0.15 | 0.24 |
| Arm and follower links (PLA) | 0.035 | 0.06 | 0.02 |
| **Total** | | | **0.93** |

The hand estimate (0.93 N·m = 9.5 kg·cm) agrees with the CAD model's 11.1 kg·cm (1.09 N·m). Against the RDS3225's
25 kg·cm (2.45 N·m): **FoS = 2.45 / 1.09 ≈ 2.25**.

**Grip force.** W = 0.34 × 9.81 = 3.3 N. With an inertial factor of 1.5 (braking, bumps), FoS = 2 and μ ≈ 0.3 (PLA on
PET): 2μN ≥ FoS · 1.5 · W → N ≥ 16.5 N per jaw. The grip servo's 2.45 N·m at about 60 mm from the claw pivot gives
roughly 40 N. In practice the curved pocket carries much of the load by shape: every bottle from 44 to 66 mm is held
with at least 3° of claw opening to spare.

**Stability.** Arm horizontal, full bottle: tipping moment about the front axle ≈ 0.76 N·m (bottle 0.17 m ahead,
gripper 0.12 m ahead). Restoring moment of the rest (≈ 1.6 kg about 0.11 m behind the axle) ≈ 1.73 N·m. Static margin
≈ **2.3**. With a full bottle the front wheels carry about 80 % of the weight, so carry the bottle low and drive smoothly.

![Lift range](images/lift-range.png)

## Structural analysis (FEA)

Each printed part was analysed with its v20 CAD model, fixed where it is screwed or pinned and loaded with a full
330 ml bottle. For the head and the claw the grip servo was assumed to squeeze at its full 25 kg·cm. PLA: E = 2.4 GPa,
design strength 35 MPa (a little below the 40–50 MPa datasheet value, because prints are weaker across the layers).
For the arm, follower and base the stress was doubled for bumps while driving.

| Part | No bottle (MPa) | 330 ml bottle (MPa) | Safety factor |
|---|---|---|---|
| P3 Arm | 1.6 | 4.4 | 4.0 |
| P4 Follower | 0.5 | 2.9 | 5.9 |
| P2 Base | 0.7 | 3.1 | 5.7 |
| P5 Head (servo squeezing) | 0.1 | 4.4 | 8.0 |
| P6 Claw (servo squeezing) | – | 5.5 | 6.3 |

![Von Mises stress](images/fea-von-mises.png)

Every part carries less than a sixth of the design strength. The most likely crack starts: where the arm's fork joins
the beam (a 2–3 mm fillet would help), the middle of the follower, the claw next to its gear, the head around the lower
pin, and the base floor near the rear screws.

## Materials

| | Phrozen TR300 resin (first) | SUNLU PLA Matte Dual-Color (final) |
|---|---|---|
| Process | Resin printing, wash, UV cure | FDM, Bambu Lab P1S, 0.4 mm nozzle |
| Brittleness | Brittle: elongation at break 2.2 % | Much tougher: 15 ± 5 % |
| Heat | HDT 160 °C at 0.45 MPa | HDT 55 ± 5 °C, Vicat 54 °C |
| On the car | A part broke at the first bump | Worked well until a loaded servo overheated (63.8 °C) and softened its housing |
| Decision | Replaced | Kept; servo heat must be managed |

<p>
  <img src="images/arm-resin-tr300.jpg" height="220" alt="Resin arm">
  <img src="images/grip-servo-thermal.jpg" height="220" alt="Thermal image of the grip servo">
  <img src="images/heat-damage-b.jpg" height="220" alt="Heat-damaged servo housing">
</p>

**Lessons:**
- Check the elongation at break, not only the strength: a strong but brittle material is a poor choice for a moving arm.
- Choose a material whose heat limit is well above the temperature of the parts it touches; a stalled servo gets hotter
  than PLA's softening point.
- Do not leave a servo holding a load. Open the claws or switch the joint off when idle; a firmware hold-time limit is
  the proper fix.
- Leave an air gap or vents round each servo, or print the servo housings in PETG / ASA.
- A fit test on the real printer is worth its 40 minutes: one coupon set every critical fit of the kit.
- Software limits alone are not enough: printed hard stops protect the servos and gears if a limit is set wrongly.
- Heat-set insert holes should be about the insert's own outside diameter and straight through.
