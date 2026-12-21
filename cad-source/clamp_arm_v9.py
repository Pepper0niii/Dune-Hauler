#!/usr/bin/env python3
"""
Project Clamp v9 - no bolts, nuts, rods or bearings: printed snap-fit male/female joints.

Every pivot is a slotted printed pin with a barb (male) that squeezes through a plain hole (female)
and springs open behind it; joints still rotate.
  * arm pivots G1, G2, S2      : 5 mm snap pins on the head / shoulder cheeks (were M4 bolts)
  * finger four-bar (4 joints) : 4 mm snap pins on the jaws and the palm (were M3 bolts)
  * gear B axle                : 6 mm snap pin hanging from the head column (was an M4x40 bolt)
  * swivel (design A)          : 16 mm slotted snap post under the turntable in a plain bore in the
                                 pedestal (was an M8 bolt + two 608 bearings + spacer)
  * servo outputs              : printed 25T spline hubs on the main link, gear A and the pinion,
                                 held by the servo's own centre screw (were metal horns + 12 M3 screws)
  * servo cowl                 : press-fits into a groove in the deck (was tape)
Non-printed parts left: the servos and the screws in their box (centre screws, ear screws into
printed pilot holes), plus whatever mounts the base to the car.

    python clamp_arm_v9.py       # writes out_v9/ and print_kit/with_swivel, print_kit/no_swivel
"""
import json
import math
import os
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm as v1  # noqa: E402
import clamp_arm_v2 as v2  # noqa: E402
import clamp_arm_v4 as v4  # noqa: E402
import clamp_arm_v6 as v6  # noqa: E402
import clamp_arm_v7 as v7  # noqa: E402
import clamp_arm_v8 as v8  # noqa: E402
import lattice_fe as fe  # noqa: E402
from build123d import Align, Box, Compound, Cone, Cylinder, Location, Plane, Pos, Rot, export_step, export_stl, mirror  # noqa: E402
from clamp_arm import (ARM_L, FLANGE_DX, FLANGE_DY, FLANGE_L, FLANGE_T, FLANGE_Z, GEAR_A, GEAR_T, HEAD_PX, S1, S2,  # noqa: E402
                       SERVO_CX, SERVO_H, SERVO_L, SERVO_W, SHAFT_FROM_END, box, circ, cyl_y, cyl_z, head_origin, hull,
                       prism, smooth, vol)
from shapely.geometry import Polygon  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "out_v9")

# ---- servo output spline (DSServo 25T) - VERIFY with spline_test.stl ----
SPLINE_N, SPLINE_OD, SPLINE_ROOT = 25, 5.90, 5.35
SPLINE_START, SPLINE_END = 1.0, 5.0      # spline span measured from the case top
SPLINE_CLR = 0.05
HUB_R = 6.5
HUB_FACE = SPLINE_START + 0.5            # hub boss stops 0.5 mm short of the servo's own boss
SCREW_D, SCREW_HEAD_D = 3.2, 6.2         # servo centre screw (M3)
EAR_PILOT = 2.5                          # ear screws (from the servo box) self-tap into this

# ---- snap pins ----
CLR = 0.2                                # hole = pin + 0.2 (rotating fit)


# ============================== GEOMETRY HELPERS ==============================
def _plane(origin, axis):
    ax = tuple(float(a) for a in axis)
    xd = (1.0, 0.0, 0.0) if abs(ax[0]) < 0.9 else (0.0, 1.0, 0.0)
    return Plane(origin=origin, x_dir=xd, z_dir=ax)


def snap_pin(origin, axis, female_t, d, gap=0.5, barb=0.35, barb_len=1.5, slot_w=None, collar_d=None):
    """Male snap pin rooted at `origin`, pointing along `axis`, through a part of thickness female_t
    that sits `gap` away. Tines (slot) span the hole + barb; the barb's flat face catches behind the hole."""
    slot_w = slot_w or (1.0 if d <= 4.5 else 1.2)
    s = gap + female_t + CLR                                   # catch face position
    a = Align.CENTER, Align.CENTER, Align.MIN
    pin = Cylinder(d / 2, s, align=a)
    if collar_d:
        pin = pin + Cylinder(collar_d / 2, gap, align=a)
    pin = pin + Pos(0, 0, s) * Cone(d / 2 + barb, d / 2 - 0.25, barb_len, align=a)
    slot_len = female_t + barb_len + 0.2
    pin = pin - Pos(0, 0, s + barb_len - slot_len) * Box(slot_w, d + 2, slot_len + 1, align=a)
    return _plane(origin, axis).location * pin


