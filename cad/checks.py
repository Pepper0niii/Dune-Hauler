"""Checks for the Analog Servo Tester. Writes out/checks.json and docs/checks.json, prints them.

    python cad/checks.py        (run servo_tester.py first: it reads out/parts and print_kit)
"""
import json
import sys
from math import radians
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import servo_tester as D  # noqa: E402
import params as P  # noqa: E402
import gears as G  # noqa: E402
from cadlib import mesh, overlap, islands, rotz, shift, TOL  # noqa: E402


PARTS = D.OUT / "parts"


def load(name):
    """A part as servo_tester.py exported it (out/parts), seams merged so manifold3d accepts it."""
    m = trimesh.load(str(PARTS / f"{name}.stl"))
    m.merge_vertices(digits_vertex=4)
    m.remove_unreferenced_vertices()
    assert m.is_watertight, name
    return m


def unreachable(mk, isl):
    """Islands a support from the plate cannot reach (part material right under them). We print with the
    part lifted on supports that only grow from the plate, so an island over open space is fine."""
    import trimesh
    bad = []
    for (z, area) in isl:
        sec = mk.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if sec is None:
            continue
        p2, _ = sec.to_planar()
        for poly in p2.polygons_full:
            if abs(poly.area - area) > 0.02:
                continue
            c = poly.representative_point()
            # where is that point in 3D? cast a ray down from the island's level
            pt3 = trimesh.transform_points([[c.x, c.y, 0]], _)[0]
            hits = mk.ray.intersects_location([pt3 - [0, 0, 0.12]], [[0, 0, -1]])[0]
            if len(hits):
                bad.append((z, area))
    return bad


