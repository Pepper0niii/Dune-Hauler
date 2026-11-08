#!/usr/bin/env python3
"""
Project Clamp v17 - v16 (Voltaat hardware, countersunk M3, no washers, light crab claws) with the fixes from printing
and testing v16:

1. Car clearance: arm and follower are 120 mm between pivots (v16: 100) and both have the same sharp upward bend
   ("shape C"): straight for 15 mm from each pivot, a 53 deg knee up 20 mm, a flat top 20 mm above the pivot line from
   30 mm to 90 mm, and the same knee back down. Centre line 140 mm long. Same shape on both links, so they stay a
   constant 40 mm apart and can't touch (knees 53 deg, under the 70 deg limit). New pick angle keeps the claws at
   exactly v16's pick height.
2. Servo discs as measured: 20 mm across, 4 mm thick, outer faces 55.6 mm apart (v16 assumed 51.6). Every fork plate
   that sits on a disc has a 20.4 mm x 1.5 mm recess the disc seats in; the hub is thicker (2.6 mm) so the M3 x 8 goes
   3.4 mm into the 4 mm disc. The grip servo and the swivel servo move to suit.
3. The bottom support of jaw_right (the claw on bearings) broke: it is now 8 mm thick (v16: 3.5) with a wide root,
   braced to the head by two gussets underneath and a cross plate that ties both cheeks. Its screw becomes M3 x 25.
4. Wire clearance: the front cross piece of the arm's U-fork is 15 mm from the lift servo's front face (v16: 6 mm).

    python clamp_arm_v17.py      # writes out_v17/ and print_kit/with_swivel, print_kit/no_swivel
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm_v13 as Z  # noqa: E402

# ---- measured servo discs: patch BEFORE v14/v16 load, so every dependent size follows ----
DISC_SPAN = getattr(Z, "OVR_DISC_SPAN", 55.6)   # disc outer face to outer face across the servo (later versions override)
DISC_T = 4.0                                # disc thickness
Z.FACE = DISC_SPAN / 2                      # 27.8 from the servo axis centre
Z.DISC_FACE = Z.FACE - 20.0
Z.GRIP_C = Z.GEAR_T + Z.FACE
Z.YAW_C = Z.FLOOR_Z[0] - Z.FACE
Z.YAW_BOT = Z.YAW_C - Z.FACE

# ---- longer, bent links ----
ARM_L = 120.0
Z.ARM_L = ARM_L
PICK_DROP = 100.0 * math.sin(math.radians(-35.0))           # v16's pick: same claw height
Z.THETA_PICK = round(math.degrees(math.asin(PICK_DROP / ARM_L)), 1)
BEND = [(0.0, 0.0), (15.0, 0.0), (30.0, 20.0), (90.0, 20.0), (105.0, 0.0), (120.0, 0.0)]   # link centre line (x, rise)
KNEE_DEG = math.degrees(math.atan2(20.0, 15.0))
LIFT_RANGE = (-31.0, 29.0)      # with the bend: arm meets follower below -33.5, follower meets the lift servo above +31


def servo_dual():
    """Case 40 x 20 x 40, shaft boss, and a 20 x 4 mm disc on each side with its outer face at +-FACE."""
    from clamp_arm import box as _box, cyl_z as _cz
    s = _box(Z.BODY_X[0], Z.BODY_X[1], Z.BODY_Y[0], Z.BODY_Y[1], Z.BODY_Z[0], Z.BODY_Z[1])
    for sg in (1, -1):
        s = s + _cz(0, 0, 4.0, *sorted((sg * 19.9, sg * (Z.FACE - DISC_T + 0.01))))
        s = s + _cz(0, 0, Z.DISC_R, *sorted((sg * (Z.FACE - DISC_T), sg * Z.FACE)))
    return s


Z.servo_dual = servo_dual

import clamp_arm_v16 as V16  # noqa: E402
from shapely.geometry import LineString, Polygon  # noqa: E402
from shapely.ops import unary_union  # noqa: E402
from clamp_arm import box, cyl_y, cyl_z  # noqa: E402

Y = V16.Y
Y.OUT = os.path.join(Y.ROOT, "out_v17")
Y.CHECK_DIR = os.path.join(Y.OUT, "_check_parts")
circ, sbox, smooth, prism, xz_poly = Y.circ, Y.sbox, Y.smooth, Y.prism, Y.xz_poly
PT = Y.PT
FREE_R, CY0, CY1 = V16.FREE_R, V16.CY0, V16.CY1

RECESS_R, RECESS_D = 10.2, getattr(Z, "OVR_RECESS_D", 1.5)    # disc seat in every fork plate (0 = flat plates)
COLLAR_D = getattr(Z, "OVR_COLLAR_D", RECESS_D)               # depth of the swivel base's collar on the top disc
HUB_T = getattr(Z, "OVR_HUB_T", 2.6)        # 3.5 plate - 1.5 recess + 2.6 hub = 4.6 under the head: M3 x 8 is 3.4 into the disc
V16.HUB_T = HUB_T
PLATE_IN = Z.FACE - RECESS_D                # fork plate inside face (26.3)
PLATE_OUT = PLATE_IN + Y.PLATE_T            # 29.8
HUB_OUT = PLATE_OUT + HUB_T                 # 32.4: countersunk heads flush here
SERVO_FRONT = Z.BODY_X[1]                   # lift servo front face x = 10 (the wire side)
XBAR = (SERVO_FRONT + 15.0, SERVO_FRONT + 23.0)     # arm fork cross piece, 15 mm clear of the servo


# ============================== BENT LINKS ==============================
def bend_outline(x0, z0, half_h):
    """Band of half-height half_h around the shape-C centre line, pivot at (x0, z0), sharp (mitred) knees."""
    return LineString([(x0 + x, z0 + z) for x, z in BEND]).buffer(half_h, cap_style=2, join_style=2, mitre_limit=3.0)


def make_follower():
    s2 = Y.S2
    end = (s2[0] + ARM_L, s2[1])
    bar = unary_union([bend_outline(*s2, 5.5), circ(*s2, Y.BOSS_R), circ(*end, Y.BOSS_R)])
    bar = smooth(bar, 2, 1.5)
    f = Y.i_link_xz(bar, unary_union([circ(*s2, 10.0), circ(*end, 10.0)]), pitch=8.0, rim_t=4.0, web_t=2.0, centre=(60.0, s2[1] + 20))
    for c in (s2, end):
        f = f + Y.bearing_boss_y(c)
        f = V16.clear_boss(f, c)
    return f


def make_arm():
    """U-fork on both lift discs (disc recesses, hub rings), cross piece 15 mm in front of the servo, then the
    shape-C I-beam to the G1 boss."""
    s1 = Y.S1
    pad = smooth(unary_union([circ(*s1, 12.5), sbox(XBAR[0] - 6.0, 9.0, XBAR[1], 29.0)]).convex_hull, 0, 3)
    pad_keep = unary_union([circ(*s1, 13.5), sbox(XBAR[0] - 3.0, 0.0, XBAR[1] + 5, 40.0)])
    pad = Y.cut(pad, Y.win(pad, pad_keep, pitch=8.5, rim=2.2, axis=90.0))
    pad = pad.difference(V16.disc_pattern(*s1))
    a = None
    for sg in (1, -1):
        p = xz_poly(pad, *sorted((sg * PLATE_IN, sg * PLATE_OUT)))
        p = p - cyl_y(s1[0], s1[1], RECESS_R, *sorted((sg * (PLATE_IN - 0.5), sg * Z.FACE)))             # disc seat
        p = p + (cyl_y(s1[0], s1[1], Z.DISC_R, *sorted((sg * (PLATE_OUT - 0.01), sg * HUB_OUT))) -
                 cyl_y(s1[0], s1[1], Z.DISC_SCREW_HEAD, -99, 99))
        for x, z in V16.disc_pts(*s1):
            p = p - cyl_y(x, z, FREE_R, -99, 99) - V16.countersink((x, sg * HUB_OUT, z), -sg, "y")
        a = p if a is None else a + p
    # front cross piece: an open tube across the fork, 15 mm in front of the servo (room for the wire)
    zb0, zb1 = 10.0, 28.5
    a = a + box(XBAR[0], XBAR[1], -PLATE_OUT, PLATE_OUT, zb0, zb1) - box(XBAR[0] - 1, XBAR[1] + 1, -PLATE_IN + 2.5, PLATE_IN - 2.5, zb0 + 2.4, zb1 - 2.4)
    beam = unary_union([bend_outline(*s1, 8.0).intersection(sbox(XBAR[0] + 2.0, -50, 200, 50)),
                        circ(ARM_L, 0.0, Y.BOSS_R)])
    beam = smooth(beam, 2, 1.5)
    a = a + Y.i_link_xz(beam, unary_union([circ(ARM_L, 0, 10.5), sbox(0, -20, XBAR[1] + 4, 40)]), pitch=11.0, rim_t=5.0, web_t=2.4,
                        centre=(70.0, 20.0))
    a = a + Y.bearing_boss_y((ARM_L, 0.0))
    return V16.clear_boss(a, (ARM_L, 0.0))


Y.make_arm = make_arm
Y.make_follower = make_follower

# ============================== HEAD: thick, braced support under jaw_right ==============================
LA_T = 8.0
V16.LA_Z = (V16.CLAW_Z0 - Y.PIV_GAP - LA_T, V16.CLAW_Z0 - Y.PIV_GAP)          # -11.2 .. -3.2
JR_SCREW = 25                                                                # M3 x 25 now


def make_head():
    """v16 head with the bottom support of jaw_right rebuilt: 8 mm thick, a wide root on the +y cheek, two gussets
    underneath and a cross plate that ties both cheeks. Bore above the column nut deepened for the M3 x 25."""
    LA = V16.LA_Z
    h = V16._head_v14()
    px, py = Y.PB
    h = h + cyl_z(px, py, 5.5, 13.9, 16.9) + cyl_z(px, py, 2.2, 13.0, 24.5)
    h = h - cyl_z(px, py, 3.0, Y.GEAR_T - 0.5, Y.GEAR_T + Y.PIV_GAP) + cyl_z(px, py, V16.IR_R, Y.GEAR_T, Y.GEAR_T + Y.PIV_GAP + 0.01)
    plate = smooth(unary_union([Polygon([(-42.0, CY0), (-42.0, 16.0), (-12.0, py + 5.5), (px, py + 6.0), (px + 4.0, py), (-12.0, CY0)]),
                                circ(px, py, 6.5)]), 0, 3)
    h = h + prism(plate, *LA, spline=False)
    h = h + cyl_z(px, py, V16.IR_R, LA[1] - 0.01, V16.CLAW_Z0)
    # gussets under the plate: one in the cheek's plane, one along the plate's outer side, and a cross plate at the back
    g1 = Polygon([(-46.0, LA[0] + 0.01), (-6.0, LA[0] + 0.01), (-46.0, -21.0)])
    g2 = Polygon([(-42.0, LA[0] + 0.01), (-3.0, LA[0] + 0.01), (-42.0, -21.0)])
    h = h + xz_poly(g1, CY0, CY1) + xz_poly(g2, 13.0, 15.5)
    h = h + box(-42.0, -39.0, -CY1, 15.5, -21.0, LA[1])
    # bolt: countersunk from below, up through the claw into the column nut; M3 x 25 ends at LA[0] + 25
    h = h - cyl_z(px, py, FREE_R, LA[0] - 1, LA[0] + JR_SCREW + 1.2)
    h = h - V16.countersink((px, py, LA[0]), 1, "z")
    return h - box(px - V16.NUT_AF / 2, px + 8, py - V16.NUT_AF / 2, py + V16.NUT_AF / 2, *V16.COL_NUT)


Y.make_head = make_head


# ============================== BASE: recessed swivel fork ==============================
ZB_YAW = Y.YAW_BOT + RECESS_D - Y.PLATE_T - HUB_T                                          # countersunk heads under the swivel fork
Y.PED_FLOOR = (ZB_YAW - 1.0 - 3.0, ZB_YAW - 1.0)


def make_base(swivel):
    """v16 base. Swivel: the fork's bottom plate has the 1.5 mm disc seat and a 2.6 mm hub; the top collar is 1.5 mm
    deep. Fixed: unchanged (4 car holes clear of the cup)."""
    c = Y.CUP_CLR
    CW, CHEEK_Y, FLOOR_Z, S2 = Y.CW, Y.CHEEK_Y, Y.FLOOR_Z, Y.S2
    NUT_AF = V16.NUT_AF
    b = Y.windowed_cup(-30.2, -17.0, (-20 - c, -10 - c), (20 + c, 10 + c), "y", (-23.5, 0.0, "b"))
    b = b + cyl_z(-23.5, 0.0, 4.2, 10 + c + CW - 0.01, 10 + c + 5.6)
    b = b - cyl_z(-23.5, 0.0, FREE_R, 10 + c - 0.5, 10 + c + 6) - box(-23.5 - NUT_AF / 2, -15.5, -NUT_AF / 2, NUT_AF / 2, 10 + c + 2.3, 10 + c + 4.9)
    cheek = smooth(unary_union([circ(*S2, Y.BOSS_R + 0.5), sbox(-32.2, FLOOR_Z[1] - 0.5, -9.0, -10.6), sbox(-12.0, S2[1] - 5, 0.0, -10.6)]), 6, 2)
    cheek = Y.cut(cheek, Y.win(cheek, unary_union([circ(*S2, 10.5), sbox(-50, -80, 20, FLOOR_Z[1] + 2.5), sbox(-50, -14, 20, 0)]), pitch=10.0, axis=90.0))
    for sg in (1, -1):
        b = b + xz_poly(cheek, *sorted((sg * CHEEK_Y[0], sg * CHEEK_Y[1])))
    b = V16.clevis_holes(b, S2)
    yx, yy = Y.YAW_XY
    holes = [(-37.5, -16.0), (-37.5, 16.0), (-14.0, -18.0), (-14.0, 18.0)]
    floor = smooth(sbox(-42.0, -23.0, -9.0, 23.0), 0, 6)
    fkeep = unary_union([sbox(-60, -CHEEK_Y[1] - 1.5, 20, CHEEK_Y[1] + 1.5)] + ([circ(yx, yy, 12.5)] if swivel else [circ(x, y, 4.8) for x, y in holes]))
    floor = Y.cut(floor, Y.win(floor, fkeep, pitch=10.0, axis=0.0, centre=(-21.5, 0)))
    if not swivel:
        floor = floor.difference(unary_union([circ(x, y, FREE_R) for x, y in holes]))
    b = b + prism(floor, *FLOOR_Z, spline=False)
    back = smooth(sbox(-20 - c - CW, FLOOR_Z[1] - 0.5, 20 + c + CW, -10 - c - CW + 0.1), 0, 2)
    back = Y.cut(back, Y.win(back, unary_union([sbox(-60, -80, 60, FLOOR_Z[1] + 2.5), sbox(-CHEEK_Y[1] - 1, -80, CHEEK_Y[1] + 1, 0)]), pitch=9.0, rim=2.2, axis=90.0))
    b = b + Y.yz_poly(back, -32.2, -30.2)
    if not swivel:
        for x, y in holes:
            b = b - V16.countersink((x, y, FLOOR_Z[1]), -1, "z")
        return b
    # top (idler) disc: 1.5 mm seat, no screws
    b = b + (cyl_z(yx, yy, Z.DISC_R + 0.2 + 2.0, FLOOR_Z[0] - COLLAR_D, FLOOR_Z[0] + 0.01) - cyl_z(yx, yy, Z.DISC_R + 0.2, FLOOR_Z[0] - 2, FLOOR_Z[0]))
    b = b - cyl_z(yx, yy, Z.DISC_SCREW_HEAD, FLOOR_Z[0] - 1, FLOOR_Z[0] + 2.0)
    b = b - cyl_z(yx, yy, 2.0, FLOOR_Z[0] - 1, FLOOR_Z[1] + 0.5)
    # bottom (output) disc: web down the front, a plate with the disc seat, hub, 4 countersunk M3 x 8 from below
    yb = Y.YAW_BOT
    web = smooth(sbox(yy - 8.0, yb - 2.0, yy + 8.0, FLOOR_Z[0] + 0.5), 0, 3)
    web = Y.cut(web, Y.win(web, None, pitch=9.0, rim=2.4, axis=90.0))
    b = b + Y.yz_poly(web, yx + 16.0, yx + 19.5)
    arm = smooth(unary_union([circ(yx, yy, 12.0), sbox(yx, yy - 8.0, yx + 19.5, yy + 8.0)]), 0, 2).difference(V16.disc_pattern(yx, yy))
    b = b + prism(arm, yb + RECESS_D - Y.PLATE_T, yb + RECESS_D, spline=False)
    b = b - cyl_z(yx, yy, RECESS_R, yb, yb + RECESS_D + 0.5)
    b = b + (cyl_z(yx, yy, Z.DISC_R, ZB_YAW, yb + RECESS_D - Y.PLATE_T + 0.01) - cyl_z(yx, yy, Z.DISC_SCREW_HEAD, ZB_YAW - 1, yb + 1))
    for x, y in V16.disc_pts(yx, yy):
        b = b - cyl_z(x, y, FREE_R, ZB_YAW - 1, yb + 1) - V16.countersink((x, y, ZB_YAW), 1, "z")
    return b


Y.make_base = make_base


# ============================== FIT TEST: recessed disc gauge ==============================
CAL_Z = 2 * PLATE_OUT                                                     # outside of the gauge pads (59.6)


def make_fit_test():
    """v16 coupon, with the disc gauge rebuilt like the real forks: pads 3.5 mm thick with a 20.4 x 1.5 mm disc seat;
    seats 55.6 apart, pad outsides 59.6 apart (Z calibration)."""
    g = V16._fit_core()
    pad = circ(0, 0, 12.0).difference(V16.disc_pattern(0, 0))
    for sg in (1, -1):
        p = xz_poly(pad, *sorted((sg * PLATE_IN, sg * PLATE_OUT)))
        p = p - cyl_y(0, 0, RECESS_R, *sorted((sg * (PLATE_IN - 0.5), sg * Z.FACE)))
        for x, z in V16.disc_pts(0, 0):
            p = p - V16.countersink((x, sg * PLATE_OUT, z), -sg, "y")
        g = g + p
    return g + box(V16.CAL_X[0], 13.0, -PLATE_OUT, PLATE_OUT, -3.5, 3.5)


def _fit_core():
    """The v16 coupon without its disc gauge pads and crossbar."""
    g = box(13.0 - 0.01, 48.5, -1.75, 1.75, -2.5, 2.5)
    for k, d in enumerate((8.05, 8.15, 8.25)):
        x = 20.0 + 11 * k
        g = g + cyl_y(x, 0, 5.6, -1.75, 1.75) - cyl_y(x, 0, d / 2, -3, 3) - V16.pocket_chamfer((x, 1.75, 0), -1, "y", d / 2)
        for n in range(k + 1):
            g = g - box(x - 2.5 + 1.6 * n, x - 2.0 + 1.6 * n, -3, 3, 4.6, 6.0)
    blk = box(48.0, V16.CAL_X[1], -V16.H_NUT, V16.H_HEAD, -11.0, 11.0)
    for k, (zr, af, hd) in enumerate(zip((7.0, 0.0, -7.0), V16.NUT_TRY, V16.HOLE_TRY)):
        blk = blk - cyl_y(54.0, zr, FREE_R, -V16.H_NUT - 1, V16.H_HEAD + 1) - V16.countersink((54.0, V16.H_HEAD, zr), -1, "y")
        blk = blk - xz_poly(V16.hex_xz(54.0, zr, af, flats_tb=True), -V16.H_NUT - 1, -V16.H_NUT + V16.NUT_T)
        blk = blk - cyl_y(64.0, zr, hd / 2, -V16.H_NUT - 1, V16.H_HEAD + 1)
        for n in range(k + 1):
            blk = blk - box(48.9 + 1.2 * n, 49.5 + 1.2 * n, V16.H_HEAD - 0.6, V16.H_HEAD + 1, zr - 0.5, zr + 0.5)
    return g + blk


V16._fit_core = _fit_core
Y.make_fit_test = make_fit_test

# ============================== CHECKS, HARDWARE, REPORT ==============================
_check_tasks_v16 = Y.check_tasks


def check_tasks():
    """v16 tasks, with the lift checks over v17's range: both limits, the pick angle, level, carry, and 25 deg."""
    out = _check_tasks_v16()
    keep = [t for t in out if t[0] != "lift" or LIFT_RANGE[0] <= t[2][0] <= LIFT_RANGE[1]]
    extra = []
    for kind, opt, param, pairs in out:
        if kind == "lift" and param[0] == -35.0:
            for th in (LIFT_RANGE[0], Z.THETA_PICK, 10.0, LIFT_RANGE[1]):
                extra.append((kind, opt, (th, param[1]), pairs))
    return keep + extra


