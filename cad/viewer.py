"""Build the interactive 3D viewer: viewer/clamp_duo.html (one self-contained page; three.js from a CDN).

    python cad/viewer.py        needs out/scene (python cad/renders.py writes it)
"""
import base64
import json
import sys
from math import degrees
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clamp_duo as C  # noqa: E402
import params as P  # noqa: E402
import renders as R  # noqa: E402

TEMPLATE = C.ROOT / "tools" / "viewer_template.html"
OUTFILE = C.ROOT / "viewer" / "clamp_duo.html"


def b64(a):
    return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()


def motion(name):
    """How a part moves: ('pot'|'idler'|'knob', module) rotate about that axis; 'shuttle' slides; sliders slide."""
    m = 0 if name.endswith("_A") else 1 if name.endswith("_B") else None
    for key in ("pot_gear", "adapter", "disc", "board_knob0"):
        if name.startswith(key):
            return dict(kind="rot", axis="pot", mod=m)
    if name.startswith("idler"):
        return dict(kind="rot", axis="idler", mod=m)
    if name.startswith("knob_gear") or name.startswith("knob_"):
        return dict(kind="rot", axis="knob", mod=m)
    if name.startswith("shuttle") or name.startswith("pointer"):
        return dict(kind="slide", mod=m)
    if name.startswith("slider_min"):
        return dict(kind="min", mod=m)
    if name.startswith("slider_max"):
        return dict(kind="max", mod=m)
    return dict(kind="fixed", mod=m)


GROUP = [("board_", "board"), ("plug", "plug"), ("lid", "lid"), ("separator", "separator"), ("deck", "deck"),
         ("tray", "tray"), ("knob_A", "top"), ("knob_B", "top"), ("slider", "top"), ("plunger", "top"), ("pipe", "top"),
         ("pointer", "mech"), ("", "mech")]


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
                          group=next(g for k, g in GROUP if p["name"].startswith(k)),
                          pos=b64(q), idx=b64(m.faces.astype(np.uint16))))
    mods = []
    for i in range(2):
        mods.append(dict(name=P.MODULES[i], pot=list(C.mod(i, *P.POT_XY)), idler=list(C.mod(i, *P.IDLER_XY)),
                         knob=list(C.mod(i, *P.KNOB_XY))))
    cfg = dict(origin=origin.round(4).tolist(), scale=scale, parts=parts, mods=mods,
               usPerMm=P.US_PER_MM, rPot=P.R_POT, idlerRatio=P.Z_POT / P.Z_IDLER, step=P.STEP_US,
               ref=list(C.DEFAULT_LIMITS), potDeg=P.POT_DEG,
               centre=[(P.BOX_X[0] + P.BOX_X[1]) / 2, (P.BOX_Y[0] + P.BOX_Y[1]) / 2, 16.0],
               box=[P.BOX_X[1] - P.BOX_X[0], P.BOX_Y[1] - P.BOX_Y[0], P.Z_TOP - P.Z_BOTTOM])
    html = TEMPLATE.read_text().replace("/*DATA*/null", json.dumps(cfg, separators=(",", ":")))
    OUTFILE.parent.mkdir(exist_ok=True)
    OUTFILE.write_text(html)
    print("wrote", OUTFILE, round(len(html) / 1e6, 2), "MB", sum(len(m.faces) for _, m in meshes), "triangles")


if __name__ == "__main__":
    build()
