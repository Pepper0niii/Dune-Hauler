#!/usr/bin/env python3
"""
Project Clamp v7 - taller all-silicone fingers with more holes, in two builds:
  A. WITH swivel    : pedestal + swivel servo + 20T/40T gears + turntable shoulder (as v2/v6)
  B. WITHOUT swivel : fixed shoulder that bolts straight to the car (4x M3), one servo fewer

Same arm, head, parallel clamp and slide-on silicone as v6. Finger changes:
  * full pad height (34.9 mm) all the way to the tip (v6: 19.5 -> 10.5 mm), 38 mm past the blade
  * 3 S-curved diamond cells along the finger + 4 slot holes along the spine's neutral axis
    (holes there cost almost no bending stiffness), solid rounded fingertip

    python clamp_arm_v7.py
Writes out_v7/ (viewer, reports, STEP) and print_kit/with_swivel, print_kit/no_swivel.
"""
import json
import math
import os
import shutil
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm as v1  # noqa: E402
import clamp_arm_v2 as v2  # noqa: E402
import clamp_arm_v4 as v4  # noqa: E402
import clamp_arm_v6 as v6  # noqa: E402
import lattice_fe as fe  # noqa: E402
from build123d import Compound, Location, Plane, Pos, Rot, export_step, export_stl, mirror  # noqa: E402
from clamp_arm import (ARM_L, HEAD_PX, S1, S2, circ, head_origin, hull, prism, rot_about_y, sbox, servo_dummy,  # noqa: E402
                       smooth, unary_union, vol)
from clamp_arm_v4 import B, FING_SKIN, OUT_SKIN, PAD_SKIN, SIL_TOP, X_PAD, W, xz_poly  # noqa: E402
from shapely.geometry import Polygon  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
X_BLADE_TIP = v6.X_BLADE_TIP
FING_LEN = 38.0
FING_OUT = (-1.0, 3.0)                       # outer face w, root -> tip (inner skin at w = 11): 12 -> 8 mm
T_TIP = FING_SKIN - FING_OUT[1]
X_FING = (96.0, X_BLADE_TIP + FING_LEN - T_TIP / 2)
X_TIP = X_FING[1] + T_TIP / 2
F_NODES = [98.0, 106.0, 114.0, X_FING[1]]    # 3 lattice cells along the finger
SPINE_HOLES = [91.5, 100.0, 107.0, 114.0]    # slot centres (x) on the spine's neutral axis


def outer_w(x):
    if x <= X_FING[0]:
        return FING_OUT[0]
    return FING_OUT[0] + (min(x, X_FING[1]) - X_FING[0]) / (X_FING[1] - X_FING[0]) * (FING_OUT[1] - FING_OUT[0])


def spine_holes():
    holes = []
    for xc in SPINE_HOLES:
        if xc < X_FING[0]:                                         # bridge: between outer wall and lattice band
            lo, hi = -7.4 + (xc - X_PAD[1]) / (X_FING[0] - X_PAD[1]) * (FING_OUT[0] + 7.4), v6.w_bot(xc)
        else:
            lo, hi = outer_w(xc), v6.LAT_BAND_F[0]
        wc, width = (lo + hi) / 2, min(2.2, (hi - lo) - 2.2)      # keep >= 1.1 mm walls each side
        if width < 1.2:
            continue
        holes.append(smooth(hull(circ(xc - 2.0, W(wc), width / 2), circ(xc + 2.0, W(wc), width / 2)), 0, 0))
    return holes


