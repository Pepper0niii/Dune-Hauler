#!/usr/bin/env python3
"""
Project Clamp v13 - built around the real RDS3225 (dual shaft, no ears) and hardware sold in Doha.

The servo is a plain 40 x 20 x 40 box. A round metal disc sits on its output spline and a matching disc on the
idler shaft on the opposite face (both on the same axis, outer faces ~51.6 mm apart). Nothing grips the spline
directly any more: moving parts BOLT TO THE DISCS (M3, 8-hole pattern on a 14 mm circle), and the shoulder uses
BOTH discs like a two-sided bearing. The servo bodies sit in printed cups (one M3 set screw each).

Hardware (SmartQat, Gulf Market Gharaffa, Doha): M3 socket-head screws + nuts (the 340-piece M3 box, 4-25 mm),
8 x 623ZZ bearings (3 x 10 x 4 mm). Every passive pivot is an M3 bolt through two 623ZZ in the moving part,
clamped between two printed cheeks (clevis) and closed with a nut.

Kinematics: a parallelogram again, so the gripper stays LEVEL through the whole lift:
  main arm  = fork on both lift-servo discs -> one beam -> pivot G1 on the head
  follower  = plain bar, pivots S2 (base) and G2 (head), 40 mm below S1 / G1
  gripper   = v12's loose-meshing claws; jaw_left bolts to the grip servo's output disc, jaw_right turns on 2 bearings
  swivel    = the base is a fork on BOTH swivel-servo discs; the pedestal holds the swivel servo's far end

Printed: arm, follower, head, jaw_left, jaw_right, base (+ pedestal for the swivel build), fit_test, 2 x FLEX.

    python clamp_arm_v13.py      # writes out_v13/ and print_kit/with_swivel, print_kit/no_swivel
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
import clamp_arm as v1  # noqa: E402
import clamp_arm_v2 as v2  # noqa: E402
import clamp_arm_v6 as v6  # noqa: E402
import clamp_arm_v8 as v8  # noqa: E402
import clamp_arm_v10 as V  # noqa: E402
import clamp_arm_v12 as W  # noqa: E402
import patterns as PT  # noqa: E402
from build123d import Compound, Location, Plane, Pos, Rot, export_step, export_stl, mirror  # noqa: E402
from clamp_arm import box, circ, cyl_y, cyl_z, involute_gear, prism, rot_about_y, rot_about_z, sbox, smooth, unary_union, vol  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "out_v13")
xz_poly, yz_poly = V.xz_poly, V.yz_poly

# ============================== THE SERVO (RDS3225, dual shaft) ==============================
# local frame: shaft on +z at the origin, case x -30..10 (shaft 10 mm from the near end), y +-10, z +-20.
BODY_X, BODY_Y, BODY_Z = (-30.0, 10.0), (-10.0, 10.0), (-20.0, 20.0)
DISC_R = 10.0
DISC_FACE = 5.8          # disc outer face, out from the case face (drawing: 55.6 - 40 = 2 x (5.8 + 2.0 bracket))
DISC_HOLE_R = 7.0        # disc holes on a 14 mm circle (measure yours; change here)
DISC_SCREW_HEAD = 4.2    # clearance radius for the disc's own centre screw head
CUP_CLR = 0.2            # case in its printed cup
M3_FREE, M3_HEAD_R, M3_NUT_AF = 3.4, 3.1, 5.7
BRG_D, BRG_W = 10.15, 4.0   # 623ZZ pocket (light push fit in TR300; a drop of CA glue if loose)
FACE = 20.0 + DISC_FACE  # disc outer face from the shaft origin along the axis = 25.8


def servo_dual():
    s = box(BODY_X[0], BODY_X[1], BODY_Y[0], BODY_Y[1], BODY_Z[0], BODY_Z[1])
    for sg in (1, -1):
        s = s + cyl_z(0, 0, 4.0, sg * 20.0 - (0.5 if sg < 0 else 0), sg * 20.0 + (0.5 if sg > 0 else 0))
        z0, z1 = sorted((sg * 20.5, sg * FACE))
        s = s + cyl_z(0, 0, DISC_R, z0, z1)
    return s


def disc_pattern(cx, cy, through=True):
    """8 x M3 clearance holes on the disc circle (use 4) + room for the disc's centre screw head."""
    holes = [circ(cx + DISC_HOLE_R * math.cos(math.radians(22.5 + 45 * k)), cy + DISC_HOLE_R * math.sin(math.radians(22.5 + 45 * k)), M3_FREE / 2)
             for k in range(8)]
    return unary_union(holes + [circ(cx, cy, DISC_SCREW_HEAD)])


