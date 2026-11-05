#!/usr/bin/env python3
"""
Project Clamp v16 - v15 re-cut for hardware you can order online in Qatar today, all from one shop: Voltaat.

Voltaat (voltaat.com, Doha) lists:
  * 3 x 8 x 3 mm ball bearings (VT-1666)                 -> every pivot (8 per build)
  * M3 stainless flat-head (countersunk) screws, 5-pc packs, 8 / 12 / 14 / 16 / 20 / 25 / 30 / 35 / 40 mm
  * M3 hex nuts, 5-pc packs
It lists no washers, and the 3 x 8 x 3 bearing's inner ring is smaller than an M3 nut, so v16 needs none and
never lets a nut or screw head touch a bearing:
  * Every hinge (S2, G1, G2) is 10 mm wide now (2 x 3 mm bearings + a 4 mm shoulder). A countersunk M3 x 20 enters a
    cone in a boss on one cheek and threads into a nut held in a hex pocket on the other. Printed rings (4.4 mm) on the
    cheeks touch only the bearings' inner rings.
  * Right claw: now a proper clevis like the hinges. One bearing sits in the bottom of the claw, one in the top. A thin
    printed arm of the head runs under the claw, so a printed ring presses each inner ring (head column above, the new
    lower arm below). M3 x 20 up from below, nut in a slot in the column.
  * Screws into the servo discs: M3 x 8 countersunk. A 1.5 mm hub ring around each disc keeps the tip 3 mm into the disc.
  * The swivel servo is flipped (output disc at the bottom). The base bolts to the output disc from below (before the
    servo goes into the pedestal). On the top (idler) disc it only sits in a centring collar - no screws to reach.
  * Fixed base: the car holes are moved out from under the servo cup, so a straight screwdriver reaches all four.
  * Left claw: 4 x M3 x 12 countersunk from below into the grip servo's output disc.
  * Fix: v14/v15 cut the arm's G1 boss and both follower bosses before joining the link, so the link's web plugged the
    bolt bore. v16 re-cuts them after, and checks every screw path in every part (bolt_paths in report.json).
Geometry, grippers and checks otherwise as v14/v15.

    python clamp_arm_v16.py      # writes out_v16/ and print_kit/with_swivel, print_kit/no_swivel
"""
import math
import os
import sys

from build123d import Plane, Solid, Pos
from shapely.geometry import Polygon
from shapely.ops import unary_union

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm_v14 as Y  # noqa: E402
from clamp_arm import box, cyl_y, cyl_z  # noqa: E402

Z, W, PT = Y.Z, Y.W, Y.PT
circ, sbox, smooth, prism = Y.circ, Y.sbox, Y.smooth, Y.prism

Y.OUT = os.path.join(Y.ROOT, "out_v16")
Y.CHECK_DIR = os.path.join(Y.OUT, "_check_parts")

# ============================== VOLTAAT HARDWARE ==============================
BRG_D, BRG_W = 8.15, 3.0        # 3 x 8 x 3 pocket (light push fit; a drop of CA glue if loose)
IR_R = 2.2                      # printed ring that touches only the bearing's inner ring (inner ring ~4.5 mm)
SHOULDER_R = 3.3                # bore between two bearings: clears the shields, holds the outer rings
CS_R, CS_D = 3.15, 1.45         # 90 deg countersink for an M3 flat head (6.0 x 1.65)
NUT_AF, NUT_T = 5.7, 2.6        # hex pocket for a DIN 934 M3 nut (5.5 AF x 2.4)
HUB_T = 1.5                     # hub ring on disc plates: 3.5 + 1.5 = 5 mm under the head -> M3 x 8 is 3 mm into the disc
FREE_R = Y.M3_FREE / 2

