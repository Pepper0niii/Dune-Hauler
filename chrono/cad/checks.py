"""Checks for Chrono. Writes out/checks.json and docs/checks.json.   python cad/checks.py   (after build.py)"""
import json
import sys
from math import radians, degrees, cos, sin, hypot, pi
from pathlib import Path

import numpy as np
import trimesh
from shapely import affinity
from shapely.geometry import Polygon as SP
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
import params as P  # noqa: E402
import common as C  # noqa: E402
import dial as D  # noqa: E402
import body as B  # noqa: E402
import build as Bd  # noqa: E402
from cadlib import mesh, man, overlap, islands, rotz, shift, TOL  # noqa: E402

PARTS = C.OUT / "parts"
PLATE = (211.68, 118.37, 220.0)
E = 2000.0                                                   # MPa, tough resin (assumed)
ZM = P.F + 1.6                                               # mid-height of the latches' heads


def load(name):
    m = trimesh.load(str(PARTS / f"{name}.stl"))
    m.merge_vertices()
    if not m.is_watertight:
        m = trimesh.load(str(PARTS / f"{name}.stl"))
        m.merge_vertices(digits_vertex=4)
    m.remove_unreferenced_vertices()
    assert m.is_watertight, name
    return m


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
    sec = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    return unary_union([SP(e[:, :2]).buffer(0) for e in sec.discrete if len(e) > 3])


def rim2d(kind, rot):
    r0, r1 = (P.IN_RIM if kind == "min" else P.OUT_RIM)
    ann = SP(np.c_[r1 * np.cos(np.linspace(0, 2 * pi, 720)), r1 * np.sin(np.linspace(0, 2 * pi, 720))]).difference(
        SP(np.c_[r0 * np.cos(np.linspace(0, 2 * pi, 720)), r0 * np.sin(np.linspace(0, 2 * pi, 720))]))
    return affinity.rotate(ann.difference(unary_union(D.rim_valleys(kind))), rot, origin=(0, 0))


