#!/usr/bin/env python3
"""
Project Clamp v11 - v10's TR300 mechanics (rack-and-pinion gripper, twist-lock pivots, flex-clip swivel,
resin fits), redrawn in ONE pattern language:

  * S-curved diamonds (the silicone pads' motif) cut into every flat panel: links, head deck, cheeks, rails,
    jaw arms, base walls, floors, pedestal, cowl.
  * Crossing-spiral rosettes on round parts: the turntable ring gear and the grip pinion.
  * Full, broad silhouettes instead of thin struts: leaf-shaped links with a raised rim, one broad head deck,
    solid shield-shaped base walls and cheeks. 3 mm webs, 3.5 mm solid rims, rounded windows (TR300 is notch
    sensitive).

Every fit, pin, rail and clearance is v10's (see clamp_arm_v10.py).

    python clamp_arm_v11.py        # writes out_v11/ and print_kit/with_swivel, print_kit/no_swivel
"""
import math
import os
import sys

import numpy as np
from shapely.geometry import Polygon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm as v1  # noqa: E402
import clamp_arm_v2 as v2  # noqa: E402
import clamp_arm_v6 as v6  # noqa: E402
import clamp_arm_v9 as v9  # noqa: E402
import clamp_arm_v10 as V  # noqa: E402
import patterns as PT  # noqa: E402
from build123d import Plane  # noqa: E402
from clamp_arm import (ARM_L, CHEEK_Y, FLANGE_DX, FLANGE_DY, G1, G2, HEAD_PX, S2, SERVO_CX, SERVO_H, SERVO_L,  # noqa: E402
                       SERVO_W, SHAFT_FROM_END, box, circ, cyl_y, cyl_z, involute_gear, prism, sbox, smooth,
                       unary_union, xz_plate, yz_plate)
from clamp_arm_v10 import (BL_GEAR, CLR_SLIDE, CLR_SLIP, COWL_INNER, COWL_T, EAR_PILOT, GRIP_TOP, PIN_M, PIN_ZT,  # noqa: E402
                           RACK_BODY, RACK_Z, RAIL_HALF, RAIL_Y, bayonet_hole, bayonet_pin, spline_hub, tongue_poly,
                           xz_poly, yz_poly)

V.OUT = os.path.join(V.ROOT, "out_v11")
PITCH, WEB, RIM = 11.0, 3.0, 3.5
WALL_KEEP = None   # set in base_core


def diamond_holes(region, keep=None, cell=10.0, web=2.4, rim=2.6, round_r=1.6, seed=7, min_area=7.0, axis=None):
    """Drop-in for v10's voronoi_holes: every lightened area in v10 becomes S-curved diamonds."""
    return PT.s_diamond(region, keep, pitch=min(13.0, max(9.5, cell * 1.05)), web=max(web, WEB), rim=max(rim, 3.0),
                        round_r=1.8, axis=axis)


V.voronoi_holes = diamond_holes


def cut(poly, holes):
    return poly.difference(unary_union(holes)) if holes else poly


# ============================== LINKS: leaf bodies with a raised rim ==============================
def lens(L, rA, rB, wmid):
    xs = np.linspace(0, L, 241)
    hw = [0.72 * (rA + (rB - rA) * x / L) + (wmid - 0.72 * (rA + rB) / 2) * math.sin(math.pi * (x / L) ** 0.9) ** 1.3
          for x in xs]
    body = Polygon([(x, h) for x, h in zip(xs, hw)] + [(x, -h) for x, h in zip(reversed(xs), reversed(hw))])
    return smooth(unary_union([body, circ(0, 0, rA), circ(L, 0, rB)]), 10, 0)


