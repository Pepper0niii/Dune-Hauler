"""Kelvin: the hull (world frame) and the deck (deck frame).

The hull is one open tray: floor, walls rising to the deck's leaning top, the testers' rests and guides, the battery
tunnel (open at the left face) with its catch, the TRX dock in the back-right corner, the three Kelvin seats with
their nut slots, servo windows. The deck is one plate that floats inside the walls on the three balls under it: one
sits in a cone, one in a V-groove aimed at the cone, one on a flat. Three M3 bolts through the balls hold it down.
"""
from functools import lru_cache
from math import cos, sin, radians, tan

from build123d import Pos, Rot, Sphere, fillet, Axis, Plane
from shapely import affinity
from shapely.geometry import Polygon as SPoly, box as sbox
from shapely.geometry.polygon import orient

import params as P
from cadlib import box, cyl, cone, poly_solid, rrect
from common import DECK, LOC, W, union, text_cut, face_text, poly_solid_h, sector, disc2, TRX_Z0
from dial import deck_module

ST, CT = sin(radians(P.TILT)), cos(radians(P.TILT))
X0, X1 = -P.X_SIDE, P.X_SIDE
Y0, Y1 = P.Y_FRONT, P.Y_BACK
BIG = 200.0


def outline(inset=0.0, front_extra=0.0):
    """World plan outline (shapely), inset from the outer face."""
    o = sbox(X0, Y0, X1, Y1)
    r = P.CORNER
    o = o.buffer(-r, join_style=1).buffer(r, 64)
    if inset:
        o = o.buffer(-inset, 64)
    if front_extra:
        o = o.difference(sbox(X0 - 1, Y0 - 1, X1 + 1, Y0 + inset + front_extra))
    return o


def inner_outline():
    o = outline(P.WALL)
    return o.difference(sbox(X0, Y0 - 1, X1, Y0 + P.FRONT_WALL))


def to_deck_poly(poly_w, z):
    """A world plan outline -> the deck frame at deck height z (the deck leans, so y shifts and stretches)."""
    return affinity.affine_transform(poly_w, [1, 0, 0, 1 / CT, 0, z * ST / CT])


def below_deck(z):
    """The half-space under the deck-frame plane z (as a big solid in the world)."""
    return DECK * box(-BIG, BIG, -BIG, BIG, -BIG, z)


def above_floor(z=0.0):
    return box(-BIG, BIG, -BIG, BIG, z, BIG)


# ===================================================================================================== HULL
def guides(i):
    """Deck frame: PCB rests and corner guides for module i, each reaching far down (cut at the floor later)."""
    L = LOC(i)
    out = []
    for (x0, x1, y0, y1) in P.POSTS:
        out.append(L * box(x0, x1, y0, y1, -25.0, -P.PCB_T))
    q, h, g = 0.25, 1.0, 1.2
    Wd, Lx = P.PCB_W, P.PCB_L
    locs = [(-q - g, -q, -q - g, 3.0), (-q - g, 3.5, -q - g, -q),
            (-q - g, -q, Wd - 3.5, Wd + q + g), (-q - g, 3.5, Wd + q, Wd + q + g),
            (Lx + q, Lx + q + g, Wd - 3.5, Wd + q + g), (Lx - 3.5, Lx + q + g, Wd + q, Wd + q + g),
            (Lx - 5.5, Lx - 4.4, -q - g, -q), (Lx - 2.1, Lx + q, -q - g, -q), (Lx + q, Lx + q + g, -q - g, 0.8)]
    for (x0, x1, y0, y1) in locs:
        out.append(L * box(x0, x1, y0, y1, -25.0, h))
    return out


def window_x(i):
    oy = P.OUT_ROWS_Y[1]
    xa, _ = W(i, 0, oy - P.PLUG_W / 2 - P.WIN_PAD)
    xb, _ = W(i, 0, oy + P.PLUG_W / 2 + P.WIN_PAD)
    return min(xa, xb), max(xa, xb)


WIN_Z = (P.OUT_PIN_Z[0] - P.PLUG_H / 2 - P.WIN_PAD, P.OUT_PIN_Z[2] + P.PLUG_H / 2 + P.WIN_PAD)


