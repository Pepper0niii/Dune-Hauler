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
TRACK_VIEWER = ""  # the Track design's viewer (set once it is published)
KELVIN_VIEWER = ""  # the Kelvin design's viewer
CHRONO_VIEWER = ""  # the Chrono design's viewer
BODY = ("lid", "base", "door")


def failed(c):
    """Names of the checks that did not pass (empty when all pass)."""
    bad = []
    if any(not v["watertight"] or v["islands_not_reachable_from_plate"] or not v["fits_plate"]
           for v in c["print_files"].values()):
        bad.append("print files")
    if c["static_overlaps"]:
        bad.append("static overlaps")
    if c["sweep"]["collisions"]:
        bad.append("sweep")
    if c["coupling_float"]["collisions"]:
        bad.append("coupling float")
    st = c["stop"]
    if st["every_hole_exact_mm"] > 0.01 or not all(all(v for k, v in r.items() if isinstance(v, bool))
                                                   for r in st["three_d"]):
        bad.append("stop")
    if not (c["bayonet"]["held_over_range"] and c["bayonet"]["both_free_at_insert"]):
        bad.append("bayonet")
    if not all(s["free"] for s in c["assembly_from_above"]):
        bad.append("assembly from above")
    d, b = c["door"], c["battery"]
    if not (d["slides_out_free"] and d["closed_free"] and d["latched"]):
        bad.append("door")
    if not (b["two_mm_smaller_free"] and b["bigger_touches_only_springs"]):
        bad.append("battery")
    if any(v != 0 for v in c["plugs"].values()):
        bad.append("servo plugs")
    sk = c["skin"]
    if sk["n_unexpected"] or not (sk["battery_within_wall"] and sk["trx_within_wall"]):
        bad.append("skin")
    if not c["connector"]["plugs_free"]:
        bad.append("connector")
    return bad


def kit_table(kit):
    rows = ["| File | Print | Plate | Resin | Size as printed (mm) | Resin each | What it is |", "|---|---|---|---|---|---|---|"]
    for name, v in kit.items():
        sx, sy, sz = v["size_mm"]
        rows.append(f"| [`{name}.stl`](../print_kit/{name}.stl) | {v['count']} | {2 if name in ('base', 'door') else 1} | "
                    f"{v['material']} | {sx} x {sy} x {sz} | {v['volume_ml']} ml | {v['what']} |")
    return "\n".join(rows)


def checks_text(c):
    n, st, d, b, sk, cn, cf, bn = (c[k] for k in ("numbers", "stop", "door", "battery", "skin", "connector",
                                                   "coupling_float", "bayonet"))
    isl = ", ".join(f"{v['islands']} on the {k}" for k, v in c["print_files"].items() if v["islands"]) or "none"
    steps = c["assembly_from_above"]
    lim = "; ".join(f"{r['limits_us'][0]} / {r['limits_us'][1]} µs (rows {r['rows_mm'][0]:g} / {r['rows_mm'][1]:g} mm)"
                    for r in st["three_d"])
    return f"""- **One solid each**: all {len(c['print_files'])} print files are single closed solids and fit the plate. Regions
  that start in mid-air in the printing pose: {isl}. A support from the plate reaches every one of them.
- **Nothing overlaps** in the assembled slab except the intended fits: the driver's {P.LANDS} lands on the pot's knurl
  ({P.LAND_INT} mm a side), the pins' split shanks in their holes, the pack's springs (1 mm and 0.4 mm preload), the OUT
  pins in the servo plugs, the wires at their solder joints.
- **It goes together from above, the right way up**: {len(steps)} steps, each part lowered straight down into its place
  in the build guide's order (the lid {P.LID_SLIDE} mm back, then slid forward under the back wall; each knob with its arm
  at the front, then turned to 1500 µs), and none touches what is already in.
- **The pot is never forced**: with the pot's axis {cf['float_mm']} mm off the knob's in any of {cf['offsets']} directions,
  the knob, the disc, the driver and the pot turn through 1000-2000 µs without touching each other or the lid. The
  driver has {cf['driver_in_knob_bore_mm']} mm of room in the knob's bore, its flange {cf['flange_in_recess_mm']} mm in the
  recess.
- **Dial sweep**: {c['sweep']['steps_per_module']} positions per tester from 1000 to 2000 µs, pins at both ends. Nothing
  turning (knob, disc, driver) touches anything.
- **The stop**: for every one of the {st['holes']} holes, from either side, the arm's side is exactly the pin's radius from the
  pin's centre when the pointer is on that hole's tick (worst error {st['every_hole_exact_mm']} mm). In 3D, for {lim}: the
  knob turns freely to 1 µs short of each limit and is blocked 4 µs past it.
- **Bayonet**: over the whole range at least one lug stays under the bearing ({bn['lug_under_bearing_mm']} mm), so the knob
  cannot come out; with its arm at the front both lugs pass their notches.
- **Door**: slides all the way out to the left without touching ({d['positions']} positions); closed, the hook sits behind
  the left wall and the door is flush; the latch tab bends {d['tab_strain_pct']} % when it clicks.
- **Battery**: a pack 2 mm smaller than listed lies loose; a pack 1.5 mm bigger touches only the springs. The bay is
  {b['bay_inside_mm'][0]} x {b['bay_inside_mm'][1]} x {b['bay_inside_mm'][2]} mm inside for the {P.BATT_L:.0f} x {P.BATT_W:.0f} x {P.BATT_H:.0f} mm pack.
- **Servo plugs**: three plugs on each OUT header clear the slab (0 mm³).
- **TRX plugs**: the joined plugs ({cn['plugs_mm'][0]:.0f} x {cn['plugs_mm'][1]:.0f} x {cn['plugs_mm'][2]} mm, width and height
  assumed) touch nothing; {cn['room_behind_female_mm']} mm behind the female plug for the pack's lead to turn into it; the
  opening in the bay's front wall is {cn['opening_mm'][0]} x {cn['opening_mm'][1]} mm.
- **Closed skin**: {sk['samples']} points just inside the outline, all round and up the sides, are all in the lid, the base or
  the door except in the two servo windows and the door's fingernail slot. The battery and the TRX plugs stay at least
  {sk['wall_min_mm']} mm inside the outline.
- **Numbers**: the pot's shaft may be {n['shaft_room_above_mm']} mm higher than drawn before it touches the top of the
  driver's bore; {n['knurl_grip_mm_shaft_0_6_low']} mm of knurl is gripped with the shaft 0.6 mm lower. The Select tongue bends
  {n['select_tongue_strain_pct']} % (gap, the switch's travel and a board 0.3 mm low), the pins' shank halves
  {n['pin_shank_strain_pct']} % going in. The bolts' tips end {n['bolt_tip_below_nut_mm']} mm below their nuts."""