def link_plate(L, rA, rB, wmid, web_y, rim_y, z0=0.0):
    """Leaf-shaped link: diamond field in the web, a 4 mm rim standing proud on the outer face."""
    out = lens(L, rA, rB, wmid)
    keep = unary_union([circ(0, 0, rA + 1.0), circ(L, 0, rB + 1.0)])
    web = cut(out, PT.s_diamond(out, keep, pitch=11.5, web=WEB, rim=4.0, axis=0.0, centre=(L * 0.48, 0)))
    rim = out.difference(out.buffer(-4.0))
    part = xz_poly(web, *web_y) + xz_poly(rim, *rim_y)
    return part if z0 == 0 else V.Pos(0, 0, z0) * part


def make_main_link():
    m = link_plate(ARM_L, 13.0, 10.0, 16.0, V.MAIN_WEB, (v1.MAIN_Y[0], V.MAIN_WEB[0] + 0.01))
    m = m + cyl_y(0, 0, 12.0, *v1.MAIN_Y) + cyl_y(ARM_L, 0, 9.0, *v1.MAIN_Y)
    m = spline_hub(m, (0, v1.MAIN_Y[1], 0), (0, 1, 0))
    m = m - cyl_y(0, 0, v9.SCREW_HEAD_D / 2 + 0.1, v1.MAIN_Y[0] - 1, v1.MAIN_Y[0] + 3)
    return m - bayonet_hole((ARM_L, -CHEEK_Y[1], 0), (0, -1, 0), 1.0 + (v1.MAIN_Y[1] - v1.MAIN_Y[0]) + 1)


def make_follower():
    f = link_plate(ARM_L, 10.5, 10.0, 13.0, V.FOLL_WEB, (V.FOLL_WEB[1] - 0.01, v1.FOLL_Y[1]), z0=S2[1])
    f = f + cyl_y(0, S2[1], 9.0, *v1.FOLL_Y) + cyl_y(ARM_L, S2[1], 9.0, *v1.FOLL_Y)
    f = f - bayonet_hole((ARM_L, CHEEK_Y[1], S2[1]), (0, 1, 0), 1.0 + (v1.FOLL_Y[1] - v1.FOLL_Y[0]) + 1)
    return f + bayonet_pin((0, v1.FOLL_Y[0], S2[1]), (0, -1, 0), CHEEK_Y[1] - CHEEK_Y[0])


