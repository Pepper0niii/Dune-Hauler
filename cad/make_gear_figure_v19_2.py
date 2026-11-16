#!/usr/bin/env python3
"""Draw docs/v19.2_gear_mesh.png: the claw gears of v19.1 and v19.2 side by side, in mesh at the closed-claw angle, with
the play, tip gap and contact ratio of each (from clamp_arm_v19_2.mesh_numbers).

    python cad/make_gear_figure_v19_2.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clamp_arm_v19_2 as V  # noqa: E402
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

V19 = V.V19
m, z, pad = V19.GEAR_M, V19.GEAR_Z, V19.GEAR_PA
fig, axs = plt.subplots(1, 2, figsize=(11, 5.6))
for ax, (bl, x, title) in zip(axs, ((0.25, 0.0, "v19.1"), (V.GEAR_BL, V.SHIFT, "v19.2"))):
    gl = V.involute_gear(m, z, *V19.PA, 90.0, backlash=bl, pa_deg=pad, x=x)
    gr = V.involute_gear(m, z, *V19.PB, -90.0 + 180.0 / z, backlash=bl, pa_deg=pad, x=x)
    for g, c in ((gl, "#3b7dd8"), (gr, "#d8823b")):
        xs, ys = g.exterior.xy
        ax.fill(xs, ys, color=c, alpha=0.9, lw=0.6, ec="k")
    n = V.mesh_numbers(bl, x, step=10.0)
    ax.set_xlim(-9, 9)
    ax.set_ylim(-7, 7)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(f"{title}: teeth {bl:.2f} mm thin, profile shift +{x:.3f}, axes {V19.CD} mm apart\n"
                 f"play {n['play_deg'][1]:.1f}° ({n['play_at_pitch_mm']:.2f} mm at the pitch circle), tip-to-root gap "
                 f"{n['tip_to_root_gap_mm']:.2f} mm, contact ratio {n['contact_ratio']:.2f}", fontsize=9.5)
fig.suptitle("Claw gears in mesh (module 2, 12 teeth, 25°, same axes): v19.2 fills the gap", fontsize=11)
plt.tight_layout()
out = os.path.join(V.Y.ROOT, "docs", "v19.2_gear_mesh.png")
plt.savefig(out, dpi=110)
print("wrote", out)
