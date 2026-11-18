"""Checks for Kelvin. Writes out/checks.json and docs/checks.json.

    python cad/checks.py        (run build.py first: it reads out/parts and print_kit)

Most of the dial is checked in the deck frame (the pot's axis is then vertical); the hull, the battery and the TRX
plugs are moved into it.
"""
import json
import sys
from math import radians, degrees, cos, sin, tan, atan2, hypot, pi
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import params as P  # noqa: E402
import common as C  # noqa: E402
import dial as Dl  # noqa: E402
import build as Bd  # noqa: E402
from cadlib import mesh, man, overlap, islands, rotz, shift, TOL, box, cyl  # noqa: E402

PARTS = C.OUT / "parts"
PLATE = (211.68, 118.37, 220.0)
t = radians(P.TILT)
M = np.array([[1, 0, 0, 0], [0, cos(t), -sin(t), 0], [0, sin(t), cos(t), P.Z0], [0, 0, 0, 1]])
MINV = np.linalg.inv(M)
E_RESIN = 2000.0                                             # MPa, a tough resin (assumed; datasheets 1.5-2.5 GPa)


def load(name):
    m = trimesh.load(str(PARTS / f"{name}.stl"))
    m.merge_vertices()
    if not m.is_watertight:
        m = trimesh.load(str(PARTS / f"{name}.stl"))
        m.merge_vertices(digits_vertex=4)
    m.remove_unreferenced_vertices()
    assert m.is_watertight, name
    return m


def to_deck(m):
    return m.copy().apply_transform(MINV)


def to_world(m):
    return m.copy().apply_transform(M)


def place(m, i, deg):
    return rotz(m, P.XP[i], 0.0, deg)


def unreachable(mk, isl):
    bad = []
    for (z, area) in isl:
        sec = mk.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if sec is None:
            continue
        p2, tf = sec.to_planar()
        for poly in p2.polygons_full:
            if abs(poly.area - area) > 0.005:
                continue
            c = poly.representative_point()
            pt3 = trimesh.transform_points([[c.x, c.y, 0]], tf)[0]
            if len(mk.ray.intersects_location([pt3 - [0, 0, 0.12]], [[0, 0, -1]])[0]):
                bad.append((z, area))
    return bad


def section2d(m, z):
    from shapely.geometry import Polygon as SP
    from shapely.ops import unary_union
    sec = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    polys = []
    for e in sec.discrete:
        if len(e) > 3:
            polys.append(SP(e[:, :2]).buffer(0))
    return unary_union(polys)


