"""Checks for the Analog Servo Tester v9 "Track". Writes out/checks.json and docs/checks.json, prints them.

    python cad/checks.py        (run servo_tester.py first: it reads out/parts and print_kit)

What v8 must show, beyond "nothing overlaps":
  * the pot is never forced: with the pot's axis up to FLOAT mm off the knob's in any direction, the knob, the disc
    and the driver turn through 1000-2000 us without touching each other, the lid or the board;
  * every hole stops the pointer exactly on its tick, from either side, in either row;
  * it goes together from above, the right way up: each part is lowered straight into place, in the build guide's
    order, without touching what is already there.
"""
import json
import sys
from math import radians, cos, sin, hypot
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import servo_tester as D  # noqa: E402
import params as P  # noqa: E402
from cadlib import mesh, overlap, islands, rotz, shift, TOL  # noqa: E402

PARTS = D.OUT / "parts"
PLATE = (211.68, 118.37, 220.0)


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
    """Islands a support from the plate cannot reach (part material right under them)."""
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
            hits = mk.ray.intersects_location([pt3 - [0, 0, 0.12]], [[0, 0, -1]])[0]
            if len(hits):
                bad.append((z, area))
    return bad


def place(m, i, deg):
    """Turn a mesh about module i's pot axis."""
    return rotz(m, P.XP[i], P.POT_Y, deg)


