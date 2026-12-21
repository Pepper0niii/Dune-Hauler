"""Print design v4: candidate top-view layouts for the flat base, checked and drawn before any CAD.

    python electronics-stack/tools/layout_v4_options.py        # checks each option, writes concept/v4-option-X.png

Tray frame: x = 0 at the tray centre, + toward the arm (front); y = 0 on the car's centre line, + to the car's left.
Component footprints come from dimensions.yaml; the positions below are the candidate design choices. The chosen
option moves to tools/layout_v4.py.
"""
import pathlib, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, FancyArrow

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from layout import load  # noqa: E402

D = load()
P, V4, car, CL = D["parts"], D["v4"], D["car"], D["clearances"]
GAP = CL["part_gap"]
TL, TW, RIM = V4["tray"]["length"], V4["tray"]["width"], V4["tray"]["rim"]
IX, IY = TL / 2 - RIM, TW / 2 - RIM                      # inner half sizes
OV = max(o["out"] for o in P["remote_pcb"]["overhang_left"])
LOW = {"fuse", "splitter", "dock", "switch", "buck"}      # parts the remote's overhang may pass above (overhang sits higher)

FOOT = {
    "hub": (P["hub_board"]["length"], P["hub_board"]["width"]),
    "remote": (P["remote_pcb"]["length"], P["remote_pcb"]["width"]),
    "pca": (P["pca9685"]["length"], P["pca9685"]["width"]),
    "buck": (P["buck"]["length"], P["buck"]["width"]),
    "fuse": (P["fuse_holder"]["length"], P["fuse_holder"]["diameter"]),
    "splitter": (P["lever_splitter"]["length"], P["lever_splitter"]["width"]),
    "dock": tuple(P["header_6pin"]["dock"][:2]),
    "switch": tuple(P["power_switch"]["body"][:2]),
}
COL = {"hub": "#2e7d32", "remote": "#1565c0", "pca": "#6a1b9a", "buck": "#e65100", "fuse": "#c62828",
       "splitter": "#ef6c00", "dock": "#00838f", "switch": "#424242"}


def part(name, kind, x0, y0, rot=False, label=None):
    a, c = FOOT[kind]
    lx, ly = (c, a) if rot else (a, c)
    return dict(name=name, kind=kind, x0=x0, y0=y0, x1=x0 + lx, y1=y0 + ly, label=label or name, extra=[])


def remote_overhang(r, side):
    """LED and slide-switch tab stick 10 mm out of one long edge (board y 45.5-50.5 and 60.5-65.5 from the K3 end)."""
    a = [(45.5, 50.5), (60.5, 65.5)]
    out = []
    for u0, u1 in a:
        if side == "-y":
            out.append(("overhang", r["x0"] + u0, r["y0"] - OV, r["x0"] + u1, r["y0"]))
        elif side == "-x":
            out.append(("overhang", r["x0"] - OV, r["y0"] + u0, r["x0"], r["y0"] + u1))
    r["extra"] += out


def pca_bent(p, end):
    """The channel-0 end's bent control header, about 15 mm wide, centred on the board."""
    b, h = P["pca9685"]["bent_header"], 7.6
    if end == "-y":
        p["extra"].append(("bent header", (p["x0"] + p["x1"]) / 2 - h, p["y0"] - b, (p["x0"] + p["x1"]) / 2 + h, p["y0"]))
    elif end == "+y":
        p["extra"].append(("bent header", (p["x0"] + p["x1"]) / 2 - h, p["y1"], (p["x0"] + p["x1"]) / 2 + h, p["y1"] + b))
    elif end == "-x":
        p["extra"].append(("bent header", p["x0"] - b, (p["y0"] + p["y1"]) / 2 - h, p["x0"], (p["y0"] + p["y1"]) / 2 + h))


def common_rear():
    """Hub in the rear-right corner: USB-C at the rear rim, ports facing forward, 5 V terminal on its left edge."""
    hub = part("hub", "hub", -IX + 0.5, -IY + 0.5, label="HUB perfboard\nESP32 · MPU-6050 · 4 optos")
    return hub


def c(p):
    return ((p["x0"] + p["x1"]) / 2, (p["y0"] + p["y1"]) / 2)


def hub_term(hub):
    """5 V screw terminal on the hub's left long edge, near its front corner (ASSEMBLY-GUIDE stage 3)."""
    return (hub["x1"] - 12.0, hub["y1"] - 3.0)


