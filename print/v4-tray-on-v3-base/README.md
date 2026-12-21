# v4 tray on the v3 base (2026-12-07)

The v4 layout (same parts, grooves, power block, clamp dogs) as a flat tray **without rails**, to bolt onto the v3 base
that is already printed and on the car. Build: `V4_VARIANT=on_v3_base python cad/build_parts_v4.py` (output in
`cad/out_v4_on_v3/`), checks: `check_print.py out_v4_on_v3`, `V4_VARIANT=on_v3_base python cad/check_fit_v4.py`.

- `tray_on_v3_base.stl`: prints **floor down, flat, no supports**: about 91 g PETG. Same settings as `print/v4-base` but
  supports off and no brim needed. The hub clamp dogs are the ones in `print/v4-base/`.
- Floor is 6.6 mm (v4: 5) so 2 grooves underneath can clear the v3 base's zip ties without thinning the wire grooves.
- **Mounting:** 4 × M3 heat-set inserts (5 mm × 4) pressed into the 4 holes underneath; 4 × M3 × 4 up through the v3
  base's box holes into them, exactly as the v3 box was held. The tray's front edge stays 3 mm from the arm base and it
  hangs 17 mm behind the v3 plate (and 8 mm past it each side).
- Everything sits 4.6 mm higher than on the one-piece v4 base (v3 plate top 16.5 above the deck, thicker floor).
- The optional cover is not made for this variant.
