"""Download CC0 Poly Haven assets (models as glTF, textures as glTF material sets, HDRIs) into blender/assets/polyhaven.
Writes SOURCES.json with each asset's id, page URL and licence (CC0)."""
import json, sys, urllib.request, hashlib
from pathlib import Path
OUT = Path(__file__).resolve().parent.parent / "assets" / "polyhaven"
def get(url): 
    req = urllib.request.Request(url, headers={"User-Agent": "lucid-dreaming-preview/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r: return r.read()
def fetch(entry, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and hashlib.md5(dest.read_bytes()).hexdigest() == entry["md5"]: return
    data = get(entry["url"]); assert hashlib.md5(data).hexdigest() == entry["md5"], entry["url"]; dest.write_bytes(data)
def asset(kind, aid, res):
    files = json.loads(get(f"https://api.polyhaven.com/files/{aid}"))
    if kind == "hdri":
        e = files["hdri"][res]["hdr"]; fetch(e, OUT / "hdri" / f"{aid}_{res}.hdr")
    else:
        fmt = "gltf" if "gltf" in files else "blend"
        g = files[fmt][res][fmt]; base = OUT / kind / aid
        fetch(g, base / Path(g["url"]).name)
        for rel, e in g["include"].items(): fetch(e, base / rel)
    return {"id": aid, "type": kind, "res": res, "page": f"https://polyhaven.com/a/{aid}", "license": "CC0 1.0"}
if __name__ == "__main__":
    spec = json.loads(sys.argv[1]); src = OUT / "SOURCES.json"
    rec = json.loads(src.read_text()) if src.exists() else {}
    for kind, items in spec.items():
        for aid, res in items.items():
            rec[aid] = asset(kind, aid, res); print("ok", kind, aid)
            src.write_text(json.dumps(rec, indent=1))