# ============================== HEAD: one broad deck, shield cheeks, solid rails ==============================
def make_head():
    cy0, cy1 = CHEEK_Y
    xf = (RACK_BODY[0] + RACK_BODY[1]) / 2
    deck = smooth(unary_union([sbox(-36.0, -RAIL_Y, xf + RAIL_HALF, RAIL_Y), sbox(-61, -cy1 + 0.5, -34.0, cy1 - 0.5)]), 10, 7)
    keep = unary_union([sbox(-34.8, -14.8, 15.3, 14.8), COWL_INNER.buffer(4.0),
                        sbox(-xf - 2.5, -RAIL_Y, -xf + 2.5, RAIL_Y), sbox(xf - 2.5, -RAIL_Y, xf + 2.5, RAIL_Y),   # ties over the rail webs
                        sbox(-62, -cy1 - 1, -38, -cy0 + 1), sbox(-62, cy0 - 1, -38, cy1 + 1), sbox(-57, -cy1, -43, cy1)])
    deck = cut(deck, PT.s_diamond(deck, keep, pitch=10.5, web=WEB, rim=RIM, axis=0.0, centre=(-4.0, 0.0)))
    h = prism(deck, v1.DECK_Z0, v1.DECK_Z1, spline=False)
    shield = unary_union([circ(*G1, 10.5), circ(*G2, 10.5), sbox(-62, v1.DECK_Z0 - 4, -38, v1.DECK_Z1 - 0.5)]).convex_hull
    shield = smooth(shield, 0, 4).intersection(sbox(-80, -40, 0, v1.DECK_Z1 - 0.5))
    ckeep = unary_union([circ(*G1, 9.5), circ(*G2, 9.5), sbox(-80, v1.DECK_Z0 - 3.0, 0, 60)])
    shield = cut(shield, PT.s_diamond(shield, ckeep, pitch=10.0, web=WEB, rim=3.2, axis=90.0, centre=(HEAD_PX, 8.0)))
    for ya, yb in ((-cy1, -cy0), (cy0, cy1)):
        h = h + xz_plate(shield, ya, yb, fillet=0.8)
    for (cx, cz), r in ((G1, 5.5), (G2, 6.5)):                          # open-section cross ties (no resin traps)
        tie = unary_union([sbox(cx - r, cz - 1.6, cx + r, cz + 1.6), sbox(cx - 1.6, cz - r, cx + 1.6, cz + r), circ(cx, cz, 3.2)])
        h = h + xz_poly(smooth(tie, 0.8, 0), -cy0 - 0.5, cy0 + 0.5)
    zb = RACK_Z[1] + CLR_SLIDE
    for sgn in (1, -1):                                                 # rails: full 12 mm plates, diamond windows
        prof = sbox(-RAIL_Y, zb, RAIL_Y, v1.DECK_Z0 + 0.5)
        if sgn < 0:
            prof = prof.difference(sbox(-11.5, zb + 6.2, 11.5, v1.DECK_Z1 + 1))
        prof = smooth(prof, 4, 1.0)
        rk = sbox(-RAIL_Y - 1, zb - 1, RAIL_Y + 1, zb + 6.2)
        prof = cut(prof, PT.s_diamond(prof, rk, pitch=9.0, web=WEB, rim=2.8, axis=0.0, centre=(0.0, (zb + v1.DECK_Z0) / 2 + 3)))
        plate = yz_poly(prof, sgn * xf - RAIL_HALF, sgn * xf + RAIL_HALF)
        h = h + plate - xz_poly(tongue_poly(sgn * xf, CLR_SLIDE), -RAIL_Y - 1, RAIL_Y + 1)
    c = v1.CLR
    sx0 = -(SERVO_L - SHAFT_FROM_END) - c
    h = h - box(sx0, SHAFT_FROM_END + c, -SERVO_W / 2 - c, SERVO_W / 2 + c, v1.DECK_Z0 - 1, v1.DECK_Z1 + 1)
    for dx in (-FLANGE_DX / 2, FLANGE_DX / 2):
        for dy in (-FLANGE_DY / 2, FLANGE_DY / 2):
            h = h - cyl_z(SERVO_CX + dx, dy, EAR_PILOT / 2, v1.DECK_Z0 - 1, v1.DECK_Z1 + 1)
    groove = COWL_INNER.buffer(COWL_T + CLR_SLIP, quad_segs=24).difference(COWL_INNER.buffer(-CLR_SLIP, quad_segs=24))
    h = h - prism(groove, v1.DECK_Z1 - 2.0, v1.DECK_Z1 + 0.5, spline=False)
    h = h + bayonet_pin((HEAD_PX, -cy1, G1[1]), (0, -1, 0), v1.MAIN_Y[1] - v1.MAIN_Y[0])
    return h + bayonet_pin((HEAD_PX, cy1, G2[1]), (0, 1, 0), v1.FOLL_Y[1] - v1.FOLL_Y[0])


def make_cowl():
    from build123d import Axis
    z0, top = v1.DECK_Z1 - 2.0, GRIP_TOP + SERVO_H + 4.5
    outer = prism(COWL_INNER.buffer(COWL_T, quad_segs=24), z0, top, fillet=0)
    try:
        outer = outer.fillet(7.0, outer.edges().filter_by(Axis.Z, reverse=True).group_by(Axis.Z)[-1])
    except Exception:  # noqa: BLE001
        pass
    cav = prism(COWL_INNER, z0 - 1, top - 2.0, fillet=0)
    try:
        cav = cav.fillet(4.6, cav.edges().filter_by(Axis.Z, reverse=True).group_by(Axis.Z)[-1])
    except Exception:  # noqa: BLE001
        pass
    cowl = outer - cav
    side = sbox(-29.0, v1.DECK_Z1 + 2.5, 8.0, top - 8.5)               # straight side walls only
    holes = PT.s_diamond(side.buffer(2.5), None, pitch=8.5, web=2.6, rim=2.5, axis=90.0, round_r=1.4,
                         centre=(-10.5, (v1.DECK_Z1 + top) / 2 - 2))
    for p in holes:
        for q in PT._geoms(p.intersection(side)):
            if q.area > 6.0:
                cowl = cowl - xz_poly(q, -20, 20)
    return cowl - box(-60, -40, -4.5, 4.5, z0 - 1, v1.DECK_Z1 + 7)