Y.check_tasks = check_tasks
_bolt_paths_v16 = V16.bolt_paths


def bolt_paths():
    """v16 screw paths, with v17's arm hub, swivel fork and the M3 x 25 under jaw_right."""
    B, yx, yy = 1.4, *Y.YAW_XY
    out = [p for p in _bolt_paths_v16() if not (p[0] == "arm" and p[1].startswith("disc screw")) and
           not (p[0] == "base" and p[1].startswith("swivel disc screw")) and p[1] != "jaw_right screw"]
    for sg in (1, -1):
        for k, (x, z) in enumerate(V16.disc_pts(*Y.S1)):
            out.append(("arm", f"disc screw {'+' if sg > 0 else '-'}y {k}", cyl_y(x, z, B, *sorted((sg * Z.FACE, sg * (HUB_OUT + 0.5))))))
    for k, (x, y) in enumerate(V16.disc_pts(yx, yy)):
        out.append(("base", f"swivel disc screw {k}", cyl_z(x, y, B, ZB_YAW - 0.5, Y.YAW_BOT)))
    out.append(("head", "jaw_right screw (M3 x 25)", cyl_z(*Y.PB, B, V16.LA_Z[0] - 0.5, V16.LA_Z[0] + JR_SCREW + 0.3)))
    return out


