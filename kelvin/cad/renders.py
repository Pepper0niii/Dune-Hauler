"""Kelvin: pictures into docs/img/*.jpg (needs ../tools: npm install, and Playwright's Chromium).

    python cad/renders.py [view ...]     uses out/parts (run build.py first)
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
TOOLS = ROOT.parent / "tools"
PARTS = ROOT / "out" / "parts"
IMG = ROOT / "docs" / "img"
LIGHT = "#eceff3"

BODY, DECKC, YELLOW, RED, GREY = "#3d4652", "#56616e", "#f4c430", "#e8443a", "#d8dee6"
COLOURS = [("hull", BODY), ("deck", DECKC), ("cover", DECKC), ("knob", YELLOW), ("disc", "#b9c3cf"), ("driver", GREY),
           ("stop", RED), ("board_pcb", "#c8742e"), ("board_pot", "#e9e3d2"), ("board_button", "#1b1d21"),
           ("board_leds", "#f3f6f8"), ("board_out", "#1b1d21"), ("board_in", "#1b1d21"), ("plug", "#3a3a3a"),
           ("battery_lead", "#1b1d21"), ("battery", "#2b5fb4"), ("trx", "#1b1d21"), ("jumper", "#e0a020"),
           ("power", "#d23a2a")]
EXPLODE = {"battery": 0, "hull": 0, "board": 8, "plug": 8, "jumper": 8, "power": 8, "trx": 8,
           "deck": 36, "cover": 30, "knob": 62, "disc": 76, "driver": 88, "stop": 50}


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


PLATE = (211.68, 118.37)
MAT_COLOUR = {"body colour": DECKC, "tough": GREY, "accent colour": YELLOW, "red": RED}


def plates_scene():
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

    def strip(plate_y0, x0, names):
        x, y, col_w = x0, plate_y0 + 4.0, 0.0
        for n in names:
            for c in range(kit[n]["count"]):
                sx, sy, _ = kit[n]["size_mm"]
                if y + sy > plate_y0 + ph - 3.0:
                    x, y, col_w = x + col_w + 3.0, plate_y0 + 4.0, 0.0
                put(f"{'p1' if plate_y0 == 0 else 'p2'}_{n}_{c}", n, x, y)
                y += sy + 3.0
                col_w = max(col_w, sx)
        assert x + col_w <= pw - 2.0, ("plate overflow", names, x + col_w)

    dx, dy = kit["deck"]["size_mm"][:2]
    cy_ = kit["cover"]["size_mm"][1]
    y0 = (ph - dy - cy_ - 4.0) / 2
    put("p1_deck", "deck", 4.0, y0)
    put("p1_cover", "cover", 4.0, y0 + dy + 4.0)
    strip(0.0, 4.0 + dx + 4.0, ["disc", "stop"])
    hx, hy = kit["hull"]["size_mm"][:2]
    put("p2_hull", "hull", 4.0, -150.0 + (ph - hy) / 2)
    strip(-150.0, 4.0 + hx + 4.0, ["knob", "driver"])
    (sc / "scene.json").write_text(json.dumps(dict(parts=parts)))
    return sc / "scene.json", pw, ph


def latch_scene():
    """One stop as it sits and one upside down (its lips, eight teeth and two leaf springs), side by side."""
    import trimesh
    from math import pi
    sc = ROOT / "out" / "latch"
    if sc.exists():
        shutil.rmtree(sc)
    sc.mkdir(parents=True)
    parts = []
    for tag, flip, x in (("stop_up", False, -8.5), ("stop_flip", True, 8.5)):
        m = trimesh.load(str(ROOT / "print_kit" / "stop.stl"))
        if flip:
            m.apply_transform(trimesh.transformations.rotation_matrix(pi, [1, 0, 0]))
        b = m.bounds
        m.apply_translation([x - (b[0][0] + b[1][0]) / 2, -(b[0][1] + b[1][1]) / 2, -b[0][2]])
        m.export(str(sc / f"{tag}.stl"))
        parts.append(dict(name=tag, file=f"{tag}.stl", color=RED, explode=[0, 0, 0]))
    (sc / "scene.json").write_text(json.dumps(dict(parts=parts)))
    return sc / "scene.json"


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
    ax = P.XP[0]
    _, ay, az = P.to_world(ax, 0, P.T)
    top = ["deck", "cover", "knob", "disc", "driver", "stop"]
    # the MIN stop of A (at 1150), for the close-ups
    import dial as Dl
    from math import cos, sin, radians
    am = radians(Dl.stop_rot("min", Dl.DEFAULT_LIMITS[0]) + P.STOP_DEG / 2)
    sx, sy = ax + 22.0 * cos(am), 22.0 * sin(am)
    views = [
        dict(name="hero", dir=[-0.55, -1.0, 0.9], zoom=1.25, target=[cx, cy, 8], bg=LIGHT, hide=["plug"]),
        dict(name="top", dir=[0, -0.07, 1], up=[0, 1, 0], ortho=True, zoom=1.08, target=[cx, cy, 10], bg="#ffffff",
             hide=["plug"], key=[-0.4, 0.9, 0.5], keyI=3.0, hemiI=1.0),
        dict(name="dial", dir=[-0.3, -0.9, 1.2], zoom=3.0, target=[ax, ay + 2, az + 3], bg=LIGHT, hide=["plug"]),
        dict(name="stop", dir=[-0.9, -0.7, 0.9], zoom=7.5, target=list(P.to_world(sx, sy, P.Z_B1)), bg=LIGHT,
             hide=["plug"]),
        dict(name="side", dir=[1.0, -0.05, 0.12], zoom=1.25, target=[cx, cy, 10], bg=LIGHT),
        dict(name="back", dir=[0.35, 1.0, 0.55], zoom=1.3, target=[cx, cy, 8], bg=LIGHT),
        dict(name="bay", dir=[0.25, 0.8, 1.2], zoom=1.5, target=[cx, (P.BAY_Y[0] + P.BAY_Y[1]) / 2 - 6, 8], bg=LIGHT,
             hide=["cover", "plug"]),
        dict(name="front", dir=[-1.0, -0.8, 0.22], zoom=9.0, target=list(P.to_world(0, P.FRONT["dome_y"], P.Z_DU - 1.8)),
             bg=LIGHT, ghost=["hull"], ghostOpacity=0.22, only=["hull", "deck"]),
        dict(name="inside", dir=[-0.35, -0.8, 1.3], zoom=1.3, target=[cx, cy, 4], bg=LIGHT, hide=top),
        dict(name="under", dir=[-0.5, -0.8, -1.1], zoom=1.25, target=[cx, cy, 4], bg=LIGHT),
        dict(name="coupling", dir=[-0.35, -1.0, 0.7], zoom=4.2, target=[ax, ay, az], bg=LIGHT,
             ghost=["deck", "knob"], ghostOpacity=0.18, hide=["plug", "stop"]),
        dict(name="exploded", dir=[-0.9, -1.2, 0.55], zoom=1.0, target=[cx, cy, 34], bg=LIGHT, explode=1.0,
             hide=["plug"]),
    ]
    asm = dict(dir=[-0.45, -0.95, 1.15], zoom=1.3, target=[cx, cy, 6], bg=LIGHT)
    s1 = ["hull", "board", "jumper", "power", "trx_male"]
    s2 = s1 + ["deck"]
    s3 = s2 + ["knob", "disc", "driver"]
    s4 = s3 + ["stop"]
    s5 = s4 + ["battery", "trx_female"]
    views += [dict(name="asm_1", only=s1, **asm), dict(name="asm_2", only=s2, **asm),
              dict(name="asm_3", only=s3, **asm), dict(name="asm_4", only=s4, **asm),
              dict(name="asm_5", only=s5, **dict(asm, dir=[0.3, 0.9, 1.2], target=[cx, cy + 10, 6]))]
    if only:
        views = [v for v in views if v["name"] in only]
    if views:
        shoot(sj, views)
    if not only or "dial_parts" in only:
        sj2 = scene({"knob_A": 22, "disc_A": 38, "driver_A": 66, "stop_min_A": 10, "stop_max_A": 10, "cover": 0},
                    name="scene_dial")
        shoot(sj2, [dict(name="dial_parts", dir=[-0.4, -1.0, 0.5], zoom=1.9, target=[ax, ay, az + 30], bg=LIGHT,
                         explode=1.0, hide=["plug", "knob_B", "disc_B", "driver_B", "stop_min_B", "stop_max_B",
                                            "battery", "trx"])])
    if not only or "latch" in only:
        shoot(latch_scene(), [dict(name="latch", dir=[0.55, -1.0, 0.75], zoom=1.25, bg=LIGHT, key=[-0.3, -1.0, 0.8],
                                   keyI=2.8, hemiI=1.9)], w=1500, h=900)
    if not only or "plates" in only:
        pj, pw, ph = plates_scene()
        tv = dict(dir=[0, 0, 1], up=[0, 1, 0], ortho=True, zoom=1.85, bg="#ffffff", key=[-0.4, 0.9, 0.5], keyI=3.0,
                  hemiI=1.1)
        shoot(pj, [dict(name="plate1", only=["p1_"], target=[pw / 2, ph / 2, 0], **tv),
                   dict(name="plate2", only=["p2_"], target=[pw / 2, -150 + ph / 2, 0], **tv)], w=1500, h=860)
