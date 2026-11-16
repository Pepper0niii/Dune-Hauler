"""Fill the hand-written docs with the current numbers: docs/src/*.md -> README.md, docs/BUILD.md, docs/DESIGN.md.

    python cad/docs.py        (after servo_tester.py and checks.py: it reads docs/checks.json and out/kit.json)

Edit the templates in docs/src/, never the three outputs. Every {{NAME}} in a template is replaced from the table built
below; a {{...}} left over is an error. It stops if any check failed, so the docs never describe a failing build.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
import params as P  # noqa: E402

VIEWER = ""
BODY = ("lid", "tray", "door")


def failed(c):
    """Names of the checks that did not pass (empty when all pass)."""
    bad = []
    if any(not v["watertight"] or v["islands_not_reachable_from_plate"] for v in c["print_files"].values()):
        bad.append("print files")
    if c["static_overlaps"]:
        bad.append("static overlaps")
    if c["sweep"]["collisions"]:
        bad.append("sweep")
    if not all(c["stop"][k] for k in ("at_min_free", "past_min_blocked", "at_max_free", "past_max_blocked")):
        bad.append("stop")
    if not all(all(v for k, v in r.items() if k not in ("slider", "us")) for r in c["slider_lock"]):
        bad.append("slider lock")
    d, b = c["door"], c["battery"]
    if not (d["slides_out_free"] and d["closed_with_hook_free"]):
        bad.append("door")
    if not (b["two_mm_smaller_free"] and b["bigger_touches_only_springs"]):
        bad.append("battery")
    if any(v != 0 for v in c["plugs"].values()):
        bad.append("servo plugs")
    if any(v != 0 for k, v in c["pot_bearing"].items() if k.endswith("worst overlap")):
        bad.append("pot gear")
    if not c["plunger"]["lifted_1mm_free"]:
        bad.append("plunger")
    sk, cn = c["skin"], c["connector"]
    if sk["n_unexpected"] or not (sk["battery_within_wall"] and sk["trx_within_wall"]):
        bad.append("skin")
    if not (cn["plugs_free"] and cn["full_depth_free"]):
        bad.append("connector")
    return bad


def kit_table(kit):
    rows = ["| File | Print | Plate | Resin | Size as printed (mm) | Resin each | What it is |", "|---|---|---|---|---|---|---|"]
    for name, v in kit.items():
        sx, sy, sz = v["size_mm"]
        rows.append(f"| [`{name}.stl`](../print_kit/{name}.stl) | {v['count']} | {1 if name in BODY else 2} | "
                    f"{v['material']} | {sx} x {sy} x {sz} | {v['volume_ml']} ml | {v['what']} |")
    return "\n".join(rows)


def checks_text(c):
    n, st, d, b, pb, pl, sk, cn = (c[k] for k in ("numbers", "stop", "door", "battery", "pot_bearing", "plunger", "skin",
                                                   "connector"))
    isl = ", ".join(f"{v['islands']} on the {k}" for k, v in c["print_files"].items() if v["islands"]) or "none"
    return f"""- **One solid each**: all {len(c['print_files'])} print files are single closed solids. Regions that start in mid-air in
  the printing pose: {isl} (letter centres and edges on the faces that point at the plate). A support from the plate
  reaches every one of them.
- **Nothing overlaps** in the assembled slab except the intended fits: the pot gear's six lands on the knurl (0.08 mm a
  side), the slider springs' {P.SPRING_PRE} mm preload on the lane floor, the battery against the strip's three leaf springs
  (1 mm preload), the OUT pins inside the servo plugs and the IN pins inside the jumper housings.
- **Dial sweep**: {c['sweep']['steps_per_module']} positions per tester from 1000 to 2000 µs, with the sliders at the ends of
  their lanes. No moving part (dial, knob, cap, idler, pot gear, rack) touches anything.
- **The stop**: with the sliders at {st['limits_us'][0]} and {st['limits_us'][1]} µs the fin just touches each slider at its
  limit and is blocked 10 µs past it (the dial turns {abs(st['dial_deg'][0])}° each way from the centre).
- **Slider lock**: a locked slider sits free and is blocked if pushed half a click either way; pressed down it slides
  (tested at 1000, 1500, 1550 and 2000 µs).
- **Door**: slides all the way out without touching ({d['positions']} positions); closed, the hook sits behind the end
  wall and the door is flush with the body; the latch tab bends {d['tab_strain_pct']} % when it clicks.
- **Battery**: a pack 2 mm smaller than listed lies loose; a pack 1.5 mm bigger touches only the leaf springs. Strip
  height {b['bay_height_mm']} mm for the 17 mm pack.
- **Servo plugs**: three plugs on each OUT header clear the slab (0 mm³).
- **TRX plugs**: the joined plugs ({cn['plugs_mm'][0]:.0f} x {cn['plugs_mm'][1]:.0f} x {cn['plugs_mm'][2]} mm, assumed) touch
  nothing; free room around them {cn['length_mm']} x {cn['depth_mm']} x {cn['height_under_stop_mm']} mm ({cn['room_left_mm']} mm
  left of them, {cn['room_right_mm']} mm right); the opening into the testers' corner is {cn['opening_mm'][0]} x
  {cn['opening_mm'][1]} mm.
