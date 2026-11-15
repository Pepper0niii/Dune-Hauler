"""Clamp Duo: a box for two CCPM servo testers, each knob with two adjustable hard stops.

    python cad/clamp_duo.py          builds every part, writes print_kit/*.stl and out/ (assembled parts for the checks,
                                     the renders and the viewer)

How the stop works (one module):
    knob -> knob gear K -> idler I -> pot gear P (on the tester's own knob, through an Oldham coupling) -> rack shuttle.
    A fin on the shuttle rises into the slider lane. The two sliders (MIN, MAX) lock into fine teeth in the lane's
    ceiling; the fin cannot pass them, so the knob cannot turn past them. Press a slider down to release it, slide,
    let go: it clicks into the next tooth (one click = STEP_US). The fin is also the pointer on the scale.
All numbers are in params.py.
"""
import json
import sys
from math import cos, sin, radians, pi, atan2, degrees
from pathlib import Path

from build123d import (Align, Axis, Box, Cylinder, Cone, Plane, Polygon, Pos, Rot, RectangleRounded, Text, Circle,
                       extrude, mirror, export_stl, Compound, Location, Rectangle, Sketch, Solid)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import params as P  # noqa: E402
import gears as G  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
KIT = ROOT / "print_kit"
MIN = (Align.MIN, Align.MIN, Align.MIN)
CEN = (Align.CENTER, Align.CENTER, Align.MIN)


# ------------------------------------------------------------------------------------------------------- helpers
def box(x0, x1, y0, y1, z0, z1):
    return Pos(x0, y0, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=MIN)


def cyl(x, y, z0, z1, d):
    return Pos(x, y, z0) * Cylinder(d / 2, z1 - z0, align=CEN)


def cone(x, y, z0, z1, d0, d1):
    return Pos(x, y, z0) * Cone(d0 / 2, d1 / 2, z1 - z0, align=CEN)


def poly_solid(shp, z0, z1):
    """shapely polygon (no holes) -> prism."""
    from shapely.geometry.polygon import orient
    pts = list(orient(shp, 1.0).exterior.coords)[:-1]          # counter-clockwise: the face points +z
    face = Polygon(*pts, align=None)
    s = Pos(0, 0, z0) * extrude(face, z1 - z0, dir=(0, 0, 1))
    bb = s.bounding_box()
    assert abs(bb.min.Z - z0) < 1e-6 and abs(bb.max.Z - z1) < 1e-6, (bb.min.Z, bb.max.Z, z0, z1)
    return s


def rrect(x0, x1, y0, y1, z0, z1, r):
    sk = RectangleRounded(x1 - x0, y1 - y0, r)
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, z0) * extrude(sk, z1 - z0)


def text_cut(s, size, x, y, z_top, depth=0.6, rot=0.0, align=(Align.CENTER, Align.CENTER)):
    """Lettering to subtract from a face that faces +z at z_top."""
    t = Text(s, size, font_path=P.FONT, align=align)
    t = extrude(t, depth + 0.5)
    return Pos(x, y, z_top - depth) * Rot(0, 0, rot) * t


def _face_text(s, size, origin, right, normal, depth):
    """Lettering on a vertical face: `right` = reading direction, `normal` = outward. Cut depth into the face."""
    t = extrude(Text(s, size, font_path=P.FONT, align=(Align.CENTER, Align.CENTER)), depth + 0.5)
    o = tuple(origin[k] - normal[k] * depth for k in range(3))
    return Plane(origin=o, x_dir=right, z_dir=normal) * t


def text_on_xface(s, size, x_face, y, z, outward, depth=0.6):
    """Lettering cut into an end face (outward = +1: right end, -1: left end), readable from outside."""
    if outward > 0:
        return _face_text(s, size, (x_face, y, z), (0, 1, 0), (1, 0, 0), depth)
    return _face_text(s, size, (x_face, y, z), (0, -1, 0), (-1, 0, 0), depth)


def text_on_front(s, size, x, z, y_face=0.0, depth=0.6):
    """Lettering cut into the front face (normal -y), readable from the front."""
    return _face_text(s, size, (x, y_face, z), (1, 0, 0), (0, -1, 0), depth)


def mod(i, x, y):
    return x, y + P.MOD_Y[i]


def outline(z0, z1, inset=0.0):
    return rrect(P.BOX_X[0] + inset, P.BOX_X[1] - inset, P.BOX_Y[0] + inset, P.BOX_Y[1] - inset, z0, z1,
                 max(0.5, P.CORNER - inset))


# ------------------------------------------------------------------------------------------------- gear outlines
GP = G.gear_outline(P.M, P.Z_POT)
GI = G.gear_outline(P.M, P.Z_IDLER)
GK = G.gear_outline(P.M, P.Z_KNOB)
P0 = G.place(GP, P.POT_XY, 90.0)                     # pot gear at 1500 us: a tooth points at the rack
PH_I, _ = G.best_phase(P0, GI, P.IDLER_XY, P.Z_IDLER)
PH_K, _ = G.best_phase(G.place(GI, P.IDLER_XY, PH_I), GK, P.KNOB_XY, P.Z_KNOB)
RACK2D = G.rack_outline(P.M, -P.RACK_LEN / 2, P.RACK_LEN / 2, P.RACK_BACK_Y - P.RACK_PITCH_Y)


def angles(us):
    """Gear angles (deg, about +z) and rack shift for a pulse width: knob clockwise = longer pulse = fin to the right."""
    dx = (us - 1500.0) / P.US_PER_MM
    a = -degrees(dx / P.R_POT)                       # pot (and knob) angle
    return dict(pot=a, idler=-a * P.Z_POT / P.Z_IDLER, knob=a, dx=dx)


