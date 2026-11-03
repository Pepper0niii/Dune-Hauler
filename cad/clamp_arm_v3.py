#!/usr/bin/env python3
"""
Project Clamp v3 - wide paddle jaws with 40 snap-in flex grommets that squeeze and show pressure.

Same 3-axis arm as v2 (pedestal swivel, parallelogram lift, gear + four-bar parallel grip).
New gripper:
  * Jaws are 65 x 45 mm honeycomb paddles on 60 mm cranks: 0-113 mm opening.
  * Each jaw carries 20 grommets (Siraya Tech Tenacious Flex 70A). A grommet is a constant 2D
    profile printed straight up (every wall vertical, >= 1.1 mm, no overhangs, flat base on the
    plate - per Siraya's flexible-resin rules): a hollow ring that squashes into an oval, a flat
    contact cap, two barbed feet that snap through the jaw's front plate, and a centre indicator
    strip that slides back through the jaw and pokes out of the outer face by exactly the squeeze.
    The outer faces of the jaws become a pin-art pressure map a camera can read.

    python clamp_arm_v3.py [out_dir]
"""
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm as v1  # noqa: E402
import clamp_arm_v2 as v2  # noqa: E402  (applies resin tolerances to v1 globals)
from build123d import Compound, Location, Plane, Pos, Rot, export_step, export_stl, mirror  # noqa: E402
from clamp_arm import (ARM_L, GEAR_A, GEAR_M, GEAR_T, GEAR_Z, HEAD_PX, S1, S2, box, circ, cyl_z,  # noqa: E402
                       head_origin, horn_holes_z, hull, involute_gear, prism, rot_about_y, rot_about_z,
                       sbox, servo_dummy, smooth, unary_union, vol, xz_plate)
from clamp_arm_v2 import (BL, I_L, M3_TAP, PIN_XY, V_IDL, YAW_MAX, YAW_RATIO, YAW_XY,  # noqa: E402
                          make_base_turntable, make_head_v2, make_pedestal, make_pinion, make_spacer,
                          yaw_servo_loc)
from shapely.geometry import Polygon  # noqa: E402

# ============================== GRIPPER GEOMETRY ==============================
LC = 60.0                       # crank / idler length
TIP_IN = 13.0                   # free grommet tips sit this far inboard of the crank-joint line
PHI_OPEN = -65.0
FA0 = (LC, -GEAR_A)             # left crank joint, phi = 0
FI0 = (LC + V_IDL[0], -GEAR_A + V_IDL[1])
# jaw layers, lateral offset yj from the crank-joint line (+ = inboard)
YJ_FRONT = (-1.1, 1.4)          # front plate (grommets snap through)
YJ_CORE = (-7.1, -1.1)          # honeycomb core / channels
YJ_BACK = (-9.1, -7.1)          # outer plate (indicator strips exit here)
PADDLE_U = (-19.5, 45.5)        # along the jaw, from crank joint
PADDLE_Z = (-58.0, -13.5)
COLS_U = (-13.0, 0.0, 13.0, 26.0, 39.0)
ROWS_Z = (-20.0, -30.5, -41.0, -51.5)

# ============================== GROMMET =======================================
G_E = 9.0                       # extrusion height (= print height)
G_RO, G_T = 5.0, 1.1            # ring outer radius, wall (>= 1.0 mm rule)
G_AC = 0.6 + G_RO               # ring centre, axial
G_TIP = 11.6                    # free protrusion from the front plate
G_TAIL = -(YJ_FRONT[1] - YJ_BACK[0])     # -10.5: tail end flush with the outer face at rest
G_PRONG = (1.7, 3.3)            # prong |s| span (1.0 mm gap to the 1.4 mm strip)
SLOT_W, SLOT_L = 6.7, G_E + 0.4
TAIL_SLOT_W = 2.0
FLEX_E = 10.0                   # MPa, Siraya TDS
TRAVEL = 5.0
BOTTLE = 65.0


