"""Write concept/final_out.html: the final electronics-box plan, with sizes from dimensions.yaml."""
import json, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "tools"))
from layout import load
D = load()
src = (HERE / "concept" / "final.html").read_text()
out = src.replace("/*__DATA__*/null", json.dumps(dict(parts=D["parts"], car=D["car"]), default=str).replace("</", "<\\/"))
(HERE / "concept" / "final_out.html").write_text(out)
print("wrote concept/final_out.html", len(out) // 1024, "KB")
