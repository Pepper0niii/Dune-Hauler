#!/usr/bin/env python3
"""Write PRINT_LIST.md + manifest.json for print_kit/with_swivel and print_kit/no_swivel (checks every STL). v12 layout."""
import glob
import json
import os
import sys

import trimesh

VER = sys.argv[1] if len(sys.argv) > 1 else "v13"
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
INFO = {
    "fit_test": ("PRINT FIRST - a fork gauge that must sit flat on BOTH discs of a servo with the holes lining up, and three 623ZZ pockets (1-3 notches = 10.05/10.15/10.25 mm); v13 uses 2 notches",
                 "fork pads flat on the plate, on 3-5 mm supports"),
    "pedestal": ("holds the swivel servo's far end in a cup (1 x M3 set screw); 4 x M3 to the car", "floor down, tilt 10-15 deg"),
    "base": ("shoulder: cup for the lift servo (1 x M3 set screw) + clevis for the follower (S2). Swivel kit: a fork bolted to BOTH swivel-servo discs. Fixed kit: 4 x M3 to the car",
             "floor down, tilt 10-15 deg, keep supports out of the cup and the clevis"),
    "arm": ("main link: a fork bolted to BOTH lift-servo discs (4 x M3 each) -> beam -> G1 boss with 2 x 623ZZ", "lying flat as exported, tilt 15 deg, supports on the outer face"),
    "follower": ("parallel link S2 -> G2, 2 x 623ZZ in each end (keeps the gripper level)", "lying flat as exported"),
    "head": ("gripper body: cup for the grip servo (1 x M3 set screw), clevis for G1/G2, column for jaw_right with a nut slot", "cup opening up, tilt 15-30 deg"),
    "jaw_left": ("left claw: toothed knuckle bolted to the grip servo's output disc (4 x M3 x 10 from below)",
                 "knuckle up, tilt 30 deg, supports on the outer face; keep teeth and the blade groove clean"),
    "jaw_right": ("right claw: toothed knuckle on 2 x 623ZZ (M3 x 16 from below into the head's trapped nut)",
                  "knuckle up, tilt 30 deg, supports on the outer face; keep teeth, the bearing pocket and the blade groove clean"),
    "FLEX_left": ("one-piece silicone: pad lattice + 55 mm finger, left", "UPRIGHT on its flat bottom, NO supports, rafts off"),
    "FLEX_right": ("one-piece silicone: pad lattice + 55 mm finger, right", "UPRIGHT on its flat bottom, NO supports, rafts off"),
}
ORDER = list(INFO)
for kit, title, servos in (("with_swivel", "Design A: with swivel (3 servos)", 3),
                           ("no_swivel", "Design B: no swivel (2 servos, fixed base)", 2)):
    rows = []
    for n in ORDER:
        fl = glob.glob(os.path.join(ROOT, "print_kit", kit, "*", f"{n}.stl"))
        if not fl:
            continue
        m = trimesh.load(fl[0])
        rel = os.path.relpath(fl[0], os.path.join(ROOT, "print_kit", kit))
        resin = "Siraya Tech Tenacious Flex Black 70A" if rel.startswith("flex_resin") else "tough"  # tough = Phrozen TR300
        rows.append({"file": rel, "quantity": 1, "resin": resin, "purpose": INFO[n][0], "orientation": INFO[n][1],
                     "watertight": bool(m.is_watertight), "volume_cm3": round(float(m.volume) / 1000, 2),
                     "size_mm": [round(float(x), 1) for x in m.bounding_box.extents]})
    bad = [r["file"] for r in rows if not r["watertight"]]
    vt = sum(r["volume_cm3"] for r in rows if r["resin"] == "tough")
    vf = sum(r["volume_cm3"] for r in rows if r["resin"] != "tough")
    d = os.path.join(ROOT, "print_kit", kit)
    n_disc8 = 16 if servos == 3 else 8
    n_set = servos
    n_bolts = n_disc8 + 4 + 4 + n_set + 4
    n_nuts = 4 + n_set + 4
    json.dump({"project": f"Project Clamp {VER} - {title}", "units": "mm", "printer": "MSLA resin",
               "resins": {"tough": "Phrozen TR300 (rigid)", "flex": "Siraya Tech Tenacious Flex Black 70A"}, "parts": rows,
               "hardware": {"623ZZ bearing 3x10x4": 8, "M3 socket-head screws": n_bolts, "M3 nuts": n_nuts, "M3 washers": 4},
               "resin_needed_ml_estimate": {"tough": round(vt * 1.25), "tenacious_flex": round(vf * 1.25)}},
              open(os.path.join(d, "manifest.json"), "w"), indent=1)
    hw = ["- " + ("3 × DSServo RDS3225, each with its two round metal discs (output disc on the spline, idler disc on the other side)"
                  if servos == 3 else "2 × DSServo RDS3225, each with its two round metal discs"),
          "- **8 × 623ZZ bearings** (3 × 10 × 4 mm). SmartQat, Gulf Market Gharaffa, Doha: QAR 5 each.",
          f"- **M3 socket-head screws and nuts**: the SmartQat M3 box (340 pieces, 4–25 mm, QAR 45) covers all of it: {n_bolts} screws, {n_nuts} nuts.",
          f"  - {n_disc8} × M3 × 8: printed parts to the servo discs, 4 per disc ("
          + ("both lift discs and both swivel discs" if servos == 3 else "both lift discs") + "). Use 4 of the 8 holes.",
          "  - 4 × M3 × 10: jaw_left to the grip servo's output disc, from below.",
          "  - 3 × M3 × 25 + 3 nuts: the clevis pivots S2, G1, G2 (one washer under each head).",
          "  - 1 × M3 × 16 + 1 nut + 1 washer: jaw_right (the nut drops into the slot in the head's column).",
          f"  - {n_set} × M3 × 10 + {n_set} nuts: one set screw per servo cup (nut in the slot, screw presses on the case). Snug, not tight.",
          "  - 4 × M3 × 12–16 + nuts: " + ("the pedestal" if servos == 3 else "the base") + " to the car.",
          "- From the servo box: each disc's own centre screw.",
          "- Optional: a little PTFE dry lube or silicone grease on the claw teeth.",
          f"- 6.0–6.8 V BEC rated at least {8 if servos == 3 else 6} A; Arduino/ESP32 with `firmware/clamp_arm_v13/clamp_arm_v13.ino` "
          f"(set `HAS_SWIVEL = {'true' if servos == 3 else 'false'}`)"]
    steps = ["1. **Bearings:** press two 623ZZ into each end of the follower, two into the arm's G1 boss, two into jaw_right. "
             "Push them in straight with a flat bolt head; a drop of CA glue if one is loose.",
             "2. **Centre every servo** (1500 µs), then fit both discs on each one with their centre screws."]
    if servos == 3:
        steps += ["3. **Swivel:** bolt the base's floor to the swivel servo's top disc and the base's bottom fork arm to its bottom disc "
                  "(4 × M3 × 8 each; reach the top screws from the side with an L-key), base pointing forward. Slide the servo's far end into the "
                  "pedestal's cup, tighten its set screw, and screw the pedestal to the car."]
    else:
        steps += ["3. **Base:** screw it to the car with 4 × M3."]
    steps += ["4. **Lift servo:** slide its far end into the base's cup and tighten the set screw. Bolt the arm's two plates to the "
              "two discs (4 × M3 × 8 each) with the arm horizontal.",
              "5. **Follower:** M3 × 25 through the base's S2 cheeks and the follower's bearings, nut. Snug: the bearings turn, the bolt doesn't.",
              "6. **Head:** slide the grip servo's far end into the head's cup (shaft down) and tighten its set screw. jaw_right: hold it under its "
              "column, M3 × 16 + washer from below through its bearings into the nut in the column's slot. jaw_left: line it up mirror-image "
              "to jaw_right (pads parallel, about 65 mm apart) and bolt it to the output disc with 4 × M3 × 10 from below.",
              "7. **Head onto the arm:** M3 × 25 through the head's G1 cheeks and the arm's bearings, and through the G2 cheeks and the "
              "follower's bearings, nuts.",
              "8. **Silicone:** slide each `FLEX` piece onto its claw's blade **from the front**."]
    L = [f"# Project Clamp {VER} - {title}", "", f"All {len(rows)} STL files are checked watertight"
         f"{'' if not bad else ' (except: ' + ', '.join(bad) + ')'}. Units: mm.",
         "Rigid parts: **Phrozen TR300**. Silicone parts: **Siraya Tech Tenacious Flex Black 70A**.",
         "Slice them in your resin printer's slicer (Chitubox, Lychee or the printer's own) with your printer and resin profile. Do not hollow anything.", "",
         "| # | File | Resin | Size (mm) | What it is | Orientation |", "|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        L.append(f"| {i} | `{r['file']}` | {'TR300' if r['resin'] == 'tough' else 'Tenacious Flex'} | {' × '.join(str(x) for x in r['size_mm'])} | {r['purpose']} | {r['orientation']} |")
    L += ["", f"One of each. Total: about {round(vt*1.25)} ml of TR300 and {round(vf*1.25)} ml of Tenacious Flex, including supports.", "",
          "## 1. Fit test first (15 minutes)", "",
          "Print `fit_test`, wash and cure it like the real parts, then:", "",
          "- **Disc gauge:** put both discs on a servo and slide the gauge over it. Both pads must sit flat on both discs with the holes lining up. "
          "If the gap is wrong or the holes don't line up, measure your discs (outer face to outer face, and the hole circle) and set "
          "`DISC_FACE` and `DISC_HOLE_R` at the top of `cad/clamp_arm_v13.py`, then run `python cad/clamp_arm_v13.py`.",
          "- **Bearing pockets:** push a 623ZZ into each. v13 is drawn for the **2-notch** pocket (10.15 mm). If that one is too loose or too tight, "
          "set `BRG_D` to the one that is a firm push.", "",
          "## 2. Print", "", "The TR300 parts, then the two `FLEX_*` pieces on their own plate (upright, no supports).", "",
          "## 3. Assembly", "", *steps, "",
          "## Post-processing", "",
          "- **TR300:** wash, remove supports, clear every hole, the bearing pockets and the gear teeth with a pick, then cure 15 min dry, no heat.",
          "- **Claws:** after curing, rock them through their full range by hand a few times. They should swing freely with a little play: "
          "the teeth are cut 0.25 mm thin each and the knuckles sit 0.3 mm further apart than a tight mesh.",
          "- **Tenacious Flex:** 2–3 min wash (ethanol preferred), then cure 10–15 min under water. Don't over-cure.", "",
          "## Hardware (not printed)", "", *hw, "",
          "## Prompt for the session that runs the printer", "", "```",
          f"I have a resin (MSLA) 3D printer. Attached is print_kit_{VER}_{kit}.zip with STL files and manifest.json.",
          "1. Unzip it and read manifest.json (resin and orientation for each part; one of each).",
          "2. Ask me for my printer, slicer and resin profiles (TR300 for tough_resin/, Tenacious Flex 70A for flex_resin/), and confirm the build-plate size.",
          "3. First job: fit_test only, on 3-5 mm supports. Wait for my result before the rest.",
          "4. Then put tough_resin parts and flex_resin parts on SEPARATE plates, as few plates as fit. Do not hollow anything.",
          "5. Tough parts: orient as manifest.json says and auto-support, with supports off gear teeth, bearing pockets, disc faces and the jaw grooves. FLEX parts: upright on the flat bottom, no supports, rafts off.",
          "6. Slice, show me each plate and its print time, and only send to the printer after I confirm.", "```", ""]
    open(os.path.join(d, "PRINT_LIST.md"), "w").write("\n".join(L))
    print(kit, len(rows), "files, non-watertight:", bad, "| tough ml", round(vt * 1.25), "| flex ml", round(vf * 1.25))
