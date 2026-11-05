#!/usr/bin/env python3
"""Write PRINT_LIST.md + manifest.json for print_kit/with_swivel and print_kit/no_swivel (checks every STL). v12 layout."""
import glob
import json
import os
import sys

import trimesh

VER = sys.argv[1] if len(sys.argv) > 1 else "v16"
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
INFO = {
    "tough_resin/fit_test.stl": ("PRINT FIRST - a fork gauge that must sit flat on BOTH discs of a servo with the holes lining up, three 3x8x3 bearing pockets (1-3 notches = 8.05/8.15/8.25 mm; v16 uses 2 notches), and a block with a nut pocket + countersink",
                                 "fork pads flat on the plate, on 3-5 mm supports"),
    "tough_resin/pedestal.stl": ("holds the swivel servo's far end in a windowed cup (1 x M3 set screw); 4 x countersunk M3 x 12 to the car", "floor down, tilt 10-15 deg"),
    "tough_resin/base.stl": ("shoulder: windowed cup for the lift servo (1 x M3 set screw) + clevis for the follower (S2). Swivel kit: bolted to the swivel servo's output disc (bottom) and centred on its top disc by a collar. Fixed kit: 4 x countersunk M3 x 12 to the car",
                             "floor down, tilt 10-15 deg, keep supports out of the cup and the clevis"),
    "tough_resin/arm.stl": ("main link: fork on BOTH lift-servo discs (4 x countersunk M3 x 8 each, in a hub ring) -> I-section beam with diamond windows -> G1 boss with 2 x 3x8x3 bearings", "lying flat as exported, tilt 15 deg"),
    "tough_resin/follower.stl": ("parallel link S2 -> G2 (keeps the gripper level), I-section with diamond windows, 2 x 3x8x3 bearings in each end", "lying flat as exported"),
    "tough_resin/head.stl": ("gripper body: windowed cup for the grip servo (1 x M3 set screw), clevis for G1/G2, and a clevis for jaw_right (column with a nut slot above, thin lower arm below)", "cup opening up, tilt 15-30 deg; keep supports off the two small rings at jaw_right's pivot"),
    "gripper_silicone/jaw_left.stl": ("SILICONE GRIPPER - left claw: knuckle bolted to the grip servo's output disc (4 x countersunk M3 x 12 from below), blade for the silicone", "knuckle up, tilt 30 deg, supports on the outer face; keep teeth and the blade groove clean"),
    "gripper_silicone/jaw_right.stl": ("SILICONE GRIPPER - right claw: one 3x8x3 bearing in the bottom, one in the top of the knuckle (countersunk M3 x 20 up through the head's lower arm into the column's nut)", "knuckle up, tilt 30 deg, supports on the outer face, none in the bearing pockets"),
    "gripper_silicone/FLEX_left.stl": ("SILICONE GRIPPER - one-piece silicone pad + 55 mm finger, left (Tenacious Flex)", "UPRIGHT on its flat bottom, NO supports, rafts off"),
    "gripper_silicone/FLEX_right.stl": ("SILICONE GRIPPER - one-piece silicone pad + 55 mm finger, right (Tenacious Flex)", "UPRIGHT on its flat bottom, NO supports, rafts off"),
    "gripper_teeth/jaw_left.stl": ("TOOTHED CLAMP - left jaw: two toothed C-rings for a 65 mm bottle, front tip pinches small things; knuckle bolts to the grip servo's output disc (4 x countersunk M3 x 12 from below)",
                                   "knuckle up, tilt 30 deg, supports on the outer face; keep the teeth clean"),
    "gripper_teeth/jaw_right.stl": ("TOOTHED CLAMP - right jaw: one 3x8x3 bearing in the bottom, one in the top of the knuckle (countersunk M3 x 20 up through the head's lower arm into the column's nut)", "knuckle up, tilt 30 deg, supports on the outer face, none in the bearing pockets"),
}
ORDER = list(INFO)
for kit, title, servos in (("with_swivel", "Design A: with swivel (3 servos)", 3),
                           ("no_swivel", "Design B: no swivel (2 servos, fixed base)", 2)):
    rows = []
    for rel in ORDER:
        fp = os.path.join(ROOT, "print_kit", kit, rel)
        if not os.path.exists(fp):
            continue
        m = trimesh.load(fp)
        resin = "Siraya Tech Tenacious Flex Black 70A" if "FLEX_" in rel else "tough"  # tough = Phrozen TR300
        rows.append({"file": rel, "quantity": 1, "resin": resin, "purpose": INFO[rel][0], "orientation": INFO[rel][1],
                     "watertight": bool(m.is_watertight), "volume_cm3": round(float(m.volume) / 1000, 2),
                     "size_mm": [round(float(x), 1) for x in m.bounding_box.extents]})
    bad = [r["file"] for r in rows if not r["watertight"]]
    vt_common = sum(r["volume_cm3"] for r in rows if r["resin"] == "tough" and r["file"].startswith("tough_resin"))
    vt_sil = vt_common + sum(r["volume_cm3"] for r in rows if r["resin"] == "tough" and r["file"].startswith("gripper_silicone"))
    vt_teeth = vt_common + sum(r["volume_cm3"] for r in rows if r["file"].startswith("gripper_teeth"))
    vt = vt_sil
    vf = sum(r["volume_cm3"] for r in rows if r["resin"] != "tough")
    d = os.path.join(ROOT, "print_kit", kit)
    n_disc = 12 if servos == 3 else 8          # 4 per disc: both lift discs (+ the swivel servo's output disc)
    n_set = servos
    n8, n12, n20 = n_disc + n_set, 4 + 4, 4
    n_bolts = n8 + n12 + n20
    n_nuts = 3 + 1 + n_set + 4
    packs = {"M3x8": -(-n8 // 5), "M3x12": -(-n12 // 5), "M3x20": -(-n20 // 5), "M3 nuts": -(-n_nuts // 5)}
    cost = 8 * 3 + sum(packs.values())
    json.dump({"project": f"Project Clamp {VER} - {title}", "units": "mm", "printer": "MSLA resin",
               "resins": {"tough": "Phrozen TR300 (rigid)", "flex": "Siraya Tech Tenacious Flex Black 70A"}, "parts": rows,
               "hardware": {"shop": "Voltaat, Doha (voltaat.com) - online, delivers in Qatar",
                            "bearing 3x8x3 (VT-1666)": 8, "M3 stainless flat-head (countersunk) Phillips screws": n_bolts, "M3 nuts": n_nuts, "washers": 0,
                            "screws_by_length": {"M3x8": n8, "M3x12": n12, "M3x20": n20}, "voltaat_5pc_packs": packs, "approx_cost_QAR": cost},
               "resin_needed_ml_estimate": {"tough": round(vt * 1.25), "tenacious_flex": round(vf * 1.25)}},
              open(os.path.join(d, "manifest.json"), "w"), indent=1)
    hw = ["- " + ("3 × DSServo RDS3225, each with its two round metal discs (output disc on the spline, idler disc on the other side)"
                  if servos == 3 else "2 × DSServo RDS3225, each with its two round metal discs"),
          f"- **Everything else comes from ONE online shop: [Voltaat](https://www.voltaat.com), Doha (delivers in Qatar). About QAR {cost} + delivery:**",
          "  - 8 × [Ball Bearing 3×8×3 mm](https://www.voltaat.com/products/3x8x3-ball-bearing) (VT-1666), QAR 3 each.",
          f"  - {packs['M3x8']} × [M3 Stainless Steel Phillips Flat Head Screws – 5 Pcs, **8 mm**](https://www.voltaat.com/products/m3-stainless-steel-phillips-flat-head-screws-5-pcs?variant=48690528158013) (VT-4025), QAR 1 per pack.",
          f"  - {packs['M3x12']} × the same, **12 mm** ([variant](https://www.voltaat.com/products/m3-stainless-steel-phillips-flat-head-screws-5-pcs?variant=48690528190781), VT-4026).",
          f"  - {packs['M3x20']} × the same, **20 mm** ([variant](https://www.voltaat.com/products/m3-stainless-steel-phillips-flat-head-screws-5-pcs?variant=48690528256317), VT-4028).",
          f"  - {packs['M3 nuts']} × [Hex Nuts Kit – 5 Pcs, **M3**](https://www.voltaat.com/products/m2-m3-m4-nut-5-pcs?variant=39571347964006) (VT-1327), QAR 1 per pack.",
          "- **No washers, no other screw type.** Every screw is a countersunk (flat-head) M3; every head sits in a printed cone and every nut in a printed hex pocket. "
          "No screw head or nut ever touches a bearing: printed rings press the bearings' inner rings.",
          "- **Tool from [Al Annabi Electronics](https://alannabi.qa) (Salwa Road, Doha):** a long Phillips #1, e.g. the "
          "[Stanley Phillips screwdriver PH1 × 150 mm](https://alannabi.qa/product/stanley-powerful-phillips-screwdriver-ph1x150mm/), QR 16. "
          "Its long shaft reaches the car screws next to the servo cup. Also pliers to hold a nut. "
          "(Al Annabi has no ball bearings or loose M3 screws, and its M3–M6 screw-and-washer kit is out of stock, so the hardware comes from Voltaat.)",
          f"- **Screws** ({n_bolts}) **and nuts** ({n_nuts}) by job:",
          f"  - {n_disc} × M3 × 8: printed parts to the servo discs, 4 per disc ("
          + ("both lift discs and the swivel servo's bottom (output) disc" if servos == 3 else "both lift discs") + "). Each part has 4 holes; they line up with 4 alternate holes of the disc.",
          "  - 4 × M3 × 12: jaw_left to the grip servo's output disc, from below.",
          "  - 3 × M3 × 20 + 3 nuts: the hinges S2, G1, G2. The head sits flush in the cone on one cheek; the nut drops into the hex pocket on the other cheek.",
          "  - 1 × M3 × 20 + 1 nut: jaw_right. Up from below through the head's lower arm and jaw_right's bearings into a nut in the slot in the head's column.",
          f"  - {n_set} × M3 × 8 + {n_set} nuts: one set screw per servo cup (nut in the slot, screw presses on the case). Snug, not tight.",
          "  - 4 × M3 × 12 + 4 nuts: " + ("the pedestal" if servos == 3 else "the base") + " to the car (heads in the floor's cones, nuts under the car).",
          "- From the servo box: each disc's own centre screw.",
          "- Optional: a little PTFE dry lube or silicone grease on the claw teeth.",
          f"- 6.0–6.8 V BEC rated at least {8 if servos == 3 else 6} A; Arduino/ESP32 with `firmware/clamp_arm_v16/clamp_arm_v16.ino` "
          f"(set `HAS_SWIVEL = {'true' if servos == 3 else 'false'}`, and `TEETH = true` if you fit the toothed clamp)"]
    steps = ["1. **Bearings:** press one 3×8×3 into each side of every boss: both ends of the follower and the arm's G1 boss (each boss takes 2), "
             "and jaw_right (one into the bottom of the knuckle, one into the top). Push them in straight against the shoulder with a flat screwdriver handle; a drop of CA glue if one is loose.",
             "2. **Centre every servo** (1500 µs), then fit both discs on each one with their centre screws."]
    if servos == 3:
        steps += ["3. **Swivel:** screw the pedestal to the car first (4 × M3 × 12, nuts under the car). The swivel servo goes in **output disc down**. "
                  "Set the base over it: its collar drops onto the top (idler) disc, its bottom arm sits under the output disc. Screw the bottom arm to the "
                  "output disc from below (4 × M3 × 8), base pointing forward. Then slide the servo's far end into the pedestal's cup and tighten its set screw. "
                  "The top disc needs no screws: the collar centres it and the bottom disc carries the turning."]
    else:
        steps += ["3. **Base:** screw it to the car with 4 × M3 × 12 (heads in the floor's cones, nuts under the car). Do this before the lift servo goes in: "
                  "a straight screwdriver reaches all four holes."]
    steps += ["4. **Lift servo:** slide its far end into the base's cup and tighten the set screw. Screw the arm's two plates to the "
              "two discs (4 × M3 × 8 each, into the hub rings) with the arm horizontal.",
              "5. **Follower:** drop a nut into the hex pocket on the S2 cheek, then push an M3 × 20 through the cone on the other cheek and the follower's bearings, and tighten into the nut. Snug: the bearings turn, the screw doesn't.",
              "6. **Head:** slide the grip servo's far end into the head's cup (shaft down) and tighten its set screw. jaw_right: drop a nut into the slot in the head's "
              "column, hold jaw_right between the column and the head's thin lower arm, then push an M3 × 20 up through the lower arm, both bearings and the column, and tighten into the nut. jaw_left: line it up mirror-image "
              "to jaw_right (pads parallel, about 65 mm apart) and screw it to the output disc with 4 × M3 × 12 from below.",
              "7. **Head onto the arm:** nuts in the hex pockets, then M3 × 20 through the head's G1 cheeks and the arm's bearings, and through the G2 cheeks and the "
              "follower's bearings, nuts.",
              "8. **Silicone gripper only:** slide each `FLEX` piece onto its claw's blade **from the front**. The toothed clamp needs nothing more."]
    L = [f"# Project Clamp {VER} - {title}", "", f"All {len(rows)} STL files are checked watertight"
         f"{'' if not bad else ' (except: ' + ', '.join(bad) + ')'}. Units: mm.",
         "Rigid parts: **Phrozen TR300**. Silicone parts: **Siraya Tech Tenacious Flex Black 70A**.",
         "Slice them in your resin printer's slicer (Chitubox, Lychee or the printer's own) with your printer and resin profile. Do not hollow anything.", "",
         "**Pick ONE gripper**: print `tough_resin/` plus EITHER `gripper_silicone/` (pads + long fingers, camera-readable squeeze) "
         "OR `gripper_teeth/` (simple rigid toothed bottle clamp, no silicone). Both use the same head, knuckles and hardware.", "",
         "| # | File | Resin | Size (mm) | What it is | Orientation |", "|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        L.append(f"| {i} | `{r['file']}` | {'TR300' if r['resin'] == 'tough' else 'Tenacious Flex'} | {' × '.join(str(x) for x in r['size_mm'])} | {r['purpose']} | {r['orientation']} |")
    L += ["", f"One of each. Resin including supports: silicone gripper build about {round(vt_sil*1.25)} ml TR300 + {round(vf*1.25)} ml Tenacious Flex; "
          f"toothed clamp build about {round(vt_teeth*1.25)} ml TR300 and no silicone.", "",
          "## 1. Fit test first (15 minutes)", "",
          "Print `fit_test`, wash and cure it like the real parts, then:", "",
          "- **Nut pocket and countersink** (the small block): an M3 nut must drop into the hex pocket and stay, and a countersunk M3 head must sit flush in the cone. If the nut is loose, glue it in when you assemble; if it won't go in, file the pocket.",
          "- **Disc gauge:** put both discs on a servo and slide the gauge over it. Both pads must sit flat on both discs with the holes lining up. "
          "If the gap is wrong or the holes don't line up, measure your discs (outer face to outer face, and the hole circle) and set "
          "`DISC_FACE` and `DISC_HOLE_R` at the top of `cad/clamp_arm_v13.py` (v16 uses them), then run `python cad/clamp_arm_v16.py`. The 4 gauge holes have the same cones as the parts: try an M3 × 8.",
          "- **Bearing pockets:** push a 3×8×3 into each. v16 is drawn for the **2-notch** pocket (8.15 mm). If that one is too loose or too tight, "
          "set `BRG_D` at the top of `cad/clamp_arm_v16.py` to the one that is a firm push.", "",
          "## 2. Print", "", "The TR300 parts, then the two `FLEX_*` pieces on their own plate (upright, no supports).", "",
          "## 3. Assembly", "", *steps, "",
          "## Post-processing", "",
          "- **TR300:** wash, remove supports, clear every hole, the bearing pockets and the gear teeth with a pick, then cure 15 min dry, no heat.",
          "- **Claws / jaws:** after curing, rock them through their full range by hand a few times. They should swing freely with a little play: "
          "the teeth are cut 0.25 mm thin each and the knuckles sit 0.3 mm further apart than a tight mesh.",
          "- **Tenacious Flex:** 2–3 min wash (ethanol preferred), then cure 10–15 min under water. Don't over-cure.", "",
          "## Hardware (not printed)", "", *hw, "",
          "## Prompt for the session that runs the printer", "", "```",
          f"I have a resin (MSLA) 3D printer. Attached is print_kit_{VER}_{kit}.zip with STL files and manifest.json.",
          "1. Unzip it and read manifest.json (resin and orientation for each part; one of each).",
          "2. Ask me for my printer, slicer and resin profiles (TR300 for tough_resin/, Tenacious Flex 70A for flex_resin/), and confirm the build-plate size.",
          "3. First job: fit_test only, on 3-5 mm supports. Wait for my result before the rest.",
          "4. Print tough_resin/ plus the gripper folder I choose. TR300 parts and FLEX parts go on SEPARATE plates, as few plates as fit. Do not hollow anything.",
          "5. Tough parts: orient as manifest.json says and auto-support, with supports off gear teeth, bearing pockets, disc faces and the jaw grooves. FLEX parts: upright on the flat bottom, no supports, rafts off.",
          "6. Slice, show me each plate and its print time, and only send to the printer after I confirm.", "```", ""]
    open(os.path.join(d, "PRINT_LIST.md"), "w").write("\n".join(L))
    print(kit, len(rows), "files, non-watertight:", bad, "| tough ml", round(vt * 1.25), "| flex ml", round(vf * 1.25))
