#!/usr/bin/env python3
"""
Assembly check for v20: v19's check (cad/check_assembly_v19.py) run on the v20 parts. Can every part be put in
place, can a screwdriver reach every screw, do the claw stops engage. Writes out_v20/assembly_check.json.

    python check_assembly_v20.py      # about 25 min
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_assembly_v19 as A  # noqa: E402
import clamp_arm_v20 as V  # noqa: E402  (patches the shared modules after v19 is loaded)

A.V = V

if __name__ == "__main__":
    A.main()
