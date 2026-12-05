"""Box sizes, part positions and every mount for the final electronics box (print design v2), from dimensions.yaml.

    python electronics-stack/tools/layout.py           # JSON
    python electronics-stack/tools/layout.py --check   # gaps and overlaps

Final plan (2026-12-03/05): one clear box, two levels.
  Floor: the hub perfboard (9 x 7 cm) at the rear, sitting on four corner ledges and held by two edge clamps (so the
         board's own holes don't matter); the PCA9685 at the front on four posts; a wiring channel along the left wall;
         the battery lead comes in low through the left wall.
  Shelf: a honeycomb plate on four columns over the hub, carrying the buck on a swappable plate, the fuse holder,
         two lever splitters, the remote on a click-in carrier, and the 1 x 6 remote dock.
  Lid:   honeycomb top with a skirt (the "spacer frame"), servo window over the PCA9685, screwed to the box tabs.
Every screw is 4 mm long: each one clamps 1.6 mm of plastic and threads into a heat-set insert.

Frames. Box: x = 0 at the box centre, + toward the arm (front); y = 0 on the centre line, + to the car's left;
z = 0 at the outside of the floor. A wall hole is dict(wall, u, v, w, h, kind): u along the wall (x on the side walls,
y on the front/rear walls), v = height of its centre from the outside of the floor.
(The v1 print layout is kept in layout_v1_print.py, the v1 concept in layout_v1_concept.py.)
"""
import json, math, pathlib, sys
import yaml

HERE = pathlib.Path(__file__).resolve().parent.parent


def load():
    raw = yaml.safe_load((HERE / "dimensions.yaml").read_text())
    def strip(n):
        if isinstance(n, dict):
            if "value" in n and "status" in n:
                return n["value"]
            return {k: strip(x) for k, x in n.items()}
        return n
    return strip(raw)


