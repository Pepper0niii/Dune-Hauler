#!/usr/bin/env python3
"""
Project Clamp - geared bottle gripper + parallelogram lift arm
Actuators: 2x DSServo RDS3225 (25 kg*cm, 40 x 20 x 40.5 mm case)

One script, one parameter block. Every mating dimension (gear centres, pivot
holes, servo pockets, horn pattern) is derived from the constants below, so
changing a number keeps all parts in sync.

    python clamp_arm.py [out_dir]          # build, check, export

World frame (assembled):  X forward, Y left->right, Z up.
S1 = lift-servo shaft = origin. Arm angle THETA (deg) is measured from horizontal.
Head frame: origin midway between the two gear axes, gear layer z in [0, GEAR_T].
"""
import json
import math
import os
import sys
import time

from shapely.geometry import LineString, MultiPolygon, Point, Polygon
from shapely.geometry import box as sbox
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from build123d import (Align, Axis, Box, Compound, Cylinder, Edge, Face, Location,
                       Plane, Pos, Rot, SlotCenterToCenter, Vector, Wire, export_step,
                       export_stl, extrude, mirror)

# ============================== PARAMETERS (mm) ==============================
# --- DSServo RDS3225 (standard-size case; VERIFY WITH CALIPERS) ---
SERVO_L, SERVO_W, SERVO_H = 40.0, 20.0, 40.5
SHAFT_FROM_END = 10.0          # output shaft axis -> nearest short end of case
FLANGE_Z, FLANGE_T = 26.5, 2.5  # flange lower face height from case bottom, thickness
FLANGE_L = 54.5                # tip-to-tip length of mounting ears
FLANGE_DX, FLANGE_DY = 49.5, 10.0  # mounting-hole spacing (length, width)
HORN_FACE = 7.0                # case top -> OUTER face of the round metal horn
HORN_D, HORN_T = 25.0, 3.5     # round metal disc horn (supplied with servo)
HORN_PCD, HORN_N = 14.0, 4     # horn screw circle + count  <-- MEASURE YOURS
HORN_CENTER = 9.0              # clearance for horn centre screw head
CLR = 0.3                      # general print clearance

# --- hardware holes ---
M3_FREE, M4_FREE, M4_TAP = 3.4, 4.4, 3.6   # M4_TAP: M4 screw self-threads in PETG

# --- gripper ---
GEAR_M, GEAR_Z, GEAR_T, BACKLASH = 2.0, 15, 8.0, 0.20
GEAR_A = GEAR_M * GEAR_Z / 2   # half centre distance (gear axes at y = +-GEAR_A)
BOTTLE_D = 66.0                # design bottle (500-600 ml); jaws touch it at ALPHA=0
BOTTLE_X = 55.0                # bottle axis ahead of gear axes
JAW_WALL = 9.0                 # radial thickness of the wrap band
JAW_A0, JAW_A1 = -152.0, -32.0  # wrap band span (deg, about bottle axis) for left jaw
JAW_Z0 = -26.0                 # jaw blade bottom (top is flat at GEAR_T)
OPEN_DEG = 35.0                # each jaw opens this far (servo travel = same)

# --- lift arm (parallelogram) ---
ARM_L = 100.0                  # pivot-to-pivot link length
PIVOT_DZ = 40.0                # vertical spacing of the two pivots (base & head)
HEAD_PX, HEAD_G1Z = -50.0, 28.0  # head pivots in head frame: G1=(PX,G1Z), G2=(PX,G1Z-DZ)
ARM_MIN, ARM_MAX = -45.0, 45.0
MAIN_Y = (-39.0, -32.0)        # driven link plane (sits on lift-servo horn)
FOLL_Y = (32.0, 38.0)          # follower link plane
CHEEK_Y = 25.0, 31.0           # |y| span of head / base cheeks

# derived
S1 = (0.0, 0.0)                # base pivots (x, z), world
S2 = (0.0, -PIVOT_DZ)
G1 = (HEAD_PX, HEAD_G1Z)       # head pivots (x, z), head frame
G2 = (HEAD_PX, HEAD_G1Z - PIVOT_DZ)
GRIP_CASE_TOP = GEAR_T + HORN_FACE  # head: servo hangs shaft-down onto gear A
DECK_Z0 = GRIP_CASE_TOP + SERVO_H - FLANGE_Z   # flange lower face == deck bottom
DECK_Z1 = DECK_Z0 + 5.0
LIFT_CASE_TOP_Y = MAIN_Y[1] + HORN_FACE        # lift servo case top (y)
PLATE_Y = (LIFT_CASE_TOP_Y + SERVO_H - FLANGE_Z, LIFT_CASE_TOP_Y + SERVO_H - FLANGE_Z + 5.0)


