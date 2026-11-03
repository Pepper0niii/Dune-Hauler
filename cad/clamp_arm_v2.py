#!/usr/bin/env python3
"""
Project Clamp v2 - three axes, parallel fingers, camera-readable squeeze sleeves.

Axes:   1. base swivel (yaw)  - RDS3225 in a fixed pedestal, 20T pinion -> 40T ring (2:1),
                                arm turns on an M8 axle in two 608ZZ bearings
        2. arm lift           - RDS3225 in the shoulder, parallelogram keeps the head level
        3. grip               - RDS3225 in the head, gear pair -> two four-bar parallel fingers
Sleeves: Siraya Tech Tenacious Flex Black (70A). A row of thin diamond cells behind a flat
         skin collapses under load; the skin's distance to the rigid spine edge (4 mm ticks
         engraved on the spine) is the squeeze a camera reads.
Print:   rigid parts in tough resin, sleeves in Tenacious Flex. Resin tolerances below.

    python clamp_arm_v2.py [out_dir]

Reuses the v1 arm, shoulder walls, head and cowl from clamp_arm.py (same folder).
"""
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm as v1  # noqa: E402
from build123d import Compound, Location, Plane, Pos, Rot, export_step, export_stl, mirror  # noqa: E402
from clamp_arm import (ARM_L, CHEEK_Y, FLANGE_DX, FLANGE_DY, GEAR_A, GEAR_M, GEAR_T, GEAR_Z,  # noqa: E402
                       HEAD_PX, PLATE_Y, S1, S2, SERVO_CX, SERVO_H, SERVO_L, SERVO_W, SHAFT_FROM_END,
                       FLANGE_Z, HORN_FACE, LineString, box, circ, cyl_y, cyl_z, head_origin, horn_holes_z,
                       hull, involute_gear, prism, rot_about_y, rot_about_z, sbox, servo_dummy, smooth,
                       unary_union, vol, xz_plate, yz_plate)

# ============================== RESIN TOLERANCES ==============================
v1.CLR = 0.2          # servo pockets etc.
v1.M3_FREE = 3.2
v1.M4_FREE = 4.2
v1.M4_TAP = 3.3       # tap M4 (resin threads cleanly with a hand tap)
M3_TAP = 2.5          # tap M3
BL = 0.12             # gear backlash per gear (resin is accurate)

# ============================== BASE SWIVEL ===================================
YAW_XY = (-14.0, 3.0)          # vertical yaw axis (world x, y)
YAW_M, PIN_Z, RING_Z = 1.5, 20, 40
YAW_CD = YAW_M * (PIN_Z + RING_Z) / 2            # 45 mm
PIN_XY = (YAW_XY[0] - YAW_CD, YAW_XY[1])
YAW_RATIO = RING_Z / PIN_Z
YAW_MAX = 67.0                 # +-, with a 270 deg servo (2:1 gives +-67)
FLOOR_Z = (-62.0, -56.0)       # shoulder floor (now the turntable disc)
RING_Z0 = -70.0                # gear layer -70 .. -62
HUB_TOP = -71.0
PED_FLOOR = (-123.0, -118.0)   # pedestal floor = car mounting face at z=-123
YAW_CASE_TOP = RING_Z0 - HORN_FACE          # yaw servo hangs shaft-up, horn face at gear bottom

# ============================== PARALLEL FINGERS ==============================
LC = 40.0                      # crank / idler length (four-bar)
V_IDL = (-14.0, -12.0)         # idler offset from crank (left side; right is mirrored)
PAD_IN = 8.0                   # free pad skin sits this far inboard of the crank-joint line
PAD_T = 10.0                   # free sleeve thickness (back + cells + skin)
PAD_X = (6.0, 46.0)            # pad span along finger, from crank joint
PAD_Z = (-40.1, -10.1)         # sleeve height band
BLADE_T = 6.0
GAP_MAX = 2 * (GEAR_A - PAD_IN) - 2 * LC * math.sin(math.radians(-60))
PHI_OPEN = -60.0
PHI_SHUT = math.degrees(math.asin((GEAR_A - PAD_IN) / LC))     # pads touch each other
CELL_A, CELL_T = 5.0, 0.9      # diamond half-length, wall thickness
FLEX_E = 8.0                   # MPa, Tenacious Flex 70A (TDS says ~10; calibrate!)
BOTTLE = 65.0


