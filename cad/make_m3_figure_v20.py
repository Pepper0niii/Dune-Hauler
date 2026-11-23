#!/usr/bin/env python3
"""Draw docs/v20_m3_disc_screws.png: cross-sections through one disc screw of the left claw (grip servo) and of the arm's fork
(lift servo), v19.2 (2 x 7 self-tapping into a plastic disc) next to v20 (countersunk M3 x 8 into a metal disc). Reads the
viewer STLs both builds write (out_v19.2/viewer/*.stl, out_v20/viewer/*.stl; not in git: run both builds first).

    python cad/make_m3_figure_v20.py
"""
import math
import os
import sys

import numpy as np
import trimesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm_v20 as V  # noqa: E402
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Polygon as MPoly  # noqa: E402

ROOT = V.Y.ROOT
hx, hy = V.V16.disc_pts(*V.PA)[0]                       # left claw: first disc screw, axis z
ax_, az_ = V.V16.disc_pts(*V.Y.S1)[0]                   # arm: first disc screw, axis y


def section(path, origin, normal, u, v):
    m = trimesh.load(path)
    s = m.section(plane_origin=origin, plane_normal=normal)
    if s is None:
        return []
    out = []
    for e in s.discrete:
        p = np.asarray(e) - origin
        out.append(np.c_[p @ u, p @ v])
    return out


def draw(ax, ver, part, servo, origin, normal, u, v, title, win):
    for path, col in ((os.path.join(ROOT, f"out_{ver}", "viewer", f"{servo}.stl"), "#b9b9b9"),
                      (os.path.join(ROOT, f"out_{ver}", "viewer", f"{part}.stl"), "#3b7dd8")):
        for poly in section(path, origin, normal, u, v):
            ax.add_patch(MPoly(poly, closed=True, fc=col, ec="k", lw=0.5, alpha=0.9))
    ax.set_xlim(*win[0])
    ax.set_ylim(*win[1])
    ax.set_aspect("equal")
    ax.set_title(title, fontsize=9)
    ax.tick_params(labelsize=7)


fig, axs = plt.subplots(2, 2, figsize=(10, 8.6))
# left claw: vertical plane through the claw axis and the screw axis
d = np.array([hx - V.PA[0], hy - V.PA[1], 0.0])
d /= np.linalg.norm(d)
o = np.array([hx, hy, 0.0])
n = np.array([-d[1], d[0], 0.0])
z = np.array([0.0, 0.0, 1.0])
for col, ver, txt in ((0, "v19.2", "v19.2: 2 x 7 self-tapping, plastic disc"), (1, "v20", "v20: countersunk M3 x 8, metal disc")):
    draw(axs[0][col], ver, "jaw_l_t", "grip_servo", o, n, d, z, f"Left claw on the grip servo - {txt}", ((-7, 7), (-9, 14)))
# arm: plane through the screw axis (y) and the servo axis, seen from the side
o2 = np.array([ax_, 0.0, az_])
r = np.array([ax_, 0.0, az_])
r /= np.linalg.norm(r)
n2 = np.cross(r, [0.0, 1.0, 0.0])
for col, ver, txt in ((0, "v19.2", "v19.2"), (1, "v20", "v20")):
    draw(axs[1][col], ver, "arm", "lift_servo", o2, n2, r, np.array([0.0, 1.0, 0.0]), f"Arm fork on the lift servo (+y plate) - {txt}", ((-7, 7), (18, 34)))
for a in axs.flat:
    a.axhline(0, color="none")
fig.suptitle("v20: M3 into the metal servo discs (grey: servo and disc, blue: printed part; sections through one disc screw)", fontsize=10)
plt.tight_layout()
out = os.path.join(ROOT, "docs", "v20_m3_disc_screws.png")
plt.savefig(out, dpi=110)
print("wrote", out)
