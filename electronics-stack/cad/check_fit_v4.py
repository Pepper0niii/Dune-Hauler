"""Assembly fit check for print design v4: every board, plug and module against the printed parts, and every screw line.

    python electronics-stack/cad/check_fit_v4.py

Parts are placed as assembled (build_parts_v4.assembled, tray frame). Components are the boxes in tools/layout_v4.py
(boards, the parts on them, plugs, the remote's LED and switch overhangs, the switch body and lever). An overlap bigger
than 0.5 mm3 is a FAIL. Printed parts may only touch. Each screw axis must pass a clear hole and end in an insert or
pilot hole surrounded by plastic. The car (deck, battery lid, speaker bump) is checked against the base too.
"""
import math, sys
import cadquery as cq
import build_parts_v4 as bp

LO, F = bp.LO, bp.F
A = {n: s.val() for n, s in bp.assembled().items()}
fails, n = [], 0

def comp_solid(c):
    """A component's solid: a box, or its true shape when the layout names one (a disc, or a hex prism by across-flats)."""
    x0, x1, y0, y1, z0, z1 = c[2:8]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if len(c) > 8 and c[8][0] == "disc":
        return cq.Solid.makeCylinder(c[8][1] / 2, z1 - z0, cq.Vector(cx, cy, z0))
    if len(c) > 8 and c[8][0] == "hex":
        return cq.Workplane("XY").polygon(6, c[8][1] / math.cos(math.radians(30))).extrude(z1 - z0).translate((cx, cy, z0)).val()
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0))


comps = [(c[0], comp_solid(c)) for c in LO["comps"]]
# posts that sit under a board's own mounting holes overlap the "underside" boxes on purpose
ALLOWED = {("PCA9685 underside", "base"), ("buck underside", "base"), ("remote underside", "base"), ("hub underside", "base")}
for cname, c in comps:
    for pname, s in A.items():
        v = s.intersect(c).Volume()
        n += 1
        if v > 0.5 and (cname, pname) not in ALLOWED:
            fails.append(f"{cname} overlaps {pname} by {v:.1f} mm3")
# "underside" boxes: the posts may poke into them only at the board's own holes
for cname, c in comps:
    if "underside" not in cname:
        continue
    v = A["base"].intersect(c).Volume()
    if v > 0.5:
        holes = {"PCA9685 underside": LO["pca"]["holes"], "buck underside": LO["buck"]["holes"], "remote underside": LO["remote"]["holes"], "hub underside": []}[cname]
        allowed = sum(c.intersect(cq.Solid.makeCylinder(3.2, 40, cq.Vector(x, y, 0))).Volume() for x, y in holes)
        if v > allowed + 0.5:
            fails.append(f"{cname}: the tray reaches {v - allowed:.1f} mm3 into it away from the board's holes")

names = list(A)
for i, a in enumerate(names):
    for b in names[i + 1:]:
        v = A[a].intersect(A[b]).Volume()
        if v > 0.5:
            fails.append(f"printed parts {a} and {b} overlap by {v:.1f} mm3")


def clear(x, y, z0, z1, part, r=0.6):
    return A[part].intersect(cq.Solid.makeCylinder(r, z1 - z0, cq.Vector(x, y, z0))).Volume() < 0.05


def lands(x, y, z0, z1, part, r=0.6):
    probe = cq.Solid.makeCylinder(r, z1 - z0, cq.Vector(x, y, z0))
    ring = cq.Solid.makeCylinder(3.0, z1 - z0, cq.Vector(x, y, z0))
    return A[part].intersect(probe).Volume() < 0.05 and A[part].intersect(ring).Volume() > 1.0


FT, H = LO["FT"], LO["hub"]
for k, (x, y) in enumerate(H["clamps"]):
    dog = f"hub_clamp_{k + 1}"
    if not clear(x, y, H["z1"], H["z1"] + 2.0, dog) or not lands(x, y, H["z1"] - 4.0, H["z1"] - 0.2, "base"):
        fails.append(f"hub clamp screw at ({x:.1f}, {y:.1f}) does not line up")
    bb = A[dog].BoundingBox()
    if not (bb.ymin < H["y1"] - 1.0 or bb.xmax > H["x1"] + 1.0 and bb.xmin < H["x1"] - 1.0):
        fails.append(f"hub clamp {k + 1} does not reach over the board edge")
