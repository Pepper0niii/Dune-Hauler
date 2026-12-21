"""Build concept/index.html from concept/viewer.html and the current sizes.

    python electronics-stack/tools/build_concept.py

concept/index.html is generated: edit viewer.html or dimensions.yaml, never index.html.
"""
import json, pathlib, sys
import yaml

HERE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "tools"))
from layout_v1_concept import build, load, check

raw = yaml.safe_load((HERE / "dimensions.yaml").read_text())
status = {}
def walk(n, path=""):
    if isinstance(n, dict):
        if "status" in n:
            status[path] = n["status"]
            return
        for k, x in n.items():
            walk(x, f"{path}.{k}" if path else k)
walk(raw)

lay = build()
probs, _ = check(lay)
if probs:
    sys.exit("layout problems, not building:\n" + "\n".join(probs))
data = json.dumps(dict(lay=lay, dims=load(), status=status), separators=(",", ":"), default=str)
src = (HERE / "concept" / "viewer.html").read_text()
assert "/*__DATA__*/null" in src
out = src.replace("/*__DATA__*/null", data.replace("</", "<\\/"))
(HERE / "concept" / "index.html").write_text(out)
print(f"wrote concept/index.html ({len(out) // 1024} KB)")
