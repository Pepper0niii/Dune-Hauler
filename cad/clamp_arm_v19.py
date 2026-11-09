#!/usr/bin/env python3
"""
Project Clamp v19 - v18.1 made rugged, after our print test of v18.

Base: clamp_arm_v18_1 (the servo as measured: 52.0 mm across the servo and both discs, flat fork plates). The brief named
v18; the branch's own the project notes says v18.1 is the current version, so v19 is built on that.

What broke on the printed v18 (nothing snapped fully; the servo was commanded past its limits and overturned):
  the lift servo's housing, the grip servo's housing, and the claw gear mesh.
What v19 changes (numbers are the constants below; nothing old is edited):
  1. Servo housings. Every servo (lift, grip, swivel) slides into a printed pocket that wraps its whole case: a back wall,
     two side walls the full length of the case, and a plate over each disc face (thick behind the discs, only ~1.2 mm
     under them: the real servo leaves 1.5 mm between case and disc) with a U-slot for the boss. The wire leaves through
     the slot on the idler-boss side and out of the open front. No door. Walls are 2.4 mm (v18: 2.0), the front 10 mm of the
     side walls is solid, and a 3 mm bumper block under the lift housing's front-bottom corner is the follower's printed stop.
  2. Claws on one rigid frame. The head is a C: a tall back plate ties the grip-servo housing to a top bridge and an 8 mm
     bottom plate; the right claw's axle is held at both ends (column from the top bridge, with a rib to the back plate,
     and the bottom plate). Claw axes 24.3 mm apart (v18: 30.3). Gears: module 2, 12 teeth, 25 deg, 11 mm wide (v18: 15
     teeth, 20 deg, 8 mm), tooth sector 44..172 deg: the mesh is complete from -59.5 to +17.5 deg (v18: only down to -32.5,
     2.5 deg past the old -30 open angle, which is why the teeth let go when fully open).
  3. Disc screws. 3.3 mm of plastic under each head (v18/v18.1: 4.0), hub rings 12.25 (v18: 11), so a 2 x 7 mm screw
     (7 mm under the head) goes 3.7 mm into the 4 mm disc. Where v18's "extra 2 mm" came from: v17/v18 used a 55.6 mm
     span, the real servo is 52.0, so each plate sat 1.8 mm off its disc (v18.1 fixed that). If the 7 mm INCLUDES the
     1.6 mm head the engagement is 2.1 mm: measure your screws.
  4. The arm's bend is 24 mm high (v18: 20). The follower keeps 20: with both at 24 the links touch at -20.5 deg, above the
     -28.6 pick angle (see FOLLOWER_RISE).
  5. Printed hard stops: an arc slot in each claw rides on a post of the head (open and close); the lift has the arm/follower
     rim contact at the bottom and the bumper block at the top. Firmware limits sit inside them.

    python clamp_arm_v19.py      # writes out_v19/ and print_kit/with_swivel, print_kit/no_swivel
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm_v18_1 as V181  # noqa: E402
from build123d import Plane, mirror  # noqa: E402
from clamp_arm import box, cyl_y, cyl_z, involute_gear, prism  # noqa: E402
from shapely import affinity  # noqa: E402
from shapely.geometry import LineString, MultiPoint, Point, Polygon  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

V18 = V181.V18
V17, V16, Y, Z = V18.V17, V18.V16, V18.Y, V18.Z
W, PT = Y.W, Y.PT
Y.OUT = os.path.join(Y.ROOT, "out_v19")
Y.CHECK_DIR = os.path.join(Y.OUT, "_check_parts")
circ, sbox, smooth, win, cut = Y.circ, Y.sbox, Y.smooth, Y.win, Y.cut
xz_poly, yz_poly = Y.xz_poly, Y.yz_poly
FREE_R = V16.FREE_R

# ============================== SERVO BODY (datasheet) ==============================
# DSservo DS3225 outline drawing (the nearest published sheet; no RDS3225 dual-shaft sheet was found): 40 x 20 x 40.5 mm.
# v13-v18 modelled 40 x 20 x 40. NOT confirmed against calipers here: measure your servo's length along the shaft.
BODY_AX = 40.5
Z.BODY_Z = (-BODY_AX / 2, BODY_AX / 2)

# ============================== GEAR AND AXES ==============================
GEAR_M, GEAR_Z, GEAR_PA = 2.0, 12, 25.0         # module, teeth, pressure angle (deg)
GEAR_BL, GEAR_DA = W.GEAR_BL, W.GEAR_DA         # 0.25 mm thinner teeth, centres +0.3 mm (unchanged from v18)
GEAR_ZR = (-3.0, Z.GEAR_T)                      # teeth span the whole knuckle: z -3 .. 8 = 11 mm wide (v18: 0 .. 8)
SECTOR = (44.0, 172.0)                          # tooth sector of the left claw, deg about its axis (v18: 32..148)
CD = GEAR_M * GEAR_Z + GEAR_DA                  # 24.3 mm between the claw axes (v18: 30.3)
PA, PB = (0.0, -CD / 2), (0.0, CD / 2)
ROOT_R = GEAR_M * GEAR_Z / 2 - 1.25 * GEAR_M - 0.05
for _m in (W, Z, Y):
    _m.PA, _m.PB = PA, PB
W.GEAR_M, W.GEAR_Z, W.CD = GEAR_M, GEAR_Z, CD
Y.ROOT_R = ROOT_R
GEAR_T = Z.GEAR_T


def knuckle(side_teeth_left=True):
    """Toothed knuckle of the LEFT claw at PA: the gear sector plus its root disc, z -3 .. 8."""
    gear = involute_gear(GEAR_M, GEAR_Z, PA[0], PA[1], 90.0, backlash=GEAR_BL, pa_deg=GEAR_PA)
    teeth = gear.intersection(W.sector(PA, 30, *SECTOR)).union(circ(PA[0], PA[1], ROOT_R))
    return prism(teeth, GEAR_ZR[0], GEAR_ZR[1], spline=False)


Y.knuckle = knuckle

# ============================== SCREWS INTO THE SERVO DISCS ==============================
UNDER_HEAD = 3.3                    # plastic under every head (v18: 4.0)
V18.UNDER_HEAD = UNDER_HEAD
V18.INTO_DISC = V18.DISC_SCREW_L - UNDER_HEAD                    # 3.7 mm if the 7 mm is under the head
V18.HUB_R = 12.25                   # hub rings 1.25 mm wider than v18 (wall round the counterbores 2.55 mm); NOT 12.5: that equals the arm plate's own radius and breaks the STL
V18.HEAD_POCKET_R = 2.9             # jaw_left's pockets from below (Ø5.8 for the Ø5 head)
V18.SEAT_Z = GEAR_T - UNDER_HEAD
V18.ARM_SEAT = Z.FACE + UNDER_HEAD
V18.ARM_HUB_OUT = V18.ARM_SEAT + V18.DS_HEAD[1]
V18.BASE_SEAT = Y.YAW_BOT - UNDER_HEAD
V18.BASE_ZB = V18.BASE_SEAT - V18.DS_HEAD[1]
Y.PED_FLOOR = (V18.BASE_ZB - 1.0 - 3.0, V18.BASE_ZB - 1.0)
SEAT_Z = V18.SEAT_Z
# v18.1's plates are flat on the discs (3.5 mm) and its hub is 2.1 (4.0 under the head); 3.3 under the head needs a 1.4 mm hub
V17.HUB_T = V16.HUB_T = 1.4
V17.HUB_OUT = V17.PLATE_OUT + V17.HUB_T
V17.ZB_YAW = Y.YAW_BOT + V17.RECESS_D - Y.PLATE_T - V17.HUB_T
assert abs(V18.ARM_HUB_OUT - V17.HUB_OUT) < 1e-9 and abs(V18.BASE_ZB - V17.ZB_YAW) < 1e-9

# ============================== LINKS: BEND ==============================
ARM_RISE, FOLLOWER_RISE = 24.0, 20.0     # arm 20 -> 24 mm (the +20 % asked for); the follower stays 20 so the links still reach -28.6
KNEE_RUN = 15.0


def bend_pts(rise):
    return [(0.0, 0.0), (KNEE_RUN, 0.0), (30.0, rise), (90.0, rise), (120.0 - KNEE_RUN, 0.0), (120.0, 0.0)]


def bend_outline(x0, z0, half_h):
    """Band round the shape-C centre line. half_h 8 = the arm (ARM_RISE), 5.5 = the follower (FOLLOWER_RISE)."""
    pts = bend_pts(ARM_RISE if half_h > 6.0 else FOLLOWER_RISE)
    return LineString([(x0 + x, z0 + z) for x, z in pts]).buffer(half_h, cap_style=2, join_style=2, mitre_limit=3.0)


V17.bend_outline = bend_outline
V17.BEND = bend_pts(ARM_RISE)
V17.KNEE_DEG = math.degrees(math.atan2(ARM_RISE, KNEE_RUN))     # the arm's knee (58.0 deg); the follower's is 53.1

# ============================== SERVO HOUSING ==============================
CW = 2.4                            # housing wall (v18: 2.0)
Y.CW = CW
AX_CLR = 0.25                       # extra room each side along the shaft axis (datasheet 40.5 +- tolerance)
SLOT_OUT_W, SLOT_WIRE_W = 11.0, 15.0    # slot in the plate over the output boss / over the idler boss (wire side)
FRONT_BAND = 10.0                   # the front 10 mm of the side walls has no windows (the follower's knee lands on it at the top of the travel)
X_FRONT = 40.2                      # housing front end, from its back wall's inside face: flush with the case's front face


def housing(x0, inner_lo, inner_hi, set_screw):
    """Pocket for one servo, built in the part's own frame. inner_lo / inner_hi: the old cross-axis corners (y, z) of
    the cavity; the axis (the long cross dimension, along the shaft) is re-sized to the datasheet 40.5 + AX_CLR.
    Walls: back (at x0), two side walls (full case length), a plate over each disc face (full case length) with a
    U-slot for the boss. The plate on the +axis side is the idler / wire side and gets the wider slot."""
    (a0, b0), (a1, b1) = inner_lo, inner_hi
    axis_a = (a1 - a0) > (b1 - b0)
    ax0, ax1, w0, w1 = (a0, a1, b0, b1) if axis_a else (b0, b1, a0, a1)
    mid = (ax0 + ax1) / 2
    ax0, ax1 = mid - BODY_AX / 2 - AX_CLR, mid + BODY_AX / 2 + AX_CLR
    wmid = (w0 + w1) / 2
    xb, xf, xs = x0 - CW, x0 + X_FRONT, x0 + 30.2            # outer back face, front end, boss x (servo shaft)

    def bx(xa, xz, aa, az, wa, wz):
        return box(xa, xz, aa, az, wa, wz) if axis_a else box(xa, xz, wa, wz, aa, az)

    h = bx(xb, x0, ax0 - CW, ax1 + CW, w0 - CW, w1 + CW)                                    # back wall
    h = h + bx(xb, xf, ax0 - CW, ax1 + CW, w0 - CW, w0) + bx(xb, xf, ax0 - CW, ax1 + CW, w1, w1 + CW)   # side walls
    thick_end = xs - Z.DISC_R - 0.8                                                         # the discs' footprint starts here
    thin = max(0.8, min(CW, (Z.FACE - V17.DISC_T) - (BODY_AX / 2 + AX_CLR) - 0.3))          # room between case face and disc: only ~1.5 mm
    h = h + bx(xb, thick_end, ax0 - CW, ax0, w0 - CW, w1 + CW) + bx(xb, thick_end, ax1, ax1 + CW, w0 - CW, w1 + CW)     # thick plates, behind the discs
    h = h + bx(thick_end - 0.01, xf, ax0 - thin, ax0, w0 - CW, w1 + CW) + bx(thick_end - 0.01, xf, ax1, ax1 + thin, w0 - CW, w1 + CW)   # thin, under them
    h = h - bx(x0, xf + 1, ax0, ax1, w0, w1)                                                # cavity, open at the front

    def slot_poly(sw):
        return unary_union([sbox(xs, wmid - sw / 2, xf + 2, wmid + sw / 2), circ(xs, wmid, sw / 2)])

    for side, (a_in, a_out), sw in ((-1, (ax0, ax0 - thin), SLOT_OUT_W), (1, (ax1, ax1 + thin), SLOT_WIRE_W)):
        lo, hi = sorted((a_in, a_out))
        sp = slot_poly(sw)
        # slot polygon is drawn in (x, width) coordinates; map it onto the plate
        if axis_a:                                  # axis = y, width = z: plate normal y -> polygon in (x, z)
            h = h - xz_poly(sp, lo - 1, hi + 1)
        else:                                        # axis = z, width = y: plate normal z -> polygon in (x, y)
            h = h - prism(sp, lo - 1, hi + 1, spline=False)
    # windows: side walls (keep the set-screw patch solid) and the plates (keep the slot's rim solid)
    keep_s = [sbox(set_screw[0] - 5.5, set_screw[1] - 5.5, set_screw[0] + 5.5, set_screw[1] + 5.5),
              sbox(xf - FRONT_BAND, ax0 - 1, xf + 1, ax1 + 1)]                            # front band solid: the follower's stop
    wall_poly = smooth(sbox(x0, ax0, xf, ax1), 0, 1)
    for wdw in win(wall_poly, unary_union(keep_s), pitch=9.0, rim=3.0, axis=90.0):
        h = h - (prism(wdw, w0 - CW - 1, w1 + CW + 1, spline=False) if axis_a else xz_poly(wdw, w0 - CW - 1, w1 + CW + 1))
    plate_poly = smooth(sbox(x0, w0, thick_end, w1), 0, 1)                                  # windows only in the thick plates
    for wdw in win(plate_poly, unary_union([sbox(thick_end - 3.0, w0 - 1, thick_end + 1, w1 + 1)]), pitch=9.0, rim=3.0, axis=0.0):
        h = h - (xz_poly(wdw, ax0 - CW - 1, ax1 + CW + 1) if axis_a else prism(wdw, ax0 - CW - 1, ax1 + CW + 1, spline=False))
    return h


def windowed_cup(x0, x1, inner_lo, inner_hi, axis, set_screw):
    """Drop-in for v14's cup (same arguments); x1 is ignored: the walls now run the whole length of the case."""
    return housing(x0, inner_lo, inner_hi, set_screw)


