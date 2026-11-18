"""Chrono: the interactive 3D viewer, viewer/analog_servo_tester_chrono.html (one page; three.js from a CDN).

    python cad/viewer.py        needs out/scene (python cad/renders.py writes it); uses ../tools/viewer_template.html

Each balance is shown as its two rims (they turn with the MIN and MAX sliders) and its hairspring, drawn at several
windings: the page shows the one nearest to the stops' setting, so the spring winds as you move them.
"""
import base64
import json
import sys
from pathlib import Path

import numpy as np
import trimesh
from build123d import Pos

sys.path.insert(0, str(Path(__file__).resolve().parent))
import params as P  # noqa: E402
import common as C  # noqa: E402
import dial as D  # noqa: E402
from cadlib import mesh  # noqa: E402

TEMPLATE = C.ROOT.parent / "tools" / "viewer_template.html"
OUTFILE = C.ROOT / "viewer" / "analog_servo_tester_chrono.html"
BRASS = "#c9a227"
WINDS = [round(float(w), 2) for w in np.linspace(P.SPRING_PRE, P.SPRING_PRE + 270.0, 13)]


def b64(a):
    return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()


GROUP = [("board_", "board"), ("plug", "plug"), ("bridge", "lid"), ("case", "base"), ("hatch", "base"),
         ("battery", "power"), ("trx", "power"), ("jumper", "power"), ("power", "power"), ("", "mech")]


def build():
    folder = C.OUT / "scene"
    sc = json.loads((folder / "scene.json").read_text())
    items = []
    for p in sc["parts"]:
        if p["name"].startswith("balance"):
            continue
        m = trimesh.load(str(folder / p["file"]))
        kind = "rot" if p["name"].startswith(("knob", "crown", "disc", "driver")) else "fixed"
        mod = 0 if p["name"].endswith("_A") else 1 if p["name"].endswith("_B") else None
        items.append((dict(name=p["name"], color=p["color"], explode=p["explode"][2], motion=dict(kind=kind, mod=mod)), m))
    lo, hi = D.DEFAULT_LIMITS
    for i in range(2):
        mname = P.MODULES[i]
        bp = D.balance_parts(lo, hi)
        for k in ("min", "max"):
            items.append((dict(name=f"balance_{k}_{mname}", color=BRASS, explode=50, motion=dict(kind=k, mod=i)),
                          mesh(Pos(P.XP[i], 0, 0) * bp[k], 0.03)))
        ri = D.rot_min(lo)
        for w in WINDS:
            sp = C.poly_solid_h(D.spiral_blades(ri, ri - w, 70), P.SPRING["z"][0], P.SPRING["z"][1])
            items.append((dict(name=f"spring_{w}_{mname}", color=BRASS, explode=50,
                               motion=dict(kind="spring", mod=i, wind=w)), mesh(Pos(P.XP[i], 0, 0) * sp, 0.04)))
    allv = np.vstack([m.vertices for _, m in items])
    origin = allv.min(axis=0) - 0.5
    scale = float((allv.max(axis=0) + 0.5 - origin).max() / 65535)
    parts = []
    for p, m in items:
        m.merge_vertices()
        q = np.clip(np.round((m.vertices - origin) / scale), 0, 65535).astype(np.uint16)
        assert len(m.vertices) < 65536, p["name"]
        parts.append(dict(**p, opacity=1.0, group=next(g for k, g in GROUP if p["name"].startswith(k)),
                          pos=b64(q), idx=b64(m.faces.astype(np.uint16))))
    mods = [dict(name=P.MODULES[i], pot=list(P.pot_xy(i))) for i in range(2)]
    cy = (P.Y_FRONT + P.Y_BACK) / 2
    cfg = dict(
        origin=origin.round(4).tolist(), scale=scale, parts=parts, mods=mods, stopRot=True,
        springWinds=WINDS, springPre=P.SPRING_PRE,
        usDeg=P.US_DEG, delta=0, hole0=1000, holes=[], step=P.STEP_US,
        ref=list(D.DEFAULT_LIMITS), centre=[0.0, cy, 4.0],
        status=f"{P.VERSION} Chrono: drawn from scratch, checked in CAD, not printed",
        blurb="Each dial has a balance: two rims joined by a double hairspring that pulls the MIN and MAX stops onto the "
              "knob's arm. Hold a stop's pad and the stop follows the knob; let go and its latch locks it there.",
        note=f"Move Min and Max: the hairspring winds and unwinds. The stops lock every {P.STEP_US} µs. The scale "
             f"assumes the pot turns {P.POT_DEG:.0f}° for 1000 to 2000 µs. Neutral and Auto ignore the knob.",
        toggles=[["base", "Case and hatch", True], ["board", "Testers", True], ["power", "Battery and wires", True],
                 ["plug", "Servo plugs", False]],
        views=[dict(id="hero", label="Chrono", dir=[-0.55, -1.0, 0.95], dist=280),
               dict(id="top", label="Top", dir=[0, -0.05, 1], dist=260, target=[0, cy, 4]),
               dict(id="mech", label="Balance", dir=[-0.25, -0.55, 1.3], dist=110, lid="solid",
                    target=[P.XP[0], -2, P.F + 2]),
               dict(id="back", label="Battery", dir=[0.5, 1.0, 1.1], dist=250)],
    )
    html = TEMPLATE.read_text().replace("/*DATA*/null", json.dumps(cfg, separators=(",", ":")))
    html = html.replace("<title>Analog Servo Tester</title>", "<title>Analog Servo Tester Chrono</title>", 1)
    html = html.replace("<h1>Analog Servo Tester</h1>", "<h1>Analog Servo Tester · Chrono</h1>", 1)
    html = html.replace("move the red pins with Min and Max", "move the stops with Min and Max", 1)
    html = html.replace("Drag round a yellow knob", "Drag round a knob", 1)
    html = html.replace("<label>Lid</label>", "<label>Bridge</label>", 1).replace('aria-label="Lid"', 'aria-label="Bridge"', 1)
    OUTFILE.parent.mkdir(exist_ok=True)
    OUTFILE.write_text(html)
    print("wrote", OUTFILE, round(len(html) / 1e6, 2), "MB", sum(len(m.faces) for _, m in items), "triangles")


if __name__ == "__main__":
    build()
