"""Build the printable parts of the final Dune Hauler electronics box (print design v2) with CadQuery.

    python electronics-stack/cad/build_parts.py            # writes cad/out/*.step and *.stl

Every number comes from tools/layout.py, which reads dimensions.yaml. Each STL is saved in its print orientation (flat
face on the bed, no supports needed); each STEP is saved in its assembled position (box frame: z = 0 under the box
floor), so the STEPs open together in SolidWorks as an assembly. (The v1 parts are built by build_parts_v1.py.)
"""
import json, math, pathlib, sys
import cadquery as cq

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from layout import build, load  # noqa: E402

LO = build()
D = load()
F, CLAMP, T = LO["fits"], LO["clamp"], LO["T"]
L, W, H = LO["L"], LO["W"], LO["H"]
IN, HUB, SH, PCA = LO["inner"], LO["hub"], LO["shelf"], LO["pca"]
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
HEX_R = 3.2           # vent hexagon corner radius
TAB_R = LO["tab_r"]
CORNER_R = 3.0        # outer corner radius of box and lid
M25_HEAD = 5.4        # M2.5 pan head counterbore diameter


# ------------------------------------------------------------------ helpers
def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl(x, y, z0, h, d):
    return cq.Workplane("XY").circle(d / 2).extrude(h).translate((x, y, z0))


def hexprism(x, y, z0, h, r, ang=0):
    return cq.Workplane("XY").polygon(6, 2 * r).extrude(h).rotate((0, 0, 0), (0, 0, 1), ang).translate((x, y, z0))


def rrect(l, w, z0, h, r, cx=0.0, cy=0.0):
    return cq.Workplane("XY").rect(l, w).extrude(h).edges("|Z").fillet(r).translate((cx, cy, z0))


def compound(shapes):
    shapes = [s.val() if isinstance(s, cq.Workplane) else s for s in shapes]
    return cq.Workplane("XY").add(cq.Compound.makeCompound(shapes)) if shapes else None


def cut_all(part, shapes):
    """Cut many tools at once; if the one-shot boolean misbehaves (removes more than the tools hold), cut one by one."""
    if not shapes:
        return part
    if len(shapes) <= 120:                    # small batches: one by one is quick and always clean
        for s in shapes:
            part = part.cut(s)
        return part
    v0 = part.val().Volume()
    tools = sum(s.val().Volume() if isinstance(s, cq.Workplane) else s.Volume() for s in shapes)
    out = part.cut(compound(shapes))
    if out.val().Volume() < v0 - tools - 1.0 or len(out.solids().vals()) != len(part.solids().vals()):
        out = part
        for s in shapes:
            out = out.cut(s)
    return out


def union_all(shapes):
    out = None
    for s in shapes:
        out = s if out is None else out.union(s)
    return out


def insert_hole(x, y, top, kind="m3", down=True):
    """Heat-set insert hole opening at z = top, going down (or up from z = top when down=False)."""
    d = F["insert_hole"] if kind == "m3" else F["insert_m25_hole"]
    depth = F["insert_depth"]
    return cyl(x, y, top - depth if down else top, depth + 0.01, d)


def wall_cut(wall, u, v, w, h, kind, depth=None):
    """Prism through a wall at (u, v): u along the wall, v height from the outside of the floor."""
    depth = depth or T + 2.0
    if kind == "round":
        prof = cq.Workplane("YZ").circle(w / 2).extrude(depth)
    elif kind == "rrect":
        prof = cq.Workplane("YZ").rect(w, h).extrude(depth).edges("|X").fillet(min(w, h) / 2 - 0.05)
    else:
        prof = cq.Workplane("YZ").rect(w, h).extrude(depth)
    prof = prof.translate((-depth / 2, 0, 0))
    if wall in ("front", "rear"):
        return prof.translate((L / 2 - T / 2 if wall == "front" else -L / 2 + T / 2, u, v))
    prof = prof.rotate((0, 0, 0), (0, 0, 1), 90)        # axis along y; local +y -> -x
    return prof.translate((u, W / 2 - T / 2 if wall == "left" else -W / 2 + T / 2, v))