def make_flex_left(jaw):
    env = unary_union([
        sbox(X_PAD[0], W(-6 - OUT_SKIN), X_BLADE_TIP, W(PAD_SKIN)),
        Polygon([(X_PAD[1], W(-6 - OUT_SKIN)), (X_PAD[1], W(PAD_SKIN)), (X_FING[0], W(FING_SKIN)), (X_FING[0], W(FING_OUT[0]))]),
        Polygon([(X_FING[0], W(FING_OUT[0])), (X_FING[0], W(FING_SKIN)), (X_FING[1], W(FING_SKIN)), (X_FING[1], W(FING_OUT[1]))]),
        circ(X_FING[1], W(FING_OUT[1] + T_TIP / 2), T_TIP / 2),
    ])
    env = smooth(env, 3, 1.0)
    side = smooth(sbox(X_PAD[0] - 1, B, X_TIP + 1, SIL_TOP), 0, 0).difference(
        sbox(X_TIP - 4, B - 1, X_TIP + 5, SIL_TOP + 1).difference(smooth(sbox(X_TIP - 12, B, X_TIP, SIL_TOP), 0, 5)))
    s = prism(env, B, SIL_TOP, spline=False) & xz_poly(side, W(-12), W(14))
    s = s - jaw
    v6.F_NODES = F_NODES
    for g in v6.lattice_voids() + spine_holes():
        for gg in (g.geoms if hasattr(g, "geoms") else [g]):
            s = s - prism(gg, B - 1, SIL_TOP + 1, spline=False)
    return s


def finger_numbers():
    L = FING_LEN
    xs = np.linspace(0, L, 600)
    x_abs = X_BLADE_TIP + L - xs
    outer = np.array([outer_w(x) for x in x_abs])
    in_band = (x_abs >= F_NODES[0]) & (x_abs <= F_NODES[-1])
    t = np.where(in_band, v6.LAT_BAND_F[0] - outer, FING_SKIN - outer)
    h = SIL_TOP - B
    I = h * t ** 3 / 12
    for xc in SPINE_HOLES:
        near = np.abs(x_abs - xc) < 3.1
        I = np.where(near, I - h * 2.2 ** 3 / 12, I)
    bend = float(np.trapezoid(xs ** 2 / (fe.E * I), xs))
    lo, hi = v6.LAT_BAND_F
    k_tip = fe.stiffness(fe.wave_struts(F_NODES, lambda x: lo, lambda x: hi, v6.F_AMP), lo, hi, h)
    return bend, k_tip, (hi - lo) - 2 * fe.T


def arm_checks(P, base, extra_rot):
    """Arm-only checks for a given shoulder (used for the no-swivel build)."""
    out = []
    lift_srv = v1.lift_servo_loc() * P["servo"]
    grip_srv = v1.grip_servo_loc() * P["servo"]
    head_all = {"head": P["head"], "cowl": P["cowl"], "grip_servo": grip_srv, **v2.grip_pose(P, 0.0)}
    out.append({"theta": 0, "a": "base", "b": "lift_servo", "mm3": round(vol(base, lift_srv), 2)})
    for th in (v1.ARM_MIN, 0.0, v1.ARM_MAX):
        main = rot_about_y(*S1, th) * P["main_link"]
        foll = rot_about_y(*S2, th) * P["follower_link"]
        pairs = [("base", main, "main_link"), ("base", foll, "follower_link")]
        for n, s in head_all.items():
            pairs.append(("base", Pos(*head_origin(th)) * s, n))
        for a, s, n in pairs:
            out.append({"theta": th, "a": a, "b": n, "mm3": round(vol(base, s), 2)})
    return out


