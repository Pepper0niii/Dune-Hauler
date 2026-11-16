"""Analog Servo Tester: a flat slab for two CCPM servo testers, each with adjustable hard stops, the battery along one edge.

    python cad/servo_tester.py     builds every part, writes print_kit/*.stl and out/parts/ (the parts in place)

Per tester (one "module"), all at the height of the pot shaft (the tester's black knob is pulled off):
    dial K --+-- rack (the stop): a fin on the rack is blocked by the MIN / MAX sliders in the lane on top
             +-- idler I -- pot gear P on the pot shaft (a follower: no stop force ever reaches the pot)
Dial clockwise = pot clockwise = fin to the right = longer pulse. All numbers: params.py.
"""
import json
import sys
from functools import lru_cache
from math import cos, sin, radians, degrees, atan2, hypot, pi
from pathlib import Path

from build123d import (Align, Axis, Box, Cylinder, Cone, Plane, Polygon, Pos, Rot, RectangleRounded, Text, Circle,
                       extrude, mirror, export_stl, Compound, Location, fillet, chamfer, Sketch)
from shapely import affinity

sys.path.insert(0, str(Path(__file__).resolve().parent))
import params as P  # noqa: E402
import gears as G  # noqa: E402
from cadlib import box, cyl, cone, poly_solid, rrect, face_text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
KIT = ROOT / "print_kit"
CEN = (Align.CENTER, Align.CENTER, Align.MIN)


def LOC(i):
    """Board frame of module i -> world."""
    return Pos(P.TX, P.TY[i], 0) * Rot(0, 0, 180)


def W(i, x, y):
    """A board point of module i in the world."""
    return P.TX - x, P.TY[i] - y


def text_cut(s, size, x, y, z_top, depth=0.5, rot=0.0):
    t = extrude(Text(s, size, font_path=P.FONT, align=(Align.CENTER, Align.CENTER)), depth + 0.5)
    return Pos(x, y, z_top - depth) * Rot(0, 0, rot) * t


def bottom_text(s, size, x, y, z_face, depth=0.5, rot=0.0):
    t = extrude(Text(s, size, font_path=P.FONT, align=(Align.CENTER, Align.CENTER)), depth + 0.5)
    return Plane(origin=(x, y, z_face + depth), x_dir=(cos(radians(rot)), sin(radians(rot)), 0), z_dir=(0, 0, -1)) * t


def union(items):
    s = None
    for it in items:
        if it is None:
            continue
        s = it if s is None else s + it
    return s


# ======================================================================================================== GEARS
GK = G.gear_outline(P.M, P.Z_K)
GKR = G.gear_outline(P.M, P.Z_KR)
GI = G.gear_outline(P.M, P.Z_I)
GP = G.gear_outline(P.M, P.Z_P)
K0 = G.place(GK, P.KNOB_XY, -90.0)                       # at 1500 us a tooth of the dial points down at the rack
PH_I, _ = G.best_phase(K0, GI, P.IDLER_XY, P.Z_I)
PH_P, _ = G.best_phase(G.place(GI, P.IDLER_XY, PH_I), GP, P.POT_XY, P.Z_P)
_rack = G.rack_outline(P.M, -P.RACK_LEN / 2, P.RACK_LEN / 2, P.RACK_BACK + 1.30 * P.M)
RACK2D = affinity.translate(affinity.scale(_rack, 1, -1, origin=(0, 0)), P.KNOB_XY[0], P.RACK_PITCH_Y)


def angles(us):
    """Board-frame angles (deg about +z) and the rack's shift for a pulse width. Longer pulse: dial and pot clockwise,
    rack to -x in the board frame (= +X, to the right, in the world). The rack runs on the dial's small pinion."""
    dx = -(us - 1500.0) / P.US_PER_MM
    a = degrees(dx / P.R_KR)
    return dict(knob=a, idler=-a * P.Z_K / P.Z_I, pot=a * P.Z_K / P.Z_P, dx=dx)


# ======================================================================================================== BOARD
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
                      Pos(x, y, P.LED_TOP - 1.5) * Cone(P.LED_D / 2, 0.6, 1.5, align=CEN) for (x, y) in P.LED_XY)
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


def in_pin(y, half, x_from=None, x_to=None):
    """A square bar along the tester's IN pin (bent up toward its tip), y = its row, half = half its thickness. By
    default from the header body to the tip; x_from/x_to (along the pin's run in x) to cut it shorter or longer."""
    (x0, z0), (x1, z1) = P.IN_PIN_BASE, P.IN_TIP
    x_from = x0 - 0.5 if x_from is None else x_from
    x_to = x1 if x_to is None else x_to
    ang = degrees(atan2(z1 - z0, x1 - x0))
    t = lambda x: (x - x0) / cos(radians(ang))                               # distance along the pin
    bar = box(t(x_from), t(x_to), y - half, y + half, -half, half)
    return Pos(x0, 0, z0) * Rot(0, -ang, 0) * bar


def plugs_local():
    """Three servo plugs pushed home onto the OUT pins (against the header's body)."""
    oy = P.OUT_ROWS_Y[1]
    x1 = P.OUT_BODY_X[0]
    return union(box(x1 - P.PLUG_L, x1, oy - P.PLUG_W / 2, oy + P.PLUG_W / 2, z - P.PLUG_H / 2 + 0.02,
                     z + P.PLUG_H / 2 - 0.02) for z in P.OUT_PIN_Z)


# ===================================================================================================== THE BODY
HX0, HX1 = P.SLAB_X                             # outer faces of the slab
HY0, HY1 = P.SLAB_Y
MX0 = P.HEAD_X[0] + P.WALL                      # inner face of the wall between the battery bay and the testers
BAY_X0, BAY_X1 = P.BAY_X
BAY_XC = (BAY_X0 + BAY_X1) / 2
HAY0 = HY0                                      # the bay's bottom end: the door slides out here
NECK_Y0 = HY0 + P.END_T                         # the TRX plugs lie across the bay here, at the bottom
BAY_Y0 = NECK_Y0 + P.NECK                       # the stop: the pack sits on it ...
BAY_Y1 = BAY_Y0 + P.BAY_L                       # ... and a leaf spring at the top pushes it down
PACK_Y = (BAY_Y0, BAY_Y0 + P.BATT_L)
GROOVE = (P.Z_DOOR_TOP - 1.3 - 0.15, P.Z_DOOR_TOP + 0.15, 1.5)
LATCH = dict(len=20.0, w=12.0, slot=1.0, t=1.4, hook_y=(P.END_T + 1.7, P.END_T + 0.1), hook_h=0.8, ramp=1.0,
             nail=(10.0, 1.0, 1.6))                # the fingernail slot over the tab's end: width, depth, height
STOP_Z0 = P.Z_DOOR_TOP + 12.0                   # the stop over the TRX plugs: it holds the pack by its upper part
# The mated TRX plugs lie across the neck, the battery's female on the left (room beside it for the pack's lead to
# turn up), the male on the right: it reaches through an opening in the strip's wall into the testers' corner, where
# it lies on a pad and its two wires leave for tester B along a floor channel.
TRX_X0 = BAY_X0 - 1.0 + 7.5                        # the pack's lead turns down into it beside the strip's wall
TRX_X1 = TRX_X0 + P.TRX_POCKET[0]
TRX_Y = (NECK_Y0 + 0.25, NECK_Y0 + 0.25 + P.TRX_POCKET[1])
TRX_Z0 = P.Z_DOOR_TOP + 0.9                      # just over the door's latch hook
CONN_YC = (TRX_Y[0] + TRX_Y[1]) / 2
WINDOW_Z = (GROOVE[1], P.Z_DOOR_TOP + 15.0)      # the opening from the neck into the testers' corner, over the groove


def outline_face(inset=0.0):
    """Plan view: one rounded rectangle."""
    return Pos((HX0 + HX1) / 2, (HY0 + HY1) / 2) * RectangleRounded(HX1 - HX0 - 2 * inset, HY1 - HY0 - 2 * inset,
                                                                     P.CORNER - inset)