Y.windowed_cup = windowed_cup


# ============================== CLAW STOPS (arc slot in the claw, post on the head) ==============================
# The stop posts are M3 x 12 countersunk screws (put in from below LAST, into a nut in the bottom plate): printed posts made the
# claws impossible to fit (a post in a closed slot, the column or disc above, the plate below). Same stop angles: 0.2 mm play.
POST_R, SLOT_HW, SLOT_WALL = 1.5, 1.7, 2.4      # M3 shank, slot half-width (shank + 0.2), plastic round the slot's ends
STOP_R = 13.2                                   # post distance from its claw axis
STOP_BETA = 228.5                               # world angle of the left post as seen from PA (deg); the right one mirrors it
CRAB_STOP = {"open": -38.0, "close": None}      # printed stop angles (firmware limits sit inside: -30 open; see PHI_FW)
SIL_STOP = {"open": None, "close": None}
_STOP = {"cur": CRAB_STOP}
NUT_R = V16.NUT_AF / math.sqrt(3)                 # hex pocket for the stop pins' nuts (5.7 across flats)
CENTRE_HOLE_R = 3.2                              # jaw_left: through-hole for the disc's centre screw (put in last, from below)
RIGHT_EXTRA = 1.0                               # right claw's slot is 1 deg longer each end: the servo-driven left claw stops first


