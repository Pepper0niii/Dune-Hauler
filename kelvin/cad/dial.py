"""Kelvin: everything round one dial, in the deck frame. The rail (part of the deck), the knob, the coupling's disc and
driver (v8's), and the stops.

The rail is a neck with a band on top; both side faces of the band have a notch every click. A stop is one printed
part, the same for MIN and MAX: a slider clamped round the band. Its two jaws carry four teeth each, its lips reach
under the band so it cannot come off, and two leaf springs inside push it up so its teeth sit in the notches. Pressed
down, the teeth drop below the band and it slides; let go, it locks both ways. When the knob's arm hits it, the force
goes into eight teeth at once, square on, so it cannot ride out.
"""
from functools import lru_cache
from math import cos, sin, radians, degrees

from build123d import Axis, Pos, Rot, fillet
from shapely.geometry import box as sbox

import params as P
from cadlib import box, cyl, cone, poly_solid
from common import DIAL, psi, union, text_cut, sector, disc2, poly_solid_h, ring, revolved, sel_xy, led_xy, W

T = P.T
MID = (P.NECK[0] + P.NECK[1]) / 2


# ========================================================================================================= RAIL
@lru_cache(None)
def rail_local():
    """The rail round the origin (deck frame, the pot at the origin): the neck all round, the band (with its notches)
    everywhere but the window at the front."""
    w0, w1 = P.WINDOW
    r = revolved([(P.NECK[0], T - 0.01), (P.NECK[1], T - 0.01), (P.NECK[1], P.Z_B1), (P.NECK[0], P.Z_B1)], 0, 360)
    r += revolved([(P.BAND[0], P.Z_B0), (P.BAND[1], P.Z_B0), (P.BAND[1], P.Z_B1), (P.BAND[0], P.Z_B1)], w1 - 360.0, w0)
    cuts = []
    for a in P.notch_angles():
        for (r0, r1) in ((P.BAND[0] - 0.2, P.BAND[0] + P.NOTCH_D), (P.BAND[1] - P.NOTCH_D, P.BAND[1] + 0.2)):
            cuts.append(poly_solid(sector(r0, r1, a - P.NOTCH_A, a + P.NOTCH_A), P.Z_B0 - 0.01, P.Z_B1 + 0.01))
    r = r - union(cuts)
    return r


def scale_cuts(i):
    """Ticks on the deck round the rail, every click; longer every 100 us, longest at 1000, 1500, 2000; "1500"."""
    px, py = P.pot_xy(i)
    cuts = []
    for us in P.TICKS:
        a = radians(P.ang_of_us(us))
        r1 = 30.2 if us % 500 == 0 else (29.4 if us % 100 == 0 else 28.6)
        w = 0.45 if us % 100 == 0 else 0.3
        cuts.append(Pos(px + 27.6 * cos(a), py + 27.6 * sin(a), T - 0.4) * Rot(0, 0, degrees(a)) *
                    box(0, r1 - 27.6, -w / 2, w / 2, 0, 1))
    for us, r in ((1500, 31.2),):
        a = radians(P.ang_of_us(us))
        cuts.append(text_cut(str(us), 2.2, px + r * cos(a), py + r * sin(a), T, 0.4, 0.0))
    return cuts


# ========================================================================================================= KNOB
def arm_shape():
    """Knob frame (pointer along +y): flat sides aimed at the axis where they meet the stops (r > 17); a wider root
    inside that, where no stop reaches."""
    a = P.ARM_HALF
    narrow = sector(6.0, P.ARM_R, 90 - a, 90 + a)
    root = sector(6.0, 16.6, 90 - 11.0, 90 + 11.0)
    return narrow.union(root)


