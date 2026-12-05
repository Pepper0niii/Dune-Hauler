"""Build the printable parts of the Dune Hauler electronics stack (design v2) with CadQuery.

    python electronics-stack/cad/build_parts.py            # writes cad/out/*.step and *.stl

Every number comes from tools/layout.py, which reads dimensions.yaml. Each STL is saved in its print orientation
(flat face on the bed, no supports needed); each STEP is saved in its assembled position, so the STEPs open together
in SolidWorks as an assembly.
"""
import json, math, pathlib, sys
import cadquery as cq

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from layout_v1_print import build, load  # noqa: E402

LO = build()
F, CLAMP = LO["fits"], LO["clamp"]
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
HEX_R = 3.4          # vent hexagon, corner radius
TAB_HEX = 6.0        # corner tab hexagon, corner radius (10.4 mm across flats)


# ------------------------------------------------------------------ helpers
def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl(x, y, z0, h, d):
    return cq.Workplane("XY").circle(d / 2).extrude(h).translate((x, y, z0))


def hexprism(x, y, z0, h, r, ang=30):
    return cq.Workplane("XY").polygon(6, 2 * r).extrude(h).rotate((0, 0, 0), (0, 0, 1), ang).translate((x, y, z0))


def rbox(L, W, z0, z1, r):
    return cq.Workplane("XY").rect(L, W).extrude(z1 - z0).edges("|Z").fillet(r).translate((0, 0, z0))


def union_all(shapes):
    out = None
    for s in shapes:
        out = s if out is None else out.union(s)
    return out


def wall_cutter(wall, L, W, T, u, v, w, h, kind):
    """A prism that cuts a hole of size w x h, centred at (u, v), through the given wall."""
    depth = T + 2.0
    if kind == "round":
        prof = cq.Workplane("YZ").circle(w / 2)
    elif kind == "rrect":
        prof = cq.Workplane("YZ").rect(w, h).extrude(1).edges("|X").fillet(min(w, h) / 2 - 0.01).faces("<X").wires().toPending()
    else:
        prof = cq.Workplane("YZ").rect(w, h)
    solid = prof.extrude(depth) if kind != "rrect" else prof.extrude(depth)
    solid = solid.translate((-depth / 2, 0, 0))          # centred on x = 0, axis along x
    if wall in ("front", "rear"):
        x = L / 2 - T / 2 if wall == "front" else -L / 2 + T / 2
        return solid.translate((x, u, v))
    solid = solid.rotate((0, 0, 0), (0, 0, 1), 90)       # axis along y; local +y -> -x, so mirror u
    y = W / 2 - T / 2 if wall == "left" else -W / 2 + T / 2
    return solid.translate((u, y, v))


def vent_cutters(wall, L, W, T, u0, u1, v0, v1):
    """Flat-top hexagons on a wall zone: a 3.4 mm bridge on top and 60-degree upper sides, both print without supports."""
    r = HEX_R
    dx, dz = r * math.sqrt(3) + 1.6, 1.5 * r + 1.4
    out, row, z = [], 0, v0 + r
    while z <= v1 - r + 1e-6:
        x = u0 + r * math.sqrt(3) / 2 + (dx / 2 if row % 2 else 0)
        while x <= u1 - r * math.sqrt(3) / 2 + 1e-6:
            hp = cq.Workplane("YZ").polygon(6, 2 * r).extrude(T + 2).translate((-(T + 2) / 2, 0, 0))   # flat top: 3.4 mm bridge, 60-degree sides
            if wall in ("front", "rear"):
                xw = L / 2 - T / 2 if wall == "front" else -L / 2 + T / 2
                out.append(hp.translate((xw, x, z)))
            else:
                yw = W / 2 - T / 2 if wall == "left" else -W / 2 + T / 2
                out.append(hp.rotate((0, 0, 0), (0, 0, 1), 90).translate((x, yw, z)))
            x += dx
        z += dz
        row += 1
    return out


def plate_vents(x0, x1, y0, y1, z0, h):
    r = HEX_R
    dx, dy = r * math.sqrt(3) + 1.8, 1.5 * r + 1.6
    out, row, y = [], 0, y0 + r
    while y <= y1 - r + 1e-6:
        x = x0 + r + (dx / 2 if row % 2 else 0)
        while x <= x1 - r + 1e-6:
            out.append(hexprism(x, y, z0, h, r, ang=0))
            x += dx
        y += dy
        row += 1
    return out


