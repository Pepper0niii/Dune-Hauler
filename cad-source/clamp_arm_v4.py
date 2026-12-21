#!/usr/bin/env python3
"""
Project Clamp v4 - the v2 clamp, plus two tall thin fingers, in one silicone piece per side.

Arm, swivel, gears and the four-bar parallel clamp are exactly v2 (0-83 mm pad opening).
New per side:
  * Rigid finger (tough resin): v2 jaw blade + a knuckle + a thin finger core running 40 mm
    beyond the clamp pad, for pinching small things.
  * ONE flexible piece (Siraya Tenacious Flex 70A): clamp pad with 3 large diamond cells,
    a solid bridge over the knuckle, and the finger covering with 3 smaller diamond cells.
    The fingertip skin stands 1 mm proud of the pad skin, so the tips meet first.
    Shape = open-top U-channel with a flat bottom: every wall is vertical (>= 1.0 mm), so it
    prints standing up with no supports. It pushes up onto the finger from below; a 45-degree
    bead snaps into a groove on the blade and on the finger core, and the spine overhangs stop it.

    python clamp_arm_v4.py [out_dir]
"""
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm as v1  # noqa: E402
import clamp_arm_v2 as v2  # noqa: E402
from build123d import Compound, Location, Plane, Pos, Rot, export_step, export_stl, mirror  # noqa: E402
from clamp_arm import (ARM_L, GEAR_A, HEAD_PX, S1, S2, LineString, box, circ, cyl_z, head_origin, hull,  # noqa: E402
                       prism, rot_about_y, rot_about_z, sbox, servo_dummy, smooth, unary_union, vol, xz_plate,
                       yz_plate)
from clamp_arm_v2 import (FA0, FI0, I_L, LC, M3_TAP, PIN_XY, YAW_MAX, YAW_RATIO, YAW_XY, Y_BLADE_IN,  # noqa: E402
                          grip_pose, make_base_turntable, make_gear_cranks, make_head_v2, make_idler,
                          make_pedestal, make_pinion, make_spacer, yaw_servo_loc)
from shapely.geometry import Polygon  # noqa: E402

YB = Y_BLADE_IN                    # blade inner face (left, phi = 0); w = y - YB
W = lambda w: YB + w              # noqa: E731
B = -45.0                          # flat bottom of the silicone = lowest point of the gripper
RIG_Z0 = B + 1.5                   # rigid parts start 1.5 mm above (silicone floor under them)
SIL_TOP = -10.1                    # silicone top under the spine
# along the jaw (head x at phi = 0)
X_PAD = (45.0, 86.0)
X_KNUCKLE = (86.0, 96.0)
X_FING = (96.0, 135.0)
# lateral (w from the blade inner face, + = inboard)
PAD_SKIN, FING_SKIN = 10.0, 11.0   # fingertips 1 mm proud of the pad skin
CORE_W = (2.0, 5.5)                # finger core, 3.5 mm thick
OUT_SKIN = 1.4                     # silicone on the outer side
CELL_T = 1.0                       # >= 1.0 mm walls (Siraya flexible-resin guideline)
FING_ROOT_TOP, FING_TIP_TOP = -25.5, -34.5
FLEX_E = 10.0
TIP_IN = GEAR_A - (GEAR_A - 8.0) + 1.0    # fingertip skin inboard of the crank-joint line = 9.0
BOTTLE = 65.0


def tip_gap(phi):
    """Fingertip skin-to-skin opening (pads are 2 mm wider)."""
    return 2 * (GEAR_A - 9.0) - 2 * LC * math.sin(math.radians(phi))


def phi_for_tip_gap(g):
    return math.degrees(math.asin((2 * (GEAR_A - 9.0) - g) / (2 * LC)))


PHI_OPEN = -60.0
PHI_TIPS = phi_for_tip_gap(0.0)            # fingertips touch
PHI_PADS65 = phi_for_tip_gap(BOTTLE - 2)    # pads on a 65 mm bottle


def _diamonds(x0, x1, w_bot, w_top, n):
    """Voids between a back layer at w_bot and a skin at w_top, n diamond cells (plan polygons)."""
    a = (x1 - x0) / (2 * n)
    wm = (w_bot + w_top) / 2
    struts = []
    for i in range(n):
        uc = x0 + a * (2 * i + 1)
        for w0 in (w_bot, w_top):
            for du in (-a, a):
                struts.append(LineString([(uc, W(w0)), (uc + du, W(wm))]).buffer(CELL_T / 2, quad_segs=8))
    zone = sbox(x0 - 1.0, W(w_bot), x1, W(w_top))
    voids = zone.difference(unary_union(struts))
    return smooth(voids, 0, 0.3)


