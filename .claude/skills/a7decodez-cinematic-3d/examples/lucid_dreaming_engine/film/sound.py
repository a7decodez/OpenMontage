"""Score and sound design (v2): a dark, suspenseful synthesised score (drones, a heartbeat under the study, a clock
that cannot keep time, risers into reveals, silence on "नहीं") layered with recorded effects from the Pixabay
library bundled in OpenMontage (Pixabay Content License: free for commercial use, no attribution required; see
OpenMontage/.agents/skills/hyperframes-media/assets/sfx/CREDITS.md). Every transition has its own sound. Cut to
film/timeline.py, ducked under the narration, mixed with the untouched narration and brought to -14 LUFS.

  python3 film/sound.py      -> film/build/music_sfx.wav, film/build/mix.wav
The source MP3 is only read (decoded by ffmpeg); it is never written.
"""
import subprocess, sys, json, math
from pathlib import Path
import numpy as np
from scipy import signal

sys.path.insert(0, str(Path(__file__).resolve().parent))
from timeline import SHOTS, EVENTS, DURATION, HEARTBEAT, SILENCE, DIPS, BEATS, TRAIN_PULSES, GFX_SFX

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "film" / "build"; BUILD.mkdir(parents=True, exist_ok=True)
SR = 48000
N = int(DURATION * SR)
rng = np.random.default_rng(58)
t_all = np.arange(N) / SR


def hz(note):
    names = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
    n, o = note[:-1], int(note[-1]); return 440.0 * 2 ** ((names[n] + 12 * (o + 1) - 69) / 12)


def place(buf, x, t0, gain=1.0):
    i = int(t0 * SR)
    if i >= len(buf): return
    j = max(i, 0); x = x[j - i:]; e = min(len(buf), j + len(x)); buf[j:e] += x[:e - j] * gain


def env_ad(n, a, d, sr=SR):
    t = np.arange(n) / sr; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / d)