# ============================== GRIPPER ==============================
def make_pinion():
    g = prism(involute_gear(PIN_M, PIN_ZT, 0, 0, 0.0, backlash=BL_GEAR), RACK_Z[0], RACK_Z[1], spline=False)
    ring = circ(0, 0, 12.0).difference(circ(0, 0, 7.2))             # 2.4 mm solid under the tooth roots
    for p in PT.rosette(ring, None, centre=(0, 0), arms=6, twist=1.0, r0=4.0, web=2.2, rim=0.9, round_r=0.9, min_area=2.0):
        g = g - prism(p, RACK_Z[0] - 1, RACK_Z[1] + 1, spline=False)
    g = spline_hub(g, (0, 0, RACK_Z[1]), (0, 0, 1))
    return g - cyl_z(0, 0, v9.SCREW_HEAD_D / 2, -1, 3.0)


def make_jaw_body_left():
    x_fa = v2.FA0[0]
    W = v6.W
    f = xz_plate(smooth(sbox(x_fa + 2, -10.0, v6.X_BLADE_TIP + 2, -0.5), 0, 3), W(-9), W(3), fillet=0.8)
    f = f + xz_plate(smooth(sbox(x_fa + 2, v6.RIG_Z0, v6.X_BLADE_TIP, -9.0), 0, 2), W(-6), W(0), fillet=0.6)
    f = f - v6._yz_groove(v6.X_PAD[0] + 1.0, v6.X_BLADE_TIP + 1.0, -6.0)
    for xc in (52.5, 62.5, 72.5, 82.5):                                # spine: a Warren row of diamond windows
        f = f - xz_poly(PT.rhombus(xc, -5.4, 7.6, 5.2, 0.7), W(-10), W(4))
    for k in range(11):
        xt = v6.X_PAD[0] + 1 + 4 * k
        f = f - box(xt - 0.3, xt + 0.3, W(-4 if k % 5 == 0 else 0), W(3.1), -1.1, 0)
    return f


def arm_profile(x0, x1, attach_x):
    """Solid upright web (the pattern lives in the broad flange)."""
    z0, z1 = V.ARM_Z
    xj = v2.FA0[0] + 2 + V.JAW_DX
    poly = unary_union([sbox(attach_x[0], z0, attach_x[1], 0.02), sbox(x0, z0, xj - 1.0, z1), sbox(xj - 3.0, -9.5, x1, z1)])
    return smooth(poly, 3, 1.0)


