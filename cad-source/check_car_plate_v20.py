"""Checks and pictures for cad/car_plate_v20.py (run from the branch root after building the plate).
Checks the plate against the v19 fixed base (must only touch), the 4 base screw paths, and the arm, follower, head and
crab claws over the whole travel (-31..+27 deg firmware, -33.25 and +29 deg printed stops). Works out the keep-out zone
in front of the car deck.
Writes out_v20_car_plate/car_plate_v20_PRINT.stl, out_v20_car_plate/report.json, docs/v20_car_plate_side.png,
docs/v20_car_plate_top.png.
"""
import json
import math
import os
import sys

import matplotlib
import numpy as np
import trimesh

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from shapely import affinity  # noqa: E402
from shapely.geometry import LineString, Polygon, box  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "cad"))
import car_plate_v20 as CP  # noqa: E402
import clamp_arm_v20 as V20  # noqa: E402  (v19.1 with FDM fits: the parts that will be printed)
V = V20.V19                       # make_head / make_claw_teeth live in v19 (patched in place by v19.1)
from build123d import export_stl  # noqa: E402

OUT = os.path.join(ROOT, "out_v20_car_plate")
TMP = os.path.join(OUT, "_tmp")
os.makedirs(TMP, exist_ok=True)
Y = V.Y
src = {"arm": Y.make_arm(), "follower": Y.make_follower(), "head": V.make_head(), "clawL": V.make_claw_teeth(-1),
       "clawR": V.make_claw_teeth(1), "base": Y.make_base(False)}
M = {}
for k, s in src.items():
    export_stl(s, os.path.join(TMP, k + ".stl"))
    M[k] = trimesh.load(os.path.join(TMP, k + ".stl"))
P = trimesh.load(os.path.join(OUT, "car_plate_v20_world.stl"))
G1H = Y.G1H
S2Z = Y.S2[1]
AL = Y.ARM_L


def vol(a, b):
    i = trimesh.boolean.intersection([a, b], engine="manifold")
    return float(i.volume) if len(i.vertices) else 0.0


def poses(th):
    """Arm about S1, follower about S2 by the same angle (parallelogram); head and claws translate with G1."""
    t = math.radians(th)
    g = (AL * math.cos(t), AL * math.sin(t))
    T = trimesh.transformations.translation_matrix((g[0] - G1H[0], 0, g[1] - G1H[1]))
    return {"arm": trimesh.transformations.rotation_matrix(-t, [0, 1, 0], [0, 0, 0]),
            "follower": trimesh.transformations.rotation_matrix(-t, [0, 1, 0], [0, 0, S2Z]),
            "head": T, "clawL": T, "clawR": T}


rep = {"plate_mm": [round(float(x), 2) for x in P.extents], "plate_cm3": round(P.volume / 1000, 2),
       "watertight": bool(P.is_watertight), "plate_x_range": [CP.X_REAR, CP.X_FRONT],
       "deck_front_edge_x": CP.X_FRONT - CP.OVERHANG}
rep["plate_base_overlap_mm3"] = round(vol(P, M["base"]), 3)
rep["screw_paths"] = []
for x, y, _ in CP.BASE_HOLES:
    sp = trimesh.creation.cylinder(radius=1.45, height=9.0)
    sp.apply_translation((x, y, CP.Z_TOP - 4.5))
    sb = trimesh.creation.cylinder(radius=1.45, height=3.0)
    sb.apply_translation((x, y, CP.Z_TOP + 1.5))
    rep["screw_paths"].append({"xy": [x, y], "plate_mm3": round(vol(P, sp), 3), "base_floor_mm3": round(vol(M["base"], sb), 3)})
angles = list(np.arange(-31, 27.01, 1.0)) + [-33.25, 29.0]
hits, gaps = [], []
for th in angles:
    for k, T in poses(th).items():
        m = M[k].copy()
        m.apply_transform(T)
        if m.bounds[0][2] > P.bounds[1][2] + 0.5 or m.bounds[0][0] > P.bounds[1][0]:
            continue
        v = vol(P, m)
        if v > 0:
            hits.append([float(th), k, round(v, 3)])
        over = m.vertices[m.vertices[:, 0] <= P.bounds[1][0]]
        if len(over):
            gaps.append([float(th), k, round(float(over[:, 2].min() - CP.Z_TOP), 2)])
gaps.sort(key=lambda g: g[2])
rep["arm_sweep"] = {"angles_checked": len(angles), "hits": hits, "closest_mm_above_plate": gaps[:3]}


def sil(m):
    v = m.vertices[:, [0, 2]]
    return unary_union([p for p in (Polygon(v[f]) for f in m.faces) if p.area > 1e-3]).buffer(0.01)


S = {k: sil(m) for k, m in M.items()}
sw = []
for th in np.arange(-33.25, 29.01, 1.0):
    t = math.radians(th)
    g = (AL * math.cos(t), AL * math.sin(t))
    sw += [affinity.rotate(S["arm"], th, origin=(0, 0)), affinity.rotate(S["follower"], th, origin=(0, S2Z))]
    sw += [affinity.translate(S[k], g[0] - G1H[0], g[1] - G1H[1]) for k in ("head", "clawL", "clawR")]
env = unary_union(sw)
DECK = CP.Z_BOT
XD = CP.X_FRONT - CP.OVERHANG
below = env.intersection(box(XD, -400, 400, DECK))
rep["keep_out_below_deck"] = {"starts_mm_ahead_of_deck_edge": round(below.bounds[0] - XD, 1),
                              "ends_mm": round(below.bounds[2] - XD, 1),
                              "deepest_mm_below_deck_top": round(DECK - below.bounds[1], 1)}