def main():
    res = {}
    world = {f.stem: load(f.stem) for f in sorted(PARTS.glob("*.stl"))}
    deckf = {k: to_deck(v) for k, v in world.items()}           # everything in the deck frame

    # 1. print files
    kit = {}
    for name in Bd.KIT_PARTS:
        mk = trimesh.load(str(C.KIT / f"{name}.stl"))
        isl = islands(mk)
        ext = sorted(mk.extents[:2])
        kit[name] = dict(watertight=bool(mk.is_watertight and mk.body_count == 1), islands=len(isl),
                         islands_not_reachable_from_plate=unreachable(mk, isl), volume_ml=round(mk.volume / 1000, 2),
                         size_mm=[round(float(v), 1) for v in mk.extents],
                         fits_plate=bool(ext[1] <= PLATE[0] - 8 and ext[0] <= PLATE[1] - 8 and mk.extents[2] <= PLATE[2] - 10))
    res["print_files"] = kit

    # 2. nothing overlaps (world frame), except the intended fits
    intended = {("driver", "board_pot"): f"the driver's {P.LANDS} lands pressed onto the pot's knurl ({P.LAND_INT} mm a side)",
                ("stop", "deck"): f"the pawl's tip pressed {P.PAWL_PRELOAD} mm into a tooth's valley (its spring preload)",
                ("board_out_header", "plug"): "the OUT pins inside the servo plugs",
                ("power_wires", "board_pcb"): "soldered to B's IN pads", ("jumper_wires", "board_pcb"): "soldered to the IN pads",
                ("power_wires", "board_in"): "soldered to B's IN pads", ("jumper_wires", "board_in"): "soldered to the IN pads",
                ("battery_lead", "trx_female"): "the lead goes into the female plug", ("jumper_wires", "power_wires"):
                "both pairs soldered to B's IN pads", ("power_wires", "trx_male"): "the male plug's solder joints"}

    def why(a, b):
        for (p, q), w in intended.items():
            if (a.startswith(p) and b.startswith(q)) or (b.startswith(p) and a.startswith(q)):
                return w
        return None
    names = sorted(world)
    hits, ok = [], []
    for ii, a in enumerate(names):
        for b in names[ii + 1:]:
            if a.startswith("board_") and b.startswith("board_"):
                continue
            if a[-2] == "_" and b[-2] == "_" and a[-1] != b[-1] and a[-1] in "AB" and b[-1] in "AB":
                continue
            v = overlap(world[a], world[b])
            if v > TOL:
                w = why(a, b)
                (ok if w else hits).append([a, b, round(v, 3)] + ([w] if w else []))
    res["static_overlaps"] = hits
    res["intended_overlaps"] = ok

    # 3. the sweep (deck frame), stops at the ends of the range; 4. the coupling with the pot's axis FLOAT off
    knob0, disc0, drv0 = (mesh(f()) for f in (Dl.knob_local, Dl.disc_local, Dl.driver_local))
    stop0 = {k: mesh(Pos0 * Dl.stop_local(k)) for k, Pos0 in (("min", Dl.Pos(0, 0, Dl.STOP_LIFT)),
                                                              ("max", Dl.Pos(0, 0, Dl.STOP_LIFT)))}
    body0 = {k: mesh(Dl.Pos(0, 0, Dl.STOP_LIFT) * Dl.stop_local(k, pawl=False)) for k in ("min", "max")}
    deck_d = deckf["deck"]
    sweep, float_hits = {}, {}
    for i in range(2):
        m = P.MODULES[i]
        ends = {"stop_at_1000": shift(rotz(stop0["min"], 0, 0, Dl.stop_rot("min", 1000)), P.XP[i]),
                "stop_at_2000": shift(rotz(stop0["max"], 0, 0, Dl.stop_rot("max", 2000)), P.XP[i])}
        fixed = {k: v for k, v in deckf.items() if not k.endswith("_" + P.MODULES[1 - i]) and not
                 any(k.startswith(p) for p in ("knob", "disc", "driver", "stop"))}
        fixed.pop(f"board_pot_{m}")
        fixed.update(ends)
        for us in np.arange(1000, 2000.1, 25):
            a = C.psi(us)
            mv = {"knob": place(shift(knob0, P.XP[i]), i, a), "disc": place(shift(disc0, P.XP[i]), i, a),
                  "driver": place(shift(drv0, P.XP[i]), i, a)}
            for k1, v1 in mv.items():
                for n, f in fixed.items():
                    v = overlap(v1, f)
                    if v > TOL:
                        key = f"{m}: {k1} x {n}"
                        sweep[key] = max(sweep.get(key, 0), round(v, 3))
        offs = [(P.FLOAT * cos(radians(a)), P.FLOAT * sin(radians(a))) for a in range(0, 360, 45)]
        potw = mesh(C.LOC(i) * C.board_local()["pot"])
        for (dx, dy) in offs:
            for us in np.arange(1000, 2000.1, 125):
                a = C.psi(us)
                ca, sa = cos(radians(a)), sin(radians(a))
                v_ = -dx * sa + dy * ca
                mv = {"knob": place(shift(knob0, P.XP[i]), i, a),
                      "disc": shift(place(shift(disc0, P.XP[i]), i, a), -v_ * sa, v_ * ca),
                      "driver": shift(place(shift(drv0, P.XP[i]), i, a), dx, dy), "pot": shift(potw, dx, dy)}
                for p1, p2 in [("knob", "disc"), ("knob", "driver"), ("disc", "driver"), ("knob", "pot"), ("disc", "pot")]:
                    v = overlap(mv[p1], mv[p2])
                    if v > TOL:
                        key = f"{m}: {p1} x {p2}"
                        float_hits[key] = max(float_hits.get(key, 0), round(v, 3))
                for p1 in ("disc", "driver", "pot"):
                    v = overlap(mv[p1], deck_d)
                    if v > TOL:
                        key = f"{m}: {p1} x deck"
                        float_hits[key] = max(float_hits.get(key, 0), round(v, 3))
    res["sweep"] = dict(steps_per_module=41, stops_at="1000 and 2000", collisions=sweep)
    res["coupling_float"] = dict(float_mm=P.FLOAT, offsets=8, steps=9, collisions=float_hits)

    # 5. the stop, exactly: at every tick, either side, the arm's flat side lies on the stop's face (2D, at the arm's
    #    mid-height); and in 3D: free just inside a limit, blocked just past it
    from shapely import affinity
    zm = (P.ARM_Z[0] + P.ARM_Z[1]) / 2
    arm = Dl.arm_shape()
    face = {k: section2d(stop0[k], zm) for k in stop0}
    worst_gap, worst_overlap = 0.0, 0.0
    for us in P.TICKS:
        arm_r = affinity.rotate(arm, C.psi(us), origin=(0, 0))
        for k in ("min", "max"):
            s = affinity.rotate(face[k], Dl.stop_rot(k, us), origin=(0, 0))
            worst_gap = max(worst_gap, arm_r.distance(s))
            worst_overlap = max(worst_overlap, arm_r.intersection(s).area)
    three_d = []
    km = knob0
    for lo, hi in ((1150, 1850), (1000, 2000), (1475, 1525)):
        smin = rotz(stop0["min"], 0, 0, Dl.stop_rot("min", lo))
        smax = rotz(stop0["max"], 0, 0, Dl.stop_rot("max", hi))

        def hit(us, s):
            return overlap(rotz(km, 0, 0, C.psi(us)), s)
        three_d.append(dict(limits_us=[lo, hi], at_min_free=hit(lo + 0.5, smin) < TOL,
                            past_min_blocked=hit(lo - 3, smin) > 0.01, at_max_free=hit(hi - 0.5, smax) < TOL,
                            past_max_blocked=hit(hi + 3, smax) > 0.01))
    res["stop"] = dict(ticks=len(P.TICKS), step_us=P.STEP_US, arm_to_face_gap_max_mm=round(worst_gap, 4),
                       arm_into_face_max_mm2=round(worst_overlap, 5), three_d=three_d)

    # 6. the one-way pawl: seated, pushed away from the arm it hits the steep face at once; pushed toward the arm it
    #    meets only the gentle ramp; the jaws bear on the dovetail; the saddle never touches the rail
    rail0 = mesh(Dl.rail_local())
    one_way = []
    for k, us in (("min", 1150), ("max", 1850), ("min", 1500), ("max", 1000)):
        r0 = Dl.stop_rot(k, us)
        out = 1.0 if k == "min" else -1.0
        v0 = overlap(rotz(stop0[k], 0, 0, r0), rail0)
        v_out = overlap(rotz(stop0[k], 0, 0, r0 + out * 0.3), rail0) - v0
        v_in = overlap(rotz(stop0[k], 0, 0, r0 - out * 0.3), rail0) - v0
        b0 = overlap(rotz(body0[k], 0, 0, r0), rail0)
        b_up = overlap(shift(rotz(body0[k], 0, 0, r0), 0, 0, 0.1), rail0)
        one_way.append(dict(kind=k, us=us, seated_preload_mm3=round(v0, 3), push_away_extra_mm3=round(v_out, 3),
                            push_toward_extra_mm3=round(v_in, 3), locks=v_out > 4 * max(v_in, 0.002),
                            body_free=b0 < TOL, captive_up_0_1mm=b_up > 0.001))
    (x0, y0, z0), (x1, y1, z1), tip_z = Dl.pawl_points("min")
    L = hypot(hypot(x1 - x0, y1 - y0), z1 - z0)
    theta = degrees(atan2(z0 - z1, hypot(x1 - x0, y1 - y0)))
    d_perp = (P.TOOTH_H + P.PAWL_PRELOAD) * cos(radians(theta))
    I = P.PAWL_W * P.PAWL_T ** 3 / 12
    p_buckle = pi ** 2 * E_RESIN * I / (0.7 * L) ** 2
    torque = 300.0                                            # N mm: a hard twist of a 24 mm knob (assumed)
    f_stop = torque / ((P.JAW_R[0] + P.R_OUT_T) / 2)
    ramp = degrees(atan2(P.TOOTH_H, radians(P.P_DEG) * Dl.pawl_r("min")))
    res["one_way"] = dict(cases=one_way, pawl_len_mm=round(L, 2), strut_angle_deg=round(theta, 1),
                          ramp_deg=round(ramp, 1), steep_face_deg=90.0,
                          click_strain_pct=round(100 * 3 * P.PAWL_T * d_perp / (2 * L ** 2), 2),
                          strut_buckles_at_N=round(p_buckle, 1), stop_force_at_0_3_Nm_N=round(f_stop, 1),
                          strut_force_N=round(f_stop / cos(radians(theta)), 1),
                          safety_factor=round(p_buckle * cos(radians(theta)) / f_stop, 2),
                          tip_contact_stress_MPa=round(f_stop / (P.PAWL_W * P.TOOTH_H), 1))

    # 7. the bayonet: the knob cannot come out over the range; with the stops on the rail its arm cannot get back
    #    to the front gap, so it is captive; pointed at the front (no stops yet) it drops in
    def free_lugs(knob_turn):
        out = []
        for (ac, aw) in P.LUGS:
            c = (ac + knob_turn) % 360
            for (nc, nw) in P.LUGS:
                n = (nc + P.INSERT_ANG - 90.0) % 360
                wn = nw + 2 * np.degrees(0.3 / P.LUG_R)
                d = (c - n + 180) % 360 - 180
                if abs(d) + aw / 2 <= wn / 2:
                    out.append(ac)
        return out
    held = all(len(free_lugs(C.psi(us))) < len(P.LUGS) for us in np.arange(990, 2010.1, 1.0))
    res["bayonet"] = dict(held_over_range=held, both_free_at_insert=len(free_lugs(P.INSERT_ANG - 90.0)) == len(P.LUGS),
                          insert_angle_outside_range=not (P.ang_of_us(2000) <= P.INSERT_ANG <= P.ang_of_us(1000)),
                          lug_under_bearing_mm=round(P.LUG_R - P.BEARING_D / 2, 2))
    res.update(assembly_checks(world, deckf, knob0, disc0, drv0, stop0, body0))
    res.update(body_checks(world, deckf))
    out = json.dumps(res, indent=1)
    (C.OUT / "checks.json").write_text(out)
    (C.ROOT / "docs" / "checks.json").write_text(out)
    print(out)


