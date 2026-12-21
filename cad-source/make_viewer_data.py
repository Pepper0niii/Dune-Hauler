#!/usr/bin/env python3
"""
Pack one version's data for its 3D viewer and assembly guide pages.

The pages (viewer/vN.html and viewer/assembly_vN.html) are hand-made: copy the previous version's pair and change the
text, step list and any limits that changed. They read their data from a `viewer/` folder next to themselves:
  viewer/parts1.json, viewer/parts2.json   every part as an STL (base64) + out_vN/report.json   (both pages)
  viewer/guide.json                        hardware.json + print orientation + volumes           (assembly guide)
This script writes those three files into out_vN/viewer/.

Order: run the version's CAD script first (it writes out_vN/viewer/*.stl, hardware.json and out_vN/report.json and the
print kit), then this. The viewer STLs are not committed (.gitignore); delete them afterwards. To publish a page,
put vN.html as index.html next to a viewer/ folder holding the JSON files.

    python cad/make_viewer_data.py v19
"""
import base64
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G1 = ["flex_r", "jaw_l", "jaw_r", "base_fixed", "jaw_l_t", "jaw_r_t"]                       # parts1.json (+ the report)
G2 = ["flex_l", "base", "head", "arm", "pedestal", "follower", "yaw_servo", "lift_servo", "grip_servo"]   # parts2.json


def main(ver):
    out = os.path.join(ROOT, f"out_{ver}")
    v = os.path.join(out, "viewer")
    report = json.load(open(os.path.join(out, "report.json")))
    stl = lambda n: os.path.join(v, n + ".stl")
    missing = [n for n in G1 + G2 if not os.path.exists(stl(n))]
    if missing:
        print(f"no viewer STLs for {', '.join(missing)}: run cad/clamp_arm_{ver.replace('.', '_')}.py first. Writing guide.json only.")
    else:
        p1 = {n: base64.b64encode(open(stl(n), "rb").read()).decode() for n in G1}
        p1["report"] = report
        p2 = {n: base64.b64encode(open(stl(n), "rb").read()).decode() for n in G2}
        json.dump(p1, open(os.path.join(v, "parts1.json"), "w"))
        json.dump(p2, open(os.path.join(v, "parts2.json"), "w"))
        print({f: round(os.path.getsize(os.path.join(v, f)) / 1e6, 1) for f in ("parts1.json", "parts2.json")}, "MB")
    g = json.load(open(os.path.join(v, "hardware.json")))
    g["print"] = json.load(open(os.path.join(ROOT, "print_kit", "with_swivel", "orientation.json")))
    g["volumes"] = report["report"]["volumes_cm3"]
    json.dump(g, open(os.path.join(v, "guide.json"), "w"))
    print(f"guide.json: {len(g['items'])} hardware items, {len(g['print'])} print files")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "v19")
