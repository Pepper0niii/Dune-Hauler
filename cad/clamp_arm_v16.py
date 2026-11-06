#!/usr/bin/env python3
"""
Project Clamp v16 - v15 re-cut for hardware you can order online in Qatar today, all from one shop: Voltaat.

Voltaat (voltaat.com, Doha) lists:
  * 3 x 8 x 3 mm ball bearings (VT-1666)                 -> every pivot (8 per build)
  * M3 stainless flat-head (countersunk) screws, 5-pc packs, 8 / 12 / 14 / 16 / 20 / 25 / 30 / 35 / 40 mm
  * M3 hex nuts, 5-pc packs
It lists no washers, and the 3 x 8 x 3 bearing's inner ring is smaller than an M3 nut, so v16 needs none and
never lets a nut or screw head touch a bearing:
  * Every hinge (S2, G1, G2) is 10 mm wide now (2 x 3 mm bearings + a 4 mm shoulder). A countersunk M3 x 20 enters a
    cone in a boss on one cheek and threads into a nut held in a hex pocket on the other. Printed rings (4.4 mm) on the
    cheeks touch only the bearings' inner rings.
  * Right claw: now a proper clevis like the hinges. One bearing sits in the bottom of the claw, one in the top. A thin
    printed arm of the head runs under the claw, so a printed ring presses each inner ring (head column above, the new
    lower arm below). M3 x 20 up from below, nut in a slot in the column.
  * Screws into the servo discs: M3 x 8 countersunk. A 1.5 mm hub ring around each disc keeps the tip 3 mm into the disc.
  * The swivel servo is flipped (output disc at the bottom). The base bolts to the output disc from below (before the
    servo goes into the pedestal). On the top (idler) disc it only sits in a centring collar - no screws to reach.
  * Fixed base: the car holes are moved out from under the servo cup, so a straight screwdriver reaches all four.
  * Left claw: 4 x M3 x 12 countersunk from below into the grip servo's output disc.
  * Fix: v14/v15 cut the arm's G1 boss and both follower bosses before joining the link, so the link's web plugged the
    bolt bore. v16 re-cuts them after, and checks every screw path in every part (bolt_paths in report.json).
Geometry, grippers and checks otherwise as v14/v15.

    python clamp_arm_v16.py      # writes out_v16/ and print_kit/with_swivel, print_kit/no_swivel
"""
import math
import os
import sys

import numpy as np

from build123d import Plane, Solid, Pos
from shapely.geometry import LineString, MultiPoint, Point, Polygon
from shapely.ops import unary_union

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm_v14 as Y  # noqa: E402
from clamp_arm import box, cyl_y, cyl_z  # noqa: E402

Z, W, PT = Y.Z, Y.W, Y.PT
circ, sbox, smooth, prism = Y.circ, Y.sbox, Y.smooth, Y.prism

Y.OUT = os.path.join(Y.ROOT, "out_v16")
Y.CHECK_DIR = os.path.join(Y.OUT, "_check_parts")

# ============================== VOLTAAT HARDWARE ==============================
BRG_D, BRG_W = 8.15, 3.0        # 3 x 8 x 3 pocket (light push fit; a drop of CA glue if loose)
IR_R = 2.1                      # printed ring (4.2 mm) that touches only the bearing's inner ring, clear of its shield
SHOULDER_R = 3.3                # bore between two bearings: clears the shields, holds the outer rings
CS_R, CS_D = 3.15, 1.45         # 90 deg countersink for an M3 flat head (6.0 x 1.65)
NUT_AF, NUT_T = 5.7, 2.6        # hex pocket for a DIN 934 M3 nut (5.5 AF x 2.4)
HUB_T = 1.5                     # hub ring on disc plates: 3.5 + 1.5 = 5 mm under the head -> M3 x 8 is 3 mm into the disc
FREE_R = Y.M3_FREE / 2

Y.BRG_D, Y.BRG_W = BRG_D, BRG_W
Y.BOSS_W, Y.BOSS_R = 10.0, 6.5                       # hinge boss: 2 x 3 mm bearings + 4 mm shoulder, 2.3 mm wall
Y.CHEEK_Y = (Y.BOSS_W / 2 + Y.PIV_GAP, Y.BOSS_W / 2 + Y.PIV_GAP + Y.CHEEK_T)      # 5.2 .. 7.7
CY0, CY1 = Y.CHEEK_Y
H_HEAD, H_NUT, OUT_R = 2.0, NUT_T, 4.6              # outside bosses: cone side 2.0, nut side 2.6 -> M3 x 20 exactly
Y.PED_FLOOR = (Y.YAW_BOT - 3.5 - HUB_T - 1.0 - 3.0, Y.YAW_BOT - 3.5 - HUB_T - 1.0)
CLAW_Z0 = -3.0                                      # bottom of both claws' knuckle plate
LA_Z = (CLAW_Z0 - Y.PIV_GAP - 3.5, CLAW_Z0 - Y.PIV_GAP)  # head's lower arm under the right claw
COL_NUT = (10.4, 10.4 + NUT_T)                      # nut slot in the head column (M3 x 20 from -6.7 ends at 13.3)
DISC_ANG = [22.5 + 90.0 * k for k in range(4)]      # 4 of the disc's 8 holes (any 4 alternate holes line up)


def disc_pts(cx, cy):
    return [(cx + Z.DISC_HOLE_R * math.cos(math.radians(a)), cy + Z.DISC_HOLE_R * math.sin(math.radians(a))) for a in DISC_ANG]


def disc_pattern(cx, cy, through=True):
    """4 x M3 clearance holes on the disc circle + room for the disc's centre screw head."""
    return unary_union([circ(x, y, FREE_R) for x, y in disc_pts(cx, cy)] + [circ(cx, cy, Z.DISC_SCREW_HEAD)])


Y.disc_pattern = disc_pattern


def countersink(p, d, axis):
    """Cut for a countersunk M3 head whose top face sits at point p, screw pointing along +d or -d (d = +1/-1) on axis."""
    a = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis]
    v = tuple(d * c for c in a)
    o = tuple(p[i] - v[i] * 1.0 for i in range(3))
    cyl = Solid.make_cylinder(CS_R, 1.01, Plane(origin=o, z_dir=v))
    cone = Solid.make_cone(CS_R, FREE_R, CS_D, Plane(origin=p, z_dir=v))
    return cyl + cone


def hex_xz(x, z, af, flats_tb=False):
    r = af / 2 / math.cos(math.pi / 6)
    a0 = 0.0 if flats_tb else math.pi / 6
    return Polygon([(x + r * math.cos(a0 + k * math.pi / 3), z + r * math.sin(a0 + k * math.pi / 3)) for k in range(6)])


CHAMF = 0.4                     # 45 deg lead-in at every bearing-pocket mouth: the bearing starts straight


def pocket_chamfer(p, d, axis, r):
    """Lead-in cone at a pocket mouth: p on the mouth face, d = +1/-1 into the pocket along axis, r = pocket radius."""
    a = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis]
    v = tuple(d * c for c in a)
    o = tuple(p[i] - v[i] * 0.05 for i in range(3))
    return Solid.make_cone(r + CHAMF + 0.05, r, CHAMF + 0.05, Plane(origin=o, z_dir=v))