def main():
    res = {}
    body = {k: load(k) for k in ("base", "lid", "door")}
    boards, small, wires = {}, {}, {}
    for i in range(2):
        m = P.MODULES[i]
        for k in D.board_local():
            boards[f"board_{k}_{m}"] = load(f"board_{k}_{m}")
        boards[f"plug_{m}"] = load(f"plug_{m}")
        for k in ("knob", "disc", "driver", "bezel", "stop_min", "stop_max"):
            small[f"{k}_{m}"] = load(f"{k}_{m}")
    for k in ("battery", "battery_lead", "trx", "power_wires", "jumper_wires"):
        wires[k] = load(k)

    # 1. print files: one closed shell; islands in the printing pose a support from the plate reaches; fits the plate
    kit = {}
    for name in D.KIT_PARTS:
        mk = trimesh.load(str(D.KIT / f"{name}.stl"))
        isl = islands(mk)
        ext = sorted(mk.extents[:2])
        kit[name] = dict(watertight=bool(mk.is_watertight and mk.body_count == 1), islands=len(isl),
                         islands_not_reachable_from_plate=unreachable(mk, isl), volume_ml=round(mk.volume / 1000, 2),
                         size_mm=[round(float(v), 1) for v in mk.extents],
                         fits_plate=bool(ext[1] <= PLATE[0] - 8 and ext[0] <= PLATE[1] - 8 and mk.extents[2] <= PLATE[2] - 10))
    res["print_files"] = kit

    # 2. nothing overlaps at 1500 us with pins at the default limits (the intended fits listed separately)
    intended = {("driver", "board_pot"): f"the driver's {P.LANDS} lands pressed onto the pot's knurl ({P.LAND_INT} mm a side)",
                ("stop", "lid"): f"each stop's two leaf springs, {P.SPRING_PRE} mm preload on the channel's floor (drawn undeflected)",
                ("board_out_header", "plug"): "the OUT pins inside the servo plugs",
                ("battery", "base"): "the bay's two leaf springs, 1 mm preload on a pack of the listed size",
                ("battery", "lid"): "the ceiling springs, 0.4 mm preload",
                ("power_wires", "board_pcb"): "the wires soldered to B's IN pads (drawn touching)",
                ("jumper_wires", "board_pcb"): "the wires soldered to the IN pads (drawn touching)",
                ("power_wires", "board_in"): "the wires soldered to B's IN pads",
                ("jumper_wires", "board_in"): "the wires soldered to the IN pads",
                ("battery_lead", "trx"): "the lead goes into the female plug's end",
                ("jumper_wires", "power_wires"): "both pairs soldered to B's IN pads",
                ("power_wires", "trx"): "the male plug's solder joints"}

    def why(a, b):
        for (p, q), w in intended.items():
            if (a.startswith(p) and b.startswith(q)) or (b.startswith(p) and a.startswith(q)):
                return w
        return None
    allp = {**body, **boards, **small, **wires}
    names = sorted(allp)
    hits, ok = [], []
    for ii, a in enumerate(names):
        for b in names[ii + 1:]:
            if a.startswith("board_") and b.startswith("board_"):
                continue
            if a[-2] == "_" and b[-2] == "_" and a[-1] != b[-1] and a[-1] in "AB" and b[-1] in "AB":
                continue
            v = overlap(allp[a], allp[b])
            if v > TOL:
                w = why(a, b)
                (ok if w else hits).append([a, b, round(v, 3)] + ([w] if w else []))
    res["static_overlaps"] = hits
    res["intended_overlaps"] = ok

    # 3. the dial's sweep, 1000..2000 us, pins at the ends; and the coupling with the pot's axis FLOAT mm off the
    #    knob's (the board, the driver and the disc follow the pot; the knob stays in its bearing)
    sweep = {}
    float_hits = {}
    knob0, disc0, drv0 = (mesh(f()) for f in (D.knob_local, D.disc_local, D.driver_local))
    pot0 = mesh(D.board_local()["pot"])
    lid = body["lid"]
    for i in range(2):
        m = P.MODULES[i]
        pins = {"stop_1000": mesh(D.stop_at(i, 1000, "min")), "stop_2000": mesh(D.stop_at(i, 2000, "max")),
                "bezel": small[f"bezel_{m}"]}
        fixed = {k: v for k, v in {**body, **boards, **wires}.items() if not k.endswith("_" + P.MODULES[1 - i])}
        fixed.pop(f"board_pot_{m}")
        for k in list(fixed):
            if k.startswith(("stop_min", "stop_max")):
                fixed.pop(k)
        fixed.update(pins)
        for us in np.arange(1000, 2000.1, 25):
            a = D.psi(us)
            mv = {"knob": place(shift(knob0, P.XP[i], P.POT_Y), i, a), "disc": place(shift(disc0, P.XP[i], P.POT_Y), i, a),
                  "driver": place(shift(drv0, P.XP[i], P.POT_Y), i, a)}
            for k1, v1 in mv.items():
                for n, f in fixed.items():
                    v = overlap(v1, f)
                    if v > TOL:
                        key = f"{m}: {k1} x {n}"
                        sweep[key] = max(sweep.get(key, 0), round(v, 3))
        # float: the pot (with its shaft), the driver and the disc shifted as the coupling lets them
        offs = [(P.FLOAT * cos(radians(a)), P.FLOAT * sin(radians(a))) for a in range(0, 360, 45)]
        potw = mesh(D.LOC(i) * D.board_local()["pot"])
        for (dx, dy) in offs:
            for us in np.arange(1000, 2000.1, 125):
                a = D.psi(us)
                ca, sa = cos(radians(a)), sin(radians(a))
                v_ = -dx * sa + dy * ca                       # the offset along the knob's y: the disc takes it
                mv = {"knob": place(shift(knob0, P.XP[i], P.POT_Y), i, a),
                      "disc": shift(place(shift(disc0, P.XP[i], P.POT_Y), i, a), -v_ * sa, v_ * ca),
                      "driver": shift(place(shift(drv0, P.XP[i], P.POT_Y), i, a), dx, dy),
                      "pot": shift(potw, dx, dy)}
                pairs = [("knob", "disc"), ("knob", "driver"), ("disc", "driver"), ("knob", "pot"), ("disc", "pot")]
                for p1, p2 in pairs:
                    v = overlap(mv[p1], mv[p2])
                    if v > TOL:
                        key = f"{m}: {p1} x {p2}"
                        float_hits[key] = max(float_hits.get(key, 0), round(v, 3))
                for p1 in ("disc", "driver", "pot"):
                    v = overlap(mv[p1], lid)
                    if v > TOL:
                        key = f"{m}: {p1} x lid"
                        float_hits[key] = max(float_hits.get(key, 0), round(v, 3))
    res["sweep"] = dict(steps_per_module=41, collisions=sweep)
    res["coupling_float"] = dict(float_mm=P.FLOAT, offsets=8, steps=9, collisions=float_hits,
                                 driver_in_knob_bore_mm=round((P.BORE_D - P.DRV_D) / 2, 2),
                                 flange_in_recess_mm=round((P.RECESS_D - P.FLANGE_D) / 2, 2))

    # 4. the stop, exactly, in 2D: for every click a stop can sit on, from either side, the arm's flat side lies on
    #    the button's flat side when the pointer is on that click's tick, and is into it 1 us later; then in 3D for
    #    four limits
    from shapely import affinity
    arm = D.arm_shape()
    btn = D.sector(*P.NECK, 90 - P.BTN_HALF, 90 + P.BTN_HALF)
    worst, late_ok, n = 0.0, True, 0
    for us in range(1000, 2001, P.STEP_US):
        for side, sgn in (("min", 1), ("max", -1)):
            b = affinity.rotate(btn, P.stop_ang(us, side) - 90.0, origin=(0, 0))
            a0 = affinity.rotate(arm, D.psi(us), origin=(0, 0))
            a1 = affinity.rotate(arm, D.psi(us - sgn * 1.0), origin=(0, 0))
            worst = max(worst, a0.distance(b), a0.intersection(b).area)
            late_ok &= a1.intersection(b).area > 1e-3
            n += 1
    stops = []
    for lo, hi in ((1150, 1850), (1175, 1825)):
        km = shift(knob0, P.XP[0], P.POT_Y)
        pmin, pmax = mesh(D.stop_at(0, lo, "min", springs=False)), mesh(D.stop_at(0, hi, "max", springs=False))

        def hit(us, pm):
            return overlap(place(km, 0, D.psi(us)), pm)
        stops.append(dict(limits_us=[lo, hi], at_min_free=hit(lo + 1, pmin) < TOL,
                          past_min_blocked=hit(lo - 4, pmin) > 0.01, at_max_free=hit(hi - 1, pmax) < TOL,
                          past_max_blocked=hit(hi + 4, pmax) > 0.01))
    res["stop"] = dict(every_click_exact_mm=round(worst, 5), clicks_checked=n, one_us_past_blocked=bool(late_ok),
                       step_us=P.STEP_US, delta_us=P.DELTA_US, three_d=stops)

    # 4b. the stops lock and slide: a locked stop clears the bezel and is blocked half a click either way; pressed
    #     down PRESS mm it slides the whole channel (from 2000 to the parked position) without touching
    bez, lidm = small["bezel_A"], body["lid"]
    lock = []
    for us, side in ((1150, "min"), (1500, "min"), (1500, "max"), (1850, "max")):
        st = mesh(D.stop_at(0, us, side, springs=False))
        lock.append(dict(us=us, side=side, locked_free=overlap(st, bez) < TOL and overlap(st, lidm) < TOL,
                         half_click_blocked=all(overlap(place(st, 0, d), bez) > 0.01 for d in
                                                (P.STEP_DEG / 2, -P.STEP_DEG / 2))))
    st0 = shift(mesh(D.DIAL(0, P.stop_ang(2000, "max") - 90.0) * D.stop_local(springs=False)), 0, 0, -P.PRESS)
    slide_worst = 0.0
    for d in np.arange(0.0, P.PARK_ANG - P.stop_ang(2000, "max") + 0.01, 1.125):
        sm = place(st0, 0, d)
        slide_worst = max(slide_worst, overlap(sm, bez), overlap(sm, lidm))
    res["stop_lock"] = dict(rows=lock, pressed_slides_free=slide_worst < TOL, slide_worst=round(slide_worst, 4),
                            press_mm=P.PRESS, tooth_mm=P.TOOTH_H)

    # 5. the bayonet: over the whole range the knob cannot come out (a lug stays under the bearing); pointed at the
    #    front it drops in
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
    held = all(len(free_lugs(D.psi(us))) < len(P.LUGS) for us in np.arange(1000, 2000.1, 1.0))
    res["bayonet"] = dict(held_over_range=held, both_free_at_insert=len(free_lugs(P.INSERT_ANG - 90.0)) == len(P.LUGS),
                          insert_us=P.INSERT_US,
                          lug_under_bearing_mm=round(P.LUG_R - P.BEARING_D / 2, 2))

    # 6. it goes together from above, the right way up: each step lowered straight down (the lid 0.9 mm back, then
    #    slid forward under the back wall), checked against everything already in
    steps = []
    placed = {"base": body["base"]}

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
        bd = boards[f"board_pcb_{m}"]
        for k in D.board_local():
            if k != "pcb":
                bd = bd + boards[f"board_{k}_{m}"]
        drop(f"tester {m}", bd, down)
    trx_male = mesh(D.box(P.TRX_X[0], P.TRX_X[1], D.TRX_Y0, D.TRX_Y0 + 18.0, D.TRX_Z0, D.TRX_Z0 + P.TRX_POCKET[2]))
    back = D.BAY_Y0 + 0.2 - D.TRX_Y0                         # lowered into the bay, then slid forward through the opening
    drop("male TRX plug", trx_male, [(0, back, z) for z in np.arange(30.0, -0.01, -0.5)] +
         [(0, y, 0) for y in np.arange(back, -0.01, -0.5)])
    lid_path = [(0, P.LID_SLIDE, z) for z in np.arange(30.0, -0.01, -0.25)] + \
               [(0, y, 0) for y in np.arange(P.LID_SLIDE, -0.01, -0.05)]
    drop("lid", lid, lid_path)
    for i in range(2):
        m = P.MODULES[i]
        park = mesh(D.DIAL(i, P.PARK_ANG - 90.0) * D.stop_local())
        drop(f"MIN stop {m} (parked past 1000)", park, down, ignore=("lid",))
        steps[-1]["note"] = "its springs rest on the channel's floor: the lid is not counted"
        drop(f"MAX stop {m}", small[f"stop_max_{m}"], down, ignore=("lid",))
        drop(f"bezel {m}", small[f"bezel_{m}"], down)
        kn = place(shift(knob0, P.XP[i], P.POT_Y), i, P.INSERT_ANG - 90.0)
        drop(f"knob {m} (arm just past 1000)", kn, down)
        worst = 0.0
        for deg in np.arange(P.INSERT_ANG - 90.0, -0.1, -5.0):
            kk = place(shift(knob0, P.XP[i], P.POT_Y), i, deg)
            for nme, f in placed.items():
                if nme.startswith("knob"):
                    continue
                worst = max(worst, overlap(kk, f))
        steps.append(dict(part=f"knob {m} turned to 1500", free=worst < TOL, worst=round(worst, 3), at=None))
        placed[f"knob {m} (arm just past 1000)"] = shift(knob0, P.XP[i], P.POT_Y)
        drop(f"disc {m}", small[f"disc_{m}"], down)
        drop(f"driver {m}", small[f"driver_{m}"], down, ignore=(f"tester {m}",))
        steps[-1]["note"] = "pressed onto the pot's knurl: the shaft itself is not counted"
    res["assembly_from_above"] = steps

    # 7. the door slides out to the left; closed, the hook sits behind the left wall
    door_nohook = mesh(D.door(hook=False))
    travel = np.arange(0, P.DOOR_X1 - P.BAY_X0 + 6, 2.0)
    slide = max(max(overlap(shift(door_nohook, -t), body["base"]), overlap(shift(door_nohook, -t), lid)) for t in travel)
    dm = body["door"]
    blocked = overlap(shift(dm, -0.8), body["base"]) > 0.01
    res["door"] = dict(slides_out_free=slide < TOL, positions=len(travel),
                       closed_free=overlap(dm, body["base"]) < TOL and overlap(dm, lid) < TOL,
                       latched=blocked,
                       tab_strain_pct=round(100 * 1.5 * D.LATCH["t"] * (D.LATCH["hook_h"] + 0.15) / (D.LATCH["len"] - 2.0) ** 2, 2))

    # 8. battery: a pack 2 mm smaller lies loose; a pack 1.5 mm bigger touches only the springs
    from cadlib import rrect
    springs = mesh(D.union([D.spring_x(D.PACK_X[0], (D.BAY_Y0 + D.BAY_Y1) / 2)] +
                           [D.spring_y(D.BAY_Y1, xs) for xs in (-40.0, 0.0)] +
                           [D.top_spring(xs, (D.BAY_Y0 + D.BAY_Y1) / 2) for xs in (-45.0, -5.0)]))
    px0, px1 = D.PACK_X
    small_p = mesh(rrect(px0 + 2.0, px1 - 0.05, D.PACK_Y[0] + 0.05, D.PACK_Y[1] - 2.0, P.Z_DOOR_TOP + 0.05,
                         P.Z_DOOR_TOP + P.BATT_H - 2.0, 3.0))
    big_p = mesh(rrect(px0 - 1.4, px1 - 0.05, D.PACK_Y[0] + 0.05, D.PACK_Y[1] + 1.5, P.Z_DOOR_TOP + 0.05,
                       P.Z_DOOR_TOP + P.BATT_H + 0.6, 3.0))
    v_body = overlap(big_p, body["base"]) + overlap(big_p, lid)
    v_spr = overlap(big_p, springs)
    res["battery"] = dict(listed_mm=[P.BATT_L, P.BATT_W, P.BATT_H],
                          two_mm_smaller_free=all(overlap(small_p, body[k]) < TOL for k in body),
                          bigger_touches_only_springs=abs(v_body - v_spr) < 0.02 * max(v_body, 1) + 0.2,
                          bay_inside_mm=[round(P.BAY_L, 1), round(D.BAY_Y1 - D.BAY_Y0, 1), round(P.Z_CEIL - P.Z_DOOR_TOP, 1)])

    # 9. servo plugs, TRX plugs
    res["plugs"] = {m: round(max(overlap(boards[f"plug_{m}"], body["base"]), overlap(boards[f"plug_{m}"], lid)), 3)
                    for m in P.MODULES}
    trx = wires["trx"]
    res["connector"] = dict(plugs_mm=list(P.TRX_POCKET),
                            plugs_free=all(overlap(trx, body[k]) < TOL for k in body) and overlap(trx, wires["battery"]) < TOL,
                            room_behind_female_mm=P.TRX_ROOM_BACK,
                            opening_mm=[round(D.PLUG_OPEN[1] - D.PLUG_OPEN[0], 1), round(D.PLUG_OPEN[3] - D.PLUG_OPEN[2], 1)])

    # 10. the outer skin is closed: points just inside the outline are in the base, the lid or the door, except in the
    #     servo windows and the door's fingernail slot; the battery and the plugs stay SKIN_MIN inside the outline
    from shapely.geometry import box as sbox
    r = P.CORNER
    ringl = sbox(D.X0 + r, D.Y0 + r, D.X1 - r, D.Y1 - r).buffer(r - 0.6, resolution=64).exterior
    xy = np.array([[p.x, p.y] for p in (ringl.interpolate(s) for s in np.arange(0, ringl.length, 0.5))])
    allowed = []
    for i in range(2):
        xa, xb = D.window_x(i)
        allowed.append((xa, xb, D.Y0 - 1, D.IY0 + 1, D.WIN_Z[0], D.WIN_Z[1]))
    nw, nd, nh = D.LATCH["nail"]
    yc = (D.BAY_Y0 + D.BAY_Y1) / 2
    allowed.append((D.X0 - 1, D.X0 + nd + 0.1, yc - nw / 2, yc + nw / 2, D.GROOVE[1] - 0.01, D.GROOVE[1] + nh))
    zs = np.arange(P.Z_BOT + 3.05, P.Z_TOP - 3.0, 0.5)
    open_pts = []
    for z in zs:
        q = np.c_[xy, np.full(len(xy), z)]
        ins = body["lid"].contains(q) | body["base"].contains(q) | body["door"].contains(q)
        for x, y, zz in q[~ins]:
            if not any(b[0] <= x <= b[1] and b[2] <= y <= b[3] and b[4] - 0.01 <= zz <= b[5] + 0.01 for b in allowed):
                open_pts.append([round(float(x), 1), round(float(y), 1), round(float(zz), 2)])
    shell = mesh(D.box(D.X0 - 5, D.X1 + 5, D.Y0 - 5, D.Y1 + 5, P.Z_BOT - 5, P.Z_TOP + 5) -
                 D.outline(P.Z_BOT - 6, P.Z_TOP + 6, P.SKIN_MIN))
    res["skin"] = dict(samples=int(len(xy) * len(zs)), unexpected_openings=open_pts[:20], n_unexpected=len(open_pts),
                       battery_within_wall=overlap(wires["battery"], shell) < TOL,
                       trx_within_wall=overlap(trx, shell) < TOL, wall_min_mm=P.SKIN_MIN, corner_radius_mm=P.CORNER)

    # 11. tolerances, strains and numbers
    sel_def = P.SEL_GAP + 0.25 + 0.3                       # gap + the switch's travel + the board sitting 0.3 low
    sel_L = P.SEL_LEN
    st_def = P.SPRING_PRE + P.PRESS
    res["numbers"] = dict(
        size_mm=[round(D.X1 - D.X0, 1), round(D.Y1 - D.Y0, 1), round(P.Z_TOP - P.Z_BOT, 1)],
        height_with_knobs=round(P.Z_TOP + P.KNOB_H - P.Z_BOT, 1),
        dial_turn_deg_1000_2000=P.POT_DEG, stop_step_us=P.STEP_US, stop_radius_mm=P.R_S,
        float_mm=P.FLOAT,
        shaft_room_above_mm=round(P.DRV_BORE_TOP - P.SHAFT_TOP, 2),
        knurl_grip_mm_shaft_0_6_low=round(P.SHAFT_TOP - 0.6 - P.DRV_Z0, 2),
        select_gap_mm=P.SEL_GAP, select_tongue_strain_pct=round(100 * 1.5 * P.SEL_T * sel_def / sel_L ** 2, 2),
        stop_spring_strain_pct=round(100 * 1.5 * P.SPRING_T * st_def / P.SPRING_L ** 2, 2),
        bolts=len(P.BOLTS), bolt_tip_below_nut_mm=round(D.NUT_Z - (P.Z_TOP - P.BOLT_L), 2),
        knob_lift_mm=0.2,
    )
    out = json.dumps(res, indent=1)
    (D.OUT / "checks.json").write_text(out)
    (D.ROOT / "docs" / "checks.json").write_text(out)
    print(out)


if __name__ == "__main__":
    main()