def nut_slot_deck(x, y, ang):
    """Deck frame: an M3 nut's slot at NUT_Z, open toward ang (deg): the nut slides in flats first."""
    rc = P.NUT_AF / 3 ** 0.5
    hexa = SPoly([(rc * cos(radians(a)), rc * sin(radians(a))) for a in range(0, 360, 60)])
    shp = hexa.union(sbox(0, -P.NUT_AF / 2, 9.0, P.NUT_AF / 2))
    shp = affinity.translate(affinity.rotate(shp, ang, origin=(0, 0)), x, y)
    s = poly_solid(shp, P.NUT_Z, P.NUT_Z + P.NUT_T)
    # a 45 degree roof over it, so no flat bridge prints in mid-air
    h = P.NUT_AF / 2
    roof = SPoly([(-h, 0), (h, 0), (0, h)])
    pl = Plane(origin=(x - rc * cos(radians(ang)), y - rc * sin(radians(ang)), P.NUT_Z + P.NUT_T - 0.01),
               x_dir=(-sin(radians(ang)), cos(radians(ang)), 0), z_dir=(cos(radians(ang)), sin(radians(ang)), 0))
    return s + pl * poly_solid(roof, 0, 9.0 + rc)


SEAT_OPEN = {"cone": 90.0, "vee": 90.0, "flat": -90.0}      # which way each nut slot opens


