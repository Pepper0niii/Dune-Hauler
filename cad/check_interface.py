#!/usr/bin/env python3
"""
The fixed link interface (from v19 on): measure it on the real parts of any version and fail if it changed.

The ARM and the FOLLOWER join the lift side (base + lift servo) to the clamp side (head + grip servo) at four joints.
These stay the same in every version from v19 on, so an arm, follower, base or head from one version fits another:
  * joints S1 (lift servo axis) and S2 on the lift side, G1 and G2 on the clamp side;
    S1 -> G1 = S2 -> G2 = 120 mm, S1 -> S2 = G1 -> G2 = 40 mm (S2 straight below S1, G2 straight below G1);
  * every link end at S2, G1, G2 is 10.0 mm thick and sits in a 10.4 mm gap between two printed cheeks;
  * each of those joints is an M3 x 20 through two 3x8x3 bearings in the link (an M3 path straight through);
  * the arm's fork at S1: plates' inside faces 52.0 mm apart (the servo + both discs, measured), 4 holes per plate
    on a 14 mm circle for the servo's 2 x 7 disc screws.
Everything else may change: the links' shape between the joints, the base, the head, the claws, fits such as bearing
pockets and hole sizes.

    python check_interface.py clamp_arm_v19       # any version module; about 5 minutes; prints OK or what moved
"""
import importlib
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clamp_arm import box, cyl_y  # noqa: E402

TOL = 0.05                              # mm
REF = {"ARM_L": 120.0, "DROP": 40.0, "END_T": 10.0, "CHEEK_GAP": 10.4, "FORK_IN": 52.0, "DISC_HOLE_R": 7.0}


def main(modname):
    M = importlib.import_module(modname)
    Y = M.Y if hasattr(M, "Y") else M.V18.Y
    Z = Y.Z if hasattr(Y, "Z") else sys.modules["clamp_arm_v13"]
    V16 = sys.modules["clamp_arm_v16"]
    fails, notes = [], []

    def need(ok, msg):
        (notes if ok else fails).append(("ok   " if ok else "FAIL ") + msg)

    def clear(part, solid):                 # nothing of the part inside the solid
        return (part & solid).volume < 0.01

    def touches(part, solid):
        return (part & solid).volume > 0.01

    # ---- positions ----
    S1, S2, G1H, G2H, L = Y.S1, Y.S2, Y.G1H, Y.G2H, Z.ARM_L
    need(abs(L - REF["ARM_L"]) < TOL, f"links 120 mm between joints (ARM_L {L})")
    need(abs(S2[0] - S1[0]) < TOL and abs((S1[1] - S2[1]) - REF["DROP"]) < TOL, f"S2 40 mm straight below S1 (S1 {S1}, S2 {S2})")
    need(abs(G2H[0] - G1H[0]) < TOL and abs((G1H[1] - G2H[1]) - REF["DROP"]) < TOL, f"G2 40 mm straight below G1 (head frame G1 {G1H}, G2 {G2H})")
    G1, G2 = (S1[0] + L, S1[1]), (S2[0] + L, S2[1])            # world, arm level
    arm, fol = Y.make_arm(), Y.make_follower()
    base_a, base_b, head = Y.make_base(True), Y.make_base(False), Y.make_head()
    print("parts built", flush=True)
    half_t, half_g = REF["END_T"] / 2, REF["CHEEK_GAP"] / 2
    # ---- link ends: 10.0 thick, M3 path through ----
    for nm, part, (x, z) in (("arm at G1", arm, G1), ("follower at S2", fol, S2), ("follower at G2", fol, G2)):
        need(clear(part, cyl_y(x, z, 1.5, -40, 40)), f"{nm}: M3 path straight through")
        inside = box(x - 6, x + 6, -half_t + TOL, half_t - TOL, z - 6, z + 6)
        outside = box(x - 6, x + 6, -40, -half_t - TOL, z - 6, z + 6) + box(x - 6, x + 6, half_t + TOL, 40, z - 6, z + 6)
        need(touches(part, inside) and clear(part, outside), f"{nm}: link end 10.0 mm thick")
    # ---- cheeks: 10.4 gap, M3 path through ----
    for nm, part, (x, z) in (("swivel base at S2", base_a, S2), ("fixed base at S2", base_b, S2), ("head at G1", head, G1H), ("head at G2", head, G2H)):
        need(clear(part, cyl_y(x, z, 1.4, -12, 12)), f"{nm}: M3 path straight through the cheeks")
        gap = box(x - 4.5, x + 4.5, -half_g + TOL, half_g - TOL, z - 4.5, z + 4.5) - cyl_y(x, z, 3.0, -9, 9)   # leave out the 0.2 mm inner-ring rings
        ring = cyl_y(x, z, 3.0, -12, 12)                       # the inner-ring rings stand 0.2 mm proud of the faces
        walls = [box(x - 4.5, x + 4.5, half_g + TOL, half_g + 0.3, z - 4.5, z + 4.5) - ring,
                 box(x - 4.5, x + 4.5, -half_g - 0.3, -half_g - TOL, z - 4.5, z + 4.5) - ring]
        need(clear(part, gap) and all(touches(part, w) for w in walls), f"{nm}: 10.4 mm gap between the cheeks (both faces in place)")
    # ---- arm fork on the lift servo ----
    fin = REF["FORK_IN"] / 2
    x, z = S1
    need(clear(arm, box(x - 9, x + 9, -fin + TOL, fin - TOL, z - 9, z + 9)), "arm fork: nothing inside 52.0 mm around S1")
    # the plate face itself, sampled between the disc screws (r 10.5, away from the screw seats), on both plates
    faces_ok = True
    for k in range(4):
        ang = math.radians(67.5 + 90 * k)
        fx, fz = x + 10.5 * math.cos(ang), z + 10.5 * math.sin(ang)
        for sg in (1, -1):
            probe = cyl_y(fx, fz, 1.0, *sorted((sg * (fin + TOL), sg * (fin + 0.6))))
            faces_ok = faces_ok and touches(arm, probe)
    need(faces_ok, "arm fork: plates' inside faces at 52.0 mm (both plates, between the screws)")
    pts = V16.disc_pts(*S1)
    rr = [math.hypot(px - x, pz - z) for px, pz in pts]
    need(len(pts) == 4 and all(abs(r - REF["DISC_HOLE_R"]) < TOL for r in rr), f"arm fork: 4 disc-screw holes on a 14 mm circle (r {sorted(set(round(r, 2) for r in rr))})")
    for px, pz in pts:
        need(clear(arm, cyl_y(px, pz, 0.95, fin - 0.5, fin + 12)) and clear(arm, cyl_y(px, pz, 0.95, -fin - 12, -fin + 0.5)),
             f"arm fork: disc-screw hole at ({px:.1f}, {pz:.1f}) open on both plates")
    print("\n".join(notes + fails))
    print(f"\nLINK INTERFACE {'OK' if not fails else 'CHANGED'}: {len(notes)} passed, {len(fails)} failed")
    return not fails


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1] if len(sys.argv) > 1 else "clamp_arm_v19") else 1)
