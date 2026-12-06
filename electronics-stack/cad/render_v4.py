"""Renders of print design v4 (and meshes for the 3D viewer page).

    python electronics-stack/cad/render_v4.py         # cad/out_v4/render/*.png and cad/out_v4/viewer/*.stl

Views: the base empty, with every component, and with the cover (if cad/out_v4/cover.step exists); top, iso, side.
Components are drawn as the layout's boxes (the same ones the fit check uses), in their colours.
"""
import pathlib, sys
import numpy as np
import pyvista as pv
import trimesh
import cadquery as cq

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from layout_v4 import build  # noqa: E402

pv.OFF_SCREEN = True
LO = build()
OUT = HERE / "out_v4"
REN, VW = OUT / "render", OUT / "viewer"
REN.mkdir(exist_ok=True)
VW.mkdir(exist_ok=True)

COL = {"hub": "#2e7d32", "esp": "#212121", "usb": "#9e9e9e", "mpu": "#1565c0", "opto": "#f5f5f5", "port": "#fdd835",
       "pca": "#6a1b9a", "buck": "#1e88e5", "remote": "#0d47a1", "dock": "#00838f", "fuse": "#c62828",
       "splitter": "#ff8f00", "switch": "#616161", "pdb": "#c0a062"}
PRINTED = {"base": "#eceff1", "hub_clamp_1": "#37474f", "hub_clamp_2": "#37474f", "cover": "#8a1538"}


def step_mesh(name):
    if name == "cover":
        a = OUT / "assembled" / "cover.stl"
        return trimesh.load(a) if a.exists() else None
    p = OUT / f"{name}.step"
    if not p.exists():
        return None
    s = cq.importers.importStep(str(p))
    tmp = OUT / f"_{name}_asm.stl"
    cq.exporters.export(s, str(tmp), tolerance=0.05, angularTolerance=0.2)
    m = trimesh.load(tmp)
    tmp.unlink()
    return m


def comp_meshes():
    by = {}
    for c in LO["comps"]:
        name, kind, x0, x1, y0, y1, z0, z1 = c[:8]
        if "underside" in name:
            continue
        b = trimesh.creation.box(extents=(x1 - x0, y1 - y0, z1 - z0))
        b.apply_translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
        by.setdefault(kind, []).append(b)
    # wires along the grooves (thin tubes at the groove bottom) so the routing reads
    FT, d = LO["FT"], LO["channel"]["depth"]
    wires = []
    for g in LO["grooves"]:
        for a, b_ in zip(g["pts"][:-1], g["pts"][1:]):
            L = float(np.hypot(b_[0] - a[0], b_[1] - a[1]))
            if L < 0.1:
                continue
            for off in ((-1.5, 0.0), (1.5, 0.0)) if g["w"] >= 8 else ((-1.2, 0.0), (1.2, 0.0)):
                cylm = trimesh.creation.cylinder(radius=1.1, height=L, sections=10)
                ang = np.arctan2(b_[1] - a[1], b_[0] - a[0])
                R = trimesh.transformations.rotation_matrix(np.pi / 2, (0, 1, 0))
                R2 = trimesh.transformations.rotation_matrix(ang, (0, 0, 1))
                cylm.apply_transform(R)
                cylm.apply_transform(R2)
                nx, ny = -np.sin(ang), np.cos(ang)
                cylm.apply_translation(((a[0] + b_[0]) / 2 + off[0] * nx, (a[1] + b_[1]) / 2 + off[0] * ny, FT - d + 1.2))
                wires.append(cylm)
    out = {k: trimesh.util.concatenate(v) for k, v in by.items()}
    out["wires"] = trimesh.util.concatenate(wires)
    return out


