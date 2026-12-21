#!/usr/bin/env python3
"""
Project Clamp v19.2: compact swivel (Design C). Turns the Design B fixed base into a swivel arm without the tall
Design A pedestal.

Why. Design A hangs the swivel servo upright under the arm: the base reaches down round both of its discs to a pedestal,
so the lift axis S1 sits 60.9 mm higher above the car than Design B (pedestal floor z -111.9 against -51.0), the base is
124 mm tall and it needs its own car plate. This swivel goes between the Design B fixed base and the car instead:

    v19.1 / v20 fixed base (unchanged, its own 4 x M3 x 12)          z -51.0 = turntable top (was the car plate top)
    turntable  (10 mm deck + a housing for the swivel servo)        z -61.0 .. -51.0, housing up to z -22
    ring       (fixed gear + centre post + 4 mm flange)             z -75.5 .. -54.0
    v20 Design B car plate, or the car itself (same 4 holes)        top at z -75.5

S1 rises only 24.5 mm over Design B (Design A: 60.9). The swivel servo stands upright BEHIND the base and turns with it:
a 16-tooth pinion on its output disc rolls round a 16-tooth gear fixed to the car (planetary, 1:1), so a servo turn of
phi turns the arm by phi, in the same direction as Design A's upside-down servo: the v19.1 firmware works unchanged
(HAS_SWIVEL = true, swivel servo on pin 8, YAW_DIR = -1, -90..90 deg).

Fits to the v20 / v19.1 parts:
  * the ring's 4 car screws are the fixed base's own pattern (x -37.5 / -14, y +-16 / +-18), so the ring bolts into the
    v20 Design B car plate's heat-set inserts, or straight to the car with M3 nuts, like the fixed base did;
  * the turntable has 4 heat-set inserts (4.9 mm, the size that worked in our car plate) at the same pattern, so
    the fixed base screws on with its usual M3 x 12. The base, arm, follower, head and claws are not changed, and the
    link interface (S1, S2, G1, G2) is untouched.
Fits are our FDM (P1S, PLA) values from v20: M3 holes 3.4, nut pockets 5.6, inserts 4.9, servo pocket 0.25 per side.

Frame: the v19 / v20 model (S1 at the origin, +x = car front, z up), so every part here can be checked in place against
the arm. Run from the branch root:

    python cad/swivel_compact_v19_2.py          # writes out_v19.2_compact_swivel/ (STL to print, STEP, report.json)
    python cad/swivel_compact_v19_2.py --quick  # build and export only, skip the checks

Nothing here has been printed. See the README section "v19.2 compact swivel" for what was checked.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import clamp_arm_v20 as V20  # noqa: E402  (v19.1 with the FDM fits: the base and arm that will be printed)
from build123d import Plane, Pos, Solid, export_step, export_stl  # noqa: E402
from clamp_arm import box, cyl_z, involute_gear, prism  # noqa: E402
from shapely import affinity  # noqa: E402
from shapely.geometry import Polygon  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

V19, V16, V17, V18, Y, Z = V20.V19, V20.V16, V20.V17, V20.V18, V20.Y, V20.Z
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "out_v19.2_compact_swivel")

# ============================== NUMBERS ==============================
TT_TOP = Y.FLOOR_Z[0]            # -51.0: the fixed base's floor bottom = turntable top (the old car plate top)
DECK_T = 10.0                    # turntable deck: the base's M3 x 12 reach 9 mm below its floor (tip at z -60)
TT_BOT = TT_TOP - DECK_T         # -61.0: deck bottom, rests on the fixed gear's top face (the thrust face)
YAW = (-26.0, 0.0)               # swivel axis: middle of the base's 4-screw pattern

# gears: module 2, 16 teeth, 25 deg (the claws use 25 deg too: no undercut at 16 teeth, stronger roots)
GM, GZ, GPA = 2.0, 16, 25.0
G_BL, G_DA = 0.25, 0.3           # tooth thinning and extra centre distance, as the claw gears (FDM: rather loose than tight)
CD = GM * GZ + G_DA              # 32.3 mm, yaw axis to the servo shaft
R_TIP, R_ROOT = GM * GZ / 2 + GM, GM * GZ / 2 - 1.25 * GM
FIX_Z = (TT_BOT - 10.5, TT_BOT)  # fixed gear -71.5 .. -61.0
PIN_TEETH_Z = (TT_BOT - 10.0, TT_BOT - 1.0)   # pinion teeth -71 .. -62 (1 mm under the deck: they turn against it)
DISC_FACE_Z = TT_BOT             # the servo's output disc face = pinion hub top
PIN_HUB_R = 9.5                  # hub -62 .. -61, inside the deck's 21 mm disc hole
FLANGE_Z = (FIX_Z[0] - 4.0, FIX_Z[0])         # ring flange -75.5 .. -71.5; the pinion clears it by 0.5
FLANGE_R = 26.5
PLATE_TOP = FLANGE_Z[0]          # -75.5: car plate top (or car deck)

# centre post + cap: the turntable turns on the post, the cap holds it down (the arm's weight tips it forward)
POST_R = 8.0
BORE_R = 8.25                    # 16.5 bore for the 16.0 post (FDM)
CB_R, CB_FLOOR = 15.4, TT_TOP - 3.2           # counterbore for the cap in the deck top
CAP_R, CAP_GAP = 15.0, 0.2       # cap bottom 0.2 above the counterbore floor (one layer): end play
POST_TOP = CB_FLOOR + CAP_GAP    # -54.0
CAP_TOP = TT_TOP - 0.1           # cap stays 0.1 under the deck top: the base floor never touches it
INSERT_R = 4.9 / 2               # heat-set insert holes (our car plate: 4.9 and 5.0 both worked)
INSERT_DEPTH_POST = 8.0

# swivel servo: upright, output disc DOWN, case length along y; shaft 10 mm from the case's short (-y) end
SERVO_Y = -10.0
SERVO_X = YAW[0] - math.sqrt(CD ** 2 - (SERVO_Y - YAW[1]) ** 2)
SERVO_C = DISC_FACE_Z + Z.FACE   # -35.0: servo centre
CASE_Z = (SERVO_C - V19.BODY_AX / 2, SERVO_C + V19.BODY_AX / 2)
CLR = 0.25                       # case in its pocket, per side
WALL = V19.CW                    # 2.4, as the v19 housings
WALL_TOP = -22.0
DISC_HOLE_R = 10.5               # the disc (20) passes through the deck when the servo drops in from the top
SET_Z = -38.0
SET_Y = 5.0                      # set screw: through the back (-x) wall onto the case

BASE_HOLES = [(-37.5, -16.0), (-37.5, 16.0), (-14.0, -18.0), (-14.0, 18.0)]     # the fixed base's car screws
FRONT_X, FRONT_CHAMFER = 6.0, 3.0   # as the v20 car plate: the follower dips below z -51 from x 10.5 forward
TT_HALF_W = 25.0


def servo_loc():
    """Swivel servo: shaft at (SERVO_X, SERVO_Y), along -z (output disc down), case length along -y from the shaft."""
    return Plane(origin=(SERVO_X, SERVO_Y, SERVO_C), x_dir=(0, -1, 0), z_dir=(0, 0, -1)).location


def case_box():
    """World (x0, x1, y0, y1) of the servo case."""
    bx = (Z.BODY_X[0], Z.BODY_X[1])                           # along the case length: -30 .. +10, local x -> world -y
    return SERVO_X + Z.BODY_Y[0], SERVO_X + Z.BODY_Y[1], SERVO_Y - bx[1], SERVO_Y - bx[0]


def disc_screws():
    """World xy of the 4 disc screws (the servo's own 2 x 7 self-tappers), from the servo's own hole pattern."""
    loc = servo_loc()
    out = []
    for x, y in V16.disc_pts(0, 0):
        p = (loc * Pos(x, y, Z.FACE)).position
        out.append((round(p.X, 4), round(p.Y, 4)))
    return out


def gear_poly(cx, cy, phase):
    return involute_gear(GM, GZ, cx, cy, phase, backlash=G_BL, pa_deg=GPA)


# Phase: the fixed gear has a tooth pointing at the servo shaft; the pinion has a gap there (half a pitch on).
TOWARD = math.degrees(math.atan2(SERVO_Y - YAW[1], SERVO_X - YAW[0]))
FIX_PHASE = TOWARD
PIN_PHASE = TOWARD + 180.0 + 180.0 / GZ


def mesh_polys(theta):
    """Both gears in the TURNTABLE's frame with the arm turned by theta (deg, about +z): the fixed gear turns by -theta
    about the yaw axis; the pinion (servo output) turns by +theta about the shaft (1:1, same sense)."""
    f = affinity.rotate(gear_poly(*YAW, FIX_PHASE), -theta, origin=YAW)
    p = affinity.rotate(gear_poly(SERVO_X, SERVO_Y, PIN_PHASE), theta, origin=(SERVO_X, SERVO_Y))
    return f, p


# ============================== PARTS ==============================
def make_ring():
    """Fixed to the car: flange with the base's 4 car screws, the 16-tooth gear, the centre post with an insert."""
    r = cyl_z(*YAW, FLANGE_R, *FLANGE_Z)
    for x, y in BASE_HOLES:
        r = r - cyl_z(x, y, V16.FREE_R, FLANGE_Z[0] - 1, FLANGE_Z[1] + 1) - V16.countersink((x, y, FLANGE_Z[1]), -1, "z")
    r = r + prism(gear_poly(*YAW, FIX_PHASE), FIX_Z[0] - 0.01, FIX_Z[1], spline=False)
    r = r + cyl_z(*YAW, POST_R, FIX_Z[1] - 0.01, POST_TOP)
    r = r - cyl_z(*YAW, INSERT_R, POST_TOP - INSERT_DEPTH_POST, POST_TOP + 1)
    return r


def make_cap():
    c = cyl_z(*YAW, CAP_R, POST_TOP, CAP_TOP)
    return c - cyl_z(*YAW, V16.FREE_R, POST_TOP - 1, CAP_TOP + 1) - V16.countersink((YAW[0], YAW[1], CAP_TOP), -1, "z")


def deck_outline():
    x0, x1, y0, y1 = case_box()
    back = x0 - CLR - WALL - 4.5                      # room behind the housing for the set-screw boss
    rect = Polygon([(back, -TT_HALF_W), (FRONT_X, -TT_HALF_W), (FRONT_X, TT_HALF_W), (back, TT_HALF_W)])
    return rect.buffer(-5.0, join_style=1).buffer(5.0, join_style=1), back


def make_pinion():
    p = prism(gear_poly(SERVO_X, SERVO_Y, PIN_PHASE), *PIN_TEETH_Z, spline=False)
    p = p + cyl_z(SERVO_X, SERVO_Y, PIN_HUB_R, PIN_TEETH_Z[1] - 0.01, DISC_FACE_Z)
    p = p - cyl_z(SERVO_X, SERVO_Y, Z.DISC_SCREW_HEAD, PIN_TEETH_Z[0] - 1, DISC_FACE_Z + 1)   # reach the disc's centre screw
    seat = DISC_FACE_Z - V19.UNDER_HEAD                                                      # 3.3 mm under each head
    for x, y in disc_screws():
        p = p - cyl_z(x, y, V18.DS_HOLE_R, seat - 0.01, DISC_FACE_Z + 1)
        p = p - cyl_z(x, y, V18.DS_CB_R, PIN_TEETH_Z[0] - 1, seat)
    return p


def make_turntable():
    outline, back = deck_outline()
    t = prism(outline, TT_BOT, TT_TOP, spline=False)
    # front top chamfer (the follower's lowest pass), as the car plate
    wedge = Polygon([(FRONT_X - FRONT_CHAMFER, TT_TOP + 0.01), (FRONT_X + 0.01, TT_TOP + 0.01), (FRONT_X + 0.01, TT_TOP - FRONT_CHAMFER)])
    t = t - Y.xz_poly(wedge, -TT_HALF_W - 1, TT_HALF_W + 1)
    # pivot: bore round the post, counterbore for the cap
    t = t - cyl_z(*YAW, BORE_R, TT_BOT - 1, CB_FLOOR + 0.01) - cyl_z(*YAW, CB_R, CB_FLOOR, TT_TOP + 1)
    for x, y in BASE_HOLES:                                       # inserts straight through, like the v20 car plate
        t = t - cyl_z(x, y, INSERT_R, TT_BOT - 1, TT_TOP + 1)
    # servo housing: walls round the case from the deck up to WALL_TOP, the case sits in a pocket on the deck
    x0, x1, y0, y1 = case_box()
    ix0, ix1, iy0, iy1 = x0 - CLR, x1 + CLR, y0 - CLR, y1 + CLR
    t = t + box(ix0 - WALL, ix1 + WALL, iy0 - WALL, iy1 + WALL, TT_TOP - 0.01, WALL_TOP)
    # set-screw boss on the back (-x) wall: M3 x 8 through the wall onto the case, nut dropped in from the top
    bz1 = WALL_TOP
    t = t + box(ix0 - WALL - 4.0, ix0 - WALL + 0.01, SET_Y - 5.0, SET_Y + 5.0, TT_TOP - 0.01, bz1)
    t = t - box(ix0, ix1, iy0, iy1, CASE_Z[0] - CLR, WALL_TOP + 1)                          # the pocket, open at the top
    t = t - cyl_z(SERVO_X, SERVO_Y, DISC_HOLE_R, TT_BOT - 1, CASE_Z[0] - CLR + 0.01)        # the disc drops through
    # wire slot: the long (+y) end wall, open at the top
    t = t - box(SERVO_X - 4.0, SERVO_X + 4.0, iy1 - 1, iy1 + WALL + 1, CASE_Z[0] + 6.0, WALL_TOP + 1)
    hole = Solid.make_cylinder(V16.FREE_R, 10.0, Plane(origin=(ix0 - WALL - 4.5, SET_Y, SET_Z), z_dir=(1, 0, 0)))
    t = t - hole
    nut_x = ix0 - WALL - 2.0                                                                   # nut slot in the boss
    t = t - box(nut_x - V16.NUT_T / 2, nut_x + V16.NUT_T / 2, SET_Y - V16.NUT_AF / 2, SET_Y + V16.NUT_AF / 2,
                SET_Z - V16.NUT_AF / 2 / math.cos(math.pi / 6), WALL_TOP + 1)
    return t



def parts():
    return {"ring": make_ring(), "cap": make_cap(), "turntable": make_turntable(), "pinion": make_pinion()}


# ============================== EXPORT ==============================
PRINT_DOWN = {"ring": "flange on the bed (gear and post up, no supports)",
              "turntable": "deck bottom on the bed (housing up; the cap counterbore and insert holes open upward)",
              "pinion": "screw-head side on the bed (hub up)",
              "cap": "flat bottom on the bed"}


def export_all(P, out=OUT):
    import trimesh
    os.makedirs(out, exist_ok=True)
    info = {}
    for k, s in P.items():
        bb = s.bounding_box()
        flat = Pos(-(bb.min.X + bb.max.X) / 2, -(bb.min.Y + bb.max.Y) / 2, -bb.min.Z) * s       # all print as modelled (z up)
        export_stl(flat, os.path.join(out, f"{k}.stl"), tolerance=0.01, angular_tolerance=0.1)
        export_step(s, os.path.join(out, f"{k}.step"))
        m = trimesh.load(os.path.join(out, f"{k}.stl"))
        info[k] = {"size_mm": [round(float(v), 1) for v in m.extents], "volume_cm3": round(float(m.volume) / 1000, 2),
                   "watertight": bool(m.is_watertight), "print": PRINT_DOWN[k], "valid": bool(s.is_valid)}
    return info


# ============================== CHECKS ==============================
def run_checks(P):
    import trimesh
    import car_plate_v20 as CP

    tmp = os.path.join(OUT, "_tmp")
    os.makedirs(tmp, exist_ok=True)
    M = {}

    def mesh(name, solid):
        f = os.path.join(tmp, name + ".stl")
        export_stl(solid, f, tolerance=0.01, angular_tolerance=0.1)
        M[name] = trimesh.load(f)
        return M[name]

    for k, s in P.items():
        mesh(k, s)
    # v20 Design B car plate, lowered under the ring (same 4 inserts, same shape)
    CP.Z_TOP, CP.Z_BOT = PLATE_TOP, PLATE_TOP - CP.THICK
    mesh("car_plate", CP.make_plate())
    mesh("base", Y.make_base(False))
    mesh("lift_servo", Z.lift_servo_loc() * Z.servo_dual())
    mesh("yaw_servo", servo_loc() * Z.servo_dual())
    arm_src = {"arm": Y.make_arm(), "follower": Y.make_follower(), "head": V19.make_head(),
               "clawL": V19.make_claw_teeth(-1), "clawR": V19.make_claw_teeth(1)}
    for k, s in arm_src.items():
        mesh(k, s)

    def vol(a, b):
        if np.any(a.bounds[1] < b.bounds[0]) or np.any(b.bounds[1] < a.bounds[0]):
            return 0.0
        i = trimesh.boolean.intersection([a, b], engine="manifold")
        return float(i.volume) if len(i.vertices) else 0.0

    def rotz(m, deg, about):
        m = m.copy()
        m.apply_transform(trimesh.transformations.rotation_matrix(math.radians(deg), [0, 0, 1], [about[0], about[1], 0]))
        return m

    rep = {}
    # 1. everything in place at yaw 0: every pair must only touch (0 mm3)
    names = ["car_plate", "ring", "cap", "turntable", "pinion", "base", "lift_servo", "yaw_servo"]
    static = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            v = vol(M[a], M[b])
            if v > 0.01:
                static.append([a, b, round(v, 3)])
    rep["static_overlaps_mm3"] = static
    # 2. gear mesh in 2D across the whole swivel range: no overlap, always in contact (gap = backlash only)
    mesh_rows, worst_ov, worst_gap = [], 0.0, 0.0
    for th in np.arange(-95.0, 95.01, 1.0):
        f, p = mesh_polys(th)
        ov = f.intersection(p).area
        gap = f.distance(p)
        worst_ov, worst_gap = max(worst_ov, ov), max(worst_gap, gap)
        if th % 15 == 0:
            mesh_rows.append([float(th), round(ov, 4), round(gap, 3)])
    f, p = mesh_polys(5.0)
    wrong = affinity.rotate(gear_poly(SERVO_X, SERVO_Y, PIN_PHASE), -5.0, origin=(SERVO_X, SERVO_Y))
    rep["gear_mesh"] = {"module": GM, "teeth": [GZ, GZ], "pressure_deg": GPA, "centre_distance": CD, "face_mm": [10.5, 9.0],
                        "max_overlap_mm2": round(worst_ov, 4), "max_gap_mm": round(worst_gap, 3), "table_deg_ov_gap": mesh_rows,
                        "sense_check_wrong_sense_overlap_mm2_at_5deg": round(f.intersection(wrong).area, 2)}
    # 3. swivel sweep in 3D: everything that turns against everything fixed to the car
    turning = ["turntable", "base", "lift_servo", "yaw_servo"]
    fixed = ["car_plate", "ring", "cap"]
    sweep = []
    for th in (-90.0, -60.0, -30.0, 0.0, 30.0, 60.0, 90.0):
        mv = {k: rotz(M[k], th, YAW) for k in turning}
        pin = rotz(rotz(M["pinion"], th, (SERVO_X, SERVO_Y)), th, YAW)
        mv["pinion"] = pin
        for a in mv:
            for b in fixed:
                v = vol(mv[a], M[b])
                if v > 0.05:
                    sweep.append([th, a, b, round(v, 3)])
    rep["swivel_sweep"] = {"angles": [-90, -60, -30, 0, 30, 60, 90], "overlaps_mm3": sweep}
    # 4. the arm over its whole lift travel against the turntable and the swivel servo (they turn together)
    G1H, S2Z, AL = Y.G1H, Y.S2[1], Y.ARM_L
    hits, close = [], []
    for th in list(np.arange(-31.0, 27.01, 2.0)) + [-33.25, 29.0]:
        t = math.radians(th)
        g = (AL * math.cos(t), AL * math.sin(t))
        T = trimesh.transformations.translation_matrix((g[0] - G1H[0], 0, g[1] - G1H[1]))
        Ts = {"arm": trimesh.transformations.rotation_matrix(-t, [0, 1, 0], [0, 0, 0]),
              "follower": trimesh.transformations.rotation_matrix(-t, [0, 1, 0], [0, 0, S2Z]), "head": T, "clawL": T, "clawR": T}
        for k, Tk in Ts.items():
            m = M[k].copy()
            m.apply_transform(Tk)
            for o in ("turntable", "yaw_servo", "pinion"):
                v = vol(m, M[o])
                if v > 0.01:
                    hits.append([float(th), k, o, round(v, 3)])
            near = m.vertices[(m.vertices[:, 0] <= FRONT_X + 0.5) & (m.vertices[:, 0] > YAW[0])]
            if len(near):
                close.append([float(th), k, round(float(near[:, 2].min() - TT_TOP), 2)])
    close.sort(key=lambda c: c[2])
    rep["arm_sweep"] = {"hits": hits, "closest_mm_above_turntable_top": close[:3]}
    # 5. screw paths (a 2.9 mm rod along each screw, through the parts it must pass)
    paths = []

    def rod(x, y, z0, z1, r=1.45):
        c = trimesh.creation.cylinder(radius=r, height=z1 - z0)
        c.apply_translation((x, y, (z0 + z1) / 2))
        return c

    for x, y in BASE_HOLES:
        paths.append(["base to turntable insert", [x, y], round(vol(rod(x, y, TT_BOT + 0.5, Y.FLOOR_Z[1]), M["turntable"]) +
                                                                vol(rod(x, y, TT_BOT + 0.5, Y.FLOOR_Z[1]), M["base"]), 3)])
        paths.append(["ring to car plate / car", [x, y], round(vol(rod(x, y, FLANGE_Z[0], FLANGE_Z[1]), M["ring"]), 3)])
        # the ring's screws go in before the turntable: nothing above them but air then; the pinion sweeps 0.5 mm over the heads
    paths.append(["cap screw into the post insert", list(YAW), round(vol(rod(*YAW, POST_TOP - 6, CAP_TOP), M["ring"]) +
                                                                     vol(rod(*YAW, POST_TOP - 6, CAP_TOP), M["cap"]), 3)])
    for x, y in disc_screws():
        paths.append(["pinion to output disc (2 x 7)", [x, y], round(vol(rod(x, y, PIN_TEETH_Z[0], DISC_FACE_Z, 1.1), M["pinion"]), 3)])
    # screwdriver from above onto the base screws: clear of the housing?
    for x, y in BASE_HOLES:
        paths.append(["driver from above onto base screw", [x, y], round(vol(rod(x, y, Y.FLOOR_Z[1] + 0.2, 60.0, 3.2), M["turntable"]), 3)])
    rep["screw_paths"] = {"checked": len(paths), "blocked": [p for p in paths if p[2] > 0.01], "all": paths}
    # 6. screw lengths
    rep["screws"] = {"base_M3x12_tip_z": Y.FLOOR_Z[1] - 12.0, "turntable_bottom_z": TT_BOT,
                     "base_screw_tip_above_pinion_top_mm": round(Y.FLOOR_Z[1] - 12.0 - PIN_TEETH_Z[1], 2),
                     "disc_screw_into_disc_mm_if_7_under_head": round(V18.DISC_SCREW_L - V19.UNDER_HEAD, 2),
                     "ring_M3x12_into_plate_mm": round(12.0 - (FLANGE_Z[1] - FLANGE_Z[0]), 2)}
    # 7. heights and envelope
    pts = []
    for th in np.arange(-90.0, 90.01, 5.0):
        for k in ("turntable", "yaw_servo"):
            pts.append(rotz(M[k], th, YAW).vertices[:, :2])
        pts.append(rotz(rotz(M["pinion"], th, (SERVO_X, SERVO_Y)), th, YAW).vertices[:, :2])
    pts = np.vstack(pts)
    behind = pts[pts[:, 0] < YAW[0]]
    rep["heights"] = {"S1_above_plate_top_mm": round(-PLATE_TOP, 1), "design_B_S1_above_plate_top_mm": round(-TT_TOP, 1),
                      "design_A_S1_above_pedestal_floor_mm": round(-Y.PED_FLOOR[0], 1),
                      "rise_over_design_B_mm": round(TT_TOP - PLATE_TOP, 1),
                      "rise_saved_vs_design_A_mm": round(-Y.PED_FLOOR[0] + PLATE_TOP, 1),
                      "swivel_servo_top_z": round(SERVO_C + Z.FACE, 2), "housing_top_z": WALL_TOP}
    rep["envelope"] = {"turning_parts_max_radius_from_yaw_axis_mm": round(float(np.max(np.hypot(behind[:, 0] - YAW[0], behind[:, 1] - YAW[1]))), 1),
                       "x_min_any_yaw": round(float(pts[:, 0].min()), 1), "y_range_any_yaw": [round(float(pts[:, 1].min()), 1), round(float(pts[:, 1].max()), 1)],
                       "lowest_turning_part_above_plate_top_mm": round(PIN_TEETH_Z[0] - PLATE_TOP, 2),
                       "car_plate_x": [CP.X_REAR, CP.X_FRONT]}
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)
    return rep, M


