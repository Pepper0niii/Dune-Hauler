#!/usr/bin/env python3
"""
Project Clamp v14 - v13 slimmed for its real job (lifting one water bottle) + a second, simple gripper.

Same mechanics as v13: parts bolt to the RDS3225 metal discs (M3, 8 holes on a 14 mm circle), forks on both discs
at the shoulder and the swivel, a level parallelogram, every passive pivot an M3 bolt through 2 x 623ZZ.

New:
  * Everything thinner and hollowed with one window language (S-curved diamonds) - arm, the small follower link,
    head, base, pedestal, claws. Fork plates 5 -> 3.5 mm, cups 3 -> 2 mm walls, cheeks 3 -> 2.5 mm, links are
    I-sections (rim + windowed web), floors 4 -> 3 mm with windows. Sized for a 0.56 kg bottle; the shoulder still
    survives a servo stall.
  * Two grippers on the same head and knuckles:
      silicone - v13's claws (pads + long fingers), lightened
      teeth    - a simple rigid clamp: two C-shaped toothed rings per claw that wrap a 65 mm bottle (about 240 deg
                 of wrap), teeth bite the label so the bottle can't slide down; the front ends meet to pinch small things.

    python clamp_arm_v14.py      # writes out_v14/ and print_kit/with_swivel, print_kit/no_swivel
"""
import json
import math
import os
import shutil
import sys
import time

import numpy as np
from shapely.geometry import Polygon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm_v2 as v2  # noqa: E402
import clamp_arm_v6 as v6  # noqa: E402
import clamp_arm_v8 as v8  # noqa: E402
import clamp_arm_v10 as V  # noqa: E402
import clamp_arm_v12 as W  # noqa: E402
import clamp_arm_v13 as Z  # noqa: E402
import patterns as PT  # noqa: E402
from build123d import Compound, Location, Plane, Pos, Rot, export_step, export_stl, mirror  # noqa: E402
from clamp_arm import box, circ, cyl_y, cyl_z, involute_gear, prism, rot_about_y, rot_about_z, sbox, smooth, unary_union, vol  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "out_v14")
xz_poly, yz_poly = V.xz_poly, V.yz_poly
disc_pattern, FACE, CUP_CLR = Z.disc_pattern, Z.FACE, Z.CUP_CLR
M3_FREE, M3_NUT_AF, BRG_D, BRG_W = Z.M3_FREE, Z.M3_NUT_AF, Z.BRG_D, Z.BRG_W
ARM_L, S1, S2, G1H, G2H = Z.ARM_L, Z.S1, Z.S2, Z.G1H, Z.G2H
PA, PB, GEAR_T, GRIP_C = Z.PA, Z.PB, Z.GEAR_T, Z.GRIP_C
head_origin, lift_servo_loc, grip_servo_loc = Z.head_origin, Z.lift_servo_loc, Z.grip_servo_loc

# ============================== SLIM SIZES ==============================
PLATE_T = 3.5            # fork plates on the discs (v13: 5)
CW = 2.0                 # servo cup walls (v13: 3)
BOSS_R, BOSS_W = 7.6, 14.0   # pivot boss around 2 x 623ZZ (2.5 mm wall)
CHEEK_T, PIV_GAP = 2.5, 0.2
CHEEK_Y = (BOSS_W / 2 + PIV_GAP, BOSS_W / 2 + PIV_GAP + CHEEK_T)       # 7.2 .. 9.7
WEB, RIM = 2.4, 2.4      # window webs / solid rims
FLOOR_Z = (-51.0, -48.0)
YAW_XY = (-28.0, 0.0)
YAW_C = FLOOR_Z[0] - FACE
YAW_BOT = YAW_C - FACE
PED_FLOOR = (YAW_BOT - 3.5 - 1.0 - 3.0, YAW_BOT - 3.5 - 1.0)

# teeth gripper (head frame, claws at phi = 0 wrap a 65 mm bottle centred at (XB, 0))
XB, RB = 55.0, 32.5
TOOTH_H, TOOTH_P, BAND = 1.3, 3.2, 3.8
RING_Z = ((-3.0, 3.0), (-34.0, -28.0))
ARC = (206.0, 334.0)                                # left claw arc, deg about the bottle centre
TIP_T = (XB + RB * math.cos(math.radians(ARC[1])), RB * math.sin(math.radians(ARC[1])))
PHI_T = (-20.0, 9.7)


def yaw_servo_loc():
    return Plane(origin=(YAW_XY[0], YAW_XY[1], YAW_C), x_dir=(1, 0, 0), z_dir=(0, 0, 1)).location


def win(region, keep, pitch, rim=RIM, axis=None, centre=None, min_area=None):
    """The one window language: a few S-curved diamonds."""
    return PT.s_diamond(region, keep, pitch=pitch, web=WEB, rim=rim, angle=60.0, amp=0.06, round_r=1.8,
                        min_area=(0.28 * pitch * pitch) if min_area is None else min_area, axis=axis, centre=centre)


def cut(poly, holes):
    return poly.difference(unary_union(holes)) if holes else poly


def i_link_xz(outline, keep, pitch, rim_t, web_t, axis=0.0, centre=None):
    """A link as an I-section: a solid rim band (rim_t thick) around a windowed web (web_t thick), both centred on y = 0."""
    band = outline.difference(outline.buffer(-RIM))
    web = cut(outline, win(outline, keep, pitch, rim=RIM + 0.2, axis=axis, centre=centre))
    return xz_poly(band, -rim_t / 2, rim_t / 2) + xz_poly(web, -web_t / 2, web_t / 2)


