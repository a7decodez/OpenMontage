#!/usr/bin/env python3
"""Fetch CC0 ambience and atmosphere recordings from Wikimedia Commons into the A7 sound library.

Only files whose Commons licence metadata says exactly CC0 are accepted, and the licence is read per file from the
Commons API (extmetadata.LicenseShortName); a file without that tag is skipped, never assumed. Every accepted file is
recorded with its page URL, author, licence URL and SHA-1, and duplicates (same SHA-1 or same page) are skipped.

  python3 sfx_fetch_commons.py [--lib DIR] [--per-query 3] [--max-mb 12] [--dry-run]

The library (default $A7_LIBRARY or /home/user/a7-sfx-library) gets the files under commons/ and a sounds.json in the
sfx-kit format, which scripts/sfx_catalog.py indexes. Network: commons.wikimedia.org and upload.wikimedia.org only.
"""
import argparse, hashlib, json, os, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

UA = "A7SfxCatalogue/1.0 (CC0 audio fetcher; generic client)"
API = "https://commons.wikimedia.org/w/api.php"
# (A7 category, search query, tags) - queries chosen for documentary beds and atmospheres
QUERIES = [
    ("environment_ambience", "rain ambience", ["rain", "weather", "ambience"]),
    ("environment_ambience", "heavy rain", ["rain", "weather", "storm"]),
    ("environment_ambience", "thunder", ["thunder", "storm", "weather"]),
    ("environment_ambience", "wind howling", ["wind", "weather", "ambience"]),
    ("environment_ambience", "forest ambience birds", ["forest", "nature", "birds", "ambience"]),
    ("environment_ambience", "dawn chorus", ["birds", "nature", "morning", "ambience"]),
    ("environment_ambience", "night crickets", ["night", "insects", "nature", "ambience"]),
    ("environment_ambience", "ocean waves", ["ocean", "sea", "water", "nature"]),
    ("environment_ambience", "stream brook water", ["stream", "water", "nature"]),
    ("environment_ambience", "city street ambience", ["city", "urban", "traffic", "ambience"]),
    ("environment_ambience", "traffic", ["city", "traffic", "urban"]),
    ("environment_ambience", "crowd ambience", ["crowd", "people", "city"]),
    ("environment_ambience", "room tone", ["room tone", "interior", "ambience"]),
    ("environment_ambience", "fire crackling", ["fire", "crackle", "warm"]),
    ("environment_ambience", "cave dripping", ["cave", "drip", "water", "underground"]),
    ("water_liquid", "underwater", ["underwater", "water", "bubbles"]),
    ("water_liquid", "bubbles", ["bubbles", "water", "liquid"]),
    ("lab_science", "laboratory", ["lab", "laboratory", "machine"]),
    ("lab_science", "hospital monitor beep", ["lab", "medical", "beep", "monitor"]),
    ("industrial_ambience", "factory machinery", ["industrial", "factory", "machinery"]),
    ("industrial_ambience", "engine room", ["industrial", "engine", "hum"]),
    ("mechanical", "clock ticking", ["clock", "tick", "mechanical"]),
    ("environment_ambience", "space ambience", ["space", "atmosphere", "drone"]),
]
AUDIO_MIME = {"audio/ogg", "application/ogg", "audio/x-wav", "audio/wav", "audio/flac", "audio/x-flac", "audio/mpeg", "audio/webm"}


PACE = 3.0


def get(url, tries=8):
    for i in range(tries):
        try:
            time.sleep(PACE); req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r: return r.read()
        except urllib.error.HTTPError as e:      # 429: Commons asks automated clients to slow down
            if i == tries - 1: raise
            if e.code != 429: raise
            time.sleep(max(int(e.headers.get("Retry-After") or 0) + 5, 10 * 2 ** min(i, 3)))
        except Exception:
            if i == tries - 1: raise
            time.sleep(2 ** i)


