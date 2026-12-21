# Breadboard plate (2026-12-08): replaces the 9 x 7 cm hub perfboard

The hub perfboard broke, so the ESP32, the optocouplers and the remote wires move to **two mini breadboards** (170-point,
1.8 x 1.35 in). This plate carries them and takes the perfboard's place in the v4 base (option A, and option B on
the v3 base).

- **Same outline and thickness as the perfboard:** 90 x 70 x 1.6 mm, with 4 corner holes (3.2 mm, 3 mm in). It sits on
  the same 4 corner pads, and the same 3 clamp dogs hold it. Nothing is raised within 6 mm of a dog.
- **Breadboard pocket:** both boards side by side, long side across the car, with a nib between them (a 1 mm gap).
  The 3 mm rim stiffens the thin plate. Stick the boards down with their own adhesive backing.
- **ESP32:** a 30-pin DevKit can straddle the joint, one pin row on each board, with the USB end toward the car's
  right-hand edge (over the rim, easy to reach). Or put the ESP32 on one board and the optos on the other.
- **MPU-6050 pocket** (21.4 x 16.4) between the two left-edge dogs, with a notch to lift it out. Keep it flat and
  square to the car; a drop of hot glue holds it.
- **Zip-tie slot pairs:** one where the base's 5 V groove ends (5 V lead to the breadboard), two on the front edge for
  the ribbons to the PCA9685 and the remote dock.
- Tops: plate 12.6 mm above the base's floor bottom, breadboards to 22.0 mm, ESP32 on top of them to about 30 mm.
  The base's tallest part is 41 mm, so the cover still fits.

| File | What |
|---|---|
| `breadboard_plate.stl` | Print file, flat, rims up |
| `breadboard_plate.step` | Assembled position (tray frame), opens with the v4 STEPs |
| `plate.png`, `with_parts.png` | Renders (bare, and with breadboards, ESP32 and MPU-6050 shown as blocks) |
| `build_report.json`, `print_report.json` | Pocket sizes, layout checks, mesh check |

## Print (Bambu Studio, P1S, Bambu PETG Translucent)

Flat as saved, **no supports, no brim**. 0.20 mm layers, 4 wall loops, top/bottom 5/4, 15 % gyroid (the plate is
almost all walls and shells anyway). About 14.5 g. PrusaSlicer says 1 h 56 min at its slow default speeds; Bambu
Studio on the P1S will be faster.

**Measure your two breadboards before printing.** The pocket is made for 45.7 x 34.3 mm boards (the opto board's
size) plus 0.4 mm. If yours differ, change `parts.opto_board` in `docs/dimensions.yaml` and rebuild:

```bash
python electronics-stack/cad/build_bbplate_v4.py
python electronics-stack/cad/check_print.py out_bbplate
```