# ============================== HINGES ==============================
def bearing_boss_y(c):
    x, z = c
    b = cyl_y(x, z, Y.BOSS_R, -Y.BOSS_W / 2, Y.BOSS_W / 2)
    b = b - cyl_y(x, z, BRG_D / 2, -Y.BOSS_W / 2 - 1, -Y.BOSS_W / 2 + BRG_W) - cyl_y(x, z, BRG_D / 2, Y.BOSS_W / 2 - BRG_W, Y.BOSS_W / 2 + 1)
    return b - cyl_y(x, z, SHOULDER_R, -Y.BOSS_W, Y.BOSS_W)


Y.bearing_boss_y = bearing_boss_y


def clevis_holes(part, c):
    """Hinge in a pair of cheeks: rings touch only the bearings' inner rings; outside, a countersink (+y) and a nut
    pocket (-y) in printed bosses. Countersunk M3 x 20, no washers."""
    x, z = c
    for sg in (1, -1):
        part = part + cyl_y(x, z, IR_R, *sorted((sg * CY0, sg * (CY0 - Y.PIV_GAP))))
    part = part + cyl_y(x, z, OUT_R, CY1 - 0.01, CY1 + H_HEAD) + cyl_y(x, z, OUT_R, -CY1 - H_NUT, -CY1 + 0.01)
    part = part - cyl_y(x, z, FREE_R, -CY1 - H_NUT - 1, CY1 + H_HEAD + 1)
    part = part - countersink((x, CY1 + H_HEAD, z), -1, "y")
    return part - Y.xz_poly(hex_xz(x, z, NUT_AF), -CY1 - H_NUT - 1, -CY1 - H_NUT + NUT_T)


Y.clevis_holes = clevis_holes


def disc_hub(part, cx, cz, face, sg, plate_t=Y.PLATE_T):
    """Hub ring on a fork plate (y-normal) that sits on a disc at y = sg*face: the plate is plate_t thick outward;
    the hub adds HUB_T; 4 countersunk M3 x 8 from outside."""
    y0 = sg * (face + plate_t)
    part = part + (cyl_y(cx, cz, Z.DISC_R, *sorted((y0 - sg * 0.01, y0 + sg * HUB_T))) - cyl_y(cx, cz, Z.DISC_SCREW_HEAD, -99, 99))
    for x, z in disc_pts(cx, cz):
        part = part - cyl_y(x, z, FREE_R, -99, 99) - countersink((x, y0 + sg * HUB_T, z), -sg, "y")
    return part


def clear_boss(part, c):
    """Re-cut a boss's bearing pockets and bore AFTER the link is joined to it. (v14/v15 cut them before the union,
    so the link's web plugged the bore of the arm's G1 boss and both follower bosses.)"""
    x, z = c
    part = part - cyl_y(x, z, BRG_D / 2, -Y.BOSS_W / 2 - 1, -Y.BOSS_W / 2 + BRG_W) - cyl_y(x, z, BRG_D / 2, Y.BOSS_W / 2 - BRG_W, Y.BOSS_W / 2 + 1)
    for sg in (1, -1):
        part = part - pocket_chamfer((x, sg * Y.BOSS_W / 2, z), -sg, "y", BRG_D / 2)
    return part - cyl_y(x, z, SHOULDER_R, -Y.BOSS_W, Y.BOSS_W)


# ============================== ARM ==============================
_arm_v14 = Y.make_arm
_foll_v14 = Y.make_follower


def make_arm():
    a = clear_boss(_arm_v14(), (Y.ARM_L, 0.0))
    for sg in (1, -1):
        a = disc_hub(a, Y.S1[0], Y.S1[1], Y.FACE, sg)
    return a


def make_follower():
    f = _foll_v14()
    for c in (Y.S2, (Y.ARM_L, Y.S2[1])):
        f = clear_boss(f, c)
    return f


Y.make_arm = make_arm
Y.make_follower = make_follower

# ============================== HEAD ==============================
_head_v14 = Y.make_head


def make_head():
    """v14 head + v16 hinges, the right claw as a clevis: column above (ring + nut slot), a thin lower arm below."""
    h = _head_v14()
    px, py = Y.PB
    # column: refill v14's nut slot and bore, swap the 623 ring for a 3x8x3 ring
    h = h + cyl_z(px, py, 5.5, 13.9, 16.9) + cyl_z(px, py, 2.2, 13.0, 24.5)       # no sealed bore left above the slot
    h = h - cyl_z(px, py, 3.0, Y.GEAR_T - 0.5, Y.GEAR_T + Y.PIV_GAP) + cyl_z(px, py, IR_R, Y.GEAR_T, Y.GEAR_T + Y.PIV_GAP + 0.01)
    # lower arm: from the +y cheek (x -34..-30.2, solid rim) under the claw's pivot
    arm = smooth(unary_union([Polygon([(-36.0, CY0), (-36.0, CY1), (-12.0, py + 5.5), (px, py + 6.0), (px + 4.0, py), (-12.0, CY0)]),
                              circ(px, py, 6.2)]), 0, 3)
    arm = Y.cut(arm, Y.win(arm, unary_union([circ(px, py, 8.5), Y.sbox(-60, -10, -27.0, 40)]), pitch=9.0, rim=2.2, axis=0.0))
    h = h + prism(arm, *LA_Z, spline=False)
    h = h + cyl_z(px, py, IR_R, LA_Z[1] - 0.01, CLAW_Z0)
    # bolt: countersunk from below, up through the claw into a nut in the column
    h = h - cyl_z(px, py, FREE_R, LA_Z[0] - 1, COL_NUT[1] + 0.6)
    h = h - countersink((px, py, LA_Z[0]), 1, "z")
    return h - box(px - NUT_AF / 2, px + 8, py - NUT_AF / 2, py + NUT_AF / 2, *COL_NUT)


Y.make_head = make_head


# ============================== CLAWS ==============================
def finish_claw(k, side):
    """Left: 4 countersunk M3 x 12 from below into the grip servo's output disc. Right: mirror, re-phase the teeth,
    one 3x8x3 bearing in the bottom and one in the top of the knuckle."""
    from build123d import mirror
    if side < 0:
        pa = Y.PA
        k = k - cyl_z(pa[0], pa[1], Z.DISC_SCREW_HEAD, Y.GEAR_T - 3.0, Y.GEAR_T + 1)
        for x, y in disc_pts(*pa):
            k = k - cyl_z(x, y, FREE_R, -8, Y.GEAR_T + 1) - cyl_z(x, y, CS_R + 0.15, -8, -1.0) - countersink((x, y, -1.0), 1, "z")
        return k
    k = mirror(k, about=Plane.XZ)
    gear_b = Y.involute_gear(W.GEAR_M, W.GEAR_Z, Y.PB[0], Y.PB[1], -90.0 + 180.0 / W.GEAR_Z, backlash=W.GEAR_BL)
    teeth_b = gear_b.intersection(W.sector(Y.PB, 30, -90 - 58, -90 + 58)).union(circ(Y.PB[0], Y.PB[1], Y.ROOT_R))
    old = W.sector(Y.PB, 30, -90 - 60, -90 + 60).difference(circ(Y.PB[0], Y.PB[1], Y.ROOT_R))
    k = k - prism(old, -0.01, Y.GEAR_T + 0.01, spline=False) + prism(teeth_b.intersection(old.buffer(0.5)), 0, Y.GEAR_T, spline=False)
    px, py = Y.PB
    k = k - cyl_z(px, py, BRG_D / 2, Y.GEAR_T - BRG_W, Y.GEAR_T + 1) - cyl_z(px, py, BRG_D / 2, CLAW_Z0 - 1, CLAW_Z0 + BRG_W)
    k = k - pocket_chamfer((px, py, Y.GEAR_T), -1, "z", BRG_D / 2) - pocket_chamfer((px, py, CLAW_Z0), 1, "z", BRG_D / 2)
    return k - cyl_z(px, py, SHOULDER_R, CLAW_Z0, Y.GEAR_T)


