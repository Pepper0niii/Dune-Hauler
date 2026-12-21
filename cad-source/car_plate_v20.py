"""Project Clamp v20 FDM: car mounting plate for the Design B fixed base (Wild Rider rock crawler, front deck).

Frame: the same as the v19 base (lift axis S1 at x=0 z=0, +x = car front, base floor bottom at z=-51).
The plate's top face is z=-51, so the base sits on it with no other change. All sizes in mm. Edit the numbers below
and rerun from the branch root:  python cad/car_plate_v20.py, then python cad/check_car_plate_v20.py
(needs build123d==0.13.0, trimesh, manifold3d, shapely, matplotlib). The base and arm are the v19 parts, unchanged.
"""
from build123d import (export_step, Box, Cylinder, Cone, Location, Pos, Align, Mode, fillet, chamfer, Axis, export_stl,
                       BuildPart, BuildSketch, Locations, extrude, Rectangle, Polygon, Plane)

# ---- numbers you may want to change ----
THICK = 10.0          # plate thickness (we first asked ~15 mm, then left it to judgment above 4 mm; 10 keeps the
                      # 7 mm insert holes and the M3 x 12 tip inside it, and 5 mm less lift for the claws)
WIDTH = 88.0          # across the car; the flat deck measured 91 mm
X_FRONT = 6.0         # front edge in base coordinates (base front face is x=+10; the arm's follower dips below the
                      # floor level from x=10.5 forward at the lowest angle, so the plate stops short of that)
OVERHANG = 15.0       # how far the plate sticks out past the front edge of the flat deck
ON_DECK = 58.0        # length of plate resting on the deck (measured flat length about 61.6 mm, kept 3.6 mm back)
# Heat-set insert holes, straight through at one size (no step, no chamfer). our inserts are 5 mm wide; the first
# print had 4.0 mm holes and the plastic pushed into the threads. Test print: two holes at 5.0 and two at 4.9, each pair on
# a diagonal, so the team can keep whichever size works.
INSERT_D_A = 5.0
INSERT_D_B = 4.9
BASE_HOLES = [(-37.5, -16.0, INSERT_D_A), (-14.0, 18.0, INSERT_D_A),      # v16/v19 'base to car' screws: x, y, hole
              (-37.5, 16.0, INSERT_D_B), (-14.0, -18.0, INSERT_D_B)]
DECK_HOLES = [(-14.0, -37.0), (-14.0, 37.0), (-37.5, -37.0), (-37.5, 37.0)]
M3_CLEAR = 3.4
CSK_D = 6.8           # countersink for a flat-head M3 (head 5.5-6 mm)
TIE_W, TIE_D = 6.0, 2.0   # zip-tie channels across the top, behind the base (ties up to 5 mm wide)
TIE_X = [-50.0, -60.0]
CORNER_R = 5.0
FRONT_CHAMFER = 3.0

X_REAR = X_FRONT - OVERHANG - ON_DECK
LENGTH = X_FRONT - X_REAR
Z_TOP = -51.0
Z_BOT = Z_TOP - THICK
XC = (X_FRONT + X_REAR) / 2


def make_plate():
    p = Box(LENGTH, WIDTH, THICK, align=(Align.CENTER, Align.CENTER, Align.MAX))
    p = Pos(XC, 0, Z_TOP) * p
    p = fillet(p.edges().filter_by(Axis.Z), CORNER_R)
    front_top = p.edges().filter_by(Axis.Y).group_by(Axis.X)[-1].sort_by(Axis.Z)[-1]
    p = chamfer(front_top, FRONT_CHAMFER)
    for x, y, d in BASE_HOLES:                       # heat-set inserts for the base's 4 x M3 x 12, straight through
        p -= Pos(x, y, Z_TOP + 1) * Cylinder(d / 2, THICK + 2, align=(Align.CENTER, Align.CENTER, Align.MAX))
    for x, y in DECK_HOLES:                          # optional: screws down into the deck, also a drilling template
        p -= Pos(x, y, Z_TOP + 1) * Cylinder(M3_CLEAR / 2, THICK + 2, align=(Align.CENTER, Align.CENTER, Align.MAX))
        p -= Pos(x, y, Z_TOP + 0.01) * Cone(CSK_D / 2, M3_CLEAR / 2, (CSK_D - M3_CLEAR) / 2,
                                           align=(Align.CENTER, Align.CENTER, Align.MAX))
    for x in TIE_X:                                  # zip ties wrap the whole chassis tub here, over the plate
        p -= Pos(x, 0, Z_TOP + 0.01) * Box(TIE_W, WIDTH + 2, TIE_D + 0.01, align=(Align.CENTER, Align.CENTER, Align.MAX))
        for sy in (-1, 1):                           # rounded notch down each side edge so the tie doesn't cut in
            p -= Pos(x, sy * WIDTH / 2, Z_TOP) * Box(TIE_W, 2.0, THICK + 2, align=(Align.CENTER, Align.CENTER, Align.MAX))
    # arrow pointing to the car front, engraved on the +y wing
    with BuildPart() as ar:
        with BuildSketch(Plane.XY.offset(Z_TOP)):
            Polygon((-27, 40.5), (-19.5, 36.5), (-27, 32.5), align=None)      # between the deck holes
            with Locations((-27, 36.5)):
                Rectangle(6, 2.4, align=(Align.MAX, Align.CENTER))
        extrude(amount=-0.6, mode=Mode.ADD)
    p -= ar.part
    return p


if __name__ == "__main__":
    import os
    plate = make_plate()
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out_v20_car_plate")
    os.makedirs(out, exist_ok=True)
    export_stl(plate, os.path.join(out, "car_plate_v20_world.stl"))   # in base coordinates, for the checks
    flat = Pos(-X_REAR, WIDTH / 2, -Z_BOT) * plate                     # lying on the bed at the origin, for CAD and printing
    export_step(flat, os.path.join(out, "car_plate_v20.step"))         # opens in SolidWorks as a solid
    bb = plate.bounding_box()
    print("plate", round(bb.size.X, 2), round(bb.size.Y, 2), round(bb.size.Z, 2), "volume cm3", round(plate.volume / 1000, 1),
          "x", X_REAR, X_FRONT, "deck front edge at x", X_FRONT - OVERHANG)