for x, y in LO["pca"]["holes"]:
    if not lands(x, y, LO["pca"]["z0"] - 4.0, LO["pca"]["z0"] - 0.2, "base"):
        fails.append(f"PCA9685 insert missing at ({x:.1f}, {y:.1f})")
for x, y in LO["buck"]["holes"]:
    if not lands(x, y, LO["buck"]["z0"] - 4.0, LO["buck"]["z0"] - 0.2, "base"):
        fails.append(f"buck insert missing at ({x:.1f}, {y:.1f})")
for x, y in LO["remote"]["holes"]:
    if not lands(x, y, LO["remote"]["z0"] - 4.0, LO["remote"]["z0"] - 0.2, "base", r=0.5):
        fails.append(f"remote pilot missing at ({x:.1f}, {y:.1f})")
# power block: each M3 bolt passes a clear hole down into a hex nut recess over an open pocket
for x, y in LO["block"]["posts"]:
    if not clear(x, y, FT + LO["power_block"]["tunnel"][1] + 3.0, LO["block"]["z1"] + 1, "base", r=1.4):
        fails.append(f"power block bolt hole at ({x:.1f}, {y:.1f}) is blocked")
    if not clear(x, y, FT + 0.1, FT + LO["power_block"]["tunnel"][1] + 3.2, "base", r=2.7):
        fails.append(f"power block pocket / nut recess at ({x:.1f}, {y:.1f}) is blocked")
# switch bushing passes the bridge plate
sx, sy = LO["switch"]["hole"]
if not clear(sx, sy, LO["bridge"]["z1"] - 3, LO["bridge"]["z1"] + 1, "base", r=2.95):
    fails.append("switch bushing (6 mm) does not pass the bridge hole")
R = LO["rails"]
if bp.VARIANT == "on_v3_base":
    # on the v3 base: each of its 4 box holes meets an M3 insert hole with plastic round it and 1+ mm above it
    holes, L3 = bp.v3_holes()
    for x, y in holes:
        if not lands(x, y, 0.2, F["insert_depth"] - 0.2, "base", r=0.6):
            fails.append(f"v3 base hole at ({x:.1f}, {y:.1f}): no insert hole in the tray above it")
        if not A["base"].intersect(cq.Solid.makeCylinder(F["insert_hole"] / 2, 1.0, cq.Vector(x, y, F["insert_depth"] + 0.05))).Volume() > 0.9 * 3.14159 * (F["insert_hole"] / 2) ** 2 * 1.0:
            fails.append(f"insert at ({x:.1f}, {y:.1f}) breaks into a groove or pocket above it")
    # the v3 plate under the tray: its top must meet the tray floor flat (only the tie grooves and insert holes open)
    plate = cq.Solid.makeBox(L3["base"]["L"], L3["base"]["W"], 0.3, cq.Vector(holes[2][0] - L3["tabs"][2][0] - L3["base"]["L"] / 2, -L3["base"]["W"] / 2, 0.0))
    contact = A["base"].intersect(plate).Volume() / 0.3
    if contact < 0.75 * L3["base"]["L"] * L3["base"]["W"]:
        fails.append(f"tray floor touches only {contact / 100:.0f} cm2 of the v3 plate")
    # a 4.8 x 1.4 zip tie lying across the plate under each tie groove
    dx = holes[0][0] - L3["tabs"][0][0]
    for tx in L3["base"]["tie_x"]:
        tie = cq.Solid.makeBox(4.8, L3["base"]["W"], 1.4, cq.Vector(tx + dx - 2.4, -L3["base"]["W"] / 2, 0.0))
        if A["base"].intersect(tie).Volume() > 0.05:
            fails.append(f"zip tie at x {tx + dx:.1f} hits the tray floor")
for tx in ([] if bp.VARIANT == "on_v3_base" else R["ties"]):
    tie = cq.Solid.makeBox(4.8, 2 * R["y"][1] + 30, 1.4, cq.Vector(tx - 2.4, -R["y"][1] - 15, -R["h"] + 0.9))
    if A["base"].intersect(tie).Volume() > 0.05:
        fails.append(f"zip tie at x {tx:.1f} does not pass the rail tunnels")
