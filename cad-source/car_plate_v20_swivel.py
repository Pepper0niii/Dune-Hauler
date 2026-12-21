"""Project Clamp v20 FDM: car mounting plate for Design A (swivel pedestal), on the same Wild Rider front deck.

Same plate as cad/car_plate_v20.py (10 mm PLA, heat-set inserts straight through, zip-tie channels, optional M3 to the deck),
with the inserts at the PEDESTAL's 4 car screws (x -64 / -10, y +-22: 54 x 44 mm) instead of the fixed base's. Our
Design B plate does not take the pedestal. Inserts 4.9 mm: our test plate had 5.0 and 4.9 and both worked.

Frame: the v19/v20 model (S1 at the origin, +x = car front); the pedestal's floor bottom is z = -111.9, so the plate top is there.
The pedestal (66 x 56 mm, x -70..-4) needs a longer plate than the fixed base, so it sits 14 mm further out over the deck's front
edge (deck edge at x -16) to keep the part resting on the deck at 56 mm (measured flat length about 61.6, the unmeasured part
behind it is kept clear). The arm itself is 60.9 mm higher than in Design B, so nothing of the arm comes near this plate:
its lowest point (the head, at the printed stop) is 98 mm or more ahead of the lift axis and 0.9 mm below the pedestal floor.

    python cad/car_plate_v20_swivel.py      # writes out_v20_car_plate/car_plate_v20_swivel_PRINT.stl and .step
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import car_plate_v20 as CP  # noqa: E402
from build123d import Pos, export_step, export_stl  # noqa: E402

CP.Z_TOP = -111.9                      # pedestal floor bottom (Y.PED_FLOOR[0])
CP.Z_BOT = CP.Z_TOP - CP.THICK
CP.X_FRONT = -2.0                      # pedestal front face x -4, 2 mm margin
CP.OVERHANG = 14.0                     # deck front edge at x -16
CP.ON_DECK = 56.0
CP.X_REAR = CP.X_FRONT - CP.OVERHANG - CP.ON_DECK      # -72 (pedestal back face -70)
CP.LENGTH = CP.X_FRONT - CP.X_REAR
CP.XC = (CP.X_FRONT + CP.X_REAR) / 2
CP.BASE_HOLES = [(-64.0, -22.0, 4.9), (-64.0, 22.0, 4.9), (-10.0, -22.0, 4.9), (-10.0, 22.0, 4.9)]
CP.DECK_HOLES = [(-14.0, -37.0), (-14.0, 37.0), (-40.0, -37.0), (-40.0, 37.0)]   # wings, clear of the arrow and channels
CP.TIE_X = [-50.0, -60.0]              # under the pedestal floor: a 2 mm channel leaves room for a tie (lock head at the side)

if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out_v20_car_plate")
    os.makedirs(out, exist_ok=True)
    plate = CP.make_plate()
    export_stl(plate, os.path.join(out, "car_plate_v20_swivel_world.stl"))
    flat = Pos(-CP.X_REAR, CP.WIDTH / 2, -CP.Z_BOT) * plate
    export_stl(flat, os.path.join(out, "car_plate_v20_swivel_PRINT.stl"))
    export_step(flat, os.path.join(out, "car_plate_v20_swivel.step"))
    bb = plate.bounding_box()
    print("plate", round(bb.size.X, 2), round(bb.size.Y, 2), round(bb.size.Z, 2), "cm3", round(plate.volume / 1000, 1),
          "x", CP.X_REAR, CP.X_FRONT, "deck edge", CP.X_FRONT - CP.OVERHANG, "valid", plate.is_valid)
