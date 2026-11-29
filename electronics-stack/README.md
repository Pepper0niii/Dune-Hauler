# Dune Hauler electronics stack

Two clear boxes on the car's rear deck. The **main box** holds the battery, the buck, the ESP32 and the PCA9685.
The **remote box** holds the car's remote PCB and the optocoupler breadboard, and comes off when the car is driven by
hand. A PLA base clears the bump on the deck and carries the heat-set inserts. One cover on top, and four M3 bolts run
from the cover through the boxes into the base.

Status: **sizes measured, CAD not started.** The boxes will be FDM in transparent PETG first; resin comes later.

## Files

| Path | What it is |
|---|---|
| `dimensions.yaml` | Every size the CAD uses: car deck, parts, hardware, fits, clearances. Each one says where it came from. |
| `tools/check_dimensions.py` | Checks the file (bumps inside the deck, inch conversions, battery cell count, rough box fit) and lists open items. |
| `docs/measurements-2026-11-29.jpg` | The notebook page the measurements came from. |
| `concept/index.html` | The interactive 3D concept from before the measurements (2S LiPo, 8 A buck + LM2596). Layout ideas only; its sizes are out of date. |

## Changing a size

Edit `dimensions.yaml`, set `status: measured` and the date in `source`, then run:

```bash
python electronics-stack/tools/check_dimensions.py
```

It exits with 1 if something cannot fit or two numbers disagree.

## What the measurements changed

- **Battery:** a Duratrax NiMH pack (90 x 33.5 x 17.3), not a 2S LiPo. The size means 6 cells = 7.2 V. Confirm on the label.
- **One buck, not two:** a single LM2596-size module (44 x ~21 x 13.2) gives 5 V to the ESP32 and the PCA9685. The 8 A buck is gone.
- **Remote:** XX326T PCB, 71.9 x 26 x 9, powered from the ESP32's 3.3 V. The optos sit on a mini breadboard (1.8 x 1.35 x 0.37 in).
- **Deck:** 135 x 91.5 with a 62 x 78 x 11.5 bump and a 32 mm round bump, 7.5 high. The deck screw holes can't be used.

## Open questions

`python electronics-stack/tools/check_dimensions.py` prints the current list. The ones that block the CAD:

1. Battery voltage on the label (expected 7.2 V, 6 cells).
2. Buck width: 19 or 21.2 mm?
3. Where the round bump sits: centre distance from the rectangle's front edge and from the car's centre line.
4. The two ovals 150 mm apart on the deck sketch: what they are, how tall, and whether they come off.
5. Rear tire gap, because the main box comes out about 100 mm wide against a 91.5 mm deck.