def main():
    os.makedirs(os.path.join(ROOT, "out_v7", "viewer"), exist_ok=True)
    t0 = time.time()
    v4.make_finger_left = v6.make_jaw_left
    v4.make_flex_left = make_flex_left
    P = {}
    for name, fn in (("servo", servo_dummy), ("base", v2.make_base_turntable), ("base_fixed", v1.make_base),
                     ("pedestal", v2.make_pedestal), ("pinion", v2.make_pinion), ("spacer", v2.make_spacer),
                     ("main_link", v1.make_main_link), ("follower_link", v1.make_follower_link),
                     ("head", v2.make_head_v2), ("cowl", v1.make_cowl), ("idler_l", v2.make_idler),
                     ("finger_l", v6.make_jaw_left), ("horn_test", v1.make_horn_test)):
        P[name] = fn()
        print(f"built {name:14s} vol={P[name].volume/1000:6.2f} cm3 valid={P[name].is_valid} t={time.time()-t0:5.1f}s")
    P["sleeve_l"] = make_flex_left(P["finger_l"])
    print(f"built flex          vol={P['sleeve_l'].volume/1000:6.2f} cm3 valid={P['sleeve_l'].is_valid} solids={len(P['sleeve_l'].solids())}")
    P["gear_a"], P["gear_b"] = v2.make_gear_cranks()
    P["idler_r"] = mirror(P["idler_l"], about=Plane.XZ)
    P["finger_r"] = mirror(P["finger_l"], about=Plane.XZ)
    P["sleeve_r"] = mirror(P["sleeve_l"], about=Plane.XZ)
    fit = vol(P["finger_l"], P["sleeve_l"])

    rep = v4.run_checks(P)                                   # with-swivel build (grip + arm + swivel)
    rep["no_swivel"] = arm_checks(P, P["base_fixed"], None)  # fixed-shoulder build
    allc = rep["grip"] + rep["arm"] + rep["yaw"] + rep["no_swivel"]
    rep["collisions"] = [r for r in allc if not (r["mm3"] < 1.0)]
    print(f"checks: {len(allc)} pairs, {len(rep['collisions'])} with overlap >1 mm3, flex fit {fit:.2f} mm3  t={time.time()-t0:5.1f}s")
    for r in rep["collisions"]:
        print("   OVERLAP", r)

    k_pad = fe.stiffness(fe.wave_struts(v6.X_NODES[:5], lambda x: 1.45, lambda x: PAD_SKIN - 1.4, fe.amp_rule),
                         1.45, PAD_SKIN - 1.4, SIL_TOP - B)
    bend, k_tip, tr_tip = finger_numbers()
    rho = 1.15e-3
    mass = {k: round(P[k].volume * rho, 1) for k in ("head", "cowl", "gear_a", "gear_b", "idler_l", "finger_l",
                                                       "main_link", "follower_link", "base", "base_fixed", "pedestal")}
    mass["flex_l"] = round(P["sleeve_l"].volume * 1.2e-3, 1)
    head_g = (mass["head"] + mass["cowl"] + mass["gear_a"] + mass["gear_b"] + 2 * mass["idler_l"]
              + 2 * mass["finger_l"] + 2 * mass["flex_l"] + 60)
    phi65 = v4.PHI_PADS65
    bx = v2.LC * math.cos(math.radians(phi65)) + (X_PAD[0] + X_PAD[1]) / 2 - v2.FA0[0]
    arm_cm = (ARM_L - HEAD_PX) / 10
    torque = (head_g * (arm_cm + 0.9) + 560 * (arm_cm + bx / 10) + (mass["main_link"] + mass["follower_link"]) * ARM_L / 20) / 1000
    rep.update({"mass_g": mass, "head_group_g": round(head_g), "lift_torque_kgcm_500ml": round(torque, 1),
                "tip_gap_open_mm": round(v4.tip_gap(v4.PHI_OPEN), 1), "pad_k_N_per_mm_est": round(k_pad, 1),
                "pad_travel_mm": 5.2, "tip_k_N_per_mm_est": round(k_tip, 1), "tip_travel_mm": round(tr_tip, 1),
                "finger_bend_mm_per_N": round(bend, 2), "finger_reach_beyond_pad_mm": FING_LEN,
                "finger_height_mm": round(SIL_TOP - B, 1), "flex_fit_mm3": round(fit, 2)})
    print(f"finger {FING_LEN} x {SIL_TOP-B:.1f} mm: bend {bend:.2f} mm/N, tip k {k_tip:.1f} N/mm | pad k {k_pad:.1f} | head {head_g:.0f} g | torque {torque:.1f}")

    # ---- viewer meshes + assembly STEPs ----
    lift_srv = v1.lift_servo_loc() * P["servo"]
    grip_srv = v1.grip_servo_loc() * P["servo"]
    h0 = Pos(*head_origin(0))
    world = {"pedestal": P["pedestal"], "yaw_servo": v2.yaw_servo_loc() * P["servo"], "pinion": P["pinion"],
             "base": P["base"], "base_fixed": P["base_fixed"], "lift_servo": lift_srv, "main_link": P["main_link"],
             "follower_link": P["follower_link"], "head": h0 * P["head"], "cowl": h0 * P["cowl"], "grip_servo": h0 * grip_srv}
    for n in ("gear_a", "gear_b", "idler_l", "idler_r", "finger_l", "finger_r", "sleeve_l", "sleeve_r"):
        world[n] = h0 * P[n]
    for n, s in world.items():
        export_stl(s, os.path.join(ROOT, "out_v7", "viewer", f"{n}.stl"), tolerance=0.05, angular_tolerance=0.25)
    common = [n for n in world if n not in ("pedestal", "yaw_servo", "pinion", "base", "base_fixed")]
    for tag, extra in (("with_swivel", ["pedestal", "yaw_servo", "pinion", "base"]), ("no_swivel", ["base_fixed"])):
        export_step(Compound(children=[world[n].moved(Location()) for n in common + extra]),
                    os.path.join(ROOT, "out_v7", f"assembly_{tag}.step"))

    # ---- print kits ----
    shared = {"horn_test_disc": P["horn_test"], "main_link": Rot(-90, 0, 0) * P["main_link"],
              "follower_link": Rot(-90, 0, 0) * P["follower_link"], "gripper_head": Rot(180, 0, 0) * P["head"],
              "servo_cowl": Rot(180, 0, 0) * P["cowl"], "gear_A_crank": P["gear_a"], "gear_B_crank": P["gear_b"],
              "idler_link_x2": P["idler_l"], "jaw_left": P["finger_l"], "jaw_right": P["finger_r"]}
    flex = {"FLEX_left": Pos(0, 0, -B) * P["sleeve_l"], "FLEX_right": Pos(0, 0, -B) * P["sleeve_r"]}
    kits = {"with_swivel": {**shared, "pedestal": P["pedestal"], "yaw_pinion": Rot(180, 0, 0) * P["pinion"],
                            "yaw_spacer": P["spacer"], "base_turntable": P["base"]},
            "no_swivel": {**shared, "base_fixed": P["base_fixed"]}}
    sizes = {}
    for kit, parts in kits.items():
        d = os.path.join(ROOT, "print_kit", kit)
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(os.path.join(d, "tough_resin"))
        os.makedirs(os.path.join(d, "flex_resin"))
        for n, s in parts.items():
            export_stl(s, os.path.join(d, "tough_resin", f"{n}.stl"), tolerance=0.015, angular_tolerance=0.1)
            bb = s.bounding_box()
            sizes[n] = [round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)]
        for n, s in flex.items():
            export_stl(s, os.path.join(d, "flex_resin", f"{n}.stl"), tolerance=0.015, angular_tolerance=0.1)
            bb = s.bounding_box()
            sizes[n] = [round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)]
    rep["part_size_mm"] = sizes
    meta = {"ARM_L": ARM_L, "HEAD_PX": HEAD_PX, "HEAD_G1Z": v1.HEAD_G1Z, "S2": S2, "GEAR_A": v1.GEAR_A,
            "YAW_XY": v2.YAW_XY, "PIN_XY": v2.PIN_XY, "YAW_RATIO": v2.YAW_RATIO, "YAW_MAX": v2.YAW_MAX,
            "LC": v2.LC, "I_L": v2.I_L, "Y_BLADE_IN": v2.Y_BLADE_IN, "FA0": v2.FA0, "PHI_OPEN": v4.PHI_OPEN,
            "PHI_TIPS": v4.PHI_TIPS, "X_PAD": X_PAD, "X_FING": (X_FING[0], X_TIP), "B": B, "PAD_SKIN": PAD_SKIN,
            "FING_SKIN": FING_SKIN, "BOTTLE": v4.BOTTLE, "head_origin_0": head_origin(0), "report": rep}
    with open(os.path.join(ROOT, "out_v7", "report.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print(f"done in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
