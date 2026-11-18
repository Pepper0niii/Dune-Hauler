"""Kelvin: the interactive 3D viewer, viewer/analog_servo_tester_kelvin.html (one page; three.js from a CDN).

    python cad/viewer.py        needs out/scene (python cad/renders.py writes it); uses ../tools/viewer_template.html

The parts are stored in the deck frame and the page leans the whole model by TILT, so the knobs and the stops turn
about their pots' axes as drawn.
"""
import base64
import json
import sys
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import params as P  # noqa: E402
import common as C  # noqa: E402
import dial as Dl  # noqa: E402
from checks import MINV  # noqa: E402

TEMPLATE = C.ROOT.parent / "tools" / "viewer_template.html"
OUTFILE = C.ROOT / "viewer" / "analog_servo_tester_kelvin.html"


def b64(a):
    return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()


def motion(name):
    m = 0 if name.endswith("_A") else 1 if name.endswith("_B") else None
    if name.startswith(("knob", "disc", "driver")):
        return dict(kind="rot", axis="pot", mod=m)
    if name.startswith("stop_min"):
        return dict(kind="min", mod=m)
    if name.startswith("stop_max"):
        return dict(kind="max", mod=m)
    return dict(kind="fixed", mod=m)


GROUP = [("board_", "board"), ("plug", "plug"), ("deck", "lid"), ("cover", "cover"), ("hull", "base"),
         ("battery", "power"), ("trx", "power"), ("jumper", "power"), ("power", "power"),
         ("knob", "top"), ("stop", "top"), ("", "mech")]


def build():
    folder = C.OUT / "scene"
    sc = json.loads((folder / "scene.json").read_text())
    meshes = []
    for p in sc["parts"]:
        m = trimesh.load(str(folder / p["file"]))
        m.apply_transform(MINV)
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
                          opacity=p.get("opacity", 1.0), group=next(g for k, g in GROUP if p["name"].startswith(k)),
                          pos=b64(q), idx=b64(m.faces.astype(np.uint16))))
    mods = [dict(name=P.MODULES[i], pot=list(P.pot_xy(i))) for i in range(2)]
    cy = (P.Y_FRONT + P.Y_BACK) / 2
    cfg = dict(
        origin=origin.round(4).tolist(), scale=scale, parts=parts, mods=mods, stopRot=True,
        tilt=P.TILT, z0=P.Z0,
        usDeg=P.US_DEG, delta=0, hole0=1000, holes=[], step=P.STEP_US,
        ref=list(Dl.DEFAULT_LIMITS), centre=[0.0, cy, 12.0],
        status=f"{P.VERSION} Kelvin: checked in CAD, not printed",
        blurb="A wedge leaning toward you with a dial on each tester's pot. Each red stop sits on a notched band round "
              "the knob: its eight teeth lock it both ways. Press a stop down and it slides; let go and it locks on the "
              "next click. The battery lies under the cover at the back.",
        note=f"The stops click every {P.STEP_US} µs. The deck sits on a Kelvin clamp: two balls at its back corners "
             "(a cone and a V-groove), each with an M3 bolt, and a tongue on a dome in the front wall. No screws at "
             f"the front. The scale assumes the pot turns {P.POT_DEG:.0f}° for 1000 to 2000 µs. Neutral and Auto "
             "ignore the knob, so the stops only hold in Man mode.",
        toggles=[["base", "Hull", True], ["cover", "Battery cover", True], ["board", "Testers", True],
                 ["power", "Battery and wires", True], ["plug", "Servo plugs", False]],
        views=[dict(id="hero", label="Wedge", dir=[-0.55, -1.0, 0.9], dist=280, show={"cover": True}),
               dict(id="top", label="Top", dir=[0, -0.12, 1], dist=260, target=[0, cy, 12], show={"cover": True}),
               dict(id="bay", label="Battery", dir=[0.25, 0.8, 1.2], dist=230, target=[0, P.BAY_Y[0] + 12, 10],
                    show={"cover": False}),
               dict(id="mech", label="Stops", dir=[-0.5, -1.0, 0.9], dist=150, lid="solid",
                    target=[P.XP[0], -2, 26], show={"cover": True})],
    )
    html = TEMPLATE.read_text().replace("/*DATA*/null", json.dumps(cfg, separators=(",", ":")))
    html = html.replace("<title>Analog Servo Tester</title>", "<title>Analog Servo Tester Kelvin</title>", 1)
    html = html.replace("<h1>Analog Servo Tester</h1>", "<h1>Analog Servo Tester · Kelvin</h1>", 1)
    html = html.replace("move the red pins with Min and Max", "move the red stops with Min and Max", 1)
    html = html.replace("<label>Lid</label>", "<label>Deck</label>", 1).replace('aria-label="Lid"', 'aria-label="Deck"', 1)
    OUTFILE.parent.mkdir(exist_ok=True)
    OUTFILE.write_text(html)
    print("wrote", OUTFILE, round(len(html) / 1e6, 2), "MB", sum(len(m.faces) for _, m in meshes), "triangles")


if __name__ == "__main__":
    build()