def _yz_groove(x0, x1, w_face, z0=-40.0, depth=0.8, top=-38.6):
    """Groove in an outer face (y,z section, 45-degree lower face) running along x."""
    poly = Polygon([(W(w_face) - 0.01, z0), (W(w_face) + depth, z0 + depth), (W(w_face) + depth, top),
                    (W(w_face) - 0.01, top)])
    return yz_plate(poly, x0, x1)


def xz_poly(poly, y0, y1):
    pl = Plane(origin=(0, y1, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
    return pl.location * prism(poly, 0, y1 - y0, spline=False)


def make_finger_left():
    x_fa, x_fi = FA0[0], FI0[0]
    tab = smooth(hull(circ(*FI0, 5.5), circ(*FA0, 5.5), sbox(x_fa + 2, W(-9), x_fa + 16, W(0))), 0, 1.5)
    f = prism(tab, -5.5, -0.5, fillet=0.8)
    f = f + xz_plate(smooth(sbox(x_fa + 2, -10.0, 92.0, -0.5), 0, 3), W(-9), W(3), fillet=0.8)         # spine
    f = f + xz_plate(smooth(sbox(x_fa + 2, RIG_Z0, 88.0, -9.0), 0, 2), W(-6), W(0), fillet=0.6)       # blade
    plan = smooth(unary_union([Polygon([(85, W(-6)), (85, W(0)), (97, W(CORE_W[1])), (97, W(CORE_W[0]))]),
                               sbox(96, W(CORE_W[0]), X_FING[1] - 1.75, W(CORE_W[1])),
                               circ(X_FING[1] - 1.75, W(sum(CORE_W) / 2), 1.75)]), 0, 0.5)
    side = smooth(Polygon([(83, RIG_Z0), (83, -9.0), (89, -11.5), (97, FING_ROOT_TOP), (X_FING[1] - 2, FING_TIP_TOP),
                           (X_FING[1] + 1, FING_TIP_TOP - 3), (X_FING[1] + 1, RIG_Z0)]), 0, 1.5)
    f = f + (prism(plan, RIG_Z0, -0.5, spline=False) & xz_poly(side, W(-8), W(8)))
    f = f - _yz_groove(x_fa + 4, 86.0, -6.0) - _yz_groove(98.0, 128.0, CORE_W[0])
    f = f - cyl_z(*FA0, M3_TAP / 2, -6.5, 0.5) - cyl_z(*FI0, v1.M3_FREE / 2, -6.5, 0.5)
    for k in range(11):                                                   # 4 mm gauge ticks on the spine
        xt = X_PAD[0] + 1 + 4 * k
        f = f - box(xt - 0.3, xt + 0.3, W(-4 if k % 5 == 0 else 0), W(3.1), -1.1, 0)
    return f


def make_flex_left(finger):
    env = unary_union([
        sbox(X_PAD[0], W(-6 - OUT_SKIN), X_PAD[1], W(PAD_SKIN)),
        Polygon([(X_PAD[1], W(-6 - OUT_SKIN)), (X_PAD[1], W(PAD_SKIN)), (X_FING[0], W(FING_SKIN)),
                 (X_FING[0], W(CORE_W[0] - OUT_SKIN))]),
        sbox(X_FING[0], W(CORE_W[0] - OUT_SKIN), X_FING[1], W(FING_SKIN)),
        circ(X_FING[1], W((CORE_W[0] - OUT_SKIN + FING_SKIN) / 2), (FING_SKIN - CORE_W[0] + OUT_SKIN) / 2),
    ])
    env = smooth(env, 3, 1.0)
    side = smooth(Polygon([(X_PAD[0] - 1, B), (X_PAD[0] - 1, SIL_TOP), (84.0, SIL_TOP), (89.5, -12.5),
                           (97.5, FING_ROOT_TOP), (X_FING[1] - 2, FING_TIP_TOP), (X_FING[1] + 8, FING_TIP_TOP - 6),
                           (X_FING[1] + 8, B)]), 0, 1.0)
    s = prism(env, B, SIL_TOP, spline=False) & xz_poly(side, W(-12), W(14))
    s = s - finger
    pad_voids = _diamonds(X_PAD[0], X_PAD[1], 1.45, PAD_SKIN - 1.4, 3)
    fing_voids = _diamonds(X_FING[0], X_FING[1] - 5.0, CORE_W[1] + 1.0, FING_SKIN - 1.0, 3)
    for v in (pad_voids, fing_voids):
        geoms = list(v.geoms) if hasattr(v, "geoms") else [v]
        for g in geoms:
            if g.area > 1.0:
                s = s - prism(g, B - 1, SIL_TOP + 1, spline=False)
    return s


# ============================== CHECKS ========================================
def run_checks(P):
    rep = {"grip": [], "arm": [], "yaw": []}
    lift_srv = v1.lift_servo_loc() * P["servo"]
    grip_srv = v1.grip_servo_loc() * P["servo"]
    yaw_srv = yaw_servo_loc() * P["servo"]
    fixed = {"head": P["head"], "cowl": P["cowl"], "grip_servo": grip_srv}
    for phi in (PHI_OPEN, PHI_PADS65, 0.0, PHI_TIPS):
        g = {**fixed, **grip_pose(P, phi)}
        if phi == PHI_PADS65:
            bx = LC * math.cos(math.radians(phi)) + (X_PAD[0] + X_PAD[1]) / 2 - FA0[0]
            g["bottle"] = cyl_z(bx, 0, BOTTLE / 2 - 0.3, -150, 70)
        names = list(g)
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                a, b = names[i], names[j]
                if {a, b} <= set(fixed):
                    continue
                rep["grip"].append({"phi": round(phi, 1), "a": a, "b": b, "mm3": round(vol(g[a], g[b]), 2)})
    head_all = {**fixed, **grip_pose(P, 0.0)}
    for th in (v1.ARM_MIN, 0.0, v1.ARM_MAX):
        main = rot_about_y(*S1, th) * P["main_link"]
        foll = rot_about_y(*S2, th) * P["follower_link"]
        hd = {n: Pos(*head_origin(th)) * s for n, s in head_all.items()}
        pairs = [("base", P["base"], "main_link", main), ("base", P["base"], "follower_link", foll),
                 ("main_link", main, "follower_link", foll)]
        for n, s in hd.items():
            pairs += [("main_link", main, n, s), ("follower_link", foll, n, s), ("base", P["base"], n, s)]
        for na, a, nb, b in pairs:
            rep["arm"].append({"theta": th, "a": na, "b": nb, "mm3": round(vol(a, b), 2)})
        for yaw in (-YAW_MAX, 0.0, YAW_MAX):
            R = rot_about_z(*YAW_XY, yaw)
            pin = rot_about_z(*PIN_XY, -yaw * YAW_RATIO) * P["pinion"]
            rot = {"main_link": main, "follower_link": foll, "head": hd["head"], "finger_l": hd["finger_l"],
                   "finger_r": hd["finger_r"], "sleeve_l": hd["sleeve_l"], "sleeve_r": hd["sleeve_r"]}
            if th == 0.0:
                rot.update({"base": P["base"], "lift_servo": lift_srv})
            for fn, fs in {"pedestal": P["pedestal"], "yaw_servo": yaw_srv, "pinion": pin}.items():
                for rn, rs in rot.items():
                    rep["yaw"].append({"theta": th, "yaw": yaw, "a": fn, "b": rn, "mm3": round(vol(fs, R * rs), 2)})
    return rep


def cell_k(height, x0, x1, w_bot, w_top, n):
    a = (x1 - x0) / (2 * n)
    hv = (w_top - w_bot) / 2
    l = math.hypot(a, hv)
    c2 = (a / l) ** 2
    inertia = height * CELL_T ** 3 / 12
    return n / (c2 * l ** 3 / (12 * FLEX_E * inertia)), 2 * hv - 2 * CELL_T


# ============================== MAIN ==========================================
def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "out_v4")
    for d in ("stl", "viewer"):
        os.makedirs(os.path.join(out, d), exist_ok=True)
    t0 = time.time()
    P = {}
    for name, fn in (("servo", servo_dummy), ("base", make_base_turntable), ("pedestal", make_pedestal),
                     ("pinion", make_pinion), ("spacer", make_spacer), ("main_link", v1.make_main_link),
                     ("follower_link", v1.make_follower_link), ("head", make_head_v2), ("cowl", v1.make_cowl),
                     ("idler_l", make_idler), ("finger_l", make_finger_left)):
        P[name] = fn()
        print(f"built {name:14s} vol={P[name].volume/1000:6.2f} cm3 valid={P[name].is_valid} t={time.time()-t0:5.1f}s")
    P["sleeve_l"] = make_flex_left(P["finger_l"])
    print(f"built flex_l         vol={P['sleeve_l'].volume/1000:6.2f} cm3 valid={P['sleeve_l'].is_valid} t={time.time()-t0:5.1f}s")
    P["gear_a"], P["gear_b"] = make_gear_cranks()
    P["idler_r"] = mirror(P["idler_l"], about=Plane.XZ)
    P["finger_r"] = mirror(P["finger_l"], about=Plane.XZ)
    P["sleeve_r"] = mirror(P["sleeve_l"], about=Plane.XZ)
    fit = vol(P["finger_l"], P["sleeve_l"])
    print(f"flex-on-finger overlap (should be ~0): {fit:.2f} mm3")

    rep = run_checks(P)
    allc = rep["grip"] + rep["arm"] + rep["yaw"]
    bad = [r for r in allc if not (r["mm3"] < 1.0)]
    rep["collisions"] = bad
    rep["flex_fit_mm3"] = round(fit, 2)
    print(f"checks: {len(allc)} pairs, {len(bad)} with overlap >1 mm3  t={time.time()-t0:5.1f}s")
    for r in bad:
        print("   OVERLAP", r)

    k_pad, tr_pad = cell_k(SIL_TOP - B, *X_PAD, 1.45, PAD_SKIN - 1.4, 3)
    k_tip, tr_tip = cell_k((FING_ROOT_TOP + FING_TIP_TOP) / 2 - B, X_FING[0], X_FING[1] - 5, CORE_W[1] + 1, FING_SKIN - 1, 3)
    rho, rho_f = 1.15e-3, 1.2e-3
    mass = {k: round(P[k].volume * rho, 1) for k in ("head", "cowl", "gear_a", "gear_b", "idler_l", "finger_l",
                                                       "main_link", "follower_link")}
    mass["flex_l"] = round(P["sleeve_l"].volume * rho_f, 1)
    head_g = (mass["head"] + mass["cowl"] + mass["gear_a"] + mass["gear_b"] + 2 * mass["idler_l"]
              + 2 * mass["finger_l"] + 2 * mass["flex_l"] + 60)
    arm_cm = (ARM_L - HEAD_PX) / 10
    bx = LC * math.cos(math.radians(PHI_PADS65)) + (X_PAD[0] + X_PAD[1]) / 2 - FA0[0]
    torque = (head_g * (arm_cm + 0.8) + 560 * (arm_cm + bx / 10)
              + (mass["main_link"] + mass["follower_link"]) * ARM_L / 20) / 1000
    rep.update({"mass_g": mass, "head_group_g": round(head_g), "lift_torque_kgcm_500ml": round(torque, 1),
                "tip_gap_open_mm": round(tip_gap(PHI_OPEN), 1), "pad_gap_open_mm": round(tip_gap(PHI_OPEN) + 2, 1),
                "phi_tips_touch": round(PHI_TIPS, 2), "phi_pads_65": round(PHI_PADS65, 2),
                "pad_k_N_per_mm_est": round(k_pad, 1), "pad_travel_mm": round(tr_pad, 1),
                "tip_k_N_per_mm_est": round(k_tip, 1), "tip_travel_mm": round(tr_tip, 1),
                "finger_reach_beyond_pad_mm": X_FING[1] - X_PAD[1]})
    print(f"tips open {tip_gap(PHI_OPEN):.1f} | pad k {k_pad:.1f} N/mm x {tr_pad:.1f} | tip k {k_tip:.1f} N/mm x {tr_tip:.1f} | "
          f"head {head_g:.0f} g | torque {torque:.1f} kg*cm | flex {mass['flex_l']} g")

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
        export_stl(s, os.path.join(out, "viewer", f"{n}.stl"), tolerance=0.05, angular_tolerance=0.25)
    export_step(Compound(children=[s.moved(Location()) for s in world.values()]),
                os.path.join(out, "clamp_arm_v4_assembly.step"))
    printable = {"finger_left": P["finger_l"], "finger_right": P["finger_r"],
                 "FLEX_left": Pos(0, 0, -B) * P["sleeve_l"], "FLEX_right": Pos(0, 0, -B) * P["sleeve_r"]}
    sizes = {}
    for n, s in printable.items():
        export_stl(s, os.path.join(out, "stl", f"{n}.stl"), tolerance=0.015, angular_tolerance=0.1)
        export_step(s.moved(Location()), os.path.join(out, "stl", f"{n}.step"))
        bb = s.bounding_box()
        sizes[n] = [round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)]
    rep["part_size_mm"] = sizes
    meta = {"ARM_L": ARM_L, "HEAD_PX": HEAD_PX, "HEAD_G1Z": v1.HEAD_G1Z, "S2": S2, "GEAR_A": GEAR_A,
            "YAW_XY": YAW_XY, "PIN_XY": PIN_XY, "YAW_RATIO": YAW_RATIO, "YAW_MAX": YAW_MAX,
            "LC": LC, "I_L": I_L, "Y_BLADE_IN": YB, "FA0": FA0, "PHI_OPEN": PHI_OPEN, "PHI_TIPS": PHI_TIPS,
            "X_PAD": X_PAD, "X_FING": X_FING, "B": B, "PAD_SKIN": PAD_SKIN, "FING_SKIN": FING_SKIN,
            "BOTTLE": BOTTLE, "head_origin_0": head_origin(0), "report": rep}
    with open(os.path.join(out, "report.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print(f"done in {time.time()-t0:.1f}s -> {os.path.abspath(out)}")


if __name__ == "__main__":
    main()
