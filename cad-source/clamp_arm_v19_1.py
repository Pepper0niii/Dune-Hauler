#!/usr/bin/env python3
"""
Project Clamp v19.1 - v19 made stiffer, after our four asks. Not printed or tested.

1. Arm and follower: v19's bend with every corner rounded (24 mm radius, no sharp knees), and deep where a pinned link
   bends most - in the middle: arm 23 mm deep (v19: 16), follower 18.5 (v19: 11). Wider flanges across the link (arm 8 mm,
   follower 7; v19: 5 and 4), thicker webs (3.2 / 3.0; v19: 2.4 / 2.0), fewer and smaller windows with 3 mm webs.
   The ends keep v19's size, so nothing near the joints changes. The follower stays slim over the 40 % nearest the base:
   there it meets the bumper block (the top printed stop), now at +29.75 (v19: +29.25), with 3.5 deg to the lift servo
   (v19: 1.25). The links still meet each other at -33.25 (the bottom printed stop), as in v19. Firmware unchanged.
2. Crab claws keep v19's height (finger z -12..3). A first v19.1 draft made them 20 mm taller to reach lower; the team
   then found the claws had simply been fitted upside down (on top of the servo instead of below it), so the original
   height is kept.
3. Gears 16 mm thick (v19: 11): both knuckles are z -8..8; the head's bottom plate moves 5 mm down with them, and the
   right claw's axle becomes M3 x 35 (30 also fits). Same module (2), teeth (12) and axes, so the grip geometry, the
   claw stops and the firmware stay as in v19.
4. Claws stiffer, no thin points: a closed 2.4 mm wall all round the finger, 2.6 mm top and bottom skins (v19: 1.8), a 3 mm wall behind the grip ridges (v19: 2.0), five ribs tying it to the back wall
   (v19: four 3 mm posts), an 11 mm neck from the knuckle to the finger (v19: 6), and no windows in the gear hub. Every hollow
   cell of the finger opens through both skins (the first v19.1 claws had 3 sealed cells each, which trap liquid resin).
5. No 90 deg V inside the claws (the team: "remove the square shape that holds the bottle, make it a curve", then "more flat,
   not too circular, so the edge can hold things"). Each claw's inside is a flatter pocket: a straight ramp from the rear into a
   round seat (radius 28, 14 mm deep; the V was 26 deep), whose front wall keeps the bottle in (the claws close like scissors, so a
   flat inside would squeeze it out forward). The flat fingertips are 10 mm longer (18 mm): an 18 mm flat edge for boxes and small
   things; the claws are 10 mm longer. A first round, two-step cradle was drawn, not built. Grip angles come from the real outline
   (cradle_grip) and the firmware's D command uses a table of them (firmware/clamp_arm_v19_1/).
The link joints are the fixed interface (design notes, cad/check_interface.py): unchanged.

    python clamp_arm_v19_1.py      # writes out_v19.1/ and print_kit/with_swivel, print_kit/no_swivel
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm_v19 as V19  # noqa: E402
from build123d import Plane, mirror  # noqa: E402
from clamp_arm import box, cyl_y, cyl_z, involute_gear, prism  # noqa: E402
from shapely import affinity  # noqa: E402
from shapely.geometry import LineString, MultiPoint, Point, Polygon  # noqa: E402
from shapely.ops import nearest_points, polylabel, unary_union  # noqa: E402

V18, V17, V16, Y, Z, W, PT = V19.V18, V19.V17, V19.V16, V19.Y, V19.Z, V19.W, V19.PT
Y.OUT = os.path.join(Y.ROOT, "out_v19.1")
Y.CHECK_DIR = os.path.join(Y.OUT, "_check_parts")
circ, sbox, smooth, xz_poly = Y.circ, Y.sbox, Y.smooth, Y.xz_poly
PA, PB, GEAR_T = V19.PA, V19.PB, V19.GEAR_T
stop_post, stop_pins, CRAB_STOP, SIL_STOP = V19.stop_post, V19.stop_pins, V19.CRAB_STOP, V19.SIL_STOP

# ============================== 3. GEARS 16 MM THICK ==============================
GEAR_DROP = 5.0                                          # the knuckles grow 5 mm downwards
V19.GEAR_ZR = (V19.GEAR_ZR[0] - GEAR_DROP, V19.GEAR_ZR[1])        # teeth z -8 .. 8 (v19: -3 .. 8)
V16.CLAW_Z0 = V16.CLAW_Z0 - GEAR_DROP                              # bottom of both knuckles: -8
V16.LA_Z = (V16.LA_Z[0] - GEAR_DROP, V16.LA_Z[1] - GEAR_DROP)      # head's bottom plate: -16.2 .. -8.2
V19.LA = V16.LA_Z
LA = V19.LA
V19.POST_TOP = LA[0] + V19.PIN_L                                   # stop pin tip (M3 x 12): 3.8 mm into the claw's slot
JR_SCREW = 35                                                      # right claw's axle: M3 x 35 (M3 x 30 also reaches the nut)
V17.JR_SCREW = JR_SCREW
LOBE_Z = (V16.CLAW_Z0, V16.CLAW_Z0 + 6.0)                          # the claws' stop lobe, at the bottom of the knuckle
CLAW_Z0 = V16.CLAW_Z0

# ============================== 2 + 4. CRAB CLAWS: STIFFER, v19's HEIGHT ==============================
V16.SKIN = 2.6                                  # v19: 1.8
V16.VJ_BAND = 3.0                               # wall behind the V teeth (v19: 2.0); the toothed faces do not move
FINGER_WALL = 2.4                               # closed wall all round the finger
RIB_T = 2.6                                     # ribs from the toothed wall to the back wall
NECK_Z = (CLAW_Z0, 3.0)                         # knuckle -> finger neck (v19: -3 .. 3)


def finish_claw(k, side):
    """v19's finish (stop lobe and slot, disc screws, right claw's teeth and bearings), with the lobe and slot moved down to
    the bottom of the taller knuckle and the screw pockets started below it."""
    lobe, slot = V19.stop_shapes()
    k = k + prism(lobe, *LOBE_Z, spline=False)
    if side < 0:
        px, py = PA
        k = k - cyl_z(px, py, Z.DISC_SCREW_HEAD, GEAR_T - 3.0, GEAR_T + 1) - cyl_z(px, py, V19.CENTRE_HOLE_R, CLAW_Z0 - 1, GEAR_T - 2.9)
        for x, y in V16.disc_pts(px, py):
            k = k - cyl_z(x, y, V18.DS_HOLE_R, CLAW_Z0 - 1, GEAR_T + 1) - cyl_z(x, y, V18.HEAD_POCKET_R, CLAW_Z0 - 1, V18.SEAT_Z)
        return k - prism(slot, LOBE_Z[0] - 1.0, LOBE_Z[1] + 1.0, spline=False)
    k = mirror(k, about=Plane.XZ)
    gear_b = involute_gear(V19.GEAR_M, V19.GEAR_Z, PB[0], PB[1], -90.0 + 180.0 / V19.GEAR_Z, backlash=V19.GEAR_BL, pa_deg=V19.GEAR_PA)
    sec_b = (-V19.SECTOR[1], -V19.SECTOR[0])
    teeth_b = gear_b.intersection(W.sector(PB, 30, *sec_b)).union(circ(PB[0], PB[1], V19.ROOT_R))
    old = W.sector(PB, 30, sec_b[0] - 3, sec_b[1] + 3).difference(circ(PB[0], PB[1], V19.ROOT_R))
    zr = V19.GEAR_ZR
    k = k - prism(old, zr[0] - 0.01, zr[1] + 0.01, spline=False) + prism(teeth_b.intersection(old.buffer(0.5)), *zr, spline=False)
    px, py = PB
    k = k - cyl_z(px, py, V16.BRG_D / 2, GEAR_T - V16.BRG_W, GEAR_T + 1) - cyl_z(px, py, V16.BRG_D / 2, CLAW_Z0 - 1, CLAW_Z0 + V16.BRG_W)
    k = k - V16.pocket_chamfer((px, py, GEAR_T), -1, "z", V16.BRG_D / 2) - V16.pocket_chamfer((px, py, CLAW_Z0), 1, "z", V16.BRG_D / 2)
    k = k - cyl_z(px, py, V16.SHOULDER_R, CLAW_Z0, GEAR_T)
    return k - prism(affinity.scale(V19.stop_shapes(V19.RIGHT_EXTRA)[1], 1, -1, origin=(0, 0)), LOBE_Z[0] - 1.0, LOBE_Z[1] + 1.0, spline=False)


Y.finish_claw = finish_claw
V16.finish_claw = finish_claw
V18.finish_claw = finish_claw
V19.finish_claw = finish_claw


def make_claw_teeth(side):
    """Crab claw, v19.1: the finger is a closed box, z -12..3 (v19's height) - a 2.4 mm wall all round, the pocket's
    3 mm wall (plus its grip ridges) and the fingertip pad, five ribs between the pocket wall and the back wall, and 2.6 mm skins
    top and bottom (S-diamond windows in the skins keep it light; every hollow cell gets at least one, so resin drains). An 11 mm
    neck joins the finger to the 16 mm knuckle; the gear hub has no windows. The pocket and the 18 mm fingertip come in through V16.vj_plans and
    V16.crab_outline (patched in section 5)."""
    V19._STOP["cur"] = CRAB_STOP
    k = Y.knuckle()
    band, pad, _ribs, _arm = V16.vj_plans()
    body, arc, cen = V16.crab_outline()
    palm_c = circ(PA[0], PA[1], V16.PALM_R)
    tall = body.difference(palm_c)
    wall = tall.difference(tall.buffer(-FINGER_WALL))
    ribs = []
    for f in (0.20, 0.36, 0.52, 0.68, 0.84):
        p = Point(arc[int(f * (len(arc) - 1))])
        q = nearest_points(p, band)[1]
        dq = math.dist(p.coords[0], q.coords[0])
        q = V16._add(q.coords[0], ((q.x - p.x) / dq, (q.y - p.y) / dq), 1.2)       # 1.2 mm into the curved wall: fused, no pinch
        ribs.append(LineString([p, q]).buffer(RIB_T / 2, cap_style=2).intersection(tall))
    walls = unary_union([band, pad, wall] + ribs)
    keep = unary_union([walls.buffer(0.6), palm_c.buffer(1.5)])
    skin = tall
    wins = PT.s_diamond(tall, keep, pitch=9.0, web=2.6, rim=3.0, angle=60, amp=0.06, round_r=1.4, min_area=10)
    for w in wins:
        skin = skin.difference(w)
    # every hollow cell between the walls opens through both skins: a sealed cell would trap liquid resin in the print
    for cell in getattr(tall.difference(walls), "geoms", [tall.difference(walls)]):
        if cell.area < 2.0 or any(cell.intersection(w).area > 1.0 for w in wins):
            continue
        c = polylabel(cell, tolerance=0.05)
        r = min(1.6, cell.exterior.distance(c) - 0.4)
        if r >= 0.7:
            skin = skin.difference(circ(c.x, c.y, r))
    z0, z1 = V16.FINGER_Z
    S = V16.SKIN
    k = k + V16.prisms(skin, z0, z0 + S) + V16.prisms(skin, z1 - S, z1)
    k = k + V16.prisms(walls, z0, z1)
    neck = unary_union([body.intersection(palm_c.buffer(0.5)), circ(PA[0], PA[1], 9.0)])
    k = k + V16.prisms(neck, *NECK_Z)
    return finish_claw(k, side)


Y.make_claw_teeth = make_claw_teeth
V19.make_claw_teeth = make_claw_teeth

# ============================== 5. FLATTER CRADLE + LONG FLAT FINGERTIPS (replaces the 90 deg V) ==============================
# Our asks: no square V holding the bottle, a curve; then "more flat, not too circular, so the edge can hold things".
# The claws close like scissors (they turn about pivots behind the bottle), so a flat inside squeezes a round bottle out forward:
# only the front wall of the pocket keeps it in. the team chose (2026-11-13, of three drawn options): a flatter pocket that still
# holds bottles like the V, and fingertips 10 mm longer so each claw ends in an 18 mm flat edge for boxes and small things.
# Pocket: a straight ramp from the rear rim down into a round seat (radius SEAT_R, SCOOP_D deep; round cradle 17, V 26) whose
# front wall rises to the fingertip. It spans the V's rim points; the finger's back follows the longer fingertip; pivots, gears,
# stops and firmware limits are unchanged. Grip angles come from the real outline (cradle_grip), and hold_deg says how much
# further the claws would have to open before a held bottle slips out forward (the V: 6.5 deg for 59 mm, 3.7 for 66 mm).
FLAT_L = 0.5                                    # flat edge before the fingertip, mm (in the fingertip's direction)
SCOOP_D = 14.0                                  # depth of the seat below the line from the rear rim to the fingertip, mm
SEAT_R = 28.0                                   # radius of the round seat (the rear of the pocket is a straight ramp into it)
EDGE_R = 2.5                                    # rounding of the corners, mm
PAD_L_V19 = V16.PAD_L
V16.PAD_L = PAD_L_V19 + 10.0                    # flat fingertip 18 mm long (v19: 8): the claws are 10 mm longer
CR_TH, CR_TP = 0.8, 2.4                         # grip ridges along the whole face: height, pitch (the fingertip's)
GRIP_DS = tuple(range(40, 71))                  # sizes in the grip table (1 mm steps; firmware and viewer interpolate)
_VJ = V16.vj_geom()
_crab_outline_v = V16.crab_outline


def _rim_frame():
    _, f0, r0, _, _ = _VJ
    d = np.subtract(f0, r0) / math.dist(r0, f0)
    return r0, f0, d, np.array((d[1], -d[0]))            # n: from the rim line toward the bottom of the scoop


def cradle_geom():
    """(centre, radius, ramp end, flat-edge start) of the scoop, LEFT claw at phi 0 (head frame). The scoop is a straight ramp
    from the rear rim r0 down to a round seat (radius SEAT_R, SCOOP_D below the line from r0 to the flat edge) whose front
    wall rises to the flat edge."""
    _, f0, r0, _, _ = _VJ
    pe = V16._add(f0, V16._u(-V16.PHC), -FLAT_L)                       # where the flat edge starts
    c = math.dist(r0, pe)
    t = np.subtract(pe, r0) / c
    nn = np.array((t[1], -t[0]))                                       # toward the bottom of the scoop
    R, D = SEAT_R, SCOOP_D
    xc = c - math.sqrt(R * R - (R - D) ** 2)                           # seat centre, local frame (x along r0 -> pe, y down)
    C = np.add(r0, t * xc) + nn * (D - R)
    d = math.dist(r0, C)
    assert d > R, "SEAT_R too big for SCOOP_D: the seat would reach past the rear rim (no straight ramp)"
    th = math.atan2(r0[1] - C[1], r0[0] - C[0])
    be = math.acos(R / d)
    cands = [np.add(C, R * np.array((math.cos(th + sg * be), math.sin(th + sg * be)))) for sg in (1, -1)]
    T = max(cands, key=lambda q: np.dot(np.subtract(q, r0), nn))      # the tangent on the bottom side
    return tuple(C), R, tuple(T), tuple(pe)


_CACHE = {}


def cradle_profile():
    """Ridge-tip line before rounding: r0 -> straight ramp -> round seat -> front wall -> flat edge -> f0."""
    r0, f0, d, n = _rim_frame()
    C, R, T, pe = cradle_geom()
    a0 = math.atan2(T[1] - C[1], T[0] - C[0])
    a1 = math.atan2(pe[1] - C[1], pe[0] - C[0])
    best = None
    for k in (-1, 0, 1):                                               # the way round that passes the bottom
        b1 = a1 + 2 * math.pi * k
        qs = np.linspace(a0, b1, 240)
        pts = [(C[0] + R * math.cos(q), C[1] + R * math.sin(q)) for q in qs]
        deep = max(np.dot(np.subtract(q, r0), n) for q in pts)
        if abs(b1 - a0) < 2 * math.pi and (best is None or deep > best[0] + 1e-6 and abs(b1 - a0) <= abs(best[2])):
            best = (deep, pts, b1 - a0)
    return [tuple(r0)] + best[1] + [tuple(pe), tuple(f0)]


def cradle_cavity():
    """The cradle's inside (ridge tips): above the ramp, the seat and the flat edge, between the two rims; the corners rounded."""
    if "cav" not in _CACHE:
        r0, f0, d, n = _rim_frame()
        prof = cradle_profile()
        cav = Polygon(prof + [tuple(np.add(f0, -60 * n)), tuple(np.add(r0, -60 * n))]).buffer(0)
        _CACHE["cav"] = cav.buffer(EDGE_R, 64).buffer(-EDGE_R, 64)
    return _CACHE["cav"]


def cradle_line():
    """The ridge-tip line, from the rear rim r0 through the scoop and along the flat edge to f0 (where the pad starts)."""
    if "line" not in _CACHE:
        r0, f0, d, n = _rim_frame()
        ring = list(cradle_cavity().exterior.coords)[:-1]
        i0 = min(range(len(ring)), key=lambda i: math.dist(ring[i], r0))
        i1 = min(range(len(ring)), key=lambda i: math.dist(ring[i], f0))
        a = ring[i0:i1 + 1] if i0 <= i1 else ring[i0:] + ring[:i1 + 1]
        b = ring[i1:i0 + 1] if i1 <= i0 else ring[i1:] + ring[:i0 + 1]
        deep = lambda pts: max(np.dot(np.subtract(q, r0), n) for q in pts)
        pts = a if deep(a) > deep(b) else b[::-1]
        _CACHE["line"] = LineString([tuple(r0)] + pts[1:-1] + [tuple(f0)])
    return _CACHE["line"]


def _out_normal(line, s):
    q0, q1 = line.interpolate(max(s - 0.3, 0)).coords[0], line.interpolate(min(s + 0.3, line.length)).coords[0]
    t = np.subtract(q1, q0) / math.dist(q0, q1)
    return (t[1], -t[0])                               # right of r0 -> f0 = away from the bottle


def cradle_cut():
    """Everything the bottle side of the toothed line (the cradle with its tooth gaps, open past the rim line)."""
    if "cut" not in _CACHE:
        L = cradle_line()
        r0, f0, d, n = _rim_frame()
        m = max(4, int(round(L.length / (CR_TP / 2))))
        m += m % 2
        zig = []
        for i in range(m + 1):
            s = L.length * i / m
            q = L.interpolate(s).coords[0]
            zig.append(q if i % 2 == 0 else V16._add(q, _out_normal(L, s), CR_TH))
        _CACHE["cut"] = Polygon(zig + [tuple(np.add(f0, -60 * n)), tuple(np.add(r0, -60 * n))]).buffer(0)
    return _CACHE["cut"]


def cradle_plans():
    """Same pieces as v16's vj_plans (band, pad, ribs, arm), for the flat cradle: the cradle wall (grip ridges + VJ_BAND behind
    them, along the scoop and the flat edge) and v16's fingertip pad, which continues the flat edge."""
    a, f0, r0, uf, ur = _VJ
    L = cradle_line()
    w = CR_TH + V16.VJ_BAND
    up = V16._u(-V16.PHC)
    npad = (up[1], -up[0])
    pe = V16._add(f0, up, -FLAT_L)
    far = V16._add(f0, up, V16.PAD_L + 10)
    free = Polygon([pe, far, V16._add(far, npad, -40), V16._add(pe, npad, -40)])      # nothing above the flat edge's line
    band = L.buffer(w, cap_style=2, join_style=1).difference(cradle_cut()).difference(free)
    band = max(getattr(band, "geoms", [band]), key=lambda g: g.area)
    band = band.buffer(0.03, join_style=2).buffer(-0.03, join_style=2)
    nf = _out_normal(L, L.length - 0.31)
    pad = V16.toothed_strip(V16._add(f0, up, -1.0), V16._add(f0, up, V16.PAD_L), npad, V16.PAD_TH, V16.PAD_TP, V16.PAD_T - V16.PAD_TH)
    pad = unary_union([pad, MultiPoint([f0, V16._add(f0, nf, w), V16._add(f0, npad, V16.PAD_T), V16._add(f0, up, 2.0)]).convex_hull])
    tip = V16._add(V16._add(f0, up, V16.PAD_L), npad, V16.PAD_T / 2)
    pad = unary_union([pad, circ(tip[0], tip[1], V16.PAD_T / 2 - 0.05).intersection(
        MultiPoint([V16._add(f0, up, V16.PAD_L - 0.5), V16._add(f0, up, V16.PAD_L + 5), V16._add(V16._add(f0, up, V16.PAD_L + 5), npad, V16.PAD_T),
                    V16._add(V16._add(f0, up, V16.PAD_L - 0.5), npad, V16.PAD_T)]).convex_hull)])
    pad = pad.difference(cradle_cut()).difference(free).buffer(0.03, join_style=2).buffer(-0.03, join_style=2)
    return band, pad, [], None


def cradle_outline():
    """v16's finger outline (same curved back, palm and fingertip) with the cradle as its inner edge, half a ridge in."""
    _, f0, r0, uf, ur = _VJ
    L = cradle_line()
    up = V16._u(-V16.PHC)
    npad = (up[1], -up[0])
    tend = V16._add(f0, up, V16.PAD_L)
    inner = list(L.offset_curve(-CR_TH / 2, join_style=1).coords)
    if math.dist(inner[0], f0) < math.dist(inner[0], r0):
        inner = inner[::-1]
    _, arc, cen = _crab_outline_v()
    shell = Polygon(inner + [V16._add(tend, npad, 0.65)] + arc[::-1]).buffer(0)
    pc = V16._add(r0, (-ur[1], ur[0]), 5.0)
    palm = MultiPoint([(PA[0] + 10 * math.cos(t), PA[1] + 10 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 48)] +
                      [(pc[0] + 5 * math.cos(t), pc[1] + 5 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 48)]).convex_hull
    body = unary_union([shell, palm]).buffer(2.5, join_style=1).buffer(-2.5, join_style=1)
    body = body.buffer(-1.5, join_style=1).buffer(1.5, join_style=1).difference(cradle_cut())
    return max(getattr(body, "geoms", [body]), key=lambda g: g.area), arc, cen


V16.vj_plans = cradle_plans
V16.crab_outline = cradle_outline                # v16's crab_body() goes through this too


def left_claw_plan():
    """LEFT claw at phi 0 as one plan (fingers, pad, hub), for the grip maths."""
    if "left" not in _CACHE:
        band, pad, _, _ = cradle_plans()
        _CACHE["left"] = unary_union([band, pad, cradle_outline()[0], circ(PA[0], PA[1], V19.ROOT_R + 2.5)])
    return _CACHE["left"]


def cradle_grip(D):
    """(phi, centre x) at which a round object of diameter D is held: the claws close until it cannot move deeper into the
    pockets; it settles where they close furthest, with its centre behind the fingertips (it is put in from the front). Cached."""
    key = ("grip", round(float(D), 3))
    if key in _CACHE:
        return _CACHE[key]
    left, r = left_claw_plan(), D / 2.0
    xs = np.arange(20.0, _VJ[1][0] + 1e-9, 0.25)

    def best(ph):
        Lr = affinity.rotate(left, ph, origin=PA)
        ds = [Lr.distance(Point(x, 0.0)) for x in xs]
        i = int(np.argmax(ds))
        lo, hi = xs[max(i - 1, 0)], xs[min(i + 1, len(xs) - 1)]
        for _ in range(30):
            m1, m2 = lo + (hi - lo) * 0.382, lo + (hi - lo) * 0.618
            lo, hi = (m1, hi) if Lr.distance(Point(m1, 0)) < Lr.distance(Point(m2, 0)) else (lo, m2)
        x = (lo + hi) / 2
        return Lr.distance(Point(x, 0.0)), x
    lo, hi = -45.0, V16.PHC
    for _ in range(40):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if best(m)[0] > r else (lo, m)
    ph = (lo + hi) / 2
    _CACHE[key] = (round(ph, 2), round(float(best(ph)[1]), 2))
    return _CACHE[key]


V16.vj_grip = cradle_grip


def hug_mm(D, ph, cx, tol=0.3):
    """Length of one claw's cradle line within tol of the object's surface (how much of the curve hugs it)."""
    L = affinity.rotate(cradle_line(), ph, origin=PA)
    c = Point(cx, 0.0)
    n = 600
    near = sum(abs(L.interpolate(i / n, normalized=True).distance(c) - D / 2) < tol for i in range(n + 1))
    return round(near / n * L.length, 1)


def _phi_touch(left, x, r):
    """Claw angle at which the claws first touch a round object of radius r centred at (x, 0)."""
    lo, hi = -45.0, V16.PHC
    for _ in range(26):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if affinity.rotate(left, m, origin=PA).distance(Point(x, 0.0)) > r else (lo, m)
    return (lo + hi) / 2


def hold_deg(D, ph, cx):
    """How much further the claws would have to open before a held object slips out forward (they close like scissors, so
    only the pocket's front wall keeps it in): ph minus the lowest touch angle on its way out, past the fingertips."""
    left = left_claw_plan()
    xs = np.arange(cx, cx + 60.0, 1.0)
    return round(ph - min(_phi_touch(left, x, D / 2.0) for x in xs), 1)


def grip_table(Ds=GRIP_DS):
    """For each diameter: claw angle, object centre, and a plan check at that angle - the object touches both cradles,
    nothing else of either claw, and it slid in through the open jaws. hug_mm: curve length touching it, per claw; hold_deg:
    how much further the claws would have to open before it slips out forward."""
    left = left_claw_plan()
    band = cradle_plans()[0]
    rows = []
    for D in Ds:
        ph, cx = cradle_grip(D)
        Lc = affinity.rotate(left, ph, origin=PA)
        both = unary_union([Lc, affinity.scale(Lc, 1, -1, origin=(0, 0))])
        c = Point(cx, 0.0)
        overlap = both.intersection(c.buffer(D / 2 - 0.3, 128)).area
        gap = round(affinity.rotate(band, ph, origin=PA).distance(c) - D / 2, 2)          # cradle ridges to the object
        Lo = affinity.rotate(left, V16.PHI_OPEN, origin=PA)
        lane = unary_union([c.buffer(D / 2 + 1.0, 64), Polygon([(cx, -D / 2 - 1), (400, -D / 2 - 1), (400, D / 2 + 1), (cx, D / 2 + 1)])])
        mouth = unary_union([Lo, affinity.scale(Lo, 1, -1, origin=(0, 0))]).intersection(lane).area
        rows.append({"D": D, "phi": ph, "centre_x": cx, "overlap_mm2": round(overlap, 2), "face_gap_mm": [gap, gap],
                     "clear_of_head_mm": round(cx - D / 2 - 10.0, 1), "blocked_entry_mm2": round(mouth, 2),
                     "pad_gap_mm": round(-2 * V16._rot_pa(Y.TIP_T, ph)[1], 1), "hug_mm": hug_mm(D, ph, cx),
                     "hold_deg": hold_deg(D, ph, cx)})
    return rows


V16.grip_table = grip_table
Y.TIP_T = V16._add(_VJ[1], V16._u(-V16.PHC), V16.PAD_L / 2)       # middle of the (longer) fingertip, for the tip gap
V16.VJ_RANGE = (44, 66)
Y.XB = cradle_grip(65.0)[1]
Y.OPTIONS["teeth"] = ((V19.CRAB_STOP["open"], V16.PHC),
                      (V19.CRAB_STOP["open"], V19.PHI_FW_OPEN, cradle_grip(66)[0], cradle_grip(59)[0], cradle_grip(48)[0],
                       cradle_grip(44)[0], 0.0, V19.PHI_FW_CLOSE, V19.CRAB_STOP["close"]))

# ============================== 1. ARM AND FOLLOWER: ROUNDED, DEEPER IN THE MIDDLE ==============================
FILLET_R = 24.0                                 # radius of every rounded corner of the bend
ARM_H = (8.0, 11.5)                             # arm half-depth at the joints / in the middle (v19: 8 all along)
FOL_H = (5.5, 9.25)                             # follower half-depth (v19: 5.5 all along)
FOL_FLAT = (0.40, 0.0)                          # fraction of the follower kept slim from the base end / from the head end
ARM_FLANGE, FOL_FLANGE = 8.0, 7.0               # flange width across the link (v19: 5, 4)
ARM_WEB, FOL_WEB = 3.2, 3.0                     # web thickness (v19: 2.4, 2.0)
LINK_RIM = 3.0                                  # flange depth in the link's plane (v19: 2.4)
LINK_WIN_WEB = 3.0                              # webs between the windows (v19: 2.4)


def fillet_line(rise, r_f=FILLET_R, n_arc=24):
    """Centre line from (0, 0) to (ARM_L, 0): v19's bend (flat, knee up `rise`, flat top, knee down, flat) with every corner
    replaced by a tangent arc of radius r_f."""
    L, kr = Z.ARM_L, V19.KNEE_RUN
    P = [(0.0, 0.0), (kr, 0.0), (2 * kr, rise), (L - 2 * kr, rise), (L - kr, 0.0), (L, 0.0)]
    out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = (np.array(P[j], dtype=float) for j in (i - 1, i, i + 1))
        u1, u2 = (b - a) / np.linalg.norm(b - a), (c - b) / np.linalg.norm(c - b)
        cr = float(u1[0] * u2[1] - u1[1] * u2[0])
        th = math.acos(max(-1.0, min(1.0, float(np.dot(u1, u2)))))
        t = r_f * math.tan(th / 2)
        p1, p2 = b - u1 * t, b + u2 * t
        cen = p1 + np.array([-u1[1], u1[0]]) * (1 if cr > 0 else -1) * r_f
        a1, a2 = math.atan2(p1[1] - cen[1], p1[0] - cen[0]), math.atan2(p2[1] - cen[1], p2[0] - cen[0])
        if cr > 0 and a2 < a1:
            a2 += 2 * math.pi
        if cr < 0 and a2 > a1:
            a2 -= 2 * math.pi
        out += [(cen[0] + r_f * math.cos(q), cen[1] + r_f * math.sin(q)) for q in np.linspace(a1, a2, n_arc)]
    out.append(P[-1])
    return out


def _smooth01(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def link_band(x0, z0, rise, h_end, h_mid, flat0=0.0, flat1=0.0):
    """The link's outline in its plane (xz): a band round the rounded centre line, h_end deep at the joints, growing
    smoothly to h_mid in the middle; flat0 / flat1 = fraction of the length kept at h_end from each end."""
    pts = fillet_line(rise)
    s = np.concatenate([[0.0], np.cumsum([math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)])])
    s /= s[-1]
    up, lo = [], []
    for i, p in enumerate(pts):
        q0, q1 = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
        tx, tz = q1[0] - q0[0], q1[1] - q0[1]
        d = math.hypot(tx, tz)
        nx, nz = -tz / d, tx / d
        w = _smooth01((s[i] - flat0) / (0.5 - flat0)) if s[i] < 0.5 else _smooth01((1 - s[i] - flat1) / (0.5 - flat1))
        h = h_end + (h_mid - h_end) * w
        up.append((x0 + p[0] + h * nx, z0 + p[1] + h * nz))
        lo.append((x0 + p[0] - h * nx, z0 + p[1] - h * nz))
    return Polygon(up + lo[::-1]).buffer(0)


def i_link(outline, keep, pitch, flange_t, web_t, centre):
    """I-section: flanges (LINK_RIM deep in the plane, flange_t wide across) round a web (web_t) with a few S-diamonds."""
    band = outline.difference(outline.buffer(-LINK_RIM))
    holes = PT.s_diamond(outline, keep, pitch=pitch, web=LINK_WIN_WEB, rim=LINK_RIM + 0.4, angle=60.0, amp=0.06, round_r=2.0,
                         min_area=0.3 * pitch * pitch, axis=0.0, centre=centre)
    web = Y.cut(outline, holes)
    return xz_poly(band, -flange_t / 2, flange_t / 2) + xz_poly(web, -web_t / 2, web_t / 2)


def make_follower():
    s2 = Y.S2
    end = (s2[0] + Z.ARM_L, s2[1])
    bar = unary_union([link_band(*s2, V19.FOLLOWER_RISE, *FOL_H, *FOL_FLAT), circ(*s2, Y.BOSS_R), circ(*end, Y.BOSS_R)])
    bar = smooth(bar, 2, 1.5)
    f = i_link(bar, unary_union([circ(*s2, 10.0), circ(*end, 10.0)]), pitch=12.0, flange_t=FOL_FLANGE, web_t=FOL_WEB,
               centre=(60.0, s2[1] + 20))
    for c in (s2, end):
        f = f + Y.bearing_boss_y(c)
        f = V16.clear_boss(f, c)
    return f


Y.make_follower = make_follower


def make_arm_core():
    """v17's arm (fork on both lift discs, cross piece 15 mm in front of the servo) with the rounded, deeper beam.
    v18's wrapper then adds the disc-screw hubs."""
    s1 = Y.S1
    XBAR = V17.XBAR
    pad = smooth(unary_union([circ(*s1, 12.5), sbox(XBAR[0] - 6.0, 9.0, XBAR[1], 29.0)]).convex_hull, 0, 3)
    pad_keep = unary_union([circ(*s1, 13.5), sbox(XBAR[0] - 3.0, 0.0, XBAR[1] + 5, 40.0)])
    pad = Y.cut(pad, Y.win(pad, pad_keep, pitch=8.5, rim=2.2, axis=90.0))
    pad = pad.difference(V16.disc_pattern(*s1))
    a = None
    for sg in (1, -1):
        p = xz_poly(pad, *sorted((sg * V17.PLATE_IN, sg * V17.PLATE_OUT)))
        p = p - cyl_y(s1[0], s1[1], V17.RECESS_R, *sorted((sg * (V17.PLATE_IN - 0.5), sg * Z.FACE)))
        p = p + (cyl_y(s1[0], s1[1], Z.DISC_R, *sorted((sg * (V17.PLATE_OUT - 0.01), sg * V17.HUB_OUT))) -
                 cyl_y(s1[0], s1[1], Z.DISC_SCREW_HEAD, -99, 99))
        for x, z in V16.disc_pts(*s1):
            p = p - cyl_y(x, z, V17.FREE_R, -99, 99) - V16.countersink((x, sg * V17.HUB_OUT, z), -sg, "y")
        a = p if a is None else a + p
    zb0, zb1 = 10.0, 28.5
    a = a + box(XBAR[0], XBAR[1], -V17.PLATE_OUT, V17.PLATE_OUT, zb0, zb1) - box(XBAR[0] - 1, XBAR[1] + 1, -V17.PLATE_IN + 2.5,
                                                                                   V17.PLATE_IN - 2.5, zb0 + 2.4, zb1 - 2.4)
    beam = unary_union([link_band(*s1, V19.ARM_RISE, *ARM_H).intersection(sbox(XBAR[0] + 2.0, -50, 200, 50)),
                        circ(Z.ARM_L, 0.0, Y.BOSS_R)])
    beam = smooth(beam, 2, 1.5)
    a = a + i_link(beam, unary_union([circ(Z.ARM_L, 0, 10.5), sbox(0, -20, XBAR[1] + 4, 40)]), pitch=14.0, flange_t=ARM_FLANGE,
                   web_t=ARM_WEB, centre=(70.0, 20.0))
    a = a + Y.bearing_boss_y((Z.ARM_L, 0.0))
    return V16.clear_boss(a, (Z.ARM_L, 0.0))


V18._make_arm_v17 = make_arm_core                # v18's make_arm adds the disc-screw hubs round this

# ============================== HARDWARE AND REPORT ==============================
_hw_v19 = V16.hardware_list


def hardware_list():
    hw = _hw_v19()
    for it in hw["items"]:
        if it["kind"] == "screw" and "jaw_right pivot" in it["label"]:
            it["L"] = JR_SCREW
            it["label"] = f"M3 x {JR_SCREW} countersunk, jaw_right pivot (axle held top and bottom; M3 x 30 also fits)"
    hw["fits"].append(["Claw gears", f"module {V19.GEAR_M:g}, {V19.GEAR_Z} teeth, {V19.GEAR_ZR[1] - V19.GEAR_ZR[0]:.0f} mm thick",
                       "", "v19: 11 mm; the knuckles and the head's bottom plate moved 5 mm down"])
    return hw


V16.hardware_list = hardware_list
V17.hardware_list = hardware_list
V18.hardware_list = hardware_list
V19.hardware_list = hardware_list


def main():
    V19.main()
    rp = os.path.join(Y.OUT, "report.json")
    meta = json.load(open(rp))
    meta["V19_1"] = {"links": {"fillet_r": FILLET_R, "arm_depth_end_mid": [2 * ARM_H[0], 2 * ARM_H[1]],
                               "follower_depth_end_mid": [2 * FOL_H[0], 2 * FOL_H[1]], "follower_slim_from_base": FOL_FLAT[0],
                               "flanges": [ARM_FLANGE, FOL_FLANGE], "webs": [ARM_WEB, FOL_WEB], "rim": LINK_RIM},
                     "claw": {"finger_z": list(V16.FINGER_Z), "skin": V16.SKIN, "vj_band": V16.VJ_BAND, "wall": FINGER_WALL,
                              "ribs": 5, "neck_z": list(NECK_Z)},
                     "gear": {"z": list(V19.GEAR_ZR), "face_mm": V19.GEAR_ZR[1] - V19.GEAR_ZR[0]}, "head_bottom_plate": list(LA),
                     "jaw_right_axle": f"M3 x {JR_SCREW}",
                     "stops_2d": {"links_meet": -33.25, "follower_bumper": 29.75, "follower_lift_servo": 33.25}}
    C, R, T, pe = cradle_geom()
    meta["VJAW"].update({"shape": "cradle", "cradle": {"seat_c": [round(C[0], 3), round(C[1], 3)], "seat_r": R, "depth": SCOOP_D,
                                                          "ramp_end": [round(T[0], 2), round(T[1], 2)], "flat_l": FLAT_L,
                                                          "pad_l": V16.PAD_L, "edge_r": EDGE_R, "grip_ridge": [CR_TH, CR_TP],
                                                          "line": [[round(x, 2), round(y, 2)] for x, y in cradle_line().simplify(0.02).coords]},
                         "pad_l": V16.PAD_L})
    meta["V19_1"]["cradle"] = meta["VJAW"]["cradle"]
    json.dump(meta, open(rp, "w"), indent=1)
    fw = os.path.join(Y.ROOT, "firmware", "clamp_arm_v19_1", "clamp_arm_v19_1.ino")
    txt = open(fw).read()
    import re
    d0 = int(re.search(r"D_FIRST = (\d+)", txt).group(1))
    vals = [float(v) for v in re.search(r"PHI_FOR_D\[D_COUNT\] = \{([^}]*)\}", txt).group(1).replace("\n", " ").split(",")]
    off = max(abs(vals[i] - cradle_grip(d0 + i)[0]) for i in range(len(vals)))
    print(f"firmware grip table ({len(vals)} sizes from {d0} mm): largest difference from the CAD {off:.3f} deg", "OK" if off < 0.011 else "-> UPDATE THE FIRMWARE TABLE")
    for r in meta["VJAW"]["table"]:
        if r["D"] in (44, 46, 48, 50, 55, 58, 59, 61, 64, 66):
            print(f"  D {r['D']}: phi {r['phi']:+.2f}  centre x {r['centre_x']}  touching {r['hug_mm']} mm per claw  gap {r['face_gap_mm'][0]}"
                  f"  slips out only {r['hold_deg']} deg more open")
    weak = [r["D"] for r in meta["VJAW"]["table"] if 44 <= r["D"] <= 66 and r["hold_deg"] < 3.0]
    print("bottles 44-66 mm held with at least 3 deg to spare:", "OK" if not weak else f"NO, weak at {weak}")
    tx, ty = (float(v) for v in re.search(r"TIP_X = TEETH \? ([-\d.]+) : [-\d.]+, TIP_Y = TEETH \? ([-\d.]+)", txt).groups())
    print("firmware fingertip point:", "OK" if math.dist((tx, ty), Y.TIP_T) < 0.01 else f"-> UPDATE TIP_X/TIP_Y to {Y.TIP_T}")
    print("v19.1:", json.dumps(meta["V19_1"]))


if __name__ == "__main__":
    main()
