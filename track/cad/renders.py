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
TOOLS = ROOT.parent / "tools"                     # the renderer is shared with v8 (repository root)
PARTS = ROOT / "out" / "parts"
IMG = ROOT / "docs" / "img"
LIGHT = "#eceff3"

BODY, DOOR, YELLOW, RED, GREY, DARK = "#4a5562", "#5a6674", "#f4c430", "#e8443a", "#d8dee6", "#2c3036"
COLOURS = [("base", BODY), ("lid", BODY), ("door", DOOR), ("knob", YELLOW), ("disc", "#b9c3cf"), ("driver", GREY),
           ("bezel", "#6b7888"), ("stop", RED), ("board_pcb", "#c8742e"), ("board_pot", "#e9e3d2"), ("board_button", "#1b1d21"),
           ("board_leds", "#f3f6f8"), ("board_out", "#1b1d21"), ("board_in", "#1b1d21"), ("plug", "#3a3a3a"),
           ("battery_lead", "#1b1d21"), ("battery", "#2b5fb4"), ("trx", "#1b1d21"), ("jumper", "#e0a020"),
           ("power", "#d23a2a")]
# how far each part rises in the exploded view: the order it goes in (from below: base first)
EXPLODE = {"door": -14, "battery": -7, "base": 0, "board": 8, "plug": 8, "jumper": 8, "power": 8, "trx": 8,
           "lid": 30, "stop": 42, "bezel": 54, "knob": 70, "disc": 84, "driver": 96}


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


BODY_PARTS = ("lid", "base", "door", "bezel")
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
    # plate 1: the lid, the two bezels beside it, the stops and the discs in the last strip
    lx, ly = kit["lid"]["size_mm"][0], kit["lid"]["size_mm"][1]
    put("p1_lid", "lid", 4.0, (ph - ly) / 2)
    ex, ey = kit["bezel"]["size_mm"][0], kit["bezel"]["size_mm"][1]
    x = 4.0 + lx + 3.0
    for k in range(2):
        put(f"p1_bezel_{k}", "bezel", x, 4.0 + k * (ey + 3.0))
    x2 = x + ex + 3.0
    y = 4.0
    for k in range(kit["disc"]["count"]):
        put(f"p1_disc_{k}", "disc", x2, y)
        y += kit["disc"]["size_mm"][1] + 3.0
    for k in range(kit["stop"]["count"]):
        put(f"p1_stop_{k}", "stop", x2, y)
        y += kit["stop"]["size_mm"][1] + 3.0
    # plate 2: the base, the door turned beside it, the knobs and the drivers in the last strip
    bx, by = kit["base"]["size_mm"][0], kit["base"]["size_mm"][1]
    put("p2_base", "base", 4.0, -150.0 + (ph - by) / 2)
    dw, dl = kit["door"]["size_mm"][1], kit["door"]["size_mm"][0]
    put("p2_door", "door", 4.0 + bx + 3.0, -150.0 + (ph - dl) / 2, turn=True)
    x3 = 4.0 + bx + 3.0 + dw + 3.0
    y = -150.0 + 3.0
    for n in ("knob", "driver"):
        for k in range(kit[n]["count"]):
            put(f"p2_{n}_{k}", n, x3, y)
            y += kit[n]["size_mm"][1] + 2.5
    (sc / "scene.json").write_text(json.dumps(dict(parts=parts)))
    return sc / "scene.json", pw, ph


def shoot(sj, views, w=1500, h=1000):
    tmp = ROOT / "out" / "renders"
    tmp.mkdir(parents=True, exist_ok=True)
    vf = tmp / "views.json"
    vf.write_text(json.dumps(views))
    subprocess.run(["node", str(TOOLS / "render.js"), str(sj), str(vf), str(tmp), str(w), str(h), "1"], check=True)
    IMG.mkdir(parents=True, exist_ok=True)
    for v in views:
        Image.open(tmp / f"{v['name']}.png").convert("RGB").save(IMG / f"{v['name']}.jpg", quality=88, optimize=True)
        print("wrote", IMG / f"{v['name']}.jpg")