def phi_for_gap(g):
    return math.degrees(math.asin((2 * (GEAR_A - PAD_IN) - g) / (2 * LC)))


def gap_for_phi(phi):
    return 2 * (GEAR_A - PAD_IN) - 2 * LC * math.sin(math.radians(phi))


A_L, A_R = (0.0, -GEAR_A), (0.0, GEAR_A)
FA0 = (LC, -GEAR_A)                                   # left crank joint at phi = 0
FI0 = (LC + V_IDL[0], -GEAR_A + V_IDL[1])             # left idler joint at phi = 0
I_L = (V_IDL[0], -GEAR_A + V_IDL[1])                  # left idler pivot on the palm
Y_BLADE_IN = FA0[1] + PAD_IN - PAD_T                  # blade inner face (left), phi = 0
X_P0, X_P1 = FA0[0] + PAD_X[0], FA0[0] + PAD_X[1]     # pad x span at phi = 0
X_TIP = X_P1 + 2.0


# ============================== PARTS =========================================
def hornholes_top(cx, cy, z0, z1, cb=3.0):
    cut = cyl_z(cx, cy, v1.HORN_CENTER / 2, z0 - 1, z1 + 1)
    for i in range(v1.HORN_N):
        a = 2 * math.pi * i / v1.HORN_N + math.pi / 4
        x, y = cx + v1.HORN_PCD / 2 * math.cos(a), cy + v1.HORN_PCD / 2 * math.sin(a)
        cut = cut + cyl_z(x, y, v1.M3_FREE / 2, z0 - 1, z1 + 1) + cyl_z(x, y, 3.1, z1 - cb, z1 + 1)
    return cut


def make_base_turntable():
    fz0, fz1 = FLOOR_Z
    xr0, xr1 = -52.0, 24.0
    y0, y1 = PLATE_Y[0], CHEEK_Y[1]
    strut = lambda a, b, r=5.5: hull(circ(*a, r), circ(*b, r))  # noqa: E731
    plate = unary_union([
        smooth(sbox(-43, -18, 23, 18), 0, 10), circ(S2[0], S2[1], 10.5), sbox(xr0, fz0 + 1, xr1, fz0 + 6),
        strut((-37, -12), (-46, -57), 6.5), strut(S2, (-22, -14)), strut(S2, (15, -14)),
        strut(S2, (-30, -57), 5), strut(S2, (19, -57), 5)])
    keep = sbox(-200, fz0 + 0.5, 200, 200)            # nothing below the floor: the pinion runs there
    parts = [xz_plate(smooth(plate, 9, 1.5).intersection(keep), *PLATE_Y, fillet=1.0)]
    cheek = unary_union([circ(S2[0], S2[1], 10.5), sbox(xr0, fz0 + 1, xr1, fz0 + 6),
                         strut(S2, (-30, -57), 5.5), strut(S2, (19, -57), 5.5), strut(S2, (-46, -22), 5),
                         strut((-46, -22), (-47, -57), 5.5)])
    parts.append(xz_plate(smooth(cheek, 9, 1.5).intersection(keep), *CHEEK_Y, fillet=1.0))
    rear = smooth(sbox(y0 + 0.5, fz0 + 1, y1 - 0.5, -16), 0, 3)
    rear = rear.difference(smooth(unary_union([sbox(y0 + 8, fz0 + 10, y1 - 8, -34),
                                               circ((y0 + y1) / 2, -34, (y1 - y0) / 2 - 8)]), 0, 4))
    parts.append(yz_plate(rear, xr0 + 0.5, xr0 + 6.5, fillet=1.0))
    floor = smooth(unary_union([smooth(sbox(xr0 - 2, y0 - 2, xr1 + 2, y1 + 2), 0, 6), circ(*YAW_XY, 32)]), 8, 2)
    floor = floor.difference(smooth(sbox(-40, 13, -4, 22), 0, 4)).intersection(sbox(-200, -200, 200, y1))
    parts.append(prism(floor.simplify(0.02), fz0, fz1, spline=False))
    parts.append(cyl_y(S2[0], S2[1], 6.5, y0 + 0.5, y1 - 0.5))
    ring = prism(involute_gear(YAW_M, RING_Z, *YAW_XY, 90.0, backlash=BL), RING_Z0, fz0 + 0.5, spline=False)
    parts += [ring, cyl_z(*YAW_XY, 5.8, HUB_TOP - 0.5, RING_Z0 + 0.5)]
    base = parts[0]
    for p in parts[1:]:
        base = base + p
    sx0 = -(SERVO_L - SHAFT_FROM_END) - v1.CLR
    base = base - box(sx0, SHAFT_FROM_END + v1.CLR, y0 - 1, y0 + 6, -SERVO_W / 2 - v1.CLR, SERVO_W / 2 + v1.CLR)
    for dx in (-FLANGE_DX / 2, FLANGE_DX / 2):
        for dz in (-FLANGE_DY / 2, FLANGE_DY / 2):
            base = base - cyl_y(SERVO_CX + dx, dz, v1.M3_FREE / 2, y0 - 1, y0 + 6)
    base = base - cyl_y(S2[0], S2[1], v1.M4_TAP / 2, y0 - 1, y1 + 1)
    base = base - cyl_z(*YAW_XY, 4.15, HUB_TOP - 2, fz1 + 1)        # M8 axle
    return base