Y.finish_claw = finish_claw


# ============================== CRAB CLAWS (toothed V-jaws) ==============================
# The usual industrial answer for round parts: two V-shaped fingers facing each other hold a cylinder on four lines and
# centre it. Each claw is one tall solid block (z -34..3) with a 90 deg toothed V, like a machinist's V-block, and a
# short flat toothed fingertip. Sized for 200 ml bottles (46-50 mm) and 330 ml bottles (58-61 mm): it centres anything
# from 44 to 66 mm, and the fingertips pinch smaller things. Claw frame = left claw at phi 0 (head frame), pivot PA.
VJ_APEX, VJ_THB, VJ_AL, VJ_L = (46.0, -32.0), 88.0, 45.0, 37.0     # apex, bisector and half-angle (deg), face length
VJ_TH, VJ_TP, VJ_BAND = 1.3, 3.2, 2.0                               # teeth height / pitch, wall behind them (3.3 total)
PAD_L, PAD_T, PAD_TH, PAD_TP, NOTCH = 8.0, 3.6, 0.8, 2.4, 0.0       # fingertip (no notch)
VJ_RANGE = (44, 66)                                                 # diameters it centres
PHI_OPEN = -30.0


def _u(deg):
    return (math.cos(math.radians(deg)), math.sin(math.radians(deg)))


def _add(p, v, k=1.0):
    return (p[0] + k * v[0], p[1] + k * v[1])


def _rot_pa(p, ph):
    a = math.radians(ph)
    x, y = p[0] - Y.PA[0], p[1] - Y.PA[1]
    return (Y.PA[0] + x * math.cos(a) - y * math.sin(a), Y.PA[1] + x * math.sin(a) + y * math.cos(a))


def vj_geom():
    a = VJ_APEX
    uf, ur = _u(VJ_THB - VJ_AL), _u(VJ_THB + VJ_AL)
    return a, _add(a, uf, VJ_L), _add(a, ur, VJ_L), uf, ur


def phi_close():
    """Angle at which the two fingertip pads meet (front end of the V on the centre line)."""
    _, f0, _, _, _ = vj_geom()
    lo, hi = 0.0, 15.0
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if _rot_pa(f0, m)[1] < 0 else (lo, m)
    return round((lo + hi) / 2, 2)


def vj_grip(D):
    """(phi, centre x) at which a round object of diameter D sits in both V's on the centre line."""
    r = D / 2.0
    d = r / math.sin(math.radians(VJ_AL))
    def cy(ph):
        ap = _rot_pa(VJ_APEX, ph)
        return ap[1] + d * math.sin(math.radians(VJ_THB + ph))
    lo, hi = PHI_OPEN - 6, phi_close() + 6
    for _ in range(80):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if cy(m) < 0 else (lo, m)
    ph = (lo + hi) / 2
    ap = _rot_pa(VJ_APEX, ph)
    return round(ph, 2), round(ap[0] + d * math.cos(math.radians(VJ_THB + ph)), 2)


def toothed_strip(p0, p1, nout, th, pitch, band):
    """Band behind the line p0-p1: tooth tips on the line, roots th outward, back edge th + band outward."""
    L = math.dist(p0, p1)
    n = max(2, int(L / pitch))
    pts = []
    for i in range(2 * n + 1):
        t = i / (2 * n)
        q = (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t)
        pts.append(q if i % 2 else _add(q, nout, th))
    w = th + band
    return Polygon(pts + [_add(p1, nout, w), _add(p0, nout, w)]).buffer(0)


def vj_plans():
    """2D plan pieces of the LEFT claw at phi 0: V band, pad, ribs (points), arm."""
    a, f0, r0, uf, ur = vj_geom()
    nf, nr = (uf[1], -uf[0]), (-ur[1], ur[0])          # outward normals (away from the V's inside)
    b = _u(VJ_THB)
    w = VJ_TH + VJ_BAND
    band = unary_union([toothed_strip(a, f0, nf, VJ_TH, VJ_TP, VJ_BAND), toothed_strip(r0, a, nr, VJ_TH, VJ_TP, VJ_BAND),
                        MultiPoint([a, _add(a, nf, w), _add(a, b, -w / math.sin(math.radians(VJ_AL))), _add(a, nr, w)]).convex_hull])
    band = band.buffer(0.03, join_style=2).buffer(-0.03, join_style=2)          # fuse the three pieces
    phc = phi_close()
    up = _u(-phc)
    npad = (up[1], -up[0])
    pad = toothed_strip(_add(f0, up, -1.0), _add(f0, up, PAD_L), npad, PAD_TH, PAD_TP, PAD_T - PAD_TH)
    c = _add(f0, up, PAD_L / 2)
    if NOTCH > 0:
        pad = pad.difference(Polygon([_add(c, up, -NOTCH), _add(c, up, NOTCH), _add(c, npad, NOTCH)]))
    pad = unary_union([pad, MultiPoint([f0, _add(f0, nf, w), _add(f0, npad, PAD_T), _add(f0, up, 2.0)]).convex_hull])
    tip = _add(_add(f0, up, PAD_L), npad, PAD_T / 2)
    pad = unary_union([pad, circ(tip[0], tip[1], PAD_T / 2 - 0.05).intersection(
        MultiPoint([_add(f0, up, PAD_L - 0.5), _add(f0, up, PAD_L + 5), _add(_add(f0, up, PAD_L + 5), npad, PAD_T),
                    _add(_add(f0, up, PAD_L - 0.5), npad, PAD_T)]).convex_hull)])
    ribs = [(_add(_add(r0, ur, -VJ_L / 2), nr, VJ_TH + 0.6), nr, ur), (_add(_add(a, uf, VJ_L / 2), nf, VJ_TH + 0.6), nf, uf),
            (_add(a, b, -(VJ_TH + 0.6) / math.sin(math.radians(VJ_AL))), (-b[0], -b[1]), (b[1], -b[0]))]
    # arm: knuckle -> rear end of the V, bowed outward, its inner edge never above the V line
    rc = _add(r0, nr, 3.5)
    arm = []
    for t in np.linspace(0, 1, 40):
        x = Y.PA[0] + (rc[0] - Y.PA[0]) * t
        y = Y.PA[1] + (rc[1] - Y.PA[1]) * t - 5.0 * math.sin(math.pi * t)
        arm.append((x, y, 7.0 - 3.5 * t))
    arm = Polygon([(x, y + hw) for x, y, hw in arm] + [(x, y - hw) for x, y, hw in reversed(arm)]).buffer(0)
    pad = pad.buffer(0.03, join_style=2).buffer(-0.03, join_style=2)
    return band, pad, ribs, arm


