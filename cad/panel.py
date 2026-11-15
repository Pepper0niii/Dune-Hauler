"""Draw the top panel (what is engraved where) as docs/img/panel.svg, from params.py.

    python cad/panel.py
"""
import sys
from math import sin, cos, radians
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import params as P  # noqa: E402
import clamp_duo as C  # noqa: E402

S = 9.0                              # px per mm
M = 46                               # margin, px
X0, Y1 = P.BOX_X[0], P.BOX_Y[1]
W = (P.BOX_X[1] - P.BOX_X[0]) * S + 2 * M
H = (P.BOX_Y[1] - P.BOX_Y[0]) * S + 2 * M + 30
INK, BODY, LINE, YEL, RED, MUTED = "#1d2733", "#d9e0e7", "#5f7488", "#f4c430", "#e8443a", "#5b6878"


def X(x):
    return M + (x - X0) * S


def Y(y):
    return M + (Y1 - y) * S


def text(x, y, s, size, anchor="middle", fill=INK, weight="700", rot=None):
    """Engraved lettering: bold, dark. Notes that are NOT engraved: weight 400, grey italic."""
    t = f' transform="rotate({rot} {X(x):.1f} {Y(y):.1f})"' if rot is not None else ""
    st = ' font-style="italic"' if weight == "400" else ""
    return (f'<text x="{X(x):.1f}" y="{Y(y):.1f}" font-size="{size * S:.1f}" text-anchor="{anchor}" '
            f'dominant-baseline="central" fill="{fill}" font-weight="{weight}"{st}{t}>{s}</text>')