def stop_post(side):
    """Post position (x, y) in the head frame. side -1: left claw (PA), +1: right claw (PB)."""
    b = math.radians(STOP_BETA)
    return (PA[0] + STOP_R * math.cos(b), PA[1] + STOP_R * math.sin(b)) if side < 0 else (PB[0] + STOP_R * math.cos(b), PB[1] - STOP_R * math.sin(b))


def _arc(c, r, a0, a1, n=40):
    return LineString([(c[0] + r * math.cos(math.radians(a)), c[1] + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n)])


def stop_shapes(extra=0.0):
    """(lobe, slot) polygons of the LEFT claw in its own frame (claw angle alpha = world angle - phi)."""
    s = _STOP["cur"]
    d = math.degrees((SLOT_HW - POST_R) / STOP_R)        # the post sits 0.2 mm inside the slot's end circle: shorten the path by that
    a0, a1 = STOP_BETA - s["close"] - extra + d, STOP_BETA - s["open"] + extra - d
    path = _arc(PA, STOP_R, a0, a1)
    lobe = smooth(unary_union([path.buffer(SLOT_HW + SLOT_WALL, cap_style=1), circ(*PA, 9.0)]), 3, 0)
    return lobe, path.buffer(SLOT_HW, cap_style=1)


# ============================== HEAD: one rigid C frame ==============================
LA = V16.LA_Z                                                    # lower plate z (-11.2 .. -3.2)
PIN_L = 12.0                                                     # stop pin: M3 x 12 countersunk, head flush under the plate
POST_TOP = LA[0] + PIN_L                                         # its tip: 3.8 mm up into the claw's slot
DRIVER_R, CENTRE_DRV_R = 2.8, 3.4                                # holes in the plate under jaw_left (claws straight ahead): driver to its 4 disc screws + centre screw
PLATE_FRONT_X = 10.0                                             # plate trimmed in front of this: the crab finger slides over it
COL_R = 6.0


