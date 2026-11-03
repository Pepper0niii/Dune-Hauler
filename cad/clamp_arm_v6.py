#!/usr/bin/env python3
"""
Project Clamp v6 - all-silicone fingers, slide-on attachment.

Same arm, swivel, gears and parallel clamp as v2/v4. Per side:
  * Rigid jaw (tough resin): the plain v2-style blade + spine, no finger core. A horizontal groove
    with a 45-degree lower face runs along the blade's outer face, open at the front, closed at the rear.
  * ONE Tenacious Flex piece: a U-shaped sock that slides onto the blade FROM THE FRONT (its bead
    runs in the groove and stops at the closed end), the S-curved diamond lattice on the pad and
    across the bridge, and a solid-silicone finger running 34 mm past the blade (11 -> 8 mm thick)
    with two lattice cells at its root and a solid fingertip. No rigid part inside the finger.
  * Everything prints standing up on the flat bottom with no supports (walls vertical, >= 1.0 mm).

    python clamp_arm_v6.py [out_dir]
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm as v1  # noqa: E402
import clamp_arm_v4 as v4  # noqa: E402
import lattice_fe as fe  # noqa: E402
from clamp_arm import LineString, box, circ, cyl_z, hull, prism, sbox, smooth, unary_union, xz_plate  # noqa: E402
from clamp_arm_v2 import FA0, FI0, M3_TAP  # noqa: E402
from clamp_arm_v4 import B, FING_SKIN, OUT_SKIN, PAD_SKIN, RIG_Z0, SIL_TOP, X_PAD, W, _yz_groove, xz_poly  # noqa: E402
from shapely.geometry import Polygon  # noqa: E402

X_BLADE_TIP = 88.0
X_FING = (96.0, 118.0)              # finger body; rounded tip adds the half-thickness beyond 118
FING_OUT = (-1.0, 3.0)              # finger outer face w at root / tip (inner skin at w = 11): 12 -> 8 mm
FING_TOP = (-25.5, -33.0)           # finger top z at root / tip
LAT_BAND_F = (6.55, 10.0)           # lattice band in the finger root
X_NODES = [X_PAD[0] + (X_PAD[1] - X_PAD[0]) * i / 4 for i in range(5)] + [X_FING[0]]   # pad 4 + bridge 1
F_NODES = [102.0, 110.0, 118.0]     # finger: solid root, 2 cells near the tip (where it touches), solid tip pad
F_AMP = lambda L, band: min(0.2 * L, 0.2 * band)   # gentler S in the thin finger band so the cells stay open  # noqa: E731
X_LAT_END = F_NODES[-1]


def w_bot(x):
    if x <= X_PAD[1]:
        return 1.45
    if x >= X_FING[0]:
        return LAT_BAND_F[0]
    return 1.45 + (x - X_PAD[1]) / (X_FING[0] - X_PAD[1]) * (LAT_BAND_F[0] - 1.45)


def w_top(x):
    if x <= X_PAD[1]:
        return PAD_SKIN - 1.4
    if x >= X_FING[0]:
        return LAT_BAND_F[1]
    return (PAD_SKIN - 1.4) + (x - X_PAD[1]) / (X_FING[0] - X_PAD[1]) * (LAT_BAND_F[1] - (PAD_SKIN - 1.4))


def make_jaw_left():
    """Rigid jaw: tab + spine + blade (v2 layout, silicone floor underneath), slide-on groove."""
    x_fa = FA0[0]
    tab = smooth(hull(circ(*FI0, 5.5), circ(*FA0, 5.5), sbox(x_fa + 2, W(-9), x_fa + 16, W(0))), 0, 1.5)
    f = prism(tab, -5.5, -0.5, fillet=0.8)
    f = f + xz_plate(smooth(sbox(x_fa + 2, -10.0, X_BLADE_TIP + 2, -0.5), 0, 3), W(-9), W(3), fillet=0.8)   # spine
    f = f + xz_plate(smooth(sbox(x_fa + 2, RIG_Z0, X_BLADE_TIP, -9.0), 0, 2), W(-6), W(0), fillet=0.6)      # blade
    f = f - _yz_groove(X_PAD[0] + 1.0, X_BLADE_TIP + 1.0, -6.0)          # open at the front, closed at the rear
    f = f - cyl_z(*FA0, M3_TAP / 2, -6.5, 0.5) - cyl_z(*FI0, v1.M3_FREE / 2, -6.5, 0.5)
    for k in range(11):
        xt = X_PAD[0] + 1 + 4 * k
        f = f - box(xt - 0.3, xt + 0.3, W(-4 if k % 5 == 0 else 0), W(3.1), -1.1, 0)
    return f


def _band(x0, x1):
    xs = list(np.arange(x0, x1 + 0.01, 0.5))
    return Polygon([(x, W(w_bot(x))) for x in xs] + [(x, W(w_top(x))) for x in reversed(xs)])


def lattice_voids():
    lines = fe.wave_struts(X_NODES, w_bot, w_top, fe.amp_rule, m=16) + fe.wave_struts(F_NODES, w_bot, w_top, F_AMP, m=16)
    struts = unary_union([LineString([(x, W(w)) for x, w in pl]).buffer(fe.T / 2, quad_segs=8) for pl in lines])
    zone = unary_union([_band(X_PAD[0] - 1.0, X_FING[0]), _band(F_NODES[0], F_NODES[-1])])
    voids = zone.difference(struts)
    geoms = list(voids.geoms) if hasattr(voids, "geoms") else [voids]
    return [smooth(g, 0, 0.25) for g in geoms if g.area > 1.5 and not g.buffer(-0.5).is_empty]


def make_flex_left(jaw):
    t_tip = FING_SKIN - FING_OUT[1]
    env = unary_union([
        sbox(X_PAD[0], W(-6 - OUT_SKIN), X_BLADE_TIP, W(PAD_SKIN)),
        Polygon([(X_PAD[1], W(-6 - OUT_SKIN)), (X_PAD[1], W(PAD_SKIN)), (X_FING[0], W(FING_SKIN)),
                 (X_FING[0], W(FING_OUT[0]))]),
        Polygon([(X_FING[0], W(FING_OUT[0])), (X_FING[0], W(FING_SKIN)), (X_FING[1], W(FING_SKIN)),
                 (X_FING[1], W(FING_OUT[1]))]),
        circ(X_FING[1], W(FING_OUT[1] + t_tip / 2), t_tip / 2),
    ])
    env = smooth(env, 3, 1.0)
    tip = X_FING[1] + t_tip / 2
    side = smooth(Polygon([(X_PAD[0] - 1, B), (X_PAD[0] - 1, SIL_TOP), (84.0, SIL_TOP), (89.5, -12.5),
                           (97.5, FING_TOP[0]), (X_FING[1], FING_TOP[1]), (tip + 6, FING_TOP[1] - 6), (tip + 6, B)]), 0, 1.0)
    s = prism(env, B, SIL_TOP, spline=False) & xz_poly(side, W(-12), W(14))
    s = s - jaw
    for g in lattice_voids():
        for gg in (g.geoms if hasattr(g, "geoms") else [g]):
            s = s - prism(gg, B - 1, SIL_TOP + 1, spline=False)
    return s


def cell_k(height, x0, x1, w_b, w_t, n):
    if x0 < X_PAD[1]:
        xs = X_NODES[:5]
        return (fe.stiffness(fe.wave_struts(xs, lambda x: 1.45, lambda x: PAD_SKIN - 1.4, fe.amp_rule),
                             1.45, PAD_SKIN - 1.4, SIL_TOP - B), (PAD_SKIN - 1.4 - 1.45) - 2 * fe.T)
    xs = F_NODES
    lo, hi = LAT_BAND_F
    depth = (FING_TOP[0] + FING_TOP[1]) / 2 - B
    return fe.stiffness(fe.wave_struts(xs, lambda x: lo, lambda x: hi, F_AMP), lo, hi, depth), (hi - lo) - 2 * fe.T


def finger_bend_mm_per_N():
    """Tip deflection of the all-silicone finger under 1 N of pinch (solid spine outside the lattice band)."""
    L = X_FING[1] + (FING_SKIN - FING_OUT[1]) / 2 - X_BLADE_TIP
    xs = np.linspace(0, L, 400)                               # from the tip
    frac = xs / L
    x_abs = X_BLADE_TIP + L - xs
    outer = np.clip(FING_OUT[0] + (x_abs - X_FING[0]) / (X_FING[1] - X_FING[0]) * (FING_OUT[1] - FING_OUT[0]),
                    FING_OUT[0], FING_OUT[1])
    in_band = (x_abs >= F_NODES[0]) & (x_abs <= F_NODES[-1])
    t = np.where(in_band, LAT_BAND_F[0] - outer, FING_SKIN - outer)
    h = (FING_TOP[1] - B) + frac * ((FING_TOP[0] - B) - (FING_TOP[1] - B))
    return float(np.trapezoid(xs ** 2 / (fe.E * h * t ** 3 / 12), xs)), L


if __name__ == "__main__":
    v4.make_finger_left = make_jaw_left
    v4.make_flex_left = make_flex_left
    v4.cell_k = cell_k
    v4.X_FING = (X_FING[0], X_FING[1] + (FING_SKIN - FING_OUT[1]) / 2)
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "out_v6")
    bend, L = finger_bend_mm_per_N()
    print(f"all-silicone finger: {L:.0f} mm past the blade, tip moves ~{bend:.1f} mm per 1 N of pinch")
    sys.argv = [sys.argv[0], out]
    v4.main()
    import json
    rp = os.path.join(out, "report.json")
    meta = json.load(open(rp))
    meta["report"]["finger_bend_mm_per_N"] = round(bend, 2)
    meta["report"]["finger_reach_beyond_pad_mm"] = round(L, 1)
    json.dump(meta, open(rp, "w"), indent=1)
    a = os.path.join(out, "clamp_arm_v4_assembly.step")
    if os.path.exists(a):
        os.replace(a, os.path.join(out, "clamp_arm_v6_assembly.step"))