@lru_cache(None)
def knob_local():
    zb = T + P.KNOB_Z0
    r = P.KNOB_D / 2
    k = cyl(0, 0, zb, T + P.KNOB_H, P.KNOB_D)
    k = fillet(k.edges().group_by(Axis.Z)[-1], 1.2)
    k += poly_solid_h(arm_shape(), P.ARM_Z[0], P.ARM_Z[1])
    k += cyl(0, 0, P.Z_ANN - 0.2 - P.LUG_H, zb + 0.01, P.SPIGOT_D)
    for (ac, aw) in P.LUGS:
        k += poly_solid(sector(P.SPIGOT_D / 2 - 0.3, P.LUG_R, ac - aw / 2, ac + aw / 2), P.Z_ANN - 0.2 - P.LUG_H,
                        P.Z_ANN - 0.2)
    k -= cyl(0, 0, P.Z_ANN - 5, T + P.KNOB_H + 1, P.BORE_D)
    k -= cyl(0, 0, T + P.FLOOR_Z, T + P.KNOB_H + 1, P.RECESS_D)
    for s in (1, -1):
        y0, y1 = sorted((s * P.BORE_D / 2, s * 8.9))
        k += box(-P.TONGUE_W / 2, P.TONGUE_W / 2, y0, y1, T + P.FLOOR_Z - 0.01, T + P.FLOOR_Z + P.TONGUE_H)
    for n in range(24):
        a = radians(7.5 + 15 * n)
        k -= cyl(r * cos(a), r * sin(a), P.ARM_Z[1] + 0.6, T + P.KNOB_H + 1, 1.3)
    k -= box(-0.3, 0.3, 13.0, P.ARM_R - 0.6, P.ARM_Z[1] - 0.4, P.ARM_Z[1] + 1)          # pointer line on the arm
    k -= box(-0.35, 0.35, r - 2.0, r + 1, T + P.KNOB_H - 0.5, T + P.KNOB_H + 1)
    return k


@lru_cache(None)
def disc_local():
    z0, z1 = T + P.DISC_Z[0], T + P.DISC_Z[1]
    d = cyl(0, 0, z0, z1, P.DISC_D)
    d -= box(-P.SLOT_W / 2, P.SLOT_W / 2, -10, 10, z0 - 1, z0 + P.SLOT_H)
    hx = P.DRV_D / 2 + P.FLOAT + 0.2
    hy = P.DRV_D / 2 + 0.2
    hole = sbox(-hx + hy, -hy, hx - hy, hy).union(disc2(hx - hy, 0, hy)).union(disc2(-hx + hy, 0, hy))
    d -= poly_solid(hole, z0 - 1, z1 + 3)
    for s in (1, -1):
        x0, x1 = sorted((s * hx, s * (P.DISC_D / 2 - 0.2)))
        d += box(x0, x1, -P.TONGUE_W / 2, P.TONGUE_W / 2, z1 - 0.01, z1 + P.TONGUE_H)
    d -= text_cut("TOP", 1.4, 0, 6.0, z1, 0.3)
    return d


def land_bore(z0, z1):
    b = cyl(0, 0, z0, z1, P.SHAFT_D + 0.45)
    for n in range(P.LANDS):
        b -= Rot(0, 0, 360.0 / P.LANDS * n) * box(P.SHAFT_D / 2 - P.LAND_INT, P.SHAFT_D / 2 + 0.6, -0.5, 0.5,
                                                   z0 - 0.1, z1 + 0.1)
    return b


@lru_cache(None)
def driver_local():
    z0, z1 = P.DRV_Z0, T + P.FLANGE_Z[0]
    d = cyl(0, 0, z0, z1 + 0.01, P.DRV_D)
    d += cyl(0, 0, z1, T + P.FLANGE_Z[1], P.FLANGE_D)
    d -= box(-12, 12, -P.SLOT_W / 2, P.SLOT_W / 2, z1 - 0.01, z1 + P.SLOT_H)
    d -= land_bore(z0 - 1, P.DRV_BORE_TOP)
    d -= cone(0, 0, z0 - 0.01, z0 + 0.6, P.SHAFT_D + 1.4, P.SHAFT_D + 0.2)
    zt = T + P.FLANGE_Z[1]
    d -= box(-5.5, 5.5, -0.6, 0.6, zt - 0.8, zt + 1)
    d -= cyl(0, 6.0, zt - 0.4, zt + 1, 1.2)
    return d


