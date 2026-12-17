#!/usr/bin/env python3
"""Narration-first timing sheet for an A7Decodez production. The narration MP3 is only READ, never written.

  python3 narration_analysis.py NARRATION.mp3 OUT_DIR [--lang hi] [--model medium] [--mode chunked|whole]
                                [--script SCRIPT.txt] [--no-whisper]

Writes into OUT_DIR:
  narration_lock.json  md5, duration, sample rate: the lock every later QC step compares against
  silences.tsv         pauses (start, end, length), ffmpeg silencedetect -35 dB / 0.22 s
  words.tsv            measured onset, Whisper start, word  (onset = spectral-flux peak snapped within 120 ms
                       of the Whisper word start; a keyword or cut may start ON this time, never before it)
  sentences.tsv        sentence spans: Whisper segments split at punctuation and at pauses >= 0.30 s
  scene_plan_seed.tsv  one row per sentence with its length and a suggested shot count (>= 1 shot per 2.5-4 s)
  uncovered_speech.tsv speech with no recognised word for >= 1.2 s (likely missed words: check by ear)
  captions_draft.srt   sentence captions for review only (A7 Shorts carry no subtitles unless the owner asks)

Keyword onsets are NOT taken from this file alone: scripts/keyword_timing.py merges the locked keyword list
(authoritative), manual overrides and these Whisper suggestions.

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


def chunks_at_pauses(sil, dur, min_len=2.5):
    """Cut the narration at pause midpoints into chunks of at least min_len seconds."""
    cuts = [0.0] + [(a + b) / 2 for a, b in sil if 0 < (a + b) / 2 < dur] + [dur]
    out, st = [], cuts[0]
    for c in cuts[1:]:
        if c - st >= min_len or c == cuts[-1]: out.append((st, c)); st = c
    return out


def whisper_words(x, lang, model, sil=None, mode="chunked", prompt=None):
    """x: mono float32 at 16 kHz, decoded by ffmpeg (avoids PyAV version issues).

    mode "chunked" (default) transcribes each pause-to-pause chunk on its own. Tested on the Lucid Dreaming Hindi
    narration (196 words): whole-file decoding returned 64-137 words whatever the VAD/conditioning settings, because
    the decoder skips whole phrases inside long windows; chunked decoding returned 194. A script passed as `prompt`
    only biases spelling; its words are never inserted into the output."""
    from faster_whisper import WhisperModel
    wm = WhisperModel(model, device="cpu", compute_type="int8")
    kw = dict(language=lang, word_timestamps=True, beam_size=5, condition_on_previous_text=False, vad_filter=False,
              initial_prompt=prompt or None)
    dur = len(x) / SR
    spans = chunks_at_pauses(sil or [], dur) if mode == "chunked" else [(0.0, dur)]
    out = []
    for a, b in spans:
        segs, _ = wm.transcribe(x[int(a * SR):int(b * SR)], **kw)
        for s in segs:
            out.append(dict(start=round(a + s.start, 3), end=round(a + s.end, 3), text=s.text.strip(), chunk=[round(a, 3), round(b, 3)],
                            words=[dict(w=w.word.strip(), s=round(a + w.start, 3), e=round(a + w.end, 3)) for w in (s.words or [])]))
    return out


def uncovered_speech(sil, words, dur, min_len=0.6):
    """Speech stretches (between pauses) with no recognised word: where a transcript is likely missing words."""
    sp, t = [], 0.0
    for a, b in sil + [(dur, dur)]:
        if a - t >= min_len: sp.append((t, a))
        t = b
    gaps = []
    for a, b in sp:
        inside = sorted(w[0] for w in words if a - 0.1 <= w[0] <= b)
        pts = [a] + inside + [b]
        for p, q in zip(pts, pts[1:]):
            if q - p >= 1.2: gaps.append((round(p, 2), round(q, 2)))
    return gaps


def srt_time(t):
    ms = int(round(t * 1000)); return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("mp3"); ap.add_argument("out")
    ap.add_argument("--lang", default="hi"); ap.add_argument("--model", default="medium"); ap.add_argument("--no-whisper", action="store_true")
    ap.add_argument("--mode", choices=["chunked", "whole"], default="chunked", help="chunked: transcribe pause-to-pause (recommended for Hindi)")
    ap.add_argument("--script", help="script text file; biases Whisper spelling only, never inserted as words")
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
        prompt = Path(a.script).read_text(encoding="utf-8")[-800:] if a.script else None
        segs = whisper_words(x, a.lang, a.model, sil, a.mode, prompt)
        json.dump(segs, open(out / "words_whisper.json", "w"), ensure_ascii=False, indent=1)
        for s_ in segs:
            for w in s_["words"]: words.append((snap(w["s"], ot, ov), w["s"], w["w"]))
    # Sentence spans come from the audio itself (pauses >= 0.30 s), which is the master timeline; Whisper only
    # supplies the words inside each span (its own timestamps can drift by a few hundred ms).
    edges = [0.0] + [(s_ + e_) / 2 for s_, e_ in sil if e_ - s_ >= 0.30] + [dur]
    for i in range(len(edges) - 1):
        ws = [w for w in words if edges[i] - 0.02 <= w[0] < edges[i + 1] - 0.02]   # tolerance: a word starting on the edge belongs to the new span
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
    gaps = uncovered_speech(sil, words, dur) if not a.no_whisper else []
    if gaps: print("WARNING: speech with no recognised word (check the transcript there):", gaps, file=sys.stderr)
    (out / "uncovered_speech.tsv").write_text("start\tend\n" + "".join(f"{p}\t{q}\n" for p, q in gaps))
    if not a.no_whisper:   # a DRAFT caption file for review; it is not a subtitle track until the owner approves it
        (out / "captions_draft.srt").write_text("".join(f"{i}\n{srt_time(s)} --> {srt_time(e)}\n{t}\n\n" for i, (s, e, t) in enumerate(sentences, 1) if t))
    after = md5(src)
    lock = dict(file=str(src.resolve()), md5=before, duration=dur, sample_rate=sr, channels=ch, frames_30fps=round(dur * 30),
                unchanged_by_analysis=(before == after), words=len(words), sentences=len(sentences), pauses=len(sil),
                whisper=None if a.no_whisper else dict(model=a.model, mode=a.mode, lang=a.lang, script_prompt=bool(a.script)),
                uncovered_speech=gaps)
    json.dump(lock, open(out / "narration_lock.json", "w"), indent=1)
    print(json.dumps(lock, indent=1))
    if before != after: sys.exit("ERROR: the narration changed during analysis")


if __name__ == "__main__":
    main()