def main():
    res = {}
    M = {k: load(k) for k in ("tray", "lid", "door")}
    static, mov0, boards = dict(M), {}, {}
    for i in range(2):
        m = P.MODULES[i]
        for k in ("dial", "knob", "cap", "idler", "pot_gear", "shuttle"):
            mov0[f"{k}_{m}"] = load(f"{k}_{m}")
        mov0[f"slider_min_{m}"] = mesh(D.slider("min", i, 1000))       # sliders at the ends of their lanes
        mov0[f"slider_max_{m}"] = mesh(D.slider("max", i, 2000))
        for k in D.fixed_small(i):
            static[f"{k}_{m}"] = load(f"{k}_{m}")
        for k in D.board_local():
            boards[f"board_{k}_{m}"] = load(f"board_{k}_{m}")
        boards[f"plug_{m}"] = load(f"plug_{m}")
    wires = {k: load(k) for k in ("battery", "battery_lead", "trx", "jumper_plugs", "jumper_wire", "power_wires")}

    # 1. print files: one closed shell, no islands in the printing pose
    kit = {}
    for name in D.KIT_PARTS:
        f = D.KIT / f"{name}.stl"
        mk = trimesh.load(str(f))
        isl = islands(mk)
        kit[name] = dict(watertight=bool(mk.is_watertight and mk.body_count == 1), islands=len(isl),
                         islands_not_reachable_from_plate=unreachable(mk, isl), volume_ml=round(mk.volume / 1000, 2),
                         size_mm=[round(float(v), 1) for v in mk.extents])
    res["print_files"] = kit

    # 2. nothing overlaps at 1500 us (the intended press fits listed separately)
    intended = {("pot_gear", "board_pot"): "the pot gear's six lands pressed onto the shaft (0.08 mm a side)",
                ("plunger", "board_button"): "the Select plunger resting on the switch's cap (drawn touching)",
                ("board_out_header", "plug"): "the OUT pins inside the servo plugs",
                ("slider", "tray"): f"slider springs pre-loaded {P.SPRING_PRE} mm on the lane floor (drawn undeflected)",
                ("jumper_plugs", "board_in_header"): "the IN pins inside the female jumper plugs",
                ("battery", "lid"): "the bay's three leaf springs, 1 mm pre-load on a pack of the listed size"}

    def why(a, b):
        for (p, q), w in intended.items():
            if (a.startswith(p) and b.startswith(q)) or (b.startswith(p) and a.startswith(q)):
                return w
        return None
    allp = {**static, **mov0, **boards, **wires}
    names = sorted(allp)
    hits, ok = [], []
    for ii, a in enumerate(names):
        for b in names[ii + 1:]:
            if a.startswith("board_") and b.startswith("board_"):
                continue
            if a[-2] == "_" and b[-2] == "_" and a[-1] != b[-1]:
                continue
            if {a, b} <= set(wires):
                continue
            v = overlap(allp[a], allp[b])
            if v > TOL:
                w = why(a, b)
                (ok if w else hits).append([a, b, round(v, 3)] + ([w] if w else []))
    res["static_overlaps"] = hits
    res["intended_overlaps"] = ok

    # 3. sweep 1000..2000 us, both modules, sliders at the ends of their lanes
    collisions = {}
    for i in range(2):
        m = P.MODULES[i]
        fixed = {k: v for k, v in {**static, **boards, **wires}.items() if not k.endswith("_" + P.MODULES[1 - i])}
        fixed[f"slider_min_{m}"], fixed[f"slider_max_{m}"] = mov0[f"slider_min_{m}"], mov0[f"slider_max_{m}"]
        pot_board = fixed.pop(f"board_pot_{m}")
        kx, ky = D.W(i, *P.KNOB_XY)
        ix, iy = D.W(i, *P.IDLER_XY)
        px, py = D.W(i, *P.POT_XY)
        for us in np.arange(1000, 2000.1, 12.5):
            a = D.angles(us)
            movers = {"dial": rotz(mov0[f"dial_{m}"], kx, ky, a["knob"]), "knob": rotz(mov0[f"knob_{m}"], kx, ky, a["knob"]),
                      "cap": rotz(mov0[f"cap_{m}"], kx, ky, a["knob"]),
                      "idler": rotz(mov0[f"idler_{m}"], ix, iy, a["idler"]),
                      "pot_gear": rotz(mov0[f"pot_gear_{m}"], px, py, a["pot"]),
                      "shuttle": shift(mov0[f"shuttle_{m}"], -a["dx"])}
            mk = list(movers)
            for j, m1 in enumerate(mk):
                for n, f in fixed.items():
                    if n.startswith(("dial", "knob", "cap", "idler", "pot_gear", "shuttle")):
                        continue
                    v = overlap(movers[m1], f)
                    if v > TOL:
                        key = f"{m}: {m1} x {n}"
                        collisions[key] = max(collisions.get(key, 0), round(v, 3))
                for m2 in mk[j + 1:]:
                    if {m1, m2} <= {"dial", "knob", "cap"}:
                        continue
                    v = overlap(movers[m1], movers[m2])
                    if v > TOL:
                        key = f"{m}: {m1} x {m2}"
                        collisions[key] = max(collisions.get(key, 0), round(v, 3))
    res["sweep"] = dict(steps_per_module=81, collisions=collisions)

    # 4. the stop
    lo, hi = 1150, 1850
    smin, smax = mesh(D.slider("min", 0, lo)), mesh(D.slider("max", 0, hi))
    sh0 = mov0["shuttle_A"]

    def fin(us, s):
        return overlap(shift(sh0, -D.angles(us)["dx"]), s)
    res["stop"] = dict(limits_us=[lo, hi], at_min_free=fin(lo, smin) < TOL, past_min_blocked=fin(lo - 10, smin) > 0.05,
                       at_max_free=fin(hi, smax) < TOL, past_max_blocked=fin(hi + 10, smax) > 0.05,
                       dial_deg=[round(D.angles(lo)["knob"], 1), round(D.angles(hi)["knob"], 1)])

    # 5. slider lock
    lidm = M["lid"]
    half = P.TOOTH_P / 2
    rows = []
    for kind, us in (("min", 1000), ("min", 1500), ("max", 1550), ("max", 2000)):
        locked, pressed = mesh(D.slider(kind, 0, us)), mesh(D.slider(kind, 0, us, pressed=True))
        dirs = (half,) if (kind, us) == ("min", 1000) else (-half,) if (kind, us) == ("max", 2000) else (half, -half)
        rows.append(dict(slider=kind, us=us, locked_free=overlap(locked, lidm) < TOL,
                         half_click_blocked=overlap(shift(locked, half), lidm) > 0.01 and overlap(shift(locked, -half), lidm) > 0.01,
                         pressed_slides=all(overlap(shift(pressed, d), lidm) < TOL for d in dirs)))
    res["slider_lock"] = rows

    # 6. the door slides out along -Y without touching; closed, the latch hook sits behind the end wall
    door_nohook = mesh(D.door(hook=False))
    travel = np.arange(0, D.BAY_Y1 - D.HAY0 + 6, 2.0)
    slide = [overlap(shift(door_nohook, 0, -t), lidm) for t in travel] + [overlap(shift(door_nohook, 0, -t), M["tray"]) for t in travel]
    res["door"] = dict(slides_out_free=max(slide) < TOL, positions=len(travel),
                       closed_with_hook_free=overlap(M["door"], lidm) < TOL and overlap(M["door"], M["tray"]) < TOL,
                       tab_strain_pct=round(100 * 1.5 * D.LATCH["t"] * (D.LATCH["hook_h"] + 0.15) / (D.LATCH["len"] - 2.0) ** 2, 2))

    # 7. battery: a pack 2 mm smaller fits loose, a pack 1.5 mm bigger touches only the springs
    springs = mesh(D.bay_insides())
    small = mesh(D.rrect(D.BAY_X0 + 0.05, D.BAY_X0 + P.BATT_W - 2.0, D.PACK_Y[0] + 0.05, D.PACK_Y[1] - 2.0,
                         P.Z_DOOR_TOP + 0.05, P.Z_DOOR_TOP + P.BATT_H - 1.0, 3.0))
    bigp = mesh(D.rrect(D.BAY_X0 + 0.05, D.BAY_X0 + P.BATT_W + 1.5, D.PACK_Y[0] + 0.05, D.PACK_Y[1] + 1.5,
                        P.Z_DOOR_TOP + 0.05, P.Z_DOOR_TOP + P.BATT_H + 0.5, 3.0))
    stop = mesh(D.box(D.BAY_X0 + 4.0, D.BAY_X1 - 4.0, D.BAY_Y0 - 1.6, D.BAY_Y0, D.STOP_Z0, P.Z_CEIL + 0.01))
    v_big = overlap(bigp, lidm)
    v_spr = overlap(bigp, springs) - overlap(bigp, stop)
    res["battery"] = dict(listed_mm=[P.BATT_L, P.BATT_W, P.BATT_H], two_mm_smaller_free=overlap(small, lidm) < TOL,
                          bigger_touches_only_springs=abs(v_big - v_spr) < 0.01 * v_big + 0.1, bay_height_mm=round(P.BAY_H, 2))

    # 8. plugs
    res["plugs"] = {m: round(max(overlap(boards[f"plug_{m}"], M["tray"]), overlap(boards[f"plug_{m}"], M["lid"])), 3)
                    for m in P.MODULES}

    # 9. the pot gear rides with the shaft: shaft 0.6 mm lower / 0.4 mm higher than drawn, gear still clear of all,
    #    its hub still in the bearing; the board's play in its pocket (the bearing places it)
    tolr = {}
    lid_m = M["lid"]
    for i in range(2):
        m = P.MODULES[i]
        px, py = D.W(i, *P.POT_XY)
        fixed = {k: v for k, v in {**static, **wires}.items() if not k.endswith("_" + P.MODULES[1 - i])}
        bp = D.board_local()["pot"] - D.cyl(*P.POT_XY, P.POT_TOP - 0.02, P.SHAFT_TOP + 1, P.SHAFT_D + 0.02)
        fixed["pot body (no shaft)"] = mesh(D.LOC(i) * bp)
        for dz in (-0.6, 0.4):
            worst = 0.0
            for us in np.arange(1000, 2000.1, 100):
                pg = shift(rotz(mov0[f"pot_gear_{m}"], px, py, D.angles(us)["pot"]), 0, 0, dz)
                for n, f in fixed.items():
                    worst = max(worst, overlap(pg, f))
            tolr[f"{m} shaft {dz:+.1f} mm: worst overlap"] = round(worst, 3)
    hub_in = round(D.HUB_TOP - 0.6 - (P.Z_CEIL - 0.4), 2)
    res["pot_bearing"] = dict(tolr, hub_engagement_mm_at_minus_0_6=hub_in, bearing_clearance_mm=round((D.J_POT - D.HUB_D) / 2, 2),
                              pcb_play_mm=P.POCKET)

    # 9b. Select plunger: reaches a switch 1 mm lower than drawn; a switch 1 mm higher only lifts it
    pl = mov0.get("plunger_A") if "plunger_A" in mov0 else static["plunger_A"]
    res["plunger"] = dict(head_gap_mm=D.PL_HEAD_GAP, reaches_lower_switch_mm=round(D.PL_HEAD_GAP - 0.3, 2),
                          can_rise_mm=round(D.PL_GUIDE_Z0 - D.PL_FLANGE[1], 2),
                          lifted_1mm_free=overlap(shift(pl, 0, 0, 1.0), lid_m) < TOL)

    # 9c. the outer skin is closed: points 0.6 mm inside the outline, between the rounded top and bottom edges, are all
    #     in the lid, the tray or the door, except in the servo windows and the door's fingernail slot; the battery and
    #     the TRX plugs stay SKIN_MIN inside the outline
    from shapely.geometry import box as sbox
    r = P.CORNER
    ring = sbox(D.HX0 + r, D.HY0 + r, D.HX1 - r, D.HY1 - r).buffer(r - 0.6, resolution=64).exterior
    xy = np.array([[p.x, p.y] for p in (ring.interpolate(s) for s in np.arange(0, ring.length, 0.5))])
    allowed = [D.LOC(i) * D.box(P.OUT_TIP_X - 3.0, D.OUT_CUT_X1, P.OUT_ROWS_Y[1] - D.OUT_WIN[2],
                                P.OUT_ROWS_Y[1] + D.OUT_WIN[2], D.OUT_WIN[0], D.OUT_WIN[1]) for i in range(2)]
    nw, nd, nh = D.LATCH["nail"]
    allowed.append(D.box(D.BAY_XC - nw / 2, D.BAY_XC + nw / 2, D.HAY0 - 1, D.HAY0 + nd, D.GROOVE[1] - 0.01,
                         D.GROOVE[1] + nh))
    boxes = [(b.min.X, b.max.X, b.min.Y, b.max.Y, b.min.Z, b.max.Z) for b in (a.bounding_box() for a in allowed)]
    open_pts = []
    for z in np.arange(P.Z_BOT + 3.05, P.Z_TOP - 3.0, 0.5):
        q = np.c_[xy, np.full(len(xy), z)]
        ins = M["lid"].contains(q) | M["tray"].contains(q) | M["door"].contains(q)
        for x, y, zz in q[~ins]:
            if not any(b[0] - 0.01 <= x <= b[1] + 0.01 and b[2] - 0.01 <= y <= b[3] + 0.01 and b[4] - 0.01 <= zz <= b[5] + 0.01
                       for b in boxes):
                open_pts.append([round(float(x), 1), round(float(y), 1), round(float(zz), 2)])
    from build123d import Pos, extrude
    shell = mesh(D.box(D.HX0 - 5, D.HX1 + 5, D.HY0 - 5, D.HY1 + 5, P.Z_BOT - 5, P.Z_TOP + 5) -
                 Pos(0, 0, P.Z_BOT - 6) * extrude(D.outline_face(P.SKIN_MIN), P.Z_TOP - P.Z_BOT + 12))
    res["skin"] = dict(samples=int(len(xy) * len(np.arange(P.Z_BOT + 3.05, P.Z_TOP - 3.0, 0.5))),
                       unexpected_openings=open_pts[:20], n_unexpected=len(open_pts),
                       battery_within_wall=overlap(wires["battery"], shell) < TOL,
                       trx_within_wall=overlap(wires["trx"], shell) < TOL, wall_min_mm=P.SKIN_MIN,
                       corner_radius_mm=P.CORNER)

    # 9d. the TRX plugs: the mated pair touches nothing; how much free room there is around it, as a box at its depth
    #     and from its bottom up to the pack's stop, grown left and right until it would touch the lid, tray or door
    def clear_box(x0, x1, y0=D.TRX_Y[0], y1=D.TRX_Y[1]):
        b = mesh(D.box(x0, x1, y0, y1, D.TRX_Z0, D.STOP_Z0 - 0.05))
        return all(overlap(b, M[k]) < TOL for k in ("lid", "tray", "door"))

    def grow(lo, hi, ok):                               # the last value from lo toward hi that is still ok
        for _ in range(14):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if ok(mid) else (lo, mid)
        return lo
    cx0 = grow(D.TRX_X0, D.BAY_X0 - 3.0, lambda x: clear_box(x, D.TRX_X1))
    cx1 = grow(D.TRX_X1, D.HX1, lambda x: clear_box(D.TRX_X0, x))
    trx = wires["trx"]
    res["connector"] = dict(
        plugs_mm=list(P.TRX_POCKET), plugs_free=all(overlap(trx, M[k]) < TOL for k in ("lid", "tray", "door")) and
        overlap(trx, wires["battery"]) < TOL,
        length_mm=round(cx1 - cx0, 1), room_left_mm=round(D.TRX_X0 - cx0, 1), room_right_mm=round(cx1 - D.TRX_X1, 1),
        depth_mm=round(P.NECK, 1), full_depth_free=clear_box(D.TRX_X0, D.TRX_X1, D.NECK_Y0 + 0.02, D.BAY_Y0 - 0.02),
        height_under_stop_mm=round(D.STOP_Z0 - D.TRX_Z0, 1),
        opening_mm=[round(D.BAY_Y0 - D.NECK_Y0, 1), round(D.WINDOW_Z[1] - D.WINDOW_Z[0], 1)])

    # 10. numbers
    res["numbers"] = dict(
        size_mm=[round(D.HX1 - D.HX0, 1), round(D.HY1 - D.HY0, 1), round(P.Z_TOP - P.Z_BOT, 1)],
        height_with_knobs=round(D.GRIP_TOP - P.Z_BOT, 1), bay_width=round(P.BAY_W, 1),
        rack_travel_mm=round(P.T_TRAVEL, 2), us_per_mm=round(P.US_PER_MM, 2), click_us=P.STEP_US, click_mm=round(P.TOOTH_P, 3),
        dial_turn_deg_1000_2000=round(P.POT_DEG * P.Z_P / P.Z_K, 1),
        screws=len(D.SCREWS), screw_tip_above_nut_top=round(P.Z_BOT + D.SCREW_L - (D.NUT_Z + P.NUT_T), 2),
        knob_screw_tip_below_nut=round(D.KNUT_Z - D.KSCREW_TIP, 2),
        slider_spring_strain_pct=round(100 * 1.5 * 0.6 * (P.SPRING_PRE + P.PRESS) / (P.SL_L - 1.8) ** 2, 2),
    )
    out = json.dumps(res, indent=1)
    (D.OUT / "checks.json").write_text(out)
    (D.ROOT / "docs" / "checks.json").write_text(out)
    print(out)


if __name__ == "__main__":
    main()