def bearing_boss_y(c):
    x, z = c
    b = cyl_y(x, z, BOSS_R, -BOSS_W / 2, BOSS_W / 2)
    b = b - cyl_y(x, z, BRG_D / 2, -BOSS_W / 2 - 1, -BOSS_W / 2 + BRG_W) - cyl_y(x, z, BRG_D / 2, BOSS_W / 2 - BRG_W, BOSS_W / 2 + 1)
    return b - cyl_y(x, z, 2.8, -BOSS_W, BOSS_W)


def clevis_holes(part, c):
    x, z = c
    for sg in (1, -1):
        part = part + cyl_y(x, z, 2.7, *sorted((sg * CHEEK_Y[0], sg * (CHEEK_Y[0] - PIV_GAP))))
    return part - cyl_y(x, z, M3_FREE / 2, -CHEEK_Y[1] - 1, CHEEK_Y[1] + 1)


def windowed_cup(x0, x1, inner_lo, inner_hi, axis, set_screw):
    """Thin cup around a servo's far end. inner_lo/hi: (a, b) box corners of the cavity in the two cross axes.
    axis 'y': cross axes are (y, z) - the case length runs along x. Windows in all four walls; end wall at x0."""
    (a0, b0), (a1, b1) = inner_lo, inner_hi
    outer = box(x0 - CW, x1, a0 - CW, a1 + CW, b0 - CW, b1 + CW)
    cup = outer - box(x0, x1 + 1, a0, a1, b0, b1)
    keep = [sbox(set_screw[0] - 5.5, set_screw[1] - 5.5, set_screw[0] + 5.5, set_screw[1] + 5.5)] if set_screw else []
    # side walls (normal = first cross axis) and top/bottom walls (normal = second cross axis)
    wall_xb = smooth(sbox(x0, b0, x1, b1), 0, 1)
    for w in win(wall_xb, unary_union(keep) if keep and set_screw[2] == "a" else None, pitch=9.0, rim=2.2, axis=90.0):
        cup = cup - xz_poly(w, a0 - CW - 1, a1 + CW + 1)
    wall_xa = smooth(sbox(x0, a0, x1, a1), 0, 1)
    for w in win(wall_xa, unary_union(keep) if keep and set_screw[2] == "b" else None, pitch=9.0, rim=2.2, axis=0.0):
        cup = cup - prism(w, b0 - CW - 1, b1 + CW + 1, spline=False)
    return cup


# ============================== ARM ==============================
def make_arm():
    pad = smooth(unary_union([circ(*S1, 12.0), sbox(10.0, -9.0, 24.0, 9.0)]).convex_hull, 0, 3).difference(disc_pattern(*S1))
    a = None
    for sg in (1, -1):
        p = xz_poly(pad, *sorted((sg * FACE, sg * (FACE + PLATE_T))))
        a = p if a is None else a + p
    a = a + box(16.0, 24.0, -FACE - PLATE_T, FACE + PLATE_T, -9.0, 9.0) - box(15.0, 25.0, -FACE + 1.0, FACE - 1.0, -6.6, 6.6)   # open tube
    beam = smooth(unary_union([Polygon([(20, -9.0), (ARM_L - 5, -6.5), (ARM_L - 5, 6.5), (20, 9.0)]), circ(ARM_L, 0, BOSS_R)]), 6, 0)
    a = a + i_link_xz(beam, unary_union([circ(ARM_L, 0, 10.5), sbox(0, -20, 26, 20)]), pitch=11.0, rim_t=5.0, web_t=2.4, centre=(60.0, 0))
    return a + bearing_boss_y((ARM_L, 0.0))


def make_follower():
    bar = smooth(sbox(S2[0], S2[1] - 5.5, ARM_L, S2[1] + 5.5), 0, 4)
    bar = unary_union([bar, circ(*S2, BOSS_R), circ(ARM_L, S2[1], BOSS_R)])
    f = i_link_xz(bar, unary_union([circ(*S2, 10.0), circ(ARM_L, S2[1], 10.0)]), pitch=8.0, rim_t=4.0, web_t=2.0, centre=(50.0, S2[1]))
    for c in (S2, (ARM_L, S2[1])):
        f = f + bearing_boss_y(c)
    return f


