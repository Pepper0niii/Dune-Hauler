"""Build print design v4 with CadQuery: the one-piece base (floor, rim, mounts, power block, rails) and 3 hub clamp dogs.

    python electronics-stack/cad/build_parts_v4.py          # writes cad/out_v4/*.step, *.stl and build_report.json

Every number comes from tools/layout_v4.py, which reads dimensions.yaml. STL files are in print orientation; STEP
files are in the assembled position (tray frame: z = 0 under the floor, rails below it), so they open
together in SolidWorks as an assembly.
"""
import json, math, pathlib, sys
import cadquery as cq

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from layout_v4 import build  # noqa: E402

import os
from layout_v4 import load as load_yaml  # noqa: E402
# VARIANT=on_v3_base: the same tray without rails, bolted onto the already printed v3 base (print/v3) with its 4 M3 x 4
VARIANT = os.environ.get("V4_VARIANT", "")
_D = load_yaml()
if VARIANT == "on_v3_base":
    _D["v4"]["tray"]["floor"] = _D["v4"]["on_v3_base"]["floor"]
LO = build(_D)
D = LO["D"]
F = LO["fits"]
CLAMP = D["hardware"]["clamp"]
TL, TW, RIM, FT, RT, IX, IY = LO["TL"], LO["TW"], LO["RIM"], LO["FT"], LO["RT"], LO["IX"], LO["IY"]
CH = LO["channel"]
OUT = HERE / ("out_v4_on_v3" if VARIANT == "on_v3_base" else "out_v4")
OUT.mkdir(exist_ok=True)


# ------------------------------------------------------------------ helpers
def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl(x, y, z0, h, d):
    return cq.Workplane("XY").circle(d / 2).extrude(h).translate((x, y, z0))


def rrect(lx, ly, r, z0, h, cx=0.0, cy=0.0):
    return cq.Workplane("XY").rect(lx, ly).extrude(h).edges("|Z").fillet(r).translate((cx, cy, z0))


def union_all(shapes):
    out = None
    for s in shapes:
        out = s if out is None else out.union(s)
    return out


def cut_all(part, shapes):
    for s in shapes:
        part = part.cut(s)
    return part


def slot(a, b, w, z0, z1):
    """A straight groove from a to b with round ends."""
    (x0, y0), (x1, y1) = a, b
    L = math.hypot(x1 - x0, y1 - y0)
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    s = cq.Workplane("XY").slot2D(L + w, w, 0).extrude(z1 - z0)
    return s.rotate((0, 0, 0), (0, 0, 1), ang).translate(((x0 + x1) / 2, (y0 + y1) / 2, z0))


def gable(x0, x1, y0, y1, z0, wall, axis="y"):
    """A tunnel along `axis` with vertical walls `wall` high and a 45-degree peaked roof: prints without support."""
    w = (x1 - x0) if axis == "y" else (y1 - y0)
    prof = [(-w / 2, 0), (w / 2, 0), (w / 2, wall), (0, wall + w / 2), (-w / 2, wall)]
    if axis == "y":
        s = cq.Workplane("XZ").polyline(prof).close().extrude(-(y1 - y0))
        return s.translate(((x0 + x1) / 2, y0, z0))
    s = cq.Workplane("YZ").polyline(prof).close().extrude(x1 - x0)
    return s.translate((x0, (y0 + y1) / 2, z0))


def teardrop_y(x, z, d, y0, y1):
    """Horizontal hole along y with a 45-degree point on top, so it prints without support."""
    r = d / 2
    prof = (cq.Workplane("XZ").circle(r).extrude(-(y1 - y0)))
    tip = cq.Workplane("XZ").polyline([(-r * math.sqrt(0.5), r * math.sqrt(0.5)), (0, r * math.sqrt(2)), (r * math.sqrt(0.5), r * math.sqrt(0.5))]).close().extrude(-(y1 - y0))
    return prof.union(tip).translate((x, y0, z))


