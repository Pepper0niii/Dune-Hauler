"""Project Clamp v11 pattern language: S-curved diamonds on flat panels, crossing-spiral rosettes on round parts.

Both return a list of shapely Polygons (the windows to cut). Webs stay >= 3 mm and every window has rounded corners,
so TR300 (brittle, notch-sensitive) never sees a sharp inside corner.
"""
import math

import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union


def _geoms(g):
    if g is None or g.is_empty:
        return []
    return list(g.geoms) if hasattr(g, "geoms") else [g]


def _clean(holes, round_r, min_area, min_width=1.6):
    out = []
    for h in holes:
        for g in _geoms(h):
            if g.geom_type != "Polygon" or g.area < min_area:
                continue
            r = min(round_r, max(0.3, 0.42 * math.sqrt(g.area / math.pi)))
            g = g.buffer(-r, quad_segs=10).buffer(r, quad_segs=10)
            for gg in _geoms(g):
                if gg.geom_type == "Polygon" and gg.area >= min_area and not gg.buffer(-min_width / 2).is_empty:
                    out.append(gg.simplify(0.03))
    return out


def principal_angle(poly):
    """Direction (deg) of the long side of the polygon's minimum rotated rectangle."""
    rect = poly.minimum_rotated_rectangle
    c = list(rect.exterior.coords)
    e1 = (c[1][0] - c[0][0], c[1][1] - c[0][1])
    e2 = (c[2][0] - c[1][0], c[2][1] - c[1][1])
    e = e1 if math.hypot(*e1) >= math.hypot(*e2) else e2
    a = math.degrees(math.atan2(e[1], e[0]))
    return ((a + 90) % 180) - 90


def s_diamond(region, keep=None, pitch=10.5, web=3.0, rim=3.5, angle=58.0, amp=0.07, round_r=1.8,
              min_area=9.0, axis=None, centre=None):
    """S-curved diamond lattice (the silicone pad motif; style C on the v11 style board).

    Two families of wavy struts, `pitch` apart, cross at +-angle/2 about `axis`; each strut carries a gentle sine
    (amplitude amp x cell edge). The lattice is centred on the region so the pattern sits symmetrically."""
    allowed = region.buffer(-rim)
    if keep is not None and not keep.is_empty:
        allowed = allowed.difference(keep)
    if allowed.is_empty:
        return []
    axis = principal_angle(region) if axis is None else axis
    cx, cy = centre if centre is not None else (region.centroid.x, region.centroid.y)
    x0, y0, x1, y1 = region.bounds
    L = math.hypot(x1 - x0, y1 - y0) + 4 * pitch
    seg = pitch / math.sin(math.radians(angle))
    ts = np.linspace(-L / 2, L / 2, max(40, int(L / 0.5)))
    lines = []
    for sgn in (1, -1):
        th = math.radians(axis + sgn * angle / 2)
        u = (math.cos(th), math.sin(th))
        nrm = (-u[1], u[0])
        for k in range(-int(L / pitch) - 1, int(L / pitch) + 2):
            w = [k * pitch + amp * seg * math.sin(2 * math.pi * t / seg) for t in ts]
            lines.append(LineString([(cx + t * u[0] + wi * nrm[0], cy + t * u[1] + wi * nrm[1]) for t, wi in zip(ts, w)]))
    struts = unary_union([ln.buffer(web / 2, quad_segs=6) for ln in lines])
    return _clean(_geoms(allowed.difference(struts)), round_r, min_area, min_width=1.2)


def rosette(region, keep=None, centre=(0.0, 0.0), arms=8, twist=0.8, r0=5.0, web=3.0, rim=2.5, round_r=1.6,
            min_area=4.0):
    """Two families of logarithmic spirals crossing (a sunflower head): petals that grow outward."""
    allowed = region.buffer(-rim)
    if keep is not None and not keep.is_empty:
        allowed = allowed.difference(keep.buffer(rim * 0.8))
    if allowed.is_empty:
        return []
    x0, y0, x1, y1 = region.bounds
    R = max(abs(x0 - centre[0]), abs(x1 - centre[0]), abs(y0 - centre[1]), abs(y1 - centre[1])) * 1.5
    lines = []
    for sgn in (1, -1):
        for i in range(arms):
            pts = []
            for r in np.geomspace(r0, R, 160):
                th = 2 * math.pi * i / arms + sgn * twist * math.log(r / r0)
                pts.append((centre[0] + r * math.cos(th), centre[1] + r * math.sin(th)))
            lines.append(LineString(pts))
    struts = unary_union([ln.buffer(web / 2, quad_segs=8) for ln in lines] + [Point(centre).buffer(r0 + web / 2)])
    return _clean(_geoms(allowed.difference(struts)), round_r, min_area, min_width=1.4)


def rhombus(xc, zc, w, h, r=0.8):
    from shapely.geometry import Polygon
    return Polygon([(xc - w / 2, zc), (xc, zc + h / 2), (xc + w / 2, zc), (xc, zc - h / 2)]).buffer(-r).buffer(r, quad_segs=8)