# ======================================================================================================== BOARD
def board(i):
    """The tester as simple solids (for checks and pictures), sleeve and foam removed."""
    parts = {}
    def M(x, y):
        return mod(i, x, y)
    parts["pcb"] = box(0, P.PCB_L, 0, P.PCB_W, -P.PCB_T, 0).moved(Location((0, P.MOD_Y[i], 0)))
    px, py = M(*P.POT_XY)
    parts["pot"] = box(px - 5.5, px + 4.5, py - 5.5, py + 5.5, 0, 6.8)
    parts["knob0"] = cyl(px, py, 7.2, P.KNOB0_TOP, P.KNOB0_D)
    bx, by = M(*P.BTN_XY)
    parts["button"] = box(bx - 3, bx + 3, by - 3, by + 3, 0, P.BTN_BODY_H) + cyl(bx, by, 0, P.BTN_TOP, P.BTN_CAP_D)
    leds = None
    for (lx, ly) in P.LED_XY:
        x, y = M(lx, ly)
        s = cyl(x, y, 1.0, 1.8, 3.8) + cyl(x, y, 1.0, P.LED_TOP - 1.5, P.LED_D) + Pos(x, y, P.LED_TOP - 1.5) * \
            Cone(P.LED_D / 2, 0.6, 1.5, align=CEN)
        leds = s if leds is None else leds + s
    parts["leds"] = leds
    # output header: plastic block + three stacked rows of right-angle pins
    oy = [M(0, yy)[1] for yy in P.OUT_ROWS_Y]
    hdr = box(0.2, 2.7, oy[0] - 1.27, oy[2] + 1.27, 0, P.OUT_PIN_Z[2] + 1.4)
    for k, z in enumerate(P.OUT_PIN_Z):
        for y in oy:
            hdr += box(P.OUT_TIP_X, P.OUT_PAD_X[k] + 0.32, y - 0.32, y + 0.32, z - 0.32, z + 0.32)
            hdr += box(P.OUT_PAD_X[k] - 0.32, P.OUT_PAD_X[k] + 0.32, y - 0.32, y + 0.32, 0, z + 0.32)
    parts["out_header"] = hdr
    iy = [M(0, yy)[1] for yy in P.IN_ROWS_Y]
    hin = box(P.IN_BODY_X[0], P.IN_BODY_X[1], iy[0] - 1.27, iy[2] + 1.27, P.IN_PIN_Z - 1.25, P.IN_PIN_Z + 1.25)
    for y in iy:
        hin += box(P.IN_PAD_X - 0.32, P.IN_TIP_X, y - 0.32, y + 0.32, P.IN_PIN_Z - 0.32, P.IN_PIN_Z + 0.32)
    parts["in_header"] = hin
    return parts


def plugs(i):
    """Servo plugs pushed fully home: 3 on the output, 1 on the input (for the window check)."""
    oy = P.MOD_Y[i] + P.OUT_ROWS_Y[1]
    s = None
    for z in P.OUT_PIN_Z:
        b = box(0.2 - P.PLUG_L, 0.2, oy - P.PLUG_W / 2, oy + P.PLUG_W / 2, z - P.PLUG_H / 2 + 0.02, z + P.PLUG_H / 2 - 0.02)
        s = b if s is None else s + b
    iy = P.MOD_Y[i] + P.IN_ROWS_Y[1]
    s_in = box(P.IN_BODY_X[1], P.IN_BODY_X[1] + P.PLUG_L, iy - P.PLUG_W / 2, iy + P.PLUG_W / 2,
               P.IN_PIN_Z - P.PLUG_H / 2, P.IN_PIN_Z + P.PLUG_H / 2)
    return s, s_in


# =========================================================================================================== TRAY
OUT_BAY_HALF, IN_BAY_HALF = 10.0, 9.0
OUT_BAY_FACE = P.OUT_TIP_X - 0.4                 # the bay's back wall face (pins end 0.4 inside it)
IN_BAY_FACE = P.IN_TIP_X + 0.4
OUT_WIN = (P.OUT_PIN_Z[0] - P.PLUG_H / 2 - 0.7, P.OUT_PIN_Z[2] + P.PLUG_H / 2 + 0.7, 5.0)     # z0, z1, half width
IN_WIN = (P.IN_PIN_Z - P.PLUG_H / 2 - 0.7, P.IN_PIN_Z + P.PLUG_H / 2 + 0.7, 5.0)
POSTS = [(0.2, 3.5, 0.2, 1.2), (23.5, 26.5, 0.2, 1.8), (0.2, 3.2, 24.3, 27.3), (28.1, 31.1, 24.8, 27.3)]


