import sys, importlib.util, json
def load(p):
    spec = importlib.util.spec_from_file_location("tl", p); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
def kws(p):
    m = load(p); out = []
    for name in dir(m):
        v = getattr(m, name)
        if isinstance(v, list):
            for g in v:
                if isinstance(g, dict) and g.get("kind") in ("text",) and "text" in g:
                    parts = g.get("parts"); t0 = parts[0][2] if parts and isinstance(parts[0], (list, tuple)) and len(parts[0]) > 2 else g.get("t0")
                    out.append((round(float(t0), 3) if t0 is not None else None, g["text"], g.get("t1")))
    return sorted(set(out), key=lambda r: (r[0] or 0, r[1]))
a = kws(sys.argv[1]); b = kws(sys.argv[2])
print(len(a), "keywords in", sys.argv[1]); 
for r in a: print("  ", r)
print("IDENTICAL" if a == b else "DIFFERENT")
if a != b:
    print("only in A:", [r for r in a if r not in b]); print("only in B:", [r for r in b if r not in a])