def build(D=None):
    D = D or load()
    P, F, car = D["parts"], D["fits"], D["car"]
    esp, pca, buck, mpu, rem = (P[k] for k in ("esp32", "pca9685", "buck", "mpu6050", "remote_pcb"))
    clamp = D["hardware"]["clamp"]

    T = D["clearances"]["wall"]     # walls and floor (2.0 mm: 5 perimeters of 0.4 mm)
    L, W = 132.0, car["deck"]["width"]
    H = 53.0                        # wall height
    lid_top, lid_skirt = 2.4, 6.0   # lid plate and skirt (the skirt is the "spacer frame": reprint it taller if needed)
    inner = dict(x0=-L / 2 + T, x1=L / 2 - T, y0=-W / 2 + T, y1=W / 2 - T)

    # ---------------- floor: hub, PCA9685, channel
    hub = dict(l=90.0, w=70.0, t=1.6, z=T + 6.0)          # board underside 6 mm above the floor
    hub["x0"] = inner["x0"] + 2.5
    hub["y0"] = inner["y0"] + 6.0                          # room for the right-hand clamp and the front-right column
    hub["x1"], hub["y1"] = hub["x0"] + hub["l"], hub["y0"] + hub["w"]
    hub["cx"], hub["cy"] = (hub["x0"] + hub["x1"]) / 2, (hub["y0"] + hub["y1"]) / 2
    channel = inner["y1"] - hub["y1"]
    anchors_x = (-47.0, -5.0, 22.0)                       # wire tie anchors on the channel floor
    pca_box = dict(l=pca["width"], w=pca["length"], z=T + 6.0)          # turned: 25.4 along x, 62.2 along y
    pca_box["x1"] = inner["x1"] - 2.5
    pca_box["x0"] = pca_box["x1"] - pca_box["l"]
    pca_box["cx"] = (pca_box["x0"] + pca_box["x1"]) / 2
    pca_box["cy"] = (inner["y0"] + 6.0 + pca["length"] / 2)            # keeps 6 mm at the right wall for the column
    pca_box["y0"], pca_box["y1"] = pca_box["cy"] - pca["length"] / 2, pca_box["cy"] + pca["length"] / 2
    # PCA holes: board frame x along its length from the end with the control header, y across
    pca_holes = [(pca_box["cx"] + hy, pca_box["y0"] + hx) for hx, hy in pca["holes"]]

    # hub holders: corner ledges (L-shaped, 6 mm high) and two edge clamps (post + M3 washer over the board edge)
    ledge = []
    for sx, sy in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        ledge.append(dict(x=hub["cx"] + sx * hub["l"] / 2, y=hub["cy"] + sy * hub["w"] / 2, sx=sx, sy=sy))
    clamps = [dict(x=hub["x0"] + 30.0, y=hub["y0"] - 3.5, d=6.0), dict(x=hub["x1"] - 30.0, y=hub["y1"] + 3.5, d=6.0)]

    # ---------------- shelf
    sh = dict(z=37.0, t=2.4)
    sh["x0"], sh["x1"] = inner["x0"] + 0.4, hub["x1"] + 7.0
    sh["y0"], sh["y1"] = inner["y0"] + 0.4, hub["y1"] + 1.0        # stops at the channel so wires can rise beside it
    sh["top"] = sh["z"] + sh["t"]
    # supports: two corbels on the rear wall (no floor contact, clear of the hub) and two columns from the floor in front of the hub
    cols = [dict(x=inner["x0"] + 3.0, y=inner["y0"] + 3.5, kind="corbel"), dict(x=inner["x0"] + 3.0, y=sh["y1"] - 7.0, kind="corbel"),
            dict(x=hub["x1"] + 3.6, y=inner["y0"] + 3.0, kind="column", d=6.0), dict(x=hub["x1"] + 3.6, y=sh["y1"] - 4.0, kind="column", d=6.0)]
    # remote carrier: remote along x, its K3 end at the rear; board x (across) runs from the +y edge toward -y, so the LED and
    # slide-switch overhangs (off the board's x = 0 edge) point to +y, over the gap between the pocket and the buck bay
    rem_c = dict(l=rem["length"] + 6, w=rem["width"] + 4, t=2.4, post_h=4.0)
    rem_c["cx"] = sh["x0"] + 3.6 + rem_c["l"] / 2
    rem_c["cy"] = sh["y0"] + 9.0 + rem_c["w"] / 2          # clears the rear-right shelf screw
    rem_c["pcb_x0"] = rem_c["cx"] - rem["length"] / 2
    rem_c["pcb_yedge"] = rem_c["cy"] + rem["width"] / 2                # board x = 0 edge
    rem_c["holes"] = [(rem_c["pcb_x0"] + b, rem_c["pcb_yedge"] - a) for a, b in rem["holes"]]
    dock = dict(x=sh["x1"] - 7.0, y=rem_c["cy"])            # housing lies flat along x on a tongue past the shelf edge; the remote plug pushes in from the rear
    bay = dict(l=60.0, w=29.0)
    bay["x0"], bay["y1"] = sh["x0"] + 4.0, sh["y1"] - 2.0
    bay["x1"], bay["y0"] = bay["x0"] + bay["l"], bay["y1"] - bay["w"]
    bay["bosses"] = [(bay["x0"] + 5, (bay["y0"] + bay["y1"]) / 2), (bay["x1"] - 5, (bay["y0"] + bay["y1"]) / 2)]
    buck_xy = dict(cx=(bay["x0"] + bay["x1"]) / 2, cy=(bay["y0"] + bay["y1"]) / 2)
    fuse = dict(cx=-22.0, cy=(hub["y1"] + inner["y1"]) / 2, l=28.0, w=10.0)   # on the channel floor, first after the entry
    split = dict(cx=(bay["x1"] + sh["x1"]) / 2 - 1.0, cy=(bay["y0"] + bay["y1"]) / 2 - 1.0, l=30.0, w=18.0)

    # ---------------- walls: holes and vents
    usb = dict(y=hub["y0"] + 35.0 + 16.0, z=hub["z"] + hub["t"] + esp["female_header_height"] + esp["pcb"] + 1.6)
    holes = [dict(wall="rear", u=usb["y"], v=usb["z"], w=12.0, h=7.0, kind="rrect", what="USB-C"),
             dict(wall="left", u=-32.0, v=29.5, w=6.4, h=6.4, kind="round", what="box switch"),   # clear of the tab web at x = -54
             dict(wall="left", u=-40.0, v=T + 8.0, w=14.0, h=10.0, kind="rrect", what="battery lead")]
    vents = [dict(wall="left", u0=-26, u1=46, v0=H - 13, v1=H - 3), dict(wall="left", u0=-26, u1=46, v0=6, v1=24),
             dict(wall="right", u0=-50, u1=50, v0=H - 13, v1=H - 3),
             dict(wall="front", u0=-36, u1=36, v0=H - 13, v1=H - 3), dict(wall="front", u0=-36, u1=36, v0=6, v1=26),
             dict(wall="rear", u0=-38, u1=usb["y"] - 10, v0=H - 13, v1=H - 3)]
    name_plate = dict(wall="right", u=0.0, v=19.0, text="DUNE HAULER")
    name_plate2 = dict(wall="left", u=8.0, v=32.0, text="CCQ", size=10.0)      # in the plain band between the left-wall vents

    # ---------------- tabs, lid, base
    tabs = [(sx * (L / 2 - 12.0), sy * (W / 2 + 4.6)) for sx in (1, -1) for sy in (1, -1)]
    tab_r = 6.0                                    # hexagon corner radius (10.4 across flats)
    lid = dict(top=lid_top, skirt=lid_skirt, h=lid_top + lid_skirt,
               window=dict(x0=pca_box["x0"] - 1.0, x1=pca_box["x1"] + 1.0, y0=pca_box["y0"] + 1.0, y1=pca_box["y1"] - 1.0))
    bump, deck = car["bump_rect"], car["deck"]
    base = dict(under=bump["height"] + D["clearances"]["over_bump"], plate=3.0, L=L, W=W + 22.0)
    base["top"] = base["under"] + base["plate"]
    base["rail_y"] = [bump["width"] / 2 + 1.5, deck["width"] / 2 - 1.0]
    base["tie_x"] = [-L / 2 + 22.0, L / 2 - 22.0]
    base["lead_notch"] = dict(x=-40.0, y=W / 2 - 3.0, l=16.0, w=10.0)

    # ---------------- components for the fit check (axis-aligned boxes, box frame)
    hz = hub["z"] + hub["t"]
    comps = [
        ("hub board", hub["x0"], hub["x1"], hub["y0"], hub["y1"], hub["z"], hz),
        ("hub underside parts", hub["x0"] + 4, hub["x1"] - 4, hub["y0"] + 4, hub["y1"] - 4, hub["z"] - 2.5, hub["z"]),
        ("ESP32 + headers", hub["x0"] + 1.5, hub["x0"] + 1.5 + esp["length"], hub["y0"] + 51 - 15.5, hub["y0"] + 51 + 15.5, hz, hz + esp["female_header_height"] + esp["pcb"] + 3.5),
        ("USB plug body", inner["x0"] - 1.0, hub["x0"] + 6, usb["y"] - 4.5, usb["y"] + 4.5, usb["z"] - 1.7, usb["z"] + 1.7),
        ("MPU-6050", hub["x0"] + 55, hub["x0"] + 76, hub["y0"] + 32, hub["y0"] + 48, hz, hz + esp["female_header_height"] + 3.0),
        ("ports + Dupont plugs", hub["x1"] - 5.0, hub["x1"] - 2.0, hub["y0"] + 8, hub["y0"] + 64, hz, hz + 8.5 + 14.0),
        ("optos + resistors", hub["x0"] + 50, hub["x0"] + 80, hub["y0"] + 4, hub["y0"] + 22, hz, hz + 10.0),
        ("PCA9685 + plugs", pca_box["x0"], pca_box["x1"], pca_box["y0"], pca_box["y1"], pca_box["z"], pca_box["z"] + 1.6 + 2.5 + 14.0),
        ("PCA9685 underside", pca_box["x0"] + 2, pca_box["x1"] - 2, pca_box["y0"] + 7, pca_box["y1"] - 7, pca_box["z"] - 2.0, pca_box["z"]),
        ("buck LM2596", buck_xy["cx"] - buck["length"] / 2, buck_xy["cx"] + buck["length"] / 2, buck_xy["cy"] - buck["width"] / 2, buck_xy["cy"] + buck["width"] / 2, sh["top"] + 2.0 + 3.0, sh["top"] + 2.0 + 3.0 + buck["height"]),
        ("buck underside", buck_xy["cx"] - buck["length"] / 2 + 10, buck_xy["cx"] + buck["length"] / 2 - 10, buck_xy["cy"] - buck["width"] / 2 + 2, buck_xy["cy"] + buck["width"] / 2 - 2, sh["top"] + 2.0 + 3.0 - 2.0, sh["top"] + 2.0 + 3.0),
        ("remote LED overhang", rem_c["pcb_x0"] + 45.5, rem_c["pcb_x0"] + 50.5, rem_c["pcb_yedge"], rem_c["pcb_yedge"] + 10.0, sh["top"] + rem_c["t"] + rem_c["post_h"], sh["top"] + rem_c["t"] + rem_c["post_h"] + 6.0),
        ("remote switch tab", rem_c["pcb_x0"] + 60.5, rem_c["pcb_x0"] + 65.5, rem_c["pcb_yedge"], rem_c["pcb_yedge"] + 9.0, sh["top"] + rem_c["t"] + rem_c["post_h"], sh["top"] + rem_c["t"] + rem_c["post_h"] + 6.0),
        ("remote underside", rem_c["cx"] - rem["length"] / 2 + 2, rem_c["cx"] + rem["length"] / 2 - 2, rem_c["cy"] - rem["width"] / 2 + 2, rem_c["cy"] + rem["width"] / 2 - 2, sh["top"] + rem_c["t"] + rem_c["post_h"] - rem["under_height"], sh["top"] + rem_c["t"] + rem_c["post_h"]),
        ("remote PCB", rem_c["cx"] - rem["length"] / 2, rem_c["cx"] + rem["length"] / 2, rem_c["cy"] - rem["width"] / 2, rem_c["cy"] + rem["width"] / 2, sh["top"] + rem_c["t"] + rem_c["post_h"], sh["top"] + rem_c["t"] + rem_c["post_h"] + rem["top_height"] + 1.6),
        ("dock: ribbon housing + remote plug", dock["x"] - 7.5, dock["x"] + 13.0, dock["y"] - 7.8, dock["y"] + 7.8, sh["top"] + 1.2, sh["top"] + 1.2 + 2.6),
        ("fuse holder", fuse["cx"] - fuse["l"] / 2, fuse["cx"] + fuse["l"] / 2, fuse["cy"] - fuse["w"] / 2 + 0.5, fuse["cy"] + fuse["w"] / 2 - 0.5, T, T + 11.0),
        ("lever splitters", split["cx"] - split["l"] / 2, split["cx"] + split["l"] / 2, split["cy"] - split["w"] / 2, split["cy"] + split["w"] / 2, sh["top"], sh["top"] + 10.0),
        ("switch body", holes[1]["u"] - 4.0, holes[1]["u"] + 4.0, inner["y1"] - 13.0, inner["y1"], holes[1]["v"] - 6.5, holes[1]["v"] + 6.5),
    ]
    return dict(T=T, L=L, W=W, H=H, inner=inner, hub=hub, channel=channel, pca=pca_box, pca_holes=pca_holes,
                ledges=ledge, clamps=clamps, anchors_x=anchors_x, shelf=sh, cols=cols, remote_carrier=rem_c, dock=dock, bay=bay, buck=buck_xy,
                fuse=fuse, split=split, holes=holes, vents=vents, name_plate=name_plate, name_plate2=name_plate2, tabs=tabs, tab_r=tab_r, lid=lid,
                base=base, comps=comps, clamp=clamp, fits=F, total_height=base["top"] + H + lid["h"])


