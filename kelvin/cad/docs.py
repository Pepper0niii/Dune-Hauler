"""Kelvin: write README.md from docs/src/README.md, with the numbers from out/kit.json and docs/checks.json.

    python cad/docs.py        refuses to write if a check failed
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import params as P  # noqa: E402
import common as C  # noqa: E402
import build as Bd  # noqa: E402

VIEWER = ""
SRC = C.ROOT / "docs" / "src" / "README.md"


def failed(r):
    bad = []
    for n, d in r["print_files"].items():
        if not (d["watertight"] and d["fits_plate"] and not d["islands_not_reachable_from_plate"]):
            bad.append(f"print file {n}")
    if r["static_overlaps"]:
        bad.append("static overlaps")
    if r["sweep"]["collisions"] or r["coupling_float"]["collisions"]:
        bad.append("sweep or coupling")
    s = r["stop"]
    if s["arm_to_face_gap_max_mm"] > 0.01 or s["arm_into_face_max_mm2"] > 0.001 or \
            not all(all(v for k, v in c.items() if k != "limits_us") for c in s["three_d"]):
        bad.append("stop")
    la = r["latch"]
    if not (all(c["locks"] for c in la["cases"]) and la["pressed_slides_free"]):
        bad.append("latch")
    b = r["bayonet"]
    if not (b["held_over_range"] and b["both_free_at_insert"] and b["insert_angle_outside_range"]):
        bad.append("bayonet")
    bad += [f"assembly: {s['part']}" for s in r["assembly_from_above"] if not s["free"]]
    k = r["kelvin"]
    if any(v > 0.001 for v in k["nudged_touches_elsewhere_mm3"].values()) or not k["lifted_caught_by_roof"] or \
            k["deck_hull_overlap_mm3"] > 0.001:
        bad.append("kelvin")
    c = r["cover"]
    if c["cover_hull_mm3"] > 0.001 or c["cover_deck_mm3"] > 0.001 or not (c["lifted_free"] and c["lifted_caught_by_deck"]
                                                                          and c["bumps_clear_in_grooves"]):
        bad.append("cover")
    bt = r["battery"]
    if not (bt["pack_free"] and bt["plug_pulls_back_free"] and bt["male_free"]):
        bad.append("battery")
    if any(v > 0.001 for v in r["servo_plugs"].values()):
        bad.append("servo plugs")
    return bad


def kit_table(kit):
    rows = ["| File | Print | Plate | Resin | Size as printed (mm) | Resin each | What it is |", "|---|---|---|---|---|---|---|"]
    for name, v in kit.items():
        sx, sy, sz = v["size_mm"]
        rows.append(f"| [`{name}.stl`](print_kit/{name}.stl) | {v['count']} | {Bd.PLATES[name]} | {v['material']} | "
                    f"{sx} x {sy} x {sz} | {v['volume_ml']} ml | {v['what']} |")
    return "\n".join(rows)


def checks_text(r):
    la, k, cv, bt = r["latch"], r["kelvin"], r["cover"], r["battery"]
    steps = r["assembly_from_above"]
    isl = {name: d["islands"] for name, d in r["print_files"].items() if d["islands"]}
    lv = la["leaves"]
    lines = [
        f"- **One solid each**: all {len(r['print_files'])} print files are single closed solids and fit the plate. "
        f"Regions that start in mid-air in the printing pose ({', '.join(f'{v} on the {k_}' for k_, v in isl.items())}) "
        "can all be reached by a support from the plate.",
        "- **Nothing overlaps** in the assembly except the intended fits: the driver's lands on the pot's knurl, the "
        f"stops' leaf springs pressed onto the band (their {P.LEAF['preload']} mm preload), the OUT pins in the servo "
        "plugs, the wires at their solder joints.",
        "- **The dials turn** from 1000 to 2000 µs, with the stops at both ends, touching nothing. **The coupling** "
        f"stays free with the pot's axis {P.FLOAT} mm off the knob's in 8 directions.",
        f"- **Every tick is exact**: at all {r['stop']['ticks']} ticks, for both stops, the arm's flat side lies on the "
        f"stop's end face (gap {r['stop']['arm_to_face_gap_max_mm']} mm). In 3D the knob is free half a µs inside each "
        "limit and blocked 3 µs past it (limits 1150/1850, 1000/2000, 1475/1525).",
        f"- **The latch holds both ways**: at six settings, a locked stop is blocked 0.1° the way the arm pushes it, "
        f"and can only move {la['play_deg']}° ({la['play_us']} µs) the other way before its teeth hit the notches' "
        f"walls; lifted 0.1 mm, its lips hit the band. Pressed {P.PRESS_D} mm, it slides over the whole band touching "
        "nothing.",
        f"- **The teeth**: a hard twist of the knob (0.3 N m, assumed) pushes a stop with {la['stop_force_at_twist_N']} "
        f"N, shared by its {la['teeth']} teeth: {la['tooth_bearing_MPa']} MPa on their faces, "
        f"{la['tooth_shear_MPa']} MPa across their roots. **The leaf springs** ({lv[0]['length_mm']} and "
        f"{lv[1]['length_mm']} mm long, {P.LEAF['t']} mm thick) bend {max(x['strain_pct_press'] for x in lv)} % when "
        f"a stop is pressed, {max(x['strain_pct_to_deck'] for x in lv)} % if it is pressed right down to the deck.",
        f"- **It goes together from above**: {len(steps)} steps (testers, male plug, the deck tongue first, knobs, "
        "discs, drivers, the stops lowered in the window, pressed and slid, the battery, its plug, the cover), each "
        "checked against everything already in.",
        "- **The Kelvin clamp**: the deck touches the hull only at its two balls and on the dome; moved 0.25 mm down, "
        f"0.3 mm any way across or 0.1 mm up, it touches nothing else; lifted {P.FRONT['roof_gap'] + 0.05:.1f} mm, the "
        "pocket's roof catches its tongue.",
        f"- **The cover** rests on the compartment's wall and the ledges, touching nothing else. Lifted "
        f"{cv['lifted_free_mm']} mm it is still free; a little more and the deck's back edge catches its lip. Each "
        f"snap's bump reaches {cv['bump_into_wall_mm']} mm into the back wall (its strip bends {cv['snap_strain_pct']} % "
        "as it passes) and sits clear in its groove.",
        f"- **Battery**: the pack sits free in its {bt['compartment_inside_mm'][0]:.0f} x "
        f"{bt['compartment_inside_mm'][1]:.0f} mm compartment; its plug pulls {bt['plug_pull_mm']} mm straight back off the male "
        "plug "
        "(power off) touching nothing.",
        "- **Bayonet**: the knob cannot come out anywhere from 990 to 2010 µs; it goes in with its arm at the front, "
        "and once the stops are on, the arm can never get back there.",
    ]
    return "\n".join(lines)


def main():
    r = json.loads((C.ROOT / "docs" / "checks.json").read_text())
    bad = failed(r)
    if bad:
        print("checks failed, not writing docs:", bad)
        sys.exit(1)
    kit = json.loads((C.OUT / "kit.json").read_text())
    n, la, cv = r["numbers"], r["latch"], r["cover"]
    ml = sum(v["count"] * v["volume_ml"] for v in kit.values())
    values = {
        "VERSION": P.VERSION, "VIEWER": VIEWER, "N_FILES": str(len(kit)), "ML": f"{ml:.0f}",
        "SIZE": f"{n['size_mm'][0]:.0f} x {n['size_mm'][1]:.0f} mm", "H_FRONT": f"{n['height_front_back_mm'][0]}",
        "H_BACK": f"{n['height_front_back_mm'][1]}", "TILT": f"{P.TILT:.0f}", "STEP_US": str(P.STEP_US),
        "PRESS": str(P.PRESS_D), "TEETH": str(la["teeth"]), "PLAY_US": str(la["play_us"]),
        "BEARING": str(la["tooth_bearing_MPa"]), "FORCE": str(la["stop_force_at_twist_N"]),
        "LEAF_STRAIN": str(max(x["strain_pct_press"] for x in la["leaves"])), "FLOAT": str(P.FLOAT),
        "BOLT_L": str(P.BOLT_L), "KNOB_H": f"{P.KNOB_H:.0f}", "STOP_H": f"{n['stop_top_over_deck_mm']:.1f}",
        "WINDOW": f"{P.WINDOW[1] - P.WINDOW[0]:.1f}", "BAY": f"{r['battery']['compartment_inside_mm'][0]:.0f} x "
        f"{r['battery']['compartment_inside_mm'][1]:.0f}", "KIT_TABLE": kit_table(kit), "CHECKS": checks_text(r),
    }
    text = SRC.read_text()
    for k, v in values.items():
        text = text.replace("{{" + k + "}}", v)
    assert "{{" not in text, text[text.index("{{"):text.index("{{") + 40]
    (C.ROOT / "README.md").write_text(text)
    print("wrote README.md")


if __name__ == "__main__":
    main()
