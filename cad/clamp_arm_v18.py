#!/usr/bin/env python3
"""
Project Clamp v18 - v17 with the left claw (jaw_left, the claw on the grip servo's output disc) re-cut for the screws
that come with the servo's round metal disc: M3 x 7, round head (7 mm under the head).

v17 put 9 mm of plastic under each head (for a countersunk M3 x 12), so a 7 mm screw couldn't reach the disc. In v18
each of the 4 screws sits on a flat seat 4 mm below the disc face: the 7 mm screw goes 3 mm into the 4 mm disc. The
heads sit in 6.6 mm pockets opened from below, so a screwdriver reaches them. Both grippers (silicone claw and crab
claw). Everything else is v17. The direct-spline claw option is dropped.

    python clamp_arm_v18.py      # writes out_v18/ and print_kit/with_swivel, print_kit/no_swivel
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm_v17 as V17  # noqa: E402
from clamp_arm import cyl_z  # noqa: E402

V16, Y, Z = V17.V16, V17.Y, V17.Z
Y.OUT = os.path.join(Y.ROOT, "out_v18")
Y.CHECK_DIR = os.path.join(Y.OUT, "_check_parts")

DISC_SCREW_L = 7.0              # the disc's own screws: M3, round head, 7 mm under the head
INTO_DISC = 3.0                 # how far each goes into the 4 mm disc
SEAT_Z = Y.GEAR_T + INTO_DISC - DISC_SCREW_L      # z 4: flat seat for the head, 4 mm of plastic to the disc face
HEAD_POCKET_R = 3.3             # round heads up to 6.2 mm across


def finish_claw(k, side):
    """Left: 4 x M3 x 7 round-head from below, heads on a flat seat 4 mm under the disc face. Right: as v17."""
    if side > 0:
        return _finish_v17(k, side)
    px, py = Y.PA
    k = k - cyl_z(px, py, Z.DISC_SCREW_HEAD, Y.GEAR_T - 3.0, Y.GEAR_T + 1)        # room for the disc's centre screw head
    for x, y in V16.disc_pts(px, py):
        k = k - cyl_z(x, y, V16.FREE_R, -8, Y.GEAR_T + 1) - cyl_z(x, y, HEAD_POCKET_R, -8, SEAT_Z)
    return k


_finish_v17 = V16.finish_claw
Y.finish_claw = finish_claw
V16.finish_claw = finish_claw
_bolt_paths_v17 = V16.bolt_paths


def bolt_paths():
    """v17 screw paths, with jaw_left's from the new seat to the disc face."""
    out = [p for p in _bolt_paths_v17() if not (p[0] in ("jaw_l", "jaw_l_t") and p[1].startswith("disc screw"))]
    for jl in ("jaw_l", "jaw_l_t"):
        for k, (x, y) in enumerate(V16.disc_pts(*Y.PA)):
            out.append((jl, f"disc screw {k} (M3 x 7)", cyl_z(x, y, 1.4, SEAT_Z, Y.GEAR_T)))
    return out


V16.bolt_paths = bolt_paths
_hw_v17 = V16.hardware_list


def hardware_list():
    hw = _hw_v17()
    ho = hw["head_origin"]
    for it in hw["items"]:
        if it["label"].startswith("M3 x 12 countersunk, jaw_left"):
            it["L"] = DISC_SCREW_L
            it["head"] = "pan"
            it["label"] = "M3 x 7 round head (from the disc's bag), jaw_left to grip-servo disc"
            it["p"][2] = round(SEAT_Z + ho[2], 3)
    hw["fits"].append(["jaw_left screw seats", f"flat, {Y.GEAR_T - SEAT_Z:.1f} mm under the disc face, Ø{2 * HEAD_POCKET_R:.1f} pocket",
                       "M3 x 7 round head (disc's screws)", f"{INTO_DISC:.1f} mm into the 4 mm disc"])
    return hw


V16.hardware_list = hardware_list
V17.hardware_list = hardware_list


def main():
    Y.main()
    rp = os.path.join(Y.OUT, "report.json")
    meta = json.load(open(rp))
    meta["VJAW"] = {"apex": V16.VJ_APEX, "thb": V16.VJ_THB, "al": V16.VJ_AL, "L": V16.VJ_L, "pad_l": V16.PAD_L,
                    "phi_open": V16.PHI_OPEN, "phi_close": V16.PHC, "range": V16.VJ_RANGE, "table": V16.grip_table()}
    meta["V18"] = {"jaw_left_screw": f"M3 x {DISC_SCREW_L:.0f} round head", "seat_z": SEAT_Z, "plastic_under_head_mm": Y.GEAR_T - SEAT_Z,
                   "into_disc_mm": INTO_DISC}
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