def check(Lo):
    """Quick numeric check: every component inside the walls and below the lid; nothing overlaps."""
    probs, rep = [], []
    i = Lo["inner"]
    top = Lo["H"] + Lo["lid"]["skirt"]
    for c in Lo["comps"]:
        n, x0, x1, y0, y1, z0, z1 = c
        g = dict(rear=x0 - i["x0"], front=i["x1"] - x1, right=y0 - i["y0"], left=i["y1"] - y1, lid=top - z1)
        rep.append(f"{n:22} " + " ".join(f"{k} {v:5.1f}" for k, v in g.items()))
        for k, v in g.items():
            if v < -0.01 and not (n in ("USB plug body", "switch body") and k == "rear"):
                probs.append(f"{n} goes {-v:.1f} mm past the {k}")
    ok = {frozenset(p) for p in [("ESP32 + headers", "USB plug body"), ("hub board", "ESP32 + headers"), ("hub board", "hub underside parts"), ("remote PCB", "remote LED overhang"), ("remote PCB", "remote switch tab"), ("remote PCB", "remote underside"), ("buck LM2596", "buck underside"), ("PCA9685 + plugs", "PCA9685 underside")]}
    cs = Lo["comps"]
    for a in range(len(cs)):
        for b in range(a + 1, len(cs)):
            A, B = cs[a], cs[b]
            ov = [min(A[k + 1], B[k + 1]) - max(A[k], B[k]) for k in (1, 3, 5)]
            if all(v > 0.01 for v in ov) and frozenset({A[0], B[0]}) not in ok:
                probs.append(f"{A[0]} overlaps {B[0]}")
    return probs, rep


if __name__ == "__main__":
    Lo = build()
    if "--check" in sys.argv:
        p, r = check(Lo)
        print("\n".join(r + p) or "ok")
        print(f"box {Lo['L']} x {Lo['W']} x {Lo['H']} + lid {Lo['lid']['h']}, channel {Lo['channel']:.1f}, top {Lo['total_height']:.1f} above the deck")
        sys.exit(1 if p else 0)
    print(json.dumps(Lo, indent=1, default=str))
