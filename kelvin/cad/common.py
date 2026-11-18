"""Kelvin: frames, 2D/3D helpers and the bought parts (testers, servo plugs, battery, TRX plugs, wires)."""
import sys
from math import cos, sin, radians, degrees, atan2
from pathlib import Path

from build123d import (Align, Axis, Face, Plane, Pos, Rot, Shell, Solid, Text, Wire, extrude, revolve, Polygon)
from shapely.geometry import Point, Polygon as SPoly, box as sbox

sys.path.insert(0, str(Path(__file__).resolve().parent))
import params as P  # noqa: E402
from cadlib import box, cyl, cone, poly_solid  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
KIT = ROOT / "print_kit"
DECK = Pos(0, 0, P.Z0) * Rot(P.TILT, 0, 0)                  # deck frame -> world


def LOC(i):
    """Board frame of module i -> deck frame (OUT edge to the front, pot at (XP[i], 0))."""
    return Pos(P.XP[i], 0, 0) * Rot(0, 0, 90) * Pos(-P.POT_XY[0], -P.POT_XY[1], 0)


def W(i, bx, by):
    return P.board_to_world(i, bx, by)


def DIAL(i, deg=0.0, dx=0.0, dy=0.0):
    """Knob frame of module i -> deck frame, turned deg from 1500 us (pointer at +y)."""
    return Pos(P.XP[i] + dx, dy, 0) * Rot(0, 0, deg)


def psi(us):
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


def face_text(s, size, origin, right, normal, depth=0.5):
    t = extrude(Text(s, size, font_path=P.FONT, align=(Align.CENTER, Align.CENTER)), depth + 0.5)
    o = tuple(origin[k] - normal[k] * depth for k in range(3))
    return Plane(origin=o, x_dir=right, z_dir=normal) * t


# ---------------------------------------------------------------------------------------------------- 2D helpers
def sector(r0, r1, a0, a1, cx=0.0, cy=0.0):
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


def polyhedron(pts, faces):
    return Solid(Shell([Face(Wire.make_polygon([pts[i] for i in f], close=True)) for f in faces]))


def revolved(rz, a0, a1, cx=0.0, cy=0.0):
    """Revolve a polygon given in (r, z) about the z axis from a0 to a1 degrees, centred on (cx, cy)."""
    f = Plane.XZ * Polygon(*[(r, z) for (r, z) in rz], align=None)
    s = Rot(0, 0, a0) * revolve(f, Axis.Z, a1 - a0)
    return Pos(cx, cy, 0) * s


def wedge_notch(r0, r1, a_top, a_deep, z_top, depth):
    """One sawtooth notch: the steep face is the radial plane at a_deep (depth deep), the ramp climbs back to the top
    at a_top. A closed polyhedron (the ramp is split in two triangles)."""
    def p(r, a, z):
        return (r * cos(radians(a)), r * sin(radians(a)), z)
    pts = [p(r0, a_top, z_top), p(r0, a_deep, z_top), p(r0, a_deep, z_top - depth),
           p(r1, a_top, z_top), p(r1, a_deep, z_top), p(r1, a_deep, z_top - depth)]
    s = polyhedron(pts, [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (0, 3, 2), (2, 3, 5)])
    if s.volume < 0:
        s = polyhedron(pts, [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (0, 2, 3), (2, 5, 3)])
    return s


# ======================================================================================================== BOARD
def in_pin(y, half):
    (x0, z0), (x1, z1) = P.IN_PIN_BASE, P.IN_TIP
    ang = degrees(atan2(z1 - z0, x1 - x0))
    t = lambda x: (x - x0) / cos(radians(ang))                               # noqa: E731
    bar = box(t(x0 - 0.5), t(x1), y - half, y + half, -half, half)
    return Pos(x0, 0, z0) * Rot(0, -ang, 0) * bar


def board_local():
    b = {}
    b["pcb"] = box(0, P.PCB_L, 0, P.PCB_W, -P.PCB_T, 0)
    for (hx, hy) in P.HOLES:
        b["pcb"] -= cyl(hx, hy, -P.PCB_T - 1, 1, 2.4)
    px, py = P.POT_XY
    bx_, by_, bh_ = P.POT_BODY
    pot = box(px - bx_ / 2, px + bx_ / 2, py - by_ / 2, py + by_ / 2, 0, bh_)
    pot += cyl(px, py, bh_ - 0.01, P.POT_TOP, 6.8)
    pot += cyl(px, py, P.POT_TOP - 0.01, P.SHAFT_TOP, P.SHAFT_D)
    pot += cyl(px, py + by_ / 2 + 0.6, 0, 4.5, 3.0)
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
    oy = P.OUT_ROWS_Y[1]
    x1 = P.OUT_BODY_X[0]
    return union(box(x1 - P.PLUG_L, x1, oy - P.PLUG_W / 2, oy + P.PLUG_W / 2, z - P.PLUG_H / 2 + 0.02,
                     z + P.PLUG_H / 2 - 0.02) for z in P.OUT_PIN_Z)