Y.BRG_D, Y.BRG_W = BRG_D, BRG_W
Y.BOSS_W, Y.BOSS_R = 10.0, 6.5                       # hinge boss: 2 x 3 mm bearings + 4 mm shoulder, 2.3 mm wall
Y.CHEEK_Y = (Y.BOSS_W / 2 + Y.PIV_GAP, Y.BOSS_W / 2 + Y.PIV_GAP + Y.CHEEK_T)      # 5.2 .. 7.7
CY0, CY1 = Y.CHEEK_Y
H_HEAD, H_NUT, OUT_R = 2.0, NUT_T, 4.6              # outside bosses: cone side 2.0, nut side 2.6 -> M3 x 20 exactly
Y.PED_FLOOR = (Y.YAW_BOT - 3.5 - HUB_T - 1.0 - 3.0, Y.YAW_BOT - 3.5 - HUB_T - 1.0)
CLAW_Z0 = -3.0                                      # bottom of both claws' knuckle plate
LA_Z = (CLAW_Z0 - Y.PIV_GAP - 3.5, CLAW_Z0 - Y.PIV_GAP)  # head's lower arm under the right claw
COL_NUT = (10.4, 10.4 + NUT_T)                      # nut slot in the head column (M3 x 20 from -6.7 ends at 13.3)
DISC_ANG = [22.5 + 90.0 * k for k in range(4)]      # 4 of the disc's 8 holes (any 4 alternate holes line up)


def disc_pts(cx, cy):
    return [(cx + Z.DISC_HOLE_R * math.cos(math.radians(a)), cy + Z.DISC_HOLE_R * math.sin(math.radians(a))) for a in DISC_ANG]


def disc_pattern(cx, cy, through=True):
    """4 x M3 clearance holes on the disc circle + room for the disc's centre screw head."""
    return unary_union([circ(x, y, FREE_R) for x, y in disc_pts(cx, cy)] + [circ(cx, cy, Z.DISC_SCREW_HEAD)])


Y.disc_pattern = disc_pattern


def countersink(p, d, axis):
    """Cut for a countersunk M3 head whose top face sits at point p, screw pointing along +d or -d (d = +1/-1) on axis."""
    a = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis]
    v = tuple(d * c for c in a)
    o = tuple(p[i] - v[i] * 1.0 for i in range(3))
    cyl = Solid.make_cylinder(CS_R, 1.01, Plane(origin=o, z_dir=v))
    cone = Solid.make_cone(CS_R, FREE_R, CS_D, Plane(origin=p, z_dir=v))
    return cyl + cone


def hex_xz(x, z, af):
    r = af / 2 / math.cos(math.pi / 6)
    return Polygon([(x + r * math.cos(math.pi / 6 + k * math.pi / 3), z + r * math.sin(math.pi / 6 + k * math.pi / 3)) for k in range(6)])


# ============================== HINGES ==============================
def bearing_boss_y(c):
    x, z = c
    b = cyl_y(x, z, Y.BOSS_R, -Y.BOSS_W / 2, Y.BOSS_W / 2)
    b = b - cyl_y(x, z, BRG_D / 2, -Y.BOSS_W / 2 - 1, -Y.BOSS_W / 2 + BRG_W) - cyl_y(x, z, BRG_D / 2, Y.BOSS_W / 2 - BRG_W, Y.BOSS_W / 2 + 1)
    return b - cyl_y(x, z, SHOULDER_R, -Y.BOSS_W, Y.BOSS_W)


Y.bearing_boss_y = bearing_boss_y


def clevis_holes(part, c):
    """Hinge in a pair of cheeks: rings touch only the bearings' inner rings; outside, a countersink (+y) and a nut
    pocket (-y) in printed bosses. Countersunk M3 x 20, no washers."""
    x, z = c
    for sg in (1, -1):
        part = part + cyl_y(x, z, IR_R, *sorted((sg * CY0, sg * (CY0 - Y.PIV_GAP))))
    part = part + cyl_y(x, z, OUT_R, CY1 - 0.01, CY1 + H_HEAD) + cyl_y(x, z, OUT_R, -CY1 - H_NUT, -CY1 + 0.01)
    part = part - cyl_y(x, z, FREE_R, -CY1 - H_NUT - 1, CY1 + H_HEAD + 1)
    part = part - countersink((x, CY1 + H_HEAD, z), -1, "y")
    return part - Y.xz_poly(hex_xz(x, z, NUT_AF), -CY1 - H_NUT - 1, -CY1 - H_NUT + NUT_T)


Y.clevis_holes = clevis_holes