# ============================== HEAD ==============================
def make_head():
    c = CUP_CLR
    yb0, yb1 = PA[1] - 10 - c, PA[1] + 10 + c
    zb0, zb1 = GRIP_C - 20 - c, GRIP_C + 20 + c
    h = windowed_cup(-30.2, -17.0, (yb0, zb0), (yb1, zb1), "y", (-23.5, GRIP_C, "a"))
    h = h + cyl_y(-23.5, GRIP_C, 4.2, yb0 - 5.6, yb0 - CW + 0.01)
    h = h - cyl_y(-23.5, GRIP_C, M3_FREE / 2, yb0 - 6, yb0 + 0.5) - box(-23.5 - M3_NUT_AF / 2, -23.5 + M3_NUT_AF / 2, yb0 - 4.9, yb0 - 2.3, GRIP_C - 3.3, GRIP_C + 8)
    cheek = smooth(unary_union([circ(*G1H, BOSS_R + 0.5), circ(*G2H, BOSS_R + 0.5), sbox(G1H[0], G2H[1] - 5, -30.2, G1H[1] + 5)]), 6, 2)
    cheek = cut(cheek, win(cheek, unary_union([circ(*G1H, 10.5), circ(*G2H, 10.5), sbox(-34, -50, 0, 60)]), pitch=10.0, axis=90.0))
    for sg in (1, -1):
        h = h + xz_poly(cheek, *sorted((sg * CHEEK_Y[0], sg * CHEEK_Y[1])))
    for g in (G1H, G2H):
        h = clevis_holes(h, g)
    cross = smooth(sbox(yb0 - CW, zb0 - CW, CHEEK_Y[1], zb1 + CW), 0, 2)
    cross = cut(cross, win(cross, unary_union([sbox(-50, zb0 - 5, -1.0, zb1 + 5), sbox(2, 30, 20, 42)]), pitch=9.0, rim=2.2, axis=90.0))
    h = h + yz_poly(cross, -34.7, -31.5)
    shelf = smooth(unary_union([sbox(-34.7, yb1, 5.0, PB[1] + 6.0), circ(PB[0], PB[1], 7.0)]), 0, 4)
    shelf = cut(shelf, win(shelf, circ(PB[0], PB[1], 9.0), pitch=9.0, rim=2.2, axis=0.0))
    h = h + prism(shelf, 35.5, 39.5, spline=False)
    h = h + cyl_z(PB[0], PB[1], 5.5, GEAR_T + PIV_GAP, 39.5) + cyl_z(PB[0], PB[1], 2.7, GEAR_T, GEAR_T + PIV_GAP + 0.01)
    h = h - cyl_z(PB[0], PB[1], M3_FREE / 2, GEAR_T - 1, 24.0)
    return h - box(PB[0] - M3_NUT_AF / 2, PB[0] + 8, PB[1] - M3_NUT_AF / 2, PB[1] + M3_NUT_AF / 2, 14.0, 16.8)


# ============================== CLAWS ==============================
ROOT_R = W.GEAR_M * W.GEAR_Z / 2 - 1.25 * W.GEAR_M - 0.05


def knuckle(side_teeth_left=True):
    """Toothed knuckle of the LEFT claw at PA (z 0..8) - the gear sector plus its root disc."""
    gear = involute_gear(W.GEAR_M, W.GEAR_Z, PA[0], PA[1], 90.0, backlash=W.GEAR_BL)
    teeth = gear.intersection(W.sector(PA, 30, 90 - 58, 90 + 58)).union(circ(PA[0], PA[1], ROOT_R))
    return prism(teeth, 0, GEAR_T, spline=False)


def finish_claw(k, side):
    """Left: disc bolt pattern. Right: mirror, re-phase the teeth, 2 x 623ZZ pocket."""
    if side < 0:
        for g in PT._geoms(disc_pattern(*PA)):
            r = math.sqrt(g.area / math.pi)
            cx, cy = g.centroid.x, g.centroid.y
            if r > 2.0:
                k = k - cyl_z(cx, cy, Z.DISC_SCREW_HEAD, GEAR_T - 3.0, GEAR_T + 1)
            else:
                k = k - cyl_z(cx, cy, M3_FREE / 2, -6, GEAR_T + 1) - cyl_z(cx, cy, Z.M3_HEAD_R + 0.2, -6, 1.0)
        return k
    k = mirror(k, about=Plane.XZ)
    gear_b = involute_gear(W.GEAR_M, W.GEAR_Z, PB[0], PB[1], -90.0 + 180.0 / W.GEAR_Z, backlash=W.GEAR_BL)
    teeth_b = gear_b.intersection(W.sector(PB, 30, -90 - 58, -90 + 58)).union(circ(PB[0], PB[1], ROOT_R))
    old = W.sector(PB, 30, -90 - 60, -90 + 60).difference(circ(PB[0], PB[1], ROOT_R))
    k = k - prism(old, -0.01, GEAR_T + 0.01, spline=False) + prism(teeth_b.intersection(old.buffer(0.5)), 0, GEAR_T, spline=False)
    k = k - cyl_z(PB[0], PB[1], BRG_D / 2, 0.0, GEAR_T + 1)
    return k - cyl_z(PB[0], PB[1], 4.6, -6, 0.01)


def jaw_body_left_slim():
    """v6 jaw body (spine + blade the silicone slides onto) with a Warren row of diamond windows in the spine."""
    x_fa = v2.FA0[0]
    Wf = v6.W
    f = Z.v1.xz_plate(smooth(sbox(x_fa + 2, -10.0, v6.X_BLADE_TIP + 2, -0.5), 0, 3), Wf(-9), Wf(3), fillet=0.8)
    f = f + Z.v1.xz_plate(smooth(sbox(x_fa + 2, v6.RIG_Z0, v6.X_BLADE_TIP, -9.0), 0, 2), Wf(-6), Wf(0), fillet=0.6)
    f = f - v6._yz_groove(v6.X_PAD[0] + 1.0, v6.X_BLADE_TIP + 1.0, -6.0)
    for xc in (51.5, 60.5, 69.5, 78.5, 87.0):
        f = f - xz_poly(PT.rhombus(xc, -5.3, 7.0, 5.4, 0.6), Wf(-10), Wf(4))
    for kk in range(11):
        xt = v6.X_PAD[0] + 1 + 4 * kk
        f = f - box(xt - 0.3, xt + 0.3, Wf(-4 if kk % 5 == 0 else 0), Wf(3.1), -1.1, 0)
    return f