def yaw_servo_loc():
    return Plane(origin=(PIN_XY[0], PIN_XY[1], YAW_CASE_TOP), x_dir=(0, 1, 0), z_dir=(0, 0, 1)).location


def make_pedestal():
    z0, z1 = PED_FLOOR
    yx, yy = YAW_XY
    px, py = PIN_XY
    deck_z = (YAW_CASE_TOP - SERVO_H + FLANGE_Z - 5.0, YAW_CASE_TOP - SERVO_H + FLANGE_Z)
    floor = smooth(hull(circ(yx, yy, 30), sbox(-86, -46, -38, 32)), 0, 8).difference(circ(yx, yy, 12.6))
    pod_out = smooth(sbox(px - 15, py - 38, px + 15, py + 22), 0, 8)
    pod = pod_out.difference(pod_out.buffer(-3.0))
    deck = smooth(unary_union([pod_out, hull(sbox(px, py - 13, px + 8, py + 13), circ(yx, yy, 16))]), 8, 2)
    parts = [prism(floor, z0, z1, fillet=1.0), prism(pod, z1 - 0.5, deck_z[0] + 0.5, fillet=0),
             prism(deck, *deck_z, fillet=1.0), cyl_z(yx, yy, 16.0, z1 - 0.5, HUB_TOP)]
    # struts hub -> floor for stiffness
    for ang in (35, -35, 180):
        a = math.radians(ang)
        tip = (yx + 26 * math.cos(a), yy + 26 * math.sin(a))
        web = hull(circ(yx, yy, 3), circ(*tip, 2.2)).buffer(1.6)
        parts.append(prism(web, z1 - 0.5, -86.0, fillet=0))
    ped = parts[0]
    for p in parts[1:]:
        ped = ped + p
    c = v1.CLR
    ped = ped - box(px - SERVO_W / 2 - c, px + SERVO_W / 2 + c, py - (SERVO_L - SHAFT_FROM_END) - c,
                    py + SHAFT_FROM_END + c, deck_z[0] - 1, deck_z[1] + 1)
    for dl in (-FLANGE_DX / 2, FLANGE_DX / 2):
        for dw in (-FLANGE_DY / 2, FLANGE_DY / 2):
            ped = ped - cyl_z(px + dw, py + SERVO_CX + dl, v1.M3_FREE / 2, deck_z[0] - 1, deck_z[1] + 1)
    # 608ZZ bearing bore: pocket / shoulder / pocket / nut access
    ped = (ped - cyl_z(yx, yy, 11.025, HUB_TOP - 7.5, HUB_TOP + 1) - cyl_z(yx, yy, 9.25, -96.6, HUB_TOP - 7.4)
           - cyl_z(yx, yy, 11.025, -103.5, -96.5) - cyl_z(yx, yy, 12.6, z0 - 1, -103.4))
    # cable exit + windows in the pod
    ped = ped - box(px + 10, px + 20, py - 6, py + 6, z1 + 2, z1 + 12)
    for yw in (py - 20, py + 4):
        ped = ped - box(px - 20, px - 10, yw - 6, yw + 6, z1 + 4, deck_z[0] - 4)
    for x, y in ((-80, -40), (-80, 26), (5, -17), (5, 23)):          # 4x M4 to the car
        ped = ped - cyl_z(x, y, 2.1, z0 - 1, z1 + 1)
    return ped


