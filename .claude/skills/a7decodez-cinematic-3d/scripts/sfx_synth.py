#!/usr/bin/env python3
"""Synthesise seamless ambience and atmosphere beds for the A7 sound library (own work, released CC0 1.0).

Every bed is generated from code with a fixed seed, so the same command always gives the same audio and the
library can be rebuilt anywhere without downloading anything. Each bed loops cleanly (equal-power crossfade of the
tail into the head), is 48 kHz stereo FLAC, and is normalised to a bed level (default -30 LUFS integrated) so it sits
under narration without riding the fader.

  python3 sfx_synth.py [--lib DIR] [--seconds 30] [--only name,name] [--list]

Writes DIR/synth/<id>.flac and adds or updates the entries in DIR/sounds.json (sfx-kit format, licence CC0 1.0,
source "A7 synthesised (scripts/sfx_synth.py)", with the seed and generator version).
"""
import argparse, hashlib, json, os, re, subprocess, time
from pathlib import Path
import numpy as np
from scipy import signal

SR = 48000
VERSION = 2   # v2: static gain (v1 used ffmpeg loudnorm, whose dynamic fallback broke loop seams)


def noise(n, rng, color="white"):
    w = rng.standard_normal(n)
    if color == "white": return w
    f = np.fft.rfftfreq(n, 1 / SR); f[0] = f[1]
    p = {"pink": 0.5, "brown": 1.0}[color]
    y = np.fft.irfft(np.fft.rfft(w) / f ** p, n)
    return y / (np.abs(y).max() + 1e-9)


def bp(x, lo, hi, order=4):
    sos = signal.butter(order, [lo, hi], "bandpass", fs=SR, output="sos"); return signal.sosfiltfilt(sos, x)


def lp(x, hi, order=4):
    sos = signal.butter(order, hi, "lowpass", fs=SR, output="sos"); return signal.sosfiltfilt(sos, x)


def hp(x, lo, order=4):
    sos = signal.butter(order, lo, "highpass", fs=SR, output="sos"); return signal.sosfiltfilt(sos, x)


def lfo(n, hz, rng, depth=1.0):
    t = np.arange(n) / SR
    y = sum(np.sin(2 * np.pi * hz * k * t + rng.uniform(0, 6.28)) / k for k in (1, 2.3, 4.1))
    return 1 + depth * y / 1.8


def drops(n, rng, rate, lo, hi, decay=(0.004, 0.02)):
    """Sparse random transients (rain drops, crackle, bubbles) as decaying filtered clicks."""
    y = np.zeros(n); k = rng.poisson(rate * n / SR)
    for p in rng.integers(0, n - int(SR * decay[1] * 6) - 1, k):
        L = int(SR * rng.uniform(*decay) * 6); env = np.exp(-np.arange(L) / (L / 6)) * rng.uniform(0.2, 1.0)
        y[p:p + L] += env * rng.standard_normal(L)
    return bp(y, lo, hi)


def stereo(l, r=None, rng=None, width=0.6):
    if r is None: r = np.roll(l, int(SR * 0.011))
    m = (l + r) / 2; s = (l - r) / 2 * width
    return np.stack([m + s, m - s], 1)


# ---- beds: name -> (category, tags, description, function(n, rng) -> stereo array)
def room_tone(n, g):
    return stereo(lp(noise(n, g, "pink"), 6000) * 0.6 + lp(noise(n, g, "brown"), 300), lp(noise(n, g, "pink"), 6000) * 0.6 + lp(noise(n, g, "brown"), 300))


def lab_hum(n, g):
    t = np.arange(n) / SR
    hum = sum(np.sin(2 * np.pi * 50 * k * t) / k ** 1.4 for k in range(1, 8)) * 0.25
    fan = bp(noise(n, g), 150, 2500) * lfo(n, 0.07, g, 0.15)
    return stereo(hum + fan * 0.8, hum + bp(noise(n, g), 150, 2500) * 0.8)


def lab_monitor(n, g):
    base = lab_hum(n, g) * 0.5; t = np.arange(int(0.09 * SR)) / SR
    beep = np.sin(2 * np.pi * 1320 * t) * np.hanning(len(t)) * 0.35
    y = np.zeros(n)
    for p in range(int(0.4 * SR), n - len(t), int(1.25 * SR)): y[p:p + len(t)] += beep
    return base + stereo(y, y)


