"""Chrono: everything round one dial, in the dial's own frame (the pot's axis at the origin, z as the deck frame).

    balance(lo, hi)      the balance with its MIN stop set to lo and its MAX stop to hi (the hairspring wound to fit)
    knob_body / crown / disc / driver
    latch_parts(kind)    a latch's fixed anchor + leaf springs, and its moving head + pad (part of the deck)
"""
from functools import lru_cache
from math import cos, sin, radians, degrees, atan2, hypot, pi

from build123d import Axis, Plane, Pos, Rot, fillet
from shapely.geometry import LineString, Polygon as SPoly, box as sbox
from shapely.ops import unary_union

import params as P
from cadlib import box, cyl, cone, poly_solid
from common import union, text_cut, sector, disc2, poly_solid_h, ring

F = P.F
DEFAULT_LIMITS = (1150, 1850)


def pol(r, a):
    return r * cos(radians(a)), r * sin(radians(a))


# ======================================================================================================= TEETH
def valley(r_face, outward, wall, side, deepen=0.0, eps=0.15):
    """One valley cut into a rim's side face (a polygon in the plane). r_face: the face (the teeth's tips); outward:
    True if the valley goes into the rim at larger radius (the inner rim's inside face). The steep wall is the radial
    line at angle `wall`; the flat bottom and then the 45 degree flank run from it toward side (+1: counter-clockwise).
    deepen: makes it that much deeper (for the latch's teeth, drawn with their preload)."""
    d, b = P.TOOTH["depth"] + deepen, P.TOOTH["bottom"]
    s = 1.0 if outward else -1.0
    r_bot = r_face + s * d
    r_out = r_face - s * eps                                   # a little beyond the face, so the cut is clean
    a_b = wall + side * degrees(b / r_bot)
    a_f = wall + side * degrees((b + d) / r_face)
    a_fe = wall + side * degrees((b + d + eps) / r_face)
    pts = [pol(r_out, wall), pol(r_bot, wall), pol(r_bot, a_b), pol(r_face, a_f), pol(r_out, a_fe)]
    return SPoly(pts).buffer(0)


def rot_min(u):
    """The inner rim's turn (deg, from as printed) when the MIN stop is set to u."""
    return P.ang_of_us(u) + P.ARM["half"] - DOG0["min"]


def rot_max(u):
    return P.ang_of_us(u) - P.ARM["half"] - DOG0["max"]


DOG0 = {"min": 65.0, "max": 65.0 + P.SPRING_PRE - 2 * P.ARM["half"]}   # the stops' faces as printed (rim frame)
TEETH_US = list(range(1000 - 3 * P.STEP_US, 2001 + 3 * P.STEP_US, P.STEP_US))


def rim_valleys(kind):
    """The valleys of a rim, in the rim's own frame: one per tick, placed so that a tick's lock puts one under the
    latch's middle tooth."""
    L = P.LATCH[kind]
    if kind == "min":
        return [valley(P.IN_RIM[0], True, L["ang"] - rot_min(u), 1) for u in TEETH_US]
    return [valley(P.OUT_RIM[1], False, L["ang"] - rot_max(u), -1) for u in TEETH_US]


# ===================================================================================================== BALANCE
def spiral_blades(rot_in, rot_out, n_pts=180):
    """The double hairspring between the rims, for rims turned rot_in and rot_out (deg) from as printed. Each blade is
    an even spiral from the inner rim to the outer one; winding changes how far round it goes, its ends stay put."""
    r0, r1 = P.IN_RIM[1] - 0.25, P.OUT_RIM[0] + 0.25
    t = P.SPRING["t"]
    wind = rot_in - rot_out
    span = -P.SPRING["span"] - wind
    blades = []
    for k in range(P.SPRING["blades"]):
        a0 = 20.0 + 360.0 / P.SPRING["blades"] * k + rot_in
        pts = [pol(r0 + (r1 - r0) * j / n_pts, a0 + span * j / n_pts) for j in range(n_pts + 1)]
        blades.append(LineString(pts).buffer(t / 2, cap_style=2, join_style=2, resolution=4))
    return unary_union(blades)


def rim_solid(kind, rot):
    if kind == "min":
        ann = disc2(0, 0, P.IN_RIM[1]).difference(disc2(0, 0, P.IN_RIM[0]))
    else:
        ann = disc2(0, 0, P.OUT_RIM[1]).difference(disc2(0, 0, P.OUT_RIM[0]))
    cut = unary_union(rim_valleys(kind))
    from shapely import affinity
    shp = affinity.rotate(ann.difference(cut), rot, origin=(0, 0))
    return poly_solid_h(shp, P.RIM_Z[0], P.RIM_Z[1])


