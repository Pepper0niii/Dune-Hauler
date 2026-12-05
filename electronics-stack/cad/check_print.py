"""Printability checks on the exported STLs (print orientation).

    python electronics-stack/cad/check_print.py

For each part: closed mesh, fits the Bambu P1S bed (256 x 256 x 256), lies flat on the bed, and how much surface faces
down more steeply than 45 degrees above the bed (would need support). Short bridges are listed separately: flat
downward faces no wider than MAX_BRIDGE mm, which PETG bridges cleanly.
"""
import json, pathlib, sys
import numpy as np
import trimesh

OUT = pathlib.Path(__file__).resolve().parent / "out"
BED = (256, 256, 256)
MAX_BRIDGE = 20.0       # mm
fails = []
report = {}
for stl in sorted(OUT.glob("*.stl")):
    m = trimesh.load(stl)
    name = stl.stem
    r = {}
    r["watertight"] = bool(m.is_watertight)
    r["volume_cm3"] = round(m.volume / 1000, 1)
    ext = m.bounds[1] - m.bounds[0]
    r["size"] = [round(float(v), 1) for v in ext]
    r["fits_bed"] = bool(all(ext[i] <= BED[i] - 6 for i in range(3)))
    zmin = m.bounds[0][2]
    n = m.face_normals
    cz = m.triangles_center[:, 2] - zmin
    area = m.area_faces
    on_bed = (n[:, 2] < -0.999) & (cz < 0.05)
    r["bed_contact_cm2"] = round(float(area[on_bed].sum()) / 100, 1)
    down = (n[:, 2] < -np.cos(np.radians(45))) & (cz > 0.3)
    # group downward faces into connected patches; a patch narrower than MAX_BRIDGE in one direction is a bridge
    idx = np.where(down)[0]
    bridges, overhangs = 0.0, []
    if len(idx):
        sub = m.submesh([idx], append=True)
        for comp in sub.split(only_watertight=False):
            e = comp.bounds[1] - comp.bounds[0]
            a = float(comp.area)
            if min(e[0], e[1]) <= MAX_BRIDGE or a < 4.0:
                bridges += a
            else:
                overhangs.append(dict(area_mm2=round(a, 1), at_z=round(float(comp.bounds[0][2] - zmin), 1), size=[round(float(e[0]), 1), round(float(e[1]), 1)]))
    r["bridges_mm2"] = round(bridges, 1)
    r["support_needed"] = overhangs
    report[name] = r
    footprint_cm2 = ext[0] * ext[1] / 100
    ok = r["watertight"] and r["fits_bed"] and (r["bed_contact_cm2"] > 5 or r["bed_contact_cm2"] > 0.5 * footprint_cm2) and not overhangs
    print(("ok   " if ok else "FAIL ") + f"{name:16} {r['size']} vol {r['volume_cm3']} cm3, on bed {r['bed_contact_cm2']} cm2, bridges {r['bridges_mm2']} mm2"
          + ("" if r["watertight"] else "  NOT CLOSED") + ("" if not overhangs else f"  needs support: {overhangs}"))
    if not ok:
        fails.append(name)
(OUT / "print_report.json").write_text(json.dumps(report, indent=1))
sys.exit(1 if fails else 0)
