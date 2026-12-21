"""Print design v4 layout: one-piece base (floor + rails) with every part flat, plus the optional sculpted cover.

    python electronics-stack/tools/layout_v4.py --check     # gaps, overlaps, grooves against mounts, fit on the car

Layout A ("front showcase"), revised 2026-12-06 after review: the remote moved forward, a 2-post power block took the
rear-left corner (it replaces the 2 lever splitters), the base became one printed piece, the rim dropped to 4 mm.

Tray frame: x = 0 at the base centre, + toward the arm; y = 0 on the car's centre line, + to the car's left;
z = 0 under the floor. The rails reach down to the deck at z = -rail height. Car deck frame (dimensions.yaml):
x = 0 at the deck's rear edge. The base's front edge sits car.arm_base_gap behind the arm base.
Sizes come from dimensions.yaml; positions below are the layout (design choices), built from those sizes.
"""
import json, math, pathlib, sys
import yaml

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent


def load():
    raw = yaml.safe_load((ROOT / "dimensions.yaml").read_text())

    def strip(n):
        if isinstance(n, dict):
            if "value" in n and "status" in n:
                return n["value"]
            return {k: strip(x) for k, x in n.items()}
        return n
    return strip(raw)


def rect(name, kind, x0, y0, lx, ly, z0=0.0, z1=0.0):
    return dict(name=name, kind=kind, x0=x0, y0=y0, x1=x0 + lx, y1=y0 + ly, z0=z0, z1=z1)


