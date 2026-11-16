# Clamp Duo: two servo testers with adjustable hard stops, in one compact slab

**Status: designed and checked in CAD, built from your caliper measurements and photos. You printed the Compact slab
once: the battery fits, but the TRX plugs had no room. This version makes room for them. It is not printed yet.**

![Clamp Duo](docs/img/hero.jpg)

Clamp Duo is a compact flat slab for two **CCPM Servo Consistency Master** testers (the red "HW-141 V2.0" boards, blue sleeve
and black knob removed). You hold it in one hand from below with your thumb on the dials, or lay it on the table, where
its flat bottom keeps it still. Each tester gets a **dial** on top. The dial turns the tester's pot through gears, and
it can only turn between two **limit sliders** that you set on the top. The dial stops hard at a limit, so a servo on
that tester cannot be driven past it. The **Select** buttons and the **MAN / NEUTRAL / AUTO** LEDs of both testers are
on top, with their names engraved. A strip along the left edge holds the **Duratrax 7.2 V NiMH pack**, behind a
sliding door underneath that sits flush with the body and clicks shut (no hardware).

Every part is opaque (no clear resin), and the lid, the tray and the door are each a single piece. The LEDs show
through open holes in the top, and the wires inside run in channels moulded into the floor.

| | |
|---|---|
| Outside | **96.9 x 109.4 mm**, 22.9 mm thick (29.6 mm at the dials) |
| Limits | two sliders per tester, **25 µs a click**, scale 1000 to 2000 µs |
| Printed parts | 3 body parts + 24 small parts, about **86 ml** of resin, on **two plates** (see [Print](#print)) |
| Bought parts | **M3 bolts and nuts only**, nothing threads into the plastic: **6 x M3 x 14** countersunk bolts + 6 M3 nuts (body), **2 x M3 x 8** countersunk bolts + 2 M3 nuts (dials); a **male TRX** (Traxxas) connector and about 20 cm of red and black **20 AWG** silicone wire |
| Battery | Duratrax DTX 1600 (DTXC2192): 7.2 V, 1600 mAh NiMH, TRX plug, listed 86 x 34 x 17 mm |

**Open the 3D viewer**: turn the dials and watch them stop at the
sliders, move the limits, see through the lid, take the door off, pull it apart. (Private link: it opens for us
and people we shares it with. The same page is [`viewer/clamp_duo.html`](viewer/clamp_duo.html).) The shape
was chosen from [four drafts](docs/drafts/shapes.html): the Compact slab.

On this page tester **A** is at the top, **B** at the bottom, the battery strip on the **left**, and the servo plugs go
in on the **right** side.

> **Power: please read.** The tester is rated **4.2 to 6.0 V**. The pack is 7.2 V nominal and about **8.4 V** fresh off
> the charger, and the tester passes its input straight to the servos. You chose to wire the pack straight to the
> testers. That can damage the testers and any servo that is not rated for 8.4 V ("HV" servos are). A 6 V BEC (switching
> regulator) between the pack and the testers would fix it; say so and I add a pocket for one.

## How the stop works

![Inside one module, the lid see-through](docs/img/lane.jpg)

```
 your dial ─┬─ rack pinion (10 teeth, low) ── rack ─ fin ──► stopped by the MIN / MAX slider in the lane on top
            └─ gear (14 teeth) ─ idler (10) ─ pot gear (14) on the tester's pot shaft
```

The dial carries two gears on one shaft. The small **rack pinion** sits low, beside the edge of the tester's board, and
drives the rack; the bigger **gear** above it turns the pot through the idler. Because the rack runs on the small
pinion, it only travels 18.85 mm for the whole range, and that is what makes this slab compact.

- The **rack** slides under the lane; its **fin** sticks up through the slot in the top and is the pointer on the
  engraved scale. The sliders sit in the same slot. When the fin meets a slider, the rack cannot move, so the pinion and
  your dial cannot turn. **The stop force goes dial → rack pinion → rack → slider → lid. It never goes through the
  tester's pot.**
- The **pot gear** is a follower: it only turns the pot. Its hub turns in a bearing through the top, so the gear mesh
  is set by the lid and not by where the pot sits on its board. The hub shows on top next to the dial and turns with the
  pot (the line on it is the pot's angle).
- The **idler** makes dial and pot turn the same way: dial clockwise = pot clockwise = fin to the right = longer pulse.
- The dial turns 270° for the whole 1000 to 2000 µs and the rack moves 18.85 mm (53.05 µs per mm).
- Each slider has a row of teeth on top that lock into teeth under the top of the lane, one tooth per 25 µs
  (0.471 mm). A small spring under it keeps it up and locked. **Press it down, slide, let go.**

## Using it

1. **Battery**: turn the slab over. At the bottom end of the door there is a small slot between the door's tab and
   the wall: put a fingernail in it, lift the tab about 1 mm and slide the door out. At the bottom of the strip the
   male TRX plug reaches through an opening in the strip's right wall: plug the pack's TRX plug into it, lay the
   joined plugs across the bottom of the strip (the pack's plug on the left, its lead turning up to the pack beside
   it), lay the pack in with its lead toward the bottom and slide the door back until it clicks. To change packs, pull
   the plugs apart there.
2. **Servos**: up to three per tester into `OUT A` / `OUT B` on the right side, stacked. All three get the same signal.
   The pin order is engraved next to each window (`-` toward the top, `S` toward the bottom). That order is taken from
   the shop's photos; check it against your tester before plugging in a servo.
3. **Limits**: press a slider down, slide it, let go. Its point shows the pulse width where the dial will stop.
4. **Select** until **MAN** lights, then turn the dial. It stops at the sliders. (Neutral and Auto ignore the knob, so
   the stops only hold in Man mode.)

| Underside: the battery door | Door off: the pack and the TRX plugs |
|---|---|
| ![Underside](docs/img/under.jpg) | ![Door off](docs/img/open.jpg) |

![The TRX plugs, lid off: the pack's female plug on the left, the male plug through the opening into the testers' corner, its wires in the floor channel to tester B](docs/img/plug.jpg)

The space for the plugs is 48.7 mm long (from the strip's left wall to the bolt boss in the testers' corner),
17.5 mm deep and 11.1 mm high under the pack's stop. The joined plugs are drawn 36 x 17 x
10.5 mm (an assumption: measure yours), which leaves 10.2 mm beside the pack's plug for its lead to turn.

![Inside: testers, gears, racks, jumper and power wires](docs/img/inside.jpg)

### Check the scale once

The engraved scale assumes that the tester sends 1000 µs at one end of its pot and 2000 µs at the other, over
270°, and longer pulses when the pot turns clockwise. Before you rely on the numbers:

- **Direction**: in Man mode turn a dial clockwise. If the servo moves the way it does for longer pulses, the scale is
  right. If not, set `SCALE_REVERSED = True` in [`cad/params.py`](cad/params.py) and rebuild: only the numbers change.
- **Span**: put both sliders at the ends of the lane and turn the dial to each stop. If you feel the pot reach its own
  end first, its travel is less than 270°: measure it and set `POT_DEG`.

## The tester as measured

You measured with a dial caliper; the rest comes from the same photos. The four top-view photos were corrected for
perspective: the camera's height in each was solved from the pot's two rivets (they fit to 0.04 mm across the four
photos), which also gives the heights of things seen from above. The two mounting holes, which lie on the PCB, land
within 0.15 mm of each other in all four.

| | Value | From |
|---|---|---|
| PCB, OUT edge to IN edge x label edge to LED edge | **32.37 x 28.19 mm** | caliper |
| Pot shaft, over the knurl (18 splines, no flat) | **5.97 mm** | caliper |
| Pot body | **11.87 x 9.87 mm**, 7.5 mm high, collar to 7.7 mm | caliper; height from the side photo |
| Pot shaft centre | 19.53 mm from the OUT edge, 11.69 mm from the label edge (± 0.15) | photos |
| Shaft end above the PCB | 14.1 mm (side photo 14.2, top views 13.95; caliper 16.29 over the solder side) | photos |
| LEDs (Man, Neutral, Auto) | x 9.5 / 17.85 / 26.05, y 25.1 | photos |
| Select switch | at (5.5, 5.5), cap top 4.3 mm: a 6 x 6 x 4.3 switch | photos |
| OUT pins | rows at y 12.0 / 14.55 / 17.1, tips 6.6 mm past the OUT edge, body overhangs the edge 0.85 mm | photos |
| IN pins | rows at y 2.97 / 5.47 / 8.0, **bent up about 40°**: tips 3.9 mm past the IN edge and 5.8 mm up | photos |
| PCB thickness | 1.6 mm **assumed** | not measured |

The design does not need the pot to be exactly there: the PCB has 0.35 mm of play in its pocket and the pot
gear's bearing puts the board where the gear needs it. The Select plunger rests on the switch and still reaches it if
the switch is 1 mm lower than measured. The pot gear rests on the end of the shaft; its hub stays in the bearing with
the shaft 0.6 mm lower or 0.4 mm higher than measured.

**Still worth measuring before you print** (send the numbers and I rebuild):

1. **PCB thickness** (1.6 assumed). If it is thinner, the board can lift that much in its pocket.
2. **The battery**: length, width, height, and which end the lead comes out of (the listed size is used).
3. **Your IN pins**: they are bent up. The female jumper housings fit on them as they are; if you straighten them, tell
   me and I move the jumper path.

## Print

Every file in [`print_kit/`](print_kit) is in its printing pose, flat. On the Saturn 4 Ultra 16K (plate 211.68 x
118.37 mm) the kit takes two plates. The lid and the tray each use 109.4 of the plate's 109.8 mm depth, side by
side; the strip left beside them is too narrow for the small parts.

- **Plate 1**: `lid` + `tray` + `door`, each one piece.
- **Plate 2**: all the small parts.

Lift 5 mm on supports, Light preset, **+Platform** (supports only from the plate). Keep supports off the critical
faces listed in [`print_kit/PRINT_LIST.md`](print_kit/PRINT_LIST.md) (gear teeth, the pot gear's bore, the slider teeth,
the dial's D-flat, the door's tongues and hook).

## Assemble

You build it **upside down, into the lid**, so nothing has to be held in place.

1. **Testers**: pull off the black knob, the blue sleeve and the foam. Solder two **20 AWG** silicone wires, about
   10 cm, to tester **B**'s IN pads from underneath (black to `-`, red to `+`: the two pads nearest the label edge) and
   run them out past the IN edge; solder their other ends to the **male TRX** connector (red to its `+`). Push female jumper housings onto the `-` and `+` IN pins of both testers and join A to B (`-` to
   `-`, `+` to `+`).
2. **Pot gears**: press one onto each pot shaft, hub up, until the end of the shaft meets the top of the bore.
3. **Sliders**: hold the lid the right way up. Push each slider into its lane from below (stem up through the slot;
   `slider_min` on the left, `slider_max` on the right) and press a **pad** onto the stem from above with a drop of
   glue, pointing toward the middle of the lane. The pads now hold the sliders in.
4. **Lid upside down** on a towel. Put in: an M3 nut in each of the six nut slots; an M3 nut into the cross slot of each
   **dial pinion**'s shaft, then the pinions into their journals (shaft first); the **idlers** onto their pins; the
   **Select plungers** into their guides (tip up).
5. **Testers in**: lay each tester upside down into the lid (components down): the pot gear's hub drops into its
   bearing (the chamfer guides it) and the PCB rests on the lid's three pillars. Lay each **rack** (shuttle) in front of
   its dial pinion, teeth toward the pinion, its fin in the lane between the two sliders with the tip in the slot (the
   arm passes under the edge of the lane's wall). Lay the jumper wires (A to B) straight down the left of the testers
   and B's power wires down beside tester B and across to the opening in the battery strip's wall, at the bottom
   left of the testers; lay the male TRX plug in that corner, its end in the opening. When the tray goes on (next
   step) the wires drop into its floor channels (the jumper channel runs under tester B's rack and lane, the power
   channel turns toward the opening) and the plug onto its pad.
6. **Tray** onto it, floor up: it closes over the testers and the racks. Six **M3 x 14** bolts through the tray into the nuts.
7. **Turn it over** and put the dials on straight away: push each knob onto its D-shaft (pointer toward the lane at
   1500 µs), bolt it with an M3 x 8 into the nut in the shaft and press the red cap into the counterbore. Press the red
   **Select caps** onto the plungers (a drop of glue).
8. **Battery**: plug the pack into the male TRX plug in the opening, lay the plugs and the pack in (see Using it),
   slide the door in until it clicks.

## Checks

Run by [`cad/checks.py`](cad/checks.py); every number is in [`docs/checks.json`](docs/checks.json).

- **One solid each**: all 14 print files are single closed solids. Regions that start in
  mid-air in the printing pose: 33 on the lid (letter centres and edges on the faces that point at the plate). A support
  from the plate reaches every one of them.
- **Nothing overlaps** in the assembled slab except the intended fits: the pot gear's six lands on the knurl
  (0.08 mm a side), the slider springs' 0.2 mm preload on the lane floor, the battery against the bay's three
  leaf springs (1 mm preload), the OUT pins inside the servo plugs and the IN pins inside the jumper housings.
- **Dial sweep**: 81 positions per tester from 1000 to 2000 µs, with the sliders at the
  ends of their lanes. No moving part (dial, knob, cap, idler, pot gear, rack) touches anything.
- **The stop**: with the sliders at 1150 and 1850 µs the fin just touches each slider
  at its limit and is blocked 10 µs past it (the dial turns 94.5° each way from the centre).
- **Slider lock**: a locked slider sits free and is blocked if pushed half a click either way; pressed down it slides
  (tested at 1000, 1500, 1550 and 2000 µs).
- **Door**: slides all the way out without touching (57 positions); closed, the hook sits behind the end wall and the door is flush with the body;
  the latch tab bends 0.62 % when it clicks.
- **Battery**: a pack 2 mm smaller than listed lies loose; a pack 1.5 mm bigger touches only the leaf springs. Bay
  height 18.4 mm for the 17 mm pack.
- **Servo plugs**: three plugs on each OUT header clear the slab (0 mm³).
- **TRX plugs**: the joined plugs (36 x 17 x 10.5 mm, assumed) touch
  nothing; free room around them 48.7 x 17.5 x 11.1 mm
  (10.2 mm left of them, 2.4 mm right); the opening into the testers' corner is
  17.5 x 14.8 mm.
- **Closed skin**: 27132 points just inside the outline, all round and up the sides, are all in the lid, the
  tray or the door except in the two servo windows and the door's fingernail slot. The battery and the TRX plugs stay
  at least 1.2 mm inside the outline (corner radius 6 mm).
- **Pot gear**: with the shaft 0.6 mm lower or 0.4 mm higher than measured, the gear clears everything over the whole
  sweep and its hub is still 1.5 mm into the bearing (0.15 mm
  a side).
- **Select plunger**: its head stands 1.3 mm over the top, so it still reaches a switch
  1.0 mm lower than measured; it can rise 1.2 mm.
- **Numbers**: body bolts 1.4 mm through their nuts, dial bolts all the way through
  theirs, slider springs at 1.0 % strain when fully pressed.

**Could not check**: real fits on a print; the strength of anything (fin, teeth, springs: hand estimates only); the PCB
thickness, the battery's real size and the pot's real range and direction; the TRX plugs' real size and the pack's
lead length; how firmly the pot gear grips the knurl;
how well the LEDs show through their holes (they are 10 mm below the top).

## Files

| Path | What |
|---|---|
| [`cad/params.py`](cad/params.py) | every number: the tester as measured, the slab, gears, scale, fits |
| [`cad/clamp_duo.py`](cad/clamp_duo.py) | builds every part, writes `print_kit/` and `out/parts/` |
| [`cad/gears.py`](cad/gears.py), [`cad/cadlib.py`](cad/cadlib.py) | gear and rack outlines; small solid and mesh helpers |
| [`cad/checks.py`](cad/checks.py) | the checks above |
| [`cad/renders.py`](cad/renders.py), [`cad/viewer.py`](cad/viewer.py) | the pictures and the 3D viewer |
| [`cad/drafts.py`](cad/drafts.py), [`docs/drafts/`](docs/drafts) | the four shape drafts the slab was chosen from |
| `tools/` | headless three.js renderer and the viewer template |
| [`print_kit/`](print_kit) | the STL files and the print list (generated) |
| `docs/img/`, `docs/checks.json`, `viewer/` | generated pictures, check results and viewer |

Rebuild (from the root of this branch):

```bash
pip install -r cad/requirements.txt
(cd tools && npm install)        # three.js for the pictures; needs Playwright's Chromium
python cad/clamp_duo.py          # parts and print_kit/ (about 5 min)
python cad/checks.py             # docs/checks.json (about 8 min)
python cad/renders.py && python cad/viewer.py
```

Earlier versions of this project (a 45 mm tall box, a 207 mm paddle, and this slab with clear windows over the gears
and the battery, commit `e51663e`) are in this branch's history.
