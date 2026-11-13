#!/usr/bin/env python3
"""
Assembly check for v20 FDM (a copy of check_assembly_v19.py that imports v20): can every part be put in place, and can a screwdriver reach every screw?

The collision sweep in clamp_arm_v19.py only looks at parts in their FINAL places. This script asks the other question:
for each part, at its final place, try to slide it straight out along +-x, +-y, +-z with the parts that are already in at
that step. If no direction is clear, the part cannot be fitted (fitting = the way out, reversed). It also points a
5 mm screwdriver along every disc screw, stop pin and car screw, and turns the claws just past their stops.

It found that the first v19 head could not be assembled (printed stop posts inside closed slots, column / disc above,
plate below); the fix is in clamp_arm_v19.py (stop pins are M3 screws put in last, holes under jaw_left).

    python check_assembly_v20.py      # about 25 min; writes out_v20/assembly_check.json
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm_v20 as V  # noqa: E402
from build123d import Pos  # noqa: E402
from clamp_arm import box, cyl_y, cyl_z  # noqa: E402

Y, Z, V16, V17, V18 = V.Y, V.Z, V.V16, V.V17, V.V18
DIRS = {"+x": (1, 0, 0), "-x": (-1, 0, 0), "+y": (0, 1, 0), "-y": (0, -1, 0), "+z": (0, 0, 1), "-z": (0, 0, -1)}
STEP, REACH = 2, 40          # mm per test step, how far a part must slide to count as "out"


def ov(a, b):
    return (a & b).volume


def slide_out(part, obstacles):
    """{direction: 'clear' or 'blocked after N mm by X'} and the list of clear directions."""
    res, clear = {}, []
    for k, d in DIRS.items():
        hit = None
        for s in range(STEP, REACH + 1, STEP):
            moved = Pos(d[0] * s, d[1] * s, d[2] * s) * part
            hit = next((n for n, o in obstacles.items() if ov(moved, o) > 0.3), None)
            if hit:
                res[k] = f"blocked after {s - STEP} mm by {hit}"
                break
        if not hit:
            res[k] = "clear"
            clear.append(k)
    return res, clear


def case_only():
    """Servo without discs (they go on after the servo is in its housing): case + both shaft bosses."""
    s = box(Z.BODY_X[0], Z.BODY_X[1], Z.BODY_Y[0], Z.BODY_Y[1], Z.BODY_Z[0], Z.BODY_Z[1])
    for sg in (1, -1):
        s = s + cyl_z(0, 0, 4.0, *sorted((sg * (Z.BODY_Z[1] - 0.1), sg * (Z.FACE - V17.DISC_T))))
    return s


def main():
    out = {"fits": [], "reach": [], "stops": []}

    def fit(name, part, obstacles):
        start = {n: round(ov(part, o), 2) for n, o in obstacles.items()}
        res, clear = slide_out(part, obstacles)
        ok = bool(clear) and max(start.values()) < 0.3
        out["fits"].append({"step": name, "overlap_at_final_place_mm3": start, "slide_out": res, "goes_in_from": clear, "ok": ok})
        print(f"{'OK ' if ok else 'NO '} {name}: goes in from {', '.join(clear) if clear else 'NOWHERE'}  {res}", flush=True)

    def reach(name, driver, obstacles):
        hits = {n: round(ov(driver, o), 2) for n, o in obstacles.items()}
        ok = max(hits.values()) < 0.3
        out["reach"].append({"screw": name, "driver_overlap_mm3": hits, "ok": ok})
        if not ok:
            print(f"NO  screwdriver to {name}: {hits}", flush=True)

    srv, case = Z.servo_dual(), case_only()
    head, base, base_fixed, ped, arm = Y.make_head(), Y.make_base(True), Y.make_base(False), Y.make_pedestal(), Y.make_arm()
    grip = Y.grip_servo_loc() * srv
    print("parts built", flush=True)
    # ---- servos into their housings (discs off), the swivel unit, the arm ----
    fit("grip servo (no discs) into the head's housing", Y.grip_servo_loc() * case, {"head": head})
    fit("lift servo (no discs) into the swivel base's housing", Y.lift_servo_loc() * case, {"base": base})
    fit("lift servo (no discs) into the fixed base's housing", Y.lift_servo_loc() * case, {"base_fixed": base_fixed})
    fit("swivel servo + discs + base (screwed together on the bench) into the pedestal", (Y.yaw_servo_loc() * srv) + base, {"pedestal": ped})
    fit("arm onto the lift servo's discs", arm, {"base": base, "lift servo + discs": Y.lift_servo_loc() * srv})
    # ---- claws into the head, both grippers ----
    for g, mk_r, mk_l in (("crab", lambda: Y.make_claw_teeth(1), lambda: Y.make_claw_teeth(-1)),
                          ("silicone", lambda: Y.make_claw_silicone(1), lambda: Y.make_claw_silicone(-1))):
        jr, jl = mk_r(), mk_l()
        fit(f"[{g}] jaw_right into the head (grip servo + disc in)", jr, {"head": head, "grip servo + discs": grip})
        fit(f"[{g}] jaw_left into the head (jaw_right in)", jl, {"head": head, "grip servo + discs": grip, "jaw_right": jr})
        pins = V.stop_pins()
        stops = V.CRAB_STOP if g == "crab" else V.SIL_STOP
        for nm, sgn in (("open", -1), ("close", 1)):
            ang = stops[nm]
            row = {"gripper": g, "stop": nm, "angle_deg": ang}
            for tag, phi in (("0.3 before", ang - sgn * 0.3), ("0.4 past", ang + sgn * 0.4), ("1.5 past", ang + sgn * 1.5)):
                row[tag] = {"left_mm3": round(ov(Y.rot_about_z(*V.PA, phi) * jl, pins), 2), "right_mm3": round(ov(Y.rot_about_z(*V.PB, -phi) * jr, pins), 2)}
            row["ok"] = row["0.3 before"]["left_mm3"] < 0.05 and row["0.3 before"]["right_mm3"] < 0.05 and row["0.4 past"]["left_mm3"] > 0
            out["stops"].append(row)
            print(f"{'OK ' if row['ok'] else 'NO '} [{g}] {nm} stop {ang}: {row}", flush=True)
        if g == "crab":
            for k, (x, y) in enumerate(V16.disc_pts(*V.PA)):
                reach(f"jaw_left disc screw {k}", cyl_z(x, y, 2.5, V18.SEAT_Z - 60, V18.SEAT_Z - 0.05), {"head": head, "jaw_left": jl})
            reach("grip disc centre screw (up through the plate and jaw_left)", cyl_z(*V.PA, 2.9, -70, V.GEAR_T - 0.05), {"head": head, "jaw_left": jl})
    # ---- screwdriver reach ----
    for sd in (-1, 1):
        x, y = V.stop_post(sd)
        reach(f"stop pin {'left' if sd < 0 else 'right'}", cyl_z(x, y, 2.5, V.LA[0] - 60, V.LA[0] - 0.05), {"head": head})
    for sg in (1, -1):
        for k, (x, z) in enumerate(V16.disc_pts(*Y.S1)):
            reach(f"arm disc screw {'+' if sg > 0 else '-'}y {k}", cyl_y(x, z, 2.5, *sorted((sg * (V18.ARM_SEAT + 0.05), sg * (V18.ARM_SEAT + 60)))),
                  {"base": base, "base_fixed": base_fixed, "arm": arm})
    yx, yy = Y.YAW_XY
    for k, (x, y) in enumerate(V16.disc_pts(yx, yy)):        # on the bench, before the unit goes into the pedestal
        reach(f"swivel disc screw {k} (bench)", cyl_z(x, y, 2.5, V18.BASE_SEAT - 60, V18.BASE_SEAT - 0.05), {"base": base})
    for it in V16.hardware_list()["items"]:
        if it["kind"] == "screw" and "to car" in it["label"]:
            x, y, z = it["p"]
            part = ped if "pedestal" in it["label"] else base_fixed
            reach(f"{it['label']} at ({x:.0f}, {y:.0f})", cyl_z(x, y, 2.5, z + 0.05, z + 80), {"part": part})
    bad = [f["step"] for f in out["fits"] if not f["ok"]] + [r["screw"] for r in out["reach"] if not r["ok"]] + \
          [f"{s['gripper']} {s['stop']} stop" for s in out["stops"] if not s["ok"]]
    out["problems"] = bad
    print(f"\nASSEMBLY CHECK: {len(out['fits'])} fitting steps, {len(out['reach'])} screwdriver paths, {len(out['stops'])} stops; problems: {bad or 'none'}")
    os.makedirs(Y.OUT, exist_ok=True)
    json.dump(out, open(os.path.join(Y.OUT, "assembly_check.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