def disc_hub(part, cx, cz, face, sg, plate_t=Y.PLATE_T):
    """Hub ring on a fork plate (y-normal) that sits on a disc at y = sg*face: the plate is plate_t thick outward;
    the hub adds HUB_T; 4 countersunk M3 x 8 from outside."""
    y0 = sg * (face + plate_t)
    part = part + (cyl_y(cx, cz, Z.DISC_R, *sorted((y0 - sg * 0.01, y0 + sg * HUB_T))) - cyl_y(cx, cz, Z.DISC_SCREW_HEAD, -99, 99))
    for x, z in disc_pts(cx, cz):
        part = part - cyl_y(x, z, FREE_R, -99, 99) - countersink((x, y0 + sg * HUB_T, z), -sg, "y")
    return part


def clear_boss(part, c):
    """Re-cut a boss's bearing pockets and bore AFTER the link is joined to it. (v14/v15 cut them before the union,
    so the link's web plugged the bore of the arm's G1 boss and both follower bosses.)"""
    x, z = c
    part = part - cyl_y(x, z, BRG_D / 2, -Y.BOSS_W / 2 - 1, -Y.BOSS_W / 2 + BRG_W) - cyl_y(x, z, BRG_D / 2, Y.BOSS_W / 2 - BRG_W, Y.BOSS_W / 2 + 1)
    return part - cyl_y(x, z, SHOULDER_R, -Y.BOSS_W, Y.BOSS_W)


# ============================== ARM ==============================
_arm_v14 = Y.make_arm
_foll_v14 = Y.make_follower


def make_arm():
    a = clear_boss(_arm_v14(), (Y.ARM_L, 0.0))
    for sg in (1, -1):
        a = disc_hub(a, Y.S1[0], Y.S1[1], Y.FACE, sg)
    return a


def make_follower():
    f = _foll_v14()
    for c in (Y.S2, (Y.ARM_L, Y.S2[1])):
        f = clear_boss(f, c)
    return f


Y.make_arm = make_arm
Y.make_follower = make_follower

# ============================== HEAD ==============================
_head_v14 = Y.make_head


def make_head():
    """v14 head + v16 hinges, the right claw as a clevis: column above (ring + nut slot), a thin lower arm below."""
    h = _head_v14()
    px, py = Y.PB
    # column: refill v14's nut slot and bore, swap the 623 ring for a 3x8x3 ring
    h = h + cyl_z(px, py, 5.5, 13.9, 16.9) + cyl_z(px, py, 2.2, 13.0, 24.5)       # no sealed bore left above the slot
    h = h - cyl_z(px, py, 3.0, Y.GEAR_T - 0.5, Y.GEAR_T + Y.PIV_GAP) + cyl_z(px, py, IR_R, Y.GEAR_T, Y.GEAR_T + Y.PIV_GAP + 0.01)
    # lower arm: from the +y cheek (x -34..-30.2, solid rim) under the claw's pivot
    arm = smooth(unary_union([Polygon([(-36.0, CY0), (-36.0, CY1), (-12.0, py + 5.5), (px, py + 6.0), (px + 4.0, py), (-12.0, CY0)]),
                              circ(px, py, 6.2)]), 0, 3)
    arm = Y.cut(arm, Y.win(arm, unary_union([circ(px, py, 8.5), Y.sbox(-60, -10, -27.0, 40)]), pitch=9.0, rim=2.2, axis=0.0))
    h = h + prism(arm, *LA_Z, spline=False)
    h = h + cyl_z(px, py, IR_R, LA_Z[1] - 0.01, CLAW_Z0)
    # bolt: countersunk from below, up through the claw into a nut in the column
    h = h - cyl_z(px, py, FREE_R, LA_Z[0] - 1, COL_NUT[1] + 0.6)
    h = h - countersink((px, py, LA_Z[0]), 1, "z")
    return h - box(px - NUT_AF / 2, px + 8, py - NUT_AF / 2, py + NUT_AF / 2, *COL_NUT)


Y.make_head = make_head