def make_head():
    """Grip-servo housing + cheeks for the G1/G2 hinges + a tall back plate that ties the housing to (a) a top bridge and
    (b) an 8 mm bottom plate, so the right claw's axle is held at both ends: a column from the top bridge (with a rib
    to the back plate) and the bottom plate. The plate carries the two stop posts."""
    c, zc = Y.CUP_CLR, Y.GRIP_C
    NUT, CY0, CY1 = V16.NUT_AF, V16.CY0, V16.CY1
    G1H, G2H, PIV_GAP = Y.G1H, Y.G2H, Y.PIV_GAP
    yb0, yb1 = PA[1] - 10 - c, PA[1] + 10 + c
    zb0, zb1 = zc - 20 - c, zc + 20 + c
    zlo, zhi = zc - BODY_AX / 2 - AX_CLR - CW, zc + BODY_AX / 2 + AX_CLR + CW
    h = housing(-30.2, (yb0, zb0), (yb1, zb1), (-23.5, zc, "a"))
    h = h + cyl_y(-23.5, zc, 4.2, yb0 - 5.6, yb0 - CW + 0.01)                      # set-screw boss, nut slot opening upward
    h = h - cyl_y(-23.5, zc, FREE_R, yb0 - 6, yb0 + 0.5) - box(-23.5 - NUT / 2, -23.5 + NUT / 2, yb0 - 4.9, yb0 - 2.3, zc - 3.3, zc + 8)
    # cheeks for the two hinges
    cheek = smooth(unary_union([circ(*G1H, Y.BOSS_R + 0.5), circ(*G2H, Y.BOSS_R + 0.5), sbox(G1H[0], G2H[1] - 5, -30.2, G1H[1] + 5)]), 6, 2)
    cheek = cut(cheek, win(cheek, unary_union([circ(*G1H, 10.5), circ(*G2H, 10.5), sbox(-34, -50, 0, 60)]), pitch=10.0, axis=90.0))
    for sg in (1, -1):
        h = h + xz_poly(cheek, *sorted((sg * CY0, sg * CY1)))
    for g in (G1H, G2H):
        h = V16.clevis_holes(h, g)
    # back plate: housing -> top bridge, bottom plate, column rib
    bp = smooth(sbox(yb0 - CW, LA[0], PB[1] + 7.0, zhi), 0, 3)
    keep = unary_union([sbox(yb0 - CW - 1, zlo - 1, yb1 + CW + 1, zhi + 1), sbox(-CY1 - 1.5, -50, CY1 + 1.5, 100),
                        sbox(-60, LA[0] - 1, 60, LA[1] + 3.0), sbox(-60, 33.5, 60, 41.5), sbox(PB[1] - 4.5, -50, PB[1] + 4.5, 100)])
    bp = cut(bp, win(bp, keep, pitch=9.0, rim=2.4, axis=90.0))
    h = h + yz_poly(bp, -34.7, -31.5)
    # top bridge (v14's shelf) and the column that holds the right claw's axle from above
    px, py = PB
    shelf = smooth(unary_union([sbox(-34.7, yb1, 5.0, py + 6.0), circ(px, py, COL_R + 1.5)]), 0, 4)
    shelf = cut(shelf, win(shelf, circ(px, py, 9.5), pitch=9.0, rim=2.2, axis=0.0))
    h = h + prism(shelf, 35.5, 39.5, spline=False)
    h = h + cyl_z(px, py, COL_R, GEAR_T + PIV_GAP, 39.6) + cyl_z(px, py, V16.IR_R, GEAR_T, GEAR_T + PIV_GAP + 0.01)
    rib = smooth(sbox(-34.7, GEAR_T + PIV_GAP, px - 3.0, 39.6), 0, 2)
    rib = cut(rib, win(rib, unary_union([sbox(-36, 30, 0, 41), sbox(-36, 6, -30, 20), sbox(-8.5, 0, 0, 50)]), pitch=9.0, rim=2.4, axis=90.0))
    h = h + xz_poly(rib, py - 2.5, py + 2.5)
    # bottom plate: back plate -> both claw axes; two stop posts
    lp = unary_union([circ(*PA, 12.8), circ(*PB, 12.8), sbox(-36.0, PA[1] - 12.8, -8.0, PB[1] + 12.8),
                      circ(*stop_post(-1), 5.4), circ(*stop_post(1), 5.4)])
    lp = smooth(lp, 3, 0).difference(sbox(PLATE_FRONT_X, -80, 80, 80))
    lp = cut(lp, win(lp, unary_union([circ(*PA, 8.0), circ(*PB, 9.0), circ(*stop_post(-1), 7.5), circ(*stop_post(1), 7.5), sbox(-37, -40, -31, 40)]),
                     pitch=10.0, rim=2.4, axis=0.0))
    h = h + prism(lp, *LA, spline=False)
    h = h + cyl_z(px, py, V16.IR_R, LA[1] - 0.01, V16.CLAW_Z0)
    for x, y in V16.disc_pts(*PA):                               # screwdriver holes to jaw_left's 4 disc screws (claws straight ahead)
        h = h - cyl_z(x, y, DRIVER_R, LA[0] - 1, LA[1] + 0.5)
    h = h - cyl_z(*PA, CENTRE_DRV_R, LA[0] - 1, LA[1] + 0.5)              # and to the disc's centre screw
    for sd in (-1, 1):                                           # stop pins: M3 x 12 from below, nut in a hex pocket on top
        x, y = stop_post(sd)
        h = h - cyl_z(x, y, FREE_R, LA[0] - 1, LA[1] + 1) - V16.countersink((x, y, LA[0]), 1, "z")
        h = h - prism(Polygon([(x + NUT_R * math.cos(math.radians(30 + 60 * k)), y + NUT_R * math.sin(math.radians(30 + 60 * k))) for k in range(6)]),
                      LA[1] - V16.NUT_T, LA[1] + 0.5, spline=False)
    # axle: M3 x 25 countersunk from below, nut trapped in the column
    h = h - cyl_z(px, py, FREE_R, LA[0] - 1, LA[0] + V17.JR_SCREW + 1.2)
    h = h - V16.countersink((px, py, LA[0]), 1, "z")
    return h - box(px - NUT / 2, px + 8, py - NUT / 2, py + NUT / 2, *V16.COL_NUT)


Y.make_head = make_head