def tray():
    z0, z1 = P.Z_BOTTOM, P.Z_DECK_BOT
    t = outline(z0, z1) - outline(P.Z_FLOOR_TOP, z1 + 1, P.WALL)
    for i in range(2):
        ym = P.MOD_Y[i]
        oc, ic = ym + P.OUT_ROWS_Y[1], ym + P.IN_ROWS_Y[1]
        # bays: notches in the end walls, a back wall with the plug window, side walls
        t -= box(P.BOX_X[0] - 1, OUT_BAY_FACE, oc - OUT_BAY_HALF, oc + OUT_BAY_HALF, P.Z_FLOOR_TOP, z1 + 1)
        t += box(OUT_BAY_FACE, -1.2, oc - OUT_BAY_HALF - P.WALL, oc + OUT_BAY_HALF + P.WALL, P.Z_FLOOR_TOP, z1)
        for y0 in (oc - OUT_BAY_HALF - P.WALL, oc + OUT_BAY_HALF):
            t += box(P.BOX_X[0] + 1, OUT_BAY_FACE, y0, y0 + P.WALL, P.Z_FLOOR_TOP, z1)
        t -= box(OUT_BAY_FACE - 1, 0.5, oc - OUT_WIN[2], oc + OUT_WIN[2], OUT_WIN[0], OUT_WIN[1])
        t -= box(IN_BAY_FACE, P.BOX_X[1] + 1, ic - IN_BAY_HALF, ic + IN_BAY_HALF, P.Z_FLOOR_TOP, z1 + 1)
        t += box(P.IN_BODY_X[1] + 0.4, IN_BAY_FACE, ic - IN_BAY_HALF - P.WALL, ic + IN_BAY_HALF + P.WALL, P.Z_FLOOR_TOP, z1)
        for y0 in (ic - IN_BAY_HALF - P.WALL, ic + IN_BAY_HALF):
            t += box(IN_BAY_FACE, P.BOX_X[1] - 1, y0, y0 + P.WALL, P.Z_FLOOR_TOP, z1)
        t -= box(P.IN_BODY_X[1], IN_BAY_FACE + 1, ic - IN_WIN[2], ic + IN_WIN[2], IN_WIN[0], IN_WIN[1])
        # PCB rests and corner locators
        for (x0, x1, y0, y1) in POSTS:
            t += box(x0, x1, ym + y0, ym + y1, P.Z_FLOOR_TOP - 0.1, -P.PCB_T)
        q, h, L = P.POCKET, 1.0, 1.2
        W, Lx = P.PCB_W, P.PCB_L
        locs = [
            (-q - L, -q, ym - q - L, ym + 3.0), (-q - L, 3.5, ym - q - L, ym - q),                 # front-left
            (-q - L, -q, ym + W - 3.5, ym + W + q + L), (-q - L, 3.5, ym + W + q, ym + W + q + L),  # back-left
            (Lx + q, Lx + q + L, ym + W - 3.5, ym + W + q + L), (Lx - 3.5, Lx + q + L, ym + W + q, ym + W + q + L),
            (Lx - 5.5, Lx + q, ym - q - L, ym - q), (Lx + q, Lx + q + L, ym - q - L, ym + 0.8),    # front-right
        ]
        for (x0, x1, y0, y1) in locs:
            t += box(x0, x1, y0, y1, P.Z_FLOOR_TOP - 0.1, h)
    # wall between the two boards (holds the deck up in the middle)
    ymid = (P.MOD_Y[0] + P.PCB_W + P.MOD_Y[1]) / 2
    t += box(P.BOX_X[0] + 1, P.BOX_X[1] - 1, ymid - 1.0, ymid + 1.0, P.Z_FLOOR_TOP - 0.1, z1)
    # bays cut through the middle wall too
    for i in range(2):
        ym = P.MOD_Y[i]
        oc, ic = ym + P.OUT_ROWS_Y[1], ym + P.IN_ROWS_Y[1]
        t -= box(P.BOX_X[0] - 1, OUT_BAY_FACE, oc - OUT_BAY_HALF, oc + OUT_BAY_HALF, P.Z_FLOOR_TOP, z1 + 1)
        t -= box(IN_BAY_FACE, P.BOX_X[1] + 1, ic - IN_BAY_HALF, ic + IN_BAY_HALF, P.Z_FLOOR_TOP, z1 + 1)
    # screw posts, countersunk from below
    for (x, y) in P.SCREW_POSTS:
        t += cyl(x, y, P.Z_FLOOR_TOP - 0.1, z1, 7.0)
        t -= cyl(x, y, z0 - 1, z1 + 1, P.M3_HOLE)
        t -= cone(x, y, z0 - 0.01, z0 + (P.M3_CSK - P.M3_HOLE) / 2 + 0.01, P.M3_CSK + 0.02, P.M3_HOLE - 0.02)
    # name on the front face
    zc = (P.Z_BOTTOM + P.Z_DECK_BOT) / 2
    xc = (P.BOX_X[0] + P.BOX_X[1]) / 2
    t -= text_on_front(P.NAME, 8.0, xc, zc + 3.5)
    t -= text_on_front(P.SUBTITLE, 2.6, xc, zc - 6.0)
    return t


# =========================================================================================================== DECK
LED_HOLE, PIPE_D = 3.0, 2.6
PLUNGER_D = 4.0
J_POT = 6.4


def deck():
    d = outline(P.Z_DECK_BOT, P.Z_DECK_TOP)
    for (x, y) in P.SCREW_POSTS:
        d -= cyl(x, y, P.Z_DECK_BOT - 1, P.Z_DECK_TOP + 1, P.M3_HOLE)
    for i in range(2):
        px, py = mod(i, *P.POT_XY)
        d -= cyl(px, py, P.Z_DECK_BOT - 1, P.Z_DECK_TOP + 1, J_POT)
        for (sx, sy) in LOCATORS:
            x, y = mod(i, sx, sy)
            d -= cyl(x, y, P.Z_DECK_BOT - 1, P.Z_DECK_TOP + 1, LOC_D + 2 * 0.1)
        bx, by = mod(i, *P.BTN_XY)
        d += cyl(bx, by, P.Z_DECK_BOT - 6, P.Z_DECK_BOT, 7.0)            # a short guide under the deck
        d -= cyl(bx, by, P.Z_DECK_BOT - 7, P.Z_DECK_TOP + 1, PLUNGER_D + 2 * P.FIT)
        for (lx, ly) in P.LED_XY:
            x, y = mod(i, lx, ly)
            d += cyl(x, y, P.LED_TOP + 3.0, P.Z_DECK_BOT, 5.0)            # light tube down to the LED
            d -= cyl(x, y, P.LED_TOP + 2.0, P.Z_DECK_TOP + 1, LED_HOLE)
        for (cx, cy) in P.PILLARS:
            x, y = mod(i, cx, cy)
            d += cyl(x, y, 0.1, P.Z_DECK_BOT, 3.0) + cone(x, y, P.Z_DECK_BOT - 2, P.Z_DECK_BOT, 3.0, 4.4)
    return d


# ====================================================================================================== SEPARATOR
SEP_INSET = P.WALL + 0.25
FIN_SLOT = (P.x_of_us(1000) - P.FIN_X / 2 - 0.4, P.x_of_us(2000) + P.FIN_X / 2 + 0.4, P.FIN_Y / 2 + 0.2)
J_KNOB = P.K_SHAFT_D + 2 * P.FIT
PIN_P, PIN_I = 3.3, 3.0
SPACERS = [(-6.5, 4.0), (45.0, 9.0), (-2.0, 24.5), (43.0, 24.5), (10.0, -4.0)]
LOCATORS = [(-6.5, 4.0), (43.0, 24.5)]          # pins under two spacers, into holes in the deck: keep the gear axes in line
LOC_D = 2.6