def routes_A(A, hub):
    r, dock, pca, sp, sm, buck, fuse, sw = A[1:]
    ht = hub_term(hub)
    return [
        ("power", [(fuse["x0"] - 3, IY + 4), (fuse["x0"] - 3, c(fuse)[1]), (fuse["x0"], c(fuse)[1])]),
        ("power", [(fuse["x1"], c(fuse)[1]), (c(sw)[0], c(fuse)[1]), (c(sw)[0], sw["y1"])]),
        ("power", [(sw["x0"], c(sw)[1]), (pca["x0"] - 1.5, c(sw)[1]), (pca["x0"] - 1.5, buck["y1"] + 1.6), (c(buck)[0], buck["y1"] + 1.6), (c(buck)[0], buck["y1"])]),
        ("5 V", [(c(buck)[0], buck["y0"]), (c(buck)[0], sp["y0"] + 4)]),
        ("5 V", [(sm["x0"], c(sm)[1]), (hub["x1"] + 1.5, c(sm)[1]), (hub["x1"] + 1.5, ht[1]), (ht[0], ht[1])]),
        ("5 V", [(sm["x1"], c(sm)[1] + 4), (pca["x0"] + 4, c(sm)[1] + 4), (pca["x0"] + 4, 0.0)]),
        ("logic", [(hub["x1"] - 3, -6.0), (c(pca)[0], -6.0), (c(pca)[0], pca["y0"] + 2)]),
        ("logic", [(hub["x1"] - 3, 2.0), (hub["x1"] + 1.5, 2.0), (hub["x1"] + 1.5, r["y0"] - 9), (c(dock)[0], r["y0"] - 9), (c(dock)[0], dock["y0"])]),
        ("logic", [(dock["x0"], c(dock)[1]), (r["x1"], c(dock)[1])]),
        ("servo", [(pca["x1"] - 3, pca["y0"] + 9.5), (IX + 4, pca["y0"] + 9.5)]),
    ]


def routes_B(B, hub):
    r, dock, pca, sp, sm, buck, fuse, sw = B[1:]
    ht = hub_term(hub)
    return [
        ("power", [(fuse["x0"] - 3, IY + 4), (fuse["x0"] - 3, c(fuse)[1]), (fuse["x0"], c(fuse)[1])]),
        ("power", [(fuse["x1"], c(fuse)[1]), (c(sw)[0], c(fuse)[1]), (c(sw)[0], sw["y1"])]),
        ("power", [(c(sw)[0] - 2, sw["y0"]), (c(sw)[0] - 2, buck["y1"])]),
        ("5 V", [(buck["x0"], c(buck)[1]), (hub["x1"] + 1.5, c(buck)[1]), (hub["x1"] + 1.5, sp["y0"] + 4)]),
        ("5 V", [(hub["x1"] + 1.5, ht[1]), (ht[0], ht[1])]),
        ("5 V", [(sm["x1"], c(sm)[1]), (pca["x0"] + 4, c(sm)[1])]),
        ("logic", [(hub["x1"] - 3, 3.0), (c(pca)[0], 3.0), (c(pca)[0], pca["y1"] - 2)]),
        ("logic", [(hub["x1"] - 3, 6.0), (hub["x1"] - 3, hub["y1"] + 2), (hub["x1"] + 1.5, hub["y1"] + 2), (hub["x1"] + 1.5, r["y0"] - 9), (c(dock)[0], r["y0"] - 9), (c(dock)[0], dock["y0"])]),
        ("logic", [(dock["x0"], c(dock)[1]), (r["x1"], c(dock)[1])]),
        ("servo", [(pca["x1"] - 3, pca["y0"] + 9.5), (IX + 4, pca["y0"] + 9.5)]),
    ]


def routes_C(C, hub):
    pca, sp, sm, r, dock, sw, fuse, buck = C[1:]
    ht = hub_term(hub)
    spine = hub["y1"] + 6.0
    return [
        ("power", [(-IX - 4, c(fuse)[1]), (fuse["x0"], c(fuse)[1])]),
        ("power", [(fuse["x1"], c(fuse)[1]), (sw["x0"], c(fuse)[1])]),
        ("power", [(c(sw)[0], sw["y0"]), (c(sw)[0], c(buck)[1]), (buck["x1"], c(buck)[1])]),
        ("5 V", [(buck["x0"], c(buck)[1]), (-IX + 3, c(buck)[1]), (-IX + 3, spine), (hub["x1"] + 1.5, spine), (hub["x1"] + 1.5, sp["y0"] + 4)]),
        ("5 V", [(ht[0], spine), (ht[0], ht[1])]),
        ("5 V", [(sm["x1"], c(sm)[1]), (pca["x0"] + 4, c(sm)[1])]),
        ("logic", [(hub["x1"] - 3, 3.0), (c(pca)[0], 3.0), (c(pca)[0], pca["y1"] - 2)]),
        ("logic", [(hub["x1"] - 3, 6.0), (hub["x1"] - 3, spine + 4), (c(dock)[0], spine + 4), (c(dock)[0], dock["y0"])]),
        ("logic", [(dock["x1"], c(dock)[1]), (r["x0"], c(dock)[1])]),
        ("servo", [(pca["x1"] - 3, pca["y0"] + 9.5), (IX + 4, pca["y0"] + 9.5)]),
    ]