def body_solid():
    s = Pos(0, 0, P.Z_BOT) * extrude(outline_face(), P.Z_TOP - P.Z_BOT)
    top = s.edges().group_by(Axis.Z)[-1]
    s = fillet(top, P.FILLET_TOP)
    bot = s.edges().group_by(Axis.Z)[0]
    s = fillet(bot, P.FILLET_BOT)
    return s


def cavity_head():
    """Inside of the testers' part (below the top's underside, above the floor)."""
    return Pos(0, 0, P.Z_FLOOR_TOP) * extrude(outline_face(P.WALL), P.Z_CEIL - P.Z_FLOOR_TOP) & \
        box(MX0, HX1, HY0, HY1, P.Z_FLOOR_TOP, P.Z_CEIL)


def tray_region():
    """What belongs to the tray: the testers' part below the split. The lid has the rest (the bay's walls too)."""
    return box(MX0, HX1 + 5, HY0 - 5, HY1 + 5, P.Z_BOT - 1, P.Z_SPLIT)


def cavity_bay():
    """Battery bay and neck: open at the bottom (the door), up to the top's underside. Above the door's grooves the neck
    is 1 mm wider each side: the mated TRX plugs lie across it, the male one through the opening into the testers'
    corner."""
    c = box(BAY_X0, BAY_X1, NECK_Y0, BAY_Y1, P.Z_BOT - 1, P.Z_CEIL) + \
        box(BAY_X0 - 1.0, BAY_X1 + 1.0, NECK_Y0, BAY_Y0, GROOVE[1] + 0.3, P.Z_CEIL)
    c &= Pos(0, 0, P.Z_BOT - 2) * extrude(outline_face(P.SKIN_MIN), P.Z_TOP - P.Z_BOT + 4)   # keep the corners closed
    return c + box(BAY_X1 - 0.1, MX0 + 0.1, NECK_Y0, BAY_Y0, WINDOW_Z[0], WINDOW_Z[1])


# ====================================================================================================== SCREWS
SCREWS = [(24.0, 69.0), (32.5, 13.0), (-8.0, 30.0), (-9.5, -12.0), (22.0, -31.9), (-13.0, 69.2)]
SCREW_L = 14                                            # M3 x 14 countersunk, from under the tray into a nut in the lid
NUT_Z = P.Z_SPLIT + 0.3


def nut_slot(x, y, ang):
    """An M3 nut's slot from the side: its flats against the slot's sides, so its back is the nut's own hexagon (a corner
    points backward); open toward ang (degrees), where the nut goes in."""
    from shapely.geometry import Polygon as SPoly, box as sbox
    rc = P.NUT_AF / 3 ** 0.5                                    # the hexagon's corner radius
    hexa = SPoly([(rc * cos(radians(a)), rc * sin(radians(a))) for a in range(0, 360, 60)])
    shp = hexa.union(sbox(0, -P.NUT_AF / 2, 6.0, P.NUT_AF / 2))
    shp = affinity.translate(affinity.rotate(shp, ang, origin=(0, 0)), x, y)
    return poly_solid(shp, NUT_Z, NUT_Z + P.NUT_T)


# ========================================================================================================= TRAY
POSTS = [(0.2, 3.5, 0.2, 1.2), (24.6, 27.6, 0.2, 1.8), (0.2, 1.2, 21.5, 27.9), (29.0, 32.1, 24.6, 27.9)]
OUT_WIN = (P.OUT_PIN_Z[0] - P.PLUG_H / 2 - 0.7, P.OUT_PIN_Z[2] + P.PLUG_H / 2 + 0.7, 5.0)
OUT_CUT_X1 = P.OUT_BODY_X[0] + 0.3                      # the window's cut stops at the header's body
RAIL_Y = (P.RACK_FRONT_Y + 1.0, P.RACK_FRONT_Y + 2.4)  # board frame, under the rack (its groove is 0.2 wider each side)
LANE_X = (P.KNOB_XY[0] - P.LANE_HALF, P.KNOB_XY[0] + P.LANE_HALF)
LANE_YIN = (P.LANE_Y_B - P.CH_W / 2, P.LANE_Y_B + P.CH_W / 2)
CH_WALL = 1.0
RACK_ENV = (P.KNOB_XY[0] - P.T_TRAVEL / 2 - P.RACK_LEN / 2, P.KNOB_XY[0] + P.T_TRAVEL / 2 + P.RACK_LEN / 2)
RAIL_X1 = 999.0


def tray_module():
    """Board-frame features of the tray for one module: (adds, cuts)."""
    add, cut = [], []
    for (x0, x1, y0, y1) in POSTS:
        add.append(box(x0, x1, y0, y1, P.Z_FLOOR_TOP - 0.1, -P.PCB_T))
    q, h, L = P.POCKET, 1.0, 1.2
    Wd, Lx = P.PCB_W, P.PCB_L
    locs = [(-q - L, -q, -q - L, 3.0), (-q - L, 3.5, -q - L, -q),
            (-q - L, -q, Wd - 3.5, Wd + q + L), (-q - L, 3.5, Wd + q, Wd + q + L),
            (Lx + q, Lx + q + L, Wd - 3.5, Wd + q + L), (Lx - 3.5, Lx + q + L, Wd + q, Wd + q + L),
            (Lx - 5.5, Lx + q, -q - L, -q), (Lx + q, Lx + q + L, -q - L, 0.8)]
    for (x0, x1, y0, y1) in locs:
        add.append(box(x0, x1, y0, y1, P.Z_FLOOR_TOP - 0.1, h))
    # the rail the rack slides on, and the lane's floor (the sliders' springs ride on it)
    add.append(box(RACK_ENV[0] - 0.3, min(RACK_ENV[1] + 0.3, RAIL_X1), RAIL_Y[0], RAIL_Y[1], P.Z_FLOOR_TOP - 0.1,
                   P.Z_R0 + 0.5))
    add.append(box(LANE_X[0] - CH_WALL, LANE_X[1] + CH_WALL, LANE_YIN[0] - CH_WALL, LANE_YIN[1] + CH_WALL,
                   P.Z_FLOOR_TOP - 0.1, P.Z_LANE_FLOOR))
    # servo plug window through the wall at the OUT pins
    oy = P.OUT_ROWS_Y[1]
    cut.append(box(P.OUT_TIP_X - 3.0, OUT_CUT_X1, oy - OUT_WIN[2], oy + OUT_WIN[2], OUT_WIN[0], OUT_WIN[1]))
    return add, cut


def tray():
    body = body_solid()
    t = body & tray_region()
    t -= cavity_head()
    for i in range(2):
        add, cut = tray_module()
        for a in add:
            t += LOC(i) * a
        for c in cut:
            t -= LOC(i) * c
    t &= box(MX0, HX1 + 5, HY0 - 5, HY1 + 5, P.Z_BOT - 1, P.Z_CEIL)      # nothing of the tray inside the bay's wall
    # the pad the male TRX plug lies on in the testers' corner (level with the opening's sill)
    t += box(MX0, TRX_X1 + 0.3, TRX_Y[0], TRX_Y[1], P.Z_FLOOR_TOP - 0.1, TRX_Z0 - 0.05)
    # wire channels on the floor, to keep the wires tidy: the jumper wires from A to B, B's power wires from the
    # male TRX plug
    for (x0, x1, y0, y1, h) in wire_channels():
        t += box(x0, x1, y0, y1, P.Z_FLOOR_TOP - 0.1, P.Z_FLOOR_TOP + h)
    # the jumper wires pass under tester B's rail and lane floor
    t -= box(JUMP_X - CHAN_GAP / 2, JUMP_X + CHAN_GAP / 2, P.TY[1] - RAIL_Y[1] - 1.0,
             P.TY[1] - (LANE_YIN[0] - CH_WALL) + 1.0, P.Z_FLOOR_TOP - 0.1, P.Z_FLOOR_TOP + JUMP_CH_H)
    for (x, y) in SCREWS:
        t += cyl(x, y, P.Z_FLOOR_TOP - 0.1, P.Z_SPLIT, 5.6)
        t -= cyl(x, y, P.Z_BOT - 1, P.Z_SPLIT + 1, P.M3_HOLE)
        t -= cone(x, y, P.Z_BOT - 0.01, P.Z_BOT + (P.M3_CSK - P.M3_HOLE) / 2 + 0.01, P.M3_CSK + 0.02, P.M3_HOLE - 0.02)
    return t


