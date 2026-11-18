"""Kelvin: everything round one dial, in the deck frame. The rail (part of the deck), the knob, the coupling's disc and
driver (v8's), and the two one-way stops.

A stop is one printed part: a saddle that hooks under the rail's dovetail, and a spring strut (the pawl) in a slot
through the saddle whose tip rests in the rail's sawtooth. The tip points away from the knob's arm. Push the stop
toward the arm and the tip trails up the gentle ramps: it clicks along. When the arm pushes the stop the other way,
the strut is loaded end-on and its tip is driven into the steep face: it cannot move. To move it away from the arm,
push its tab (on the tip): that lifts the tip out first and the saddle follows.
"""
from functools import lru_cache
from math import cos, sin, radians, degrees, atan2, hypot

from build123d import Axis, Plane, Pos, Rot, Box, fillet, mirror
from shapely.geometry import box as sbox

import params as P
from cadlib import box, cyl, cone, poly_solid
from common import (DIAL, psi, union, text_cut, sector, disc2, poly_solid_h, ring, polyhedron, revolved, wedge_notch,
                    sel_xy, led_xy, W)

T = P.T
STOP_LIFT = P.STOP_GAP * P.RAIL_H / (P.R_IN_B - P.R_IN_T) - 0.15   # the pawl's spring lifts the stop till its jaws
                                                                    # bear; drawn 0.15 lower (0.05 mm clear)


def flank_in(z):
    return P.R_IN_B + (P.R_IN_T - P.R_IN_B) * (z - T) / P.RAIL_H


def flank_out(z):
    return P.R_OUT_B + (P.R_OUT_T - P.R_OUT_B) * (z - T) / P.RAIL_H


# ========================================================================================================= RAIL
@lru_cache(None)
def rail_local():
    """The toothed dovetail rail round the origin (deck frame, the pot at the origin): a full ring, with the window at
    the front where the stops go on."""
    prof = [(P.R_IN_B, T - 0.01), (P.R_OUT_B, T - 0.01), (P.R_OUT_T, P.Z_RT), (P.R_IN_T, P.Z_RT)]
    r = revolved(prof, 0, 360)
    cuts = []
    for us in P.MIN_TEETH:
        f = P.tooth_ang("min", us)
        cuts.append(wedge_notch(P.R_IN_T - 0.6, P.R_MID - 0.15, f - P.P_DEG, f, P.Z_RT + 0.01, P.TOOTH_H + 0.01))
    for us in P.MAX_TEETH:
        g = P.tooth_ang("max", us)
        cuts.append(wedge_notch(P.R_MID + 0.15, P.R_OUT_T + 0.6, g + P.P_DEG, g, P.Z_RT + 0.01, P.TOOTH_H + 0.01))
    w0, w1 = P.WINDOW
    zl = P.Z_RT - P.TOOTH_H
    cuts.append(revolved([(P.R_IN_T - 1, zl), (P.R_OUT_T + 1, zl), (P.R_OUT_T + 1, P.Z_RT + 1),
                          (P.R_IN_T - 1, P.Z_RT + 1)], w0, w1))
    cuts.append(revolved([(P.R_IN_T - 1, T - 0.5), (P.R_IN_B, T - 0.5), (P.R_IN_B, P.Z_RT + 1),
                          (P.R_IN_T - 1, P.Z_RT + 1)], w0, w1))
    cuts.append(revolved([(P.R_OUT_B, T - 0.5), (P.R_OUT_T + 1, T - 0.5), (P.R_OUT_T + 1, P.Z_RT + 1),
                          (P.R_OUT_B, P.Z_RT + 1)], w0, w1))
    r = r - union(cuts)
    ring_v = (P.R_OUT_T - P.R_IN_T + P.R_OUT_B - P.R_IN_B) / 2 * P.RAIL_H * 2 * 3.14159 * P.R_MID
    assert 0.85 * ring_v < r.volume < ring_v, (r.volume, ring_v)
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
    for us, r in ((1500, 32.4),):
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
def pawl_r(kind):
    lo, hi = P.track_r(kind)
    return hi - P.SLOT_PAD - 0.15 - P.PAWL_W / 2


def pawl_points(kind):
    """The pawl's centreline (in the stop's own frame, MIN orientation, as printed): root and tip, (x, y, z)."""
    rp = pawl_r(kind)
    tip_z = P.Z_RT - P.TOOTH_H - P.PAWL_PRELOAD - STOP_LIFT        # its tip's bottom, as printed
    a_r, a_t = P.PAWL_ROOT_DEG - 0.9, P.PAWL_TIP_DEG - P.TIP_LEN_DEG / 2
    root = (rp * cos(radians(a_r)), rp * sin(radians(a_r)), P.PAWL_ROOT_Z)
    tip = (rp * cos(radians(a_t)), rp * sin(radians(a_t)), tip_z + 0.6)
    return root, tip, tip_z


