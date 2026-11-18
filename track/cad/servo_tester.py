"""Analog Servo Tester v9 "Track": two CCPM servo testers side by side in a flat slab; round each knob two captive
stops slide in a circular channel under a bolted bezel.

    python cad/servo_tester.py     builds every part, writes print_kit/*.stl, print_kit/PRINT_LIST.md, out/parts/

Per tester, on the pot's own axis: knob -> disc -> driver -> pot shaft (the floating coupling of v8: the pot is turned,
never pushed). Round it: a channel in the lid, two stops in it, the bezel on top. A stop's spring pushes its teeth up
into the bezel's teeth (one tooth every 25 us); press the stop down and it slides. The knob's arm meets a stop flat,
side to side; the force goes arm -> stop -> teeth -> bezel -> two M3 bolts -> lid. All numbers: params.py.
"""
import json
import sys
from math import cos, sin, radians, degrees, atan2, hypot, pi
from functools import lru_cache
from pathlib import Path

from build123d import (Align, Axis, Plane, Polygon, Pos, Rot, RectangleRounded, Text, extrude, export_stl, fillet)
from shapely import affinity
from shapely.geometry import Point, Polygon as SPoly, box as sbox
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
import params as P  # noqa: E402
from cadlib import box, cyl, cone, poly_solid  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
KIT = ROOT / "print_kit"
CEN = (Align.CENTER, Align.CENTER, Align.MIN)
T = P.Z_TOP                                                  # the lid's top: knob, stops and coupling heights hang off it
ZB = T - P.BEZEL_T                                           # the bezel's underside (the counterbore's floor)


def LOC(i):
    """Board frame of module i -> world (the OUT edge faces the front, the pot at (XP[i], 0))."""
    return Pos(P.XP[i], P.POT_Y, 0) * Rot(0, 0, 90) * Pos(-P.POT_XY[0], -P.POT_XY[1], 0)


def W(i, bx, by):
    return P.board_to_world(i, bx, by)


def DIAL(i, deg=0.0, dx=0.0, dy=0.0):
    """Knob frame of module i -> world, the knob turned deg from 1500 us (its pointer at +y)."""
    return Pos(P.XP[i] + dx, P.POT_Y + dy, 0) * Rot(0, 0, deg)


def psi(us):
    """How far the knob is turned (deg, counter-clockwise) from 1500 us."""
    return P.ang_of_us(us) - 90.0


def union(items):
    s = None
    for it in items:
        if it is None:
            continue
        s = it if s is None else s + it
    return s


def text_cut(s, size, x, y, z_top, depth=0.5, rot=0.0):
    t = extrude(Text(s, size, font_path=P.FONT, align=(Align.CENTER, Align.CENTER)), depth + 0.5)
    return Pos(x, y, z_top - depth) * Rot(0, 0, rot) * t


def bottom_text(s, size, x, y, z_face, depth=0.5, rot=0.0):
    t = extrude(Text(s, size, font_path=P.FONT, align=(Align.CENTER, Align.CENTER)), depth + 0.5)
    return Plane(origin=(x, y, z_face + depth), x_dir=(cos(radians(rot)), sin(radians(rot)), 0), z_dir=(0, 0, -1)) * t


