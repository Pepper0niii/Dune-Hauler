"""Checks for Kelvin. Writes out/checks.json and docs/checks.json.

    python cad/checks.py        (run build.py first: it reads out/parts and print_kit)

Most of the dial is checked in the deck frame (the pot's axis is then vertical); the hull, the battery and the TRX
plugs are moved into it.
"""
import json
import sys
from math import radians, degrees, cos, sin
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import params as P  # noqa: E402
import common as C  # noqa: E402
import dial as Dl  # noqa: E402
import body as Bo  # noqa: E402
import build as Bd  # noqa: E402
from cadlib import mesh, man, overlap, islands, rotz, shift, TOL, cyl  # noqa: E402

PARTS = C.OUT / "parts"
PLATE = (211.68, 118.37, 220.0)
t = radians(P.TILT)
M = np.array([[1, 0, 0, 0], [0, cos(t), -sin(t), 0], [0, sin(t), cos(t), P.Z0], [0, 0, 0, 1]])
MINV = np.linalg.inv(M)
E_RESIN = 2000.0                                             # MPa, a tough resin (assumed; datasheets 1.5-2.5 GPa)
TWIST = 300.0                                                # N mm: a hard twist of a 24 mm knob (assumed)
PULL = 7.0                                                   # mm: the battery's plug pulled back off the male plug


def load(name):
    m = trimesh.load(str(PARTS / f"{name}.stl"))
    m.merge_vertices()
    if not m.is_watertight:
        m = trimesh.load(str(PARTS / f"{name}.stl"))
        m.merge_vertices(digits_vertex=4)
    m.remove_unreferenced_vertices()
    assert m.is_watertight, name
    return m


def wmesh(shape, tol=0.02):
    """A closed mesh of a build123d shape (its vertices merged), or an error: an open mesh would read as no overlap."""
    m = mesh(shape, tol)
    if not m.is_watertight:
        m.merge_vertices(digits_vertex=4)
        m.remove_unreferenced_vertices()
    assert m.is_watertight, "open mesh"
    return m


def to_deck(m):
    return m.copy().apply_transform(MINV)


def to_world(m):
    return m.copy().apply_transform(M)


def place(m, i, deg):
    return rotz(m, P.XP[i], 0.0, deg)


def rotx(m, y, z, deg):
    """Turn a mesh about the line parallel to x through (y, z): positive lifts what is behind (larger y)."""
    return m.copy().apply_transform(trimesh.transformations.rotation_matrix(radians(deg), [1, 0, 0], [0, y, z]))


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


