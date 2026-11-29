# Dune Hauler electronics stack

Two clear boxes on the car's rear deck. The **main box** holds the battery, the buck, the ESP32 and the PCA9685.
The **remote box** holds the car's remote PCB and the optocoupler breadboard, and comes off when the car is driven by
hand. A PLA base clears the bump on the deck and carries the heat-set inserts. One cover on top, and four M3 bolts run
from the cover through the boxes into the base.

Status: **sizes measured, layout worked out, 3D concept built from them. Printable CAD not started.** Boxes in
transparent PETG (FDM) first; resin later.

## Files

| Path | What it is |
|---|---|
| `dimensions.yaml` | Every size: car deck, parts, hardware, fits, clearances, each with where it came from. |
| `tools/layout.py` | Box sizes and where each part sits, worked out from `dimensions.yaml` only. `--check` lists the gaps. |
| `tools/check_dimensions.py` | Checks the numbers (bumps inside the deck, inch conversions, cell count, layout fit) and lists open items. |
| `tools/build_concept.py` | Writes `concept/index.html` (generated) from `concept/viewer.html` and the layout. |
| `concept/index.html` | Interactive 3D concept: explode, swap boxes, wiring diagram, sizes table. |
| `docs/measurements-2026-11-29.jpg` | The notebook page the measurements came from. |

## Changing a size

Edit `dimensions.yaml` (value, `status: measured`, date in `source`), then:

```bash
python electronics-stack/tools/check_dimensions.py     # exits 1 on a FAIL
python electronics-stack/tools/build_concept.py        # refuses to build if parts overlap
```

## Layout (from the current numbers)

- Main box 134.8 x 81.8 x 30.8, remote box 134.8 x 81.8 x 22.8, stack 74 mm above the deck; base with side tabs 100.8 wide.
- Main box, front: PCA9685 upright behind the front wall, servo pins facing out through a 53 x 10 mm port window, so the
  servos plug straight onto the board. CH3-6 wires are soldered to the pin tails on the back.
- Main box, left row: 7.2 V NiMH pack, with a rear bay for the switch, the 6-pin header and the car lead.
- Main box, right row: ESP32 on female headers on a perfboard carrier (USB-C at the rear wall; MPU-6050 later under the
  ESP32 between the header rows), then the buck.
- Remote box: mini breadboard with the optos at the rear left, remote PCB at the front right.
- Base: PLA plate 13.5 mm above the deck on two rails that stand on the flat strips beside the lid, a rear crossbar, and
  two zip ties round the chassis. Heat-set inserts under the four side tabs.
- Bolts: about M3 x 40 with the main box alone, M3 x 60 with both.

## Open questions

`python electronics-stack/tools/check_dimensions.py` prints the full list. Still open:

1. Battery plug type, and the car's plug.
2. Where the remote's antenna wire leaves the board, and how long it is.
3. Insert length (6 mm assumed).
4. Whether the zip ties can pass under the chassis at the rear part of the deck, as they do at the arm plate.
