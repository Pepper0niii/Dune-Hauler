"""Chrono: write README.md from docs/src/README.md with the numbers from out/kit.json and docs/checks.json.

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
    bad = [f"print file {n}" for n, d in r["print_files"].items()
           if not (d["watertight"] and d["fits_plate"] and not d["islands_not_reachable_from_plate"])]
    if r["static_overlaps"]:
        bad.append("static overlaps")
    if r["sweep"]["collisions"] or r["coupling_float"]["collisions"]:
        bad.append("sweep or coupling")
    s = r["stop"]
    if s["arm_to_face_gap_max_mm"] > 0.01 or s["arm_into_face_max_mm2"] > 0.001 or \
            not all(all(v for k, v in c.items() if k != "limits_us") for c in s["three_d"]):
        bad.append("stop")
    for k, v in r["latches"].items():
        if not all(c["locks"] for c in v["locks"]) or v["pressed_clear_mm"] < 0.1:
            bad.append(f"latch {k}")
    if min(c["blade_gap_mm"] for c in r["hairspring"]["clearance"]) < 0.5:
        bad.append("hairspring")
    b = r["bayonet"]
    if not (b["held_over_range"] and b["both_free_at_insert"] and b["insert_angle_outside_range"]):
        bad.append("bayonet")
    bad += [f"assembly: {s['part']}" for s in r["assembly_from_above"] if not s["free"]]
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
    h, la = r["hairspring"], r["latches"]
    gaps = [c["blade_gap_mm"] for c in h["clearance"]]
    isl = {name: d["islands"] for name, d in r["print_files"].items() if d["islands"]}
    return "\n".join([
        f"- **One solid each**: all {len(r['print_files'])} print files are single closed solids and fit the plate; "
        f"the regions that start in mid-air ({', '.join(f'{v} on the {k}' for k, v in isl.items())}) can all be "
        "reached by a support from the plate.",
        "- **Nothing overlaps** in the assembly except the intended fits: the latches' teeth "
        f"{P.PRELOAD} mm into the rims' teeth (their leaf springs' preload), the driver's lands on the pot's knurl, the "
        "OUT pins in the servo plugs, the wires at their solder joints.",
        "- **The dials turn** from 1000 to 2000 µs with the stops at both ends, touching nothing; **the coupling** stays "
        f"free with the pot's axis {P.FLOAT} mm off the knob's in 8 directions.",
        f"- **Every tick is exact**: at all {r['stop']['ticks']} ticks ({P.STEP_US} µs apart), for both stops, the "
        "arm's flat side lies on the stop's face (gap 0.0 mm). In 3D the knob is free half a µs inside a limit and "
        "blocked 3 µs past it (limits 1150/1850, 1000/2000, 1490/1510).",
        "- **The latches lock both ways**: seated, a rim cannot turn 0.1° either way without running into the latch's "
        f"teeth, at five settings from 1000 to 2000. Pressed, a latch's head stays {la['min']['pressed_clear_mm']} mm "
        "clear of its rim over the whole range. Its leaf springs bend "
        f"{la['min']['blade_strain_pct_pressed']} % (MIN) and {la['max']['blade_strain_pct_pressed']} % (MAX) when "
        f"pressed; they press the teeth in with {la['min']['preload_N']} and {la['max']['preload_N']} N, more than "
        "twice what the hairspring's pull on the 45° flanks could lift.",
        f"- **The hairspring**: two blades {h['blade_mm'][0]} x {h['blade_mm'][1]} mm, {h['blade_mm'][2]} mm long, "
        f"wound {h['wind_deg'][0]:.0f}° to {h['wind_deg'][1]:.0f}° (stops together to fully apart): at most "
        f"{h['strain_max_pct']} % strain, {h['torque_Nmm'][0]} to {h['torque_Nmm'][1]} N mm (resin E = 2 GPa, "
        f"assumed). The blades never come closer than {min(gaps)} mm to each other.",
        f"- **It goes together from above**: {len(r['assembly_from_above'])} steps, each part lowered (or, for the "
        "hatch, slid) into place against everything already in.",
        "- **Bayonet**: a knob's body cannot come out anywhere from 990 to 2010 µs; it goes in with its key at the "
        "front, and once its crown is on, the arm can never get back there.",
    ])


def main():
    r = json.loads((C.ROOT / "docs" / "checks.json").read_text())
    bad = failed(r)
    if bad:
        print("checks failed, not writing docs:", bad)
        sys.exit(1)
    kit = json.loads((C.OUT / "kit.json").read_text())
    n, h, la = r["numbers"], r["hairspring"], r["latches"]
    values = {
        "VERSION": P.VERSION, "VIEWER": VIEWER, "N_FILES": str(len(kit)),
        "ML": f"{sum(v['count'] * v['volume_ml'] for v in kit.values()):.0f}",
        "SIZE": f"{n['size_mm'][0]:.0f} x {n['size_mm'][1]:.0f} x {n['size_mm'][2]:.0f} mm", "STEP_US": str(P.STEP_US),
        "TORQUE": f"{h['torque_Nmm'][0]} to {h['torque_Nmm'][1]}", "STRAIN": str(h["strain_max_pct"]),
        "PRESS": f"{max(la['min']['press_N'], la['max']['press_N']):.1f}", "FLOAT": str(P.FLOAT),
        "BOLT_L": str(P.BOLT_L), "KIT_TABLE": kit_table(kit), "CHECKS": checks_text(r),
    }
    text = SRC.read_text()
    for k, v in values.items():
        text = text.replace("{{" + k + "}}", v)
    assert "{{" not in text, text[text.index("{{"):text.index("{{") + 40]
    (C.ROOT / "README.md").write_text(text)
    print("wrote README.md")


if __name__ == "__main__":
    main()