def worst(m, others, ignore=()):
    v, at = 0.0, None
    for n, f in others.items():
        if any(n.startswith(g) for g in ignore):
            continue
        o = overlap(m, f)
        if o > v:
            v, at = o, n
    return v, at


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
                ("stop", "deck"): f"the stops' leaf springs' feet pressed {P.LEAF['preload']} mm into the band's top "
                                  "(their preload)",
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
    knob0, disc0, drv0 = (wmesh(f()) for f in (Dl.knob_local, Dl.disc_local, Dl.driver_local))
    stop0 = wmesh(Dl.stop_local(), 0.01)
    body0 = wmesh(Dl.stop_local(False), 0.01)
    deck_d = deckf["deck"]
    sweep, float_hits = {}, {}
    for i in range(2):
        m = P.MODULES[i]
        ends = {"stop_at_1000": shift(rotz(stop0, 0, 0, Dl.stop_rot("min", 1000)), P.XP[i]),
                "stop_at_2000": shift(rotz(stop0, 0, 0, Dl.stop_rot("max", 2000)), P.XP[i])}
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
        potw = wmesh(C.LOC(i) * C.board_local()["pot"])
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

    # 5. the stop, exactly: at every tick, either side, the arm's flat side lies on the stop's end face (2D, at the
    #    arm's mid-height); and in 3D: free just inside a limit, blocked just past it
    from shapely import affinity
    zm = (P.ARM_Z[0] + P.ARM_Z[1]) / 2
    arm = Dl.arm_shape()
    face = section2d(stop0, zm)
    worst_gap, worst_overlap = 0.0, 0.0
    for us in P.TICKS:
        arm_r = affinity.rotate(arm, C.psi(us), origin=(0, 0))
        for k in ("min", "max"):
            s = affinity.rotate(face, Dl.stop_rot(k, us), origin=(0, 0))
            worst_gap = max(worst_gap, arm_r.distance(s))
            worst_overlap = max(worst_overlap, arm_r.intersection(s).area)
    three_d = []
    for lo, hi in ((1150, 1850), (1000, 2000), (1475, 1525)):
        smin = rotz(stop0, 0, 0, Dl.stop_rot("min", lo))
        smax = rotz(stop0, 0, 0, Dl.stop_rot("max", hi))

        def hit(us, s):
            return overlap(rotz(knob0, 0, 0, C.psi(us)), s)
        three_d.append(dict(limits_us=[lo, hi], at_min_free=hit(lo + 0.5, smin) < TOL,
                            past_min_blocked=hit(lo - 3, smin) > 0.01, at_max_free=hit(hi - 0.5, smax) < TOL,
                            past_max_blocked=hit(hi + 3, smax) > 0.01))
    res["stop"] = dict(ticks=len(P.TICKS), step_us=P.STEP_US, arm_to_face_gap_max_mm=round(worst_gap, 4),
                       arm_into_face_max_mm2=round(worst_overlap, 5), three_d=three_d)

    # 6. the latch: locked, a stop cannot turn either way beyond its play (its teeth hit the notches' walls); lifted
    #    0.1 mm its lips hit the band (captive); pressed, it slides over the whole band touching nothing; its leaf
    #    springs are the only thing pressed into the rail
    rail0 = wmesh(Dl.rail_local(), 0.01)
    deck_local = shift(deck_d, -P.XP[0])
    play = 2 * P.PLAY
    cases = []
    for k, us in (("min", 1150), ("max", 1850), ("min", 1000), ("max", 2000), ("min", 1500), ("max", 1500)):
        r0 = Dl.stop_rot(k, us)
        push = 1.0 if k == "min" else -1.0                    # the way the arm pushes it
        b = lambda r, dz=0.0: shift(rotz(body0, 0, 0, r), 0, 0, dz)     # noqa: E731
        cases.append(dict(kind=k, us=us, seated_free=overlap(b(r0), rail0) < TOL,
                          pushed_0_1deg_blocked=overlap(b(r0 + push * 0.1), rail0) > 0.001,
                          back_within_play_free=overlap(b(r0 - push * (play - 0.05)), rail0) < TOL,
                          back_past_play_blocked=overlap(b(r0 - push * (play + 0.1)), rail0) > 0.001,
                          lifted_0_1mm_blocked=overlap(b(r0, 0.1), rail0) > 0.001,
                          leaf_preload_mm3=round(overlap(rotz(stop0, 0, 0, r0), rail0), 3)))
    for c in cases:
        c["locks"] = all(c[x] for x in ("seated_free", "pushed_0_1deg_blocked", "back_within_play_free",
                                        "back_past_play_blocked", "lifted_0_1mm_blocked")) and c["leaf_preload_mm3"] > 0.01
    dz_p = -(P.PRESS_D + 0.05)
    lo_r, hi_r = P.WINDOW[1] - 360.0 + 0.3, P.WINDOW[0] - P.STOP_DEG - 0.3
    pressed = max(overlap(shift(rotz(body0, 0, 0, r), 0, 0, dz_p), deck_local)
                  for r in np.arange(lo_r, hi_r + 0.01, 1.7))
    # the leaf springs: cantilevers from the end walls; bent by their preload, by a press and by a press to the deck
    leaves = []
    for (r0_, r1_, ar, at, f0, f1) in Dl.leaf_spans():
        rm = (r0_ + r1_) / 2
        foot_c = at - (1 if at > ar else -1) * P.LEAF["foot"] / 2
        L = radians(abs(foot_c - ar)) * rm
        wd, tt = r1_ - r0_, P.LEAF["t"]
        k_ = E_RESIN * wd * tt ** 3 / (4 * L ** 3)
        d_n, d_x = P.LEAF["preload"] + P.PRESS_D, P.LEAF["preload"] + P.PRESS_MAX
        leaves.append(dict(length_mm=round(L, 2), width_mm=round(wd, 2), strain_pct_press=round(100 * 1.5 * tt * d_n / L ** 2, 2),
                           strain_pct_to_deck=round(100 * 1.5 * tt * d_x / L ** 2, 2),
                           force_N_preload=round(k_ * P.LEAF["preload"], 2), force_N_press=round(k_ * d_n, 2)))
    f_stop = TWIST / ((P.STOP_R[0] + P.STOP_R[1]) / 2)
    tooth_area = P.TOOTH_REACH * P.TOOTH_H
    tooth_root = radians(2 * P.TOOTH_A) * P.JAW_FACE[0] * P.TOOTH_H
    n_teeth = 2 * len(P.STOP_TEETH)
    res["latch"] = dict(cases=cases, play_deg=play, play_us=round(play / P.US_DEG, 2), pressed_slides_free=pressed < TOL,
                        pressed_worst_mm3=round(pressed, 4), press_mm=P.PRESS_D, press_to_deck_mm=P.PRESS_MAX,
                        teeth=n_teeth, notches=len(P.notch_angles()), leaves=leaves,
                        stop_force_at_twist_N=round(f_stop, 1), tooth_bearing_MPa=round(f_stop / (n_teeth * tooth_area), 1),
                        tooth_shear_MPa=round(f_stop / (n_teeth * tooth_root), 1))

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


