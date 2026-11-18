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
BODY = ("lid", "base", "door", "bezel")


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
    if st["every_click_exact_mm"] > 0.01 or not st["one_us_past_blocked"] or \
            not all(all(v for k, v in r.items() if isinstance(v, bool)) for r in st["three_d"]):
        bad.append("stop")
    sl = c["stop_lock"]
    if not sl["pressed_slides_free"] or not all(r["locked_free"] and r["half_click_blocked"] for r in sl["rows"]):
        bad.append("stop lock")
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
        rows.append(f"| [`{name}.stl`](print_kit/{name}.stl) | {v['count']} | {2 if name in ('base', 'door', 'knob', 'driver') else 1} | "
                    f"{v['material']} | {sx} x {sy} x {sz} | {v['volume_ml']} ml | {v['what']} |")
    return "\n".join(rows)


def checks_text(c):
    n, st, sl, d, b, sk, cn, cf, bn = (c[k] for k in ("numbers", "stop", "stop_lock", "door", "battery", "skin",
                                                       "connector", "coupling_float", "bayonet"))
    isl = ", ".join(f"{v['islands']} on the {k}" for k, v in c["print_files"].items() if v["islands"]) or "none"
    steps = c["assembly_from_above"]
    lim = "; ".join(f"{r['limits_us'][0]} / {r['limits_us'][1]} µs" for r in st["three_d"])
    return f"""- **One solid each**: all {len(c['print_files'])} print files are single closed solids and fit the plate. Regions
  that start in mid-air in the printing pose: {isl}. A support from the plate reaches every one of them.
- **Nothing overlaps** in the assembled slab except the intended fits: the driver's {P.LANDS} lands on the pot's knurl,
  the stops' springs on the channels' floors ({P.SPRING_PRE} mm preload), the pack's springs, the OUT pins in the servo
  plugs, the wires at their solder joints.
- **It goes together from above, the right way up**: {len(steps)} steps, each part lowered straight down in the build
  order (the lid {P.LID_SLIDE} mm back, then slid forward; the MIN stop parked one click past 1000; the bezel; the knob
  with its arm at the double tick just past 1000, then turned to 1500), and none touches what is already in.
- **The pot is never forced**: with the pot's axis {cf['float_mm']} mm off the knob's in any of {cf['offsets']} directions,
  the knob, the disc, the driver and the pot turn through 1000-2000 µs without touching each other or the lid.
- **Dial sweep**: {c['sweep']['steps_per_module']} positions per tester from 1000 to 2000 µs with the stops at both ends:
  nothing turning touches anything.
- **The stop, exactly**: for every click from 1000 to 2000 µs, from either side ({st['clicks_checked']} cases), the arm's flat
  side lies on the stop's flat side when the pointer is on that tick (worst error {st['every_click_exact_mm']} mm) and is
  into it 1 µs later. In 3D, for {lim}: the knob turns to 1 µs short of each limit and is blocked 4 µs past it.
- **The stops lock and slide**: a locked stop clears the bezel and the lid and is blocked half a click either way (at
  four places); pressed down {sl['press_mm']} mm it slides the whole channel, 2000 µs to the parked end, without touching.
- **Bayonet**: from 1000 to 2000 µs a lug always stays under the bearing ({bn['lug_under_bearing_mm']} mm); with the arm at
  {bn['insert_us']:.0f} µs (only reachable while the MIN stop is parked) both lugs pass their notches.
- **Door, battery, plugs, skin**: as v8: the door slides out ({d['positions']} positions) and latches; a pack 2 mm smaller
  lies loose, 1.5 mm bigger touches only the springs; the servo and TRX plugs touch nothing; {sk['samples']} points just
  inside the outline are all in the lid, the base or the door except the windows and the fingernail slot.
- **Numbers**: the stops' leaf springs bend {n['stop_spring_strain_pct']} % when pressed; the Select tongue
  {n['select_tongue_strain_pct']} %; the pot's shaft may be {n['shaft_room_above_mm']} mm higher than drawn."""


def values():
    c = json.loads((ROOT / "docs" / "checks.json").read_text())
    kit = json.loads((ROOT / "out" / "kit.json").read_text())
    bad = failed(c)
    if bad:
        raise SystemExit(f"checks failed ({', '.join(bad)}): fix the design before writing the docs")
    n = c["numbers"]
    ml = sum(v["count"] * v["volume_ml"] for v in kit.values())
    sx, sy, sz = n["size_mm"]
    return {
        "VERSION": P.VERSION, "VIEWER": VIEWER, "SIZE": f"{sx:.0f} x {sy:.0f} mm", "THICK": f"{sz}",
        "THICK_K": f"{n['height_with_knobs']}", "N_FILES": str(len(kit)), "ML": f"{ml:.0f}",
        "STEP_US": str(P.STEP_US), "POTDEG": f"{P.POT_DEG:.0f}", "FLOAT": f"{P.FLOAT}", "PRESS": f"{P.PRESS}",
        "N_BOLTS": str(len(P.BOLTS) + 2 * len(P.BEZEL_BOLTS)), "BOLT_L": str(P.BOLT_L), "LID_SLIDE": str(P.LID_SLIDE),
        "BATT": f"{P.BATT_L:.0f} x {P.BATT_W:.0f} x {P.BATT_H:.0f}", "INSERT_US": f"{P.INSERT_US:.0f}",
        "SPRING_STRAIN": f"{n['stop_spring_strain_pct']}",
        "CHECKS": checks_text(c), "KIT_TABLE": kit_table(kit),
    }


def main():
    vals = values()
    for src, dst in (("README.md", ROOT / "README.md"),):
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