def snap_post(origin, axis, length, od=16.0, idia=10.0, barb=0.6, barb_len=1.8, slot_w=1.5, slot_len=13.0):
    """Hollow 4-finger snap post (swivel). Catch face at `length` from the root."""
    a = Align.CENTER, Align.CENTER, Align.MIN
    p = Cylinder(od / 2, length, align=a) + Pos(0, 0, length) * Cone(od / 2 + barb, od / 2 - 0.4, barb_len, align=a)
    p = p - Pos(0, 0, 2.0) * Cylinder(idia / 2, length + barb_len, align=a)
    for rot in (0, 90):
        p = p - Rot(0, 0, rot) * Pos(0, 0, length + barb_len - slot_len) * Box(slot_w, od + 4, slot_len + 1, align=a)
    return _plane(origin, axis).location * p


def spline_socket(origin, axis, depth, clr=SPLINE_CLR):
    """25T female spline (cut tool) starting at `origin`, going `depth` along `axis`."""
    ro, ri = SPLINE_OD / 2 + clr, SPLINE_ROOT / 2 + clr
    pts = []
    for k in range(2 * SPLINE_N):
        r = ro if k % 2 == 0 else ri
        t = math.pi * k / SPLINE_N
        pts.append((r * math.cos(t), r * math.sin(t)))
    return _plane(origin, axis).location * prism(Polygon(pts), 0, depth, spline=False)


