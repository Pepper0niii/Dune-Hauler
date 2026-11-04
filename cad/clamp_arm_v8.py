#!/usr/bin/env python3
"""
Project Clamp v8 - LONGER all-silicone fingers (v7 builds A/B unchanged otherwise).

Finger: 55 mm past the rigid blade (v6: 34, v7: 38), height back to the v6 taper (19.5 -> 11 mm),
17 mm thick at the root tapering to 8 mm at the tip (root carries the bending, tip stays thin).
S-curved diamond cells near the tip on the inner face, slots along the spine's neutral axis.

    python clamp_arm_v8.py      # writes out_v8/ and print_kit/with_swivel, print_kit/no_swivel
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm_v6 as v6  # noqa: E402
import clamp_arm_v7 as v7  # noqa: E402
import lattice_fe as fe  # noqa: E402
from clamp_arm import circ, hull, prism, sbox, smooth, unary_union  # noqa: E402
from clamp_arm_v4 import B, FING_SKIN, OUT_SKIN, PAD_SKIN, SIL_TOP, X_PAD, W, xz_poly  # noqa: E402
from shapely.geometry import Polygon  # noqa: E402

FING_LEN = 55.0
FING_OUT = (-6.0, 3.0)                    # outer face w: 17 mm thick at the root -> 8 mm at the tip
H_ROOT, H_TIP = 19.5, 11.0                # finger height (v6 taper)
T_TIP = FING_SKIN - FING_OUT[1]
X_FING = (96.0, v6.X_BLADE_TIP + FING_LEN - T_TIP / 2)
X_TIP = X_FING[1] + T_TIP / 2
_n = 3
F_NODES = list(np.linspace(v6.X_BLADE_TIP + 0.45 * FING_LEN, X_FING[1], _n + 1))
SPINE_HOLES = [92.0] + list(np.arange(101.0, F_NODES[0] + 8.0, 8.0))


def outer_w(x):
    if x <= X_FING[0]:
        return FING_OUT[0]
    return FING_OUT[0] + (min(x, X_FING[1]) - X_FING[0]) / (X_FING[1] - X_FING[0]) * (FING_OUT[1] - FING_OUT[0])


def top_z(x):
    f = min(max((x - X_FING[0]) / (X_FING[1] - X_FING[0]), 0.0), 1.0)
    return B + H_ROOT + f * (H_TIP - H_ROOT)


def make_flex_left(jaw):
    env = unary_union([
        sbox(X_PAD[0], W(-6 - OUT_SKIN), v6.X_BLADE_TIP, W(PAD_SKIN)),
        Polygon([(X_PAD[1], W(-6 - OUT_SKIN)), (X_PAD[1], W(PAD_SKIN)), (X_FING[0], W(FING_SKIN)), (X_FING[0], W(FING_OUT[0]))]),
        Polygon([(X_FING[0], W(FING_OUT[0])), (X_FING[0], W(FING_SKIN)), (X_FING[1], W(FING_SKIN)), (X_FING[1], W(FING_OUT[1]))]),
        circ(X_FING[1], W(FING_OUT[1] + T_TIP / 2), T_TIP / 2),
    ])
    env = smooth(env, 3, 1.0)
    side = smooth(Polygon([(X_PAD[0] - 1, B), (X_PAD[0] - 1, SIL_TOP), (84.0, SIL_TOP), (89.5, -12.5),
                           (97.5, top_z(97.5)), (X_FING[1], top_z(X_FING[1])), (X_TIP + 6, top_z(X_FING[1]) - 6),
                           (X_TIP + 6, B)]), 0, 1.0)
    s = prism(env, B, SIL_TOP, spline=False) & xz_poly(side, W(-12), W(14))
    s = s - jaw
    v6.F_NODES = F_NODES
    for g in v6.lattice_voids() + v7.spine_holes():
        for gg in (g.geoms if hasattr(g, "geoms") else [g]):
            s = s - prism(gg, B - 1, SIL_TOP + 1, spline=False)
    return s


def finger_numbers():
    L = FING_LEN
    xs = np.linspace(0, L, 800)
    x_abs = v6.X_BLADE_TIP + L - xs
    outer = np.array([outer_w(x) for x in x_abs])
    in_band = (x_abs >= F_NODES[0]) & (x_abs <= F_NODES[-1])
    t = np.where(in_band, v6.LAT_BAND_F[0] - outer, FING_SKIN - outer)
    h = np.array([top_z(x) - B for x in x_abs])
    I = h * t ** 3 / 12
    for xc in SPINE_HOLES:
        I = np.where(np.abs(x_abs - xc) < 3.1, I - h * 2.2 ** 3 / 12, I)
    bend = float(np.trapezoid(xs ** 2 / (fe.E * I), xs))
    lo, hi = v6.LAT_BAND_F
    depth = (H_ROOT + H_TIP) / 2
    k_tip = fe.stiffness(fe.wave_struts(F_NODES, lambda x: lo, lambda x: hi, v6.F_AMP), lo, hi, depth)
    return bend, k_tip, (hi - lo) - 2 * fe.T


if __name__ == "__main__":
    for k in ("FING_LEN", "FING_OUT", "T_TIP", "X_FING", "X_TIP", "F_NODES", "SPINE_HOLES"):
        setattr(v7, k, globals()[k])
    v7.outer_w = outer_w
    v7.make_flex_left = make_flex_left
    v7.finger_numbers = finger_numbers
    v7.OUT = "out_v8"
    v7.main()