def main():
    res = {}
    world = {f.stem: load(f.stem) for f in sorted(PARTS.glob("*.stl"))}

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

    # 2. nothing overlaps, except the intended fits
    intended = {("driver", "board_pot"): f"the driver's {P.LANDS} lands on the pot's knurl ({P.LAND_INT} mm a side)",
                ("balance", "bridge"): f"each latch's teeth {P.PRELOAD} mm into its rim's teeth (the leaf springs' preload)",
                ("board_out_header", "plug"): "the OUT pins inside the servo plugs",
                ("power_wires", "board_pcb"): "soldered to B's IN pads", ("jumper_wires", "board_pcb"): "soldered to the IN pads",
                ("power_wires", "board_in"): "soldered to B's IN pads", ("jumper_wires", "board_in"): "soldered to the IN pads",
                ("battery_lead", "trx_female"): "the lead goes into the female plug",
                ("jumper_wires", "power_wires"): "both pairs soldered to B's IN pads", ("power_wires", "trx_male"): "the male plug's solder joints"}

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

    # 3. the sweep, stops at 1000 and 2000; 4. the coupling with the pot's axis FLOAT off
    knob0, crown0, disc0, drv0 = (mesh(f()) for f in (D.knob_body, D.crown, D.disc_local, D.driver_local))
    bal_ends = mesh(D.balance(1000, 2000))
    sweep, float_hits = {}, {}
    for i in range(2):
        m = P.MODULES[i]
        fixed = {k: v for k, v in world.items() if not k.endswith("_" + P.MODULES[1 - i]) and
                 not k.startswith(("knob", "crown", "disc", "driver", "balance"))}
        fixed.pop(f"board_pot_{m}")
        fixed["balance_1000_2000"] = shift(bal_ends, P.XP[i])
        for us in np.arange(1000, 2000.1, 25):
            a = C.psi(us)
            mv = {k: rotz(shift(v, P.XP[i]), P.XP[i], 0, a) for k, v in
                  (("knob", knob0), ("crown", crown0), ("disc", disc0), ("driver", drv0))}
            for k1, v1 in mv.items():
                for n, f in fixed.items():
                    v = overlap(v1, f)
                    if v > TOL:
                        key = f"{m}: {k1} x {n}"
                        sweep[key] = max(sweep.get(key, 0), round(v, 3))
        potw = mesh(C.LOC(i) * C.board_local()["pot"])
        for ang in range(0, 360, 45):
            dx, dy = P.FLOAT * cos(radians(ang)), P.FLOAT * sin(radians(ang))
            for us in np.arange(1000, 2000.1, 125):
                a = C.psi(us)
                ca, sa = cos(radians(a)), sin(radians(a))
                v_ = -dx * sa + dy * ca
                kn = rotz(shift(knob0, P.XP[i]), P.XP[i], 0, a)
                mv = {"knob": kn, "disc": shift(rotz(shift(disc0, P.XP[i]), P.XP[i], 0, a), -v_ * sa, v_ * ca),
                      "driver": shift(rotz(shift(drv0, P.XP[i]), P.XP[i], 0, a), dx, dy), "pot": shift(potw, dx, dy)}
                for p1, p2 in [("knob", "disc"), ("knob", "driver"), ("disc", "driver"), ("knob", "pot"), ("disc", "pot")]:
                    v = overlap(mv[p1], mv[p2])
                    if v > TOL:
                        key = f"{m}: {p1} x {p2}"
                        float_hits[key] = max(float_hits.get(key, 0), round(v, 3))
                for p1 in ("disc", "driver", "pot"):
                    v = overlap(mv[p1], world["bridge"])
                    if v > TOL:
                        key = f"{m}: {p1} x bridge"
                        float_hits[key] = max(float_hits.get(key, 0), round(v, 3))
    res["sweep"] = dict(steps_per_module=41, stops_at="1000 and 2000", collisions=sweep)
    res["coupling_float"] = dict(float_mm=P.FLOAT, offsets=8, steps=9, collisions=float_hits)

    # 5. every tick exact (2D at the arm's mid-height): the arm's flat side lies on the stop's face; 3D at 3 limits
    arm = D.arm_shape()
    worst_gap, worst_in = 0.0, 0.0
    for us in P.TICKS:
        arm_r = affinity.rotate(arm, C.psi(us), origin=(0, 0))
        for k, rot in (("min", D.rot_min(us)), ("max", D.rot_max(us))):
            r0, r1 = P.DOG_R[k]
            a = D.DOG0[k] + rot
            w = degrees(P.DOG["w"] / ((r0 + r1) / 2))
            dog = C.sector(r0, r1, a, a + w) if k == "min" else C.sector(r0, r1, a - w, a)
            worst_gap = max(worst_gap, arm_r.distance(dog))
            worst_in = max(worst_in, arm_r.intersection(dog).area)
    three_d = []
    for lo, hi in ((1150, 1850), (1000, 2000), (1490, 1510)):
        bal = mesh(D.balance(lo, hi))

        def hit(us):
            return overlap(rotz(crown0, 0, 0, C.psi(us)), bal)
        three_d.append(dict(limits_us=[lo, hi], at_min_free=hit(lo + 0.5) < TOL, past_min_blocked=hit(lo - 3) > 0.01,
                            at_max_free=hit(hi - 0.5) < TOL, past_max_blocked=hit(hi + 3) > 0.01))
    res["stop"] = dict(ticks=len(P.TICKS), step_us=P.STEP_US, arm_to_face_gap_max_mm=round(worst_gap, 4),
                       arm_into_face_max_mm2=round(worst_in, 5), three_d=three_d)

    # 6. the latches (2D, at the heads' mid-height): locked, the arm's push runs a rim's steep face into the head;
    #    pressed, the head clears the rim over the whole range
    latch = {}
    for k in ("min", "max"):
        L = P.LATCH[k]
        head_free = section2d(mesh(D.latch_head(k, shift=P.PRELOAD + P.RELEASE)), ZM)
        push = 1.0 if k == "min" else -1.0                   # the way the arm pushes this rim
        rot = D.rot_min if k == "min" else D.rot_max
        locks, free_min = [], 9.9
        head_seat = section2d(mesh(D.latch_head(k, shift=P.PRELOAD)), ZM)     # pushed back by the rim: seated
        for us in (1000, 1150, 1500, 1850, 2000):
            r0 = rot(us)
            base = head_seat.intersection(rim2d(k, r0)).area
            pushed = head_seat.intersection(rim2d(k, r0 + push * 0.1)).area - base
            back = head_seat.intersection(rim2d(k, r0 - push * 0.1)).area - base
            locks.append(dict(us=us, seated_mm2=round(base, 4), push_mm2=round(pushed, 4), back_mm2=round(back, 4),
                              locks=base < 0.05 and pushed > 0.01 and back > 0.01))
        for us in np.arange(990, 2010.1, 2.5):
            free_min = min(free_min, head_free.distance(rim2d(k, rot(us))))
        t, Lb = L["blade_t"], L["blade_len"]
        h = P.BLADE_Z[1] - P.BLADE_Z[0]
        k_spring = 2 * 12 * E * (h * t ** 3 / 12) / Lb ** 3
        d_press = P.PRELOAD + P.RELEASE
        r_face = P.IN_RIM[0] if k == "min" else P.OUT_RIM[1]
        latch[k] = dict(locks=locks, pressed_clear_mm=round(free_min, 3),
                        blade_strain_pct_pressed=round(100 * 3 * t * d_press / Lb ** 2, 2),
                        preload_N=round(k_spring * P.PRELOAD, 2), press_N=round(k_spring * d_press, 2),
                        spring_pull_at_teeth_N=round(spring_torque(P.SPRING_PRE + 270) / r_face, 3))
    res["latches"] = latch

    # 7. the hairspring: strain, torque, the blades never touch over the whole winding range
    L_blade = radians(P.SPRING["span"]) * (P.IN_RIM[1] + P.OUT_RIM[0]) / 2
    clear = []
    for wind in np.linspace(P.SPRING_PRE, P.SPRING_PRE + 270, 7):
        bl = D.spiral_blades(0.0, -wind)
        parts = list(bl.geoms) if hasattr(bl, "geoms") else [bl]
        d = min(parts[0].distance(parts[1]) if len(parts) > 1 else 9.9, 9.9)
        rims = rim2d("min", 0).union(rim2d("max", -wind))
        ends = unary_union([SP(np.c_[np.cos(np.linspace(0, 2 * pi, 360)), np.sin(np.linspace(0, 2 * pi, 360))] *
                               r).buffer(0) for r in (P.IN_RIM[1] + 1.0,)])
        clear.append(dict(wind_deg=round(float(wind), 1), blade_gap_mm=round(d, 3), parts=len(parts)))
    res["hairspring"] = dict(blades=P.SPRING["blades"], blade_mm=[P.SPRING["t"], round(P.SPRING["z"][1] - P.SPRING["z"][0], 2),
                             round(L_blade, 1)], wind_deg=[P.SPRING_PRE, P.SPRING_PRE + 270],
                             strain_max_pct=round(100 * P.SPRING["t"] * radians(P.SPRING_PRE + 270) / (2 * L_blade), 2),
                             torque_Nmm=[round(spring_torque(P.SPRING_PRE), 2), round(spring_torque(P.SPRING_PRE + 270), 2)],
                             clearance=clear)

    # 8. the bayonet: the body cannot come out over the range; the crown's arm can never get back to the front
    def free_lugs(knob_turn):
        out = []
        for (ac, aw) in P.LUGS:
            c = (ac + knob_turn) % 360
            for (nc, nw) in P.LUGS:
                n = (nc + P.INSERT_ANG - 90.0) % 360
                wn = nw + 2 * np.degrees(0.3 / P.LUG_R)
                if abs((c - n + 180) % 360 - 180) + aw / 2 <= wn / 2:
                    out.append(ac)
        return out
    res["bayonet"] = dict(held_over_range=all(len(free_lugs(C.psi(us))) < len(P.LUGS) for us in np.arange(990, 2010.1, 1.0)),
                          both_free_at_insert=len(free_lugs(P.INSERT_ANG - 90.0)) == len(P.LUGS),
                          insert_angle_outside_range=not (P.ang_of_us(2000) <= P.INSERT_ANG <= P.ang_of_us(1000)))
    res.update(assembly_checks(world, knob0, crown0))
    res["servo_plugs"] = {m: round(max(overlap(world[f"plug_{m}"], world["case"]), overlap(world[f"plug_{m}"], world["bridge"])), 3)
                          for m in P.MODULES}
    res["numbers"] = dict(size_mm=[round(2 * P.X_SIDE, 1), round(P.Y_BACK - P.Y_FRONT, 1), round(P.T - P.Z_BOT, 1)],
                          crown_top_over_bridge_mm=round(P.CROWN["z"][1] - P.T, 1), step_us=P.STEP_US,
                          dial_turn_deg=P.POT_DEG, float_mm=P.FLOAT, bolts=len(P.BOLTS),
                          select_strain_pct=round(100 * 1.5 * P.SEL_T * (P.SEL_GAP + 0.55) / P.SEL_LEN ** 2, 2))
    out = json.dumps(res, indent=1)
    (C.OUT / "checks.json").write_text(out)
    (C.ROOT / "docs" / "checks.json").write_text(out)
    print(out)