def make_claw_silicone(side):
    k = knuckle()
    plan = W.claw_plan_left()
    k = k + prism(plan, -3.0, 3.0, spline=False)
    for w in PT.s_diamond(plan, unary_union([circ(PA[0], PA[1], 12.5), sbox(v2.FA0[0] + W.JDX - 4, -80, 200, 0)]),
                          pitch=9.5, web=2.4, rim=2.4, angle=60, amp=0.06, round_r=1.6, min_area=14):
        k = k - prism(w, -4, 4, spline=False)
    k = k + Pos(W.JDX, W.JDY, 0) * jaw_body_left_slim()
    return finish_claw(k, side)


def toothed_band(r_tip, r_out, a0, a1):
    """Annular band about the bottle centre, inner edge a row of teeth (tips at r_tip)."""
    n = int((math.radians(a1 - a0) * r_tip) / TOOTH_P)
    pts = []
    for i in range(n * 2 + 1):
        a = math.radians(a0 + (a1 - a0) * i / (2 * n))
        r = r_tip if i % 2 else r_tip + TOOTH_H
        pts.append((XB + r * math.cos(a), r * math.sin(a)))
    outer = [(XB + r_out * math.cos(math.radians(a)), r_out * math.sin(math.radians(a))) for a in np.linspace(a1, a0, 60)]
    return Polygon(pts + outer).buffer(0)


def make_claw_teeth(side):
    """Simple rigid bottle clamp: two toothed C-rings joined by ribs, swept back to the knuckle."""
    k = knuckle()
    ring = toothed_band(RB, RB + TOOTH_H + BAND, *ARC)
    a_back = math.radians(ARC[0] + 14)
    back = (XB + (RB + 3) * math.cos(a_back), (RB + 3) * math.sin(a_back))
    arm = []
    for t in np.linspace(0, 1, 40):
        x = PA[0] + (back[0] - PA[0]) * t
        y = PA[1] + (back[1] - PA[1]) * t - 6.0 * math.sin(math.pi * t)
        arm.append((x, y, 6.5 - 1.5 * t))
    arm_poly = Polygon([(x, y + w) for x, y, w in arm] + [(x, y - w) for x, y, w in reversed(arm)])
    plan = smooth(unary_union([arm_poly, circ(PA[0], PA[1], 9.0)]), 4, 1)
    for w in PT.s_diamond(plan, unary_union([circ(PA[0], PA[1], 12.5), circ(*back, 6.0)]), pitch=8.0, web=2.4, rim=2.2,
                          angle=60, amp=0.06, round_r=1.4, min_area=8):
        plan = plan.difference(w)
    k = k + prism(plan, -3.0, 3.0, spline=False)
    for z0, z1 in RING_Z:
        k = k + prism(ring, z0, z1, spline=False)
    for a in (ARC[0] + 8, (ARC[0] + ARC[1]) / 2, ARC[1] - 6):      # three ribs outside the teeth
        ar = math.radians(a)
        rib = Polygon([(XB + rr * math.cos(ar + dd), rr * math.sin(ar + dd)) for rr, dd in
                       ((RB + TOOTH_H + 0.6, -0.07), (RB + TOOTH_H + BAND, -0.07), (RB + TOOTH_H + BAND, 0.07), (RB + TOOTH_H + 0.6, 0.07))])
        k = k + prism(rib, RING_Z[1][1] - 0.5, RING_Z[0][0] + 0.5, spline=False)
    tip = toothed_band(RB, RB + TOOTH_H + BAND, ARC[1] - 9, ARC[1])     # pinch pad at the front end, full height
    k = k + prism(tip, RING_Z[1][0], RING_Z[0][1], spline=False)
    return finish_claw(k, side)


def tip_gap_teeth(phi):
    return -2 * W.pad_y(phi, TIP_T)