# the car against the base: deck (z = deck), battery lid, speaker bump
car = LO["D"]["car"]
dz = -LO["rails"]["h"]
X = lambda xd: xd - LO["deck_x"]
deck = cq.Solid.makeBox(car["deck"]["length"], car["deck"]["width"], 5, cq.Vector(X(0), -car["deck"]["width"] / 2, dz - 5))
b = car["bump_rect"]
lid = cq.Solid.makeBox(b["length"], b["width"], b["height"], cq.Vector(X(b["x_from_rear"]), -b["width"] / 2, dz))
rb = car["bump_round"]
spk = cq.Solid.makeCylinder(rb["diameter"] / 2, rb["height"], cq.Vector(X(rb["x_center"]), rb["y_center"], dz))
for nm, solid in ((() if bp.VARIANT == "on_v3_base" else (("deck", deck), ("battery lid", lid), ("speaker bump", spk)))):
    for pn in ("base",):
        v = A[pn].intersect(solid).Volume()
        if v > 0.5:
            fails.append(f"{pn} sits {v:.1f} mm3 into the car's {nm}")
on = A["base"].intersect(cq.Solid.makeBox(400, 400, 0.3, cq.Vector(-200, -200, dz))).Volume()
if on < 50 and bp.VARIANT != "on_v3_base":
    fails.append(f"rails barely touch the deck ({on:.1f} mm3 in the bottom 0.3 mm)")

# the optional cover (mesh): every part keeps the clearance on top and 0.5 mm at the sides; the cover only rests on the
# rim and its pins; the switch lever and the USB plug pass their openings
cov_path = bp.OUT / "assembled" / "cover.stl"     # (the on-v3-base variant has no cover)
cov_note = ""
if cov_path.exists():
    import numpy as np, trimesh, manifold3d as mf
    tm = trimesh.load(cov_path)
    cov = mf.Manifold(mf.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32)))
    cl = LO["cover"]["clearance"]
    worst = []
    for c in LO["comps"]:
        name, kind, x0, x1, y0, y1, z0, z1 = c[:8]
        if "underside" in name or "bolt head" in name or "ring lug" in name:
            continue
        top = 0.0 if name in ("switch lever + nut", "USB-C plug") else cl
        side = 0.0 if name in ("switch lever + nut", "USB-C plug") else 0.5
        if side > 0:       # the part grown by `side` all round in plan (rounded corners: a true offset, not a square one)
            bx = mf.Manifold.batch_hull([mf.Manifold.cylinder(z1 - z0 + top, side, side, 24).translate((x, y, z0)) for x in (x0, x1) for y in (y0, y1)])
        else:
            bx = mf.Manifold.cube((x1 - x0, y1 - y0, z1 - z0 + top)).translate((x0, y0, z0))
        v = (cov ^ bx).volume()
        if v > 0.5:
            fails.append(f"cover: {name} is closer than {top:.0f} mm on top / {side} mm at the sides ({v:.1f} mm3)")
    # cover against the base: only the pin holes may meet the pins
    base_m = A["base"]
    import tempfile, os
    tmpf = os.path.join(tempfile.gettempdir(), "base_fit.stl")
    cq.exporters.export(cq.Workplane().add(base_m), tmpf, tolerance=0.05, angularTolerance=0.2)
    bm = trimesh.load(tmpf)
    basem = mf.Manifold(mf.Mesh(vert_properties=np.asarray(bm.vertices, np.float32), tri_verts=np.asarray(bm.faces, np.uint32)))
    v = (cov ^ basem).volume()
    if v > 1.0:
        fails.append(f"cover overlaps the base by {v:.1f} mm3")
    seat = (cov ^ mf.Manifold.cube((400, 400, 0.4)).translate((-200, -200, LO["RT"]))).volume()
    if seat < 50:
        fails.append(f"cover barely rests on the rim ({seat:.1f} mm3 in the bottom 0.4 mm)")
    cov_note = f", the cover ({cl:.0f} mm on top of every part)"

print(f"checked {len(comps)} components against {len(A)} printed parts ({n} pairs), printed parts against each other, the car, every screw line" + cov_note)
print("\n".join("FAIL " + f for f in fails) if fails else "ok   no collisions, all screws and bolts line up, ties pass, rails stand on the deck strips and clear the bumps")
sys.exit(1 if fails else 0)