# ============================== LAYOUT ==============================
ARM_L, PIV_DZ = 100.0, 40.0                         # parallelogram: S1-G1 = S2-G2 = 100, S1-S2 = G1-G2 = 40
S1, S2 = (0.0, 0.0), (0.0, -PIV_DZ)
G1H, G2H = (-50.0, 28.0), (-50.0, 28.0 - PIV_DZ)    # pivots in the head frame
THETA_PICK = -35.0
PLATE_T = 5.0                                       # arm fork plates on the lift discs
BOSS_W, CHEEK_T, PIV_GAP = 14.0, 3.0, 0.2           # pivot boss width (2 x 623ZZ), clevis cheek, side gap
CHEEK_Y = (BOSS_W / 2 + PIV_GAP, BOSS_W / 2 + PIV_GAP + CHEEK_T)   # 7.2 .. 10.2
FLOOR_Z = (-52.0, -48.0)                            # base floor (B: on the car; A: on the swivel disc)
YAW_XY = (-28.0, 0.0)                               # swivel axis; its servo's far end points back (-x)
YAW_C = FLOOR_Z[0] - FACE                           # swivel servo axis centre height (disc face under the floor)
YAW_BOT = YAW_C - FACE                              # idler disc face (bottom fork arm sits under it)
PED_FLOOR = (YAW_BOT - 5.0 - 1.0 - 4.0, YAW_BOT - 5.0 - 1.0)

PA, PB = W.PA, W.PB                                 # claw axes in the head frame (v12 geometry, loose mesh)
GEAR_T = 8.0
GRIP_C = GEAR_T + FACE                              # grip servo axis centre (output disc face at z = 8, shaft down)


def head_origin(theta):
    t = math.radians(theta)
    return (ARM_L * math.cos(t) - G1H[0], 0.0, ARM_L * math.sin(t) - G1H[1])


def lift_servo_loc():
    return Plane(origin=(0, 0, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)).location


def grip_servo_loc():
    return Plane(origin=(PA[0], PA[1], GRIP_C), x_dir=(1, 0, 0), z_dir=(0, 0, -1)).location


def yaw_servo_loc():
    return Plane(origin=(YAW_XY[0], YAW_XY[1], YAW_C), x_dir=(1, 0, 0), z_dir=(0, 0, 1)).location


def diamonds(region, keep, pitch, rim, axis=None, centre=None):
    return PT.s_diamond(region, keep, pitch=pitch, web=3.2, rim=rim, angle=60.0, amp=0.06, round_r=2.4,
                        min_area=0.3 * pitch * pitch, axis=axis, centre=centre)


def cut(poly, holes):
    return poly.difference(unary_union(holes)) if holes else poly


def bearing_boss_y(c, z_or_none=None):
    """Boss along y (width BOSS_W) at XZ point c with a 623ZZ pocket in each face and a bolt hole."""
    x, z = c
    b = cyl_y(x, z, 8.5, -BOSS_W / 2, BOSS_W / 2)
    b = b - cyl_y(x, z, BRG_D / 2, -BOSS_W / 2 - 1, -BOSS_W / 2 + BRG_W) - cyl_y(x, z, BRG_D / 2, BOSS_W / 2 - BRG_W, BOSS_W / 2 + 1)
    return b - cyl_y(x, z, 2.8, -BOSS_W, BOSS_W)


