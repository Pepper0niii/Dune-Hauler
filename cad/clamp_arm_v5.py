#!/usr/bin/env python3
"""
Project Clamp v5 - v4 with an S-curved ("ogee") diamond lattice through the whole silicone piece.

Only the two Tenacious Flex pieces change; the rigid fingers and everything else are v4 / v2.
One continuous lattice runs from the clamp pad, across the knuckle bridge, along the finger:
4 cells on the pad, 1 on the bridge, 3 on the finger, all ~10-11 mm wide. The band follows the
shape (7 mm deep on the pad, 3.5 mm on the finger), so the cells shrink smoothly into the finger.
Each diamond wall is a mirror-symmetric S-curve: it bends instead of being squashed end-on, so the
pad is several times softer than the straight diamonds of v4 (see lattice_fe.py).

    python clamp_arm_v5.py [out_dir]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm_v4 as v4  # noqa: E402
import lattice_fe as fe  # noqa: E402
from clamp_arm import LineString, circ, prism, sbox, smooth, unary_union  # noqa: E402
from clamp_arm_v4 import (B, CORE_W, FING_ROOT_TOP, FING_SKIN, FING_TIP_TOP, OUT_SKIN, PAD_SKIN, SIL_TOP,  # noqa: E402
                          X_FING, X_PAD, W, xz_poly)
from shapely.geometry import Polygon  # noqa: E402

PAD_CELLS, FING_CELLS = 4, 3
X_LAT_END = X_FING[1] - 5.0          # lattice stops before the solid fingertip pad
X_NODES = ([X_PAD[0] + (X_PAD[1] - X_PAD[0]) * i / PAD_CELLS for i in range(PAD_CELLS + 1)] + [X_FING[0]]
           + [X_FING[0] + (X_LAT_END - X_FING[0]) * i / FING_CELLS for i in range(1, FING_CELLS + 1)])


def w_bot(x):
    """Top of the back layer: 1.45 on the pad, rising along the knuckle face to the finger core + 1.05."""
    if x <= X_PAD[1]:
        return 1.45
    if x >= X_FING[0]:
        return CORE_W[1] + 1.05
    f = (x - X_PAD[1]) / (X_FING[0] - X_PAD[1])
    return 1.45 + f * (CORE_W[1] + 1.05 - 1.45)


def w_top(x):
    """Underside of the contact skin: 1.4 mm skin on the pad, 1.0 mm on the finger."""
    if x <= X_PAD[1]:
        return PAD_SKIN - 1.4
    if x >= X_FING[0]:
        return FING_SKIN - 1.0
    f = (x - X_PAD[1]) / (X_FING[0] - X_PAD[1])
    return (PAD_SKIN - 1.4) + f * ((FING_SKIN - 1.0) - (PAD_SKIN - 1.4))


def lattice_voids():
    lines = fe.wave_struts(X_NODES, w_bot, w_top, fe.amp_rule, m=16)
    struts = unary_union([LineString([(x, W(w)) for x, w in pl]).buffer(fe.T / 2, quad_segs=8) for pl in lines])
    xs = [X_PAD[0] - 1.0] + [X_PAD[0] + i * 0.5 for i in range(int((X_LAT_END - X_PAD[0]) / 0.5) + 1)]
    zone = Polygon([(x, W(w_bot(x))) for x in xs] + [(x, W(w_top(x))) for x in reversed(xs)])
    voids = zone.difference(struts)
    geoms = list(voids.geoms) if hasattr(voids, "geoms") else [voids]
    keep = [smooth(g, 0, 0.25) for g in geoms if g.area > 1.5 and not g.buffer(-0.5).is_empty]   # >= 1 mm features
    return keep


def make_flex_left_v5(finger):
    env = unary_union([
        sbox(X_PAD[0], W(-6 - OUT_SKIN), X_PAD[1], W(PAD_SKIN)),
        Polygon([(X_PAD[1], W(-6 - OUT_SKIN)), (X_PAD[1], W(PAD_SKIN)), (X_FING[0], W(FING_SKIN)),
                 (X_FING[0], W(CORE_W[0] - OUT_SKIN))]),
        sbox(X_FING[0], W(CORE_W[0] - OUT_SKIN), X_FING[1], W(FING_SKIN)),
        circ(X_FING[1], W((CORE_W[0] - OUT_SKIN + FING_SKIN) / 2), (FING_SKIN - CORE_W[0] + OUT_SKIN) / 2),
    ])
    env = smooth(env, 3, 1.0)
    side = smooth(Polygon([(X_PAD[0] - 1, B), (X_PAD[0] - 1, SIL_TOP), (84.0, SIL_TOP), (89.5, -12.5),
                           (97.5, FING_ROOT_TOP), (X_FING[1] - 2, FING_TIP_TOP), (X_FING[1] + 8, FING_TIP_TOP - 6),
                           (X_FING[1] + 8, B)]), 0, 1.0)
    s = prism(env, B, SIL_TOP, spline=False) & xz_poly(side, W(-12), W(14))
    s = s - finger
    for g in lattice_voids():
        if hasattr(g, "geoms"):
            for gg in g.geoms:
                s = s - prism(gg, B - 1, SIL_TOP + 1, spline=False)
        else:
            s = s - prism(g, B - 1, SIL_TOP + 1, spline=False)
    return s


def cell_k_v5(height, x0, x1, w_b, w_t, n):
    """Frame-model stiffness of the S-curved lattice for the pad (x0 = pad start) or the finger."""
    if x0 < X_PAD[1]:
        xs = X_NODES[:PAD_CELLS + 1]
        k = fe.stiffness(fe.wave_struts(xs, lambda x: 1.45, lambda x: PAD_SKIN - 1.4, fe.amp_rule),
                         1.45, PAD_SKIN - 1.4, SIL_TOP - B)
        return k, (PAD_SKIN - 1.4 - 1.45) - 2 * fe.T
    xs = X_NODES[PAD_CELLS + 1:]
    lo, hi = CORE_W[1] + 1.05, FING_SKIN - 1.0
    depth = (FING_ROOT_TOP + FING_TIP_TOP) / 2 - B
    k = fe.stiffness(fe.wave_struts(xs, lambda x: lo, lambda x: hi, fe.amp_rule), lo, hi, depth)
    return k, (hi - lo) - 2 * fe.T


if __name__ == "__main__":
    v4.make_flex_left = make_flex_left_v5
    v4.cell_k = cell_k_v5
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "out_v5")
    sys.argv = [sys.argv[0], out]
    v4.main()
    a = os.path.join(out, "clamp_arm_v4_assembly.step")
    if os.path.exists(a):
        os.replace(a, os.path.join(out, "clamp_arm_v5_assembly.step"))
