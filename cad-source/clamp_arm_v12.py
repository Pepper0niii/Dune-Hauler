#!/usr/bin/env python3
"""
Project Clamp v12 - redesigned for SIMPLE: fewer parts, M2.5 screws, no snap tabs, no bearings,
loose low-friction gearing, Phrozen TR300 rigid parts + Siraya Tenacious Flex silicone.

Printed parts (design A, swivel / design B, fixed):
    arm        one piece: shoulder hub + swan-neck beam + gripper deck + jaw-B pin
    jaw_left   claw + toothed knuckle + 25T spline hub on the grip servo (+ a lip that holds jaw_right up)
    jaw_right  claw + toothed knuckle, turns on the arm's printed pin (no screw)
    base       shoulder cradle for the lift servo (A: spline hub onto the swivel servo / B: 4 screw holes)
    pedestal   (A only) cradle for the swivel servo, screws to the car
    FLEX_left, FLEX_right   the v8 silicone pads + fingers, unchanged
Hardware: M2.5 screws only (2 per servo + 4 to the car) and each servo's own centre screw.

What changed from v9/v10/v11:
  * Gripper: two claws with toothed knuckles mesh directly - jaw_left sits on the servo, jaw_right on a
    printed pin. No idlers, no racks, no rails, no extra gears. Mesh is LOOSE on purpose: 0.25 mm thinner
    teeth per gear and the centres 0.3 mm further apart (v9 had 0.12 and 0): ~0.7 mm total backlash.
  * Arm: one rigid swan-neck beam (no parallelogram follower). The gripper is level at the pick angle
    (-35 deg) and tips with the arm when it lifts.
  * Swivel: the base sits directly on the swivel servo's spline (no ring gear, no pinion, no bearings).
  * Lift and swivel servos keep their own ear screws (2 diagonal M2.5 each) and centre screws.

    python clamp_arm_v12.py      # writes out_v12/ and print_kit/with_swivel, print_kit/no_swivel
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
import clamp_arm_v7 as v7  # noqa: E402
import clamp_arm_v8 as v8  # noqa: E402
import clamp_arm_v9 as v9  # noqa: E402
import clamp_arm_v10 as V  # noqa: E402
import patterns as PT  # noqa: E402
from build123d import Compound, Location, Plane, Pos, Rot, export_step, export_stl, mirror  # noqa: E402
from clamp_arm import (FLANGE_DX, FLANGE_DY, SERVO_CX, SERVO_H, SERVO_L, SERVO_W, SHAFT_FROM_END, box, circ,  # noqa: E402
                       cyl_y, cyl_z, involute_gear, prism, rot_about_y, rot_about_z, sbox, smooth, unary_union, vol)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "out_v12")

# ============================== FITS (TR300) ==============================
CLR_POCKET = 0.30        # servo case in its opening
CLR_PIN = 0.35           # radial, jaw_right on its printed pin
GEAR_M, GEAR_Z, GEAR_T = 2.0, 15, 8.0
GEAR_BL = 0.25           # each gear's teeth 0.25 mm thinner at the pitch circle (v9: 0.12)
GEAR_DA = 0.30           # centres 0.30 mm further apart than nominal (v9: 0)
PILOT = 2.2              # M2.5 self-tapping pilot in TR300 (drive gently; brittle resin)
M25_FREE = 2.9           # M2.5 clearance hole
HORN = v1.HORN_FACE      # 7 mm: case top -> where a metal horn's outer face would be

# ============================== LAYOUT ==============================
# World = base frame. S1 (lift axis, along y) at the origin; the lift servo's shaft points -y, its case top
# is at y = +7 so the printed hub face is at y = 0 and the arm lives at y in [-7, 0].
LIFT_TOP_Y = HORN                                   # 7
EAR_Y = LIFT_TOP_Y + SERVO_H - v1.FLANGE_Z          # 21: ears rest on the plate face y = 21
PLATE_T = 4.5
FLOOR_Z = (-17.0, -13.0)
YAW_XY = (-10.0, 25.0)                              # swivel axis (A) under the lift servo's middle
YAW_TOP_Z = FLOOR_Z[0] - HORN                       # swivel servo case top
YAW_EAR_Z = YAW_TOP_Z - (SERVO_H - v1.FLANGE_Z)     # its ears rest on the pedestal plate here
PED_FLOOR = (YAW_TOP_Z - SERVO_H - 4.0, YAW_TOP_Z - SERVO_H - 0.5)

ARM_WEB = (-4.5, 0.0)                               # arm plate (y)
ARM_BOSS = (-7.0, 0.0)
THETA_PICK = -35.0                                  # arm angle at which the gripper is level (design pose)
H0 = (138.0, 0.0, -86.0)                            # head origin (between the knuckles, gear bottom) at the pick pose

# Head frame (level at the pick pose): knuckle gears z 0..8, deck z 29..34, grip servo shaft down at A.
CD = GEAR_M * GEAR_Z + GEAR_DA                      # 30.3
PA, PB = (0.0, -CD / 2), (0.0, CD / 2)
DECK_Z = (v1.DECK_Z0, v1.DECK_Z1)                   # 29 .. 34 (grip servo ears under the deck)
GRIP_TOP = GEAR_T + HORN                            # 15
PIN_R = 3.0
LIP_Z = (-1.6, -0.35)                               # jaw_left's lip under jaw_right's teeth

# Jaw (claw) placement: the v6/v8 jaw body + silicone, moved so the pad skin is at y = -32.5 (65 mm bottle)
# when the claws are at phi = 0, pads 10 mm closer to the knuckles than in v6.
SKIN_Y0 = v2.Y_BLADE_IN + v6.PAD_SKIN               # pad skin in v6 coords (-7)
JDX, JDY = -10.0, -32.5 - SKIN_Y0
PAD_MID = ((v6.X_PAD[0] + v6.X_PAD[1]) / 2 + JDX, -32.5)
TIP_PT = (v8.X_FING[1] + JDX, -32.5 + (v6.FING_SKIN - v6.PAD_SKIN))
PHI_RANGE = (-12.0, 14.5)                           # claw rotation, + closes


def pad_y(phi_deg, pt=PAD_MID):
    """Inner skin y of the left claw at angle phi (claw rotates about PA)."""
    a = math.radians(phi_deg)
    rx, ry = pt[0] - PA[0], pt[1] - PA[1]
    return PA[1] + rx * math.sin(a) + ry * math.cos(a)


def pad_gap(phi):
    return -2 * pad_y(phi)


def tip_gap(phi):
    return -2 * pad_y(phi, TIP_PT)


def phi_for(gap, tips=False):
    f = tip_gap if tips else pad_gap
    lo, hi = -30.0, 30.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if f(mid) > gap:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# ============================== small helpers ==============================
xz_poly, yz_poly, spline_hub = V.xz_poly, V.yz_poly, V.spline_hub


def holes_pattern(region, keep, pitch, rim, axis=None, centre=None):
    """A few big S-curved diamond windows (the silicone motif), never a busy lattice."""
    return PT.s_diamond(region, keep, pitch=pitch, web=3.2, rim=rim, angle=60.0, amp=0.06, round_r=2.4,
                        min_area=0.35 * pitch * pitch, axis=axis, centre=centre)


def cut(poly, holes):
    return poly.difference(unary_union(holes)) if holes else poly


def lift_servo_loc():
    return Plane(origin=(0, LIFT_TOP_Y, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)).location


def grip_servo_loc():
    return Plane(origin=(PA[0], PA[1], GRIP_TOP), x_dir=(1, 0, 0), z_dir=(0, 0, -1)).location


def yaw_servo_loc():
    return Plane(origin=(YAW_XY[0], YAW_XY[1], YAW_TOP_Z), x_dir=(1, 0, 0), z_dir=(0, 0, 1)).location


def ear_xy(cx, cy):
    """Diagonal ear-screw positions of a servo whose length runs along x (shaft at cx, cy)."""
    return [(cx + SERVO_CX - FLANGE_DX / 2, cy + FLANGE_DY / 2), (cx + SERVO_CX + FLANGE_DX / 2, cy - FLANGE_DY / 2)]


# ============================== ARM (one piece) ==============================
def make_arm():
    """Shoulder hub, swan-neck beam and the whole gripper body in one part (built at the pick pose)."""
    hx, _, hz = H0
    att = (hx - 40.0, hz + 24.0)                         # where the beam meets the head
    # beam outline in world XZ: a lens from the shoulder boss to the head, bowed upward
    L = math.dist((0, 0), att)
    ang = math.atan2(att[1], att[0])
    ts = np.linspace(0, 1, 121)
    up, lo = [], []
    for t in ts:
        cx, cz = t * att[0], t * att[1]
        nx, nz = -math.sin(ang), math.cos(ang)
        bow = 7.0 * math.sin(math.pi * t)
        w = 11.0 - 2.0 * t + 4.0 * math.sin(math.pi * t) ** 1.5
        up.append((cx + nx * (bow + w), cz + nz * (bow + w)))
        lo.append((cx + nx * (bow - w), cz + nz * (bow - w)))
    beam = Polygon(up + lo[::-1]).buffer(0)
    head_rib = sbox(hx - 46.0, hz + 14.5, hx + 18.0, hz + DECK_Z[1])     # under the deck, between servo and pin B
    side = smooth(unary_union([beam, circ(0, 0, 13.0), head_rib, circ(att[0], att[1], 12.0)]), 12, 2)
    keep = unary_union([circ(0, 0, 15.0), sbox(hx - 50, hz + 10, hx + 30, hz + 40)])
    side = cut(side, holes_pattern(side, keep, pitch=15.0, rim=4.5, axis=math.degrees(ang), centre=(att[0] * 0.48, att[1] * 0.48 + 5)))
    a = xz_poly(side, *ARM_WEB) + cyl_y(0, 0, 12.0, *ARM_BOSS)
    a = spline_hub(a, (0, 0, 0), (0, 1, 0))
    a = a - cyl_y(0, 0, v9.SCREW_HEAD_D / 2 + 0.1, ARM_BOSS[0] - 1, ARM_BOSS[0] + 3)
    # gripper deck (head frame), screwed to the grip servo's ears from below
    deck = smooth(unary_union([sbox(-46.0, -28.0, 21.0, 24.0), circ(PB[0], PB[1], 10.0)]), 0, 9)
    dkeep = unary_union([sbox(-38.5, -27.5, 18.5, -2.5), circ(PB[0], PB[1], 9.5), sbox(-48, -5, 25, 1)])
    deck = cut(deck, holes_pattern(deck, dkeep, pitch=12.0, rim=3.5, axis=0.0, centre=(-12.0, 12.0)))
    head = prism(deck, *DECK_Z, spline=False)
    c = CLR_POCKET
    head = head - box(-(SERVO_L - SHAFT_FROM_END) - c, SHAFT_FROM_END + c, PA[1] - SERVO_W / 2 - c, PA[1] + SERVO_W / 2 + c,
                      DECK_Z[0] - 1, DECK_Z[1] + 1)
    for x, y in ear_xy(*PA):
        head = head - cyl_z(x, y, PILOT / 2, DECK_Z[0] - 1, DECK_Z[1] - 1.0)
    # jaw_right's pin: column from the deck, shoulder 0.4 mm above the knuckle, pin through the knuckle
    head = head + cyl_z(PB[0], PB[1], 6.5, GEAR_T + 0.4, DECK_Z[0] + 0.5) + cyl_z(PB[0], PB[1], PIN_R, 0.3, GEAR_T + 0.5)
    return a + Pos(hx, 0, hz) * head


# ============================== CLAWS ==============================
def sector(c, r, a0, a1):
    pts = [c] + [(c[0] + r * math.cos(math.radians(a)), c[1] + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, 40)]
    return Polygon(pts)


def claw_plan_left():
    """Plan of the left claw's arm (z -4..5): knuckle hub to the spine of the v6 jaw body, swept like a talon."""
    sp_y0, sp_y1 = v6.W(-9) + JDY, v6.W(3) + JDY       # spine y span after the shift
    sp_x0 = v2.FA0[0] + 2 + JDX                        # spine rear
    talon = []
    for t in np.linspace(0, 1, 60):
        x = PA[0] + (sp_x0 + 8 - PA[0]) * t
        yc = PA[1] + ((sp_y0 + sp_y1) / 2 - PA[1]) * (1 - (1 - t) ** 2)
        w = 7.5 + 2.0 * t
        talon.append((x, yc, w))
    poly = unary_union([Polygon([(x, yc + w) for x, yc, w in talon] + [(x, yc - w) for x, yc, w in reversed(talon)]),
                        circ(PA[0], PA[1], 9.0), sbox(sp_x0 - 1, sp_y0, sp_x0 + 10, sp_y1)])
    return smooth(poly, 8, 1.5)