def build(D=None):
    D = D or load()
    P, V, car, F, CL = D["parts"], D["v4"], D["car"], D["fits"], D["clearances"]
    T = V["tray"]
    TL, TW, RIM, FL = T["length"], T["width"], T["rim"], T["floor"]
    IX, IY = TL / 2 - RIM, TW / 2 - RIM
    FT = FL                                        # floor top
    RT = FL + T["rim_height"]                      # rim top
    GAP = CL["part_gap"]
    deck_x = car["deck"]["length"] - car["arm_base_gap"] - TL / 2       # deck x of the base centre
    hubp, rem, pca, buck, fuse, pb = P["hub_board"], P["remote_pcb"], P["pca9685"], P["buck"], P["fuse_holder"], P["power_block"]

    # ---------------- parts (plan rectangles; z0..z1 in the tray frame)
    hub = rect("hub", "hub", -IX + 0.8, -IY + 0.8, hubp["length"], hubp["width"])
    hub["z0"] = FT + V["hub_ledge"]
    hub["z1"] = hub["z0"] + hubp["thickness"]
    # power block in the rear-left corner, long side along the car's side
    pbw, pbl, pbh = pb["body"]
    blk = rect("power block", "pdb", -IX + 1.0, IY - 0.8 - pbl, pbw, pbl, FT, FT + pbh)
    bcy = (blk["y0"] + blk["y1"]) / 2
    blk["posts"] = [((blk["x0"] + blk["x1"]) / 2, bcy - pb["pitch"] / 2), ((blk["x0"] + blk["x1"]) / 2, bcy + pb["pitch"] / 2)]
    # remote along the left rim, moved forward; K3 end at the front, LED / switch overhangs face -y (over the spine)
    r = rect("remote", "remote", blk["x1"] + GAP, IY - 0.5 - rem["width"], rem["length"], rem["width"])
    r["z0"] = FT + V["remote_post"]
    r["z1"] = r["z0"] + 1.6
    r["holes"] = [(r["x1"] - b, r["y0"] + a) for a, b in rem["holes"]]          # board (across, along) -> tray: a rotation
    r["overhangs"] = [rect("remote " + o["what"], "overhang", r["x1"] - o["y"] - 2.5, r["y0"] - o["out"], 5.0, o["out"]) for o in rem["overhang_left"]]
    dk = P["header_6pin"]["dock"]
    dock = rect("dock", "dock", r["x1"] - dk[0], r["y0"] - 2.1 - dk[1], dk[0], dk[1], FT, FT + dk[2])
    # PCA9685 centred on the front edge, long side across the car, channel-0 end to the right (-y), servo pins forward
    p = rect("pca", "pca", IX - 0.5 - pca["width"], -pca["length"] / 2, pca["width"], pca["length"])
    p["z0"] = FT + V["pca_peg_height"]
    p["z1"] = p["z0"] + 1.6
    pcx = (p["x0"] + p["x1"]) / 2
    p["holes"] = [(pcx - by, p["y0"] + bx) for bx, by in pca["holes"]]
    p["bent"] = rect("pca bent header", "bent", pcx - 7.6, p["y0"] - pca["bent_header"], 15.2, pca["bent_header"], p["z1"], p["z1"] + 2.6)
    p["servo_y"] = [p["y0"] + pca["pin_groups_x"][0] + 2.54 * k for k in (1, 2)]
    p["pins_x"] = pcx - pca["pin_rows_y"][2]
    # buck along y between the hub and the PCA9685: IN end at the top (+y, toward the switch), OUT at the bottom
    sx = hub["x1"] + GAP
    b = rect("buck", "buck", sx, 0.5, buck["width"], buck["length"])
    b["z0"] = FT + V["buck_peg"]
    b["z1"] = b["z0"] + buck["height"]
    bcx = (b["x0"] + b["x1"]) / 2
    b["holes"] = [(bcx + hy, b["y1"] - hx) for hx, hy in buck["holes"]]
    tb_w, tb_h = V["tie_bar"]
    fz = rect("fuse", "fuse", r["x1"] + GAP, b["y1"] + GAP, fuse["length"], fuse["diameter"], FT + tb_h, FT + tb_h + fuse["diameter"])
    # switch hangs under a little bridge in front of the buck, lever up
    sbl, sbw, sbh = V["switch_bridge"]
    sw_body = P["power_switch"]["body"]
    sb = rect("switch bridge", "bridge", p["x0"] + 1.0, p["y1"] + GAP, sbl, sbw, FT, FT + sbh)
    sw = rect("switch", "switch", (sb["x0"] + sb["x1"]) / 2 - sw_body[1] / 2, (sb["y0"] + sb["y1"]) / 2 - sw_body[1] / 2, sw_body[1], sw_body[1],
              FT + sbh - 2.4 - sw_body[0], FT + sbh - 2.4)
    sw["hole"] = ((sb["x0"] + sb["x1"]) / 2, (sb["y0"] + sb["y1"]) / 2)
    parts = [hub, blk, r, dock, p, b, fz, sw]

    # ---------------- mounts standing on the floor (solid footprints the grooves must avoid)
    mounts = []
    pad = 6.0
    hub["pads"] = []
    for cx_, cy_ in ((hub["x0"], hub["y0"]), (hub["x1"] - pad, hub["y0"]), (hub["x0"], hub["y1"] - pad), (hub["x1"] - pad, hub["y1"] - pad)):
        m = rect("hub pad", "pad", cx_, cy_, pad, pad, FT, hub["z0"]); mounts.append(m); hub["pads"].append(m)
    hub["clamps"] = [(-60.0, hub["y1"] + 3.5), (-10.0, hub["y1"] + 3.5), (hub["x1"] + 3.6, hub["y0"] + 4.0)]
    for cx_, cy_ in hub["clamps"]:
        mounts.append(rect("hub clamp post", "post", cx_ - 3.5, cy_ - 3.5, 7.0, 7.0, FT, hub["z1"]))
    for cx_, cy_ in p["holes"]:
        mounts.append(rect("pca peg", "peg", cx_ - 3.0, cy_ - 3.0, 6.0, 6.0, FT, p["z0"]))
    for cx_, cy_ in b["holes"]:
        mounts.append(rect("buck peg", "peg", cx_ - 3.0, cy_ - 3.0, 6.0, 6.0, FT, b["z0"]))
    for cx_, cy_ in r["holes"]:
        mounts.append(rect("remote post", "post", cx_ - 2.75, cy_ - 2.75, 5.5, 5.5, FT, r["z0"]))
    sb["legs"] = [rect("bridge leg", "post", sb["x0"], sb["y0"], 3.0, sbw, FT, sb["z1"]), rect("bridge leg", "post", sb["x1"] - 3.0, sb["y0"], 3.0, sbw, FT, sb["z1"])]
    mounts += sb["legs"]
    mounts.append(blk)
    mounts.append(dock)
    bars = []
    for x_ in (fz["x0"] + 5.0, fz["x1"] - 5.0 - tb_w):
        m = rect("tie bar", "bar", x_, fz["y0"] - 1.0, tb_w, fz["y1"] - fz["y0"] + 2.0, FT, FT + tb_h)
        mounts.append(m); bars.append(m)

    # ---------------- grooves (centre lines), sunk into the floor
    W, WL = V["channel"]["width"], V["channel"]["lead_width"]
    lead_x = fz["x0"] - 1.5
    fy = (fz["y0"] + fz["y1"]) / 2
    ycross, yspine, xpb = -6.0, 22.0, blk["x1"] + 4.5
    grooves = [
        dict(name="G1 battery lead in, fuse, switch", w=WL, pts=[(lead_x, IY + RIM + 1), (lead_x, fy), (sw["hole"][0], fy), (sw["hole"][0], sb["y0"] + 2.0)]),
        dict(name="G2 5 V trunk: buck OUT down to the cross groove", w=W, pts=[(bcx + 4.0, b["y0"] + 2.0), (bcx + 4.0, ycross)]),
        dict(name="G3 cross: to the PCA9685 V+ and the hub", w=W, pts=[(2.0, ycross), (p["x0"] + 8.0, ycross)]),
        dict(name="G4 spine: hub terminal, power block, remote link", w=W, pts=[(2.0, ycross), (2.0, yspine), (xpb, yspine), (xpb, blk["posts"][1][1]), (blk["x1"] - 1.0, blk["posts"][1][1])]),
        dict(name="G4b power block lower post", w=W, pts=[(xpb, blk["posts"][0][1]), (blk["x1"] - 1.0, blk["posts"][0][1])]),
        dict(name="G5 ribbons A + C: hub ports to the PCA9685", w=W, pts=[(hub["x1"] - 5.0, -18.0), (pcx, -18.0), (pcx, p["y0"] - 7.0)]),
        dict(name="G6 servo leads in", w=W, pts=[(p["pins_x"] - 4.0, -14.0), (IX + RIM + 1, -14.0)]),
        dict(name="G7 port D to the remote link dock", w=W, pts=[((dock["x0"] + dock["x1"]) / 2, yspine), ((dock["x0"] + dock["x1"]) / 2, dock["y1"] - 1.0)]),
    ]
    # ---------------- rim cuts (the rim is low, so only the leads need them) and cover pins
    cuts = [dict(what="battery lead", wall="left", u=lead_x, w=WL + 2.0, z=FT - V["channel"]["depth"]),
            dict(what="servo leads", wall="front", u=-14.0, w=W + 2.0, z=FT - V["channel"]["depth"])]
    pins = [(-TL / 2 + 1.6, 20.0), (TL / 2 - 1.6, -45.0), (30.0, -TW / 2 + 1.6), (66.0, TW / 2 - 1.6)]     # 1.6 in from the outside edge

    # ---------------- rails under the floor (one piece with it), zip-tie tunnels just above the deck
    bump = car["bump_rect"]
    rail_h = bump["height"] + CL["over_bump"]
    to_tray_x = lambda xd: xd - deck_x
    B = V["base"]
    rails = dict(h=rail_h, y=[bump["width"] / 2 + 1.5, car["deck"]["width"] / 2 - 1.0], x=(to_tray_x(2.0), TL / 2 - 1.0),
                 ties=[to_tray_x(x) for x in B["ties_deck_x"]], tunnel=B["rail_tunnel"])

    # ---------------- component boxes for the fit check and the viewer (tray frame, absolute z)
    E = P["esp32"]
    hz = hub["z1"]
    usb_y = hub["y0"] + hubp["esp_across"]
    usb_z = hz + E["female_header_height"] + E["pcb"] + 1.6
    esp_y0 = usb_y - E["width"] / 2
    comps = [
        ("hub board", "hub", hub["x0"], hub["x1"], hub["y0"], hub["y1"], hub["z0"], hub["z1"]),
        ("hub underside", "hub", hub["x0"] + 7, hub["x1"] - 7, hub["y0"] + 7, hub["y1"] - 7, hub["z0"] - hubp["underside"], hub["z0"]),
        ("ESP32 + headers", "esp", hub["x0"] + 1.5, hub["x0"] + 1.5 + E["length"], esp_y0, esp_y0 + E["width"], hz, hz + E["female_header_height"] + E["pcb"] + 3.5),
        ("USB-C plug", "usb", -TL / 2 - 6.0, hub["x0"] + 1.5, usb_y - 4.5, usb_y + 4.5, usb_z - 1.7, usb_z + 1.7),
        ("MPU-6050", "mpu", hub["x0"] + 58, hub["x0"] + 58 + P["mpu6050"]["length"], hub["y0"] + 34, hub["y0"] + 34 + P["mpu6050"]["width"], hz, hz + E["female_header_height"] + 3.0),
        ("optos + resistors", "opto", hub["x0"] + 55, hub["x0"] + 82, hub["y0"] + 4, hub["y0"] + 24, hz, hz + 10.0),
        ("hub ports + plugs", "port", hub["x1"] - 5.0, hub["x1"] - 2.0, hub["y0"] + 8, hub["y1"] - 8, hz, hz + 8.5 + 14.0),
        ("hub 5 V terminal", "port", hub["x1"] - 20.0, hub["x1"] - 10.0, hub["y1"] - 7.5, hub["y1"] - 0.5, hz, hz + 10.0),
        ("PCA9685 board", "pca", p["x0"], p["x1"], p["y0"], p["y1"], p["z0"], p["z1"]),
        ("PCA9685 parts + plugs", "pca", p["x0"] + 1, p["x1"] - 1, p["y0"] + 1, p["y1"] - 1, p["z1"], p["z1"] + pca["plug_height"]),
        ("PCA9685 underside", "pca", p["x0"] + 7, p["x1"] - 7, p["y0"] + 7, p["y1"] - 7, p["z0"] - 2.0, p["z0"]),
        ("PCA9685 bent header", "pca", p["bent"]["x0"], p["bent"]["x1"], p["bent"]["y0"], p["bent"]["y1"], p["z1"], p["z1"] + 2.6),
        ("buck board", "buck", b["x0"], b["x1"], b["y0"], b["y1"], b["z0"], b["z1"]),
        ("buck underside", "buck", b["x0"] + 2, b["x1"] - 2, b["y0"] + 10, b["y1"] - 10, b["z0"] - 2.0, b["z0"]),
        ("remote PCB + top parts", "remote", r["x0"], r["x1"], r["y0"], r["y1"], r["z0"], r["z0"] + 1.6 + rem["top_height"]),
        ("remote underside", "remote", r["x0"] + 8, r["x1"] - 8, r["y0"] + 2, r["y1"] - 2, r["z0"] - rem["under_height"], r["z0"]),
    ] + [(o["name"], "remote", o["x0"], o["x1"], o["y0"], o["y1"], r["z0"] + 1.6, r["z0"] + 1.6 + 5.0) for o in r["overhangs"]] + [
        ("remote plug in dock", "dock", dock["x0"] + 2.75, dock["x1"] - 2.75, dock["y0"] + 2.0, dock["y1"] - 2.0, dock["z1"], dock["z1"] + 9.0),
        ("fuse holder", "fuse", fz["x0"], fz["x1"], fz["y0"], fz["y1"], fz["z0"], fz["z1"]),
        ("switch body", "switch", sw["x0"], sw["x1"], sw["y0"], sw["y1"], sw["z0"], sw["z1"]),
        ("switch lever + nut", "switch", sw["hole"][0] - 4.0, sw["hole"][0] + 4.0, sw["hole"][1] - 4.0, sw["hole"][1] + 4.0, sb["z1"], sb["z1"] + 20.0),
    ]
    for k, (x, y) in enumerate(blk["posts"]):
        stud = pb["bolt"] - (blk["z1"] - (FT + pb["tunnel"][1] + D["hardware"]["ring_lug"][1] + 2.0))      # length above the block (hex head 2.0 tall)
        comps.append((f"power post {k + 1}: stud, lock nut, lugs, washer, nut", "pdb", x - 4.5, x + 4.5, y - 4.5, y + 4.5, blk["z1"], blk["z1"] + stud))
        lug_d, lug_t = D["hardware"]["ring_lug"]
        nut_af, nut_t = D["hardware"]["m3_nut"]
        # the fit check builds these two as their true shapes (a disc and a hex prism), not as boxes
        comps.append((f"power post {k + 1}: ring lug", "pdb", x - lug_d / 2, x + lug_d / 2, y - lug_d / 2, y + lug_d / 2, FT + pb["tunnel"][1], FT + pb["tunnel"][1] + lug_t, ("disc", lug_d)))
        comps.append((f"power post {k + 1}: bolt head", "pdb", x - nut_af / 2, x + nut_af / 2, y - nut_af / 2, y + nut_af / 2, FT + pb["tunnel"][1] + lug_t, FT + pb["tunnel"][1] + lug_t + nut_t, ("hex", nut_af)))
    tallest = max(c[7] for c in comps)
    cover = dict(seat=RT, **V["cover"])
    return dict(D=D, TL=TL, TW=TW, RIM=RIM, IX=IX, IY=IY, FT=FT, RT=RT, corner_r=T["corner_r"], deck_x=deck_x,
                parts=parts, hub=hub, block=blk, remote=r, dock=dock, pca=p, buck=b, fuse=fz, switch=sw, bridge=sb,
                mounts=mounts, bars=bars, grooves=grooves, cuts=cuts, pins=pins, rails=rails, comps=comps, cover=cover,
                tallest=tallest, usb=(usb_y, usb_z), fits=F, channel=V["channel"], power_block=pb)


