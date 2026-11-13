# Print kits (v19.1, pre-oriented; not printed or tested)

| Folder | Build | Servos |
|---|---|---|
| `with_swivel/` | Design A: arm on a swivel pedestal (±90°) | 3 |
| `no_swivel/` | Design B: base screwed to the car | 2 |

Each kit has:
- `tough_resin/`: arm, follower, head, base (+ pedestal) - always print these. `fit_test` is optional (a calibration coupon with a screw depth gauge).
- **one gripper of your choice**: `gripper_silicone/` (2 claws in TR300 + 2 FLEX pieces in Tenacious Flex) or `gripper_teeth/`
  (2 crab claws in TR300 for 200 ml and 330 ml bottles, 44-66 mm, no silicone). Same head, bearings and screws for both.
- `PRINT_LIST.md` (fit test, bearings, orientation, assembly, M3 hardware by length, printer-session prompt) and `manifest.json`.

Hardware: ONE online shop, Voltaat (voltaat.com, Doha): 8 × 3×8×3 bearings, M3 countersunk (flat-head) screws in 8 / 12 / 20 / 25 mm 5-piece packs (8 mm only for the set screws), M3 nuts in 5-piece packs - about QAR 31. No washers. Every part that bolts to a servo disc uses the small 2 x 7 mm self-tapping screws that come with the servos: 16 with swivel (grip 4, lift 8, swivel 4), 12 without. Print `fit_test` first.

The STLs are **pre-oriented** for resin printing (see each kit's `orientation.json`): import them as they are and add auto supports. `fit_test` and its shrinkage calibration are optional (PRINT_LIST.md, section 1). No v19 assembly guide was generated; the v18.1 guide (`viewer/assembly_v18.1.html`) shows the same step order but the old head, base and pedestal.