# ========================================================================================================= STOPS
def leaf_spans():
    """The two leaf springs, in the stop's own frame: (r0, r1, root angle, tip angle, foot r0, foot r1). The inner one
    is rooted in the clockwise end wall and points anticlockwise, the outer one the other way."""
    e, a1, L = P.END_WALL, P.STOP_DEG, P.LEAF
    ji, jo = P.JAW_FACE
    return [(ji + L["gap"], MID - L["gap"] / 2, e, a1 - e - L["tip_gap"], P.NECK[0] + 0.3, MID - L["gap"] / 2),
            (MID + L["gap"] / 2, jo - L["gap"], a1 - e, e + L["tip_gap"], MID + L["gap"] / 2, P.NECK[1] - 0.3)]


def leaf(k):
    r0, r1, ar, at, f0, f1 = leaf_spans()[k]
    L = P.LEAF
    s = 1 if at > ar else -1
    beam = poly_solid(sector(r0, r1, min(ar - s, at), max(ar - s, at)), P.Z_EW0, P.Z_EW0 + L["t"])
    foot = poly_solid(sector(f0, f1, min(at, at - s * L["foot"]), max(at, at - s * L["foot"])),
                      P.Z_B1 - L["preload"], P.Z_EW0 + 0.01)
    return beam + foot


@lru_cache(None)
def stop_local(leaves=True):
    """A stop in its own frame: its clockwise end face on the radial plane at angle 0, its body running anticlockwise
    to STOP_DEG; locked height (lips' tops on the band's underside). The same part serves as MIN and MAX."""
    a1 = P.STOP_DEG
    ri, ro = P.STOP_R
    ji, jo = P.JAW_FACE
    li, lo = P.BAND[0] + P.LIP_REACH, P.BAND[1] - P.LIP_REACH
    prof = [(ri, P.Z_L0), (li, P.Z_L0), (li, P.Z_B0), (ji, P.Z_B0), (ji, P.SADDLE_Z0), (jo, P.SADDLE_Z0),
            (jo, P.Z_B0), (lo, P.Z_B0), (lo, P.Z_L0), (ro, P.Z_L0), (ro, P.STOP_TOP), (ri, P.STOP_TOP)]
    s = revolved(prof, 0, a1)
    adds = []
    for (b0, b1) in ((0.0, P.END_WALL), (a1 - P.END_WALL, a1)):
        adds.append(poly_solid(sector(ji - 0.01, jo + 0.01, b0, b1), P.Z_EW0, P.SADDLE_Z0 + 0.01))
    for t in P.STOP_TEETH:
        for (r0, r1) in ((ji - 0.01, P.BAND[0] + P.TOOTH_REACH), (P.BAND[1] - P.TOOTH_REACH, jo + 0.01)):
            adds.append(poly_solid(sector(r0, r1, t - P.TOOTH_A, t + P.TOOTH_A), P.Z_B0 - 0.01, P.Z_B0 + P.TOOTH_H))
    if leaves:
        adds += [leaf(0), leaf(1)]
    s = s + union(adds)
    # three grooves across its top: press here
    for a in (a1 * 0.3, a1 * 0.5, a1 * 0.7):
        s -= poly_solid(sector(ri + 1.2, ro - 1.2, a - 0.7, a + 0.7), P.STOP_TOP - 0.35, P.STOP_TOP + 1)
    return s


def stop_rot(kind, us):
    """Rotation (deg) of a stop locked so that the arm stops the pointer on `us`: MIN with its clockwise end on the
    arm's anticlockwise side, MAX with its anticlockwise end on the arm's clockwise side."""
    if kind == "min":
        return P.ang_of_us(us) + P.ARM_HALF
    return P.ang_of_us(us) - P.ARM_HALF - P.STOP_DEG


