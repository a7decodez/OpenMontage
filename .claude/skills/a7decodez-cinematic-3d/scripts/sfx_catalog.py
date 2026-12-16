#!/usr/bin/env python3
"""Searchable SFX catalogue for A7Decodez productions.

Indexes the sound libraries already on the machine (it copies no audio) and maps every sound to the
A7Decodez production categories. Each entry keeps its source, licence and absolute path.

  python3 sfx_catalog.py build  [--out DIR]          # writes sfx_catalogue.json + SFX_CATALOGUE.md
  python3 sfx_catalog.py search "riser into reveal" [--cat risers] [--max-dur 3] [--n 8] [--commercial]
  python3 sfx_catalog.py gaps                       # A7 categories with too few sounds

Library roots (override with environment variables):
  SFX_KIT      a7decodez/sfx-kit           (CC0, 320 sounds with sync points)       default /home/user/a7decodez/sfx-kit
  AVE_LIBRARY  agent-video-editor library  (CC0, 113 sfx + 15 music)               default /home/user/ext/agent-video-editor/skills/editing-videos/library
  OM_SFX       OpenMontage hyperframes sfx (Pixabay Content Licence, 20 sounds)   default /home/user/OpenMontage/.agents/skills/hyperframes-media/assets/sfx
  A7_SFX_KIT   a7decodez/A7-Sfx-kit-       (empty on GitHub as of 2026-12-16; indexed when it has a sounds.json)
A missing library is reported and skipped, never invented.
"""
import json, os, re, sys, argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_OUT = HERE.parent / "references"

ROOTS = {
    "sfx-kit": os.environ.get("SFX_KIT", "/home/user/a7decodez/sfx-kit"),
    "agent-video-editor": os.environ.get("AVE_LIBRARY", "/home/user/ext/agent-video-editor/skills/editing-videos/library"),
    "openmontage-hyperframes": os.environ.get("OM_SFX", "/home/user/OpenMontage/.agents/skills/hyperframes-media/assets/sfx"),
    "a7-sfx-kit": os.environ.get("A7_SFX_KIT", "/home/user/A7-Sfx-kit-"),
}

# A7 production categories -> words that place a sound in them (matched on category, id, name, tags, description).
A7_CATS = {
    "cinematic_impacts": ["cinematic-hits", "impact", "impacts", "hit", "boom", "booms", "slam", "thud", "sub drop", "braam", "stinger"],
    "whooshes": ["whoosh", "whooshes", "swish", "swoosh", "zip", "whip"],
    "risers": ["riser", "risers", "rise", "rising", "build", "builds", "tension", "reverse whoosh", "reverse-whooshes", "faller", "anticipation"],
    "mechanical": ["mechanical", "clock", "tick", "ticking", "gear", "gears", "ratchet", "latch", "lever", "motor", "servo", "spring", "crank", "machine"],
    "industrial_ambience": ["industrial", "hvac", "hum", "factory", "machinery", "drone", "engine", "rumble"],
    "lab_science": ["lab", "laboratory", "scan", "scanner", "data", "digital", "beep", "monitor", "blip", "electronic", "computer", "sci-fi", "hologram"],
    "water_liquid": ["water", "liquid", "drip", "drips", "splash", "bubble", "bubbles", "pour", "fluid", "underwater"],
    "particles": ["shimmer", "shimmers", "sparkle", "sparkles", "glitter", "dust", "magic", "twinkle", "particle", "particles", "granular", "glint"],
    "environment_ambience": ["ambience", "ambient", "room tone", "room-tone", "wind", "rain", "forest", "night", "atmosphere"],
    "transitions": ["transition", "transitions", "whoosh", "reverse whoosh", "swipe", "riser", "faller", "glitch", "sweep", "stinger"],
}
LICENCE_OK_COMMERCIAL = {"CC0 1.0", "CC0", "Pixabay Content License"}


def _norm(s):
    return re.sub(r"\s+", " ", str(s or "").lower())