def options():
    O = {}
    hub = common_rear()
    usb_y = hub["y0"] + P["hub_board"]["esp_across"]

    # ---------------- A: front showcase
    A = [dict(hub)]
    r = part("remote", "remote", -IX + 4.6, IY - 0.5 - FOOT["remote"][1], label="car remote PCB")
    remote_overhang(r, "-y"); A.append(r)
    A.append(part("dock", "dock", r["x1"] + 3.0, r["y0"] + 3.0, rot=True, label="6-pin\nlink"))
    p = part("pca", "pca", IX - 0.5 - FOOT["pca"][1], -FOOT["pca"][0] / 2, rot=True, label="PCA9685\nraised on 4 pegs")
    pca_bent(p, "-y"); A.append(p)
    sx = hub["x1"] + GAP
    A.append(part("split +", "splitter", sx, -IY + 2.5, label="+5 V\nsplit"))
    A.append(part("split -", "splitter", sx, A[-1]["y1"] + GAP, label="GND\nsplit"))
    A.append(part("buck", "buck", sx, A[-1]["y1"] + 14.0, rot=True, label="BUCK\n5 V"))
    A.append(part("fuse", "fuse", r["x1"] + 16.0, IY - 0.5 - FOOT["fuse"][1], label="fuse"))
    A.append(part("switch", "switch", IX - FOOT["switch"][0], p["y1"] + 5.0, rot=False, label="switch"))
    A[-1]["x0"], A[-1]["x1"] = IX - FOOT["switch"][0], IX
    O["A"] = dict(title="A · Front showcase", blurb="PCA9685 centred at the front, raised, facing the arm. Hub at the rear, car remote along the left rim, power parts in a column between them.",
                  parts=A,
                  entries=[("battery lead", r["x1"] + 13.0, IY, "left"), ("servo leads", IX, p["y0"] + 9.5, "front"), ("USB-C", -IX, usb_y, "rear")],
                  channels=routes_A(A, hub))

    # ---------------- B: driver in the front-right corner, buck across the front
    B = [dict(hub)]
    r = part("remote", "remote", -IX + 4.6, IY - 0.5 - FOOT["remote"][1], label="car remote PCB")
    remote_overhang(r, "-y"); B.append(r)
    B.append(part("dock", "dock", r["x1"] + 3.0, r["y0"] + 3.0, rot=True, label="6-pin\nlink"))
    p = part("pca", "pca", IX - 0.5 - FOOT["pca"][1], -IY + 0.5, rot=True, label="PCA9685\nraised")
    pca_bent(p, "+y"); B.append(p)
    B.append(part("split +", "splitter", sx, -IY + 2.5, label="+5 V\nsplit"))
    B.append(part("split -", "splitter", sx, B[-1]["y1"] + GAP, label="GND\nsplit"))
    B.append(part("buck", "buck", sx + 2.0, p["y1"] + P["pca9685"]["bent_header"] + GAP + 0.5, label="BUCK 5 V"))
    B.append(part("fuse", "fuse", r["x1"] + 16.0, IY - 0.5 - FOOT["fuse"][1], label="fuse"))
    B.append(part("switch", "switch", IX - FOOT["switch"][0], B[-2]["y1"] + GAP, label="switch"))
    O["B"] = dict(title="B · Corner driver", blurb="PCA9685 in the front-right corner, right where the servo leads come in. Buck across the front-left, power in rows; remote along the left rim.",
                  parts=B,
                  entries=[("battery lead", r["x1"] + 13.0, IY, "left"), ("servo leads", IX, p["y0"] + 9.5, "front"), ("USB-C", -IX, usb_y, "rear")],
                  channels=routes_B(B, hub))

    # ---------------- C: remote on show at the front
    C = [dict(hub)]
    p = part("pca", "pca", IX - 0.5 - FOOT["pca"][1], -IY + 0.5, rot=True, label="PCA9685\nraised")
    pca_bent(p, "+y"); C.append(p)
    C.append(part("split +", "splitter", sx, -IY + 2.5, label="+5 V\nsplit"))
    C.append(part("split -", "splitter", sx, C[-1]["y1"] + GAP, label="GND\nsplit"))
    r = part("remote", "remote", IX - 0.5 - FOOT["remote"][0], IY - 0.5 - FOOT["remote"][1], label="car remote PCB")
    remote_overhang(r, "-y"); C.append(r)
    C.append(part("dock", "dock", r["x0"] - GAP - FOOT["dock"][1], r["y0"] + 3.0, rot=True, label="6-pin\nlink"))
    C.append(part("switch", "switch", C[-1]["x0"] - GAP - FOOT["switch"][1], IY - FOOT["switch"][0], rot=True, label="sw"))
    C.append(part("fuse", "fuse", C[-1]["x0"] - GAP - FOOT["fuse"][0], IY - 0.5 - FOOT["fuse"][1], label="fuse"))
    C.append(part("buck", "buck", C[-1]["x0"], C[-1]["y0"] - GAP - 1.0 - FOOT["buck"][1], label="BUCK 5 V"))
    O["C"] = dict(title="C · Remote on show", blurb="Car remote across the front-left with its LED in view; power parts at the rear-left by the battery entry; PCA9685 in the front-right corner by the servo leads.",
                  parts=C,
                  entries=[("battery lead", -IX, IY - 6.5, "rear"), ("servo leads", IX, p["y0"] + 9.5, "front"), ("USB-C", -IX, usb_y, "rear")],
                  channels=routes_C(C, hub))
    return O