def spring_torque(wind_deg):
    """N mm: the double hairspring's torque at a wind (beam theory, E assumed)."""
    L_blade = radians(P.SPRING["span"]) * (P.IN_RIM[1] + P.OUT_RIM[0]) / 2
    t, b = P.SPRING["t"], P.SPRING["z"][1] - P.SPRING["z"][0]
    k = P.SPRING["blades"] * E * b * t ** 3 / (12 * L_blade)
    return k * radians(wind_deg)


def assembly_checks(world, knob0, crown0):
    """It goes together from above, the right way up, in the build guide's order."""
    steps, placed = [], {"case": world["case"]}

    def drop(name, m, path, ignore=()):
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
        bd = world[f"board_pcb_{m}"]
        for k in C.board_local():
            if k != "pcb":
                bd = bd + world[f"board_{k}_{m}"]
        drop(f"tester {m}", bd, down)
    back = 20.0                                             # lowered into the bay, then slid through its wall
    drop("male TRX plug (into the bay, slid forward through the wall)", world["trx_male"],
         [(0, back, z) for z in np.arange(30.0, -0.01, -0.5)] + [(0, y, 0) for y in np.arange(back, -0.01, -0.5)])
    for k in ("power_wires", "jumper_wires"):
        placed[k] = world[k]
    drop("bridge", world["bridge"], [(0, 0, z) for z in np.arange(30, -0.01, -0.25)])
    bridge_open = mesh(B.bridge(heads=False))                 # the latches' heads held off (pads pressed)
    placed["bridge"] = bridge_open
    for i in range(2):
        m = P.MODULES[i]
        drop(f"knob body {m} (key at the front)", rotz(shift(knob0, P.XP[i]), P.XP[i], 0, P.INSERT_ANG - 90), down)
        placed[f"knob body {m} (key at the front)"] = shift(knob0, P.XP[i])         # then turned to 1500
        drop(f"balance {m} (pads pressed)", mesh(Pos0(P.XP[i]) * D.balance(1000, 2000)), down)
        for k in ("min", "max"):
            head_free = mesh(Pos0(P.XP[i]) * D.latch_head(k, shift=P.PRELOAD + P.RELEASE))
            w = overlap(head_free, placed[f"balance {m} (pads pressed)"])
            steps.append(dict(part=f"latch {k} {m}: pressed, clear of the rim", free=w < TOL, worst=round(w, 3), at=None))
        placed[f"knob body {m} (key at the front)"] = shift(mesh(D.knob_body(barbs=False)), P.XP[i])
        drop(f"crown {m} (arm at 1500, between the stops)", shift(crown0, P.XP[i]), down)
        steps[-1]["note"] = (f"its lip pushes the body's three fingers in {P.FINGERS['barb']} mm and snaps under their "
                             "barbs (checked against the body without the barbs)")
        placed[f"knob body {m} (key at the front)"] = shift(knob0, P.XP[i])
        drop(f"disc {m}", world[f"disc_{m}"], down)
        drop(f"driver {m}", world[f"driver_{m}"], down, ignore=(f"tester {m}",))
        steps[-1]["note"] = "pressed onto the pot's knurl: the shaft itself is not counted"
    placed["bridge"] = world["bridge"]
    drop("battery (into the bay from above)", world["battery"], down)
    drop("female TRX plug and the pack's lead", world["trx_female"] + world["battery_lead"], down, ignore=("battery",))
    drop("hatch (slid in from the back)", mesh(B.hatch(bump=False)), [(0, y, 0) for y in np.arange(45.0, -0.01, -0.5)])
    res = {"assembly_from_above": steps}
    last = steps[-1]
    last["note"] = "the hatch's detent bump rides over the back wall's notch (it flexes) and clicks in"
    return res


def Pos0(x):
    from build123d import Pos
    return Pos(x, 0, 0)


if __name__ == "__main__":
    main()
