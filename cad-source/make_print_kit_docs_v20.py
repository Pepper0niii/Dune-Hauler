#!/usr/bin/env python3
"""Write PRINT_LIST.md + manifest.json for print_kit/with_swivel and print_kit/no_swivel, v20 FDM (Bambu Lab P1S, PLA).
Checks every STL. The resin wording of make_print_kit_docs_v19.py is left as it was; this one describes the FDM kit that
clamp_arm_v20.py writes (parts laid flat by orient_fdm, see print_kit/*/orientation.json).

    python cad/make_print_kit_docs_v20.py      # after clamp_arm_v20.py
"""
import json
import os

import trimesh

VER = "v20"
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
WHAT = {
    "tough_resin/fit_test.stl": "FIT TEST, print first: fork gauge (inside 52.5), bearing pockets 8.10 / 8.15 / 8.20, nut pockets 5.5 / 5.6 / 5.7, "
                                "M3 holes 3.3 / 3.4 / 3.5 (1-3 notches or dimples; 2 = the size the parts use)",
    "tough_resin/arm.stl": "main link: fork on both lift-servo discs (inside 52.5), G1 boss with 2 bearings",
    "tough_resin/follower.stl": "parallel link S2 -> G2, 2 bearings in each end",
    "tough_resin/head.stl": "gripper body: grip-servo housing, G1/G2 clevis, column and bottom plate for jaw_right's axle",
    "tough_resin/base.stl": "shoulder: lift-servo housing, S2 clevis, bumper stop; fixed kit: 4 x M3 x 12 to the car (or the v20 car plate)",
    "tough_resin/pedestal.stl": "Design A only: swivel-servo housing, 4 x M3 x 12 to the car",
    "gripper_teeth/jaw_left.stl": "CRAB CLAW left (bolts to the grip servo's disc); lies flat, gear axis vertical",
    "gripper_teeth/jaw_right.stl": "CRAB CLAW right (2 bearings, M3 x 35 axle); lies flat, gear axis vertical",
    "gripper_silicone/jaw_left.stl": "silicone gripper, left rigid jaw (not recommended on FDM)",
    "gripper_silicone/jaw_right.stl": "silicone gripper, right rigid jaw (not recommended on FDM)",
    "gripper_silicone/FLEX_left.stl": "silicone pad for flexible resin: does not print on FDM without TPU; skip",
    "gripper_silicone/FLEX_right.stl": "silicone pad for flexible resin: does not print on FDM without TPU; skip",
}
SUPPORT = {
    "tough_resin/fit_test.stl": "none needed (bores bridge); brim off",
    "tough_resin/arm.stl": "lies on its side (layers along the arm); tree supports; brim 5 mm",
    "tough_resin/follower.stl": "few; brim 5 mm (thin standing strip)",
    "tough_resin/head.stl": "tree supports; block them in the servo housing and the bearing pockets",
    "tough_resin/base.stl": "tree supports; block them in the servo housing and the S2 clevis",
    "tough_resin/pedestal.stl": "tree supports; block them in the servo housing",
}
_hw = os.path.join(ROOT, f"out_{VER}", "viewer", "hardware.json")
FITROWS = [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in json.load(open(_hw))["fits"]] if os.path.exists(_hw) else []
for kit, title in (("with_swivel", "Design A: with swivel (3 servos)"), ("no_swivel", "Design B: no swivel (2 servos, fixed base)")):
    d = os.path.join(ROOT, "print_kit", kit)
    op = os.path.join(d, "orientation.json")
    ORI = json.load(open(op)) if os.path.exists(op) else {}
    rows = []
    for rel in WHAT:
        fp = os.path.join(d, rel)
        if not os.path.exists(fp):
            continue
        m = trimesh.load(fp)
        o = ORI.get(rel, {})
        rows.append({"file": rel, "quantity": 1, "material": "TPU (not FDM-tested)" if "FLEX_" in rel else "PLA", "purpose": WHAT[rel],
                     "orientation": "laid flat for FDM: import as is, do not rotate", "supports": SUPPORT.get(rel, "little or none; keep teeth clean"),
                     "watertight": bool(m.is_watertight), "volume_cm3": round(float(m.volume) / 1000, 2),
                     "size_mm": [round(float(x), 1) for x in m.bounding_box.extents], "bed_contact_mm2": o.get("bed_contact_mm2")})
    bad = [r["file"] for r in rows if not r["watertight"]]
    json.dump({"project": f"Project Clamp {VER} FDM - {title}", "units": "mm", "printer": "Bambu Lab P1S, 0.4 mm nozzle (FDM)",
               "material": "PLA (used at about 20 C)", "parts": rows}, open(os.path.join(d, "manifest.json"), "w"), indent=1)
    L = [f"# Project Clamp {VER} FDM - {title}", "", f"{len(rows)} STL files, all checked watertight" + ("" if not bad else f" except {', '.join(bad)}") + ". Units: mm.",
         "Printer: Bambu Lab P1S, 0.4 mm nozzle. Material: PLA. Every file is already laid flat for FDM: import at 100 %, do not rotate or scale.", "",
         "**Print `tough_resin/fit_test.stl` first** and check it (below) before printing the parts.",
         "Gripper: print `gripper_teeth/` (crab claws). The silicone gripper needs flexible material and is not set up for FDM.", "",
         "| # | File | Size on bed (mm) | What it is | Supports |", "|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        L.append(f"| {i} | `{r['file']}` | {' × '.join(str(x) for x in r['size_mm'])} | {r['purpose']} | {r['supports']} |")
    L += ["", "## Suggested Bambu Studio settings (starting points)", "",
          "- Bambu PLA Basic (or your PLA) profile, 0.16 mm layers (0.12 mm for the claws if you want cleaner teeth).",
          "- Walls 4, top/bottom 5, infill 30 % gyroid. Supports: tree (auto), on build plate only where the table says so.",
          "- No X-Y hole compensation: the fits below already come from your fit test on this printer.", "",
          "## Fit test (v20)", "",
          "Prints lying down, the way the parts lie, so its bores and nut pockets come out like the parts' bores.",
          "- **Fork gauge:** pads 52.5 mm apart inside. Fit both discs on a servo and slide the gauge over them: snug, not forced. The 4 holes line up with the disc's holes.",
          "- **Bearing pockets** (1-3 notches = 8.10 / 8.15 / 8.20): the parts use 2 notches (8.15).",
          "- **Nut pockets** (1-3 dimples = 5.5 / 5.6 / 5.7): the parts use 5.6.",
          "- **M3 holes** (1-3 dimples = 3.3 / 3.4 / 3.5): the parts use 3.4.",
          "- **Length:** crossbar back face to the end of the nut block is drawn 67.00 mm; the pads' outsides 61.50 mm.", "",
          "## Measurements and fits", "", "| Interface | Printed | Takes | Note |", "|---|---|---|---|", *FITROWS, "",
          "Assembly steps and hardware are v19.1's (`README.md`, v19.1 and v19 sections): the right claw's axle is an M3 × 35 (30 also fits), "
          "the claw stop pins and the car screws M3 × 12 (14 also works), stop pins go in last. One difference: the arm's plates sit "
          "0.25 mm off each disc until the 2 × 7 screws pull them on.", ""]
    open(os.path.join(d, "PRINT_LIST.md"), "w").write("\n".join(L))
    print(kit, len(rows), "files, non-watertight:", bad)