def dog_solid(kind, rot):
    r0, r1 = P.DOG_R[kind]
    a = DOG0[kind] + rot
    w = degrees(P.DOG["w"] / ((r0 + r1) / 2))
    a0, a1 = (a, a + w) if kind == "min" else (a - w, a)
    d = poly_solid(sector(r0, r1, a0, a1), P.RIM_Z[1] - 0.01, P.DOG["top"])
    return d


def balance(lo=DEFAULT_LIMITS[0], hi=DEFAULT_LIMITS[1], printed=False):
    """The balance with its stops set to lo and hi (dial frame); printed=True: as printed (the spring relaxed)."""
    ri, ro = (0.0, 0.0) if printed else (rot_min(lo), rot_max(hi))
    s = rim_solid("min", ri) + rim_solid("max", ro)
    s += poly_solid_h(spiral_blades(ri, ro), P.SPRING["z"][0], P.SPRING["z"][1])
    s += dog_solid("min", ri) + dog_solid("max", ro)
    return s


def balance_parts(lo, hi):
    """The balance split for the viewer: each rim with its stop, and the hairspring."""
    ri, ro = rot_min(lo), rot_max(hi)
    return {"min": rim_solid("min", ri) + dog_solid("min", ri), "max": rim_solid("max", ro) + dog_solid("max", ro),
            "spring": poly_solid_h(spiral_blades(ri, ro, 90), P.SPRING["z"][0], P.SPRING["z"][1])}


# ======================================================================================================= KNOB
@lru_cache(None)
def knob_body(barbs=True):
    """In the bearing: spigot and bayonet lugs under the floor; above it the recess for the coupling, the key the
    crown slides on, and three fingers that snap the crown down."""
    k = cyl(0, 0, P.BODY_Z[0], P.BODY_Z[1], 2 * P.BODY_R)
    k += cyl(0, 0, P.Z_ANN - 0.2 - P.LUG_H, P.BODY_Z[0] + 0.01, P.SPIGOT_D)
    for (ac, aw) in P.LUGS:
        k += poly_solid(sector(P.SPIGOT_D / 2 - 0.3, P.LUG_R, ac - aw / 2, ac + aw / 2), P.Z_ANN - 0.2 - P.LUG_H,
                        P.Z_ANN - 0.2)
    k -= cyl(0, 0, P.Z_ANN - 5, F + 20, P.BORE_D)
    k -= cyl(0, 0, F + P.FLOOR_Z, F + 20, P.RECESS_D)
    for s in (1, -1):
        y0, y1 = sorted((s * P.BORE_D / 2, s * 8.9))
        k += box(-P.TONGUE_W / 2, P.TONGUE_W / 2, y0, y1, F + P.FLOOR_Z - 0.01, F + P.FLOOR_Z + P.TONGUE_H)
    fz = P.FINGERS
    rin = fz["r_in"]
    # the fingers: three short arcs of the wall standing up past the body, slotted free down to fz["z0"]
    for n in range(fz["n"]):
        a = 90.0 + 360.0 / fz["n"] * n + 60.0
        # above the body it steps in to pass through the crown's lip; its barb catches on top of the lip
        fing = poly_solid(sector(fz["up"][0], fz["up"][1], a - fz["deg"] / 2, a + fz["deg"] / 2),
                          P.BODY_Z[1] - 0.01, fz["top"])
        fing += poly_solid(sector(fz["up"][0], rin + 0.4, a - fz["deg"] / 2, a + fz["deg"] / 2),
                           P.BODY_Z[1] - 1.0, P.BODY_Z[1] + 0.01)
        barb = poly_solid(sector(fz["up"][0], P.CROWN["lip_r"] + fz["barb"], a - fz["deg"] / 2, a + fz["deg"] / 2),
                          P.CROWN["lip"][1] + 0.05, fz["top"])
        k += fing + (barb if barbs else fing)
        for side in (-1, 1):                                    # slots either side, so the finger flexes
            sa = a + side * (fz["deg"] / 2 + 3.0)
            k -= poly_solid(sector(rin - 0.1, P.BODY_R + 0.5, sa - 2.0, sa + 2.0), fz["z0"], F + 20)
    k += Rot(0, 0, 90) * box(P.BODY_R - 0.3, P.BODY_R + P.KEY["h"], -P.KEY["w"] / 2, P.KEY["w"] / 2, P.KEY["z"][0],
                             P.KEY["z"][1])                    # the key, on the pointer's line
    return k


def arm_shape():
    a, r = P.ARM["half"], P.ARM["r"]
    narrow = sector(P.CROWN["r"] - 0.5, r, 90 - a, 90 + a)
    root = sector(P.CROWN["r"] - 0.5, P.ARM["root_r"], 90 - P.ARM["root_half"], 90 + P.ARM["root_half"])
    return narrow.union(root)