def make_pinion():
    g = prism(involute_gear(YAW_M, PIN_Z, *PIN_XY, 90.0 + 180.0 / PIN_Z, backlash=BL), RING_Z0, -62.5, spline=False)
    return g - hornholes_top(*PIN_XY, RING_Z0, -62.5, cb=3.0)


def make_spacer():
    return cyl_z(*YAW_XY, 5.75, -96.5, HUB_TOP - 7.5) - cyl_z(*YAW_XY, 4.15, -97, HUB_TOP - 7)


def make_head_v2():
    head = v1.make_head()
    st = lambda a, b, r=5.5: hull(circ(*a, r), circ(*b, r))  # noqa: E731
    iy = abs(I_L[1])
    palm = unary_union([sbox(-56, -30.5, -44, 30.5), st((I_L[0], -iy), (-46, -24), 6.5),
                        st((I_L[0], iy), (-46, 24), 6.5), st((0, GEAR_A), (-46, 8), 6.0),
                        st((I_L[0], -iy), (0, GEAR_A), 4.5), circ(0, GEAR_A, 7.0)])
    palm = smooth(palm, 8, 1.5)
    head = head + prism(palm, -19.0, -13.0, fillet=1.0) + cyl_z(0, GEAR_A, 4.0, -13.5, -0.3)   # gear-B standoff
    head = head - cyl_z(0, GEAR_A, v1.M4_FREE / 2, -20, 1)
    for s in (-1, 1):
        head = head - cyl_z(I_L[0], s * iy, M3_TAP / 2, -20, -12)
    return head


def _crank(side):
    a, f = (0.0, side * GEAR_A), (LC, side * GEAR_A)
    arm = hull(circ(*a, 9.0), circ(*f, 5.5))
    arm = arm.difference(hull(circ(21, side * GEAR_A, 2.4), circ(31, side * GEAR_A, 2.0)))
    return smooth(arm, 0, 1.0)


def make_gear_cranks():
    ga = prism(involute_gear(GEAR_M, GEAR_Z, *A_L, 90.0, backlash=BL), 0, GEAR_T, spline=False)
    gb = prism(involute_gear(GEAR_M, GEAR_Z, *A_R, 90.0, backlash=BL), 0, GEAR_T, spline=False)
    ga = ga + prism(_crank(-1), 0, GEAR_T, fillet=0.6)
    gb = gb + prism(_crank(1), 0, GEAR_T, fillet=0.6)
    ga = ga - horn_holes_z(*A_L, 0, GEAR_T, cb_depth=3.0) - cyl_z(LC, -GEAR_A, v1.M3_FREE / 2, -1, GEAR_T + 1)
    gb = gb - cyl_z(*A_R, v1.M4_FREE / 2, -1, GEAR_T + 1) - cyl_z(LC, GEAR_A, v1.M3_FREE / 2, -1, GEAR_T + 1)
    return ga, gb