def clevis_holes(part, c):
    """Bolt hole through both cheeks + a 0.2 mm ring on each inner face that touches only the bearing's inner race."""
    x, z = c
    for sg in (1, -1):
        part = part + cyl_y(x, z, 2.7, *sorted((sg * CHEEK_Y[0], sg * (CHEEK_Y[0] - PIV_GAP))))
    return part - cyl_y(x, z, M3_FREE / 2, -CHEEK_Y[1] - 1, CHEEK_Y[1] + 1)


# ============================== ARM (fork on both lift discs -> beam -> G1) ==============================
def make_arm():
    """Built at theta = 0 (beam along +x)."""
    a = None
    pad = smooth(unary_union([circ(*S1, 13.0), sbox(10.0, -11.0, 26.0, 11.0)]).convex_hull, 0, 3)
    pad = pad.difference(disc_pattern(*S1))
    for sg in (1, -1):                                       # the two plates on the output and idler discs
        y0, y1 = sorted((sg * FACE, sg * (FACE + PLATE_T)))
        p = xz_poly(pad, y0, y1)
        a = p if a is None else a + p
    a = a + box(16.0, 26.0, -FACE - PLATE_T, FACE + PLATE_T, -11.0, 11.0)              # U base
    a = a - box(15.0, 27.0, -6.0, 6.0, -4.5, 4.5)                                        # cable slot
    beam = smooth(unary_union([Polygon([(22, -11), (ARM_L - 6, -8.0), (ARM_L - 6, 8.0), (22, 11)]), circ(ARM_L, 0, 8.5)]), 6, 0)
    beam = cut(beam, diamonds(beam, unary_union([circ(ARM_L, 0, 12.0), sbox(0, -20, 30, 20)]), pitch=13.0, rim=3.5, axis=0.0, centre=(60.0, 0)))
    a = a + xz_poly(beam, -3.0, 3.0) + bearing_boss_y((ARM_L, 0.0))
    return a


def make_follower():
    bar = smooth(unary_union([sbox(S2[0], S2[1] - 6.0, ARM_L, S2[1] + 6.0)]), 0, 5)
    f = xz_poly(bar, -3.0, 3.0)
    for c in (S2, (ARM_L, S2[1])):
        f = f + bearing_boss_y(c)
    return f


# ============================== HEAD ==============================
def make_head():
    c = CUP_CLR
    # grip servo cup around the far end of its body (shaft down at PA, body x -30..10 along +x)
    yb0, yb1 = PA[1] - 10 - c, PA[1] + 10 + c
    zb0, zb1 = GRIP_C - 20 - c, GRIP_C + 20 + c
    cup = box(-33.2, -16.0, yb0 - 3, yb1 + 3, zb0 - 3, zb1 + 3) - box(-30.2, -15.0, yb0, yb1, zb0, zb1)
    cup = cup + cyl_y(-23.0, GRIP_C, 4.5, yb0 - 6.5, yb0 - 2.0)                         # set-screw boss
    cup = cup - cyl_y(-23.0, GRIP_C, M3_FREE / 2, yb0 - 7, yb0 + 0.5) - box(-23 - M3_NUT_AF / 2, -23 + M3_NUT_AF / 2, yb0 - 5.6, yb0 - 3.0, GRIP_C - 3.3, GRIP_C + 8)
    h = cup
    # clevis cheeks around G1 / G2, joined to the cup's end wall
    cheek = smooth(unary_union([circ(*G1H, 8.5), circ(*G2H, 8.5), sbox(G1H[0], G2H[1] - 6, -30.0, G1H[1] + 6)]), 6, 2)
    cheek = cut(cheek, diamonds(cheek, unary_union([circ(*G1H, 11.0), circ(*G2H, 11.0), sbox(-36, -50, 0, 60)]), pitch=12.0, rim=3.0, axis=90.0))
    for sg in (1, -1):
        h = h + xz_poly(cheek, *sorted((sg * CHEEK_Y[0], sg * CHEEK_Y[1])))
    for g in (G1H, G2H):
        h = clevis_holes(h, g)
    h = h + box(-36.0, -33.0, yb0 - 3, CHEEK_Y[1], zb0 - 3, zb1 + 3)                     # cross plate (cup end wall extended)
    # jaw_right's column: hangs from a shelf, bolt from below through 2 x 623ZZ, nut trapped in the column
    shelf = smooth(unary_union([sbox(-36.0, yb1, 6.0, PB[1] + 6.5), circ(PB[0], PB[1], 7.5)]), 0, 4)
    h = h + prism(shelf, 34.0, 40.0, spline=False)
    h = h + cyl_z(PB[0], PB[1], 6.0, GEAR_T + PIV_GAP, 40.0) + cyl_z(PB[0], PB[1], 2.7, GEAR_T, GEAR_T + PIV_GAP + 0.01)
    h = h - cyl_z(PB[0], PB[1], M3_FREE / 2, GEAR_T - 1, 24.0)
    h = h - box(PB[0] - M3_NUT_AF / 2, PB[0] + 8, PB[1] - M3_NUT_AF / 2, PB[1] + M3_NUT_AF / 2, 14.0, 16.8)     # nut slot
    return h