def gap_for_phi(phi):
    return 2 * (GEAR_A - TIP_IN) - 2 * LC * math.sin(math.radians(phi))


def phi_for_gap(g):
    return math.degrees(math.asin((2 * (GEAR_A - TIP_IN) - g) / (2 * LC)))


PHI_SHUT = phi_for_gap(0.0)
PHI_FULL = phi_for_gap(-2 * TRAVEL)


def grommet_profile(part="all"):
    """2D profile in (s, a): s along the jaw, a outward toward the object (a=0 at the front plate)."""
    ring = circ(0, G_AC, G_RO).difference(circ(0, G_AC, G_RO - G_T))
    ring = ring.difference(sbox(-G_PRONG[0], -1, G_PRONG[0], G_AC - 2.0))       # strip channel
    body = [ring, sbox(G_PRONG[0], 0, G_RO, 1.0), sbox(-G_RO, 0, -G_PRONG[0], 1.0),
            smooth(sbox(-4.2, G_TIP - 1.7, 4.2, G_TIP), 0, 0.6)]
    for sg in (-1, 1):
        p0, p1 = G_PRONG
        prong = Polygon([(sg * p0, 0.3), (sg * p1, 0.3), (sg * p1, -2.5), (sg * 4.1, -2.6),
                         (sg * 2.9, -4.6), (sg * p0, -4.6)])
        body.append(prong)
    strip = sbox(-0.7, G_TAIL, 0.7, G_AC + G_RO - G_T + 0.3)
    if part == "body":
        return smooth(unary_union(body), 0.3, 0)
    if part == "tail":
        return sbox(-0.7, G_TAIL, 0.7, 0.0)
    return smooth(unary_union(body + [strip]), 0.3, 0)


def make_grommet(part="all"):
    """Grommet solid, local frame: x = s, y = a, z = extrusion (centred)."""
    prof = grommet_profile(part)
    return Pos(0, 0, -G_E / 2) * prism(prof, 0, G_E, spline=False)


def grommet_sites(side):
    """(x, y, z) of each grommet's front-plate centre at phi = 0, head frame; side -1 left / +1 right."""
    y = -side * (-GEAR_A + YJ_FRONT[1])
    return [(FA0[0] + u, y, z) for z in ROWS_Z for u in COLS_U]


def grommet_proxy(side):
    """One solid per jaw enclosing every grommet's free shape (front of the jaw only) - light for checks."""
    boxes = [box(x - G_RO, x + G_RO, y - (0 if side < 0 else G_TIP), y + (G_TIP if side < 0 else 0), z - G_E / 2, z + G_E / 2)
             for x, y, z in grommet_sites(side)]
    out = boxes[0]
    for b in boxes[1:]:
        out = out + b
    return out


def place_grommets(g, side):
    out = []
    for x, y, z in grommet_sites(side):
        loc = Pos(x, y, z) if side < 0 else Pos(x, y, z) * Rot(0, 0, 180)
        out.append(loc * g)
    return Compound(children=out)


# ============================== RIGID PARTS ===================================
def _crank(side):
    a, f = (0.0, side * GEAR_A), (LC, side * GEAR_A)
    arm = hull(circ(*a, 9.5), circ(*f, 5.5))
    for x0, x1, r0, r1 in ((20, 31, 2.6, 2.2), (38, 49, 2.2, 1.9)):
        arm = arm.difference(hull(circ(x0, side * GEAR_A, r0), circ(x1, side * GEAR_A, r1)))
    return smooth(arm, 0, 1.0)