def make_idler():
    p = smooth(hull(circ(*I_L, 5.0), circ(*FI0, 5.0)).difference(
        hull(circ(I_L[0] + 12, I_L[1], 1.8), circ(FI0[0] - 12, FI0[1], 1.8))), 0, 0.8)
    s = prism(p, -12.5, -6.0, fillet=0.6)
    return s - cyl_z(*I_L, v1.M3_FREE / 2, -13, -5) - cyl_z(*FI0, M3_TAP / 2, -13, -5)


def make_finger_left():
    yb = Y_BLADE_IN
    tab = smooth(hull(circ(*FI0, 5.5), circ(*FA0, 5.5), sbox(FA0[0] + 2, yb - 9, FA0[0] + 16, yb)), 0, 1.5)
    f = prism(tab, -5.5, -0.5, fillet=0.8)
    x0, x1 = FA0[0] + 2, X_TIP
    f = f + xz_plate(smooth(sbox(x0, -10.0, x1, -0.5), 0, 3), yb - 9, yb + 3, fillet=0.8)       # spine
    f = f + xz_plate(smooth(sbox(x0, -43.0, x1, -9.0), 0, 3), yb - BLADE_T, yb, fillet=0.8)     # blade
    f = f + xz_plate(smooth(sbox(x0, -43.0, x1, PAD_Z[0] - 0.1), 0, 1), yb - 9, yb + 3, fillet=0.5)
    f = f - cyl_z(*FA0, M3_TAP / 2, -6.5, 0.5) - cyl_z(*FI0, v1.M3_FREE / 2, -6.5, 0.5)
    for k in range(11):                                                # gauge ticks, 4 mm pitch
        xt = X_P0 + 4 * k
        long_ = k % 5 == 0
        f = f - box(xt - 0.3, xt + 0.3, yb - (4 if long_ else 0), yb + 3.1, -1.1, 0)
    f = f - box(X_P1 - 7, X_P1 - 4.6, yb - BLADE_T - 0.1, yb - BLADE_T + 1.0, PAD_Z[0] - 0.2, PAD_Z[1] + 0.2)
    return f


def make_sleeve_left():
    yb = Y_BLADE_IN
    W = lambda w: yb + w  # noqa: E731
    xa, xb, xc = X_P0, X_TIP + 0.2, X_TIP + 1.6
    wb, wm, wt = 1.45, 1.45 + (PAD_T - 2.9) / 2, PAD_T - 1.4
    parts = [sbox(xa, W(0.05), xc, W(wb)), sbox(xa, W(wt), xc, W(PAD_T)),
             sbox(xb, W(-BLADE_T - 1.45), xc, W(PAD_T)),
             sbox(X_P1 - 8, W(-BLADE_T - 1.45), xc, W(-BLADE_T - 0.05)),
             sbox(X_P1 - 6.9, W(-BLADE_T - 0.05), X_P1 - 4.7, W(-BLADE_T + 0.9))]
    n = int((X_P1 - X_P0) / (2 * CELL_A))
    for i in range(n):
        uc = X_P0 + CELL_A * (2 * i + 1)
        for w0 in (wb, wt):
            for du in (-CELL_A, CELL_A):
                parts.append(LineString([(uc, W(w0)), (uc + du, W(wm))]).buffer(CELL_T / 2, quad_segs=8))
    prof = smooth(unary_union(parts), concave=0.4, convex=0)
    return prism(prof, *PAD_Z, spline=False)


def make_horn_test():
    return v1.make_horn_test()


