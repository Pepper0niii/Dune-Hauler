#!/usr/bin/env python3
"""
Project Clamp v19.1 - v19 made stiffer, after our four asks. Not printed or tested.

1. Arm and follower: v19's bend with every corner rounded (24 mm radius, no sharp knees), and deep where a pinned link
   bends most - in the middle: arm 23 mm deep (v19: 16), follower 18.5 (v19: 11). Wider flanges across the link (arm 8 mm,
   follower 7; v19: 5 and 4), thicker webs (3.2 / 3.0; v19: 2.4 / 2.0), fewer and smaller windows with 3 mm webs.
   The ends keep v19's size, so nothing near the joints changes. The follower stays slim over the 40 % nearest the base:
   there it meets the bumper block (the top printed stop), now at +29.75 (v19: +29.25), with 3.5 deg to the lift servo
   (v19: 1.25). The links still meet each other at -33.25 (the bottom printed stop), as in v19. Firmware unchanged.
2. Crab claws 20 mm taller, reaching down: the finger is z -32..3 (v19: -12..3). It grips a 35 mm tall strip of the
   bottle and its bottom is 20 mm lower at the same arm angle.
3. Gears 16 mm thick (v19: 11): both knuckles are z -8..8; the head's bottom plate moves 5 mm down with them, and the
   right claw's axle becomes M3 x 35 (30 also fits). Same module (2), teeth (12) and axes, so the grip geometry, the
   claw stops and the firmware stay as in v19.
4. Claws stiffer, no thin points: a closed 2.4 mm wall all round the finger, 2.6 mm top, middle and bottom skins
   (v19: 1.8, top and bottom only), a 3 mm toothed wall (v19: 2.0), five ribs tying the toothed wall to the back wall
   (v19: four 3 mm posts), an 11 mm neck from the knuckle to the finger (v19: 6), and no windows in the gear hub.
The link joints are the fixed interface (the project notes, cad/check_interface.py): unchanged.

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
from shapely.geometry import LineString, Point, Polygon  # noqa: E402
from shapely.ops import nearest_points, unary_union  # noqa: E402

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

# ============================== 2 + 4. CRAB CLAWS: TALLER AND STIFFER ==============================
V16.FINGER_Z = (-32.0, 3.0)                     # v19: -12 .. 3
V16.SKIN = 2.6                                  # v19: 1.8
V16.VJ_BAND = 3.0                               # wall behind the V teeth (v19: 2.0); the toothed faces do not move
Y.RING_Z = ((-3.0, 3.0), (V16.FINGER_Z[0], V16.FINGER_Z[0] + 6.0))
FINGER_WALL = 2.4                               # closed wall all round the finger
RIB_T = 2.6                                     # ribs from the toothed wall to the back wall
MID_SKIN_Z = -14.5                              # a third skin half way down the finger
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
    """Crab claw, v19.1: the finger is a closed box, z -32..3 - a 2.4 mm wall all round, the 3 mm toothed V wall and the
    fingertip pad, five ribs between the V wall and the back wall, and 2.6 mm skins at the top, middle and bottom (S-diamond
    windows in the skins keep it light and let resin drain). An 11 mm neck joins the finger to the 16 mm knuckle; the gear
    hub has no windows."""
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
        ribs.append(LineString([p, q]).buffer(RIB_T / 2, cap_style=2).intersection(tall))
    walls = unary_union([band, pad, wall] + ribs)
    keep = unary_union([walls.buffer(0.6), palm_c.buffer(1.5)])
    skin = tall
    for w in PT.s_diamond(tall, keep, pitch=9.0, web=2.6, rim=3.0, angle=60, amp=0.06, round_r=1.4, min_area=10):
        skin = skin.difference(w)
    z0, z1 = V16.FINGER_Z
    S = V16.SKIN
    k = k + V16.prisms(skin, z0, z0 + S) + V16.prisms(skin, z1 - S, z1) + V16.prisms(skin, MID_SKIN_Z, MID_SKIN_Z + S)
    k = k + V16.prisms(walls, z0, z1)
    neck = unary_union([body.intersection(palm_c.buffer(0.5)), circ(PA[0], PA[1], 9.0)])
    k = k + V16.prisms(neck, *NECK_Z)
    return finish_claw(k, side)


Y.make_claw_teeth = make_claw_teeth
V19.make_claw_teeth = make_claw_teeth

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
    json.dump(meta, open(rp, "w"), indent=1)
    print("v19.1:", json.dumps(meta["V19_1"]))


if __name__ == "__main__":
    main()