# ============================== CLAWS ==============================
def make_claw(side):
    """side -1: jaw_left, bolted to the grip servo's output disc. side +1: jaw_right on 2 x 623ZZ."""
    cA = PA
    gear = involute_gear(W.GEAR_M, W.GEAR_Z, cA[0], cA[1], 90.0, backlash=W.GEAR_BL)
    root_r = W.GEAR_M * W.GEAR_Z / 2 - 1.25 * W.GEAR_M - 0.05
    teeth = gear.intersection(W.sector(cA, 30, 90 - 58, 90 + 58)).union(circ(cA[0], cA[1], root_r))
    k = prism(teeth, 0, GEAR_T, spline=False)
    plan = W.claw_plan_left()
    k = k + prism(plan, -4.0, 5.0, spline=False)
    for w in PT.s_diamond(plan, unary_union([circ(cA[0], cA[1], 12.5), sbox(v2.FA0[0] + W.JDX - 6, -80, 200, 0)]),
                          pitch=11.0, web=3.0, rim=3.0, angle=60, amp=0.06, round_r=2.0, min_area=20):
        k = k - prism(w, -5, 6, spline=False)
    k = k + Pos(W.JDX, W.JDY, 0) * V.make_jaw_body_left()
    if side < 0:
        for g in PT._geoms(disc_pattern(*cA)):
            r = math.sqrt(g.area / math.pi)
            cx, cy = g.centroid.x, g.centroid.y
            if r > 2.0:                                       # disc centre-screw head pocket from the top
                k = k - cyl_z(cx, cy, DISC_SCREW_HEAD, GEAR_T - 3.0, GEAR_T + 1)
            else:                                             # M3 x 10 from below, head counterbored
                k = k - cyl_z(cx, cy, M3_FREE / 2, -5, GEAR_T + 1) - cyl_z(cx, cy, M3_HEAD_R + 0.2, -5, 1.0)
        return k
    k = mirror(k, about=Plane.XZ)
    cB = PB
    gear_b = involute_gear(W.GEAR_M, W.GEAR_Z, cB[0], cB[1], -90.0 + 180.0 / W.GEAR_Z, backlash=W.GEAR_BL)
    teeth_b = gear_b.intersection(W.sector(cB, 30, -90 - 58, -90 + 58)).union(circ(cB[0], cB[1], root_r))
    old = W.sector(cB, 30, -90 - 60, -90 + 60).difference(circ(cB[0], cB[1], root_r))
    k = k - prism(old, -0.01, GEAR_T + 0.01, spline=False) + prism(teeth_b.intersection(old.buffer(0.5)), 0, GEAR_T, spline=False)
    k = k - cyl_z(cB[0], cB[1], BRG_D / 2, 0.0, GEAR_T + 1)               # 2 x 623ZZ stacked, z 0..8
    k = k - cyl_z(cB[0], cB[1], 4.6, -5, 0.01)                             # bolt head + washer from below
    return k


