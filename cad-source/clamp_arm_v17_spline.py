#!/usr/bin/env python3
"""
Project Clamp v17 - direct-spline variant of the left claw (jaw_left).

v17's jaw_left is screwed to the round metal disc on the grip servo's output (4 x M3 x 12). This variant fits straight
onto the servo's toothed output shaft instead:
  * a 20 mm x 4 mm hub in exactly the space the disc used to fill, with a 25-tooth spline socket (the RDS3225 output is
    a 25T spline, the standard "Futaba 3F" size: 5.92 mm over the teeth, 5.30 mm at the roots). The hub's top face sits
    on the same shoulder of the shaft the disc sat on, so the claw stays at the same height and still meshes with
    jaw_right;
  * one countersunk M3 x 12 from below, through the claw, into the shaft's own centre hole (the disc's screw hole);
  * no disc on the grip servo's other side either: the head leaves the stub there free (checked below).
Both gripper versions get it (silicone claw and crab claw), plus spline_test: three sockets 0.00 / 0.05 / 0.10 mm
larger per side (1-3 notches). The claws use the middle one.

    python clamp_arm_v17_spline.py      # adds the variant to print_kit/*/gripper_*/ and tough_resin/spline_test.stl
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm_v17 as V17  # noqa: E402
from shapely.geometry import Polygon  # noqa: E402
from clamp_arm import box, cyl_z  # noqa: E402

V16, Y, Z = V17.V16, V17.Y, V17.Z

SPLINE_N, SPLINE_OD, SPLINE_ROOT = 25, 5.92, 5.30      # 25T "3F" servo spline: over the teeth / at the roots
SPLINE_CLR = 0.05                                      # per side, on top of the nominal sizes (resin holes print small)
SPLINE_TRY = (0.00, 0.05, 0.10)
HUB_Z = (Y.GEAR_T, Y.GEAR_T + V17.DISC_T)             # z 8..12: where the disc was; top face on the shaft's shoulder
SOCKET_FLOOR = HUB_Z[0] - 0.7                          # room below the shaft's end
CENTRE_SCREW = 12                                      # M3 x 12 countersunk, head flush at z 0
HEAD_TOP = 0.0


def spline_star(cx, cy, clr):
    """Socket outline: 25 tooth tips and roots, `clr` larger per side than the shaft."""
    ro, ri = SPLINE_OD / 2 + clr, SPLINE_ROOT / 2 + clr
    pts = []
    for k in range(2 * SPLINE_N):
        a = math.pi * k / SPLINE_N
        r = ro if k % 2 == 0 else ri
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return Polygon(pts)


def finish_spline(k, side, clr=SPLINE_CLR):
    """Left claw only: hub where the disc was, spline socket, one centre screw from below."""
    if side > 0:
        return _finish_v17(k, side)
    px, py = Y.PA
    k = k + cyl_z(px, py, Z.DISC_R, HUB_Z[0] - 0.01, HUB_Z[1])
    k = k - Y.prism(spline_star(px, py, clr), SOCKET_FLOOR, HUB_Z[1] + 0.5, spline=False)
    k = k - cyl_z(px, py, V16.FREE_R, -8, SOCKET_FLOOR + 0.1)
    k = k - cyl_z(px, py, V16.CS_R + 0.15, -8, HEAD_TOP) - V16.countersink((px, py, HEAD_TOP), 1, "z")
    return k


_finish_v17 = V16.finish_claw


def build_variants():
    Y.finish_claw = finish_spline
    V16.finish_claw = finish_spline
    try:
        sil = Y.make_claw_silicone(-1)
        crab = Y.make_claw_teeth(-1)
    finally:
        Y.finish_claw = _finish_v17
        V16.finish_claw = _finish_v17
    return sil, crab


def make_spline_test():
    """Three hubs on a bar, sockets 0.00 / 0.05 / 0.10 mm larger per side; 1-3 notches. Push each onto the servo's
    output (disc removed): the right one goes on by hand with no wobble."""
    g = box(-3.0, 29.0, -3.0, 3.0, 0.0, 3.0)                        # bar ends inside the end hubs (no tangent faces)
    for k, c in enumerate(SPLINE_TRY):
        x = 13.0 * k                                                # 1 mm between hubs: no tangent cylinders
        g = g + cyl_z(x, 0.0, 6.0, 0.0, 7.0)
        g = g - Y.prism(spline_star(x, 0.0, c), 2.0, 7.5, spline=False) - cyl_z(x, 0.0, 1.7, -1, 3)
        for n in range(k + 1):
            g = g - box(x - 1.2 + 1.2 * n - 0.6 * k, x - 0.6 + 1.2 * n - 0.6 * k, 5.4, 7.0, 6.0, 7.5)
    return g


def servo_no_discs(round_shaft=False):
    """Grip servo with both discs off: case, the shaft shoulder (as far as the disc's inner face), the 25T spline
    to its end at the disc's outer face. round_shaft: the spline as a plain cylinder at its root diameter - the parts
    of the servo that don't turn with the claw look the same at every angle, so the travel check uses this."""
    sv = box(Z.BODY_X[0], Z.BODY_X[1], Z.BODY_Y[0], Z.BODY_Y[1], Z.BODY_Z[0], Z.BODY_Z[1])
    shoulder = Z.FACE - V17.DISC_T                        # 23.8 from the axis centre
    for sg in (1, -1):
        sv = sv + cyl_z(0, 0, 4.0, *sorted((sg * 19.9, sg * shoulder)))
        if round_shaft:
            sv = sv + cyl_z(0, 0, SPLINE_ROOT / 2 - 0.01, *sorted((sg * shoulder, sg * Z.FACE)))
        else:
            sv = sv + Y.prism(spline_star(0, 0, -0.0), *sorted((sg * shoulder, sg * Z.FACE)), spline=False)
    return sv


def run():
    import trimesh
    from build123d import export_stl, Location
    from shapely.geometry import Point  # noqa: F401
    sil, crab = build_variants()
    test = make_spline_test()
    rep = {"spline": {"teeth": SPLINE_N, "od": SPLINE_OD, "root": SPLINE_ROOT, "clearance_per_side": SPLINE_CLR, "test": SPLINE_TRY},
           "hub": {"d": 2 * Z.DISC_R, "z": HUB_Z}, "centre_screw": f"M3 x {CENTRE_SCREW} countersunk, head at z {HEAD_TOP}",
           "volumes_cm3": {"jaw_left_spline_silicone": round(sil.volume / 1000, 2), "jaw_left_spline_crab": round(crab.volume / 1000, 2),
                           "spline_test": round(test.volume / 1000, 2)}}
    print("built", rep["volumes_cm3"], "valid", sil.is_valid, crab.is_valid, test.is_valid,
          "solids", len(sil.solids()), len(crab.solids()), len(test.solids()))
    # ---- checks: the claw on the bare shaft, against the head and the other claw over the whole travel ----
    servo = Y.grip_servo_loc() * servo_no_discs(round_shaft=True)        # the spline turns with the claw
    head = Y.make_head()
    jr, jr_t = Y.make_claw_silicone(1), Y.make_claw_teeth(1)
    flex_r = None
    from build123d import mirror, Plane
    flex_r = mirror(Y.W.flex_left(), about=Plane.XZ)
    checks = []
    for opt, claw, others, phis in (("silicone", sil, {"jaw_r": jr, "flex_r": flex_r}, Y.OPTIONS["silicone"][1]),
                                    ("crab", crab, {"jaw_r": jr_t}, Y.OPTIONS["teeth"][1])):
        for phi in phis:
            L = Y.rot_about_z(*Y.PA, phi) * claw
            pairs = {"head": head, "grip_servo (no discs)": servo}
            for n, o in others.items():
                pairs[n] = Y.rot_about_z(*Y.PB, -phi) * o
            for n, o in pairs.items():
                v = (L & o).volume
                checks.append({"opt": opt, "phi": phi, "with": n, "mm3": round(v, 3)})
    # the shaft must sit inside the socket with its tips clear (fit), and the screw path must be clear of plastic
    shaft = Y.prism(spline_star(*Y.PA, 0.0), HUB_Z[0] - 0.2, HUB_Z[1], spline=False)     # teeth in line (claw at its zero)
    screw = cyl_z(*Y.PA, 1.4, HEAD_TOP - 0.5, HEAD_TOP + CENTRE_SCREW)
    fit = {"shaft_vs_crab_mm3": round((shaft & crab).volume, 3), "shaft_vs_silicone_mm3": round((shaft & sil).volume, 3),
           "screw_path_crab_mm3": round((screw & crab).volume, 3), "screw_path_silicone_mm3": round((screw & sil).volume, 3)}
    # room for the stub on the servo's other side: nothing of the head within 10 mm of the axis above the case
    top = Y.GRIP_C + 20.0
    stub_room = cyl_z(*Y.PA, Z.DISC_R + 2.0, top, top + 20.0)
    fit["head_above_servo_top_mm3"] = round((head & stub_room).volume, 3)
    rep["checks"] = checks
    rep["fit"] = fit
    bad = [c for c in checks if c["mm3"] > 1.0]
    print(f"checks: {len(checks)} pairs, {len(bad)} with overlap > 1 mm3", bad)
    print("fit:", fit)
    # ---- export into both kits, pre-oriented like jaw_left ----
    out = {}
    for kit in ("with_swivel", "no_swivel"):
        d = os.path.join(Y.ROOT, "print_kit", kit)
        files = {"gripper_silicone/jaw_left_spline.stl": (sil, [("x", 30)]), "gripper_teeth/jaw_left_spline.stl": (crab, [("y", 45)]),
                 "tough_resin/spline_test.stl": (test, [("x", 20)])}
        ori = json.load(open(os.path.join(d, "orientation.json")))
        for rel, (shape, rots) in files.items():
            fp = os.path.join(d, rel)
            export_stl(shape, fp, tolerance=0.01, angular_tolerance=0.08)
            m = trimesh.load(fp)
            for a, deg in rots:
                m.apply_transform(trimesh.transformations.rotation_matrix(math.radians(deg), {"x": [1, 0, 0], "y": [0, 1, 0]}[a]))
            lo, hi = m.bounds
            m.apply_translation([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])
            m.export(fp)
            ori[rel] = {"rotations": rots, "height_mm": round(float(m.bounds[1][2]), 1),
                        "footprint_mm": [round(float(x), 1) for x in m.extents[:2]], "max_layer_area_mm2": None,
                        "watertight": bool(m.is_watertight)}
            out[f"{kit}/{rel}"] = ori[rel]
        json.dump(ori, open(os.path.join(d, "orientation.json"), "w"), indent=1)
    rep["files"] = out
    for k, v in out.items():
        print("exported", k, v)
    os.makedirs(Y.OUT, exist_ok=True)
    json.dump(rep, open(os.path.join(Y.OUT, "spline_variant.json"), "w"), indent=1)
    from build123d import export_step
    export_step(crab, os.path.join(Y.OUT, "jaw_left_spline_crab.step"))
    export_step(sil, os.path.join(Y.OUT, "jaw_left_spline_silicone.step"))
    export_stl(crab, os.path.join(Y.OUT, "jaw_left_spline_crab_view.stl"), tolerance=0.02)
    export_stl(sil, os.path.join(Y.OUT, "jaw_left_spline_silicone_view.stl"), tolerance=0.02)
    return rep


if __name__ == "__main__":
    run()