# ============================== CLAWS ==============================
def finish_claw(k, side):
    """Both claws start as the LEFT claw (phi 0). Add the stop lobe. Left: Ø2.6 holes and head pockets for the servo's
    2 x 7 screws (3.3 mm of plastic under the heads), arc slot. Right: mirror, re-cut the wide teeth half a tooth out of
    phase, a 3x8x3 bearing at the top and bottom of the knuckle, and its (1 deg longer) arc slot."""
    lobe, slot = stop_shapes()
    k = k + prism(lobe, -3.0, 3.0, spline=False)
    if side < 0:
        px, py = PA
        k = k - cyl_z(px, py, Z.DISC_SCREW_HEAD, GEAR_T - 3.0, GEAR_T + 1) - cyl_z(px, py, CENTRE_HOLE_R, -8, GEAR_T - 2.9)
        for x, y in V16.disc_pts(px, py):
            k = k - cyl_z(x, y, V18.DS_HOLE_R, -8, GEAR_T + 1) - cyl_z(x, y, V18.HEAD_POCKET_R, -8, V18.SEAT_Z)
        return k - prism(slot, -4.0, 4.0, spline=False)
    k = mirror(k, about=Plane.XZ)
    gear_b = involute_gear(GEAR_M, GEAR_Z, PB[0], PB[1], -90.0 + 180.0 / GEAR_Z, backlash=GEAR_BL, pa_deg=GEAR_PA)
    sec_b = (-SECTOR[1], -SECTOR[0])
    teeth_b = gear_b.intersection(W.sector(PB, 30, *sec_b)).union(circ(PB[0], PB[1], ROOT_R))
    old = W.sector(PB, 30, sec_b[0] - 3, sec_b[1] + 3).difference(circ(PB[0], PB[1], ROOT_R))
    k = k - prism(old, GEAR_ZR[0] - 0.01, GEAR_ZR[1] + 0.01, spline=False) + prism(teeth_b.intersection(old.buffer(0.5)), *GEAR_ZR, spline=False)
    px, py = PB
    k = k - cyl_z(px, py, V16.BRG_D / 2, GEAR_T - V16.BRG_W, GEAR_T + 1) - cyl_z(px, py, V16.BRG_D / 2, V16.CLAW_Z0 - 1, V16.CLAW_Z0 + V16.BRG_W)
    k = k - V16.pocket_chamfer((px, py, GEAR_T), -1, "z", V16.BRG_D / 2) - V16.pocket_chamfer((px, py, V16.CLAW_Z0), 1, "z", V16.BRG_D / 2)
    k = k - cyl_z(px, py, V16.SHOULDER_R, V16.CLAW_Z0, GEAR_T)
    return k - prism(affinity.scale(stop_shapes(RIGHT_EXTRA)[1], 1, -1, origin=(0, 0)), -4.0, 4.0, spline=False)


Y.finish_claw = finish_claw
V16.finish_claw = finish_claw
V18.finish_claw = finish_claw


def make_claw_teeth(side):
    """V16's light crab claw with the wide gear sector (the hub windows keep clear of the whole tooth sector)."""
    _STOP["cur"] = CRAB_STOP
    k = Y.knuckle()
    band, pad, ribs, arm = V16.vj_plans()
    body, arc, cen = V16.crab_outline()
    palm_c = circ(PA[0], PA[1], V16.PALM_R)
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
    z0, z1 = V16.FINGER_Z
    k = k + V16.prisms(skin, z0, z0 + V16.SKIN) + V16.prisms(skin, z1 - V16.SKIN, z1)
    k = k + V16.prisms(walls, z0, z1)
    thin = unary_union([body.intersection(palm_c.buffer(0.5)), circ(PA[0], PA[1], 9.0)])
    k = k + V16.prisms(thin, -3.0, 3.0)
    hub = unary_union([thin, circ(PA[0], PA[1], ROOT_R)])
    hkeep = unary_union([W.sector(PA, 30, SECTOR[0] - 6, SECTOR[1] + 6), circ(PA[0], PA[1], 6.8)] +
                        [circ(x, y, 4.4) for x, y in V16.disc_pts(*PA)] + [tall.buffer(1.5)])
    for w in PT.s_diamond(hub, hkeep, pitch=6.5, web=1.8, rim=1.8, angle=60, amp=0.06, round_r=1.0, min_area=5):
        k = k - prism(w, -4.0, GEAR_T + 1.0, spline=False)
    return finish_claw(k, side)


_make_silicone_v14 = Y.make_claw_silicone


def make_claw_silicone(side):
    _STOP["cur"] = SIL_STOP
    return _make_silicone_v14(side)


Y.make_claw_teeth = make_claw_teeth
Y.make_claw_silicone = make_claw_silicone

# ---- crab claw angles, recomputed for the new axes (the V's position in the head frame is unchanged) ----
V16.PHC = V16.phi_close()
PHC = V16.PHC
Y.PHI_T = (CRAB_STOP["open"], PHC)
Y.TIP_T = V16._add(V16.vj_geom()[1], V16._u(-PHC), V16.PAD_L / 2)
Y.XB = V16.vj_grip(65.0)[1]
PHI_FW_OPEN = V16.PHI_OPEN                                   # firmware open limit, -30 (same as v18)
CRAB_STOP["close"] = round(PHC - 0.7, 2)                     # printed close stop: the fingertips stay 0.7 deg (about 1.9 mm) apart
PHI_FW_CLOSE = round(CRAB_STOP["close"] - 0.8, 2)            # firmware limit inside it


# ============================== SCREW DEPTH GAUGE (added to the fit test) ==============================
# Even v18.1 (4.0 mm of plastic, 3.0 mm of thread in the disc if the 7 mm is under the head) did not reach far enough on the
# printed arm, and the model cannot tell us whether the 7 mm is under the head or overall. This half ring sits flat on a real servo
# disc (its 5 holes are on the disc's 14 mm circle) and has a different amount of plastic under each head. Drive the servo's own
# screws into the 5 holes: the one that bites well and still lets the head sit flat is the number for UNDER_HEAD.
GAUGE_T = (2.6, 3.0, 3.3, 3.6, 4.0)                    # plastic under the head, in order around the arc (k = 0..4)
GAUGE_XZ = (84.0, 0.0)                                  # ring centre on the coupon (xz plane, flat side at y = 0, built up to +y)


def screw_depth_gauge():
    cx, cz = GAUGE_XZ
    g = None
    for k, t in enumerate(GAUGE_T):
        a0, a1 = 22.5 + 45.0 * k - 22.5, 22.5 + 45.0 * k + 22.5
        pts = [(cx + 4.4 * math.cos(math.radians(a)), cz + 4.4 * math.sin(math.radians(a))) for a in np.linspace(a0, a1, 12)]
        pts += [(cx + 10.0 * math.cos(math.radians(a)), cz + 10.0 * math.sin(math.radians(a))) for a in np.linspace(a1, a0, 12)]
        sec = xz_poly(Polygon(pts), 0.0, t + V18.DS_HEAD[1])                        # top at t + 1.6: the head's counterbore is 1.6 deep
        x, z = cx + Z.DISC_HOLE_R * math.cos(math.radians(22.5 + 45.0 * k)), cz + Z.DISC_HOLE_R * math.sin(math.radians(22.5 + 45.0 * k))
        sec = sec - cyl_y(x, z, V18.DS_HOLE_R, -1, t + 3) - cyl_y(x, z, V18.DS_CB_R, t, t + 3)
        g = sec if g is None else g + sec
    return g + box(69.9, 74.6, 0.0, 2.0, -4.0, 4.0)                                  # bridge to the coupon's nut block