def make_claw(side):
    """side -1: jaw_left (on the servo, A, with the lip). side +1: jaw_right (on the pin, B). Pose phi = 0."""
    c = PA
    gear = involute_gear(GEAR_M, GEAR_Z, c[0], c[1], 90.0, backlash=GEAR_BL)       # left: tooth pointing at B
    teeth = gear.intersection(sector(c, 30, 90 - 58, 90 + 58)).union(circ(c[0], c[1], GEAR_M * GEAR_Z / 2 - 1.25 * GEAR_M - 0.05))
    k = prism(teeth, 0, GEAR_T, spline=False)
    plan = claw_plan_left()
    k = k + prism(plan, -4.0, 5.0, spline=False)
    for w in PT.s_diamond(plan, unary_union([circ(c[0], c[1], 12.5), sbox(v2.FA0[0] + JDX - 6, -80, 200, 0)]),
                          pitch=11.0, web=3.0, rim=3.0, angle=60, amp=0.06, round_r=2.0, min_area=20):
        k = k - prism(w, -5, 6, spline=False)                          # talon windows
    body = Pos(JDX, JDY, 0) * V.make_jaw_body_left()
    k = k + body
    if side < 0:
        lip = sector(c, 19.5, 90 - 42, 90 + 42).union(circ(c[0], c[1], 9.0))
        k = k + prism(lip, *LIP_Z, spline=False)
        k = spline_hub(k, (c[0], c[1], GEAR_T), (0, 0, 1))
        k = k - cyl_z(c[0], c[1], v9.SCREW_HEAD_D / 2 + 0.1, -5, -1.0)
        return k
    # right claw: mirror, re-cut the knuckle teeth half a tooth out of phase, bore for the pin
    k = mirror(k, about=Plane.XZ)
    cb = PB
    gear_b = involute_gear(GEAR_M, GEAR_Z, cb[0], cb[1], -90.0 + 180.0 / GEAR_Z, backlash=GEAR_BL)
    teeth_b = gear_b.intersection(sector(cb, 30, -90 - 58, -90 + 58)).union(circ(cb[0], cb[1], GEAR_M * GEAR_Z / 2 - 1.25 * GEAR_M - 0.05))
    old = sector(cb, 30, -90 - 60, -90 + 60).difference(circ(cb[0], cb[1], GEAR_M * GEAR_Z / 2 - 1.25 * GEAR_M - 0.05))
    k = k - prism(old, -0.01, GEAR_T + 0.01, spline=False) + prism(teeth_b.intersection(old.buffer(0.5)), 0, GEAR_T, spline=False)
    return k - cyl_z(cb[0], cb[1], PIN_R + CLR_PIN, -6, GEAR_T + 1)