def hole_for(kind, x, y, top, post_h):
    """Cutter for a post or tab hole that opens at z = top and goes down."""
    if kind == "insert_m3":
        d, depth = F["insert_hole"], F["insert_depth"]
    elif kind == "insert_m25":
        d, depth = F["insert_m25_hole"], F["insert_depth"]
    elif kind == "pilot_m25":
        d, depth = F["m25_pilot"], 6.0
    elif kind == "pilot_m2":
        d, depth = F["m2_pilot"], 8.0
    else:
        raise ValueError(kind)
    depth = min(depth, top - 0.8)            # never through the floor
    return cyl(x, y, top - depth, depth + 0.01, d)


# ------------------------------------------------------------------ boxes (main box and pod share this)
def tray(b, holder_chamfer=True):
    L, W, H, T = b["L"], b["W"], b["H"], b["T"]
    shell = rbox(L, W, 0, H, 3.0).cut(rbox(L - 2 * T, W - 2 * T, T, H + 1, 1.0))
    # corner tabs: hexagon columns outside the walls, joined by a web; M3 insert at the bottom and at the top
    for tx, ty in b["tabs"]:
        wy0, wy1 = sorted((math.copysign(W / 2 - 0.05, ty), ty))
        shell = shell.union(hexprism(tx, ty, 0, b["tab_h"], TAB_HEX)).union(box(tx - 4.5, tx + 4.5, wy0, wy1, 0, b["tab_h"]))
    shell = shell.cut(box(-L / 2 - 1, L / 2 + 1, -W / 2, W / 2, H, H + 10))     # tabs rise above the rim only outside it (the lid sits there)
    for tx, ty in b["tabs"]:
        shell = shell.cut(cyl(tx, ty, -0.01, F["insert_depth"], F["insert_hole"]))
        shell = shell.cut(cyl(tx, ty, b["tab_h"] - F["insert_depth"], F["insert_depth"] + 0.01, F["insert_hole"]))
    # header holder (frame behind the wall pocket) with a 45-degree chamfer under it
    for f in b["feats"]:
        if f["kind"] == "header_holder":
            pw, ph = F["header_pocket"]
            xi = -L / 2 + T
            bottom = f.get("bottom", True)
            zlo = f["v"] - ph / 2 - (1.2 if bottom else 0.0)
            fr = box(xi - 0.1, xi + f["depth"], f["u"] - pw / 2 - 1.2, f["u"] + pw / 2 + 1.2, zlo, min(f["v"] + ph / 2 + 1.2, H))
            if holder_chamfer and bottom:
                wedge = (cq.Workplane("XZ").polyline([(xi - 0.1, f["v"] - ph / 2 - 1.2), (xi + f["depth"], f["v"] - ph / 2 - 1.2),
                                                      (xi - 0.1, f["v"] - ph / 2 - 1.2 - f["depth"] - 0.1)]).close()
                         .extrude(-(pw + 2.4)).translate((0, f["u"] - pw / 2 - 1.2, 0)))
                fr = fr.union(wedge)
            fr = fr.cut(box(xi - 1, xi + f["depth"] + 1, f["u"] - pw / 2, f["u"] + pw / 2, f["v"] - ph / 2, f["v"] + ph / 2))
            shell = shell.union(fr)
        elif f["kind"] == "cradle":
            t, h = f["t"], f["h"]
            mx = (f["x0"] + f["x1"]) / 2
            walls = [box(f["x0"], f["x0"] + t, f["y0"], f["y1"], T - 0.1, T + h),
                     box(f["x1"] - t, f["x1"], f["y0"], f["y1"], T - 0.1, T + h),
                     box(f["x0"], f["x1"], f["y0"], f["y0"] + t, T - 0.1, T + h),
                     box(f["x0"], f["x1"], f["y1"] - t, f["y1"], T - 0.1, T + h)]
            cr = union_all(walls).cut(box(f["x1"] - t - 1, f["x1"] + 1, (f["y0"] + f["y1"]) / 2 - 7, (f["y0"] + f["y1"]) / 2 + 7, T, T + h + 1))  # lead notch
            shell = shell.union(cr)
        elif f["kind"] == "pocket_rim":
            t, h = f["t"], f["h"]
            rim = box(f["x0"] - t, f["x1"] + t, f["y0"] - t, f["y1"] + t, T - 0.1, T + h).cut(box(f["x0"], f["x1"], f["y0"], f["y1"], T - 1, T + h + 1))
            shell = shell.union(rim)
    # posts
    for q in b["posts"]:
        shell = shell.union(cyl(q["x"], q["y"], q["z0"] - 0.1, q["h"] + 0.1, q["od"]))
    for q in b["posts"]:
        shell = shell.cut(hole_for(q["hole"], q["x"], q["y"], q["z0"] + q["h"], q["h"]))
    # wall holes and vents
    cut = [wall_cutter(h["wall"], L, W, T, h["u"], h["v"], h["w"], h["h"], h["kind"]) for h in b["holes"]]
    for v in b["vents"]:
        cut += vent_cutters(v["wall"], L, W, T, v["u0"], v["u1"], v["v0"], v["v1"])
    for c in cut:
        shell = shell.cut(c)
    nm = b.get("name")
    if nm:   # engraved name on the outside of a side wall (reads from outside, prints cleanly on an upright wall)
        try:
            t = (cq.Workplane("XY").text(nm["text"], nm["size"], 1.0, kind="bold", halign="center", valign="center")
                 .rotate((0, 0, 0), (1, 0, 0), 90).rotate((0, 0, 0), (0, 0, 1), 180))
            shell = shell.cut(t.translate((0, W / 2 - nm["depth"], nm["v"])))
        except Exception as e:
            print("name skipped:", e)
    return shell