def head_origin(theta):
    t = math.radians(theta)
    return (ARM_L * math.cos(t) - HEAD_PX, 0.0, ARM_L * math.sin(t) - HEAD_G1Z)


# ============================== 2D HELPERS ===================================
def smooth(g, concave=3.0, convex=1.5):
    """Morphological close + open: fillets every inside and outside corner."""
    if concave:
        g = g.buffer(concave, quad_segs=24).buffer(-concave, quad_segs=24)
    if convex:
        g = g.buffer(-convex, quad_segs=24).buffer(convex, quad_segs=24)
    if isinstance(g, MultiPolygon):
        g = max(g.geoms, key=lambda p: p.area)
    return g


def hull(*geoms):
    return unary_union(geoms).convex_hull


def circ(x, y, r):
    return Point(x, y).buffer(r, quad_segs=32)


def _resample(coords, step):
    ls = LineString(coords)
    n = max(16, int(ls.length / step))
    return [ls.interpolate(i * ls.length / n).coords[0] for i in range(n)]


def _wire(coords, spline=True, step=1.5):
    if spline:
        pts = [Vector(x, y, 0) for x, y in _resample(list(coords), step)]
        return Wire([Edge.make_spline(pts, periodic=True)])
    pts, last = [], None
    for x, y in list(coords)[:-1]:
        if last is None or math.dist(last, (x, y)) > 1e-3:
            pts.append(Vector(x, y, 0))
            last = (x, y)
    return Wire.make_polygon(pts, close=True)


def prism(poly, z0, z1, fillet=0.0, spline=True):
    """Extrude a shapely polygon (with holes) between z0 and z1, optional edge fillet."""
    h = z1 - z0
    poly = orient(poly, 1.0)
    s = extrude(Face(_wire(poly.exterior.coords, spline)), h, dir=(0, 0, 1))
    for ring in poly.interiors:
        s = s - extrude(Face(_wire(list(ring.coords)[::-1], spline)), h, dir=(0, 0, 1))
    if fillet:
        try:
            s = s.fillet(fillet, s.edges().filter_by(Axis.Z, reverse=True))
        except Exception as e:  # noqa: BLE001
            print(f"   [warn] fillet {fillet} skipped: {str(e)[:60]}")
    return Pos(0, 0, z0) * s