def values():
    c = json.loads((ROOT / "docs" / "checks.json").read_text())
    kit = json.loads((ROOT / "out" / "kit.json").read_text())
    bad = failed(c)
    if bad:
        raise SystemExit(f"checks failed ({', '.join(bad)}): fix the design before writing the docs")
    n, cn = c["numbers"], c["connector"]
    ml = {k: sum(v["count"] * v["volume_ml"] for name, v in kit.items() if (name in ("base", "door")) == (k == 2))
          for k in (1, 2)}
    sx, sy, sz = n["size_mm"]
    return {
        "VERSION": P.VERSION, "VIEWER": VIEWER, "TRACK_VIEWER": TRACK_VIEWER, "KELVIN_VIEWER": KELVIN_VIEWER, "CHRONO_VIEWER": CHRONO_VIEWER,
        "SIZE": f"{sx:.0f} x {sy:.0f} mm", "THICK": f"{sz}", "THICK_K": f"{n['height_with_knobs']}",
        "N_FILES": str(len(kit)), "N_SMALL": str(sum(v["count"] for k, v in kit.items() if k not in BODY)),
        "ML": f"{ml[1] + ml[2]:.0f}", "ML_P1": f"{ml[1]:.0f}", "ML_P2": f"{ml[2]:.0f}",
        "STEP_US": str(P.STEP_US), "POTDEG": f"{P.POT_DEG:.0f}", "DELTA_US": f"{P.DELTA_US}",
        "N_HOLES": str(len(P.HOLE_US)), "ROW1": f"{P.ROWS[0]:g}", "ROW2": f"{P.ROWS[1]:g}",
        "FLOAT": f"{P.FLOAT}", "PIN_R": f"{P.PIN_R}", "APEX": f"{P.APEX:.2f}", "DELTA_DEG": f"{P.DELTA:.3f}",
        "LED_DEPTH": f"{P.Z_TOP - P.LED_TOP:.0f}", "FIT": str(P.FIT), "POCKET": str(P.POCKET),
        "NUT_AF": str(P.NUT_AF), "NUT_T": str(P.NUT_T), "M3_HOLE": str(P.M3_HOLE), "N_BOLTS": str(len(P.BOLTS)),
        "BOLT_L": str(P.BOLT_L), "LID_SLIDE": str(P.LID_SLIDE), "SEL_GAP": str(P.SEL_GAP),
        "BATT": f"{P.BATT_L:.0f} x {P.BATT_W:.0f} x {P.BATT_H:.0f}",
        "TRX_L": f"{P.TRX_POCKET[0]:.0f}", "TRX_W": f"{P.TRX_POCKET[1]:.0f}", "TRX_H": f"{P.TRX_POCKET[2]}",
        "OPENING": f"{cn['opening_mm'][0]} x {cn['opening_mm'][1]}", "TRX_ROOM": f"{P.TRX_ROOM_BACK}",
        "CORNER": f"{P.CORNER:.0f}", "SKIN_MIN": str(P.SKIN_MIN), "PITCH": f"{P.PITCH:.0f}",
        "BORE_D": f"{P.BORE_D:.2f}", "SPIGOT_D": f"{P.SPIGOT_D:.2f}", "BEARING_D": f"{P.BEARING_D:.2f}",
        "RECESS_D": f"{P.RECESS_D:.2f}", "DRV_D": f"{P.DRV_D}", "LANDS": str(P.LANDS), "LAND_INT": str(P.LAND_INT),
        **{k: f"{getattr(P, k):.1f}" for k in ("Z_BOT", "Z_FLOOR", "Z_SPLIT", "Z_CEIL", "Z_TOP", "Z_ANN")},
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