_make_fit_test_prev = Y.make_fit_test


def make_fit_test():
    return _make_fit_test_prev() + screw_depth_gauge()


Y.make_fit_test = make_fit_test

# ============================== SILICONE GRIPPER: same tip-to-tip range on the new axes ==============================
V18_TIP_GAPS = (115.9, -2.6)                                   # v18: tip gap at the open end / at the closed (squeezing) end
PHI_SIL = (W.phi_for(V18_TIP_GAPS[0], tips=True), W.phi_for(V18_TIP_GAPS[1], tips=True))
W.PHI_RANGE = PHI_SIL
SIL_STOP.update({"open": round(PHI_SIL[0] - 5.0, 2), "close": round(PHI_SIL[1] + 2.5, 2)})
Y.OPTIONS["silicone"] = (PHI_SIL, (PHI_SIL[0], -6.0, 0.0, 7.0, PHI_SIL[1]))
Y.OPTIONS["teeth"] = ((CRAB_STOP["open"], PHC),
                      (CRAB_STOP["open"], PHI_FW_OPEN, V16.vj_grip(66)[0], V16.vj_grip(59)[0], V16.vj_grip(48)[0], V16.vj_grip(44)[0], 0.0, PHI_FW_CLOSE, CRAB_STOP["close"]))

# ============================== LIFT TRAVEL: limits and printed stops ==============================
# 2D sweep of the real outlines: arm meets follower (rim on rim, near x 85) at -33.25. At the top the follower's knee would land on the
# housing's front-bottom corner at +29.75 and on the servo case at +30.5; a 3 mm bumper block under that corner (BUMPER) makes the
# printed stop come first, at +29.0, 1.5 deg before the servo case. Firmware stays 2.25 / 2 deg inside.
LIFT_STOP = (-33.25, 29.0)
LIFT_FW = (-31.0, 27.0)
V17.LIFT_RANGE = LIFT_FW
STOP_TEST = (-34.0, 30.0)                                       # lift angles just past the stops: contact expected there, nowhere else
BUMPER = (4.0, 10.0, -5.0, 5.0, -15.6, -12.5)                  # x0 x1 y0 y1 z0 z1: stop block on the lift housing's front-bottom corner
_make_base_prev = Y.make_base


def make_base(swivel):
    return _make_base_prev(swivel) + box(*BUMPER)


Y.make_base = make_base


def check_tasks():
    """v14's task list with v19's angles: both firmware limits, pick, level, carry, and one step past each printed stop."""
    tasks = []
    for opt, (rng, phis) in Y.OPTIONS.items():
        names = ["head", "grip_servo", "jaw_l", "jaw_r"] + (["flex_l", "flex_r"] if opt == "silicone" else [])
        stops = CRAB_STOP if opt == "teeth" else SIL_STOP
        grip_phis = list(phis) + [stops["open"] - 1.5, stops["close"] + 1.5]
        for phi in grip_phis:
            pairs = [(names[i], names[j]) for i in range(len(names)) for j in range(i + 1, len(names))]
            if phi == 0.0 and opt == "silicone":
                pairs += [("bottle", n) for n in ("head", "grip_servo", "jaw_l", "jaw_r")]
            tasks.append(("grip", opt, phi, pairs))
        moving = ["arm", "follower", "head", "grip_servo", "jaw_l", "jaw_r"] + (["flex_l", "flex_r"] if opt == "silicone" else [])
        for th in (STOP_TEST[0], LIFT_FW[0], Z.THETA_PICK, 0.0, 10.0, LIFT_FW[1], STOP_TEST[1]):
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


Y.check_tasks = check_tasks


# ============================== CHECKS THAT NEED THE BUILT PARTS ==============================
def screw_engagement(P):
    """Thread engagement for every disc screw, measured on the built solids (not from the constants).
    Part: a thin ring just outside the Ø2.6 hole, over a short window at the disc, gives the head seat (the end of the ring
    that is away from the disc) and the part's face on the disc. Servo: a Ø1.8 probe on the screw axis gives the disc's outer
    face. seat-to-disc-face = (plastic under the head) + (any gap); engagement = screw length - that.
    Two readings of "2 x 7": 7 mm under the head, or 7 mm overall including the 1.6 mm round head."""
    rows = []
    gs, ls, ys = Z.grip_servo_loc() * P["servo"], Z.lift_servo_loc() * P["servo"], Y.yaw_servo_loc() * P["servo"]
    L, HEAD = V18.DISC_SCREW_L, V18.DS_HEAD[1]

    def rec(name, plastic, gap):
        under = plastic + gap
        rows.append({"screw": name, "plastic_under_head_mm": round(plastic, 3), "gap_to_disc_mm": round(gap, 3),
                     "seat_to_disc_face_mm": round(under, 3), "engagement_if_7_under_head_mm": round(L - under, 2),
                     "engagement_if_7_overall_mm": round(L - HEAD - under, 2)})

    for k, (x, y) in enumerate(V16.disc_pts(*PA)):                      # jaw_left: screws from below, disc face above the part
        ring = P["jaw_l_t"] & (cyl_z(x, y, 2.0, -8, 8.5) - cyl_z(x, y, 1.45, -9, 9.5))
        bb = ring.bounding_box()
        face = (gs & cyl_z(x, y, 0.9, -50, 100)).bounding_box().min.Z
        rec(f"jaw_left {k}", bb.max.Z - bb.min.Z, face - bb.max.Z)
    for sg in (1, -1):                                                  # arm: screws from outside, disc face inside the part
        for k, (x, z) in enumerate(V16.disc_pts(*Y.S1)):
            y0, y1 = sorted((sg * 25.0, sg * 35.0))
            ring = P["arm"] & (cyl_y(x, z, 2.0, y0, y1) - cyl_y(x, z, 1.45, y0 - 1, y1 + 1))
            bb = ring.bounding_box()
            fb = (ls & cyl_y(x, z, 0.9, *sorted((0.0, sg * 60.0)))).bounding_box()
            face = fb.max.Y if sg > 0 else fb.min.Y
            lo, hi = (bb.min.Y, bb.max.Y) if sg > 0 else (-bb.max.Y, -bb.min.Y)       # work in |y|
            rec(f"arm {'+' if sg > 0 else '-'}y {k}", hi - lo, lo - abs(face))
    yx, yy = Y.YAW_XY
    for k, (x, y) in enumerate(V16.disc_pts(yx, yy)):                   # swivel: screws from below, disc face above the part
        face = (ys & cyl_z(x, y, 0.9, -300, 100)).bounding_box().min.Z
        ring = P["base"] & (cyl_z(x, y, 2.0, face - 8.0, face + 0.5) - cyl_z(x, y, 1.45, face - 9.0, face + 1.5))
        bb = ring.bounding_box()
        rec(f"swivel {k}", bb.max.Z - bb.min.Z, face - bb.max.Z)
    return rows