def separator():
    s = outline(P.Z_SEP_BOT, P.Z_SEP_TOP, SEP_INSET)
    for (x, y) in P.SCREW_POSTS:
        s -= cyl(x, y, P.Z_SEP_BOT - 1, P.Z_SEP_TOP + 1, 7.0 + 2 * 0.15)
    for i in range(2):
        ym = P.MOD_Y[i]
        kx, ky = mod(i, *P.KNOB_XY)
        s -= cyl(kx, ky, P.Z_SEP_BOT - 1, P.Z_SEP_TOP + 1, J_KNOB)
        bx, by = mod(i, *P.BTN_XY)
        s -= cyl(bx, by, P.Z_SEP_BOT - 1, P.Z_SEP_TOP + 1, PLUNGER_D + 1.0)
        for (lx, ly) in P.LED_XY:
            x, y = mod(i, lx, ly)
            s -= cyl(x, y, P.Z_SEP_BOT - 1, P.Z_SEP_TOP + 1, LED_HOLE)
        s -= box(FIN_SLOT[0], FIN_SLOT[1], ym + P.LANE_Y - FIN_SLOT[2], ym + P.LANE_Y + FIN_SLOT[2],
                 P.Z_SEP_BOT - 1, P.Z_SEP_TOP + 1)
        # hanging below: pot-gear pin, idler pin, the shuttle's back guide wall, spacers on the deck
        px, py = mod(i, *P.POT_XY)
        s += cyl(px, py, P.Z_GEAR_TOP - 4.0, P.Z_SEP_BOT + 0.01, PIN_P)
        ix, iy = mod(i, *P.IDLER_XY)
        s += cyl(ix, iy, P.Z_DECK_TOP + 0.2, P.Z_SEP_BOT + 0.01, PIN_I)
        s += box(P.ENV_X[0] - 0.3, P.ENV_X[1] + 0.3, ym + P.RACK_BACK_Y + 0.2, ym + P.RACK_BACK_Y + 1.2,
                 P.Z_DECK_TOP, P.Z_SEP_BOT + 0.01)
        for (sx, sy) in SPACERS:
            x, y = mod(i, sx, sy)
            s += box(x - 2, x + 2, y - 2, y + 2, P.Z_DECK_TOP, P.Z_SEP_BOT + 0.01)
        for (sx, sy) in LOCATORS:
            x, y = mod(i, sx, sy)
            s += cyl(x, y, P.Z_DECK_TOP - 1.0, P.Z_DECK_TOP + 0.01, LOC_D)
    return s


# ============================================================================================================ LID
CH_WALL = 1.0
CB_PIPE = 4.2


def ceiling_teeth_x():
    """x of the ceiling teeth centres along a lane (the sliders' teeth sit in the gaps)."""
    p = P.TOOTH_P
    x0 = P.X_MID - P.FIN_X / 2
    k0 = int((P.LANE_X[0] - x0) / p) - 2
    k1 = int((P.LANE_X[1] - x0) / p) + 2
    return [x0 + k * p for k in range(k0, k1 + 1) if P.LANE_X[0] + 0.2 < x0 + k * p < P.LANE_X[1] - 0.2]


def lid():
    zb, zc, zt = P.Z_DECK_TOP, P.Z_CEIL, P.Z_TOP
    L = outline(zb, zt) - outline(zb - 1, zc, P.WALL)
    for (x, y) in P.SCREW_POSTS:
        L += cyl(x, y, zb, zc + 0.01, 7.0)
        L -= cyl(x, y, zb - 1, zc - 1.0, P.M3_HOLE)
        # nut slot, open toward the middle of the box
        cx, cy = (P.BOX_X[0] + P.BOX_X[1]) / 2, (P.BOX_Y[0] + P.BOX_Y[1]) / 2
        ang = degrees(atan2(cy - y, cx - x))
        nz = zb + 0.5
        slot = box(-P.NUT_AF / 2, 6.0, -P.NUT_AF / 2, P.NUT_AF / 2, 0, P.NUT_T)
        L -= Pos(x, y, nz) * Rot(0, 0, ang) * slot
    teeth_x = ceiling_teeth_x()
    for i in range(2):
        ym = P.MOD_Y[i]
        ly = ym + P.LANE_Y
        x0, x1 = P.LANE_X
        # slider channel walls and end walls
        L += box(x0 - CH_WALL, x1 + CH_WALL, ly - P.CH_W / 2 - CH_WALL, ly - P.CH_W / 2, P.Z_SEP_TOP + 0.02, zc + 0.01)
        L += box(x0 - CH_WALL, x1 + CH_WALL, ly + P.CH_W / 2, ly + P.CH_W / 2 + CH_WALL, P.Z_SEP_TOP + 0.02, zc + 0.01)
        L += box(x0 - CH_WALL, x0, ly - P.CH_W / 2, ly + P.CH_W / 2, P.Z_SEP_TOP + 0.02, zc + 0.01)
        L += box(x1, x1 + CH_WALL, ly - P.CH_W / 2, ly + P.CH_W / 2, P.Z_SEP_TOP + 0.02, zc + 0.01)
        # ceiling teeth (two bands either side of the slot)
        tw = P.TOOTH_P * 0.47
        for tx in teeth_x:
            for (y0, y1) in ((ly - P.CH_W / 2, ly - P.SLOT_W / 2), (ly + P.SLOT_W / 2, ly + P.CH_W / 2)):
                L += box(tx - tw / 2, tx + tw / 2, y0, y1, zc - P.TOOTH_H, zc + 0.01)
        # slot
        L -= box(x0 + 1.6, x1 - 1.6, ly - P.SLOT_W / 2, ly + P.SLOT_W / 2, zc - P.TOOTH_H - 1, zt + 1)
        # knob journal
        kx, ky = mod(i, *P.KNOB_XY)
        L += cyl(kx, ky, zc - 4.0, zc + 0.01, J_KNOB + 4.0)
        L -= cyl(kx, ky, zc - 5.0, zt + 1, J_KNOB)
        # light pipes: tube down to the separator, counterbore for the pipe's collar
        for (lx, lyy) in P.LED_XY:
            x, y = mod(i, lx, lyy)
            L += cyl(x, y, P.Z_SEP_TOP + 0.02, zc + 0.01, LED_HOLE + 1.4)
            L -= cyl(x, y, P.Z_SEP_TOP - 1, zt + 1, LED_HOLE)
            L -= cyl(x, y, zt - 1.0, zt + 1, CB_PIPE)
        # button
        bx, by = mod(i, *P.BTN_XY)
        L += cyl(bx, by, zc - 4.0, zc + 0.01, PLUNGER_D + 3.0)
        L -= cyl(bx, by, zc - 5.0, zt + 1, PLUNGER_D + 2 * P.FIT)
    L -= top_marks()
    L -= end_marks()
    return L


