"""Write concept/assembly-guide-v4.html: the animated assembly guide for print design v4 (both base options).

    python electronics-stack/cad/build_parts_v4.py
    V4_VARIANT=on_v3_base python electronics-stack/cad/build_parts_v4.py
    python electronics-stack/cad/build_cover_v4.py
    python electronics-stack/tools/build_assembly_v4.py

It reuses the v3 guide's engine (concept/assembly.html: renderer, step player, iron, meters, labels, X-ray) and
splices in the v4 parts, wires, rigs and steps from concept/assembly-v4-steps.js. Meshes are the real print parts in
their assembled positions; positions come from tools/layout_v4.py. Open the page with #b for option B (tray on the
printed v3 base); the switch at the top of the page does the same.
"""
import base64, json, pathlib, re, sys, tempfile
import cadquery as cq

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "cad"))
import layout_v4  # noqa: E402

A_OUT, B_OUT = ROOT / "cad" / "out_v4", ROOT / "cad" / "out_v4_on_v3"


def stl_b64_from_step(path, tol=0.12):
    s = cq.importers.importStep(str(path))
    with tempfile.NamedTemporaryFile(suffix=".stl") as f:
        cq.exporters.export(s, f.name, tolerance=tol, angularTolerance=0.3)
        return base64.b64encode(pathlib.Path(f.name).read_bytes()).decode()


def stl_b64(shape, tol=0.12):
    with tempfile.NamedTemporaryFile(suffix=".stl") as f:
        cq.exporters.export(shape, f.name, tolerance=tol, angularTolerance=0.3)
        return base64.b64encode(pathlib.Path(f.name).read_bytes()).decode()


def lay(D):
    L = layout_v4.build(D)
    keep = ("TL", "TW", "IX", "IY", "FT", "RT", "deck_x", "hub", "pca", "buck", "remote", "dock", "fuse", "switch", "bridge",
            "block", "bars", "grooves", "cuts", "pins", "rails", "comps", "usb")
    return {k: L[k] for k in keep}


D = layout_v4.load()
layA = lay(D)
DB = layout_v4.load()
DB["v4"]["tray"]["floor"] = DB["v4"]["on_v3_base"]["floor"]
layB = lay(DB)

# option B: the v3 base in the v4 tray frame, and the 4 holes / 2 tie positions
import layout as l3  # noqa: E402
import build_parts as bp3  # noqa: E402
L3 = l3.build()
dx = (L3["L"] / 2 + (D["car"]["deck"]["length"] - D["car"]["arm_base_gap"] - L3["L"])) - layA["deck_x"]
layB["holesB"] = [(x + dx, y) for x, y in L3["tabs"]]
layB["tiesB"] = [x + dx for x in L3["base"]["tie_x"]]
v3base = bp3.make_base().translate((dx, 0, 0))

stl = {"baseA": stl_b64_from_step(A_OUT / "base.step"), "trayB": stl_b64_from_step(B_OUT / "base.step"),
       "v3base": stl_b64(v3base)}
for k in (1, 2, 3):
    stl[f"dogA{k}"] = stl_b64_from_step(A_OUT / f"hub_clamp_{k}.step")
    stl[f"dogB{k}"] = stl_b64_from_step(B_OUT / f"hub_clamp_{k}.step")
cov = A_OUT / "assembled" / "cover.stl"
if cov.exists():
    import trimesh, io
    m = trimesh.load(cov).simplify_quadric_decimation(face_count=16000)
    b = io.BytesIO(); m.export(b, file_type="stl")
    stl["cover"] = base64.b64encode(b.getvalue()).decode()

src = (ROOT / "concept" / "assembly.html").read_text()
steps = (ROOT / "concept" / "assembly-v4-steps.js").read_text()
# splice: v3 objects/wires/rigs/steps out, v4 in (the engine before and after stays)
a = src.index("/* ---------- objects ---------- */")
b = src.index("const IDX={};")
src = src[:a] + steps + "\n" + src[b:]
# v4 has no box-frame layout object, its own bench height, and its own header
src = src.replace("const LO=DATA.lay;", "")
src = re.sub(r"const BENCH_Z=-16\.5;", "", src, count=1)
src = src.replace("bench.position.copy(V(-20,-10,BENCH_Z-.3))", "bench.position.copy(V(-20,-10,(((location.hash||'').toLowerCase()==='#b')?-16.5:-13.5)-.3))")
src = src.replace("<title>Dune Hauler electronics box: interactive assembly</title>", "<title>Dune Hauler base v4: interactive assembly</title>")
src = src.replace("<div><h1>Dune Hauler electronics box</h1><p>Interactive assembly · CCQ graduation project · drag to turn, scroll to zoom</p></div>",
                  "<div><h1>Dune Hauler base v4</h1><p>Interactive assembly · CCQ graduation project · drag to turn, scroll to zoom</p></div>"
                  "<div id=\"variant\" style=\"pointer-events:auto;display:flex;gap:6px;margin-left:10px\">"
                  "<a href=\"#a\" onclick=\"setTimeout(()=>location.reload(),10)\" class=\"vbtn\" data-v=\"A\">A · one-piece base</a>"
                  "<a href=\"#b\" onclick=\"setTimeout(()=>location.reload(),10)\" class=\"vbtn\" data-v=\"B\">B · tray on v3 base</a></div>")
src = src.replace("@media (max-width:860px){", ".vbtn{font:600 12px Inter,system-ui,sans-serif;color:var(--quiet);text-decoration:none;border:1px solid var(--line);border-radius:999px;padding:5px 11px;background:rgba(255,255,255,.04);white-space:nowrap}"
                  ".vbtn.on{background:#f2994a;color:#1b1206;border-color:transparent}\n@media (max-width:860px){#variant .vbtn{padding:4px 8px;font-size:11px}")
src = src.replace("frameSettle(-1);$('#loading').style.display='none';",
                  "document.querySelectorAll('.vbtn').forEach(a=>a.classList.toggle('on',a.dataset.v===VAR));frameSettle(-1);$('#loading').style.display='none';")
data = json.dumps(dict(layA=layA, layB=layB, stl=stl), default=str).replace("</", "<\\/")
html = src.replace("/*__DATA__*/null", data)
out = ROOT / "concept" / "assembly-guide-v4.html"
out.write_text(html)
print("wrote", out, out.stat().st_size // 1024, "KB")
