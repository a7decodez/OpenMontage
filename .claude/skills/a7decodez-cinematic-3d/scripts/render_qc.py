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
"""
import argparse, hashlib, json, re, subprocess, sys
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


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("render"); ap.add_argument("narration")
    ap.add_argument("--lock"); ap.add_argument("--keywords-base"); ap.add_argument("--keywords-now")
    ap.add_argument("--expect-black", default=""); ap.add_argument("--report")
    a = ap.parse_args(); R = {}

    def put(k, ok, detail, warn=False): R[k] = dict(result="PASS" if ok else ("WARN" if warn else "FAIL"), detail=detail)

    pr = json.loads(run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries",
                         "stream=width,height,r_frame_rate,nb_read_frames:format=duration", "-of", "json", a.render]).stdout)
    v = pr["streams"][0]; nd = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.narration]).stdout)
    fr = int(v["nb_read_frames"]); want = round(nd * 30)
    put("format", v["width"] == 1080 and v["height"] == 1920 and v["r_frame_rate"] == "30/1" and abs(fr - want) <= 2,
        f'{v["width"]}x{v["height"]} {v["r_frame_rate"]} fps, {fr} frames (narration {nd:.3f} s = {want} frames)')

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

    ok = all(r["result"] != "FAIL" for r in R.values())
    for k, r in R.items(): print(f"{r['result']:4s}  {k:15s} {r['detail']}")
    print("OVERALL", "PASS" if ok else "FAIL")
    if a.report: json.dump(dict(render=a.render, narration=a.narration, checks=R, overall=ok), open(a.report, "w"), indent=1)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