def top_marks():
    zt = P.Z_TOP
    cut = None
    def add(c):
        nonlocal cut
        cut = c if cut is None else cut + c
    for i in range(2):
        ym = P.MOD_Y[i]
        ly = ym + P.LANE_Y
        add(text_cut(P.MODULES[i], 6.5, -7.0, ym + 4.0, zt))
        bx, by = mod(i, *P.BTN_XY)
        add(text_cut("SELECT", 1.9, bx, by - 4.6, zt, depth=0.5))
        for name, (lx, lyy) in zip(P.LED_NAMES, P.LED_XY):
            x, y = mod(i, lx, lyy)
            add(text_cut(name, 1.8, x, y + 3.2, zt, depth=0.5))
        # scale: a tick every 50 us, long ticks and numbers every 250 us
        for us in range(1000, 2001, 50):
            x = P.x_of_us(us)
            big = us % 250 == 0
            h = 2.4 if big else 1.3
            w = 0.45 if big else 0.3
            add(box(x - w / 2, x + w / 2, ly - P.SLOT_W / 2 - 0.5 - h, ly - P.SLOT_W / 2 - 0.5, zt - 0.4, zt + 1))
            if big:
                add(text_cut(str(P.label_us(us)), 1.8, x, ly - P.SLOT_W / 2 - 4.2, zt, depth=0.5))
        add(text_cut("us", 1.8, P.x_of_us(2000) + 5.0, ly - P.SLOT_W / 2 - 4.2, zt, depth=0.5))
        # knob: ticks at 1000, 1500 and 2000 us
        kx, ky = mod(i, *P.KNOB_XY)
        for us in (1000, 1500, 2000):
            a = angles(us)["knob"]
            r0, r1 = P.KNOB_D / 2 + 1.6, P.KNOB_D / 2 + 3.0
            t = Pos(kx, ky, zt - 0.5) * Rot(0, 0, a) * box(-0.25, 0.25, r0, r1, 0, 1.5)
            add(t)
    return cut


def end_marks():
    cut = None
    def add(c):
        nonlocal cut
        cut = c if cut is None else cut + c
    zm = (P.Z_DECK_TOP + P.Z_TOP) / 2
    for i in range(2):
        ym = P.MOD_Y[i]
        # left end: OUT, then S + - over the pins (seen from the left, S is on the left)
        add(text_on_xface("OUT " + P.MODULES[i], 3.0, P.BOX_X[0], ym + P.OUT_ROWS_Y[1], zm + 3.0, -1))
        for s, yy in zip(("-", "+", "S"), P.OUT_ROWS_Y):
            add(text_on_xface(s, 3.0, P.BOX_X[0], ym + yy + (0.0 if s != "S" else 0.4), zm - 2.6, -1))
        add(text_on_xface("IN " + P.MODULES[i] + "  4.8-6V", 2.6, P.BOX_X[1], ym + P.IN_ROWS_Y[1] + 1.5, zm + 3.0, +1))
        for s, yy in zip(("-", "+", "S"), P.IN_ROWS_Y):
            add(text_on_xface(s, 3.0, P.BOX_X[1], ym + yy, zm - 2.6, +1))
    return cut


# ======================================================================================================== MOVING
def pot_gear():
    """Gear on the tester's knob axis: Oldham tongue below, journal through the deck, pin hole on top. At 1500 us."""
    px, py = P.POT_XY
    g = poly_solid(G.place(GP, (0, 0), 90.0), P.Z_GEAR_BOT, P.Z_GEAR_TOP)
    g += cyl(0, 0, P.Z_DECK_BOT - 0.2, P.Z_GEAR_BOT + 0.01, J_POT - 2 * 0.1)
    tl = 5.4
    g += box(-P.TONGUE_W / 2, P.TONGUE_W / 2, -tl / 2, tl / 2, P.Z_DISC_TOP - P.P_TONGUE_ENG, P.Z_DECK_BOT - 0.19)
    g -= cyl(0, 0, P.Z_GEAR_TOP - 4.5, P.Z_GEAR_TOP + 1, PIN_P + 2 * P.FIT)
    return Pos(px, py, 0) * g


def idler_gear():
    ix, iy = P.IDLER_XY
    g = poly_solid(G.place(GI, (0, 0), PH_I), P.Z_GEAR_BOT, P.Z_GEAR_TOP)
    g -= cyl(0, 0, P.Z_GEAR_BOT - 1, P.Z_GEAR_TOP + 1, PIN_I + 2 * 0.15)
    return Pos(ix, iy, 0) * g


SHAFT_TOP = P.Z_TOP + 4.0
GRIP_Z0 = P.Z_TOP + 0.4
GRIP_TOP = GRIP_Z0 + P.KNOB_H
CB_FLOOR = GRIP_TOP - 3.0
SCREW_TIP = CB_FLOOR - 12.0 + 1.0                 # M3 x 12 countersunk, head sunk 1 mm below the counterbore floor
NUT_Z = SCREW_TIP + 0.4
D_FLAT = 4.0                                      # half-width across the flat


def knob_gear():
    kx, ky = P.KNOB_XY
    g = poly_solid(G.place(GK, (0, 0), PH_K), P.Z_GEAR_BOT, P.Z_GEAR_TOP)
    g += cyl(0, 0, P.Z_GEAR_TOP - 0.01, SHAFT_TOP, P.K_SHAFT_D)
    g -= box(-6, 6, -6, -D_FLAT, P.Z_TOP + 0.2, SHAFT_TOP + 1)                     # D flat (front side)
    g -= cyl(0, 0, NUT_Z - 3.0, SHAFT_TOP + 1, 2.6)                                  # M3 thread clearance (screw cuts in)
    g -= box(-6, 6, -P.NUT_AF / 2 - 0.05, P.NUT_AF / 2 + 0.05, NUT_Z, NUT_Z + P.NUT_T)   # nut slot across the shaft
    return Pos(kx, ky, 0) * g


def knob_grip():
    kx, ky = P.KNOB_XY
    z0, z1 = GRIP_Z0, GRIP_TOP
    g = cyl(0, 0, z0, z0 + 1.6, P.KNOB_D + 2.0) + cyl(0, 0, z0 + 1.6, z1, P.KNOB_D)
    for k in range(20):                                                              # grip flutes
        a = 360 * k / 20
        g -= Pos(0, 0, z0 + 2.6) * Rot(0, 0, a) * cyl(P.KNOB_D / 2 + 0.55, 0, 0, z1 - z0, 1.9)
    g -= Pos(0, 0, z0 + 0.5) * box(-0.4, 0.4, P.KNOB_D / 2 - 0.3, P.KNOB_D / 2 + 1.5, 0, 1.2)   # skirt pointer notch
    g -= box(-0.5, 0.5, 4.0, P.KNOB_D / 2 + 0.1, z1 - 0.8, z1 + 1)                   # pointer line on top
    # D bore onto the shaft
    bore = cyl(0, 0, z0 - 1, SHAFT_TOP, P.K_SHAFT_D + 2 * 0.1) - box(-7, 7, -7, -D_FLAT - 0.1, z0 - 2, SHAFT_TOP + 1)
    g -= bore
    g -= cyl(0, 0, z0, z1 + 1, P.M3_HOLE)
    g -= cyl(0, 0, CB_FLOOR, z1 + 1, P.M3_CSK + 0.4)
    g -= cone(0, 0, CB_FLOOR - (P.M3_CSK - P.M3_HOLE) / 2 - 1.0, CB_FLOOR + 0.01, P.M3_HOLE, P.M3_CSK + 0.4)
    return Pos(kx, ky, 0) * g