def main():
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" width="{W:.0f}" height="{H:.0f}" '
         f'font-family="DejaVu Sans, Verdana, sans-serif">',
         f'<rect width="100%" height="100%" fill="#ffffff"/>',
         f'<rect x="{X(P.BOX_X[0]):.1f}" y="{Y(P.BOX_Y[1]):.1f}" width="{(P.BOX_X[1] - P.BOX_X[0]) * S:.1f}" '
         f'height="{(P.BOX_Y[1] - P.BOX_Y[0]) * S:.1f}" rx="{P.CORNER * S:.1f}" fill="{BODY}" stroke="{LINE}" stroke-width="2"/>']
    for i in range(2):
        ym = P.MOD_Y[i]
        ly = ym + P.LANE_Y
        # slot and its scale
        o.append(f'<rect x="{X(P.LANE_X[0] + 1.6):.1f}" y="{Y(ly + P.SLOT_W / 2):.1f}" width="{(P.LANE_X[1] - P.LANE_X[0] - 3.2) * S:.1f}" '
                 f'height="{P.SLOT_W * S:.1f}" fill="#2a323c"/>')
        for us in range(1000, 2001, 50):
            x = P.x_of_us(us)
            big = us % 250 == 0
            h = 2.4 if big else 1.3
            y0 = ly - P.SLOT_W / 2 - 0.5
            o.append(f'<line x1="{X(x):.1f}" y1="{Y(y0):.1f}" x2="{X(x):.1f}" y2="{Y(y0 - h):.1f}" stroke="{INK}" '
                     f'stroke-width="{2 if big else 1.2}"/>')
            if big:
                o.append(text(x, ly - P.SLOT_W / 2 - 4.2, str(P.label_us(us)), 1.8))
        o.append(text(P.x_of_us(2000) + 5.0, ly - P.SLOT_W / 2 - 4.2, "us", 1.8))
        # sliders at 1150 / 1850 and the fin at 1300 (example)
        for kind, us in (("min", 1150), ("max", 1850)):
            xs = P.x_of_us(us) - P.FIN_X / 2 if kind == "min" else P.x_of_us(us) + P.FIN_X / 2
            sgn = 1 if kind == "min" else -1
            pts = [(xs - sgn * P.SL_L, ly - P.PAD_Y / 2), (xs, ly - P.PAD_Y / 2), (xs + sgn * P.TIP, ly),
                   (xs, ly + P.PAD_Y / 2), (xs - sgn * P.SL_L, ly + P.PAD_Y / 2)]
            o.append('<polygon points="' + " ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in pts) +
                     f'" fill="{YEL}" stroke="#9c7b10" stroke-width="1.2"/>')
            o.append(text(xs - sgn * P.SL_L / 2, ly, kind.upper(), 1.6, fill="#5a4600", weight="400"))
        xf = P.x_of_us(1300)
        o.append(f'<rect x="{X(xf - 0.7):.1f}" y="{Y(ly + P.FIN_Y / 2):.1f}" width="{1.4 * S:.1f}" height="{P.FIN_Y * S:.1f}" fill="{RED}"/>')
        # LEDs
        for name, (lx, lyy) in zip(P.LED_NAMES, P.LED_XY):
            x, y = lx, lyy + ym
            o.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="{(C.CB_PIPE / 2) * S:.1f}" fill="#f6f8fa" stroke="{LINE}" stroke-width="1.5"/>')
            o.append(text(x, y + 3.2, name, 1.8))
        # button
        bx, by = P.BTN_XY[0], P.BTN_XY[1] + ym
        o.append(f'<circle cx="{X(bx):.1f}" cy="{Y(by):.1f}" r="{3.2 * S:.1f}" fill="{RED}"/>')
        o.append(text(bx, by - 4.6, "SELECT", 1.9))
        # knob and its end ticks
        kx, ky = P.KNOB_XY[0], P.KNOB_XY[1] + ym
        for us in (1000, 2000):
            a = radians(C.angles(us)["knob"])
            r0, r1 = P.KNOB_D / 2 + 1.6, P.KNOB_D / 2 + 3.0
            o.append(f'<line x1="{X(kx - r0 * sin(a)):.1f}" y1="{Y(ky + r0 * cos(a)):.1f}" x2="{X(kx - r1 * sin(a)):.1f}" '
                     f'y2="{Y(ky + r1 * cos(a)):.1f}" stroke="{INK}" stroke-width="2"/>')
            o.append(text(kx - (r1 + 2.2) * sin(a), ky + (r1 + 2.2) * cos(a), str(P.label_us(us)), 1.5, fill=MUTED, weight="400"))
        o.append(f'<circle cx="{X(kx):.1f}" cy="{Y(ky):.1f}" r="{(P.KNOB_D / 2 + 1) * S:.1f}" fill="{YEL}" stroke="#9c7b10" stroke-width="1.5"/>')
        o.append(f'<line x1="{X(kx):.1f}" y1="{Y(ky + 4):.1f}" x2="{X(kx):.1f}" y2="{Y(ky + P.KNOB_D / 2):.1f}" stroke="{INK}" stroke-width="3"/>')
        o.append(text(kx, ky - 3.2, "CW = shorter" if P.SCALE_REVERSED else "CW = longer", 1.3, fill="#5a4600", weight="400"))
        o.append(text(-7.0, ym + 4.0, P.MODULES[i], 6.5))
    # ends and front, as notes
    o.append(text((P.BOX_X[0] + P.BOX_X[1]) / 2, P.BOX_Y[0] - 2.6, "front: CLAMP DUO  /  ANALOG SERVO TESTER - HARD STOPS",
                  1.6, fill=MUTED, weight="400"))
    o.append(text(P.BOX_X[0] - 2.6, (P.BOX_Y[0] + P.BOX_Y[1]) / 2, "left end: OUT A, OUT B (S + -)", 1.6, fill=MUTED,
                  weight="400", rot=-90))
    o.append(text(P.BOX_X[1] + 2.6, (P.BOX_Y[0] + P.BOX_Y[1]) / 2, "right end: IN A, IN B 4.8-6V (- + S)", 1.6, fill=MUTED,
                  weight="400", rot=90))
    o.append(text((P.BOX_X[0] + P.BOX_X[1]) / 2, P.BOX_Y[1] + 2.6,
                  f"top view, {P.BOX_X[1] - P.BOX_X[0]:.1f} x {P.BOX_Y[1] - P.BOX_Y[0]:.1f} mm. Bold = engraved; grey italic = notes. Sliders at 1150 / 1850 us, fin at 1300 us",
                  1.5, fill=MUTED, weight="400"))
    o.append("</svg>")
    out = C.ROOT / "docs" / "img" / "panel.svg"
    out.write_text("\n".join(o))
    print("wrote", out)


if __name__ == "__main__":
    main()