# ============================== POSES =========================================
def grip_pose(P, phi):
    """Located gripper parts (head frame) at crank angle phi."""
    p = math.radians(phi)
    dx, dy = LC * math.cos(p) - LC, LC * math.sin(p)
    return {
        "gear_a": rot_about_z(*A_L, phi) * P["gear_a"], "gear_b": rot_about_z(*A_R, -phi) * P["gear_b"],
        "idler_l": rot_about_z(*I_L, phi) * P["idler_l"], "idler_r": rot_about_z(I_L[0], -I_L[1], -phi) * P["idler_r"],
        "finger_l": Pos(dx, dy, 0) * P["finger_l"], "finger_r": Pos(dx, -dy, 0) * P["finger_r"],
        "sleeve_l": Pos(dx, dy, 0) * P["sleeve_l"], "sleeve_r": Pos(dx, -dy, 0) * P["sleeve_r"],
    }


def bottle_x(phi):
    return LC * math.cos(math.radians(phi)) + (PAD_X[0] + PAD_X[1]) / 2


def run_checks(P):
    rep = {"grip": [], "arm": [], "yaw": []}
    lift_srv = v1.lift_servo_loc() * P["servo"]
    grip_srv = v1.grip_servo_loc() * P["servo"]
    yaw_srv = yaw_servo_loc() * P["servo"]
    head_fixed = {"head": P["head"], "cowl": P["cowl"], "grip_servo": grip_srv}
    phi_b = phi_for_gap(BOTTLE)
    for phi in (PHI_OPEN, phi_b, 0.0, PHI_SHUT):
        g = {**head_fixed, **grip_pose(P, phi)}
        if abs(phi - phi_b) < 1e-6:
            g["bottle"] = cyl_z(bottle_x(phi), 0, BOTTLE / 2 - 0.3, -150, 70)
        names = list(g)
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                a, b = names[i], names[j]
                if {a, b} <= set(head_fixed):
                    continue
                rep["grip"].append({"phi": round(phi, 1), "a": a, "b": b, "mm3": round(vol(g[a], g[b]), 2)})
    gp0 = grip_pose(P, 0.0)
    head_all = {**head_fixed, **gp0}
    for th in (v1.ARM_MIN, 0.0, v1.ARM_MAX):
        main = rot_about_y(*S1, th) * P["main_link"]
        foll = rot_about_y(*S2, th) * P["follower_link"]
        hd = {n: Pos(*head_origin(th)) * s for n, s in head_all.items()}
        pairs = [("base", P["base"], "main_link", main), ("base", P["base"], "follower_link", foll),
                 ("base", P["base"], "lift_servo", lift_srv), ("main_link", main, "follower_link", foll)]
        for n, s in hd.items():
            pairs += [("main_link", main, n, s), ("follower_link", foll, n, s), ("base", P["base"], n, s)]
        for na, a, nb, b in pairs:
            rep["arm"].append({"theta": th, "a": na, "b": nb, "mm3": round(vol(a, b), 2)})
        for yaw in (-YAW_MAX, 0.0, YAW_MAX):
            R = rot_about_z(*YAW_XY, yaw)
            pin = rot_about_z(*PIN_XY, -yaw * YAW_RATIO) * P["pinion"]
            rot = {"base": P["base"], "lift_servo": lift_srv, "main_link": main, "follower_link": foll,
                   "head": hd["head"], "finger_l": hd["finger_l"], "finger_r": hd["finger_r"]}
            fixed = {"pedestal": P["pedestal"], "yaw_servo": yaw_srv, "pinion": pin}
            for fn, fs in fixed.items():
                for rn, rs in rot.items():
                    if th != 0.0 and rn in ("base", "lift_servo"):
                        continue
                    rep["yaw"].append({"theta": th, "yaw": yaw, "a": fn, "b": rn, "mm3": round(vol(fs, R * rs), 2)})
            if th == 0.0:
                rep["yaw"].append({"theta": th, "yaw": yaw, "a": "pinion", "b": "pedestal",
                                   "mm3": round(vol(pin, P["pedestal"]), 2)})
    return rep