def stop_at(i, kind, us, dz=0.0):
    return Pos(P.XP[i], 0, dz) * Rot(0, 0, stop_rot(kind, us)) * stop_local()


# ===================================================================================================== ASSEMBLY
DEFAULT_LIMITS = (1150, 1850)


def moving(i, us=1500, off=(0.0, 0.0)):
    a = psi(us)
    ca, sa = cos(radians(a)), sin(radians(a))
    dx, dy = off
    v = -dx * sa + dy * ca
    return {"knob": DIAL(i, a) * knob_local(),
            "disc": DIAL(i, a, -v * sa, v * ca) * disc_local(),
            "driver": DIAL(i, a, dx, dy) * driver_local()}


def stops(i, lim=DEFAULT_LIMITS):
    return {"stop_min": stop_at(i, "min", lim[0]), "stop_max": stop_at(i, "max", lim[1])}


# ======================================================================================================== DECK
SEL_HOLE = 0.8


def sel_tongue(i):
    sx, sy = sel_xy(i)
    w = P.SEL_W
    return sbox(sx - P.SEL_LEN - 0.5, sy - w / 2, sx, sy + w / 2).union(disc2(sx, sy, P.SEL_PAD_D / 2))


def deck_module(i):
    """(adds, cuts) of the deck for dial i (deck frame)."""
    add, cut = [], []
    px, py = P.pot_xy(i)
    zc, zt = P.Z_DU, T
    add.append(Pos(px, py, 0) * rail_local())
    cut += scale_cuts(i)
    add.append(ring(px, py, P.Z_ANN, zc + 0.01, 21.0, P.BEARING_D - 0.1))
    add.append(ring(px, py, zt - 0.01, zt + P.KNOB_Z0, 19.0, P.BEARING_D + 0.4))
    cut.append(cyl(px, py, P.Z_ANN - 1, zt + 2, P.BEARING_D))
    cut.append(cone(px, py, P.Z_ANN - 0.01, P.Z_ANN + 0.5, P.BEARING_D + 1.0, P.BEARING_D))
    for (ac, aw) in P.LUGS:
        a = ac + (P.INSERT_ANG - 90.0)
        wd = aw + 2 * degrees(0.3 / P.LUG_R)
        cut.append(poly_solid(sector(0, P.LUG_R + 0.3, a - wd / 2, a + wd / 2, px, py), P.Z_ANN - 1, zt + 1))
    for k, (lx, ly) in enumerate(led_xy(i)):
        cut.append(cyl(lx, ly, zc - 1, zt + 1, 2.6))
        cut.append(cone(lx, ly, zt - 0.4, zt + 0.01, 2.6, 3.4))
        cut.append(text_cut(P.LED_LETTERS[k], 1.7, lx - 2.9, ly, zt, 0.4))
    sx, sy = sel_xy(i)
    tng = sel_tongue(i)
    xr = sx - P.SEL_LEN
    slot = tng.buffer(SEL_HOLE).difference(tng).difference(sbox(xr - 30, sy - 20, xr + 0.3, sy + 20))
    cut.append(poly_solid_h(slot, zc - 1, zt + 1))
    thin = tng.intersection(sbox(xr + 0.3, sy - 10, sx + 10, sy + 10)).difference(disc2(sx, sy, 1.45))
    cut.append(poly_solid_h(thin, zc - 1, zt - P.SEL_T))
    add.append(cyl(sx, sy, P.BTN_TOP + P.SEL_GAP, zt - P.SEL_T + 0.01, 3.0))
    add.append(Pos(sx, sy, zt - 0.01) * cone(0, 0, 0, 0.5, P.SEL_PAD_D - 0.6, P.SEL_PAD_D - 1.6))
    for (bx, by, dd) in P.PILLARS:
        x, y = W(i, bx, by)
        add.append(cyl(x, y, 0.3, zc + 0.01, dd))
    cut.append(text_cut(P.MODULES[i], 4.0, px - 22.0, py + 22.0, zt, 0.5))
    return add, cut
