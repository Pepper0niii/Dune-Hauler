"""Box sizes, part positions and every mount, worked out from dimensions.yaml only (print design, v2).

    python electronics-stack/tools/layout.py           # JSON
    python electronics-stack/tools/layout.py --check   # gaps and overlaps

Design v2 (2026-12-01): main box with the PCA9685 flat at the front under a servo window in the lid, the buck turned
across the right row, the ESP32 on a perfboard carrier at the rear right, the 7.2 V pack along the left. A small pod
with the car remote sits on the lid. Every box has corner tabs outside its walls with an M3 insert at the bottom (screw
from below) and at the top (screw from above), so no screw is longer than 4 mm.

Frames. Box: x = 0 at the box centre, + toward the arm (front); y = 0 on the centre line, + to the car's left;
z = 0 at the outside of the floor. A wall hole is (wall, u, v, w, h): u along the wall (x on side walls, y on the
front/rear walls), v = height from the outside of the floor. Board frames are as in dimensions.yaml.
(The v1 concept layout is kept in layout_v1_concept.py for the old 3D page.)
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


def rot(cx, cy, ang, bx, by):
    """Board point (bx, by) -> box (x, y) for a board whose origin sits at (cx, cy), turned by ang degrees."""
    a = math.radians(ang)
    return (round(cx + bx * math.cos(a) - by * math.sin(a), 3), round(cy + bx * math.sin(a) + by * math.cos(a), 3))


def build(D=None):
    D = D or load()
    P, C, F, car = D["parts"], D["clearances"], D["fits"], D["car"]
    g, T = C["part_gap"], 2.4                      # v1 was released with 2.4 mm walls
    bat, esp, pca, buck, mpu, rem, opto = (P[k] for k in ("battery", "esp32", "pca9685", "buck", "mpu6050", "remote_pcb", "opto_board"))
    tab_r, tab_out, ear_drop = 5.5, 4.5, 1.4          # tab radius, tab centre outside the wall, tab top above the wall top
    clamp = D["hardware"]["clamp"]

    # ------------------------------------------------------------------ main box
    pca_zone = pca["width"] + 2 * g                   # PCA flat across the front, 25.4 deep
    row_a_w = bat["width"]                            # left row: battery
    row_b_w = max(esp["carrier_width"], buck["length"])   # right row: carrier, switch bay, buck turned across
    sw_bay = 12.0
    row_a_len = g + bat["length"] + g
    row_b_len = 1.2 + esp["carrier_length"] + g + sw_bay + g + buck["width"] + g
    in_l = pca_zone + max(row_a_len, row_b_len)
    in_w = g + row_a_w + g + row_b_w + g
    std_pca = 5.0                                     # PCA standoff height above the floor
    hdr_z = T + bat["height"] + 0.5 + 1.4             # 6-pin header centre: just above the pack
    in_h = max(bat["height"] + 1.0,
               4.0 + 1.6 + esp["female_header_height"] + esp["pcb"] + 3.1 + 1.0,
               3.0 + buck["height"] + 1.0,
               std_pca + 1.6 + pca["tallest_part"] + 0.5,
               hdr_z - T + 1.4 + 1.8)                 # keep 1.8 mm of wall above the header pocket
    ML, MW, MH = round(in_l + 2 * T, 2), round(in_w + 2 * T, 2), round(in_h + T, 2)
    x0, x1, y0, y1 = -ML / 2 + T, ML / 2 - T, -MW / 2 + T, MW / 2 - T
    rows_end = x1 - pca_zone
    ya = y1 - g - row_a_w / 2
    yb = y0 + g + row_b_w / 2
    fl = T                                            # floor top

    parts, posts, holes, vents, feats = [], [], [], [], []
    def part(name, kind, cx, cy, z0, l, w, h, **kw):
        parts.append(dict(name=name, kind=kind, cx=round(cx, 2), cy=round(cy, 2), z0=round(z0, 2), l=l, w=w, h=h, **kw))
    def post(x, y, od, h, hole, z0=None, what=""):
        posts.append(dict(x=round(x, 3), y=round(y, 3), od=od, h=round(h, 2), hole=hole, z0=fl if z0 is None else z0, what=what))

    # battery: front of row A, leads at the front end; cradle walls and two strap loops
    bx = rows_end - g - bat["length"] / 2
    part("battery", "battery", bx, ya, fl, bat["length"], bat["width"], bat["height"], leads="front")
    cg, ct = 0.5, 1.5                                             # cradle: 0.5 mm play, 1.5 mm walls
    feats.append(dict(kind="cradle", x0=round(bx - bat["length"] / 2 - cg - ct, 2), x1=round(bx + bat["length"] / 2 + cg + ct, 2),
                      y0=round(ya - bat["width"] / 2 - cg - ct, 2), y1=round(ya + bat["width"] / 2 + cg + ct, 2), h=6.0, t=ct))

    # ESP32 carrier at the rear of row B; USB face 0.5 mm inside the rear wall
    esp_x0 = x0 + 0.5 + esp["usb_overhang"]                       # ESP PCB rear edge
    cl, cw = esp["carrier_length"], esp["carrier_width"]
    ccx = esp_x0 - 0.77 + cl / 2
    car_std = 4.0                                                 # carrier standoff: deep enough for a 4 mm insert
    car_z = fl + car_std
    part("esp_carrier", "carrier", ccx, yb, car_z, cl, cw, 1.6)
    for hx, hy in esp["carrier_holes"]:
        post(ccx + hx, yb + hy, 7.0, car_std, "insert_m25", what="carrier")
    esp_z = car_z + 1.6 + esp["female_header_height"]
    part("esp32", "esp32", esp_x0 + esp["length"] / 2, yb, esp_z, esp["length"], esp["width"], esp["pcb"] + 3.1, usb="rear")
    part("mpu6050", "mpu", ccx + 3, yb, car_z + 1.6, mpu["length"], mpu["width"], 2.5, future=True)
    holes.append(dict(wall="rear", kind="rrect", u=yb, v=round(esp_z + esp["pcb"] + 1.6, 2), w=11.0, h=6.0, what="USB-C"))

    # switch bay, then the buck turned across row B (IN end at the right wall)
    sw_x = ccx + cl / 2 + g + sw_bay / 2
    part("switch", "switch", sw_x, y0 + 5.0, fl + 6.0, 8.0, 10.0, 13.0)
    holes.append(dict(wall="right", kind="round", u=sw_x, v=fl + 12.5, w=6.3, h=6.3, what="power switch"))
    holes.append(dict(wall="right", kind="rrect", u=sw_x, v=fl + 3.0, w=7.0, h=4.6, what="car power lead"))
    bkx = rows_end - g - buck["width"] / 2
    bk0 = (bkx, yb - buck["length"] / 2)                           # buck board origin: IN end, centre line
    part("buck", "buck", bkx, yb, fl + 3.0, buck["width"], buck["length"], buck["height"], ang=90, ox=bk0[0], oy=bk0[1])
    for hx, hy in buck["holes"]:
        x, y = rot(bk0[0], bk0[1], 90, hx, hy)
        post(x, y, 7.0, 3.0, "insert_m3", what="buck")

    # PCA9685 flat at the front: pins edge toward the front wall, channel 0 at the right (-y)
    pcx = x1 - g - pca["width"] / 2
    pcy = 2.0
    def pmap(bxx, byy):                                            # board (bx, by) -> box (x, y)
        return (round(pcx - byy, 3), round(pcy - pca["length"] / 2 + bxx, 3))
    pz = fl + std_pca
    part("pca9685", "pca", pcx, pcy, pz, pca["width"], pca["length"], 1.6 + pca["tallest_part"], pcx=pcx, pcy=pcy)
    for (hx, hy) in pca["holes"]:
        x, y = pmap(hx, hy)
        if hy < 0:   # pin side: the servo header tails are close, so a slim post and a self-tapping screw
            post(x, y, 5.0, std_pca, "pilot_m25", what="pca")
        else:
            post(x, y, 6.4, std_pca, "insert_m25", what="pca")
    ch = []
    for gx in pca["pin_groups_x"]:
        for k in range(4):
            ch.append(pmap(gx + k * 2.54, pca["pin_rows_y"][2]))
    rows_x = [pmap(0, r)[0] for r in pca["pin_rows_y"]]
    win = dict(x0=round(min(rows_x) - 4.4, 2), x1=round(max(rows_x) + 4.4, 2),
               y0=round(ch[0][1] - 2.6, 2), y1=round(ch[-1][1] + 2.6, 2))
    # control header at the channel-0 end, pins straightened upright: a second window so its Dupont plugs reach up too
    cx_, cy_ = pmap(pca["ctl_x"][0], 0)
    ctl_pins = [pmap(pca["ctl_x"][0], -6.22 + k * 2.54) for k in range(6)]
    ctl_win = dict(x0=round(min(p_[0] for p_ in ctl_pins) - 2.6, 2), x1=round(max(p_[0] for p_ in ctl_pins) + 2.6, 2),
                   y0=round(cy_ - 3.9, 2), y1=round(win["y0"] + 0.01, 2))

    # 6-pin interface: rear wall, row A, just above the pack
    hdr_y = 15.0
    part("header_main", "header6", x0 + 3.0, hdr_y, round(hdr_z - 1.27, 2), 6.0, 15.24, 2.54)
    holes.append(dict(wall="rear", kind="rect", u=hdr_y, v=round(hdr_z, 2), w=F["header_pocket"][0], h=F["header_pocket"][1], what="6-pin interface"))
    feats.append(dict(kind="header_holder", wall="rear", u=hdr_y, v=round(hdr_z, 2), depth=3.5))

    vents.append(dict(wall="right", u0=round(bkx - buck["width"] / 2 + 1, 2), u1=round(bkx + buck["width"] / 2 - 1, 2), v0=fl + 3, v1=MH - 3, what="buck"))
    vents.append(dict(wall="left", u0=round(bx - 30, 2), u1=round(bx + 30, 2), v0=round(fl + bat["height"] + 1.0, 2), v1=MH - 2.5, what="decor"))
    vents.append(dict(wall="front", u0=round(win["y0"] + 4, 2), u1=round(win["y1"] - 4, 2), v0=fl + 9, v1=MH - 3, what="PCA"))

    tabs = [[round(sx * (ML / 2 - 14), 2), round(sy * (MW / 2 + tab_out), 2)] for sx in (1, -1) for sy in (1, -1)]
    main = dict(L=ML, W=MW, H=MH, T=T, rows_end=round(rows_end, 2), parts=parts, posts=posts, holes=holes, vents=vents,
                feats=feats, tabs=tabs, tab_r=tab_r, tab_h=round(MH + ear_drop, 2), win=win, ctl_win=ctl_win, ctl_pins=ctl_pins, ch=ch,
                pca_map=dict(cx=pcx, cy=pcy, L=pca["length"]))

    # ------------------------------------------------------------------ pod (car remote), sits on the lid
    bb_l, bb_w = opto["width"], opto["length"]               # breadboard turned 90 deg: 34.3 along x, 45.7 across
    in_pl, in_pw = 80.0, 52.0
    PL, PW = in_pl + 2 * T, in_pw + 2 * T
    px0, px1 = -PL / 2 + T, PL / 2 - T
    bb_x0 = px0 + 1.5
    pod_parts, pod_posts, pod_holes, pod_feats = [], [], [], []
    pod_parts.append(dict(name="opto_board", kind="breadboard", cx=round(bb_x0 + bb_l / 2, 2), cy=0.0, z0=T, l=bb_l, w=bb_w, h=opto["height"]))
    pod_feats.append(dict(kind="pocket_rim", x0=round(bb_x0 - 0.5, 2), x1=round(bb_x0 + bb_l + 0.5, 2), y0=round(-bb_w / 2 - 0.5, 2), y1=round(bb_w / 2 + 0.5, 2), h=3.0, t=1.2))
    pcb_under = T + opto["height"] + opto["parts_above"]
    rx0, ry0 = px1 - 3.0, -8.0                                   # remote PCB: K3 corner at the front
    def rmap(bxx, byy):                                          # board x across (+y), board y along (-x)
        return (round(rx0 - byy, 3), round(ry0 + bxx, 3))
    pod_parts.append(dict(name="remote_pcb", kind="remote", cx=round(rx0 - rem["length"] / 2, 2), cy=round(ry0 + rem["width"] / 2, 2), z0=round(pcb_under, 2),
                          l=rem["length"], w=rem["width"], h=1.6 + rem["top_height"], rx0=rx0, ry0=ry0))
    for hx, hy in rem["holes"]:
        x, y = rmap(hx, hy)
        pod_posts.append(dict(x=x, y=y, od=5.5, h=round(pcb_under - T, 2), hole="pilot_m2", z0=T, what="remote"))
    for o in rem["overhang_left"]:
        x, y = rmap(0, o["y"])
        pod_parts.append(dict(name="remote_" + o["what"].split()[0].lower(), kind="overhang", cx=x, cy=round(y - o["out"] / 2, 2),
                              z0=round(pcb_under, 2), l=4.0, w=o["out"], h=4.0))
    pod_hdr_z = pcb_under - 3.0                                  # just under the remote PCB; the holder's wedge stays above the breadboard
    pod_parts.append(dict(name="header_pod", kind="header6", cx=round(px0 + 3.0, 2), cy=hdr_y, z0=round(pod_hdr_z - 1.27, 2), l=6.0, w=15.24, h=2.54))
    pod_holes.append(dict(wall="rear", kind="rect", u=hdr_y, v=round(pod_hdr_z, 2), w=F["header_pocket"][0], h=F["header_pocket"][1], what="6-pin interface"))
    pod_feats.append(dict(kind="header_holder", wall="rear", u=hdr_y, v=round(pod_hdr_z, 2), depth=3.5))
    PH = round(pcb_under + 1.6 + rem["top_height"] + 0.6, 2)
    tab_clear = PL / 2 - 12 - 4.5 - 2.0                       # vents stop 2 mm short of the tab webs
    pod_vents = [dict(wall="right", u0=-tab_clear, u1=tab_clear, v0=T + 4, v1=PH - 4, what="decor"),
                 dict(wall="front", u0=-16, u1=16, v0=T + 4, v1=PH - 4, what="decor")]
    pod_tabs = [[round(sx * (PL / 2 - 12), 2), round(sy * (PW / 2 + tab_out), 2)] for sx in (1, -1) for sy in (1, -1)]
    pod = dict(L=round(PL, 2), W=round(PW, 2), H=PH, T=T, parts=pod_parts, posts=pod_posts, holes=pod_holes, vents=pod_vents,
               name=dict(wall="left", text="DUNE HAULER", size=6.0, depth=0.6, v=round(PH / 2 + 1, 2)),
               feats=pod_feats, tabs=pod_tabs, tab_r=tab_r, tab_h=round(PH + ear_drop, 2))
    pod_x = round(-ML / 2 + 2.0 + PL / 2, 2)                    # pod rear face 2 mm in from the main box's rear face
    pod_y = 0.0

    # ------------------------------------------------------------------ lid and pod cover
    TC = 3.0
    bat_top = fl + bat["height"]
    lid = dict(t=TC, ear_t=clamp, lip_h=2.0, lip_t=1.6, lip_gap=0.3, win=win, ctl_win=ctl_win,
               ribs=[dict(x=round(bx + dx, 2), y0=round(ya - bat["width"] / 2 + 3, 2), y1=round(ya + bat["width"] / 2 - 3, 2),
                          depth=round(MH - bat_top - 0.5, 2), t=2.0) for dx in (-20.0, 20.0)],
               pod_screws=[[round(pod_x + tx, 2), round(pod_y + ty, 2)] for tx, ty in pod_tabs],
               vents=dict(x0=round(pod_x + PL / 2 + 5, 2), x1=round(win["x0"] - 5, 2), y0=-25.0, y1=25.0))
    cover = dict(t=TC, ear_t=clamp, lip_h=2.0, lip_t=1.6, lip_gap=0.3, vents=dict(x0=-30.0, x1=30.0, y0=-16.0, y1=16.0))

    # ------------------------------------------------------------------ base and the car
    deck, br = car["deck"], car["bump_rect"]
    under = br["height"] + C["over_bump"]
    plate = 4.0
    bw = round(2 * (MW / 2 + tab_out + tab_r + 1.5), 2)
    base = dict(under=round(under, 2), plate=plate, top=round(under + plate, 2), L=ML, W=bw, r=6.0,
                rail_y=[round(br["width"] / 2 + 1.5, 2), round(br["width"] / 2 + 10.5, 2)],
                tie_x=[round(-ML / 4, 1), round(ML / 4, 1)], tie_y=round(deck["width"] / 2 + 2.6, 2),
                screws=tabs, cross=dict(x0=round(-ML / 2 + 3, 2), x1=round(-ML / 2 + 21, 2)))
    stack_x = deck["length"] / 2
    total = round(base["top"] + MH + TC + PH + TC, 1)
    return dict(version=2, main=main, pod=pod, pod_x=pod_x, pod_y=pod_y, lid=lid, cover=cover, base=base,
                stack_x=stack_x, car=car, fits=F, clamp=clamp, total_height=total)


def check(Lo):
    """Parts overlapping each other or a wall; posts hitting parts they don't carry."""
    probs, rep = [], []
    for bn in ("main", "pod"):
        b = Lo[bn]
        x0, x1, y0, y1, ztop = -b["L"] / 2 + b["T"], b["L"] / 2 - b["T"], -b["W"] / 2 + b["T"], b["W"] / 2 - b["T"], b["H"]
        solid = [p for p in b["parts"] if p["kind"] not in ("header6", "overhang")]
        for p in solid:
            bx = (p["cx"] - p["l"] / 2, p["cx"] + p["l"] / 2, p["cy"] - p["w"] / 2, p["cy"] + p["w"] / 2, p["z0"] + p["h"])
            gaps = dict(rear=bx[0] - x0, front=x1 - bx[1], right=bx[2] - y0, left=y1 - bx[3], top=ztop - bx[4])
            rep.append(f"{bn:4} {p['name']:12} " + " ".join(f"{k} {v:5.1f}" for k, v in gaps.items()))
            for k, v in gaps.items():
                if v < -0.01:
                    probs.append(f"{bn}: {p['name']} goes {-v:.1f} mm through the {k}")
        ok_pairs = ({"carrier", "esp32"}, {"carrier", "mpu"}, {"esp32", "mpu"}, {"breadboard", "remote"})
        for i, a in enumerate(solid):
            for c in solid[i + 1:]:
                if {a["kind"], c["kind"]} in ok_pairs:
                    continue
                ox = min(a["cx"] + a["l"] / 2, c["cx"] + c["l"] / 2) - max(a["cx"] - a["l"] / 2, c["cx"] - c["l"] / 2)
                oy = min(a["cy"] + a["w"] / 2, c["cy"] + c["w"] / 2) - max(a["cy"] - a["w"] / 2, c["cy"] - c["w"] / 2)
                oz = min(a["z0"] + a["h"], c["z0"] + c["h"]) - max(a["z0"], c["z0"])
                if ox > 0 and oy > 0 and oz > 0:
                    probs.append(f"{bn}: {a['name']} and {c['name']} overlap")
        carries = {"carrier": {"esp_carrier", "esp32", "mpu6050"}, "buck": {"buck"}, "pca": {"pca9685"}, "remote": {"remote_pcb"}}
        for q in b["posts"]:
            r = q["od"] / 2
            for p in solid:
                if p["name"] in carries.get(q["what"], set()):
                    continue
                if p["z0"] > q["z0"] + q["h"] + 0.01:
                    continue                 # part sits above the post top
                dx = max(abs(q["x"] - p["cx"]) - p["l"] / 2, 0)
                dy = max(abs(q["y"] - p["cy"]) - p["w"] / 2, 0)
                if math.hypot(dx, dy) < r - 0.01:
                    probs.append(f"{bn}: {q['what']} post at ({q['x']}, {q['y']}) hits {p['name']}")
    return probs, rep


if __name__ == "__main__":
    Lo = build()
    if "--check" in sys.argv:
        p, r = check(Lo)
        print("\n".join(r + p) or "ok")
        m, pd = Lo["main"], Lo["pod"]
        print(f"main {m['L']} x {m['W']} x {m['H']}  pod {pd['L']} x {pd['W']} x {pd['H']}  base {Lo['base']['L']} x {Lo['base']['W']}  stack {Lo['total_height']}")
        sys.exit(1 if p else 0)
    print(json.dumps(Lo, indent=1))
