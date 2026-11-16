"""Pictures of Clamp Duo into docs/img/*.jpg (needs: cd tools && npm install; Playwright's Chromium).

    python cad/renders.py [view ...]     uses out/parts (run clamp_duo.py first); also writes out/scene for viewer.py
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import params as P  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PARTS = ROOT / "out" / "parts"
IMG = ROOT / "docs" / "img"
LIGHT = "#eceff3"

BODY, DOOR, YELLOW, RED, GEAR, DARK = "#4a5562", "#5a6674", "#f4c430", "#e8443a", "#d8dee6", "#2c3036"
COLOURS = [("tray", BODY), ("lid", BODY), ("win", "#cfe3f2"), ("door", DOOR), ("knob", YELLOW), ("slider", YELLOW), ("dial", GEAR),
           ("idler", "#b9c3cf"), ("pot_gear", GEAR), ("shuttle", DARK), ("pointer", RED), ("plunger", RED), ("cap", RED),
           ("pipe", "#eaf5ff"), ("board_pcb", "#c8742e"), ("board_pot", "#e9e3d2"), ("board_button", "#1b1d21"),
           ("board_leds", "#f3f6f8"), ("board_out", "#1b1d21"), ("board_in", "#1b1d21"), ("plug", "#3a3a3a"),
           ("battery", "#2b5fb4"), ("trx", "#1b1d21"), ("jumper_plugs", "#1b1d21"), ("jumper_wire", "#e0a020"),
           ("power_wires", "#d23a2a")]
EXPLODE = {"door": -14, "battery": -7, "trx": -7, "tray": 0, "board": 6, "plug": 6, "jumper": 6, "power": 6,
           "pot_gear": 18, "idler": 24, "dial": 24, "shuttle": 18, "pointer": 18, "slider": 34, "lid": 46, "win": 46,
           "knob": 64, "cap": 66, "plunger": 60, "pipe": 60}


def colour(n):
    return next(c for k, c in COLOURS if n.startswith(k)) if any(n.startswith(k) for k, _ in COLOURS) else "#999999"


def scene():
    sc = ROOT / "out" / "scene"
    if sc.exists():
        shutil.rmtree(sc)
    sc.mkdir(parents=True)
    parts = []
    for f in sorted(PARTS.glob("*.stl")):
        n = f.stem
        shutil.copy(f, sc / f.name)
        ex = next((v for k, v in EXPLODE.items() if n.startswith(k)), 0)
        parts.append(dict(name=n, file=f.name, color=colour(n), explode=[0, 0, ex],
                          opacity=0.28 if n.startswith("win") else 1.0))
    (sc / "scene.json").write_text(json.dumps(dict(parts=parts)))
    return sc / "scene.json"


def shoot(sj, views, w=1500, h=1000):
    tmp = ROOT / "out" / "renders"
    tmp.mkdir(parents=True, exist_ok=True)
    vf = tmp / "views.json"
    vf.write_text(json.dumps(views))
    subprocess.run(["node", str(ROOT / "tools" / "render.js"), str(sj), str(vf), str(tmp), str(w), str(h), "1"], check=True)
    IMG.mkdir(parents=True, exist_ok=True)
    for v in views:
        Image.open(tmp / f"{v['name']}.png").convert("RGB").save(IMG / f"{v['name']}.jpg", quality=88, optimize=True)
        print("wrote", IMG / f"{v['name']}.jpg")


if __name__ == "__main__":
    sj = scene()
    cx = (P.SLAB_X[0] + P.SLAB_X[1]) / 2
    cy = (P.SLAB_Y[0] + P.SLAB_Y[1]) / 2
    hy = (P.HEAD_Y[0] + P.HEAD_Y[1]) / 2
    hx = (P.HEAD_X[0] + P.HEAD_X[1]) / 2
    inside = ["lid", "win", "knob", "slider", "plunger", "pipe"]
    views = [
        dict(name="hero", dir=[-0.55, -1.0, 1.15], zoom=1.2, target=[cx, cy, 0], bg=LIGHT, hide=["plug"]),
        dict(name="top", dir=[0, 0, 1], up=[0, 1, 0], ortho=True, zoom=1.05, target=[cx, cy, 0], bg="#ffffff",
             hide=["plug"], key=[-0.4, 0.9, 0.5], keyI=3.0, hemiI=1.0),
        dict(name="head", dir=[-0.35, -0.9, 1.25], zoom=2.0, target=[hx, hy, 8], bg=LIGHT),
        dict(name="side", dir=[1.0, -0.55, 0.35], zoom=1.2, target=[cx, cy, 0], bg=LIGHT),
        dict(name="under", dir=[-0.5, -0.8, -1.1], zoom=1.25, target=[cx, cy, 0], bg=LIGHT),
        dict(name="open", dir=[-0.5, -0.8, -1.1], zoom=1.25, target=[cx, cy, 0], bg=LIGHT, hide=["door"]),
        dict(name="inside", dir=[-0.4, -0.75, 1.3], zoom=1.9, target=[hx, hy, 4], bg=LIGHT, hide=inside),
        dict(name="lane", dir=[-0.25, -1.0, 1.0], zoom=3.4, target=[0, P.TY[1] - P.LANE_Y_B, 12], bg=LIGHT,
             ghost=["lid"], ghostOpacity=0.2, hide=["knob", "plug"]),
        dict(name="glass", dir=[-0.35, -0.85, 1.35], zoom=3.0, target=[4.25, P.TY[1] - 5.25, 8], bg=LIGHT,
             hide=["plug"]),
        dict(name="exploded", dir=[-0.9, -1.1, 0.55], zoom=0.95, target=[cx, cy, 25], bg=LIGHT, explode=1.0,
             hide=["plug"]),
    ]
    only = sys.argv[1:]
    if only:
        views = [v for v in views if v["name"] in only]
    shoot(sj, views)