def mesh_report(left, right):
    """2D check of the tooth mesh from the BUILT claws (sections at z = 2.5): for each claw angle, the area of tooth
    in the mesh lens that is missing compared with a full ring of teeth. 0 = teeth complete."""
    import trimesh
    from shapely.geometry import Polygon as _P

    def section(m, z):
        s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        g = None
        for e in s.discrete:
            if len(e) > 3:
                q = _P(e[:, :2]).buffer(0)
                g = q if g is None else g.symmetric_difference(q)
        return g

    L, R = section(left, 2.5), section(right, 2.5)
    gl = involute_gear(GEAR_M, GEAR_Z, PA[0], PA[1], 90.0, backlash=GEAR_BL, pa_deg=GEAR_PA)
    gr = involute_gear(GEAR_M, GEAR_Z, PB[0], PB[1], -90.0 + 180.0 / GEAR_Z, backlash=GEAR_BL, pa_deg=GEAR_PA)
    ra = GEAR_M * GEAR_Z / 2 + GEAR_M
    lens = circ(*PA, ra).intersection(circ(*PB, ra))
    out, first_bad_open, first_bad_close = [], None, None
    for phi in [x * 0.5 for x in range(-130, 60)]:
        Lr, Rr = affinity.rotate(L, phi, origin=PA), affinity.rotate(R, -phi, origin=PB)
        Lf, Rf = affinity.rotate(gl, phi, origin=PA), affinity.rotate(gr, -phi, origin=PB)
        miss = Lf.intersection(lens).difference(Lr).area + Rf.intersection(lens).difference(Rr).area
        over = Lr.intersection(Rr).area
        if miss > 0.3 and phi < 0:
            first_bad_open = phi
        if miss > 0.3 and phi > 0 and first_bad_close is None:
            first_bad_close = phi
        if phi in (-60.0, -45.0, -38.0, -30.0, -20.0, -10.0, 0.0, 5.0, 10.0, 15.0):
            out.append({"phi": phi, "missing_tooth_area_mm2": round(miss, 2), "overlap_mm2": round(over, 3)})
    return {"rows": out, "complete_from_phi_above": first_bad_open, "complete_up_to_phi_below": first_bad_close}


_hardware_list_prev = V18.hardware_list              # v18.1's (it wraps v18's); keep it before the name below is re-pointed at v19's


def hardware_list():
    hw = _hardware_list_prev()
    hw["fits"] = [f for f in hw["fits"] if not f[0].startswith("Disc screw holes") and f[0] != "Servo cup"]
    hw["fits"].append(["Disc screw holes (every disc joint)", f"Ø{2 * V18.DS_HOLE_R:.1f} through, Ø{2 * V18.DS_CB_R:.1f} counterbore, flat seat",
                       "the servo's 2 x 7 self-tapping screws",
                       f"{UNDER_HEAD:.1f} mm of plastic under the head, {V18.DISC_SCREW_L - UNDER_HEAD:.1f} mm into the 4 mm disc (if the 7 mm is under the head)"])
    ho = hw["head_origin"]
    for sd, nm in ((-1, "jaw_left"), (1, "jaw_right")):
        x, y = stop_post(sd)
        hw["items"].append({"kind": "nut", "step": "head", "p": [round(x + ho[0], 3), round(y + ho[1], 3), round(LA[1] - 1.2 + ho[2], 3)], "d": [0, 0, 1],
                            "label": f"M3 nut in the bottom plate's hex pocket under {nm} (stop pin)", "build": "AB", "grip": "both", "frame": "head", "ins": [0, 0, -1]})
        hw["items"].append({"kind": "screw", "step": "head", "p": [round(x + ho[0], 3), round(y + ho[1], 3), round(LA[0] + ho[2], 3)], "d": [0, 0, 1],
                            "label": f"M3 x 12 countersunk, {nm}'s stop pin (from below, last)", "build": "AB", "grip": "both", "frame": "head", "L": 12})
    hw["fits"].append(["Claw stop pins", f"M3 x 12 shank in a {2 * SLOT_HW:.1f} mm arc slot", "M3 screw Ø3.0",
                       "0.2 mm play: the claw stops on the screw, not on the gear teeth"])
    hw["fits"].append(["Servo housing", f"inside {20 + 2 * Y.CUP_CLR:.1f} wide x {BODY_AX + 2 * AX_CLR:.1f} along the shaft, walls {CW:.1f}",
                       "RDS3225 case 40 x 20 x 40.5", "wire leaves through the slot on the idler-boss side and the open front"])
    return hw


V16.hardware_list = hardware_list
V17.hardware_list = hardware_list
V18.hardware_list = hardware_list


# ---- fixed base (Design B): screwdriver holes over the two front car screws ----
# The lift housing's top and bottom walls lie right above the car screws at x -14 (the v18.1 cup only held the servo's far
# end, so they were open). Ø7 holes through both walls let the screw drop in from the top and the driver reach it. The base is
# screwed to the car before the lift servo goes in.
CAR_DRV_R = 3.5
_make_base_with_bumper = Y.make_base


def make_base(swivel):
    b = _make_base_with_bumper(swivel)
    if swivel:
        return b
    for it in V16.hardware_list()["items"]:
        if it["kind"] == "screw" and "base to car" in it["label"]:
            x, y, z = it["p"]
            if x > -30.0:                                            # the two under the housing (the back two are clear)
                b = b - cyl_z(x, y, CAR_DRV_R, Y.FLOOR_Z[1] + 6.0, 30.0)
    return b