V16.bolt_paths = bolt_paths
_hw_v16 = V16.hardware_list


def hardware_list():
    hw = _hw_v16()
    ho = hw["head_origin"]
    for it in hw["items"]:
        if it["label"].startswith("M3 x 8 countersunk, arm to lift-servo disc"):
            it["p"][1] = round(math.copysign(HUB_OUT, it["p"][1]), 3)
        elif it["label"].startswith("M3 x 8 countersunk, base to the swivel"):
            it["p"][2] = round(ZB_YAW, 3)
        elif it["label"].startswith("M3 x 20 countersunk, jaw_right"):
            it["L"] = JR_SCREW
            it["label"] = "M3 x 25 countersunk, jaw_right pivot (thick braced support)"
            it["p"][2] = round(V16.LA_Z[0] + ho[2], 3)
    hw["fits"] = [f for f in hw["fits"] if not f[0].startswith("Disc gauge")] + [
        ["Disc seat in each fork plate", f"Ø{2 * RECESS_R:.1f} x {RECESS_D:.1f} deep, floors {2 * Z.FACE:.2f} apart",
         f"servo disc Ø{2 * Z.DISC_R:.0f} x {DISC_T:.0f}, outer faces {DISC_SPAN:.1f} apart", f"disc seats in the plate; fork inside {2 * PLATE_IN:.1f}"],
        ["Hub under the disc screws", f"{Y.PLATE_T - RECESS_D + HUB_T:.1f} mm under the head", "M3 x 8 flat head",
         f"tip {8 - (Y.PLATE_T - RECESS_D + HUB_T):.1f} mm into the 4 mm disc"]]
    return hw


