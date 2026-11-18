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

BODY, DOOR, YELLOW, RED, GREY, DARK = "#4a5562", "#5a6674", "#f4c430", "#e8443a", "#d8dee6", "#2c3036"
COLOURS = [("base", BODY), ("lid", BODY), ("door", DOOR), ("knob", YELLOW), ("disc", "#b9c3cf"), ("driver", GREY),
           ("pin", RED), ("board_pcb", "#c8742e"), ("board_pot", "#e9e3d2"), ("board_button", "#1b1d21"),
           ("board_leds", "#f3f6f8"), ("board_out", "#1b1d21"), ("board_in", "#1b1d21"), ("plug", "#3a3a3a"),
           ("battery_lead", "#1b1d21"), ("battery", "#2b5fb4"), ("trx", "#1b1d21"), ("jumper", "#e0a020"),
           ("power", "#d23a2a")]
# how far each part rises in the exploded view: the order it goes in (from below: base first)
EXPLODE = {"door": -14, "battery": -7, "base": 0, "board": 8, "plug": 8, "jumper": 8, "power": 8, "trx": 8,
           "lid": 34, "knob": 58, "disc": 72, "driver": 84, "pin": 50}


def colour(n):
    return next((c for k, c in COLOURS if n.startswith(k)), "#999999")


def scene(explode=EXPLODE, name="scene"):
    sc = ROOT / "out" / name
    if sc.exists():
        shutil.rmtree(sc)
    sc.mkdir(parents=True)
    parts = []
    for f in sorted(PARTS.glob("*.stl")):
        n = f.stem
        shutil.copy(f, sc / f.name)
        ex = next((v for k, v in explode.items() if n.startswith(k)), 0)
        parts.append(dict(name=n, file=f.name, color=colour(n), explode=[0, 0, ex]))
    (sc / "scene.json").write_text(json.dumps(dict(parts=parts)))
    return sc / "scene.json"


BODY_PARTS = ("lid", "base", "door")
PLATE = (211.68, 118.37)                          # Saturn 4 Ultra 16K build plate
MAT_COLOUR = {"body colour": BODY, "tough": GREY, "accent colour": YELLOW, "red": RED}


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
        if turn:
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
    # plate 1: the lid, the small parts in rows beside it
    lx, ly = kit["lid"]["size_mm"][0], kit["lid"]["size_mm"][1]
    put("p1_lid", "lid", 5.0, (ph - ly) / 2)
    small = [(n, i) for n, v in kit.items() if n not in BODY_PARTS for i in range(v["count"])]
    small.sort(key=lambda t: -kit[t[0]]["size_mm"][1])
    x0, x1 = 5.0 + lx + 5.0, pw - 4.0
    x, y, row_h = x0, 6.0, 0.0
    for n, i in small:
        sx, sy, _ = kit[n]["size_mm"]
        if x + sx > x1:
            x, y, row_h = x0, y + row_h + 4.0, 0.0
        put(f"p1_{n}_{i}", n, x, y)
        x, row_h = x + sx + 4.0, max(row_h, sy)
    # plate 2: the base, the door turned beside it
    bx, by = kit["base"]["size_mm"][0], kit["base"]["size_mm"][1]
    put("p2_base", "base", 5.0, -150.0 + (ph - by) / 2)
    dy = kit["door"]["size_mm"][0]
    put("p2_door", "door", 5.0 + bx + 8.0, -150.0 + (ph - dy) / 2, turn=True)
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
    only = sys.argv[1:]
    sj = scene()
    cx, cy = 0.0, (P.Y_FRONT + P.Y_BACK) / 2
    ax = P.XP[0]
    top = ["lid", "knob", "disc", "driver", "pin"]
    views = [
        dict(name="hero", dir=[-0.55, -1.0, 1.0], zoom=1.25, target=[cx, cy, 0], bg=LIGHT, hide=["plug"]),
        dict(name="top", dir=[0, 0, 1], up=[0, 1, 0], ortho=True, zoom=1.08, target=[cx, cy, 0], bg="#ffffff",
             hide=["plug"], key=[-0.4, 0.9, 0.5], keyI=3.0, hemiI=1.0),
        dict(name="dial", dir=[-0.3, -0.9, 1.3], zoom=3.2, target=[ax, 2.0, 18], bg=LIGHT, hide=["plug"]),
        dict(name="side", dir=[0.35, -1.0, 0.25], zoom=1.25, target=[cx, cy, 2], bg=LIGHT),
        dict(name="under", dir=[-0.5, -0.8, -1.1], zoom=1.25, target=[cx, cy, 0], bg=LIGHT),
        dict(name="open", dir=[-0.5, -0.8, -1.1], zoom=1.25, target=[cx, cy, 0], bg=LIGHT, hide=["door"]),
        dict(name="inside", dir=[-0.35, -0.8, 1.3], zoom=1.3, target=[cx, cy, 0], bg=LIGHT, hide=top),
        dict(name="coupling", dir=[-0.35, -1.0, 0.7], zoom=4.2, target=[ax, 0, 14], bg=LIGHT,
             ghost=["lid", "knob"], ghostOpacity=0.18, hide=["plug", "pin"]),
        dict(name="plug", dir=[0.3, -0.75, 1.35], zoom=2.6, target=[48.0, 30.0, 2.0], bg=LIGHT,
             ghost=["lid"], ghostOpacity=0.2, hide=["knob", "pin", "plug", "disc", "driver"]),
        dict(name="exploded", dir=[-0.9, -1.2, 0.55], zoom=1.0, target=[cx, cy, 30], bg=LIGHT, explode=1.0,
             hide=["plug"]),
    ]
    # assembly, the right way up, in the order it goes together
    asm = dict(dir=[-0.45, -0.95, 1.15], zoom=1.3, target=[cx, cy, 4], bg=LIGHT)
    s1 = ["base", "board", "jumper", "power", "trx"]
    s2 = s1 + ["lid"]
    s3 = s2 + ["knob", "disc", "driver"]
    views += [dict(name="asm_1", only=s1, **asm), dict(name="asm_2", only=s2, **asm),
              dict(name="asm_3", only=s3 + ["pin"], **asm)]
    if only:
        views = [v for v in views if v["name"] in only]
    if views:
        shoot(sj, views)
    # one dial pulled apart along its axis
    if not only or "dial_parts" in only:
        sj2 = scene({"knob_A": 20, "disc_A": 36, "driver_A": 64, "pin": 14}, name="scene_dial")
        shoot(sj2, [dict(name="dial_parts", dir=[-0.4, -1.0, 0.5], zoom=1.9, target=[ax, 0, 46], bg=LIGHT, explode=1.0,
                         hide=["plug", "knob_B", "disc_B", "driver_B", "battery", "trx", "door"])])
    if not only or "plates" in only:
        pj, pw, ph = plates_scene()
        tv = dict(dir=[0, 0, 1], up=[0, 1, 0], ortho=True, zoom=1.85, bg="#ffffff", key=[-0.4, 0.9, 0.5], keyI=3.0,
                  hemiI=1.1)
        shoot(pj, [dict(name="plate1", only=["p1_"], target=[pw / 2, ph / 2, 0], **tv),
                   dict(name="plate2", only=["p2_"], target=[pw / 2, -150 + ph / 2, 0], **tv)], w=1500, h=860)
