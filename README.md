# Clamp Duo: two analog servo testers with adjustable hard stops

**Status: designed and checked in CAD. Not printed or tested yet.** Print the fit gauge first and measure your testers
(see [Measure first](#measure-first)).

![Clamp Duo](docs/img/hero.jpg)

Clamp Duo holds two **CCPM Servo Consistency Master** testers (the blue 3-channel "servo tester" boards) side by side. Each tester gets
its own knob, and each knob can only turn between two **limit sliders** that you set on the top of the box. The knob
stops hard at a limit, so a servo on that tester cannot be driven past it, which protects things like the clamp arm's
claws. The **Select** buttons and the three **MAN / NEUTRAL / AUTO** LEDs of both testers are on top, with their names
engraved. Servo plugs go in at the left end and power at the right end.

| | |
|---|---|
| Outside | **65.1 x 81.0 mm**, 44.8 mm high (57.2 mm with the knobs) |
| Limits | two sliders per tester, **25 µs a click**, scale 1000 to 2000 µs |
| Printed parts | 4 box parts + 24 small parts + a fit gauge, about **100 ml** of resin, no supports |
| Bought parts | **4 x M3 x 35** and **2 x M3 x 12** countersunk screws + **6 M3 nuts** (the same Voltaat packs as the arm) |
| Tester | "4.8-6V Multi Servo Tester - 3 Channel ESC CCPM Controller", Voltaat VT-1180, with the blue sleeve and foam removed |

**Open the 3D viewer**: turn the knobs and watch them stop at the
sliders, move the limits, see through the lid, pull the box apart. (Private link: it opens for us and people the
owner shares it with. The same page is [`viewer/clamp_duo.html`](viewer/clamp_duo.html).)

On this page **front** is the side with the name, **left end** has the servo outputs (`OUT`), **right end** has the
power inputs (`IN`). Tester **A** is at the front, **B** at the back.

## How the stop works

![The slider lane with the lid see-through](docs/img/lane.jpg)

Each tester has its own train of gears under the lid:

```
 your knob ─ knob gear (14 teeth) ─ idler (10) ─ pot gear (14) ─ rack ─ fin ──► stopped by the MIN / MAX slider
                                                    │
                                                    └─ Oldham coupling ─ adapter cup ─ the tester's own knob (pot)
```

- The **pot gear** sits right above the tester's own black knob. An **adapter cup** is pressed onto that knob and an
  **Oldham coupling** (a small disc with a tongue and a groove) joins them, so the pot turns with the gear even if the
  pot sits up to about 1 mm away from where the photos put it. The force of a stop never goes into the tester's
  potentiometer: it goes from your knob through the gears and the rack into the slider's teeth.
- The pot gear drives a **rack** (a toothed bar) left and right: 27.4 mm for 280° of knob, so **1 mm is 36.5 µs**.
  A **fin** on the rack rises into the slot on top; it is the pointer on the scale and the part the sliders block.
- Each **slider** has fine teeth on top that lock into teeth in the lane's ceiling. **Press it down** (0.55 mm), **slide
  it**, **let go**: two printed springs push it back up and it clicks into the next tooth. One click is 0.68 mm = **25 µs**.
  Pushed sideways while locked, the teeth hold; they do not slip.
- Your knob and the tester's knob turn the same way and by the same amount (the idler keeps the direction). Clockwise
  moves the fin to the right, toward the longer pulses.

Why the knob is not simply on top of the tester's knob: a rack on the pot's axis would run right through either the
LEDs (behind the pot) or the Select button (in front of it), and a knob there would cover its own slot. Moving the knob
to the front, with an idler to keep the direction, leaves the slot, the LEDs and the button all visible.

![The gear train with the lid, separator and knobs off](docs/img/mechanism.jpg)

> **The stops only work in Man mode.** The tester's Neutral mode always sends 1500 µs and its Auto mode sweeps the whole
> range, whatever the knob says. Check that the **MAN** LED is on before you trust a limit.

## Using it

1. **Power**: a 4.8-6 V supply (a receiver battery, a BEC or the arm's 6 V rail) into `IN A` / `IN B` at the right end.
   The order is engraved above each window (`- + S`). **Reversed polarity can destroy the tester.**
2. **Servos**: up to three per tester into `OUT A` / `OUT B` at the left end, stacked. All three get the same signal.
3. **Limits**: press a slider down, slide it, let go. Its point shows the pulse width where the knob will stop.
4. **Select** until **MAN** lights, then turn the knob. It stops at the sliders.

| Left end: servo outputs | Right end: power inputs |
|---|---|
| ![OUT end with three plugs per tester](docs/img/hero_plugs.jpg) | ![IN end](docs/img/back.jpg) |

![Top panel: what is engraved where](docs/img/panel.svg)

### Check the scale once

The engraved scale assumes what the listing says: the tester sends 1.5 ± 0.5 ms, from 1000 µs at one end of its knob
to 2000 µs at the other, over 280°, and longer pulses when you turn **clockwise**. Before you rely on the numbers:

- **Direction**: in Man mode turn the knob clockwise. If the servo moves the way it does for longer pulses, the scale is
  right. If not, set `SCALE_REVERSED = True` in [`cad/params.py`](cad/params.py) and rebuild: only the engraved numbers
  change.
- **Span**: put both sliders at the ends (1000 and 2000). Turn the knob to each stop. If you can feel the tester's own
  knob hit its end before the slider, its travel is less than 280°: measure it and set `POT_DEG`. With the
  [ESP32 tester](https://github.com/Pepper0niii/Dune-Hauler/tree/ESP-Web-Apps) you can check the numbers: set a servo to
  1000 µs there, mark the horn, then find the same position with Clamp Duo and read the scale.

## Measure first

Every size of the tester comes from photos (the shop's top view and the maker's photos of both sides of the board,
scaled with the 2.54 mm pin pitch). Check these with calipers, change the number in
[`cad/params.py`](cad/params.py) and rebuild, or tell the team the measurement.

| Measure on your tester (sleeve off) | Drawn | Matters for | Key |
|---|---|---|---|
| PCB length x width | 31.3 x 27.5 | the pocket in the tray (0.4 mm play) | `PCB_L`, `PCB_W` |
| **Top of the black knob above the PCB** | **16.0** | the height of the whole gear stack (0.8 mm spare) | `KNOB0_TOP` |
| Diameter of the black knob's top part | 12.3 | the adapter's grip (test with the 3 rings on the gauge) | `KNOB0_D` |
| Knob centre from the OUT edge / from the front edge | 20.6 / 11.0 | ± 1 mm is taken up by the Oldham coupling | `POT_XY` |
| Top of the LEDs above the PCB | 7.0 | the light pipes stop 2 mm above it | `LED_TOP` |
| LED centres from the OUT edge (all 24.0 from the front) | 9.3 / 17.3 / 25.2 | the light pipes (3 mm LEDs) | `LED_XY` |
| Top of the Select button above the PCB | 7.0 | the plunger's length (it rests on the button) | `BTN_TOP` |
| Select button centre | 5.5 / 5.2 | the plunger | `BTN_XY` |
| Tips of the OUT pins / IN pins past the PCB edges | 4.6 / 9.6 | where the plug windows are | `OUT_TIP_X`, `IN_TIP_X` |
| Turning range of the black knob, end to end | 280° | the scale (see above) | `POT_DEG` |

Then print [`print_kit/fit_gauge.stl`](print_kit/fit_gauge.stl) (5 ml):

![Fit gauge](docs/img/fit_gauge.jpg)

| Piece | Test | Good |
|---|---|---|
| PCB rest (posts + corner stops) | drop a tester in, sleeve and foam off | it sits flat on the four posts, with a little play |
| Three rings `-.5` `-.2` `+.1` | push each over the tester's black knob | the adapter grips between `-.2` and `+.1`: those two should go on by hand and not turn. If only `-.5` grips, set `KNOB0_D` 0.5 mm smaller; if `+.1` is already too tight, 0.1 mm larger |
| Wall with two windows | push three stacked servo plugs through the big window, one through the small | they slide through |
| Standing block (a 22 mm piece of slider lane) | slide a real `slider_min` in from one end, stem in the slot | press: it slides; let go: it clicks and will not slide |
| Cube | M3 screw through, head in the cone; nut into the slot | as in the Clamp-Arm fit test (hole 3.4, cone 6.3, slot 5.7) |

## Print

Everything prints flat, exactly as exported, with **no supports** (checked: no part has a feature that starts in mid-air).
Details, orientation and volumes per part: [`print_kit/PRINT_LIST.md`](print_kit/PRINT_LIST.md).

| Parts | How many | Resin |
|---|---|---|
| `tray`, `deck`, `separator`, `lid` | 1 each | about 77 ml, the box colour |
| `knob` | 2 | 7 ml, yellow |
| `knob_gear`, `idler`, `pot_gear`, `disc`, `adapter`, `shuttle`, `slider_min`, `slider_max` | 2 each | about 9 ml, a tough resin |
| `plunger` | 2 | 1 ml, red |
| `light_pipe` | 6 | 1 ml, **clear** |
| `fit_gauge` | 1 | 5 ml |

The slider teeth (0.68 mm pitch) are made for the resin printer. **For an FDM printer** set `STEP_US = 50` in
`cad/params.py` and rebuild: the teeth become 1.37 mm and a click is 50 µs.

## Assemble

![Exploded](docs/img/exploded.jpg)

1. **Take each tester out of its blue sleeve** and peel off the foam pad under it.
2. **Centre each tester's knob.** Power it, plug in a servo, press Select until **NEUTRAL** lights and note where the
   servo sits. Press Select until **MAN** lights and turn the black knob until the servo sits in the same place. That is
   1500 µs. Unplug, without turning the knob again.
3. **Press an adapter onto each black knob**, groove running left-right (parallel to the long side with the pins).
4. **Drop an Oldham disc on each adapter**: its tongue (underneath) into the adapter's groove.
5. **Testers into the tray**: OUT pins toward the left windows, IN pins toward the right windows.
6. **Deck** onto the tray: its four pillars land on the PCB corners, the light tubes over the LEDs.
7. **Pot gears** through the round holes in the deck, tongue down and running front-to-back; wiggle until the tongue
   drops into the disc's groove.
8. **Racks** (shuttles) on the deck behind the pot gears, teeth toward the gear, the notch on the back in line with the
   pot gear's centre.
9. **Knob gears**: first slide an M3 nut into the slot across the shaft. Stand each gear on the deck at its place, then
   put the **idler** between it and the pot gear.
10. **Separator** down over everything: the fins come up through the long slots, its two pins go into the idler and the
    pot gear, the knob shafts through the round holes, and its two locating pins into the deck.
11. **Sliders** on the separator either side of each fin: `slider_min` (point to the right) on the left, `slider_max`
    (point to the left) on the right.
12. **Lid**: put an M3 nut into the slot of each corner post, then lower it; the slider stems come up through the slots.
13. **4 x M3 x 35** from under the tray, into the lid's nuts.
14. **Knobs** onto the shafts (flat of the shaft to the front, so the pointer line faces back at 1500 µs), **M3 x 12**
    from the top (M3 x 14 also fits).
15. **Light pipes** (collar up) into the three holes behind each lane, **Select plungers** into their holes.
16. Optional: paint the top of each fin red with a marker.

![Inside, with the testers, adapters and Oldham discs](docs/img/inside.jpg)

## Checks

Run by `cad/checks.py`; the numbers are in [`docs/checks.json`](docs/checks.json).

- **Watertight**: all 16 print files are single closed solids.
- **No supports needed**: every part sliced every 0.1 mm in its printing pose; no region starts in mid-air.
- **Nothing overlaps** in the assembled box, except the two press fits that are meant to: the adapter's crush ribs on
  the tester's knob (0.1 mm a side) and the slider springs' 0.2 mm preload.
- **Knob sweep**: 81 positions from 1000 to 2000 µs with the sliders at the ends of their lanes. No moving part
  (knob, 3 gears, adapter, disc, rack) touches anything. The gear teeth have 2.7° and 3.9° of backlash.
- **The stop**: with the sliders at 1150 and 1850 µs the fin just touches each slider at its limit and is blocked 10 µs
  past it (the knob turns 98° each way).
- **Slider lock**: at every 25 µs position a locked slider sits free, and is blocked if pushed half a click. Pressed
  down it slides both ways (only inward at the ends of the lane).
- **Plugs**: three stacked servo plugs on each OUT header and one on each IN header clear the box.
- **Numbers**: corner screws 0.7 mm through their nuts, knob screws all the way through theirs, pot-gear tongue
  5.91 mm across in a 6.4 mm hole, slider springs at 1.0 % strain when fully pressed.

**Could not check**: real fits on a print; the strength of anything (fin, teeth, springs: hand estimates only); the
sizes and heights of the tester (photos only, see Measure first); the tester's knob range and direction; how firmly the
adapter grips the black knob.

## Files

| Path | What |
|---|---|
| [`cad/params.py`](cad/params.py) | every number: the tester as measured, the box, gears, scale, fits |
| [`cad/clamp_duo.py`](cad/clamp_duo.py) | builds every part and writes `print_kit/` |
| [`cad/gears.py`](cad/gears.py) | involute gear and rack outlines |
| [`cad/checks.py`](cad/checks.py) | the checks above, writes `out/checks.json` |
| `cad/renders.py`, `cad/scene.py`, `cad/panel.py`, `cad/viewer.py` | the pictures, the panel drawing and the viewer |
| `tools/` | headless three.js renderer and the viewer template |
| [`print_kit/`](print_kit) | the STL files and the print list (generated) |
| `docs/img/`, `viewer/` | generated pictures and viewer |

Rebuild (from the root of this branch):

```bash
pip install -r cad/requirements.txt
(cd tools && npm install)        # three.js for the pictures; needs Playwright's Chromium
python cad/clamp_duo.py          # parts and print_kit/ (about 4 min)
python cad/checks.py             # out/checks.json (about 10 min)
python cad/renders.py && python cad/panel.py && python cad/viewer.py
```

## Where the sizes come from

- The shop page: Voltaat, "4.8-6V Multi Servo Tester - 3 Channel ESC CCPM Controller", product VT-1180: top-view
  photo (LED and knob positions, pin rows) and specifications (4.8-6.0 V, 1.5 ± 0.5 ms, 3 channels).
- The maker's photo sheet of the same tester (Amazon B1T1L0sfkQL): the bare PCB from above and below (outline, header
  pads, mounting holes, tact switch pads) and the listed size **46 x 32 x 17 mm**, which is pin tip to pin tip x sleeve
  width x sleeve height. Scale: the 2.54 mm pin pitch.