V16.hardware_list = hardware_list


def link_underside(points_fn, theta, x_query):
    """Lowest z of a link outline (xz, pivot frame) rotated by theta about its pivot, at world x positions."""
    from shapely import affinity
    out = {}
    poly, pivot = points_fn()
    P = affinity.rotate(poly, theta, origin=pivot)
    for x in x_query:
        seg = P.intersection(LineString([(x, -500), (x, 500)]))
        out[x] = round(min(c[1] for g in getattr(seg, "geoms", [seg]) for c in g.coords), 1) if not seg.is_empty else None
    return out


def v17_report():
    """Pick angle, reach, lift torque and the clearance the bend buys under the follower at the pick pose."""
    rp = os.path.join(Y.OUT, "report.json")
    meta = json.load(open(rp))
    rep = meta["report"]
    v = rep["volumes_cm3"]
    rho = 1.17e-3 * 1000                                                  # g per cm3
    th = Z.THETA_PICK
    xb = V16.vj_grip(59.0)[1]
    reach16 = 100 * math.cos(math.radians(-35)) - Y.G1H[0] + xb
    reach17 = ARM_L * math.cos(math.radians(th)) - Y.G1H[0] + xb
    head_crab = (v["head"] + v["jaw_l_t"] + v["jaw_r_t"]) * rho + 66
    links = (v["arm"] + v["follower"]) * rho
    tq330 = (links * ARM_L / 2 + head_crab * (ARM_L - Y.G1H[0] + 20) + 350 * (ARM_L - Y.G1H[0] + xb)) / 10000
    s2 = Y.S2
    f16 = lambda: (unary_union([sbox(s2[0], s2[1] - 5.5, 100.0, s2[1] + 5.5), circ(*s2, 7.6), circ(100.0, s2[1], 7.6)]), s2)
    f17 = lambda: (unary_union([bend_outline(*s2, 5.5), circ(*s2, Y.BOSS_R), circ(s2[0] + ARM_L, s2[1], Y.BOSS_R)]), s2)
    xs = [30.0, 45.0, 60.0, 75.0]
    u16, u17 = link_underside(f16, -35.0, xs), link_underside(f17, th, xs)
    meta["V17"] = {"ARM_L": ARM_L, "bend": BEND, "knee_deg": round(KNEE_DEG, 1), "theta_pick": th,
                   "pick_reach_mm": {"v16": round(reach16, 1), "v17": round(reach17, 1)},
                   "lift_torque_kgcm": {"500ml_silicone": rep["lift_torque_kgcm_500ml"], "330ml_crab": round(tq330, 1)},
                   "follower_underside_at_pick": {"x_mm": xs, "v16": [u16[x] for x in xs], "v17": [u17[x] for x in xs]},
                   "disc": {"span": DISC_SPAN, "t": DISC_T, "recess": [2 * RECESS_R, RECESS_D], "hub": HUB_T,
                            "screw_into_disc": round(8 - (Y.PLATE_T - RECESS_D + HUB_T), 1)},
                   "lift_range_deg": LIFT_RANGE, "xbar_clear_mm": XBAR[0] - SERVO_FRONT, "jaw_right_support_mm": LA_T, "cal_z_mm": CAL_Z}
    json.dump(meta, open(rp, "w"), indent=1)
    return meta["V17"]


