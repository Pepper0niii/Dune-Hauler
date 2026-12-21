#!/usr/bin/env python3
"""
Project Clamp v18 - every servo disc joint re-cut for the screws that come with the servos.

Each RDS3225 comes with a round PLASTIC disc and small self-tapping screws, 2 mm x 7 mm (round head; the thread cuts
its own way into the disc's holes, which sit on a 14 mm circle). v17 used bought countersunk M3 screws into metal
discs. In v18 every joint to a disc takes the servo's own 2 x 7 screws, the same way:
  * a Ø2.6 clearance hole through the printed part (the thread only bites the disc, so the screw clamps the part);
  * the head sits on a flat seat with 4 mm of plastic under it, so the screw goes 3 mm into the 4 mm disc;
  * a Ø5.4 counterbore takes the head (up to Ø5 x 1.6), flush with the outside.
Joints: jaw_left on the grip servo (4, from below, in deep pockets), the arm on both lift-servo discs (8), and the
base on the swivel servo's output disc (4, Design A only). The arm and swivel hubs grow 1 mm thicker (heads flush) and
1 mm wider (wall round the counterbores); the pedestal floor drops 1 mm to keep its gap under the swivel hub.
Everything else is v17. The direct-spline claw option is dropped.

    python clamp_arm_v18.py      # writes out_v18/ and print_kit/with_swivel, print_kit/no_swivel
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm_v17 as V17  # noqa: E402
from clamp_arm import box, cyl_y, cyl_z  # noqa: E402
from shapely.geometry import Point  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

V16, Y, Z = V17.V16, V17.Y, V17.Z
Y.OUT = os.path.join(Y.ROOT, "out_v18")
Y.CHECK_DIR = os.path.join(Y.OUT, "_check_parts")

DISC_SCREW_L = 7.0              # the servo's own disc screws: 2 mm self-tapping, round head, 7 mm under the head
DISC_SCREW_D = 2.0
DS_HOLE_R = 1.3                 # Ø2.6 clearance in the printed part
DS_HEAD = (2.5, 1.6)            # head up to Ø5.0 x 1.6
DS_CB_R = 2.7                   # Ø5.4 counterbore for the head
UNDER_HEAD = 4.0                # plastic under every head
INTO_DISC = DISC_SCREW_L - UNDER_HEAD             # 3 mm into the 4 mm disc
HUB_R = 11.0                    # hub rings 1 mm wider: 1.3 mm of wall outside the counterbores
CENTRE_R = 4.5                  # centre opening above the seats: the counterbores (4.3 from the axis) open into it
SEAT_Z = Y.GEAR_T - UNDER_HEAD                    # jaw_left: z 4, 4 mm of plastic to the disc face
HEAD_POCKET_R = 3.3             # jaw_left's pockets from below (deep: room for the screwdriver)
ARM_SEAT = Z.FACE + UNDER_HEAD                    # 31.8: head seat on the arm's hubs
ARM_HUB_OUT = ARM_SEAT + DS_HEAD[1]               # 33.4 (v17: 32.4)
BASE_SEAT = Y.YAW_BOT - UNDER_HEAD                # swivel hub, from below
BASE_ZB = BASE_SEAT - DS_HEAD[1]                  # bottom of the swivel hub (v17: 1 mm higher)
Y.PED_FLOOR = (BASE_ZB - 1.0 - 3.0, BASE_ZB - 1.0)   # pedestal floor keeps its 1 mm gap under the hub


def circ(x, y, r):
    return Point(x, y).buffer(r, 64)


# ============================== jaw_left: 4 screws from below ==============================
def finish_claw(k, side):
    """Left: 4 x 2 x 7 self-tapping from below, heads on a flat seat 4 mm under the disc face. Right: as v17."""
    if side > 0:
        return _finish_v17(k, side)
    px, py = Y.PA
    k = k - cyl_z(px, py, Z.DISC_SCREW_HEAD, Y.GEAR_T - 3.0, Y.GEAR_T + 1)        # room for the disc's centre screw head
    for x, y in V16.disc_pts(px, py):
        k = k - cyl_z(x, y, DS_HOLE_R, -8, Y.GEAR_T + 1) - cyl_z(x, y, HEAD_POCKET_R, -8, SEAT_Z)
    return k


_finish_v17 = V16.finish_claw
Y.finish_claw = finish_claw
V16.finish_claw = finish_claw


# ============================== arm: hubs on both lift discs ==============================
def _disc_joint_y(part, cx, cz, sg):
    """Arm hub on a lift disc (axis y, outside towards sg): 1 mm thicker and wider hub, 2 x 7 holes + counterbores."""
    po, face = V17.PLATE_OUT, Z.FACE
    part = part + (cyl_y(cx, cz, HUB_R, *sorted((sg * (po - 0.01), sg * ARM_HUB_OUT))) - cyl_y(cx, cz, Z.DISC_SCREW_HEAD, -99, 99))
    for x, z in V16.disc_pts(cx, cz):
        part = part + cyl_y(x, z, 2.0, *sorted((sg * face, sg * ARM_HUB_OUT)))              # fill v17's M3 holes
        part = part - cyl_y(x, z, DS_HOLE_R, *sorted((sg * (face - 0.5), sg * (ARM_HUB_OUT + 1))))
        part = part - cyl_y(x, z, DS_CB_R, *sorted((sg * ARM_SEAT, sg * (ARM_HUB_OUT + 1))))
    return part - cyl_y(cx, cz, CENTRE_R, *sorted((sg * ARM_SEAT, sg * (ARM_HUB_OUT + 1))))   # no sliver to the centre hole


_make_arm_v17 = Y.make_arm


def make_arm():
    a = _make_arm_v17()
    for sg in (1, -1):
        a = _disc_joint_y(a, *Y.S1, sg)
    return a


Y.make_arm = make_arm

# ============================== base: hub on the swivel servo's output disc ==============================
_make_base_v17 = Y.make_base


def make_base(swivel):
    b = _make_base_v17(swivel)
    if not swivel:
        return b
    yx, yy = Y.YAW_XY
    yb = Y.YAW_BOT
    b = b + (cyl_z(yx, yy, HUB_R, BASE_ZB, yb - 2.0 + 0.01) - cyl_z(yx, yy, Z.DISC_SCREW_HEAD, BASE_ZB - 1, yb + 1))
    for x, y in V16.disc_pts(yx, yy):
        b = b + cyl_z(x, y, 2.0, BASE_ZB, yb)                                                  # fill v17's M3 holes
        b = b - cyl_z(x, y, DS_HOLE_R, BASE_ZB - 1, yb + 0.5) - cyl_z(x, y, DS_CB_R, BASE_ZB - 1, BASE_SEAT)
    return b - cyl_z(yx, yy, CENTRE_R, BASE_ZB - 1, BASE_SEAT)                               # no sliver to the centre hole


Y.make_base = make_base


# ============================== fit test: disc gauge holes for the 2 x 7 screws ==============================
def make_fit_test():
    """v17's coupon; the disc gauge pads get Ø2.6 holes for the servo's 2 x 7 screws (no countersinks)."""
    g = V16._fit_core()
    holes = [circ(x, y, DS_HOLE_R) for x, y in V16.disc_pts(0, 0)] + [circ(0, 0, Z.DISC_SCREW_HEAD)]
    pad = circ(0, 0, 12.0).difference(unary_union(holes))
    for sg in (1, -1):
        p = V17.xz_poly(pad, *sorted((sg * V17.PLATE_IN, sg * V17.PLATE_OUT)))
        p = p - cyl_y(0, 0, V17.RECESS_R, *sorted((sg * (V17.PLATE_IN - 0.5), sg * Z.FACE)))
        g = g + p
    return g + box(V16.CAL_X[0], 13.0, -V17.PLATE_OUT, V17.PLATE_OUT, -3.5, 3.5)


Y.make_fit_test = make_fit_test

# ============================== checks and hardware ==============================
_bolt_paths_v17 = V16.bolt_paths


def bolt_paths():
    """v17 paths minus every disc screw; then each 2 x 7: shank from the seat to the disc face, and the head's room."""
    yx, yy = Y.YAW_XY
    out = [p for p in _bolt_paths_v17() if "disc screw" not in p[1]]
    B, H = 0.95, DS_HEAD[0]
    for jl in ("jaw_l", "jaw_l_t"):
        for k, (x, y) in enumerate(V16.disc_pts(*Y.PA)):
            out.append((jl, f"disc screw {k} (2 x 7)", cyl_z(x, y, B, SEAT_Z, Y.GEAR_T)))
            out.append((jl, f"disc screw {k} head", cyl_z(x, y, H, SEAT_Z - 8.0, SEAT_Z)))
    for sg in (1, -1):
        for k, (x, z) in enumerate(V16.disc_pts(*Y.S1)):
            nm = f"disc screw {'+' if sg > 0 else '-'}y {k}"
            out.append(("arm", nm, cyl_y(x, z, B, *sorted((sg * Z.FACE, sg * ARM_SEAT)))))
            out.append(("arm", nm + " head", cyl_y(x, z, H, *sorted((sg * ARM_SEAT, sg * (ARM_HUB_OUT + 0.5))))))
    for k, (x, y) in enumerate(V16.disc_pts(yx, yy)):
        out.append(("base", f"swivel disc screw {k}", cyl_z(x, y, B, BASE_SEAT, Y.YAW_BOT)))
        out.append(("base", f"swivel disc screw {k} head", cyl_z(x, y, H, BASE_ZB - 0.5, BASE_SEAT)))
    return out


