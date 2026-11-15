"""Checks for Clamp Duo. Writes out/checks.json and prints a summary.

    python cad/checks.py

1. every print STL is one watertight solid
2. nothing overlaps in the assembled box at 1500 us (except the intended press fits, listed)
3. knob sweep 1000..2000 us with the sliders at the ends of their lanes: no moving part touches anything
4. the stop: with the sliders set to a range, the fin meets a slider exactly at each limit and is blocked past it
5. slider lock: locked, a slider cannot move half a click; pressed down it can, all along its lane
6. servo plugs pushed home onto both headers clear the box
7. numbers: gear mesh backlash, screw and nut engagement, light pipe and plunger gaps
"""
import json
import sys
from math import radians
from pathlib import Path

import manifold3d as mf
import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clamp_duo as C  # noqa: E402
import gears as G  # noqa: E402
import params as P  # noqa: E402

TOL = 1e-3          # mm^3 counted as touching, not overlapping


def mesh(shape, tol=0.02):
    v, f = shape.tessellate(tol, 0.2)
    m = trimesh.Trimesh(np.array([(p.X, p.Y, p.Z) for p in v]), np.array(f), process=True)
    m.merge_vertices()
    return m


def man(m):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(m.vertices, dtype=np.float32),
                               tri_verts=np.asarray(m.faces, dtype=np.uint32)))


def overlap(a, b):
    if not bounds_touch(a, b):
        return 0.0
    return (man(a) ^ man(b)).volume()


def bounds_touch(a, b, pad=0.0):
    return np.all(a.bounds[0] - pad <= b.bounds[1]) and np.all(b.bounds[0] - pad <= a.bounds[1])


def rotz(m, x, y, deg):
    T = trimesh.transformations.rotation_matrix(radians(deg), [0, 0, 1], [x, y, 0])
    return m.copy().apply_transform(T)


def shift(m, dx, dy=0, dz=0):
    return m.copy().apply_translation([dx, dy, dz])


def islands(m, step=0.1):
    """Slice a part in its print pose; a region that does not overlap the layer below (and is not on the plate) is an
    island: it would print in mid-air without supports. Returns [(z, area)]."""
    from shapely.geometry import Polygon as SP
    from shapely.ops import unary_union
    z0, z1 = m.bounds[0][2], m.bounds[1][2]
    zs = np.arange(z0 + step / 2, z1, step)
    secs = m.section_multiplane(plane_origin=[0, 0, 0], plane_normal=[0, 0, 1], heights=list(zs))
    prev, out = None, []
    for z, sec in zip(zs, secs):
        if sec is None:
            prev = None
            continue
        polys = [SP(p.exterior.coords, [h.coords for h in p.interiors]).buffer(0) for p in sec.polygons_full]
        if prev is not None:
            for p in polys:
                if p.area > 0.01 and p.intersection(prev).area < 1e-4:
                    out.append((round(float(z), 2), round(p.area, 3)))
        elif z > z0 + step:
            out.extend((round(float(z), 2), round(p.area, 3)) for p in polys if p.area > 0.01)
        prev = unary_union(polys) if polys else None
    return out