# ============================== BASE + PEDESTAL ==============================
def make_base(swivel):
    c = CUP_CLR
    # lift servo cup around the far end of its body (shaft along y at S1, body x -30..10, z +-10)
    cup = box(-33.2, -16.0, -20 - c - 3, 20 + c + 3, -10 - c - 3, 10 + c + 3) - box(-30.2, -15.0, -20 - c, 20 + c, -10 - c, 10 + c)
    cup = cup + cyl_z(-23.0, 0.0, 4.5, 10 + c + 2.0, 10 + c + 6.5)
    cup = cup - cyl_z(-23.0, 0.0, M3_FREE / 2, 10 + c - 0.5, 10 + c + 7) - box(-23 - M3_NUT_AF / 2, -23 + 8, -M3_NUT_AF / 2, M3_NUT_AF / 2, 10 + c + 3.0, 10 + c + 5.6)
    b = cup
    # clevis cheeks for the follower at S2, down to the floor
    cheek = smooth(unary_union([circ(*S2, 8.5), sbox(-33.2, FLOOR_Z[1] - 0.5, -9.0, -10.6), sbox(-12.0, S2[1] - 5, 0.0, -10.6)]), 6, 2)
    cheek = cut(cheek, diamonds(cheek, unary_union([circ(*S2, 11.0), sbox(-50, -80, 20, FLOOR_Z[1] + 3), sbox(-50, -16, 20, 0)]), pitch=12.0, rim=3.0, axis=90.0))
    for sg in (1, -1):
        b = b + xz_poly(cheek, *sorted((sg * CHEEK_Y[0], sg * CHEEK_Y[1])))
    b = clevis_holes(b, S2)
    floor = smooth(sbox(-35.0, -24.0, -9.0, 24.0), 0, 6)
    yx, yy = YAW_XY
    if swivel:
        floor = floor.difference(disc_pattern(yx, yy))
    else:
        for x in (-30.0, -14.0):
            for y in (-19.0, 19.0):
                floor = floor.difference(circ(x, y, M3_FREE / 2))
    b = b + prism(floor, *FLOOR_Z, spline=False)
    b = b + box(-33.2, -30.2, -23.2, 23.2, FLOOR_Z[1] - 0.5, -10 - c - 2.9)                       # back wall: cup to floor
    if swivel:
        b = b - cyl_z(yx, yy, DISC_SCREW_HEAD, FLOOR_Z[0] - 1, FLOOR_Z[0] + 2.5)              # disc screw head (from below)
        # fork down to the idler disc: front web (the swivel servo's near end points +x, its cable passes the window) + bottom arm
        web = smooth(sbox(yy - 8.0, YAW_BOT - 5.0, yy + 8.0, FLOOR_Z[0] + 0.5), 0, 3)
        web = web.difference(smooth(sbox(yy - 4.0, YAW_C - 14.0, yy + 4.0, YAW_C + 8.0), 0, 3.5))      # cable window
        b = b + yz_poly(web, yx + 16.0, yx + 21.0)
        arm = smooth(unary_union([circ(yx, yy, 13.0), sbox(yx, yy - 8.0, yx + 21.0, yy + 8.0)]), 0, 2).difference(disc_pattern(yx, yy))
        b = b + prism(arm, YAW_BOT - 5.0, YAW_BOT, spline=False)
        b = b - cyl_z(yx, yy, DISC_SCREW_HEAD, YAW_BOT - 2.5, YAW_BOT + 1)
    return b