def assembly_checks(world, deckf, knob0, disc0, drv0, stop0, body0):
    """It goes together from above, the right way up, in the build guide's order."""
    res = {}
    steps = []
    placed = {"hull": deckf["hull"]}

    def drop(name, m, path, ignore=(), frame=None):
        worst, at = 0.0, None
        for (dx, dy, dz) in path:
            mm = shift(m, dx, dy, dz)
            for n, f in placed.items():
                if any(n.startswith(g) for g in ignore):
                    continue
                v = overlap(mm, f)
                if v > worst:
                    worst, at = v, [n, round(dx, 2), round(dy, 2), round(dz, 2)]
        steps.append(dict(part=name, free=worst < TOL, worst=round(worst, 3), at=at))
        placed[name] = m

    down = [(0, 0, z) for z in np.arange(40.0, -0.01, -0.5)]
    for i in range(2):
        m = P.MODULES[i]
        bd = deckf[f"board_pcb_{m}"]
        for k in C.board_local():
            if k != "pcb":
                bd = bd + deckf[f"board_{k}_{m}"]
        drop(f"tester {m}", bd, down)
    # the male plug, straight down (world) into its cradle
    male_w = world["trx_male"]
    worst = 0.0
    for z in np.arange(30.0, -0.01, -0.5):
        worst = max(worst, overlap(shift(male_w, 0, 0, z), world["hull"]))
    steps.append(dict(part="male TRX plug (straight down into the dock)", free=worst < TOL, worst=round(worst, 3), at=None))
    placed["male TRX"] = deckf["trx_male"]
    for k in ("power_wires", "jumper_wires"):
        placed[k] = deckf[k]
    drop("deck (along its own axis onto the three seats)", deckf["deck"], [(0, 0, z) for z in np.arange(30, -0.01, -0.25)])
    for i in range(2):
        m = P.MODULES[i]
        kn = place(shift(knob0, P.XP[i]), i, P.INSERT_ANG - 90.0)
        drop(f"knob {m} (arm at the front)", kn, down)
        worst = 0.0
        for deg in np.arange(P.INSERT_ANG - 90.0, -0.1, -5.0):
            kk = place(shift(knob0, P.XP[i]), i, deg)
            for n, f in placed.items():
                if not n.startswith("knob"):
                    worst = max(worst, overlap(kk, f))
        steps.append(dict(part=f"knob {m} turned to 1500", free=worst < TOL, worst=round(worst, 3), at=None))
        placed[f"knob {m} (arm at the front)"] = shift(knob0, P.XP[i])
        drop(f"disc {m}", deckf[f"disc_{m}"], down)
        drop(f"driver {m}", deckf[f"driver_{m}"], down, ignore=(f"tester {m}",))
        steps[-1]["note"] = "pressed onto the pot's knurl: the shaft itself is not counted"
    # the stops: lowered onto the rail in the window at the front, then slid out of it toward the arm (clicking)
    for i in range(2):
        m = P.MODULES[i]
        for k, us in (("min", Dl.DEFAULT_LIMITS[0]), ("max", Dl.DEFAULT_LIMITS[1])):
            if k == "min":
                r_start = P.WINDOW[0] - P.JAW_DEG0 + 0.8
            else:
                r_start = P.WINDOW[1] - 0.8 + P.JAW_DEG0 - 360.0
            r0 = Dl.stop_rot(k, us)
            path = [(r_start, z) for z in np.arange(12.0, -0.01, -0.5)]
            path += [(r, 0.0) for r in np.arange(r_start, r0, -1.0 if k == "min" else 1.0)] + [(r0, 0.0)]
            w_body, w_all = 0.0, 0.0
            for (r, z) in path:
                b = shift(rotz(body0[k], 0, 0, r), P.XP[i], 0, z)
                s_ = shift(rotz(stop0[k], 0, 0, r), P.XP[i], 0, z)
                for n, f in placed.items():
                    w_body = max(w_body, overlap(b, f))
                    if not n.startswith("deck"):
                        w_all = max(w_all, overlap(s_, f))
            steps.append(dict(part=f"stop {k} {m}: lowered in the window, slid out and clicked along to {us}",
                              free=w_body < TOL and w_all < TOL, worst=round(max(w_body, w_all), 3), at=None,
                              note="the pawl rides the teeth: the saddle and jaws are checked against the deck"))
            placed[f"stop {k} {m}"] = shift(rotz(stop0[k], 0, 0, r0), P.XP[i])
    res["assembly_from_above"] = steps
    return res