# ============================== BASE + PEDESTAL ==============================
def make_base(swivel):
    c = CUP_CLR
    b = windowed_cup(-30.2, -17.0, (-20 - c, -10 - c), (20 + c, 10 + c), "y", (-23.5, 0.0, "b"))
    b = b + cyl_z(-23.5, 0.0, 4.2, 10 + c + CW - 0.01, 10 + c + 5.6)
    b = b - cyl_z(-23.5, 0.0, M3_FREE / 2, 10 + c - 0.5, 10 + c + 6) - box(-23.5 - M3_NUT_AF / 2, -15.5, -M3_NUT_AF / 2, M3_NUT_AF / 2, 10 + c + 2.3, 10 + c + 4.9)
    cheek = smooth(unary_union([circ(*S2, BOSS_R + 0.5), sbox(-32.2, FLOOR_Z[1] - 0.5, -9.0, -10.6), sbox(-12.0, S2[1] - 5, 0.0, -10.6)]), 6, 2)
    cheek = cut(cheek, win(cheek, unary_union([circ(*S2, 10.5), sbox(-50, -80, 20, FLOOR_Z[1] + 2.5), sbox(-50, -14, 20, 0)]), pitch=10.0, axis=90.0))
    for sg in (1, -1):
        b = b + xz_poly(cheek, *sorted((sg * CHEEK_Y[0], sg * CHEEK_Y[1])))
    b = clevis_holes(b, S2)
    yx, yy = YAW_XY
    floor = smooth(sbox(-34.0, -23.0, -9.0, 23.0), 0, 6)
    holes = [(-29.0, -18.0), (-29.0, 18.0), (-14.0, -18.0), (-14.0, 18.0)]
    fkeep = unary_union([sbox(-60, -CHEEK_Y[1] - 1.5, 20, CHEEK_Y[1] + 1.5)] + ([circ(yx, yy, 11.0)] if swivel else [circ(x, y, 4.5) for x, y in holes]))
    floor = cut(floor, win(floor, fkeep, pitch=10.0, axis=0.0, centre=(-21.5, 0)))
    floor = floor.difference(disc_pattern(yx, yy)) if swivel else floor.difference(unary_union([circ(x, y, M3_FREE / 2) for x, y in holes]))
    b = b + prism(floor, *FLOOR_Z, spline=False)
    back = smooth(sbox(-20 - c - CW, FLOOR_Z[1] - 0.5, 20 + c + CW, -10 - c - CW + 0.1), 0, 2)
    back = cut(back, win(back, unary_union([sbox(-60, -80, 60, FLOOR_Z[1] + 2.5), sbox(-CHEEK_Y[1] - 1, -80, CHEEK_Y[1] + 1, 0)]), pitch=9.0, rim=2.2, axis=90.0))
    b = b + yz_poly(back, -32.2, -30.2)
    if swivel:
        b = b - cyl_z(yx, yy, Z.DISC_SCREW_HEAD, FLOOR_Z[0] - 1, FLOOR_Z[0] + 2.0)
        web = smooth(sbox(yy - 8.0, YAW_BOT - 3.5, yy + 8.0, FLOOR_Z[0] + 0.5), 0, 3)
        web = cut(web, win(web, None, pitch=9.0, rim=2.4, axis=90.0))
        b = b + yz_poly(web, yx + 16.0, yx + 19.5)
        arm = smooth(unary_union([circ(yx, yy, 12.0), sbox(yx, yy - 8.0, yx + 19.5, yy + 8.0)]), 0, 2).difference(disc_pattern(yx, yy))
        b = b + prism(arm, YAW_BOT - 3.5, YAW_BOT, spline=False)
        b = b - cyl_z(yx, yy, Z.DISC_SCREW_HEAD, YAW_BOT - 2.0, YAW_BOT + 1)
    return b


def make_pedestal():
    c = CUP_CLR
    yx, yy = YAW_XY
    y0, y1 = yy - 10 - c, yy + 10 + c
    z0, z1 = YAW_C - 20 - c, YAW_C + 20 + c
    p = windowed_cup(yx - 30.2, yx - 17.0, (y0, z0), (y1, z1), "y", (yx - 23.5, YAW_C, "a"))
    p = p + cyl_y(yx - 23.5, YAW_C, 4.2, y1 + CW - 0.01, y1 + 5.6)
    p = p - cyl_y(yx - 23.5, YAW_C, M3_FREE / 2, y1 - 0.5, y1 + 6) - box(yx - 23.5 - M3_NUT_AF / 2, yx - 23.5 + M3_NUT_AF / 2, y1 + 2.3, y1 + 4.9, YAW_C - 3.3, YAW_C + 10)
    leg = smooth(sbox(yx - 32.2, PED_FLOOR[1] - 0.5, yx - 17.0, z0 - CW + 0.1), 0, 2)
    for sg in (1, -1):                                                  # two thin legs instead of a block
        ya = yy + sg * (10 + c)
        p = p + xz_poly(leg, *sorted((ya, ya + sg * CW)))
    floor = smooth(sbox(yx - 42.0, yy - 28.0, yx + 24.0, yy + 28.0), 0, 8)
    holes = [(yx - 36.0, yy - 22.0), (yx - 36.0, yy + 22.0), (yx + 18.0, yy - 22.0), (yx + 18.0, yy + 22.0)]
    fkeep = unary_union([circ(x, y, 5.0) for x, y in holes] + [sbox(yx - 34, y0 - 3, yx - 15, y1 + 3)])
    floor = cut(floor, win(floor, fkeep, pitch=12.0, rim=3.0, axis=0.0, centre=(yx, yy)))
    p = p + prism(floor, *PED_FLOOR, spline=False)
    for x, y in holes:
        p = p - cyl_z(x, y, M3_FREE / 2, PED_FLOOR[0] - 1, PED_FLOOR[1] + 1)
    return p


def make_fit_test():
    """Disc fork gauge (sits on both discs of a real servo) + three 623ZZ pockets. Thin, like the parts."""
    g = None
    pad = circ(0, 0, 11.0).difference(disc_pattern(0, 0))
    for sg in (1, -1):
        p = xz_poly(pad, *sorted((sg * FACE, sg * (FACE + 2.5))))
        g = p if g is None else g + p
    g = g + box(8.0, 13.0, -FACE - 2.5, FACE + 2.5, -3.5, 3.5)
    for k, d in enumerate((10.05, 10.15, 10.25)):
        g = g + cyl_y(22.0 + 12 * k, 0, 6.6, -2.25, 2.25) - cyl_y(22.0 + 12 * k, 0, d / 2, -3, 3)
        for n in range(k + 1):
            g = g - box(19.5 + 12 * k + 1.6 * n, 20.0 + 12 * k + 1.6 * n, -3, 3, 5.3, 7.0)
    return g + box(13.0, 46.0, -1.75, 1.75, -2.5, 2.5)