def make_pedestal():
    """Holds the swivel servo's far end (body along x, far end toward -x, behind the arm); screws to the car."""
    c = CUP_CLR
    yx, yy = YAW_XY
    y0, y1 = yy - 10 - c, yy + 10 + c
    z0, z1 = YAW_C - 20 - c, YAW_C + 20 + c
    cup = box(yx - 33.2, yx - 16.0, y0 - 3, y1 + 3, z0 - 3, z1 + 3) - box(yx - 30.2, yx - 15.0, y0, y1, z0, z1)
    cup = cup + cyl_y(yx - 23.0, YAW_C, 4.5, y1 + 2.0, y1 + 6.5)                                # set-screw boss (+y side)
    cup = cup - cyl_y(yx - 23.0, YAW_C, M3_FREE / 2, y1 - 0.5, y1 + 7)
    cup = cup - box(yx - 23 - M3_NUT_AF / 2, yx - 23 + M3_NUT_AF / 2, y1 + 3.0, y1 + 5.6, YAW_C - 3.3, YAW_C + 10)
    p = cup + box(yx - 33.2, yx - 16.0, y0 - 3, y1 + 3, PED_FLOOR[1] - 0.5, z0 - 2.9)
    floor = smooth(sbox(yx - 44.0, yy - 30.0, yx + 26.0, yy + 30.0), 0, 8)
    holes = [(yx - 38.0, yy - 24.0), (yx - 38.0, yy + 24.0), (yx + 20.0, yy - 24.0), (yx + 20.0, yy + 24.0)]
    fkeep = unary_union([circ(x, y, 6.0) for x, y in holes] + [sbox(yx - 34, y0 - 4, yx - 15, y1 + 4)])
    floor = cut(floor, diamonds(floor, fkeep, pitch=14.0, rim=4.0, axis=0.0, centre=(yx, yy)))
    p = p + prism(floor, *PED_FLOOR, spline=False)
    for x, y in holes:
        p = p - cyl_z(x, y, M3_FREE / 2, PED_FLOOR[0] - 1, PED_FLOOR[1] + 1)
    return p


def cyl_x_boss(x0, x1, y, z, r=4.5):
    from build123d import Cylinder
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, x1 - x0)


def make_fit_test():
    """Print first: disc pattern pad, a 2-pad fork gauge that must slide over the servo onto both discs, 623ZZ pockets."""
    g = None
    pad = circ(0, 0, 12.0).difference(disc_pattern(0, 0))
    for sg in (1, -1):
        y0, y1 = sorted((sg * FACE, sg * (FACE + 3.0)))
        p = xz_poly(pad, y0, y1)
        g = p if g is None else g + p
    g = g + box(9.0, 20.0, -FACE - 3.0, FACE + 3.0, -5.0, 5.0)
    for k, d in enumerate((10.05, 10.15, 10.25)):
        g = g + cyl_y(28.0 + 13 * k, 0, 7.0, -2.5, 2.5) - cyl_y(28.0 + 13 * k, 0, d / 2, -3, 3)
        for n in range(k + 1):
            g = g - box(25.0 + 13 * k + 2 * n, 25.6 + 13 * k + 2 * n, -3, 3, 5.6, 7.5)
    return g + box(20.0, 63.0, -2.5, 2.5, -3.0, 3.0)


# ============================== ASSEMBLY + CHECKS ==============================
def head_group(P, phi):
    jl = rot_about_z(*PA, phi) * P["jaw_l"]
    jr = rot_about_z(*PB, -phi) * P["jaw_r"]
    return {"head": P["head"], "grip_servo": grip_servo_loc() * P["servo"], "jaw_l": jl, "jaw_r": jr,
            "flex_l": rot_about_z(*PA, phi) * P["flex_l"], "flex_r": rot_about_z(*PB, -phi) * P["flex_r"]}


def arm_pose(P, theta, phi):
    ho = Pos(*head_origin(theta))
    parts = {"arm": rot_about_y(*S1, theta) * P["arm"], "follower": rot_about_y(*S2, theta) * P["follower"]}
    for n, s in head_group(P, phi).items():
        parts[n] = ho * s
    return parts


