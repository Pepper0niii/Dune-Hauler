# v16 · Design B (no swivel) · crab-claw clamp: A4 schematic pack

`Project-Clamp_v16_B-nosw_crab_A4_pack.pdf` is 11 A4 sheets. Print at **100 % / Actual size**. Sheets 2–8 and 11 are landscape or portrait as drawn; the PDF carries the right page size for each.
`sheets/` has the same pages as PNGs.

| # | Sheet |
|---|---|
| 01 | Cover |
| 02 | Overview, the arm named |
| 03 | Exploded view |
| 04 | Side elevation, dimensions |
| 05 | Plan view, dimensions |
| 06 | Front view and base car holes |
| 07 | Crab claw: V geometry, 44–66 mm bottle table |
| 08 | Motion envelope, ±45° |
| 09 | How the clamp feels (six moods, one pick-and-place cycle) |
| 10 | Build sheet: print list, hardware, fits, assembly |
| 11 | 1 : 1 drilling template for the base (check the 100 mm bar) |

Every view is projected from the real v16 meshes (`out_v16/viewer/parts*.json`, built by `cad/clamp_arm_v16.py`) and the numbers come from `out_v16/report.json` and the v16 print list. Nothing is redrawn by hand.

## Rebuild

```bash
cd docs/v16_a4_pack/_build
python3 renders.py          # z-buffer renders of the meshes -> img/
python3 build_all.py        # writes pack.html
node render_pdf.js pack.pdf # Chromium -> A4 PDF
```

Needs numpy, Pillow, and Playwright with Chromium. `render.py` is a small numpy rasteriser (no CAD kernel needed).
