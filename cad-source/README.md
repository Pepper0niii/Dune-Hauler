# CAD source: electronics base

Python scripts that generate and check the printed electronics base. Every size comes from `dimensions.yaml`
(also in `../docs/`, with where each number came from).

```bash
pip install cadquery trimesh pyyaml
python tools/check_dimensions.py          # sanity-check the sizes, list open items
python tools/layout_v4.py --check         # part positions, mounts, wire grooves; lists gaps and overlaps
python cad/build_parts_v4.py              # base + hub clamp dogs (STL in print orientation, STEP assembled)
python cad/build_cover_v4.py              # optional sculpted cover
python cad/build_bbplate_v4.py            # breadboard plate
python cad/check_print.py out_v4          # closed meshes, bed fit, overhangs
python cad/check_fit_v4.py                # boards, plugs and screw lines against the printed parts
python cad/render_v4.py && python tools/build_viewer_v4.py   # renders and the 3D viewer page
```

Print profile for PrusaSlicer / Bambu PETG on a P1S: `cad/petg_p1s_v4.ini`. Files for earlier designs (v1-v3 box
layouts) are kept for reference.
