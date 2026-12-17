#!/usr/bin/env python3
"""Final QC of an A7Decodez render against its locked narration. Reads only; writes a JSON report.

  python3 render_qc.py RENDER.mp4 NARRATION.mp3 [--lock narration_lock.json] [--keywords-base A.tsv --keywords-now B.tsv]
                       [--expect-black 36.87,45.93] [--report qc.json]

Checks (each PASS / FAIL / WARN):
  format      1080x1920, 30 fps, frame count = round(narration duration x 30) (+/- 2)
  narration   MP3 md5 equals the lock (it was never edited); the render's audio contains it at offset 0 (+/- 1 frame)
  loudness    integrated -14 LUFS (+/- 0.5), true peak <= -1.0 dBTP
  black       black spans only where expected (dips you planned)
  freeze      no frozen picture longer than 0.8 s
  decode      the file decodes start to end without errors
  keywords    (optional) two keyword sheets (text<TAB>onset per line) are identical: same words, order and onsets
  resolution / aspect / fps / duration / frames   separate checks against --size and --fps (defaults 1080x1920, 30)
  missing_frames  frame timestamps step exactly one frame (no gaps, no duplicates)
  audio_duration  the audio stream covers the picture (within 2 frames)
  clipping        no runs of 3+ samples at full scale in the mix
  subtitles       (--srt) cues in order, no overlap, inside the video, >= 0.5 s, start within 0.30 s of speech
  keyword_timing  (--keyword-timing keyword_timing.tsv) no NEEDS_REVIEW / NOT_FOUND rows; every onset inside the video
  assets          (--assets file) every listed path exists (TSV/MD with a `path` column, or JSON list of paths/{path})
  sfx             (--sfx file) every cue's file exists; no identical cue (same file) within 0.05 s; WARN when one file
                  is used more than --sfx-repeat times

A single FAIL makes OVERALL FAIL and the exit code 1: the video is not complete until every check passes.
"""
import argparse, hashlib, json, os, re, subprocess, sys
import numpy as np

SR = 8000


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