Y.make_base = make_base


def stop_pins():
    """The two M3 x 12 stop pins as they stand in the head (shank only), for the checks: they are hardware, not printed."""
    out = None
    for sd in (-1, 1):
        x, y = stop_post(sd)
        c = cyl_z(x, y, POST_R, LA[1] - 0.01, POST_TOP)
        out = c if out is None else out + c
    return out


_run_checks_prev = Y.run_checks


def run_checks(P):
    """Everything v18 checks, plus: thread engagement of all disc screws and the tooth-mesh report from the built claws."""
    P = dict(P)
    P["head"] = P["head"] + stop_pins()             # the stop pins turn with nothing: check the claws against head + pins
    rep = _run_checks_prev(P)
    os.makedirs(Y.OUT, exist_ok=True)
    json.dump(rep, open(os.path.join(Y.OUT, "_sweep_partial.json"), "w"))          # keep the (long) sweep even if a later check fails
    rep["screw_engagement"] = screw_engagement(P)
    import tempfile
    import trimesh
    from build123d import export_stl
    with tempfile.TemporaryDirectory() as d:
        for n in ("jaw_l_t", "jaw_r_t"):
            export_stl(P[n], os.path.join(d, n + ".stl"), tolerance=0.01, angular_tolerance=0.1)
        rep["mesh"] = mesh_report(trimesh.load(os.path.join(d, "jaw_l_t.stl")), trimesh.load(os.path.join(d, "jaw_r_t.stl")))
    return rep


Y.run_checks = run_checks


def classify(rep):
    """Split the overlaps into: contacts at the printed stops (one step past a stop), the silicone pads squeezing at the closed
    end (by design), and everything else ('real' = unexpected)."""
    stop_contacts, squeeze, real = [], [], []
    stops = {"teeth": CRAB_STOP, "silicone": SIL_STOP}
    for r in rep["collisions"]:
        if r["kind"] == "lift" and r["param"][0] in STOP_TEST:
            stop_contacts.append(r)
        elif r["kind"] == "grip" and r["param"] in (stops[r["opt"]]["open"] - 1.5, stops[r["opt"]]["close"] + 1.5):
            stop_contacts.append(r)
        elif r["kind"] == "grip" and r["opt"] == "silicone" and {r["a"], r["b"]} == {"flex_l", "flex_r"} and r["param"] >= PHI_SIL[1] - 0.5:
            squeeze.append(r)
        else:
            real.append(r)
    return stop_contacts, squeeze, real


def main():
    Y.main()
    rp = os.path.join(Y.OUT, "report.json")
    meta = json.load(open(rp))
    rep = meta["report"]
    stop_contacts, squeeze, real = classify(rep)
    rep["stop_contacts"], rep["pad_squeeze"], rep["collisions_real"] = stop_contacts, squeeze, real
    meta["VJAW"] = {"apex": V16.VJ_APEX, "thb": V16.VJ_THB, "al": V16.VJ_AL, "L": V16.VJ_L, "pad_l": V16.PAD_L,
                    "phi_open": V16.PHI_OPEN, "phi_close": V16.PHC, "range": V16.VJ_RANGE, "table": V16.grip_table()}
    meta["V19"] = {"gear": {"m": GEAR_M, "z": GEAR_Z, "pa_deg": GEAR_PA, "face_mm": GEAR_ZR[1] - GEAR_ZR[0], "sector_deg": SECTOR, "centres_mm": CD},
                   "housing": {"wall": CW, "ax_clear": AX_CLR, "body_ax": BODY_AX, "slot_out": SLOT_OUT_W, "slot_wire": SLOT_WIRE_W},
                   "screw": {"under_head_mm": UNDER_HEAD, "into_disc_if_7_under_head": V18.DISC_SCREW_L - UNDER_HEAD, "hub_r": V18.HUB_R},
                   "rise": {"arm": ARM_RISE, "follower": FOLLOWER_RISE}, "lift": {"stop": LIFT_STOP, "firmware": LIFT_FW, "pick": Z.THETA_PICK, "bumper": BUMPER},
                   "claw_stops": {"crab": CRAB_STOP, "silicone": SIL_STOP, "right_extra_deg": RIGHT_EXTRA},
                   "firmware_phi": {"crab": [PHI_FW_OPEN, PHI_FW_CLOSE], "silicone": [round(PHI_SIL[0], 2), round(PHI_SIL[1], 2)]},
                   "post": {"r": POST_R, "R": STOP_R, "beta": STOP_BETA}}
    json.dump(meta, open(rp, "w"), indent=1)
    bad = [r for r in meta["VJAW"]["table"] if r["overlap_mm2"] > 0.5 or max(r["face_gap_mm"]) > 0.05 or r["blocked_entry_mm2"] > 0.5]
    print(f"grip table: {len(meta['VJAW']['table'])} sizes, {len(bad)} failing", bad)
    print(f"overlaps >1 mm3: {len(rep['collisions'])} total = {len(real)} real + {len(stop_contacts)} at the printed stops + {len(squeeze)} silicone pad squeeze")
    for r in real:
        print("   REAL", r)
    print("bolt paths blocked:", len(rep.get("bolt_paths_blocked", [])), "of", len(rep.get("bolt_paths", [])))
    print("screw engagement (7 under head): min", min(r["engagement_if_7_under_head_mm"] for r in rep["screw_engagement"]),
          "max", max(r["engagement_if_7_under_head_mm"] for r in rep["screw_engagement"]), "over", len(rep["screw_engagement"]), "screws")
    print("mesh:", rep["mesh"]["complete_from_phi_above"], rep["mesh"]["complete_up_to_phi_below"])
    print("v17 numbers:", json.dumps(V17.v17_report()))
    info = V16.orient_kits()
    for k, v in info.items():
        print(f"oriented {k:34s} h={v['height_mm']:6.1f} foot={v['footprint_mm']} max layer {v['max_layer_area_mm2']} mm2 wt={v['watertight']}")
    json.dump(hardware_list(), open(os.path.join(Y.OUT, "viewer", "hardware.json"), "w"), indent=0)
    print("hardware.json written")


if __name__ == "__main__":
    main()