# ============================== MAIN ==========================================
def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "out_v2")
    for d in ("stl", "viewer"):
        os.makedirs(os.path.join(out, d), exist_ok=True)
    t0 = time.time()
    P = {}
    builders = (("servo", servo_dummy), ("base", make_base_turntable), ("pedestal", make_pedestal),
                ("pinion", make_pinion), ("spacer", make_spacer), ("main_link", v1.make_main_link),
                ("follower_link", v1.make_follower_link), ("head", make_head_v2), ("cowl", v1.make_cowl),
                ("idler_l", make_idler), ("finger_l", make_finger_left), ("sleeve_l", make_sleeve_left),
                ("horn_test", make_horn_test))
    for name, fn in builders:
        P[name] = fn()
        print(f"built {name:14s} vol={P[name].volume/1000:6.1f} cm3  valid={P[name].is_valid}  t={time.time()-t0:5.1f}s")
    P["gear_a"], P["gear_b"] = make_gear_cranks()
    P["idler_r"] = mirror(P["idler_l"], about=Plane.XZ)
    P["finger_r"] = mirror(P["finger_l"], about=Plane.XZ)
    P["sleeve_r"] = mirror(P["sleeve_l"], about=Plane.XZ)
    print(f"built gears/mirrors  t={time.time()-t0:5.1f}s")

    rep = run_checks(P)
    allc = rep["grip"] + rep["arm"] + rep["yaw"]
    bad = [r for r in allc if not (r["mm3"] < 1.0)]
    rep["collisions"] = bad
    print(f"checks: {len(allc)} pairs, {len(bad)} with overlap >1 mm3  t={time.time()-t0:5.1f}s")
    for r in bad:
        print("   OVERLAP", r)

    # ---- numbers ----
    rho, rho_flex = 1.15e-3, 1.10e-3
    mass = {k: round(P[k].volume * (rho_flex if k.startswith("sleeve") else rho), 1)
            for k in ("base", "pedestal", "pinion", "main_link", "follower_link", "head", "cowl",
                      "gear_a", "gear_b", "idler_l", "finger_l", "sleeve_l")}
    head_g = (mass["head"] + mass["cowl"] + mass["gear_a"] + mass["gear_b"] + 2 * mass["idler_l"]
              + 2 * mass["finger_l"] + 2 * mass["sleeve_l"] + 60)
    arm_cm = (ARM_L - HEAD_PX) / 10
    bx = bottle_x(phi_for_gap(BOTTLE))
    torque = (head_g * (arm_cm + 0.5) + 560 * (arm_cm + bx / 10)
              + (mass["main_link"] + mass["follower_link"]) * ARM_L / 20) / 1000
    # pad stiffness: diamond row, two inclined fixed-guided struts per V, 2 V's in series per cell
    hp = PAD_Z[1] - PAD_Z[0]
    wv = (PAD_T - 2.9) / 2
    l = math.hypot(CELL_A, wv)
    c2 = (CELL_A / l) ** 2
    inertia = hp * CELL_T ** 3 / 12
    n_cells = int((X_P1 - X_P0) / (2 * CELL_A))
    k_pad = n_cells / (c2 * l ** 3 / (12 * FLEX_E * inertia))
    travel = 2 * wv - 2 * CELL_T
    rep.update({
        "mass_g": mass, "head_group_g": round(head_g),
        "lift_torque_kgcm_500ml": round(torque, 1),
        "gap_open_mm": round(GAP_MAX, 1), "phi_open": PHI_OPEN, "phi_shut": round(PHI_SHUT, 2),
        "phi_bottle65": round(phi_for_gap(BOTTLE), 2), "bottle_x_head": round(bx, 1),
        "pad_k_N_per_mm_est": round(k_pad, 1), "pad_travel_mm": round(travel, 1),
        "pad_free_gap_to_spine_mm": round(PAD_T - 3.0, 1),
        "yaw_range_deg": YAW_MAX, "yaw_ratio": YAW_RATIO,
    })
    print(f"gap open {GAP_MAX:.1f} mm | phi open/65mm/shut {PHI_OPEN}/{phi_for_gap(BOTTLE):.1f}/{PHI_SHUT:.1f} | "
          f"pad k~{k_pad:.1f} N/mm over {travel:.1f} mm | lift torque {torque:.1f} kg*cm | head {head_g:.0f} g")

    # ---- exports ----
    lift_srv = v1.lift_servo_loc() * P["servo"]
    grip_srv = v1.grip_servo_loc() * P["servo"]
    h0 = Pos(*head_origin(0))
    world = {"pedestal": P["pedestal"], "yaw_servo": yaw_servo_loc() * P["servo"], "pinion": P["pinion"],
             "base": P["base"], "lift_servo": lift_srv, "main_link": P["main_link"],
             "follower_link": P["follower_link"], "head": h0 * P["head"], "cowl": h0 * P["cowl"],
             "grip_servo": h0 * grip_srv}
    for n in ("gear_a", "gear_b", "idler_l", "idler_r", "finger_l", "finger_r", "sleeve_l", "sleeve_r"):
        world[n] = h0 * P[n]
    for n, s in world.items():
        export_stl(s, os.path.join(out, "viewer", f"{n}.stl"), tolerance=0.06, angular_tolerance=0.25)
    export_step(Compound(children=[s.moved(Location()) for s in world.values()]),
                os.path.join(out, "clamp_arm_v2_assembly.step"))
    printable = {
        "pedestal": (P["pedestal"], None), "yaw_pinion": (P["pinion"], Rot(180, 0, 0)),
        "yaw_spacer": (P["spacer"], None), "base_turntable": (P["base"], None),
        "main_link": (P["main_link"], Rot(-90, 0, 0)), "follower_link": (P["follower_link"], Rot(-90, 0, 0)),
        "gripper_head": (P["head"], Rot(180, 0, 0)), "servo_cowl": (P["cowl"], Rot(180, 0, 0)),
        "gear_A_crank": (P["gear_a"], None), "gear_B_crank": (P["gear_b"], None),
        "idler_link_x2": (P["idler_l"], None), "finger_left": (P["finger_l"], None),
        "finger_right": (P["finger_r"], None), "FLEX_sleeve_left": (P["sleeve_l"], None),
        "FLEX_sleeve_right": (P["sleeve_r"], None), "horn_test_disc": (P["horn_test"], None),
    }
    sizes = {}
    for n, (s, r) in printable.items():
        export_stl(r * s if r else s, os.path.join(out, "stl", f"{n}.stl"), tolerance=0.015, angular_tolerance=0.1)
        try:
            export_step(s.moved(Location()), os.path.join(out, "stl", f"{n}.step"))
        except RuntimeError as e:
            print("   [warn] step", n, e)
        bb = s.bounding_box()
        sizes[n] = [round(bb.size.X), round(bb.size.Y), round(bb.size.Z)]
    rep["part_size_mm"] = sizes
    meta = {"ARM_L": ARM_L, "HEAD_PX": HEAD_PX, "HEAD_G1Z": v1.HEAD_G1Z, "S2": S2, "GEAR_A": GEAR_A,
            "YAW_XY": YAW_XY, "PIN_XY": PIN_XY, "YAW_RATIO": YAW_RATIO, "YAW_MAX": YAW_MAX,
            "LC": LC, "I_L": I_L, "PAD_IN": PAD_IN, "PAD_T": PAD_T, "Y_BLADE_IN": Y_BLADE_IN,
            "PHI_OPEN": PHI_OPEN, "PHI_SHUT": PHI_SHUT, "PAD_X": PAD_X, "BOTTLE": BOTTLE,
            "ARM_MIN": v1.ARM_MIN, "ARM_MAX": v1.ARM_MAX, "head_origin_0": head_origin(0),
            "PED_FLOOR_Z": PED_FLOOR[0], "report": rep}
    with open(os.path.join(out, "report.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print(f"done in {time.time()-t0:.1f}s -> {os.path.abspath(out)}")


if __name__ == "__main__":
    main()