# ============================== CLAWS ==============================
def finish_claw(k, side):
    """Left: 4 countersunk M3 x 12 from below into the grip servo's output disc. Right: mirror, re-phase the teeth,
    one 3x8x3 bearing in the bottom and one in the top of the knuckle."""
    from build123d import mirror
    if side < 0:
        pa = Y.PA
        k = k - cyl_z(pa[0], pa[1], Z.DISC_SCREW_HEAD, Y.GEAR_T - 3.0, Y.GEAR_T + 1)
        for x, y in disc_pts(*pa):
            k = k - cyl_z(x, y, FREE_R, -8, Y.GEAR_T + 1) - cyl_z(x, y, CS_R + 0.15, -8, -1.0) - countersink((x, y, -1.0), 1, "z")
        return k
    k = mirror(k, about=Plane.XZ)
    gear_b = Y.involute_gear(W.GEAR_M, W.GEAR_Z, Y.PB[0], Y.PB[1], -90.0 + 180.0 / W.GEAR_Z, backlash=W.GEAR_BL)
    teeth_b = gear_b.intersection(W.sector(Y.PB, 30, -90 - 58, -90 + 58)).union(circ(Y.PB[0], Y.PB[1], Y.ROOT_R))
    old = W.sector(Y.PB, 30, -90 - 60, -90 + 60).difference(circ(Y.PB[0], Y.PB[1], Y.ROOT_R))
    k = k - prism(old, -0.01, Y.GEAR_T + 0.01, spline=False) + prism(teeth_b.intersection(old.buffer(0.5)), 0, Y.GEAR_T, spline=False)
    px, py = Y.PB
    k = k - cyl_z(px, py, BRG_D / 2, Y.GEAR_T - BRG_W, Y.GEAR_T + 1) - cyl_z(px, py, BRG_D / 2, CLAW_Z0 - 1, CLAW_Z0 + BRG_W)
    return k - cyl_z(px, py, SHOULDER_R, CLAW_Z0, Y.GEAR_T)


Y.finish_claw = finish_claw


# ============================== BASE ==============================
def make_base(swivel):
    """v14 base with v16 hinges. Swivel: flipped servo - bolted to the output disc from below, the top (idler) disc only
    centres in a collar. Fixed: car holes clear of the servo cup."""
    c = Y.CUP_CLR
    CW, CHEEK_Y, FLOOR_Z, S2 = Y.CW, Y.CHEEK_Y, Y.FLOOR_Z, Y.S2
    b = Y.windowed_cup(-30.2, -17.0, (-20 - c, -10 - c), (20 + c, 10 + c), "y", (-23.5, 0.0, "b"))
    b = b + cyl_z(-23.5, 0.0, 4.2, 10 + c + CW - 0.01, 10 + c + 5.6)
    b = b - cyl_z(-23.5, 0.0, FREE_R, 10 + c - 0.5, 10 + c + 6) - box(-23.5 - NUT_AF / 2, -15.5, -NUT_AF / 2, NUT_AF / 2, 10 + c + 2.3, 10 + c + 4.9)
    cheek = smooth(unary_union([circ(*S2, Y.BOSS_R + 0.5), sbox(-32.2, FLOOR_Z[1] - 0.5, -9.0, -10.6), sbox(-12.0, S2[1] - 5, 0.0, -10.6)]), 6, 2)
    cheek = Y.cut(cheek, Y.win(cheek, unary_union([circ(*S2, 10.5), sbox(-50, -80, 20, FLOOR_Z[1] + 2.5), sbox(-50, -14, 20, 0)]), pitch=10.0, axis=90.0))
    for sg in (1, -1):
        b = b + Y.xz_poly(cheek, *sorted((sg * CHEEK_Y[0], sg * CHEEK_Y[1])))
    b = clevis_holes(b, S2)
    yx, yy = Y.YAW_XY
    holes = [(-37.5, -16.0), (-37.5, 16.0), (-14.0, -18.0), (-14.0, 18.0)]
    floor = smooth(sbox(-42.0, -23.0, -9.0, 23.0), 0, 6)                         # covers the collar / the back car holes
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
            b = b - countersink((x, y, FLOOR_Z[1]), -1, "z")
        return b
    # top (idler) disc: centring collar, no screws
    b = b + (cyl_z(yx, yy, Z.DISC_R + 0.2 + 2.0, FLOOR_Z[0] - 1.2, FLOOR_Z[0] + 0.01) - cyl_z(yx, yy, Z.DISC_R + 0.2, FLOOR_Z[0] - 2, FLOOR_Z[0]))
    b = b - cyl_z(yx, yy, Z.DISC_SCREW_HEAD, FLOOR_Z[0] - 1, FLOOR_Z[0] + 2.0)
    # bottom (output) disc: web down the front + an arm under it, 4 countersunk M3 x 8 from below
    web = smooth(sbox(yy - 8.0, Y.YAW_BOT - 3.5, yy + 8.0, FLOOR_Z[0] + 0.5), 0, 3)
    web = Y.cut(web, Y.win(web, None, pitch=9.0, rim=2.4, axis=90.0))
    b = b + Y.yz_poly(web, yx + 16.0, yx + 19.5)
    arm = smooth(unary_union([circ(yx, yy, 12.0), sbox(yx, yy - 8.0, yx + 19.5, yy + 8.0)]), 0, 2).difference(disc_pattern(yx, yy))
    b = b + prism(arm, Y.YAW_BOT - 3.5, Y.YAW_BOT, spline=False)
    zb = Y.YAW_BOT - 3.5 - HUB_T
    b = b + (cyl_z(yx, yy, Z.DISC_R, zb, Y.YAW_BOT - 3.5 + 0.01) - cyl_z(yx, yy, Z.DISC_SCREW_HEAD, zb - 1, Y.YAW_BOT + 1))
    b = b - cyl_z(yx, yy, Z.DISC_SCREW_HEAD, Y.YAW_BOT - 2.0, Y.YAW_BOT + 1)
    for x, y in disc_pts(yx, yy):
        b = b - cyl_z(x, y, FREE_R, zb - 1, Y.YAW_BOT + 1) - countersink((x, y, zb), 1, "z")
    return b