def shuttle():
    s = poly_solid(G.place(RACK2D, (P.X_MID, P.RACK_PITCH_Y), 0), P.Z_RACK_BOT, P.Z_RACK_TOP)
    fx, fy = P.X_MID, P.LANE_Y
    s += box(fx - P.FIN_X / 2, fx + P.FIN_X / 2, fy - P.FIN_Y / 2, fy + P.FIN_Y / 2, P.Z_RACK_TOP - 0.01, P.Z_CEIL - 0.6)
    s += box(fx - 0.7, fx + 0.7, fy - P.FIN_Y / 2, fy + P.FIN_Y / 2, P.Z_CEIL - 0.61, P.Z_TOP - 0.3)
    # centre mark on the shuttle's back (for assembly)
    s -= box(fx - 0.3, fx + 0.3, P.RACK_BACK_Y - 0.4, P.RACK_BACK_Y + 1, P.Z_RACK_TOP - 1.5, P.Z_RACK_TOP + 1)
    return s


# sliders: modelled as the MIN slider with its stop face at x = 0; the MAX slider is its mirror
SL_TOP = P.Z_CEIL - P.TOOTH_H               # body top when locked
SL_BOT = SL_TOP - 2.2
BEAM_TOP = SL_BOT - 1.0
BEAM_BOT = BEAM_TOP - 0.6
NUB_BOT = P.Z_SEP_TOP - P.SPRING_PRE
PAD_Z0 = P.Z_TOP + 1.2


def slider_local(kind):
    """kind 'min': body from x = -SL_L to 0 (stop face at 0, facing +x toward the fin)."""
    Ls, w = P.SL_L, P.SL_W
    s = box(-Ls, 0, -w / 2, w / 2, SL_BOT, SL_TOP)
    s += box(-Ls / 2 - P.STEM_X / 2, -Ls / 2 + P.STEM_X / 2, -P.STEM_Y / 2, P.STEM_Y / 2, SL_TOP - 0.01, PAD_Z0 + 0.01)
    pad = Polygon((-Ls, -P.PAD_Y / 2), (0, -P.PAD_Y / 2), (P.TIP, 0), (0, P.PAD_Y / 2), (-Ls, P.PAD_Y / 2), align=None)
    s += Pos(0, 0, PAD_Z0) * extrude(pad, P.PAD_T)
    for k in range(3):                                                    # finger ridges
        x = -Ls + 2.0 + 2.6 * k
        s += box(x - 0.4, x + 0.4, -P.PAD_Y / 2, P.PAD_Y / 2, PAD_Z0 + P.PAD_T - 0.01, PAD_Z0 + P.PAD_T + 0.5)
    # teeth on top, in the gaps of the ceiling teeth when the stop face sits on a 25 us step
    p = P.TOOTH_P
    xs0 = P.x_of_us(1000) - P.FIN_X / 2 if kind == "min" else P.x_of_us(2000) + P.FIN_X / 2
    tw = p * 0.44
    for tx in ceiling_teeth_x():
        g = tx + p / 2 - xs0                                              # gap centre, slider-local
        if kind == "max":
            g = -g                                                        # (the MAX body is mirrored afterwards)
        if -Ls + 0.4 < g < -0.4:
            for (y0, y1) in ((-w / 2, -P.SLOT_W / 2 - 0.1), (P.SLOT_W / 2 + 0.1, w / 2)):
                s += box(g - tw / 2, g + tw / 2, y0, y1, SL_TOP - 0.01, SL_TOP + P.TOOTH_H - 0.05)
    # two spring beams underneath, rooted at the outer end
    for (y0, y1) in ((-w / 2, -P.FIN_Y / 2 - 0.6), (P.FIN_Y / 2 + 0.6, w / 2)):     # flush with the sides (prints on its side)
        s += box(-Ls, -Ls + 1.5, y0, y1, BEAM_TOP - 0.01, SL_BOT + 0.01)
        s += box(-Ls, -0.3, y0, y1, BEAM_BOT, BEAM_TOP)
        s += box(-1.6, -0.3, y0, y1, NUB_BOT, BEAM_BOT + 0.01)
    if kind == "max":
        s = mirror(s, about=Plane.YZ)
    return s


def slider(kind, i, us, pressed=False):
    """kind 'min' or 'max', module i, the pulse width it stops the knob at."""
    xs = P.x_of_us(us) - P.FIN_X / 2 if kind == "min" else P.x_of_us(us) + P.FIN_X / 2
    return Pos(xs, P.MOD_Y[i] + P.LANE_Y, -P.PRESS if pressed else 0.0) * slider_local(kind)


def adapter():
    """Cup pressed onto the tester's own knob; groove (along x) on top for the Oldham disc."""
    px, py = P.POT_XY
    zr = P.Z_ROOF
    d_in = P.KNOB0_D + 0.3
    a = cyl(0, 0, zr - P.CUP_DEPTH, zr + P.ROOF_T, d_in + 3.2) - cyl(0, 0, zr - P.CUP_DEPTH - 1, zr, d_in)
    for k in range(8):                                                     # crush ribs
        ang = 360 * k / 8
        a += Pos(0, 0, zr - P.CUP_DEPTH) * Rot(0, 0, ang) * box(-0.4, 0.4, P.KNOB0_D / 2 - 0.1, d_in / 2 + 0.3, 0.6, P.CUP_DEPTH)
    a -= box(-10, 10, -P.GROOVE_W / 2, P.GROOVE_W / 2, zr + P.ROOF_T - P.GROOVE_D, zr + P.ROOF_T + 1)
    a -= Pos(0, 0, zr - P.CUP_DEPTH - 0.01) * Cone(d_in / 2 + 0.6, d_in / 2, 0.6, align=CEN)     # lead-in
    return Pos(px, py, 0) * a