def face_text_y(s, size, x, y_face, z, depth=0.5):
    """Lettering on the front face (normal -y), reading left to right."""
    t = extrude(Text(s, size, font_path=P.FONT, align=(Align.CENTER, Align.CENTER)), depth + 0.5)
    return Plane(origin=(x, y_face + depth, z), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * t


# ---------------------------------------------------------------------------------------------------- 2D helpers
def sector(r0, r1, a0, a1, cx=0.0, cy=0.0):
    """Annular sector (shapely), angles in degrees, a0 < a1, counter-clockwise."""
    n = max(12, int(abs(a1 - a0) / 1.5) + 2)
    pts = [(cx + r1 * cos(radians(a0 + (a1 - a0) * k / n)), cy + r1 * sin(radians(a0 + (a1 - a0) * k / n)))
           for k in range(n + 1)]
    if r0 <= 0:
        pts.append((cx, cy))
    else:
        pts += [(cx + r0 * cos(radians(a0 + (a1 - a0) * k / n)), cy + r0 * sin(radians(a0 + (a1 - a0) * k / n)))
                for k in range(n, -1, -1)]
    return SPoly(pts)


def disc2(x, y, r):
    return Point(x, y).buffer(r, 48)


def poly_solid_h(shp, z0, z1):
    """Like poly_solid, for shapely polygons with holes and multipolygons."""
    parts = list(shp.geoms) if hasattr(shp, "geoms") else [shp]
    out = None
    for g in parts:
        if g.area < 1e-6:
            continue
        s = poly_solid(SPoly(g.exterior.coords), z0, z1)
        for h in g.interiors:
            s -= poly_solid(SPoly(h.coords), z0 - 1, z1 + 1)
        out = s if out is None else out + s
    return out


def ring(x, y, z0, z1, d_out, d_in):
    return cyl(x, y, z0, z1, d_out) - cyl(x, y, z0 - 1, z1 + 1, d_in)


# ======================================================================================================== BOARD
def in_pin(y, half, x_from=None, x_to=None):
    """A square bar along the tester's IN pin (bent up toward its tip), y = its row, half = half its thickness."""
    (x0, z0), (x1, z1) = P.IN_PIN_BASE, P.IN_TIP
    x_from = x0 - 0.5 if x_from is None else x_from
    x_to = x1 if x_to is None else x_to
    ang = degrees(atan2(z1 - z0, x1 - x0))
    t = lambda x: (x - x0) / cos(radians(ang))                               # noqa: E731
    bar = box(t(x_from), t(x_to), y - half, y + half, -half, half)
    return Pos(x0, 0, z0) * Rot(0, -ang, 0) * bar


def board_local():
    """The tester as simple solids in its board frame (sleeve, foam and black knob removed), as measured."""
    b = {}
    b["pcb"] = box(0, P.PCB_L, 0, P.PCB_W, -P.PCB_T, 0)
    for (hx, hy) in P.HOLES:
        b["pcb"] -= cyl(hx, hy, -P.PCB_T - 1, 1, 2.4)
    px, py = P.POT_XY
    bx_, by_, bh_ = P.POT_BODY
    pot = box(px - bx_ / 2, px + bx_ / 2, py - by_ / 2, py + by_ / 2, 0, bh_)
    pot += cyl(px, py, bh_ - 0.01, P.POT_TOP, 6.8)                          # the collar round the shaft
    pot += cyl(px, py, P.POT_TOP - 0.01, P.SHAFT_TOP, P.SHAFT_D)
    pot += cyl(px, py + by_ / 2 + 0.6, 0, 4.5, 3.0)                          # the plastic nub on its LED side
    b["pot"] = pot
    bx, by = P.BTN_XY
    b["button"] = box(bx - 3, bx + 3, by - 3, by + 3, 0, P.BTN_BODY_H) + cyl(bx, by, 0, P.BTN_TOP, P.BTN_CAP_D)
    b["leds"] = union(cyl(x, y, 1.0, P.LED_TOP - 1.5, P.LED_D) + cyl(x, y, 0.0, 1.8, 3.8) +
                      Pos(x, y, P.LED_TOP - 1.5) * cone(0, 0, 0, 1.5, P.LED_D, 1.2) for (x, y) in P.LED_XY)
    oy = P.OUT_ROWS_Y
    hdr = box(P.OUT_BODY_X[0], P.OUT_BODY_X[1], oy[0] - 1.27, oy[2] + 1.27, 0, P.OUT_PIN_Z[2] + 1.27)
    for k, z in enumerate(P.OUT_PIN_Z):
        for y in oy:
            hdr += box(P.OUT_TIP_X, P.OUT_PAD_X[k] + 0.32, y - 0.32, y + 0.32, z - 0.32, z + 0.32)
            hdr += box(P.OUT_PAD_X[k] - 0.32, P.OUT_PAD_X[k] + 0.32, y - 0.32, y + 0.32, 0, z + 0.32)
    b["out_header"] = hdr
    iy = P.IN_ROWS_Y
    hin = box(P.IN_BODY_X[0], P.IN_BODY_X[1], iy[0] - 1.27, iy[2] + 1.27, 0, P.IN_BODY_H)
    for y in iy:
        hin += in_pin(y, 0.32)
    b["in_header"] = hin
    return b


def plugs_local():
    """Three servo plugs pushed home onto the OUT pins (against the header's body)."""
    oy = P.OUT_ROWS_Y[1]
    x1 = P.OUT_BODY_X[0]
    return union(box(x1 - P.PLUG_L, x1, oy - P.PLUG_W / 2, oy + P.PLUG_W / 2, z - P.PLUG_H / 2 + 0.02,
                     z + P.PLUG_H / 2 - 0.02) for z in P.OUT_PIN_Z)


def board(i):
    return {k: LOC(i) * v for k, v in board_local().items()}


def plugs(i):
    return LOC(i) * plugs_local()


# ===================================================================================================== THE BODY
X0, X1 = -P.X_SIDE, P.X_SIDE
Y0, Y1 = P.Y_FRONT, P.Y_BACK
IX0, IX1 = X0 + P.WALL, X1 - P.WALL                       # inner faces of the side walls
IY0 = Y0 + P.FRONT_WALL                                   # inner face of the front wall
BAY_Y0, BAY_Y1 = P.BAY_IN                                 # inside the battery bay
BW_IN = BAY_Y1 + 1.4                                      # the back wall: inner half (rises to BLIP_Z) / outer half
BLIP_Z = P.Z_CEIL - 0.8
TONGUE_Z = (P.Z_SPLIT + 0.25, P.Z_SPLIT + 1.05)           # the lid's tongues ...
POCKET_Z = (P.Z_SPLIT + 0.15, P.Z_SPLIT + 1.15)           # ... in pockets under the back wall's inner half
LID_BACK_IN = BW_IN + 0.15                                # the lid's back skirt (inner face)
TONGUE_Y0 = BW_IN - 0.6                                   # the tongue's front face
PACK_X = (P.BAY_X0 + P.BAY_L - P.BATT_L, P.BAY_X0 + P.BAY_L)   # the pack, pushed right against the stop
PACK_Y = (BAY_Y0, BAY_Y0 + P.BATT_W)                      # ... and forward against the bay's front wall
STOP_X = PACK_X[1]
TRX_Y1 = BAY_Y1 - P.TRX_ROOM_BACK                         # the female plug's wire end
TRX_Y0 = TRX_Y1 - P.TRX_POCKET[0]                         # the male plug's front end
TRX_Z0 = P.Z_DOOR_TOP
PLUG_OPEN = (P.TRX_X[0] - 0.75, P.TRX_X[1] + 0.75, TRX_Z0 - 0.3, TRX_Z0 + P.TRX_POCKET[2] + 0.8)
GROOVE = (P.Z_DOOR_TOP - 1.45, P.Z_DOOR_TOP + 0.15, 1.5)  # the door's grooves: z0, z1, depth into the walls
LATCH = dict(len=20.0, w=12.0, slot=1.0, t=1.4, hook=(1.6, 0.1), hook_h=0.8, ramp=0.6, nail=(8.0, 1.2, 1.0))


def outline_face(inset=0.0):
    return Pos((X0 + X1) / 2, (Y0 + Y1) / 2) * RectangleRounded(X1 - X0 - 2 * inset, Y1 - Y0 - 2 * inset,
                                                               P.CORNER - inset)


def outline(z0, z1, inset=0.0):
    return Pos(0, 0, z0) * extrude(outline_face(inset), z1 - z0)


def body_solid():
    s = outline(P.Z_BOT, P.Z_TOP)
    s = fillet(s.edges().group_by(Axis.Z)[-1], P.FILLET_TOP)
    s = fillet(s.edges().group_by(Axis.Z)[0], P.FILLET_BOT)
    return s


def inner_cavity(z0, z1, back=BAY_Y1):
    """The inside of the walls (front 3.2, sides 2.2, back to `back`), corners rounded to 2.5."""
    from cadlib import rrect
    return rrect(IX0, IX1, IY0, back, z0, z1, 2.5)


# --------------------------------------------------------------------------------------------- dial positions
def sel_xy(i):
    return W(i, *P.BTN_XY)


def led_xy(i):
    return [W(i, *p) for p in P.LED_XY]


# ======================================================================================================== BOLTS
NUT_Z = P.Z_TOP - P.BOLT_L + 0.8                           # nut's bottom: the bolt's tip is 0.8 below it


def nut_slot(x, y, ang):
    """An M3 nut's slot from the side, open toward ang (deg): the nut slides in flats first."""
    rc = P.NUT_AF / 3 ** 0.5
    hexa = SPoly([(rc * cos(radians(a)), rc * sin(radians(a))) for a in range(0, 360, 60)])
    shp = hexa.union(sbox(0, -P.NUT_AF / 2, 8.0, P.NUT_AF / 2))
    shp = affinity.translate(affinity.rotate(shp, ang, origin=(0, 0)), x, y)
    return poly_solid(shp, NUT_Z, NUT_Z + P.NUT_T)


def bolt_open_dir(x, y):
    """Which way a boss's nut slot opens: toward the open floor inside."""
    if y < 0:
        return 90.0 if abs(x) < 1 else (0.0 if x < 0 else 180.0)
    return -90.0 if abs(x) < 1 else 0.0


# ========================================================================================================= BASE
def module_base(i):
    """PCB rests and corner guides for module i (world)."""
    L = LOC(i)
    add = []
    for (x0, x1, y0, y1) in P.POSTS:
        add.append(L * box(x0, x1, y0, y1, P.Z_FLOOR - 0.1, -P.PCB_T))
    q, h, g = P.POCKET, 1.0, 1.2
    Wd, Lx = P.PCB_W, P.PCB_L
    locs = [(-q - g, -q, -q - g, 3.0), (-q - g, 3.5, -q - g, -q),
            (-q - g, -q, Wd - 3.5, Wd + q + g), (-q - g, 3.5, Wd + q, Wd + q + g),
            (Lx + q, Lx + q + g, Wd - 3.5, Wd + q + g), (Lx - 3.5, Lx + q + g, Wd + q, Wd + q + g),
            (Lx - 5.5, Lx - 4.4, -q - g, -q), (Lx - 2.1, Lx + q, -q - g, -q), (Lx + q, Lx + q + g, -q - g, 0.8)]
    # ^ the guide along the label edge has a gap where B's power wires pass under the board
    for (x0, x1, y0, y1) in locs:
        add.append(L * box(x0, x1, y0, y1, P.Z_FLOOR - 0.1, h))
    return add


def window_x(i):
    """World x range of a module's servo window (the three plugs, 0.7 mm round)."""
    oy = P.OUT_ROWS_Y[1]
    xa, _ = W(i, 0, oy - P.PLUG_W / 2 - 0.7)
    xb, _ = W(i, 0, oy + P.PLUG_W / 2 + 0.7)
    return min(xa, xb), max(xa, xb)


WIN_Z = (P.OUT_PIN_Z[0] - P.PLUG_H / 2 - 0.7, P.OUT_PIN_Z[2] + P.PLUG_H / 2 + 0.7)


# the wires lie on the floor between low ribs (world: x0, x1, y0, y1) -- see wiring()
WIRE_Y = 17.8                                              # the run behind the boards, A's IN pads to B's
POW_Y = 10.8                                                # B's IN pads to the male TRX plug's solder joints
RIB_H = 1.3


def wire_ribs():
    r = []
    xa = P.XP[0] + 3.0
    xb = P.XP[1] + 7.5
    r.append((P.XP[0] + 11.5, P.XP[1] + 3.5, WIRE_Y - 2.6, WIRE_Y - 1.8))
    r.append((xa, xb, WIRE_Y + 1.8, WIRE_Y + 2.6))
    r.append((P.XP[1] + 12.5, P.TRX_X[1] - 2.0, POW_Y - 2.2, POW_Y - 1.4))
    return r


def base():
    body = body_solid()
    b = body & box(X0 - 1, X1 + 1, Y0 - 1, Y1 + 1, P.Z_BOT - 1, P.Z_SPLIT)
    b -= inner_cavity(P.Z_FLOOR, P.Z_SPLIT + 1)
    # the back wall's inner half rises above the split; the lid's tongues hook under it
    b += box(IX0 + 2.6, IX1 - 2.6, BAY_Y1, BW_IN, P.Z_SPLIT - 0.01, BLIP_Z)
    for xt in P.TONGUES_X:
        b -= box(xt - P.TONGUE_LEN / 2 - 0.6, xt + P.TONGUE_LEN / 2 + 0.6, TONGUE_Y0 - 0.15, BW_IN + 0.01, *POCKET_Z)
    # the bay's front wall, up to just under the lid's top; the opening the TRX plugs reach through
    b += box(IX0 - 0.01, IX1 + 0.01, P.BAY_Y0, BAY_Y0, P.Z_BOT, P.Z_SPLIT)
    b += box(IX0 + 0.05, IX1 - 0.05, P.BAY_Y0, BAY_Y0, P.Z_SPLIT - 0.01, P.Z_CEIL - 0.2)
    b -= box(*PLUG_OPEN[:2], P.BAY_Y0 - 1, BAY_Y0 + 1, *PLUG_OPEN[2:])
    # the bay: no floor where the door is, a fixed floor (level with the door's top) under the lead and the plugs
    b -= box(IX0 - 0.01, P.DOOR_X1, BAY_Y0, BAY_Y1, P.Z_BOT - 1, GROOVE[1] + 0.01)        # square corners over the door
    b += box(P.DOOR_X1, IX1 + 0.01, BAY_Y0 - 0.01, BAY_Y1 + 0.01, P.Z_FLOOR - 0.01, P.Z_DOOR_TOP)
    # the door's grooves, its slot through the left wall, the fingernail slot over its latch
    g0, g1, gd = GROOVE
    b -= box(X0 - 1, P.DOOR_X1 + 0.6, BAY_Y0 - gd, BAY_Y0 + 0.01, g0, g1)
    b -= box(X0 - 1, P.DOOR_X1 + 0.6, BAY_Y1 - 0.01, BAY_Y1 + gd, g0, g1)
    b -= box(X0 - 1, IX0 + 0.01, BAY_Y0 - gd, BAY_Y1 + gd, P.Z_BOT - 1, g1)
    nw, nd, nh = LATCH["nail"]
    yc = (BAY_Y0 + BAY_Y1) / 2
    b -= box(X0 - 1, X0 + nd, yc - nw / 2, yc + nw / 2, g1 - 0.01, g1 + nh)
    # the pad the male TRX plug lies on in front of the bay
    b += box(42.2, PLUG_OPEN[1], 12.0, P.BAY_Y0 + 0.01, P.Z_FLOOR - 0.01,
             P.Z_DOOR_TOP - 0.05)
    # the servo windows: notches from the wall's top down to the plugs (the lid's tongues close them above)
    for i in range(2):
        xa, xb = window_x(i)
        b -= box(xa, xb, Y0 - 1, IY0 + 0.01, WIN_Z[0], P.Z_SPLIT + 1)
        for a in module_base(i):
            b += a
    # the bay's springs (the pack is pushed right and forward; the lid's spring pushes it down)
    b += spring_x(PACK_X[0], (BAY_Y0 + BAY_Y1) / 2)
    for xs in (-40.0, 0.0):
        b += spring_y(BAY_Y1, xs)
    # wire ribs on the floor
    for (x0, x1, y0, y1) in wire_ribs():
        b += box(x0, x1, y0, y1, P.Z_FLOOR - 0.01, P.Z_FLOOR + RIB_H)
    # bolt bosses with side nut slots
    for (x, y) in P.BOLTS:
        b += cyl(x, y, P.Z_FLOOR - 0.01, P.Z_SPLIT, 7.0)
        b -= cyl(x, y, P.Z_FLOOR + 0.6, P.Z_SPLIT + 1, P.M3_HOLE)
        b -= nut_slot(x, y, bolt_open_dir(x, y))
    b -= bottom_text(f"{P.NAME} {P.VERSION}", 3.0, 0.0, -6.0, P.Z_BOT, depth=0.4)
    b -= bottom_text("M3 x 10 FROM THE TOP", 2.4, 0.0, -11.0, P.Z_BOT, depth=0.4)
    for i in range(2):
        b -= _out_label(i)
    return b


def _out_label(i):
    """'OUT A' / 'OUT B' and the pin order on the front face, beside the window."""
    xa, xb = window_x(i)
    z = (WIN_Z[0] + WIN_Z[1]) / 2
    s = face_text_y(P.MODULES[i], 3.6, xb + 3.6, Y0, z + 0.2, depth=0.4)
    # pin order: '-' is the row nearest the LED side (world -x), 'S' toward the label side
    for name, by in zip(("-", "+", "S"), P.OUT_ROWS_Y):
        x, _ = W(i, 0, by)
        s += face_text_y(name, 2.0, x, Y0, WIN_Z[0] - 1.8, depth=0.4)
    return s


def spring_x(x_end, yc):
    """Leaf on the bay's left wall pushing the pack right (tip 1 mm into a pack of the listed length)."""
    z0, z1 = P.Z_DOOR_TOP + 1.5, P.Z_SPLIT - 0.1
    xw = IX0
    tip = x_end + 1.0
    root = box(xw - 0.01, xw + 1.2, yc - 9.0, yc - 7.0, z0, z1)
    dy, dx = 14.0, tip - (xw + 0.6)
    ang = degrees(atan2(dx, dy))
    leaf = Pos(xw + 0.6, yc - 7.0, z0) * Rot(0, 0, -ang) * box(-0.45, 0.45, 0, hypot(dx, dy), 0, z1 - z0)
    pad = box(tip - 1.0, tip, yc - 7.0 + dy - 1.2, yc - 7.0 + dy + 0.6, z0, z1)
    return (root + leaf + pad) & box(xw - 1, tip, yc - 20, yc + 20, z0 - 1, z1 + 1)


def spring_y(y_wall, xc):
    """Leaf on the bay's back wall pushing the pack forward."""
    z0, z1 = P.Z_DOOR_TOP + 1.5, P.Z_SPLIT - 0.1
    tip = PACK_Y[1] - 1.0
    root = box(xc - 9.0, xc - 7.0, y_wall - 1.2, y_wall + 0.01, z0, z1)
    dx, dy = 14.0, (y_wall - 0.6) - tip
    ang = degrees(atan2(dy, dx))
    leaf = Pos(xc - 7.0, y_wall - 0.6, z0) * Rot(0, 0, -ang) * box(0, hypot(dx, dy), -0.45, 0.45, 0, z1 - z0)
    pad = box(xc + 7.0 - 1.2, xc + 7.0 + 0.6, tip, tip + 1.0, z0, z1)
    return (root + leaf + pad) & box(xc - 20, xc + 20, tip, y_wall + 1, z0 - 1, z1 + 1)


# ========================================================================================================== LID
SEL_HOLE = 0.8                                             # the slot round the Select tongue


def sel_tongue(i):
    """The Select tongue's outline (shapely): from its root (toward the knob's front) to its pad over the switch.
    It runs along x, in front of the knob, inside the dead quarter the arm never reaches."""
    sx, sy = sel_xy(i)
    w = P.SEL_W
    return sbox(sx - P.SEL_LEN - 0.5, sy - w / 2, sx, sy + w / 2).union(disc2(sx, sy, P.SEL_PAD_D / 2))


def sel_root_x(i):
    return sel_xy(i)[0] - P.SEL_LEN


def bezel_outline():
    """The bezel in plan (shapely, centred on the pot): a ring with an ear at each bolt."""
    o = disc2(0, 0, P.BEZEL_R[1])
    for (r, a) in P.BEZEL_BOLTS:
        o = o.union(disc2(r * cos(radians(a)), r * sin(radians(a)), P.EAR_R)).union(
            sector(P.BEZEL_R[1] - 1.0, r, a - 6.0, a + 6.0))
    return o.difference(disc2(0, 0, P.BEZEL_R[0]))


def lid_module(i):
    """(adds, cuts) of the lid for module i."""
    add, cut = [], []
    px, py = P.pot_xy(i)
    zc, zt = P.Z_CEIL, P.Z_TOP
    keep = box(IX0 + 0.2, IX1 - 0.2, IY0 + 0.2, P.BAY_Y0 - 0.2, P.Z_DB - 5, zt + 5)      # inside the walls
    # the dial boss under the top: it carries the channel; a nut boss under each bezel bolt
    add.append(ring(px, py, P.Z_DB, zc + 0.01, 2 * P.DB_R, 21.0 - 0.2) & keep)
    for (r, a) in P.BEZEL_BOLTS:
        bx, by = px + r * cos(radians(a)), py + r * sin(radians(a))
        add.append(cyl(bx, by, P.Z_NB, zc + 0.01, P.NUT_BOSS_D) & keep)
    # the counterbore the bezel sits in, the channel the stops run in
    cut.append(poly_solid_h(affinity.translate(bezel_outline().buffer(0.15), px, py), ZB, zt + 1))
    cut.append(poly_solid(sector(P.CH[0], P.CH[1], *P.CH_ARC, px, py), P.Z_CHF, ZB + 0.01))
    for (r, a) in P.BEZEL_BOLTS:
        bx, by = px + r * cos(radians(a)), py + r * sin(radians(a))
        cut.append(cyl(bx, by, P.Z_NB - 1, zt + 1, P.M3_HOLE))
        cut.append(nut_slot_z(bx, by, bezel_nut_dir(bx), BNUT_Z))
    # the knob's bearing: a boss under the top, a thrust ring on it, the bayonet's notches
    add.append(ring(px, py, P.Z_ANN, zc + 0.01, 21.0, P.BEARING_D - 0.1))
    add.append(ring(px, py, zt - 0.01, zt + P.KNOB_Z0, 19.0, P.BEARING_D + 0.4))
    cut.append(cyl(px, py, P.Z_ANN - 1, zt + 2, P.BEARING_D))
    cut.append(cone(px, py, P.Z_ANN - 0.01, P.Z_ANN + 0.5, P.BEARING_D + 1.0, P.BEARING_D))
    for (ac, aw) in P.LUGS:
        a = ac + (P.INSERT_ANG - 90.0)
        wd = aw + 2 * degrees(0.3 / P.LUG_R)
        cut.append(poly_solid(sector(0, P.LUG_R + 0.3, a - wd / 2, a + wd / 2, px, py), P.Z_ANN - 1, zt + 1))
    # LEDs: open holes over them (the bezel has its own, 0.4 mm smaller); the Select stem's hole
    for (lx, ly) in led_xy(i):
        cut.append(cyl(lx, ly, P.Z_DB - 1, zt + 1, P.LED_HOLE + 0.4))
    sx, sy = sel_xy(i)
    cut.append(cyl(sx, sy, P.Z_DB - 1, zt + 1, 4.2))
    # hold-downs over the PCB (0.3 mm above it)
    for (bx, by, d) in P.PILLARS:
        x, y = W(i, bx, by)
        add.append(cyl(x, y, 0.3, zc + 0.01, d))
    return add, cut


def bezel_nut_dir(bx):
    """Which way a bezel bolt's nut slot opens (world deg): toward the middle for the inner bolts, else forward."""
    return (0.0 if bx < 0 else 180.0) if abs(bx) < 30 else 270.0


BNUT_Z = ZB - 2.0 - P.NUT_T                                  # the bezel bolts' nuts: 2 mm of boss above them


def nut_slot_z(x, y, ang, z0):
    rc = P.NUT_AF / 3 ** 0.5
    hexa = SPoly([(rc * cos(radians(a)), rc * sin(radians(a))) for a in range(0, 360, 60)])
    shp = hexa.union(sbox(0, -P.NUT_AF / 2, 8.0, P.NUT_AF / 2))
    shp = affinity.translate(affinity.rotate(shp, ang, origin=(0, 0)), x, y)
    return poly_solid(shp, z0, z0 + P.NUT_T)


def lid():
    body = body_solid()
    lid_ = body & box(X0 - 1, X1 + 1, Y0 - 1, Y1 + 1, P.Z_SPLIT, P.Z_TOP + 1)
    # hollow under the top: inside the skirt (3.2 at the front, 2.2 at the sides, behind the back wall's inner half)
    from cadlib import rrect
    lid_ -= rrect(IX0, IX1, IY0, LID_BACK_IN, P.Z_SPLIT - 1, P.Z_CEIL, 2.5)
    # the back wall's inner half sits in here; the tongues hook under it
    for xt in P.TONGUES_X:
        lid_ += box(xt - P.TONGUE_LEN / 2, xt + P.TONGUE_LEN / 2, TONGUE_Y0, LID_BACK_IN + 0.01, *TONGUE_Z)
    # lips inside the side walls (they keep the lid square on the base)
    for xs in (IX0 + 0.15, IX1 - 1.15):
        lid_ += box(xs, xs + 1.0, -16.0, 19.0, P.Z_SPLIT - 1.8, P.Z_CEIL + 0.01)          # hangs from the top
    # the window tongues close the servo windows above the plugs
    for i in range(2):
        xa, xb = window_x(i)
        lid_ += box(xa + 0.15, xb - 0.15, Y0 + 0.3, IY0, WIN_Z[1] + 0.15, P.Z_SPLIT + 0.01)
    adds, cuts = [], []
    for i in range(2):
        a, c = lid_module(i)
        adds += a
        cuts += c
    # bolt bosses (they sit on the base's bosses) and countersunk holes
    for (x, y) in P.BOLTS:
        adds.append(cyl(x, y, P.Z_SPLIT, P.Z_CEIL + 0.01, 7.0))
        cuts.append(cyl(x, y, P.Z_SPLIT - 1, P.Z_TOP + 1, P.M3_HOLE))
        cuts.append(cone(x, y, P.Z_TOP - (P.M3_CSK - P.M3_HOLE) / 2 - 0.01, P.Z_TOP + 0.01, P.M3_HOLE - 0.02,
                         P.M3_CSK + 0.02))
    # over the bay: the stop at the pack's right end, the spring that pushes the pack down
    adds.append(box(STOP_X, STOP_X + 1.6, BAY_Y0 + 4.0, BAY_Y1 - 4.0, P.Z_DOOR_TOP + 12.2, P.Z_CEIL + 0.01))
    for xs in (-45.0, -5.0):
        adds.append(top_spring(xs, (BAY_Y0 + BAY_Y1) / 2))
    for a in adds:
        lid_ += a
    for c in cuts:
        lid_ -= c
    lid_ -= top_marks()
    return lid_


def top_spring(x0, yc):
    """A leaf hanging from the bay's ceiling, its tip 0.4 mm into the top of a pack of the listed height."""
    zc = P.Z_CEIL
    tip = P.Z_DOOR_TOP + P.BATT_H - 0.4
    L = 16.0
    ang = degrees(atan2(zc - 0.4 - tip, L))
    leaf = Pos(x0, yc, zc - 0.4) * Rot(0, ang, 0) * box(0, L / cos(radians(ang)), -4.0, 4.0, -0.9, 0)
    leaf &= box(x0 - 1, x0 + L + 1, yc - 5, yc + 5, tip - 0.1, zc + 0.5)
    root = box(x0 - 2.0, x0 + 0.6, yc - 4.0, yc + 4.0, zc - 1.3, zc + 0.01)
    return root + leaf                                       # no pad: it would start in mid-air when printed


def top_marks():
    """Engraving on the lid's top: 1000 / 1500 / 2000 by each bezel, A / B, the name, how to set a stop."""
    zt = P.Z_TOP
    cuts = []
    for i in range(2):
        px, py = P.pot_xy(i)
        cuts.append(text_cut(str(P.label_us(1500)), 2.6, px, py + 28.6, zt, 0.4))
        for us, sgn in ((1000, 1), (2000, -1)):
            a = radians(P.ang_of_us(us) + sgn * 8.0)
            cuts.append(text_cut(str(P.label_us(us)), 2.0, px + 28.3 * cos(a), py + 28.3 * sin(a), zt, 0.4))
        cuts.append(text_cut(P.MODULES[i], 7.0, px, py + 38.0, zt, 0.6))
    cuts.append(text_cut(P.NAME, 4.2, 0.0, 51.0, zt, 0.5))
    cuts.append(text_cut("PRESS A RED STOP DOWN, SLIDE IT, LET GO", 2.0, 0.0, 44.5, zt, 0.4))
    return union(cuts)


# ========================================================================================================= DOOR
def door(hook=True):
    """Sliding battery door, flush with the body: tongues in the bay's grooves; a hook on a flexible tab clicks in
    behind the left wall. To open: a fingernail in the slot in the left face pushes the tab's end down; slide left."""
    z0, z1 = P.Z_DOOR_BOT, P.Z_DOOR_TOP
    c = 0.2
    xl, xr = X0, P.DOOR_X1 - 0.25
    d = box(xl, xr, BAY_Y0 + c, BAY_Y1 - c, z0, z1)
    d += box(xl, xr, BAY_Y0 - GROOVE[2] + c, BAY_Y1 + GROOVE[2] - c, z1 - 1.3, z1)
    Lt = LATCH
    yc, w = (BAY_Y0 + BAY_Y1) / 2, Lt["w"]
    for ys in (yc - w / 2 - Lt["slot"], yc + w / 2):
        d -= box(xl - 1, IX0 + Lt["len"], ys, ys + Lt["slot"], z0 - 1, z1 + 1)
    d -= box(xl - 1, IX0 + Lt["len"] - 2.0, yc - w / 2, yc + w / 2, z0 - 1, z1 - Lt["t"])
    h0, h1 = Lt["hook"]
    if hook:
        pts = [(IX0 + h0 + Lt["ramp"], z1 - 0.01), (IX0 + h0, z1 + Lt["hook_h"]), (IX0 + h1, z1 + Lt["hook_h"]),
               (IX0 + h1, z1 - 0.01)]
        d += hook_solid(pts, yc - w / 2 + 1.0, yc + w / 2 - 1.0)
    d &= outline(z0 - 1, z1 + 3, 0.0)                         # its end follows the body's rounded corner
    # outside: grip ridges by the end, the pack's name, how to open
    for k in range(5):
        xg = xl + 6.0 + 2.2 * k
        d -= box(xg, xg + 0.9, BAY_Y0 + 4.0, yc - w / 2 - 2.0, z0 - 1, z0 + 0.5)
        d -= box(xg, xg + 0.9, yc + w / 2 + 2.0, BAY_Y1 - 4.0, z0 - 1, z0 + 0.5)
    d -= bottom_text("7.2V NiMH  TRX", 3.4, -10.0, yc, z0)
    d -= bottom_text("PUSH TAB UP, SLIDE LEFT", 2.6, -10.0, yc - 7.0, z0)
    return d


def hook_solid(pts_xz, y0, y1):
    """The outline pts_xz (x, z) extruded from y0 to y1."""
    face = Polygon(*pts_xz, align=None)
    pl = Plane(origin=(0, 0, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))   # sketch x = world x, sketch y = world z
    sol = pl * extrude(face, y1 - y0)
    bb = sol.bounding_box()
    return Pos(0, y0 - bb.min.Y, 0) * sol


# ================================================================================================= DIAL PARTS
def arm_shape():
    """The arm in the knob frame (pointer along +y): flat radial sides ARM_HALF from the pointer where it meets the
    stops (r ARM_FACE_R0 to ARM_R), a 4 mm root inside."""
    face = sector(P.ARM_FACE_R0 - 0.5, P.ARM_R, 90.0 - P.ARM_HALF, 90.0 + P.ARM_HALF)
    root = sbox(-P.ARM_ROOT_W / 2, 6.0, P.ARM_ROOT_W / 2, P.ARM_FACE_R0)
    return unary_union([face, root]).intersection(disc2(0, 0, P.ARM_R)).difference(disc2(0, 0, 6.0))


@lru_cache(None)
def knob_local():
    """The knob, one piece: grip, arm, spigot with two bayonet lugs, the recess with two tongues for the disc."""
    zb = T + P.KNOB_Z0
    r = P.KNOB_D / 2
    k = cyl(0, 0, zb, T + P.KNOB_H, P.KNOB_D)
    k = fillet(k.edges().group_by(Axis.Z)[-1], 1.0)
    k += poly_solid(arm_shape(), T + P.ARM_Z[0], T + P.ARM_Z[1])
    k += cyl(0, 0, P.Z_ANN - 0.2 - P.LUG_H, zb + 0.01, P.SPIGOT_D)
    for (ac, aw) in P.LUGS:
        k += poly_solid(sector(P.SPIGOT_D / 2 - 0.3, P.LUG_R, ac - aw / 2, ac + aw / 2), P.Z_ANN - 0.2 - P.LUG_H,
                        P.Z_ANN - 0.2)
    k -= cyl(0, 0, P.Z_ANN - 5, T + P.KNOB_H + 1, P.BORE_D)
    k -= cyl(0, 0, T + P.FLOOR_Z, T + P.KNOB_H + 1, P.RECESS_D)
    for s in (1, -1):                                       # the tongues on the recess's floor (along y)
        y0, y1 = sorted((s * P.BORE_D / 2, s * 8.9))
        k += box(-P.TONGUE_W / 2, P.TONGUE_W / 2, y0, y1, T + P.FLOOR_Z - 0.01, T + P.FLOOR_Z + P.TONGUE_H)
    for n in range(24):                                     # flutes on the grip, above the arm
        a = radians(7.5 + 15 * n)
        k -= cyl(r * cos(a), r * sin(a), T + P.ARM_Z[1] + 0.6, T + P.KNOB_H + 1, 1.3)
    # the pointer line along the arm and over the grip's rim
    k -= box(-0.3, 0.3, 13.0, P.ARM_R - 0.5, T + P.ARM_Z[1] - 0.4, T + P.ARM_Z[1] + 1)
    k -= box(-0.35, 0.35, r - 2.0, r + 1, T + P.KNOB_H - 0.5, T + P.KNOB_H + 1)
    return k


@lru_cache(None)
def disc_local():
    """The coupling's middle: slides along y on the knob's tongues (slot underneath), carries tongues along x for the
    driver."""
    z0, z1 = T + P.DISC_Z[0], T + P.DISC_Z[1]
    d = cyl(0, 0, z0, z1, P.DISC_D)
    d -= box(-P.SLOT_W / 2, P.SLOT_W / 2, -10, 10, z0 - 1, z0 + P.SLOT_H)
    hx = P.DRV_D / 2 + P.FLOAT + 0.2                         # the shank slides along x in the hole
    hy = P.DRV_D / 2 + 0.2
    hole = sbox(-hx + hy, -hy, hx - hy, hy).union(disc2(hx - hy, 0, hy)).union(disc2(-hx + hy, 0, hy))
    d -= poly_solid(hole, z0 - 1, z1 + 3)
    for s in (1, -1):
        x0, x1 = sorted((s * hx, s * (P.DISC_D / 2 - 0.2)))
        d += box(x0, x1, -P.TONGUE_W / 2, P.TONGUE_W / 2, z1 - 0.01, z1 + P.TONGUE_H)
    d -= text_cut("TOP", 1.4, 0, 6.0, z1, 0.3)
    return d


def land_bore(z0, z1):
    """The driver's bore: relieved, with LANDS lands that grip the knurl (LAND_INT a side)."""
    b = cyl(0, 0, z0, z1, P.SHAFT_D + 0.45)
    for n in range(P.LANDS):
        a = 360.0 / P.LANDS * n
        land = Pos(0, 0, 0) * Rot(0, 0, a) * box(P.SHAFT_D / 2 - P.LAND_INT, P.SHAFT_D / 2 + 0.6, -0.5, 0.5, z0 - 0.1,
                                                 z1 + 0.1)
        b -= land
    return b


@lru_cache(None)
def driver_local():
    """Pushed onto the pot's shaft; its flange's slot takes the disc's tongues. The coin slot turns the pot when
    the driver is pulled up 2 mm (to set the pointer to the pot)."""
    z0, z1 = P.DRV_Z0, T + P.FLANGE_Z[0]
    d = cyl(0, 0, z0, z1 + 0.01, P.DRV_D)
    d += cyl(0, 0, z1, T + P.FLANGE_Z[1], P.FLANGE_D)
    d -= box(-12, 12, -P.SLOT_W / 2, P.SLOT_W / 2, z1 - 0.01, z1 + P.SLOT_H)
    d -= land_bore(z0 - 1, P.DRV_BORE_TOP)
    d -= cone(0, 0, z0 - 0.01, z0 + 0.6, P.SHAFT_D + 1.4, P.SHAFT_D + 0.2)
    zt = T + P.FLANGE_Z[1]
    d -= box(-5.5, 5.5, -0.6, 0.6, zt - 0.8, zt + 1)           # coin slot, along x
    d -= cyl(0, 6.0, zt - 0.4, zt + 1, 1.2)                     # a dot on the pointer's side
    return d


SEL_HOLE = 0.8


@lru_cache(None)
def bezel_local():
    """The bezel (one per knob, centred on the pot): the channel's lid with the slot the stops' necks run in, a row of
    teeth under each edge of the slot, the scale on top, the LED holes and letters, the Select tongue, two ears with
    countersunk holes."""
    zb, zt = ZB, T
    b = poly_solid_h(bezel_outline(), zb, zt)
    # teeth under the slot's edges, on the ticks (25 us apart), wherever a stop's foot can be
    k0 = int((90.0 - P.CH_ARC[0]) / P.STEP_DEG) + 1
    k1 = int((P.CH_ARC[1] - 90.0) / P.STEP_DEG) + 1
    teeth = []
    for k in range(-k0, k1 + 1):
        a = 90.0 + k * P.STEP_DEG
        if P.CH_ARC[0] + P.TOOTH_W / 2 <= a <= P.CH_ARC[1] - P.TOOTH_W / 2:
            for (r0, r1) in ((P.CH[0] + 0.15, P.SLOT[0] - 0.05), (P.SLOT[1] + 0.05, P.CH[1] - 0.15)):
                teeth.append(sector(r0, r1, a - P.TOOTH_W / 2, a + P.TOOTH_W / 2))
    b += poly_solid_h(unary_union(teeth), zb - P.TOOTH_H, zb + 0.05)
    b -= poly_solid(sector(*P.SLOT, *P.SLOT_ARC), zb - 1, zt + 1)
    assert b.volume > 3000, ("bezel boolean failed", b.volume)
    for (r, a) in P.BEZEL_BOLTS:
        x, y = r * cos(radians(a)), r * sin(radians(a))
        b -= cyl(x, y, zb - 1, zt + 1, P.M3_HOLE)
        b -= cone(x, y, zt - (P.M3_CSK - P.M3_HOLE) / 2 - 0.01, zt + 0.01, P.M3_HOLE - 0.02, P.M3_CSK + 0.02)
    # LEDs and the Select tongue (positions relative to the pot, the same for A and B)
    rel = lambda xy: (xy[0] - P.XP[0], xy[1] - P.POT_Y)                        # noqa: E731
    for (lx, ly), name in zip((rel(q) for q in led_xy(0)), P.LED_LETTERS):
        b -= cyl(lx, ly, zb - 1, zt + 1, P.LED_HOLE)
        b -= cone(lx, ly, zt - 0.4, zt + 0.01, P.LED_HOLE, P.LED_HOLE + 0.8)
        b -= text_cut(name, 2.0, lx, ly + 3.0, zt, 0.4)
    sx, sy = rel(sel_xy(0))
    w = P.SEL_W
    tng = sbox(sx - P.SEL_LEN - 0.5, sy - w / 2, sx, sy + w / 2).union(disc2(sx, sy, P.SEL_PAD_D / 2))
    xr = sx - P.SEL_LEN
    slot = tng.buffer(SEL_HOLE).difference(tng).difference(sbox(xr - 30, sy - 20, xr + 0.3, sy + 20))
    b -= poly_solid_h(slot, zb - 1, zt + 1)
    thin = tng.intersection(sbox(xr + 0.3, sy - 10, sx + 10, sy + 10)).difference(disc2(sx, sy, 1.45))
    b -= poly_solid_h(thin, zb - 1, zt - P.SEL_T)
    b += cyl(sx, sy, P.BTN_TOP + P.SEL_GAP, zt - P.SEL_T + 0.01, 3.0)
    b += Pos(sx, sy, zt - 0.01) * cone(0, 0, 0, 0.5, P.SEL_PAD_D - 0.6, P.SEL_PAD_D - 1.6)
    b -= text_cut("SELECT", 1.7, sx - 0.3, sy - 4.3, zt, 0.4)
    ai = radians(P.INSERT_ANG)
    for da in (-1.2, 1.2):                                   # the knob goes in with its arm here: a double tick
        a2 = ai + radians(da)
        b -= Pos(24.6 * cos(a2), 24.6 * sin(a2), zt - 0.4) * Rot(0, 0, degrees(a2)) * box(-1.2, 1.2, -0.2, 0.2, 0, 1)
    # the scale: a tick every 50 us, longer every 100 and 250
    for us in range(1000, 2001, 50):
        a = radians(P.ang_of_us(us))
        r0 = P.SLOT[1] + 0.5
        r1 = 25.6 if us % 250 == 0 else 25.0 if us % 100 == 0 else 24.5
        L = r1 - r0
        b -= Pos((r0 + L / 2) * cos(a), (r0 + L / 2) * sin(a), zt - 0.4) * Rot(0, 0, degrees(a)) * \
            box(-L / 2, L / 2, -0.25, 0.25, 0, 1)
    assert b.volume > 3000 and len(b.solids()) == 1, ("bezel boolean failed", b.volume, len(b.solids()))
    return b


STOP_Z = (ZB - P.TOOTH_H - 1.5, ZB - P.TOOTH_H)             # the stop's foot (its teeth on top, up to ZB)


@lru_cache(None)
def stop_local(springs=True):
    """A stop, centred on 90 deg (pointing +y), locked: the foot under the bezel with three teeth each side of the
    neck, the neck up through the slot into the button (the arm meets its flat side; you press its top); two crossed
    leaf springs under the foot (drawn undeflected: their tips SPRING_PRE into the channel's floor)."""
    f0, f1 = STOP_Z
    h = P.FOOT_HALF
    s = poly_solid(sector(*P.FOOT, 90 - h, 90 + h), f0, f1)
    teeth = []
    for j in (-1, 0, 1):
        a = 90.0 + j * P.STEP_DEG
        for (r0, r1) in ((P.FOOT[0], P.SLOT[0] - 0.1), (P.SLOT[1] + 0.1, P.FOOT[1])):
            teeth.append(sector(r0, r1, a - P.TOOTH_W / 2, a + P.TOOTH_W / 2))
    s += poly_solid_h(unary_union(teeth), f1 - 0.01, ZB)
    bh = P.BTN_HALF
    s += poly_solid(sector(*P.NECK, 90 - bh, 90 + bh), f1 - 0.01, T + 4.6)
    s -= box(-0.25, 0.25, P.NECK[0] - 1, P.NECK[1] + 1, T + 4.2, T + 5)           # its pointer line
    if springs:
        tip_z = P.Z_CHF - P.SPRING_PRE
        L = P.SPRING_L
        drop = f0 - (tip_z + P.SPRING_T)
        ang = degrees(atan2(drop, L))
        for (r0, r1, sgn) in ((P.FOOT[0] + 0.4, P.FOOT[0] + 2.9, 1), (P.FOOT[1] - 2.9, P.FOOT[1] - 0.4, -1)):
            rm = (r0 + r1) / 2
            x_root = sgn * (L / 2)                           # along the tangent at 90 deg: x
            leaf = box(0, L / cos(radians(ang)) + 0.3, -(r1 - r0) / 2, (r1 - r0) / 2, -P.SPRING_T, 0)
            leaf = Pos(x_root, rm, f0 + 0.01) * Rot(0, 0, 0 if sgn < 0 else 180) * Rot(0, ang, 0) * leaf
            leaf &= box(-L / 2 - 0.01, L / 2 + 0.01, r0 - 1, r1 + 1, tip_z, f0 + 0.02)
            s += leaf
    return s


# ===================================================================================================== ASSEMBLY
DEFAULT_LIMITS = (1150, 1850)


def stop_at(i, us, side, springs=True):
    return DIAL(i, P.stop_ang(us, side) - 90.0) * stop_local(springs)


def moving(i, us=1500, off=(0.0, 0.0)):
    """The turning parts of module i at a pulse width. off = (dx, dy): how far the pot's axis is from the knob's (the
    coupling takes it up). In the knob's frame the disc slides along y in the knob and the driver along x on the disc,
    so the disc takes the offset's y part and the driver (on the pot) all of it."""
    a = psi(us)
    ca, sa = cos(radians(a)), sin(radians(a))
    dx, dy = off
    u = dx * ca + dy * sa                                    # the offset in the knob's frame (x along its slot)
    v = -dx * sa + dy * ca
    dxd, dyd = -v * sa, v * ca                               # the disc follows the pot along the knob's y only
    return {"knob": DIAL(i, a) * knob_local(),
            "disc": DIAL(i, a, dxd, dyd) * disc_local(),
            "driver": DIAL(i, a, dx, dy) * driver_local()}


def fixed_small(i, lim=DEFAULT_LIMITS):
    return {"bezel": DIAL(i) * bezel_local(), "stop_min": stop_at(i, lim[0], "min"), "stop_max": stop_at(i, lim[1], "max")}


# ======================================================================================================= WIRING
def wbox(p0, p1, r):
    """A square 'wire' of half-size r from point p0 to p1 (axis-aligned run)."""
    (x0, y0, z0), (x1, y1, z1) = p0, p1
    return box(min(x0, x1) - r, max(x0, x1) + r, min(y0, y1) - r, max(y0, y1) + r, min(z0, z1) - r, max(z0, z1) + r)


def wire_path(pts, r):
    return union(wbox(pts[k], pts[k + 1], r) for k in range(len(pts) - 1))


def pads(i):
    """World (x, y) of a module's IN pads '-' and '+' (underneath the PCB)."""
    return [W(i, P.IN_PAD_X, P.IN_ROWS_Y[0]), W(i, P.IN_PAD_X, P.IN_ROWS_Y[1])]


def wiring():
    w = {}
    w["battery"] = box(PACK_X[0], PACK_X[1], PACK_Y[0], PACK_Y[1], P.Z_DOOR_TOP, P.Z_DOOR_TOP + P.BATT_H)
    tx0, tx1 = P.TRX_X
    w["trx"] = box(tx0, tx1, TRX_Y0, TRX_Y1, TRX_Z0, TRX_Z0 + P.TRX_POCKET[2])
    zm = TRX_Z0 + P.TRX_POCKET[2] / 2
    xm = (tx0 + tx1) / 2
    # the pack's lead: out of the middle of its right end, along the gap, behind the plugs, into the female's end
    lr = P.LEAD_D / 2
    ym = (PACK_Y[0] + PACK_Y[1]) / 2
    xg = STOP_X + 4.0
    yb = (TRX_Y1 + BAY_Y1) / 2
    lead = []
    for dz in (-lr, lr):
        z = zm + dz
        lead.append(wire_path([(PACK_X[1] + lr, ym, z), (xg, ym, z), (xg, yb, z), (xm, yb, z), (xm, TRX_Y1 + lr, z)],
                              lr - 0.02))
    w["battery_lead"] = union(lead)
    # the male plug's solder joints (heat-shrunk), then the 20 AWG pair to B's IN pads underneath, and the A-B pair
    rw = 0.85
    zf = P.Z_FLOOR + rw + 0.02
    pw = [box(xm - 2.5, xm + 2.5, TRX_Y0 - P.TRX_STUB, TRX_Y0 + 0.05, zm - 2.5, zm + 2.5)]
    (bmx, bmy), (bpx, bpy) = pads(1)
    yj = TRX_Y0 - P.TRX_STUB
    for (dx, (px, py)) in ((-1.0, (bpx, bpy)), (1.0, (bmx, bmy))):
        x = xm + dx
        pw.append(wire_path([(x, yj + 0.5, zm), (x, POW_Y, zm), (x, POW_Y, zf), (px, POW_Y, zf),
                             (px, py, zf), (px, py, -P.PCB_T - rw)], rw))
    w["power_wires"] = union(pw)
    jw = []
    (amx, amy), (apx, apy) = pads(0)
    for (dy, (ax, ay), (bx, by)) in ((-0.95, (amx, amy), (bmx, bmy)), (0.95, (apx, apy), (bpx, bpy))):
        y = WIRE_Y + dy
        jw.append(wire_path([(ax, ay, -P.PCB_T - rw), (ax, ay, zf), (ax, y, zf), (bx + 0.0, y, zf), (bx, by + 0.0, zf),
                             (bx, by, -P.PCB_T - rw)], rw))
    w["jumper_wires"] = union(jw)
    return w


# ======================================================================================================= EXPORT
FLIP = ("lid", "driver", "bezel")                            # printed top down


def print_orient(name, shape):
    s = shape
    if name in FLIP:
        s = Rot(180, 0, 0) * s
    bb = s.bounding_box()
    return Pos(-(bb.min.X + bb.max.X) / 2, -(bb.min.Y + bb.max.Y) / 2, -bb.min.Z) * s


KIT_PARTS = {
    "base": (lambda: base(), 1, "body colour", "the bottom: floor, walls, battery bay with the door's grooves and the "
             "pack's springs, PCB rests and guides, servo windows, the TRX plug's pad, wire ribs, five nut slots"),
    "lid": (lambda: lid(), 1, "body colour", "the top: the knobs' bearings, the two channels the stops run in, the "
            "bezels' seats and nut slots, LED holes, labels, the bay's stop and spring, three tongues at the back"),
    "door": (lambda: door(), 1, "tough", "battery door with the latch tab"),
    "knob": (lambda: knob_local(), 2, "accent colour", "the knob: grip, arm (pointer and stop), bayonet lugs"),
    "disc": (lambda: disc_local(), 2, "tough", "the coupling's middle disc ('TOP' up)"),
    "driver": (lambda: driver_local(), 2, "tough", "pushed onto the pot's shaft; its flange shows in the knob"),
    "bezel": (lambda: bezel_local(), 2, "body colour", "the ring round each knob: the stops' slot and teeth, the scale, "
              "LED holes, the Select tongue"),
    "stop": (lambda: stop_local(), 6, "red", "stop (4 used, 2 spare): press down, slide, let go"),
}
CRITICAL = {                                                 # faces that must not get supports
    "base": "PCB rests, guides, door grooves, nut slots, the tongue pockets (all face up; supports only under the floor)",
    "lid": "the bearing and its notches, pin holes, the Select stems, nut-free bosses (all face up)",
    "door": "tongues, latch hook (face up)",
    "knob": "the recess, its tongues, the spigot's outside",
    "disc": "the slot, the tongues",
    "driver": "the bore and its lands, the flange's slot (flange down: they face up)",
    "bezel": "the teeth under the slot, the Select stem (top down: they face up)",
    "stop": "the teeth on its foot (as modelled: supports only under the springs' tips and the tab)",
}
PLATES = {k: 2 if k in ("base", "door", "knob", "driver") else 1 for k in CRITICAL}


def clean_stl(f):
    import trimesh
    m = trimesh.load(str(f))
    m.merge_vertices()
    if not m.is_watertight:
        m = trimesh.load(str(f))
        m.merge_vertices(digits_vertex=4)
    m.remove_unreferenced_vertices()
    assert m.is_watertight, f
    m.export(str(f))


def export_kit(names=None, built=None):
    KIT.mkdir(exist_ok=True)
    info = {}
    built = built or {}
    for name, (fn, n, mat, what) in KIT_PARTS.items():
        if names and name not in names:
            continue
        s = print_orient(name, built[name] if name in built else fn())
        f = KIT / f"{name}.stl"
        big = name in ("base", "lid", "door")
        export_stl(s, str(f), tolerance=0.02 if big else 0.01, angular_tolerance=0.2 if big else 0.1)
        clean_stl(f)
        bb = s.bounding_box()
        info[name] = dict(count=n, material=mat, what=what, size_mm=[round(bb.size.X, 1), round(bb.size.Y, 1),
                                                                    round(bb.size.Z, 1)], volume_ml=round(s.volume / 1000, 2))
        print("kit", name, info[name]["size_mm"], info[name]["volume_ml"], flush=True)
    return info


def write_print_list(info):
    rows = []
    for k, (name, d) in enumerate(info.items(), 1):
        sx, sy, sz = d["size_mm"]
        rows.append(f"| {k} | `{name}.stl` | {d['count']} | {PLATES.get(name, 1)} | {d['material']} | "
                    f"{sx} x {sy} x {sz} | {d['volume_ml']} ml | {CRITICAL[name]} | {d['what']} |")
    total = sum(d["count"] * d["volume_ml"] for d in info.values())
    text = f"""# Analog Servo Tester {P.VERSION} "Track": print list

**{P.VERSION} Track is not printed yet.** It is an alternative to v8 "Pins" (same box, battery and coupling; captive
sliding stops instead of loose pins). Generated by `track/cad/servo_tester.py` (rebuild instead of editing). Units: mm.
Every STL is one closed solid, already in its printing pose: lay it on the plate **as exported** (flat; the
first-named face down).

Printer: Saturn 4 Ultra 16K (plate 211.68 x 118.37, Z 220), lift **5 mm** on supports, **Light** preset, mode
**+Platform** (supports grow only from the plate). Plate 1 = `lid` + the two `bezel`s + the `stop`s + the `disc`s,
plate 2 = `base` + `door` + the `knob`s + the `driver`s. No clear resin: every part is opaque.

| # | File | Print | Plate | Resin | Size as printed | Volume each | No supports on | What it is |
|---|---|---|---|---|---|---|---|---|
""" + "\n".join(rows) + f"""

Resin: about **{total:.0f} ml** in all.

Poses: `base` floor down; `lid` top down; `door` outside down; `bezel` top down; `knob` as it sits (spigot down);
`disc` as it sits ('TOP' up); `driver` flange down; `stop` as it sits (springs down: supports only under the springs'
tips and under the tab).

After washing: clear the bearing and its notches, the channels, the bezels' slots and teeth, the stops' teeth, the
driver's bore, the disc's slot and the nut slots with a pick; cure. Tough resin for the knob, disc, driver, stops and
door. Hardware, M3 only: 9 x M3 x 10 countersunk bolts from the top (5 hold the lid, 2 each bezel) into 9 M3 nuts held
in slots (5 in the base, 4 in the lid). Nothing threads into the plastic.
"""
    (KIT / "PRINT_LIST.md").write_text(text)


if __name__ == "__main__":
    import time
    t0 = time.time()
    (OUT / "parts").mkdir(parents=True, exist_ok=True)
    for f in (OUT / "parts").glob("*.stl"):
        f.unlink()
    built = {}
    for k, fn in (("base", base), ("lid", lid), ("door", door)):
        built[k] = fn()
        export_stl(built[k], str(OUT / "parts" / f"{k}.stl"), tolerance=0.02, angular_tolerance=0.2)
        print(k, round(time.time() - t0, 1), "s", flush=True)
    for i in range(2):
        m = P.MODULES[i]
        for k, v in {**moving(i), **fixed_small(i)}.items():
            export_stl(v, str(OUT / "parts" / f"{k}_{m}.stl"), tolerance=0.01, angular_tolerance=0.15)
        for k, v in board(i).items():
            export_stl(v, str(OUT / "parts" / f"board_{k}_{m}.stl"), tolerance=0.03, angular_tolerance=0.2)
        export_stl(plugs(i), str(OUT / "parts" / f"plug_{m}.stl"))
    for k, v in wiring().items():
        export_stl(v, str(OUT / "parts" / f"{k}.stl"), tolerance=0.03, angular_tolerance=0.2)
    info = export_kit(built=built)
    (OUT / "kit.json").write_text(json.dumps(info, indent=1))
    write_print_list(info)
    print("done", round(time.time() - t0, 1), "s")