Y.make_base = make_base


def yaw_servo_loc():
    """Flipped: output disc at the bottom (same envelope - the case and discs are symmetric)."""
    return Plane(origin=(Y.YAW_XY[0], Y.YAW_XY[1], Y.YAW_C), x_dir=(1, 0, 0), z_dir=(0, 0, -1)).location


Y.yaw_servo_loc = yaw_servo_loc
_ped_v14 = Y.make_pedestal


def make_pedestal():
    """v14 pedestal (floor 1.5 mm lower for the base's hub ring), car holes countersunk from the top."""
    p = _ped_v14()
    yx, yy = Y.YAW_XY
    for x, y in [(yx - 36.0, yy - 22.0), (yx - 36.0, yy + 22.0), (yx + 18.0, yy - 22.0), (yx + 18.0, yy + 22.0)]:
        p = p - countersink((x, y, Y.PED_FLOOR[1]), -1, "z")
    return p


Y.make_pedestal = make_pedestal


# ============================== FIT TEST ==============================
def make_fit_test():
    """Disc gauge (sits on both discs of a real servo, 4 countersunk holes), three 3x8x3 pockets (8.05 / 8.15 / 8.25,
    1-3 notches), and a block with a nut pocket + countersink, same sizes as the hinges."""
    g = None
    pad = circ(0, 0, 11.0).difference(disc_pattern(0, 0))
    for sg in (1, -1):
        p = Y.xz_poly(pad, *sorted((sg * Y.FACE, sg * (Y.FACE + 2.5))))
        for x, z in disc_pts(0, 0):
            p = p - countersink((x, sg * (Y.FACE + 2.5), z), -sg, "y")
        g = p if g is None else g + p
    g = g + box(8.0, 13.0, -Y.FACE - 2.5, Y.FACE + 2.5, -3.5, 3.5)
    for k, d in enumerate((8.05, 8.15, 8.25)):
        x = 20.0 + 11 * k
        g = g + cyl_y(x, 0, 5.6, -1.75, 1.75) - cyl_y(x, 0, d / 2, -3, 3)
        for n in range(k + 1):
            g = g - box(x - 2.5 + 1.6 * n, x - 2.0 + 1.6 * n, -3, 3, 4.6, 6.0)
    blk = box(48.0, 58.0, -H_NUT, H_HEAD, -5.0, 5.0)
    blk = blk - cyl_y(53.0, 0.0, FREE_R, -H_NUT - 1, H_HEAD + 1) - countersink((53.0, H_HEAD, 0.0), -1, "y")
    blk = blk - Y.xz_poly(hex_xz(53.0, 0.0, NUT_AF), -H_NUT - 1, -H_NUT + NUT_T)
    return g + blk + box(13.0, 48.5, -1.75, 1.75, -2.5, 2.5)


Y.make_fit_test = make_fit_test