def movavg(x, n):
    """Centred moving average (fast, via a cumulative sum)."""
    c = np.cumsum(np.r_[np.zeros(n // 2 + 1), x, np.zeros(n)]); return (c[n:n + len(x)] - c[:len(x)]) / n


def lp(x, fc, order=2): return signal.sosfilt(signal.butter(order, fc, "low", fs=SR, output="sos"), x)
def hp(x, fc, order=2): return signal.sosfilt(signal.butter(order, fc, "high", fs=SR, output="sos"), x)
def bp(x, f1, f2, order=2): return signal.sosfilt(signal.butter(order, [f1, f2], "band", fs=SR, output="sos"), x)


# ---------------------------------------------------------------- music: slow pads, one chord per section
SECTIONS = [   # start, chord, level, brightness (lowpass Hz): D minor, with a held tritone where the doubt sits
    (0.00, ["D1", "A1", "D2", "A2"], 0.36, 420),                  # v3: dark and low, a question in the dark room
    (1.12, ["D1", "D2", "A2", "F3"], 0.42, 560),                 # the bedroom revealed, she sleeps
    (3.40, ["D1", "D2", "A2", "F3", "E4"], 0.50, 900),           # "होश": a ninth enters, a glimmer
    (5.51, ["G1", "D2", "A#2", "F3", "A4"], 0.58, 1300),         # the mind
    (8.12, ["A#1", "F2", "D3", "A3", "C5"], 0.68, 1900),         # the dream lake, opening up
    (10.10, ["F1", "C2", "A2", "E3", "G4", "C5"], 0.64, 2000),  # "Lucid": the chord opens to the major (awareness)
    (15.02, ["G1", "D2", "A#2", "F3", "A4"], 0.65, 1300),
    (18.32, ["D1", "D2", "G#2", "F3"], 0.6, 700),
    (26.36, ["A1", "E2", "C3", "G3"], 0.62, 1100),
    (33.04, ["D2", "A2", "F3", "C4", "E4"], 0.5, 900),
    (38.10, ["A#1", "F2", "D3", "G#3", "C5"], 0.68, 1700),
    (45.96, ["D1", "G#1", "D2"], 0.4, 380),
    (50.62, ["F1", "C2", "A2", "E3", "G4", "C5"], 0.78, 2400),
]


def pad_layer():
    out = np.zeros(N)
    for si, (s0, chord, lvl, bright) in enumerate(SECTIONS):
        s1 = SECTIONS[si + 1][0] if si + 1 < len(SECTIONS) else DURATION
        a0, a1 = max(0, s0 - 0.6), min(DURATION, s1 + 0.9)
        n = int((a1 - a0) * SR); t = np.arange(n) / SR
        x = np.zeros(n)
        for note in chord:
            f0 = hz(note)
            for det in (-0.12, 0.0, 0.11):
                f = f0 * 2 ** (det / 12); ph = rng.uniform(0, 6.28)
                for h in range(1, 9):
                    if f * h > 6000: break
                    x += np.sin(2 * np.pi * f * h * t + ph * h) / h ** 1.25 * (0.6 if det else 1.0)
        x = lp(x, bright, 2) * (1 + 0.15 * np.sin(2 * np.pi * 0.11 * t))
        fade = np.minimum(1, t / 0.9) * np.minimum(1, (a1 - a0 - t) / 0.9)
        place(out, x * fade * lvl, a0)
    return out / np.abs(out).max()


def shimmer_layer():
    """High soft plucks in the dream sections (a slow pattern on the chord tones, with echoes)."""
    out = np.zeros(N)
    for (s0, s1, notes) in ((8.6, 15.0, ["D5", "F5", "A5", "C6", "A5", "F5"]), (38.4, 45.9, ["D5", "F5", "A5", "C6"]),
                            (50.9, 58.6, ["C5", "E5", "G5", "A5", "C6", "G5"])):
        t0 = s0; i = 0
        while t0 < s1:
            f = hz(notes[i % len(notes)]); n = int(2.5 * SR); t = np.arange(n) / SR
            x = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t)) * env_ad(n, 0.004, 0.55)
            for k, dl in enumerate((0, 0.375, 0.75)):
                place(out, x * 0.5 ** k, t0 + dl, 0.16)
            t0 += 0.75; i += 1
    return out


def pulse_layer():
    """A soft low heartbeat under the study (18.3-26.4) and a slower one under the lab."""
    out = np.zeros(N)
    for (s0, s1, per, lvl) in ((18.5, 26.2, 0.857, 0.55), (26.6, 30.2, 1.2, 0.35)):
        t0 = s0
        while t0 < s1:
            n = int(0.5 * SR); t = np.arange(n) / SR; f = 52 * np.exp(-t * 4)
            place(out, np.sin(2 * np.pi * np.cumsum(f) / SR) * env_ad(n, 0.005, 0.16) * lvl, t0)
            t0 += per
    return out


# ---------------------------------------------------------------- effects
def whoosh(dur=0.7, f0=300, f1=2500, lvl=1.0):
    n = int(dur * SR); t = np.arange(n) / SR; x = rng.normal(0, 1, n)
    segs = 6; y = np.zeros(n)
    for s in range(segs):   # a band that sweeps up: crossfaded band-passes
        lo = f0 * (f1 / f0) ** (s / segs); hi = lo * 2.2
        w = np.clip(1 - np.abs((t / dur) * segs - s - 0.5) / 1.2, 0, 1)
        y += bp(x, lo, min(hi, 18000)) * w
    e = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2.2
    return y * e * lvl / (np.abs(y).max() + 1e-9)


def boom(lvl=1.0):
    n = int(2.0 * SR); t = np.arange(n) / SR; f = 34 + 26 * np.exp(-t * 5)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_ad(n, 0.01, 0.7)
    x += lp(rng.normal(0, 1, n), 200) * env_ad(n, 0.002, 0.08) * 0.6
    return x * lvl


def chime(base=1046.5, lvl=1.0):
    n = int(3.5 * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for r, a, d in ((1, 1, 2.2), (2.76, 0.45, 1.3), (5.4, 0.25, 0.8), (8.93, 0.12, 0.5)):
        x += a * np.sin(2 * np.pi * base * r * t) * env_ad(n, 0.003, d)
    return x * lvl / 1.8


def click(lvl=1.0, f=3200, d=0.012):
    n = int(0.08 * SR); return bp(rng.normal(0, 1, n), f * 0.6, f * 1.6) * env_ad(n, 0.0005, d) * lvl


def rise(dur=0.8, lvl=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    x = hp(rng.normal(0, 1, n), 1500) * (t / dur) ** 2.5 * 0.5
    f = 200 * 2 ** (3 * t / dur); x += np.sin(2 * np.pi * np.cumsum(f) / SR) * (t / dur) ** 2 * 0.35
    return x * lvl


def room_tone():
    x = np.cumsum(rng.normal(0, 1, N)); x = hp(x, 30); x = lp(x, 400); x /= np.abs(x).max()
    m = np.zeros(N)
    for s in SHOTS:
        if s["plate"].startswith("bed"): m[int(s["start"] * SR):int(s["end"] * SR)] = 1
    m = movavg(m, SR // 4)
    return x * m


def sfx_layer():
    out = np.zeros(N)
    for s in SHOTS[1:]:
        kind, d = s["tin"]; c = s["start"]
        if kind in ("zoom", "zoomout"): place(out, whoosh(0.75, 250, 3000), c - 0.45, 0.55)
        if kind == "flash": place(out, rise(0.7, 0.8), c - 0.7); place(out, whoosh(1.1, 400, 6000), c - 0.4, 0.35)
        if kind == "dip": place(out, whoosh(1.4, 120, 900), c - 0.7, 0.3)
        if kind == "dissolve": place(out, whoosh(1.0, 200, 1500), c - 0.5, 0.25)
    # the opening: the bloom's shimmer decaying out of the loop point, a low swell under the first question
    hit(out, "sparkle", 0.02, 0.10, lp_hz=5000); place(out, chime(587.3, 0.10), 0.0)
    n_ = int(1.2 * SR); place(out, lp(rng.normal(0, 1, n_), 160) * np.sin(np.pi * np.arange(n_) / n_) ** 2 * 0.25, 0.0)
    for t0, kind in EVENTS:
        if kind == "aware": hit(out, "sparkle", t0 + 0.02, 0.16, hp_hz=1500); place(out, chime(1174.7, 0.14), t0 + 0.04)
        if kind == "train":       # signals firing: soft high pings on each pulse of the network, with a sub tick
            for k_, tp in enumerate((6.72, 7.02, 7.30, 7.56, 7.80)):
                hit(out, "ping", tp, 0.07 + 0.015 * k_, hp_hz=2000); place(out, click(0.18, 900, 0.02), tp)
        if kind == "ring": place(out, chime(880.0, 0.16), t0); place(out, whoosh(1.2, 300, 1500, 0.12), t0 - 0.1)
        if kind == "boom": place(out, boom(0.9), t0 - 0.02)
        if kind == "soft_hit": place(out, boom(0.35), t0)
        if kind == "chime": place(out, chime(1046.5, 0.5), t0); place(out, chime(1568, 0.25), t0 + 0.12)
        if kind == "pulse": place(out, boom(0.45), t0); place(out, chime(784, 0.25), t0)
        if kind == "tick_soft": place(out, click(0.35, 2500, 0.02), t0)
        if kind == "rise": place(out, rise(0.75, 0.6), t0)
        if kind == "rise_short": place(out, rise(1.2, 0.5), t0)
        if kind == "click": place(out, click(1.0, 2000, 0.006), t0); place(out, click(0.6, 1200, 0.01), t0 + 0.035)
        if kind == "low": place(out, boom(0.3), t0)
        if kind == "clock_start":
            tt = t0; r = np.random.default_rng(3)
            while tt < 45.7:   # ticks that cannot keep time
                place(out, click(0.45, 4200, 0.004), tt); tt += r.choice([0.13, 0.21, 0.34, 0.5, 0.08])
    return out


LIB = Path("/home/user/OpenMontage/.agents/skills/hyperframes-media/assets/sfx")
_lib = {}


def lib(name):
    """A Pixabay library sound, decoded to mono float at SR (normalised to peak 1)."""
    if name not in _lib:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(LIB / f"{name}.mp3"), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                             capture_output=True, check=True).stdout
        x = np.frombuffer(raw, np.float32).astype(np.float64); _lib[name] = x / (np.abs(x).max() + 1e-9)
    return _lib[name]


PEAK = {   # measured from each file: the attack onset for hits, the loudest moment for whooshes and risers (seconds)
    "whoosh-cinematic": 2.55, "whoosh": 0.16, "whoosh-short": 0.165, "riser": 3.04,
    "impact-bass-1": 0.048, "impact-bass-2": 0.026, "sparkle": 0.021, "chime": 0.412, "click-soft": 0.046,
    "click": 0.046, "pop": 0.114, "ping": 0.318, "glitch-1": 0.80}


def hit(buf, name, t_peak, gain, lp_hz=None, hp_hz=None, rev=False):
    """Place a library sound so that its loudest moment lands on t_peak."""
    x = lib(name)
    if rev: x = x[::-1]
    if lp_hz: x = lp(x, lp_hz)
    if hp_hz: x = hp(x, hp_hz)
    pk = (len(x) / SR - PEAK.get(name, 0)) if rev else PEAK.get(name, 0)
    place(buf, x, t_peak - pk, gain)


def heartbeat(lvl=1.0):
    n = int(0.7 * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for d, a in ((0.0, 1.0), (0.24, 0.7)):        # lub-dub
        tt = np.clip(t - d, 0, None); f = 48 * np.exp(-tt * 5) + 30
        x += np.sin(2 * np.pi * np.cumsum(f) / SR) * env_ad(n, 0.006, 0.11) * (t >= d) * a * np.exp(-np.maximum(0, t - d) * 3)
    return lp(x, 160) * lvl


def drone_layer():
    """A low unsettled bed: two detuned sub sines beating slowly, filtered noise wind, swelling under the dark beats."""
    t = t_all
    x = np.sin(2 * np.pi * 36.7 * t) + 0.8 * np.sin(2 * np.pi * 36.95 * t) + 0.3 * np.sin(2 * np.pi * 51.9 * t + 0.4)
    wind = lp(hp(rng.normal(0, 1, N), 120), 700) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * t) ** 2)
    env = np.full(N, 0.35)
    for a, b_, lv in ((1.4, 8.3, 0.7), (18.32, 33.04, 0.8), (45.96, 50.62, 1.0)):
        m = ((t >= a) & (t < b_)).astype(float); env = np.maximum(env, movavg(m, SR) * lv)
    y = (x / 2.1 + wind * 0.15) * env
    return y / np.abs(y).max()


def scan_sweep(dur=0.6):
    n = int(dur * SR); t = np.arange(n) / SR; f = 400 * 2 ** (2.5 * t / dur)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.4 + bp(rng.normal(0, 1, n), 2000, 7000) * 0.5
    return x * np.sin(np.pi * t / dur) ** 2


def sfx_layer2():
    out = np.zeros(N)
    # one sound per transition, matched to the picture technique
    for s_ in SHOTS[1:]:
        kind, d = s_["tin"]; c = s_["start"]
        if s_["id"].startswith("V"): continue      # v3 opening: scored by opening_v3()
        if kind == "match": hit(out, "whoosh-cinematic", c, 0.20, lp_hz=2800); hit(out, "impact-bass-1", c, 0.22, lp_hz=200)
        if kind == "cut": place(out, whoosh(0.45, 120, 500, 0.10), c - 0.3)
        if kind == "push": place(out, whoosh(0.9, 160, 1800, 0.16), c - 0.5); hit(out, "sparkle", c + 0.12, 0.06, hp_hz=4000)
        if kind == "pullthrough": place(out, lp(whoosh(0.9, 70, 500, 1.0), 450) * 0.45, c - 0.45); hit(out, "impact-bass-2", c + 0.12, 0.18, lp_hz=150)
        if kind == "rack": place(out, whoosh(0.7, 150, 800, 0.18), c - 0.45)
        if kind == "lidbloom": hit(out, "riser", c, 0.30, lp_hz=6000); hit(out, "sparkle", c + 0.05, 0.22)
        if kind == "mist": place(out, whoosh(1.5, 250, 2600, 0.35), c - 0.75)
        if kind == "luma": place(out, rise(0.7, 0.30), c - 0.65); hit(out, "sparkle", c, 0.26); place(out, chime(523.3, 0.16), c + 0.08)
        if kind == "whip": hit(out, "whoosh-short", c - 0.04, 0.30); hit(out, "impact-bass-2", c + 0.02, 0.36, lp_hz=400)
        if kind == "lightbar": place(out, scan_sweep(0.62), c - 0.31, 0.35); hit(out, "click-soft", c + 0.28, 0.3)
        if kind == "graphic": hit(out, "chime", c + 0.1, 0.25, lp_hz=4000)
        if kind == "darkcut": place(out, boom(0.25), c + 0.05)
        if kind == "portal": hit(out, "whoosh-cinematic", c + 0.15, 0.35, rev=True, lp_hz=6000); hit(out, "sparkle", c + 0.3, 0.2)
        if kind == "spin": hit(out, "whoosh-cinematic", c, 0.5); hit(out, "glitch-1", c - 0.1, 0.12, lp_hz=2500); hit(out, "impact-bass-1", c + 0.25, 0.32, lp_hz=300)
        if kind == "window": hit(out, "whoosh-cinematic", c + 0.1, 0.35, lp_hz=4500); place(out, chime(698.5, 0.2), c + 0.4)
    out += opening_v3()
    # rev2: the golden question mark: an airy spin-in, a metallic ting as it lands in the pause after "हो?", a shimmer out
    place(out, whoosh(0.5, 900, 6000, 0.08), 0.02); place(out, chime(1567.98, 0.07), 0.48); place(out, chime(2349.3, 0.04), 0.49)
    hit(out, "sparkle", 2.12, 0.06, hp_hz=3500)
    for t0, kind in EVENTS:
        if kind == "aware": hit(out, "sparkle", t0 + 0.02, 0.16, hp_hz=1500); place(out, chime(1174.7, 0.14), t0 + 0.04)
        if kind == "train":       # signals firing: soft high pings on each pulse of the network, with a sub tick
            for k_, tp in enumerate((6.72, 7.02, 7.30, 7.56, 7.80)):
                hit(out, "ping", tp, 0.07 + 0.015 * k_, hp_hz=2000); place(out, click(0.18, 900, 0.02), tp)
        if kind == "ring": place(out, chime(880.0, 0.16), t0); place(out, whoosh(1.2, 300, 1500, 0.12), t0 - 0.1)
        if kind == "boom": place(out, boom(0.3), t0)
        if kind == "breath_in": place(out, lp(hp(rng.normal(0, 1, int(1.4 * SR)), 300), 2200) * np.sin(np.pi * np.arange(int(1.4 * SR)) / (1.4 * SR)) ** 2 * 0.08, t0)
        if kind == "riser": place(out, rise(0.75, 0.45), t0)
        if kind == "riser_short": place(out, rise(1.25, 0.28), t0)
        if kind == "shimmer": hit(out, "sparkle", t0, 0.16)
        if kind == "chime": place(out, chime(1046.5, 0.38), t0); place(out, chime(1568, 0.18), t0 + 0.12)
        if kind == "pulse": place(out, heartbeat(0.35), t0); place(out, chime(784, 0.10), t0)
        if kind == "tick": hit(out, "click-soft", t0, 0.30)
        if kind == "letter": hit(out, "click-soft", t0, 0.22, hp_hz=600)
        if kind == "impact_soft": hit(out, "impact-bass-1", t0, 0.3, lp_hz=250)
        if kind == "click": pass      # the real light switch (cinematic_layer)
        if kind == "low": place(out, boom(0.16), t0)
        if kind == "pop": hit(out, "pop", t0, 0.35)
        if kind == "clock_start":
            tt = t0; r = np.random.default_rng(3)
            while tt < 45.7:   # ticks that cannot keep time
                place(out, click(0.45, 4200, 0.004), tt); place(out, click(0.2, 1800, 0.01), tt + 0.012)
                tt += r.choice([0.13, 0.21, 0.34, 0.5, 0.08])
    # ticking clock in the room, steady (the waking world) - only on bedroom shots
    for s_ in SHOTS:
        if s_["plate"].startswith("bed"):
            tt = math.ceil(s_["start"])
            while tt < s_["end"] - 0.1: place(out, click(0.10, 3000, 0.006), tt); tt += 1.0
    # heartbeat under the study
    tt = HEARTBEAT[0] + 0.2
    while tt < HEARTBEAT[1] - 0.3: place(out, heartbeat(0.40), tt); tt += 0.92
    # the end swell into the loop's bloom, and its answer at frame 0
    place(out, rise(1.4, 0.35), DURATION - 1.4)
    return out


def breath_in(dur=0.9, lvl=1.0):
    """A soft nasal inhale: band-passed noise with a slow swell and a quick release."""
    n = int(dur * SR); t = np.arange(n) / SR
    x = bp(rng.normal(0, 1, n), 500, 2600) * (np.minimum(1, t / (dur * 0.7)) ** 1.6) * np.exp(-np.maximum(0, t - dur * 0.7) / 0.08)
    return x / (np.abs(x).max() + 1e-9) * lvl


def opening_v3():
    """The v3 opening cue sheet (film/OPENING_V3.md, section 3): one sound per visual event, placed by its peak."""
    out = np.zeros(N); B = BEATS
    # 0.00-0.90 the cloud's shadow slides off: low air swell, then one glint as the light reaches the glass rim
    n_ = int(1.3 * SR); place(out, lp(rng.normal(0, 1, n_), 220) * np.sin(np.pi * np.arange(n_) / n_) ** 2 * 0.22, 0.0)
    hit(out, "sparkle", 0.55, 0.07, hp_hz=3000)
    # 1.12-1.54 the focus pull through the glass: a breath of air, no hit
    place(out, lp(whoosh(0.7, 180, 900, 0.09), 1800), 0.98)
    # 1.90-2.50 the push accelerates into the eye: a whoosh whose peak is the cut
    hit(out, "whoosh", 2.50, 0.13, lp_hz=2400)
    # 3.40 "होश" is scored by EVENTS ("aware")
    # 4.33 the cut inside the pause is carried by her breath
    place(out, breath_in(0.62, 0.05), 4.33 - 0.62 * 0.7)
    # 5.40-5.92 the network lights up inside her head: a riser whose peak is "दिमाग", a soft low bloom on it
    place(out, rise(0.55, 0.20), 5.92 - 0.55); hit(out, "impact-bass-1", 5.92, 0.20, lp_hz=220); place(out, chime(587.3, 0.10), 5.94)
    # 5.92-6.32 into her head and out through the brain: one deep whoosh peaking as the brain arrives
    hit(out, "whoosh-cinematic", 6.12, 0.20, lp_hz=2600)
    # "ट्रेन भी किया जा": a ping on each pulse, a little brighter each time (training)
    for k_, tp in enumerate(TRAIN_PULSES):
        hit(out, "ping", tp, 0.06 + 0.015 * k_, hp_hz=2000); place(out, click(0.16, 900, 0.02), tp)
    # 7.92-8.32 the lights become stars: a reversed whoosh into a sparkle and a soft chord tone
    hit(out, "whoosh-cinematic", 8.12, 0.18, rev=True, lp_hz=5000); hit(out, "sparkle", 8.14, 0.18); place(out, chime(523.3, 0.12), 8.18)
    # 8.12-9.02 the crane down: air that falls in pitch, landing on "अनुभव" (the ring is scored by EVENTS)
    place(out, whoosh(0.9, 300, 1600, 0.10)[::-1], 9.02 - 0.9)
    # 9.25-10.233 a riser into "Lucid"; on the cut her eyes open: a low bloom, the palm's light as a sparkle and a bell
    place(out, rise(0.98, 0.26), 10.10 - 0.98)
    hit(out, "impact-bass-2", 10.10, 0.26, lp_hz=300); hit(out, "sparkle", 10.30, 0.09, hp_hz=4000); place(out, chime(1174.7, 0.08), 10.28)
    return out


# ---------------------------------------------------------------- v3 sound upgrade: more sources, cinematic layers
EXT = {   # recorded sounds from the other connected repositories (licences: film/SOUND_SOURCES.md)
    "room":    "/home/user/agent-video-toolkit/templates/lecture/public/audio/sfx/room-tone.mp3",      # CC0, freesound 198944
    "switch":  "/home/user/agent-video-toolkit/templates/lecture/public/audio/sfx/light-switch.mp3",   # CC0, freesound 256840
    "swoosh_a": "/home/user/agent-video-toolkit/examples/manim-ident/sfx/whoosh-a.mp3",               # CC0, freesound 60026
    "swoosh_b": "/home/user/agent-video-toolkit/examples/manim-ident/sfx/whoosh-b.mp3",               # CC0
    "wind":    "/home/user/3d-gen/public/media/effects/wind.mp3",                                     # the owner's own recording
    "water":   "/home/user/3d-gen/public/media/effects/ocean.mp3",                                    # the owner's own recording
}
_ext = {}


def ext(name):
    if name not in _ext:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", EXT[name], "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
        x = np.frombuffer(raw, np.float32).astype(np.float64); x = x / (np.abs(x).max() + 1e-9)
        env = movavg(np.abs(x), int(0.01 * SR)); _ext[name] = (x, int(np.argmax(env)), int(np.argmax(env > env.max() * 0.3)))
    return _ext[name]


def ehit(buf, name, t, gain, at="peak", lp_hz=None, hp_hz=None, rev=False):
    """A recorded sound placed so its loudest moment (or its attack) lands on t."""
    x, pk, on = ext(name)
    if rev: x = x[::-1]; pk = len(x) - pk
    if lp_hz: x = lp(x, lp_hz)
    if hp_hz: x = hp(x, hp_hz)
    place(buf, x, t - (pk if (at == "peak" or rev) else on) / SR, gain)


def bed_loop(name, a, b, gain, lp_hz=None, fade=0.6):
    """A recorded ambience looped (equal-power crossfades) from a to b."""
    x, _, _ = ext(name)
    if lp_hz: x = lp(x, lp_hz)
    n = int((b - a) * SR); out = np.zeros(n); xf = int(0.5 * SR); step = len(x) - xf; i = 0
    w = np.sin(np.linspace(0, np.pi / 2, xf)) ** 2
    while i < n:
        seg = x.copy(); seg[:xf] *= w if i else 1; seg[-xf:] *= w[::-1]
        e = min(n, i + len(seg)); out[i:e] += seg[:e - i]; i += step
    t = np.arange(n) / SR; out *= np.minimum(1, t / fade) * np.minimum(1, (b - a - t) / fade)
    return out * gain


def cine_boom(lvl=1.0, f_top=70, f_end=31, tail=1.6):
    """A cinematic impact: a falling sub, a low-mid body, a short noise transient, a long dark tail."""
    n = int((tail + 0.6) * SR); t = np.arange(n) / SR
    f = f_end + (f_top - f_end) * np.exp(-t * 7)
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_ad(n, 0.004, tail * 0.55)
    body = lp(rng.normal(0, 1, n), 420) * env_ad(n, 0.002, 0.18) * 0.7
    crack = bp(rng.normal(0, 1, n), 1500, 6000) * env_ad(n, 0.0008, 0.025) * 0.25
    x = sub + body + crack
    return x / np.abs(x).max() * lvl


def braam(dur=2.2, lvl=1.0, root=36.7):
    """A low brass-like swell (detuned saws through an opening low-pass), the documentary 'reveal' chord."""
    n = int(dur * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for mult in (1, 1.5, 2):
        for det in (-0.08, 0.0, 0.07):
            f = root * mult * 2 ** (det / 12); ph = (f * t) % 1.0; x += (2 * ph - 1) * (1.0 if mult == 1 else 0.5)
    cut = 120 + 900 * np.minimum(1, t / 0.35) * np.exp(-t / 1.4)
    y = np.zeros(n); blk = int(0.02 * SR)
    for i in range(0, n, blk):   # time-varying low-pass, block-wise
        y[i:i + blk] = lp(x[max(0, i - blk * 4):i + blk], float(cut[i]))[-len(x[i:i + blk]):]
    y *= np.minimum(1, t / 0.06) * np.exp(-np.maximum(0, t - 0.4) / 0.9)
    return y / np.abs(y).max() * lvl


def reverse_swell(dur=1.0, lvl=1.0, lp_hz=5000):
    """A reversed cymbal-like swell that ends sharply on its target."""
    n = int(dur * SR); t = np.arange(n) / SR
    x = lp(hp(rng.normal(0, 1, n), 2500), lp_hz) * np.exp(-t / (dur * 0.35))
    return (x / np.abs(x).max() * lvl)[::-1]


def sub_pulses(a, b, period, lvl, f=46):
    """Low pulses felt more than heard: suspense under a question."""
    out = np.zeros(N); tt = a
    while tt < b:
        n = int(0.45 * SR); t = np.arange(n) / SR
        place(out, np.sin(2 * np.pi * f * t) * env_ad(n, 0.02, 0.16) * lvl, tt); tt += period
    return out


def tone_rise(dur, f0, f1, lvl):
    n = int(dur * SR); t = np.arange(n) / SR; f = f0 * (f1 / f0) ** (t / dur)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    return x * np.sin(np.pi * t / dur) ** 1.5 * lvl


def blip(f=2400, lvl=1.0):
    n = int(0.16 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) * 0.6 + np.sin(2 * np.pi * f * 1.5 * t) * 0.3) * env_ad(n, 0.002, 0.04) * lvl


def harp_pluck(f, dur=2.6, bright=0.55, lvl=1.0):
    """A plucked harp string (Karplus-Strong): a noise burst in a tuned delay line with a soft loss filter."""
    n = int(dur * SR); L = max(2, int(round(SR / f))); buf = rng.uniform(-1, 1, L)
    buf = lp(buf, min(SR / 2 - 100, 1500 + 6000 * bright)) if L > 8 else buf
    out = np.zeros(n); dec = 0.996 + 0.0035 * (1 - min(1.0, f / 1500))
    for i in range(n):
        x = buf[i % L]; nx = buf[(i + 1) % L]; out[i] = x; buf[i % L] = dec * 0.5 * (x + nx)
    out += np.sin(2 * np.pi * f * np.arange(n) / SR) * np.exp(-np.arange(n) / (SR * dur * 0.35)) * 0.25   # the body's tone
    t = np.arange(n) / SR; out *= np.minimum(1, t / 0.002)
    return out / (np.abs(out).max() + 1e-9) * lvl


def harp_motif(t_start, t_land):
    """rev2: the film's signature for "Lucid Dreaming": a rising harp glissando up F major add9 under the words,
    blooming into a full chord in the breath after "Dreaming"."""
    out = np.zeros(N)
    notes = [349.23, 392.0, 440.0, 523.25, 587.33, 659.26, 783.99, 880.0, 1046.5, 1174.66, 1318.51, 1567.98]
    k = len(notes)
    for i, f in enumerate(notes):
        u = (i / (k - 1)) ** 1.35                                   # accelerating up the strings
        place(out, harp_pluck(f, 2.2, 0.35 + 0.4 * u, 0.16 + 0.10 * u), t_start + (t_land - 0.05 - t_start) * u)
    for f, g in ((174.61, 0.30), (698.46, 0.42), (880.0, 0.36), (1046.5, 0.34), (1567.98, 0.26), (2093.0, 0.18)):
        place(out, harp_pluck(f, 3.4, 0.7, g), t_land + rng.uniform(0, 0.025))
    place(out, chime(2793.83, 0.10), t_land + 0.03)                  # a glint of air on top
    return out


def cinematic_layer():
    """Ambience by place, cinematic accents on the reveals, and the sounds of the graphics."""
    out = np.zeros(N)
    # ambience: the real room in the bedroom, wind and the lake in the dream (follows the cut, with soft fades)
    for s_ in SHOTS:
        a, b = s_["start"], s_["end"]
        if s_["plate"].startswith("bed"):
            x, _, _ = ext("room"); seg = x[int(a * SR) % len(x):][:int((b - a) * SR)]
            seg = np.r_[seg, np.zeros(int((b - a) * SR) - len(seg))] if len(seg) < int((b - a) * SR) else seg
            t_ = np.arange(len(seg)) / SR; place(out, lp(seg, 3000) * np.minimum(1, t_ / 0.25) * np.minimum(1, (b - a - t_) / 0.25) * 0.10, a)
        if s_["plate"].startswith("dream"):
            place(out, bed_loop("wind", a, b, 0.05, lp_hz=900, fade=0.5), a)
            if s_["plate"] in ("dream_wide", "dream_back", "dream_hero"): place(out, bed_loop("water", a, b, 0.035, lp_hz=1200, fade=0.5), a)
    # the hook: low pulses under the question, a braam as the brain lights, silence then the hit on "Lucid"
    out += sub_pulses(0.30, 4.10, 0.86, 0.22)
    place(out, braam(2.4, 0.30), 5.92 - 0.05)
    place(out, cine_boom(0.32, 60, 28, 1.2), 6.12)                 # arriving inside the brain
    place(out, reverse_swell(1.1, 0.16), 10.10 - 1.1)
    place(out, cine_boom(0.55, 80, 30, 2.0), 10.10)              # "Lucid"
    place(out, braam(2.8, 0.22, root=43.65), 10.24)               # F: the major turn
    hm = hp(harp_motif(10.14, 10.80), 260); tt = np.arange(N) / SR   # rev2: the harp, the film's lucid-dreaming motif:
    ge = np.interp(tt, [0, 10.20, 10.76, 10.80, 11.08, 11.24, 60], [0.30, 0.30, 0.30, 1.0, 1.0, 0.26, 0.26])   # soft under the words,
    out += hm * movavg(ge, int(0.02 * SR)) * 0.55                       # full in the breath after "Dreaming"
    # later reveals: science, the study, the result, the lamp, the dream clock, not guaranteed, the window
    place(out, cine_boom(0.30, 55, 28, 1.4), 17.203)
    ehit(out, "swoosh_a", 18.32, 0.16, lp_hz=5000)
    place(out, braam(2.0, 0.18), 18.36)
    place(out, cine_boom(0.30, 60, 30, 1.4), 31.75)
    ehit(out, "switch", 36.55, 1.0, at="onset")                   # the diya's lamp goes out (a real switch)
    place(out, cine_boom(0.28, 50, 26, 1.8), 37.05)
    ehit(out, "swoosh_b", 38.10, 0.14, rev=True, lp_hz=6000)
    place(out, cine_boom(0.40, 50, 26, 2.2), 47.433)               # "नहीं" in the silence
    ehit(out, "swoosh_b", 50.62, 0.14, lp_hz=5000)
    place(out, reverse_swell(1.3, 0.12), 57.543 - 1.3)
    # the graphics: one sound where a graphic carries a beat of its own
    for t0, kind in GFX_SFX:
        if kind == "word": ehit(out, "swoosh_a", t0 + 0.08, 0.045, hp_hz=1800, lp_hz=7000)
        if kind == "aware_word": hit(out, "sparkle", t0 + 0.05, 0.08, hp_hz=2500)
        if kind == "title": pass                                   # "Lucid" is scored by the hit above
        if kind == "label": place(out, blip(3200, 0.035), t0 + 0.02)
        if kind == "callout": place(out, blip(2400, 0.05), t0); place(out, blip(3600, 0.035), t0 + 0.42)
        if kind == "card": place(out, scan_sweep(0.5), t0 - 0.05, 0.10)
        if kind == "count": place(out, tone_rise(1.3, 320, 760, 0.05), t0)
        if kind == "arc": place(out, tone_rise(0.6, 500, 900, 0.04), t0); hit(out, "sparkle", t0 + 0.55, 0.10)
        if kind == "echo": place(out, blip(1800, 0.03), t0)
        if kind == "chevron": place(out, tone_rise(0.45, 600, 1100, 0.04), t0)
    out += v3_layer()
    return out


def v3_layer():
    """v3: the sounds of the new picture: the brain resolving out of x-ray, the scan, the lobes, the 355 becoming data,
    the rack, the flare into the recognition (with the lucid harp again, quieter: a callback), nights passing."""
    out = np.zeros(N); r = np.random.default_rng(33)
    place(out, whoosh(0.9, 180, 2000, 0.10), 6.22); place(out, chime(1318.5, 0.05), 6.82)           # x-ray resolves to anatomy
    for t0 in (6.79, 7.08, 7.22, 7.52): place(out, scan_sweep(0.42), t0 - 0.02, 0.07)                 # the scan plane, per beat
    place(out, blip(2600, 0.04), 15.50); place(out, chime(659.25, 0.07), 15.52)                       # the lobes divide
    place(out, blip(2000, 0.035), 16.10)                                                               # the frontal lobe remains
    place(out, lp(whoosh(1.3, 90, 700, 1.0), 900) * 0.10, 16.55)                                      # the orbit to the front
    for _ in range(36):                                                                                # 355 points land, front to back
        place(out, blip(float(r.uniform(2600, 4200)), float(r.uniform(0.008, 0.016))), 21.90 + 0.55 * r.random() ** 1.2)
    place(out, whoosh(0.9, 220, 2600, 0.16), 22.10); hit(out, "impact-bass-1", 22.56, 0.16, lp_hz=220)  # the rise to top-down
    place(out, scan_sweep(1.0), 25.36, 0.10); place(out, chime(880.0, 0.05), 25.40)                  # the scan ring over the data
    place(out, whoosh(0.6, 150, 700, 0.06), 30.05)                                                    # focus racks to the practice week
    hit(out, "whoosh-cinematic", 41.60, 0.20, lp_hz=5000); hit(out, "sparkle", 41.74, 0.12, hp_hz=2500)   # the flare
    notes = [523.25, 587.33, 659.26, 783.99, 880.0, 1046.5]                                           # the lucid harp, again
    for i, f in enumerate(notes): place(out, harp_pluck(f, 2.0, 0.5, 0.06), 43.62 + 0.05 * i)
    for f in (349.23, 698.46, 1046.5): place(out, harp_pluck(f, 2.8, 0.6, 0.05), 43.92)
    for t0, d in ((46.05, 1.15), (47.10, 0.90), (47.95, 0.75), (48.65, 0.65), (49.25, 0.60)):         # nights passing
        place(out, lp(whoosh(d, 200, 1400, 1.0), 2500) * 0.045, t0)
    place(out, rise(2.2, 0.10), 56.6)                                                                  # the crane to the moon
    # v4 acting: a cloth swish as she turns to look at us; air lifting under her as she rises off the lake; the clock raised
    place(out, lp(whoosh(0.8, 300, 2200, 1.0), 3500) * 0.05, 50.90)
    place(out, lp(whoosh(1.8, 120, 1600, 1.0), 2800) * 0.07, 56.55); place(out, chime(1567.98, 0.035), 57.30)
    place(out, lp(whoosh(0.7, 260, 1800, 1.0), 3000) * 0.035, 38.20)
    # v4b: the lab's whip-pan from 5.3% to 15.8%, and the overhead field turning
    place(out, lp(whoosh(0.55, 260, 3200, 1.0), 5000) * 0.08, 30.18)
    place(out, lp(whoosh(2.6, 90, 900, 1.0), 1600) * 0.05, 22.70)
    # v4b: "सपना" - a soft rising shimmer with the ring of light (high and quiet, above the voice's band)
    for tw in (13.752, 54.533):
        for j, f in enumerate((2093.0, 2637.0, 3136.0, 4186.0)): place(out, chime(f, 0.018), tw + 0.06 * j)
    return hp(out, 120)


def reverb(x, seconds=2.8, wet=0.35):
    n = int(seconds * SR); t = np.arange(n) / SR
    ir = rng.normal(0, 1, n) * np.exp(-t * 6.9 / seconds); ir = lp(ir, 6000); ir /= np.sqrt((ir ** 2).sum())
    return x * (1 - wet) + signal.fftconvolve(x, ir)[:len(x)] * wet * 3


def decode_voice():
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(ROOT / "source" / "lucid_dreaming_narration.mp3"), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.float32).astype(np.float64)
    out = np.zeros(N); out[:min(N, len(v))] = v[:N]; return out


def duck_curve(v):
    win = int(0.05 * SR); e = np.sqrt(np.maximum(movavg(v ** 2, win), 0))
    on = (e > 0.012).astype(float)
    # attack 60 ms, release 450 ms
    a = np.exp(-1 / (0.06 * SR)); r = np.exp(-1 / (0.45 * SR))
    g = signal.lfilter([1 - r], [1, -r], on); g = np.maximum(g, signal.lfilter([1 - a], [1, -a], on))
    return 1 - 0.55 * np.clip(g, 0, 1)


def main():
    voice = decode_voice()
    music = pad_layer() * 0.45 + shimmer_layer() * 0.8 + drone_layer() * 0.35
    music = reverb(music, 3.4, 0.42)
    a, b_ = int(SILENCE[0] * SR), int(SILENCE[1] * SR)       # the score drops out on "नहीं"
    g = np.ones(N); g[a:b_] = 0.0
    for d0, d1, lv in DIPS: g[int(d0 * SR):int(d1 * SR)] = np.minimum(g[int(d0 * SR):int(d1 * SR)], lv); g = movavg(g, int(0.12 * SR)); music *= g
    fx = reverb(sfx_layer2(), 2.0, 0.22) + reverb(cinematic_layer(), 2.6, 0.3) * 1.7
    gd = np.ones(N)
    for d0, d1, lv in DIPS: gd[int(d0 * SR):int(d1 * SR)] = np.minimum(gd[int(d0 * SR):int(d1 * SR)], lv)
    fx = fx * (0.5 + 0.5 * movavg(gd, int(0.12 * SR)))   # the effects make room in the same dips, half as much
    dk = duck_curve(voice)
    bed = music * 0.5 * dk + fx * 0.85 * (1 - 0.6 * (1 - dk))   # effects duck less than the score, never over the voice
    # bed level: about 13.5 dB under the narration (RMS while it speaks)
    vr = np.sqrt(np.mean(voice[np.abs(voice) > 0.01] ** 2)); br = np.sqrt(np.mean(bed ** 2))
    bed *= (vr * 10 ** (-13.5 / 20)) / br
    hook = np.ones(N); hook[:int(11.2 * SR)] = 10 ** (3.5 / 20); bed *= movavg(hook, int(0.6 * SR))   # the hook gets more presence
    fade = np.ones(N); fade[-int(0.12 * SR):] = np.linspace(1, 0, int(0.12 * SR))
    bed *= fade
    stereo_bed = np.c_[bed, np.r_[bed[12:], np.zeros(12)]]   # a hair of width
    mix = stereo_bed + voice[:, None]
    import soundfile as sf
    sf.write(BUILD / "music_sfx.wav", stereo_bed.astype(np.float32), SR)
    sf.write(BUILD / "mix_pre.wav", mix.astype(np.float32), SR)
    # loudness: two-pass EBU R128 to -14 LUFS, true peak -1 dB (gain only on the voice's track, no other processing)
    m = subprocess.run(["ffmpeg", "-v", "info", "-i", str(BUILD / "mix_pre.wav"), "-af", "loudnorm=I=-14:TP=-1:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    js = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(BUILD / "mix_pre.wav"), "-af",
                    f"loudnorm=I=-14:TP=-1:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true",
                    "-ar", "48000", str(BUILD / "mix.wav")], check=True)
    print("WROTE", BUILD / "mix.wav", "input", js["input_i"], "LUFS")


if __name__ == "__main__":
    main()