def car_meshes():
    car = LO["D"]["car"]
    dz = -LO["rails"]["h"]
    X = lambda xd: xd - LO["deck_x"]
    m = []
    deck = trimesh.creation.box(extents=(car["deck"]["length"], car["deck"]["width"], 4))
    deck.apply_translation((X(car["deck"]["length"] / 2), 0, dz - 2))
    m.append(deck)
    b = car["bump_rect"]
    lid = trimesh.creation.box(extents=(b["length"], b["width"], b["height"]))
    lid.apply_translation((X(b["x_from_rear"] + b["length"] / 2), 0, dz + b["height"] / 2))
    m.append(lid)
    rb = car["bump_round"]
    spk = trimesh.creation.cylinder(radius=rb["diameter"] / 2, height=rb["height"], sections=48)
    spk.apply_translation((X(rb["x_center"]), rb["y_center"], dz + rb["height"] / 2))
    m.append(spk)
    arm = trimesh.creation.box(extents=(16, car["deck"]["width"] + 10, 12))
    arm.apply_translation((X(car["deck"]["length"]) + 8, 0, dz + 6))
    return trimesh.util.concatenate(m), arm


def tyres():
    car = LO["D"]["car"]
    X = lambda xd: xd - LO["deck_x"]
    out = []
    for sg in (1, -1):
        t = trimesh.creation.cylinder(radius=45, height=40, sections=48)          # size not measured: for the picture only
        t.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, (1, 0, 0)))
        t.apply_translation((X(car["rear_axle_x"]), sg * (car["rear_tire_gap"] / 2 + 20), -LO["rails"]["h"] - 10))
        out.append(t)
    return trimesh.util.concatenate(out)


def to_pv(m):
    return pv.wrap(m)


def shot(meshes, path, view, cover=False, size=(1400, 1000)):
    p = pv.Plotter(off_screen=True, window_size=size)
    p.set_background("white")
    for m, col, op in meshes:
        pm = to_pv(m)
        p.add_mesh(pm, color=col, opacity=op, smooth_shading=False, specular=0.15)
        if op > 0.9:
            p.add_mesh(pm.extract_feature_edges(28, boundary_edges=False, non_manifold_edges=False), color="#263238", line_width=1)
    if view == "top":
        p.view_xy()
        p.camera.up = (0, 1, 0)
        p.enable_parallel_projection()
    elif view == "side":
        p.view_xz(negative=False)
        p.camera.azimuth = 0
        p.enable_parallel_projection()
    else:
        p.camera_position = [(330, 300, 280), (0, 0, 8), (0, 0, 1)]
    p.add_axes(line_width=2, labels_off=False, xlabel="front", ylabel="left", zlabel="up")
    p.camera.zoom(1.25 if view != "iso" else 1.0)
    p.screenshot(str(path))
    p.close()


if __name__ == "__main__":
    printed = {}
    for n in ("base", "hub_clamp_1", "hub_clamp_2", "hub_clamp_3", "cover"):
        m = step_mesh(n)
        if m is not None:
            printed[n] = m
            m.export(VW / f"{n}.stl")
    comps = comp_meshes()
    for k, m in comps.items():
        m.export(VW / f"comp_{k}.stl")
    deck, arm = car_meshes()
    deck.export(VW / "car_deck.stl")
    arm.export(VW / "car_arm_base.stl")
    ty = tyres()
    ty.export(VW / "car_tyres.stl")
    base = [(printed["base"], PRINTED["base"], 1.0)] + [(printed[f"hub_clamp_{k}"], PRINTED["hub_clamp_1"], 1.0) for k in (1, 2, 3)]
    car = [(deck, "#d7ccc8", 1.0), (arm, "#8d6e63", 1.0)]
    parts = [(m, COL.get(k, "#ef9a9a" if k == "wires" else "#999999"), 1.0) for k, m in comps.items()]
    for v in ("top", "iso", "side"):
        shot(base + car, REN / f"base_empty_{v}.png", v)
        shot(base + car + parts, REN / f"base_components_{v}.png", v)
        if "cover" in printed:
            shot(base + car + parts + [(printed["cover"], PRINTED["cover"], 1.0)], REN / f"base_cover_{v}.png", v)
    print("renders:", sorted(x.name for x in REN.glob("*.png")))