@lru_cache(None)
def crown():
    """The grip and the arm (the pointer and the stops' anvil). It drops onto the body, keyed, and snaps down."""
    c = P.CROWN
    k = cyl(0, 0, c["z"][0], c["z"][1], 2 * c["r"])
    k = fillet(k.edges().group_by(Axis.Z)[-1], 1.2)
    k += poly_solid_h(arm_shape(), P.ARM["z"][0], P.ARM["z"][1])
    k -= cyl(0, 0, c["z"][0] - 1, c["lip"][0], 2 * c["r_bore"])
    k -= cyl(0, 0, c["lip"][0] - 0.01, c["z"][1] + 1, 2 * c["lip_r"])
    k -= cone(0, 0, c["lip"][1] - 0.01, c["lip"][1] + 0.5, 2 * c["lip_r"], 2 * c["lip_r"] + 1.0)
    k -= cyl(0, 0, c["lip"][1], c["z"][1] + 1, 2 * (c["r"] - 1.6))          # open: the coupling shows inside
    # the key way, on the pointer's line
    k -= Rot(0, 0, 90) * box(c["r_bore"] - 0.5, P.BODY_R + P.KEY["h"] + 0.2, -P.KEY["w"] / 2 - 0.15,
                             P.KEY["w"] / 2 + 0.15, c["z"][0] - 1, P.KEY["z"][1] + 0.3)
    for n in range(28):                                         # flutes on the grip, above the arm
        a = radians(6.4 + 360 / 28 * n)
        k -= cyl(c["r"] * cos(a), c["r"] * sin(a), P.ARM["z"][1] + 0.8, c["z"][1] + 1, 1.3)
    k -= box(-0.3, 0.3, 13.0, P.ARM["r"] - 0.6, P.ARM["z"][1] - 0.4, P.ARM["z"][1] + 1)    # pointer line
    return k


@lru_cache(None)
def disc_local():
    z0, z1 = F + P.DISC_Z[0], F + P.DISC_Z[1]
    d = cyl(0, 0, z0, z1, P.DISC_D)
    d -= box(-P.SLOT_W / 2, P.SLOT_W / 2, -10, 10, z0 - 1, z0 + P.SLOT_H)
    hx = P.DRV_D / 2 + P.FLOAT + 0.2
    hy = P.DRV_D / 2 + 0.2
    hole = sbox(-hx + hy, -hy, hx - hy, hy).union(disc2(hx - hy, 0, hy)).union(disc2(-hx + hy, 0, hy))
    d -= poly_solid(hole, z0 - 1, z1 + 3)
    for s in (1, -1):
        x0, x1 = sorted((s * hx, s * (P.DISC_D / 2 - 0.2)))
        d += box(x0, x1, -P.TONGUE_W / 2, P.TONGUE_W / 2, z1 - 0.01, z1 + P.TONGUE_H)
    d -= text_cut("TOP", 1.4, 0, 6.0, z1, 0.3)
    return d


def land_bore(z0, z1):
    b = cyl(0, 0, z0, z1, P.SHAFT_D + 0.45)
    for n in range(P.LANDS):
        b -= Rot(0, 0, 360.0 / P.LANDS * n) * box(P.SHAFT_D / 2 - P.LAND_INT, P.SHAFT_D / 2 + 0.6, -0.5, 0.5,
                                                   z0 - 0.1, z1 + 0.1)
    return b


@lru_cache(None)
def driver_local():
    z0, z1 = P.DRV_Z0, F + P.FLANGE_Z[0]
    d = cyl(0, 0, z0, z1 + 0.01, P.DRV_D)
    d += cyl(0, 0, z1, F + P.FLANGE_Z[1], P.FLANGE_D)
    d -= box(-12, 12, -P.SLOT_W / 2, P.SLOT_W / 2, z1 - 0.01, z1 + P.SLOT_H)
    d -= land_bore(z0 - 1, P.DRV_BORE_TOP)
    d -= cone(0, 0, z0 - 0.01, z0 + 0.6, P.SHAFT_D + 1.4, P.SHAFT_D + 0.2)
    zt = F + P.FLANGE_Z[1]
    d -= box(-5.5, 5.5, -0.6, 0.6, zt - 0.8, zt + 1)
    d -= cyl(0, 6.0, zt - 0.4, zt + 1, 1.2)
    return d


# ====================================================================================================== LATCHES
def latch_frame(kind):
    """Dial frame of a latch: origin on the pot's axis, x along the latch's radius (u), y along v (counter-clockwise)."""
    return Rot(0, 0, P.LATCH[kind]["ang"])