def make_gear_cranks():
    ga = prism(involute_gear(GEAR_M, GEAR_Z, 0, -GEAR_A, 90.0, backlash=BL), 0, GEAR_T, spline=False)
    gb = prism(involute_gear(GEAR_M, GEAR_Z, 0, GEAR_A, 90.0, backlash=BL), 0, GEAR_T, spline=False)
    ga = ga + prism(_crank(-1), 0, GEAR_T, fillet=0.6)
    gb = gb + prism(_crank(1), 0, GEAR_T, fillet=0.6)
    ga = ga - horn_holes_z(0, -GEAR_A, 0, GEAR_T, cb_depth=3.0) - cyl_z(LC, -GEAR_A, v1.M3_FREE / 2, -1, GEAR_T + 1)
    gb = gb - cyl_z(0, GEAR_A, v1.M4_FREE / 2, -1, GEAR_T + 1) - cyl_z(LC, GEAR_A, v1.M3_FREE / 2, -1, GEAR_T + 1)
    return ga, gb


def make_idler():
    p = hull(circ(*I_L, 5.0), circ(*FI0, 5.0))
    for x0, x1 in ((I_L[0] + 10, I_L[0] + 26), (I_L[0] + 34, FI0[0] - 10)):
        p = p.difference(hull(circ(x0, I_L[1], 1.8), circ(x1, I_L[1], 1.8)))
    s = prism(smooth(p, 0, 0.8), -12.5, -6.0, fillet=0.6)
    return s - cyl_z(*I_L, v1.M3_FREE / 2, -13, -5) - cyl_z(*FI0, M3_TAP / 2, -13, -5)


