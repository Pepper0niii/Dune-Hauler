"""Assembly fit check: every board, the battery and the servo plugs against every printed part.

    python electronics-stack/cad/check_fit.py

Parts are placed as in the car (build_parts.assembled). Each component is a box from tools/layout.py. Any overlap
bigger than 0.5 mm3 is a FAIL. Also checks that the lid, pod and cover screws line up with their inserts.
"""
import math, sys
import cadquery as cq
import build_parts_v1 as bp

LO = bp.LO
A = bp.assembled()
fails = []

def placed(name):
    wp, pos = A[name]
    return wp.translate(pos).val()

solids = {n: placed(n) for n in A}
sx = LO["stack_x"]
zb = LO["base"]["top"]
m, pd = LO["main"], LO["pod"]
zp = zb + m["H"] + LO["lid"]["t"]

comps = []
def comp(name, x0, x1, y0, y1, z0, z1):
    comps.append((name, cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0))))

for p in m["parts"]:
    comp("main/" + p["name"], sx + p["cx"] - p["l"] / 2, sx + p["cx"] + p["l"] / 2, p["cy"] - p["w"] / 2, p["cy"] + p["w"] / 2, zb + p["z0"], zb + p["z0"] + p["h"])
for p in pd["parts"]:
    ox = sx + LO["pod_x"]
    comp("pod/" + p["name"], ox + p["cx"] - p["l"] / 2, ox + p["cx"] + p["l"] / 2, LO["pod_y"] + p["cy"] - p["w"] / 2, LO["pod_y"] + p["cy"] + p["w"] / 2, zp + p["z0"], zp + p["z0"] + p["h"])
# servo plugs on all 16 channels (2.54 wide, 7.62 across the three rows, 14 tall, sitting on the header plastic)
pca = [q for q in m["parts"] if q["name"] == "pca9685"][0]
ptop = zb + pca["z0"] + 1.6
xr = sorted(r[0] for r in [(LO["main"]["ch"][0][0],)])[0]
rows_x = [pca["cx"] - r for r in bp.load()["parts"]["pca9685"]["pin_rows_y"]]
for i, (cx, cy) in enumerate(m["ch"]):
    comp(f"plug CH{i}", sx + min(rows_x) - 1.27, sx + max(rows_x) + 1.27, cy - 1.27, cy + 1.27, ptop + 2.54, ptop + 2.54 + 14.0)

for i, (cx, cy) in enumerate(m["ctl_pins"]):     # Dupont plugs on the straightened control header
    comp(f"ctl plug {i}", sx + cx - 1.27, sx + cx + 1.27, cy - 1.27, cy + 1.27, ptop + 2.54, ptop + 2.54 + 14.0)
allowed = {("main_box", "main/esp32")}   # the USB socket reaches into its wall window on purpose (not in the box model)
n_checked = 0
for cname, c in comps:
    for pname, s in solids.items():
        v = s.intersect(c).Volume()
        n_checked += 1
        if v > 0.5 and (pname, cname) not in allowed:
            fails.append(f"{cname} overlaps {pname} by {v:.1f} mm3")

# printed parts against each other (should only touch)
names = list(solids)
for i, a in enumerate(names):
    for b in names[i + 1:]:
        v = solids[a].intersect(solids[b]).Volume()
        if v > 0.5:
            fails.append(f"{a} overlaps {b} by {v:.1f} mm3")

# screw lines: each screw axis must pass through a clearance hole and end in an insert hole
def axis_clear(x, y, z0, z1, part):
    probe = cq.Solid.makeCylinder(0.6, z1 - z0, cq.Vector(x, y, z0))
    return solids[part].intersect(probe).Volume() < 0.05
for tx, ty in m["tabs"]:
    if not axis_clear(sx + tx, ty, zb + m["tab_h"] - 4.5, zb + m["H"] + LO["lid"]["t"] + 0.5, "lid"):
        fails.append(f"lid screw at ({tx}, {ty}) has no clear hole")
    if not axis_clear(sx + tx, ty, zb + m["tab_h"] - 4.5, zb + m["tab_h"] - 0.2, "main_box"):
        fails.append(f"main tab top insert missing at ({tx}, {ty})")
    if not axis_clear(sx + tx, ty, LO["base"]["under"] - 0.5, zb + 4.5, "base") or not axis_clear(sx + tx, ty, zb + 0.2, zb + 4.5, "main_box"):
        fails.append(f"base screw line blocked at ({tx}, {ty})")
for (tx, ty) in pd["tabs"]:
    x, y = sx + LO["pod_x"] + tx, LO["pod_y"] + ty
    if not axis_clear(x, y, zp - LO["lid"]["t"] - 0.5, zp + 4.5, "lid") or not axis_clear(x, y, zp + 0.2, zp + 4.5, "pod"):
        fails.append(f"pod screw line blocked at ({tx}, {ty})")
    if not axis_clear(x, y, zp + pd["tab_h"] - 4.5, zp + pd["H"] + LO["cover"]["t"] + 0.5, "pod_cover"):
        fails.append(f"cover screw line blocked at ({tx}, {ty})")

print(f"checked {len(comps)} components against {len(solids)} printed parts ({n_checked} pairs) and all screw lines")
print("\n".join(fails) if fails else "ok   no collisions, all screws line up")
sys.exit(1 if fails else 0)