def text_cut(txt, size, depth, x, y, z, normal):
    """Engrave text into an outer face. normal = (0, -1, 0) for the right face, (0, 1, 0) for the left face."""
    if normal[1] < 0:
        wp = cq.Workplane(cq.Plane(origin=(x, y, z), xDir=(1, 0, 0), normal=(0, -1, 0)))
    else:
        wp = cq.Workplane(cq.Plane(origin=(x, y, z), xDir=(-1, 0, 0), normal=(0, 1, 0)))
    return wp.text(txt, size, -depth, combine=False, halign="center", valign="center", font="DejaVu Sans", kind="bold")


# ------------------------------------------------------------------ the base: one piece (floor, rim, mounts, power block, rails)
def make_base():
    rc = LO["corner_r"]
    t = rrect(TL, TW, rc, 0, RT)
    t = t.edges(">Z").chamfer(0.8)
    t = t.cut(rrect(2 * IX, 2 * IY, max(rc - RIM, 0.6), FT, RT + 1))
    adds, cuts = [], []
    hub, p, b, r, dock, blk, sb = LO["hub"], LO["pca"], LO["buck"], LO["remote"], LO["dock"], LO["block"], LO["bridge"]
    # hub: corner pads, 3 clamp posts (M3 insert)
    for m in hub["pads"]:
        adds.append(box(m["x0"], m["x1"], m["y0"], m["y1"], FT - 0.01, m["z1"]))
    for cx_, cy_ in hub["clamps"]:
        adds.append(cyl(cx_, cy_, FT - 0.01, hub["z1"] - FT + 0.01, 7.0))
        cuts.append(cyl(cx_, cy_, hub["z1"] - F["insert_depth"], F["insert_depth"] + 0.1, F["insert_hole"]))
    # PCA9685 pegs and buck pegs (M2.5 inserts), remote posts (M2 pilot)
    for x, y in p["holes"]:
        adds.append(cyl(x, y, FT - 0.01, p["z0"] - FT + 0.01, 6.0))
        cuts.append(cyl(x, y, p["z0"] - F["insert_depth"], F["insert_depth"] + 0.1, F["insert_m25_hole"]))
    for x, y in b["holes"]:
        adds.append(cyl(x, y, FT - 0.01, b["z0"] - FT + 0.01, 6.0))
        cuts.append(cyl(x, y, b["z0"] - F["insert_depth"], F["insert_depth"] + 0.1, F["insert_m25_hole"]))
    for x, y in r["holes"]:
        adds.append(cyl(x, y, FT - 0.01, r["z0"] - FT + 0.01, 5.5))
        cuts.append(cyl(x, y, r["z0"] - 6.0, 6.1, F["m2_pilot"]))
    # tie bars under the fuse: a 4.2 x 1.8 tunnel along y for a small zip tie
    for m in LO["bars"]:
        adds.append(box(m["x0"], m["x1"], m["y0"], m["y1"], FT - 0.01, m["z1"]))
        cx_ = (m["x0"] + m["x1"]) / 2
        cuts.append(gable(cx_ - 2.1, cx_ + 2.1, m["y0"] - 1, m["y1"] + 1, FT + 0.5, 1.4))
    # dock: block with the 6-way housing pocket (housing ends rest on ledges, wires drop into groove G7)
    adds.append(box(dock["x0"], dock["x1"], dock["y0"], dock["y1"], FT - 0.01, dock["z1"]))
    hp = F["header_pocket"]
    dcx, dcy = (dock["x0"] + dock["x1"]) / 2, (dock["y0"] + dock["y1"]) / 2
    hz = dock["z1"] - D["parts"]["header_6pin"]["housing"][2]
    cuts.append(box(dcx - hp[0] / 2, dcx + hp[0] / 2, dcy - hp[1] / 2, dcy + hp[1] / 2, hz, dock["z1"] + 1))
    cuts.append(box(dcx - hp[0] / 2 + 2.25, dcx + hp[0] / 2 - 2.25, dcy - hp[1] / 2, dcy + hp[1] / 2, FT - CH["depth"], hz + 0.1))
    # power block: 2 posts; under each, an open pocket (lower nut in a hex recess, ring lug, solder joint), a rib between
    pb = LO["power_block"]
    adds.append(box(blk["x0"], blk["x1"], blk["y0"], blk["y1"], FT - 0.01, blk["z1"]))
    tw, th = pb["tunnel"]
    xm = (blk["x0"] + blk["x1"]) / 2
    for x, y in blk["posts"]:
        cuts.append(gable(blk["x0"] + 2.0, blk["x1"] + 1, y - tw / 2, y + tw / 2, FT - CH["depth"], CH["depth"] + th, axis="x"))
        cuts.append(cyl(x, y, FT + th - 0.01, 0.82, tw))                              # ring lug
        cuts.append(cq.Workplane("XY").polygon(6, F["m3_nut_pocket"] / math.cos(math.radians(30))).extrude(2.42).translate((x, y, FT + th + 0.8)))
        cuts.append(cyl(x, y, FT + th + 3.0, blk["z1"] - FT - th - 2.5, F["m3_clear"]))
    adds.append(box(blk["x0"] + 1.0, blk["x1"] - 1.0, (blk["y0"] + blk["y1"]) / 2 - 1.0, (blk["y0"] + blk["y1"]) / 2 + 1.0, blk["z1"] - 0.01, blk["z1"] + 6.0))
    # switch bridge: two legs and a plate with the 6.4 mm bushing hole; the toggle hangs underneath, lever up
    for leg in sb["legs"]:
        adds.append(box(leg["x0"], leg["x1"], leg["y0"], leg["y1"], FT - 0.01, sb["z1"]))
    adds.append(box(sb["x0"], sb["x1"], sb["y0"], sb["y1"], sb["z1"] - 2.4, sb["z1"]))
    cuts.append(cyl(LO["switch"]["hole"][0], LO["switch"]["hole"][1], sb["z1"] - 3, 4, 6.4))
    # cover locating pins on the rim top
    pd, ph = LO["cover"]["pin"]
    for x, y in LO["pins"]:
        adds.append(cyl(x, y, RT - 0.01, ph + 0.01, pd))
    if VARIANT == "on_v3_base":
        t = t.union(union_all(adds))
        return finish_top(t, cuts, v3_mount=True)
    # rails under the floor, ribs every 18 mm, zip-tie tunnels just above the deck
    R = LO["rails"]
    zb = -R["h"]
    rx0, rx1 = R["x"]
    for sg in (1, -1):                       # solid rails: nothing hollow for support to get trapped in
        ya, yb = sorted((sg * R["y"][0], sg * R["y"][1]))
        adds.append(box(rx0, rx1, ya, yb, zb, 0.01))
    tw_, th_ = R["tunnel"]
    for tx in R["ties"]:
        cuts.append(gable(tx - tw_ / 2, tx + tw_ / 2, -R["y"][1] - 1, R["y"][1] + 1, zb + 0.5, th_))
    t = t.union(union_all(adds))
    return finish_top(t, cuts)


