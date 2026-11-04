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
    "spline_test": ("PRINT FIRST - 3 servo-shaft sockets (1/2/3 notches = 0.00/0.05/0.10 mm clearance); pick the one that pushes on snugly", "flat on the plate"),
    "horn_test_disc": ("PRINT FIRST - must drop onto the servo's metal horn screws", "flat on the plate"),
    "pedestal": ("fixed base on the car; swivel servo + plain bore the turntable post snaps into", "floor down, tilt 15-30 deg, no supports in the bore"),
    "yaw_pinion": ("20T swivel gear; spline socket pushes onto the swivel servo shaft", "hub down, supports off the teeth and out of the socket"),
    "yaw_spacer": ("tube between the two 608 bearings", "upright"),
    "base_turntable": ("shoulder + 40T ring gear + snap post underneath; holds the lift servo; S2 snap pin", "tilt 30-45 deg, supports off the teeth and the post fingers"),
    "base_fixed": ("shoulder fixed to the car (4 holes for screws or zip ties); holds the lift servo; S2 snap pin", "floor down, tilt 15-30 deg"),
    "main_link": ("driven arm link; spline hub pushes onto the lift servo shaft", "tilt 30-45 deg, no supports inside the spline socket"),
    "follower_link": ("passive arm link", "tilt 30-45 deg"),
    "gripper_head": ("head: grip servo deck, snap pins for the arm, idlers and gear B, cowl groove", "deck top down, tilt 15-30 deg, keep supports off the snap pins"),
    "servo_cowl": ("cover over the grip servo; presses into the deck groove", "open side down"),
    "gear_A_crank": ("gear + crank; spline hub pushes onto the grip servo shaft", "flat, supports off the teeth and out of the socket"),
    "gear_B_crank": ("gear + crank; snaps up onto the head's 6 mm pin", "flat, supports off the teeth"),
    "idler_link_x2": ("four-bar idler links (print TWO)", "flat"),
    "jaw_left": ("left rigid jaw with 2 snap pins (crank, idler); the silicone slides onto it", "tilt 30-45 deg, supports on the outer face, keep the groove and pins clean"),
    "jaw_right": ("right rigid jaw with 2 snap pins", "tilt 30-45 deg, supports on the outer face, keep the groove and pins clean"),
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
    hw = ["- " + ("3 × DSServo RDS3225 (270° version recommended for the swivel)" if servos == 3 else "2 × DSServo RDS3225"),
          "- From the servo box only: each servo's centre screw (holds the printed spline hub) and its 4 ear screws (self-tap into the 2.5 mm pilot holes). The metal horns are not used.",
          "- No bolts, nuts, rods or bearings: every joint is a printed snap fit.",
          "- To fix the base to the car: 4 screws or zip ties through the base holes.",
          "- A dab of grease on the swivel post and the pivot pins (optional).",
          f"- 6.0–6.8 V BEC rated at least {8 if servos == 3 else 6} A; Arduino/ESP32 with `firmware/clamp_arm_v7/clamp_arm_v7.ino` "
          f"(set `HAS_SWIVEL = {'true' if servos == 3 else 'false'}`)"]
    L = [f"# Project Clamp {VER} - {title}", "", f"All {len(rows)} STL files are checked watertight"
         f"{'' if not bad else ' (except: ' + ', '.join(bad) + ')'}. Units: mm.",
         "Slice them in your resin printer's slicer (Chitubox, Lychee or the printer's own) with your printer and resin profile.", "",
         "| # | File | Qty | Resin | Size (mm) | What it is | Orientation |", "|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        L.append(f"| {i} | `{r['file']}` | **{r['quantity']}** | {r['resin']} | {' × '.join(str(x) for x in r['size_mm'])} | {r['purpose']} | {r['orientation']} |")
    L += ["", f"Total: about {round(vt*1.25)} ml of tough resin and {round(vf*1.25)} ml of Tenacious Flex, including supports.", "",
          "## Order", "", "1. `spline_test` first: push it onto a servo shaft and use the snuggest socket. If none fits, change `SPLINE_CLR` in `cad/clamp_arm_v9.py` and re-export.", "2. The rigid parts.",
          "3. The two `FLEX_*` pieces in Tenacious Flex, upright, no supports.", "",
          "## Fitting the silicone", "", "Slide each `FLEX` piece onto its jaw **from the front**. The bead runs in the groove and stops at the closed end.", "",
          "## Snap-fit assembly (no tools)", "",
          "1. Servos: screw the ears into the pilot holes with the servo's own screws. Centre all servos (1500 µs).",
          "2. Push the main link's spline hub onto the lift servo shaft with the arm level, and fit the servo's centre screw. Do the same for gear A on the grip servo" + (" and the pinion on the swivel servo." if servos == 3 else "."),
          "3. Gear B: slide it in under gear A and push it UP onto the head's 6 mm pin until the barb clicks below it. Mesh it with both cranks pointing forward.",
          "4. Idlers: press each one down onto the palm pins. Jaws: press the crank pin up through the crank and the idler pin down through the idler.",
          "5. Arm: press the main link onto the head's upper pin (G1), and the follower onto the head's lower pin (G2) and the shoulder pin (S2)." + (" Swivel: push the turntable's post down into the pedestal until it clicks, with the ring meshed to the pinion." if servos == 3 else ""),
          "6. Press the cowl into the deck groove, then slide the silicone pieces onto the jaws.",
          "To take a snap joint apart, pinch the two halves of the barb together and pull.", "",
          "## Post-processing", "", "- Tough resin: wash and cure fully. Clean any resin out of the slots in the snap pins so they can flex.",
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