# ============================== BASE: shield walls with diamond fields ==============================
def base_core(turntable):
    fz0, fz1 = v2.FLOOR_Z
    xr0, xr1 = -52.0, 24.0
    y0, y1 = v1.PLATE_Y[0], CHEEK_Y[1]
    zk = sbox(-200, fz0 + 0.5, 200, 200) if turntable else sbox(-200, -200, 200, 200)
    band = sbox(xr0, fz0 + 1, xr1, fz0 + 6)
    floor_keep = sbox(-60, -80, 40, fz1 + 2.5)
    rear_keep = sbox(-60, -80, xr0 + 8.0, 40)
    plate = smooth(unary_union([smooth(sbox(-43, -18, 23, 18), 0, 10), circ(*S2, 10.5), band]).convex_hull, 0, 7).intersection(zk)
    pkeep = unary_union([sbox(-34.8, -14.8, 14.8, 14.8), circ(*S2, 11.0), floor_keep, rear_keep]
                        + [circ(SERVO_CX + dx, dz, 4.2) for dx in (-FLANGE_DX / 2, FLANGE_DX / 2) for dz in (-FLANGE_DY / 2, FLANGE_DY / 2)])
    plate = cut(plate, PT.s_diamond(plate, pkeep, pitch=11.5, web=WEB, rim=RIM, axis=90.0, centre=(-14.0, -37.0)))
    parts = [xz_plate(plate, *v1.PLATE_Y, fillet=1.0)]
    cheek = smooth(unary_union([circ(*S2, 10.5), band, circ(-46, -22, 5.0)]).convex_hull, 0, 7).intersection(zk)
    ckeep = unary_union([circ(*S2, 11.5), floor_keep, rear_keep])
    cheek = cut(cheek, PT.s_diamond(cheek, ckeep, pitch=11.5, web=WEB, rim=RIM, axis=90.0, centre=(-14.0, -37.0)))
    parts.append(xz_plate(cheek, *CHEEK_Y, fillet=1.0))
    rear = smooth(sbox(y0 + 0.5, fz0 + 1, y1 - 0.5, -16), 0, 3)
    rkeep = unary_union([sbox(-30, -100, y0 + 6.8, 100), sbox(CHEEK_Y[0] - 1.8, -100, 60, 100), sbox(-30, -100, 60, fz1 + 2.5)])
    rear = cut(rear, PT.s_diamond(rear, rkeep, pitch=11.0, web=WEB, rim=RIM, axis=90.0))
    parts.append(yz_plate(rear, xr0 + 0.5, xr0 + 6.5, fillet=1.0))
    if turntable:
        floor = smooth(unary_union([smooth(sbox(xr0 - 2, y0 - 2, xr1 + 2, y1 + 2), 0, 6), circ(*v2.YAW_XY, 32)]), 8, 2)
        floor = floor.difference(smooth(sbox(-40, 13, -4, 22), 0, 4)).intersection(sbox(-200, -200, 200, y1))
        parts.append(prism(floor.simplify(0.02), fz0, fz1, spline=False))
    else:
        floor = smooth(sbox(xr0 - 2, y0 - 2, xr1 + 2, y1 + 2), 0, 6).difference(smooth(sbox(-30, 4, 4, 16), 0, 5))
        floor = floor.intersection(sbox(-200, -200, 200, y1 + 0.3))      # no lip under the follower (it passes at y >= 32)
        parts.append(prism(floor, fz0, fz1, fillet=1.0))
    parts.append(cyl_y(S2[0], S2[1], 6.5, y0 + 0.5, y1 - 0.5))
    if turntable:
        parts.append(prism(involute_gear(v2.YAW_M, v2.RING_Z, *v2.YAW_XY, 90.0, backlash=v2.BL), v2.RING_Z0, fz0 + 0.5, spline=False))
    base = parts[0]
    for p in parts[1:]:
        base = base + p
    sx0 = -(SERVO_L - SHAFT_FROM_END) - v1.CLR
    base = base - box(sx0, SHAFT_FROM_END + v1.CLR, y0 - 1, y0 + 6, -SERVO_W / 2 - v1.CLR, SERVO_W / 2 + v1.CLR)
    for dx in (-FLANGE_DX / 2, FLANGE_DX / 2):
        for dz in (-FLANGE_DY / 2, FLANGE_DY / 2):
            base = base - cyl_y(SERVO_CX + dx, dz, v1.M3_FREE / 2, y0 - 1, y0 + 6)
    base = base - cyl_y(S2[0], S2[1], v1.M4_TAP / 2, y0 - 1, y1 + 1)
    if not turntable:
        for x in (-40.0, 14.0):
            for y in (-1.0, 21.0):
                base = base - cyl_z(x, y, v1.M3_FREE / 2, fz0 - 1, fz1 + 1)
    return base