if __name__ == "__main__":
    Y.main()
    rp = os.path.join(Y.OUT, "report.json")
    meta = json.load(open(rp))
    meta["VJAW"] = {"apex": V16.VJ_APEX, "thb": V16.VJ_THB, "al": V16.VJ_AL, "L": V16.VJ_L, "pad_l": V16.PAD_L,
                    "phi_open": V16.PHI_OPEN, "phi_close": V16.PHC, "range": V16.VJ_RANGE, "table": V16.grip_table()}
    json.dump(meta, open(rp, "w"), indent=1)
    bad = [r for r in meta["VJAW"]["table"] if r["overlap_mm2"] > 0.5 or max(r["face_gap_mm"]) > 0.05 or r["blocked_entry_mm2"] > 0.5]
    print(f"grip table: {len(meta['VJAW']['table'])} sizes, {len(bad)} failing", bad)
    print("v17:", json.dumps(v17_report()))
    info = V16.orient_kits()
    for k, v in info.items():
        print(f"oriented {k:34s} h={v['height_mm']:6.1f} foot={v['footprint_mm']} max layer {v['max_layer_area_mm2']} mm2 wt={v['watertight']}")
    json.dump(hardware_list(), open(os.path.join(Y.OUT, "viewer", "hardware.json"), "w"), indent=0)
    print("hardware.json written")
