"""Kelvin: write README.md from docs/src/README.md, with the numbers from out/kit.json and docs/checks.json.

    python cad/docs.py        refuses to write if a check failed
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import params as P  # noqa: E402
import common as C  # noqa: E402
import dial as Dl  # noqa: E402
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
    if not all(c["locks"] and c["body_free"] and c["captive_up_0_1mm"] for c in r["one_way"]["cases"]):
        bad.append("one-way")
    b = r["bayonet"]
    if not (b["held_over_range"] and b["both_free_at_insert"] and b["insert_angle_outside_range"]):
        bad.append("bayonet")
    bad += [f"assembly: {s['part']}" for s in r["assembly_from_above"] if not s["free"]]
    if any(v > 0.001 for v in r["kelvin"]["nudged_touches_elsewhere_mm3"].values()):
        bad.append("kelvin")
    if not (r["battery"]["slides_in_free_but_catch"] and r["battery"]["held_by_catch"]):
        bad.append("battery")
    if not (r["dock"]["female_pulls_out_backward_free"] and r["dock"]["male_free"]):
        bad.append("dock")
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
    o, k, n = r["one_way"], r["kelvin"], r["numbers"]
    steps = r["assembly_from_above"]
    isl = {name: d["islands"] for name, d in r["print_files"].items() if d["islands"]}
    lines = [
        f"- **One solid each**: all {len(r['print_files'])} print files are single closed solids and fit the plate. "
        f"Regions that start in mid-air in the printing pose ({', '.join(f'{v} on the {k}' for k, v in isl.items())}) "
        "can all be reached by a support from the plate.",
        "- **Nothing overlaps** in the assembly except the intended fits: the driver's lands on the pot's knurl, each "
        f"pawl's tip pressed into its tooth (its {P.PAWL_PRELOAD} mm spring preload; the stops are drawn 0.15 mm low so "
        "their jaws show clear of the rail), the OUT pins in the servo plugs, the wires at their solder joints.",
        "- **The dials turn** from 1000 to 2000 µs, with the stops at both ends, touching nothing. **The coupling** "
        f"stays free with the pot's axis {P.FLOAT} mm off the knob's in 8 directions.",
        f"- **Every tick is exact**: at all {r['stop']['ticks']} ticks, for both stops, the arm's flat side lies on the "
        f"stop's face (gap {r['stop']['arm_to_face_gap_max_mm']} mm). In 3D the knob is free half a µs inside each "
        "limit and blocked 3 µs past it (limits 1150/1850, 1000/2000, 1475/1525).",
        f"- **One way only**: pushed {0.3}° away from the arm, every stop's pawl runs into the steep face of its tooth "
        f"at once; pushed toward the arm it meets only the {o['ramp_deg']}° ramp. The saddle never touches the rail, "
        "and the dovetail stops it lifting off.",
        f"- **The pawl**: {o['pawl_len_mm']} mm long, {P.PAWL_T} x {P.PAWL_W} mm, at {o['strut_angle_deg']}°. A click "
        f"bends it {o['click_strain_pct']} %. As a strut it would buckle at about {o['strut_buckles_at_N']:.0f} N; a "
        f"hard twist of the knob (0.3 N m, assumed) puts {o['strut_force_N']} N on it: a factor of "
        f"{o['safety_factor']}.",
        f"- **It goes together from above**: {len(steps)} steps (testers, male plug, deck, knobs, discs, drivers, "
        "stops lowered in the window and slid out), each checked against everything already in.",
        "- **The Kelvin clamp**: the deck touches the hull only at its three balls; moved 0.25 mm down or 0.3 mm in "
        "any direction it still touches nothing else.",
        f"- **Battery**: it slides in from the left touching nothing but the catch's bump ({r['battery']['catch_interference_mm']} "
        f"mm, the catch flexes {r['battery']['catch_strain_pct']} %); home, the catch holds it. **Dock**: the female "
        "plug pulls straight out backward; the male plug sits clear.",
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
    n, o = r["numbers"], r["one_way"]
    ml = sum(v["count"] * v["volume_ml"] for v in kit.values())
    values = {
        "VERSION": P.VERSION, "VIEWER": VIEWER, "N_FILES": str(len(kit)), "ML": f"{ml:.0f}",
        "SIZE": f"{n['size_mm'][0]:.0f} x {n['size_mm'][1]:.0f} mm", "H_FRONT": f"{n['height_front_back_mm'][0]}",
        "H_BACK": f"{n['height_front_back_mm'][1]}", "TILT": f"{P.TILT:.0f}", "STEP_US": str(P.STEP_US),
        "PRELOAD": str(P.PAWL_PRELOAD), "CLICK_STRAIN": str(o["click_strain_pct"]), "SF": str(o["safety_factor"]),
        "RAMP": str(o["ramp_deg"]), "FLOAT": str(P.FLOAT), "BOLT_L": str(P.BOLT_L), "KNOB_H": f"{P.KNOB_H:.0f}",
        "WINDOW": f"{P.WINDOW[1] - P.WINDOW[0]:.1f}", "KIT_TABLE": kit_table(kit), "CHECKS": checks_text(r),
    }
    text = SRC.read_text()
    for k, v in values.items():
        text = text.replace("{{" + k + "}}", v)
    assert "{{" not in text, text[text.index("{{"):text.index("{{") + 40]
    (C.ROOT / "README.md").write_text(text)
    print("wrote README.md")


if __name__ == "__main__":
    main()
