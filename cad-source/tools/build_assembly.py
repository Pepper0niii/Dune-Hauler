"""Write concept/assembly_out.html: the animated, interactive assembly guide (real print meshes + layout positions)."""
import base64, json, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from layout import build
OUT = ROOT / "cad" / "out"
stl = {n: base64.b64encode((OUT / "preview" / f"{n}.stl").read_bytes()).decode()
       for n in ("box", "base", "lid", "shelf", "remote_carrier", "buck_plate", "hub_clamp_left", "hub_clamp_right")}
stl["coupon"] = base64.b64encode((OUT / "petg_fit_coupon.stl").read_bytes()).decode()
lay = build()
lay.pop("comps", None)
src = (ROOT / "concept" / "assembly.html").read_text()
out = ROOT / "concept" / "assembly_out.html"
html = src.replace("/*__DATA__*/null", json.dumps(dict(lay=lay, stl=stl), default=str).replace("</", "<\\/"))
out.write_text(html)
(ROOT / "concept" / "assembly-guide.html").write_text(html)  # committed copy for GitHub
print("wrote", out, out.stat().st_size // 1024, "KB")
