"""Small helpers shared by the CAD scripts: solids from numbers (build123d) and mesh tests (trimesh + manifold3d)."""
from math import radians

import numpy as np
from build123d import Align, Box, Cone, Cylinder, Plane, Polygon, Pos, RectangleRounded, Text, extrude

MIN = (Align.MIN, Align.MIN, Align.MIN)
CEN = (Align.CENTER, Align.CENTER, Align.MIN)
TOL = 1e-3          # mm^3 counted as touching, not overlapping


# ------------------------------------------------------------------------------------------------------ solids
def box(x0, x1, y0, y1, z0, z1):
    return Pos(x0, y0, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=MIN)


def cyl(x, y, z0, z1, d):
    return Pos(x, y, z0) * Cylinder(d / 2, z1 - z0, align=CEN)


def cone(x, y, z0, z1, d0, d1):
    return Pos(x, y, z0) * Cone(d0 / 2, d1 / 2, z1 - z0, align=CEN)


def poly_solid(shp, z0, z1):
    """shapely polygon (no holes) -> prism from z0 to z1."""
    from shapely.geometry.polygon import orient
    pts = list(orient(shp, 1.0).exterior.coords)[:-1]          # counter-clockwise: the face points +z
    face = Polygon(*pts, align=None)
    s = Pos(0, 0, z0) * extrude(face, z1 - z0, dir=(0, 0, 1))
    bb = s.bounding_box()
    assert abs(bb.min.Z - z0) < 1e-6 and abs(bb.max.Z - z1) < 1e-6, (bb.min.Z, bb.max.Z, z0, z1)
    return s


def rrect(x0, x1, y0, y1, z0, z1, r):
    sk = RectangleRounded(x1 - x0, y1 - y0, r)
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, z0) * extrude(sk, z1 - z0)


def face_text(s, size, origin, right, normal, depth, font):
    """Lettering on a vertical face: `right` = reading direction, `normal` = outward. Cut depth into the face."""
    t = extrude(Text(s, size, font_path=font, align=(Align.CENTER, Align.CENTER)), depth + 0.5)
    o = tuple(origin[k] - normal[k] * depth for k in range(3))
    return Plane(origin=o, x_dir=right, z_dir=normal) * t


# ------------------------------------------------------------------------------------------------------ meshes
def mesh(shape, tol=0.02):
    import trimesh
    v, f = shape.tessellate(tol, 0.2)
    m = trimesh.Trimesh(np.array([(p.X, p.Y, p.Z) for p in v]), np.array(f), process=True)
    m.merge_vertices()
    return m


def man(m):
    import manifold3d as mf
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(m.vertices, dtype=np.float32),
                               tri_verts=np.asarray(m.faces, dtype=np.uint32)))


def bounds_touch(a, b, pad=0.0):
    return np.all(a.bounds[0] - pad <= b.bounds[1]) and np.all(b.bounds[0] - pad <= a.bounds[1])


def overlap(a, b):
    """Volume (mm^3) shared by two closed meshes."""
    if not bounds_touch(a, b):
        return 0.0
    return (man(a) ^ man(b)).volume()


def rotz(m, x, y, deg):
    import trimesh
    T = trimesh.transformations.rotation_matrix(radians(deg), [0, 0, 1], [x, y, 0])
    return m.copy().apply_transform(T)


def shift(m, dx, dy=0, dz=0):
    return m.copy().apply_translation([dx, dy, dz])


def islands(m, step=0.1):
    """Slice a part in its print pose; a region that does not overlap the layer below (and is not on the plate) is an
    island: it would print in mid-air without supports. Returns [(z, area)]."""
    from shapely.geometry import Polygon as SP
    from shapely.ops import unary_union
    z0, z1 = m.bounds[0][2], m.bounds[1][2]
    zs = np.arange(z0 + step / 2, z1, step)
    secs = m.section_multiplane(plane_origin=[0, 0, 0], plane_normal=[0, 0, 1], heights=list(zs))
    prev, out = None, []
    for z, sec in zip(zs, secs):
        if sec is None:
            prev = None
            continue
        polys = [SP(p.exterior.coords, [h.coords for h in p.interiors]).buffer(0) for p in sec.polygons_full]
        if prev is not None:
            for p in polys:
                if p.area > 0.01 and p.intersection(prev).area < 1e-4:
                    out.append((round(float(z), 2), round(p.area, 3)))
        elif z > z0 + step:
            out.extend((round(float(z), 2), round(p.area, 3)) for p in polys if p.area > 0.01)
        prev = unary_union(polys) if polys else None
    return out
