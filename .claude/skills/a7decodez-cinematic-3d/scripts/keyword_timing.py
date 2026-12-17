#!/usr/bin/env python3
"""Keyword timing with a clear order of authority. Nothing here edits the narration or the locked list.

  1. LOCKED    the owner-approved keyword list (onset, text, out). Always wins; never changed by this tool.
  2. OVERRIDE  manual onsets set by ear for keywords that are not locked yet (new video, or a fix before locking).
               An override for a locked keyword is refused and reported as a conflict.
  3. WHISPER   a suggestion only: the measured onset of the spoken word in words.tsv. A keyword whose only timing
               is a Whisper suggestion is NEEDS_REVIEW, and the tool exits 1 so no render treats it as final.

  python3 keyword_timing.py --words OUT/words.tsv [--locked KEYWORDS_LOCKED.txt] [--plan plan.tsv]
                            [--overrides overrides.tsv] [--out keyword_timing.tsv] [--tol-ms 120]

File formats (tab-separated; '#' starts a comment):
  locked     KEYWORDS_LOCKED.txt lines "(onset, 'TEXT', out)"  or TSV  onset  text  [out]
  plan       keyword  spoken_word  [occurrence]   (the word in the narration that carries the keyword; occurrence
             1 = first time it is spoken, 2 = second ...). A file with a header row in_s/keyword/spoken_word/
             word_onset_s (the Lucid keyword_sync.tsv) is read too.
  overrides  keyword  onset  [out]  [note]

With --locked, plan rows that are not locked keywords (per-letter or per-word reveals inside a locked keyword)
are listed as SUBPART and do not fail the run; their timing belongs to the locked keyword's animation.

Every row of the output says where its onset came from and how far the Whisper word is from it (delta_ms), so a
locked onset that disagrees with the audio by more than --tol-ms is flagged CHECK for a listen, not changed.
"""
import argparse, ast, csv, sys
from pathlib import Path


def rows(p):
    for line in Path(p).read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.lstrip().startswith("#"): yield line


def read_locked(p):
    out = []
    for line in rows(p):
        s = line.strip()
        if s.startswith("("):
            t = ast.literal_eval(s.rstrip(","))
            out.append(dict(keyword=t[1], onset=float(t[0]), out=float(t[2]) if len(t) > 2 else None))
        else:
            c = s.split("\t")
            try: out.append(dict(keyword=c[1], onset=float(c[0]), out=float(c[2]) if len(c) > 2 and c[2] else None))
            except ValueError: continue          # header
    return out


def read_plan(p):
    lines = list(rows(p)); head = lines[0].split("\t")
    out = []
    if "spoken_word" in head:                    # Lucid keyword_sync.tsv style
        r = csv.DictReader(lines, delimiter="\t")
        for d in r: out.append(dict(keyword=d["keyword"], spoken=d["spoken_word"], occ=None,
                                     ref=float(d["word_onset_s"]) if d.get("word_onset_s") else None))
    else:
        for l in lines:
            c = l.split("\t"); out.append(dict(keyword=c[0], spoken=c[1] if len(c) > 1 else "", occ=int(c[2]) if len(c) > 2 and c[2] else 1, ref=None))
    return out


def read_words(p):
    out = []
    for l in list(rows(p))[1:]:
        c = l.split("\t"); out.append((float(c[0]), c[2].strip()))
    return out


def norm(w):
    return w.strip(" ,.?!।:;\"'“”").lower()