def base_common(base):
    y0 = v1.PLATE_Y[0]
    for dx in (-FLANGE_DX / 2, FLANGE_DX / 2):
        for dz in (-FLANGE_DY / 2, FLANGE_DY / 2):
            base = base + cyl_y(SERVO_CX + dx, dz, 1.75, y0, y0 + 5) - cyl_y(SERVO_CX + dx, dz, EAR_PILOT / 2, y0 - 1, y0 + 6)
    base = base - bayonet_hole((S2[0], v1.FOLL_Y[0], S2[1]), (0, -1, 0), 1.0 + (CHEEK_Y[1] - CHEEK_Y[0]) + 0.6)
    return base - cyl_y(S2[0], S2[1], 3.0 + 1.4 + 0.9, CHEEK_Y[0] - 3.3, CHEEK_Y[0] + 0.01)


def wall_keep():
    return unary_union([sbox(-60, v1.PLATE_Y[0] - 3, 30, v1.PLATE_Y[1] + 2), sbox(-60, CHEEK_Y[0] - 2, 30, CHEEK_Y[1] + 3),
                        sbox(-53, -20, -44, 40)])


def make_base_fixed():
    return V.floor_lighten(base_common(base_core(False)), (-62.0, -56.0))


def make_base_turntable():
    b = base_common(base_core(True))
    yx, yy = v2.YAW_XY
    b = b + cyl_z(yx, yy, 4.4, -70.0, v2.FLOOR_Z[1]) - cyl_z(yx, yy, 6.2, -72.0, -70.0)
    post = cyl_z(yx, yy, V.POST_OD / 2, V.BORE_BOT - 3.0, V.POST_Z0 + 0.01) - cyl_z(yx, yy, V.POST_ID / 2, V.BORE_BOT - 4, V.POST_Z0 - 3)
    groove_lo = V.BORE_BOT - V.CLIP_T - V.CLIP_PLAY
    post = post - (cyl_z(yx, yy, V.POST_OD / 2 + 1, groove_lo, V.BORE_BOT + 0.5) - cyl_z(yx, yy, V.POST_OD / 2 - 1.2, groove_lo - 1, V.BORE_BOT + 1))
    b = b + post
    ring = circ(yx, yy, 25.6).difference(circ(yx, yy, 11.5))            # ring gear web: crossing-spiral rosette
    wk = wall_keep().buffer(1.0)
    for p in PT.rosette(ring, None, centre=(yx, yy), arms=8, twist=0.75, r0=6.5, web=3.2, rim=1.6, round_r=1.6, min_area=6.0):
        b = b - prism(p, -70.5, v2.FLOOR_Z[0] + 0.01, spline=False)
        for q in PT._geoms(p.difference(wk)):                             # through the floor where no wall stands
            if q.area > 6.0 and not q.buffer(-1.0).is_empty:
                b = b - prism(q.buffer(-0.3).buffer(0.3), v2.FLOOR_Z[0] - 0.5, v2.FLOOR_Z[1] + 0.5, spline=False)
    b = b - (cyl_z(yx, yy, 34.0, -71.0, -67.5) - cyl_z(yx, yy, 24.2, -72, -67))
    return V.floor_lighten(b, v2.FLOOR_Z, keep_extra=circ(yx, yy, 26.6), extra_region=circ(yx, yy, 30.0))


# ============================== wire into the v10 build ==============================
V.ARM_FL_D = (28.0, 16.0)          # broad wing-shaped jaw arms ...
V.ARM_ROOT_KEEP, V.ARM_JOIN_KEEP, V.ARM_FL_CELL = 0.5, 6.0, 10.0   # ... with a long diamond field
V.arm_profile = arm_profile
V.make_jaw_body_left = make_jaw_body_left
V.make_main_link = make_main_link
V.make_follower = make_follower
V.make_head = make_head
V.make_cowl = make_cowl
V.make_pinion = make_pinion
V.make_base_fixed = make_base_fixed
V.make_base_turntable = make_base_turntable

if __name__ == "__main__":
    V.main()
