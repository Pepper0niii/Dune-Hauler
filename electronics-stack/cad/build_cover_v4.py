"""Build the optional v4 cover: a sculpted shell that sits on the base's rim, on 4 locating pins.

    python electronics-stack/cad/build_cover_v4.py       # cad/out_v4/cover.stl (print orientation), cover.step (assembled)

The shell is swept through horizontal sections. Each section is a rounded rectangle whose corner radius grows with
height, whose front and rear reach differ (a raised cab over the PCA9685 at the front, a long falling deck at the
rear), and whose sides pull in between the wheel positions while staying full near them, so fender-like shoulders
form. It reads as a vehicle without copying any car. The section table is interpolated smoothly in height, so the
surface curves in both directions everywhere.

Built as an exact triangle mesh (manifold3d booleans), so the STEP is a faceted solid: it opens in SolidWorks as a
body you can measure and section, not as editable surfaces. Wall 2 mm; check_fit_v4.py checks the clearance inside.
Openings: the switch lever pokes through the top, USB-C at the rear, a 5-slot grille on the front.
"""
import math, pathlib, sys
import numpy as np
import manifold3d as mf
import trimesh

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from layout_v4 import build  # noqa: E402

LO = build()
TL, TW, RT = LO["TL"], LO["TW"], LO["RT"]
C = LO["cover"]
WALL = C["wall"]
OUT = HERE / "out_v4"

# z (tray frame), front reach, rear reach, half width, corner radius, side tuck between the wheels
LEVELS = np.array([
    (RT,    74.5, 74.5, 65.0,  4.5, 0.0),
    (20.0,  74.5, 74.5, 65.0,  4.5, 0.0),
    (27.0,  74.4, 74.1, 64.8,  8.0, 0.6),
    (33.0,  74.1, 72.9, 64.2, 12.0, 1.6),
    (38.0,  73.7, 70.0, 62.8, 16.0, 3.0),
    (42.0,  72.9, 64.5, 60.0, 20.0, 4.0),
    (45.5,  70.5, 55.0, 55.0, 22.0, 4.0),
    (48.0,  63.0, 42.0, 46.0, 22.0, 2.5),
    (49.6,  50.0, 26.0, 32.0, 18.0, 1.0),
    (50.5,  30.0, 10.0, 14.0,  9.0, 0.0),
])
WHEEL_X, WHEEL_S = 47.0, 16.0          # where the shoulders stay full (front and rear), and how wide
NP, NZ = 4 * 25 + 4 * 20, 70                       # points per section, sections


def params(z):
    """Smooth (monotone cubic) interpolation of the section table at height z."""
    zs = LEVELS[:, 0]
    out = []
    for j in range(1, LEVELS.shape[1]):
        ys = LEVELS[:, j]
        out.append(float(_pchip(zs, ys, z)))
    return out


def _pchip(x, y, xq):
    i = int(np.clip(np.searchsorted(x, xq) - 1, 0, len(x) - 2))
    h = np.diff(x)
    d = np.diff(y) / h
    m = np.zeros_like(y)
    for k in range(1, len(y) - 1):
        if d[k - 1] * d[k] > 0:
            w1, w2 = 2 * h[k] + h[k - 1], h[k] + 2 * h[k - 1]
            m[k] = (w1 + w2) / (w1 / d[k - 1] + w2 / d[k])
    m[0], m[-1] = d[0], d[-1]
    t = (xq - x[i]) / h[i]
    h00, h10, h01, h11 = 2 * t**3 - 3 * t**2 + 1, t**3 - 2 * t**2 + t, -2 * t**3 + 3 * t**2, t**3 - t**2
    return h00 * y[i] + h10 * h[i] * m[i] + h01 * y[i + 1] + h11 * h[i] * m[i + 1]


def ring(z, inset=0.0):
    af, ar, b, r, tuck = params(z)
    af, ar, b, r = af - inset, ar - inset, b - inset, max(r - inset, 0.6)
    # 4 corner arcs (dense, so the corners stay round) joined by straights, the same 180 points at every level
    cs = ((af - r, b - r, 0), (-ar + r, b - r, 90), (-ar + r, -b + r, 180), (af - r, -b + r, 270))
    xs, ys = [], []
    for i, (cx, cy, a0) in enumerate(cs):
        for k in range(25):
            a = math.radians(a0 + 90 * k / 24)
            xs.append(cx + r * math.cos(a)); ys.append(cy + r * math.sin(a))
        nx, ny, _ = cs[(i + 1) % 4]
        na = math.radians(cs[(i + 1) % 4][2])
        ex, ey = cx + r * math.cos(math.radians(a0 + 90)), cy + r * math.sin(math.radians(a0 + 90))
        sx_, sy_ = nx + r * math.cos(na), ny + r * math.sin(na)
        for k in range(1, 21):
            t = k / 21
            xs.append(ex + t * (sx_ - ex)); ys.append(ey + t * (sy_ - ey))
    xs, ys = np.array(xs), np.array(ys)
    full = np.maximum(np.exp(-((xs - WHEEL_X) / WHEEL_S) ** 2), np.exp(-((xs + WHEEL_X) / WHEEL_S) ** 2))
    ys = ys * (1.0 - tuck * (1.0 - full) / max(b, 1.0))
    return np.column_stack([xs, ys, np.full(NP, z)])