def wall_vents(wall, u0, u1, v0, v1):
    """Flat-top hexagons in a wall zone: a short bridge on top and 60-degree sides, so they print without supports."""
    r = HEX_R
    a = r * math.sqrt(3) / 2
    dx, dz = 1.5 * r + 1.4, 2 * a + 1.6                 # columns 1.5r apart, every other column offset by half a row
    out, col, u = [], 0, u0 + r
    while u <= u1 - r + 1e-6:
        z = v0 + a + (dz / 2 if col % 2 else 0)
        while z <= v1 - a + 1e-6:
            # hexagon in the wall plane, flat top: vertices at 0, 60, ... degrees in the (u, z) plane
            hp = cq.Workplane("YZ").polygon(6, 2 * r).extrude(T + 2.0).translate((-(T + 2.0) / 2, 0, 0))
            if wall in ("front", "rear"):
                out.append(hp.translate((L / 2 - T / 2 if wall == "front" else -L / 2 + T / 2, u, z)))
            else:
                out.append(hp.rotate((0, 0, 0), (0, 0, 1), 90).translate((u, W / 2 - T / 2 if wall == "left" else -W / 2 + T / 2, z)))
            z += dz
        u += dx
        col += 1
    return out


def plate_honey(x0, x1, y0, y1, z0, h, r=3.4, web=1.6):
    """Hexagon holes through a horizontal plate (pointy sides along x)."""
    a = r * math.sqrt(3) / 2
    dx, dy = 1.5 * r + web * 0.87, 2 * a + web
    out, col, x = [], 0, x0 + r
    while x <= x1 - r + 1e-6:
        y = y0 + a + (dy / 2 if col % 2 else 0)
        while y <= y1 - a + 1e-6:
            out.append(hexprism(x, y, z0, h, r))
            y += dy
        x += dx
        col += 1
    return out


def tab_hex(x, y, z0, h):
    return hexprism(x, y, z0, h, TAB_R, ang=30)


def text_cut(txt, size, depth, origin, xdir, normal):
    pl = cq.Plane(origin=origin, xDir=xdir, normal=normal)
    return cq.Workplane(pl).text(txt, size, -depth, combine=False, halign="center", valign="center", font="DejaVu Sans", kind="bold")