# ========================================================================================================== LID
LED_HOLE, LED_FLARE = 3.4, 4.2                         # open hole over each LED, widening to LED_FLARE at the top
LED_GAP = 2.0                                          # from the LED's top to the bottom of its boss
PLUNGER_D = 4.0
HUB_D = 9.0                                             # the pot gear's hub: runs in a bearing through the top
J_POT = HUB_D + 2 * 0.15
HUB_TOP = P.Z_TOP - 0.3                                 # with the pot shaft as drawn; it rides +-0.6 with the shaft
PILLARS = ((1.25, 22.6, 2.2), (30.0, 26.4, 3.0), (1.15, 1.15, 2.2))   # board frame: x, y, diameter
J_KNOB = P.K_SHAFT_D + 2 * P.FIT
COLLAR_D, COLLAR_H = 14.0, P.COLLAR_H
PIN_I = 3.0


def ceiling_teeth_x():
    p = P.TOOTH_P
    x0 = P.xw_of_us(1500) - P.FIN_X / 2
    lo, hi = P.TX - LANE_X[1], P.TX - LANE_X[0]
    k0, k1 = int((lo - x0) / p) - 2, int((hi - x0) / p) + 2
    return [x0 + k * p for k in range(k0, k1 + 1) if lo + 0.2 < x0 + k * p < hi - 0.2]


def lid_module(i):
    """World features of the lid for module i: (adds, cuts)."""
    add, cut = [], []
    zc, zt = P.Z_CEIL, P.Z_TOP
    L = LOC(i)
    # the slider lane (in the world: along X at Y = TY - LANE_Y_B)
    ly = P.TY[i] - P.LANE_Y_B
    lx0, lx1 = P.TX - LANE_X[1], P.TX - LANE_X[0]
    add.append(box(lx0 - CH_WALL, lx1 + CH_WALL, ly + P.CH_W / 2, ly + P.CH_W / 2 + CH_WALL, P.Z_LANE_FLOOR + 0.02, zc + 0.01))
    add.append(box(lx0 - CH_WALL, lx1 + CH_WALL, ly - P.CH_W / 2 - CH_WALL, ly - P.CH_W / 2, P.ARM_Z[1] + 0.25, zc + 0.01))
    add.append(box(lx0 - CH_WALL, lx0, ly - P.CH_W / 2, ly + P.CH_W / 2, P.Z_LANE_FLOOR + 0.02, zc + 0.01))
    add.append(box(lx1, lx1 + CH_WALL, ly - P.CH_W / 2, ly + P.CH_W / 2, P.Z_LANE_FLOOR + 0.02, zc + 0.01))
    tw = P.TOOTH_P * 0.47
    for tx in ceiling_teeth_x():
        for (y0, y1) in ((ly - P.CH_W / 2, ly - P.SLOT_W / 2), (ly + P.SLOT_W / 2, ly + P.CH_W / 2)):
            add.append(box(tx - tw / 2, tx + tw / 2, y0, y1, zc - P.TOOTH_H, zc + 0.01))
    cut.append(box(lx0 + 1.6, lx1 - 1.6, ly - P.SLOT_W / 2, ly + P.SLOT_W / 2, zc - P.TOOTH_H - 1, zt + 1))
    # the dial: journal through the top and a collar on it
    kx, ky = W(i, *P.KNOB_XY)
    add.append(cyl(kx, ky, zc - 0.5, zc + 0.01, J_KNOB + 4.0))
    add.append(cyl(kx, ky, zt - 0.01, zt + COLLAR_H, COLLAR_D))
    cut.append(cyl(kx, ky, zc - 1, zt + COLLAR_H + 1, J_KNOB))
    # idler pin, room for a pot shaft longer than drawn
    ix, iy = W(i, *P.IDLER_XY)
    add.append(cyl(ix, iy, P.Z_G0 - 0.3, zc + 0.01, PIN_I))
    # the pot gear's bearing: through the top, a short boss below it, a lead-in to find the hub
    px, py = W(i, *P.POT_XY)
    add.append(cyl(px, py, zc - 0.4, zc + 0.01, J_POT + 3.0))
    cut.append(cyl(px, py, zc - 1, zt + 1, J_POT))
    cut.append(cone(px, py, zc - 0.41, zc + 0.2, J_POT + 1.2, J_POT - 0.02))
    # the LEDs show through open holes (no light pipes: we chose no clear parts)
    for (lx, lyy) in P.LED_XY:
        x, y = W(i, lx, lyy)
        add.append(cyl(x, y, P.LED_TOP + LED_GAP + 1.0, zc + 0.01, LED_HOLE + 1.6))
        cut.append(cyl(x, y, P.LED_TOP + LED_GAP - 1.0, zt + 1, LED_HOLE))
        cut.append(cone(x, y, zt - 1.0, zt + 0.01, LED_HOLE - 0.02, LED_FLARE))
        cut.append(cyl(x, y, zt, zt + 1, LED_FLARE))
    # Select plunger
    bx, by = W(i, *P.BTN_XY)
    add.append(cyl(bx, by, PL_GUIDE_Z0, zc + 0.01, PLUNGER_D + 3.0))
    cut.append(cyl(bx, by, PL_GUIDE_Z0 - 1, zt + 1, PLUNGER_D + 2 * P.FIT))
    # pillars that hold the PCB down
    for (cx, cy, pd) in PILLARS:
        x, y = W(i, cx, cy)
        add.append(cyl(x, y, 0.1, zc + 0.01, pd) + cone(x, y, zc - 2.0, zc + 0.01, pd, pd + 2.0))
    # the plug window (the lid's part of it) is cut in lid()
    return add, cut


@lru_cache(maxsize=None)
def lid():
    """The top part, one piece: the top with its lanes, scales and labels, the walls, the battery strip's ceiling."""
    body = body_solid()
    l = body - tray_region()
    l -= cavity_head()
    l -= cavity_bay()
    for i in range(2):
        add, cut = lid_module(i)
        for a in add:
            l += a
        for c in cut:
            l -= c
        oy = P.OUT_ROWS_Y[1]
        l -= LOC(i) * box(P.OUT_TIP_X - 3.0, OUT_CUT_X1, oy - OUT_WIN[2], oy + OUT_WIN[2], OUT_WIN[0], OUT_WIN[1])
    # nut bosses for the six screws from below
    for (x, y) in SCREWS:
        l += cyl(x, y, P.Z_SPLIT, P.Z_CEIL + 0.01, 6.6)
        l -= cyl(x, y, P.Z_SPLIT - 1, P.Z_CEIL - 1.0, P.M3_HOLE)
        cx, cy = (MX0 + HX1) / 2, (HY0 + HY1) / 2
        ang = degrees(atan2(cy - y, cx - x))
        l -= nut_slot(x, y, ang)
    # the right side: pin order over each servo window, and the module letter
    for i in range(2):
        for ch, yy in zip(("-", "+", "S"), P.OUT_ROWS_Y):
            x, y = W(i, 0, yy)
            l -= face_text(ch, 2.4, (HX1, y, OUT_WIN[1] + 1.8), (0, 1, 0), (1, 0, 0), 0.5, P.FONT)
        x, y = W(i, 0, P.OUT_ROWS_Y[1])
        l -= face_text("OUT " + P.MODULES[i], 2.4, (HX1, y - 11.0, OUT_WIN[1] + 1.8), (0, 1, 0), (1, 0, 0), 0.5, P.FONT)
    l += bay_insides()
    l -= door_track()
    l -= top_marks()
    return l