def plate_part(b, t, ear_t, lip, extra_cut=(), extra_add=(), lip_gaps=()):
    """Lid / cover in its assembled frame: z = 0 on the box rim, plate up to t, lip below."""
    L, W, T = b["L"], b["W"], b["T"]
    p = rbox(L, W, 0, t, 3.0)
    drop = t - ear_t
    for tx, ty in b["tabs"]:
        wy0, wy1 = sorted((math.copysign(W / 2 - 1.0, ty), ty))
        p = p.union(hexprism(tx, ty, drop, ear_t, TAB_HEX)).union(box(tx - 4.5, tx + 4.5, wy0, wy1, drop, t))
        p = p.cut(cyl(tx, ty, -1, t + 2, F["m3_clear"]))
    g, lt, lh = lip["gap"], lip["t"], lip["h"]
    ring = rbox(L - 2 * T - 2 * g, W - 2 * T - 2 * g, -lh, 0.01, 1.0).cut(rbox(L - 2 * T - 2 * g - 2 * lt, W - 2 * T - 2 * g - 2 * lt, -lh - 1, 1, 0.5))
    for gx0, gx1, gy0, gy1 in lip_gaps:
        ring = ring.cut(box(gx0, gx1, gy0, gy1, -lh - 1, 1))
    p = p.union(ring)
    for a in extra_add:
        p = p.union(a)
    for c in extra_cut:
        p = p.cut(c)
    return p


def main_box():
    return tray(LO["main"])


def pod():
    return tray(LO["pod"])


def lid():
    m, ld = LO["main"], LO["lid"]
    t = ld["t"]
    w = ld["win"]
    cw = ld["ctl_win"]
    cuts = [box(w["x0"], w["x1"] + 3.0, w["y0"], w["y1"], -5, t + 1),                     # servo window
            box(cw["x0"], cw["x1"], cw["y0"], cw["y1"], -5, t + 1)]                       # control-header window
    for sx, sy in ld["pod_screws"]:                                                          # pod screws from below, heads recessed
        cuts.append(cyl(sx, sy, -5, t + 6, F["m3_clear"]))
        cuts.append(cyl(sx, sy, -5, 5 + (t - CLAMP), F["head_m3"][0]))
    v = ld["vents"]
    cuts += plate_vents(v["x0"], v["x1"], v["y0"], v["y1"], -1, t + 2)
    adds = [box(r["x"] - r["t"] / 2, r["x"] + r["t"] / 2, r["y0"], r["y1"], -r["depth"], 0.01) for r in ld["ribs"]]
    pw = F["header_pocket"][0]
    hdr = [f for f in m["feats"] if f["kind"] == "header_holder"][0]
    gaps = [(min(w["x0"], cw["x0"]) - 1, m["L"] / 2, min(w["y0"], cw["y0"]) - 1, w["y1"] + 1),
            (-m["L"] / 2, -m["L"] / 2 + m["T"] + hdr["depth"] + 1.5, hdr["u"] - pw / 2 - 2.5, hdr["u"] + pw / 2 + 2.5)]
    return plate_part(m, t, ld["ear_t"], dict(gap=ld["lip_gap"], t=ld["lip_t"], h=ld["lip_h"]), cuts, adds, gaps)


