#!/usr/bin/env python3
"""
Project Clamp v10 - designed for Phrozen TR300 (rigid, strong, brittle) + Siraya Tenacious Flex.

TR300 (Phrozen data, 30 min UV): tensile 59.9 MPa, elongation 3.9 %, modulus 3.44 GPa,
notched Izod 22 J/m, 80 Shore D, 1.17 g/cm3. Strong and stiff -> thin walls; brittle and
notch-sensitive -> no flexing snap features, filleted corners, uniform wall thickness.
Resin fit guidance: hole tolerance ~+-0.3 mm, moving parts need ~0.5 mm diametral clearance,
thick walls around a hole shrink it more. All fits below are parameters - tune with fit_test.

What changed from v9:
  * Gripper is now RACK AND PINION: one 16T pinion on the grip servo drives two racks in
    opposite directions. Each rack, its arm and its jaw are ONE printed part that slides in a
    dovetail rail under the deck. No hinges, nothing flexes, jaws move in a straight line.
  * Arm pivots G1, G2, S2 are TWIST-LOCK (bayonet) pins: two lugs pass through matching slots
    only with the arm held straight up; lowered into its working range (+-45 deg) it is locked.
  * Swivel: plain post in a plain bore, held from below by a Tenacious Flex clip (the flexible
    part does the flexing, not the TR300), clip slightly preloaded so the turntable can't rock.
  * Servo shafts: printed 25T spline hubs with resin clearance.
  * Lighter: Voronoi lightening of plates, thinner links with thick bosses, uniform walls.

    python clamp_arm_v10.py        # writes out_v10/ and print_kit/with_swivel, print_kit/no_swivel
"""
import json
import math
import os
import shutil
import sys
import time

import numpy as np
import shapely
from shapely.geometry import MultiPoint, Polygon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm as v1  # noqa: E402
import clamp_arm_v2 as v2  # noqa: E402  (sets resin defaults on v1; overridden below)
import clamp_arm_v6 as v6  # noqa: E402
import clamp_arm_v7 as v7  # noqa: E402
import clamp_arm_v8 as v8  # noqa: E402
import clamp_arm_v9 as v9  # noqa: E402
import lattice_fe as fe  # noqa: E402
from build123d import Align, Box, Compound, Cylinder, Location, Plane, Pos, Rot, export_step, export_stl, mirror  # noqa: E402
from clamp_arm import (ARM_L, CHEEK_Y, FLANGE_DX, FLANGE_DY, FLANGE_Z, G1, G2, HEAD_PX, LineString, S1, S2,  # noqa: E402
                       SERVO_CX, SERVO_H, SERVO_L, SERVO_W, SHAFT_FROM_END, box, circ, cyl_y, cyl_z, hull, involute_gear,
                       prism, rot_about_y, rot_about_z, sbox, smooth, unary_union, vol, xz_plate, yz_plate)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "out_v10")

# ============================== MATERIAL + FITS ===============================
TR300 = {"tensile_MPa": 59.9, "elongation_pct": 3.9, "modulus_MPa": 3443.7, "izod_J_per_m": 22.1,
         "shore_D": 80, "density": 1.17}
CLR_ROT = 0.30        # radial clearance, rotating pins (moving parts ~0.5-0.6 mm diametral)
CLR_SLIDE = 0.30      # per side, rack dovetails
CLR_AX = 0.30         # axial play at twist-lock lugs
CLR_BEARING = 0.20    # radial, swivel post (preloaded by the flex clip, so it can't rock)
CLR_SLIP = 0.10       # per side, cowl in its groove (no interference: TR300 is brittle)
SPLINE_CLR = 0.15     # radial, servo spline sockets
BL_GEAR = 0.20        # backlash per gear (resin teeth print slightly fat)
EAR_PILOT = 2.6       # ear screws from the servo box self-tap here (gently: TR300 is brittle)
v1.CLR = 0.30         # servo pocket clearance
v1.BACKLASH = BL_GEAR

# ============================== GRIPPER (rack & pinion) =======================
PIN_M, PIN_ZT = 2.0, 16
R_P = PIN_M * PIN_ZT / 2                  # 16 mm pitch radius
RACK_Z = (0.0, 8.0)
RACK_BODY = (R_P + 2.5, R_P + 10.0)       # x span behind the tooth roots (18.5 .. 26)
RACK_YR = (-38.0, 40.0)                   # rack F (right) extent in its own frame; rack B mirrored
TEETH_YR = (-30.0, 30.0)
TONGUE = (2.0, 3.0, 3.0)                  # dovetail half-width at root, at top, height (on the rack top)
RAIL_HALF = 6.0                           # rail plate half-thickness around the tongue centre
RAIL_Y = 40.0                             # rails span y = +-40
ARM_Y = (29.5, 38.5)                      # right arm y span at s = 0 (left mirrored)
ARM_Z = (-12.0, -0.5)
JAW_DX = 6.0                              # v6/v8 jaw + FLEX moved 6 mm forward
PAD_GAP0 = 41.5                           # pad-to-pad gap at s = 0
JAW_DY = -(PAD_GAP0 / 2) - (v2.Y_BLADE_IN + 10.0)   # left jaw shift: v6 pad skin (-7) -> -20.75
S_RANGE = (-21.5, 21.0)                   # rack travel (s = right rack +y); pads touch at s = -20.75
GRIP_TOP = 15.0                           # grip servo case top (shaft down onto the pinion)


def tip_gap(s):
    return PAD_GAP0 + 2 * s - 2.0


def s_for_tip_gap(g):
    return (g + 2.0 - PAD_GAP0) / 2


# ============================== HELPERS =======================================
def _plane(origin, axis):
    ax = tuple(float(a) for a in axis)
    xd = (1.0, 0.0, 0.0) if abs(ax[0]) < 0.9 else (0.0, 1.0, 0.0)
    return Plane(origin=origin, x_dir=xd, z_dir=ax)


A_MIN = (Align.CENTER, Align.CENTER, Align.MIN)


def bayonet_pin(origin, axis, female_t, d=6.0, gap=1.0, collar_d=9.0, lug_t=2.0, lug_e=1.4, lug_w=2.0):
    """Male twist-lock pin: lugs along the plane's x direction, beyond the female part."""
    s = gap + female_t + CLR_AX
    p = Cylinder(d / 2, s + lug_t, align=A_MIN)
    if collar_d:
        p = p + Cylinder(collar_d / 2, gap, align=A_MIN)
    for sg in (1, -1):
        p = p + Pos(sg * (d / 2 + lug_e / 2 - 0.4), 0, s + lug_t / 2) * Box(lug_e + 0.8, lug_w, lug_t)
    return _plane(origin, axis).location * p