# ========================================================================================================== BAY
def bay_insides():
    """Hanging from the bay's ceiling: the stop the pack sits on (over the TRX plugs), two leaf springs on the right
    wall pushing it left, one at the top pushing it down. Built for a pack against BAY_Y1, then mirrored."""
    zc = P.Z_CEIL + 0.01
    parts = []
    parts.append(box(BAY_X0 - 1.01, BAY_X1 + 1.01, BAY_Y1, BAY_Y1 + 1.6, STOP_Z0, zc))
    for yy in (BAY_Y1 - 20.0, BAY_Y0 + 22.0):
        parts.append(side_spring(BAY_X1, yy, P.Z_DOOR_TOP + 1.0))
    parts.append(end_spring(BAY_Y0, BAY_XC, P.Z_DOOR_TOP + 1.0))
    ym = (BAY_Y0 + BAY_Y1) / 2
    return mirror(union(parts), about=Plane(origin=(0, ym, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0)))


def side_spring(x_wall, y0, z0):
    """Leaf on the bay's right wall pushing the pack left (tip 1 mm proud of a pack of the listed width)."""
    zc = P.Z_CEIL + 0.01
    tip_x = BAY_X0 + P.BATT_W - 1.0                 # the pack sits against the left wall
    root = box(x_wall - 1.2, x_wall, y0, y0 + 2.0, z0, zc)
    dy, dx = 14.0, (x_wall - 0.6) - tip_x
    ang = degrees(atan2(dx, dy))
    leaf = Pos(x_wall - 0.6, y0 + 2.0, z0) * Rot(0, 0, ang) * box(-0.45, 0.45, 0, hypot(dx, dy), 0, zc - z0)
    pad = box(tip_x, tip_x + 1.0, y0 + 2.0 + dy - 1.2, y0 + 2.0 + dy + 0.6, z0, zc)
    return root + leaf + pad


def end_spring(y_wall, xc, z0):
    """Leaf at the handle's far end pushing the pack toward the head-end stop."""
    zc = P.Z_CEIL + 0.01
    tip_y = BAY_Y1 - P.BATT_L - 1.0 + 0.0
    root = box(xc - 7.0 - 2.0, xc - 7.0, y_wall, y_wall + 1.2, z0, zc)
    dx, dy = 14.0, tip_y - (y_wall + 0.6)
    ang = degrees(atan2(dy, dx))
    leaf = Pos(xc - 7.0, y_wall + 0.6, z0) * Rot(0, 0, ang) * box(0, hypot(dx, dy), -0.45, 0.45, 0, zc - z0)
    pad = box(xc + 7.0 - 1.2, xc + 7.0 + 0.6, tip_y, tip_y + 1.0, z0, zc)
    return root + leaf + pad


def door_track():
    """Grooves in the strip's side walls, the slot through the end wall, the fingernail slot over the latch tab."""
    g0, g1, gd = GROOVE
    c = None
    for (x0, x1) in ((BAY_X0 - gd, BAY_X0), (BAY_X1, BAY_X1 + gd)):
        g = box(x0, x1, HAY0 - 5, BAY_Y1 + 0.01, g0, g1)
        c = g if c is None else c + g
    c += box(BAY_X0 - gd, BAY_X1 + gd, HAY0 - 5, BAY_Y0 + 0.1, P.Z_BOT - 1, g1)
    nw, nd, nh = LATCH["nail"]                  # the hook catches the end wall's inner face; this slot is in its outer face
    c += box(BAY_XC - nw / 2, BAY_XC + nw / 2, HAY0 - 1, HAY0 + nd, g1 - 0.01, g1 + nh)
    return c


def hook_solid(pts_yz, x0, x1):
    """The outline pts_yz (y, z) extruded from x0 to x1."""
    face = Polygon(*pts_yz, align=None)
    pl = Plane(origin=(0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))   # sketch x = world y, sketch y = world z
    sol = pl * extrude(face, x1 - x0)
    bb = sol.bounding_box()
    return Pos(x0 - bb.min.X, 0, 0) * sol


def door(hook=True):
    """Sliding battery door, flush with the body: tongues in the strip's grooves; a hook on a flexible tab clicks in
    behind the end wall. To open: a fingernail in the slot over the tab's end lifts the tab, then slide it out."""
    z0, z1 = P.Z_DOOR_BOT, P.Z_DOOR_TOP
    c = 0.2
    yb, yt = HAY0, BAY_Y1 - 0.25
    d = box(BAY_X0 + c, BAY_X1 - c, yb, yt, z0, z1)
    d += box(BAY_X0 - GROOVE[2] + c, BAY_X1 + GROOVE[2] - c, yb, yt, z1 - 1.3, z1)
    Lt = LATCH
    xc, w = BAY_XC, Lt["w"]
    for xs in (xc - w / 2 - Lt["slot"], xc + w / 2):
        d -= box(xs, xs + Lt["slot"], yb - 1, yb + Lt["len"], z0 - 1, z1 + 1)
    d -= box(xc - w / 2, xc + w / 2, yb - 1, yb + Lt["len"] - 2.0, z0 - 1, z1 - Lt["t"])
    h0, h1 = Lt["hook_y"]
    if hook:
        pts = [(yb + h0 + Lt["ramp"], z1 - 0.01), (yb + h0, z1 + Lt["hook_h"]), (yb + h1, z1 + Lt["hook_h"]), (yb + h1, z1 - 0.01)]
        d += hook_solid(pts, xc - w / 2 + 1.0, xc + w / 2 - 1.0)
    d &= Pos(0, 0, z0 - 1) * extrude(outline_face(0.25), z1 - z0 + 3)      # its end follows the body's rounded corner
    # outside: a battery outline, the pack's name, how to open
    yc = (yb + yt) / 2 + 6
    bw, bh = 16.0, 46.0
    o = box(xc - bw / 2, xc + bw / 2, yc - bh / 2, yc + bh / 2, z0 - 1, z0 + 0.5)
    o -= box(xc - bw / 2 + 1.2, xc + bw / 2 - 1.2, yc - bh / 2 + 1.2, yc + bh / 2 - 1.2, z0 - 2, z0 + 1)
    o += box(xc - 4, xc + 4, yc + bh / 2, yc + bh / 2 + 2.5, z0 - 1, z0 + 0.5)
    d -= o
    d -= bottom_text("7.2V NiMH", 3.4, xc, yc, z0, rot=90)
    d -= bottom_text("LIFT TAB, SLIDE OUT", 2.6, xc, yb + 30.0, z0, rot=90)
    return d


