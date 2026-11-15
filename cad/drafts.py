"""Shape drafts for Clamp Duo (stage 1: pick a shape). Massing models only: the outline, the thickness and where the
dials, sliders, LEDs, Select buttons, servo windows and the battery door go. Every draft is laid out round the real
parts (the measured testers, the 86 x 34 x 17 mm pack with its TRX plug, the dial-rack-slider mechanism), so the one
you pick can be built.

    python cad/drafts.py        writes out/drafts/<draft>/*.stl, renders docs/drafts/*.jpg
"""
import json
import subprocess
import sys
from math import radians
from pathlib import Path

import numpy as np
import trimesh
from build123d import Align, Pos, Polygon, RectangleRounded, Rot, Text, export_stl, extrude
from PIL import Image
from shapely.geometry import Point
from shapely.geometry import box as sbox
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
import params as P  # noqa: E402
from cadlib import box, cyl  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "drafts"
IMG = ROOT / "docs" / "drafts"

Z0, Z1 = P.Z_BOT, P.Z_TOP                        # 22.9 mm body (set by the pot shafts and the 17 mm pack)
DIAL_D, DIAL_H = 17.0, 5.0                       # low dials

BODY, DOOR, YELLOW, RED, LIGHT, DARK, WHITE = "#4a5562", "#5a6674", "#f4c430", "#e8443a", "#d8dee6", "#22272e", "#f3f6f8"

# one tester module, in its own frame (as module B of the paddle: OUT pins to +X, lane above at +Y)
STD = dict(dial_x=0.0, travel=P.T_TRAVEL, x0=-31.6, x1=37.2)          # the mechanism as built now
CMP = dict(dial_x=5.6, travel=P.M * 10 / 2 * radians(P.POT_DEG), x0=-19.2, x1=37.2)  # 10-tooth rack pinion
MOD_Y = (-32.4, 21.6)                            # module's extent across the lane (walls included)


def module_parts(mech):
    """Top features of one module in its frame: (name, solid, colour)."""
    p = []
    dx = mech["dial_x"]
    usmm = 1000.0 / mech["travel"]
    zt = Z1
    p.append(("dial", cyl(dx, -1.5, zt + 0.2, zt + 0.2 + DIAL_H, DIAL_D), YELLOW))
    p.append(("dialcap", cyl(dx, -1.5, zt + 0.2 + DIAL_H - 0.01, zt + 0.5 + DIAL_H, 6.0), RED))
    p.append(("hub", cyl(10.47, -11.69, zt - 0.3, zt + 0.05, 9.0), LIGHT))
    for (lx, ly) in P.LED_XY:
        p.append(("led", cyl(P.TX - lx, -ly, zt - 0.5, zt + 0.05, 4.0), WHITE))
    p.append(("select", cyl(P.TX - P.BTN_XY[0], -P.BTN_XY[1], zt, zt + 1.6, 6.4), RED))
    half = mech["travel"] / 2 + P.FIN_X / 2 + P.SL_L
    ly = -P.LANE_Y_B
    p.append(("slot", box(dx - half + 1.6, dx + half - 1.6, ly - 1.2, ly + 1.2, zt - 0.02, zt + 0.06), DARK))
    for us, s in ((1150, -1), (1850, 1)):
        xf = dx + (us - 1500) / usmm + s * P.FIN_X / 2
        tip = Polygon((0, -2.9), (-10, -2.9), (-10, 2.9), (0, 2.9), (2.5, 0), align=None)
        pad = Pos(xf, ly, zt + 1.2) * (Rot(0, 0, 0 if s < 0 else 180) * extrude(tip, 2.7))
        p.append(("slider", pad, YELLOW))
    p.append(("pointer", box(dx - 0.7, dx + 0.7, ly - 0.9, ly + 0.9, zt - 0.02, zt + 0.6), RED))
    for k in range(3):                           # the three servo windows' plugs, on the OUT side
        z = P.OUT_PIN_Z[k]
        p.append(("plug", box(37.2 - 0.01, 37.2 + 3.0, -14.55 - 3.9, -14.55 + 3.9, z - 1.25, z + 1.25), DARK))
    return p


def place(parts, x, y, deg):
    return [(n, Pos(x, y, 0) * Rot(0, 0, deg) * s, c) for (n, s, c) in parts]


class Mesh:
    """A body made as a mesh (soft outline, rounded top and bottom edges); written straight to STL."""
    def __init__(self, m):
        self.m = m

    def bounding_box(self):
        lo, hi = self.m.bounds
        V = lambda x, y, z: type("V", (), dict(X=float(x), Y=float(y), Z=float(z)))
        return type("BB", (), dict(min=V(*lo), size=V(*(hi - lo))))