def v3_holes():
    """The v3 base's 4 box-screw holes, in the v4 tray frame (both designs keep 3 mm from the arm base)."""
    import layout as l3
    L3 = l3.build()
    dx = (L3["L"] / 2 + (D["car"]["deck"]["length"] - D["car"]["arm_base_gap"] - L3["L"])) - LO["deck_x"]
    return [(x + dx, y) for x, y in L3["tabs"]], L3


def finish_top(t, cuts, v3_mount=False):
    for g in LO["grooves"]:
        pts = g["pts"]
        for k in range(len(pts) - 1):
            cuts.append(slot(pts[k], pts[k + 1], g["w"], FT - CH["depth"], FT + 0.05))
    for c in LO["cuts"]:
        w = c["w"]
        if c["wall"] == "left":
            cuts.append(box(c["u"] - w / 2, c["u"] + w / 2, IY - 1, TW / 2 + 1, c["z"], RT + 1))
        elif c["wall"] == "front":
            cuts.append(box(IX - 1, TL / 2 + 1, c["u"] - w / 2, c["u"] + w / 2, c["z"], RT + 1))
    cuts.append(text_cut("DUNE HAULER", 5.0, 0.6, 0.0, -TW / 2, RT / 2, (0, -1, 0)))
    cuts.append(text_cut("CCQ", 5.0, 0.6, -30.0, TW / 2, RT / 2, (0, 1, 0)))
    if v3_mount:
        holes, L3 = v3_holes()
        for x, y in holes:                        # M3 inserts from underneath, for the v3 base's four M3 x 4
            cuts.append(cyl(x, y, -0.1, F["insert_depth"] + 0.1, F["insert_hole"]))
        tw, td = D["v4"]["on_v3_base"]["tie_groove"]
        dx = holes[0][0] - L3["tabs"][0][0]
        for tx in L3["base"]["tie_x"]:            # the v3 base's zip ties cross its plate here
            cuts.append(box(tx + dx - tw / 2, tx + dx + tw / 2, -TW / 2 - 1, TW / 2 + 1, -0.1, td))
    return cut_all(t, cuts)