def body_checks(world, deckf):
    res = {}
    hull, deck = world["hull"], world["deck"]
    # 8. the Kelvin clamp: the deck touches the hull only at the three balls; nudged 0.25 mm down or sideways it
    #    still touches nothing else
    mask = None
    for k, (x, y) in P.KELVIN.items():
        c = to_world(mesh(cyl(x, y, -10, P.T + 5, 2 * (P.BALL_R + 1.6))))
        mask = c if mask is None else mask.union(c)
    other = man(to_deck(world["deck"]))
    clear = {}
    for name, (dx, dy, dz) in {"down": (0, 0, -0.25), "left": (-0.3, 0, 0), "right": (0.3, 0, 0),
                               "front": (0, -0.3, 0), "back": (0, 0.3, 0)}.items():
        d = to_world(shift(to_deck(deck), dx, dy, dz))
        v = ((man(d) - man(mask)) ^ man(hull)).volume()
        clear[name] = round(v, 4)
    seat_contacts = {k: round(overlap(world["deck"], world["hull"]), 4) for k in ["all"]}
    res["kelvin"] = dict(contacts={"cone": 3, "vee": 2, "flat": 1}, constrained_dof=6, bolts=3,
                         deck_hull_overlap_mm3=seat_contacts["all"],
                         nudged_touches_elsewhere_mm3=clear,
                         ball_contact_height_over_seat_mm=round(P.SEAT_TOP - (P.BALL_ZC - P.BALL_R * cos(radians(45))), 2),
                         bolt_tip_below_nut_mm=round(P.NUT_Z - (P.T - P.BOLT_L), 2))
    # 9. the battery slides in from the left; only the catch's bump is in its way (the catch flexes)
    pack = world["battery"]
    c = P.CATCH
    zone = mesh(box(c["x"][0] - 1, c["x"][1], P.TUN_Y[0] - 3, P.TUN_Y[0] + 1.5, 0, 30))
    hull_nozone = trimesh.Trimesh(*(lambda r: (r.vert_properties[:, :3], r.tri_verts))(
        (man(hull) - man(zone)).to_mesh()))
    w_other, w_bump = 0.0, 0.0
    for dx in np.arange(-100.0, 0.01, 2.0):
        pm = shift(pack, dx)
        w_other = max(w_other, overlap(pm, hull_nozone), overlap(pm, deck))
        w_bump = max(w_bump, overlap(pm, hull))
    seated_hold = overlap(shift(pack, -0.6), hull) > 0.01
    bump_depth = c["rise"] + 0.4 - (P.TUN_Y[0] + 0.4 - P.TUN_Y[0])
    res["battery"] = dict(slides_in_free_but_catch=w_other < TOL, catch_interference_mm=round(bump_depth, 2),
                          held_by_catch=seated_hold, tunnel_inside_mm=[round(P.PACK_X[1] - P.PACK_X[0], 1),
                                                                       round(P.TUN_Y[1] - P.TUN_Y[0], 1)],
                          catch_strain_pct=round(100 * 1.5 * c["t"] * bump_depth / (c["x"][1] - c["x"][0]) ** 2, 2))
    # 10. the TRX dock: the female plug pulls straight out backward (power off) and goes back in
    fem = world["trx_female"]
    w = 0.0
    for dy in np.arange(0.0, 30.01, 1.0):
        fm = shift(fem, 0, dy)
        w = max(w, overlap(fm, hull), overlap(fm, deck))
    res["dock"] = dict(female_pulls_out_backward_free=w < TOL,
                       male_free=overlap(world["trx_male"], hull) < TOL and overlap(world["trx_male"], deck) < TOL,
                       plugs_mm=[P.TRX_L, P.TRX_W, P.TRX_H])
    # 11. servo plugs clear
    res["servo_plugs"] = {m: round(max(overlap(world[f"plug_{m}"], hull), overlap(world[f"plug_{m}"], deck)), 3)
                          for m in P.MODULES}
    # 12. numbers
    sel_def = P.SEL_GAP + 0.25 + 0.3
    _, _, zf = P.to_world(0, P.Y_FRONT, P.T)
    _, _, zb = P.to_world(0, P.Y_BACK, P.T)
    res["numbers"] = dict(size_mm=[round(2 * P.X_SIDE, 1), round(P.Y_BACK - P.Y_FRONT, 1)],
                          height_front_back_mm=[round(zf, 1), round(zb, 1)], tilt_deg=P.TILT,
                          knob_top_over_deck_mm=P.KNOB_H, dial_turn_deg_1000_2000=P.POT_DEG, step_us=P.STEP_US,
                          float_mm=P.FLOAT, shaft_room_above_mm=round(P.DRV_BORE_TOP - P.SHAFT_TOP, 2),
                          select_tongue_strain_pct=round(100 * 1.5 * P.SEL_T * sel_def / P.SEL_LEN ** 2, 2),
                          bolts=3, window_deg=[round(a, 2) for a in P.WINDOW])
    return res


if __name__ == "__main__":
    main()