# ============================== ASSEMBLY + CHECKS ==============================
def head_group(P, phi, option):
    jl, jr = ("jaw_l", "jaw_r") if option == "silicone" else ("jaw_l_t", "jaw_r_t")
    g = {"head": P["head"], "grip_servo": grip_servo_loc() * P["servo"],
         "jaw_l": rot_about_z(*PA, phi) * P[jl], "jaw_r": rot_about_z(*PB, -phi) * P[jr]}
    if option == "silicone":
        g["flex_l"] = rot_about_z(*PA, phi) * P["flex_l"]
        g["flex_r"] = rot_about_z(*PB, -phi) * P["flex_r"]
    return g


def arm_pose(P, theta, phi, option):
    ho = Pos(*head_origin(theta))
    parts = {"arm": rot_about_y(*S1, theta) * P["arm"], "follower": rot_about_y(*S2, theta) * P["follower"]}
    for n, s in head_group(P, phi, option).items():
        parts[n] = ho * s
    return parts


OPTIONS = {"silicone": (W.PHI_RANGE, (W.PHI_RANGE[0], -6.0, 0.0, 7.0, W.PHI_RANGE[1])),
           "teeth": (PHI_T, (PHI_T[0], -10.0, 0.0, 5.0, PHI_T[1]))}


_P = {}


def _shapes_for(kind, opt, param):
    """Rebuild the posed shapes for one check (cheap transforms of the parts held by the forked worker)."""
    P = _P
    lift_srv = lift_servo_loc() * P["servo"]
    yaw_srv = yaw_servo_loc() * P["servo"]
    if kind == "grip":
        g = head_group(P, param, opt)
        from build123d import Cylinder
        cx = W.PAD_MID[0] if opt == "silicone" else XB
        g["bottle"] = Pos(cx, 0, -60) * Cylinder(32.5 - 0.6, 120)
        return g
    if kind == "lift":
        th, base_key = param
        mv = arm_pose(P, th, OPTIONS[opt][0][0], opt)
        mv.update({base_key: P[base_key], "lift_servo": lift_srv})
        if base_key == "base":
            mv.update({"pedestal": P["pedestal"], "yaw_servo": yaw_srv})
        return mv
    if kind == "yaw":
        R = rot_about_z(*YAW_XY, param)
        mv = {"base": R * P["base"], "lift_servo": R * lift_srv, "pedestal": P["pedestal"], "yaw_servo": yaw_srv}
        for n, sh in arm_pose(P, -45.0, OPTIONS[opt][0][0], opt).items():
            mv[n] = R * sh
        return mv
    return {"base": P["base"], "base_fixed": P["base_fixed"], "pedestal": P["pedestal"], "lift_servo": lift_srv, "yaw_servo": yaw_srv}


def _check(task):
    kind, opt, param, pairs = task
    sh = _shapes_for(kind, opt, param)
    out = []
    for a, b in pairs:
        rec = {"kind": kind, "opt": opt, "param": param, "a": a, "b": b, "mm3": round(vol(sh[a], sh[b]), 2)}
        out.append(rec)
    return out


def check_tasks():
    tasks = []
    for opt, (rng, phis) in OPTIONS.items():
        for phi in phis:
            names = ["head", "grip_servo", "jaw_l", "jaw_r"] + (["flex_l", "flex_r"] if opt == "silicone" else [])
            pairs = []
            for i in range(len(names)):
                for j in range(i + 1, len(names)):
                    a, b = names[i], names[j]
                    if {a, b} == {"flex_l", "flex_r"} and phi >= rng[1] - 0.5:
                        continue
                    if opt == "teeth" and {a, b} == {"jaw_l", "jaw_r"} and phi >= rng[1] - 0.5:
                        continue
                    pairs.append((a, b))
            if phi == 0.0:
                pairs += [("bottle", n) for n in ("head", "grip_servo", "jaw_l", "jaw_r")]
            tasks.append(("grip", opt, phi, pairs))
        moving = ["arm", "follower", "head", "grip_servo", "jaw_l", "jaw_r"] + (["flex_l", "flex_r"] if opt == "silicone" else [])
        for th in (-45.0, -35.0, 0.0, 25.0, 45.0):
            for base_key in ("base", "base_fixed"):
                pairs = []
                if base_key == "base":
                    for i in range(len(moving)):
                        for j in range(i + 1, len(moving)):
                            if moving[i] in ("arm", "follower") or moving[j] in ("arm", "follower"):
                                pairs.append((moving[i], moving[j]))
                fixed = [base_key, "lift_servo"] + (["pedestal", "yaw_servo"] if base_key == "base" else [])
                pairs += [(f, m) for f in fixed for m in moving]
                tasks.append(("lift", opt, (th, base_key), pairs))
        for yaw in (-90.0, 0.0, 90.0):
            tasks.append(("yaw", opt, yaw, [(f, m) for f in ("pedestal", "yaw_servo") for m in ["base", "lift_servo"] + moving]))
    tasks.append(("static", "-", 0, [("base", "lift_servo"), ("base_fixed", "lift_servo"), ("pedestal", "yaw_servo"), ("base", "pedestal"), ("base", "yaw_servo")]))
    return tasks


CHECK_DIR = os.path.join(OUT, "_check_parts")


def _load_parts(d):
    """Worker initializer: load the parts from BREP files (a fresh process, so no forked CAD-kernel threads)."""
    import glob as _g
    from build123d import import_brep
    for fp in _g.glob(os.path.join(d, "*.brep")):
        _P[os.path.splitext(os.path.basename(fp))[0]] = import_brep(fp)


