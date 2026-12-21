#!/usr/bin/env python3
"""
Project Clamp v15 - v14 with its hardware redesigned so EVERYTHING comes from one shop: SmartQat (Doha).

SmartQat sells the M3 socket-head screw + nut box (340 pcs: 4, 5, 6, 8, 10, 12, 16, 20, 25 mm + nuts) and 623ZZ
bearings. It does not list washers, so v15 needs none:
  * Every hinge (S2, G1, G2): a printed boss on each cheek - one with a counterbore the bolt head sits in, the other
    with a hex pocket that holds the nut (no wrench, no washer). One bolt length for all hinges: M3 x 25.
  * Right claw: also M3 x 25 now. A second M3 nut, run up against the bolt head, is the spacer that presses the
    bearings' inner rings (its face is about the size of the inner ring); the bolt threads into a nut held in a slot
    in the head's column.
  * Disc screws M3 x 6 (M3 x 10 for jaw_left from below), set screws M3 x 8, car screws M3 x 12 - all in the box.
  * fit_test gains a nut pocket and a head counterbore to check before printing the rest.
Geometry, grippers and checks otherwise as v14.

    python clamp_arm_v15.py      # writes out_v15/ and print_kit/with_swivel, print_kit/no_swivel
"""
import os
import sys

from shapely.geometry import Polygon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm_v14 as Y  # noqa: E402
from clamp_arm import box, cyl_y, cyl_z  # noqa: E402

Y.OUT = os.path.join(Y.ROOT, "out_v15")
Y.CHECK_DIR = os.path.join(Y.OUT, "_check_parts")

NUT_AF, NUT_T = 5.7, 2.6        # hex pocket across flats / depth for a DIN 934 M3 nut (5.5 AF x 2.4)
HEAD_R, HEAD_H = 3.1, 3.2       # counterbore for an M3 socket head (5.5 x 3.0)
OUT_R, OUT_H = 5.2, 3.0         # printed boss on the outside of each cheek
CY0, CY1 = Y.CHEEK_Y


def hex_xz(x, z, af):
    import math
    r = af / 2 / math.cos(math.pi / 6)
    return Polygon([(x + r * math.cos(math.pi / 6 + k * math.pi / 3), z + r * math.sin(math.pi / 6 + k * math.pi / 3)) for k in range(6)])


def clevis_holes(part, c):
    """Hinge in a pair of cheeks: inner rings touch only the bearings' inner races; outside, a head counterbore (+y)
    and a nut pocket (-y) in printed bosses. Bolt M3 x 25, no washers."""
    x, z = c
    for sg in (1, -1):
        part = part + cyl_y(x, z, 2.7, *sorted((sg * CY0, sg * (CY0 - Y.PIV_GAP))))
    part = part + cyl_y(x, z, OUT_R, CY1 - 0.01, CY1 + OUT_H) + cyl_y(x, z, OUT_R, -CY1 - OUT_H, -CY1 + 0.01)
    part = part - cyl_y(x, z, Y.M3_FREE / 2, -CY1 - OUT_H - 1, CY1 + OUT_H + 1)
    part = part - cyl_y(x, z, HEAD_R, CY1 + OUT_H - HEAD_H, CY1 + OUT_H + 1)
    return part - Y.xz_poly(hex_xz(x, z, NUT_AF), -CY1 - OUT_H - 1, -CY1 - OUT_H + NUT_T)


Y.clevis_holes = clevis_holes
_head_v14 = Y.make_head


def make_head():
    """v14 head, with jaw_right's nut slot moved up so an M3 x 25 (plus a spacer nut) reaches it."""
    h = _head_v14()
    px, py = Y.PB
    h = h + (cyl_z(px, py, 5.5, 13.9, 16.9) - cyl_z(px, py, Y.M3_FREE / 2, 13.8, 17.0))        # close the v14 slot
    h = h - cyl_z(px, py, Y.M3_FREE / 2, Y.GEAR_T - 1, 25.0)
    return h - box(px - NUT_AF / 2, px + 8, py - NUT_AF / 2, py + NUT_AF / 2, 17.5, 17.5 + NUT_T)


Y.make_head = make_head
_fit_v14 = Y.make_fit_test


def make_fit_test():
    """v14 fit test + a nut pocket and a head counterbore, same sizes as the hinges."""
    g = _fit_v14()
    blk = box(48.0, 58.0, -OUT_H, OUT_H, -5.0, 5.0)
    blk = blk - cyl_y(53.0, 0.0, Y.M3_FREE / 2, -OUT_H - 1, OUT_H + 1)
    blk = blk - cyl_y(53.0, 0.0, HEAD_R, OUT_H - HEAD_H, OUT_H + 1)
    blk = blk - Y.xz_poly(hex_xz(53.0, 0.0, NUT_AF), -OUT_H - 1, -OUT_H + NUT_T)
    return g + blk + box(45.5, 48.5, -1.75, 1.75, -2.5, 2.5)


Y.make_fit_test = make_fit_test

if __name__ == "__main__":
    Y.main()