# ======================================================================================================= MARKS
def top_marks():
    zt = P.Z_TOP
    cut = []
    for i in range(2):
        ty = P.TY[i]
        ly = ty - P.LANE_Y_B
        cut.append(text_cut(P.MODULES[i], 8.0, 30.0, ty - 21.5, zt, depth=0.6))
        for k, (name, (lx, lyy)) in enumerate(zip(P.LED_NAMES, P.LED_XY)):
            x, y = W(i, lx, lyy)
            cut.append(text_cut(name, 1.6, x, y + 3.2, zt))                             # one row, on the board side
        bx, by = W(i, *P.BTN_XY)
        cut.append(text_cut("SELECT", 1.9, bx, by - 4.8, zt))
        for us in range(1000, 2001, 50):
            x = P.xw_of_us(us)
            big = us % 250 == 0
            h = 2.2 if big else 1.2
            w = 0.45 if big else 0.3
            cut.append(box(x - w / 2, x + w / 2, ly - P.SLOT_W / 2 - 0.5 - h, ly - P.SLOT_W / 2 - 0.5, zt - 0.4, zt + 1))
            if us % 500 == 0:
                cut.append(text_cut(str(P.label_us(us)), 1.8, x, ly + P.SLOT_W / 2 + P.NUM_OFF, zt))
        cut.append(text_cut("us", 1.8, P.xw_of_us(2000) + 4.5, ly + P.SLOT_W / 2 + P.NUM_OFF, zt))
        kx, ky = W(i, *P.KNOB_XY)
        for us in (1000, 2000):
            a = angles(us)["knob"]
            r0, r1 = P.KNOB_D / 2 + 1.0, P.KNOB_D / 2 + 2.6
            cut.append(Pos(kx, ky, zt - 0.5) * Rot(0, 0, a) * box(-0.25, 0.25, r0, r1, 0, 1.5))
    # the name along the battery strip
    for k, line in enumerate(P.NAME_LINES):            # along the strip, read with the strip on the left
        dx = (k - (len(P.NAME_LINES) - 1) / 2) * 9.0
        cut.append(text_cut(line, 7.0, BAY_XC + dx, (HY0 + HY1) / 2, zt, depth=0.6, rot=90))
    return union(cut)


# ================================================================================================= MOVING PARTS
GRIP_Z0 = P.Z_TOP + 0.2
GRIP_TOP = GRIP_Z0 + P.KNOB_H
CAP_T = P.CAP_T
CB_FLOOR = GRIP_TOP - (CAP_T + 0.1)
SHAFT_K_TOP = CB_FLOOR - (P.M3_CSK - P.M3_HOLE) / 2 - 0.6 - 0.05     # just under the screw head's seat
KSCREW_TIP = CB_FLOOR - 8.0 + 1.0                       # M3 x 8 countersunk
KNUT_Z = KSCREW_TIP + 0.3
D_FLAT = 3.6


def dial_local():
    """The dial's gears and shaft (board frame, at 1500 us): rack pinion (10 teeth) below, gear K (14) above it."""
    kx, ky = P.KNOB_XY
    g = poly_solid(G.place(GK, (0, 0), -90.0), P.Z_G0, P.Z_G1)
    g += poly_solid(G.place(GKR, (0, 0), -90.0), P.Z_KR0, P.Z_KR1)                  # the rack pinion, below
    g += cyl(0, 0, P.Z_KR1 - 0.01, P.Z_G0 + 0.01, P.M * P.Z_KR - 2.5 * P.M)           # hub between the two
    g += cyl(0, 0, P.Z_G1 - 0.01, SHAFT_K_TOP, P.K_SHAFT_D)
    g -= box(-6, 6, D_FLAT, 6, P.Z_TOP + COLLAR_H + 0.2, SHAFT_K_TOP + 1)          # flat: faces the lane (world +Y)
    g -= cyl(0, 0, KNUT_Z - 3.0, SHAFT_K_TOP + 1, 2.6)
    g -= box(-6, 6, -P.NUT_AF / 2 - 0.05, P.NUT_AF / 2 + 0.05, KNUT_Z, KNUT_Z + P.NUT_T)
    return Pos(kx, ky, 0) * g


def knob_local():
    """The knob on top (board frame). Its pointer faces world +Y (the lane) at 1500 us."""
    kx, ky = P.KNOB_XY
    z0, z1 = GRIP_Z0, GRIP_TOP
    g = cyl(0, 0, z0, z1, P.KNOB_D)
    g -= cyl(0, 0, z1 - 1.2, z1 + 0.01, P.KNOB_D + 0.02) - Pos(0, 0, z1 - 1.2) * Cone(P.KNOB_D / 2, P.KNOB_D / 2 - 1.2, 1.21, align=CEN)
    for k in range(24):
        g -= Pos(0, 0, z0 + 1.0) * Rot(0, 0, 360 * k / 24) * cyl(P.KNOB_D / 2 + 0.5, 0, 0, z1 - z0, 1.6)
    g -= box(-0.5, 0.5, -P.KNOB_D / 2 - 0.1, -3.5, z1 - 0.7, z1 + 1)             # pointer line (board -y = world +Y)
    g -= cyl(0, -6.0, z1 - 1.2, z1 + 1, 4.5)                                        # finger dimple near the rim
    g -= cyl(0, 0, z0 - 1, z0 + COLLAR_H + 0.3, COLLAR_D + 0.6)                     # room for the collar
    bore = cyl(0, 0, z0 - 1, SHAFT_K_TOP, P.K_SHAFT_D + 0.2) - box(-7, 7, D_FLAT + 0.1, 7, z0 - 2, SHAFT_K_TOP + 1)
    g -= bore
    g -= cyl(0, 0, z0, z1 + 1, P.M3_HOLE)
    g -= cone(0, 0, CB_FLOOR - (P.M3_CSK - P.M3_HOLE) / 2 - 0.6, CB_FLOOR + 0.01, P.M3_HOLE, P.M3_CSK + 0.4)
    g -= cyl(0, 0, CB_FLOOR, z1 + 1, P.M3_CSK + 0.4)
    return Pos(kx, ky, 0) * g


CAP_D = P.M3_CSK + 0.4 - 0.05                          # snug in the counterbore (a drop of glue holds it)


def cap_local():
    """Press-in cap over the knob's bolt head."""
    kx, ky = P.KNOB_XY
    return Pos(kx, ky, 0) * cyl(0, 0, GRIP_TOP - CAP_T, GRIP_TOP, CAP_D)


def idler_local():
    ix, iy = P.IDLER_XY
    g = poly_solid(G.place(GI, (0, 0), PH_I), P.Z_G0, P.Z_G1)
    g -= cyl(0, 0, P.Z_G0 - 1, P.Z_G1 + 1, PIN_I + 0.3)
    return Pos(ix, iy, 0) * g


def pot_gear_local():
    """Pot gear: pressed onto the knurled pot shaft (black knob off) until the shaft's end meets the top of the bore.
    Its hub turns in a bearing through the lid, so the mesh with the idler is set by the lid, not by the pot."""
    px, py = P.POT_XY
    g = poly_solid(G.place(GP, (0, 0), PH_P), P.Z_G0, P.Z_G1)
    g += cyl(0, 0, P.Z_G1 - 0.01, HUB_TOP, HUB_D)
    g -= cone(0, 0, HUB_TOP - 0.6, HUB_TOP + 0.01, HUB_D - 1.2, HUB_D + 0.02)   # chamfer: finds the bearing
    g += cyl(0, 0, HUB_TOP - 0.61, HUB_TOP, HUB_D - 1.2)
    g -= box(-0.4, 0.4, 1.2, HUB_D / 2 + 0.1, HUB_TOP - 0.5, HUB_TOP + 1)        # line on the hub: the pot's angle
    d = P.SHAFT_D
    bore = cyl(0, 0, P.Z_G0 - 1, P.SHAFT_TOP, d + 0.5)
    lands = union(Rot(0, 0, 60 * k) * box(d / 2 - 0.08, d / 2 + 0.6, -0.5, 0.5, P.Z_G0 - 1, P.SHAFT_TOP) for k in range(6))
    g -= bore - lands                                                    # six lands the knurl bites into
    g -= cone(0, 0, P.Z_G0 - 0.01, P.Z_G0 + 0.8, d + 1.4, d - 0.2)       # lead-in at the bottom
    if P.SHAFT_FLAT:
        g += box(P.SHAFT_FLAT - d / 2, d / 2 + 0.6, -d / 2, d / 2, P.Z_G0, P.SHAFT_TOP)
    return Pos(px, py, 0) * g