FINGER_Z = (-12.0, 3.0)          # crab finger height (the knuckle stays z -3..8)
SKIN = 1.8                        # top and bottom skins of the hollow finger
Y.RING_Z = ((-3.0, 3.0), (FINGER_Z[0], FINGER_Z[0] + 6.0))
PALM_R = 14.0                     # inside this radius from the pivot the claw stays thin (head's lower arm, gears)


def _mid(p, q):
    return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)


def crab_body():
    return crab_outline()[0]


def crab_outline():
    """Outline of one crab finger (LEFT claw, phi 0): a curved shell, thick at the base, bulging behind the V and
    tapering to the fingertip, joined to the knuckle by a palm. The toothed V and fingertip are its inner edge."""
    a, f0, r0, uf, ur = vj_geom()
    nf, nr = (uf[1], -uf[0]), (-ur[1], ur[0])
    b = _u(VJ_THB)
    up = _u(-PHC)
    npad = (up[1], -up[0])
    tend = _add(f0, up, PAD_L)
    sa = math.sin(math.radians(VJ_AL))
    ins = [_add(r0, nr, 0.65), _add(a, b, -0.65 / sa), _add(f0, nf, 0.65), _add(tend, npad, 0.65)]
    # the back of the finger: one circular arc from the palm, round behind the V, into the fingertip
    p1 = (Y.PA[0] + 10 * math.cos(math.radians(-62)), Y.PA[1] + 10 * math.sin(math.radians(-62)))
    p2 = _add(a, b, -7.5)
    p3 = _add(tend, npad, 2.8)
    ax_, ay_ = p1; bx_, by_ = p2; cx_, cy_ = p3
    dd = 2 * (ax_ * (by_ - cy_) + bx_ * (cy_ - ay_) + cx_ * (ay_ - by_))
    ux = ((ax_ ** 2 + ay_ ** 2) * (by_ - cy_) + (bx_ ** 2 + by_ ** 2) * (cy_ - ay_) + (cx_ ** 2 + cy_ ** 2) * (ay_ - by_)) / dd
    uy = ((ax_ ** 2 + ay_ ** 2) * (cx_ - bx_) + (bx_ ** 2 + by_ ** 2) * (ax_ - cx_) + (cx_ ** 2 + cy_ ** 2) * (bx_ - ax_)) / dd
    rr = math.dist((ux, uy), p1)
    t1, t3 = math.atan2(ay_ - uy, ax_ - ux), math.atan2(cy_ - uy, cx_ - ux)
    t2 = math.atan2(by_ - uy, bx_ - ux)
    ts = np.unwrap([t1, t2, t3])                        # p1 -> p2 -> p3 the short way round
    arc = [(ux + rr * math.cos(t), uy + rr * math.sin(t)) for t in np.linspace(ts[0], ts[2], 60)]
    shell = Polygon(ins + arc[::-1]).buffer(0)
    pc = _add(r0, nr, 5.0)
    palm = MultiPoint([(Y.PA[0] + 10 * math.cos(t), Y.PA[1] + 10 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 48)] +
                      [(pc[0] + 5 * math.cos(t), pc[1] + 5 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 48)]).convex_hull
    body = unary_union([shell, palm]).buffer(2.5, join_style=1).buffer(-2.5, join_style=1)
    return body.buffer(-1.5, join_style=1).buffer(1.5, join_style=1), arc, (ux, uy)


def prisms(geom, z0, z1):
    """Extrude a Polygon or every piece of a MultiPolygon."""
    out = None
    for g in getattr(geom, "geoms", [geom]):
        if g.area < 0.05:
            continue
        p = prism(g, z0, z1, spline=False)
        out = p if out is None else out + p
    return out


def make_claw_teeth(side):
    """Light crab claw. The finger is hollow: the toothed V wall and the fingertip run full height (z -12..3), joined
    by a 1.8 mm top skin and bottom skin cut with S-diamond windows and by slim posts along the curved back. The
    palm and the knuckle's root disc get the same windows, around the gear teeth, the hub and the screw bosses."""
    k = Y.knuckle()
    band, pad, ribs, arm = vj_plans()
    body, arc, cen = crab_outline()
    palm_c = circ(Y.PA[0], Y.PA[1], PALM_R)
    # posts along the back, 2 mm in from the edge
    posts = []
    for f in (0.30, 0.50, 0.68, 0.84):
        p = arc[int(f * (len(arc) - 1))]
        d = math.dist(p, cen)
        q = (p[0] + (cen[0] - p[0]) / d * 2.2, p[1] + (cen[1] - p[1]) / d * 2.2)
        posts.append(circ(q[0], q[1], 1.5))
    walls = unary_union([band, pad] + posts)
    tall = body.difference(palm_c)
    keep = unary_union([band.buffer(0.4), pad.buffer(0.6)] + [pp.buffer(0.9) for pp in posts] + [palm_c.buffer(1.5)])
    skin = tall
    for w in PT.s_diamond(tall, keep, pitch=7.0, web=1.8, rim=2.0, angle=60, amp=0.06, round_r=1.2, min_area=6):
        skin = skin.difference(w)
    z0, z1 = FINGER_Z
    k = k + prisms(skin, z0, z0 + SKIN) + prisms(skin, z1 - SKIN, z1)
    k = k + prisms(walls, z0, z1)
    # palm (z -3..3) and knuckle root disc (z 0..8): windows straight through both
    thin = unary_union([body.intersection(palm_c.buffer(0.5)), circ(Y.PA[0], Y.PA[1], 9.0)])
    k = k + prisms(thin, -3.0, 3.0)
    hub = unary_union([thin, circ(Y.PA[0], Y.PA[1], Y.ROOT_R)])
    hkeep = unary_union([W.sector(Y.PA, 30, 90 - 64, 90 + 64), circ(Y.PA[0], Y.PA[1], 6.8)] +
                        [circ(x, y, 4.4) for x, y in disc_pts(*Y.PA)] + [tall.buffer(1.5)])
    for w in PT.s_diamond(hub, hkeep, pitch=6.5, web=1.8, rim=1.8, angle=60, amp=0.06, round_r=1.0, min_area=5):
        k = k - prism(w, -4.0, Y.GEAR_T + 1.0, spline=False)
    return finish_claw(k, side)


Y.make_claw_teeth = make_claw_teeth
PHC = phi_close()
Y.PHI_T = (PHI_OPEN, PHC)
Y.TIP_T = _add(vj_geom()[1], _u(-PHC), PAD_L / 2)                  # middle of the pad's face
Y.XB = vj_grip(65.0)[1]
Y.OPTIONS["teeth"] = (Y.PHI_T, (PHI_OPEN, vj_grip(66)[0], vj_grip(59)[0], vj_grip(48)[0], vj_grip(44)[0], 0.0, PHC))
_check_tasks = Y.check_tasks