def board(i):
    """Deck frame."""
    return {k: LOC(i) * v for k, v in board_local().items()}


def plugs(i):
    return LOC(i) * plugs_local()


def sel_xy(i):
    return W(i, *P.BTN_XY)


def led_xy(i):
    return [W(i, *p) for p in P.LED_XY]


def pads(i):
    """Deck-frame (x, y) of a module's IN pads '-' and '+' (under the PCB)."""
    return [W(i, P.IN_PAD_X, P.IN_ROWS_Y[0]), W(i, P.IN_PAD_X, P.IN_ROWS_Y[1])]


# ======================================================================================================= WIRING
def wbox(p0, p1, r):
    (x0, y0, z0), (x1, y1, z1) = p0, p1
    return box(min(x0, x1) - r, max(x0, x1) + r, min(y0, y1) - r, max(y0, y1) + r, min(z0, z1) - r, max(z0, z1) + r)


def wire_path(pts, r):
    return union(wbox(pts[k], pts[k + 1], r) for k in range(len(pts) - 1))


TRX_Z0 = P.FLOOR_T + 0.2
WIRE_Y = 16.75                                             # world y of the A-B run behind the boards
POW_Y = 9.6                                                # the power pair passes B's guide here (deck y)
RW = 0.85                                                  # 20 AWG with insulation, as a square bar


def pad_world(i, k):
    x, y = pads(i)[k]
    return P.to_world(x, y, -P.PCB_T - RW)


def battery_parts():
    """World frame: the pack in its compartment, the mated TRX plugs (the male through the compartment's front wall),
    the pack's lead."""
    w = {}
    x0, x1 = P.PACK_X
    y0 = P.BAY_Y[0] + 0.4
    w["battery"] = box(x0, x1, y0, y0 + P.BATT_W, P.FLOOR_T + 0.2, P.FLOOR_T + 0.2 + P.BATT_H)
    tx0, tx1 = P.TRX_X
    ty0, ty1 = P.TRX_Y
    w["trx_male"] = box(tx0, tx1, ty0, ty1 - P.TRX_FEMALE, TRX_Z0, TRX_Z0 + P.TRX_H)
    w["trx_female"] = box(tx0, tx1, ty1 - P.TRX_FEMALE, ty1, TRX_Z0, TRX_Z0 + P.TRX_H)
    lr = P.LEAD_D / 2
    xm, zm = (tx0 + tx1) / 2, TRX_Z0 + P.TRX_H / 2
    ym = y0 + P.BATT_W / 2
    xg = x1 + 5.0
    yb = P.BAY_Y[1] - lr - 0.1                                # behind the female plug, just inside the back wall
    lead = []
    for dz in (-lr, lr):
        z = zm + dz
        lead.append(wire_path([(x1 + lr, ym, z), (xg, ym, z), (xg, yb, z), (xm, yb, z), (xm, ty1 + lr, z)], lr - 0.02))
    w["battery_lead"] = union(lead)
    return w


def wiring():
    """World frame: the male plug's solder joints, its pair to B's IN pads, the A-B pair."""
    w = {}
    tx0, tx1 = P.TRX_X
    ty0 = P.TRX_Y[0]
    xm, zm = (tx0 + tx1) / 2, TRX_Z0 + P.TRX_H / 2
    zf = P.FLOOR_T + RW + 0.02
    pw = [box(xm - 2.5, xm + 2.5, ty0 - P.TRX_STUB, ty0 + 0.05, zm - 2.5, zm + 2.5)]
    yj = ty0 - P.TRX_STUB
    for (dx, k) in ((-0.3, 1), (1.7, 0)):                  # clear of B's corner guide
        px, py, pz = pad_world(1, k)
        x = xm + dx
        py_g = POW_Y + 0.3                                    # through the gap in B's guide (deck y 8.4..10.7)
        pw.append(wire_path([(x, yj + 0.5, zm), (x, py_g, zm), (x, py_g, zf), (px, py_g, zf), (px, py, zf),
                             (px, py, pz)], RW))
    w["power_wires"] = union(pw)
    jw = []
    for (dy, k) in ((-0.95, 0), (0.95, 1)):
        ax, ay, az = pad_world(0, k)
        bx, by, bz = pad_world(1, k)
        y = WIRE_Y + dy
        jw.append(wire_path([(ax, ay, az), (ax, ay, zf), (ax, y, zf), (bx, y, zf), (bx, by, zf), (bx, by, bz)], RW))
    w["jumper_wires"] = union(jw)
    return w
