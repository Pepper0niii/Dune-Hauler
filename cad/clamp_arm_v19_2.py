#!/usr/bin/env python3
"""
Project Clamp v19.2 - v19.1 with ONE change: the claw gears mesh properly. Not printed or tested.

We: "the gearing of the two claws, there is so much empty space in them. I need to mesh properly."

Why there was room: since v12 the teeth were cut for the nominal 24.0 mm between the claw axes (module 2 x 12 teeth), then
thinned 0.25 mm each AND the axes were set 0.3 mm further apart (24.3) to stop resin teeth binding (v9 bound at 0.24 mm).
Both add up: 0.80 mm of free play at the pitch circle, 3.8 deg of the claws, about 7 mm of wobble at the fingertips, and the
tooth tips stood 0.80 mm off the other gear's roots.

v19.2 keeps the axes where they are (24.3 mm, so the head, pivots, stops, grip angles and firmware are v19.1's) and cuts the
teeth FOR 24.3 mm: an equal positive profile shift on both gears (x = +0.077, solved from the centre distance), so the
teeth are taller and thicker and reach into the other gear's roots, then thinned 0.15 mm each (v19.1: 0.25) for the resin.
  play at the pitch circle 0.80 -> 0.32 mm (3.8 -> 1.5 deg of the claws), tip-to-root gap 0.80 -> 0.49 mm (0.25 x module,
  the standard), contact ratio 1.19 -> 1.28 (more of the time two teeth carry the load). Still 1.3 x v9's 0.24 mm that bound.
Same module (2), teeth (12), pressure angle (25 deg), face (16 mm), tooth sector, axes and phase. Both grippers.
The one number to change after a test print: GEAR_BL (0.15 per gear). Larger = looser.

    python clamp_arm_v19_2.py      # writes out_v19.2/ and print_kit/with_swivel, print_kit/no_swivel
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm_v19_1 as V191  # noqa: E402  (v19.1 patches the shared modules on import)
from clamp_arm import smooth  # noqa: E402
from shapely.geometry import Polygon  # noqa: E402

V19, V16, Y = V191.V19, V191.V16, V191.Y
V17, V18, Z, W = V191.V17, V191.V18, V191.Z, V191.W
PA, PB, GEAR_T, LA = V191.PA, V191.PB, V191.GEAR_T, V191.LA                      # for cad/check_assembly_v19_2.py
stop_post, stop_pins, CRAB_STOP, SIL_STOP = V191.stop_post, V191.stop_pins, V191.CRAB_STOP, V191.SIL_STOP
Y.OUT = os.path.join(Y.ROOT, "out_v19.2")
Y.CHECK_DIR = os.path.join(Y.OUT, "_check_parts")

# ============================== THE ONE CHANGE: GEAR MESH ==============================
GEAR_BL = 0.15                                   # each gear's teeth this much thinner at the pitch circle (v19.1: 0.25)
_inv = lambda a: math.tan(a) - a                 # noqa: E731


def profile_shift(m, z, pa_deg, cd):
    """Equal profile shift per gear that makes two z-tooth gears mesh with no backlash at centre distance cd."""
    a = math.radians(pa_deg)
    aw = math.acos(m * z / cd * math.cos(a))
    return (_inv(aw) - _inv(a)) * z / (2 * math.tan(a)), aw


SHIFT, OP_PA = profile_shift(V19.GEAR_M, V19.GEAR_Z, V19.GEAR_PA, V19.CD)       # +0.077, 26.48 deg working angle


def involute_gear(m, z, cx, cy, phase_deg, backlash=GEAR_BL, pa_deg=20.0, x=None):
    """clamp_arm.involute_gear with a profile shift x (default: SHIFT): the tooth is 2 x m tan(pa) thicker at the pitch
    circle, the tip and the root both move out by x m. Same point layout and fillets (0.5 inside, 0.25 at the tips)."""
    x = SHIFT if x is None else x
    pa = math.radians(pa_deg)
    rp = m * z / 2
    ra, rf, rb = rp + m * (1 + x), rp - m * (1.25 - x), rp * math.cos(pa)
    psi_p = (math.pi * m / 2 + 2 * x * m * math.tan(pa) - backlash) / (2 * rp)

    def psi(r):
        r = max(r, rb)
        return psi_p + _inv(pa) - _inv(math.acos(min(1.0, rb / r)))

    radii = [rf + (ra - rf) * i / 14 for i in range(15)]
    pts = []
    for k in range(z):
        c = math.radians(phase_deg) + 2 * math.pi * k / z
        for r in radii:
            pts.append((r, c - psi(r)))
        for j in range(1, 4):
            pts.append((ra, c - psi(ra) + 2 * psi(ra) * j / 4))
        for r in reversed(radii):
            pts.append((r, c + psi(r)))
        nxt = c + 2 * math.pi / z
        a0, a1 = c + psi(rf), nxt - psi(rf)
        for j in range(1, 6):
            pts.append((rf, a0 + (a1 - a0) * j / 6))
    poly = Polygon([(cx + r * math.cos(a), cy + r * math.sin(a)) for r, a in pts])
    return smooth(poly, concave=0.5, convex=0.25).simplify(0.01)


# v19's knuckle (left claw) and mesh report, and v19.1's finish_claw (right claw's re-cut teeth) look these names up when
# they run, so both claws of both grippers and the mesh check get the new teeth. The axes (V19.CD, PA, PB) do not move.
V19.involute_gear = involute_gear
V191.involute_gear = involute_gear
V19.GEAR_BL = GEAR_BL
W.GEAR_BL = GEAR_BL


def mesh_numbers(bl=GEAR_BL, x=None, step=2.5):
    """2D check of the drawn gear pair across the claws' travel (-60..+20 deg): free play (deg the left claw can turn
    with the right one held, both ways to contact), overlap at the nominal angle, tip-to-root gap, contact ratio."""
    from shapely import affinity
    m, z, pad, cd = V19.GEAR_M, V19.GEAR_Z, V19.GEAR_PA, V19.CD
    x = SHIFT if x is None else x
    pa_, pb_ = V19.PA, V19.PB
    gl = involute_gear(m, z, *pa_, 90.0, backlash=bl, pa_deg=pad, x=x)
    gr = involute_gear(m, z, *pb_, -90.0 + 180.0 / z, backlash=bl, pa_deg=pad, x=x)

    def ov(phi, d):
        return affinity.rotate(gl, phi + d, origin=pa_).intersection(affinity.rotate(gr, -phi, origin=pb_)).area

    plays, over = [], 0.0
    phi = -60.0
    while phi <= 20.0 + 1e-9:
        tot = 0.0
        for s in (1, -1):
            d = 0.0
            while ov(phi, s * d) < 1e-4 and d < 20:
                d += 0.01
            tot += d
        plays.append(tot)
        over = max(over, ov(phi, 0.0))
        phi += step
    rp = m * z / 2
    ra, rf, rb = rp + m * (1 + x), rp - m * (1.25 - x), rp * math.cos(math.radians(pad))
    aw = math.acos(m * z / cd * math.cos(math.radians(pad)))
    eps = (2 * math.sqrt(ra ** 2 - rb ** 2) - cd * math.sin(aw)) / (math.pi * m * math.cos(math.radians(pad)))
    pmax = max(plays)
    return {"backlash_per_gear_mm": bl, "profile_shift_x": round(x, 4), "centres_mm": cd, "working_pa_deg": round(math.degrees(aw), 2),
            "tip_r": round(ra, 3), "root_r": round(rf, 3), "tip_to_root_gap_mm": round(cd - ra - rf, 3), "contact_ratio": round(eps, 2),
            "play_deg": [round(min(plays), 2), round(pmax, 2)], "play_at_pitch_mm": round(math.radians(pmax) * rp, 2),
            "overlap_max_mm2": round(over, 4)}


# ============================== HARDWARE AND REPORT ==============================
_hw_v191 = V16.hardware_list


def hardware_list():
    hw = _hw_v191()
    hw["fits"] = [f for f in hw["fits"] if f[0] != "Gear mesh"]
    hw["fits"].append(["Gear mesh", f"teeth cut for the 24.3 mm axes (profile shift +{SHIFT:.3f}), {GEAR_BL:.2f} thin per gear",
                       "", "about 0.3 mm backlash (v19.1: 0.8)"])
    return hw


for _m in (V16, V191.V17, V191.V18, V19, V191):
    _m.hardware_list = hardware_list


def main():
    V191.main()
    rp = os.path.join(Y.OUT, "report.json")
    meta = json.load(open(rp))
    meta["V19_2"] = {"gear_mesh": mesh_numbers(), "v19_1_gear_mesh": mesh_numbers(0.25, 0.0)}
    json.dump(meta, open(rp, "w"), indent=1)
    print("v19.2 gear mesh:", json.dumps(meta["V19_2"]["gear_mesh"]))
    print("v19.1 gear mesh:", json.dumps(meta["V19_2"]["v19_1_gear_mesh"]))


if __name__ == "__main__":
    main()