# ------------------------------------------------------------------ the box
def make_box():
    outer = rrect(L, W, 0, H, CORNER_R)
    inner = rrect(L - 2 * T, W - 2 * T, T, H, max(CORNER_R - T, 0.5))
    b = outer.cut(inner)
    adds = []
    # corner tabs outside the side walls, with a web into the wall
    for tx, ty in LO["tabs"]:
        sy = 1 if ty > 0 else -1
        adds.append(tab_hex(tx, ty, 0, H))
        adds.append(box(tx - 4.5, tx + 4.5, sy * (W / 2 - 0.8) if sy > 0 else ty, ty if sy > 0 else -(W / 2 - 0.8), 0, H))
    # hub corner ledges: a block under each corner and a low L guard outside the board edge
    for c in LO["ledges"]:
        sx, sy = c["sx"], c["sy"]
        x0, x1 = sorted((c["x"] - sx * 4.0, c["x"] + sx * 2.1))
        y0, y1 = sorted((c["y"] - sy * 4.0, c["y"] + sy * 2.1))
        adds.append(box(x0, x1, y0, y1, T - 0.01, HUB["z"]))
        gx0, gx1 = sorted((c["x"] + sx * 0.5, c["x"] + sx * 2.1))
        gy0, gy1 = sorted((c["y"] + sy * 0.5, c["y"] + sy * 2.1))
        top = HUB["z"] + HUB["t"] + 2.5
        adds.append(box(gx0, gx1, y0, y1, T - 0.01, top))
        adds.append(box(x0, x1, gy0, gy1, T - 0.01, top))
    # hub edge clamps: posts level with the board top; a printed dog and an M3 x 4 hold the board edge
    for c in LO["clamps"]:
        adds.append(cyl(c["x"], c["y"], T - 0.01, HUB["z"] + HUB["t"] - T, c["d"]))
    # PCA9685 posts
    for x, y in LO["pca_holes"]:
        adds.append(cyl(x, y, T - 0.01, PCA["z"] - T, 6.0))
    # shelf supports: corbels on the rear wall (steep 52-degree underside, prints without support) and two columns
    for c in LO["cols"]:
        if c["kind"] == "corbel":
            depth, hgt = 7.0, 12.0
            cb = box(IN["x0"] - 0.5, IN["x0"] + depth, c["y"] - 4.5, c["y"] + 4.5, SH["z"] - hgt, SH["z"])
            wedge = (cq.Workplane("XZ").polyline([(IN["x0"] + depth + 0.01, SH["z"] - hgt - 0.01), (IN["x0"] - 0.5, SH["z"] - hgt - 0.01),
                                                   (IN["x0"] + depth + 0.01, SH["z"] - hgt + depth * 1.3)]).close()
                     .extrude(5.0, both=True).translate((0, c["y"], 0)))
            adds.append(cb.cut(wedge))
        else:
            adds.append(cyl(c["x"], c["y"], T - 0.01, SH["z"] - T, c["d"]))
            if c["y"] < 0:                                   # tie the right-hand column into the right wall
                adds.append(box(c["x"] - 1.0, c["x"] + 1.0, -W / 2 + 0.8, c["y"], T - 0.01, SH["z"]))
    # wire tie anchors on the channel floor (a 4 x 2.2 mm tunnel under a small arch)
    cy = (HUB["y1"] + IN["y1"]) / 2
    for ax in LO["anchors_x"]:
        adds.append(box(ax - 2.0, ax + 2.0, cy - 4.0, cy + 4.0, T - 0.01, T + 4.0))
    b = b.union(union_all(adds))

    cuts = []
    for tx, ty in LO["tabs"]:
        cuts += [insert_hole(tx, ty, H, "m3"), insert_hole(tx, ty, 0, "m3", down=False)]
    for c in LO["clamps"]:
        cuts.append(insert_hole(c["x"], c["y"], HUB["z"] + HUB["t"], "m3"))
    for x, y in LO["pca_holes"]:
        cuts.append(insert_hole(x, y, PCA["z"], "m25"))
    for c in LO["cols"]:
        x = IN["x0"] + 3.5 if c["kind"] == "corbel" else c["x"]
        cuts.append(insert_hole(x, c["y"], SH["z"], "m25"))
    for ax in LO["anchors_x"]:
        cuts.append(box(ax - 2.2, ax + 2.2, cy - 4.5, cy + 4.5, T + 0.6, T + 2.8))
    for h in LO["holes"]:
        cuts.append(wall_cut(h["wall"], h["u"], h["v"], h["w"], h["h"], h["kind"]))
    for v in LO["vents"]:
        cuts += wall_vents(v["wall"], v["u0"], v["u1"], v["v0"], v["v1"])
    # floor honeycomb under the middle of the hub (lighter, and you can see the board from below)
    cuts += plate_honey(HUB["x0"] + 6, HUB["x1"] - 6, HUB["y0"] + 6, HUB["y1"] - 6, -0.5, T + 1.0)
    cuts += plate_honey(PCA["x0"] + 4, PCA["x1"] - 4, PCA["y0"] + 12, PCA["y1"] - 12, -0.5, T + 1.0)
    b = cut_all(b, cuts)
    # name on the right wall
    npl = LO["name_plate"]
    b = b.cut(text_cut(npl["text"], 7.0, 0.6, (npl["u"], -W / 2, npl["v"]), (1, 0, 0), (0, -1, 0)))
    n2 = LO["name_plate2"]                                     # left wall, read from the car's left side
    b = b.cut(text_cut(n2["text"], n2["size"], 0.6, (n2["u"], W / 2, n2["v"]), (-1, 0, 0), (0, 1, 0)))
    return b