def body(inset=0.0, z0=RT, z_top_drop=0.0):
    """Closed solid: stacked rings, a flat bottom, a fan to a rounded crown point."""
    ztop = LEVELS[-1, 0]
    zs = z0 + (ztop - z0) * (1 - np.cos(np.linspace(0, math.pi / 2, NZ))) ** 0.8 if False else np.linspace(z0, ztop, NZ)
    rings = []
    for z in zs:
        zz = z - z_top_drop * ((z - z0) / (ztop - z0)) ** 2 if z_top_drop else z
        rr = ring(min(max(z, LEVELS[0, 0]), ztop), inset)
        rr[:, 2] = zz
        rings.append(rr)
    V = np.vstack(rings)
    F = []
    for i in range(NZ - 1):
        a, b = i * NP, (i + 1) * NP
        for k in range(NP):
            k2 = (k + 1) % NP
            F += [(a + k, a + k2, b + k2), (a + k, b + k2, b + k)]
    top_c = len(V)
    last = rings[-1]
    V = np.vstack([V, [last[:, 0].mean(), last[:, 1].mean(), last[0, 2] + 0.5]])
    bot_c = len(V)
    V = np.vstack([V, [rings[0][:, 0].mean(), rings[0][:, 1].mean(), rings[0][0, 2]]])
    a = (NZ - 1) * NP
    for k in range(NP):
        k2 = (k + 1) % NP
        F.append((a + k, a + k2, top_c))
        F.append((k2, k, bot_c))
    m = trimesh.Trimesh(V, np.array(F), process=True)
    if m.volume < 0:
        m.invert()
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32)))


def cyl(x, y, z0, h, d, n=48):
    return mf.Manifold.cylinder(h, d / 2, d / 2, n).translate((x, y, z0))


def cube(x0, x1, y0, y1, z0, z1):
    return mf.Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def make_cover():
    outer = body()
    inner = body(inset=WALL, z0=RT - 1.0, z_top_drop=WALL * 1.15)
    shell = outer - inner
    pd, ph = C["pin"]
    for x, y in LO["pins"]:
        shell = shell + (cyl(x, y, RT, ph + 2.5, 6.8) ^ outer)        # boss inside the wall
        shell = shell - cyl(x, y, RT - 0.1, ph + 1.0, pd + 0.4)       # hole for the rim pin
    sx, sy = LO["switch"]["hole"]
    shell = shell - cyl(sx, sy, 20, 40, 15.0)                       # switch lever comes through the top
    uy, uz = LO["usb"]
    shell = shell - cube(-TL / 2 - 5, -TL / 2 + 8, uy - 7, uy + 7, RT - 1, uz + 6)
    for k in range(5):                                              # front grille, slots shorter as they rise
        z = RT + 9.0 + 4.5 * k
        w = 66 - 7 * k
        shell = shell - cube(TL / 2 - 8, TL / 2 + 5, -w / 2, w / 2, z, z + 2.2)
    return shell


if __name__ == "__main__":
    s = make_cover()
    m = s.to_mesh()
    tm = trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts))
    print("watertight", tm.is_watertight, "volume", round(tm.volume / 1000, 1), "cm3", "size", np.round(tm.extents, 1), "faces", len(tm.faces))
    (OUT / "assembled").mkdir(exist_ok=True)
    tm.export(OUT / "assembled" / "cover.stl")
    import json
    sp = OUT / "support_plan.json"
    plan = json.loads(sp.read_text()) if sp.exists() else {}
    plan["cover"] = "prints rim-down, outside smooth: tree supports (build plate only) under the inside of the roof, out through the open bottom"
    sp.write_text(json.dumps(plan, indent=1))
    pr = tm.copy()
    pr.apply_translation(-np.array([pr.bounds[:, 0].mean(), pr.bounds[:, 1].mean(), pr.bounds[0, 2]]))
    pr.export(OUT / "cover.stl")
    # faceted STEP in the assembled position
    import cadquery as cq
    from OCP.StlAPI import StlAPI_Reader
    from OCP.TopoDS import TopoDS_Shape
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Sewing, BRepBuilderAPI_MakeSolid
    from OCP.TopoDS import TopoDS
    from OCP.ShapeFix import ShapeFix_Solid
    simp = tm.simplify_quadric_decimation(face_count=min(len(tm.faces), 24000)) if hasattr(tm, "simplify_quadric_decimation") else tm
    tmp = OUT / "_cover_step.stl"
    (simp if simp.is_watertight else tm).export(tmp)
    sh = TopoDS_Shape()
    StlAPI_Reader().Read(sh, str(tmp))
    sew = BRepBuilderAPI_Sewing(1e-3)
    sew.Add(sh)
    sew.Perform()
    shell_ = TopoDS.Shell_s(sew.SewedShape())
    solid = BRepBuilderAPI_MakeSolid(shell_).Solid()
    fx = ShapeFix_Solid(solid)
    fx.Perform()
    cq.exporters.export(cq.Workplane().add(cq.Shape.cast(fx.Solid())), str(OUT / "cover.step"))
    tmp.unlink()
    print("step written")