def xz_plate(poly, y0, y1, fillet=0.0):
    """Profile drawn in (x, z), extruded across y0..y1."""
    pl = Plane(origin=(0, y1, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
    return pl.location * prism(poly, 0, y1 - y0, fillet)


def yz_plate(poly, x0, x1, fillet=0.0):
    """Profile drawn in (y, z), extruded across x0..x1."""
    pl = Plane(origin=(x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    return pl.location * prism(poly, 0, x1 - x0, fillet)


def cyl_y(x, z, r, y0, y1):
    pl = Plane(origin=(x, y0, z), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    return pl.location * Cylinder(r, y1 - y0, align=(Align.CENTER, Align.CENTER, Align.MIN))


def cyl_z(x, y, r, z0, z1):
    return Pos(x, y, z0) * Cylinder(r, z1 - z0, align=(Align.CENTER, Align.CENTER, Align.MIN))


def box(x0, x1, y0, y1, z0, z1):
    return Pos(x0, y0, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=(Align.MIN,) * 3)


# ============================== GEAR =========================================
def involute_gear(m, z, cx, cy, phase_deg, backlash=BACKLASH, pa_deg=20.0):
    pa = math.radians(pa_deg)
    rp, ra, rf = m * z / 2, m * z / 2 + m, m * z / 2 - 1.25 * m
    rb = rp * math.cos(pa)
    inv = lambda a: math.tan(a) - a  # noqa: E731
    psi_p = (math.pi * m / 2 - backlash) / (2 * rp)

    def psi(r):
        r = max(r, rb)
        return psi_p + inv(pa) - inv(math.acos(min(1.0, rb / r)))

    radii = [rf + (ra - rf) * i / 14 for i in range(15)]
    pts = []
    for k in range(z):
        c = math.radians(phase_deg) + 2 * math.pi * k / z
        for r in radii:
            pts.append((r, c - psi(r)))
        for j in range(1, 4):
            pts.append((ra, c - psi(ra) + 2 * psi(ra) * j / 4))
        for r in reversed(radii):
            pts.append((r, c + psi(r)))
        nxt = c + 2 * math.pi / z
        a0, a1 = c + psi(rf), nxt - psi(rf)
        for j in range(1, 6):
            pts.append((rf, a0 + (a1 - a0) * j / 6))
    poly = Polygon([(cx + r * math.cos(a), cy + r * math.sin(a)) for r, a in pts])
    return smooth(poly, concave=0.5, convex=0.25).simplify(0.01)


# ============================== SERVO DUMMY ==================================
def servo_dummy():
    """Shaft on +z at origin, case top at z=0, body extends toward -x."""
    x0 = -(SERVO_L - SHAFT_FROM_END)
    body = box(x0, SHAFT_FROM_END, -SERVO_W / 2, SERVO_W / 2, -SERVO_H, 0)
    cx = x0 + SERVO_L / 2
    fz = -SERVO_H + FLANGE_Z
    fl = box(cx - FLANGE_L / 2, cx + FLANGE_L / 2, -SERVO_W / 2, SERVO_W / 2, fz, fz + FLANGE_T)
    for sx in (-1, 1):
        for sy in (-1, 1):
            fl = fl - cyl_z(cx + sx * FLANGE_DX / 2, sy * FLANGE_DY / 2, 2.2, fz - 1, fz + 4)
    boss = cyl_z(0, 0, 6.5, 0, HORN_FACE - HORN_T)
    horn = cyl_z(0, 0, HORN_D / 2, HORN_FACE - HORN_T, HORN_FACE)
    return body + fl + boss + horn


SERVO_CX = -(SERVO_L - SHAFT_FROM_END) + SERVO_L / 2   # case centre along length (local x)


def lift_servo_loc():
    return Plane(origin=(0, LIFT_CASE_TOP_Y, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)).location


def grip_servo_loc():
    return Plane(origin=(0, -GEAR_A, GRIP_CASE_TOP), x_dir=(1, 0, 0), z_dir=(0, 0, -1)).location


def horn_holes_z(cx, cy, z0, z1, cb_depth=0.0):
    """Horn screw pattern along Z (+ optional counterbore from z0)."""
    cut = cyl_z(cx, cy, HORN_CENTER / 2, z0 - 1, z1 + 1)
    for i in range(HORN_N):
        a = 2 * math.pi * i / HORN_N + math.pi / 4
        x, y = cx + HORN_PCD / 2 * math.cos(a), cy + HORN_PCD / 2 * math.sin(a)
        cut = cut + cyl_z(x, y, M3_FREE / 2, z0 - 1, z1 + 1)
        if cb_depth:
            cut = cut + cyl_z(x, y, 3.1, z0 - 1, z0 + cb_depth)
    return cut


# ============================== LINKS ========================================
def link_profile(L, rA, rB, wA, wB, bow, chord, web, panels, round_r):
    """Bowed, tapered 'bone' with a Warren-truss of rounded windows."""
    N = 90
    ts = [i / N for i in range(N + 1)]
    P = lambda t: (L * t, 4 * bow * t * (1 - t))  # noqa: E731

    def nrm(t):
        dx, dy = L, 4 * bow * (1 - 2 * t)
        n = math.hypot(dx, dy)
        return (-dy / n, dx / n)

    w = lambda t: wA + (wB - wA) * t - 1.2 * math.sin(math.pi * t)  # waisted  # noqa: E731
    left = [(P(t)[0] + nrm(t)[0] * w(t), P(t)[1] + nrm(t)[1] * w(t)) for t in ts]
    right = [(P(t)[0] - nrm(t)[0] * w(t), P(t)[1] - nrm(t)[1] * w(t)) for t in ts]
    outline = unary_union([Polygon(left + right[::-1]), circ(0, 0, rA), circ(L, 0, rB)])
    outline = smooth(outline, concave=10, convex=1.0)

    def q(t, k):  # k in [-1, 1] across inner chords
        p, n = P(t), nrm(t)
        d = k * (w(t) - chord)
        return (p[0] + n[0] * d, p[1] + n[1] * d)

    def tri(a, b, c):
        pts = []
        for (t0, k0), (t1, k1) in ((a, b), (b, c), (c, a)):
            for j in range(8):
                f = j / 8
                pts.append(q(t0 + (t1 - t0) * f, k0 + (k1 - k0) * f))
        return Polygon(pts)

    t_s, t_e = (rA + 4) / L, 1 - (rB + 4) / L
    tk = [t_s + (t_e - t_s) * i / panels for i in range(panels + 1)]
    mids = [(tk[i] + tk[i + 1]) / 2 for i in range(panels)]
    wins = []
    for i in range(panels):
        wins.append(tri((tk[i], -1), (tk[i + 1], -1), (mids[i], 1)))
        if i < panels - 1:
            wins.append(tri((mids[i], 1), (mids[i + 1], 1), (tk[i + 1], -1)))
    holes = []
    for wpoly in wins:
        h = wpoly.buffer(-web / 2).buffer(-round_r).buffer(round_r)
        if not h.is_empty and h.area > 6:
            holes.append(h)
    return smooth(outline.difference(unary_union(holes)), concave=0, convex=0.6)


def make_main_link():
    prof = link_profile(ARM_L, 17.0, 10.0, 12.5, 8.5, 5.0, 3.4, 3.4, 3, 2.2)
    s = xz_plate(prof, *MAIN_Y, fillet=1.2)
    # horn interface at S1 (screws enter from outer face, counterbored)
    pl = Plane(origin=(0, MAIN_Y[0], 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    s = s - pl.location * horn_holes_z(0, 0, 0, MAIN_Y[1] - MAIN_Y[0], cb_depth=3.0)
    s = s - cyl_y(ARM_L, 0, M4_FREE / 2, MAIN_Y[0] - 1, MAIN_Y[1] + 1)
    return s


def make_follower_link():
    prof = link_profile(ARM_L, 9.0, 9.0, 7.8, 7.2, 5.0, 2.8, 2.8, 3, 1.6)
    s = Pos(0, 0, S2[1]) * xz_plate(prof, *FOLL_Y, fillet=1.0)
    for x in (0, ARM_L):
        s = s - cyl_y(x, S2[1], M4_FREE / 2, FOLL_Y[0] - 1, FOLL_Y[1] + 1)
    return s


# ============================== BASE (shoulder) ==============================
def make_base():
    fz0, fz1 = -62.0, -56.0
    xr0, xr1 = -52.0, 24.0
    y0, y1 = PLATE_Y[0], CHEEK_Y[1]

    # servo mount plate (servo passes through, ears screw to the -Y face)
    strut = lambda a, b, r=5.5: hull(circ(*a, r), circ(*b, r))  # noqa: E731
    plate = unary_union([
        smooth(sbox(-43, -18, 23, 18), 0, 10), circ(S2[0], S2[1], 10.5),
        sbox(xr0, fz0 + 1, xr1, fz0 + 6),
        strut((-37, -12), (-46, -57), 6.5), strut(S2, (-22, -14)), strut(S2, (15, -14)),
        strut(S2, (-30, -57), 5), strut(S2, (19, -57), 5),
    ])
    plate = smooth(plate, concave=9, convex=1.5)
    parts = [xz_plate(plate, *PLATE_Y, fillet=1.0)]

    # right cheek carries the follower pivot S2
    cheek = unary_union([
        circ(S2[0], S2[1], 10.5), sbox(xr0, fz0 + 1, xr1, fz0 + 6),
        strut(S2, (-30, -57), 5.5), strut(S2, (19, -57), 5.5), strut(S2, (-46, -22), 5),
        strut((-46, -22), (-47, -57), 5.5),
    ])
    cheek = smooth(cheek, concave=9, convex=1.5)
    parts.append(xz_plate(cheek, *CHEEK_Y, fillet=1.0))

    # rear wall ties plate + cheek
    rear = smooth(sbox(y0 + 0.5, fz0 + 1, y1 - 0.5, -16), 0, 3)
    rear = rear.difference(smooth(unary_union([sbox(y0 + 8, fz0 + 10, y1 - 8, -34),
                                               circ((y0 + y1) / 2, -34, (y1 - y0) / 2 - 8)]), 0, 4))
    parts.append(yz_plate(rear, xr0 + 0.5, xr0 + 6.5, fillet=1.0))

    # floor (bracket to the car bolts here later: 4x M3)
    floor = smooth(sbox(xr0 - 2, y0 - 2, xr1 + 2, y1 + 2), 0, 6)
    floor = floor.difference(smooth(sbox(-30, 4, 4, 16), 0, 5))
    parts.append(prism(floor, fz0, fz1, fillet=1.0))

    parts.append(cyl_y(S2[0], S2[1], 6.5, y0 + 0.5, y1 - 0.5))
    base = parts[0]
    for p in parts[1:]:
        base = base + p

    # cuts
    sx0 = -(SERVO_L - SHAFT_FROM_END) - CLR
    base = base - box(sx0, SHAFT_FROM_END + CLR, y0 - 1, y0 + 6, -SERVO_W / 2 - CLR, SERVO_W / 2 + CLR)
    for dx in (-FLANGE_DX / 2, FLANGE_DX / 2):
        for dz in (-FLANGE_DY / 2, FLANGE_DY / 2):
            base = base - cyl_y(SERVO_CX + dx, dz, M3_FREE / 2, y0 - 1, y0 + 6)
    base = base - cyl_y(S2[0], S2[1], M4_TAP / 2, y0 - 1, y1 + 1)
    for x in (-40.0, 14.0):
        for y in (-1.0, 21.0):
            base = base - cyl_z(x, y, M3_FREE / 2, fz0 - 1, fz1 + 1)
    return base


# ============================== HEAD (gripper body) ==========================
def make_head():
    cy0, cy1 = CHEEK_Y
    # deck: servo ears screw to its underside, gear-B axle hangs from it
    deck = hull(sbox(-60, -cy1 + 0.5, -40, cy1 - 0.5), sbox(-38.5, -29, 18.5, -1), circ(0, GEAR_A, 10.5),
                circ(-20, 26, 5))
    deck = smooth(deck, 0, 8).difference(circ(BOTTLE_X, 0, BOTTLE_D / 2 + 3.5))
    deck = smooth(deck, 4, 0)
    deck = deck.difference(smooth(Polygon([(-36, 6), (-12, 6), (-12, 20), (-36, 26)]), 0, 4.5))
    parts = [prism(deck, DECK_Z0, DECK_Z1, fillet=1.2)]

    # cheeks carry the two head pivots
    cheek = unary_union([circ(*G1, 10), circ(*G2, 10), sbox(-62, DECK_Z0 - 4, -38, DECK_Z1 + 5),
                         hull(circ(*G2, 6.5), circ(-40, DECK_Z0 - 2, 4.5)),
                         hull(circ(*G2, 6.5), circ(-60, DECK_Z0 - 2, 4.5))])
    cheek = smooth(cheek, concave=8, convex=1.5).intersection(sbox(-80, -40, 0, DECK_Z1 - 0.5))
    for ya, yb in ((-cy1, -cy0), (cy0, cy1)):
        parts.append(xz_plate(cheek, ya, yb, fillet=1.0))

    parts.append(cyl_y(*G1, 5.5, -cy1 + 0.5, cy1 - 0.5))
    parts.append(cyl_y(*G2, 6.5, -cy1 + 0.5, cy1 - 0.5))
    parts.append(cyl_z(0, GEAR_A, 6.5, GEAR_T + 0.5, DECK_Z0 + 0.5))   # gear-B axle column
    head = parts[0]
    for p in parts[1:]:
        head = head + p

    # cuts
    sx0 = -(SERVO_L - SHAFT_FROM_END) - CLR
    head = head - box(sx0, SHAFT_FROM_END + CLR, -GEAR_A - SERVO_W / 2 - CLR, -GEAR_A + SERVO_W / 2 + CLR,
                      DECK_Z0 - 1, DECK_Z1 + 1)
    for dx in (-FLANGE_DX / 2, FLANGE_DX / 2):
        for dy in (-FLANGE_DY / 2, FLANGE_DY / 2):
            head = head - cyl_z(SERVO_CX + dx, -GEAR_A + dy, M3_FREE / 2, DECK_Z0 - 1, DECK_Z1 + 1)
    for g in (G1, G2):
        head = head - cyl_y(*g, M4_TAP / 2, -cy1 - 1, cy1 + 1)
    head = head - cyl_z(0, GEAR_A, M4_TAP / 2, GEAR_T - 1, DECK_Z1 + 1)
    return head


def make_cowl():
    """Streamlined cover over the grip servo; sits on the deck (tape / CA glue)."""
    inner = hull(circ(-30, -GEAR_A, 13), circ(9.5, -GEAR_A, 11))
    z0, top = DECK_Z1, GRIP_CASE_TOP + SERVO_H + 4.5
    outer = prism(inner.buffer(2.4, quad_segs=24), z0, top, fillet=0)
    try:
        outer = outer.fillet(7.0, outer.edges().filter_by(Axis.Z, reverse=True).group_by(Axis.Z)[-1])
    except Exception as e:  # noqa: BLE001
        print(f"   [warn] cowl fillet skipped: {str(e)[:60]}")
    cav = prism(inner, z0 - 1, top - 2.4, fillet=0)
    try:
        cav = cav.fillet(4.6, cav.edges().filter_by(Axis.Z, reverse=True).group_by(Axis.Z)[-1])
    except Exception as e:  # noqa: BLE001
        print(f"   [warn] cowl cavity fillet skipped: {str(e)[:60]}")
    cowl = outer - cav
    for x, tilt in ((-27, 25), (-15, -25), (-3, 25)):   # vents, alternating tilt
        tr = math.radians(tilt)
        pl = Plane(origin=(x, -GEAR_A, (z0 + top) / 2 + 1), x_dir=(math.sin(tr), 0, math.cos(tr)), z_dir=(0, 1, 0))
        cowl = cowl - pl.location * extrude(SlotCenterToCenter(9, 4.5), 20, both=True)
    cowl = cowl - box(-60, -36, -GEAR_A - 4.5, -GEAR_A + 4.5, z0 - 1, z0 + 7)   # servo cable exit
    return cowl


# ============================== JAWS =========================================
def _jaw_arm_left():
    R_i, R_o = BOTTLE_D / 2, BOTTLE_D / 2 + JAW_WALL
    R_m, half = (R_i + R_o) / 2, (R_o - R_i) / 2
    arc = [(BOTTLE_X + R_m * math.cos(math.radians(a)), R_m * math.sin(math.radians(a)))
           for a in [JAW_A0 + (JAW_A1 - JAW_A0) * i / 60 for i in range(61)]]
    band = LineString(arc).buffer(half, quad_segs=24)
    neck = hull(circ(0, -GEAR_A, 10), Point(arc[0]).buffer(half))
    plan = smooth(unary_union([band, neck]), concave=8, convex=1.0)
    plan_solid = prism(plan, JAW_Z0 - 2, GEAR_T, fillet=0)

    side = Polygon([(-30, 0.6), (11, 0.6), (17, -5), (26, -18), (36, JAW_Z0 + 1), (48, JAW_Z0),
                    (84, JAW_Z0), (99, JAW_Z0 + 12), (99, GEAR_T + 3), (-30, GEAR_T + 3)])
    side = smooth(side, concave=6, convex=0)
    arm = plan_solid & xz_plate(side, -80, 80)
    try:
        arm = arm.fillet(1.2, arm.edges().filter_by(Axis.Z, reverse=True)
                         .filter_by_position(Axis.Z, JAW_Z0 - 1, GEAR_T - 0.01))
    except Exception as e:  # noqa: BLE001
        print(f"   [warn] jaw fillet skipped: {str(e)[:60]}")

    # friction grooves on the wrap face (also seat O-rings / TPU strip)
    for zc in (-19.0, -11.0, -3.0):
        arm = arm - cyl_z(BOTTLE_X, 0, R_i + 1.2, zc - 0.9, zc + 0.9)
    # generative-style windows through the wrap band, alternating tilt
    for a, tilt in ((-128, 22), (-96, -22), (-64, 22)):
        ar = math.radians(a)
        px, py = BOTTLE_X + R_m * math.cos(ar), R_m * math.sin(ar)
        tx, ty = -math.sin(ar), math.cos(ar)
        tr = math.radians(tilt)
        xd = (tx * math.cos(tr), ty * math.cos(tr), math.sin(tr))
        pl = Plane(origin=(px, py, (JAW_Z0 + 2) / 2 - 3), x_dir=xd, z_dir=(math.cos(ar), math.sin(ar), 0))
        arm = arm - pl.location * extrude(SlotCenterToCenter(9, 6.5), JAW_WALL, both=True)
    return arm


def make_jaws():
    arm_l = _jaw_arm_left()
    arm_r = mirror(arm_l, about=Plane.XZ)
    gear_a = prism(involute_gear(GEAR_M, GEAR_Z, 0, -GEAR_A, 90.0), 0, GEAR_T, spline=False)
    gear_b = prism(involute_gear(GEAR_M, GEAR_Z, 0, GEAR_A, 90.0), 0, GEAR_T, spline=False)
    jaw_l = arm_l + gear_a - horn_holes_z(0, -GEAR_A, 0, GEAR_T, cb_depth=3.0)
    jaw_r = arm_r + gear_b - cyl_z(0, GEAR_A, M4_FREE / 2, -1, GEAR_T + 1)
    return jaw_l, jaw_r


def make_horn_test():
    """3 mm disc: print first, check it drops onto your horn screws."""
    s = cyl_z(0, 0, HORN_D / 2 + 2, 0, 3) - horn_holes_z(0, 0, 0, 3)
    return s


# ============================== POSES & CHECKS ===============================
def rot_about_y(px, pz, deg):
    return Pos(px, 0, pz) * Rot(0, -deg, 0) * Pos(-px, 0, -pz)


def rot_about_z(px, py, deg):
    return Pos(px, py, 0) * Rot(0, 0, deg) * Pos(-px, -py, 0)


def bottle(d=BOTTLE_D):
    return cyl_z(BOTTLE_X, 0, d / 2, -150, 70)


def vol(a, b):
    try:
        r = a & b
        return 0.0 if r is None else r.volume
    except Exception:  # noqa: BLE001
        return float("nan")


def run_checks(P):
    rep = {"arm": [], "grip": []}
    lift_srv = lift_servo_loc() * P["servo"]
    grip_srv = grip_servo_loc() * P["servo"]
    head_static = [("head", P["head"]), ("grip_servo", grip_srv), ("cowl", P["cowl"])]
    for th in (ARM_MIN, 0.0, ARM_MAX):
        main = rot_about_y(*S1, th) * P["main_link"]
        foll = rot_about_y(*S2, th) * P["follower_link"]
        dh = head_origin(th)
        hd = [(n, Pos(*dh) * s) for n, s in head_static + [("jaw_l", P["jaw_l"]), ("jaw_r", P["jaw_r"])]]
        pairs = [("base", P["base"], "main_link", main), ("base", P["base"], "follower_link", foll),
                 ("base", P["base"], "lift_servo", lift_srv), ("main_link", main, "follower_link", foll),
                 ("lift_servo", lift_srv, "follower_link", foll)]
        for n, s in hd:
            pairs += [("main_link", main, n, s), ("follower_link", foll, n, s), ("base", P["base"], n, s)]
        for na, a, nb, b in pairs:
            v = vol(a, b)
            rep["arm"].append({"theta": th, "a": na, "b": nb, "mm3": round(v, 2)})
    for al in (-6.0, 0.0, 15.0, OPEN_DEG):
        jl = rot_about_z(0, -GEAR_A, -al) * P["jaw_l"]
        jr = rot_about_z(0, GEAR_A, al) * P["jaw_r"]
        pairs = [("jaw_l", jl, "jaw_r", jr), ("jaw_l", jl, "head", P["head"]), ("jaw_r", jr, "head", P["head"]),
                 ("jaw_r", jr, "grip_servo", grip_srv), ("head", P["head"], "grip_servo", grip_srv),
                 ("cowl", P["cowl"], "grip_servo", grip_srv), ("cowl", P["cowl"], "head", P["head"]),
                 ("jaw_l", jl, "cowl", P["cowl"]), ("jaw_r", jr, "cowl", P["cowl"])]
        if al >= 0:
            b = bottle(BOTTLE_D - 0.6)   # 0.3 mm shy of contact; servo squeezes past ALPHA=0
            pairs += [("jaw_l", jl, "bottle", b), ("jaw_r", jr, "bottle", b)]
        for na, a, nb, b in pairs:
            rep["grip"].append({"alpha": al, "a": na, "b": nb, "mm3": round(vol(a, b), 2)})
    rep["head_vs_bottle_mm3"] = round(vol(P["head"], bottle()) + vol(grip_srv, bottle())
                                      + vol(P["cowl"], bottle()), 2)
    # tip gap when open (bottle must pass between the jaw tips)
    ri, a1 = BOTTLE_D / 2, math.radians(JAW_A1)
    tx, ty = BOTTLE_X + ri * math.cos(a1), ri * math.sin(a1)
    o = math.radians(-OPEN_DEG)
    ry = (tx) * math.sin(o) + (ty + GEAR_A) * math.cos(o) - GEAR_A
    rep["open_tip_gap_mm"] = round(2 * abs(ry), 1)
    rep["closed_tip_gap_mm"] = round(2 * abs(ty), 1)
    return rep


# ============================== MAIN =========================================
def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "out")
    os.makedirs(os.path.join(out, "stl"), exist_ok=True)
    os.makedirs(os.path.join(out, "viewer"), exist_ok=True)
    t0 = time.time()
    P = {}
    for name, fn in (("servo", servo_dummy), ("base", make_base), ("main_link", make_main_link),
                     ("follower_link", make_follower_link), ("head", make_head), ("cowl", make_cowl), ("horn_test", make_horn_test)):
        P[name] = fn()
        print(f"built {name:14s} vol={P[name].volume/1000:7.1f} cm3  t={time.time()-t0:5.1f}s")
    P["jaw_l"], P["jaw_r"] = make_jaws()
    print(f"built jaws           vol={P['jaw_l'].volume/1000:7.1f} cm3 each  t={time.time()-t0:5.1f}s")

    rep = run_checks(P)
    bad = [r for r in rep["arm"] + rep["grip"] if not (r["mm3"] < 1.0)]
    rep["collisions"] = bad
    print(f"checks: {len(rep['arm'])+len(rep['grip'])} pairs, {len(bad)} with overlap >1 mm3  t={time.time()-t0:5.1f}s")
    for r in bad:
        print("   OVERLAP", r)
    print("head/servo vs bottle mm3:", rep["head_vs_bottle_mm3"],
          "| tip gap closed/open:", rep["closed_tip_gap_mm"], rep["open_tip_gap_mm"])

    # mass + torque estimate (PETG 1.27 g/cm3, ~45 % effective solid)
    dens = 1.27e-3 * 0.45
    m = {k: P[k].volume * dens for k in ("base", "main_link", "follower_link", "head", "cowl", "jaw_l", "jaw_r")}
    head_g = m["head"] + m["cowl"] + m["jaw_l"] + m["jaw_r"] + 60
    bottle_g = 560
    arm_cm = (ARM_L - HEAD_PX) / 10
    torque = (head_g * (arm_cm - 0.5) + bottle_g * (arm_cm + BOTTLE_X / 10)
              + (m["main_link"] + m["follower_link"]) * ARM_L / 20) / 1000
    rep["mass_g"] = {k: round(v) for k, v in m.items()}
    rep["lift_torque_kgcm_500ml_horizontal"] = round(torque, 1)
    print("mass g:", rep["mass_g"], "| lift torque @0deg w/ 500 ml:", rep["lift_torque_kgcm_500ml_horizontal"], "kg*cm")

    # ---------- exports ----------
    lift_srv = lift_servo_loc() * P["servo"]
    grip_srv = grip_servo_loc() * P["servo"]
    h0 = Pos(*head_origin(0))
    world = {"base": P["base"], "main_link": P["main_link"], "follower_link": P["follower_link"],
             "head": h0 * P["head"], "cowl": h0 * P["cowl"], "jaw_l": h0 * P["jaw_l"], "jaw_r": h0 * P["jaw_r"],
             "lift_servo": lift_srv, "grip_servo": h0 * grip_srv, "bottle": h0 * bottle()}
    for n, s in world.items():
        export_stl(s, os.path.join(out, "viewer", f"{n}.stl"), tolerance=0.08, angular_tolerance=0.25)
    asm = Compound(children=[s.moved(Location()) for n, s in world.items() if n != "bottle"])
    export_step(asm, os.path.join(out, "clamp_arm_assembly.step"))

    printable = {  # print-ready orientation (flat face on the bed)
        "base": P["base"],
        "main_link": Rot(-90, 0, 0) * P["main_link"],
        "follower_link": Rot(-90, 0, 0) * P["follower_link"],
        "gripper_head": Rot(180, 0, 0) * P["head"],
        "servo_cowl": Rot(180, 0, 0) * P["cowl"],
        "jaw_left_gear_A": Rot(180, 0, 0) * P["jaw_l"],
        "jaw_right_gear_B": Rot(180, 0, 0) * P["jaw_r"],
        "horn_test_disc": P["horn_test"],
    }
    raw = {"base": P["base"], "main_link": P["main_link"], "follower_link": P["follower_link"],
           "gripper_head": P["head"], "servo_cowl": P["cowl"], "jaw_left_gear_A": P["jaw_l"],
           "jaw_right_gear_B": P["jaw_r"], "horn_test_disc": P["horn_test"]}
    for n, s in printable.items():
        export_stl(s, os.path.join(out, "stl", f"{n}.stl"), tolerance=0.02, angular_tolerance=0.15)
        try:
            export_step(raw[n], os.path.join(out, "stl", f"{n}.step"))
        except RuntimeError as e:
            print("   [warn] step", n, e)

    meta = {
        "S1": S1, "S2": S2, "G1_head": G1, "G2_head": G2, "HEAD_PX": HEAD_PX, "HEAD_G1Z": HEAD_G1Z,
        "ARM_L": ARM_L, "GEAR_A": GEAR_A, "ARM_MIN": ARM_MIN, "ARM_MAX": ARM_MAX, "OPEN_DEG": OPEN_DEG,
        "head_origin_0": head_origin(0), "report": rep,
    }
    with open(os.path.join(out, "report.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print(f"done in {time.time()-t0:.1f}s -> {os.path.abspath(out)}")


if __name__ == "__main__":
    main()
