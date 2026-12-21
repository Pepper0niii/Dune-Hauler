"""Pack the v4 meshes into concept/v4-viewer/models.js for the 3D viewer page (concept/v4-viewer/index.html).

    python electronics-stack/cad/build_parts_v4.py && python electronics-stack/cad/build_cover_v4.py
    python electronics-stack/cad/render_v4.py          # also writes cad/out_v4/viewer/*.stl
    python electronics-stack/tools/build_viewer_v4.py

Open concept/v4-viewer/index.html in a browser (keep models.js beside it). Big meshes are thinned to 20k faces.
"""
import base64, io, json, pathlib
import trimesh

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC, DST = ROOT / "cad" / "out_v4" / "viewer", ROOT / "concept" / "v4-viewer" / "models.js"
d = {}
for f in sorted(SRC.glob("*.stl")):
    m = trimesh.load(f)
    if len(m.faces) > 20000:
        m = m.simplify_quadric_decimation(face_count=20000)
    b = io.BytesIO()
    m.export(b, file_type="stl")
    d[f.stem] = base64.b64encode(b.getvalue()).decode()
DST.write_text("window.MODELS=" + json.dumps(d) + ";")
print(f"{len(d)} meshes, {DST.stat().st_size / 1e6:.1f} MB -> {DST}")
