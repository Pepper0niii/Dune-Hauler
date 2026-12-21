#!/usr/bin/env python3
"""
Project Clamp v18.1 - v18 refitted to the servo as measured: the servo with its two discs is 52.0 mm across.

v17/v18 used 55.6 mm (seller drawing), so each fork plate sat 1.8 mm away from its disc: the arm was too wide for the
lift servo and the servo's 2 x 7 screws only reached 1.2 mm into the discs. v16 (51.6 mm) fitted with a little flex.
v18.1:
  * disc span 52.0 mm on all three servos (same servo, same discs): the arm's fork, the head (grip servo) and the
    swivel base all follow;
  * the arm's fork plates and the swivel base's bottom plate sit FLAT on the discs, like v16 (no 1.5 mm recess, which
    would make the plates spread to get over the discs); the plates' inside faces are 52.0 apart;
  * the swivel base's collar on the top disc is v16's 1.2 mm;
  * the servo's own 2 x 7 self-tapping screws everywhere, as v18: 4 mm of plastic under each head, 3 mm into the disc,
    heads flush in counterbores (hubs 2.1 mm proud of the 3.5 mm plates).
Everything else is v18.

    python clamp_arm_v18_1.py    # writes out_v18.1/ and print_kit/with_swivel, print_kit/no_swivel
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm_v13 as Z  # noqa: E402

# ---- measured servo: set BEFORE v17 loads, so every dependent size follows ----
Z.OVR_DISC_SPAN = 52.0          # servo + both discs, outer face to outer face (measured)
Z.OVR_RECESS_D = 0.0            # flat plates on the discs (v16)
Z.OVR_COLLAR_D = 1.2            # swivel base collar on the top disc (v16)
Z.OVR_HUB_T = 2.1               # 3.5 plate + 2.1 hub: 4 mm under each screw head + a 1.6 mm counterbore

import clamp_arm_v18 as V18  # noqa: E402

V17, V16, Y = V18.V17, V18.V16, V18.Y
Y.OUT = os.path.join(Y.ROOT, "out_v18.1")
Y.CHECK_DIR = os.path.join(Y.OUT, "_check_parts")
assert abs(Z.FACE - 26.0) < 1e-9 and abs(V17.PLATE_IN - 26.0) < 1e-9 and abs(V18.ARM_HUB_OUT - V17.HUB_OUT) < 1e-9

_hw_v18 = V16.hardware_list


def hardware_list():
    hw = _hw_v18()
    hw["fits"] = [f for f in hw["fits"] if f[0] != "Disc seat in each fork plate"]
    hw["fits"].insert(0, ["Fork plates on the discs", f"flat, inside faces {2 * V17.PLATE_IN:.1f} apart",
                          f"servo + both discs {V17.DISC_SPAN:.1f} across (measured)", "plates sit flat on the discs; slide on with a little flex at most"])
    return hw


V16.hardware_list = hardware_list
V17.hardware_list = hardware_list
V18.hardware_list = hardware_list


def main():
    V18.main()
    rp = os.path.join(Y.OUT, "report.json")
    meta = json.load(open(rp))
    meta["V18_1"] = {"disc_span": V17.DISC_SPAN, "plate_inside_faces": 2 * V17.PLATE_IN, "recess": V17.RECESS_D,
                   "collar": V17.COLLAR_D, "hub_t": V17.HUB_T, "arm_width_at_hubs": round(2 * V18.ARM_HUB_OUT, 1),
                   "arm_width_at_hubs_v18": 66.8, "grip_c": Y.GRIP_C, "yaw_bot": Y.YAW_BOT, "ped_floor": list(Y.PED_FLOOR)}
    json.dump(meta, open(rp, "w"), indent=1)
    print("v18.1:", json.dumps(meta["V18_1"]))


if __name__ == "__main__":
    main()