def check_tasks():
    """v14 tasks, without its fixed 65 mm bottle for the toothed jaws (grip_table() checks every size instead)."""
    out = []
    for kind, opt, param, pairs in _check_tasks():
        if kind == "grip" and opt == "teeth":
            pairs = [pr for pr in pairs if "bottle" not in pr]
        out.append((kind, opt, param, pairs))
    return out


Y.check_tasks = check_tasks


def grip_table(Ds=(44, 46, 47, 48, 50, 52, 55, 58, 59, 60, 61, 62, 64, 65, 66)):
    """For each diameter: claw angle, object centre, and a plan check at that angle - the object touches both faces of
    both V's, nothing else of either claw, and it slid in through the open jaws."""
    band, pad, ribs, arm = vj_plans()
    from shapely import affinity
    left = unary_union([band, pad, crab_body(), circ(Y.PA[0], Y.PA[1], Y.ROOT_R + 2.5)])
    a, f0, r0, uf, ur = vj_geom()
    rows = []
    for D in Ds:
        ph, cx = vj_grip(D)
        L = affinity.rotate(left, ph, origin=Y.PA)
        both = unary_union([L, affinity.scale(L, 1, -1, origin=(0, 0))])
        c = Point(cx, 0.0)
        inside = c.buffer(D / 2 - 0.3, 128)
        overlap = both.intersection(inside).area
        faces = [LineString([_rot_pa(r0, ph), _rot_pa(a, ph)]), LineString([_rot_pa(a, ph), _rot_pa(f0, ph)])]
        gaps = [round(fc.distance(c) - D / 2, 2) for fc in faces]
        Lo = affinity.rotate(left, PHI_OPEN, origin=Y.PA)
        lane = unary_union([c.buffer(D / 2 + 1.0, 64), Polygon([(cx, -D / 2 - 1), (400, -D / 2 - 1), (400, D / 2 + 1), (cx, D / 2 + 1)])])
        mouth = unary_union([Lo, affinity.scale(Lo, 1, -1, origin=(0, 0))]).intersection(lane).area
        rows.append({"D": D, "phi": ph, "centre_x": cx, "overlap_mm2": round(overlap, 2), "face_gap_mm": gaps,
                     "clear_of_head_mm": round(cx - D / 2 - 10.0, 1), "blocked_entry_mm2": round(mouth, 2),
                     "pad_gap_mm": round(-2 * _rot_pa(Y.TIP_T, ph)[1], 1)})
    return rows


# ============================== BASE ==============================
def make_base(swivel):
    """v14 base with v16 hinges. Swivel: flipped servo - bolted to the output disc from below, the top (idler) disc only
    centres in a collar. Fixed: car holes clear of the servo cup."""
    c = Y.CUP_CLR
    CW, CHEEK_Y, FLOOR_Z, S2 = Y.CW, Y.CHEEK_Y, Y.FLOOR_Z, Y.S2
    b = Y.windowed_cup(-30.2, -17.0, (-20 - c, -10 - c), (20 + c, 10 + c), "y", (-23.5, 0.0, "b"))
    b = b + cyl_z(-23.5, 0.0, 4.2, 10 + c + CW - 0.01, 10 + c + 5.6)
    b = b - cyl_z(-23.5, 0.0, FREE_R, 10 + c - 0.5, 10 + c + 6) - box(-23.5 - NUT_AF / 2, -15.5, -NUT_AF / 2, NUT_AF / 2, 10 + c + 2.3, 10 + c + 4.9)
    cheek = smooth(unary_union([circ(*S2, Y.BOSS_R + 0.5), sbox(-32.2, FLOOR_Z[1] - 0.5, -9.0, -10.6), sbox(-12.0, S2[1] - 5, 0.0, -10.6)]), 6, 2)
    cheek = Y.cut(cheek, Y.win(cheek, unary_union([circ(*S2, 10.5), sbox(-50, -80, 20, FLOOR_Z[1] + 2.5), sbox(-50, -14, 20, 0)]), pitch=10.0, axis=90.0))
    for sg in (1, -1):
        b = b + Y.xz_poly(cheek, *sorted((sg * CHEEK_Y[0], sg * CHEEK_Y[1])))
    b = clevis_holes(b, S2)
    yx, yy = Y.YAW_XY
    holes = [(-37.5, -16.0), (-37.5, 16.0), (-14.0, -18.0), (-14.0, 18.0)]
    floor = smooth(sbox(-42.0, -23.0, -9.0, 23.0), 0, 6)                         # covers the collar / the back car holes
    fkeep = unary_union([sbox(-60, -CHEEK_Y[1] - 1.5, 20, CHEEK_Y[1] + 1.5)] + ([circ(yx, yy, 12.5)] if swivel else [circ(x, y, 4.8) for x, y in holes]))
    floor = Y.cut(floor, Y.win(floor, fkeep, pitch=10.0, axis=0.0, centre=(-21.5, 0)))
    if not swivel:
        floor = floor.difference(unary_union([circ(x, y, FREE_R) for x, y in holes]))
    b = b + prism(floor, *FLOOR_Z, spline=False)
    back = smooth(sbox(-20 - c - CW, FLOOR_Z[1] - 0.5, 20 + c + CW, -10 - c - CW + 0.1), 0, 2)
    back = Y.cut(back, Y.win(back, unary_union([sbox(-60, -80, 60, FLOOR_Z[1] + 2.5), sbox(-CHEEK_Y[1] - 1, -80, CHEEK_Y[1] + 1, 0)]), pitch=9.0, rim=2.2, axis=90.0))
    b = b + Y.yz_poly(back, -32.2, -30.2)
    if not swivel:
        for x, y in holes:
            b = b - countersink((x, y, FLOOR_Z[1]), -1, "z")
        return b
    # top (idler) disc: centring collar, no screws
    b = b + (cyl_z(yx, yy, Z.DISC_R + 0.2 + 2.0, FLOOR_Z[0] - 1.2, FLOOR_Z[0] + 0.01) - cyl_z(yx, yy, Z.DISC_R + 0.2, FLOOR_Z[0] - 2, FLOOR_Z[0]))
    b = b - cyl_z(yx, yy, Z.DISC_SCREW_HEAD, FLOOR_Z[0] - 1, FLOOR_Z[0] + 2.0)
    b = b - cyl_z(yx, yy, 2.0, FLOOR_Z[0] - 1, FLOOR_Z[1] + 0.5)     # vent: no suction cup under the floor when printing
    # bottom (output) disc: web down the front + an arm under it, 4 countersunk M3 x 8 from below
    web = smooth(sbox(yy - 8.0, Y.YAW_BOT - 3.5, yy + 8.0, FLOOR_Z[0] + 0.5), 0, 3)
    web = Y.cut(web, Y.win(web, None, pitch=9.0, rim=2.4, axis=90.0))
    b = b + Y.yz_poly(web, yx + 16.0, yx + 19.5)
    arm = smooth(unary_union([circ(yx, yy, 12.0), sbox(yx, yy - 8.0, yx + 19.5, yy + 8.0)]), 0, 2).difference(disc_pattern(yx, yy))
    b = b + prism(arm, Y.YAW_BOT - 3.5, Y.YAW_BOT, spline=False)
    zb = Y.YAW_BOT - 3.5 - HUB_T
    b = b + (cyl_z(yx, yy, Z.DISC_R, zb, Y.YAW_BOT - 3.5 + 0.01) - cyl_z(yx, yy, Z.DISC_SCREW_HEAD, zb - 1, Y.YAW_BOT + 1))
    b = b - cyl_z(yx, yy, Z.DISC_SCREW_HEAD, Y.YAW_BOT - 2.0, Y.YAW_BOT + 1)
    for x, y in disc_pts(yx, yy):
        b = b - cyl_z(x, y, FREE_R, zb - 1, Y.YAW_BOT + 1) - countersink((x, y, zb), 1, "z")
    return b