def classify(e):
    hay = " ".join(_norm(x) for x in [e["category"], e["id"], e["name"], " ".join(e["tags"]), e["description"], " ".join(e["use_for"])])
    cats = [c for c, words in A7_CATS.items() if any(re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", hay) for w in words)]
    return cats or ["other"]


def load_sfx_kit(root):
    p = Path(root) / "sounds.json"
    if not p.exists(): return [], f"sfx-kit: no sounds.json at {root}"
    d = json.load(open(p)); lic = "CC0 1.0"
    out = []
    for s in d["sounds"]:
        f = Path(root) / s["file"]
        out.append(dict(id="sfxkit:" + s["id"], source="a7decodez/sfx-kit", licence=lic, attribution=False,
                        path=str(f), exists=f.exists(), category=s.get("category", ""), name=s.get("name", s["id"]),
                        description=s.get("description", ""), use_for=s.get("use_for", []), avoid_for=s.get("avoid_for", []),
                        tags=s.get("tags", []), duration=s.get("duration"),
                        sync_at=(s.get("sync") or {}).get("at"), sync_meets=(s.get("sync") or {}).get("meets"),
                        lufs=(s.get("level") or {}).get("lufs")))
    return out, f"sfx-kit: {len(out)} sounds"


def load_ave(root):
    p = Path(root) / "catalog.json"
    if not p.exists(): return [], f"agent-video-editor: no catalog.json at {root}"
    d = json.load(open(p)); out = []
    for s in d["sounds"]:
        f = Path(root) / s["file"]
        out.append(dict(id="ave:" + s["id"], source="kmilo93sd/agent-video-editor", licence=s.get("license", "?"),
                        attribution=bool(s.get("attribution_required")), path=str(f), exists=f.exists(),
                        category=s.get("category", ""), name=s["id"].replace("-", " "), description=s.get("suggested_use", ""),
                        use_for=[], avoid_for=[], tags=s["id"].split("-"), duration=s.get("duration_s"), sync_at=None,
                        sync_meets=None, lufs=s.get("lufs"), origin=s.get("origin")))
    return out, f"agent-video-editor: {len(out)} sounds (incl. music)"


def load_om(root):
    p = Path(root) / "manifest.json"
    if not p.exists(): return [], f"openmontage-hyperframes: no manifest.json at {root}"
    d = json.load(open(p)); out = []
    for k, s in d.items():
        f = Path(root) / s["file"]
        out.append(dict(id="om:" + k, source="OpenMontage hyperframes-media (Pixabay)", licence="Pixabay Content License",
                        attribution=False, path=str(f), exists=f.exists(), category="", name=k.replace("-", " "),
                        description=s.get("description", ""), use_for=[], avoid_for=[], tags=k.split("-"),
                        duration=s.get("duration"), sync_at=None, sync_meets=None, lufs=None))
    return out, f"openmontage-hyperframes: {len(out)} sounds"


def load_a7(root):
    p = Path(root) / "sounds.json"
    if not Path(root).exists(): return [], f"A7-Sfx-kit: not cloned at {root}"
    if not p.exists():
        n = len([x for x in Path(root).rglob("*") if x.suffix.lower() in (".wav", ".mp3", ".flac", ".ogg")])
        return [], f"A7-Sfx-kit: no sounds.json ({n} audio files found); the GitHub repository was empty when this skill was built"
    sounds, msg = load_sfx_kit(root)
    for s in sounds: s["id"] = s["id"].replace("sfxkit:", "a7:"); s["source"] = "a7decodez/A7-Sfx-kit-"; s["licence"] = "owner"
    return sounds, msg.replace("sfx-kit", "A7-Sfx-kit")


def build(out_dir):
    entries, report = [], []
    for loader, key in ((load_sfx_kit, "sfx-kit"), (load_ave, "agent-video-editor"), (load_om, "openmontage-hyperframes"), (load_a7, "a7-sfx-kit")):
        e, msg = loader(ROOTS[key]); entries += e; report.append(msg)
    for e in entries: e["a7_categories"] = classify(e)
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    json.dump(dict(built_from=ROOTS, report=report, count=len(entries), sounds=entries), open(out_dir / "sfx_catalogue.json", "w"), indent=1)
    write_md(entries, report, out_dir / "SFX_CATALOGUE.md")
    for m in report: print(m)
    print(f"{len(entries)} entries -> {out_dir/'sfx_catalogue.json'}")
    return entries


def write_md(entries, report, path):
    L = ["# SFX catalogue (generated by scripts/sfx_catalog.py build; do not edit by hand)", "",
         "Sources indexed:", *[f"- {m}" for m in report], "",
         "Licences: sfx-kit and agent-video-editor are CC0 1.0 (commercial use, no credit). OpenMontage hyperframes",
         "sounds are under the Pixabay Content Licence (commercial use, no credit; do not resell the raw files).",
         "Check `licence` per entry before a commercial release.", ""]
    for c in list(A7_CATS) + ["other"]:
        rows = [e for e in entries if c in e["a7_categories"] and e.get("category") != "music"]
        L += [f"## {c} ({len(rows)})", "", "| id | dur s | sync s | licence | use |", "|---|---|---|---|---|"]
        for e in sorted(rows, key=lambda e: e["id"])[:60]:
            use = (e["use_for"][0] if e["use_for"] else e["description"])[:70].replace("|", "/")
            L.append(f"| {e['id']} | {e['duration'] if e['duration'] is not None else ''} | {e['sync_at'] if e['sync_at'] is not None else ''} | {e['licence']} | {use} |")
        if len(rows) > 60: L.append(f"| … {len(rows) - 60} more: use `search` | | | | |")
        L.append("")
    Path(path).write_text("\n".join(L))


def load_catalogue(out_dir):
    p = Path(out_dir) / "sfx_catalogue.json"
    if not p.exists(): return build(out_dir)
    return json.load(open(p))["sounds"]


def search(entries, query, cat=None, max_dur=None, n=8, commercial=False):
    q = [w for w in re.findall(r"[a-z0-9]+", query.lower()) if len(w) > 2]
    res = []
    for e in entries:
        if e.get("category") == "music": continue
        if cat and cat not in e["a7_categories"]: continue
        if max_dur is not None and (e["duration"] or 0) > max_dur: continue
        if commercial and e["licence"] not in LICENCE_OK_COMMERCIAL: continue
        good = _norm(" ".join([e["name"], e["id"], " ".join(e["tags"]), " ".join(e["use_for"]), e["description"], e["category"]]))
        bad = _norm(" ".join(e["avoid_for"]))
        score = sum(2.0 if w in _norm(e["name"] + " " + " ".join(e["tags"])) else 1.0 for w in q if w in good)
        score -= sum(1.5 for w in q if w in bad)
        score += 0.3 if e.get("sync_at") is not None else 0      # sounds with a measured sync point place more precisely
        score += 0.2 if e["exists"] else -5                       # a file that is not on disk cannot be used
        if score > 0: res.append((score, e))
    res.sort(key=lambda x: -x[0])
    return [e for _, e in res[:n]]


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("--out", default=str(DEFAULT_OUT))
    s = sub.add_parser("search"); s.add_argument("query"); s.add_argument("--cat"); s.add_argument("--max-dur", type=float)
    s.add_argument("--n", type=int, default=8); s.add_argument("--commercial", action="store_true"); s.add_argument("--out", default=str(DEFAULT_OUT))
    g = sub.add_parser("gaps"); g.add_argument("--out", default=str(DEFAULT_OUT)); g.add_argument("--min", type=int, default=5)
    a = ap.parse_args()
    if a.cmd == "build": build(a.out); return
    entries = load_catalogue(a.out)
    if a.cmd == "search":
        for e in search(entries, a.query, a.cat, a.max_dur, a.n, a.commercial):
            sync = f" sync@{e['sync_at']}s" if e.get("sync_at") is not None else ""
            print(f"{e['id']:44s} {str(e['duration'] or ''):>6}s{sync:12s} [{e['licence']}] {','.join(e['a7_categories'])}\n    {e['path']}")
    else:
        for c in A7_CATS:
            k = sum(1 for e in entries if c in e["a7_categories"] and e["exists"] and e.get("category") != "music")
            print(f"{c:22s} {k:4d} {'GAP: synthesise or source CC0' if k < a.min else ''}")


if __name__ == "__main__":
    main()