def run_checks(P):
    from build123d import Cylinder
    rep = {"grip": [], "lift": [], "yaw": []}
    for phi in (W.PHI_RANGE[0], -6.0, 0.0, 7.0, W.PHI_RANGE[1]):
        g = head_group(P, phi)
        names = list(g)
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                a, b = names[i], names[j]
                if {a, b} == {"flex_l", "flex_r"} and phi >= W.PHI_RANGE[1] - 0.5:
                    continue
                rep["grip"].append({"phi": phi, "a": a, "b": b, "mm3": round(vol(g[a], g[b]), 2)})
        if phi == 0.0:
            bottle = Pos(W.PAD_MID[0], 0, -60) * Cylinder(32.5 - 0.6, 120)
            for n in ("head", "grip_servo", "jaw_l", "jaw_r"):
                rep["grip"].append({"phi": phi, "a": "bottle", "b": n, "mm3": round(vol(bottle, g[n]), 2)})
    lift_srv = lift_servo_loc() * P["servo"]
    yaw_srv = yaw_servo_loc() * P["servo"]
    for th in (-45.0, -35.0, 0.0, 25.0, 45.0):
        mv = arm_pose(P, th, W.PHI_RANGE[0])
        names = list(mv)
        for i in range(len(names)):                           # links vs head vs each other
            for j in range(i + 1, len(names)):
                a, b = names[i], names[j]
                if a in ("arm", "follower") or b in ("arm", "follower"):
                    rep["lift"].append({"theta": th, "a": a, "b": b, "mm3": round(vol(mv[a], mv[b]), 2)})
        for base_key in ("base", "base_fixed"):
            fixed = {base_key: P[base_key], "lift_servo": lift_srv}
            if base_key == "base":
                fixed.update({"pedestal": P["pedestal"], "yaw_servo": yaw_srv})
            for fn, fs in fixed.items():
                for mn, ms in mv.items():
                    rep["lift"].append({"theta": th, "a": fn, "b": mn, "mm3": round(vol(fs, ms), 2)})
    for yaw in (-90.0, 0.0, 90.0):
        R = rot_about_z(*YAW_XY, yaw)
        moving = {"base": R * P["base"], "lift_servo": R * lift_srv}
        for n, s in arm_pose(P, -45.0, W.PHI_RANGE[0]).items():
            moving[n] = R * s
        for fn, fs in (("pedestal", P["pedestal"]), ("yaw_servo", yaw_srv)):
            for mn, ms in moving.items():
                rep["yaw"].append({"yaw": yaw, "a": fn, "b": mn, "mm3": round(vol(fs, ms), 2)})
    for a, b in (("base", "lift_servo"), ("base_fixed", "lift_servo"), ("pedestal", "yaw_servo"), ("base", "pedestal")):
        sa = P[a]
        sb = {"lift_servo": lift_srv, "yaw_servo": yaw_srv}.get(b, P.get(b))
        rep["lift"].append({"theta": "static", "a": a, "b": b, "mm3": round(vol(sa, sb), 2)})
    # the bolted joints must actually touch their discs (face contact) and not cut into them
    rep["disc_contact"] = {"arm_vs_lift_servo": round(vol(P["arm"], lift_srv), 2), "base_vs_yaw_servo": round(vol(P["base"], yaw_srv), 2),
                           "jaw_l_vs_grip_servo": round(vol(P["jaw_l"], grip_servo_loc() * P["servo"]), 2)}
    return rep