Y.make_base = make_base


def yaw_servo_loc():
    """Flipped: output disc at the bottom (same envelope - the case and discs are symmetric)."""
    return Plane(origin=(Y.YAW_XY[0], Y.YAW_XY[1], Y.YAW_C), x_dir=(1, 0, 0), z_dir=(0, 0, -1)).location


Y.yaw_servo_loc = yaw_servo_loc
_ped_v14 = Y.make_pedestal


def make_pedestal():
    """v14 pedestal (floor 1.5 mm lower for the base's hub ring), car holes countersunk from the top."""
    p = _ped_v14()
    yx, yy = Y.YAW_XY
    for x, y in [(yx - 36.0, yy - 22.0), (yx - 36.0, yy + 22.0), (yx + 18.0, yy - 22.0), (yx + 18.0, yy + 22.0)]:
        p = p - countersink((x, y, Y.PED_FLOOR[1]), -1, "z")
    return p


Y.make_pedestal = make_pedestal


# ============================== FIT TEST ==============================
CAL_X = (8.0, 70.0)             # fit_test: crossbar back face .. block end = 62.00 mm (calibrates X/Y shrinkage)
NUT_TRY = (5.6, 5.7, 5.8)       # nut pockets on the fit test (the parts use NUT_AF)
HOLE_TRY = (3.3, 3.4, 3.5)      # M3 clearance holes on the fit test (the parts use M3_FREE)


def make_fit_test():
    """Calibration coupon. Disc gauge (sits on both discs of a real servo, 4 countersunk holes; pad faces 51.60 apart
    inside, 56.60 outside), three 3x8x3 pockets (8.05 / 8.15 / 8.25 = 1-3 notches), and a block with three nut pockets
    (5.6 / 5.7 / 5.8 AF) with countersinks and three M3 holes (3.3 / 3.4 / 3.5), rows marked 1-3 dimples.
    Crossbar back face to block end = 62.00 mm."""
    g = None
    pad = circ(0, 0, 11.0).difference(disc_pattern(0, 0))
    for sg in (1, -1):
        p = Y.xz_poly(pad, *sorted((sg * Y.FACE, sg * (Y.FACE + 2.5))))
        for x, z in disc_pts(0, 0):
            p = p - countersink((x, sg * (Y.FACE + 2.5), z), -sg, "y")
        g = p if g is None else g + p
    g = g + box(CAL_X[0], 13.0, -Y.FACE - 2.5, Y.FACE + 2.5, -3.5, 3.5)
    g = g + box(13.0 - 0.01, 48.5, -1.75, 1.75, -2.5, 2.5)
    for k, d in enumerate((8.05, 8.15, 8.25)):
        x = 20.0 + 11 * k
        g = g + cyl_y(x, 0, 5.6, -1.75, 1.75) - cyl_y(x, 0, d / 2, -3, 3) - pocket_chamfer((x, 1.75, 0), -1, "y", d / 2)
        for n in range(k + 1):
            g = g - box(x - 2.5 + 1.6 * n, x - 2.0 + 1.6 * n, -3, 3, 4.6, 6.0)
    blk = box(48.0, CAL_X[1], -H_NUT, H_HEAD, -11.0, 11.0)
    for k, (zr, af, hd) in enumerate(zip((7.0, 0.0, -7.0), NUT_TRY, HOLE_TRY)):
        blk = blk - cyl_y(54.0, zr, FREE_R, -H_NUT - 1, H_HEAD + 1) - countersink((54.0, H_HEAD, zr), -1, "y")
        blk = blk - Y.xz_poly(hex_xz(54.0, zr, af, flats_tb=True), -H_NUT - 1, -H_NUT + NUT_T)
        blk = blk - cyl_y(64.0, zr, hd / 2, -H_NUT - 1, H_HEAD + 1)
        for n in range(k + 1):
            blk = blk - box(48.9 + 1.2 * n, 49.5 + 1.2 * n, H_HEAD - 0.6, H_HEAD + 1, zr - 0.5, zr + 0.5)
    return g + blk


Y.make_fit_test = make_fit_test


# ============================== BOLT PATHS ==============================
def bolt_paths():
    """Every screw's path (r 1.4) in the part it passes through: must be empty. (part, label, solid)."""
    B, yx, yy = 1.4, *Y.YAW_XY
    c = Y.CUP_CLR
    out = [("arm", "G1 bore", cyl_y(Y.ARM_L, 0, B, -Y.BOSS_W / 2 - 0.5, Y.BOSS_W / 2 + 0.5))]
    for sg in (1, -1):
        for k, (x, z) in enumerate(disc_pts(*Y.S1)):
            out.append(("arm", f"disc screw {'+' if sg > 0 else '-'}y {k}", cyl_y(x, z, B, *sorted((sg * Y.FACE, sg * (Y.FACE + Y.PLATE_T + HUB_T + 0.5))))))
    for cc in (Y.S2, (Y.ARM_L, Y.S2[1])):
        out.append(("follower", f"bore {cc}", cyl_y(*cc, B, -Y.BOSS_W / 2 - 0.5, Y.BOSS_W / 2 + 0.5)))
    for g in (Y.G1H, Y.G2H):
        out.append(("head", f"hinge {g}", cyl_y(*g, B, -CY1 - H_NUT - 0.5, CY1 + H_HEAD + 0.5)))
    out.append(("head", "jaw_right screw", cyl_z(*Y.PB, B, LA_Z[0] - 0.5, COL_NUT[1] + 0.5)))
    yb0 = Y.PA[1] - 10 - c
    out.append(("head", "set screw", cyl_y(-23.5, Y.GRIP_C, B, yb0 - 6.1, yb0)))
    for base in ("base", "base_fixed"):
        out.append((base, "S2 hinge", cyl_y(*Y.S2, B, -CY1 - H_NUT - 0.5, CY1 + H_HEAD + 0.5)))
        out.append((base, "set screw", cyl_z(-23.5, 0.0, B, 10 + c, 10 + c + 6.1)))
    for x, y in [(-37.5, -16.0), (-37.5, 16.0), (-14.0, -18.0), (-14.0, 18.0)]:
        out.append(("base_fixed", f"car {x},{y}", cyl_z(x, y, B, Y.FLOOR_Z[0] - 0.5, Y.FLOOR_Z[1] + 0.5)))
    zb = Y.YAW_BOT - 3.5 - HUB_T
    for k, (x, y) in enumerate(disc_pts(yx, yy)):
        out.append(("base", f"swivel disc screw {k}", cyl_z(x, y, B, zb - 0.5, Y.YAW_BOT)))
    for x, y in [(yx - 36.0, yy - 22.0), (yx - 36.0, yy + 22.0), (yx + 18.0, yy - 22.0), (yx + 18.0, yy + 22.0)]:
        out.append(("pedestal", f"car {x},{y}", cyl_z(x, y, B, Y.PED_FLOOR[0] - 0.5, Y.PED_FLOOR[1] + 0.5)))
    y1 = yy + 10 + c
    out.append(("pedestal", "set screw", cyl_y(yx - 23.5, Y.YAW_C, B, y1, y1 + 6.1)))
    for jl in ("jaw_l", "jaw_l_t"):
        for k, (x, y) in enumerate(disc_pts(*Y.PA)):
            out.append((jl, f"disc screw {k}", cyl_z(x, y, B, -1.2, Y.GEAR_T)))
    for jr in ("jaw_r", "jaw_r_t"):
        out.append((jr, "pivot", cyl_z(*Y.PB, B, CLAW_Z0 - 0.5, Y.GEAR_T + 0.5)))
    return out