def picture(M, rep, path):
    """Side and top views for the README."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    cols = {"car_plate": "#2e8b57", "ring": "#d98c1f", "cap": "#b5651d", "turntable": "#3a6ea5", "pinion": "#e0b030",
            "base": "#777777", "lift_servo": "#222222", "yaw_servo": "#222222", "arm": "#9ab", "follower": "#9ab", "head": "#9ab",
            "clawL": "#9ab", "clawR": "#9ab"}
    fig, axs = plt.subplots(1, 2, figsize=(14, 6.2))
    for ax, (i, j), title in ((axs[0], (0, 2), "side (looking from -y), arm at 0 deg"), (axs[1], (0, 1), "top view, swivel at 0 deg")):
        order = list(cols) if i == 0 and j == 2 else ["car_plate", "ring", "turntable", "pinion", "yaw_servo", "base", "lift_servo", "cap"]
        for k in order:
            if k not in M:
                continue
            m = M[k]
            v = m.vertices[:, [i, j]]
            polys = [Polygon(v[f]) for f in m.faces]
            sil = unary_union([p for p in polys if p.area > 1e-3]).buffer(0.01)
            for g in getattr(sil, "geoms", [sil]):
                x, y = g.exterior.xy
                ax.fill(x, y, color=cols[k], alpha=0.55 if k not in ("arm", "follower", "head", "clawL", "clawR") else 0.25, lw=0.5, ec="k")
        ax.set_aspect("equal")
        ax.grid(alpha=0.25)
        ax.set_title(title, fontsize=10)
    h = rep["heights"]
    axs[0].axhline(PLATE_TOP, color="k", lw=0.6)
    axs[0].text(-140, PLATE_TOP + 1.5, f"car plate top: S1 is {h['S1_above_plate_top_mm']} mm above it "
                f"(Design B {h['design_B_S1_above_plate_top_mm']}, Design A {h['design_A_S1_above_pedestal_floor_mm']})", fontsize=8)
    axs[0].set_xlim(-150, 200)
    axs[0].set_ylim(-90, 60)
    r = rep["envelope"]["turning_parts_max_radius_from_yaw_axis_mm"]
    axs[1].add_patch(plt.Circle(YAW, r, fill=False, ls="--", color="r", lw=0.8))
    axs[1].text(YAW[0] - r, YAW[1] + r + 3, f"swivel servo + pinion sweep, R {r} mm (-90..+90)", color="r", fontsize=8)
    axs[1].set_xlim(-100, 30)
    axs[1].set_ylim(-80, 80)
    fig.suptitle("Clamp v19.2 compact swivel (Design C): ring (orange) on the v20 car plate (green), turntable (blue), "
                 "swivel servo upright behind the unchanged fixed base", fontsize=10)
    plt.tight_layout()
    plt.savefig(path, dpi=120)
    plt.close()


def main():
    P = parts()
    info = export_all(P)
    rep = {"parts": info, "fixed_base_module": "clamp_arm_v20 (v19.1 with FDM fits)",
           "numbers": {"yaw_axis": YAW, "servo_shaft": [round(SERVO_X, 3), SERVO_Y], "servo_centre_z": SERVO_C,
                       "turntable_z": [TT_BOT, TT_TOP], "ring_z": [FLANGE_Z[0], POST_TOP], "plate_top_z": PLATE_TOP,
                       "disc_screws_xy": disc_screws()}}
    if "--quick" not in sys.argv:
        chk, M = run_checks(P)
        rep.update(chk)
        json.dump(rep, open(os.path.join(OUT, "report.json"), "w"), indent=1)
        picture(M, rep, os.path.join(ROOT, "docs", "v19.2_compact_swivel.png"))
    json.dump(rep, open(os.path.join(OUT, "report.json"), "w"), indent=1)
    for k, v in info.items():
        print(f"{k:10s} {v['size_mm']} {v['volume_cm3']} cm3 watertight={v['watertight']} valid={v['valid']}")
    for k in ("static_overlaps_mm3", "gear_mesh", "swivel_sweep", "arm_sweep", "screws", "heights", "envelope"):
        if k in rep:
            print(k, json.dumps(rep[k] if k != "gear_mesh" else {a: b for a, b in rep[k].items() if a != "table_deg_ov_gap"}))
    if "screw_paths" in rep:
        print("screw paths:", rep["screw_paths"]["checked"], "checked, blocked:", rep["screw_paths"]["blocked"])


if __name__ == "__main__":
    main()
