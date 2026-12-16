#!/usr/bin/env python3
"""Narration-first timing sheet for an A7Decodez production. The narration MP3 is only READ, never written.

  python3 narration_analysis.py NARRATION.mp3 OUT_DIR [--lang hi] [--model medium] [--no-whisper]

Writes into OUT_DIR:
  narration_lock.json  md5, duration, sample rate: the lock every later QC step compares against
  silences.tsv         pauses (start, end, length), ffmpeg silencedetect -35 dB / 0.22 s
  words.tsv            measured onset, Whisper start, word  (onset = spectral-flux peak snapped within 120 ms
                       of the Whisper word start; a keyword or cut may start ON this time, never before it)
  sentences.tsv        sentence spans: Whisper segments split at punctuation and at pauses >= 0.30 s
  scene_plan_seed.tsv  one row per sentence with its length and a suggested shot count (>= 1 shot per 2.5-4 s)

Whisper: faster-whisper (local, free). The model is downloaded once into the Hugging Face cache; --no-whisper
gives silences and sentence spans from pauses only.
"""
import argparse, hashlib, json, re, subprocess, sys
from pathlib import Path
import numpy as np

SR = 16000


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


def probe(p):
    o = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=sample_rate,channels",
                                   "-of", "json", str(p)], capture_output=True, text=True).stdout)
    s = o["streams"][0]
    return float(o["format"]["duration"]), int(s["sample_rate"]), int(s["channels"])


def decode(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32)


def silences(p, db=-35, d=0.22):
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(p), "-af", f"silencedetect=noise={db}dB:d={d}", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    return list(zip(st, en))


def flux_onsets(x):
    hop, win = 160, 512                                            # 10 ms hop
    n = 1 + max(0, (len(x) - win) // hop)
    fr = np.lib.stride_tricks.as_strided(x, (n, win), (x.strides[0] * hop, x.strides[0])) * np.hanning(win)
    S = np.log1p(np.abs(np.fft.rfft(fr, axis=1)))
    fl = np.maximum(0, np.diff(S, axis=0)).sum(1); fl = np.concatenate([[0], fl])
    t = np.arange(n) * hop / SR
    k = (fl[1:-1] > fl[:-2]) & (fl[1:-1] >= fl[2:]) & (fl[1:-1] > np.median(fl) * 1.5)
    idx = np.where(k)[0] + 1
    return t[idx], fl[idx]


def snap(t0, ot, ov, w=0.12):
    m = (ot >= t0 - w) & (ot <= t0 + w)
    if not m.any(): return t0
    c = np.where(m)[0]; return float(ot[c[np.argmax(ov[c])]])


def whisper_words(x, lang, model):   # x: mono float32 at 16 kHz, decoded by ffmpeg (avoids PyAV version issues)
    from faster_whisper import WhisperModel
    wm = WhisperModel(model, device="cpu", compute_type="int8")
    segs, _ = wm.transcribe(x, language=lang, word_timestamps=True, vad_filter=True, vad_parameters=dict(min_silence_duration_ms=300), beam_size=5, condition_on_previous_text=False)
    out = []
    for s in segs:
        out.append(dict(start=s.start, end=s.end, text=s.text.strip(), words=[dict(w=w.word.strip(), s=w.start, e=w.end) for w in (s.words or [])]))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("mp3"); ap.add_argument("out")
    ap.add_argument("--lang", default="hi"); ap.add_argument("--model", default="medium"); ap.add_argument("--no-whisper", action="store_true")
    a = ap.parse_args(); src = Path(a.mp3); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if out.resolve() == src.resolve().parent and (out / src.name).exists():
        pass                                                       # reading next to the source is fine; nothing writes the MP3
    before = md5(src)
    dur, sr, ch = probe(src)
    sil = silences(src)
    (out / "silences.tsv").write_text("start\tend\tlength\n" + "".join(f"{s:.3f}\t{e:.3f}\t{e - s:.3f}\n" for s, e in sil))
    x = decode(src); ot, ov = flux_onsets(x)
    sentences, words = [], []
    segs = []
    if not a.no_whisper:
        segs = whisper_words(x, a.lang, a.model)
        json.dump(segs, open(out / "words_whisper.json", "w"), ensure_ascii=False, indent=1)
        for s_ in segs:
            for w in s_["words"]: words.append((snap(w["s"], ot, ov), w["s"], w["w"]))
    # Sentence spans come from the audio itself (pauses >= 0.30 s), which is the master timeline; Whisper only
    # supplies the words inside each span (its own timestamps can drift by a few hundred ms).
    edges = [0.0] + [(s_ + e_) / 2 for s_, e_ in sil if e_ - s_ >= 0.30] + [dur]
    for i in range(len(edges) - 1):
        ws = [w for w in words if edges[i] <= w[0] < edges[i + 1]]
        if ws:
            late = ws[0][0] - edges[i] > 1.5 and i > 0          # speech in the span starts well before the first word found
            sentences.append((edges[i] if late else ws[0][0], edges[i + 1] if i + 2 < len(edges) else dur,
                              ("[words missing before %.2f s] " % ws[0][0] if late else "") + " ".join(w[2] for w in ws)))
        elif edges[i + 1] - edges[i] > 0.4: sentences.append((edges[i], edges[i + 1], "" if a.no_whisper else "[no transcript: check against the script]"))
    if not a.no_whisper:
        empty = [(round(st, 2), round(en, 2)) for st, en, tx in sentences if tx.startswith("[")]
        if empty: print("WARNING: spans where Whisper missed words:", empty, "- check the transcript there", file=sys.stderr)
    (out / "words.tsv").write_text("onset_measured\twhisper_start\tword\n" + "".join(f"{m:.3f}\t{w:.2f}\t{t}\n" for m, w, t in words))
    (out / "sentences.tsv").write_text("start\tend\tlength\ttext\n" + "".join(f"{s:.3f}\t{e:.3f}\t{e - s:.2f}\t{t}\n" for s, e, t in sentences))
    rows = ["sentence\tstart\tend\tlength\tsuggested_shots\ttext"]
    for i, (s, e, t) in enumerate(sentences, 1):
        L = e - s; rows.append(f"S{i:02d}\t{s:.3f}\t{e:.3f}\t{L:.2f}\t{max(1, round(L / 3.2))}\t{t}")
    (out / "scene_plan_seed.tsv").write_text("\n".join(rows) + "\n")
    after = md5(src)
    lock = dict(file=str(src.resolve()), md5=before, duration=dur, sample_rate=sr, channels=ch, frames_30fps=round(dur * 30),
                unchanged_by_analysis=(before == after), words=len(words), sentences=len(sentences), pauses=len(sil))
    json.dump(lock, open(out / "narration_lock.json", "w"), indent=1)
    print(json.dumps(lock, indent=1))
    if before != after: sys.exit("ERROR: the narration changed during analysis")


if __name__ == "__main__":
    main()