# ------------------------------------------------------------------ the lid (top plate + skirt = the spacer frame)
def make_lid():
    lid = LO["lid"]
    hgt, top = lid["h"], lid["top"]
    outer = rrect(L, W, 0, hgt, CORNER_R)
    hollow = rrect(L - 2 * T - 3.0, W - 2 * T - 3.0, -0.1, lid["skirt"] + 0.1, 0.8)   # skirt 3.5 mm wide: the lip stands on it
    p = outer.cut(hollow)
    # locating lip that drops 3 mm inside the box walls
    lip_o = rrect(L - 2 * T - 0.6, W - 2 * T - 0.6, -3.0, 3.05, 0.6)
    lip_i = rrect(L - 2 * T - 3.0, W - 2 * T - 3.0, -3.1, 3.2, 0.5)
    p = p.union(lip_o.cut(lip_i))
    adds = []
    for tx, ty in LO["tabs"]:
        sy = 1 if ty > 0 else -1
        adds.append(tab_hex(tx, ty, 0, hgt))
        adds.append(box(tx - 4.5, tx + 4.5, sy * (W / 2 - 0.8) if sy > 0 else ty, ty if sy > 0 else -(W / 2 - 0.8), 0, hgt))
    p = p.union(union_all(adds))
    cuts = []
    win = lid["window"]
    cuts.append(rrect(win["x1"] - win["x0"], win["y1"] - win["y0"], lid["skirt"] - 0.5, top + 1.0, 4.0, (win["x0"] + win["x1"]) / 2, (win["y0"] + win["y1"]) / 2))
    cuts += plate_honey(IN["x0"] + 4, win["x0"] - 5, IN["y0"] + 4, IN["y1"] - 4, lid["skirt"] - 0.5, top + 1.0, r=3.6)
    p = cut_all(p, cuts)
    for tx, ty in LO["tabs"]:                                   # screw hole + head counterbore as one tool
        p = p.cut(cyl(tx, ty, -0.1, hgt + 0.2, F["m3_clear"]).union(cyl(tx, ty, CLAMP, hgt, F["head_m3"][0])))
    return p