def flex_left():
    for kk in ("FING_LEN", "FING_OUT", "T_TIP", "X_FING", "X_TIP", "F_NODES", "SPINE_HOLES"):
        setattr(v7, kk, getattr(v8, kk))
    v7.outer_w = v8.outer_w
    return Pos(JDX, JDY, 0) * v8.make_flex_left(v6.make_jaw_left())


# ============================== BASE + PEDESTAL ==============================
def make_base(swivel):
    yx, yy = YAW_XY
    c = CLR_POCKET
    sx0, sx1 = -(SERVO_L - SHAFT_FROM_END) - c, SHAFT_FROM_END + c
    # ear plate (XZ at y 21..25.5): the lift servo passes through it, ears screwed from -y
    plate = smooth(sbox(-42.5, FLOOR_Z[0], 22.5, 15.0), 0, 6)
    b = xz_poly(plate, EAR_Y, EAR_Y + PLATE_T)
    for x, z in ((SERVO_CX - FLANGE_DX / 2, FLANGE_DY / 2), (SERVO_CX + FLANGE_DX / 2, -FLANGE_DY / 2)):
        b = b - cyl_y(x, z, PILOT / 2, EAR_Y - 1, EAR_Y + PLATE_T - 1.0)
    # side walls (YZ) at both ends make it a stiff open box; big diamond windows
    wall = smooth(unary_union([sbox(1.0, FLOOR_Z[0], 50.0, -2.0), sbox(EAR_Y - 6, FLOOR_Z[0], EAR_Y + PLATE_T + 6, 15.0)]), 6, 4)
    wkeep = unary_union([sbox(EAR_Y - 2, -40, EAR_Y + PLATE_T + 2, 40), sbox(-10, -40, 80, FLOOR_Z[1] + 2)])
    wall = cut(wall, holes_pattern(wall, wkeep, pitch=12.0, rim=3.2, axis=0.0))
    for x0 in (-42.5, 19.0):                                       # 1.75 mm outside the ear tips
        b = b + yz_poly(wall, x0, x0 + 3.5)
    # floor + a cradle rib under the servo's far end
    floor = smooth(sbox(-42.5, 1.0, 22.5, 50.0), 0, 6)
    fkeep = unary_union([sbox(-50, EAR_Y - 2, 30, EAR_Y + PLATE_T + 2), sbox(-50, 0, -38, 60), sbox(18, 0, 30, 60),
                         sbox(-50, 37, 30, 47.5), circ(yx, yy, 11.0)]
                        + [circ(x, y, 5.0) for x in (-36.5, 16.5) for y in (5.5, 45.5)])
    floor = cut(floor, holes_pattern(floor, fkeep, pitch=12.5, rim=3.0, axis=0.0, centre=(-10.0, 30.0)))
    b = b + prism(floor, *FLOOR_Z, spline=False)
    b = b + xz_poly(sbox(-26.0, FLOOR_Z[1] - 0.5, 6.0, -SERVO_W / 2 - c), 39.0, 44.0)
    b = b - box(sx0, sx1, EAR_Y - 1, EAR_Y + PLATE_T + 1, -SERVO_W / 2 - c, SERVO_W / 2 + c)
    if swivel:
        b = spline_hub(b, (yx, yy, FLOOR_Z[0]), (0, 0, -1))
        b = b - cyl_z(yx, yy, v9.SCREW_HEAD_D / 2 + 0.1, FLOOR_Z[1] - 2.5, FLOOR_Z[1] + 1)
    else:
        for x in (-36.5, 16.5):
            for y in (5.5, 45.5):
                b = b - cyl_z(x, y, M25_FREE / 2, FLOOR_Z[0] - 1, FLOOR_Z[1] + 1)
    return b