def spline_hub(part, horn_face_pt, toward_servo, case_top_pt, screw_dir):
    """Fill the old horn screw pattern, add a hub boss reaching the servo spline, cut socket + screw."""
    hx, hy, hz = horn_face_pt
    tx, ty, tz = toward_servo
    span = v1.HORN_FACE - HUB_FACE                                         # boss length (5.5 mm)
    boss_face = (hx + tx * span, hy + ty * span, hz + tz * span)
    part = part + _plane(horn_face_pt, toward_servo).location * Cylinder(9.5, 0.01, align=(Align.CENTER, Align.CENTER, Align.MIN))
    part = part + _plane((hx - tx * 0.01, hy - ty * 0.01, hz - tz * 0.01), toward_servo).location * Cylinder(
        HUB_R, span + 0.01, align=(Align.CENTER, Align.CENTER, Align.MIN))
    back = (-tx, -ty, -tz)
    part = part - spline_socket((boss_face[0] + tx * 0.1, boss_face[1] + ty * 0.1, boss_face[2] + tz * 0.1), back,
                                (SPLINE_END - HUB_FACE) + 0.6 + 0.1)
    part = part - _plane((boss_face[0] + tx, boss_face[1] + ty, boss_face[2] + tz), back).location * Cylinder(
        SCREW_D / 2, 40, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return part


def fill_cyl_z(part, x, y, r, z0, z1):
    return part + cyl_z(x, y, r, z0, z1)


def servo_dummy_v9():
    """RDS3225 without a horn: case, ears, 1 mm boss, spline (root radius)."""
    x0 = -(SERVO_L - SHAFT_FROM_END)
    body = box(x0, SHAFT_FROM_END, -SERVO_W / 2, SERVO_W / 2, -SERVO_H, 0)
    cx = x0 + SERVO_L / 2
    fz = -SERVO_H + FLANGE_Z
    fl = box(cx - FLANGE_L / 2, cx + FLANGE_L / 2, -SERVO_W / 2, SERVO_W / 2, fz, fz + FLANGE_T)
    for sx in (-1, 1):
        for sy in (-1, 1):
            fl = fl - cyl_z(cx + sx * FLANGE_DX / 2, sy * FLANGE_DY / 2, 2.2, fz - 1, fz + 4)
    return body + fl + cyl_z(0, 0, 6.5, 0, SPLINE_START) + cyl_z(0, 0, SPLINE_ROOT / 2 - 0.02, SPLINE_START, SPLINE_END)


# ============================== PART MODIFIERS ================================
def ear_pilots_y(part, y0, y1):
    for dx in (-FLANGE_DX / 2, FLANGE_DX / 2):
        for dz in (-FLANGE_DY / 2, FLANGE_DY / 2):
            part = part + cyl_y(SERVO_CX + dx, dz, 1.75, y0, y1)
            part = part - cyl_y(SERVO_CX + dx, dz, EAR_PILOT / 2, y0 - 1, y1 + 1)
    return part


def make_base_v9(kind):
    base = v2.make_base_turntable() if kind == "turntable" else v1.make_base()
    y0 = v1.PLATE_Y[0]
    base = ear_pilots_y(base, y0, y0 + 5)
    base = base + snap_pin((S2[0], v1.CHEEK_Y[1], S2[1]), (0, 1, 0), 6.0, 5.0, gap=1.0, collar_d=8.0)
    if kind == "turntable":
        yx, yy = v2.YAW_XY
        base = base + cyl_z(yx, yy, 4.4, -70.0, v2.FLOOR_Z[1])                   # fill the old M8 bore
        base = base - cyl_z(yx, yy, 6.2, -72.0, -70.0)                           # old bearing boss
        base = base + snap_post((yx, yy, -70.0), (0, 0, -1), 20.2)
    return base


def make_pedestal_v9():
    p = v2.make_pedestal()
    yx, yy = v2.YAW_XY
    px, py = v2.PIN_XY
    p = p + cyl_z(yx, yy, 16.0, -103.4, -70.0)                                 # fill bearing bores, hub top at -70
    p = p - cyl_z(yx, yy, 8.15, -90.0, -69.0)                                  # plain bearing bore for the post
    p = p - cyl_z(yx, yy, 10.5, -104.0, -90.0)                                 # barb cavity, open to the floor hole
    deck_z = (v2.YAW_CASE_TOP - SERVO_H + FLANGE_Z - 5.0, v2.YAW_CASE_TOP - SERVO_H + FLANGE_Z)
    for dl in (-FLANGE_DX / 2, FLANGE_DX / 2):
        for dw in (-FLANGE_DY / 2, FLANGE_DY / 2):
            x, y = px + dw, py + SERVO_CX + dl
            p = p + cyl_z(x, y, 1.75, deck_z[0], deck_z[1]) - cyl_z(x, y, EAR_PILOT / 2, deck_z[0] - 1, deck_z[1] + 1)
    return p


def make_pinion_v9():
    p = v2.make_pinion()
    px, py = v2.PIN_XY
    return spline_hub(p, (px, py, -70.0), (0, 0, -1), None, None)


def make_main_link_v9():
    m = v1.make_main_link()
    m = m + cyl_y(0, 0, 9.5, v1.MAIN_Y[0], v1.MAIN_Y[1])                      # fill horn pattern
    m = spline_hub(m, (0, v1.MAIN_Y[1], 0), (0, 1, 0), None, None)
    m = m - cyl_y(0, 0, SCREW_HEAD_D / 2, v1.MAIN_Y[0] - 1, v1.MAIN_Y[0] + 3)  # centre-screw counterbore
    m = m - cyl_y(ARM_L, 0, (5.0 + CLR) / 2, v1.MAIN_Y[0] - 1, v1.MAIN_Y[1] + 1)
    return m


def make_follower_v9():
    f = v1.make_follower_link()
    for x in (0, ARM_L):
        f = f - cyl_y(x, S2[1], (5.0 + CLR) / 2, v1.FOLL_Y[0] - 1, v1.FOLL_Y[1] + 1)
    return f


def make_gears_v9():
    ga, gb = v2.make_gear_cranks()
    ga = ga + cyl_z(0, -GEAR_A, 9.5, 0, GEAR_T)
    ga = spline_hub(ga, (0, -GEAR_A, GEAR_T), (0, 0, 1), None, None)
    ga = ga - cyl_z(0, -GEAR_A, SCREW_HEAD_D / 2, -1, 3.0)
    ga = ga - cyl_z(v2.LC, -GEAR_A, (4.0 + CLR) / 2, -1, GEAR_T + 1)
    gb = gb - cyl_z(0, GEAR_A, (6.0 + CLR) / 2, -1, GEAR_T + 1)
    gb = gb - cyl_z(v2.LC, GEAR_A, (4.0 + CLR) / 2, -1, GEAR_T + 1)
    return ga, gb


def make_idler_v9():
    i = v2.make_idler()
    for x, y in (v2.I_L, v2.FI0):
        i = i - cyl_z(x, y, (4.0 + CLR) / 2, -13, -5)
    return i


def make_jaw_v9():
    j = v6.make_jaw_left()
    for x, y in (v2.FA0, v2.FI0):
        j = j + cyl_z(x, y, 1.9, -5.5, -0.5)
    j = j + snap_pin((v2.FA0[0], v2.FA0[1], -0.5), (0, 0, 1), GEAR_T, 4.0, gap=0.5)        # up through the crank
    j = j + snap_pin((v2.FI0[0], v2.FI0[1], -5.5), (0, 0, -1), 6.5, 4.0, gap=0.5)          # down through the idler
    return j


COWL_INNER = hull(circ(-30, -GEAR_A, 12), circ(9.5, -GEAR_A, 11))


def make_head_v9():
    h = v2.make_head_v2()
    h = h - cyl_z(0, GEAR_A, 4.2, -12.9, -0.2)                                  # gear-B standoff gone
    h = h + cyl_z(0, GEAR_A, 2.3, -19.0, -13.0) + cyl_z(0, GEAR_A, 2.0, GEAR_T, v1.DECK_Z1)
    h = h + snap_pin((0, GEAR_A, GEAR_T + 0.5), (0, 0, -1), GEAR_T, 6.0, gap=0.5)          # gear-B axle
    for s in (-1, 1):
        h = h + cyl_z(v2.I_L[0], s * abs(v2.I_L[1]), 1.6, -19.0, -13.0)
        h = h + snap_pin((v2.I_L[0], s * abs(v2.I_L[1]), -13.0), (0, 0, 1), 6.5, 4.0, gap=0.5)
    h = h + snap_pin((HEAD_PX, -v1.CHEEK_Y[1], v1.G1[1]), (0, -1, 0), 7.0, 5.0, gap=1.0, collar_d=8.0)
    h = h + snap_pin((HEAD_PX, v1.CHEEK_Y[1], v1.G2[1]), (0, 1, 0), 6.0, 5.0, gap=1.0, collar_d=8.0)
    for dx in (-FLANGE_DX / 2, FLANGE_DX / 2):
        for dy in (-FLANGE_DY / 2, FLANGE_DY / 2):
            x, y = SERVO_CX + dx, -GEAR_A + dy
            h = h + cyl_z(x, y, 1.75, v1.DECK_Z0, v1.DECK_Z1) - cyl_z(x, y, EAR_PILOT / 2, v1.DECK_Z0 - 1, v1.DECK_Z1 + 1)
    groove = COWL_INNER.buffer(2.4 - 0.05, quad_segs=24).difference(COWL_INNER.buffer(0.05, quad_segs=24))
    h = h - prism(groove, v1.DECK_Z1 - 2.0, v1.DECK_Z1 + 0.5, spline=False)
    return h


def make_cowl_v9():
    """v1 cowl, rear radius 12 (groove stays >1 mm inside the deck edge), wall reaching 2 mm into the deck groove."""
    from build123d import Axis, SlotCenterToCenter, extrude
    inner = COWL_INNER
    z0, top = v1.DECK_Z1 - 2.0, v1.GRIP_CASE_TOP + SERVO_H + 4.5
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
    zc = (v1.DECK_Z1 + top) / 2 + 1
    for x, tilt in ((-27, 25), (-15, -25), (-3, 25)):
        tr = math.radians(tilt)
        pl = Plane(origin=(x, -GEAR_A, zc), x_dir=(math.sin(tr), 0, math.cos(tr)), z_dir=(0, 1, 0))
        cowl = cowl - pl.location * extrude(SlotCenterToCenter(9, 4.5), 20, both=True)
    cowl = cowl - box(-60, -36, -GEAR_A - 4.5, -GEAR_A + 4.5, z0 - 1, v1.DECK_Z1 + 7)   # servo cable exit
    return cowl


def make_spline_test():
    blk = Pos(0, 0, 0) * Box(48, 16, 8, align=(Align.CENTER, Align.CENTER, Align.MIN))
    for i, c in enumerate((0.0, 0.05, 0.10)):
        x = -15 + 15 * i
        blk = blk - spline_socket((x, 0, 8.1), (0, 0, -1), 5.0, clr=c) - cyl_z(x, 0, SCREW_D / 2, -1, 9)
        for k in range(i + 1):                                                   # 1, 2, 3 notches = 0.00 / 0.05 / 0.10
            blk = blk - box(x - 3 + 2.2 * k, x - 2.2 + 2.2 * k, 6.5, 8.5, 6.0, 8.5)
    return blk


# ============================== MAIN ==========================================
def main():
    os.makedirs(os.path.join(OUT, "viewer"), exist_ok=True)
    t0 = time.time()
    for k in ("FING_LEN", "FING_OUT", "T_TIP", "X_FING", "X_TIP", "F_NODES", "SPINE_HOLES"):
        setattr(v7, k, getattr(v8, k))
    v7.outer_w = v8.outer_w
    P = {}
    for name, fn in (("servo", servo_dummy_v9), ("base", lambda: make_base_v9("turntable")),
                     ("base_fixed", lambda: make_base_v9("fixed")), ("pedestal", make_pedestal_v9),
                     ("pinion", make_pinion_v9), ("main_link", make_main_link_v9), ("follower_link", make_follower_v9),
                     ("head", make_head_v9), ("cowl", make_cowl_v9), ("idler_l", make_idler_v9),
                     ("finger_l", make_jaw_v9), ("spline_test", make_spline_test)):
        P[name] = fn()
        print(f"built {name:14s} vol={P[name].volume/1000:6.2f} cm3 valid={P[name].is_valid} solids={len(P[name].solids())} t={time.time()-t0:5.1f}s")
    P["sleeve_l"] = v8.make_flex_left(v6.make_jaw_left())
    P["gear_a"], P["gear_b"] = make_gears_v9()
    P["idler_r"] = mirror(P["idler_l"], about=Plane.XZ)
    P["finger_r"] = mirror(P["finger_l"], about=Plane.XZ)
    P["sleeve_r"] = mirror(P["sleeve_l"], about=Plane.XZ)
    fit = vol(P["finger_l"], P["sleeve_l"])

    rep = v4.run_checks(P)
    rep["no_swivel"] = v7.arm_checks(P, P["base_fixed"], None)
    allc = rep["grip"] + rep["arm"] + rep["yaw"] + rep["no_swivel"]
    rep["collisions"] = [r for r in allc if not (r["mm3"] < 1.0)]
    print(f"checks: {len(allc)} pairs, {len(rep['collisions'])} with overlap >1 mm3, flex fit {fit:.2f}  t={time.time()-t0:5.1f}s")
    for r in rep["collisions"]:
        print("   OVERLAP", r)

    bend, k_tip, tr_tip = v8.finger_numbers()
    rho = 1.15e-3
    mass = {k: round(P[k].volume * rho, 1) for k in ("head", "cowl", "gear_a", "gear_b", "idler_l", "finger_l",
                                                       "main_link", "follower_link", "base", "base_fixed", "pedestal")}
    mass["flex_l"] = round(P["sleeve_l"].volume * 1.2e-3, 1)
    head_g = (mass["head"] + mass["cowl"] + mass["gear_a"] + mass["gear_b"] + 2 * mass["idler_l"]
              + 2 * mass["finger_l"] + 2 * mass["flex_l"] + 60)
    bx = v2.LC * math.cos(math.radians(v4.PHI_PADS65)) + 25.5
    arm_cm = (ARM_L - HEAD_PX) / 10
    torque = (head_g * (arm_cm + 0.9) + 560 * (arm_cm + bx / 10) + (mass["main_link"] + mass["follower_link"]) * ARM_L / 20) / 1000
    k_pad = fe.stiffness(fe.wave_struts(v6.X_NODES[:5], lambda x: 1.45, lambda x: 8.6, fe.amp_rule), 1.45, 8.6, 34.9)
    rep.update({"mass_g": mass, "head_group_g": round(head_g), "lift_torque_kgcm_500ml": round(torque, 1),
                "tip_gap_open_mm": round(v4.tip_gap(v4.PHI_OPEN), 1), "pad_k_N_per_mm_est": round(k_pad, 1),
                "pad_travel_mm": 5.2, "tip_k_N_per_mm_est": round(k_tip, 1), "tip_travel_mm": round(tr_tip, 1),
                "finger_bend_mm_per_N": round(bend, 2), "finger_reach_beyond_pad_mm": v8.FING_LEN,
                "finger_height_mm": "19.5 -> 11", "flex_fit_mm3": round(fit, 2)})
    print(f"head {head_g:.0f} g | torque {torque:.1f} kg*cm | finger bend {bend:.2f} mm/N")

    lift_srv = v1.lift_servo_loc() * P["servo"]
    grip_srv = v1.grip_servo_loc() * P["servo"]
    h0 = Pos(*head_origin(0))
    world = {"pedestal": P["pedestal"], "yaw_servo": v2.yaw_servo_loc() * P["servo"], "pinion": P["pinion"],
             "base": P["base"], "base_fixed": P["base_fixed"], "lift_servo": lift_srv, "main_link": P["main_link"],
             "follower_link": P["follower_link"], "head": h0 * P["head"], "cowl": h0 * P["cowl"], "grip_servo": h0 * grip_srv}
    for n in ("gear_a", "gear_b", "idler_l", "idler_r", "finger_l", "finger_r", "sleeve_l", "sleeve_r"):
        world[n] = h0 * P[n]
    for n, s in world.items():
        export_stl(s, os.path.join(OUT, "viewer", f"{n}.stl"), tolerance=0.05, angular_tolerance=0.25)
    common = [n for n in world if n not in ("pedestal", "yaw_servo", "pinion", "base", "base_fixed")]
    for tag, extra in (("with_swivel", ["pedestal", "yaw_servo", "pinion", "base"]), ("no_swivel", ["base_fixed"])):
        export_step(Compound(children=[world[n].moved(Location()) for n in common + extra]),
                    os.path.join(OUT, f"assembly_{tag}.step"))

    shared = {"spline_test": P["spline_test"], "main_link": Rot(-90, 0, 0) * P["main_link"],
              "follower_link": Rot(-90, 0, 0) * P["follower_link"], "gripper_head": Rot(180, 0, 0) * P["head"],
              "servo_cowl": Rot(180, 0, 0) * P["cowl"], "gear_A_crank": P["gear_a"], "gear_B_crank": P["gear_b"],
              "idler_link_x2": P["idler_l"], "jaw_left": P["finger_l"], "jaw_right": P["finger_r"]}
    flex = {"FLEX_left": Pos(0, 0, -v4.B) * P["sleeve_l"], "FLEX_right": Pos(0, 0, -v4.B) * P["sleeve_r"]}
    kits = {"with_swivel": {**shared, "pedestal": P["pedestal"], "yaw_pinion": Rot(180, 0, 0) * P["pinion"],
                            "base_turntable": P["base"]},
            "no_swivel": {**shared, "base_fixed": P["base_fixed"]}}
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
    meta = {"ARM_L": ARM_L, "HEAD_PX": HEAD_PX, "HEAD_G1Z": v1.HEAD_G1Z, "S2": S2, "GEAR_A": GEAR_A,
            "YAW_XY": v2.YAW_XY, "PIN_XY": v2.PIN_XY, "YAW_RATIO": v2.YAW_RATIO, "YAW_MAX": v2.YAW_MAX,
            "LC": v2.LC, "I_L": v2.I_L, "Y_BLADE_IN": v2.Y_BLADE_IN, "FA0": v2.FA0, "PHI_OPEN": v4.PHI_OPEN,
            "PHI_TIPS": v4.PHI_TIPS, "X_PAD": v4.X_PAD, "X_FING": (v8.X_FING[0], v8.X_TIP), "B": v4.B,
            "PAD_SKIN": v4.PAD_SKIN, "FING_SKIN": v4.FING_SKIN, "BOTTLE": v4.BOTTLE, "head_origin_0": head_origin(0),
            "report": rep}
    with open(os.path.join(OUT, "report.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print(f"done in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