# ------------------------------------------------------------------ hub clamp dogs (flat on the post top, over the board edge)
def make_dog(k):
    cx_, cy_ = LO["hub"]["clamps"][k]
    h = LO["hub"]
    z = h["z1"]
    if cy_ > h["y1"]:          # left-edge dogs reach toward -y
        d = rrect(9.0, 12.0, 2.0, z, CLAMP, cx=cx_, cy=cy_ - 1.5)
    else:                      # front-edge dog reaches toward -x
        d = rrect(12.0, 8.0, 2.0, z, CLAMP, cx=cx_ - 1.5, cy=cy_ - 0.5)
    return d.cut(cyl(cx_, cy_, z - 0.1, CLAMP + 0.2, F["m3_clear"]))


PARTS = {
    "base": (make_base, "as built"),
    "hub_clamp_1": (lambda: make_dog(0), "as built"),
    "hub_clamp_2": (lambda: make_dog(1), "as built"),
    "hub_clamp_3": (lambda: make_dog(2), "as built"),
}
# parts that need support, by design, with the reason (check_print reports them instead of failing them)
SUPPORT_PLAN = {} if VARIANT == "on_v3_base" else {"base": "one piece by request: the floor spans the rails, so tree supports (build plate only) go under it"}


def assembled():
    return {n: f() for n, (f, _) in PARTS.items()}


def to_print(s, how):
    if how == "flip":
        s = s.rotate((0, 0, 0), (1, 0, 0), 180)
    bb = s.val().BoundingBox()
    return s.translate((-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2, -bb.zmin))


if __name__ == "__main__":
    rep = {}
    shapes = assembled()
    for n, s in shapes.items():
        cq.exporters.export(s, str(OUT / f"{n}.step"))
        cq.exporters.export(to_print(s, PARTS[n][1]), str(OUT / f"{n}.stl"), tolerance=0.05, angularTolerance=0.2)
        bb = s.val().BoundingBox()
        rep[n] = dict(volume_cm3=round(s.val().Volume() / 1000, 1), size=[round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1)])
        print(f"{n:12} {rep[n]}")
    (OUT / "build_report.json").write_text(json.dumps(rep, indent=1))
    sp = OUT / "support_plan.json"
    plan = json.loads(sp.read_text()) if sp.exists() else {}
    plan.update(SUPPORT_PLAN)
    sp.write_text(json.dumps(plan, indent=1))
