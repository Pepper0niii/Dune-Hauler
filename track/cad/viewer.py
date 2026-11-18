"""Build the interactive 3D viewer: viewer/analog_servo_tester.html (one self-contained page; three.js from a CDN).

    python cad/viewer.py        needs out/scene (python cad/renders.py writes it)
"""
import base64
import json
import sys
from math import cos, sin, radians
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import servo_tester as C  # noqa: E402
import params as P  # noqa: E402
from cadlib import mesh  # noqa: E402

TEMPLATE = C.ROOT.parent / "tools" / "viewer_template.html"          # shared with v8
OUTFILE = C.ROOT / "viewer" / "analog_servo_tester_track.html"


def b64(a):
    return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()


def motion(name):
    """How a part moves: the knob, disc and driver turn about their module's pot axis; the stops slide round it."""
    m = 0 if name.endswith("_A") else 1 if name.endswith("_B") else None
    if name.startswith(("knob", "disc", "driver")):
        return dict(kind="rot", axis="pot", mod=m)
    if name.startswith("stop_min"):
        return dict(kind="min", mod=m)
    if name.startswith("stop_max"):
        return dict(kind="max", mod=m)
    return dict(kind="fixed", mod=m)


GROUP = [("board_", "board"), ("plug", "plug"), ("lid", "lid"), ("base", "base"), ("door", "door"),
         ("battery", "power"), ("trx", "power"), ("jumper", "power"), ("power", "power"),
         ("knob", "top"), ("stop", "top"), ("bezel", "top"), ("", "mech")]


def build():
    folder = C.OUT / "scene"
    sc = json.loads((folder / "scene.json").read_text())
    meshes = []
    for p in sc["parts"]:
        m = trimesh.load(str(folder / p["file"]))
        m.merge_vertices()
        meshes.append((p, m))
    allv = np.vstack([m.vertices for _, m in meshes])
    origin = allv.min(axis=0) - 0.5
    scale = float((allv.max(axis=0) + 0.5 - origin).max() / 65535)
    parts = []
    for p, m in meshes:
        q = np.clip(np.round((m.vertices - origin) / scale), 0, 65535).astype(np.uint16)
        assert len(m.vertices) < 65536, p["name"]
        parts.append(dict(name=p["name"], color=p["color"], explode=p["explode"][2], motion=motion(p["name"]),
                          opacity=p.get("opacity", 1.0),
                          group=next(g for k, g in GROUP if p["name"].startswith(k)),
                          pos=b64(q), idx=b64(m.faces.astype(np.uint16))))
    mods = [dict(name=P.MODULES[i], pot=list(P.pot_xy(i))) for i in range(2)]
    cy = (P.Y_FRONT + P.Y_BACK) / 2
    cfg_title = "Analog Servo Tester Track"
    cfg = dict(
        origin=origin.round(4).tolist(), scale=scale, parts=parts, mods=mods,
        usDeg=P.US_DEG, delta=P.DELTA_US, step=P.STEP_US, stopRot=True,
        ref=list(C.DEFAULT_LIMITS), centre=[0.0, cy, 6.0],
        status=f"{P.VERSION} Track: an alternative to v8 Pins, checked in CAD, not printed yet",
        blurb="Two CCPM servo testers side by side in a flat slab, the battery along the back. Each knob sits right "
              "on its tester's pot; two captive red stops slide round it under a ring and stop its arm where you set them.",
        note=f"The stops click every {P.STEP_US} µs (press one down, slide it, let go). The scale assumes the pot turns {P.POT_DEG:.0f}° for 1000 to "
             "2000 µs; the build guide says how to check yours. Neutral and Auto ignore the knob, so the stops only "
             "hold in Man mode.",
        toggles=[["base", "Base", True], ["door", "Door", True], ["board", "Testers", True],
                 ["power", "Battery and wires", True], ["plug", "Servo plugs", False]],
        views=[dict(id="hero", label="Slab", dir=[-0.55, -1.0, 1.0], dist=280),
               dict(id="top", label="Top", dir=[0, -0.05, 1], dist=260, target=[0, cy, 0]),
               dict(id="under", label="Underside", dir=[-0.5, -0.8, -1.1], dist=280, lid="solid"),
               dict(id="mech", label="Coupling", dir=[-0.4, -1.0, 0.8], dist=175, lid="glass",
                    target=[P.XP[0], P.POT_Y, 14])],
    )
    html = TEMPLATE.read_text().replace("/*DATA*/null", json.dumps(cfg, separators=(",", ":")))
    html = html.replace("<title>Analog Servo Tester</title>", f"<title>{cfg_title}</title>", 1)
    html = html.replace("<h1>Analog Servo Tester</h1>", "<h1>Analog Servo Tester · Track</h1>", 1)
    html = html.replace("move the red pins with Min and Max", "move the red stops with Min and Max", 1)
    OUTFILE.parent.mkdir(exist_ok=True)
    OUTFILE.write_text(html)
    print("wrote", OUTFILE, round(len(html) / 1e6, 2), "MB", sum(len(m.faces) for _, m in meshes), "triangles")


if __name__ == "__main__":
    build()
