"""Chrono: the CASE (a tray: testers, wires, battery bay), the BRIDGE (the top over the dials: the two wells with
their floors, bearings, latches and Select keys; 4 M3 bolts) and the HATCH (slides in grooves over the battery).
One frame for everything: z = 0 on the PCBs' top, the table at Z_BOT."""
from functools import lru_cache
from math import cos, sin, radians, degrees

from build123d import Pos, Rot, Plane
from shapely import affinity
from shapely.geometry import Polygon as SPoly, box as sbox
from shapely.ops import unary_union

import params as P
from cadlib import box, cyl, cone, poly_solid
from common import LOC, W, union, text_cut, face_text, poly_solid_h, sector, disc2, ring, sel_xy, led_xy, TRX_Z0
import dial as D

X0, X1 = -P.X_SIDE, P.X_SIDE
Y0, Y1 = P.Y_FRONT, P.Y_BACK
IX = X1 - P.WALL                                            # the side walls' inner faces
ZF = P.Z_BOT + P.FLOOR_T                                    # the case floor's top


def outline(inset=0.0):
    o = sbox(X0, Y0, X1, Y1).buffer(-P.CORNER, join_style=1).buffer(P.CORNER, 64)
    return o.buffer(-inset, 64) if inset else o


def inner_outline():
    return outline(P.WALL).difference(sbox(X0, Y0 - 1, X1, Y0 + P.FRONT_WALL))


def nut_slot(x, y, ang, z=P.NUT_Z):
    """An M3 nut's slot, open toward ang (deg), with a 45 degree roof (no flat bridge to print)."""
    rc = P.NUT_AF / 3 ** 0.5
    hexa = SPoly([(rc * cos(radians(a)), rc * sin(radians(a))) for a in range(0, 360, 60)])
    shp = affinity.translate(affinity.rotate(hexa.union(sbox(0, -P.NUT_AF / 2, 9.0, P.NUT_AF / 2)), ang,
                                             origin=(0, 0)), x, y)
    s = poly_solid(shp, z, z + P.NUT_T)
    h = P.NUT_AF / 2
    pl = Plane(origin=(x - rc * cos(radians(ang)), y - rc * sin(radians(ang)), z + P.NUT_T - 0.01),
               x_dir=(-sin(radians(ang)), cos(radians(ang)), 0), z_dir=(cos(radians(ang)), sin(radians(ang)), 0))
    return s + pl * poly_solid(SPoly([(-h, 0), (h, 0), (0, h)]), 0, 9.0 + rc)


def guides(i):
    """PCB rests and corner guides (from the case floor; v8's, with the gap for B's power wires)."""
    L = LOC(i)
    out = [L * box(x0, x1, y0, y1, ZF - 0.1, -P.PCB_T) for (x0, x1, y0, y1) in P.POSTS]
    q, h, g = 0.25, 1.0, 1.2
    Wd, Lx = P.PCB_W, P.PCB_L
    for (x0, x1, y0, y1) in [(-q - g, -q, -q - g, 3.0), (-q - g, 3.5, -q - g, -q), (-q - g, -q, Wd - 3.5, Wd + q + g),
                             (-q - g, 3.5, Wd + q, Wd + q + g), (Lx + q, Lx + q + g, Wd - 3.5, Wd + q + g),
                             (Lx - 3.5, Lx + q + g, Wd + q, Wd + q + g), (Lx - 5.5, Lx - 4.4, -q - g, -q),
                             (Lx - 2.1, Lx + q, -q - g, -q), (Lx + q, Lx + q + g, -q - g, 0.8)]:
        out.append(L * box(x0, x1, y0, y1, ZF - 0.1, h))
    return out


def window_x(i):
    oy = P.OUT_ROWS_Y[1]
    xa, _ = W(i, 0, oy - P.PLUG_W / 2 - P.WIN_PAD)
    xb, _ = W(i, 0, oy + P.PLUG_W / 2 + P.WIN_PAD)
    return min(xa, xb), max(xa, xb)


WIN_Z = (P.OUT_PIN_Z[0] - P.PLUG_H / 2 - P.WIN_PAD, P.OUT_PIN_Z[2] + P.PLUG_H / 2 + P.WIN_PAD)


