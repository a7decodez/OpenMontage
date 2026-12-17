#!/usr/bin/env python3
"""Stage gates for an A7Decodez production: each stage reports PASS / WARN / FAIL, and a FAIL stops the run.

  python3 pipeline_check.py PROJECT_DIR [--render out/final.mp4] [--continue] [--expect-black 36.87,45.93]

It reads only. Expected layout (every file is one the workflow already makes; names can be changed by flags):

  PROJECT/source/<narration>.mp3                 the locked narration (the only .mp3 in source/, or --narration)
  PROJECT/analysis/narration_lock.json           scripts/narration_analysis.py
  PROJECT/analysis/{words,sentences,uncovered_speech}.tsv
  PROJECT/plan/SHOT_LIST.md                      templates/SHOT_LIST.md, filled in
  PROJECT/plan/ASSET_MANIFEST.md                 templates/ASSET_MANIFEST.md (Local path, Licence columns)
  PROJECT/plan/SFX_MANIFEST.md                   templates/SFX_MANIFEST.md (Time, File, Licence columns)
  PROJECT/plan/keyword_timing.tsv                scripts/keyword_timing.py
  PROJECT/plan/captions.srt                      only if the video has subtitles
  PROJECT/out/<final>.mp4                        the master (or --render)

Stages: 1 narration lock  2 transcript coverage  3 shot breakdown  4 assets & licences  5 Blender plates
        6 SFX & ambience  7 keyword timing  8 subtitles  9 assembly  10 final QC (scripts/render_qc.py)
Writes PROJECT/pipeline_report.json and prints a table. Exit 0 only when no stage FAILs; the video is "complete"
only when stage 10 ran and passed.
"""
import argparse, hashlib, json, os, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from render_qc import table_paths  # noqa: E402

OK_LICENCES = ("cc0", "public domain", "pixabay", "own work", "owner", "a7", "sil open font", "vrm public license", "mit")


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


def md_table(p):
    """Rows of the first Markdown table in a file, as dicts keyed by lower-case header."""
    lines = [l.strip() for l in Path(p).read_text(encoding="utf-8").splitlines()]
    for i, l in enumerate(lines):
        if l.startswith("|") and i + 1 < len(lines) and set(lines[i + 1].replace("|", "").strip()) <= set("-: ") and lines[i + 1]:
            head = [c.strip().lower() for c in l.strip("|").split("|")]
            rows = []
            for r in lines[i + 2:]:
                if not r.startswith("|"): break
                cells = [c.strip() for c in r.strip("|").split("|")]
                if any(cells): rows.append(dict(zip(head, cells)))
            return rows
    return []


def col(row, *keys):
    for k, v in row.items():
        if any(k.startswith(x) for x in keys): return v
    return ""


