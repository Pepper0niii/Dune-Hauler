"""Hub plates for print design v4 (hub_plate_flat: plain flat plate; breadboard_plate: with pockets): takes the place of the 9 x 7 cm hub perfboard (team 2026-12-08).

    python electronics-stack/cad/build_bbplate_v4.py      # writes cad/out_bbplate/breadboard_plate.stl / .step / report

Same outline (90 x 70), same thickness (1.6) and 4 corner holes as the perfboard, so it drops onto the base's 4 corner
pads and the same 3 clamp dogs hold it. On top: one pocket for two mini breadboards side by side (the ESP32 can
straddle the joint), a pocket for the MPU-6050, and zip-tie slot pairs for the 5 V lead and the ribbons. Nothing is
raised where a clamp dog presses. Every number comes from dimensions.yaml through tools/layout_v4.py.
STL is in print orientation (flat, rims up); STEP is in the assembled position (tray frame).
"""
import json, pathlib, sys
import cadquery as cq

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from layout_v4 import build  # noqa: E402

LO = build()
D = LO["D"]
P = D["parts"]
V = D["v4"]["breadboard_plate"]
val = lambda e: e["value"] if isinstance(e, dict) and "value" in e else e
hub = LO["hub"]
OUT = HERE / "out_bbplate"
OUT.mkdir(exist_ok=True)

BL, BW, BH = val(P["opto_board"]["length"]), val(P["opto_board"]["width"]), val(P["opto_board"]["height"])
MPU_L, MPU_W = val(P["mpu6050"]["length"]), val(P["mpu6050"]["width"])
T = val(V["plate"])
C = val(V["clearance"])
RW, RH = val(V["rim"])
HOLE_D, HOLE_IN = val(V["corner_hole"])
KEEP = val(V["dog_keepout"])
SW, SL, SG = val(V["tie_slot"])
NIB = 1.0                      # locating nib between the two breadboards (also the gap between them)

x0, x1, y0, y1, z0 = hub["x0"], hub["x1"], hub["y0"], hub["y1"], hub["z0"]
z1 = z0 + T


def box(ax, bx, ay, by, az, bz):
    return cq.Workplane("XY").box(bx - ax, by - ay, bz - az, centered=False).translate((ax, ay, az))


def cyl(x, y, za, h, d):
    return cq.Workplane("XY").circle(d / 2).extrude(h).translate((x, y, za))


def frame(ix0, ix1, iy0, iy1):
    """A rim RW wide and RH tall around the inner rectangle (inner corners square, outer corners round)."""
    outer = (cq.Workplane("XY").rect(ix1 - ix0 + 2 * RW, iy1 - iy0 + 2 * RW).extrude(RH).edges("|Z").fillet(RW)
             .translate(((ix0 + ix1) / 2, (iy0 + iy1) / 2, z1)))
    return outer.cut(box(ix0, ix1, iy0, iy1, z1 - 0.1, z1 + RH + 0.1))


# ---------------------------------------------------------------- where things go
# breadboards: long side across the car (y), the two side by side along the car (x); the frame stays clear of the
# corner holes at the rear and of the front clamp dog
bx0 = x0 + HOLE_IN + HOLE_D / 2 + 1.0 + RW           # inner pocket, rear edge
bxw = 2 * (BW + C) + NIB
bx1 = bx0 + bxw
by0 = y0 + 1.0 + RW                                   # right-hand edge of the plate (USB of the ESP32 faces this way)
by1 = by0 + BL + C
# MPU-6050 between the two left-edge dogs, sharing the breadboard frame's left wall
mx0 = -46.0
mx1 = mx0 + MPU_L + C
my0 = by1 + RW
my1 = my0 + MPU_W + C

dogs = []
for (cx_, cy_) in hub["clamps"]:
    if cy_ > y1:
        dogs.append((cx_ - 4.5, cx_ + 4.5, cy_ - 1.5 - 6.0, cy_ - 1.5 + 6.0))
    else:
        dogs.append((cx_ - 1.5 - 6.0, cx_ - 1.5 + 6.0, cy_ - 0.5 - 4.0, cy_ - 0.5 + 4.0))

raised = {
    "breadboard frame": (bx0 - RW, bx1 + RW, by0 - RW, by1 + RW),
    "MPU frame": (mx0 - RW, mx1 + RW, my0 - RW, my1 + RW),
}
corner_holes = [(x0 + HOLE_IN, y0 + HOLE_IN), (x1 - HOLE_IN, y0 + HOLE_IN), (x0 + HOLE_IN, y1 - HOLE_IN), (x1 - HOLE_IN, y1 - HOLE_IN)]
# zip-tie slot pairs: (centre x, centre y, slot long axis)
ties = {
    "5 V lead (where the base's power groove ends)": (4.0, -2.0, "x"),
    "ribbons to the PCA9685 and the remote dock, 1": (bx1 + RW + 4.5, -45.0, "y"),
    "ribbons to the PCA9685 and the remote dock, 2": (bx1 + RW + 4.5, -25.0, "y"),
}


