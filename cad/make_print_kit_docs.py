#!/usr/bin/env python3
"""Write PRINT_LIST.md + manifest.json for print_kit/with_swivel and print_kit/no_swivel (checks every STL)."""
import glob
import json
import os
import sys

import trimesh

VER = sys.argv[1] if len(sys.argv) > 1 else "v8"
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
INFO = {
    "horn_test_disc": ("PRINT FIRST - must drop onto the servo's metal horn screws", "flat on the plate"),
    "pedestal": ("fixed base on the car, holds the swivel servo + 2x 608 bearings", "floor down, tilt 15-30 deg, no supports in the bearing bore"),
    "yaw_pinion": ("20T swivel gear on the swivel servo horn", "flat, supports off the teeth"),
    "yaw_spacer": ("tube between the two 608 bearings", "upright"),
    "base_turntable": ("shoulder + 40T ring gear, holds the lift servo", "tilt 30-45 deg, supports off the teeth"),
    "base_fixed": ("shoulder that bolts straight to the car (4x M3), holds the lift servo", "floor down, tilt 15-30 deg"),
    "main_link": ("driven arm link (on the lift servo horn)", "tilt 30-45 deg"),
    "follower_link": ("passive arm link", "tilt 30-45 deg"),
    "gripper_head": ("head: grip servo deck, pivots, palm", "deck top down, tilt 15-30 deg"),
    "servo_cowl": ("cover over the grip servo", "open side down"),
    "gear_A_crank": ("gear + crank on the grip servo horn", "flat, supports off the teeth"),
    "gear_B_crank": ("gear + crank on the M4 axle", "flat, supports off the teeth"),
    "idler_link_x2": ("four-bar idler links (print TWO)", "flat"),
    "jaw_left": ("left rigid jaw; the silicone slides onto it", "tilt 30-45 deg, supports on the outer face, keep the groove clean"),
    "jaw_right": ("right rigid jaw", "tilt 30-45 deg, supports on the outer face, keep the groove clean"),
    "FLEX_left": ("one-piece silicone: pad lattice + long finger, left", "UPRIGHT on its flat bottom, NO supports, rafts off"),
    "FLEX_right": ("one-piece silicone: pad lattice + long finger, right", "UPRIGHT on its flat bottom, NO supports, rafts off"),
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
        resin = "Siraya Tech Tenacious Flex Black 70A" if rel.startswith("flex_resin") else "tough"
        rows.append({"file": rel, "quantity": 2 if n == "idler_link_x2" else 1, "resin": resin, "purpose": INFO[n][0],
                     "orientation": INFO[n][1], "watertight": bool(m.is_watertight), "volume_cm3": round(float(m.volume) / 1000, 2),
                     "size_mm": [round(float(x), 1) for x in m.bounding_box.extents]})
    bad = [r["file"] for r in rows if not r["watertight"]]
    vt = sum(r["volume_cm3"] * r["quantity"] for r in rows if r["resin"] == "tough")
    vf = sum(r["volume_cm3"] * r["quantity"] for r in rows if r["resin"] != "tough")
    d = os.path.join(ROOT, "print_kit", kit)
    json.dump({"project": f"Project Clamp {VER} - {title}", "units": "mm", "printer": "MSLA resin", "parts": rows,
               "resin_needed_ml_estimate": {"tough": round(vt * 1.25), "tenacious_flex": round(vf * 1.25)}},
              open(os.path.join(d, "manifest.json"), "w"), indent=1)
    hw = ["- 3 × DSServo RDS3225 (270° version recommended for the swivel)" if servos == 3 else "- 2 × DSServo RDS3225",
          *(["- 2 × 608ZZ bearings, 1 × M8×60 bolt, M8 nylock nut, 2 washers", "- 4 × M4 + nuts (pedestal to car)"]
            if servos == 3 else ["- 4 × M3 + nuts (fixed shoulder to car)"]),
          "- M4: 3 × M4×20 (arm pivots), 1 × M4×40 (gear-B axle)",
          f"- M3: {4*servos} × M3×12 + nuts (servo ears), {4*servos} × M3×8 (horns), 2 × M3×14 (crank to jaw), 4 × M3×12 (idler links)",
          f"- 6.0–6.8 V BEC rated at least {8 if servos == 3 else 6} A; Arduino/ESP32 with `firmware/clamp_arm_v7/clamp_arm_v7.ino` "
          f"(set `HAS_SWIVEL = {'true' if servos == 3 else 'false'}`)"]
    L = [f"# Project Clamp {VER} - {title}", "", f"All {len(rows)} STL files are checked watertight"
         f"{'' if not bad else ' (except: ' + ', '.join(bad) + ')'}. Units: mm.",
         "Slice them in your resin printer's slicer (Chitubox, Lychee or the printer's own) with your printer and resin profile.", "",
         "| # | File | Qty | Resin | Size (mm) | What it is | Orientation |", "|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        L.append(f"| {i} | `{r['file']}` | **{r['quantity']}** | {r['resin']} | {' × '.join(str(x) for x in r['size_mm'])} | {r['purpose']} | {r['orientation']} |")
    L += ["", f"Total: about {round(vt*1.25)} ml of tough resin and {round(vf*1.25)} ml of Tenacious Flex, including supports.", "",
          "## Order", "", "1. `horn_test_disc` first: check it against your RDS3225 metal horn.", "2. The rigid parts.",
          "3. The two `FLEX_*` pieces in Tenacious Flex, upright, no supports.", "",
          "## Fitting the silicone", "", "Slide each `FLEX` piece onto its jaw **from the front**. The bead runs in the groove and stops at the closed end.", "",
          "## Post-processing", "", "- Tough resin: tap the **2.5 mm holes M3** and the **3.3 mm holes M4**."
          + (" Press the 608ZZ bearings into the pedestal." if servos == 3 else ""),
          "- Tenacious Flex: 2–3 min wash (ethanol preferred), then cure 10–15 min under water. Don't over-cure.", "",
          "## Hardware (not printed)", "", *hw, "",
          "## Prompt for the session that runs the printer", "", "```",
          f"I have a resin (MSLA) 3D printer. Attached is print_kit_{VER}_{kit}.zip with STL files and manifest.json.",
          "1. Unzip it and read manifest.json (quantity, resin and orientation for each part).",
          "2. Ask me for my printer, slicer and resin profiles, and confirm the build-plate size.",
          "3. Put tough-resin parts and Tenacious Flex parts on SEPARATE plates, as few plates as fit. idler_link_x2 = print 2. Do not hollow anything.",
          "4. Tough parts: tilt 30-45 deg and auto-support, with supports off gear teeth, bearing bores and the jaw grooves. FLEX parts: upright on the flat bottom, no supports, rafts off.",
          "5. Slice, show me each plate and its print time, and only send to the printer after I confirm. Print horn_test_disc first as its own job.", "```", ""]
    open(os.path.join(d, "PRINT_LIST.md"), "w").write("\n".join(L))
    print(kit, len(rows), "files, non-watertight:", bad, "| tough ml", round(vt * 1.25), "| flex ml", round(vf * 1.25))