def pod_cover():
    p, c = LO["pod"], LO["cover"]
    t = c["t"]
    v = c["vents"]
    cuts = plate_vents(v["x0"], v["x1"], v["y0"], v["y1"], -1, t + 2)
    pw = F["header_pocket"][0]
    hdr = [f for f in p["feats"] if f["kind"] == "header_holder"][0]
    gaps = [(-p["L"] / 2, -p["L"] / 2 + p["T"] + hdr["depth"] + 1.5, hdr["u"] - pw / 2 - 2.5, hdr["u"] + pw / 2 + 2.5)]
    part = plate_part(p, t, c["ear_t"], dict(gap=c["lip_gap"], t=c["lip_t"], h=c["lip_h"]), cuts, (), gaps)
    return part


def base():
    ba, m = LO["base"], LO["main"]
    u, pt = ba["under"], ba["plate"]
    p = rbox(ba["L"], ba["W"], u, u + pt, ba["r"])
    r0, r1 = ba["rail_y"]
    for s in (1, -1):
        y0, y1 = sorted((s * r0, s * r1))
        rail = box(-ba["L"] / 2 + 4, ba["L"] / 2 - 4, y0, y1, 0, u + 0.1)
        rail = rail.cut(box(-ba["L"] / 2 + 6.4, ba["L"] / 2 - 6.4, y0 + 2.0, y1 - 2.0, -1, u - 2.0))   # hollow, open at the foot
        p = p.union(rail)
    cr = box(ba["cross"]["x0"], ba["cross"]["x1"], -r0, r0, 0, u + 0.1)
    p = p.union(cr.cut(box(ba["cross"]["x0"] + 2, ba["cross"]["x1"] - 2, -r0 + 2, r0 - 2, -1, u - 2.0)))
    for tx, ty in ba["screws"]:
        p = p.cut(cyl(tx, ty, u - 1, pt + 2, F["m3_clear"]))
        p = p.cut(cyl(tx, ty, u - 1, 1 + pt - CLAMP, F["head_m3"][0]))
    for tx in ba["tie_x"]:
        for s in (1, -1):
            p = p.cut(box(tx - 3.0, tx + 3.0, s * ba["tie_y"] - 1.3, s * ba["tie_y"] + 1.3, u - 1, u + pt + 1))
    for c in plate_vents(-m["L"] / 2 + 26, m["L"] / 2 - 10, -r0 + 3, r0 - 3, u - 1, pt + 2):
        p = p.cut(c)
    return p