def shuttle_local():
    """Rack (teeth toward the dial's pinion), a riser at its back, an arm forward through the lane's back wall, the
    fin (the stop and pointer)."""
    s = poly_solid(RACK2D, P.Z_R0, P.Z_R1)
    s -= box(-100, 200, RAIL_Y[0] - 0.2, RAIL_Y[1] + 0.2, P.Z_R0 - 1, P.Z_R0 + 0.7)            # groove for the rail
    fx = P.KNOB_XY[0]
    fy0, fy1 = P.LANE_Y_B - P.FIN_Y / 2, P.LANE_Y_B + P.FIN_Y / 2
    s += box(fx - P.FIN_X / 2, fx + P.FIN_X / 2, P.RACK_FRONT_Y, P.RACK_FRONT_Y + P.RISER, P.Z_R1 - 0.01, P.ARM_Z[1])
    s += box(fx - P.FIN_X / 2, fx + P.FIN_X / 2, fy0, P.RACK_FRONT_Y + 0.5, P.ARM_Z[0], P.ARM_Z[1])
    s += box(fx - P.FIN_X / 2, fx + P.FIN_X / 2, fy0, fy1, P.ARM_Z[0], P.Z_CEIL - 0.6)
    s += box(fx - 0.7, fx + 0.7, fy0, fy1, P.Z_CEIL - 0.61, P.Z_TOP - 0.3)
    s -= box(fx - 0.3, fx + 0.3, P.RACK_FRONT_Y - 1, P.RACK_FRONT_Y + 0.4, P.Z_R1 - 1.5, P.Z_R1 + 1)   # centre mark
    return s


# sliders: as in the first version (the box), now in the world frame of the lane (MIN on the left, its point to the right)
SL_TOP = P.Z_CEIL - P.TOOTH_H
SL_BOT = SL_TOP - 2.2
BEAM_TOP = SL_BOT - 1.0
BEAM_BOT = BEAM_TOP - 0.6
NUB_BOT = P.Z_LANE_FLOOR - P.SPRING_PRE
PAD_Z0 = P.Z_TOP + 1.2
TENON = 1.4                                             # the stem goes this far into the pad


def slider_local(kind):
    Ls, w = P.SL_L, P.SL_W
    s = box(-Ls, 0, -w / 2, w / 2, SL_BOT, SL_TOP)
    s += box(-Ls / 2 - P.STEM_X / 2, -Ls / 2 + P.STEM_X / 2, -P.STEM_Y / 2, P.STEM_Y / 2, SL_TOP - 0.01, PAD_Z0 + TENON)
    p = P.TOOTH_P
    xs0 = P.xw_of_us(1000) - P.FIN_X / 2 if kind == "min" else P.xw_of_us(2000) + P.FIN_X / 2
    tw = p * 0.44
    for tx in ceiling_teeth_x():
        g = tx + p / 2 - xs0
        if kind == "max":
            g = -g
        if -Ls + 0.4 < g < -0.4:
            for (y0, y1) in ((-w / 2, -P.SLOT_W / 2 - 0.1), (P.SLOT_W / 2 + 0.1, w / 2)):
                s += box(g - tw / 2, g + tw / 2, y0, y1, SL_TOP - 0.01, SL_TOP + P.TOOTH_H - 0.05)
    for (y0, y1) in ((-w / 2, -P.FIN_Y / 2 - 0.6), (P.FIN_Y / 2 + 0.6, w / 2)):
        s += box(-Ls, -Ls + 1.5, y0, y1, BEAM_TOP - 0.01, SL_BOT + 0.01)
        s += box(-Ls, -0.3, y0, y1, BEAM_BOT, BEAM_TOP)
        s += box(-1.6, -0.3, y0, y1, NUB_BOT, BEAM_BOT + 0.01)
    if kind == "max":
        s = mirror(s, about=Plane.YZ)
    return s


def pad_local(kind):
    """The finger pad, pressed onto the slider's stem from above once the slider is in its lane (a drop of glue)."""
    Ls = P.SL_L
    pad = Polygon((-Ls, -P.PAD_Y / 2), (0, -P.PAD_Y / 2), (P.TIP, 0), (0, P.PAD_Y / 2), (-Ls, P.PAD_Y / 2), align=None)
    s = Pos(0, 0, PAD_Z0) * extrude(pad, P.PAD_T)
    for k in range(3):
        x = -Ls + 2.0 + 2.6 * k
        s += box(x - 0.4, x + 0.4, -P.PAD_Y / 2, P.PAD_Y / 2, PAD_Z0 + P.PAD_T - 0.01, PAD_Z0 + P.PAD_T + 0.5)
    c = 0.05
    s -= box(-Ls / 2 - P.STEM_X / 2 - c, -Ls / 2 + P.STEM_X / 2 + c, -P.STEM_Y / 2 - c, P.STEM_Y / 2 + c,
             PAD_Z0 - 0.01, PAD_Z0 + TENON + 0.15)
    if kind == "max":
        s = mirror(s, about=Plane.YZ)
    return s


def slider(kind, i, us, pressed=False):
    """A slider with its pad, in the lane of module i, its stop at pulse width us."""
    xs = P.xw_of_us(us) - P.FIN_X / 2 if kind == "min" else P.xw_of_us(us) + P.FIN_X / 2
    return Pos(xs, P.TY[i] - P.LANE_Y_B, -P.PRESS if pressed else 0.0) * Compound([slider_local(kind), pad_local(kind)])


PL_TIP = 0.8                                            # the plunger's tip on the switch's cap
PL_FLANGE = (P.BTN_TOP + PL_TIP, P.BTN_TOP + PL_TIP + 0.8)     # keeps it in when the paddle is upside down
PL_GUIDE_Z0 = PL_FLANGE[1] + 1.2                        # it can rise 1.2 mm (a taller switch, or upside down)
PL_HEAD_GAP = 1.3                                       # head over the top: reaches a switch up to 1 mm lower


PL_CAP_T, PL_TENON = 1.6, 1.0


def plunger_local():
    """Select plunger: rests on the switch's cap. Goes in from inside the lid (the flange keeps it in); its cap is
    pressed on from outside."""
    bx, by = P.BTN_XY
    zc = P.Z_TOP + PL_HEAD_GAP
    p = cyl(0, 0, P.BTN_TOP, PL_FLANGE[0] + 0.01, 3.0)
    p += cyl(0, 0, PL_FLANGE[0], PL_FLANGE[1], PLUNGER_D + 2.0)
    p += cyl(0, 0, PL_FLANGE[1] - 0.01, zc + PL_TENON, PLUNGER_D)
    return Pos(bx, by, 0) * p


def plunger_cap_local():
    """The Select button's cap, pressed onto the plunger from outside (a drop of glue)."""
    bx, by = P.BTN_XY
    zc = P.Z_TOP + PL_HEAD_GAP
    c = cyl(0, 0, zc, zc + PL_CAP_T, 6.4) - cyl(0, 0, zc - 0.01, zc + PL_TENON + 0.1, PLUNGER_D + 0.1)
    return Pos(bx, by, 0) * c


DEFAULT_LIMITS = (1150, 1850)


def moving(i, us=1500, lim=DEFAULT_LIMITS, pressed=(False, False)):
    a = angles(us)
    L = LOC(i)
    def rot_about(shape, xy, deg):
        x, y = xy
        return Pos(x, y, 0) * Rot(0, 0, deg) * Pos(-x, -y, 0) * shape
    return {
        "dial": L * rot_about(dial_local(), P.KNOB_XY, a["knob"]),
        "knob": L * rot_about(knob_local(), P.KNOB_XY, a["knob"]),
        "cap": L * rot_about(cap_local(), P.KNOB_XY, a["knob"]),
        "idler": L * rot_about(idler_local(), P.IDLER_XY, a["idler"]),
        "pot_gear": L * rot_about(pot_gear_local(), P.POT_XY, a["pot"]),
        "shuttle": L * (Pos(a["dx"], 0, 0) * shuttle_local()),
        "slider_min": slider("min", i, lim[0], pressed[0]),
        "slider_max": slider("max", i, lim[1], pressed[1]),
    }


def fixed_small(i):
    L = LOC(i)
    return {"plunger": L * plunger_local(), "plunger_cap": L * plunger_cap_local()}