V16.bolt_paths = bolt_paths
_hw_v17 = V16.hardware_list


def hardware_list():
    hw = _hw_v17()
    ho = hw["head_origin"]
    lab = "2 x 7 self-tapping round head (servo's bag)"
    for it in hw["items"]:
        L = it["label"]
        if it["kind"] != "screw" or not ("M3 x 8 countersunk" in L and "disc" in L or L.startswith("M3 x 12 countersunk, jaw_left")):
            continue
        it.update(L=DISC_SCREW_L, head="pan", dia=DISC_SCREW_D)
        if "jaw_left" in L:
            it["label"] = f"{lab}, jaw_left to grip-servo disc"
            it["p"][2] = round(SEAT_Z + ho[2], 3)
        elif "arm to lift-servo" in L:
            it["label"] = f"{lab}, arm to lift-servo disc"
            it["p"][1] = round(math.copysign(ARM_SEAT, it["p"][1]), 3)
        else:
            it["label"] = f"{lab}, base to the swivel servo's output disc"
            it["p"][2] = round(BASE_SEAT, 3)
    hw["fits"] = [f for f in hw["fits"] if f[0] != "Hub under the disc screws"]
    hw["fits"].append(["Disc screw holes (every disc joint)", f"Ø{2 * DS_HOLE_R:.1f} through, Ø{2 * DS_CB_R:.1f} counterbore, flat seat",
                       "the servo's 2 x 7 self-tapping screws", f"{UNDER_HEAD:.0f} mm under the head, {INTO_DISC:.0f} mm into the 4 mm disc"])
    hw["car"]["A_top"] = Y.PED_FLOOR[0]
    return hw