def coupon():
    """PETG fit test: inserts, screw holes, header pockets, a wall vent, and the remote PCB hole check."""
    p = box(0, 86, 0, 52, 0, 3)
    adds, cuts = [], []
    # M3 insert bosses 4.7 / 4.9 / 5.1 and M2.5 insert bosses 3.7 / 3.9 / 4.1
    for i, d in enumerate((F["insert_hole"] - 0.2, F["insert_hole"], F["insert_hole"] + 0.2)):
        adds.append(cyl(8 + i * 13, 9, 0, 8, 10)); cuts.append(cyl(8 + i * 13, 9, 8 - F["insert_depth"], 6, d))
    for i, d in enumerate((F["insert_m25_hole"] - 0.2, F["insert_m25_hole"], F["insert_m25_hole"] + 0.2)):
        adds.append(cyl(8 + i * 13, 23, 0, 8, 8)); cuts.append(cyl(8 + i * 13, 23, 8 - F["insert_depth"], 6, d))
    # pilots: M2.5 and M2, as posts; M3 clearance with the 1.6 mm clamp counterbore
    adds.append(cyl(8, 37, 0, 8, 5.0)); cuts.append(cyl(8, 37, 2, 7, F["m25_pilot"]))
    adds.append(cyl(21, 37, 0, 10, 5.5)); cuts.append(cyl(21, 37, 2, 9, F["m2_pilot"]))
    cuts.append(cyl(34, 37, -1, 5, F["m3_clear"])); cuts.append(cyl(34, 37, CLAMP, 5, F["head_m3"][0]))
    # header pockets 2.65 / 2.75 / 2.85 in an upright wall, plus one pointy-top vent
    wall = box(44, 84, 2, 4.4, 0, 22)
    adds.append(wall)
    pw, ph = F["header_pocket"]
    for i, h in enumerate((ph - 0.1, ph, ph + 0.1)):
        cuts.append(box(46, 46 + pw, 1, 6, 4 + i * 5 - h / 2, 4 + i * 5 + h / 2))
    hp = cq.Workplane("XZ").polygon(6, 2 * HEX_R).extrude(-6)
    cuts.append(hp.translate((76, 0, 12)))
    # remote PCB check: two 2.0 mm pins at the measured hole positions (board x across, y along)
    (ax, ay), (bx, by) = load()["parts"]["remote_pcb"]["holes"]
    ox, oy = 52, 12
    adds.append(cyl(ox + ay, oy + ax, 0, 3 + 4, 4.5)); adds.append(cyl(ox + by, oy + bx, 0, 3 + 4, 4.5))
    adds.append(cyl(ox + ay, oy + ax, 7, 3, 2.0)); adds.append(cyl(ox + by, oy + bx, 7, 3, 2.0))
    for a in adds:
        p = p.union(a)
    for c in cuts:
        p = p.cut(c)
    try:
        lab = cq.Workplane("XY").text("PETG FIT", 5, 0.6, halign="left", valign="bottom").translate((2, 46, 3))
        p = p.union(lab)
    except Exception:
        pass
    return p


# ------------------------------------------------------------------ positions and export
def assembled():
    """Each part placed in the car frame (deck surface z = 0, box centre over the deck centre)."""
    ba, m, pd = LO["base"], LO["main"], LO["pod"]
    zb = ba["top"]
    zl = zb + m["H"]
    zp = zl + LO["lid"]["t"]
    zc = zp + pd["H"]
    sx = LO["stack_x"]
    return {
        "base": (base(), (sx, 0, 0)),
        "main_box": (main_box(), (sx, 0, zb)),
        "lid": (lid(), (sx, 0, zl)),
        "pod": (pod(), (sx + LO["pod_x"], LO["pod_y"], zp)),
        "pod_cover": (pod_cover(), (sx + LO["pod_x"], LO["pod_y"], zc)),
    }


PRINT_FLIP = {"lid": True, "pod_cover": True, "base": True}     # printed upside down: the top face on the bed


def to_print(name, wp):
    bb = wp.val().BoundingBox()
    if PRINT_FLIP.get(name):
        wp = wp.rotate((0, 0, 0), (1, 0, 0), 180)
        bb = wp.val().BoundingBox()
    return wp.translate((-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2, -bb.zmin))


if __name__ == "__main__":
    only = sys.argv[1:]
    parts = assembled()
    report = {}
    for name, (wp, pos) in parts.items():
        if only and name not in only:
            continue
        cq.exporters.export(wp.translate(pos), str(OUT / f"{name}.step"))
        (OUT / "preview").mkdir(exist_ok=True)
        cq.exporters.export(wp.translate(pos), str(OUT / "preview" / f"{name}.stl"), tolerance=0.06, angularTolerance=0.3)
        pr = to_print(name, wp)
        cq.exporters.export(pr, str(OUT / f"{name}.stl"), tolerance=0.02, angularTolerance=0.15)
        bb = pr.val().BoundingBox()
        report[name] = dict(size=[round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1)], volume_cm3=round(pr.val().Volume() / 1000, 1))
        print(name, report[name], flush=True)
    if not only or "coupon" in only:
        c = coupon()
        cq.exporters.export(c, str(OUT / "petg_fit_coupon.step"))
        cq.exporters.export(c, str(OUT / "petg_fit_coupon.stl"), tolerance=0.02, angularTolerance=0.15)
        bb = c.val().BoundingBox()
        report["petg_fit_coupon"] = dict(size=[round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1)], volume_cm3=round(c.val().Volume() / 1000, 1))
        print("petg_fit_coupon", report["petg_fit_coupon"])
    (OUT / "build_report.json").write_text(json.dumps(report, indent=1))