# ------------------------------------------------------------------ checks
def rects(opt):
    out = []
    for p in opt["parts"]:
        out.append((p["name"], p["kind"], p["x0"], p["y0"], p["x1"], p["y1"]))
        for e in p["extra"]:
            out.append((p["name"] + " " + e[0], p["kind"] + "+" + e[0], e[1], e[2], e[3], e[4]))
    return out


def check(opt):
    probs = []
    for n, k, x0, y0, x1, y1 in rects(opt):
        if "overhang" in k:
            continue        # overhangs may reach over the rim gap only if inside: checked below
        for side, v in (("rear", x0 + IX), ("front", IX - x1), ("right", y0 + IY), ("left", IY - y1)):
            lim = 0.0 if k == "switch" else 0.5
            if v < lim - 1e-6:
                probs.append(f"{n}: {v:.1f} mm to the {side} rim")
    R = rects(opt)
    for i in range(len(R)):
        for j in range(i + 1, len(R)):
            a, b = R[i], R[j]
            if a[0].split()[0] == b[0].split()[0]:
                continue
            ka, kb = a[1].split("+"), b[1].split("+")
            over = ("overhang" in a[1] and kb[0] in LOW) or ("overhang" in b[1] and ka[0] in LOW)
            g = max(max(a[2], b[2]) - min(a[4], b[4]), max(a[3], b[3]) - min(a[5], b[5]))
            need = 0.0 if over else GAP
            if g < need - 1e-6:
                probs.append(f"{a[0]} / {b[0]}: gap {g:.1f} mm (needs {need:.0f})")
    return probs


