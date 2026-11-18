"""Kelvin: the hull (world frame), the deck and the cover (deck frame).

The hull is one open tray: floor, walls rising to the deck's leaning top, the testers' rests and guides, the two
Kelvin seats at the back corners (a cone and a V-groove, each with a nut slot), the pocket in the front wall with its
dome (the flat), the battery compartment at the back with a notch in its front wall for the male TRX plug, servo
windows. The deck is one plate that sits on two balls (cone, V) at its back corners, bolted through, and on a tongue
at its front resting on the dome. The cover closes the compartment: a lip under the deck's back edge, two snaps at the
back.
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


SEAT_OPEN = {"cone": -90.0, "vee": -90.0}                   # the nut slots open toward the front


def seat(kind):
    """Deck frame: the Kelvin seat block for one ball, with its bolt hole and nut slot (cut at the floor later)."""
    x, y = P.KELVIN[kind]
    zc = P.BALL_ZC
    top = P.SEAT_TOP
    xo = P.X_SIDE - P.WALL + 0.1 if x > 0 else -(P.X_SIDE - P.WALL + 0.1)        # merged into the side wall
    s = box(min(x - 4.0, xo), max(x + 4.0, xo), y - 4.0, y + 4.0, -25.0, top)
    apex = zc - P.BALL_R * 2 ** 0.5
    if kind == "cone":
        s -= cone(x, y, apex, top + 0.01, 0.0, 2 * (top + 0.01 - apex))
    else:                                                     # a 90 degree V along x (aimed at the cone)
        hw = top + 0.01 - apex
        v = SPoly([(-hw, top + 0.01), (hw, top + 0.01), (0, apex)])
        s -= Plane(origin=(x - 5, y, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * poly_solid(v, 0, 10)
    s -= cyl(x, y, P.NUT_Z - 3.0, top + 1, P.M3_HOLE)
    s -= nut_slot_deck(x, y, SEAT_OPEN[kind])
    return s


FR = P.FRONT
FRONT_FLOOR = FR["top"] - FR["t"] - FR["dome_h"]             # the pocket's floor (deck frame)
FRONT_ROOF = FR["top"] + FR["roof_gap"]


def front_dome():
    """Deck frame: the dome on the pocket's floor that the deck's tongue rests on."""
    r, h = FR["dome_d"] / 2, FR["dome_h"]
    R = (r * r + h * h) / (2 * h)
    zt = FRONT_FLOOR + h
    return (Pos(0, FR["dome_y"], zt - R) * Rot(90, 0, 0) * Sphere(R)) & box(-r - 1, r + 1, FR["dome_y"] - r - 1, FR["dome_y"] + r + 1,
                                                          FRONT_FLOOR - 0.01, zt + 1)


def bay_wall_top():
    return P.Z_DU - P.COVER["lip_gap"] - P.COVER["lip_t"]


def ledge(z_top, y0, y1):
    """Deck frame: the stepped ledge round the walls under the deck's (or the cover's) edges, between y0 and y1."""
    ledge_in = to_deck_poly(inner_outline(), P.Z_DU)
    out = []
    for (w, z0, z1) in ((1.4, z_top - 0.5, z_top), (0.9, z_top - 1.0, z_top - 0.5 + 0.01),
                        (0.4, z_top - 1.5, z_top - 1.0 + 0.01)):          # stepped: it prints without supports
        ring_ = ledge_in.buffer(1.0, 32).difference(ledge_in.buffer(-w, 32)).intersection(sbox(X0 - 5, y0, X1 + 5, y1))
        out.append(poly_solid_h(ring_, z0, z1))
    return out


def snap_bump_z():
    zc = (P.Z_DU + P.T) / 2
    return zc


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
    # the battery compartment's front wall: the cover's lip rests on it, under the deck's back edge
    bw0, bw1 = P.BAY_WALL
    adds.append(box(X0 + 1, X1 - 1, bw0, bw1, 0.5, 40.0) & below_deck(bay_wall_top()))
    # the ledge: 0.3 mm under the deck's edges (it only meets the deck if pressed hard), flush under the cover's
    for g in ledge(P.Z_DU - P.BACKSTOP, -12.0, P.SEAM_Y) + ledge(P.Z_DU, P.SEAM_Y, Y1 + 10):
        adds.append(DECK * g)
    # the boss under the front pocket (its floor reaches behind the wall's face, under the dome)
    adds.append(DECK * box(-FR["w"] / 2 - 2.0, FR["w"] / 2 + 2.0, -32.0, FR["root"] + 0.3, -25.0, FRONT_FLOOR))
    # the male TRX plug's front stop (it pushes against it when the battery's plug goes on)
    tx0, tx1 = P.TRX_X
    ty_0 = P.TRX_Y[0]
    adds.append(box(tx0, tx1, ty_0 - 1.8, ty_0 - 0.2, 0.5, TRX_Z0 + 7.0))
    h = h + (union(adds) & above_floor(0.5) & poly_solid(outline(0.01), -1, 60))
    cuts = []
    # servo windows (along the deck's -y, the way the plugs go in)
    for i in range(2):
        xa, xb = window_x(i)
        cuts.append(DECK * box(xa, xb, Y0 - 10, Y0 + P.FRONT_WALL + 4, WIN_Z[0], WIN_Z[1]))
    # the pocket in the front wall for the deck's tongue
    cuts.append(DECK * box(-FR["w"] / 2 - FR["side"], FR["w"] / 2 + FR["side"], FR["tip"] - FR["end"], FR["root"] + 0.3,
                           FRONT_FLOOR, FRONT_ROOF))
    # the notch in the compartment's front wall for the male plug, and the slot for its wires in its front stop
    cuts.append(box(tx0 - 0.3, tx1 + 0.3, bw0 - 1, bw1 + 1, P.FLOOR_T, 60.0))
    xm, zm = (tx0 + tx1) / 2, TRX_Z0 + P.TRX_H / 2
    cuts.append(box(xm - 2.8, xm + 2.8, ty_0 - 3, ty_0 + 0.1, zm - 2.8, 60.0))
    # the thumb notch in the back wall (lift the cover there) and the grooves the cover's snaps click into
    yb = P.BAY_Y[1]
    _, _, zcov = P.to_world(0, yb, P.Z_DU)
    cuts.append(Pos(0, yb - 2.5, zcov - 1.5 + P.COVER["thumb_w"] / 2) * Rot(-90, 0, 0) *
                cyl(0, 0, 0, P.WALL + 4, P.COVER["thumb_w"]))
    c = P.COVER
    zc = snap_bump_z()
    for sx in (1, -1):
        xa, xb = sx * (c["snap_x"][0] + 0.3 - 0.5), sx * (c["snap_x"][0] + 0.3 + c["bump_x"] + 0.5)
        yd = to_deck_poly(sbox(-1, yb - 0.001, 1, yb), zc).bounds[3]
        cuts.append(DECK * box(min(xa, xb), max(xa, xb), yd - 0.3, yd + c["groove"], zc - 0.65, zc + 0.65))
    # lettering on the front, under the windows
    for i in range(2):
        xa, xb = window_x(i)
        cuts.append(face_text(P.MODULES[i], 3.0, ((xa + xb) / 2, Y0, 2.6 + P.FLOOR_T), (1, 0, 0), (0, -1, 0), 0.4))
    h = h - union(cuts)
    h = h + DECK * front_dome()
    return h


# ===================================================================================================== DECK
def top_outline():
    """Deck frame: the hull's inner outline seen at the top's mid-height, less the gap all round."""
    return to_deck_poly(inner_outline(), (P.Z_DU + P.T) / 2).buffer(-P.DECK_GAP, 32)


def deck_outline():
    return top_outline().intersection(sbox(X0 - 5, Y0 - 5, X1 + 5, P.SEAM_Y - P.DECK_GAP / 2))


def cover_outline():
    return top_outline().intersection(sbox(X0 - 5, P.SEAM_Y + P.DECK_GAP / 2, X1 + 5, Y1 + 10))


def front_tongue():
    """Deck frame: the tongue under the deck's front edge that rests on the dome in the front wall."""
    z0, z1 = FR["top"] - FR["t"], FR["top"]
    w = FR["w"] / 2
    edge = deck_outline().bounds[1]
    return box(-w, w, FR["tip"], FR["root"], z0, z1) + box(-w, w, edge + 0.01, FR["root"], z1 - 0.01, P.Z_DU + 0.01)