def bayonet_hole(origin, axis, length, d=6.0, lug_e=1.4, lug_w=2.0, key_rot=90.0):
    """Female twist-lock hole (cut tool): round hole + two keyways rotated key_rot from the lugs."""
    a = (Align.CENTER, Align.CENTER, Align.MIN)
    h = Pos(0, 0, -1) * Cylinder(d / 2 + CLR_ROT, length + 2, align=a)
    r_out = d / 2 + lug_e + CLR_ROT
    for sg in (1, -1):
        h = h + Pos(0, 0, -1) * Pos(sg * r_out / 2, 0, 0) * Box(r_out, lug_w + 2 * CLR_ROT, length + 2, align=a)
    h = Rot(0, 0, key_rot) * h
    return _plane(origin, axis).location * h


def spline_socket(origin, axis, depth, clr=None):
    clr = SPLINE_CLR if clr is None else clr
    ro, ri = v9.SPLINE_OD / 2 + clr, v9.SPLINE_ROOT / 2 + clr
    pts = [((ro if k % 2 == 0 else ri) * math.cos(math.pi * k / v9.SPLINE_N),
            (ro if k % 2 == 0 else ri) * math.sin(math.pi * k / v9.SPLINE_N)) for k in range(2 * v9.SPLINE_N)]
    return _plane(origin, axis).location * prism(Polygon(pts), 0, depth, spline=False)


def spline_hub(part, horn_face_pt, toward):
    """Hub boss from the old horn face to 1.5 mm from the case top, 25T socket, centre-screw hole."""
    hx, hy, hz = horn_face_pt
    tx, ty, tz = toward
    span = v1.HORN_FACE - v9.HUB_FACE
    face = (hx + tx * span, hy + ty * span, hz + tz * span)
    part = part + _plane((hx - tx * 0.01, hy - ty * 0.01, hz - tz * 0.01), toward).location * Cylinder(
        v9.HUB_R, span + 0.01, align=A_MIN)
    back = (-tx, -ty, -tz)
    part = part - spline_socket((face[0] + tx * 0.1, face[1] + ty * 0.1, face[2] + tz * 0.1), back,
                                (v9.SPLINE_END - v9.HUB_FACE) + 0.7)
    part = part - _plane((face[0] + tx, face[1] + ty, face[2] + tz), back).location * Cylinder(
        v9.SCREW_D / 2 + 0.1, 60, align=A_MIN)
    return part


def voronoi_holes(region, keep=None, cell=10.0, web=2.4, rim=2.6, round_r=1.6, seed=7, min_area=7.0):
    """Organic lightening: Voronoi cells inside `region` (inset by rim, minus keep zones), shrunk by web/2."""
    allowed = region.buffer(-rim)
    if keep is not None and not keep.is_empty:
        allowed = allowed.difference(keep.buffer(rim))
    if allowed.is_empty:
        return []
    minx, miny, maxx, maxy = allowed.bounds
    rng = np.random.default_rng(seed)
    pts = []
    yy = miny
    row = 0
    while yy <= maxy + cell:
        xx = minx + (cell / 2 if row % 2 else 0)
        while xx <= maxx + cell:
            pts.append((xx + rng.uniform(-0.28, 0.28) * cell, yy + rng.uniform(-0.28, 0.28) * cell))
            xx += cell
        yy += cell * 0.87
        row += 1
    cells = shapely.voronoi_polygons(MultiPoint(pts), extend_to=allowed.buffer(cell))
    out = []
    for c in cells.geoms:
        g = c.intersection(allowed).buffer(-web / 2)
        if g.is_empty:
            continue
        g = g.buffer(-round_r).buffer(round_r)
        for gg in (g.geoms if hasattr(g, "geoms") else [g]):
            if gg.area >= min_area and not gg.buffer(-0.6).is_empty:
                out.append(gg)
    return out


def cut_holes_z(part, holes, z0, z1):
    for g in holes:
        part = part - prism(g, z0, z1, spline=False)
    return part