def make_pedestal():
    yx, yy = YAW_XY
    c = CLR_POCKET
    zp = (YAW_EAR_Z - PLATE_T, YAW_EAR_Z)
    x0, x1 = yx + SERVO_CX - SERVO_L / 2, yx + SERVO_CX + SERVO_L / 2      # case x span
    plate = smooth(sbox(x0 - 10.0, yy - 15.0, x1 + 10.0, yy + 15.0), 0, 7)
    p = prism(plate, *zp, spline=False)
    p = p - box(x0 - c, x1 + c, yy - SERVO_W / 2 - c, yy + SERVO_W / 2 + c, zp[0] - 1, zp[1] + 1)
    for x, y in ear_xy(yx, yy):
        p = p - cyl_z(x, y, PILOT / 2, zp[0] + 1.0, zp[1] + 1)
    wall = smooth(sbox(x0 - 10.0, PED_FLOOR[0], x1 + 10.0, zp[1]), 0, 6)
    wkeep = unary_union([sbox(-200, zp[0] - 3, 200, 50), sbox(-200, -200, 200, PED_FLOOR[1] + 3)])
    wall = cut(wall, holes_pattern(wall, wkeep, pitch=12.0, rim=3.2, axis=0.0))
    for y0 in (yy - 15.0, yy + 11.5):
        p = p + xz_poly(wall, y0, y0 + 3.5)
    floor = smooth(sbox(x0 - 10.0, yy - 15.0, x1 + 10.0, yy + 15.0), 0, 7)
    holes = [(x0 - 5.0, yy - 9.5), (x1 + 5.0, yy - 9.5), (x0 - 5.0, yy + 9.5), (x1 + 5.0, yy + 9.5)]
    fkeep = unary_union([circ(x, y, 5.5) for x, y in holes] + [sbox(-200, yy - 16, 200, yy - 11), sbox(-200, yy + 11, 200, yy + 16)])
    floor = cut(floor, holes_pattern(floor, fkeep, pitch=12.0, rim=3.0, axis=0.0))
    p = p + prism(floor, *PED_FLOOR, spline=False)
    for x, y in holes:
        p = p - cyl_z(x, y, M25_FREE / 2, PED_FLOOR[0] - 1, PED_FLOOR[1] + 1)
    return p