# ------------------------------------------------------------------ the shelf
def make_shelf():
    z0, t = SH["z"], SH["t"]
    sx0, sx1, sy0, sy1 = SH["x0"], SH["x1"], SH["y0"], SH["y1"]
    rc, dock, bay, sp = LO["remote_carrier"], LO["dock"], LO["bay"], LO["split"]
    p = rrect(sx1 - sx0, sy1 - sy0, z0, t, 2.0, (sx0 + sx1) / 2, (sy0 + sy1) / 2)
    adds = []
    top = z0 + t
    # stiffening rim along the open left edge (channel side) and the front edge, with a gap for the dock wires
    adds.append(box(sx0 + 6, sx1 - 2, sy1 - 1.6, sy1, top - 0.01, top + 4.0))
    adds.append(box(sx1 - 1.6, sx1, sy0 + 2, dock["y"] - 11.0, top - 0.01, top + 4.0))
    adds.append(box(sx1 - 1.6, sx1, dock["y"] + 11.0, sy1, top - 0.01, top + 4.0))
    # remote pocket walls (0.3 mm play) with two grip ribs per long side
    px0, px1 = rc["cx"] - rc["l"] / 2 - 0.3, rc["cx"] + rc["l"] / 2 + 0.3
    py0, py1 = rc["cy"] - rc["w"] / 2 - 0.3, rc["cy"] + rc["w"] / 2 + 0.3
    wt, wh = 1.6, 3.0
    walls = [box(px0 - wt, px1 + wt, py0 - wt, py0, top - 0.01, top + wh), box(px0 - wt, px1 + wt, py1, py1 + wt, top - 0.01, top + wh),
             box(px0 - wt, px0, py0, py1, top - 0.01, top + wh), box(px1, px1 + wt, py0, py1, top - 0.01, top + wh)]
    pocket = union_all(walls)
    for fx in (rc["cx"] - rc["l"] / 4, rc["cx"] + rc["l"] / 4):       # finger notches to lift the carrier out
        pocket = pocket.cut(box(fx - 6, fx + 6, py0 - wt - 0.1, py0 + 0.1, top + 0.8, top + wh + 0.1))
        pocket = pocket.cut(box(fx - 6, fx + 6, py1 - 0.1, py1 + wt + 0.1, top + 0.8, top + wh + 0.1))
    pocket = pocket.cut(box(px1 - 0.1, px1 + wt + 0.1, rc["cy"] - 6, rc["cy"] + 6, top + 0.8, top + wh + 0.1))   # pigtail exit
    adds.append(pocket)
    for gx in (rc["cx"] - rc["l"] * 0.38, rc["cx"] + rc["l"] * 0.38):
        adds += [cyl(gx, py0, top - 0.01, wh, 1.2), cyl(gx, py1, top - 0.01, wh, 1.2)]
    # dock: holds the ribbon's 6-way Dupont housing lying flat; the remote's plug pushes in from the rear
    adds.append(rrect(dock["x"] + 14.0 - (sx1 - 2.0), 22.0, z0, t, 1.5, (dock["x"] + 14.0 + sx1 - 2.0) / 2, dock["y"]))   # tongue past the shelf edge
    adds.append(box(dock["x"] - 1.0, dock["x"] + 13.0, dock["y"] - 10.8, dock["y"] + 10.8, top - 0.01, top + 5.4))
    # screw pads at the four supports
    for c in LO["cols"]:
        x = IN["x0"] + 3.5 if c["kind"] == "corbel" else c["x"]
        adds.append(cyl(x, c["y"], z0, t, 9.0))
    p = p.union(union_all(adds)).intersect(rrect(L - 2 * T - 0.8, W - 2 * T - 0.8, z0 - 1, 20, 1.0))
    p = p.cut(box(dock["x"] + 13.0, dock["x"] + 20.0, dock["y"] - 12, dock["y"] + 12, z0 - 1, z0 + 20))
    cuts = []
    hp = LO["fits"]["header_pocket"]
    cuts.append(box(dock["x"] - 1.1, dock["x"] + 13.1, dock["y"] - hp[0] / 2 - 0.05, dock["y"] + hp[0] / 2 + 0.05, top + 1.2, top + 1.2 + hp[1] + 0.05))
    cuts.append(box(dock["x"] + 9.0, dock["x"] + 13.1, dock["y"] - 7.0, dock["y"] + 7.0, z0 - 0.1, top + 1.3))     # ribbon wires drop through here
    for c in LO["cols"]:
        x = IN["x0"] + 3.5 if c["kind"] == "corbel" else c["x"]
        cuts.append(cyl(x, c["y"], z0 - 0.1, t + 0.2, F["m25_clear"]))
        cuts.append(cyl(x, c["y"], z0 + CLAMP, t, M25_HEAD))
    # zip-tie slots: buck plate (4) and the two lever splitters (2 each)
    for sxx in (bay["x0"] + 6, bay["x1"] - 6):
        for syy in (bay["y0"] + 1.5, bay["y1"] - 1.5):
            cuts.append(box(sxx - 2.0, sxx + 2.0, syy - 1.1, syy + 1.1, z0 - 0.1, top + 0.1))
    for k in (-1, 1):
        cx = sp["cx"] + k * sp["l"] / 4
        for syy in (sp["cy"] - sp["w"] / 2 - 1.5, sp["cy"] + sp["w"] / 2 + 1.5):
            cuts.append(box(cx - 2.0, cx + 2.0, syy - 1.1, syy + 1.1, z0 - 0.1, top + 0.1))
    # honeycomb: under the remote, under the buck, and the open strips
    cuts += plate_honey(px0 + 4, px1 - 4, py0 + 4, py1 - 4, z0 - 0.1, t + 0.2, r=3.4)
    cuts += plate_honey(bay["x0"] + 10, bay["x1"] - 10, bay["y0"] + 4, bay["y1"] - 4, z0 - 0.1, t + 0.2, r=3.4)
    p = cut_all(p, cuts)
    return p


def make_carrier():
    rc = LO["remote_carrier"]
    p = rrect(rc["l"], rc["w"], 0, rc["t"], 2.0, rc["cx"], rc["cy"])
    holes = rc["holes"]
    p = p.union(union_all([cyl(x, y, rc["t"] - 0.01, rc["post_h"], 5.0) for x, y in holes]))
    cuts = [cyl(x, y, 0.8, rc["t"] + rc["post_h"], F["m2_pilot"]) for x, y in holes]
    ex = rc["cx"] + rc["l"] / 2 - 5.0                         # tie slots: strain relief for the remote's six wires
    cuts += [box(ex - 1.1, ex + 1.1, rc["cy"] - 7.0, rc["cy"] - 3.0, -0.1, rc["t"] + 0.1), box(ex - 1.1, ex + 1.1, rc["cy"] + 3.0, rc["cy"] + 7.0, -0.1, rc["t"] + 0.1)]
    keep = holes
    hx = [h for h in plate_honey(rc["cx"] - rc["l"] / 2 + 4, rc["cx"] + rc["l"] / 2 - 10, rc["cy"] - rc["w"] / 2 + 4, rc["cy"] + rc["w"] / 2 - 4, -0.1, rc["t"] + 0.2, r=3.0)
          if all(math.hypot(h.val().Center().x - x, h.val().Center().y - y) > 7.0 for x, y in keep)]
    p = cut_all(p, cuts + hx)
    return p.translate((0, 0, SH["z"] + SH["t"]))