# ============================== BOLT PATHS ==============================
def bolt_paths():
    """Every screw's path (r 1.4) in the part it passes through: must be empty. (part, label, solid)."""
    B, yx, yy = 1.4, *Y.YAW_XY
    c = Y.CUP_CLR
    out = [("arm", "G1 bore", cyl_y(Y.ARM_L, 0, B, -Y.BOSS_W / 2 - 0.5, Y.BOSS_W / 2 + 0.5))]
    for sg in (1, -1):
        for k, (x, z) in enumerate(disc_pts(*Y.S1)):
            out.append(("arm", f"disc screw {'+' if sg > 0 else '-'}y {k}", cyl_y(x, z, B, *sorted((sg * Y.FACE, sg * (Y.FACE + Y.PLATE_T + HUB_T + 0.5))))))
    for cc in (Y.S2, (Y.ARM_L, Y.S2[1])):
        out.append(("follower", f"bore {cc}", cyl_y(*cc, B, -Y.BOSS_W / 2 - 0.5, Y.BOSS_W / 2 + 0.5)))
    for g in (Y.G1H, Y.G2H):
        out.append(("head", f"hinge {g}", cyl_y(*g, B, -CY1 - H_NUT - 0.5, CY1 + H_HEAD + 0.5)))
    out.append(("head", "jaw_right screw", cyl_z(*Y.PB, B, LA_Z[0] - 0.5, COL_NUT[1] + 0.5)))
    yb0 = Y.PA[1] - 10 - c
    out.append(("head", "set screw", cyl_y(-23.5, Y.GRIP_C, B, yb0 - 6.1, yb0)))
    for base in ("base", "base_fixed"):
        out.append((base, "S2 hinge", cyl_y(*Y.S2, B, -CY1 - H_NUT - 0.5, CY1 + H_HEAD + 0.5)))
        out.append((base, "set screw", cyl_z(-23.5, 0.0, B, 10 + c, 10 + c + 6.1)))
    for x, y in [(-37.5, -16.0), (-37.5, 16.0), (-14.0, -18.0), (-14.0, 18.0)]:
        out.append(("base_fixed", f"car {x},{y}", cyl_z(x, y, B, Y.FLOOR_Z[0] - 0.5, Y.FLOOR_Z[1] + 0.5)))
    zb = Y.YAW_BOT - 3.5 - HUB_T
    for k, (x, y) in enumerate(disc_pts(yx, yy)):
        out.append(("base", f"swivel disc screw {k}", cyl_z(x, y, B, zb - 0.5, Y.YAW_BOT)))
    for x, y in [(yx - 36.0, yy - 22.0), (yx - 36.0, yy + 22.0), (yx + 18.0, yy - 22.0), (yx + 18.0, yy + 22.0)]:
        out.append(("pedestal", f"car {x},{y}", cyl_z(x, y, B, Y.PED_FLOOR[0] - 0.5, Y.PED_FLOOR[1] + 0.5)))
    y1 = yy + 10 + c
    out.append(("pedestal", "set screw", cyl_y(yx - 23.5, Y.YAW_C, B, y1, y1 + 6.1)))
    for jl in ("jaw_l", "jaw_l_t"):
        for k, (x, y) in enumerate(disc_pts(*Y.PA)):
            out.append((jl, f"disc screw {k}", cyl_z(x, y, B, -1.2, Y.GEAR_T)))
    for jr in ("jaw_r", "jaw_r_t"):
        out.append((jr, "pivot", cyl_z(*Y.PB, B, CLAW_Z0 - 0.5, Y.GEAR_T + 0.5)))
    return out


_run_checks = Y.run_checks


def run_checks(P):
    rep = _run_checks(P)
    res = []
    for part, label, sol in bolt_paths():
        v = (P[part] & sol).volume
        res.append({"part": part, "path": label, "blocked_mm3": round(v, 3)})
    bad = [r for r in res if r["blocked_mm3"] > 0.01]
    print(f"bolt paths: {len(res)} checked, {len(bad)} blocked", flush=True)
    for r in bad:
        print("   BLOCKED", r)
    rep["bolt_paths"] = res
    rep["bolt_paths_blocked"] = bad
    return rep


Y.run_checks = run_checks

if __name__ == "__main__":
    Y.main()