V16.hardware_list = hardware_list
V17.hardware_list = hardware_list


def main():
    Y.main()
    rp = os.path.join(Y.OUT, "report.json")
    meta = json.load(open(rp))
    meta["VJAW"] = {"apex": V16.VJ_APEX, "thb": V16.VJ_THB, "al": V16.VJ_AL, "L": V16.VJ_L, "pad_l": V16.PAD_L,
                    "phi_open": V16.PHI_OPEN, "phi_close": V16.PHC, "range": V16.VJ_RANGE, "table": V16.grip_table()}
    meta["V18"] = {"disc_screw": f"{DISC_SCREW_D:.0f} x {DISC_SCREW_L:.0f} self-tapping round head (servo's bag)",
                   "hole_d": 2 * DS_HOLE_R, "counterbore_d": 2 * DS_CB_R, "plastic_under_head_mm": UNDER_HEAD,
                   "into_disc_mm": INTO_DISC, "hub_r": HUB_R, "arm_hub_out": ARM_HUB_OUT, "base_hub_bottom": BASE_ZB,
                   "ped_floor": list(Y.PED_FLOOR), "disc_screws_per_build": {"A": 16, "B": 12},
                   "per_servo": {"grip": 4, "lift": 8, "swivel": 4}}
    json.dump(meta, open(rp, "w"), indent=1)
    bad = [r for r in meta["VJAW"]["table"] if r["overlap_mm2"] > 0.5 or max(r["face_gap_mm"]) > 0.05 or r["blocked_entry_mm2"] > 0.5]
    print(f"grip table: {len(meta['VJAW']['table'])} sizes, {len(bad)} failing", bad)
    print("v17 numbers:", json.dumps(V17.v17_report()))
    info = V16.orient_kits()
    for k, v in info.items():
        print(f"oriented {k:34s} h={v['height_mm']:6.1f} foot={v['footprint_mm']} max layer {v['max_layer_area_mm2']} mm2 wt={v['watertight']}")
    json.dump(hardware_list(), open(os.path.join(Y.OUT, "viewer", "hardware.json"), "w"), indent=0)
    print("hardware.json written")


if __name__ == "__main__":
    main()