def seat(kind):
    """Deck frame: the Kelvin seat block for one ball, with its bolt hole and nut slot (cut at the floor later)."""
    x, y = P.KELVIN[kind]
    zc = P.BALL_ZC
    if kind == "flat":
        top = zc - P.BALL_R
        s = cyl(x, y, -25.0, top, 7.2)
    else:
        top = P.SEAT_TOP
        s = box(x - 4.0, x + 4.0, y - 4.0, y + 4.0, -25.0, top)
        apex = zc - P.BALL_R * 2 ** 0.5
        if kind == "cone":
            s -= cone(x, y, apex, top + 0.01, 0.0, 2 * (top + 0.01 - apex))
        else:                                                 # a 90 degree V along x (aimed at the cone)
            hw = top + 0.01 - apex
            v = SPoly([(-hw, top + 0.01), (hw, top + 0.01), (0, apex)])
            s -= Plane(origin=(x - 5, y, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * poly_solid(v, 0, 10)
    s -= cyl(x, y, P.NUT_Z - 3.0, top + 1, P.M3_HOLE)
    s -= nut_slot_deck(x, y, SEAT_OPEN[kind])
    return s


@lru_cache(None)
def hull():
    o = outline()
    body = poly_solid(o, 0.0, 40.0)
    inner = poly_solid(inner_outline(), P.FLOOR_T, 60.0)
    h = (body - inner) & below_deck(P.T)
    adds = []
    for i in range(2):
        adds += [DECK * g for g in guides(i)]
    for k in P.KELVIN:
        adds.append(DECK * seat(k))
    # the tunnel's front wall (up to just under the deck), the ledge round the walls under the deck's edge
    ty0, ty1 = P.TUN_Y
    tx0 = P.TRX_X[0]
    fw = box(X0 + 1, tx0 - 0.2, ty0 - P.TUN_FRONT_WALL, ty0, 0.5, 40.0)
    fw += box(tx0 - 1.8, tx0 - 0.2, P.TRX_Y[0] - 1.8, ty0, 0.5, 40.0)     # closes the dock off from the inside
    adds.append(fw & below_deck(P.Z_DU - P.BACKSTOP))
    ledge_in = to_deck_poly(inner_outline(), P.Z_DU)
    zl = P.Z_DU - P.BACKSTOP
    for (w, z0, z1) in ((1.4, zl - 0.5, zl), (0.9, zl - 1.0, zl - 0.5 + 0.01), (0.4, zl - 1.5, zl - 1.0 + 0.01)):
        ring_ = ledge_in.buffer(1.0, 32).difference(ledge_in.buffer(-w, 32))     # stepped: it prints without supports
        ring_ = ring_.difference(sbox(X0 - 5, Y0 - 5, X1 + 5, -12.0))          # none at the front: the testers pass
        ring_ = ring_.difference(sbox(P.DOCK_X0 - 1.0, 0.0, X1 + 5, Y1 + 5))      # nor by the dock: the plug passes
        adds.append(DECK * poly_solid_h(ring_, z0, z1))
    # the male TRX plug's cradle in the dock: a low wall on its left, a stop in front with a slot for its wires
    tx0, tx1 = P.TRX_X
    ty_0 = P.TRX_Y[0]
    adds.append(box(tx0 - 1.8, tx0 - 0.2, ty_0 - 1.8, ty_0 + 16.0, 0.5, TRX_Z0 + 5.0))
    adds.append(box(tx0 - 1.8, tx1 + 0.6, ty_0 - 1.8, ty_0 - 0.2, 0.5, TRX_Z0 + 8.0))
    h = h + (union(adds) & above_floor(0.5) & poly_solid(outline(0.01), -1, 60))
    cuts = []
    # servo windows (along the deck's -y, the way the plugs go in)
    for i in range(2):
        xa, xb = window_x(i)
        cuts.append(DECK * box(xa, xb, Y0 - 10, Y0 + P.FRONT_WALL + 4, WIN_Z[0], WIN_Z[1]))
    # the battery's mouth in the left face
    cuts.append(box(X0 - 1, X0 + P.WALL + 2, ty0, ty1, P.FLOOR_T, P.FLOOR_T + P.BATT_H + 1.2))
    cuts.append(box(X0 - 1, P.DOCK_X0 + 2, ty0, ty1, P.FLOOR_T, P.FLOOR_T + P.BATT_H + 1.2))
    # the dock: the corner is open to the top, the back and the right
    cuts.append(box(P.DOCK_X0, X1 + 1, P.DOCK_Y0, Y1 + 1, P.FLOOR_T, 60.0))
    # the male's wires through its front stop
    xm, zm = (tx0 + tx1) / 2, TRX_Z0 + P.TRX_H / 2
    cuts.append(box(xm - 2.8, xm + 2.8, ty_0 - 3, ty_0 + 0.1, zm - 2.8, zm + 2.8))
    # the battery catch: a tongue cut free in the tunnel's front wall, a bump on its tunnel side
    c = P.CATCH
    (cx0, cx1), (cz0, cz1) = c["x"], c["z"]
    sl = c["slot"]
    yb0, yb1 = ty0 - c["t"], ty0
    cuts.append(box(cx0 - sl, cx1, ty0 - P.TUN_FRONT_WALL - 1, ty0 + 0.01, cz1, cz1 + sl))
    cuts.append(box(cx0 - sl, cx1, ty0 - P.TUN_FRONT_WALL - 1, ty0 + 0.01, cz0 - sl, cz0))
    cuts.append(box(cx0 - sl, cx0, ty0 - P.TUN_FRONT_WALL - 1, ty0 + 0.01, cz0 - sl, cz1 + sl))
    cuts.append(box(cx0 - sl, cx1, ty0 - P.TUN_FRONT_WALL - 1, yb0, cz0, cz1))        # thinned to t
    # lettering: on the front under the windows, and under the hull
    for i in range(2):
        xa, xb = window_x(i)
        _, yf, zf = P.to_world(0, Y0, WIN_Z[0] - 2.4)
        cuts.append(face_text(P.MODULES[i], 3.0, ((xa + xb) / 2, Y0, 2.6 + P.FLOOR_T), (1, 0, 0), (0, -1, 0), 0.4))
    h = h - union(cuts)
    bump_x0, bump_x1 = c["bump"]
    rise = c["rise"]
    # the male plug's low cradle wall inside the dock (after the dock's cut)
    h = h + box(tx0 - 1.6, tx0 - 0.2, P.DOCK_Y0 - 0.5, ty_0 + 16.0, 0.5, TRX_Z0 + 4.0)
    yb = ty0 - 0.01
    bump = SPoly([(bump_x0, yb), (bump_x0 + 0.6, yb + rise + 0.41), (bump_x1 - 0.6, yb + rise + 0.41), (bump_x1, yb)])
    h = h + poly_solid(bump, cz0 + 1.0, cz1 - 1.0)
    return h


# ===================================================================================================== DECK
def deck_outline():
    """Deck frame: the plate's outline (the hull's inner outline seen at deck height, less the gap, less the dock)."""
    o = to_deck_poly(inner_outline(), (P.Z_DU + P.T) / 2).buffer(-P.DECK_GAP, 32)
    notch = sbox(P.DOCK_X0 - P.DECK_GAP, P.DOCK_Y0 - P.DECK_GAP, X1 + 5, Y1 + 10)
    o = o.difference(notch)
    return o


@lru_cache(None)
def deck():
    d = poly_solid_h(deck_outline(), P.Z_DU, P.T)
    adds, cuts = [], []
    for i in range(2):
        a, c = deck_module(i)
        adds += a
        cuts += c
    for k, (x, y) in P.KELVIN.items():
        ball = Pos(x, y, P.BALL_ZC) * Sphere(P.BALL_R)
        adds.append(ball & box(x - 5, x + 5, y - 5, y + 5, P.BALL_ZC - 5, P.Z_DU + 0.01))
        cuts.append(cyl(x, y, P.BALL_ZC - 5, P.T + 1, P.M3_HOLE))
        cuts.append(cone(x, y, P.T - (P.M3_CSK - P.M3_HOLE) / 2 - 0.05, P.T + 0.01, P.M3_HOLE - 0.1, P.M3_CSK + 0.1))
    d = d + union(adds)
    cuts.append(text_cut(P.NAME, 3.2, -8.0, 50.0, P.T, 0.5))
    cuts.append(text_cut("PUSH A STOP IN: IT CLICKS.  PUSH ITS TAB OUT: IT SLIDES.", 1.7, -8.0, 44.6, P.T, 0.35))
    d = d - union(cuts)
    return d