DECK_TILT = 4.0                                              # the deck goes in tongue first, its back this many deg up
COVER_TILT = 5.0


def deck_path():
    """(deg, dy, dz) steps that bring the deck in: tilted back-up about the dome, lowered 3 mm behind its place, slid
    forward (the tongue into the pocket), then swung down onto the balls."""
    steps = [(DECK_TILT, 3.0, z) for z in np.arange(30.0, 0.04, -0.5)] + [(DECK_TILT, 3.0, 0.05)]
    steps += [(DECK_TILT, y, 0.05) for y in np.arange(3.0, -0.01, -0.25)]
    steps += [(a, 0.0, 0.05 * a / DECK_TILT) for a in np.arange(DECK_TILT, -0.01, -0.25)]
    return steps


def cover_path():
    """(deg, dy, dz): the cover tilted back-up about its lip's front edge, lowered 4 mm behind its place, slid forward
    (the lip under the deck's back edge), then swung down: its snaps click."""
    steps = [(COVER_TILT, 4.0, z) for z in np.arange(30.0, 0.04, -0.5)] + [(COVER_TILT, 4.0, 0.05)]
    steps += [(COVER_TILT, y, 0.05) for y in np.arange(4.0, -0.01, -0.25)]
    steps += [(a, 0.0, 0.05 * a / COVER_TILT) for a in np.arange(COVER_TILT, -0.01, -0.25)]
    return steps