# ============================== ASSEMBLY + CHECKS ==============================
def arm_group(P, phi):
    """Arm + grip servo + claws + silicone at the pick pose with the claws at angle phi."""
    h = Pos(*H0)
    jl = rot_about_z(*PA, phi) * P["jaw_l"]
    jr = rot_about_z(*PB, -phi) * P["jaw_r"]
    fl = rot_about_z(*PA, phi) * P["flex_l"]
    fr = rot_about_z(*PB, -phi) * P["flex_r"]
    return {"arm": P["arm"], "grip_servo": h * (grip_servo_loc() * P["servo"]), "jaw_l": h * jl, "jaw_r": h * jr,
            "flex_l": h * fl, "flex_r": h * fr}


def run_checks(P):
    rep = {"grip": [], "lift": [], "yaw": []}
    from build123d import Cylinder
    bottle = Pos(H0[0] + PAD_MID[0], 0, H0[2] - 60) * Cylinder(32.5 - 0.6, 120)
    for phi in (PHI_RANGE[0], -6.0, 0.0, 7.0, PHI_RANGE[1]):
        g = arm_group(P, phi)
        names = list(g)
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                a, b = names[i], names[j]
                if {a, b} == {"flex_l", "flex_r"} and phi >= PHI_RANGE[1] - 0.5:
                    continue                                   # fingertips pressing each other = squeeze
                rep["grip"].append({"phi": phi, "a": a, "b": b, "mm3": round(vol(g[a], g[b]), 2)})
        if phi == 0.0:
            for n in ("arm", "grip_servo", "jaw_l", "jaw_r"):
                rep["grip"].append({"phi": phi, "a": "bottle", "b": n, "mm3": round(vol(bottle, g[n]), 2)})
    lift_srv = lift_servo_loc() * P["servo"]
    yaw_srv = yaw_servo_loc() * P["servo"]
    for th in (-45.0, -35.0, 0.0, 25.0, 45.0):
        R = rot_about_y(0, 0, th - THETA_PICK)
        g = {n: R * s for n, s in arm_group(P, PHI_RANGE[0]).items()}
        for base_key in ("base", "base_fixed"):
            fixed = {base_key: P[base_key], "lift_servo": lift_srv}
            if base_key == "base":
                fixed.update({"pedestal": P["pedestal"], "yaw_servo": yaw_srv})
            for fn, fs in fixed.items():
                for gn, gs in g.items():
                    rep["lift"].append({"theta": th, "a": fn, "b": gn, "mm3": round(vol(fs, gs), 2)})
    for yaw in (-90.0, 0.0, 90.0):
        R = rot_about_z(*YAW_XY, yaw)
        moving = {"base": R * P["base"], "lift_servo": R * lift_srv}
        for n, s in arm_group(P, PHI_RANGE[0]).items():
            moving[n] = R * rot_about_y(0, 0, -45.0 - THETA_PICK) * s
        for fn, fs in (("pedestal", P["pedestal"]), ("yaw_servo", yaw_srv)):
            for mn, ms in moving.items():
                rep["yaw"].append({"yaw": yaw, "a": fn, "b": mn, "mm3": round(vol(fs, ms), 2)})
    for a, b in (("base", "lift_servo"), ("base_fixed", "lift_servo"), ("base", "yaw_servo"), ("pedestal", "yaw_servo"),
                 ("base", "pedestal")):
        sa = P[a] if a in P else lift_srv
        sb = {"lift_servo": lift_srv, "yaw_servo": yaw_srv}.get(b, P.get(b))
        rep["lift"].append({"theta": "static", "a": a, "b": b, "mm3": round(vol(sa, sb), 2)})
    return rep