def server_room(n, g):
    l = hp(noise(n, g, "pink"), 120) + 0.3 * np.sin(2 * np.pi * 120 * np.arange(n) / SR)
    r = hp(noise(n, g, "pink"), 120) + 0.3 * np.sin(2 * np.pi * 120 * np.arange(n) / SR)
    return stereo(l, r)


def wind(n, g, strong=False):
    out = []
    for _ in range(2):
        x = noise(n, g, "pink"); env = lfo(n, 0.11 if strong else 0.06, g, 0.7 if strong else 0.45)
        whistle = bp(noise(n, g), 600, 1400) * np.clip(lfo(n, 0.05, g, 0.9) - 1.2, 0, None) * (1.5 if strong else 0.4)
        out.append(lp(x, 900 if strong else 600) * env + whistle)
    return stereo(*out)


def rain(n, g, heavy=False):
    out = []
    for _ in range(2):
        bed = bp(noise(n, g), 400, 9000) * (0.5 if heavy else 0.25)
        d = drops(n, g, 900 if heavy else 260, 1500, 12000)
        out.append(bed + d * (1.2 if heavy else 0.8) + lp(noise(n, g, "brown"), 200) * (0.6 if heavy else 0.2))
    return stereo(*out)


def underwater(n, g):
    out = []
    for _ in range(2):
        bed = lp(noise(n, g, "brown"), 400) * lfo(n, 0.08, g, 0.3)
        bub = np.zeros(n)
        for p in g.integers(0, n - SR // 4, int(3 * n / SR)):
            L = int(SR * g.uniform(0.03, 0.09)); t = np.arange(L) / SR
            f0 = g.uniform(300, 900); bub[p:p + L] += np.sin(2 * np.pi * (f0 * t + f0 * 4 * t * t)) * np.exp(-t * 40) * 0.3
        out.append(bed + bub)
    return stereo(*out)


def tension_drone(n, g):
    t = np.arange(n) / SR; out = []
    for det in (0.0, 0.35):
        x = sum(signal.sawtooth(2 * np.pi * f * (1 + det / 100) * t) for f in (55, 55.4, 82.4, 110.7)) / 4
        cut = 300 + 250 * (lfo(n, 0.033, g, 0.8) - 1)
        y = lp(x, 900) * 0.6 + bp(x, 200, 600) * np.clip(cut / 600, 0.1, 1)
        out.append(y + lp(noise(n, g, "brown"), 80) * 0.5)
    return stereo(*out)


def space_atmos(n, g):
    t = np.arange(n) / SR
    sub = np.sin(2 * np.pi * 41 * t) * 0.5 + np.sin(2 * np.pi * 41.6 * t) * 0.5
    air = [bp(noise(n, g), 2500, 9000) * lfo(n, 0.04, g, 0.6) * 0.25 for _ in range(2)]
    return stereo(sub + air[0], sub + air[1], width=0.9)


def city_distant(n, g):
    out = []
    for _ in range(2):
        rumble = lp(noise(n, g, "brown"), 250) * lfo(n, 0.09, g, 0.5)
        swish = bp(noise(n, g, "pink"), 300, 3000) * np.clip(lfo(n, 0.13, g, 1.2) - 1.1, 0, None) * 0.7
        out.append(rumble + swish)
    return stereo(*out)


def forest_night(n, g):
    t = np.arange(n) / SR; out = []
    for side in range(2):
        cr = np.zeros(n)
        for _ in range(4):
            f = g.uniform(3800, 5200); rate = g.uniform(14, 22); ph = g.uniform(0, 6)
            gate = (np.sin(2 * np.pi * rate * t + ph) > 0.6) * (np.sin(2 * np.pi * g.uniform(0.3, 0.6) * t + ph) > -0.2)
            cr += np.sin(2 * np.pi * f * t) * lp(gate.astype(float), 200) * 0.12
        out.append(cr + lp(noise(n, g, "pink"), 700) * lfo(n, 0.05, g, 0.4) * 0.5)
    return stereo(*out)


def fire(n, g):
    out = [lp(noise(n, g, "brown"), 500) * 0.5 + drops(n, g, 40, 800, 9000, (0.001, 0.006)) * 1.5 for _ in range(2)]
    return stereo(*out)


def heartbeat(n, g):
    y = np.zeros(n); per = int(SR * 60 / 62)
    def thump(L, f):
        t = np.arange(L) / SR; return np.sin(2 * np.pi * f * t * (1 - t * 2)) * np.exp(-t * 28)
    a, b = thump(int(SR * 0.18), 58), thump(int(SR * 0.15), 52)
    for p in range(0, n - per, per):
        y[p:p + len(a)] += a; q = p + int(SR * 0.28); y[q:q + len(b)] += b * 0.7
    return stereo(lp(y, 180), lp(y, 180), width=0.1)


def neural_shimmer(n, g):
    out = []
    for _ in range(2):
        y = np.zeros(n)
        for p in g.integers(0, n - SR // 5, int(25 * n / SR)):
            L = int(SR * g.uniform(0.04, 0.15)); t = np.arange(L) / SR
            y[p:p + L] += np.sin(2 * np.pi * g.uniform(1800, 6000) * t) * np.hanning(L) * g.uniform(0.05, 0.25)
        out.append(y + bp(noise(n, g), 4000, 10000) * 0.03)
    return stereo(*out, width=1.0)


def ocean_waves(n, g):
    t = np.arange(n) / SR; out = []
    for side in range(2):
        per = g.uniform(7, 9); sw = np.clip(np.sin(2 * np.pi * t / per + side * 0.6 + g.uniform(0, 6)), 0, None) ** 2
        out.append(lp(noise(n, g, "pink"), 1200) * (0.25 + sw) + bp(noise(n, g), 2500, 9000) * sw ** 2 * 0.35)
    return stereo(*out)


def stream_water(n, g):
    out = [bp(noise(n, g), 300, 4000) * lfo(n, 3.1, g, 0.25) * 0.5 + drops(n, g, 600, 700, 5000, (0.002, 0.008)) * 0.7 for _ in range(2)]
    return stereo(*out)


def birds_dawn(n, g):
    t = np.arange(n) / SR; out = []
    for _ in range(2):
        y = lp(noise(n, g, "pink"), 500) * lfo(n, 0.05, g, 0.3) * 0.4
        for p in g.integers(0, n - SR, int(1.6 * n / SR)):
            k = int(g.integers(2, 6)); f0 = g.uniform(2500, 5500); L = int(SR * g.uniform(0.05, 0.12)); tt = np.arange(L) / SR
            for j in range(k):
                q = p + j * int(L * 1.4)
                if q + L >= n: break
                y[q:q + L] += np.sin(2 * np.pi * (f0 * tt + g.uniform(-1, 1) * 9000 * tt * tt)) * np.hanning(L) * g.uniform(0.05, 0.15)
        out.append(y)
    return stereo(*out)


def car_pass(n, g, rate, lvl):
    y = np.zeros(n); t = np.arange(n) / SR
    for c in g.uniform(0, n / SR, int(rate * n / SR)):
        y += np.exp(-((t - c) / g.uniform(0.8, 1.6)) ** 2) * lvl
    return y


def city_traffic(n, g):
    out = [lp(noise(n, g, "brown"), 300) * 0.5 + bp(noise(n, g, "pink"), 200, 4000) * car_pass(n, g, 0.25, 1.0) for _ in range(2)]
    return stereo(*out)


def city_night(n, g):
    t = np.arange(n) / SR
    siren = np.sin(2 * np.pi * np.cumsum(780 + 120 * np.sin(2 * np.pi * 0.25 * t)) / SR) * np.exp(-((t - n / SR * 0.55) / 4) ** 2) * 0.03
    out = [lp(noise(n, g, "brown"), 200) * lfo(n, 0.04, g, 0.4) * 0.6 + bp(noise(n, g, "pink"), 200, 2500) * car_pass(n, g, 0.06, 0.6) + siren for _ in range(2)]
    return stereo(*out)


def room_hall(n, g):
    out = [lp(noise(n, g, "pink"), 3000) * 0.5 + lp(noise(n, g, "brown"), 150) * 0.8 for _ in range(2)]
    return stereo(*out, width=0.9)


def room_bedroom_night(n, g):
    t = np.arange(n) / SR; ac = np.sin(2 * np.pi * 100 * t) * 0.04
    out = [lp(noise(n, g, "brown"), 400) * 0.6 + lp(noise(n, g, "pink"), 2000) * 0.15 + ac for _ in range(2)]
    return stereo(*out)


def underwater_deep(n, g):
    out = []
    for _ in range(2):
        y = lp(noise(n, g, "brown"), 160) * lfo(n, 0.03, g, 0.5)
        for p in g.integers(0, n - SR, int(0.5 * n / SR)):
            L = int(SR * g.uniform(0.15, 0.35)); tt = np.arange(L) / SR; f0 = g.uniform(120, 260)
            y[p:p + L] += np.sin(2 * np.pi * (f0 * tt + f0 * 2 * tt * tt)) * np.exp(-tt * 9) * 0.25
        out.append(y)
    return stereo(*out)


def underwater_sonar(n, g):
    base = underwater_deep(n, g) * 0.6; t = np.arange(int(2.5 * SR)) / SR
    ping = np.sin(2 * np.pi * 1180 * t) * np.exp(-t * 2.2) * 0.25
    y = np.zeros(n)
    for p in range(int(0.5 * SR), n - len(t), int(4 * SR)):
        y[p:p + len(t)] += ping; q = p + int(0.9 * SR); y[q:q + len(t)] += ping[: max(0, min(len(t), n - q))] * 0.3
    return base + stereo(lp(y, 3000), lp(np.roll(y, 300), 3000))


BEDS = {
    "room-tone-interior": ("environment_ambience", ["room tone", "interior", "ambience", "quiet", "bedroom"], "Quiet interior room tone; the floor under dialogue-free shots", room_tone),
    "lab-hum": ("lab_science", ["lab", "laboratory", "hum", "ambience", "science"], "Laboratory bed: mains hum and equipment fan", lab_hum),
    "lab-monitor-bed": ("lab_science", ["lab", "monitor", "beep", "medical", "ambience"], "Lab hum with a soft monitor beep every 1.25 s", lab_monitor),
    "server-room": ("industrial_ambience", ["server", "data", "hum", "fan", "industrial", "ambience"], "Server or machine room: broadband fans and hum", server_room),
    "wind-soft": ("environment_ambience", ["wind", "weather", "outdoor", "ambience", "calm"], "Soft outdoor wind with slow gusts", lambda n, g: wind(n, g)),
    "wind-strong": ("environment_ambience", ["wind", "storm", "weather", "howl", "ambience"], "Strong gusting wind with whistles", lambda n, g: wind(n, g, True)),
    "rain-light": ("environment_ambience", ["rain", "weather", "drizzle", "ambience"], "Light rain on a soft surface", lambda n, g: rain(n, g)),
    "rain-heavy": ("environment_ambience", ["rain", "storm", "weather", "downpour", "ambience"], "Heavy rain with low rumble", lambda n, g: rain(n, g, True)),
    "underwater-bed": ("water_liquid", ["underwater", "water", "bubbles", "ocean", "ambience"], "Submerged low bed with sparse bubbles", underwater),
    "tension-drone": ("risers", ["tension", "drone", "cinematic", "dark", "atmosphere"], "Low cinematic tension drone with a slow filter breath", tension_drone),
    "space-atmosphere": ("environment_ambience", ["space", "atmosphere", "sub", "air", "cinematic"], "Deep space atmosphere: beating sub and airy highs", space_atmos),
    "city-distant": ("environment_ambience", ["city", "urban", "traffic", "distant", "ambience"], "Distant city: traffic rumble and passing swishes", city_distant),
    "forest-night": ("environment_ambience", ["forest", "night", "crickets", "insects", "nature", "ambience"], "Night forest: crickets over soft wind", forest_night),
    "fire-crackle": ("environment_ambience", ["fire", "crackle", "warm", "ambience"], "Fire bed with crackles", fire),
    "heartbeat-slow": ("cinematic_impacts", ["heartbeat", "pulse", "body", "tension", "sleep"], "Slow heartbeat at 62 bpm; sleep, body, suspense", heartbeat),
    "ocean-waves": ("environment_ambience", ["ocean", "sea", "waves", "nature", "water", "ambience"], "Ocean swells breaking every 7-9 s", ocean_waves),
    "stream-water": ("water_liquid", ["stream", "brook", "water", "nature", "ambience"], "Running stream with small bubbling", stream_water),
    "birds-dawn": ("environment_ambience", ["birds", "dawn chorus", "nature", "morning", "forest", "ambience"], "Dawn birds: synthetic chirp phrases over soft air", birds_dawn),
    "city-traffic": ("environment_ambience", ["city", "urban", "traffic", "street", "cars", "ambience"], "Street traffic: rumble and cars passing", city_traffic),
    "city-night": ("environment_ambience", ["city", "urban", "night", "distant", "ambience"], "City at night: low rumble, rare cars, one far siren", city_night),
    "room-tone-hall": ("environment_ambience", ["room tone", "interior", "hall", "large", "ambience"], "Large interior: airy hall tone", room_hall),
    "room-tone-bedroom-night": ("environment_ambience", ["room tone", "interior", "bedroom", "night", "sleep", "ambience"], "Bedroom at night: still air and a faint appliance hum", room_bedroom_night),
    "underwater-deep": ("water_liquid", ["underwater", "deep", "ocean", "pressure", "ambience"], "Deep water: pressure rumble and slow large bubbles", underwater_deep),
    "underwater-sonar": ("water_liquid", ["underwater", "sonar", "submarine", "ping", "ambience"], "Deep water with a sonar ping every 4 s and its echo", underwater_sonar),
    "neural-shimmer": ("particles", ["neural", "brain", "shimmer", "particles", "science", "sparkle"], "Sparse high blips: neurons firing, data, particles", neural_shimmer),
}


def loopify(y, xf):
    """Fold the last xf samples into the first xf with an equal-power fade so the bed loops without a seam."""
    a = np.sin(np.linspace(0, np.pi / 2, xf))[:, None]
    head = y[:xf] * a + y[-xf:] * np.cos(np.linspace(0, np.pi / 2, xf))[:, None]
    return np.concatenate([head, y[xf:-xf]])


def write(y, path, lufs_target, peak_ceiling_db=-3.0):
    """Static gain only (two-pass: measure, then scale), so the loop seam and the level stay constant over time.
    The gain is lowered if it would push the sample peak above peak_ceiling_db."""
    raw = path.with_suffix(".f32")
    y = (y / (np.abs(y).max() + 1e-9) * 0.5).astype(np.float32)
    raw.write_bytes(y.tobytes())
    r = subprocess.run(["ffmpeg", "-nostats", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(raw), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    raw.unlink()
    lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
    g = 10 ** ((lufs_target - lufs) / 20)
    g = min(g, 10 ** (peak_ceiling_db / 20) / (np.abs(y).max() + 1e-9))
    pcm = np.clip(np.round(y * g * 32767), -32768, 32767).astype("<i2")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-", str(path)], input=pcm.tobytes(), check=True)


def measure(path):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", r); p = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)
    return (float(i[-1]) if i else None), (float(p[-1]) if p else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lib", default=os.environ.get("A7_LIBRARY", "/home/user/a7-sfx-library"))
    ap.add_argument("--seconds", type=float, default=30); ap.add_argument("--lufs", type=float, default=-30)
    ap.add_argument("--only"); ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list:
        for k, v in BEDS.items(): print(f"{k:20s} {v[0]:22s} {v[2]}")
        return
    lib = Path(a.lib); (lib / "synth").mkdir(parents=True, exist_ok=True)
    mf = lib / "sounds.json"
    d = json.load(open(mf)) if mf.exists() else {"name": "A7 sound library", "sounds": []}
    keep = [s for s in d["sounds"] if not s["id"].startswith("a7synth-")]
    old = {s["id"]: s for s in d["sounds"] if s["id"].startswith("a7synth-")}
    names = a.only.split(",") if a.only else list(BEDS)
    xf = int(SR * 2.0); n = int(SR * a.seconds) + xf
    for name in names:
        cat, tags, desc, fn = BEDS[name]
        seed = int(hashlib.md5(name.encode()).hexdigest()[:8], 16)
        y = loopify(fn(n, np.random.default_rng(seed)), xf)
        f = lib / "synth" / f"{name}.flac"; write(y, f, a.lufs)
        lufs, peak = measure(f)
        old[f"a7synth-{name}"] = dict(id=f"a7synth-{name}", file=f"synth/{name}.flac", category=cat, name=name.replace("-", " "),
            description=desc + " (seamless loop)", tags=tags + ["bed", "loop"], use_for=[desc], avoid_for=["a hit or a sync point"],
            duration=round(len(y) / SR, 3), level={"lufs": lufs, "peak_dbfs": peak}, loop=True, licence="CC0 1.0",
            licence_url="https://creativecommons.org/publicdomain/zero/1.0/", author="A7Decodez (generated)",
            source="A7 synthesised (scripts/sfx_synth.py)", generator=dict(version=VERSION, seed=seed, seconds=a.seconds),
            sha1=hashlib.sha1(f.read_bytes()).hexdigest(), made=time.strftime("%Y-%m-%d"))
        print(f"+ {name:20s} {cat:22s} {lufs} LUFS  peak {peak} dBFS")
    d["sounds"] = keep + [old[k] for k in sorted(old)]
    json.dump(d, open(mf, "w"), indent=1, ensure_ascii=False)
    print(f"library now {len(d['sounds'])} sounds -> {mf}")


if __name__ == "__main__":
    main()