def check():
    rep = []
    ok = True
    for name, (ax, bx_, ay, by_) in raised.items():
        inside = ax >= x0 and bx_ <= x1 and ay >= y0 and by_ <= y1
        rep.append(("ok  " if inside else "FAIL") + f" {name} inside the plate")
        ok &= inside
        for i, (dx0, dx1, dy0, dy1) in enumerate(dogs):
            gap_x = max(dx0 - bx_, ax - dx1)
            gap_y = max(dy0 - by_, ay - dy1)
            gap = max(gap_x, gap_y)
            good = gap >= KEEP
            rep.append(("ok  " if good else "FAIL") + f" {name} is {gap:.1f} mm from clamp dog {i + 1} (need {KEEP})")
            ok &= good
        for (hx, hy) in corner_holes:
            clear = (hx + HOLE_D / 2 < ax or hx - HOLE_D / 2 > bx_ or hy + HOLE_D / 2 < ay or hy - HOLE_D / 2 > by_)
            rep.append(("ok  " if clear else "FAIL") + f" {name} clear of the corner hole at ({hx:.1f}, {hy:.1f})")
            ok &= clear
    for name, (cx_, cy_, ax_) in ties.items():
        sx, sy = (SL, SW) if ax_ == "x" else (SW, SL)
        for k in (-1, 1):
            px, py = (cx_, cy_ + k * SG / 2) if ax_ == "x" else (cx_ + k * SG / 2, cy_)
            inside = x0 + 2 < px - sx / 2 and px + sx / 2 < x1 - 2 and y0 + 2 < py - sy / 2 and py + sy / 2 < y1 - 2
            free = all(not (rx0 < px < rx1 and ry0 < py < ry1) for rx0, rx1, ry0, ry1 in raised.values())
            rep.append(("ok  " if inside and free else "FAIL") + f" tie slot for {name}")
            ok &= inside and free
    for p in hub["pads"]:
        rep.append(f"info corner pad {p['x0']:.1f}..{p['x1']:.1f} x {p['y0']:.1f}..{p['y1']:.1f} under a plain corner")
    return ok, rep


def make():
    plate = (cq.Workplane("XY").rect(x1 - x0, y1 - y0).extrude(T).edges("|Z").fillet(1.0)
             .translate(((x0 + x1) / 2, (y0 + y1) / 2, z0)))
    plate = plate.union(frame(bx0, bx1, by0, by1)).union(frame(mx0, mx1, my0, my1))
    jx = (bx0 + bx1) / 2
    for yy in (by0, by1 - 1.2):                       # nibs on both long walls mark the joint
        plate = plate.union(box(jx - NIB / 2, jx + NIB / 2, yy, yy + 1.2, z1, z1 + RH))
    for (hx, hy) in corner_holes:
        plate = plate.cut(cyl(hx, hy, z0 - 0.1, T + 0.2, HOLE_D))
    for (cx_, cy_, ax_) in ties.values():
        for k in (-1, 1):
            if ax_ == "x":
                s = cq.Workplane("XY").slot2D(SL, SW, 0).extrude(T + 0.2).translate((cx_, cy_ + k * SG / 2, z0 - 0.1))
            else:
                s = cq.Workplane("XY").slot2D(SL, SW, 90).extrude(T + 0.2).translate((cx_ + k * SG / 2, cy_, z0 - 0.1))
            plate = plate.cut(s)
    # finger notch in the MPU rim so the module lifts out
    plate = plate.cut(box((mx0 + mx1) / 2 - 3, (mx0 + mx1) / 2 + 3, my1 - 0.1, my1 + RW + 0.1, z1 + 1.2, z1 + RH + 0.1))
    return plate


def make_flat():
    """team 2026-12-08: just a flat plate, the perfboard's outline and thickness, 4 corner holes, nothing else."""
    plate = (cq.Workplane("XY").rect(x1 - x0, y1 - y0).extrude(T).edges("|Z").fillet(1.0)
             .translate(((x0 + x1) / 2, (y0 + y1) / 2, z0)))
    for (hx, hy) in corner_holes:
        plate = plate.cut(cyl(hx, hy, z0 - 0.1, T + 0.2, HOLE_D))
    return plate


if __name__ == "__main__":
    flat = make_flat()
    cq.exporters.export(flat, str(OUT / "hub_plate_flat.step"))
    cq.exporters.export(flat.translate((0, 0, -z0)), str(OUT / "hub_plate_flat.stl"), tolerance=0.02, angularTolerance=0.1)
    ok, rep = check()
    print("\n".join(rep))
    if not ok:
        sys.exit("layout check failed")
    part = make()
    cq.exporters.export(part, str(OUT / "breadboard_plate.step"))
    flat = part.translate((0, 0, -z0))
    cq.exporters.export(flat, str(OUT / "breadboard_plate.stl"), tolerance=0.02, angularTolerance=0.1)
    bb = part.val().BoundingBox()
    report = dict(part="breadboard_plate", volume_mm3=round(part.val().Volume(), 1), solids=len(part.solids().vals()),
                  bbox=[round(v, 2) for v in (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)],
                  breadboard_pocket=dict(x=[round(bx0, 2), round(bx1, 2)], y=[round(by0, 2), round(by1, 2)], each=[round(BW + C, 2), round(BL + C, 2)], nib_gap=NIB),
                  mpu_pocket=dict(x=[round(mx0, 2), round(mx1, 2)], y=[round(my0, 2), round(my1, 2)]),
                  top_of_breadboards_z=round(z1 + BH, 2), checks=rep)
    (OUT / "build_report.json").write_text(json.dumps(report, indent=1))
    print("wrote", OUT, report["volume_mm3"], "mm3", report["solids"], "solid(s)")