def run_checks(P):
    """All collision checks in 3 spawned workers that restart every few tasks (CAD booleans leak memory)."""
    import multiprocessing as mp
    from build123d import export_brep
    os.makedirs(CHECK_DIR, exist_ok=True)
    for n, sh in P.items():
        export_brep(sh, os.path.join(CHECK_DIR, f"{n}.brep"))
    ctx = mp.get_context("spawn")
    rep = {"grip": [], "lift": [], "yaw": []}
    with ctx.Pool(3, initializer=_load_parts, initargs=(CHECK_DIR,), maxtasksperchild=6) as pool:
        for res in pool.imap_unordered(_check, check_tasks()):
            for r in res:
                rep["lift" if r["kind"] == "static" else r["kind"]].append(r)
    shutil.rmtree(CHECK_DIR, ignore_errors=True)
    lift_srv = lift_servo_loc() * P["servo"]
    rep["disc_contact"] = {"arm_vs_lift_servo": round(vol(P["arm"], lift_srv), 2), "base_vs_yaw_servo": round(vol(P["base"], yaw_servo_loc() * P["servo"]), 2),
                           "jaw_l_vs_grip_servo": round(vol(P["jaw_l"], grip_servo_loc() * P["servo"]), 2),
                           "jaw_l_t_vs_grip_servo": round(vol(P["jaw_l_t"], grip_servo_loc() * P["servo"]), 2)}
    return rep


def stress_report():
    """Rough TR300 checks (60 MPa tensile): bottle load x 3, and the shoulder at a servo stall."""
    bottle_N = 0.56 * 9.81 * 3.0
    reach = ARM_L - G1H[0] + XB                         # lever from S1 to the bottle at the level pose
    # arm beam I-section near the root: rim 5 x 2.4 top + bottom, web 2.4, height 18
    h, b_rim, t_rim, t_web = 18.0, 5.0, RIM, 2.4
    I = 2 * (b_rim * t_rim ** 3 / 12 + b_rim * t_rim * (h / 2 - t_rim / 2) ** 2) + t_web * (h - 2 * t_rim) ** 3 / 12
    sig_beam = bottle_N * (ARM_L - 26) * (h / 2) / I     # the parallelogram shares the head moment; this is conservative
    stall_Nmm = 2500.0                                  # 25 kg*cm
    plate_I = 2 * PLATE_T * 18.0 ** 3 / 12              # two fork plates near the disc, 18 mm deep
    sig_fork = stall_Nmm * 9.0 / plate_I
    foll_N = 0.56 * 9.81 * 3.0 * (reach - ARM_L) / 40.0
    return {"bottle_x3_N": round(bottle_N, 1), "arm_beam_MPa": round(sig_beam, 1), "fork_at_stall_MPa": round(sig_fork, 1),
            "follower_axial_N": round(foll_N, 1), "follower_stress_MPa": round(foll_N / (2 * RIM * 4.0 + 6.0 * 2.0), 2)}