def search(q, limit):
    p = dict(action="query", format="json", generator="search", gsrsearch=f"{q} filetype:audio", gsrnamespace="6",
             gsrlimit=str(max(10, limit * 6)), prop="imageinfo", iiprop="url|size|mime|sha1|extmetadata")
    d = json.loads(get(API + "?" + urllib.parse.urlencode(p)))
    if "error" in d: raise RuntimeError(f"Commons API: {d['error'].get('code')}: {d['error'].get('info')}")
    return list((d.get("query") or {}).get("pages", {}).values())


def clean(s):
    return re.sub(r"<[^>]+>", "", s or "").strip()


def probe(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)], capture_output=True, text=True)
    try: return round(float(r.stdout.strip()), 3)
    except ValueError: return None


def loudness(f):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", str(f), "-t", "60", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1]) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lib", default=os.environ.get("A7_LIBRARY", "/home/user/a7-sfx-library"))
    ap.add_argument("--per-query", type=int, default=3); ap.add_argument("--max-mb", type=float, default=12)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", help="comma-separated words: run only the queries that contain one of them")
    ap.add_argument("--pace", type=float, default=3.0, help="seconds between requests (raise it if Commons answers 429)")
    a = ap.parse_args()
    global PACE; PACE = a.pace
    lib = Path(a.lib); (lib / "commons").mkdir(parents=True, exist_ok=True)
    mf = lib / "sounds.json"
    d = json.load(open(mf)) if mf.exists() else {"name": "A7 sound library", "sounds": []}
    have_sha = {s.get("sha1") for s in d["sounds"]}; have_page = {s.get("source_url") for s in d["sounds"]}
    added, skipped = 0, {"licence": 0, "duplicate": 0, "size": 0, "mime": 0}
    for cat, q, tags in QUERIES:
        if a.only and not any(w.strip() in q for w in a.only.split(",")): continue
        got = 0
        for pg in search(q, a.per_query):
            if got >= a.per_query: break
            ii = (pg.get("imageinfo") or [{}])[0]; em = ii.get("extmetadata", {})
            lic = clean((em.get("LicenseShortName") or {}).get("value"))
            if lic.upper() not in ("CC0", "CC0 1.0", "CC-ZERO"): skipped["licence"] += 1; continue
            if ii.get("mime") not in AUDIO_MIME: skipped["mime"] += 1; continue
            if ii.get("size", 0) > a.max_mb * 1e6: skipped["size"] += 1; continue
            page = ii.get("descriptionurl")
            if ii.get("sha1") in have_sha or page in have_page: skipped["duplicate"] += 1; continue
            title = pg["title"].split(":", 1)[1]
            sid = "commons-" + re.sub(r"[^a-z0-9]+", "-", Path(title).stem.lower()).strip("-")[:60]
            f = lib / "commons" / (sid + Path(title).suffix.lower())
            if a.dry_run: print("would fetch", title, lic); got += 1; continue
            data = get(ii["url"])
            if hashlib.sha1(data).hexdigest() != ii.get("sha1"): print("sha1 mismatch, skipped", title); continue
            f.write_bytes(data)
            dur = probe(f)
            if not dur: f.unlink(); continue
            d["sounds"].append(dict(id=sid, file=str(f.relative_to(lib)), category=cat, name=Path(title).stem.replace("_", " "),
                description=clean((em.get("ImageDescription") or {}).get("value"))[:240], tags=tags, use_for=[q], avoid_for=[],
                duration=dur, level={"lufs": loudness(f)}, licence="CC0 1.0",
                licence_url=clean((em.get("LicenseUrl") or {}).get("value")) or "https://creativecommons.org/publicdomain/zero/1.0/",
                author=clean((em.get("Artist") or {}).get("value"))[:120], source="Wikimedia Commons", source_url=page,
                sha1=ii.get("sha1"), fetched=time.strftime("%Y-%m-%d")))
            have_sha.add(ii.get("sha1")); have_page.add(page); got += 1; added += 1
            print(f"+ {cat:22s} {dur:7.1f}s  {title}", flush=True)
            json.dump(d, open(mf, "w"), indent=1, ensure_ascii=False)
    if not a.dry_run: json.dump(d, open(mf, "w"), indent=1, ensure_ascii=False)
    print(f"added {added}; skipped {skipped}; library now {len(d['sounds'])} sounds -> {mf}")


if __name__ == "__main__":
    main()
