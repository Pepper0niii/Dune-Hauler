"""Work out the box sizes and where every part sits, from dimensions.yaml only.

    python electronics-stack/tools/layout.py          # prints the layout as JSON
    from layout import build; L = build()             # used by check_dimensions.py and build_concept.py

Box frame (each box): x = 0 at the box centre, + toward the arm (front); y = 0 on the centre line, + to the car's left;
z = 0 at the outside of the box floor, + up. Car frame: see dimensions.yaml. Every part is a box: centre (cx, cy),
bottom z0, size l (along x) x w (along y) x h. Holes in walls: wall name, centre (u, v) on the wall, size; u runs along
the wall (x for the side walls, y for the front and rear walls), v is height above the outside of the floor.
"""
import json, pathlib, sys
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
    P, C, car = D["parts"], D["clearances"], D["car"]
    g, T = C["part_gap"], C["wall"]
    bat, esp, pca, buck, mpu = P["battery"], P["esp32"], P["pca9685"], P["buck"], P["mpu6050"]
    rem, opto = P["remote_pcb"], P["opto_board"]

    # ---------------- main box ----------------
    # Front zone: PCA9685 stands upright behind the front wall, components toward the wall, servo pins out of a window.
    pca_face = pca["tallest_part"] + 1.0            # wall inner face -> PCB component face
    pca_zone = pca_face + 1.6 + 1.6 + g             # + PCB + solder tails + wire room
    # Row A (car left): battery, then a rear bay for the switch, the 6-pin header and the car lead.
    rear_bay = 14.0
    row_a_len = rear_bay + bat["length"] + g
    # Row B (car right): ESP32 carrier (USB to the rear wall), then the buck.
    row_b_len = g + esp["carrier_length"] + g + buck["length"] + g
    row_a_w, row_b_w = bat["width"], max(esp["carrier_width"], buck["width"])
    in_l = pca_zone + max(row_a_len, row_b_len)
    in_w = max(g + row_a_w + g + row_b_w + g, pca["length"] + 2 * g)
    carrier_stack = 2.0 + 1.6 + esp["female_header_height"] + esp["pcb"] + 3.1      # standoff, perf, header, ESP, can
    in_h = max(2.0 + pca["width"] + 1.0, bat["height"] + 1.0, carrier_stack + 1.0, buck["height"] + 3.0 + 1.0)
    ML, MW, MH = in_l + 2 * T, in_w + 2 * T, in_h + T
    x_in0, x_in1, y_in0, y_in1 = -ML / 2 + T, ML / 2 - T, -MW / 2 + T, MW / 2 - T
    ya = y_in1 - g - row_a_w / 2                    # row A centre
    yb = y_in0 + g + row_b_w / 2                    # row B centre
    x_rows_end = x_in1 - pca_zone                   # rows end where the PCA zone starts

    parts = []
    def put(name, kind, cx, cy, z0, l, w, h, **kw):
        parts.append(dict(name=name, kind=kind, cx=round(cx, 2), cy=round(cy, 2), z0=round(z0, 2), l=l, w=w, h=h, **kw))

    put("battery", "battery", x_rows_end - g - bat["length"] / 2, ya, T, bat["length"], bat["width"], bat["height"],
        leads="rear")
    cx_carrier = x_in0 + g + esp["carrier_length"] / 2
    put("esp_carrier", "carrier", cx_carrier, yb, T + 2.0, esp["carrier_length"], esp["carrier_width"], 1.6)
    esp_z = T + 2.0 + 1.6 + esp["female_header_height"]
    # USB face 0.5 mm inside the rear wall, so a USB-C plug reaches through the 2.4 mm wall
    put("esp32", "esp32", x_in0 + 0.5 + esp["usb_overhang"] + esp["length"] / 2, yb, esp_z,
        esp["length"], esp["width"], esp["pcb"] + 3.1, usb="rear", usb_overhang=esp["usb_overhang"])
    put("mpu6050", "mpu", cx_carrier + 4, yb, T + 2.0 + 1.6, mpu["length"], mpu["width"], 2.5, future=True)
    put("buck", "buck", x_rows_end - g - buck["length"] / 2, yb, T + 3.0, buck["length"], buck["width"], buck["height"])
    pca_x = x_in1 - pca_face - 1.6 / 2               # PCB mid-plane
    pca_zc = T + 2.0 + pca["width"] / 2              # board centre height
    put("pca9685", "pca_upright", pca_x - 0.8 + pca_face / 2, 0.0, T + 2.0, pca_face + 1.6, pca["length"], pca["width"],
        pcb_x=round(pca_x, 2), zc=round(pca_zc, 2))
    sw_y, hdr_y = ya - 9.0, ya + 6.0
    put("switch", "switch", x_in0 + 5.0, sw_y, T + 6.0, 10.0, 8.0, 13.0)
    put("header_main", "header6", x_in0 + 1.3, hdr_y, T + 21.0, 2.6, 15.4, 2.6)

    # PCA pins: rows (board y) become heights, the pin edge at the bottom; channels run along y (car right to left).
    rows = [pca_zc + r for r in pca["pin_rows_y"]]                  # GND, V+, PWM heights
    ch_y = []
    for gx in pca["pin_groups_x"]:
        for k in range(4):
            ch_y.append(round(-pca["length"] / 2 + gx + k * 2.54, 3))
    port_u0, port_u1 = ch_y[0] - 2.54, ch_y[-1] + 2.54
    holes = [
        dict(wall="front", kind="rect", u=(port_u0 + port_u1) / 2, v=(rows[0] + rows[2]) / 2, w=port_u1 - port_u0, h=10.0, what="servo port CH0-15"),
        dict(wall="rear", kind="rect", u=yb, v=esp_z + esp["pcb"] + 1.6, w=11.0, h=5.5, what="USB-C"),
        dict(wall="rear", kind="rect", u=hdr_y, v=T + 21.0, w=17.5, h=4.5, what="6-pin interface"),
        dict(wall="rear", kind="round", u=sw_y, v=T + 12.5, w=6.2, h=6.2, what="power switch"),
        dict(wall="rear", kind="slot", u=ya + 12.0, v=T + 6.0, w=7.0, h=7.0, what="car power lead"),
    ]
    vents = [
        dict(wall="right", u0=x_rows_end - g - buck["length"], u1=x_rows_end - g, v0=T + 4, v1=MH - 4, what="over the buck"),
        dict(wall="left", u0=x_rows_end - g - bat["length"] + 10, u1=x_rows_end - g - 10, v0=T + 21, v1=MH - 3, what="decor"),
        dict(wall="front", u0=port_u0 + 6, u1=port_u1 - 6, v0=rows[2] + 9, v1=MH - 3, what="over the PCA9685"),
    ]
    main = dict(L=round(ML, 2), W=round(MW, 2), H=round(MH, 2), T=T, parts=parts, holes=holes, vents=vents,
                pca=dict(rows=[round(r, 2) for r in rows], ch_y=ch_y, pcb_x=round(pca_x, 2), face=pca_face),
                cover_vents=dict(x0=x_rows_end - g - buck["length"], x1=x_rows_end - g, y0=yb - row_b_w / 2, y1=yb + row_b_w / 2))

    # ---------------- remote box (same footprint) ----------------
    r_in_h = max(opto["height"] + opto["parts_above"], rem["height_max"]) + 1.0
    RH = r_in_h + T
    rparts = []
    def rput(name, kind, cx, cy, z0, l, w, h, **kw):
        rparts.append(dict(name=name, kind=kind, cx=round(cx, 2), cy=round(cy, 2), z0=round(z0, 2), l=l, w=w, h=h, **kw))
    rput("opto_board", "breadboard", x_in0 + g + opto["length"] / 2 + 6, ya - (row_a_w - opto["width"]) / 2 + 0.0, T,
         opto["length"], opto["width"], opto["height"])
    rput("remote_pcb", "remote", x_in1 - g - rem["length"] / 2, yb + 4, T + 2.0, rem["length"], rem["width"], rem["height_max"] - 2.0)
    rput("header_remote", "header6", x_in0 + 1.3, hdr_y, T + 10.0, 2.6, 15.4, 2.6)
    remote = dict(L=main["L"], W=main["W"], H=round(RH, 2), T=T, parts=rparts,
                  holes=[dict(wall="rear", kind="rect", u=hdr_y, v=T + 10.0, w=17.5, h=4.5, what="6-pin interface")],
                  vents=[dict(wall="left", u0=-40, u1=40, v0=T + 5, v1=RH - 4, what="decor"),
                         dict(wall="right", u0=-40, u1=40, v0=T + 5, v1=RH - 4, what="decor")])

    # ---------------- base and placement on the car ----------------
    deck, br = car["deck"], car["bump_rect"]
    base_under = br["height"] + C["over_bump"]
    tab_r = 5.5
    tabs = [[sx * (ML / 2 - 12), sy * (MW / 2 + 4.0)] for sx in (1, -1) for sy in (1, -1)]
    flat_in, flat_out = br["width"] / 2, deck["width"] / 2      # flat strips beside the lid
    base = dict(under=base_under, plate=4.0, top=round(base_under + 4.0, 2), L=round(ML, 2), W=round(MW + 2 * (4.0 + tab_r), 2),
                rail_y=[round(flat_in + 1.5, 2), round(flat_out - 1.0, 2)], tabs=tabs, tab_r=tab_r,
                tie_x=[round(-ML / 4, 1), round(ML / 4, 1)])
    stack_x = deck["length"] / 2                                 # box centre over the middle of the deck
    cover_t = 3.0
    return dict(main=main, remote=remote, base=base, cover_t=cover_t, stack_x=stack_x, car=car,
                total_height=round(base["top"] + MH + RH + cover_t, 1))