def disc():
    px, py = P.POT_XY
    z0, z1 = P.Z_DISC_BOT, P.Z_DISC_TOP
    d = cyl(0, 0, z0, z1, P.DISC_D)
    d -= box(-P.GROOVE_W / 2, P.GROOVE_W / 2, -10, 10, z1 - P.DISC_GROOVE_D, z1 + 1)               # top groove along y
    d += box(-4.5, 4.5, -P.TONGUE_W / 2, P.TONGUE_W / 2, z0 - P.TONGUE_H, z0 + 0.01)                # tongue along x
    return Pos(px, py, 0) * d


def plunger():
    bx, by = P.BTN_XY
    z0 = P.BTN_TOP
    zc = P.Z_TOP + 1.5
    p = cyl(0, 0, z0, zc + 0.01, PLUNGER_D) + cyl(0, 0, zc, zc + 1.6, 6.4)
    return Pos(bx, by, 0) * p


def light_pipe(k):
    """Clear rod from just above the LED to the top face; its collar sits flush in a counterbore."""
    lx, ly = P.LED_XY[k]
    z0 = P.LED_TOP + 2.0
    return Pos(lx, ly, 0) * (cyl(0, 0, z0, P.Z_TOP - 0.99, PIPE_D) + cyl(0, 0, P.Z_TOP - 1.0, P.Z_TOP, CB_PIPE - 0.3))


# ====================================================================================================== ASSEMBLY
DEFAULT_LIMITS = (1150, 1850)


def moving(i, us=1500, lim=DEFAULT_LIMITS, pressed=(False, False)):
    """Moving parts of module i at a pulse width (us), with the sliders at lim."""
    a = angles(us)
    ym = P.MOD_Y[i]
    px, py = mod(i, *P.POT_XY)
    ix, iy = mod(i, *P.IDLER_XY)
    kx, ky = mod(i, *P.KNOB_XY)
    def rot_about(shape, x, y, deg):
        return Pos(x, y, 0) * Rot(0, 0, deg) * Pos(-x, -y + 0, 0) * shape
    P0 = Pos(0, ym, 0)
    return {
        "pot_gear": rot_about(P0 * pot_gear(), px, py, a["pot"]),
        "adapter": rot_about(P0 * adapter(), px, py, a["pot"]),
        "disc": rot_about(P0 * disc(), px, py, a["pot"]),
        "idler": rot_about(P0 * idler_gear(), ix, iy, a["idler"]),
        "knob_gear": rot_about(P0 * knob_gear(), kx, ky, a["knob"]),
        "knob": rot_about(P0 * knob_grip(), kx, ky, a["knob"]),
        "shuttle": Pos(a["dx"], ym, 0) * shuttle(),
        "slider_min": slider("min", i, lim[0], pressed[0]),
        "slider_max": slider("max", i, lim[1], pressed[1]),
    }


def fixed_small(i):
    ym = P.MOD_Y[i]
    d = {"plunger": Pos(0, ym, 0) * plunger()}
    for k in range(3):
        d[f"pipe{k}"] = Pos(0, ym, 0) * light_pipe(k)
    return d


FLIP = ("lid", "deck", "separator", "pot_gear", "adapter", "disc", "plunger", "light_pipe")


def print_orient(name, shape):
    """Move a part from its place in the box to its printing pose: flat on z = 0, centred on the origin.
    Flipped parts print top face down; sliders print on their side; everything else as it sits in the box."""
    s = shape
    if name in FLIP:
        s = Rot(180, 0, 0) * s
    if name.startswith("slider"):
        s = Rot(90, 0, 0) * s
    bb = s.bounding_box()
    return Pos(-(bb.min.X + bb.max.X) / 2, -(bb.min.Y + bb.max.Y) / 2, -bb.min.Z) * s


# ===================================================================================================== FIT GAUGE
def fit_gauge():
    """Print first. Five test pieces on one plate (separate bodies), every one the same geometry as the real part:
    1 PCB rest (posts + corner locators): your tester must drop in
    2 three grip rings for the original knob (crush ribs 0.5 / 0.2 tighter than drawn, and 0.1 looser)
    3 plug windows: three stacked servo plugs through OUT, one through IN
    4 a slider lane, 22 mm long, printed standing: slide a real slider in from one end; press, slide, release, click
    5 M3 hole + countersink + nut slot (as the box's screw posts)"""
    parts = []
    # 1 PCB rest
    L, W, q, Lc = P.PCB_L, P.PCB_W, P.POCKET, 1.2
    base = box(-q - Lc - 1.5, L + q + Lc + 1.5, -q - Lc - 1.5, W + q + Lc + 1.5, 0, 1.2)
    base -= box(4, L - 4, 4, W - 4, -1, 2)
    for (x0, x1, y0, y1) in POSTS:
        base += box(x0, x1, y0, y1, 1.19, 1.2 + P.POST_H)
    h = 1.2 + P.POST_H + P.PCB_T + 1.0
    locs = [
        (-q - Lc, -q, -q - Lc, 3.0), (-q - Lc, 3.5, -q - Lc, -q),
        (-q - Lc, -q, W - 3.5, W + q + Lc), (-q - Lc, 3.5, W + q, W + q + Lc),
        (L + q, L + q + Lc, W - 3.5, W + q + Lc), (L - 3.5, L + q + Lc, W + q, W + q + Lc),
        (L - 5.5, L + q, -q - Lc, -q), (L + q, L + q + Lc, -q - Lc, 0.8),
    ]
    for (x0, x1, y0, y1) in locs:
        base += box(x0, x1, y0, y1, 1.19, h)
    base -= text_cut("PCB", 3.0, L / 2, W / 2 - 8, 1.2, 0.5)
    parts.append(Pos(0, 0, 0) * base)
    # 2 grip rings
    for k, (dd, lab) in enumerate(((-0.5, "-.5"), (-0.2, "-.2"), (0.1, "+.1"))):
        d_in = P.KNOB0_D + 0.3
        r = cyl(0, 0, 0, P.CUP_DEPTH, d_in + 3.2) - cyl(0, 0, -1, P.CUP_DEPTH + 1, d_in)
        for j in range(8):
            r += Rot(0, 0, 360 * j / 8) * box(-0.4, 0.4, (P.KNOB0_D + dd) / 2 - 0.1, d_in / 2 + 0.3, 0, P.CUP_DEPTH)
        r += box(d_in / 2 + 1.0, d_in / 2 + 9.0, -3.0, 3.0, 0, 1.6)
        r -= text_cut(lab, 3.0, d_in / 2 + 5.0, 0, 1.6, 0.6)
        parts.append(Pos(48 + 26 * k, 8, 0) * r)
    # 3 plug windows (as in the bay walls)
    ow, oz0, oz1 = OUT_WIN[2], OUT_WIN[0], OUT_WIN[1]
    iz0, iz1 = IN_WIN[0], IN_WIN[1]
    wall = box(0, 30, 0, 3.0, 0, max(oz1 - oz0, iz1 - iz0) + 4)
    wall -= box(2, 2 + 2 * ow, -1, 4, 2, 2 + (oz1 - oz0))
    wall -= box(16, 16 + 2 * IN_WIN[2], -1, 4, 2, 2 + (iz1 - iz0))
    wall += box(0, 30, 0, 10, 0, 1.6)
    parts.append(Pos(48, 26, 0) * wall)
    # 4 slider lane, standing on its end (lane axis vertical)
    lane = 22.0
    ch, cw = P.CH_H, P.CH_W
    z_floor0 = -1.2
    blk = box(-cw / 2 - 1.2, cw / 2 + 1.2, z_floor0, ch + P.TOP_T, 0, lane)          # (x across, y up = z in box, z along)
    blk -= box(-cw / 2, cw / 2, 0, ch, -1, lane + 1)
    blk -= box(-P.SLOT_W / 2, P.SLOT_W / 2, ch - 1, ch + P.TOP_T + 1, -1, lane + 1)
    tw = P.TOOTH_P * 0.47
    n = int(lane / P.TOOTH_P)
    for k in range(1, n):
        zc = k * P.TOOTH_P
        for (x0, x1) in ((-cw / 2, -P.SLOT_W / 2), (P.SLOT_W / 2, cw / 2)):
            blk += box(x0, x1, ch - P.TOOTH_H, ch + 0.01, zc - tw / 2, zc + tw / 2)
    parts.append(Pos(84, 32, 0) * blk)
    # 5 screw test
    sb = box(0, 12, 0, 12, 0, 8)
    sb -= cyl(6, 6, -1, 9, P.M3_HOLE)
    sb -= cone(6, 6, -0.01, (P.M3_CSK - P.M3_HOLE) / 2 + 0.01, P.M3_CSK + 0.02, P.M3_HOLE - 0.02)
    sb -= Pos(6, 6, 4.0) * box(-P.NUT_AF / 2, 7, -P.NUT_AF / 2, P.NUT_AF / 2, 0, P.NUT_T)
    parts.append(Pos(96, 26, 0) * sb)
    return Compound(children=parts)