def board(i):
    return {k: LOC(i) * v for k, v in board_local().items()}


def plugs(i):
    return LOC(i) * plugs_local()


WIRE_Z = P.Z_FLOOR_TOP + 1.2                          # the jumper wires run along the floor, under B's rack and lane
_JA = atan2(P.IN_TIP[1] - P.IN_PIN_BASE[1], P.IN_TIP[0] - P.IN_PIN_BASE[0])
JUMP_XE = P.IN_PIN_BASE[0] + P.PLUG_L * cos(_JA)        # board x of a jumper housing's far end (along the bent pin)
JUMP_ZE = P.IN_PIN_BASE[1] + P.PLUG_L * sin(_JA)
JUMP_X = P.TX - JUMP_XE - 0.7                           # world X of the wires' run from B to A


CHAN_GAP, CHAN_WALL = 1.7, 1.0                          # wire channels: the slot the wires lie in, its walls
JUMP_CH_H, POW_CH_H = 3.2, 4.8                          # channel heights above the floor (two wires, one over the other)
POW_GAP, POW_WD = 2.2, 1.8                              # B's power wires (20 AWG silicone): channel width, wire
POW_X = P.TX - (P.PCB_L + 2.5)                          # world X of B's power wires' run down to the battery strip


def wire_channels():
    """Walls of the floor channels as (x0, x1, y0, y1, height)."""
    g, w = CHAN_GAP / 2, CHAN_WALL
    yA, yB = P.TY[0] - P.IN_ROWS_Y[0], P.TY[1] - P.IN_ROWS_Y[1]
    ch = []
    for sx in (-1, 1):                                  # the jumper channel, beside the testers
        x0 = JUMP_X + sx * g if sx > 0 else JUMP_X - g - w
        ch.append((x0, x0 + w, yB - 2.5, yA + 2.5, JUMP_CH_H))
    g = POW_GAP / 2                                     # B's power wires: from the male TRX plug's end, then up to B
    py, xs = CONN_YC, TRX_X1 + P.TRX_STUB + 1.0
    yin = P.TY[1] - P.IN_ROWS_Y[0] + 1.5                # they go in under the PCB above this
    ch.append((POW_X - g - w, POW_X - g, py + g, yin + 1.0, POW_CH_H))       # open at the turn toward the plug
    ch.append((POW_X + g, POW_X + g + w, py - g - w, P.TY[1] - P.IN_ROWS_Y[1] - 1.5, POW_CH_H))
    ch.append((xs, POW_X + g + w, py - g - w, py - g, POW_CH_H))
    ch.append((xs, POW_X - g, py + g, py + g + w, POW_CH_H))
    return [c for c in ch if c[1] - c[0] > 0.5]         # a plug long enough to reach the channel needs no lead-in walls


def wiring():
    """Battery, its TRX plugs, the power wires from tester B, the jumper from B's IN pins to A's (for the checks)."""
    w = {}
    w["battery"] = rrect(BAY_X0 + 0.05, BAY_X0 + 0.05 + P.BATT_W, PACK_Y[0], PACK_Y[1], P.Z_DOOR_TOP,
                         P.Z_DOOR_TOP + P.BATT_H, 3.0)
    w["trx"] = box(TRX_X0, TRX_X1, TRX_Y[0], TRX_Y[1], TRX_Z0, TRX_Z0 + P.TRX_POCKET[2])
    # female jumper housings pushed onto the - and + IN pins of both testers (along the bent pins), and the two wires
    # between them: down from the housings, out to the passage by the head's left wall, along it from B to A
    (x0, z0), (x1, z1) = P.IN_PIN_BASE, P.IN_TIP
    ang = atan2(z1 - z0, x1 - x0)
    xe, ze = x0 + P.PLUG_L * cos(ang), z0 + P.PLUG_L * sin(ang)              # the housing's far end (its axis)
    jp, jw = [], []
    for i in range(2):
        for yy in (P.IN_ROWS_Y[0], P.IN_ROWS_Y[1]):
            jp.append(LOC(i) * in_pin(yy, 1.25, x0 + 0.05, xe))
            X, Y = W(i, xe, yy)
            jw.append(box(X - 1.4, X, Y - 0.7, Y + 0.7, WIRE_Z - 0.7, ze))
    WX = JUMP_X
    yA, yB = P.TY[0] - P.IN_ROWS_Y[0], P.TY[1] - P.IN_ROWS_Y[1]
    jw.append(box(WX - 0.7, WX + 0.7, yB - 0.7, yA + 0.7, WIRE_Z - 0.7, WIRE_Z + 0.7))
    w["jumper_plugs"] = union(jp)
    w["jumper_wire"] = union(jw)
    # tester B's two power wires (20 AWG): from under its IN pads, out past the PCB's IN edge into the channel, down it,
    # along it toward the male TRX plug, up to the solder joints (heat-shrunk, straight) on the plug's end
    pw = []
    r = POW_WD / 2
    zm = TRX_Z0 + P.TRX_POCKET[2] / 2
    xj = TRX_X1 + P.TRX_STUB                                            # the end of the stiff joints
    for k, yy in enumerate((P.IN_ROWS_Y[0], P.IN_ROWS_Y[1])):
        x, y = W(1, P.IN_PAD_X, yy)
        zc = P.Z_FLOOR_TOP + 0.1 + r + (POW_WD + 0.1) * k                # in the channel, one over the other
        zp = -P.PCB_T - 0.15 - r                                        # under the PCB, to its pad
        ze = zm + (k - 0.5) * (POW_WD + 0.1)                            # out of the joints
        pw.append(box(POW_X - r, x + r, y - r, y + r, zp - r, zp + r))
        pw.append(box(POW_X - r, POW_X + r, y - r, y + r, min(zc, zp) - r, max(zc, zp) + r))
        pw.append(box(POW_X - r, POW_X + r, CONN_YC - r, y + r, zc - r, zc + r))
        pw.append(box(xj, POW_X + r, CONN_YC - r, CONN_YC + r, zc - r, zc + r))
        pw.append(box(xj, xj + POW_WD, CONN_YC - r, CONN_YC + r, zc - r, ze + r))
        pw.append(box(xj - 0.05, xj + POW_WD, CONN_YC - r, CONN_YC + r, ze - r, ze + r))
    pw.append(box(TRX_X1 + 0.05, xj, CONN_YC - 2.5, CONN_YC + 2.5, zm - 2.5, zm + 2.5))   # the joints, heat-shrunk
    # the pack's lead (two wires side by side, one over the other): out of the middle of the pack's end into the gap,
    # left along it, down beside the plugs and into the female plug's end
    lr = P.LEAD_D / 2
    xc = BAY_X0 + 0.05 + P.BATT_W / 2
    yg = BAY_Y0 - P.LEAD_GAP / 2
    xl = TRX_X0 - lr - 2.5
    lz = (zm - P.LEAD_D, zm + P.LEAD_D)
    lead = [box(xc - lr, xc + lr, yg - lr, BAY_Y0, *lz), box(xl - lr, xc + lr, yg - lr, yg + lr, *lz),
            box(xl - lr, xl + lr, CONN_YC - lr, yg + lr, *lz), box(xl - lr, TRX_X0 - 0.05, CONN_YC - lr, CONN_YC + lr, *lz)]
    w["battery_lead"] = union(lead)
    w["power_wires"] = union(pw)
    return w


# ======================================================================================================= EXPORT
FLIP = ("lid", "knob", "pot_gear", "plunger", "slider_pad", "plunger_cap")             # top face down; the door prints outside down


def print_orient(name, shape):
    s = shape
    if name in FLIP:
        s = Rot(180, 0, 0) * s
    if name in ("slider_min", "slider_max"):
        s = Rot(90, 0, 0) * s
    if name == "shuttle":
        s = Rot(-90, 0, 0) * s                         # fin face down: the fin, then the arm, then the rack grow up
    bb = s.bounding_box()
    return Pos(-(bb.min.X + bb.max.X) / 2, -(bb.min.Y + bb.max.Y) / 2, -bb.min.Z) * s