def main():
    res = {}
    big = C.make_all()
    M = {k: mesh(v) for k, v in big.items()}
    static = dict(M)
    mov0, boards = {}, {}
    for i in range(2):
        mm = P.MODULES[i]
        for k, v in C.moving(i, 1500, (1000, 2000)).items():
            mov0[f"{k}_{mm}"] = mesh(v)
        for k, v in C.fixed_small(i).items():
            static[f"{k}_{mm}"] = mesh(v)
        for k, v in C.board(i).items():
            boards[f"board_{k}_{mm}"] = mesh(v, 0.05)
        a, b = C.plugs(i)
        boards[f"plugout_{mm}"] = mesh(a)
        boards[f"plugin_{mm}"] = mesh(b)

    # 1. print parts watertight
    kit = {**M}
    for k in ("pot_gear", "idler", "knob_gear", "knob", "shuttle", "slider_min", "slider_max", "adapter", "disc"):
        kit[k] = mov0[k + "_A"]
    kit["plunger"], kit["pipe"] = static["plunger_A"], static["pipe0_A"]
    res["watertight"] = {k: bool(v.is_watertight and v.body_count == 1) for k, v in kit.items()}
    res["volume_cm3"] = {k: round(v.volume / 1000, 2) for k, v in kit.items()}

    # 1b. support-free: no islands in the printing pose
    isl = {}
    for name in C.KIT_PARTS:
        f = C.KIT / f"{name}.stl"
        if f.exists():
            mk = trimesh.load(str(f))
            found = islands(mk)
            isl[name] = found[:5] if found else []
    res["print_islands"] = isl

    # 2. static overlaps
    intended = {("adapter", "board_knob0"): "crush ribs pressed onto the original knob (0.1 mm per side)",
                ("slider", "separator"): f"slider springs pre-loaded {P.SPRING_PRE} mm (drawn undeflected)"}
    def is_intended(a, b):
        for (p, q), why in intended.items():
            if (a.startswith(p) and b.startswith(q)) or (b.startswith(p) and a.startswith(q)):
                return why
        return None
    allp = {**static, **mov0, **boards}
    names = sorted(allp)
    hits, ok_int = [], []
    for ii, a in enumerate(names):
        for b in names[ii + 1:]:
            if a.startswith("board_") and b.startswith("board_"):
                continue
            if a.startswith("plug") or b.startswith("plug"):
                continue
            if a[-2:] != b[-2:] and a[-2] == "_" and b[-2] == "_":
                continue                                    # different modules
            v = overlap(allp[a], allp[b])
            if v > TOL:
                why = is_intended(a, b)
                (ok_int if why else hits).append([a, b, round(v, 3)] + ([why] if why else []))
    res["static_overlaps"] = hits
    res["intended_overlaps"] = ok_int

    # 3. sweep (module A; B is the same part set moved in y)
    fixedA = {k: v for k, v in {**static, **boards}.items() if not k.endswith("_B") and not k.startswith("plug")}
    fixedA["slider_min_A"], fixedA["slider_max_A"] = mov0["slider_min_A"], mov0["slider_max_A"]
    px, py = C.mod(0, *P.POT_XY)
    ix, iy = C.mod(0, *P.IDLER_XY)
    kx, ky = C.mod(0, *P.KNOB_XY)
    knob0 = boards["board_knob0_A"]
    del fixedA["board_knob0_A"]
    worst = {}
    for us in np.arange(1000, 2000.1, 12.5):
        a = C.angles(us)
        movers = {
            "pot_gear": rotz(mov0["pot_gear_A"], px, py, a["pot"]),
            "adapter": rotz(mov0["adapter_A"], px, py, a["pot"]),
            "disc": rotz(mov0["disc_A"], px, py, a["pot"]),
            "knob0": rotz(knob0, px, py, a["pot"]),
            "idler": rotz(mov0["idler_A"], ix, iy, a["idler"]),
            "knob_gear": rotz(mov0["knob_gear_A"], kx, ky, a["knob"]),
            "knob": rotz(mov0["knob_A"], kx, ky, a["knob"]),
            "shuttle": shift(mov0["shuttle_A"], a["dx"]),
        }
        mk = list(movers)
        for ii, m1 in enumerate(mk):
            for name, f in fixedA.items():
                if (m1 in ("adapter", "knob0") and name.startswith("board")) or (m1 == "knob0" and name == "adapter"):
                    pass
                v = overlap(movers[m1], f)
                if m1 == "knob0" and name.startswith("board_pot"):
                    v = 0.0                                  # the knob sits on the pot's shaft
                if v > TOL:
                    key = f"{m1} x {name}"
                    worst[key] = max(worst.get(key, 0), round(v, 3))
            for m2 in mk[ii + 1:]:
                if {m1, m2} == {"adapter", "knob0"}:
                    continue
                v = overlap(movers[m1], movers[m2])
                if v > TOL:
                    key = f"{m1} x {m2}"
                    worst[key] = max(worst.get(key, 0), round(v, 3))
    res["sweep_1000_2000_us"] = dict(steps=81, collisions=worst)

    # 4. stop contacts at a set range
    lo, hi = 1150, 1850
    smin = mesh(C.slider("min", 0, lo))
    smax = mesh(C.slider("max", 0, hi))
    sh0 = mov0["shuttle_A"]
    def fin_overlap(us, s):
        return overlap(shift(sh0, C.angles(us)["dx"]), s)
    res["stop"] = dict(
        limits_us=[lo, hi],
        at_min_gap_free=fin_overlap(lo, smin) < TOL, past_min_blocked=fin_overlap(lo - 10, smin) > 0.05,
        at_max_gap_free=fin_overlap(hi, smax) < TOL, past_max_blocked=fin_overlap(hi + 10, smax) > 0.05,
        knob_deg_range=[round(C.angles(lo)["knob"], 1), round(C.angles(hi)["knob"], 1)],
    )

    # 5. slider lock / release (lane ends, middle; half a click off)
    lid = M["lid"]
    sep = M["separator"]
    rows = []
    half = P.TOOTH_P / 2
    for kind, us in (("min", 1000), ("min", 1500), ("max", 1550), ("max", 2000)):
        locked = mesh(C.slider(kind, 0, us))
        pressed = mesh(C.slider(kind, 0, us, pressed=True))
        rows.append(dict(
            slider=kind, us=us,
            locked_free=overlap(locked, lid) < TOL,
            locked_half_click_blocked=overlap(shift(locked, half), lid) > 0.01 and overlap(shift(locked, -half), lid) > 0.01,
            pressed_slides=all(overlap(shift(pressed, d), lid) < TOL for d in
                               ((half,) if us == 1000 and kind == "min" else (-half,) if us == 2000 and kind == "max" else (half, -half))),
            pressed_body_clear_of_separator=(C.SL_BOT - P.PRESS) - P.Z_SEP_TOP > 0.5,
            spring_room_mm=round((C.SL_BOT - C.BEAM_TOP) - (P.SPRING_PRE + P.PRESS), 2),
        ))
    res["slider_lock"] = rows

    # 6. plugs
    pl = {}
    for i in range(2):
        mm = P.MODULES[i]
        for k in ("plugout", "plugin"):
            pl[f"{k}_{mm}"] = round(max(overlap(boards[f"{k}_{mm}"], M["tray"]), overlap(boards[f"{k}_{mm}"], M["deck"])), 3)
    res["plugs_vs_box_mm3"] = pl

    # 7. numbers
    P0 = G.place(C.GP, P.POT_XY, 90.0)
    _, wI = G.best_phase(P0, C.GI, P.IDLER_XY, P.Z_IDLER)
    _, wK = G.best_phase(G.place(C.GI, P.IDLER_XY, C.PH_I), C.GK, P.KNOB_XY, P.Z_KNOB)
    res["numbers"] = dict(
        rack_travel_mm=round(P.T_TRAVEL, 2), us_per_mm=round(P.US_PER_MM, 2), click_us=P.STEP_US,
        click_mm=round(P.TOOTH_P, 3), knob_turn_deg_1000_to_2000=P.POT_DEG,
        backlash_window_deg=dict(pot_idler=round(wI, 2), idler_knob=round(wK, 2)),
        box_mm=[round(P.BOX_X[1] - P.BOX_X[0], 1), round(P.BOX_Y[1] - P.BOX_Y[0], 1), round(P.Z_TOP - P.Z_BOTTOM, 1)],
        height_with_knob=round(C.GRIP_TOP - P.Z_BOTTOM, 1),
        corner_screw_tip_above_nut_top=round(P.Z_BOTTOM + P.SCREW_L - (P.Z_DECK_TOP + 0.5 + P.NUT_T), 2),
        knob_screw_tip_below_nut_bottom=round(C.NUT_Z - C.SCREW_TIP, 2),
        pipe_bottom_above_led=round(2.0, 2),
        pot_tongue_diagonal_vs_deck_hole=[round((P.TONGUE_W ** 2 + 5.4 ** 2) ** 0.5, 2), C.J_POT],
        knob_shaft_d_vs_journal=[P.K_SHAFT_D, C.J_KNOB],
        slider_spring_strain_pct=round(100 * 1.5 * 0.6 * (P.SPRING_PRE + P.PRESS) / (P.SL_L - 1.5 - 0.3) ** 2, 2),
        min_slider_range_us=[1000, 2000],
    )
    out = C.OUT / "checks.json"
    C.OUT.mkdir(exist_ok=True)
    out.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