# ======================================================================================================== CASE
@lru_cache(None)
def case():
    c = poly_solid(outline(), P.Z_BOT, P.T) - poly_solid(inner_outline(), ZF, P.T + 1)
    adds = []
    for i in range(2):
        adds += guides(i)
    for (x, y) in P.BOLTS:                                   # bosses for the bridge's bolts, nuts in side slots
        b = cyl(x, y, ZF - 0.1, P.Z_DU, 8.0)
        b -= cyl(x, y, P.NUT_Z - 3, P.Z_DU + 1, P.M3_HOLE)
        b -= nut_slot(x, y, 90.0 if y < 0 else -90.0)
        adds.append(b)
    by0, by1 = P.BAY_WALL
    adds.append(box(X0 + 1, X1 - 1, by0, by1, ZF - 0.1, P.Z_DU - 0.3))       # the bay's front wall
    tx0, tx1 = P.TRX_X
    ty0 = P.TRX_Y[0]
    adds.append(box(tx0 - 1.0, tx1 + 1.0, ty0 - 2.0, ty0 - 0.3, ZF - 0.1, TRX_Z0 + 6.0))   # the male plug's stop
    adds.append(box(P.PACK_X[0] - 1.6, P.PACK_X[0] - 0.4, P.BAY_Y[0] + 1, P.BAY_Y[1] - 1, ZF - 0.1, ZF + 3.0))  # pack stop
    c = c + (union(adds) & poly_solid(outline(0.01), P.Z_BOT - 1, P.T + 1))
    cuts = []
    xm, zm = (tx0 + tx1) / 2, TRX_Z0 + P.TRX_H / 2
    cuts.append(box(tx0 - 0.6, tx1 + 0.6, by0 - 1, by1 + 1, TRX_Z0 - 0.3, TRX_Z0 + P.TRX_H + 0.6))   # through the wall
    cuts.append(box(xm - 2.8, xm + 2.8, ty0 - 3, ty0, zm - 2.8, zm + 2.8))                  # its wires
    for i in range(2):                                     # servo windows in a pocket: the plugs' ends stick out
        xa, xb = window_x(i)
        cuts.append(box(xa - 2.5, xb + 2.5, Y0 - 1, Y0 + P.FRONT_WALL + 0.01, ZF, WIN_Z[1] + 1.2))
        cuts.append(face_text(P.MODULES[i], 3.2, ((xa + xb) / 2, Y0, WIN_Z[1] + 4.2), (1, 0, 0), (0, -1, 0), 0.4))
    hz0, hz1 = P.HATCH["groove_z"]
    for s in (-1, 1):                                       # the hatch's grooves, open at the back
        xa, xb = sorted((s * (IX - 0.01), s * (IX + P.HATCH["groove_d"])))
        cuts.append(box(xa, xb, P.SPLIT_Y - 0.5, Y1 + 1, hz0, hz1))
    cuts.append(box(-IX, IX, Y1 - P.WALL - P.CORNER, Y1 + 1, P.Z_DU, P.T + 1))   # the back wall under the hatch
    v = SPoly([(-0.1, P.Z_DU + 0.01), (0.8, P.Z_DU - P.HATCH["bump"]), (1.6, P.Z_DU - P.HATCH["bump"]),
               (2.5, P.Z_DU + 0.01)])                       # the hatch's detent notch in the back wall's top
    cuts.append(Plane(origin=(-4, Y1 - P.WALL + 0.0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * poly_solid(v, 0, 8))
    return c - union(cuts)


# ====================================================================================================== BRIDGE
def bridge_outline():
    return inner_outline().buffer(-P.DECK_GAP, 32).intersection(sbox(X0, Y0, X1, P.SPLIT_Y - P.DECK_GAP / 2))


def scale_cuts(i):
    """The bezel round the well: a tick every 10 us, longer every 50 and 100, longest at 1000, 1500, 2000."""
    px = P.XP[i]
    r0 = P.WELL_R + P.WELL_WALL + 0.5
    cuts = []
    for us in range(1000, 2001, P.STEP_US):
        a = P.ang_of_us(us)
        r1 = r0 + (2.6 if us % 500 == 0 else 1.9 if us % 100 == 0 else 1.3 if us % 50 == 0 else 0.8)
        w = 0.4 if us % 100 == 0 else 0.25
        cuts.append(Pos(px, 0, P.T - 0.35) * Rot(0, 0, a) * box(r0, r1, -w / 2, w / 2, 0, 1))
    cuts.append(text_cut("1500", 2.2, px, r0 + 4.4, P.T, 0.4))
    for k, lab in (("min", "MIN"), ("max", "MAX")):
        a = radians(P.LATCH[k]["ang"])
        cuts.append(text_cut(lab, 2.0, px + (r0 + 2.6) * cos(a), (r0 + 2.6) * sin(a), P.T, 0.35))
    cuts.append(text_cut(P.MODULES[i], 4.5, px - 23.5, 23.5, P.T, 0.5))
    return cuts


def well(i):
    """(adds, cuts) for dial i: the well, its floor and everything on it."""
    px = P.XP[i]
    add, cut = [], []
    Fp = P.F - P.FLOOR_P
    add.append(ring(px, 0, Fp, P.T, 2 * (P.WELL_R + P.WELL_WALL), 2 * P.WELL_R - 0.02))
    add.append(cyl(px, 0, Fp, P.F, 2 * P.WELL_R))
    add.append(ring(px, 0, P.Z_ANN, Fp + 0.01, 21.0, P.BEARING_D - 0.1))           # the bearing's boss
    add.append(ring(px, 0, P.F - 0.01, P.F + 0.3, 19.2, P.BEARING_D + 0.4))        # the knob's thrust ring
    cut.append(cyl(px, 0, P.Z_ANN - 1, P.F + 2, P.BEARING_D))
    cut.append(cone(px, 0, P.Z_ANN - 0.01, P.Z_ANN + 0.5, P.BEARING_D + 1.0, P.BEARING_D))
    for (ac, aw) in P.LUGS:
        a = ac + (P.INSERT_ANG - 90.0)
        wd = aw + 2 * degrees(0.3 / P.LUG_R)
        cut.append(poly_solid(sector(0, P.LUG_R + 0.3, a - wd / 2, a + wd / 2, px, 0), P.Z_ANN - 1, P.F + 1))
    # the rib the inner rim turns on (broken where the MIN latch is)
    rib = sector(P.RIB[0], P.RIB[1], 0, 360, px, 0).difference(
        affinity.translate(D.latch_zone("min").buffer(0.6), px, 0))
    add.append(poly_solid_h(rib, P.F - 0.01, P.F + 2.0))
    for k, (lx, ly) in enumerate(led_xy(i)):
        cut.append(cyl(lx, ly, Fp - 1, P.F + 1, 2.6))
        cut.append(cone(lx, ly, P.F - 0.4, P.F + 0.01, 2.6, 3.4))
    # the Select key: an arc of the floor, its post standing up in the well
    tng, (sx, sy), _ = D.sel_tongue(i)
    tng = affinity.translate(tng, px, 0)
    sx += px
    slot = tng.buffer(0.7).difference(tng)
    cut.append(poly_solid_h(slot.difference(affinity.translate(_root_cap(i), px, 0)), Fp - 1, P.F + 1))
    thin = tng.difference(disc2(sx, sy, 1.45)).difference(affinity.translate(_root_cap(i).buffer(1.0), px, 0))
    cut.append(poly_solid_h(thin, Fp - 1, P.F - P.SEL_T))
    add.append(cyl(sx, sy, P.BTN_TOP + P.SEL_GAP, P.F - P.SEL_T + 0.01, 3.0))
    add.append(cyl(sx, sy, P.F - 0.01, P.SEL_POST_TOP, 3.2))
    add.append(Pos(sx, sy, P.SEL_POST_TOP - 0.01) * cone(0, 0, 0, 0.4, 3.2, 2.4))
    for (bx, by, dd) in P.PILLARS:                        # hold the PCB down, 0.3 mm over it
        x, y = W(i, bx, by)
        add.append(cyl(x, y, 0.3, Fp + 0.01, dd))
    # the latches: a notch in the well's wall and the skin for the MAX one, then both latches
    zone = affinity.translate(D.latch_zone("max").buffer(0.4), px, 0)
    cut.append(poly_solid_h(zone, P.F + 0.01, P.T + 1))
    cut += scale_cuts(i)
    return add, cut


def _root_cap(i):
    """Where the Select arc joins the floor (kept solid)."""
    tng, (sx, sy), a_root = D.sel_tongue(i)
    r = (sx ** 2 + sy ** 2) ** 0.5
    return sector(r - P.SEL_W / 2 - 1.0, r + P.SEL_W / 2 + 1.0, a_root - 0.5, a_root + 6.0)


@lru_cache(None)
def bridge(heads=True):
    """The bridge, with its latches' heads (heads=False: without them, to check the balance going in)."""
    b = poly_solid_h(bridge_outline(), P.Z_DU, P.T)
    b -= union(cyl(px, 0, P.Z_DU - 1, P.T + 1, 2 * P.WELL_R) for px in P.XP)    # the wells open through the skin
    adds, cuts = [], []
    for i in range(2):
        a, c = well(i)
        adds += a
        cuts += c
    b = b + union(adds)
    for (x, y) in P.BOLTS:
        cuts.append(cyl(x, y, P.Z_DU - 1, P.T + 1, P.M3_HOLE))
        cuts.append(cone(x, y, P.T - (P.M3_CSK - P.M3_HOLE) / 2 - 0.05, P.T + 0.01, P.M3_HOLE - 0.1, P.M3_CSK + 0.1))
    b = b - union(cuts)
    b = b + union(Pos(P.XP[i], 0, 0) * D.latch_springs(k) for i in range(2) for k in ("min", "max"))
    if heads:
        b = b + union(Pos(P.XP[i], 0, 0) * D.latch_head(k) for i in range(2) for k in ("min", "max"))
    return b


# ======================================================================================================= HATCH
@lru_cache(None)
def hatch(bump=True):
    """Slides in over the battery from the back, in grooves in the case's side walls; a sprung finger clicks it shut."""
    xi = IX - P.DECK_GAP
    y0 = P.SPLIT_Y + P.DECK_GAP / 2
    h = poly_solid(sbox(-xi, y0, xi, Y1 + 1).intersection(outline(P.DECK_GAP)), P.Z_DU, P.T)
    hz0, hz1 = P.HATCH["groove_z"]
    for s in (-1, 1):
        xa, xb = sorted((s * (xi - 0.01), s * (IX + P.HATCH["groove_d"] - 0.25)))
        tong = sbox(xa, y0, xb, Y1 + 1).intersection(outline(P.DECK_GAP))
        h += poly_solid(tong, hz0 + 0.15, hz1 - 0.15)
    fl, fw, ft = P.HATCH["finger"]                          # the detent finger at the back edge
    for s in (-1, 1):
        h -= box(s * fw / 2 - 0.4, s * fw / 2 + 0.4, Y1 - fl, Y1 + 1, P.Z_DU - 1, P.T + 1)
    h -= box(-fw / 2 + 0.4, fw / 2 - 0.4, Y1 - fl + 1.5, Y1 + 1, P.Z_DU - 1, P.T - ft)
    bz = P.HATCH["bump"] - 0.15                             # the bump under the finger's tip (it sits in the notch)
    zt = P.T - ft + 0.01
    bump = SPoly([(-0.1 + 0.15, P.Z_DU), (0.8 + 0.1, P.Z_DU - bz), (1.6 - 0.1, P.Z_DU - bz), (2.5 - 0.15, P.Z_DU),
                  (2.5 - 0.15, zt), (-0.1 + 0.15, zt)])
    if bump:
        h += Plane(origin=(-2.0, Y1 - P.WALL, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * poly_solid(bump, 0, 4.0)
    h -= box(-9, 9, Y1 - 1.6, Y1 + 1, P.T - 0.9, P.T + 1)       # a grip for a fingernail
    h -= text_cut(P.NAME, 3.4, 0, 52.0, P.T, 0.5)
    h -= text_cut(f"CHRONO  {P.VERSION}", 2.4, 0, 46.0, P.T, 0.4)
    return h