def xz_poly(poly, y0, y1):
    """Like xz_plate but keeps straight edges exact (slots must stay rectangular)."""
    pl = Plane(origin=(0, y1, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
    geoms = list(poly.geoms) if hasattr(poly, "geoms") else [poly]
    solids = [prism(g, 0, y1 - y0, spline=False) for g in geoms]
    return pl.location * (solids[0] if len(solids) == 1 else Compound(children=solids))


def make_jaw_left():
    x0, yb = FA0[0], FA0[1]
    out = smooth(sbox(x0 + PADDLE_U[0], PADDLE_Z[0], x0 + PADDLE_U[1], PADDLE_Z[1]), 0, 4)
    slots, chans, tails = [], [], []
    for u in COLS_U:
        x = x0 + u
        chans.append(smooth(sbox(x - 5.2, ROWS_Z[-1] - 5.0, x + 5.2, ROWS_Z[0] + 5.0), 0, 3))
        for z in ROWS_Z:
            slots.append(sbox(x - SLOT_W / 2, z - SLOT_L / 2, x + SLOT_W / 2, z + SLOT_L / 2))
            tails.append(sbox(x - TAIL_SLOT_W / 2, z - SLOT_L / 2, x + TAIL_SLOT_W / 2, z + SLOT_L / 2))
    Y = lambda yj: yb + yj  # noqa: E731
    jaw = xz_poly(out.difference(unary_union(slots)), Y(YJ_FRONT[0]), Y(YJ_FRONT[1]))
    jaw = jaw + xz_poly(out.difference(unary_union(chans)), Y(YJ_CORE[0]), Y(YJ_CORE[1]) + 0.01)
    jaw = jaw + xz_poly(out.difference(unary_union(tails)), Y(YJ_BACK[0]), Y(YJ_BACK[1]) + 0.01)
    mouth = unary_union([sbox(x0 + u - SLOT_W / 2 - 0.4, z - SLOT_L / 2, x0 + u + SLOT_W / 2 + 0.4, z + SLOT_L / 2)
                         for u in COLS_U for z in ROWS_Z])            # relief for the grommet's root fillet
    jaw = jaw - xz_poly(mouth, Y(YJ_FRONT[1]) - 0.45, Y(YJ_FRONT[1]) + 0.1)
    hang = smooth(sbox(x0 + 6, PADDLE_Z[1] - 1.5, x0 + 30, -0.5), 0, 3).difference(
        smooth(hull(circ(x0 + 13, -8.5, 2.6), circ(x0 + 23, -8.5, 2.6)), 0, 0))
    jaw = jaw + xz_plate(hang, Y(YJ_BACK[0]), Y(YJ_FRONT[1]), fillet=0.6)
    tab = smooth(hull(circ(*FI0, 5.5), circ(*FA0, 5.5), sbox(x0 + 6, Y(YJ_BACK[0]), x0 + 30, Y(YJ_FRONT[1]))), 0, 1.5)
    jaw = jaw + prism(tab, -5.5, -0.5, fillet=0.8)
    jaw = jaw - cyl_z(*FA0, M3_TAP / 2, -6.5, 0.5) - cyl_z(*FI0, v1.M3_FREE / 2, -6.5, 0.5)
    for k in range(17):                                  # 4 mm scale ticks on the outer top edge
        xt = x0 + PADDLE_U[0] + 3 + 4 * k
        if x0 + 5 < xt < x0 + 31:
            continue
        jaw = jaw - box(xt - 0.3, xt + 0.3, Y(YJ_BACK[0]) - 0.1, Y(YJ_BACK[0]) + 1.2, PADDLE_Z[1] - 1.8, PADDLE_Z[1] + 0.1)
    return jaw


# ============================== POSES & CHECKS ================================
def grip_pose(P, phi):
    p = math.radians(phi)
    dx, dy = LC * math.cos(p) - LC, LC * math.sin(p)
    return {
        "gear_a": rot_about_z(0, -GEAR_A, phi) * P["gear_a"], "gear_b": rot_about_z(0, GEAR_A, -phi) * P["gear_b"],
        "idler_l": rot_about_z(*I_L, phi) * P["idler_l"], "idler_r": rot_about_z(I_L[0], -I_L[1], -phi) * P["idler_r"],
        "jaw_l": Pos(dx, dy, 0) * P["jaw_l"], "jaw_r": Pos(dx, -dy, 0) * P["jaw_r"],
        "btn_l": Pos(dx, dy, 0) * P["btn_l"], "btn_r": Pos(dx, -dy, 0) * P["btn_r"],
    }


def object_x(phi):
    return LC * math.cos(math.radians(phi)) + (COLS_U[0] + COLS_U[-1]) / 2


def run_checks(P):
    rep = {"grip": [], "arm": [], "yaw": []}
    lift_srv = v1.lift_servo_loc() * P["servo"]
    grip_srv = v1.grip_servo_loc() * P["servo"]
    yaw_srv = yaw_servo_loc() * P["servo"]
    fixed = {"head": P["head"], "cowl": P["cowl"], "grip_servo": grip_srv}
    phi_b = phi_for_gap(BOTTLE)
    for phi in (PHI_OPEN, phi_b, 0.0, PHI_SHUT, PHI_FULL):
        g = {**fixed, **grip_pose(P, phi)}
        if abs(phi - phi_b) < 1e-6:
            g["bottle"] = cyl_z(object_x(phi), 0, BOTTLE / 2 - 0.3, -150, 70)
        names = list(g)
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                a, b = names[i], names[j]
                if {a, b} <= set(fixed):
                    continue
                if {a, b} == {"btn_l", "btn_r"} and phi >= PHI_SHUT - 0.01:
                    continue                       # grommets pressing each other is the point
                if phi == PHI_FULL and "btn" in a + b:
                    continue                       # squeezed state: grommet geometry is the free shape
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
            rot = {"main_link": main, "follower_link": foll, "head": hd["head"], "jaw_l": hd["jaw_l"],
                   "jaw_r": hd["jaw_r"], "btn_l": hd["btn_l"], "btn_r": hd["btn_r"]}
            if th == 0.0:
                rot.update({"base": P["base"], "lift_servo": lift_srv})
            for fn, fs in {"pedestal": P["pedestal"], "yaw_servo": yaw_srv, "pinion": pin}.items():
                for rn, rs in rot.items():
                    rep["yaw"].append({"theta": th, "yaw": yaw, "a": fn, "b": rn, "mm3": round(vol(fs, R * rs), 2)})
    return rep


# ============================== MAIN ==========================================
def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "out_v3")
    for d in ("stl", "viewer"):
        os.makedirs(os.path.join(out, d), exist_ok=True)
    t0 = time.time()
    P = {}
    for name, fn in (("servo", servo_dummy), ("base", make_base_turntable), ("pedestal", make_pedestal),
                     ("pinion", make_pinion), ("spacer", make_spacer), ("main_link", v1.make_main_link),
                     ("follower_link", v1.make_follower_link), ("head", make_head_v2), ("cowl", v1.make_cowl),
                     ("idler_l", make_idler), ("jaw_l", make_jaw_left), ("grommet", make_grommet),
                     ("grommet_body", lambda: make_grommet("body")), ("grommet_tail", lambda: make_grommet("tail"))):
        P[name] = fn()
        print(f"built {name:14s} vol={P[name].volume/1000:6.2f} cm3 valid={P[name].is_valid} t={time.time()-t0:5.1f}s")
    P["gear_a"], P["gear_b"] = make_gear_cranks()
    P["idler_r"] = mirror(P["idler_l"], about=Plane.XZ)
    P["jaw_r"] = mirror(P["jaw_l"], about=Plane.XZ)
    P["btn_l_full"] = place_grommets(P["grommet"], -1)
    P["btn_r_full"] = place_grommets(P["grommet"], 1)
    P["btn_l"] = grommet_proxy(-1)          # envelope used by the collision checks
    P["btn_r"] = grommet_proxy(1)
    print(f"built gears/mirrors/grommet arrays  t={time.time()-t0:5.1f}s")
    fit = vol(P["jaw_l"], P["btn_l_full"])
    print(f"grommet fit in jaw (should be ~0): {fit:.2f} mm3")

    rep = run_checks(P)
    allc = rep["grip"] + rep["arm"] + rep["yaw"]
    bad = [r for r in allc if not (r["mm3"] < 1.0)]
    rep["collisions"] = bad
    rep["grommet_fit_mm3"] = round(fit, 2)
    print(f"checks: {len(allc)} pairs, {len(bad)} with overlap >1 mm3  t={time.time()-t0:5.1f}s")
    for r in bad:
        print("   OVERLAP", r)

    # ring stiffness: thin ring under diametral load, delta = 0.149 P R^3 / (E I); clamped back ~1.5x stiffer
    rm = G_RO - G_T / 2
    inertia = G_E * G_T ** 3 / 12
    k_g = 1.5 / (0.149 * rm ** 3 / (FLEX_E * inertia))
    rho, rho_f = 1.15e-3, 1.2e-3
    mass = {k: round(P[k].volume * rho, 1) for k in ("head", "cowl", "gear_a", "gear_b", "idler_l", "jaw_l",
                                                       "main_link", "follower_link")}
    mass["grommet"] = round(P["grommet"].volume * rho_f, 2)
    head_g = (mass["head"] + mass["cowl"] + mass["gear_a"] + mass["gear_b"] + 2 * mass["idler_l"]
              + 2 * mass["jaw_l"] + 40 * mass["grommet"] + 60)
    arm_cm = (ARM_L - HEAD_PX) / 10
    bx = object_x(phi_for_gap(BOTTLE))
    torque = (head_g * (arm_cm + 0.5) + 560 * (arm_cm + bx / 10)
              + (mass["main_link"] + mass["follower_link"]) * ARM_L / 20) / 1000
    rep.update({"mass_g": mass, "head_group_g": round(head_g), "lift_torque_kgcm_500ml": round(torque, 1),
                "gap_open_mm": round(gap_for_phi(PHI_OPEN), 1), "phi_open": PHI_OPEN,
                "phi_shut": round(PHI_SHUT, 2), "phi_full_squeeze": round(PHI_FULL, 2),
                "phi_bottle65": round(phi_for_gap(BOTTLE), 2), "grommet_k_N_per_mm_est": round(k_g, 2),
                "grommet_travel_mm": TRAVEL, "grommets_per_jaw": len(COLS_U) * len(ROWS_Z),
                "contact_area_per_jaw_mm2": round((PADDLE_U[1] - PADDLE_U[0]) * (PADDLE_Z[1] - PADDLE_Z[0]))})
    print(f"open {gap_for_phi(PHI_OPEN):.1f} mm | grommet k~{k_g:.2f} N/mm x {TRAVEL} mm | head {head_g:.0f} g | "
          f"lift torque {torque:.1f} kg*cm | grommet {mass['grommet']} g")

    # ---- exports ----
    lift_srv = v1.lift_servo_loc() * P["servo"]
    grip_srv = v1.grip_servo_loc() * P["servo"]
    h0 = Pos(*head_origin(0))
    world = {"pedestal": P["pedestal"], "yaw_servo": yaw_servo_loc() * P["servo"], "pinion": P["pinion"],
             "base": P["base"], "lift_servo": lift_srv, "main_link": P["main_link"],
             "follower_link": P["follower_link"], "head": h0 * P["head"], "cowl": h0 * P["cowl"],
             "grip_servo": h0 * grip_srv}
    for n in ("gear_a", "gear_b", "idler_l", "idler_r", "jaw_l", "jaw_r"):
        world[n] = h0 * P[n]
    for n, s in world.items():
        export_stl(s, os.path.join(out, "viewer", f"{n}.stl"), tolerance=0.06, angular_tolerance=0.25)
    for n in ("grommet_body", "grommet_tail"):
        export_stl(P[n], os.path.join(out, "viewer", f"{n}.stl"), tolerance=0.03, angular_tolerance=0.2)
    asm = [s.moved(Location()) for s in world.values()] + [h0 * P["btn_l_full"], h0 * P["btn_r_full"]]
    export_step(Compound(children=asm), os.path.join(out, "clamp_arm_v3_assembly.step"))
    printable = {"jaw_left": P["jaw_l"], "jaw_right": P["jaw_r"], "gear_A_crank_60": P["gear_a"],
                 "gear_B_crank_60": P["gear_b"], "idler_link_60_x2": P["idler_l"],
                 "FLEX_grommet_x40": Pos(0, 0, G_E / 2) * P["grommet"]}
    sizes = {}
    for n, s in printable.items():
        export_stl(s, os.path.join(out, "stl", f"{n}.stl"), tolerance=0.015, angular_tolerance=0.1)
        export_step(s.moved(Location()), os.path.join(out, "stl", f"{n}.step"))
        bb = s.bounding_box()
        sizes[n] = [round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)]
    rep["part_size_mm"] = sizes
    meta = {"ARM_L": ARM_L, "HEAD_PX": HEAD_PX, "HEAD_G1Z": v1.HEAD_G1Z, "S2": S2, "GEAR_A": GEAR_A,
            "YAW_XY": YAW_XY, "PIN_XY": PIN_XY, "YAW_RATIO": YAW_RATIO, "YAW_MAX": YAW_MAX,
            "LC": LC, "I_L": I_L, "TIP_IN": TIP_IN, "PHI_OPEN": PHI_OPEN, "PHI_FULL": PHI_FULL,
            "G_TIP": G_TIP, "TRAVEL": TRAVEL, "K_G": round(k_g, 3), "BOTTLE": BOTTLE,
            "sites_l": grommet_sites(-1), "sites_r": grommet_sites(1),
            "obj_u": (COLS_U[0] + COLS_U[-1]) / 2, "obj_z": (ROWS_Z[0] + ROWS_Z[-1]) / 2,
            "head_origin_0": head_origin(0), "report": rep}
    with open(os.path.join(out, "report.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print(f"done in {time.time()-t0:.1f}s -> {os.path.abspath(out)}")


if __name__ == "__main__":
    main()