def assembly_checks(world, deckf, knob0, disc0, drv0, stop0, body0):
    """It goes together from above, the right way up, in the build guide's order."""
    res = {}
    steps = []
    placed = {"hull": deckf["hull"]}

    def drop(name, m, path, ignore=()):
        w_, at = 0.0, None
        for (dx, dy, dz) in path:
            v, n = worst(shift(m, dx, dy, dz), placed, ignore)
            if v > w_:
                w_, at = v, [n, round(dx, 2), round(dy, 2), round(dz, 2)]
        steps.append(dict(part=name, free=w_ < TOL, worst=round(w_, 3), at=at))
        placed[name] = m

    def swing(name, m, path, pivot, ignore=()):
        w_, at = 0.0, None
        for (a, dy, dz) in path:
            v, n = worst(shift(rotx(m, pivot[0], pivot[1], a), 0, dy, dz), placed, ignore)
            if v > w_:
                w_, at = v, [n, round(a, 2), round(dy, 2), round(dz, 2)]
        steps.append(dict(part=name, free=w_ < TOL, worst=round(w_, 3), at=at))
        placed[name] = m

    down = [(0, 0, z) for z in np.arange(40.0, -0.01, -0.5)]
    for i in range(2):
        m = P.MODULES[i]
        bd = deckf[f"board_pcb_{m}"]
        for k in C.board_local():
            if k != "pcb":
                bd = bd + deckf[f"board_{k}_{m}"]
        drop(f"tester {m}", bd, down)
    # the male plug, straight down (world) into the notch in the compartment's front wall
    male_w = world["trx_male"]
    w_ = max(overlap(shift(male_w, 0, 0, z), world["hull"]) for z in np.arange(30.0, -0.01, -0.5))
    steps.append(dict(part="male TRX plug (straight down into the notch in the compartment's wall)", free=w_ < TOL,
                      worst=round(w_, 3), at=None))
    placed["male TRX"] = deckf["trx_male"]
    for k in ("power_wires", "jumper_wires"):
        placed[k] = deckf[k]
    fr = P.FRONT
    swing("deck (tongue first into the front wall, then swung down onto the two balls)", deckf["deck"], deck_path(),
          (fr["dome_y"], fr["top"] - fr["t"]))
    for i in range(2):
        m = P.MODULES[i]
        kn = place(shift(knob0, P.XP[i]), i, P.INSERT_ANG - 90.0)
        drop(f"knob {m} (arm at the front)", kn, down)
        w_ = 0.0
        for deg in np.arange(P.INSERT_ANG - 90.0, -0.1, -5.0):
            kk = place(shift(knob0, P.XP[i]), i, deg)
            w_ = max([w_] + [overlap(kk, f) for n, f in placed.items() if not n.startswith("knob")])
        steps.append(dict(part=f"knob {m} turned to 1500", free=w_ < TOL, worst=round(w_, 3), at=None))
        placed[f"knob {m} (arm at the front)"] = shift(knob0, P.XP[i])
        drop(f"disc {m}", deckf[f"disc_{m}"], down)
        drop(f"driver {m}", deckf[f"driver_{m}"], down, ignore=(f"tester {m}",))
        steps[-1]["note"] = "pressed onto the pot's knurl: the shaft itself is not counted"
    # the stops: lowered onto the neck in the window at the front, pressed down, slid out to their places, let go
    dz_p = -(P.PRESS_D + 0.05)
    r_win = (P.WINDOW[0] + P.WINDOW[1]) / 2 - P.STOP_DEG / 2
    for i in range(2):
        m = P.MODULES[i]
        for k, us in (("min", Dl.DEFAULT_LIMITS[0]), ("max", Dl.DEFAULT_LIMITS[1])):
            r0 = Dl.stop_rot(k, us)
            r0 = r0 + 360.0 if k == "max" and r0 < r_win else r0
            path = [(r_win, z) for z in np.arange(12.0, dz_p, -0.5)] + [(r_win, dz_p)]
            path += [(r, dz_p) for r in np.arange(r_win, r0, -1.0 if r0 < r_win else 1.0)] + [(r0, dz_p)]
            path += [(r0, z) for z in np.arange(dz_p, 0.001, 0.1)] + [(r0, 0.0)]
            w_body, w_all = 0.0, 0.0
            for (r, z) in path:
                b = shift(rotz(body0, 0, 0, r), P.XP[i], 0, z)
                s_ = shift(rotz(stop0, 0, 0, r), P.XP[i], 0, z)
                for n, f in placed.items():
                    w_body = max(w_body, overlap(b, f))
                    if not n.startswith("deck"):
                        w_all = max(w_all, overlap(s_, f))
            steps.append(dict(part=f"stop {k} {m}: lowered in the window, pressed, slid to {us}, let go",
                              free=w_body < TOL and w_all < TOL, worst=round(max(w_body, w_all), 3), at=None,
                              note="its leaf springs ride on the band: the rest of it is checked against the deck"))
            placed[f"stop {k} {m}"] = shift(rotz(stop0, 0, 0, r0), P.XP[i])
    # the battery straight down (in the world: it drops) into its compartment, the battery's plug down behind the
    # male one and slid onto it (along the plugs' axis, level in the world)
    def w2d(wy, wz):
        return (0.0, wy * cos(t) + wz * sin(t), -wy * sin(t) + wz * cos(t))
    drop("battery (straight down into the compartment)", deckf["battery"],
         [w2d(0, z) for z in np.arange(30.0, -0.01, -0.5)])
    fem = deckf["trx_female"]
    drop("battery's TRX plug (down behind the male plug, slid onto it)", fem,
         [w2d(6.0, z) for z in np.arange(30.0, -0.01, -0.5)] + [w2d(y, 0) for y in np.arange(6.0, -0.01, -0.5)])
    placed["battery_lead"] = deckf["battery_lead"]
    # the cover, without its snaps' bumps (they flex as they pass the back wall: see body_checks)
    cov = to_deck(wmesh(C.DECK * Bo.cover(bumps=False)))
    y_front = Bo.cover_outline().bounds[1]
    swing("cover (lip under the deck's back edge, then swung down until its snaps click)", cov, cover_path(),
          (y_front - P.COVER["lip_reach"], Bo.bay_wall_top()), ignore=("battery_lead",))
    steps[-1]["note"] = "its two snaps' bumps are checked in body_checks (they flex past the wall)"
    res["assembly_from_above"] = steps
    return res


