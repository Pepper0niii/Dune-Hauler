# Flat hub plate (2026-12-08): replaces the broken 9 x 7 cm hub perfboard in v4

A plain flat plate: the perfboard's outline and thickness (90 x 70 x 1.6 mm, corners rounded 1 mm) with its 4 corner
mounting holes (3.2 mm, centres 3 mm in from each edge). Nothing else on it. It sits on the v4 base's 4 corner pads
and the same 3 clamp dogs hold it; the two mini breadboards stick on top with their own adhesive.

- `hub_plate_flat.stl`: print file, flat as saved
- `hub_plate_flat.step`: assembled position (tray frame), opens with the v4 STEPs

Print: Bambu PETG Translucent, 0.20 mm layers, 4 wall loops, top/bottom 5/4 (the plate prints almost solid), no
supports, no brim. About 13 g. Built by `cad/build_bbplate_v4.py` (which also makes `print/v4-bbplate/`, the version
with pockets).
