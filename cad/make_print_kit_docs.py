#!/usr/bin/env python3
"""Write PRINT_LIST.md + manifest.json for print_kit/with_swivel and print_kit/no_swivel (checks every STL)."""
import glob
import json
import os
import sys

import trimesh

VER = sys.argv[1] if len(sys.argv) > 1 else "v11"
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
INFO = {
    "fit_test_A_holes": ("PRINT FIRST - holes for the test pin at 0.20/0.25/0.30/0.40 mm clearance (1-4 notches), one twist-lock hole, two rail grooves (0.25 / 0.35)", "flat on 3-5 mm supports (not straight on the plate: first-layer bleed closes holes)"),
    "fit_test_B_pins": ("PRINT FIRST - the 6 mm test pin, a twist-lock pin and a rack tongue sample for coupon A", "flat, pins up, on 3-5 mm supports"),
    "spline_test": ("PRINT FIRST - 4 servo-shaft sockets at 0.10/0.15/0.20/0.25 mm (1-4 notches); v10 uses 0.15 (2 notches)", "sockets up, on 3-5 mm supports, none inside the sockets"),
    "pedestal": ("fixed base on the car: swivel servo + plain bore for the turntable post, diamond-lattice floor and deck", "floor down, tilt 10-15 deg, keep supports out of the post bore"),
    "yaw_pinion": ("20T swivel gear; spline socket pushes onto the swivel servo shaft", "hub down as exported, supports off the teeth and out of the socket"),
    "base_turntable": ("shoulder: diamond-lattice shield walls, 40T ring gear with a spiral rosette, hollow post; holds the lift servo; twist-lock hole for the follower", "tilt 30-45 deg, supports off the ring teeth and the post groove"),
    "base_fixed": ("shoulder fixed to the car (4 holes for screws or zip ties): diamond-lattice shield walls; holds the lift servo", "floor down, tilt 15-30 deg"),
    "main_link": ("driven arm link: leaf shape, diamond lattice, raised rim; spline hub pushes onto the lift servo; twist-lock hole at the head", "flat as exported, pivot holes vertical, supports on the flat face only"),
    "follower_link": ("passive arm link: leaf shape, diamond lattice, raised rim; twist-lock hole at the head, twist-lock pin into the shoulder", "flat as exported, pivot holes vertical, supports on the flat face only"),
    "gripper_head": ("head: one broad diamond-lattice deck, shield cheeks, two dovetail rails underneath, two twist-lock pins for the arm, cowl groove", "deck top down as exported, tilt 10-15 deg, no supports in the rail grooves or on the twist-lock lugs"),
    "servo_cowl": ("diamond-lattice cover over the grip servo; slips into the deck groove", "open side down"),
    "grip_pinion": ("16T module-2 pinion with a rosette web; spline hub pushes onto the grip servo shaft and drives both racks", "hub down as exported, supports off the teeth and out of the socket"),
    "rack_jaw_left": ("left jaw: rack + dovetail tongue + diamond-lattice arm + silicone blade in ONE part", "tilt 30-45 deg with the tongue up, supports on the outer jaw face only; keep teeth, tongue and groove clean"),
    "rack_jaw_right": ("right jaw: rack + dovetail tongue + diamond-lattice arm + silicone blade in ONE part", "tilt 30-45 deg with the tongue up, supports on the outer jaw face only; keep teeth, tongue and groove clean"),
    "FLEX_left": ("one-piece silicone: pad lattice + 55 mm finger, left", "UPRIGHT on its flat bottom, NO supports, rafts off"),
    "FLEX_right": ("one-piece silicone: pad lattice + 55 mm finger, right", "UPRIGHT on its flat bottom, NO supports, rafts off"),
    "FLEX_swivel_clip": ("silicone retaining ring for the swivel post (replaces the v9 barbs)", "flat, lugs up, NO supports"),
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
        rows.append({"file": rel, "quantity": 1, "resin": resin, "purpose": INFO[n][0],
                     "orientation": INFO[n][1], "watertight": bool(m.is_watertight), "volume_cm3": round(float(m.volume) / 1000, 2),
                     "size_mm": [round(float(x), 1) for x in m.bounding_box.extents]})
    bad = [r["file"] for r in rows if not r["watertight"]]
    vt = sum(r["volume_cm3"] * r["quantity"] for r in rows if r["resin"] == "tough")
    vf = sum(r["volume_cm3"] * r["quantity"] for r in rows if r["resin"] != "tough")
    d = os.path.join(ROOT, "print_kit", kit)
    json.dump({"project": f"Project Clamp {VER} - {title}", "units": "mm", "printer": "MSLA resin",
               "resins": {"tough": "Phrozen TR300 (rigid)", "flex": "Siraya Tech Tenacious Flex Black 70A"}, "parts": rows,
               "resin_needed_ml_estimate": {"tough": round(vt * 1.25), "tenacious_flex": round(vf * 1.25)}},
              open(os.path.join(d, "manifest.json"), "w"), indent=1)
    hw = ["- " + ("3 × DSServo RDS3225 (270° version recommended for the swivel)" if servos == 3 else "2 × DSServo RDS3225"),
          "- From the servo box only: each servo's centre screw (holds the printed spline hub) and its 4 ear screws (self-tap into the 2.6 mm pilot holes). The metal horns are not used.",
          "- No bolts, nuts, rods, bearings or metal pins. Pivots are printed twist-lock pins, the gripper slides on printed dovetail rails"
          + (", the swivel is held by the printed silicone clip." if servos == 3 else "."),
          "- To fix the base to the car: 4 screws or zip ties through the base holes.",
          "- Optional: a little PTFE dry lube or silicone grease on the rails and pins.",
          f"- 6.0–6.8 V BEC rated at least {8 if servos == 3 else 6} A; Arduino/ESP32 with `firmware/clamp_arm_v10/clamp_arm_v10.ino` (unchanged in v11) "
          f"(set `HAS_SWIVEL = {'true' if servos == 3 else 'false'}`)"]
    L = [f"# Project Clamp {VER} - {title}", "", f"All {len(rows)} STL files are checked watertight"
         f"{'' if not bad else ' (except: ' + ', '.join(bad) + ')'}. Units: mm.",
         "Rigid parts: **Phrozen TR300**. Silicone parts: **Siraya Tech Tenacious Flex Black 70A**.",
         "Slice them in your resin printer's slicer (Chitubox, Lychee or the printer's own) with your printer and resin profile. Do not hollow anything.", "",
         "| # | File | Resin | Size (mm) | What it is | Orientation |", "|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        L.append(f"| {i} | `{r['file']}` | {'TR300' if r['resin'] == 'tough' else 'Tenacious Flex'} | {' × '.join(str(x) for x in r['size_mm'])} | {r['purpose']} | {r['orientation']} |")
    L += ["", f"One of each. Total: about {round(vt*1.25)} ml of TR300 and {round(vf*1.25)} ml of Tenacious Flex, including supports.", "",
          "## 1. Fit test first (one small plate, about 20 min)", "",
          "Print `fit_test_A_holes`, `fit_test_B_pins` and `spline_test` together, wash, and cure them **the same way you will cure the real parts** (TR300: 15 min, dry, no heat). Then:",
          "",
          "| Test | v10 is drawn for | If it is too tight | If it is loose |", "|---|---|---|---|",
          "| 6 mm pin in holes 1-4 notches (0.20/0.25/0.30/0.40) | **3 notches** (0.30) turns freely (a little play is normal) | if only 4 notches turns: set `CLR_ROT = 0.40` | if 2 notches already turns freely: set `CLR_ROT = 0.25` |",
          "| twist-lock pin in the keyed hole | drops in, turns 90°, can't pull out | clean the keyways, then raise `CLR_ROT` | it's fine: the lugs carry the load, not the fit |",
          "| tongue in rail groove 1 notch (0.25) / 2 notches (0.35) | slides in **both**; snug in 1, free in 2 (v10 uses 0.30) | set `CLR_SLIDE = 0.35` | set `CLR_SLIDE = 0.25` |",
          "| spline sockets 1-4 notches (0.10/0.15/0.20/0.25) | **2 notches** pushes on firmly | set `SPLINE_CLR` to the snug one | set `SPLINE_CLR` to the snug one |",
          "", "If you change a value, edit it near the top of `cad/clamp_arm_v10.py` (v11 uses the same fits), run `python cad/clamp_arm_v11.py`, and use the new kit. Your printer and exposure set the real numbers.", "",
          "## 2. Print", "", "The TR300 parts, then the `FLEX_*` pieces in Tenacious Flex on their own plate (upright, no supports).", "",
          "## 3. Assembly (no tools except a screwdriver for the servo screws)", "",
          "1. **Servos:** screw the ears into the pilot holes with the servo's own screws. Centre all servos (1500 µs) before you put anything on a shaft.",
          "2. **Gripper:** slide the right rack's tongue into the front rail and the left rack's tongue into the rear rail, from either end. Line each rack up flush with the end of its rail (that is the centre position, fingertips 39.5 mm apart). "
          "Then push `grip_pinion` UP between the two racks onto the grip servo shaft (the straight teeth slide in axially) and fit the servo's centre screw from below.",
          "3. **Silicone:** slide each `FLEX` piece onto its jaw blade **from the front**. The bead runs in the groove and stops at the closed end.",
          "4. **Arm:** push the main link's spline hub onto the lift servo with the arm level, and fit the centre screw. "
          "Twist-locks: hold the **link pointing straight up (90° from level)**, push its keyed hole over the head's pin so the two lugs pass the keyways, then lower the arm. "
          "In use the arm only moves ±45°, so the lugs never line up with the keyways again. Do G1 (main link), G2 (follower), then the follower's own pin into the shoulder the same way.",
          ("5. **Swivel:** put the yaw pinion on the swivel servo. Lower the turntable straight down, post into the pedestal bore, with the ring gear meshed on the pinion. "
           "From underneath, stretch the silicone clip over the end of the post until it drops into the groove (lugs facing you). Pull the lugs to remove it." if servos == 3 else
           "5. **Base:** screw or zip-tie `base_fixed` to the car."),
          "6. Slip the cowl into the deck groove.", "",
          "To take a twist-lock apart: raise the link to vertical and pull.", "",
          "## Post-processing", "",
          "- **TR300:** wash, dry completely, then cure **15 min, dry (not under water), no heat**. Phrozen's data: 59.9 MPa tensile but only 3.9 % elongation, so it is strong and stiff but brittle. That is why v10 has no snap barbs. Heat post-curing makes it more brittle (2.6 %), so skip it.",
          "- Remove supports after washing and before curing, while the resin is a little softer. Clean every hole, groove and spline with a pick before you cure.",
          "- **Tenacious Flex:** 2–3 min wash (ethanol preferred), then cure 10–15 min under water. Don't over-cure.", "",
          "## Hardware (not printed)", "", *hw, "",
          "## Prompt for the session that runs the printer", "", "```",
          f"I have a resin (MSLA) 3D printer. Attached is print_kit_{VER}_{kit}.zip with STL files and manifest.json.",
          "1. Unzip it and read manifest.json (resin and orientation for each part; one of each).",
          "2. Ask me for my printer, slicer and resin profiles (TR300 for tough_resin/, Tenacious Flex 70A for flex_resin/), and confirm the build-plate size.",
          "3. First job: fit_test_A_holes, fit_test_B_pins and spline_test only, flat on 3-5 mm supports. Wait for my fit results before the rest.",
          "4. Then put tough_resin parts and flex_resin parts on SEPARATE plates, as few plates as fit. Do not hollow anything.",
          "5. Tough parts: tilt as manifest.json says and auto-support, with supports off gear teeth, rail grooves, rack tongues, twist-lock pins, spline sockets and the jaw grooves. FLEX parts: upright on the flat bottom, no supports, rafts off.",
          "6. Slice, show me each plate and its print time, and only send to the printer after I confirm.", "```", ""]
    open(os.path.join(d, "PRINT_LIST.md"), "w").write("\n".join(L))
    print(kit, len(rows), "files, non-watertight:", bad, "| tough ml", round(vt * 1.25), "| flex ml", round(vf * 1.25))