def body_checks(world, deckf):
    res = {}
    hull, deck = world["hull"], world["deck"]
    # 8. the Kelvin clamp: the deck touches the hull only at its three contacts (two balls, the tongue on the dome);
    #    nudged 0.25 mm down, 0.3 mm sideways or 0.1 mm up it still touches nothing else
    fr = P.FRONT
    masks = [cyl(x, y, -10, P.T + 5, 2 * (P.BALL_R + 1.6)) for (x, y) in P.KELVIN.values()]
    masks.append(cyl(0, fr["dome_y"], -10, P.T + 5, fr["dome_d"] + 2.0))
    mask = None
    for c in masks:
        mc = to_world(wmesh(c))
        mask = mc if mask is None else mask.union(mc)
    clear = {}
    for name, (dx, dy, dz) in {"down": (0, 0, -0.25), "left": (-0.3, 0, 0), "right": (0.3, 0, 0),
                               "front": (0, -0.3, 0), "back": (0, 0.3, 0), "up": (0, 0, 0.1)}.items():
        d = to_world(shift(to_deck(deck), dx, dy, dz))
        v = ((man(d) - man(mask)) ^ man(hull)).volume()
        clear[name] = round(v, 4)
    roof = overlap(to_world(shift(to_deck(deck), 0, 0, fr["roof_gap"] + 0.05)), hull) > 0.001
    res["kelvin"] = dict(contacts={"cone": 3, "vee": 2, "dome (flat)": 1}, constrained_dof=6, bolts=len(P.KELVIN),
                         bolts_at_front=0, deck_hull_overlap_mm3=round(overlap(deck, hull), 4),
                         nudged_touches_elsewhere_mm3=clear, lifted_caught_by_roof=roof, roof_gap_mm=fr["roof_gap"],
                         ball_contact_height_over_seat_mm=round(P.SEAT_TOP - (P.BALL_ZC - P.BALL_R * cos(radians(45))), 2),
                         bolt_tip_below_nut_mm=round(P.NUT_Z - (P.T - P.BOLT_L), 2))
    # 9. the cover: rests on the compartment's wall and the ledges; its lip is caught by the deck if it is lifted;
    #    each snap's bump reaches into the back wall (the strip flexes as it passes, then sits in its groove)
    cov = world["cover"]
    cov_nb = wmesh(C.DECK * Bo.cover(bumps=False))
    lip_gap = P.COVER["lip_gap"]
    c = P.COVER
    L = c["snap_x"][1] - c["snap_x"][0]
    interf = c["bump"] - P.DECK_GAP
    I_ = (P.T - P.Z_DU) * c["snap_w"] ** 3 / 12
    k_s = 3 * E_RESIN * I_ / L ** 3
    res["cover"] = dict(cover_hull_mm3=round(overlap(cov, hull), 4), cover_deck_mm3=round(overlap(cov, deck), 4),
                        lifted_free_mm=round(lip_gap - 0.05, 2),
                        lifted_free=overlap(to_world(shift(to_deck(cov_nb), 0, 0, lip_gap - 0.05)), deck) < TOL,
                        lifted_caught_by_deck=overlap(to_world(shift(to_deck(cov_nb), 0, 0, lip_gap + 0.1)), deck) > 0.001,
                        snaps=2, bump_into_wall_mm=round(interf, 2), groove_mm=c["groove"],
                        snap_strip_mm=[L, c["snap_w"], round(P.T - P.Z_DU, 1)],
                        snap_strain_pct=round(100 * 1.5 * c["snap_w"] * interf / L ** 2, 2),
                        snap_force_N=round(k_s * interf, 2), bumps_clear_in_grooves=overlap(cov, hull) < TOL)
    # 10. the battery: its compartment's inside, and the cover over it; the battery's plug pulls straight back off the
    #     male plug (power off) touching nothing
    fem = world["trx_female"]
    w = 0.0
    for dy in np.arange(0.0, PULL + 0.01, 0.5):
        fm = shift(fem, 0, dy)
        w = max(w, overlap(fm, hull), overlap(fm, deck), overlap(fm, cov))
    pack = world["battery"]
    res["battery"] = dict(compartment_inside_mm=[round(2 * (P.X_SIDE - P.WALL), 1), round(P.BAY_Y[1] - P.BAY_Y[0], 1)],
                          pack_mm=[P.BATT_L, P.BATT_W, P.BATT_H], pack_free=max(overlap(pack, hull), overlap(pack, cov),
                                                                              overlap(pack, deck)) < TOL,
                          plug_pulls_back_free=w < TOL, plug_pull_mm=PULL, male_in_bay_mm=round(P.TRX_Y[1] - P.TRX_FEMALE - P.BAY_Y[0], 1),
                          male_free=max(overlap(world["trx_male"], hull), overlap(world["trx_male"], deck),
                                        overlap(world["trx_male"], cov)) < TOL,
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
                          knob_top_over_deck_mm=P.KNOB_H, stop_top_over_deck_mm=round(P.STOP_TOP - P.T, 2),
                          dial_turn_deg_1000_2000=P.POT_DEG, step_us=P.STEP_US,
                          float_mm=P.FLOAT, shaft_room_above_mm=round(P.DRV_BORE_TOP - P.SHAFT_TOP, 2),
                          select_tongue_strain_pct=round(100 * 1.5 * P.SEL_T * sel_def / P.SEL_LEN ** 2, 2),
                          bolts=len(P.KELVIN), window_deg=[round(a, 2) for a in P.WINDOW])
    return res


if __name__ == "__main__":
    main()
