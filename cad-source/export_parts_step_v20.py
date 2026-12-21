#!/usr/bin/env python3
"""Export every v20 FDM part as its own STEP (one solid each, assembly coordinates: lift axis S1 at the origin, +x forward,
arm level), for SolidWorks or any CAD. The head and claws are placed as in the assembly with the arm level and the claws
straight ahead. Writes out_v20/step_parts/ and out_v20/step_parts_v20.zip.

    python cad/export_parts_step_v20.py      # about 10 min
"""
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm_v20 as V  # noqa: E402
from build123d import Pos, export_step  # noqa: E402

Y = V.Y
D = os.path.join(Y.OUT, "step_parts")
os.makedirs(D, exist_ok=True)
ho = (Y.ARM_L - Y.G1H[0], 0, -Y.G1H[1])            # head frame -> assembly: G1 of the head on G1 of the level arm
parts = {"arm": Y.make_arm(), "follower": Y.make_follower(), "base_fixed": Y.make_base(False), "base_swivel": Y.make_base(True),
         "pedestal": Y.make_pedestal(), "head": Pos(*ho) * Y.make_head(),
         "crab_claw_left": Pos(*ho) * V.V19.make_claw_teeth(-1), "crab_claw_right": Pos(*ho) * V.V19.make_claw_teeth(1),
         "fit_test": Y.make_fit_test()}
zp = os.path.join(Y.OUT, "step_parts_v20.zip")
with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
    for n, p in parts.items():
        f = os.path.join(D, f"{n}_v20.step")
        export_step(p, f)
        z.write(f, f"step_parts_v20/{n}_v20.step")
        print(n, "solids", len(p.solids()), "valid", p.is_valid, "cm3", round(p.volume / 1000, 2), flush=True)
print("wrote", zp, round(os.path.getsize(zp) / 1e6, 1), "MB")