def xz_poly(poly, y0, y1):
    pl = Plane(origin=(0, y1, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
    return pl.location * prism(poly, 0, y1 - y0, spline=False)


def yz_poly(poly, x0, x1):
    pl = Plane(origin=(x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    return pl.location * prism(poly, 0, x1 - x0, spline=False)


def tongue_poly(xc, clr=0.0):
    r0, r1, h = TONGUE
    z0 = RACK_Z[1]
    return Polygon([(xc - r0 - clr, z0 - 0.5), (xc + r0 + clr, z0 - 0.5), (xc + r1 + clr, z0 + h + clr),
                    (xc - r1 - clr, z0 + h + clr)])


def grip_servo_loc():
    return Plane(origin=(0, 0, GRIP_TOP), x_dir=(1, 0, 0), z_dir=(0, 0, -1)).location


COWL_T = 1.8             # cowl wall (TR300 is stiff: 1.8 mm is plenty for a cover)
COWL_INNER = hull(circ(-30, 0, 12), circ(9.5, 0, 11))


# ============================== GRIPPER PARTS =================================
def make_pinion():
    g = prism(involute_gear(PIN_M, PIN_ZT, 0, 0, 0.0, backlash=BL_GEAR), RACK_Z[0], RACK_Z[1], spline=False)
    g = g + cyl_z(0, 0, 9.0, RACK_Z[0], RACK_Z[1])
    for k in range(6):                                                     # web lightening
        a = math.radians(30 + 60 * k)
        g = g - cyl_z(10.4 * math.cos(a), 10.4 * math.sin(a), 1.6, -1, 9)
    g = spline_hub(g, (0, 0, RACK_Z[1]), (0, 0, 1))
    return g - cyl_z(0, 0, v9.SCREW_HEAD_D / 2, -1, 3.0)


def rack_teeth(side):
    """Plan polygon of a rack (side +1 = front/right rack F at x>0, -1 = rear/left rack B)."""
    p = math.pi * PIN_M
    hp = (p / 2 - BL_GEAR) / 2
    t20 = math.tan(math.radians(20))
    root, tip = R_P + 1.25 * PIN_M, R_P - PIN_M
    body = sbox(RACK_BODY[0] - 0.01, RACK_YR[0], RACK_BODY[1], RACK_YR[1])
    teeth = []
    k0, k1 = int(TEETH_YR[0] // p) - 1, int(TEETH_YR[1] // p) + 1
    for k in range(k0, k1 + 1):
        yc = (k + 0.5) * p
        if not (TEETH_YR[0] <= yc <= TEETH_YR[1]):
            continue
        teeth.append(Polygon([(root, yc - hp - 2.5 * t20), (tip, yc - hp + 2.0 * t20),
                              (tip, yc + hp - 2.0 * t20), (root, yc + hp + 2.5 * t20)]))
    poly = smooth(unary_union([body] + teeth), 0.3, 0)
    if side < 0:
        poly = shapely.affinity.scale(poly, xfact=-1, yfact=-1, origin=(0, 0))
    return poly


def make_jaw_body_left():
    """v6 jaw without its four-bar tab: spine (with gauge ticks), blade, slide-on groove."""
    x_fa = v2.FA0[0]
    W = v6.W
    f = xz_plate(smooth(sbox(x_fa + 2, -10.0, v6.X_BLADE_TIP + 2, -0.5), 0, 3), W(-9), W(3), fillet=0.8)
    f = f + xz_plate(smooth(sbox(x_fa + 2, v6.RIG_Z0, v6.X_BLADE_TIP, -9.0), 0, 2), W(-6), W(0), fillet=0.6)
    f = f - v6._yz_groove(v6.X_PAD[0] + 1.0, v6.X_BLADE_TIP + 1.0, -6.0)
    for xa, xb in ((49.5, 62.5), (69.5, 82.5)):                       # spine windows: top + bottom chords carry the squeeze
        f = f - xz_poly(smooth(sbox(xa, -8.0, xb, -3.2), 0, 2.0), W(-10), W(4))
    for k in range(11):
        xt = v6.X_PAD[0] + 1 + 4 * k
        f = f - box(xt - 0.3, xt + 0.3, W(-4 if k % 5 == 0 else 0), W(3.1), -1.1, 0)
    return f


ARM_WEB = 3.0            # jaw arm: 3 mm vertical web ...
ARM_FL_D = (16.0, 10.0)  # ... + horizontal flange this deep (y) at the rack / at the jaw ...
ARM_ROOT_KEEP, ARM_JOIN_KEEP, ARM_FL_CELL = 3.0, 9.0, 8.0   # flange solid zones / pattern cell
ARM_FL_T = 4.0           # ... and this thick: an L-section that is deep in the squeeze direction


def arm_profile(x0, x1, attach_x):
    """XZ profile of a jaw arm: deep under the rack, slimmer forward, organic windows."""
    z0, z1 = ARM_Z
    xj = v2.FA0[0] + 2 + JAW_DX                       # spine rear; silicone starts 3 mm later at z <= -10.1
    poly = unary_union([sbox(attach_x[0], z0, attach_x[1], 0.02), sbox(x0, z0, xj - 1.0, z1),
                        sbox(xj - 3.0, -9.5, x1, z1)])
    poly = smooth(poly, 3, 1.0)
    keep = unary_union([sbox(attach_x[0] - 3, z0 - 1, attach_x[1] + 3, 1), sbox(x1 - 9, z0 - 1, x1 + 1, 1)])
    holes = voronoi_holes(poly, keep, cell=9.0, web=2.4, rim=2.4, round_r=1.4, seed=3, min_area=5.0)
    return poly.difference(unary_union(holes)) if holes else poly


def make_rack_jaw(side):
    """side +1: right jaw on the front rack F;  side -1: left jaw on the rear rack B. Pose s = 0."""
    rack = prism(rack_teeth(side), RACK_Z[0], RACK_Z[1], spline=False)
    xc = side * (RACK_BODY[0] + RACK_BODY[1]) / 2
    rack = rack + xz_poly(tongue_poly(xc), side * RACK_YR[0] if side > 0 else -RACK_YR[1],
                          side * RACK_YR[1] if side > 0 else -RACK_YR[0])
    x_end = v2.FA0[0] + 2 + JAW_DX + 6.0
    att = (R_P - 2.0, RACK_BODY[1]) if side > 0 else (-RACK_BODY[1], -(R_P - 2.0))
    x0 = att[0]
    yi = ARM_Y[0]                                                      # inner face, in line with the spine
    ya, yb = (yi, yi + ARM_WEB) if side > 0 else (-yi - ARM_WEB, -yi)
    arm = xz_poly(arm_profile(x0, x_end, att), ya, yb)                 # vertical web
    d0, d1 = ARM_FL_D                                                  # horizontal flange, deep at the rack, Voronoi truss
    xa = att[1] + ARM_ROOT_KEEP
    fl = smooth(Polygon([(x0, 0), (x0, d0), (xa, d0), (x_end - 6, d1), (x_end, d1), (x_end, 0)]), 0, 2.5)
    fkeep = unary_union([sbox(x0 - 1, -1, xa, d0 + 1), sbox(x_end - ARM_JOIN_KEEP, -1, x_end + 1, d0 + 1), sbox(x0 - 1, -1, x_end + 1, ARM_WEB + 0.6)])
    fh = voronoi_holes(fl, fkeep, cell=ARM_FL_CELL, web=2.4, rim=2.2, round_r=1.3, seed=9, min_area=4.0)
    fl = fl.difference(unary_union(fh)) if fh else fl
    rack_end = RACK_YR[1] - yi                                          # rack reaches this far outward from yi (both sides)
    fl = unary_union([fl, sbox(att[0], 0, att[1], min(d0, rack_end))])
    fl = shapely.affinity.scale(fl, xfact=1, yfact=side, origin=(0, 0))
    fl = shapely.affinity.translate(fl, 0, side * yi)
    fl_top = ARM_Z[1] - 0.25                                           # not flush with the spine top (coplanar faces mesh badly)
    arm = arm + prism(fl, fl_top - ARM_FL_T, fl_top, spline=False)
    arm = arm + prism(sbox(att[0], min(side * yi, side * (yi + min(d0, rack_end))), att[1],
                           max(side * yi, side * (yi + min(d0, rack_end)))), fl_top - 1.0, RACK_Z[0] + 0.03, spline=False)
    body = Pos(JAW_DX, JAW_DY, 0) * make_jaw_body_left()
    if side > 0:
        body = mirror(body, about=Plane.XZ)
    return rack + arm + body


def make_head():
    cy0, cy1 = CHEEK_Y
    xf = (RACK_BODY[0] + RACK_BODY[1]) / 2           # rail centre x (front); rear = -xf
    deck = unary_union([sbox(-61, -cy1 + 0.5, -40, cy1 - 0.5), sbox(-38.5, -13.5, 18.5, 13.5),
                        sbox(-xf - RAIL_HALF, -RAIL_Y, -xf + RAIL_HALF, RAIL_Y),
                        sbox(xf - RAIL_HALF, -RAIL_Y, xf + RAIL_HALF, RAIL_Y),
                        sbox(-xf, -13.5, xf, 13.5), sbox(-61, -16, -xf, 16)])
    deck = smooth(deck, 6, 3)
    keep = unary_union([sbox(-34.8, -14.8, 15.3, 14.8), COWL_INNER.buffer(4.0),
                        sbox(-xf - RAIL_HALF, -RAIL_Y, -xf + RAIL_HALF, RAIL_Y),
                        sbox(xf - RAIL_HALF, -RAIL_Y, xf + RAIL_HALF, RAIL_Y),
                        sbox(-62, -cy1 - 1, -38, -cy0 + 1), sbox(-62, cy0 - 1, -38, cy1 + 1), sbox(-57, -cy1, -43, cy1)])
    deck = deck.difference(unary_union(voronoi_holes(deck, keep, cell=11, web=2.6, rim=2.6, seed=11)))
    h = prism(deck, v1.DECK_Z0, v1.DECK_Z1, spline=False)
    cheek = unary_union([circ(*G1, 10), circ(*G2, 10), sbox(-62, v1.DECK_Z0 - 4, -38, v1.DECK_Z1 + 5),
                         hull(circ(*G2, 6.5), circ(-40, v1.DECK_Z0 - 2, 4.5)),
                         hull(circ(*G2, 6.5), circ(-60, v1.DECK_Z0 - 2, 4.5))])
    cheek = smooth(cheek, 8, 1.5).intersection(sbox(-80, -40, 0, v1.DECK_Z1 - 0.5))
    cheek = cheek.difference(smooth(hull(circ(HEAD_PX, G2[1] + 13, 3.5), circ(HEAD_PX, G1[1] - 13, 3.5)), 0, 0))
    ckeep = unary_union([circ(*G1, 9.0), circ(*G2, 9.0), sbox(-80, v1.DECK_Z0 - 3.0, 0, 60)])
    choles = voronoi_holes(cheek, ckeep, cell=8.5, web=2.4, rim=2.4, seed=17, min_area=6)
    cheek = cheek.difference(unary_union(choles)) if choles else cheek
    for ya, yb in ((-cy1, -cy0), (cy0, cy1)):
        h = h + xz_plate(cheek, ya, yb, fillet=0.8)
    for (cx, cz), r in ((G1, 5.5), (G2, 6.5)):                          # open-section cross ties (no resin traps)
        tie = unary_union([sbox(cx - r, cz - 1.6, cx + r, cz + 1.6), sbox(cx - 1.6, cz - r, cx + 1.6, cz + r), circ(cx, cz, 3.2)])
        h = h + xz_poly(smooth(tie, 0.8, 0), -cy0 - 0.5, cy0 + 0.5)
    # rails: plates hanging from the deck, dovetail groove on their bottom face
    zb = RACK_Z[1] + CLR_SLIDE
    for sgn in (1, -1):
        prof = sbox(-RAIL_Y, zb, RAIL_Y, v1.DECK_Z0 + 0.5)
        if sgn < 0:   # rear rail passes the servo: window above the rail band
            prof = prof.difference(sbox(-11.5, zb + 6.2, 11.5, v1.DECK_Z1 + 1))
        prof = smooth(prof, 4, 1.0)
        keep = sbox(-RAIL_Y - 1, zb - 1, RAIL_Y + 1, zb + 6.2)
        holes = voronoi_holes(prof, keep, cell=9.5, web=2.4, rim=2.4, seed=5 + sgn, min_area=6)
        prof = prof.difference(unary_union(holes)) if holes else prof
        x0 = sgn * xf - RAIL_HALF
        band = prof.intersection(sbox(-RAIL_Y - 1, zb - 1, RAIL_Y + 1, zb + 7.0))
        web = prof.intersection(sbox(-RAIL_Y - 1, zb + 6.0, RAIL_Y + 1, v1.DECK_Z1))
        plate = yz_poly(band, x0, x0 + 2 * RAIL_HALF) + yz_poly(web, sgn * xf - 2.2, sgn * xf + 2.2)   # T-section
        plate = plate - xz_poly(tongue_poly(sgn * xf, CLR_SLIDE), -RAIL_Y - 1, RAIL_Y + 1)
        h = h + plate
    # servo cutout, ear pilots, cowl groove
    c = v1.CLR
    sx0 = -(SERVO_L - SHAFT_FROM_END) - c
    h = h - box(sx0, SHAFT_FROM_END + c, -SERVO_W / 2 - c, SERVO_W / 2 + c, v1.DECK_Z0 - 1, v1.DECK_Z1 + 1)
    for dx in (-FLANGE_DX / 2, FLANGE_DX / 2):
        for dy in (-FLANGE_DY / 2, FLANGE_DY / 2):
            h = h - cyl_z(SERVO_CX + dx, dy, EAR_PILOT / 2, v1.DECK_Z0 - 1, v1.DECK_Z1 + 1)
    groove = COWL_INNER.buffer(COWL_T + CLR_SLIP, quad_segs=24).difference(COWL_INNER.buffer(-CLR_SLIP, quad_segs=24))
    h = h - prism(groove, v1.DECK_Z1 - 2.0, v1.DECK_Z1 + 0.5, spline=False)
    # twist-lock pins for the arm
    h = h + bayonet_pin((HEAD_PX, -cy1, G1[1]), (0, -1, 0), v1.MAIN_Y[1] - v1.MAIN_Y[0])   # through the main link's 7 mm boss
    h = h + bayonet_pin((HEAD_PX, cy1, G2[1]), (0, 1, 0), v1.FOLL_Y[1] - v1.FOLL_Y[0])     # through the follower's 6 mm boss
    return h


def make_cowl():
    from build123d import Axis, SlotCenterToCenter, extrude
    inner = COWL_INNER
    z0, top = v1.DECK_Z1 - 2.0, GRIP_TOP + SERVO_H + 4.5
    outer = prism(inner.buffer(COWL_T, quad_segs=24), z0, top, fillet=0)
    try:
        outer = outer.fillet(7.0, outer.edges().filter_by(Axis.Z, reverse=True).group_by(Axis.Z)[-1])
    except Exception:  # noqa: BLE001
        pass
    cav = prism(inner, z0 - 1, top - 2.0, fillet=0)
    try:
        cav = cav.fillet(4.6, cav.edges().filter_by(Axis.Z, reverse=True).group_by(Axis.Z)[-1])
    except Exception:  # noqa: BLE001
        pass
    cowl = outer - cav
    zc = (v1.DECK_Z1 + top) / 2 + 1
    for x, tilt in ((-31, 25), (-21, -25), (-11, 25), (-1, -25)):
        tr = math.radians(tilt)
        pl = Plane(origin=(x, 0, zc), x_dir=(math.sin(tr), 0, math.cos(tr)), z_dir=(0, 1, 0))
        cowl = cowl - pl.location * extrude(SlotCenterToCenter(10, 4.5), 20, both=True)
    return cowl - box(-60, -40, -4.5, 4.5, z0 - 1, v1.DECK_Z1 + 7)


# ============================== ARM PARTS =====================================
MAIN_WEB = (v1.MAIN_Y[1] - 4.5, v1.MAIN_Y[1])      # main link web 4.5 mm (inner face fixed)
FOLL_WEB = (v1.FOLL_Y[0], v1.FOLL_Y[0] + 4.0)      # follower web 4.0 mm


def make_main_link():
    prof = v1.link_profile(ARM_L, 17.0, 10.0, 12.5, 8.5, 5.0, 3.0, 2.6, 4, 1.8)
    m = xz_plate(prof, *MAIN_WEB, fillet=0.8)
    m = m + cyl_y(0, 0, 11.0, *v1.MAIN_Y) + cyl_y(ARM_L, 0, 8.0, *v1.MAIN_Y)   # thick bosses only at the joints
    m = spline_hub(m, (0, v1.MAIN_Y[1], 0), (0, 1, 0))
    m = m - cyl_y(0, 0, v9.SCREW_HEAD_D / 2 + 0.1, v1.MAIN_Y[0] - 1, v1.MAIN_Y[0] + 3)
    m = m - bayonet_hole((ARM_L, -CHEEK_Y[1], 0), (0, -1, 0), 1.0 + (v1.MAIN_Y[1] - v1.MAIN_Y[0]) + 1)
    return m


def make_follower():
    prof = v1.link_profile(ARM_L, 9.0, 9.0, 7.8, 7.2, 5.0, 2.6, 2.4, 4, 1.4)
    f = Pos(0, 0, S2[1]) * xz_plate(prof, *FOLL_WEB, fillet=0.6)
    f = f + cyl_y(0, S2[1], 8.0, *v1.FOLL_Y) + cyl_y(ARM_L, S2[1], 8.0, *v1.FOLL_Y)
    f = f - bayonet_hole((ARM_L, CHEEK_Y[1], S2[1]), (0, 1, 0), 1.0 + (v1.FOLL_Y[1] - v1.FOLL_Y[0]) + 1)
    f = f + bayonet_pin((0, v1.FOLL_Y[0], S2[1]), (0, -1, 0), CHEEK_Y[1] - CHEEK_Y[0])   # into the shoulder cheek
    return f


def _base_common(base):
    y0 = v1.PLATE_Y[0]
    for dx in (-FLANGE_DX / 2, FLANGE_DX / 2):
        for dz in (-FLANGE_DY / 2, FLANGE_DY / 2):
            base = base + cyl_y(SERVO_CX + dx, dz, 1.75, y0, y0 + 5) - cyl_y(SERVO_CX + dx, dz, EAR_PILOT / 2, y0 - 1, y0 + 6)
    base = base - bayonet_hole((S2[0], v1.FOLL_Y[0], S2[1]), (0, -1, 0), 1.0 + (CHEEK_Y[1] - CHEEK_Y[0]) + 0.6)
    lug_r = 3.0 + 1.4 + 0.9
    base = base - cyl_y(S2[0], S2[1], lug_r, CHEEK_Y[0] - 3.3, CHEEK_Y[0] + 0.01)      # room for the lugs to turn
    # windows in the solid struts of the servo plate and the cheek (v1/v2 struts, TR300 needs only the rims)
    y0, y1 = v1.PLATE_Y
    for a, b, r, t0, t1, ys in (((-37, -12), (-46, -57), 6.5, 10.2, 33.0, (y0, y1)),
                                (S2, (-22, -14), 5.5, 12.9, 25.7, (y0, y1)), (S2, (15, -14), 5.5, 12.9, 22.4, (y0, y1)),
                                (S2, (-30, -57), 5.0, 12.9, 26.4, (y0, y1)), (S2, (19, -57), 5.0, 12.9, 19.5, (y0, y1)),
                                (S2, (-30, -57), 5.5, 12.9, 26.4, CHEEK_Y), (S2, (19, -57), 5.5, 12.9, 19.5, CHEEK_Y),
                                (S2, (-46, -22), 5.0, 12.9, 42.0, CHEEK_Y)):
        base = base - xz_poly(strut_window(a, b, r, t0, t1), ys[0] - 0.5, ys[1] + 0.5)
    return base


def strut_window(a, b, r, t0, t1, wall=2.4):
    """Slot inside a hull(circle r at a, circle r at b) strut, from t0 to t1 mm along it (round ends included)."""
    L = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    rw = r - wall
    p0 = (a[0] + ux * (t0 + rw), a[1] + uy * (t0 + rw))
    p1 = (a[0] + ux * (t1 - rw), a[1] + uy * (t1 - rw))
    return LineString([p0, p1]).buffer(rw, quad_segs=12)


def floor_lighten(base, fz, keep_extra=None, extra_region=None):
    fz0, fz1 = fz
    y0, y1 = v1.PLATE_Y[0], CHEEK_Y[1]
    region = smooth(sbox(-54, y0 - 2, 26, y1 + 2), 0, 6)
    if extra_region is not None:
        region = smooth(unary_union([region, extra_region]), 4, 0)
    keep = unary_union([sbox(-60, v1.PLATE_Y[0] - 3, 30, v1.PLATE_Y[1] + 2), sbox(-60, CHEEK_Y[0] - 2, 30, CHEEK_Y[1] + 3),
                        sbox(-53, -20, -44, 40)] + [circ(x, y, 5.0) for x in (-40.0, 14.0) for y in (-1.0, 21.0)]
                       + ([keep_extra] if keep_extra is not None else []))
    holes = voronoi_holes(region, keep, cell=13, web=2.4, rim=2.0, seed=21)
    return cut_holes_z(base, holes, fz0 - 0.5, fz1 + 0.5)


def make_base_fixed():
    b = _base_common(v1.make_base())
    return floor_lighten(b, (-62.0, -56.0))


POST_OD, POST_ID = 16.0, 10.0
POST_Z0, BORE_BOT = -70.0, -95.0
CLIP_T = 1.8
CLIP_R = 11.0            # clip outer radius: 1 mm inside the r12 pocket, passes the r12.6 hole in the pedestal floor
CLIP_PLAY = 0.1


def make_base_turntable():
    b = _base_common(v2.make_base_turntable())
    yx, yy = v2.YAW_XY
    b = b + cyl_z(yx, yy, 4.4, -70.0, v2.FLOOR_Z[1]) - cyl_z(yx, yy, 6.2, -72.0, -70.0)
    post = cyl_z(yx, yy, POST_OD / 2, BORE_BOT - 3.0, POST_Z0 + 0.01) - cyl_z(yx, yy, POST_ID / 2, BORE_BOT - 4, POST_Z0 - 3)
    groove_lo = BORE_BOT - CLIP_T - CLIP_PLAY                             # 0.1 mm play: retains, no rubber drag
    post = post - (cyl_z(yx, yy, POST_OD / 2 + 1, groove_lo - 0.0, BORE_BOT + 0.5) - cyl_z(yx, yy, POST_OD / 2 - 1.2, groove_lo - 1, BORE_BOT + 1))
    b = b + post
    ring = circ(yx, yy, 24.0).difference(circ(yx, yy, 11.5))            # ring gear: 5 spokes instead of a disc
    spokes = unary_union([LineString([(yx, yy), (yx + 30 * math.cos(math.radians(18 + 72 * k)),
                                                yy + 30 * math.sin(math.radians(18 + 72 * k)))]).buffer(2.6) for k in range(5)])
    pockets = smooth(ring.difference(spokes), 0, 1.5)
    for g in (pockets.geoms if hasattr(pockets, "geoms") else [pockets]):
        b = b - prism(g, -70.5, -61.6, spline=False)
    b = b - (cyl_z(yx, yy, 34.0, -71.0, -67.5) - cyl_z(yx, yy, 24.2, -72, -67))   # 5.5 mm tooth face is enough at m1.5
    return floor_lighten(b, v2.FLOOR_Z, keep_extra=circ(yx, yy, 12.0), extra_region=circ(yx, yy, 30.0))


def make_pedestal():
    p = v2.make_pedestal()
    yx, yy = v2.YAW_XY
    px, py = v2.PIN_XY
    p = p + cyl_z(yx, yy, 16.0, -103.4, -70.0)
    p = p - cyl_z(yx, yy, POST_OD / 2 + CLR_BEARING, BORE_BOT, -69.0)
    p = p - cyl_z(yx, yy, 12.0, -104.0, BORE_BOT)
    deck_z = (v2.YAW_CASE_TOP - SERVO_H + FLANGE_Z - 5.0, v2.YAW_CASE_TOP - SERVO_H + FLANGE_Z)
    for dl in (-FLANGE_DX / 2, FLANGE_DX / 2):
        for dw in (-FLANGE_DY / 2, FLANGE_DY / 2):
            x, y = px + dw, py + SERVO_CX + dl
            p = p + cyl_z(x, y, 1.75, *deck_z) - cyl_z(x, y, EAR_PILOT / 2, deck_z[0] - 1, deck_z[1] + 1)
    region = smooth(v1.hull(circ(yx, yy, 30), sbox(-86, -46, -38, 32)), 0, 8)
    keep = unary_union([circ(yx, yy, 19.0), smooth(sbox(px - 16, py - 39, px + 16, py + 23), 0, 8)]
                       + [circ(x, y, 5.5) for x, y in ((-80, -40), (-80, 26), (5, -17), (5, 23))]
                       + [hull(circ(yx, yy, 3), circ(yx + 26 * math.cos(math.radians(a)), yy + 26 * math.sin(math.radians(a)), 2.2)).buffer(2.5)
                          for a in (35, -35, 180)])
    holes = voronoi_holes(region, keep, cell=13, web=2.6, rim=2.4, seed=31)
    p = cut_holes_z(p, holes, v2.PED_FLOOR[0] - 1, v2.PED_FLOOR[1] + 0.6)
    p = p - (cyl_z(yx, yy, 14.5, -92.0, -69.0) - cyl_z(yx, yy, 11.0, -93, -68))          # hub: open-top annular slot (drains)
    deck_reg = smooth(unary_union([smooth(sbox(px - 15, py - 38, px + 15, py + 22), 0, 8),
                                   v1.hull(sbox(px, py - 13, px + 8, py + 13), circ(yx, yy, 16))]), 8, 2)
    dkeep = unary_union([sbox(px - 15.5, py - 39.5, px + 15.5, py + 21.5), circ(yx, yy, 19.0)])
    dholes = voronoi_holes(deck_reg, dkeep, cell=9, web=2.4, rim=2.2, seed=33, min_area=5)
    return cut_holes_z(p, dholes, deck_z[0] - 0.5, deck_z[1] + 0.5)


def make_yaw_pinion():
    p = v2.make_pinion()
    px, py = v2.PIN_XY
    p = p + cyl_z(px, py, 9.5, -70.0, -62.5)
    p = spline_hub(p, (px, py, -70.0), (0, 0, -1))
    return p - cyl_z(px, py, v9.SCREW_HEAD_D / 2 + 0.1, -65.5, -61)


def make_flex_clip():
    """Tenacious Flex ring (OD 22, fits the 25 mm access hole under the pedestal) that stretches over the post end
    and drops into its groove. Two pull lugs stand on one face; print flat, lugs up, no supports."""
    ring = cyl_z(0, 0, CLIP_R, 0, CLIP_T) - cyl_z(0, 0, POST_OD / 2 - 1.2 + 0.1, -1, CLIP_T + 1)
    lug = prism(smooth(sbox(CLIP_R - 2.4, -3, CLIP_R, 3), 0, 1.0), CLIP_T - 0.01, CLIP_T + 4.0, spline=False)
    return ring + lug + Rot(0, 0, 180) * lug


# ============================== FIT TEST COUPONS ==============================
FIT_STEPS = (0.20, 0.25, 0.30, 0.40)


def make_fit_test_holes():
    """Coupon A (6 mm thick): holes for the 6 mm test pin with radial clearance 0.20/0.25/0.30/0.40
    (1..4 notches), one twist-lock hole at the v10 default, two dovetail grooves (0.25 / 0.35 per side)."""
    t = 6.0
    blk = Box(96, 28, t, align=(Align.CENTER, Align.CENTER, Align.MIN))
    for i, c in enumerate(FIT_STEPS):
        x = -38 + 14 * i
        blk = blk - cyl_z(x, 4, 3.0 + c, -1, t + 1)
        for k in range(i + 1):
            blk = blk - box(x - 3 + 2 * k, x - 2.3 + 2 * k, 11.5, 14.5, t - 1.0, t + 1)
    blk = blk - bayonet_hole((20, 4, -0.01), (0, 0, 1), t + 0.02)
    for j, (xc, c) in enumerate(((32.0, 0.25), (42.0, 0.35))):
        g = Polygon([(xc - 2 - c, t + 0.01), (xc + 2 + c, t + 0.01), (xc + 3 + c, t - 3 - c), (xc - 3 - c, t - 3 - c)])
        blk = blk - xz_poly(g, -15, 15)
        for k in range(j + 1):
            blk = blk - box(xc - 1.5 + 2 * k, xc - 0.8 + 2 * k, -14.5, -11.5, t - 1.0, t + 1)
    return blk


def make_fit_test_pins():
    """Coupon B: plain 6 mm pin (for the four holes), twist-lock test pin, dovetail tongue (rack size)."""
    base = Box(46, 16, 4, align=(Align.CENTER, Align.CENTER, Align.MIN))
    base = base + cyl_z(-15, 0, 3.0, 3.9, 13.0)
    base = base + bayonet_pin((0, 0, 4.0), (0, 0, 1), 6.0, gap=0.0, collar_d=None)
    base = base + xz_poly(Polygon([(12.0, 3.9), (16.0, 3.9), (17.0, 7.0), (11.0, 7.0)]), -8, 8)
    return base


def make_spline_test():
    blk = Pos(0, 0, 0) * Box(62, 16, 8, align=(Align.CENTER, Align.CENTER, Align.MIN))
    for i, c in enumerate((0.10, 0.15, 0.20, 0.25)):
        x = -22.5 + 15 * i
        blk = blk - spline_socket((x, 0, 8.1), (0, 0, -1), 5.0, clr=c) - cyl_z(x, 0, v9.SCREW_D / 2 + 0.1, -1, 9)
        for k in range(i + 1):
            blk = blk - box(x - 3 + 2.0 * k, x - 2.3 + 2.0 * k, 6.5, 8.5, 6.0, 8.5)
    return blk


# ============================== ASSEMBLY, CHECKS, EXPORT ======================
def flex_pair():
    for k in ("FING_LEN", "FING_OUT", "T_TIP", "X_FING", "X_TIP", "F_NODES", "SPINE_HOLES"):
        setattr(v7, k, getattr(v8, k))
    v7.outer_w = v8.outer_w
    fl = Pos(JAW_DX, JAW_DY, 0) * v8.make_flex_left(v6.make_jaw_left())
    return fl, mirror(fl, about=Plane.XZ)


def grip_pose(P, s):
    beta = math.degrees(s / R_P)
    return {"pinion": rot_about_z(0, 0, beta) * P["pinion"],
            "jaw_r": Pos(0, s, 0) * P["jaw_r"], "jaw_l": Pos(0, -s, 0) * P["jaw_l"],
            "flex_r": Pos(0, s, 0) * P["flex_r"], "flex_l": Pos(0, -s, 0) * P["flex_l"]}


def run_checks(P):
    rep = {"grip": [], "arm": [], "yaw": [], "no_swivel": []}
    lift_srv = v1.lift_servo_loc() * P["servo"]
    grip_srv = grip_servo_loc() * P["servo"]
    yaw_srv = v2.yaw_servo_loc() * P["servo"]
    fixed = {"head": P["head"], "cowl": P["cowl"], "grip_servo": grip_srv}
    s65 = (65.0 - PAD_GAP0) / 2
    for s in (S_RANGE[0], -19.75, s65, 0.0, S_RANGE[1]):
        g = {**fixed, **grip_pose(P, s)}
        if s == s65:
            g["bottle"] = cyl_z((v6.X_PAD[0] + v6.X_PAD[1]) / 2 + JAW_DX, 0, 65.0 / 2 - 0.3, -150, 70)
        names = list(g)
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                a, b = names[i], names[j]
                if {a, b} <= set(fixed):
                    continue
                if {a, b} == {"flex_l", "flex_r"} and s <= -19.75:
                    continue                                # fingertips pressing each other = squeeze
                rep["grip"].append({"s": round(s, 2), "a": a, "b": b, "mm3": round(vol(g[a], g[b]), 2)})
    head_all = {**fixed, **grip_pose(P, 0.0)}
    for th in (v1.ARM_MIN, 0.0, v1.ARM_MAX):
        main = rot_about_y(*S1, th) * P["main_link"]
        foll = rot_about_y(*S2, th) * P["follower_link"]
        hd = {n: Pos(*v1.head_origin(th)) * s for n, s in head_all.items()}
        for base_key, bucket in (("base", "arm"), ("base_fixed", "no_swivel")):
            base = P[base_key]
            pairs = [("base", base, "main_link", main), ("base", base, "follower_link", foll), ("base", base, "lift_servo", lift_srv)]
            if bucket == "arm":
                pairs.append(("main_link", main, "follower_link", foll))
                for n, s in hd.items():
                    pairs += [("main_link", main, n, s), ("follower_link", foll, n, s)]
            for n, s in hd.items():
                pairs.append(("base", base, n, s))
            for na, a, nb, b in pairs:
                rep[bucket].append({"theta": th, "a": na, "b": nb, "mm3": round(vol(a, b), 2)})
        for yaw in (-v2.YAW_MAX, 0.0, v2.YAW_MAX):
            R = rot_about_z(*v2.YAW_XY, yaw)
            pin = rot_about_z(*v2.PIN_XY, -yaw * v2.YAW_RATIO) * P["yaw_pinion"]
            rot = {"main_link": main, "follower_link": foll, "head": hd["head"], "jaw_l": hd["jaw_l"], "jaw_r": hd["jaw_r"],
                   "flex_l": hd["flex_l"], "flex_r": hd["flex_r"]}
            if th == 0.0:
                rot.update({"base": P["base"], "lift_servo": lift_srv})
            for fn, fs in {"pedestal": P["pedestal"], "yaw_servo": yaw_srv, "yaw_pinion": pin}.items():
                for rn, rs in rot.items():
                    rep["yaw"].append({"theta": th, "yaw": yaw, "a": fn, "b": rn, "mm3": round(vol(fs, R * rs), 2)})
    return rep


def stiffness_numbers():
    """Silicone squeeze numbers the viewer and the camera loop use (same Tenacious Flex pieces as v8/v9)."""
    bend, k_tip, tr_tip = v8.finger_numbers()
    k_pad = fe.stiffness(fe.wave_struts(v6.X_NODES[:5], lambda x: 1.45, lambda x: 8.6, fe.amp_rule), 1.45, 8.6, 34.9)
    return {"pad_k_N_per_mm_est": round(float(k_pad), 1), "pad_travel_mm": 5.2, "tip_k_N_per_mm_est": round(float(k_tip), 1),
            "tip_travel_mm": round(tr_tip, 2), "finger_bend_mm_per_N": round(bend, 2), "finger_reach_beyond_pad_mm": v8.FING_LEN}


def main():
    os.makedirs(os.path.join(OUT, "viewer"), exist_ok=True)
    t0 = time.time()
    P = {}
    builders = (("servo", v9.servo_dummy_v9), ("head", make_head), ("cowl", make_cowl), ("pinion", make_pinion),
                ("jaw_r", lambda: make_rack_jaw(1)), ("jaw_l", lambda: make_rack_jaw(-1)),
                ("main_link", make_main_link), ("follower_link", make_follower),
                ("base", make_base_turntable), ("base_fixed", make_base_fixed), ("pedestal", make_pedestal),
                ("yaw_pinion", make_yaw_pinion), ("flex_clip", make_flex_clip), ("fit_holes", make_fit_test_holes),
                ("fit_pins", make_fit_test_pins), ("spline_test", make_spline_test))
    for name, fn in builders:
        P[name] = fn()
        print(f"built {name:14s} vol={P[name].volume/1000:6.2f} cm3 valid={P[name].is_valid} solids={len(P[name].solids())} t={time.time()-t0:5.1f}s")
    P["flex_l"], P["flex_r"] = flex_pair()
    fit_l = vol(P["jaw_l"], P["flex_l"])
    fit_r = vol(P["jaw_r"], P["flex_r"])

    rep = run_checks(P)
    allc = rep["grip"] + rep["arm"] + rep["yaw"] + rep["no_swivel"]
    rep["collisions"] = [r for r in allc if not (r["mm3"] < 1.0)]
    print(f"checks: {len(allc)} pairs, {len(rep['collisions'])} with overlap >1 mm3, flex fit {fit_l:.2f}/{fit_r:.2f}  t={time.time()-t0:5.1f}s")
    for r in rep["collisions"]:
        print("   OVERLAP", r)

    rho = TR300["density"] * 1e-3
    tough = {"head": 1, "cowl": 1, "pinion": 1, "jaw_r": 1, "jaw_l": 1, "main_link": 1, "follower_link": 1}
    mass = {k: round(P[k].volume * rho, 1) for k in list(tough) + ["base", "base_fixed", "pedestal", "yaw_pinion"]}
    mass["flex_l"] = round(P["flex_l"].volume * 1.2e-3, 1)
    head_g = mass["head"] + mass["cowl"] + mass["pinion"] + mass["jaw_r"] + mass["jaw_l"] + 2 * mass["flex_l"] + 60
    bx = (v6.X_PAD[0] + v6.X_PAD[1]) / 2 + JAW_DX
    arm_cm = (ARM_L - HEAD_PX) / 10
    torque = (head_g * (arm_cm + 1.0) + 560 * (arm_cm + bx / 10) + (mass["main_link"] + mass["follower_link"]) * ARM_L / 20) / 1000
    vols = {k: round(P[k].volume / 1000, 2) for k in P if k not in ("servo",)}
    tough_A = sum(vols[k] for k in ("head", "cowl", "pinion", "jaw_r", "jaw_l", "main_link", "follower_link", "base", "pedestal", "yaw_pinion"))
    tough_B = sum(vols[k] for k in ("head", "cowl", "pinion", "jaw_r", "jaw_l", "main_link", "follower_link", "base_fixed"))
    rep.update({"material": TR300, "fits": {"CLR_ROT": CLR_ROT, "CLR_SLIDE": CLR_SLIDE, "CLR_AX": CLR_AX, "CLR_BEARING": CLR_BEARING,
                                            "CLR_SLIP": CLR_SLIP, "SPLINE_CLR": SPLINE_CLR, "BL_GEAR": BL_GEAR, "EAR_PILOT": EAR_PILOT},
                "volumes_cm3": vols, "tough_parts_cm3": {"with_swivel": round(tough_A, 1), "no_swivel": round(tough_B, 1)},
                "mass_g": mass, "head_group_g": round(head_g), "lift_torque_kgcm_500ml": round(torque, 1),
                "tip_gap_range_mm": [round(tip_gap(S_RANGE[0]), 1), round(tip_gap(S_RANGE[1]), 1)],
                "pinion_deg_per_mm_gap": round(math.degrees(1 / (2 * R_P)), 3), "flex_fit_mm3": [round(fit_l, 2), round(fit_r, 2)],
                **stiffness_numbers()})
    print(f"tough resin parts: A {tough_A:.0f} cm3, B {tough_B:.0f} cm3 | head {head_g:.0f} g | torque {torque:.1f} kg*cm")

    lift_srv = v1.lift_servo_loc() * P["servo"]
    h0 = Pos(*v1.head_origin(0))
    world = {"pedestal": P["pedestal"], "yaw_servo": v2.yaw_servo_loc() * P["servo"], "yaw_pinion": P["yaw_pinion"],
             "base": P["base"], "base_fixed": P["base_fixed"], "lift_servo": lift_srv, "main_link": P["main_link"],
             "follower_link": P["follower_link"], "head": h0 * P["head"], "cowl": h0 * P["cowl"],
             "grip_servo": h0 * (grip_servo_loc() * P["servo"])}
    for n in ("pinion", "jaw_l", "jaw_r", "flex_l", "flex_r"):
        world[n] = h0 * P[n]
    for n, s in world.items():
        export_stl(s, os.path.join(OUT, "viewer", f"{n}.stl"), tolerance=0.06, angular_tolerance=0.3)
    common = [n for n in world if n not in ("pedestal", "yaw_servo", "yaw_pinion", "base", "base_fixed")]
    for tag, extra in (("with_swivel", ["pedestal", "yaw_servo", "yaw_pinion", "base"]), ("no_swivel", ["base_fixed"])):
        export_step(Compound(children=[world[n].moved(Location()) for n in common + extra]), os.path.join(OUT, f"assembly_{tag}.step"))

    shared = {"fit_test_A_holes": P["fit_holes"], "fit_test_B_pins": P["fit_pins"], "spline_test": P["spline_test"],
              "main_link": Rot(-90, 0, 0) * P["main_link"], "follower_link": Rot(90, 0, 0) * P["follower_link"],
              "gripper_head": Rot(180, 0, 0) * P["head"], "servo_cowl": Rot(180, 0, 0) * P["cowl"],
              "grip_pinion": Rot(180, 0, 0) * P["pinion"], "rack_jaw_left": P["jaw_l"], "rack_jaw_right": P["jaw_r"]}
    flex = {"FLEX_left": Pos(0, 0, -v6.B) * P["flex_l"], "FLEX_right": Pos(0, 0, -v6.B) * P["flex_r"]}
    kits = {"with_swivel": {**shared, "pedestal": P["pedestal"], "yaw_pinion": Rot(180, 0, 0) * P["yaw_pinion"],
                            "base_turntable": P["base"]},
            "no_swivel": {**shared, "base_fixed": P["base_fixed"]}}
    flex_extra = {"with_swivel": {"FLEX_swivel_clip": P["flex_clip"]}, "no_swivel": {}}
    sizes = {}
    for kit, parts in kits.items():
        d = os.path.join(ROOT, "print_kit", kit)
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(os.path.join(d, "tough_resin"))
        os.makedirs(os.path.join(d, "flex_resin"))
        for n, s in list(parts.items()) + list(flex.items()) + list(flex_extra[kit].items()):
            sub = "flex_resin" if n.startswith("FLEX") else "tough_resin"
            export_stl(s, os.path.join(d, sub, f"{n}.stl"), tolerance=0.015, angular_tolerance=0.1)
            bb = s.bounding_box()
            sizes[n] = [round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)]
    rep["part_size_mm"] = sizes
    meta = {"ARM_L": ARM_L, "HEAD_PX": HEAD_PX, "HEAD_G1Z": v1.HEAD_G1Z, "S2": S2, "R_P": R_P, "PAD_GAP0": PAD_GAP0,
            "S_RANGE": S_RANGE, "YAW_XY": v2.YAW_XY, "PIN_XY": v2.PIN_XY, "YAW_RATIO": v2.YAW_RATIO, "YAW_MAX": v2.YAW_MAX,
            "X_PAD": (v6.X_PAD[0] + JAW_DX, v6.X_PAD[1] + JAW_DX), "X_FING": (v8.X_FING[0] + JAW_DX, v8.X_TIP + JAW_DX),
            "B": v6.B, "PAD_SKIN": v6.PAD_SKIN, "FING_SKIN": v6.FING_SKIN, "BOTTLE": 65.0, "head_origin_0": v1.head_origin(0),
            "report": rep}
    with open(os.path.join(OUT, "report.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print(f"done in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
