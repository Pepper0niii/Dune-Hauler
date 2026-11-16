"""Build the interactive 3D viewer: viewer/clamp_duo.html (one self-contained page; three.js from a CDN).

    python cad/viewer.py        needs out/scene (python cad/renders.py writes it)
"""
import base64
import json
import sys
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clamp_duo as C  # noqa: E402
import params as P  # noqa: E402

TEMPLATE = C.ROOT / "tools" / "viewer_template.html"
OUTFILE = C.ROOT / "viewer" / "clamp_duo.html"


def b64(a):
    return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()


def motion(name):
    """How a part moves: rotate about the dial, idler or pot axis of its module; the rack slides; sliders slide."""
    m = 0 if name.endswith("_A") else 1 if name.endswith("_B") else None
    if name.startswith("pot_gear"):
        return dict(kind="rot", axis="pot", mod=m)
    if name.startswith("idler"):
        return dict(kind="rot", axis="idler", mod=m)
    if name.startswith(("dial", "knob", "cap")):
        return dict(kind="rot", axis="knob", mod=m)
    if name.startswith(("shuttle", "pointer")):
        return dict(kind="slide", mod=m)
    if name.startswith("slider_min"):
        return dict(kind="min", mod=m)
    if name.startswith("slider_max"):
        return dict(kind="max", mod=m)
    return dict(kind="fixed", mod=m)


GROUP = [("board_", "board"), ("plug", "plug"), ("lid", "lid"), ("win", "lid"), ("tray", "tray"), ("door", "door"),
         ("battery", "power"), ("trx", "power"), ("jumper", "power"), ("power", "power"),
         ("knob", "top"), ("cap", "top"), ("slider", "top"), ("plunger", "top"), ("pipe", "top"), ("", "mech")]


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
    mods = [dict(name=P.MODULES[i], pot=list(C.W(i, *P.POT_XY)), idler=list(C.W(i, *P.IDLER_XY)),
                 knob=list(C.W(i, *P.KNOB_XY))) for i in range(2)]
    cx = (P.SLAB_X[0] + P.SLAB_X[1]) / 2
    cy = (P.SLAB_Y[0] + P.SLAB_Y[1]) / 2
    cfg = dict(
        origin=origin.round(4).tolist(), scale=scale, parts=parts, mods=mods,
        usPerMm=P.US_PER_MM, rPot=P.R_K, idlerRatio=P.Z_K / P.Z_I, potRatio=P.Z_K / P.Z_P, step=P.STEP_US,
        ref=list(C.DEFAULT_LIMITS), potDeg=P.POT_DEG, centre=[cx, cy, 6.0],
        blurb="Two CCPM servo testers in a flat slab with the battery along one edge. Each dial turns its "
              "tester's pot through gears; two sliders on top stop the dial at the pulse widths you set. Clear "
              "windows over the gears and the battery let you watch them turn.",
        note=f"One click of a limit slider is {P.STEP_US} µs. The scale assumes the pot turns {P.POT_DEG:.0f}° for "
             "1000 to 2000 µs; the README says how to check yours. Neutral and Auto modes ignore the knob, so the "
             "stops only hold in Man mode.",
        toggles=[["tray", "Tray", True], ["door", "Door", True], ["board", "Testers", True],
                 ["power", "Battery and wires", True], ["plug", "Servo plugs", False]],
        views=[dict(id="hero", label="Slab", dir=[-0.55, -1.0, 1.15], dist=250),
               dict(id="top", label="Top", dir=[0, -0.05, 1], dist=240, target=[cx, cy, 0]),
               dict(id="under", label="Underside", dir=[-0.5, -0.8, -1.1], dist=250, lid="solid"),
               dict(id="mech", label="Gears", dir=[-0.4, -0.9, 1.4], dist=170, lid="off",
                    target=[(P.HEAD_X[0] + P.HEAD_X[1]) / 2, (P.HEAD_Y[0] + P.HEAD_Y[1]) / 2, 8])],
    )
    html = TEMPLATE.read_text().replace("/*DATA*/null", json.dumps(cfg, separators=(",", ":")))
    OUTFILE.parent.mkdir(exist_ok=True)
    OUTFILE.write_text(html)
    print("wrote", OUTFILE, round(len(html) / 1e6, 2), "MB", sum(len(m.faces) for _, m in meshes), "triangles")


if __name__ == "__main__":
    build()
