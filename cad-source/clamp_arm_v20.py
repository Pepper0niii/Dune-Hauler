#!/usr/bin/env python3
"""
Project Clamp v20 FDM - v19.1 refitted for our Bambu Lab P1S (FDM, PLA, 0.4 mm nozzle), from our print of
the v19 fit test on that printer (2026-11-13).

Base: clamp_arm_v19_1 (v19 made stiffer: rounded deep links, closed-box claws with a flatter pocket and 18 mm fingertips,
16 mm gears). The first v20 draft was built on v19; the team then pointed at v19.1 as the design to print, so v20 now
imports v19.1. The design is v19.1's; only the fits the FDM print showed are changed, the kit is laid flat for FDM, and the
fit test is rebuilt so it survives FDM. The fits are the same whether the base is v19 or v19.1 (v19.1 keeps v19's joints,
hubs, nut pockets and bearing pockets).

What the team measured on the FDM-printed v19 fit test, and what v20 does with it:
  * Fork gauge, 52.0 mm inside: too tight; the gauge broke when pushed on, so the length could not be measured either.
    the team asked for at least 52.5. v20: the arm's fork plates' inside faces 52.5 mm apart (each plate 0.25 mm further
    out). The screw seats in the hubs stay where they were, so the servo's 2 x 7 screws reach exactly as far into the discs
    as in v19 (3.05 mm of plastic under each head plus the 0.25 mm the plate pulls in when tightened). The servo, its
    discs and every other part are not moved. The swivel base's bottom plate (Design A) follows the same rule.
  * Bearing pockets: the middle size (8.15) fits best. v20: unchanged (8.15).
  * Nut pockets: the smallest (5.6) fits best. v20: 5.6 across flats (v19: 5.7), everywhere.
  * M3 clearance holes: the middle size (3.4) is good. v20: unchanged (3.4).
  * Servo screws: went all the way in on the screw depth gauge. v20: v19's 3.3 mm under the head is kept.
New fit test (make_fit_test below):
  * Prints lying the way the real parts lie: bores and nut pockets horizontal, like the arm, follower and head on the bed.
    The v19 coupon stood up (its holes printed vertical, which comes out rounder than the parts' horizontal bores), and
    its fork gauge hung on a 5 x 7 mm crossbar printed across the layers.
  * The fork gauge is a short copy of the arm's fork: pads 4.5 mm thick, joined by a 16 x 8 mm crossbar 15 mm in front
    of the servo (room for the wire). The v19 gauge's crossbar sat 2 mm INSIDE the servo case's front face, so it could not
    slide fully over a real servo.
  * Each row has the size the parts use in the middle, with one step either side: bearings 8.10 / 8.15 / 8.20,
    nuts 5.5 / 5.6 / 5.7, M3 holes 3.3 / 3.4 / 3.5 (1, 2, 3 notches or dimples; 2 = the parts).
  * Length check: crossbar back face to nut block end = 67.00 mm; pad outsides 61.50 mm apart.

    python cad/clamp_arm_v20.py     # writes out_v20/ and print_kit/ (FDM: parts laid flat), about 30 min
Firmware: firmware/clamp_arm_v19_1/ (unchanged; the build prints whether its grip table still matches the CAD).
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm_v19_1 as V191  # noqa: E402  (imports v19, then patches the shared modules)
from clamp_arm import box, cyl_y  # noqa: E402
from shapely.geometry import Point, box as sbox_  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

V19 = V191.V19
V18, V17, V16, Y, Z = V19.V18, V19.V17, V19.V16, V19.Y, V19.Z
for _n in ("CRAB_STOP", "GEAR_T", "LA", "PA", "PB", "SIL_STOP", "stop_pins", "stop_post"):    # for check_assembly_v20
    globals()[_n] = getattr(V191, _n, None) or getattr(V19, _n)
cradle_grip, grip_table = V191.cradle_grip, V191.grip_table
Y.OUT = os.path.join(Y.ROOT, "out_v20")
Y.CHECK_DIR = os.path.join(Y.OUT, "_check_parts")

# ============================== FDM FITS (our measurements on the P1S) ==============================
FORK_IN = 52.5                   # arm fork plates, inside face to inside face (v19: 52.0 = servo + both discs, measured)
NUT_AF = 5.6                     # M3 nut pocket across flats (v19: 5.7)
BRG_D = V16.BRG_D                # 8.15, unchanged
M3_FREE = Y.M3_FREE              # 3.4, unchanged
assert abs(BRG_D - 8.15) < 1e-9 and abs(M3_FREE - 3.4) < 1e-9

V17.PLATE_IN = FORK_IN / 2                       # read by make_arm, the swivel base and the checks when they run
V17.PLATE_OUT = V17.PLATE_IN + Y.PLATE_T
V16.NUT_AF = NUT_AF
V19.NUT_R = NUT_AF / math.sqrt(3)                # the claw stop pins' nut pockets


def _disc_joint_y(part, cx, cz, sg):
    """v18's hub on a lift disc, with the hole fillers starting at the plate's inside face (v18 started them at the disc
    face, which with the wider fork would leave 0.25 mm posts standing in the gap). Screw seats unchanged."""
    po, pin = V17.PLATE_OUT, V17.PLATE_IN
    part = part + (cyl_y(cx, cz, V18.HUB_R, *sorted((sg * (po - 0.01), sg * V18.ARM_HUB_OUT))) - cyl_y(cx, cz, Z.DISC_SCREW_HEAD, -99, 99))
    for x, z in V16.disc_pts(cx, cz):
        part = part + cyl_y(x, z, 2.0, *sorted((sg * pin, sg * V18.ARM_HUB_OUT)))
        part = part - cyl_y(x, z, V18.DS_HOLE_R, *sorted((sg * (pin - 0.5), sg * (V18.ARM_HUB_OUT + 1))))
        part = part - cyl_y(x, z, V18.DS_CB_R, *sorted((sg * V18.ARM_SEAT, sg * (V18.ARM_HUB_OUT + 1))))
    return part - cyl_y(cx, cz, V18.CENTRE_R, *sorted((sg * V18.ARM_SEAT, sg * (V18.ARM_HUB_OUT + 1))))


V18._disc_joint_y = _disc_joint_y

# ============================== FIT TEST for FDM ==============================
FT_BOT = -12.0                   # flat bottom of the coupon (it prints lying like this, z up)
PAD_T = 4.5                      # gauge pads (the arm's plates are 3.5; the gauge is a tool, so thicker)
FT_XBAR = (V17.SERVO_FRONT + 15.0, V17.SERVO_FRONT + 23.0)    # 25..33, like the arm: 15 mm clear of the servo's front
BRG_TRY = (8.10, 8.15, 8.20)
NUT_TRY = (5.5, 5.6, 5.7)
HOLE_TRY = (3.3, 3.4, 3.5)
BAR = (FT_XBAR[1], 70.0)         # bearing bar
BRG_X = (42.0, 53.0, 64.0)
BRG_Z = -5.0
BLK = (70.0, 92.0)               # nut block
CAL_LEN = BLK[1] - FT_XBAR[0]    # 67.00


def make_fit_test():
    """FDM coupon: fork gauge (52.5 inside), three bearing pockets, nut pockets and M3 holes, each row centred on the
    size the parts use. Lies flat at z = FT_BOT; bores along y (horizontal when printed, like the parts)."""
    pin, pout = V17.PLATE_IN, V17.PLATE_IN + PAD_T
    pad = unary_union([Point(0, 0).buffer(12.0, 64), sbox_(0, FT_BOT, FT_XBAR[1], 4.0)]).convex_hull
    holes = [Point(x, z).buffer(V18.DS_HOLE_R, 32) for x, z in V16.disc_pts(0, 0)] + [Point(0, 0).buffer(Z.DISC_SCREW_HEAD, 32)]
    pad = pad.difference(unary_union(holes))
    g = None
    for sg in (1, -1):
        p = Y.xz_poly(pad, *sorted((sg * pin, sg * pout)))
        g = p if g is None else g + p
    g = g + box(FT_XBAR[0], FT_XBAR[1], -pout, pout, FT_BOT, 4.0)                       # crossbar 8 x 16, full width
    # bearing bar: 4 mm thick (bearing 3 wide), 14 tall; pockets through along y, 0.4 lead-in each side, notches on top
    bar = box(BAR[0] - 0.01, BAR[1] + 0.01, -2.0, 2.0, FT_BOT, 2.0)
    for k, (x, d) in enumerate(zip(BRG_X, BRG_TRY)):
        bar = bar - cyl_y(x, BRG_Z, d / 2, -3, 3)
        for sg in (1, -1):
            bar = bar - V16.pocket_chamfer((x, sg * 2.0, BRG_Z), -sg, "y", d / 2)
        for n in range(k + 1):
            bar = bar - box(x - 2.5 + 1.6 * n, x - 2.0 + 1.6 * n, -3, 3, 0.8, 3.0)
    g = g + bar
    # nut block: as v16's, rows 7 / 0 / -7, nut pocket + M3 x countersink at x 76, try-holes at x 86
    blk = box(BLK[0], BLK[1], -V16.H_NUT, V16.H_HEAD, FT_BOT, 12.0)
    for k, (zr, af, hd) in enumerate(zip((7.0, 0.0, -7.0), NUT_TRY, HOLE_TRY)):
        blk = blk - cyl_y(76.0, zr, V16.FREE_R, -V16.H_NUT - 1, V16.H_HEAD + 1) - V16.countersink((76.0, V16.H_HEAD, zr), -1, "y")
        blk = blk - Y.xz_poly(V16.hex_xz(76.0, zr, af, flats_tb=True), -V16.H_NUT - 1, -V16.H_NUT + V16.NUT_T)
        blk = blk - cyl_y(86.0, zr, hd / 2, -V16.H_NUT - 1, V16.H_HEAD + 1)
        for n in range(k + 1):
            blk = blk - box(70.9 + 1.2 * n, 71.5 + 1.2 * n, V16.H_HEAD - 0.6, V16.H_HEAD + 1, zr - 0.5, zr + 0.5)
    return g + blk


Y.make_fit_test = make_fit_test

# ============================== HARDWARE / FITS TABLE ==============================
_hw_v19 = V16.hardware_list                      # v19.1's (adds the M3 x 35 claw axle and the 16 mm gears)


def hardware_list():
    hw = _hw_v19()
    fits = []
    for f in hw["fits"]:
        if f[0] == "Nut pocket":
            f = ["Nut pocket", f"{NUT_AF:.1f} across flats x {V16.NUT_T:.1f} deep", "M3 nut 5.5 AF x 2.4",
                 "FDM, measured: fit_test rows 5.5 / 5.6 / 5.7"]
        elif f[0] == "Fork plates on the discs":
            f = ["Fork plates on the discs", f"flat, inside faces {FORK_IN:.1f} apart", f"servo + both discs {V17.DISC_SPAN:.1f} across (measured)",
                 "FDM: 52.0 broke the v19 gauge; plates pull 0.25 mm in when the disc screws are tightened"]
        elif f[0] == "Bearing pocket":
            f = f[:3] + ["FDM, measured: middle size; fit_test notches 8.10 / 8.15 / 8.20"]
        elif f[0] == "M3 clearance hole":
            f = f[:3] + ["FDM, measured: middle size; fit_test rows 3.3 / 3.4 / 3.5"]
        fits.append(f)
    hw["fits"] = fits
    return hw


for _m in (V16, V17, V18, V19, V191):
    _m.hardware_list = hardware_list

# ============================== FDM ORIENTATION OF THE KIT ==============================
# v13-v19 tilted every STL for a resin printer. FDM wants the biggest flat face down and few overhangs. Fixed choices where
# the part has an obvious face; otherwise the face (out of the 30 largest flat faces and the 6 axis directions) with the least
# steep overhang, needing at least 60 mm2 on the bed.
FIXED_DOWN = {"tough_resin/fit_test.stl": [(0, 0, -1)],     # its flat bottom (bores horizontal, like the parts)
              "tough_resin/base.stl": [(0, 0, -1)],         # its floor: about 1,270 mm2 on the bed
              # crab claws flat, so the gear axis is vertical and the walls form the teeth (layers never across a tooth)
              "gripper_teeth/jaw_left.stl": [(0, 0, -1), (0, 0, 1)], "gripper_teeth/jaw_right.stl": [(0, 0, -1), (0, 0, 1)],
              # the swivel base (Design A) is 124 mm tall with its column down to the swivel disc: on its floor it stands on 317 mm2
              # with layers across the column. Lie it on its front face: 124 x 46 x 52, layers along the column, less overhang.
              "with_swivel:tough_resin/base.stl": [(1, 0, 0)]}
# v19.1's deep curved arm: the least-overhang face stands it 89 mm tall with its layers across the link. Lie it on its side
# instead (lowest height with at least 200 mm2 on the bed): 139 x 62 x 47.5, layers along the link.
LOWEST = {"tough_resin/arm.stl"}
V16.ORIENT = {}                                           # v16's resin tilts off; orient_fdm() does the kit


def orient_fdm():
    import numpy as np
    import trimesh
    from trimesh.transformations import rotation_matrix

    def to_down(n):
        n = np.asarray(n, float) / np.linalg.norm(n)
        t = np.array([0.0, 0.0, -1.0])
        v, c = np.cross(n, t), float(n @ t)
        s = np.linalg.norm(v)
        if s < 1e-9:
            return np.eye(4) if c > 0 else rotation_matrix(math.pi, [1, 0, 0])
        return rotation_matrix(math.atan2(s, c), v / s)

    def score(m):
        z0 = m.bounds[0][2]
        fn, ar, zc = m.face_normals, m.area_faces, m.triangles_center[:, 2]
        contact = float(ar[(fn[:, 2] < -0.999) & (zc < z0 + 0.05)].sum())
        over = float(ar[(fn[:, 2] < -0.7071) & (zc > z0 + 0.3)].sum())
        return contact, over

    out = {}
    for kit in ("with_swivel", "no_swivel"):
        info = out[kit] = {}
        d = os.path.join(Y.ROOT, "print_kit", kit)
        for root, _, files in os.walk(d):
            for fn_ in sorted(files):
                if not fn_.endswith(".stl"):
                    continue
                fp = os.path.join(root, fn_)
                rel = os.path.relpath(fp, d).replace(os.sep, "/")
                m0 = trimesh.load(fp)
                vol0 = m0.volume
                key = f"{kit}:{rel}" if f"{kit}:{rel}" in FIXED_DOWN else rel
                if key in FIXED_DOWN:
                    cands = [np.array(v, float) for v in FIXED_DOWN[key]]
                else:
                    fac = sorted(zip(m0.facets_area, m0.facets_normal), key=lambda a: -a[0])[:30]
                    cands = [n for _, n in fac] + [np.array(v, float) for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
                best = None
                for n in cands:
                    m = m0.copy()
                    m.apply_transform(to_down(n))
                    c, o = score(m)
                    if (c < (200 if rel in LOWEST else 60) and key not in FIXED_DOWN) or max(m.extents[:2]) > 250:
                        continue
                    sc = m.extents[2] if rel in LOWEST else o - 0.3 * c
                    if best is None or sc < best[0]:
                        best = (sc, m, c, o, [round(float(x), 3) for x in n])
                _, m, c, o, n = best
                T = np.eye(4)
                T[:2, :2] = trimesh.bounds.oriented_bounds_2D(m.vertices[:, :2])[0][:2, :2]
                m.apply_transform(T)
                if m.extents[1] > m.extents[0]:
                    m.apply_transform(rotation_matrix(math.pi / 2, [0, 0, 1]))
                lo, hi = m.bounds
                m.apply_translation([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])
                assert m.is_watertight and abs(m.volume - vol0) < 1e-3 * vol0, rel
                m.export(fp)
                info[rel] = {"down_normal": n, "size_mm": [round(float(x), 1) for x in m.extents], "bed_contact_mm2": round(c),
                             "steep_overhang_mm2": round(o), "watertight": bool(m.is_watertight)}
        json.dump(info, open(os.path.join(d, "orientation.json"), "w"), indent=1)
    return out


def main():
    V191.main()                                   # builds, checks (incl. the claws' grip table and the firmware table), writes
                                                  # out_v20/ and print_kit/ (unoriented: ORIENT is empty)
    info = orient_fdm()
    for k, v in info["no_swivel"].items():
        print(f"FDM {k:36s} {v['size_mm']} bed {v['bed_contact_mm2']} mm2, steep overhang {v['steep_overhang_mm2']} mm2")
    rp = os.path.join(Y.OUT, "report.json")
    meta = json.load(open(rp))
    meta["V20_FDM"] = {"fork_inside": 2 * V17.PLATE_IN, "plate": [V17.PLATE_IN, V17.PLATE_OUT], "arm_seat": V18.ARM_SEAT,
                       "plastic_under_head": round(V18.ARM_SEAT - V17.PLATE_IN, 2), "nut_af": V16.NUT_AF, "bearing": BRG_D,
                       "m3_free": M3_FREE, "fit_test": {"bearings": BRG_TRY, "nuts": NUT_TRY, "holes": HOLE_TRY,
                                                        "length_mm": CAL_LEN, "pads_outside_mm": round(2 * (V17.PLATE_IN + PAD_T), 2)},
                       "orientation": info}
    json.dump(meta, open(rp, "w"), indent=1)
    print("v20 FDM:", json.dumps({k: v for k, v in meta["V20_FDM"].items() if k != "orientation"}))


if __name__ == "__main__":
    main()