def find_word(words, spoken, occ=None, near=None):
    if not spoken: return None
    hits = [t for t, w in words if norm(w) == norm(spoken)]
    if not hits: return None
    if near is not None:
        t = min(hits, key=lambda t: abs(t - near)); return t if abs(t - near) <= 1.0 else None
    return hits[(occ or 1) - 1] if len(hits) >= (occ or 1) else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--words", required=True); ap.add_argument("--locked"); ap.add_argument("--plan"); ap.add_argument("--overrides")
    ap.add_argument("--out", default="keyword_timing.tsv"); ap.add_argument("--tol-ms", type=float, default=120)
    a = ap.parse_args()
    words = read_words(a.words)
    locked = read_locked(a.locked) if a.locked else []
    plan = read_plan(a.plan) if a.plan else []
    ovr = {}
    if a.overrides:
        for l in rows(a.overrides):
            c = l.split("\t")
            try: ovr[c[0]] = dict(onset=float(c[1]), out=float(c[2]) if len(c) > 2 and c[2] else None, note=c[3] if len(c) > 3 else "")
            except (ValueError, IndexError): continue
    spoken_of = {}
    for p in plan: spoken_of.setdefault(p["keyword"], []).append(p)
    res, problems = [], []
    locked_names = {k["keyword"] for k in locked}
    for k in locked:                                             # 1. locked: copied exactly
        cands = spoken_of.get(k["keyword"], [])
        sp = min(cands, key=lambda p: abs((p["ref"] or k["onset"]) - k["onset"]))["spoken"] if cands else ""
        wt = find_word(words, sp, near=k["onset"]) if sp else None
        d = None if wt is None else round((wt - k["onset"]) * 1000)
        st = "LOCKED" if d is None or abs(d) <= a.tol_ms else "LOCKED_CHECK"
        if k["keyword"] in ovr: problems.append(f"override for locked keyword {k['keyword']!r} refused (unlock it first)")
        res.append(dict(keyword=k["keyword"], onset=k["onset"], out=k["out"], source="locked", spoken=sp, whisper=wt, delta_ms=d, status=st))
    for p in plan:                                               # 2./3. plan keywords that are not locked
        if p["keyword"] in locked_names: continue
        if locked and p["keyword"] not in ovr:          # with a locked list, other plan rows are animation sub-parts
            res.append(dict(keyword=p["keyword"], onset=p["ref"], out=None, source="plan", spoken=p["spoken"], whisper=None,
                            delta_ms=None, status="SUBPART")); continue
        wt = find_word(words, p["spoken"], p["occ"], p["ref"])
        if p["keyword"] in ovr:
            o = ovr[p["keyword"]]; d = None if wt is None else round((wt - o["onset"]) * 1000)
            res.append(dict(keyword=p["keyword"], onset=o["onset"], out=o["out"], source="override", spoken=p["spoken"], whisper=wt, delta_ms=d,
                            status="OVERRIDE" if d is None or abs(d) <= a.tol_ms else "OVERRIDE_CHECK"))
        else:
            res.append(dict(keyword=p["keyword"], onset=wt, out=None, source="whisper" if wt is not None else "none", spoken=p["spoken"],
                            whisper=wt, delta_ms=None, status="NEEDS_REVIEW" if wt is not None else "NOT_FOUND"))
    for name in ovr:
        if name not in locked_names and name not in spoken_of:
            o = ovr[name]; res.append(dict(keyword=name, onset=o["onset"], out=o["out"], source="override", spoken="", whisper=None, delta_ms=None, status="OVERRIDE"))
    res.sort(key=lambda r: (r["onset"] if r["onset"] is not None else 1e9, r["keyword"]))
    f = lambda v: "" if v is None else (f"{v:.3f}" if isinstance(v, float) else str(v))
    Path(a.out).write_text("onset\tkeyword\tout\tsource\tspoken_word\twhisper_onset\tdelta_ms\tstatus\n" + "".join(
        f"{f(r['onset'])}\t{r['keyword']}\t{f(r['out'])}\t{r['source']}\t{r['spoken']}\t{f(r['whisper'])}\t{f(r['delta_ms'])}\t{r['status']}\n" for r in res), encoding="utf-8")
    # guarantee: locked onsets are reproduced exactly
    lk = sorted((k["onset"], k["keyword"]) for k in locked)
    got = sorted((r["onset"], r["keyword"]) for r in res if r["source"] == "locked")
    assert lk == got, "locked keywords changed"
    from collections import Counter
    c = Counter(r["status"] for r in res)
    print(f"{len(res)} keywords -> {a.out}: " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())))
    for r in res:
        if r["status"] in ("LOCKED_CHECK", "OVERRIDE_CHECK", "NEEDS_REVIEW", "NOT_FOUND"):
            print(f"  {r['status']:14s} {r['keyword']!r} onset {f(r['onset'])} whisper {f(r['whisper'])} delta {f(r['delta_ms'])} ms")
    for p in problems: print("  CONFLICT", p)
    if problems: print("FAIL: conflicts with the locked list", file=sys.stderr)
    sys.exit(1 if (c["NEEDS_REVIEW"] or c["NOT_FOUND"] or problems) else 0)


if __name__ == "__main__":
    main()