def check(Lo):
    """Return (problems, report lines): parts overlapping or outside the walls."""
    probs, rep = [], []
    for bn in ("main", "remote"):
        b = Lo[bn]
        x0, x1, y0, y1, z1 = -b["L"] / 2 + b["T"], b["L"] / 2 - b["T"], -b["W"] / 2 + b["T"], b["W"] / 2 - b["T"], b["H"]
        solid = [p for p in b["parts"] if p["kind"] not in ("header6",)]
        for p in solid:
            bx = (p["cx"] - p["l"] / 2, p["cx"] + p["l"] / 2, p["cy"] - p["w"] / 2, p["cy"] + p["w"] / 2, p["z0"] + p["h"])
            gaps = dict(rear=bx[0] - x0, front=x1 - bx[1], right=bx[2] - y0, left=y1 - bx[3], top=z1 - bx[4])
            rep.append(f"{bn:6} {p['name']:12} gaps " + " ".join(f"{k} {v:5.1f}" for k, v in gaps.items()))
            for k, v in gaps.items():
                if v < -0.01:
                    probs.append(f"{bn}: {p['name']} goes {-v:.1f} mm through the {k}")
        for i, a in enumerate(solid):
            for c in solid[i + 1:]:
                if {a["kind"], c["kind"]} in ({"carrier", "esp32"}, {"carrier", "mpu"}, {"esp32", "mpu"}):
                    continue                                     # stacked on purpose
                ox = min(a["cx"] + a["l"] / 2, c["cx"] + c["l"] / 2) - max(a["cx"] - a["l"] / 2, c["cx"] - c["l"] / 2)
                oy = min(a["cy"] + a["w"] / 2, c["cy"] + c["w"] / 2) - max(a["cy"] - a["w"] / 2, c["cy"] - c["w"] / 2)
                oz = min(a["z0"] + a["h"], c["z0"] + c["h"]) - max(a["z0"], c["z0"])
                if ox > 0 and oy > 0 and oz > 0:
                    probs.append(f"{bn}: {a['name']} and {c['name']} overlap")
    return probs, rep


if __name__ == "__main__":
    Lo = build()
    if "--check" in sys.argv:
        p, r = check(Lo)
        print("\n".join(r + p) or "ok")
        sys.exit(1 if p else 0)
    print(json.dumps(Lo, indent=1))