def make_buck_plate():
    b = D["parts"]["buck"]
    bx = LO["buck"]
    l, w, t = LO["bay"]["l"] - 4.0, b["width"] + 6.0, 2.0
    p = rrect(l, w, 0, t, 2.0, bx["cx"], bx["cy"])
    holes = [(bx["cx"] - b["length"] / 2 + hx, bx["cy"] + hy) for hx, hy in b["holes"]]
    p = p.union(union_all([cyl(x, y, t - 0.01, 3.0, 5.5) for x, y in holes]))
    cuts = [cyl(x, y, 0.6, t + 3.0, F["m25_pilot"]) for x, y in holes]
    for sxx in (LO["bay"]["x0"] + 6, LO["bay"]["x1"] - 6):          # notches where the zip ties cross the plate
        cuts.append(box(sxx - 2.4, sxx + 2.4, bx["cy"] - w / 2 - 0.1, bx["cy"] + w / 2 + 0.1, t - 0.6, t + 0.1))
    return cut_all(p, cuts).translate((0, 0, SH["z"] + SH["t"]))


def make_dog(c):
    hz = HUB["z"] + HUB["t"]
    toward = 1 if c["y"] < HUB["cy"] else -1                  # the dog reaches from the post over the board edge
    y0, y1 = sorted((c["y"] - toward * 2.4, c["y"] + toward * 8.5))
    p = rrect(8.0, y1 - y0, hz, CLAMP, 2.0, c["x"], (y0 + y1) / 2)
    return p.cut(cyl(c["x"], c["y"], hz - 0.1, CLAMP + 0.2, F["m3_clear"]))


# ------------------------------------------------------------------ the base (under the box, on the deck)
def make_base():
    bs = LO["base"]
    car = D["car"]
    zt = -bs["plate"]                   # base plate top is the underside of the box (box frame z = 0)
    p = rrect(bs["L"], bs["W"], zt, bs["plate"], 6.0)
    u = bs["under"]
    adds = []
    ry0, ry1 = bs["rail_y"]
    for s in (1, -1):                    # hollow rails: two 1.6 mm skins, ribs every 18 mm
        ya, yb = sorted((s * ry0, s * ry1))
        adds += [box(-bs["L"] / 2 + 4, bs["L"] / 2 - 4, ya, ya + 1.6, zt - u, zt + 0.01), box(-bs["L"] / 2 + 4, bs["L"] / 2 - 4, yb - 1.6, yb, zt - u, zt + 0.01)]
        x = -bs["L"] / 2 + 4
        while x <= bs["L"] / 2 - 4:
            adds.append(box(x, x + 1.6, ya, yb, zt - u, zt + 0.01))
            x += 18.0
    adds.append(box(-bs["L"] / 2 + 4, -bs["L"] / 2 + 6, -ry0, ry0, zt - u, zt + 0.01))      # rear crossbar
    p = p.union(union_all(adds))
    cuts = []
    for tx, ty in LO["tabs"]:
        cuts.append(cyl(tx, ty, zt - 0.1, bs["plate"] + 0.2, F["m3_clear"]))
        cuts.append(cyl(tx, ty, zt - 0.1, bs["plate"] - CLAMP + 0.1, F["head_m3"][0]))
    for tx in bs["tie_x"]:
        for s in (1, -1):
            cuts.append(box(tx - 3.0, tx + 3.0, s * (car["deck"]["width"] / 2 + 2.6) - 1.3, s * (car["deck"]["width"] / 2 + 2.6) + 1.3, zt - 0.1, 0.1))
    n = bs["lead_notch"]
    cuts.append(box(n["x"] - n["l"] / 2, n["x"] + n["l"] / 2, bs["W"] / 2 - n["w"], bs["W"] / 2 + 1, zt - u - 1, 0.1))
    cuts += plate_honey(-bs["L"] / 2 + 14, bs["L"] / 2 - 14, -ry0 + 3, ry0 - 3, zt - 0.1, bs["plate"] + 0.2, r=4.0)
    return cut_all(p, cuts)