# ------------------------------------------------------------------ checks
def _seg_rect_dist(a, b, R):
    (x0, y0, x1, y1) = R
    best = 1e9
    for i in range(41):
        t = i / 40
        x, y = a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])
        best = min(best, math.hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1)))
    return best


def check(Lo):
    D = Lo["D"]
    GAP = D["clearances"]["part_gap"]
    IX, IY, rc = Lo["IX"], Lo["IY"], max(Lo["corner_r"] - Lo["RIM"], 0.0)
    probs, rep = [], []

    def inside(name, x0, y0, x1, y1, margin=0.0):
        for k, v in (("rear", x0 + IX), ("front", IX - x1), ("right", y0 + IY), ("left", IY - y1)):
            if v < margin - 1e-6:
                probs.append(f"{name}: {v:.1f} mm past the {k} rim")
        for sx_, sy_ in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            cx, cy = sx_ * (IX - rc), sy_ * (IY - rc)
            for px, py in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
                if (px - cx) * sx_ > 0 and (py - cy) * sy_ > 0 and math.hypot(px - cx, py - cy) > rc + 1e-6:
                    probs.append(f"{name}: corner ({px:.1f}, {py:.1f}) cuts into the rim's inside corner radius")

    plan = []
    for p in Lo["parts"] + [Lo["bridge"]]:
        inside(p["name"], p["x0"], p["y0"], p["x1"], p["y1"], 0.4)
        plan.append((p["name"], p["kind"], p["x0"], p["y0"], p["x1"], p["y1"], p["z0"], p["z1"]))
    for o in Lo["remote"]["overhangs"]:
        plan.append((o["name"], "overhang", o["x0"], o["y0"], o["x1"], o["y1"], Lo["remote"]["z0"] + 1.6, Lo["remote"]["z0"] + 6.6))
    b = Lo["pca"]["bent"]
    plan.append((b["name"], "bent", b["x0"], b["y0"], b["x1"], b["y1"], b["z0"], b["z1"]))
    near_ok = {frozenset(x) for x in (("fuse", "switch"), ("remote", "dock"), ("switch", "bridge"), ("fuse", "bridge"))}
    for i in range(len(plan)):
        for j in range(i + 1, len(plan)):
            A, B = plan[i], plan[j]
            a0, b0 = A[0].split()[0], B[0].split()[0]
            if a0 == b0:
                continue
            if {A[1], B[1]} == {"switch", "bridge"}:
                continue                                           # the switch hangs inside its bridge
            gx = max(A[2], B[2]) - min(A[4], B[4])
            gy = max(A[3], B[3]) - min(A[5], B[5])
            gz = max(A[6], B[6]) - min(A[7], B[7])
            need = 1.5 if frozenset((a0, b0)) in near_ok else GAP
            if gz > 0.5:
                continue
            if max(gx, gy) < need - 1e-6:
                probs.append(f"{A[0]} / {B[0]}: {max(gx, gy):.1f} mm apart in plan (needs {need:.1f})")
    solid = [m for m in Lo["mounts"] if m["kind"] in ("pad", "post", "peg")]
    for g in Lo["grooves"]:
        pts = g["pts"]
        for k in range(len(pts) - 1):
            for m in solid:
                d = _seg_rect_dist(pts[k], pts[k + 1], (m["x0"], m["y0"], m["x1"], m["y1"]))
                if d < g["w"] / 2 + 1.2:
                    probs.append(f"{g['name']} runs {d - g['w'] / 2:.1f} mm from a {m['name']} (needs 1.2 of floor)")
    ms = Lo["mounts"]
    for i in range(len(ms)):
        for j in range(i + 1, len(ms)):
            A, B = ms[i], ms[j]
            g = max(max(A["x0"], B["x0"]) - min(A["x1"], B["x1"]), max(A["y0"], B["y0"]) - min(A["y1"], B["y1"]))
            if g < 0.8 and {A["kind"], B["kind"]} not in ({"bar"}, {"pad", "post"}):        # pads and clamp posts may merge
                probs.append(f"{A['name']} and {B['name']} touch")
    for x, y in Lo["pins"]:
        for c in Lo["cuts"]:
            on_wall = (c["wall"] == "front" and x > 0 and abs(abs(x) - Lo["TL"] / 2) < 5) or (c["wall"] == "left" and y > Lo["IY"])
            u = y if c["wall"] in ("front", "rear") else x
            if on_wall and abs(u - c["u"]) < c["w"] / 2 + 3:
                probs.append(f"cover pin at ({x:.1f}, {y:.1f}) sits in the {c['what']} notch")
    car = D["car"]
    TL, TW = Lo["TL"], Lo["TW"]
    lim_l = car["deck"]["length"] - car["arm_base_gap"] + car["rear_overhang_max"]
    lim_w = car["rear_tire_gap"] - 2 * car["tire_side_clearance"]
    (rep if TL <= lim_l + 1e-6 else probs).append(f"base {TL} long, limit {lim_l:.0f}: hangs {TL - car['deck']['length'] + car['arm_base_gap']:.0f} mm past the deck's rear edge")
    (rep if TW <= lim_w + 1e-6 else probs).append(f"base {TW} wide, limit {lim_w:.0f}: {(car['rear_tire_gap'] - TW) / 2:.0f} mm to each rear tyre")
    R = Lo["rails"]
    (rep if R["y"][0] > car["bump_rect"]["width"] / 2 and R["y"][1] < car["deck"]["width"] / 2 else probs).append(
        f"rails at y {R['y'][0]:.1f}-{R['y'][1]:.1f} stand on the flat strips beside the battery lid")
    rep.append(f"floor top {Lo['FT']:.1f}, rim top {Lo['RT']:.1f}, tallest part {Lo['tallest']:.1f} above the floor's underside, which is {R['h']:.1f} above the deck")
    return probs, rep


if __name__ == "__main__":
    Lo = build()
    if "--check" in sys.argv:
        p, r = check(Lo)
        print("\n".join("info " + x for x in r))
        print("\n".join("FAIL " + x for x in p) or "ok   layout v4: parts inside the rim, gaps kept, grooves clear of every mount, pins clear of the notches")
        sys.exit(1 if p else 0)
    print(json.dumps({k: v for k, v in Lo.items() if k != "D"}, indent=1, default=str))
