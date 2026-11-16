"""Pictures of the Analog Servo Tester into docs/img/*.jpg (needs: cd tools && npm install; Playwright's Chromium).

    python cad/renders.py [view ...]     uses out/parts (run servo_tester.py first); also writes out/scene for viewer.py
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
COLOURS = [("tray", BODY), ("lid", BODY), ("door", DOOR), ("knob", YELLOW), ("slider", YELLOW), ("dial", GEAR),
           ("idler", "#b9c3cf"), ("pot_gear", GEAR), ("shuttle", DARK), ("pointer", RED), ("plunger", RED), ("cap", RED),
           ("board_pcb", "#c8742e"), ("board_pot", "#e9e3d2"), ("board_button", "#1b1d21"),
           ("board_leds", "#f3f6f8"), ("board_out", "#1b1d21"), ("board_in", "#1b1d21"), ("plug", "#3a3a3a"),
           ("battery_lead", "#1b1d21"), ("battery", "#2b5fb4"), ("trx", "#1b1d21"), ("jumper_plugs", "#1b1d21"), ("jumper_wire", "#e0a020"),
           ("power_wires", "#d23a2a")]
EXPLODE = {"door": -14, "battery": -7, "trx": -7, "tray": 0, "board": 6, "plug": 6, "jumper": 6, "power": 6,
           "pot_gear": 18, "idler": 24, "dial": 24, "shuttle": 18, "pointer": 18, "slider": 34, "lid": 46,
           "knob": 64, "cap": 66, "plunger": 60}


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
        parts.append(dict(name=n, file=f.name, color=colour(n), explode=[0, 0, ex]))
    (sc / "scene.json").write_text(json.dumps(dict(parts=parts)))
    return sc / "scene.json"


BODY_PARTS = ("lid", "tray", "door")
PLATE = (211.68, 118.37)                          # Saturn 4 Ultra 16K build plate
MAT_COLOUR = {"body colour": BODY, "tough": GEAR, "tough, dark": DARK, "accent colour": YELLOW, "red": RED}


def plates_scene():
    """The print kit laid out on our two plates, in printing pose (one way that fits), for docs/img/plate*.jpg."""
    import trimesh
    kit = json.loads((ROOT / "out" / "kit.json").read_text())
    sc = ROOT / "out" / "plates"
    if sc.exists():
        shutil.rmtree(sc)
    sc.mkdir(parents=True)
    pw, ph = PLATE
    parts = []

    def put(tag, name, x, y, turn=False):
        m = trimesh.load(str(ROOT / "print_kit" / f"{name}.stl"))
        if turn:                                        # long side along the plate's width
            m.apply_transform(trimesh.transformations.rotation_matrix(1.5707963, [0, 0, 1]))
        b = m.bounds
        m.apply_translation([x - b[0][0], y - b[0][1], -b[0][2]])
        m.export(str(sc / f"{tag}.stl"))
        parts.append(dict(name=tag, file=f"{tag}.stl", color=MAT_COLOUR.get(kit[name]["material"], "#999999"),
                          explode=[0, 0, 0]))
        return m.bounds[1][0] - m.bounds[0][0], m.bounds[1][1] - m.bounds[0][1]

    for k, y0 in ((1, 0.0), (2, -150.0)):
        bed = trimesh.creation.box([pw, ph, 0.4])
        bed.apply_translation([pw / 2, y0 + ph / 2, -0.7])
        bed.export(str(sc / f"p{k}_bed.stl"))
        parts.append(dict(name=f"p{k}_bed", file=f"p{k}_bed.stl", color="#8f99a6", explode=[0, 0, 0]))
    # plate 1: the lid turned, the small parts in rows beside it
    lx, ly = kit["lid"]["size_mm"][1], kit["lid"]["size_mm"][0]
    put("p1_lid", "lid", 6.0, (ph - ly) / 2, turn=True)
    small = [(n, i) for n, v in kit.items() if n not in BODY_PARTS for i in range(v["count"])]
    small.sort(key=lambda t: -kit[t[0]]["size_mm"][1])
    x0, x1 = 6.0 + lx + 6.0, pw - 6.0
    x, y, row_h = x0, 8.0, 0.0
    for n, i in small:
        sx, sy, _ = kit[n]["size_mm"]
        if x + sx > x1:
            x, y, row_h = x0, y + row_h + 5.0, 0.0
        put(f"p1_{n}_{i}", n, x, y)
        x, row_h = x + sx + 5.0, max(row_h, sy)
    # plate 2: the tray and the door turned, one above the other
    ty, dy = kit["tray"]["size_mm"][0], kit["door"]["size_mm"][0]
    gap = (ph - ty - dy) / 3
    put("p2_tray", "tray", (pw - kit["tray"]["size_mm"][1]) / 2, -150.0 + gap, turn=True)
    put("p2_door", "door", (pw - kit["door"]["size_mm"][1]) / 2, -150.0 + 2 * gap + ty, turn=True)
    (sc / "scene.json").write_text(json.dumps(dict(parts=parts)))
    return sc / "scene.json", pw, ph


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
    inside = ["lid", "knob", "slider", "plunger"]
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
        dict(name="plug", dir=[-0.25, -0.75, 1.35], zoom=2.4, target=[-28.0, P.SLAB_Y[0] + 11.0, 2.0], bg=LIGHT,
             ghost=["lid"], ghostOpacity=0.22, hide=["knob", "slider", "plunger", "cap", "plug"]),
        dict(name="exploded", dir=[-0.9, -1.1, 0.55], zoom=0.95, target=[cx, cy, 25], bg=LIGHT, explode=1.0,
             hide=["plug"]),
    ]
    # assembly, built upside down into the lid (seen from above, the lid lying on its top)
    lidup = dict(dir=[-0.35, -0.7, -1.25], up=[0, 0, -1], zoom=1.25, target=[cx, cy, 6], bg=LIGHT)
    step1 = ["lid", "slider", "dial", "idler", "plunger_A", "plunger_B"]
    step2 = step1 + ["board", "pot_gear", "shuttle", "pointer", "jumper", "power", "trx"]
    views += [dict(name="asm_lid", only=step1, **lidup), dict(name="asm_testers", only=step2, **lidup),
              dict(name="asm_tray", only=step2 + ["tray"], **lidup)]
    only = sys.argv[1:]
    if only:
        views = [v for v in views if v["name"] in only]
    if views:
        shoot(sj, views)
    if not only or "plates" in only:
        pj, pw, ph = plates_scene()
        top = dict(dir=[0, 0, 1], up=[0, 1, 0], ortho=True, zoom=1.85, bg="#ffffff", key=[-0.4, 0.9, 0.5], keyI=3.0,
                   hemiI=1.1)
        shoot(pj, [dict(name="plate1", only=["p1_"], target=[pw / 2, ph / 2, 0], **top),
                   dict(name="plate2", only=["p2_"], target=[pw / 2, -150 + ph / 2, 0], **top)], w=1500, h=860)