def pcm(p, seconds=None):
    cmd = ["ffmpeg", "-v", "error", "-i", p, "-vn", "-ac", "1", "-ar", str(SR)] + (["-t", str(seconds)] if seconds else []) + ["-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32)


def env(x, hop=80):                                           # 10 ms loudness envelope
    n = len(x) // hop; e = np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12)
    return np.log(e + 1e-4)


def sync_offset(render, narr):
    a, b = env(pcm(render, 40)), env(pcm(narr, 40)); n = min(len(a), len(b))
    a = (a[:n] - a[:n].mean()) / (a[:n].std() + 1e-9); b = (b[:n] - b[:n].mean()) / (b[:n].std() + 1e-9)
    best, lag_best = -9, 0
    for lag in range(-50, 51):                                 # +/- 0.5 s in 10 ms steps
        if lag >= 0: c = float(np.dot(a[lag:], b[:n - lag]) / (n - lag))
        else: c = float(np.dot(a[:n + lag], b[-lag:]) / (n + lag))
        if c > best: best, lag_best = c, lag
    return lag_best * 0.01, best


def keyword_sheet(p):
    rows = []
    for line in open(p, encoding="utf-8"):
        parts = line.rstrip("\n").split("\t")
        if len(parts) >= 2 and re.match(r"^-?[\d.]+$", parts[1].strip()): rows.append((parts[0].strip(), round(float(parts[1]), 3)))
    return rows


def srt_cues(p):
    t = lambda h, m, s_, ms: int(h) * 3600 + int(m) * 60 + int(s_) + int(ms) / 1000
    txt = open(p, encoding="utf-8-sig").read()
    out = []
    for m in re.finditer(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)\s*\n(.*?)(?:\n\s*\n|\Z)", txt, re.S):
        g = m.groups(); out.append((t(*g[:4]), t(*g[4:8]), g[8].strip()))
    return out


def speech_starts(narr):
    err = run(["ffmpeg", "-hide_banner", "-nostats", "-i", narr, "-af", "silencedetect=noise=-35dB:d=0.22", "-f", "null", "-"]).stderr
    return [0.0] + [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]


def table_paths(p):
    """Paths from a JSON list, or from a TSV / Markdown table with a `path` (or `file`) column."""
    txt = open(p, encoding="utf-8").read()
    if p.endswith(".json"):
        d = json.loads(txt); d = d.get("assets", d.get("sounds", d)) if isinstance(d, dict) else d
        return [x if isinstance(x, str) else (x.get("path") or x.get("file")) for x in d]
    rows = [[c.strip() for c in (l.strip().strip("|").split("|") if "|" in l else l.split("\t"))] for l in txt.splitlines() if l.strip()]
    for i, r in enumerate(rows):
        low = [c.lower() for c in r]
        col = next((i for i, c in enumerate(low) if "path" in c or c == "file"), None)
        if col is not None:
            return [x[col].strip("`") for x in rows[i + 1:] if len(x) > col and x[col] and not set(x[col]) <= set("-: ")]
    return []


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("render"); ap.add_argument("narration")
    ap.add_argument("--lock"); ap.add_argument("--keywords-base"); ap.add_argument("--keywords-now")
    ap.add_argument("--expect-black", default=""); ap.add_argument("--report")
    ap.add_argument("--size", default="1080x1920"); ap.add_argument("--fps", default="30/1")
    ap.add_argument("--srt"); ap.add_argument("--keyword-timing"); ap.add_argument("--assets"); ap.add_argument("--sfx")
    ap.add_argument("--sfx-repeat", type=int, default=6); ap.add_argument("--tail", type=float, default=0.0,
                    help="seconds of picture allowed after the narration ends (end card)")
    a = ap.parse_args(); R = {}

    def put(k, ok, detail, warn=False): R[k] = dict(result="PASS" if ok else ("WARN" if warn else "FAIL"), detail=detail)

    pr = json.loads(run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries",
                         "stream=width,height,r_frame_rate,nb_read_frames:format=duration", "-of", "json", a.render]).stdout)
    v = pr["streams"][0]; nd = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.narration]).stdout)
    W, H = (int(x) for x in a.size.split("x")); num, den = (int(x) for x in a.fps.split("/")); fps = num / den
    rn, rd = (int(x) for x in v["r_frame_rate"].split("/")); real_fps = rn / rd
    fr = int(v["nb_read_frames"]); want = round((nd + a.tail) * fps); vdur = fr / real_fps
    put("resolution", (v["width"], v["height"]) == (W, H), f'{v["width"]}x{v["height"]} (want {W}x{H})')
    put("aspect", v["width"] * H == v["height"] * W, f'{v["width"]}:{v["height"]} (want {W}:{H})')
    put("fps", v["r_frame_rate"] == a.fps, f'{v["r_frame_rate"]} (want {a.fps})')
    put("frames", abs(fr - want) <= 2, f"{fr} frames (narration {nd:.3f} s + tail {a.tail} s = {want})")
    put("duration", abs(vdur - (nd + a.tail)) <= 2 / fps, f"picture {vdur:.3f} s vs narration {nd:.3f} s + tail {a.tail} s")
    pts = [float(x) for x in re.findall(r"[\d.]+", run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "frame=pts_time", "-of", "csv=p=0", a.render]).stdout)]
    steps = np.diff(pts) if len(pts) > 1 else np.array([1 / fps])
    bad = [round(pts[i], 3) for i, d in enumerate(steps) if abs(d - 1 / fps) > 0.25 / fps]
    put("missing_frames", not bad, f"{len(pts)} timestamps; irregular steps at {bad[:8]}" if bad else f"{len(pts)} timestamps, every step one frame")
    ad = run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=duration", "-of", "csv=p=0", a.render]).stdout.strip()
    try: ad = float(ad.split()[0])
    except (ValueError, IndexError): ad = 0.0
    put("audio_duration", ad >= vdur - 2 / fps, f"audio {ad:.3f} s, picture {vdur:.3f} s")

    m = md5(a.narration)
    if a.lock:
        lk = json.load(open(a.lock)); put("narration_md5", m == lk["md5"], f"{m} vs lock {lk['md5']}")
    else:
        put("narration_md5", True, f"{m} (no lock file given: compare by hand)", warn=True)
    off, corr = sync_offset(a.render, a.narration)
    put("narration_sync", abs(off) <= 1 / 30 + 1e-6 and corr > 0.5, f"offset {off * 1000:+.0f} ms, envelope correlation {corr:.2f}")

    lo = run(["ffmpeg", "-hide_banner", "-nostats", "-i", a.render, "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", lo)[-1]); P = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", lo)[-1])
    put("loudness", abs(I + 14) <= 0.5 and P <= -1.0 + 0.05, f"{I} LUFS, true peak {P} dBTP")

    raw = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", a.render, "-vn", "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
    full = np.abs(raw) >= 0.999
    runs = int(np.sum(full[2:] & full[1:-1] & full[:-2])) if len(full) > 2 else 0
    put("clipping", runs == 0, f"{int(full.sum())} full-scale samples, {runs} in runs of 3+; sample peak {20 * np.log10(np.abs(raw).max() + 1e-12):.2f} dBFS")

    vd = run(["ffmpeg", "-hide_banner", "-nostats", "-i", a.render, "-vf", "blackdetect=d=0.05:pix_th=0.06,freezedetect=n=0.002:d=0.8",
              "-an", "-f", "null", "-"]).stderr
    blacks = [float(x) for x in re.findall(r"black_start:([\d.]+)", vd)]
    exp = [float(x) for x in a.expect_black.split(",") if x.strip()]
    unexpected = [b for b in blacks if not any(abs(b - e) < 0.3 for e in exp)]
    put("black", not unexpected, f"black at {blacks}; expected {exp}; unexpected {unexpected}")
    fz = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", vd)]
    put("freeze", not fz, f"freezes at {fz}")

    dec = run(["ffmpeg", "-v", "error", "-i", a.render, "-f", "null", "-"]).stderr.strip()
    put("decode", dec == "", dec[:300] or "clean")

    if a.keywords_base and a.keywords_now:
        A, B = keyword_sheet(a.keywords_base), keyword_sheet(a.keywords_now)
        diff = [(x, y) for x, y in zip(A, B) if x != y] + ([("count", (len(A), len(B)))] if len(A) != len(B) else [])
        put("keywords", not diff and len(A) > 0, f"{len(A)} keywords; " + ("IDENTICAL" if not diff else f"DIFFERENT: {diff[:5]}"))

    if a.srt:
        cues = srt_cues(a.srt); sp = speech_starts(a.narration); errs = []
        for i, (c0, c1, tx) in enumerate(cues):
            if c1 - c0 < 0.5: errs.append(f"cue {i + 1} shorter than 0.5 s")
            if c1 > vdur + 0.05: errs.append(f"cue {i + 1} ends after the video")
            if i and c0 < cues[i - 1][1] - 0.01: errs.append(f"cue {i + 1} overlaps cue {i}")
            if not any(abs(c0 - s0) <= 0.30 or (c0 > s0 and i and abs(c0 - cues[i - 1][1]) <= 0.05) for s0 in sp):
                errs.append(f"cue {i + 1} at {c0:.2f} s starts away from speech")
        put("subtitles", bool(cues) and not errs, f"{len(cues)} cues; " + ("; ".join(errs[:5]) if errs else "timing consistent with speech"))
    if a.keyword_timing:
        bad, outside = [], []
        for l in open(a.keyword_timing, encoding="utf-8").read().splitlines()[1:]:
            c = l.split("\t")
            if len(c) >= 8 and c[7] in ("NEEDS_REVIEW", "NOT_FOUND"): bad.append(c[1])
            if len(c) >= 8 and c[3] != "plan" and c[0] and float(c[0]) > vdur: outside.append(c[1])
        put("keyword_timing", not bad and not outside, f"unresolved {bad[:6]}; outside the video {outside[:6]}" if bad or outside else "every keyword has a locked or override onset inside the video")
    if a.assets:
        ps = table_paths(a.assets); miss = [x for x in ps if x and not os.path.exists(x)]
        put("assets", bool(ps) and not miss, f"{len(ps)} assets; missing {miss[:6]}" if miss or not ps else f"{len(ps)} assets, all present")
    if a.sfx:
        txt = open(a.sfx, encoding="utf-8").read().splitlines(); head = None; cues = []
        for l in txt:
            c = [x.strip().strip("`") for x in (l.strip().strip("|").split("|") if "|" in l else l.split("\t"))]
            low = [x.lower() for x in c]
            tcol = next((i for i, x in enumerate(low) if x.startswith("time") or x in ("t", "at")), None)
            fcol = next((i for i, x in enumerate(low) if "path" in x or x == "file"), None)
            if head is None and tcol is not None and fcol is not None:
                head = (tcol, fcol); continue
            if head and len(c) > max(head) and re.match(r"^[\d.]+$", c[head[0]]): cues.append((float(c[head[0]]), c[head[1]]))
        miss = sorted({p for _, p in cues if not os.path.exists(p)})
        dup = [(round(t, 2), os.path.basename(p)) for i, (t, p) in enumerate(cues) for t2, p2 in cues[i + 1:] if p == p2 and abs(t - t2) < 0.05]
        from collections import Counter
        over = [(os.path.basename(k), n) for k, n in Counter(p for _, p in cues).items() if n > a.sfx_repeat]
        put("sfx", bool(cues) and not miss and not dup, f"{len(cues)} cues; missing {miss[:4]}; duplicates {dup[:4]}" if miss or dup or not cues else f"{len(cues)} cues, files present, no duplicates")
        if over and not miss and not dup: put("sfx_repeats", False, f"used often: {over}", warn=True)

    ok = all(r["result"] != "FAIL" for r in R.values())
    for k, r in R.items(): print(f"{r['result']:4s}  {k:15s} {r['detail']}")
    print("OVERALL", "PASS" if ok else "FAIL")
    if a.report: json.dump(dict(render=a.render, narration=a.narration, checks=R, overall=ok), open(a.report, "w"), indent=1)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