KIT_PARTS = {
    # name: (builder, how many, material, what it is)
    "tray": (lambda: tray(), 1, "box resin", "base: PCB rests, plug bays, screw posts, name on the front"),
    "deck": (lambda: deck(), 1, "box resin", "plate over the boards: presses the PCBs down, light tubes, pot-gear journals"),
    "separator": (lambda: separator(), 1, "box resin", "plate between the gears and the sliders: fin slots, gear pins, rack guides"),
    "lid": (lambda: lid(), 1, "box resin", "top: slider lanes with detent teeth, scales, labels, knob journals"),
    "knob": (lambda: knob_grip(), 2, "yellow", "the knob you turn"),
    "knob_gear": (lambda: knob_gear(), 2, "tough", "knob gear and shaft (14 teeth)"),
    "idler": (lambda: idler_gear(), 2, "tough", "idler gear (10 teeth)"),
    "pot_gear": (lambda: pot_gear(), 2, "tough", "pot gear (14 teeth) with the Oldham tongue"),
    "disc": (lambda: disc(), 2, "tough", "Oldham disc between the adapter and the pot gear"),
    "adapter": (lambda: adapter(), 2, "tough", "cup pressed onto the tester's own knob"),
    "shuttle": (lambda: shuttle(), 2, "tough", "rack with the stop fin / pointer (paint the fin tip red)"),
    "slider_min": (lambda: slider_local("min"), 2, "tough or PETG", "left limit slider"),
    "slider_max": (lambda: slider_local("max"), 2, "tough or PETG", "right limit slider"),
    "plunger": (lambda: plunger(), 2, "red", "Select button plunger"),
    "light_pipe": (lambda: light_pipe(0), 6, "clear", "LED light pipe"),
    "fit_gauge": (lambda: fit_gauge(), 1, "as the box", "print first: PCB rest, knob grip rings, plug windows, slider lane, M3"),
}


def export_kit(names=None):
    KIT.mkdir(exist_ok=True)
    info = {}
    for name, (fn, n, mat, what) in KIT_PARTS.items():
        if names and name not in names:
            continue
        s = fn()
        s = s if name == "fit_gauge" else print_orient(name, s)
        if name == "fit_gauge":
            bb = s.bounding_box()
            s = Pos(-(bb.min.X + bb.max.X) / 2, -(bb.min.Y + bb.max.Y) / 2, -bb.min.Z) * s
        f = KIT / f"{name}.stl"
        big = name in ("tray", "deck", "separator", "lid", "fit_gauge")
        export_stl(s, str(f), tolerance=0.02 if big else 0.01, angular_tolerance=0.2 if big else 0.1)
        bb = s.bounding_box()
        info[name] = dict(count=n, material=mat, what=what, size_mm=[round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)],
                          volume_ml=round(s.volume / 1000, 2))
        print("kit", name, info[name], flush=True)
    return info


def make_all():
    parts = {"tray": tray(), "deck": deck(), "separator": separator(), "lid": lid()}
    return parts


if __name__ == "__main__":
    import time
    t0 = time.time()
    OUT.mkdir(exist_ok=True)
    (OUT / "parts").mkdir(exist_ok=True)
    big = make_all()
    print("box parts", round(time.time() - t0, 1), "s")
    for k, v in big.items():
        export_stl(v, str(OUT / "parts" / f"{k}.stl"), tolerance=0.01, angular_tolerance=0.15)
    for i in range(2):
        for k, v in {**moving(i), **fixed_small(i)}.items():
            export_stl(v, str(OUT / "parts" / f"{k}_{P.MODULES[i]}.stl"), tolerance=0.01, angular_tolerance=0.15)
        for k, v in board(i).items():
            export_stl(v, str(OUT / "parts" / f"board_{k}_{P.MODULES[i]}.stl"), tolerance=0.02, angular_tolerance=0.2)
    info = export_kit()
    (OUT / "kit.json").write_text(json.dumps(info, indent=1))
    print("done", round(time.time() - t0, 1), "s")