@lru_cache(None)
def deck():
    d = poly_solid_h(deck_outline(), P.Z_DU, P.T)
    adds, cuts = [front_tongue()], []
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
    d = d - union(cuts)
    return d


# ===================================================================================================== COVER
def snap_parts():
    """Deck frame: (cuts, adds) for the cover's two snaps: a strip along the back edge cut free on its front side and
    its free end, with a bump on its back face that clicks into the groove in the back wall."""
    c = P.COVER
    yb = cover_outline().bounds[3]
    zc = snap_bump_z()
    xa, xb = c["snap_x"]
    w, sl, bp = c["snap_w"], c["slot"], c["bump"]
    cuts, adds = [], []
    for sx in (1, -1):
        def bx(x0, x1, y0, y1, z0, z1):
            return box(min(sx * x0, sx * x1), max(sx * x0, sx * x1), y0, y1, z0, z1)
        cuts.append(bx(xa - sl, xb, yb - w - sl, yb - w, P.Z_DU - 1, P.T + 1))        # along its front side
        cuts.append(bx(xa - sl, xa, yb - w - sl, yb + 1, P.Z_DU - 1, P.T + 1))         # at its free end
        prof = SPoly([(0, zc - 0.2 - bp - 0.05), (bp, zc - 0.2), (bp, zc + 0.2), (0, zc + 0.2 + bp + 0.05)])
        x0 = xa + 0.3
        pl = Plane(origin=(min(sx * x0, sx * (x0 + c["bump_x"])), yb - 0.01, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
        adds.append(pl * poly_solid(prof, 0, c["bump_x"]))
    return cuts, adds


@lru_cache(None)
def cover(bumps=True):
    c = P.COVER
    cv = poly_solid_h(cover_outline(), P.Z_DU, P.T)
    y_front = cover_outline().bounds[1]
    zt = P.Z_DU - c["lip_gap"]
    lx = c["lip_x"]
    lip = box(-lx, lx, y_front - c["lip_reach"], y_front + 0.75, zt - c["lip_t"], zt)
    lip += box(-lx, lx, y_front, y_front + 0.75, zt - 0.01, P.Z_DU + 0.01)
    cuts, adds = snap_parts()
    cv = cv + lip
    if bumps:
        cv = cv + union(adds)
    cuts.append(text_cut(P.NAME, 3.2, 0.0, 55.0, P.T, 0.5))
    cuts.append(text_cut("PRESS A STOP DOWN TO SLIDE IT.  LET GO: IT LOCKS.", 1.7, 0.0, 49.4, P.T, 0.35))
    cuts.append(text_cut("POWER: LIFT THE COVER AND UNPLUG", 1.5, 0.0, 44.6, P.T, 0.3))
    cv = cv - union(cuts)
    return cv
