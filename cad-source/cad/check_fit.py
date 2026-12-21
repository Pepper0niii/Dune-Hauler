"""Assembly fit check for print design v2: every board, plug and module against every printed part, and every screw line.

    python electronics-stack/cad/check_fit.py

Parts are placed as assembled (build_parts.assembled, box frame: z = 0 under the box floor). Components are the boxes in
tools/layout.py (with room for the Dupont plugs and servo plugs). Any overlap bigger than 0.5 mm3 is a FAIL. Printed parts
may only touch each other. Each screw axis must pass a clear hole and end in an insert or pilot hole.
"""
import sys
import cadquery as cq
import build_parts as bp

LO = bp.LO
A = {n: s.val() for n, s in bp.assembled().items()}
F, H, SH, HUB = LO["fits"], LO["H"], LO["shelf"], LO["hub"]
fails = []

comps = [(c[0], cq.Solid.makeBox(c[2] - c[1], c[4] - c[3], c[6] - c[5], cq.Vector(c[1], c[3], c[5]))) for c in LO["comps"]]
# posts that sit under a board's own mounting holes overlap the "underside parts" boxes on purpose; the carrier's grip ribs
# press into the remote pocket by design (0.3 mm)
ALLOWED = {("PCA9685 underside", "box"), ("buck underside", "buck_plate"), ("remote underside", "remote_carrier")}
n = 0
for cname, c in comps:
    for pname, s in A.items():
        v = s.intersect(c).Volume()
        n += 1
        if v > 0.5 and (cname, pname) not in ALLOWED:
            fails.append(f"{cname} overlaps {pname} by {v:.1f} mm3")

names = list(A)
for i, a in enumerate(names):
    for b in names[i + 1:]:
        v = A[a].intersect(A[b]).Volume()
        if v > 0.5 and {a, b} != {"shelf", "remote_carrier"}:
            fails.append(f"printed parts {a} and {b} overlap by {v:.1f} mm3")
        elif v > 6.0:
            fails.append(f"remote carrier grip ribs overlap more than planned ({v:.1f} mm3)")


def clear(x, y, z0, z1, part, r=0.6):
    probe = cq.Solid.makeCylinder(r, z1 - z0, cq.Vector(x, y, z0))
    return A[part].intersect(probe).Volume() < 0.05


def lands(x, y, z0, z1, part, r=0.6):
    """The screw tip region (z0..z1) is inside a hole in this part (not solid) and the part surrounds it."""
    probe = cq.Solid.makeCylinder(r, z1 - z0, cq.Vector(x, y, z0))
    ring = cq.Solid.makeCylinder(3.0, z1 - z0, cq.Vector(x, y, z0))
    return A[part].intersect(probe).Volume() < 0.05 and A[part].intersect(ring).Volume() > 1.0


lid_h, base = LO["lid"]["h"], LO["base"]
for tx, ty in LO["tabs"]:
    if not clear(tx, ty, H, H + lid_h + 0.5, "lid"):
        fails.append(f"lid screw at ({tx:.1f}, {ty:.1f}) is blocked")
    if not lands(tx, ty, H - 4.0, H - 0.2, "box"):
        fails.append(f"box tab top insert missing at ({tx:.1f}, {ty:.1f})")
    if not clear(tx, ty, -base["plate"] - 0.5, 0.0, "base") or not lands(tx, ty, 0.2, 4.0, "box"):
        fails.append(f"base screw line blocked at ({tx:.1f}, {ty:.1f})")
for c in LO["cols"]:
    x = LO["inner"]["x0"] + 3.5 if c["kind"] == "corbel" else c["x"]
    if not clear(x, c["y"], SH["z"], SH["z"] + SH["t"] + 0.5, "shelf") or not lands(x, c["y"], SH["z"] - 4.0, SH["z"] - 0.2, "box"):
        fails.append(f"shelf screw at ({x:.1f}, {c['y']:.1f}) does not line up")
for k, c in enumerate(LO["clamps"]):
    dog = "hub_clamp_right" if k == 0 else "hub_clamp_left"
    top = HUB["z"] + HUB["t"]
    if not clear(c["x"], c["y"], top, top + 2.0, dog) or not lands(c["x"], c["y"], top - 4.0, top - 0.2, "box"):
        fails.append(f"hub clamp screw at ({c['x']:.1f}, {c['y']:.1f}) does not line up")
for x, y in LO["pca_holes"]:
    if not lands(x, y, LO["pca"]["z"] - 4.0, LO["pca"]["z"] - 0.2, "box"):
        fails.append(f"PCA9685 insert missing at ({x:.1f}, {y:.1f})")
for x, y in LO["remote_carrier"]["holes"]:
    z = SH["z"] + SH["t"] + LO["remote_carrier"]["t"] + LO["remote_carrier"]["post_h"]
    if not lands(x, y, z - 4.0, z - 0.2, "remote_carrier", r=0.5):
        fails.append(f"remote post pilot missing at ({x:.1f}, {y:.1f})")

print(f"checked {len(comps)} components against {len(A)} printed parts ({n} pairs), printed parts against each other, and every screw line")
print("\n".join(fails) if fails else "ok   no collisions, all screws line up")
sys.exit(1 if fails else 0)