KIT_PARTS = {
    "tray": (lambda: tray(), 1, "body colour", "the testers' floor: PCB rests, rack rails, lane floors, wire channels, the TRX plug's pad, servo windows"),
    "lid": (lambda: lid(), 1, "body colour", "the top: walls, lanes and scales, labels, LED holes, the battery strip's springs and stop, nut slots"),
    "door": (lambda: door(), 1, "tough", "battery door with the latch tab"),
    "dial": (lambda: dial_local(), 2, "tough", "the dial's shaft: 14-tooth gear, 10-tooth rack pinion, nut slot"),
    "knob": (lambda: knob_local(), 2, "accent colour", "the knob you turn"),
    "idler": (lambda: idler_local(), 2, "tough", "idler (10 teeth)"),
    "pot_gear": (lambda: pot_gear_local(), 2, "tough", "pot gear (14 teeth): pressed onto the pot shaft"),
    "shuttle": (lambda: shuttle_local(), 2, "tough, dark", "rack, arm and stop fin (paint the fin's tip red)"),
    "slider_min": (lambda: slider_local("min"), 2, "tough", "left limit slider"),
    "slider_max": (lambda: slider_local("max"), 2, "tough", "right limit slider"),
    "slider_pad": (lambda: pad_local("min"), 4, "accent colour", "finger pad: press onto a slider's stem (turn it to point inward)"),
    "plunger": (lambda: plunger_local(), 2, "red", "Select plunger (from inside the lid)"),
    "plunger_cap": (lambda: plunger_cap_local(), 2, "red", "Select button cap: press onto the plunger from outside"),
    "cap": (lambda: cap_local(), 2, "red", "cap over the knob's bolt head (press in)"),
}


def clean_stl(f):
    import trimesh
    m = trimesh.load(str(f))
    m.merge_vertices(digits_vertex=4)
    m.remove_unreferenced_vertices()
    assert m.is_watertight, f
    m.export(str(f))


def export_kit(names=None):
    KIT.mkdir(exist_ok=True)
    info = {}
    for name, (fn, n, mat, what) in KIT_PARTS.items():
        if names and name not in names:
            continue
        s = print_orient(name, fn())
        f = KIT / f"{name}.stl"
        big = name in ("tray", "lid", "door")
        export_stl(s, str(f), tolerance=0.02 if big else 0.01, angular_tolerance=0.2 if big else 0.1)
        clean_stl(f)
        bb = s.bounding_box()
        info[name] = dict(count=n, material=mat, what=what, size_mm=[round(bb.size.X, 1), round(bb.size.Y, 1),
                                                                    round(bb.size.Z, 1)], volume_ml=round(s.volume / 1000, 2))
        print("kit", name, info[name]["size_mm"], info[name]["volume_ml"], flush=True)
    return info


CRITICAL = {                                    # faces that must not get supports (our rule 3)
    "tray": "rails, lane floors, PCB rests (all face up; supports only under the floor)",
    "lid": "lane teeth, journals, bearing, nut slots, door grooves (all face up)",
    "door": "tongues, latch hook (face up)",
    "dial": "pinion teeth, D-flat, nut slot",
    "knob": "D-bore, countersink",
    "idler": "teeth, bore",
    "pot_gear": "teeth, bore and its lands (hub end down)",
    "shuttle": "rack teeth, rail groove",
    "slider_min": "detent teeth, spring nubs, the stem's top",
    "slider_max": "detent teeth, spring nubs, the stem's top",
    "slider_pad": "the socket",
    "plunger": "-",
    "plunger_cap": "the socket",
    "cap": "-",
}
PLATES = {k: 2 if k in ("tray", "door") else 1 for k in CRITICAL}     # lid + small parts / tray + door


def write_print_list(info):
    rows = []
    for k, (name, d) in enumerate(info.items(), 1):
        sx, sy, sz = d["size_mm"]
        rows.append(f"| {k} | `{name}.stl` | {d['count']} | {PLATES.get(name, 1)} | {d['material']} | "
                    f"{sx} x {sy} x {sz} | {d['volume_ml']} ml | {CRITICAL[name]} | {d['what']} |")
    total = sum(d["count"] * d["volume_ml"] for d in info.values())
    text = f"""# Analog Servo Tester {P.VERSION}: print list

**{P.VERSION} is not printed yet** (we printed v4: the battery fits; the TRX plugs had no room, fixed in v5). Generated by `cad/servo_tester.py` (rebuild instead of editing). Units: mm. Every STL is one
closed solid, already in its printing pose: lay it on the plate **as exported** (flat; the first-named face down).

Printer: Saturn 4 Ultra 16K (plate 211.68 x 118.37, Z 220), lift **5 mm** on supports, **Light** preset, mode
**+Platform** (supports grow only from the plate). The body is longer than the plate is deep (109.8 mm usable), so
the lid, the tray and the door lie **turned 90°** (their long side along the plate's 211 mm): plate 1 = `lid` + the
small parts, plate 2 = `tray` + `door`. No clear resin:
every part is opaque.

| # | File | Print | Plate | Resin | Size as printed | Volume each | No supports on | What it is |
|---|---|---|---|---|---|---|---|---|
""" + "\n".join(rows) + f"""

Resin: about **{total:.0f} ml** in all.

Poses: `tray` floor down; `lid` top down (the dial collars stand on the supports); `door` outside down; `knob` top
down; `pot_gear` hub end down; `shuttle` on its side, fin face down; sliders on their side; `slider_pad` top down;
`plunger` top end down; `plunger_cap` top down;
`dial`, `idler`, `cap` as modelled.

After washing: clear the bores, the pot gear's lands, the slider and lane teeth and the nut slots with a pick; cure.
Hardware, M3 only: every bolt goes into an M3 nut held in a slot; nothing threads into the plastic (no tapped holes,
no inserts, no self-tapping screws). 6 x M3 x 14 countersunk bolts + 6 M3 nuts (body), 2 x M3 x 8 countersunk
bolts + 2 M3 nuts (dials).
"""
    (KIT / "PRINT_LIST.md").write_text(text)


def make_all():
    return {"tray": tray(), "lid": lid(), "door": door()}


if __name__ == "__main__":
    import time
    t0 = time.time()
    (OUT / "parts").mkdir(parents=True, exist_ok=True)
    big = make_all()
    print("body parts", round(time.time() - t0, 1), "s", flush=True)
    for k, v in big.items():
        export_stl(v, str(OUT / "parts" / f"{k}.stl"), tolerance=0.02,
                   angular_tolerance=0.2)
    for i in range(2):
        m = P.MODULES[i]
        for k, v in {**moving(i), **fixed_small(i)}.items():
            if k == "shuttle":                          # the fin's tip in the slot, apart, so the pictures paint it red
                tip = box(-200, 200, -200, 200, P.Z_CEIL - 0.62, P.Z_TOP + 1)
                export_stl(v & tip, str(OUT / "parts" / f"pointer_{m}.stl"), tolerance=0.01, angular_tolerance=0.15)
                v = v - tip
            export_stl(v, str(OUT / "parts" / f"{k}_{m}.stl"), tolerance=0.01, angular_tolerance=0.15)
        for k, v in board(i).items():
            export_stl(v, str(OUT / "parts" / f"board_{k}_{m}.stl"), tolerance=0.03, angular_tolerance=0.2)
        export_stl(plugs(i), str(OUT / "parts" / f"plug_{m}.stl"))
    for k, v in wiring().items():
        export_stl(v, str(OUT / "parts" / f"{k}.stl"), tolerance=0.03, angular_tolerance=0.2)
    info = export_kit()
    (OUT / "kit.json").write_text(json.dumps(info, indent=1))
    write_print_list(info)
    print("done", round(time.time() - t0, 1), "s")