# ------------------------------------------------------------------ drawing
def draw(key, opt, path):
    fig, ax = plt.subplots(figsize=(8.6, 8.0), dpi=150)
    ax.set_aspect("equal")
    # car context, in the tray frame: tray front edge sits arm_base_gap behind the arm base
    xd = lambda xdeck: xdeck - (car["deck"]["length"] - car["arm_base_gap"] - TL / 2)
    dl, dw = car["deck"]["length"], car["deck"]["width"]
    ax.add_patch(Rectangle((xd(0), -dw / 2), dl, dw, fc="#f3efe6", ec="#b9ad94", lw=1.0, ls="--", zorder=0))
    b = car["bump_rect"]
    ax.add_patch(Rectangle((xd(b["x_from_rear"]), -b["width"] / 2), b["length"], b["width"], fc="none", ec="#cbbfa6", lw=0.8, ls=":", zorder=0))
    ax.add_patch(Rectangle((xd(dl), -dw / 2 - 8), 14, dw + 16, fc="#d7ccc8", ec="#8d6e63", lw=1, zorder=0))
    ax.text(xd(dl) + 7, 0, "ARM BASE", rotation=90, ha="center", va="center", fontsize=7, color="#5d4037")
    g = car["rear_tire_gap"] / 2
    for sgn in (1, -1):
        ax.plot([-TL / 2 - 30, xd(car["rear_axle_x"]) + 40], [sgn * g, sgn * g], color="#777", lw=1.2, ls="-.", zorder=0)
        ax.fill_between([-TL / 2 - 30, xd(car["rear_axle_x"]) + 40], sgn * g, sgn * (g + 14), color="#ddd", hatch="////", ec="#999", lw=0, zorder=0)
        ax.text(-TL / 2 - 28, sgn * (g + 7), "rear tyre (inner face)", fontsize=6.5, color="#555", va="center")
    # tray
    ax.add_patch(FancyBboxPatch((-TL / 2 + V4["tray"]["corner_r"], -TW / 2 + V4["tray"]["corner_r"]), TL - 2 * V4["tray"]["corner_r"], TW - 2 * V4["tray"]["corner_r"],
                                boxstyle=f"round,pad={V4['tray']['corner_r']}", fc="#fafafa", ec="#212121", lw=2.0, zorder=1))
    ax.add_patch(Rectangle((-IX, -IY), 2 * IX, 2 * IY, fc="none", ec="#9e9e9e", lw=0.6, zorder=1))
    # deck outline over the tray, so the overhang shows
    ax.add_patch(Rectangle((xd(0), -dw / 2), dl, dw, fc="none", ec="#a1887f", lw=1.0, ls=(0, (5, 3)), zorder=6))
    ax.text(xd(0) + 1.5, -dw / 2 + 2, "deck edge", fontsize=6.5, color="#8d6e63", zorder=6)
    # wire routes (channels are modelled along these after the pick)
    cc = {"power": "#e53935", "5 V": "#fb8c00", "logic": "#1e88e5", "servo": "#8e24aa"}
    for kind, pts in opt["channels"]:
        xs, ys = zip(*pts)
        ax.plot(xs, ys, color=cc[kind], lw=2.6, alpha=0.95, solid_capstyle="round", zorder=2.5)
    # parts
    for p in opt["parts"]:
        k = p["kind"]
        ax.add_patch(FancyBboxPatch((p["x0"], p["y0"]), p["x1"] - p["x0"], p["y1"] - p["y0"], boxstyle="round,pad=0,rounding_size=1.2",
                                    fc=COL[k], ec="black", lw=0.8, alpha=0.88 if k != "pca" else 0.95, zorder=3))
        if k == "pca":
            for hx, hy in P["pca9685"]["holes"]:
                pass
        for e in p["extra"]:
            ax.add_patch(Rectangle((e[1], e[2]), e[3] - e[1], e[4] - e[2], fc=COL[k], ec="black", lw=0.5, alpha=0.35, hatch="....", zorder=3))
        fs = 7.2 if k in ("hub", "remote", "pca", "buck") else 6.0
        rot = 90 if (p["y1"] - p["y0"]) > 1.6 * (p["x1"] - p["x0"]) and k not in ("hub",) else 0
        ax.text((p["x0"] + p["x1"]) / 2, (p["y0"] + p["y1"]) / 2, p["label"], ha="center", va="center", fontsize=fs, color="white",
                rotation=rot, fontweight="bold", zorder=4)
    # entries
    for name, x, y, side in opt["entries"]:
        d = dict(front=(1, 0), rear=(-1, 0), left=(0, 1))[side]
        ax.annotate("", xy=(x, y), xytext=(x + 16 * d[0], y + 16 * d[1]), arrowprops=dict(arrowstyle="-|>", color="#111", lw=1.4), zorder=5)
        ax.text(x + 19 * d[0], y + 19 * d[1], name, ha="center" if side == "left" else ("left" if side == "front" else "right"), va="center", fontsize=7.5, zorder=5)
    ax.set_xlim(-TL / 2 - 40, TL / 2 + 40)
    ax.set_ylim(-TW / 2 - 34, TW / 2 + 34)
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(f"{opt['title']}   (tray {TL:.0f} x {TW:.0f} mm, top view, arm to the right)", fontsize=11, fontweight="bold")
    fig.text(0.5, 0.045, opt["blurb"] + "\nWire routes become 8 mm grooves sunk into the floor; they may pass under the hub (6 mm up on corner ledges) and under the raised PCA9685.", ha="center", fontsize=8.3, wrap=True)
    leg = [plt.Line2D([0], [0], color=c, lw=2.4, label=f"{k} wires") for k, c in cc.items()]
    ax.legend(handles=leg, loc="lower left", fontsize=7, frameon=False, ncol=4, bbox_to_anchor=(0.0, -0.02))
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    bad = 0
    for k, o in options().items():
        pr = check(o)
        print(k, o["title"], "ok" if not pr else "")
        for x in pr:
            print("   ", x)
        bad += bool(pr)
        draw(k, o, ROOT / "concept" / f"v4-option-{k}.png")
    sys.exit(1 if bad else 0)