def body(shapes, r_top=4.0, r_bot=2.0, soften=7.0, steps=24):
    """Union of 2D shapes (shapely), inside corners rounded by `soften`, extruded to the body with rounded edges."""
    import manifold3d as mf
    poly = unary_union(shapes).buffer(soften, quad_segs=16).buffer(-soften, quad_segs=16)
    poly = orient(poly, 1.0)
    pts = np.asarray(poly.exterior.coords[:-1])
    cs = mf.CrossSection([pts], mf.FillRule.Positive)
    h = Z1 - Z0
    m = cs.extrude(h - r_top - r_bot).translate([0, 0, Z0 + r_bot])
    for r, top in ((r_top, True), (r_bot, False)):
        for k in range(steps):
            t0, t1 = k / steps, (k + 1) / steps
            dz = r * t1
            inset = r - np.sqrt(max(r * r - dz * dz, 0.0))
            sl = cs.offset(-inset, mf.JoinType.Round).extrude(r / steps + 1e-3)
            z = (Z1 - r + r * t0) if top else (Z0 + r - r * t1)
            m = m + sl.translate([0, 0, z])
    me = m.to_mesh()
    return Mesh(trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts)))


def rr(x0, x1, y0, y1, r):
    return sbox(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=16)


def circ(x, y, r):
    return Point(x, y).buffer(r, quad_segs=24)


def label(s, size, x, y, rot=0.0):
    t = extrude(Text(s, size, font_path=P.FONT, align=(Align.CENTER, Align.CENTER)), 0.12)
    return Pos(x, y, Z1 - 0.04) * Rot(0, 0, rot) * t


def door(x0, x1, y0, y1):
    return box(x0, x1, y0, y1, Z0 - 0.05, Z0 + 0.4)


BAY = (P.BAY_W + 3.0, 87.5 + 17.0 + 3.5)        # battery strip: pack + walls across, pack + TRX plug + walls along


def slab(mech):
    """A over B on the right, the battery strip along the left edge, its door underneath."""
    x0, x1 = mech["x0"], mech["x1"]
    ya, yb = 45.5, 0.0
    head_y = (MOD_Y[0], ya + MOD_Y[1])
    h = BAY[1]
    yc = (head_y[0] + head_y[1]) / 2
    Y0, Y1 = yc - h / 2, yc + h / 2
    X0 = x0 - BAY[0]
    b = body([rr(X0, x1, Y0, Y1, 12.0)])
    parts = [("body", b, BODY), ("door", door(X0 + 4, x0 - 1, Y0 + 3, Y1 - 3), DOOR),
             ("name", label(P.NAME, 7.0, (X0 + x0) / 2 + 1, yc, 90), DARK)]
    parts += place(module_parts(mech), 0, ya, 0) + place(module_parts(mech), 0, yb, 0)
    return parts, (x1 - X0, Y1 - Y0)


def wide_head(mech, handle):
    """Both modules side by side, turned so the servo plugs leave at the far end; a battery handle (paddle) or a
    battery bar with two grips (two-hand)."""
    w = mech["x1"] - mech["x0"]
    off = MOD_Y[1] - MOD_Y[0] - 4.0                                   # module pitch side by side
    # module frame turned +90: X' = -Y, Y' = X
    xa, xb = 0.0, off
    hx0, hx1 = -MOD_Y[1], off - MOD_Y[0]
    hy0, hy1 = mech["x0"], mech["x1"]
    cx = (hx0 + hx1) / 2
    shapes = [rr(hx0, hx1, hy0, hy1, 12.0)]
    parts = []
    if handle == "paddle":
        hw = P.BAY_W + 6.0
        y_end = hy0 - BAY[1]
        shapes.append(rr(cx - hw / 2, cx + hw / 2, y_end, hy0 + 10, 8.0))
        parts.append(("door", door(cx - hw / 2 + 3, cx + hw / 2 - 3, y_end + 3, hy0 - 1), DOOR))
        parts.append(("name", label(P.NAME, 6.5, cx, (y_end + hy0) / 2, 90), DARK))
        size = (hx1 - hx0, hy1 - y_end)
    else:
        bw, bh = BAY[1] + 2.0, BAY[0] + 2.0
        by0 = hy0 - bh + 6.0
        shapes.append(rr(cx - bw / 2, cx + bw / 2, by0, hy0 + 8, 10.0))
        for gx in (cx - bw / 2 + 14, cx + bw / 2 - 14):
            shapes.append(circ(gx, by0 + 4, 21.0))
        parts.append(("door", door(cx - bw / 2 + 5, cx + bw / 2 - 5, by0 + 3, hy0 - 1), DOOR))
        parts.append(("name", label(P.NAME, 6.5, cx, by0 + bh / 2 - 6, 0), DARK))
        size = (bw + 2 * (21 - 14), hy1 - (by0 + 4 - 21))
    parts.insert(0, ("body", body(shapes), BODY))
    parts += place(module_parts(mech), xa, 0, 90) + place(module_parts(mech), xb, 0, 90)
    return parts, size


