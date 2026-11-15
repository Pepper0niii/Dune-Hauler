"""Render the pictures in docs/img (needs: cd tools && npm install, and Playwright's Chromium).

    python cad/renders.py        uses the parts in out/parts (run clamp_duo.py first), writes docs/img/*.jpg
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

from build123d import export_stl, Pos
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clamp_duo as C  # noqa: E402
import params as P  # noqa: E402
import scene as S  # noqa: E402

IMG = C.ROOT / "docs" / "img"
LIGHT, DARK, WHITE = "#eef1f5", "#141a22", "#ffffff"
EXPLODE = {"adapter": 10, "disc": 18, "deck": 30, "pot_gear": 46, "idler": 46, "knob_gear": 46, "shuttle": 46,
           "separator": 64, "slider": 80, "lid": 104, "knob_": 132, "plunger": 132, "pipe": 132, "pointer": 46}


def build_scene(folder, us=(1500, 1500), lim=((1150, 1850), (1150, 1850)), plugs=True):
    folder = Path(folder)
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    parts = []

    def put(name, shape=None, src=None, tol=0.02, color=None):
        f = folder / f"{name}.stl"
        if src:
            shutil.copy(src, f)
        else:
            export_stl(shape, str(f), tolerance=tol, angular_tolerance=0.2)
        ex = next((v for k, v in EXPLODE.items() if name.startswith(k)), 0)
        parts.append(dict(name=name, file=f.name, color=color or S.colour(name), explode=[0, 0, ex]))

    for k in ("tray", "deck", "separator", "lid"):
        put(k, src=C.OUT / "parts" / f"{k}.stl")
    for i in range(2):
        m = P.MODULES[i]
        for k, v in C.moving(i, us[i], lim[i]).items():
            put(f"{k}_{m}", v)
        # the fin tip is painted red: show it as its own piece
        a = C.angles(us[i])
        tip = Pos(a["dx"], P.MOD_Y[i], 0) * C.box(P.X_MID - 0.72, P.X_MID + 0.72, P.LANE_Y - P.FIN_Y / 2 - 0.02,
                                                   P.LANE_Y + P.FIN_Y / 2 + 0.02, P.Z_TOP - 1.6, P.Z_TOP - 0.28)
        put(f"pointer_{m}", tip, color=S.RED)
        for k, v in C.fixed_small(i).items():
            put(f"{k}_{m}", v)
        for k, v in C.board(i).items():
            put(f"board_{k}_{m}", v, tol=0.05)
        if plugs:
            a_, b_ = C.plugs(i)
            put(f"plug_out_{m}", a_)
            put(f"plug_in_{m}", b_)
    sj = folder / "scene.json"
    sj.write_text(json.dumps(dict(parts=parts), indent=1))
    return sj


def shoot(scene_json, views, w=1500, h=1000, scale=1.0):
    tmp = C.OUT / "renders"
    tmp.mkdir(parents=True, exist_ok=True)
    vf = tmp / "views.json"
    vf.write_text(json.dumps(views))
    subprocess.run(["node", str(C.ROOT / "tools" / "render.js"), str(scene_json), str(vf), str(tmp), str(w), str(h), str(scale)],
                   check=True)
    IMG.mkdir(parents=True, exist_ok=True)
    for v in views:
        im = Image.open(tmp / f"{v['name']}.png").convert("RGB")
        out = IMG / f"{v['name']}.jpg"
        im.save(out, quality=88, optimize=True)
        print("wrote", out, im.size)


if __name__ == "__main__":
    sj = build_scene(C.OUT / "scene")
    cx, cy = (P.BOX_X[0] + P.BOX_X[1]) / 2, (P.BOX_Y[0] + P.BOX_Y[1]) / 2
    mid = [cx, cy, 14]
    lidish = ["lid", "knob_", "slider", "plunger", "pipe", "pointer"]
    laneA = [P.X_MID, P.MOD_Y[0] + P.LANE_Y, P.Z_CEIL]
    views = [
        dict(name="hero", dir=[-0.85, -1.55, 1.25], bg=LIGHT, zoom=1.3, target=mid, hide=["plug"]),
        dict(name="hero_plugs", dir=[-1.3, -1.0, 0.9], bg=LIGHT, zoom=1.25, target=mid),
        dict(name="back", dir=[1.2, 1.1, 0.9], bg=LIGHT, zoom=1.25, target=mid),
        dict(name="mechanism", dir=[-0.6, -1.3, 1.7], bg=LIGHT, zoom=1.35, target=[cx, cy, 24],
             hide=["lid", "separator", "knob_A", "knob_B", "slider", "plunger", "pipe", "pointer", "plug"]),
        dict(name="lane", dir=[-0.35, -1.2, 1.05], bg=LIGHT, zoom=3.1, target=laneA, ghost=["lid"], ghostOpacity=0.22,
             hide=["knob_", "plug", "plunger"]),
        dict(name="exploded", dir=[-1.0, -1.5, 0.42], bg=LIGHT, zoom=0.8, target=[cx, cy, 74], explode=1.0, hide=["plug"]),
        dict(name="inside", dir=[-0.7, -1.4, 1.5], bg=LIGHT, zoom=1.35, target=[cx, cy, 8],
             hide=["lid", "separator", "deck", "knob_", "slider", "plunger", "pipe", "pointer", "pot_gear", "idler",
                   "shuttle", "plug"]),
    ]
    # the fit gauge, on its own
    gdir = C.OUT / "gauge_scene"
    gdir.mkdir(parents=True, exist_ok=True)
    shutil.copy(C.KIT / "fit_gauge.stl", gdir / "fit_gauge.stl")
    (gdir / "scene.json").write_text(json.dumps(dict(parts=[dict(name="fit_gauge", file="fit_gauge.stl", color=S.BOX)])))
    gauge_view = [dict(name="fit_gauge", dir=[-0.5, -1.3, 1.25], bg=LIGHT, zoom=1.25)]
    only = sys.argv[1:]
    if only:
        views = [v for v in views if v["name"] in only]
    shoot(sj, views)
    if not only or "fit_gauge" in only:
        shoot(gdir / "scene.json", gauge_view)