if __name__ == "__main__":
    only = sys.argv[1:]
    sj = scene()
    cx, cy = 0.0, (P.Y_FRONT + P.Y_BACK) / 2
    ax, ay = P.XP[0], P.POT_Y
    top = ["lid", "knob", "disc", "driver", "bezel", "stop"]
    views = [
        dict(name="hero", dir=[-0.55, -1.0, 1.0], zoom=1.25, target=[cx, cy, 0], bg=LIGHT, hide=["plug"]),
        dict(name="top", dir=[0, 0, 1], up=[0, 1, 0], ortho=True, zoom=1.08, target=[cx, cy, 0], bg="#ffffff",
             hide=["plug"], key=[-0.4, 0.9, 0.5], keyI=3.0, hemiI=1.0),
        dict(name="dial", dir=[-0.3, -0.9, 1.3], zoom=3.2, target=[ax, ay + 2.0, 18], bg=LIGHT, hide=["plug"]),
        dict(name="track", dir=[-0.25, -0.8, 1.2], zoom=3.4, target=[ax, ay + 2.0, 14], bg=LIGHT,
             ghost=["bezel"], ghostOpacity=0.25, hide=["plug", "knob", "disc", "driver"]),
        dict(name="side", dir=[0.35, -1.0, 0.25], zoom=1.25, target=[cx, cy, 2], bg=LIGHT),
        dict(name="under", dir=[-0.5, -0.8, -1.1], zoom=1.25, target=[cx, cy, 0], bg=LIGHT),
        dict(name="open", dir=[-0.5, -0.8, -1.1], zoom=1.25, target=[cx, cy, 0], bg=LIGHT, hide=["door"]),
        dict(name="inside", dir=[-0.35, -0.8, 1.3], zoom=1.3, target=[cx, cy, 0], bg=LIGHT, hide=top),
        dict(name="coupling", dir=[-0.35, -1.0, 0.7], zoom=4.2, target=[ax, ay, 14], bg=LIGHT,
             ghost=["lid", "knob", "bezel"], ghostOpacity=0.18, hide=["plug", "stop"]),
        dict(name="plug", dir=[0.3, -0.75, 1.35], zoom=2.6, target=[48.0, 30.0, 2.0], bg=LIGHT,
             ghost=["lid"], ghostOpacity=0.2, hide=["knob", "pin", "plug", "disc", "driver"]),
        dict(name="exploded", dir=[-0.9, -1.2, 0.55], zoom=1.0, target=[cx, cy, 30], bg=LIGHT, explode=1.0,
             hide=["plug"]),
    ]
    # assembly, the right way up, in the order it goes together
    asm = dict(dir=[-0.45, -0.95, 1.15], zoom=1.3, target=[cx, cy, 4], bg=LIGHT)
    s1 = ["base", "board", "jumper", "power", "trx"]
    s2 = s1 + ["lid"]
    s3 = s2 + ["stop", "bezel"]
    s4 = s3 + ["knob", "disc", "driver"]
    views += [dict(name="asm_1", only=s1, **asm), dict(name="asm_2", only=s2, **asm),
              dict(name="asm_3", only=s3, **asm), dict(name="asm_4", only=s4, **asm)]
    if only:
        views = [v for v in views if v["name"] in only]
    if views:
        shoot(sj, views)
    # one dial pulled apart along its axis
    if not only or "dial_parts" in only:
        sj2 = scene({"stop_min_A": 12, "stop_max_A": 12, "bezel_A": 24, "knob_A": 40, "disc_A": 56, "driver_A": 80},
                    name="scene_dial")
        shoot(sj2, [dict(name="dial_parts", dir=[-0.4, -1.0, 0.5], zoom=1.7, target=[ax, ay, 50], bg=LIGHT, explode=1.0,
                         hide=["plug", "knob_B", "disc_B", "driver_B", "bezel_B", "stop_min_B", "stop_max_B", "battery",
                               "trx", "door"])])
    if not only or "plates" in only:
        pj, pw, ph = plates_scene()
        tv = dict(dir=[0, 0, 1], up=[0, 1, 0], ortho=True, zoom=1.85, bg="#ffffff", key=[-0.4, 0.9, 0.5], keyI=3.0,
                  hemiI=1.1)
        shoot(pj, [dict(name="plate1", only=["p1_"], target=[pw / 2, ph / 2, 0], **tv),
                   dict(name="plate2", only=["p2_"], target=[pw / 2, -150 + ph / 2, 0], **tv)], w=1500, h=860)
