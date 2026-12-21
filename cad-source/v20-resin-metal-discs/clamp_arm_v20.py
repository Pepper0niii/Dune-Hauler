#!/usr/bin/env python3
"""
Project Clamp v20 - v19.2 with ONE change: metal servo discs on the lift and grip servos, held with M3 screws. Not printed
or tested.

the team changed the round plastic discs (adapters) on the two servos of Design B - the lift servo (the arm's fork) and the
grip servo (the left claw's gear) - for the standard metal disc horns, whose 4 holes are threaded M3. So the holes in the
printed parts are now M3 clearance holes for countersunk M3 x 8 screws, not Ø2.6 holes for the servos' 2 x 7 self-tapping
screws. The housings, the parts' outsides, the disc positions (52.0 mm across the lift servo and both discs, hole circle
14 mm) and everything else are v19.2's.

  Arm fork, both plates (lift servo): Ø3.4 through, 90 deg countersink flush with the hub ring's outer face (where the round
    heads sat before). 4.9 mm from the head's top to the disc face, so an M3 x 8 countersunk goes 3.1 mm into the disc.
  Left claw (grip servo), both grippers: Ø3.4 through; the head goes up a Ø6.3 pocket from below (as before) and seats on a
    countersink 4.5 mm under the disc face, so an M3 x 8 countersunk goes 3.5 mm into the disc.
  Swivel base (Design A only): unchanged, the plastic disc and 2 x 7 screws (the team changed the two Design B joints).

The disc's centre screw (into the servo shaft) and its holes are unchanged. Not measured: the metal disc's thickness (taken
as the plastic disc's 4 mm; with a thinner disc a through-threaded hole lets the tip out by 8 - plastic - disc, and the
servo case is 1.5 mm behind the disc) and the 52.0 mm span with metal discs on.

    python clamp_arm_v20.py      # writes out_v20/ and print_kit/with_swivel, print_kit/no_swivel
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm_v19_2 as V192  # noqa: E402  (v19.2 -> v19.1 -> v19 patch the shared modules on import)
from build123d import Solid  # noqa: E402,F401
from clamp_arm import cyl_y, cyl_z, prism  # noqa: E402

V191, V19, V18, V17, V16, Y, Z, W = V192.V191, V192.V19, V192.V18, V192.V17, V192.V16, V192.Y, V192.Z, V192.W
Y.OUT = os.path.join(Y.ROOT, "out_v20")
Y.CHECK_DIR = os.path.join(Y.OUT, "_check_parts")
PA, PB, GEAR_T, LA = V192.PA, V192.PB, V192.GEAR_T, V192.LA                     # for cad/check_assembly_v20.py
stop_post, stop_pins, CRAB_STOP, SIL_STOP = V192.stop_post, V192.stop_pins, V192.CRAB_STOP, V192.SIL_STOP

# ============================== THE ONE CHANGE: M3 INTO METAL DISCS ==============================
M3_DISC_L = 8                                   # countersunk M3 x 8 (length includes the head), into the disc's M3 thread
FREE_R, CS_R, CS_D = V16.FREE_R, V16.CS_R, V16.CS_D       # Ø3.4 clearance, Ø6.3 x 90 deg countersink (as every M3 in the kit)
ARM_HEAD_TOP = V18.ARM_HUB_OUT                  # flush with the hub ring's outer face (unchanged: 30.9 from the servo's centre)
ARM_PLASTIC = ARM_HEAD_TOP - Z.FACE             # 4.9 mm from the head's top to the disc face
CLAW_PLASTIC = 4.5                              # left claw: head top 4.5 mm under the disc face
CLAW_SEAT_Z = GEAR_T - CLAW_PLASTIC             # z 3.5 (v19.2's round heads sat at 4.7)
CLAW_POCKET_R = CS_R                            # Ø6.3 pocket from below for the head (v19.2: Ø5.8 for the Ø5 round head)
DISC_T = V17.DISC_T                             # 4.0: the metal disc's thickness is not measured; taken as the plastic disc's
_ARM_SEAT_V192 = V18.ARM_SEAT                   # v19.2's round-head seat: the hub's centre opening still starts there
V18.SEAT_Z, V18.ARM_SEAT = CLAW_SEAT_Z, ARM_HEAD_TOP     # the heads' tops now; the assembly check aims its screwdriver from here


def _disc_joint_y(part, cx, cz, sg):
    """v18's arm hub on a lift disc (same ring, same size), with M3 clearance holes and countersinks for M3 x 8 instead of
    the Ø2.6 holes and Ø5.4 counterbores for the 2 x 7 screws."""
    po, face, out = V17.PLATE_OUT, Z.FACE, ARM_HEAD_TOP
    part = part + (cyl_y(cx, cz, V18.HUB_R, *sorted((sg * (po - 0.01), sg * out))) - cyl_y(cx, cz, Z.DISC_SCREW_HEAD, -99, 99))
    for x, z in V16.disc_pts(cx, cz):
        part = part + cyl_y(x, z, 2.0, *sorted((sg * face, sg * out)))                      # fill v17's holes (as v18)
        part = part - cyl_y(x, z, FREE_R, *sorted((sg * (face - 0.5), sg * (out + 1))))
        part = part - V16.countersink((x, sg * out, z), -sg, "y")
    return part - cyl_y(cx, cz, V18.CENTRE_R, *sorted((sg * _ARM_SEAT_V192, sg * (out + 1))))   # no sliver to the centre hole


V18._disc_joint_y = _disc_joint_y                # v18's make_arm looks this name up when it runs

_finish_v192 = V191.finish_claw                  # v19.1's (v19.2 changed only the teeth it draws)


def finish_claw(k, side):
    """Right claw: as v19.2. Left claw: v19.1's finish with M3 clearance holes, Ø6.3 pockets from below and countersinks
    4.5 mm under the disc face (v19.2: Ø2.6 holes, Ø5.8 pockets, round-head seats 3.3 mm under it)."""
    if side > 0:
        return _finish_v192(k, side)
    lobe, slot = V19.stop_shapes()
    k = k + prism(lobe, *V191.LOBE_Z, spline=False)
    px, py = PA
    z0 = V191.CLAW_Z0
    k = k - cyl_z(px, py, Z.DISC_SCREW_HEAD, GEAR_T - 3.0, GEAR_T + 1) - cyl_z(px, py, V19.CENTRE_HOLE_R, z0 - 1, GEAR_T - 2.9)
    for x, y in V16.disc_pts(px, py):
        k = k - cyl_z(x, y, FREE_R, z0 - 1, GEAR_T + 1) - cyl_z(x, y, CLAW_POCKET_R, z0 - 1, CLAW_SEAT_Z - 0.99)
        k = k - V16.countersink((x, y, CLAW_SEAT_Z), 1, "z")
    return k - prism(slot, V191.LOBE_Z[0] - 1.0, V191.LOBE_Z[1] + 1.0, spline=False)


for _m in (Y, V16, V18, V19, V191):
    _m.finish_claw = finish_claw

# ============================== CHECKS ==============================
_bolt_paths_v192 = V16.bolt_paths


def bolt_paths():
    """v19.2's paths, with the left claw's and the arm's disc screws as M3 x 8 countersunk: the shank (Ø2.8 probe) from the
    countersink to the disc face and the room for the head and the screwdriver (Ø5.8) on the head side."""
    out = [p for p in _bolt_paths_v192() if not (p[0] in ("jaw_l", "jaw_l_t", "arm") and "disc screw" in p[1])]
    B, H = 1.4, 2.9
    for jl in ("jaw_l", "jaw_l_t"):
        for k, (x, y) in enumerate(V16.disc_pts(*PA)):
            out.append((jl, f"disc screw {k} (M3 x 8)", cyl_z(x, y, B, CLAW_SEAT_Z + CS_D, GEAR_T)))
            out.append((jl, f"disc screw {k} head", cyl_z(x, y, H, CLAW_SEAT_Z - 8.0, CLAW_SEAT_Z)))
    for sg in (1, -1):
        for k, (x, z) in enumerate(V16.disc_pts(*Y.S1)):
            nm = f"disc screw {'+' if sg > 0 else '-'}y {k}"
            out.append(("arm", nm + " (M3 x 8)", cyl_y(x, z, B, *sorted((sg * Z.FACE, sg * (ARM_HEAD_TOP - CS_D))))))
            out.append(("arm", nm + " head", cyl_y(x, z, H, *sorted((sg * ARM_HEAD_TOP, sg * (ARM_HEAD_TOP + 8.0))))))
    return out


V16.bolt_paths = bolt_paths
_screw_engagement_v19 = V19.screw_engagement


def screw_engagement(P):
    """v19's table for the swivel's 2 x 7 screws, and for the M3 x 8 countersunk screws (left claw, arm) measured on the built
    solids: where the countersink starts (a thin ring at r 2.9..3.1 round the screw axis: the cone passes r 3.0 0.15 mm from
    its top) and the disc face (a Ø1.8 probe into the servo). Engagement = 8 - (head top to disc face)."""
    rows = [r for r in _screw_engagement_v19(P) if r["screw"].startswith("swivel")]
    gs, ls = Z.grip_servo_loc() * P["servo"], Z.lift_servo_loc() * P["servo"]

    def rec(name, head_to_face):
        rows.append({"screw": name, "screw_type": f"M3 x {M3_DISC_L} countersunk", "head_top_to_disc_face_mm": round(head_to_face, 3),
                     "engagement_mm": round(M3_DISC_L - head_to_face, 2), "disc_t_assumed_mm": DISC_T,
                     "engagement_if_7_under_head_mm": round(M3_DISC_L - head_to_face, 2)})       # the key v19's summary line reads

    for k, (x, y) in enumerate(V16.disc_pts(*PA)):
        ring = P["jaw_l_t"] & (cyl_z(x, y, 3.1, -9, 9) - cyl_z(x, y, 2.9, -10, 10))
        top = ring.bounding_box().min.Z - (CS_R - 3.0)
        face = (gs & cyl_z(x, y, 0.9, -50, 100)).bounding_box().min.Z
        rec(f"jaw_left {k}", face - top)
    for sg in (1, -1):
        for k, (x, z) in enumerate(V16.disc_pts(*Y.S1)):
            y0, y1 = sorted((sg * 20.0, sg * 40.0))
            ring = P["arm"] & (cyl_y(x, z, 3.1, y0, y1) - cyl_y(x, z, 2.9, y0 - 1, y1 + 1))
            bb = ring.bounding_box()
            top = (bb.max.Y if sg > 0 else -bb.min.Y) + (CS_R - 3.0)
            fb = (ls & cyl_y(x, z, 0.9, *sorted((0.0, sg * 60.0)))).bounding_box()
            face = fb.max.Y if sg > 0 else -fb.min.Y
            rec(f"arm {'+' if sg > 0 else '-'}y {k}", top - face)
    return rows


V19.screw_engagement = screw_engagement

# ============================== HARDWARE AND REPORT ==============================
_hw_v192 = V16.hardware_list


def hardware_list():
    hw = _hw_v192()
    ho = hw["head_origin"]
    for it in hw["items"]:
        if it["kind"] != "screw" or "servo's bag" not in it["label"] or "swivel" in it["label"]:
            continue
        it.pop("head", None)
        it.update(L=M3_DISC_L, dia=3.0)
        if "jaw_left" in it["label"]:
            it["label"] = f"M3 x {M3_DISC_L} countersunk, jaw_left to the grip servo's metal disc (from below)"
            it["p"][2] = round(CLAW_SEAT_Z + ho[2], 3)
        else:
            it["label"] = f"M3 x {M3_DISC_L} countersunk, arm to the lift servo's metal disc"
            it["p"][1] = round(1.0 if it["p"][1] > 0 else -1.0, 0) * ARM_HEAD_TOP
    hw["fits"] = [f for f in hw["fits"] if not f[0].startswith("Disc screw holes")]
    hw["fits"].append(["Disc screw holes, lift and grip servos (metal discs)", f"Ø{2 * FREE_R:.1f} through, Ø{2 * CS_R:.1f} x 90° countersink",
                       f"M3 x {M3_DISC_L} countersunk into the disc's M3 thread",
                       f"arm {ARM_PLASTIC:.1f} mm head to disc: {M3_DISC_L - ARM_PLASTIC:.1f} mm into the disc; claw {CLAW_PLASTIC:.1f}: {M3_DISC_L - CLAW_PLASTIC:.1f} mm"])
    hw["fits"].append(["Disc screw holes, swivel servo (Design A, plastic disc)", f"Ø{2 * V18.DS_HOLE_R:.1f} through, Ø{2 * V18.DS_CB_R:.1f} counterbore",
                       "the servo's 2 x 7 self-tapping screws", "unchanged from v19.2"])
    return hw


for _m in (V16, V17, V18, V19, V191, V192):
    _m.hardware_list = hardware_list


def write_report():
    """Adds the V20 block to out_v20/report.json (the measured M3 screws come from the build's checks)."""
    rp = os.path.join(Y.OUT, "report.json")
    meta = json.load(open(rp))
    se = [r for r in meta["report"].get("screw_engagement", []) if r.get("screw_type")]
    meta["V20"] = {"metal_disc_screws": {"screw": f"M3 x {M3_DISC_L} countersunk", "per_build": {"A": 12, "B": 12},
                                         "hole_d": 2 * FREE_R, "countersink_d": 2 * CS_R, "arm_head_to_disc_mm": ARM_PLASTIC,
                                         "claw_head_to_disc_mm": CLAW_PLASTIC, "disc_t_assumed_mm": DISC_T,
                                         "measured": se},
                   "swivel": "unchanged: plastic disc, 2 x 7 self-tapping"}
    json.dump(meta, open(rp, "w"), indent=1)
    if se:
        print(f"M3 x {M3_DISC_L} into the metal discs ({len(se)} screws): engagement",
              min(r["engagement_mm"] for r in se), "to", max(r["engagement_mm"] for r in se), "mm")


def main():
    V192.main()
    write_report()


if __name__ == "__main__":
    main()