DRAFTS = {
    "slab": dict(title="Slab", mech=STD, build=lambda: slab(STD), hold="one hand, from below; thumb on the dials",
                 note="The mechanism as checked now. Battery along the left edge."),
    "compact": dict(title="Compact slab", mech=CMP, build=lambda: slab(CMP), hold="one hand, from below; thumb on the dials",
                    note="Smaller rack pinion: the head is 12 mm narrower. Fits one print plate."),
    "paddle": dict(title="Short paddle", mech=CMP, build=lambda: wide_head(CMP, "paddle"), hold="one hand, by the handle",
                   note="Testers side by side in a wide head, servo plugs out of the far end, battery in the handle."),
    "gamepad": dict(title="Two-grip", mech=CMP, build=lambda: wide_head(CMP, "bar"), hold="two hands, a thumb on each dial",
                    note="Testers side by side, battery in the bar between two grips. Each hand runs one tester."),
}


def write_scene(name, parts, folder):
    folder.mkdir(parents=True, exist_ok=True)
    sc = []
    count = {}
    for (n, s, c) in parts:
        k = count.get(n, 0)
        count[n] = k + 1
        f = f"{name}_{n}{k}.stl"
        if isinstance(s, Mesh):
            s.m.export(str(folder / f))
        else:
            export_stl(s, str(folder / f), tolerance=0.05, angular_tolerance=0.3)
        sc.append(dict(name=f"{name}_{n}{k}", file=f, color=c, explode=[0, 0, 0]))
    return sc


def card(x, y):
    """A bank card (85.6 x 54) for scale in the line-up."""
    return Pos(x, y, Z0) * extrude(RectangleRounded(85.6, 54.0, 3.2), 0.8)


def render(scene_json, views, w=1400, h=1000):
    tmp = OUT / "renders"
    tmp.mkdir(parents=True, exist_ok=True)
    vf = tmp / "views.json"
    vf.write_text(json.dumps(views))
    subprocess.run(["node", str(ROOT / "tools" / "render.js"), str(scene_json), str(vf), str(tmp), str(w), str(h), "1"],
                   check=True)
    IMG.mkdir(parents=True, exist_ok=True)
    for v in views:
        Image.open(tmp / f"{v['name']}.png").convert("RGB").save(IMG / f"{v['name']}.jpg", quality=86, optimize=True)


if __name__ == "__main__":
    info, line = {}, []
    # the paddle as it is now, for comparison
    hx, hy, ha = P.HEAD_X, P.HEAD_Y, P.HANDLE_Y
    hw = P.HANDLE_W
    now = body([rr(hx[0], hx[1], hy[0], hy[1], 9.0), rr(P.HANDLE_XC - hw / 2, P.HANDLE_XC + hw / 2, ha[0], ha[1], 6.0)])
    bb = now.bounding_box()
    line.append(("now_body", Mesh(now.m.copy().apply_translation([-bb.min.X, -bb.min.Y, 0])), "#b8c0ca"))
    x = bb.size.X + 26.0
    for name, d in DRAFTS.items():
        parts, size = d["build"]()
        folder = OUT / name
        sc = write_scene(name, parts, folder)
        (folder / "scene.json").write_text(json.dumps(dict(parts=sc)))
        bb = parts[0][1].bounding_box()
        info[name] = dict(title=d["title"], hold=d["hold"], note=d["note"],
                          size_mm=[round(bb.size.X, 1), round(bb.size.Y, 1), round(Z1 - Z0, 1)],
                          with_dials=round(Z1 - Z0 + 0.2 + DIAL_H + 0.3, 1))
        print(name, info[name]["size_mm"], flush=True)
        render(folder / "scene.json", [
            dict(name=f"{name}_hero", dir=[-0.5, -1.0, 1.25], zoom=1.15, bg="#eceff3"),
            dict(name=f"{name}_side", dir=[0.35, -1.0, 0.28], zoom=1.25, bg="#eceff3"),
        ], 1200, 900)
        # the line-up: every draft at the same scale, side by side
        dx = x - bb.min.X
        for (n, s_, c) in parts:
            if n not in ("body", "dial", "slider", "select", "name"):
                continue
            if isinstance(s_, Mesh):
                line.append((f"{name}_{n}", Mesh(s_.m.copy().apply_translation([dx, -bb.min.Y, 0])), c))
            else:
                line.append((f"{name}_{n}", Pos(dx, -bb.min.Y, 0) * s_, c))
        x += bb.size.X + 18.0
    line.append(("card", card(x + 43, 27), "#f2efe6"))
    folder = OUT / "lineup"
    sc = write_scene("lineup", line, folder)
    (folder / "scene.json").write_text(json.dumps(dict(parts=sc)))
    render(folder / "scene.json", [dict(name="lineup", dir=[0, -0.0001, 1], up=[0, 1, 0], ortho=True, zoom=1.9,
                                        bg="#ffffff", key=[-0.4, 0.9, 0.6], keyI=2.6, hemiI=1.3)], 2600, 1000)
    im = Image.open(IMG / "lineup.jpg")
    a = np.asarray(im.convert("L")) < 245
    ys, xs = np.nonzero(a)
    im.crop((max(xs.min() - 30, 0), max(ys.min() - 30, 0), xs.max() + 30, ys.max() + 30)).save(IMG / "lineup.jpg", quality=88)
    (IMG / "drafts.json").write_text(json.dumps(info, indent=1))