def latch_head(kind, shift=0.0):
    """The moving part of a latch (head + pad) in the dial frame, at rest (drawn PRELOAD into the rim's teeth) and
    moved `shift` mm off the rim (a pressed pad moves it RELEASE + PRELOAD)."""
    L = P.LATCH[kind]
    a = L["ang"]
    hv = L["head_v"]
    u0, u1 = L["head_u"]
    s_in = 1.0 if kind == "min" else -1.0                      # +1: the head pushes outward onto its rim
    pre = s_in * (P.PRELOAD - shift)
    z0, z1 = P.LATCH_Z
    head = box(u0, u1, -hv, hv, z0, z1)
    # its teeth: the rim's valleys for the middle three ticks, as bumps, in the latch frame
    r_face = P.IN_RIM[0] if kind == "min" else P.OUT_RIM[1]
    side = 1 if kind == "min" else -1
    teeth = []
    for j in (-1, 0, 1):
        v = valley(r_face, kind == "min", a + j * P.P_DEG, side, eps=0.0 + 0.4)
        from shapely import affinity
        v = affinity.rotate(v, -a, origin=(0, 0))
        clip = sbox(min(u0, u1) - 1, -hv, max(u0, u1) + 1, hv)
        v = v.intersection(clip)
        if not v.is_empty and v.area > 1e-4:
            teeth.append(v)
    th = poly_solid_h(unary_union(teeth).buffer(0), z0, z1)
    pu0, pu1 = L["pad_u"]
    pad = box(pu0, pu1, -hv + 0.2, hv - 0.2, z0, L["pad_top"])
    # the pad's top is a 45 degree slope: pressing it pushes the head off its rim
    slope = 2.6
    if kind == "min":          # the face falls toward the rim (outward): a push down drives the head inward
        cut = Plane(origin=(pu1, 0, L["pad_top"]), x_dir=(0, 1, 0), z_dir=(0.7071, 0, 0.7071))
    else:
        cut = Plane(origin=(pu0, 0, L["pad_top"]), x_dir=(0, 1, 0), z_dir=(-0.7071, 0, 0.7071))
    pad -= cut * box(-10, 10, -10, 10, -slope * 0.7071 + 0.0, 10)
    body = head + th + pad
    return Rot(0, 0, a) * Pos(pre, 0, 0) * body


def latch_springs(kind):
    """The fixed anchor (it joins the deck) and the two leaf springs, as printed, in the dial frame. The springs are
    arcs round the dial's axis, so they keep their distance from the rims along their whole length."""
    L = P.LATCH[kind]
    a, hv, Lb = L["ang"], L["head_v"], L["blade_len"]
    s_in = 1.0 if kind == "min" else -1.0
    z0, z1 = P.BLADE_Z
    t, ub = L["blade_t"], L["blade_u"]
    out = None
    for du in (-0.4, 0.4):
        rc = ub + du + s_in * P.PRELOAD
        a0 = a + degrees((hv - 0.3) / rc)
        a1 = a + degrees((hv + Lb) / rc)
        b = poly_solid(sector(rc - t / 2, rc + t / 2, a0, a1), z0, z1)
        out = b if out is None else out + b
    if kind == "min":                                           # clear of the inner rim's inside face
        au0, au1 = ub - 1.2, P.IN_RIM[0] - 0.4
    else:                                                       # in the well's wall, clear of the outer rim
        au0, au1 = P.OUT_RIM[1] + 0.35, P.WELL_R + P.WELL_WALL
    rm = (au0 + au1) / 2
    anchor = poly_solid(sector(au0, au1, a + degrees((hv + Lb - 0.2) / rm), a + degrees((hv + Lb + 1.4) / rm)),
                        P.F - 0.3, z1)
    return out + anchor


def latch_zone(kind):
    """Plan area (dial frame) kept clear round a latch's moving parts: the head and pad, and the springs' arc."""
    L = P.LATCH[kind]
    a, hv, Lb = L["ang"], L["head_v"], L["blade_len"]
    u0 = min(L["head_u"][0], L["pad_u"][0]) - 0.6
    u1 = max(L["head_u"][1], L["pad_u"][1]) + 0.6
    ub = L["blade_u"]
    head = sector(u0, u1, a - degrees((hv + 0.5) / u0), a + degrees((hv + 0.5) / u0))
    springs = sector(ub - 0.9, ub + 0.9, a, a + degrees((hv + Lb - 0.2) / (ub + 0.9)))
    return head.union(springs)


# ====================================================================================================== SELECT
def sel_center(i):
    from common import sel_xy
    x, y = sel_xy(i)
    return x - P.XP[i], y


def sel_tongue(i):
    """The Select key: an arc of the floor from the root (round toward the 2000 end) to the pad over the switch."""
    sx, sy = sel_center(i)
    r = hypot(sx, sy)
    a1 = degrees(atan2(sy, sx)) % 360
    span = degrees(P.SEL_LEN / r)
    arc = sector(r - P.SEL_W / 2, r + P.SEL_W / 2, a1, a1 + span)
    return arc.union(disc2(sx, sy, P.SEL_PAD_D / 2)), (sx, sy), a1 + span