def hexa(r0, r1, a0, a1, zb0, zb1, zt0, zt1):
    """A block between radii r0..r1 and angles a0..a1 whose bottom is zb0 at a0, zb1 at a1 (top likewise)."""
    def p(r, a, z):
        return (r * cos(radians(a)), r * sin(radians(a)), z)
    v = [p(r0, a0, zb0), p(r1, a0, zb0), p(r1, a1, zb1), p(r0, a1, zb1),
         p(r0, a0, zt0), p(r1, a0, zt0), p(r1, a1, zt1), p(r0, a1, zt1)]
    tri = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5),
           (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    s = polyhedron(v, tri)
    if s.volume < 0:
        s = polyhedron(v, [t[::-1] for t in tri])
    return s


@lru_cache(None)
def stop_local(kind, pawl=True):
    """A stop with its arm face on the radial plane at angle 0 of the pot's axis. MIN: the body runs counter-clockwise
    from there (away from the arm); MAX is the mirror image with its pawl on the outer track."""
    a1 = P.STOP_DEG
    zt = P.Z_RT + P.STOP_H
    g = P.STOP_GAP
    saddle = revolved([(P.JAW_R[0], P.SADDLE_Z0), (P.JAW_R[1], P.SADDLE_Z0), (P.JAW_R[1], zt), (P.JAW_R[0], zt)], 0, a1)
    zs = P.SADDLE_Z0 + 0.01
    j0 = P.JAW_DEG0
    jaw_in = revolved([(P.JAW_R[0], P.JAW_Z0), (flank_in(P.JAW_Z0) - g, P.JAW_Z0), (flank_in(P.Z_RT) - g, P.Z_RT),
                       (flank_in(P.Z_RT) - g, zs), (P.JAW_R[0], zs)], j0, a1)
    jaw_out = revolved([(flank_out(P.JAW_Z0) + g, P.JAW_Z0), (P.JAW_R[1], P.JAW_Z0), (P.JAW_R[1], zs),
                        (flank_out(P.Z_RT) + g, zs), (flank_out(P.Z_RT) + g, P.Z_RT)], j0, a1)
    s = saddle + jaw_in + jaw_out
    lo, hi = P.track_r(kind)
    slot_a0 = P.PAWL_ROOT_DEG - 0.5
    slot = poly_solid(sector(lo + P.SLOT_PAD, hi - P.SLOT_PAD, slot_a0, a1 - P.BRIDGE_DEG), P.SADDLE_Z0 - 1, zt + 1)
    s -= slot
    # the pawl: a straight strut from the root (in the saddle's near end) down to the tip
    rp = pawl_r(kind)
    (x0, y0, z0), (x1, y1, z1), tip_z = pawl_points(kind)
    L = hypot(hypot(x1 - x0, y1 - y0), z1 - z0)
    d = ((x1 - x0) / L, (y1 - y0) / L, (z1 - z0) / L)
    am = radians((P.PAWL_ROOT_DEG - 0.9 + P.PAWL_TIP_DEG - P.TIP_LEN_DEG / 2) / 2)
    er = (cos(am), sin(am), 0.0)
    L2 = L + 0.6                                              # runs on into the tip; its root end is in the bridge
    mid = (x0 + d[0] * L2 / 2, y0 + d[1] * L2 / 2, z0 + d[2] * L2 / 2)
    beam = Plane(origin=mid, x_dir=d, z_dir=er) * Box(L2, P.PAWL_T, P.PAWL_W)
    # the tip: its locking face is the radial plane at PAWL_TIP_DEG; its underside rises behind it
    at = P.PAWL_TIP_DEG
    tip = hexa(rp - P.PAWL_W / 2, rp + P.PAWL_W / 2, at, at - P.TIP_LEN_DEG, tip_z, tip_z + 0.3, tip_z + 1.3,
               tip_z + 1.4)
    ta0, ta1 = P.TAB["deg"]
    tab_z0 = tip_z + 1.1
    tab = poly_solid(sector(rp - P.TAB["w"] / 2, rp + P.TAB["w"] / 2, ta0, ta1), tab_z0, P.TAB["top"])
    if pawl:
        s += beam + tip + tab
    if kind == "max":
        s = mirror(s, Plane.XZ)
    # its name on the saddle's solid half, reading along the rail
    am = (P.STOP_DEG / 2) * (1 if kind == "min" else -1)
    rc = P.JAW_R[1] - 2.3 if kind == "min" else P.JAW_R[0] + 2.3
    s -= text_cut(kind.upper(), 1.7, rc * cos(radians(am)), rc * sin(radians(am)), zt, 0.35, am - 90)
    return s


def stop_rot(kind, us):
    """Rotation (deg) of a stop locked so that the arm stops the pointer on `us`."""
    return P.tooth_ang(kind, us) - (P.PAWL_TIP_DEG if kind == "min" else -P.PAWL_TIP_DEG)


def stop_at(i, kind, us, dz=STOP_LIFT):
    return Pos(P.XP[i], 0, dz) * Rot(0, 0, stop_rot(kind, us)) * stop_local(kind)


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