def main():
    os.makedirs(os.path.join(OUT, "viewer"), exist_ok=True)
    t0 = time.time()
    P = {}
    for name, fn in (("servo", v9.servo_dummy_v9), ("arm", make_arm), ("jaw_l", lambda: make_claw(-1)),
                     ("jaw_r", lambda: make_claw(1)), ("base", lambda: make_base(True)), ("base_fixed", lambda: make_base(False)),
                     ("pedestal", make_pedestal), ("spline_test", V.make_spline_test)):
        P[name] = fn()
        print(f"built {name:12s} vol={P[name].volume/1000:6.2f} cm3 valid={P[name].is_valid} solids={len(P[name].solids())} t={time.time()-t0:5.1f}s", flush=True)
    P["flex_l"] = flex_left()
    P["flex_r"] = mirror(P["flex_l"], about=Plane.XZ)
    fit = (vol(P["jaw_l"], P["flex_l"]), vol(P["jaw_r"], P["flex_r"]))
    rep = run_checks(P)
    allc = rep["grip"] + rep["lift"] + rep["yaw"]
    rep["collisions"] = [r for r in allc if not (r["mm3"] < 1.0)]
    print(f"checks: {len(allc)} pairs, {len(rep['collisions'])} with overlap >1 mm3, flex fit {fit[0]:.2f}/{fit[1]:.2f}  t={time.time()-t0:5.1f}s")
    for r in rep["collisions"]:
        print("   OVERLAP", r)

    rho = V.TR300["density"] * 1e-3
    vols = {k: round(P[k].volume / 1000, 2) for k in ("arm", "jaw_l", "jaw_r", "base", "base_fixed", "pedestal", "spline_test", "flex_l")}
    tough_A = vols["arm"] + vols["jaw_l"] + vols["jaw_r"] + vols["base"] + vols["pedestal"]
    tough_B = vols["arm"] + vols["jaw_l"] + vols["jaw_r"] + vols["base_fixed"]
    head_g = (vols["jaw_l"] + vols["jaw_r"]) * 1000 * rho + 2 * vols["flex_l"] * 1.2 + 60
    arm_cg = 0.55 * math.hypot(H0[0], H0[2])
    reach = math.hypot(H0[0] + PAD_MID[0], H0[2])
    torque = (vols["arm"] * 1000 * rho * arm_cg + head_g * reach + 560 * reach) / 10000
    k_pad, k_tip = 6.0, 3.8
    rep.update({"volumes_cm3": vols, "tough_parts_cm3": {"with_swivel": round(tough_A, 1), "no_swivel": round(tough_B, 1)},
                "lift_torque_kgcm_500ml": round(torque, 1), "pad_gap_range_mm": [round(pad_gap(PHI_RANGE[1]), 1), round(pad_gap(PHI_RANGE[0]), 1)],
                "tip_gap_range_mm": [round(tip_gap(PHI_RANGE[1]), 1), round(tip_gap(PHI_RANGE[0]), 1)], "phi_range": PHI_RANGE,
                "gear": {"m": GEAR_M, "z": GEAR_Z, "backlash_per_gear": GEAR_BL, "centre_extra": GEAR_DA},
                "pad_k_N_per_mm_est": k_pad, "pad_travel_mm": 5.2, "tip_k_N_per_mm_est": k_tip, "tip_travel_mm": 1.45,
                "finger_reach_beyond_pad_mm": v8.FING_LEN, "flex_fit_mm3": [round(fit[0], 2), round(fit[1], 2)]})
    print(f"tough resin: A {tough_A:.0f} cm3, B {tough_B:.0f} cm3 | lift torque {torque:.1f} kg*cm | pad gap {pad_gap(PHI_RANGE[1]):.0f}..{pad_gap(PHI_RANGE[0]):.0f}")

    world = {"pedestal": P["pedestal"], "yaw_servo": yaw_servo_loc() * P["servo"], "base": P["base"], "base_fixed": P["base_fixed"],
             "lift_servo": lift_servo_loc() * P["servo"], "arm": P["arm"], "grip_servo": Pos(*H0) * (grip_servo_loc() * P["servo"]),
             "jaw_l": Pos(*H0) * P["jaw_l"], "jaw_r": Pos(*H0) * P["jaw_r"], "flex_l": Pos(*H0) * P["flex_l"], "flex_r": Pos(*H0) * P["flex_r"]}
    for n, s in world.items():
        export_stl(s, os.path.join(OUT, "viewer", f"{n}.stl"), tolerance=0.06, angular_tolerance=0.3)
    common = ["lift_servo", "arm", "grip_servo", "jaw_l", "jaw_r", "flex_l", "flex_r"]
    for tag, extra in (("with_swivel", ["pedestal", "yaw_servo", "base"]), ("no_swivel", ["base_fixed"])):
        export_step(Compound(children=[world[n].moved(Location()) for n in common + extra]), os.path.join(OUT, f"assembly_{tag}.step"))

    flat = {"arm": Rot(90, 0, 0) * P["arm"], "jaw_left": P["jaw_l"], "jaw_right": P["jaw_r"], "spline_test": P["spline_test"]}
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
    meta = {"H0": H0, "PA": PA, "PB": PB, "THETA_PICK": THETA_PICK, "YAW_XY": YAW_XY, "PAD_MID": PAD_MID, "TIP_PT": TIP_PT,
            "PHI_RANGE": PHI_RANGE, "B": v6.B, "PAD_SKIN": v6.PAD_SKIN, "FING_SKIN": v6.FING_SKIN, "BOTTLE": 65.0,
            "pad_gap_table": [[round(p, 2), round(pad_gap(p), 2), round(tip_gap(p), 2)] for p in np.arange(PHI_RANGE[0], PHI_RANGE[1] + 0.01, 0.5)],
            "report": rep}
    with open(os.path.join(OUT, "report.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print(f"done in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