tab = []
for a in range(0, 261, 10):
    ln = LineString([(XD + a, -400), (XD + a, 200)]).intersection(env)
    tab.append([a, None if ln.is_empty else round(ln.bounds[1] - DECK, 1)])
rep["lowest_arm_point_vs_deck_top_by_distance_ahead"] = tab
json.dump(rep, open(os.path.join(OUT, "report.json"), "w"), indent=1)
print(json.dumps(rep, indent=1))

pm = P.copy()
pm.apply_translation(-pm.bounds[0])
pm.export(os.path.join(OUT, "car_plate_v20_PRINT.stl"))

# ---- side view ----
fig, ax = plt.subplots(figsize=(12, 6.2))


def fillp(g, **k):
    for p in getattr(g, "geoms", [g]):
        x, y = p.exterior.xy
        ax.fill(np.array(x) - XD, np.array(y) - DECK, **k)


fillp(env, color="#f4c7c3", lw=0, label="space the arm sweeps (-33° to +29°)")
fillp(below, color="#d9534f", alpha=.55, lw=0, label="below deck level: car parts must NOT be here")
th = -28.6
t = math.radians(th)
g = (AL * math.cos(t), AL * math.sin(t))
parts = [affinity.rotate(S["arm"], th, origin=(0, 0)), affinity.rotate(S["follower"], th, origin=(0, S2Z))] + \
        [affinity.translate(S[k], g[0] - G1H[0], g[1] - G1H[1]) for k in ("head", "clawL", "clawR")]
first = True
for p in parts:
    for q in getattr(p, "geoms", [p]):
        x, y = q.exterior.xy
        ax.plot(np.array(x) - XD, np.array(y) - DECK, color="#1f4e79", lw=.7, label="arm at pick (-28.6°)" if first else None)
        first = False
fillp(S["base"], color="#555", alpha=.8, lw=0, label="v19 fixed base")
fillp(sil(P), color="#2e8b57", alpha=.9, lw=0, label="new car plate")
ax.fill([-75, 0, 0, -75], [0, 0, -12, -12], color="#c8b89a", label="car deck (flat part)")
ax.axhline(0, color="k", lw=.8)
ax.axvline(0, color="k", lw=.8, ls="--")
k = rep["keep_out_below_deck"]
ax.annotate("", xy=(k["starts_mm_ahead_of_deck_edge"], -48), xytext=(0, -48), arrowprops=dict(arrowstyle="<->"))
ax.text(3, -45, f'{k["starts_mm_ahead_of_deck_edge"]:.0f} mm: car parts may stick up a little here (see report table)', fontsize=8)
ax.annotate("", xy=(150, -k["deepest_mm_below_deck_top"]), xytext=(150, 0), arrowprops=dict(arrowstyle="<->"))
ax.text(152, -k["deepest_mm_below_deck_top"] / 2, f'{k["deepest_mm_below_deck_top"]:.0f} mm below deck top', fontsize=8)
ax.text(-78, -24, f"green: {CP.THICK:.0f} mm plate,\nsticks out {CP.OVERHANG:.0f} mm past the deck edge", fontsize=8, color="#2e8b57")
ax.text(2, -118, "deck front edge", fontsize=8)
ax.set_aspect("equal")
ax.set_xlim(-80, 270)
ax.set_ylim(-125, 160)
ax.grid(alpha=.25)
ax.legend(loc="upper right", fontsize=7.5)
ax.set_xlabel("mm ahead of the flat deck's front edge")
ax.set_ylabel("mm above the deck top")
ax.set_title("Clamp v20 FDM on the Wild Rider: side view, keep-out zone in front of the car")
plt.tight_layout()
plt.savefig(os.path.join(ROOT, "docs", "v20_car_plate_side.png"), dpi=130)
plt.close()

# ---- top view ----
fig, ax = plt.subplots(figsize=(7, 6))
sec = P.section(plane_origin=(0, 0, CP.Z_TOP - 0.3), plane_normal=(0, 0, 1))
for e in sec.discrete:
    ax.plot(e[:, 0], e[:, 1], "k", lw=.8)
for x, y, d in CP.BASE_HOLES:
    ax.annotate(f"insert Ø{d}", (x, y), fontsize=6, ha="center", xytext=(0, 5), textcoords="offset points", color="b")
for x, y in CP.DECK_HOLES:
    if y > 0:
        ax.annotate("M3 to deck (optional)", (x, y), fontsize=6, ha="center", xytext=(0, 7), textcoords="offset points", color="g")
ax.text(np.mean(CP.TIE_X), -30, "zip-tie\nchannels", fontsize=7, ha="center")
fp = M["base"].vertices[np.abs(M["base"].vertices[:, 2] - CP.Z_TOP) < 1e-6]
x0, x1, y0, y1 = fp[:, 0].min(), fp[:, 0].max(), fp[:, 1].min(), fp[:, 1].max()
ax.plot([x0, x1, x1, x0, x0], [y0, y0, y1, y1, y0], "r--", lw=.8)
ax.text((x0 + x1) / 2, 0, "base floor", color="r", ha="center", fontsize=7)
ax.set_aspect("equal")
ax.grid(alpha=.3)
ax.set_title("Car mounting plate, top view (mm, base coordinates; arrow = car front)", fontsize=9)
plt.tight_layout()
plt.savefig(os.path.join(ROOT, "docs", "v20_car_plate_top.png"), dpi=120)
plt.close()
for f in os.listdir(TMP):
    os.remove(os.path.join(TMP, f))
os.rmdir(TMP)