class Gate:
    def __init__(self): self.rows = []

    def put(self, n, name, result, detail): self.rows.append(dict(stage=n, name=name, result=result, detail=detail))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("project")
    ap.add_argument("--narration"); ap.add_argument("--render"); ap.add_argument("--continue", dest="cont", action="store_true")
    ap.add_argument("--expect-black", default=""); ap.add_argument("--tail", type=float, default=0.0)
    a = ap.parse_args(); P = Path(a.project); G = Gate()
    an, pl = P / "analysis", P / "plan"

    def stop():
        return (not a.cont) and any(r["result"] == "FAIL" for r in G.rows)

    # 1 narration lock
    mp3 = Path(a.narration) if a.narration else next(iter(sorted((P / "source").glob("*.mp3"))), None)
    lock = an / "narration_lock.json"
    if not mp3 or not mp3.exists(): G.put(1, "narration lock", "FAIL", "no narration MP3 in source/")
    elif not lock.exists(): G.put(1, "narration lock", "FAIL", "analysis/narration_lock.json missing: run narration_analysis.py")
    else:
        lk = json.load(open(lock)); m = md5(mp3)
        G.put(1, "narration lock", "PASS" if m == lk["md5"] else "FAIL", f"md5 {m} {'matches' if m == lk['md5'] else 'DIFFERS FROM'} the lock; {lk['duration']:.3f} s")
    dur = json.load(open(lock))["duration"] if lock.exists() else None
    # 2 transcript coverage
    if not stop():
        un = an / "uncovered_speech.tsv"; w = an / "words.tsv"
        if not w.exists(): G.put(2, "transcript coverage", "WARN", "no words.tsv (analysis ran with --no-whisper?)")
        else:
            gaps = [l for l in un.read_text().splitlines()[1:] if l.strip()] if un.exists() else []
            nw = len(w.read_text().splitlines()) - 1
            G.put(2, "transcript coverage", "WARN" if gaps else "PASS", f"{nw} words; speech without words: {gaps or 'none'} (keywords come from the locked list, not Whisper)")
    # 3 shot breakdown
    if not stop():
        sl = pl / "SHOT_LIST.md"
        if not sl.exists(): G.put(3, "shot breakdown", "FAIL", "plan/SHOT_LIST.md missing")
        else:
            spans = []
            for r in md_table(sl):
                m = re.match(r"\s*([\d.]+)\s*[-–]\s*([\d.]+)", col(r, "start"))
                if m: spans.append((float(m.group(1)), float(m.group(2)), col(r, "id")))
            spans.sort(); errs = []
            if not spans: errs.append("no timed shots")
            else:
                if spans[0][0] > 0.05: errs.append(f"starts at {spans[0][0]} s")
                for (s0, e0, i0), (s1, e1, i1) in zip(spans, spans[1:]):
                    if s1 - e0 > 0.05: errs.append(f"gap {e0}-{s1} s after {i0}")
                    if e0 - s1 > 0.05: errs.append(f"{i0} overlaps {i1}")
                if dur and abs(spans[-1][1] - (dur + a.tail)) > 0.1: errs.append(f"ends at {spans[-1][1]} s, narration {dur:.2f} s")
            G.put(3, "shot breakdown", "FAIL" if errs else "PASS", f"{len(spans)} shots; " + ("; ".join(errs[:5]) if errs else "cover the narration with no gap or overlap"))
    # 4 assets & licences
    if not stop():
        am = pl / "ASSET_MANIFEST.md"
        if not am.exists(): G.put(4, "assets & licences", "FAIL", "plan/ASSET_MANIFEST.md missing")
        else:
            rows = md_table(am); miss = [col(r, "local path") for r in rows if col(r, "local path") and not os.path.exists(col(r, "local path").strip("`"))]
            badlic = [col(r, "asset") for r in rows if not any(x in col(r, "licence").lower() for x in OK_LICENCES)]
            G.put(4, "assets & licences", "FAIL" if (miss or badlic or not rows) else "PASS",
                  f"{len(rows)} assets; missing {miss[:4]}; licence not cleared {badlic[:4]}" if (miss or badlic or not rows) else f"{len(rows)} assets present, licences cleared")
    # 5 Blender plates (asset rows whose path is an image/EXR made by Blender)
    if not stop():
        rows = md_table(pl / "ASSET_MANIFEST.md") if (pl / "ASSET_MANIFEST.md").exists() else []
        plates = [col(r, "local path").strip("`") for r in rows if re.search(r"\.(png|exr)$", col(r, "local path"), re.I)]
        empty = [p for p in plates if os.path.exists(p) and os.path.getsize(p) < 10_000]
        G.put(5, "Blender plates", "FAIL" if empty else ("PASS" if plates else "WARN"),
              f"{len(plates)} plates; suspiciously small {empty[:4]}" if empty else (f"{len(plates)} plates present" if plates else "no .png/.exr plates listed"))
    # 6 SFX & ambience
    if not stop():
        sm = pl / "SFX_MANIFEST.md"
        if not sm.exists(): G.put(6, "SFX & ambience", "FAIL", "plan/SFX_MANIFEST.md missing")
        else:
            rows = md_table(sm); files = [col(r, "file").strip("`") for r in rows]
            miss = [f for f in files if f and not os.path.exists(f)]
            badlic = [col(r, "sound id") for r in rows if not any(x in col(r, "licence").lower() for x in OK_LICENCES)]
            beds = [r for r in rows if re.search(r"bed|ambience|room tone|drone|atmos", " ".join(r.values()), re.I)]
            res = "FAIL" if (miss or badlic or not rows) else ("PASS" if beds else "WARN")
            G.put(6, "SFX & ambience", res, f"{len(rows)} cues, {len(beds)} ambience beds; missing {miss[:3]}; licence not cleared {badlic[:3]}")
    # 7 keyword timing
    if not stop():
        kt = pl / "keyword_timing.tsv"
        if not kt.exists(): G.put(7, "keyword timing", "FAIL", "plan/keyword_timing.tsv missing: run keyword_timing.py")
        else:
            st = [l.split("\t")[7] for l in kt.read_text(encoding="utf-8").splitlines()[1:] if len(l.split("\t")) >= 8]
            bad = [s for s in st if s in ("NEEDS_REVIEW", "NOT_FOUND")]; chk = [s for s in st if s.endswith("_CHECK")]
            G.put(7, "keyword timing", "FAIL" if bad else ("WARN" if chk else "PASS"),
                  f"{len(st)} rows; unresolved {len(bad)}; listen-checks {len(chk)}")
    # 8 subtitles (optional)
    if not stop():
        srt = pl / "captions.srt"
        G.put(8, "subtitles", "PASS" if not srt.exists() or srt.stat().st_size > 0 else "FAIL",
              "captions.srt present: timing checked in stage 10" if srt.exists() else "no subtitles in this video (A7 default)")
    # 9 assembly
    render = Path(a.render) if a.render else next(iter(sorted((P / "out").glob("*.mp4"))), None)
    if not stop():
        G.put(9, "assembly", "PASS" if render and render.exists() else "FAIL", str(render) if render else "no master in out/")
    # 10 final QC
    if not stop() and render and render.exists() and mp3:
        cmd = [sys.executable, str(HERE / "render_qc.py"), str(render), str(mp3), "--lock", str(lock), "--report", str(P / "qc_report.json"),
               "--expect-black", a.expect_black, "--tail", str(a.tail)]
        if (pl / "keyword_timing.tsv").exists(): cmd += ["--keyword-timing", str(pl / "keyword_timing.tsv")]
        if (pl / "captions.srt").exists(): cmd += ["--srt", str(pl / "captions.srt")]
        if (pl / "ASSET_MANIFEST.md").exists(): cmd += ["--assets", str(pl / "ASSET_MANIFEST.md")]
        if (pl / "SFX_MANIFEST.md").exists(): cmd += ["--sfx", str(pl / "SFX_MANIFEST.md")]
        r = subprocess.run(cmd, capture_output=True, text=True)
        fails = [l for l in r.stdout.splitlines() if l.startswith("FAIL")]
        G.put(10, "final QC", "PASS" if r.returncode == 0 else "FAIL", "all checks pass (qc_report.json)" if r.returncode == 0 else "; ".join(f[6:60] for f in fails[:4]))
    complete = any(r["stage"] == 10 and r["result"] == "PASS" for r in G.rows) and not any(r["result"] == "FAIL" for r in G.rows)
    for r in G.rows: print(f"{r['stage']:>2}  {r['result']:4s}  {r['name']:20s} {r['detail']}")
    print("COMPLETE" if complete else "NOT COMPLETE")
    json.dump(dict(project=str(P), stages=G.rows, complete=complete), open(P / "pipeline_report.json", "w"), indent=1)
    sys.exit(0 if not any(r["result"] == "FAIL" for r in G.rows) else 1)


if __name__ == "__main__":
    main()
