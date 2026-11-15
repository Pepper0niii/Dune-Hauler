"""Involute spur gears and a rack as 2D outlines (shapely), plus a phase finder and a 2D mesh check.

Gears: tooth 0 centred on the +x axis, gear centre at the origin. Rack: teeth point toward -y, pitch line on y = 0,
a tooth GAP centred on x = 0.
"""
from math import cos, sin, tan, pi, acos, radians, sqrt

from shapely import affinity
from shapely.geometry import Polygon, Point

PA = radians(20.0)
ADD = 0.95          # addendum / module (a little tip relief)
DED = 1.30          # dedendum / module
BL = 0.05           # backlash: tooth thickness taken off each flank at the pitch circle


def inv(a):
    return tan(a) - a


def gear_outline(m, z, n_flank=14, n_tip=4):
    r = m * z / 2
    rb = r * cos(PA)
    ra = r + ADD * m
    rf = r - DED * m
    half_pitch = pi / z
    psi = (pi * m / 2 - 2 * BL) / (2 * r)          # half tooth angle at the pitch circle
    pts = []
    for k in range(z):
        c = 2 * pi * k / z
        # one tooth: right flank (going out), tip, left flank (going in), then the root arc to the next tooth
        r0 = max(rb, rf)
        flank = []
        for i in range(n_flank + 1):
            rho = r0 + (ra - r0) * i / n_flank
            a = acos(min(1.0, rb / rho))
            th = psi + inv(PA) - inv(a)
            flank.append((rho, th))
        if rf < rb:
            flank.insert(0, (rf, flank[0][1]))   # radial line below the base circle
        right = [(rho, c - th) for rho, th in flank]
        left = [(rho, c + th) for rho, th in reversed(flank)]
        th_tip = flank[-1][1]
        tip = [(ra, c - th_tip + 2 * th_tip * j / n_tip) for j in range(1, n_tip)]
        th_root = flank[0][1]
        root = [(rf, c + th_root + (2 * half_pitch - 2 * th_root) * j / n_tip) for j in range(1, n_tip)]
        for rho, t in right + tip + left + root:
            pts.append((rho * cos(t), rho * sin(t)))
    return Polygon(pts).buffer(0)


def rack_outline(m, x0, x1, back):
    """Rack from x0 to x1, pitch line y = 0, teeth tips at y = -ADD*m, body up to y = back (> 0)."""
    p = pi * m
    s = p / 2 - 2 * BL                               # tooth thickness at the pitch line
    ha, hf = ADD * m, DED * m
    t = tan(PA)
    pts = [(x0, back)]
    import math
    k0 = math.floor((x0 - p) / p)
    k1 = math.ceil((x1 + p) / p)
    prof = []
    for k in range(k0, k1 + 1):
        xc = (k + 0.5) * p                           # tooth centres; gaps at k * p (so a gap at x = 0)
        prof += [(xc - s / 2 - hf * t, hf), (xc - s / 2 + ha * t, -ha), (xc + s / 2 - ha * t, -ha), (xc + s / 2 + hf * t, hf)]
    body = Polygon([(x0, back), (x0, hf)] + [q for q in prof] + [(x1, hf), (x1, back)])
    poly = body.buffer(0)
    from shapely.geometry import box
    return poly.intersection(box(x0, -ha - 1, x1, back))


def place(poly, xy, deg):
    return affinity.translate(affinity.rotate(poly, deg, origin=(0, 0)), xy[0], xy[1])


def best_phase(fixed, moving_outline, xy, z, steps=360):
    """Rotation (deg) of moving_outline about its own centre, placed at xy, that overlaps `fixed` the least."""
    best = None
    pitch = 360.0 / z
    for i in range(steps):
        d = pitch * i / steps
        a = fixed.intersection(place(moving_outline, xy, d)).area
        if best is None or a < best[0] - 1e-12:
            best = (a, d)
    # centre of the zero-overlap window, so the backlash is shared
    zero = [pitch * i / steps for i in range(steps) if fixed.intersection(place(moving_outline, xy, pitch * i / steps)).area < 1e-9]
    if zero:
        # handle wrap-around of the window
        zs = sorted(zero)
        gaps = [(zs[(j + 1) % len(zs)] - zs[j]) % pitch for j in range(len(zs))]
        jmax = max(range(len(zs)), key=lambda j: gaps[j])
        start = zs[(jmax + 1) % len(zs)]
        width = (zs[jmax] - start) % pitch
        return (start + width / 2) % pitch, width
    return best[1], 0.0