_run_checks = Y.run_checks


def run_checks(P):
    rep = _run_checks(P)
    res = []
    for part, label, sol in bolt_paths():
        v = (P[part] & sol).volume
        res.append({"part": part, "path": label, "blocked_mm3": round(v, 3)})
    bad = [r for r in res if r["blocked_mm3"] > 0.01]
    print(f"bolt paths: {len(res)} checked, {len(bad)} blocked", flush=True)
    for r in bad:
        print("   BLOCKED", r)
    rep["bolt_paths"] = res
    rep["bolt_paths_blocked"] = bad
    return rep


Y.run_checks = run_checks


# ============================== HARDWARE PLACEMENT (assembly guide) ==============================
CAR_T = 3.0                     # RC car deck under the base / pedestal, for the guide only


def hardware_list():
    """Every screw, nut and bearing at the assembled pose (theta 0, phi 0, swivel 0), world frame, mm.
    screw: p = head top centre, d = unit vector head -> tip, L = length. nut: p = centre, d = axis, ins = direction
    it moves while going in. bearing: p = centre, d = axis, ins = press direction."""
    ho = Y.head_origin(0.0)
    c = Y.CUP_CLR
    out = []

    def tr(p, frame):
        return [round(p[i] + (ho[i] if frame == "head" else 0.0), 3) for i in range(3)]

    def add(kind, step, p, d, label, frame="world", build="AB", grip="both", **kw):
        out.append({"kind": kind, "step": step, "p": tr(p, frame), "d": list(d), "label": label, "build": build, "grip": grip,
                    "frame": frame, **kw})

    yx, yy = Y.YAW_XY
    # 1 bearings
    for cc, frame, nm in (((Y.ARM_L, 0.0), "world", "arm G1 boss"), (Y.S2, "world", "follower S2 end"), ((Y.ARM_L, Y.S2[1]), "world", "follower G2 end")):
        for sg in (1, -1):
            add("bearing", "bearings", (cc[0], sg * (Y.BOSS_W / 2 - BRG_W / 2), cc[1]), (0, -sg, 0), f"3x8x3 bearing, {nm}", frame, ins=[0, -sg, 0])
    px, py = Y.PB
    add("bearing", "bearings", (px, py, Y.GEAR_T - BRG_W / 2), (0, 0, 1), "3x8x3 bearing, jaw_right top", "head", ins=[0, 0, -1])
    add("bearing", "bearings", (px, py, CLAW_Z0 + BRG_W / 2), (0, 0, 1), "3x8x3 bearing, jaw_right bottom", "head", ins=[0, 0, 1])
    # 3A pedestal + swivel
    car_a = Y.PED_FLOOR[0]
    for x, y in [(yx - 36.0, yy - 22.0), (yx - 36.0, yy + 22.0), (yx + 18.0, yy - 22.0), (yx + 18.0, yy + 22.0)]:
        add("screw", "pedestal", (x, y, Y.PED_FLOOR[1]), (0, 0, -1), "M3 x 12 countersunk, pedestal to car", L=12, build="A")
        add("nut", "pedestal", (x, y, car_a - CAR_T - 1.2), (0, 0, 1), "M3 nut, under the car", build="A", ins=[0, 0, 1])
    zb = Y.YAW_BOT - 3.5 - HUB_T
    for x, y in disc_pts(yx, yy):
        add("screw", "swivel", (x, y, zb), (0, 0, 1), "M3 x 8 countersunk, base to the swivel servo's output disc", L=8, build="A")
    y1 = yy + 10 + c
    add("screw", "swivel", (yx - 23.5, y1 - 0.2 + 8.0, Y.YAW_C), (0, -1, 0), "M3 x 8, set screw (pedestal cup)", L=8, build="A")
    add("nut", "swivel", (yx - 23.5, y1 + 2.3 + 1.2, Y.YAW_C), (0, 1, 0), "M3 nut in the pedestal cup's slot", build="A", ins=[0, 0, -1])
    # 3B fixed base
    for x, y in [(-37.5, -16.0), (-37.5, 16.0), (-14.0, -18.0), (-14.0, 18.0)]:
        add("screw", "base_fixed", (x, y, Y.FLOOR_Z[1]), (0, 0, -1), "M3 x 12 countersunk, base to car", L=12, build="B")
        add("nut", "base_fixed", (x, y, Y.FLOOR_Z[0] - CAR_T - 1.2), (0, 0, 1), "M3 nut, under the car", build="B", ins=[0, 0, 1])
    # 4 lift servo + arm
    add("screw", "lift", (-23.5, 0.0, 10.0 + 8.0), (0, 0, -1), "M3 x 8, set screw (base cup)", L=8)
    add("nut", "lift", (-23.5, 0.0, 10 + c + 2.3 + 1.2), (0, 0, 1), "M3 nut in the base cup's slot", ins=[-1, 0, 0])
    for sg in (1, -1):
        for x, z in disc_pts(*Y.S1):
            add("screw", "lift", (x, sg * (Y.FACE + Y.PLATE_T + HUB_T), z), (0, -sg, 0), "M3 x 8 countersunk, arm to lift-servo disc", L=8)
    # 5 follower at S2
    add("screw", "follower", (Y.S2[0], CY1 + H_HEAD, Y.S2[1]), (0, -1, 0), "M3 x 20 countersunk, hinge S2", L=20)
    add("nut", "follower", (Y.S2[0], -CY1 - 1.2, Y.S2[1]), (0, 1, 0), "M3 nut in the S2 hex pocket", ins=[0, 1, 0])
    # 6 head sub-assembly
    yb0 = Y.PA[1] - 10 - c
    add("screw", "head", (-23.5, Y.PA[1] - 10.0 - 8.0, Y.GRIP_C), (0, 1, 0), "M3 x 8, set screw (head cup)", "head", L=8)
    add("nut", "head", (-23.5, yb0 - 2.3 - 1.2, Y.GRIP_C), (0, 1, 0), "M3 nut in the head cup's slot", "head", ins=[0, 0, -1])
    add("nut", "head", (px, py, COL_NUT[0] + 1.2), (0, 0, 1), "M3 nut in the column slot", "head", ins=[-1, 0, 0])
    add("screw", "head", (px, py, LA_Z[0]), (0, 0, 1), "M3 x 20 countersunk, jaw_right pivot", "head", L=20)
    for x, y in disc_pts(*Y.PA):
        add("screw", "head", (x, y, -1.0), (0, 0, 1), "M3 x 12 countersunk, jaw_left to grip-servo disc", "head", L=12)
    # 7 head onto arm
    for g, nm in ((Y.G1H, "G1"), (Y.G2H, "G2")):
        add("screw", "head_on_arm", (g[0], CY1 + H_HEAD, g[1]), (0, -1, 0), f"M3 x 20 countersunk, hinge {nm}", "head", L=20)
        add("nut", "head_on_arm", (g[0], -CY1 - 1.2, g[1]), (0, 1, 0), f"M3 nut in the {nm} hex pocket", "head", ins=[0, 1, 0])
    return {"items": out, "head_origin": list(ho), "car": {"A_top": Y.PED_FLOOR[0], "B_top": Y.FLOOR_Z[0], "t": CAR_T},
            "fits": FITS}