- **Closed skin**: {sk['samples']} points just inside the outline, all round and up the sides, are all in the lid, the tray or
  the door except in the two servo windows and the door's fingernail slot. The battery and the TRX plugs stay at least
  {sk['wall_min_mm']} mm inside the outline (corner radius {sk['corner_radius_mm']:.0f} mm).
- **Pot gear**: with the shaft 0.6 mm lower or 0.4 mm higher than measured, the gear clears everything over the whole
  sweep and its hub is still {pb['hub_engagement_mm_at_minus_0_6']} mm into the bearing ({pb['bearing_clearance_mm']} mm a side).
- **Select plunger**: its head stands {pl['head_gap_mm']} mm over the top, so it still reaches a switch
  {pl['reaches_lower_switch_mm']} mm lower than measured; it can rise {pl['can_rise_mm']} mm.
- **Numbers**: body bolts {n['screw_tip_above_nut_top']} mm through their nuts, dial bolts all the way through theirs, slider
  springs at {n['slider_spring_strain_pct']} % strain when fully pressed."""


def values():
    c = json.loads((ROOT / "docs" / "checks.json").read_text())
    kit = json.loads((ROOT / "out" / "kit.json").read_text())
    bad = failed(c)
    if bad:
        raise SystemExit(f"checks failed ({', '.join(bad)}): fix the design before writing the docs")
    n, cn = c["numbers"], c["connector"]
    ml = {k: sum(v["count"] * v["volume_ml"] for name, v in kit.items() if (name in BODY) == (k == 1)) for k in (1, 2)}
    sx, sy, sz = n["size_mm"]
    return {
        "VERSION": P.VERSION, "VIEWER": VIEWER,
        "SIZE": f"{sx} x {sy} mm", "THICK": f"{sz}", "THICK_K": f"{n['height_with_knobs']}",
        "N_FILES": str(len(kit)), "N_SMALL": str(sum(v["count"] for k, v in kit.items() if k not in BODY)),
        "ML": f"{ml[1] + ml[2]:.0f}", "ML_P1": f"{ml[1]:.0f}", "ML_P2": f"{ml[2]:.0f}",
        "DIAL_DEG": f"{n['dial_turn_deg_1000_2000']:.0f}", "TRAVEL": f"{n['rack_travel_mm']}", "USMM": f"{n['us_per_mm']}",
        "CLICK": f"{n['click_mm']}", "STEP_US": str(P.STEP_US), "POTDEG": f"{P.POT_DEG:.0f}",
        "LED_DEPTH": f"{P.Z_TOP - P.LED_TOP:.0f}", "LIMITS": f"{c['stop']['limits_us'][0]} and {c['stop']['limits_us'][1]}",
        "M": str(P.M), "Z_K": str(P.Z_K), "Z_KR": str(P.Z_KR), "Z_I": str(P.Z_I), "Z_P": str(P.Z_P),
        "FIT": str(P.FIT), "POCKET": str(P.POCKET), "BACKLASH": str(P.BACKLASH_CD),
        "NUT_AF": str(P.NUT_AF), "NUT_T": str(P.NUT_T), "M3_HOLE": str(P.M3_HOLE),
        "BATT": f"{P.BATT_L:.0f} x {P.BATT_W:.0f} x {P.BATT_H:.0f}", "BAY_H": f"{c['battery']['bay_height_mm']}",
        "TRX_L": f"{P.TRX_POCKET[0]:.0f}", "TRX_W": f"{P.TRX_POCKET[1]:.0f}", "TRX_H": f"{P.TRX_POCKET[2]}",
        "CONN_L": f"{cn['length_mm']}", "CONN_W": f"{cn['depth_mm']}", "CONN_H": f"{cn['height_under_stop_mm']}",
        "TRX_ROOM": f"{cn['room_left_mm']}", "OPENING": f"{cn['opening_mm'][0]} x {cn['opening_mm'][1]}",
        "CORNER": f"{P.CORNER:.0f}", "SKIN_MIN": str(P.SKIN_MIN),
        **{k: f"{getattr(P, k):.1f}" for k in ("Z_BOT", "Z_FLOOR_TOP", "Z_SPLIT", "Z_CEIL", "Z_TOP")},
        "CHECKS": checks_text(c), "KIT_TABLE": kit_table(kit),
    }


def main():
    vals = values()
    for src, dst in (("README.md", ROOT / "README.md"), ("BUILD.md", ROOT / "docs" / "BUILD.md"),
                     ("DESIGN.md", ROOT / "docs" / "DESIGN.md")):
        s = (ROOT / "docs" / "src" / src).read_text()
        for k, v in vals.items():
            s = s.replace("{{" + k + "}}", v)
        if "{{" in s:
            i = s.index("{{")
            raise SystemExit(f"{src}: unknown placeholder {s[i:i + 30]!r}")
        dst.write_text(s)
        print("wrote", dst.relative_to(ROOT))


if __name__ == "__main__":
    main()
