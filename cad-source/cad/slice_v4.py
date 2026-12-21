"""Slice every v4 part with PrusaSlicer (cad/petg_p1s_v4.ini) and report grams, time, supports and warnings.

    python electronics-stack/cad/slice_v4.py        # cad/out_v4/slice/*.gcode, slice_report.json, preview PNGs

Supports are switched on only for the parts named in cad/out_v4/support_plan.json (organic/tree, build plate only),
matching the plan check_print.py reports. A preview PNG per supported part shows the model and support toolpaths.
"""
import json, pathlib, re, subprocess, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / (sys.argv[1] if len(sys.argv) > 1 else "out_v4")
SL = OUT / "slice"
SL.mkdir(exist_ok=True)
INI = HERE / "petg_p1s_v4.ini"
PLAN = json.loads((OUT / "support_plan.json").read_text())


def parse(gcode):
    txt = gcode.read_text(errors="ignore")
    g = re.search(r"filament used \[g\] = ([\d.]+)", txt)
    t = re.search(r"estimated printing time \(normal mode\) = (.+)", txt)
    return float(g.group(1)) if g else None, t.group(1).strip() if t else None, txt


def preview(txt, png, title):
    """Side and top views of the toolpaths: model in grey, support in orange."""
    pts = {"model": [], "support": []}
    kind, x, y, z = "model", 0.0, 0.0, 0.0
    for line in txt.splitlines():
        if line.startswith(";TYPE:"):
            kind = "support" if "Support" in line else "model"
        elif line.startswith("G1"):
            m = dict(re.findall(r"([XYZE])([-\d.]+)", line))
            x, y, z = float(m.get("X", x)), float(m.get("Y", y)), float(m.get("Z", z))
            if "E" in m and float(m["E"]) > 0:
                pts[kind].append((x, y, z))
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.8), dpi=120)
    for k, c, s in (("model", "#9aa5ad", 0.15), ("support", "#ef6c00", 0.25)):
        a = np.array(pts[k][::3]) if pts[k] else np.zeros((0, 3))
        if len(a):
            ax[0].scatter(a[:, 0], a[:, 2], s=s, c=c, label=k, rasterized=True)
            ax[1].scatter(a[:, 0], a[:, 1], s=s, c=c, rasterized=True)
    ax[0].set_title("side (x, z)"); ax[1].set_title("top (x, y)")
    for a_ in ax:
        a_.set_aspect("equal"); a_.set_xticks([]); a_.set_yticks([])
    ax[0].legend(markerscale=20, loc="upper right", fontsize=8)
    fig.suptitle(title, fontsize=11)
    fig.savefig(png, bbox_inches="tight")
    plt.close(fig)


rep = {}
for stl in sorted(OUT.glob("*.stl")):
    name = stl.stem
    sup = name in PLAN
    args = ["prusa-slicer", "--export-gcode", "--load", str(INI), "--output", str(SL / f"{name}.gcode")]
    if sup:
        args += ["--support-material", "--support-material-auto", "--support-material-buildplate-only"]
    r = subprocess.run(args + [str(stl)], capture_output=True, text=True)
    warn = [l for l in (r.stdout + r.stderr).splitlines() if "warn" in l.lower() or "error" in l.lower()]
    grams, time, txt = parse(SL / f"{name}.gcode") if (SL / f"{name}.gcode").exists() else (None, None, "")
    sup_g = None
    if sup and txt:
        # support share: extrusion length in support sections
        e_sup = e_all = 0.0
        kind = "model"
        for line in txt.splitlines():
            if line.startswith(";TYPE:"):
                kind = "support" if "Support" in line else "model"
            elif line.startswith("G1") and " E" in line:
                e = float(re.search(r"E([-\d.]+)", line).group(1))
                if e > 0:
                    e_all += e
                    e_sup += e if kind == "support" else 0
        sup_g = round(grams * e_sup / e_all, 1) if e_all else None
        preview(txt, OUT / "slice" / f"{name}_preview.png", f"{name}: PrusaSlicer toolpaths, PETG, supports in orange ({sup_g} g of {grams} g)")
    rep[name] = dict(grams=grams, support_grams=sup_g, time_prusaslicer=time, supports="organic, build plate only" if sup else "off", warnings=warn, ok=r.returncode == 0)
    print(f"{'ok  ' if r.returncode == 0 else 'FAIL'} {name:12} {grams} g ({sup_g} g support), {time}, supports {'on' if sup else 'off'}" + (f"  warnings: {warn}" if warn else ""))
(OUT / "slice_report.json").write_text(json.dumps(rep, indent=1))
sys.exit(0 if all(v["ok"] for v in rep.values()) else 1)