FITS = [  # (what, printed size, hardware size, note)
    ["Bearing pocket", f"Ø{BRG_D:.2f} x {BRG_W:.1f} deep, 0.4 mm lead-in", "3x8x3 bearing, Ø8.00 x 3", "light press; fit_test 1-3 notches = 8.05 / 8.15 / 8.25"],
    ["Bore between bearings", f"Ø{2 * SHOULDER_R:.1f}", "outer ring ID ~6.7", "clears the shields, stops the outer rings"],
    ["Inner-ring rings", f"Ø{2 * IR_R:.1f} x {Y.PIV_GAP:.1f} high", "inner ring ~Ø4.4-5", "press only the inner ring"],
    ["Side gap at every pivot", f"{Y.PIV_GAP:.1f} mm", "", "moving part never rubs the cheek"],
    ["M3 clearance hole", f"Ø{Y.M3_FREE:.1f}", "M3 screw Ø3.0", "fit_test rows: 3.3 / 3.4 / 3.5"],
    ["Countersink", f"Ø{2 * CS_R:.1f} top, 90°", "flat head Ø5.5-6.0", "head sits flush"],
    ["Nut pocket", f"{NUT_AF:.1f} across flats x {NUT_T:.1f} deep", "M3 nut 5.5 AF x 2.4", "fit_test rows: 5.6 / 5.7 / 5.8"],
    ["Servo cup", f"{40 + 2 * Y.CUP_CLR:.1f} x {20 + 2 * Y.CUP_CLR:.1f}", "RDS3225 case 40 x 20", f"{Y.CUP_CLR:.1f} mm per side"],
    ["Disc gauge, inside", f"{2 * Y.FACE:.2f}", "servo disc face to disc face", "must match your servo"],
    ["Gear mesh", "teeth 0.25 thin, centres +0.3", "", "about 0.7 mm backlash"],
]

ORIENT = {  # kit file -> rotations (axis, deg) applied in order to the exported STL; then dropped to z = 0
    "tough_resin/fit_test.stl": [("x", 90), ("x", 15)],
    "tough_resin/arm.stl": [("y", 30), ("x", 15)],
    "tough_resin/follower.stl": [("y", 30), ("x", 15)],
    "tough_resin/head.stl": [("y", -90), ("x", 20)],
    "tough_resin/base.stl": [("y", -90), ("x", 15)],
    "tough_resin/pedestal.stl": [("y", -90), ("x", 15)],
    "gripper_silicone/jaw_left.stl": [("x", 30)],
    "gripper_silicone/jaw_right.stl": [("x", -30)],              # mirror of jaw_left: knuckle up
    "gripper_teeth/jaw_left.stl": [("y", 45)],              # crab claw: half the layer area of a 30 deg tilt
    "gripper_teeth/jaw_right.stl": [("y", 45)],              # crab claw: half the layer area of a 30 deg tilt
}


def orient_kits():
    """Re-save the kit STLs pre-oriented for a resin printer: tilted, every blind cavity opening upward, lowest point at
    z = 0, centred. Records height, footprint and largest layer area per file."""
    import json
    import numpy as np
    import trimesh
    ax = {"x": [1, 0, 0], "y": [0, 1, 0], "z": [0, 0, 1]}
    allinfo = {}
    for kit in ("with_swivel", "no_swivel"):
        info = allinfo[kit] = {}
        d = os.path.join(Y.ROOT, "print_kit", kit)
        for rel, rots in ORIENT.items():
            fp = os.path.join(d, rel)
            if not os.path.exists(fp):
                continue
            m = trimesh.load(fp)
            for a, deg in rots:
                m.apply_transform(trimesh.transformations.rotation_matrix(math.radians(deg), ax[a]))
            lo, hi = m.bounds
            m.apply_translation([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])
            m.export(fp)
            h = float(m.bounds[1][2])
            areas = []
            for z in np.arange(0.5, h, 1.0):
                s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
                if s is not None:
                    g = None
                    for e in s.discrete:
                        if len(e) > 3:
                            q = Polygon(e[:, :2]).buffer(0)
                            g = q if g is None else g.symmetric_difference(q)
                    areas.append(0.0 if g is None else float(g.area))
            info[rel] = {"rotations": rots, "height_mm": round(h, 1), "footprint_mm": [round(float(x), 1) for x in m.extents[:2]],
                         "max_layer_area_mm2": round(max(areas), 0) if areas else None, "watertight": bool(m.is_watertight)}
        json.dump(info, open(os.path.join(d, "orientation.json"), "w"), indent=1)
    return allinfo["with_swivel"]


if __name__ == "__main__":
    import json
    Y.main()
    rp = os.path.join(Y.OUT, "report.json")
    meta = json.load(open(rp))
    meta["VJAW"] = {"apex": VJ_APEX, "thb": VJ_THB, "al": VJ_AL, "L": VJ_L, "pad_l": PAD_L, "phi_open": PHI_OPEN, "phi_close": PHC,
                    "range": VJ_RANGE, "table": grip_table()}
    json.dump(meta, open(rp, "w"), indent=1)
    bad = [r for r in meta["VJAW"]["table"] if r["overlap_mm2"] > 0.5 or max(r["face_gap_mm"]) > 0.05 or r["blocked_entry_mm2"] > 0.5]
    print(f"grip table: {len(meta['VJAW']['table'])} sizes, {len(bad)} failing", bad)
    info = orient_kits()
    for k, v in info.items():
        print(f"oriented {k:34s} h={v['height_mm']:6.1f} foot={v['footprint_mm']} max layer {v['max_layer_area_mm2']} mm2 wt={v['watertight']}")
    json.dump(hardware_list(), open(os.path.join(Y.OUT, "viewer", "hardware.json"), "w"), indent=0)
    print("hardware.json written")