def main():
    os.makedirs(os.path.join(OUT, "viewer"), exist_ok=True)
    t0 = time.time()
    P = {}
    for name, fn in (("servo", Z.servo_dual), ("arm", make_arm), ("follower", make_follower), ("head", make_head),
                     ("jaw_l", lambda: make_claw_silicone(-1)), ("jaw_r", lambda: make_claw_silicone(1)),
                     ("jaw_l_t", lambda: make_claw_teeth(-1)), ("jaw_r_t", lambda: make_claw_teeth(1)),
                     ("base", lambda: make_base(True)), ("base_fixed", lambda: make_base(False)), ("pedestal", make_pedestal),
                     ("fit_test", make_fit_test)):
        P[name] = fn()
        print(f"built {name:12s} vol={P[name].volume/1000:6.2f} cm3 valid={P[name].is_valid} solids={len(P[name].solids())} t={time.time()-t0:5.1f}s", flush=True)
    P["flex_l"] = W.flex_left()
    P["flex_r"] = mirror(P["flex_l"], about=Plane.XZ)
    fit = (vol(P["jaw_l"], P["flex_l"]), vol(P["jaw_r"], P["flex_r"]))
    rep = run_checks(P)
    allc = rep["grip"] + rep["lift"] + rep["yaw"]
    rep["collisions"] = [r for r in allc if not (r["mm3"] < 1.0)]
    print(f"checks: {len(allc)} pairs, {len(rep['collisions'])} with overlap >1 mm3, flex fit {fit[0]:.2f}/{fit[1]:.2f}, disc contact {rep['disc_contact']}  t={time.time()-t0:5.1f}s")
    for r in rep["collisions"]:
        print("   OVERLAP", r)

    rho = V.TR300["density"] * 1e-3
    keys = ("arm", "follower", "head", "jaw_l", "jaw_r", "jaw_l_t", "jaw_r_t", "base", "base_fixed", "pedestal", "fit_test", "flex_l")
    vols = {k: round(P[k].volume / 1000, 2) for k in keys}
    v13 = {"arm": 27.07, "follower": 11.0, "head": 30.17, "jaw_l": 21.83, "jaw_r": 22.67, "base": 30.12, "base_fixed": 24.43, "pedestal": 25.21}
    common = vols["arm"] + vols["follower"] + vols["head"]
    tough = {"with_swivel_silicone": common + vols["jaw_l"] + vols["jaw_r"] + vols["base"] + vols["pedestal"],
             "with_swivel_teeth": common + vols["jaw_l_t"] + vols["jaw_r_t"] + vols["base"] + vols["pedestal"],
             "no_swivel_silicone": common + vols["jaw_l"] + vols["jaw_r"] + vols["base_fixed"],
             "no_swivel_teeth": common + vols["jaw_l_t"] + vols["jaw_r_t"] + vols["base_fixed"]}
    v13_A = sum(v13[k] for k in ("arm", "follower", "head", "jaw_l", "jaw_r", "base", "pedestal"))
    head_g = (vols["head"] + vols["jaw_l"] + vols["jaw_r"]) * 1000 * rho + 2 * vols["flex_l"] * 1.2 + 66
    reach = ARM_L - G1H[0] + W.PAD_MID[0]
    torque = ((vols["arm"] + vols["follower"]) * 1000 * rho * ARM_L / 2 + head_g * (ARM_L - G1H[0] + 20) + 560 * reach) / 10000
    rep.update({"volumes_cm3": vols, "v13_volumes_cm3": v13, "tough_parts_cm3": {k: round(v, 1) for k, v in tough.items()},
                "v13_with_swivel_cm3": round(v13_A, 1), "lift_torque_kgcm_500ml": round(torque, 1), "stress": stress_report(),
                "tip_gap_range_mm": [round(W.tip_gap(W.PHI_RANGE[1]), 1), round(W.tip_gap(W.PHI_RANGE[0]), 1)],
                "teeth_tip_gap_range_mm": [round(tip_gap_teeth(PHI_T[1]), 1), round(tip_gap_teeth(PHI_T[0]), 1)],
                "pad_k_N_per_mm_est": 6.0, "pad_travel_mm": 5.2, "tip_k_N_per_mm_est": 3.8, "tip_travel_mm": 1.45,
                "flex_fit_mm3": [round(fit[0], 2), round(fit[1], 2)]})
    print(f"tough resin: {rep['tough_parts_cm3']} (v13 A {v13_A:.0f}) | lift torque {torque:.1f} kg*cm | stress {rep['stress']}")

    world = {"pedestal": P["pedestal"], "yaw_servo": yaw_servo_loc() * P["servo"], "base": P["base"], "base_fixed": P["base_fixed"],
             "lift_servo": lift_servo_loc() * P["servo"], "arm": P["arm"], "follower": P["follower"], "head": P["head"],
             "grip_servo": grip_servo_loc() * P["servo"], "jaw_l": P["jaw_l"], "jaw_r": P["jaw_r"], "jaw_l_t": P["jaw_l_t"],
             "jaw_r_t": P["jaw_r_t"], "flex_l": P["flex_l"], "flex_r": P["flex_r"]}
    for n, s in world.items():
        export_stl(s, os.path.join(OUT, "viewer", f"{n}.stl"), tolerance=0.06, angular_tolerance=0.3)
    for opt in ("silicone", "teeth"):
        asm = arm_pose(P, Z.THETA_PICK, 0.0, opt)
        for tag, extra in (("with_swivel", ["pedestal", "yaw_servo", "base"]), ("no_swivel", ["base_fixed"])):
            export_step(Compound(children=[s.moved(Location()) for s in [world["lift_servo"]] + list(asm.values()) + [world[n] for n in extra]]),
                        os.path.join(OUT, f"assembly_{tag}_{opt}.step"))

    common_parts = {"fit_test": P["fit_test"], "arm": Rot(90, 0, 0) * P["arm"], "follower": Rot(90, 0, 0) * P["follower"], "head": P["head"]}
    kits = {"with_swivel": {**common_parts, "base": P["base"], "pedestal": P["pedestal"]}, "no_swivel": {**common_parts, "base": P["base_fixed"]}}
    sizes = {}
    for kit, parts in kits.items():
        d = os.path.join(ROOT, "print_kit", kit)
        shutil.rmtree(d, ignore_errors=True)
        files = [(os.path.join("tough_resin", f"{n}.stl"), s) for n, s in parts.items()]
        files += [(os.path.join("gripper_silicone", "jaw_left.stl"), P["jaw_l"]), (os.path.join("gripper_silicone", "jaw_right.stl"), P["jaw_r"]),
                  (os.path.join("gripper_silicone", "FLEX_left.stl"), Pos(0, 0, -v6.B) * P["flex_l"]),
                  (os.path.join("gripper_silicone", "FLEX_right.stl"), Pos(0, 0, -v6.B) * P["flex_r"]),
                  (os.path.join("gripper_teeth", "jaw_left.stl"), P["jaw_l_t"]), (os.path.join("gripper_teeth", "jaw_right.stl"), P["jaw_r_t"])]
        for rel, s in files:
            os.makedirs(os.path.dirname(os.path.join(d, rel)), exist_ok=True)
            export_stl(s, os.path.join(d, rel), tolerance=0.015, angular_tolerance=0.1)
            bb = s.bounding_box()
            sizes[rel] = [round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)]
    rep["part_size_mm"] = sizes
    meta = {"ARM_L": ARM_L, "G1H": G1H, "S2": S2, "PA": PA, "PB": PB, "THETA_PICK": Z.THETA_PICK, "YAW_XY": YAW_XY,
            "PAD_MID": W.PAD_MID, "TIP_PT": W.TIP_PT, "PHI_RANGE": W.PHI_RANGE, "TIP_T": TIP_T, "PHI_T": PHI_T, "XB": XB,
            "B": v6.B, "PAD_SKIN": v6.PAD_SKIN, "FING_SKIN": v6.FING_SKIN, "BOTTLE": 65.0, "RING_Z": RING_Z, "report": rep}
    with open(os.path.join(OUT, "report.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print(f"done in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