def main():
    os.makedirs(os.path.join(OUT, "viewer"), exist_ok=True)
    t0 = time.time()
    P = {}
    for name, fn in (("servo", servo_dual), ("arm", make_arm), ("follower", make_follower), ("head", make_head),
                     ("jaw_l", lambda: make_claw(-1)), ("jaw_r", lambda: make_claw(1)), ("base", lambda: make_base(True)),
                     ("base_fixed", lambda: make_base(False)), ("pedestal", make_pedestal), ("fit_test", make_fit_test)):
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
    keys = ("arm", "follower", "head", "jaw_l", "jaw_r", "base", "base_fixed", "pedestal", "fit_test", "flex_l")
    vols = {k: round(P[k].volume / 1000, 2) for k in keys}
    common = vols["arm"] + vols["follower"] + vols["head"] + vols["jaw_l"] + vols["jaw_r"]
    tough_A, tough_B = common + vols["base"] + vols["pedestal"], common + vols["base_fixed"]
    head_g = (vols["head"] + vols["jaw_l"] + vols["jaw_r"]) * 1000 * rho + 2 * vols["flex_l"] * 1.2 + 66
    reach = ARM_L - G1H[0] + W.PAD_MID[0]
    torque = ((vols["arm"] + vols["follower"]) * 1000 * rho * ARM_L / 2 + head_g * (ARM_L - G1H[0] + 20) + 560 * reach) / 10000
    rep.update({"volumes_cm3": vols, "tough_parts_cm3": {"with_swivel": round(tough_A, 1), "no_swivel": round(tough_B, 1)},
                "lift_torque_kgcm_500ml": round(torque, 1),
                "tip_gap_range_mm": [round(W.tip_gap(W.PHI_RANGE[1]), 1), round(W.tip_gap(W.PHI_RANGE[0]), 1)],
                "pad_k_N_per_mm_est": 6.0, "pad_travel_mm": 5.2, "tip_k_N_per_mm_est": 3.8, "tip_travel_mm": 1.45,
                "flex_fit_mm3": [round(fit[0], 2), round(fit[1], 2)],
                "hardware": {"623ZZ": 8, "M3 bolts": {"with_swivel": 31, "no_swivel": 22}, "M3 nuts": {"with_swivel": 11, "no_swivel": 10}}})
    print(f"tough resin: A {tough_A:.0f} cm3, B {tough_B:.0f} cm3 | lift torque {torque:.1f} kg*cm")

    th = THETA_PICK
    world = {"pedestal": P["pedestal"], "yaw_servo": yaw_servo_loc() * P["servo"], "base": P["base"], "base_fixed": P["base_fixed"],
             "lift_servo": lift_servo_loc() * P["servo"], "arm": P["arm"], "follower": P["follower"]}
    for n, s in head_group(P, 0.0).items():
        world[n] = s                                           # head frame; the viewer places it
    for n, s in world.items():
        export_stl(s, os.path.join(OUT, "viewer", f"{n}.stl"), tolerance=0.06, angular_tolerance=0.3)
    asm = arm_pose(P, th, 0.0)
    common_w = {"lift_servo": world["lift_servo"], **asm}
    for tag, extra in (("with_swivel", ["pedestal", "yaw_servo", "base"]), ("no_swivel", ["base_fixed"])):
        export_step(Compound(children=[s.moved(Location()) for s in list(common_w.values()) + [world[n] for n in extra]]),
                    os.path.join(OUT, f"assembly_{tag}.step"))

    flat = {"fit_test": P["fit_test"], "arm": Rot(90, 0, 0) * P["arm"], "follower": Rot(90, 0, 0) * P["follower"],
            "head": P["head"], "jaw_left": P["jaw_l"], "jaw_right": P["jaw_r"]}
    kits = {"with_swivel": {**flat, "base": P["base"], "pedestal": P["pedestal"]}, "no_swivel": {**flat, "base": P["base_fixed"]}}
    flex = {"FLEX_left": Pos(0, 0, -v6.B) * P["flex_l"], "FLEX_right": Pos(0, 0, -v6.B) * P["flex_r"]}
    sizes = {}
    for kit, parts in kits.items():
        d = os.path.join(ROOT, "print_kit", kit)
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(os.path.join(d, "tough_resin"))
        os.makedirs(os.path.join(d, "flex_resin"))
        for n, s in list(parts.items()) + list(flex.items()):
            sub = "flex_resin" if n.startswith("FLEX") else "tough_resin"
            export_stl(s, os.path.join(d, sub, f"{n}.stl"), tolerance=0.015, angular_tolerance=0.1)
            bb = s.bounding_box()
            sizes[n] = [round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)]
    rep["part_size_mm"] = sizes
    meta = {"ARM_L": ARM_L, "G1H": G1H, "S2": S2, "PA": PA, "PB": PB, "THETA_PICK": THETA_PICK, "YAW_XY": YAW_XY,
            "PAD_MID": W.PAD_MID, "TIP_PT": W.TIP_PT, "PHI_RANGE": W.PHI_RANGE, "B": v6.B, "PAD_SKIN": v6.PAD_SKIN,
            "FING_SKIN": v6.FING_SKIN, "BOTTLE": 65.0, "DISC_HOLE_R": DISC_HOLE_R, "DISC_FACE": DISC_FACE, "report": rep}
    with open(os.path.join(OUT, "report.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print(f"done in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
