# Dune Hauler electronics stack

Two clear boxes on the car's rear deck. The **main box** holds the battery, the buck, the ESP32 and the PCA9685.
The **remote box** holds the car's remote PCB and the optocoupler breadboard, and comes off when the car is driven by
hand. A PLA base clears the bump on the deck and carries the heat-set inserts. One cover on top, and four M3 bolts run
from the cover through the boxes into the base.

Status: **print files v1 released (2026-12-01)** in `print/v1/`: design v2, checked (meshes, bed fit, supports,
PrusaSlicer slice, assembly fit). Print the PETG fit coupon first.

Design v2: main box 132.9 x 91.3 x 24.8 mm with the PCA9685 flat at the front under a servo window in the lid; small
pod (84.8 x 56.8 x 30) with the car remote on top; PLA/PETG saddle base; stack 78 mm above the deck. Only M3 x 4,
M2.5 x 4 and M2 screws, into 4 mm heat-set inserts.

## Files

| Path | What it is |
|---|---|
| `ELECTRONICS-SPEC.md` | Plain-text spec for people and AI: parts list, text wiring diagram, net list, channel map, electrical and physical measurements. |
| `dimensions.yaml` | Every size, with where it came from. |
| `tools/layout.py` | Box sizes, part positions and every mount (v2). `--check` lists gaps and overlaps. |
| `tools/check_dimensions.py` | Checks the numbers and lists open items. |
| `cad/build_parts.py` | CadQuery: builds the 5 parts + fit coupon into `cad/out/` (STEP assembled, STL print-oriented). |
| `cad/check_print.py` | Closed meshes, bed fit, overhangs that need support. |
| `cad/check_fit.py` | Assembly fit: boards, plugs and screw lines against the printed parts. |
| `cad/build_preview.py` | `cad/out/preview.html`: 3D preview of the real STLs. |
| `print/v1/` | Released STLs, STEPs, print guide and assembly steps. |
| `tools/layout_v1_concept.py`, `tools/build_concept_v1.py`, `concept/` | The earlier v1 concept page (old sizes). |
| `docs/` | Measurement photos, and `opto-wiring-2026-12-01.png` / `.html`: how the 4 optocouplers wire between the PCA9685 and the car remote (tap a button in the .html to follow one path). |
| `docs/full-circuit-2026-12-02.png` / `.html` | The whole circuit: battery, one switch, suggested fuses, buck, ESP32, PCA9685, optos, remote, MPU-6050 spot; with the net list, parts and calculations (for the PCB). |

## Rebuild after a size change

```bash
pip install cadquery trimesh
python electronics-stack/tools/check_dimensions.py
python electronics-stack/cad/build_parts.py && python electronics-stack/cad/check_print.py && python electronics-stack/cad/check_fit.py
python electronics-stack/cad/build_preview.py
```

## Open questions

1. Battery plug type (the box has a 7 x 4.6 mm lead slot either way).
2. Fit-coupon results: insert holes, header pocket, and whether the remote PCB drops onto the two pins.
3. Opto LED resistor value: 330 ohm "I think" (read the colour bands).
4. Remote side of the optos: which pad of each button reads about 3 V (pin 4) and which 0 V (pin 3); not wired yet.
5. Power switch rating: one switch carries the car current too, so it needs 10 A DC or more; many 6 mm mini toggles are 3-6 A.