# ------------------------------------------------------------------ fit coupon (print first)
def make_coupon():
    p = rrect(84.0, 34.0, 0, 5.0, 3.0, 0, 0)
    cuts, labels = [], []
    tests = [("M3 3.4", F["m3_clear"], -36), ("ins 4.8", 4.8, -27), ("ins 4.9", 4.9, -18), ("ins 5.0", 5.0, -9),
             ("m25 3.7", 3.7, 0), ("m25 3.9", 3.9, 7), ("m25 4.1", 4.1, 14), ("M2 1.7", 1.7, 21), ("M25 2.1", 2.1, 27), ("sw 6.4", 6.4, 35)]
    for _, d, x in tests:
        cuts.append(cyl(x, 8.0, -0.1, 5.2, d))
    # dock slot sizes: 2.65 / 2.80 / 2.95 mm tall, 15.6 wide, through 10 mm
    for i, hh in enumerate((2.65, 2.8, 2.95)):
        cuts.append(box(-38 + i * 19, -38 + i * 19 + 15.6, -15.0, -5.0, 1.2, 1.2 + hh))
    # pocket sample: walls with grip ribs, and a matching test tab printed beside it
    p = p.union(box(24, 40, -16.5, -4.5, 4.99, 8.0)).cut(box(25.3, 38.7, -15.2, -5.8, 5.0, 8.1))
    p = p.union(cyl(31.9, -15.2, 4.99, 3.0, 1.2)).union(cyl(31.9, -5.8, 4.99, 3.0, 1.2))
    p = cut_all(p, cuts)
    tab = rrect(13.4 - 0.6, 9.4 - 0.6, 0, 2.4, 1.0, 0, 26.0)
    return p.union(tab)


# ------------------------------------------------------------------ export
PARTS = {
    "box": (make_box, "flat"),
    "lid": (make_lid, "flip"),
    "shelf": (make_shelf, "flat"),
    "remote_carrier": (make_carrier, "flat"),
    "buck_plate": (make_buck_plate, "flat"),
    "hub_clamp_right": (lambda: make_dog(LO["clamps"][0]), "flat"),
    "hub_clamp_left": (lambda: make_dog(LO["clamps"][1]), "flat"),
    "base": (make_base, "flip"),
    "petg_fit_coupon": (make_coupon, "flat"),
}


def assembled():
    """Every printed part in the box frame (z = 0 under the box floor)."""
    out = {}
    for name, (fn, _) in PARTS.items():
        if name == "petg_fit_coupon":
            continue
        s = fn()
        if name == "lid":
            s = s.translate((0, 0, H))
        out[name] = s
    return out


def to_print(s, how):
    if how == "flip":
        s = s.rotate((0, 0, 0), (1, 0, 0), 180)
    bb = s.val().BoundingBox()
    return s.translate((-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2, -bb.zmin))


if __name__ == "__main__":
    only = sys.argv[1:]
    report = {}
    for name, (fn, how) in PARTS.items():
        if only and name not in only:
            continue
        s = fn()
        if name == "lid":
            s_as = s.translate((0, 0, H))
        else:
            s_as = s
        cq.exporters.export(s_as, str(OUT / f"{name}.step"))
        (OUT / "preview").mkdir(exist_ok=True)
        if name != "petg_fit_coupon":
            cq.exporters.export(s_as, str(OUT / "preview" / f"{name}.stl"), tolerance=0.1, angularTolerance=0.3)
        sp = to_print(s, how)
        cq.exporters.export(sp, str(OUT / f"{name}.stl"), tolerance=0.05, angularTolerance=0.15)
        bb = sp.val().BoundingBox()
        report[name] = dict(size=[round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1)], volume_cm3=round(s.val().Volume() / 1000, 1))
        print(f"{name:18} {report[name]}")
    (OUT / "build_report.json").write_text(json.dumps(report, indent=1))
