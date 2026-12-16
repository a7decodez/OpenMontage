"""Build the picture: plates -> camera moves -> effects -> grade -> keywords -> finish, at 1080x1920, 30 fps.

  python3 film/build_film.py                      # whole film -> film/build/picture.mp4 (no audio)
  python3 film/build_film.py --frames 0:135:15 --png out_dir   # sample frames as PNG for checking
"""
import argparse, math, os, re, subprocess, sys
from pathlib import Path
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motion import Plate, lerp_move, ease, W, H, PLATES
from timeline import SHOTS, KEYWORDS, GRAPHICS, DURATION, FPS, BEATS, TRAIN_PULSES
import graphics as G

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "film" / "build"
SEMI = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
AMBER_BGR = np.array([0.36, 0.62, 1.0], np.float32)
MOON_BGR = np.array([1.0, 0.82, 0.68], np.float32)
CYAN_BGR = np.array([1.0, 0.86, 0.45], np.float32)


def log_point(plate, key):
    """World points the scene scripts print (PALM, EYE, FACE, CLOCK) read back from the plate's render log."""
    from motion import plate_path
    lp_ = plate_path(plate, ".log"); txt = lp_.read_text(errors="ignore") if lp_.exists() else ""
    m = re.search(key + r"\s*(?:at)?\s*\(([-\d.]+), ([-\d.]+), ([-\d.]+)\)", txt)
    return np.array([float(m.group(i)) for i in (1, 2, 3)]) if m else None


_B3D = None


def b3d():
    global _B3D
    if _B3D is None:
        from brain3d import Brain3D
        _B3D = Brain3D()
    return _B3D


def b3d_cam(shot, t, extra_k=1.0):
    from brain3d import lerp_keys
    c = lerp_keys(shot["cam"], t)
    from motion import punch
    extra_k = extra_k * punch(t)
    if extra_k != 1.0: c["fov"] = math.degrees(2 * math.atan(math.tan(math.radians(c.get("fov", 34.0)) / 2) / extra_k))
    return c


def b3d_state(shot, t):
    from brain3d import lerp_keys
    st = lerp_keys(shot["st"], t)
    for k_, t0 in enumerate(shot.get("scan", ())):          # the scan plane passes front to back, once per beat
        d = (t - t0) / 0.55
        if 0 <= d < 1 and (k_ + 1 >= len(shot["scan"]) or t < shot["scan"][k_ + 1]):
            st["scan"] = math.sin(math.pi * d) ** 0.7 * (0.75 + 0.1 * k_); st["scan_y"] = 1.05 - 2.1 * ease(d, "inout")
    return st


_HEADS = None


def heads_world():
    """The 355 figures' head positions (the crowd script prints them; same seed for both camera plates)."""
    global _HEADS
    if _HEADS is None:
        from motion import plate_path
        txt = plate_path("crowd_top", ".log").read_text(errors="ignore")
        f = np.array([[float(a), float(b), float(c)] for a, b, c in re.findall(r"FIG \d+ ([-\d.]+) ([-\d.]+) ([-\d.]+)", txt)])
        _HEADS = np.stack([f[:, 0], f[:, 1], 1.66 * f[:, 2]], 1) if len(f) else np.zeros((0, 3))
    return _HEADS


HEADS_T0 = 21.90


def heads_px(shot, t):
    src = get_source(shot["plate"])
    mv = lerp_move(shot["keys"], t); P = heads_world()
    uo, vo, zz, _ = src.plate.project_world(P, mv)
    u2, v2, _, _ = src.plate.project_world(P + np.array([0.11, 0.0, 0.0]), mv)     # a head's radius, on screen
    r = np.hypot(np.asarray(u2) - np.asarray(uo), np.asarray(v2) - np.asarray(vo))
    return np.asarray(uo, np.float32), np.asarray(vo, np.float32), np.asarray(r, np.float32), mv


def draw_heads(add, u, v, t, scale, flash=None):
    P = heads_world(); n = len(P)
    if n == 0: return
    order = np.argsort(P[:, 1])                                   # front rows first
    for rank, i in enumerate(order):
        a = ease((t - HEADS_T0 - 0.55 * rank / n) / 0.25, "out")
        if a <= 0: continue
        r = float(np.clip(0.55 * scale[i], 3.5, 11.0))
        amp = 0.95 * a + (1.2 * flash[i] if flash is not None else 0.0)
        cv2.circle(add, (int(u[i] * 4), int(v[i] * 4)), int(r * 2.6 * 4), (float(CYAN_BGR[0] * amp * 0.10), float(CYAN_BGR[1] * amp * 0.10), float(CYAN_BGR[2] * amp * 0.10)), -1, cv2.LINE_AA, shift=2)
        cv2.circle(add, (int(u[i] * 4), int(v[i] * 4)), int(r * 4), (float(CYAN_BGR[0] * amp), float(CYAN_BGR[1] * amp), float(CYAN_BGR[2] * amp)), -1, cv2.LINE_AA, shift=2)
        if a < 1: cv2.circle(add, (int(u[i] * 4), int(v[i] * 4)), int((r + 14 * (1 - a)) * 4), (float(CYAN_BGR[0] * 0.5 * a), float(CYAN_BGR[1] * 0.5 * a), float(CYAN_BGR[2] * 0.5 * a)), 1, cv2.LINE_AA, shift=2)


NO_HEADS = [False]


# ---------------------------------------------------------------- plate sources (images that change with time)
class ActSource:
    """v4: her acting. Key poses rendered at narration times (film/plates_v3/act_<name>/kNN.png + depth + camera, the
    camera fixed); frames between keys are blended along the optical flow both ways, so the motion is continuous."""
    def __init__(self, name):
        from motion import V3HAIR
        self.name = name; d = V3HAIR / name
        tf = d / "times.txt" if (d / "times.txt").exists() else d / "times.tmp"     # .tmp while the keys are still rendering
        rows = sorted({tuple(l.split()) for l in tf.read_text().split("\n") if l.strip()}, key=lambda r: float(r[1]))   # by time: extra keys get later indices
        self.keys = [(float(t), Plate.get(f"{name}/k{int(i):02d}")) for i, t in rows if (d / f"k{int(i):02d}.png").exists()]
        self.plate = self.keys[0][1]; self.breath = None; self.flows = {}; self.dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        self.palms = []
        for t_, pl in self.keys:
            txt = (d / (Path(pl.name).name + ".log")).read_text(errors="ignore") if (d / (Path(pl.name).name + ".log")).exists() else ""
            m = re.findall(r"ACT \w+ [\d.]+ PALM \(([-\d.]+), ([-\d.]+), ([-\d.]+)\)", txt)
            self.palms.append(np.array([float(x) for x in m[-1]]) if m else None)

    def _bracket(self, t):
        ts = [k[0] for k in self.keys]
        if t <= ts[0]: return 0, 0, 0.0
        if t >= ts[-1]: return len(ts) - 1, len(ts) - 1, 0.0
        i = max(j for j in range(len(ts)) if ts[j] <= t); return i, i + 1, (t - ts[i]) / (ts[i + 1] - ts[i])

    def set_time(self, t):
        i, j, u = self._bracket(t); self.plate = self.keys[j if u > 0.5 else i][1]

    def _flow(self, i, j):
        if (i, j) not in self.flows:
            g = lambda im: cv2.resize(cv2.cvtColor((np.clip(im, 0, 1) * 255).astype(np.uint8), cv2.COLOR_BGR2GRAY), None, fx=0.5, fy=0.5)
            a, b = g(self.keys[i][1].img), g(self.keys[j][1].img)
            up = lambda f: cv2.resize(f, (self.keys[i][1].Wp, self.keys[i][1].Hp)) * 2.0
            self.flows[(i, j)] = (up(self.dis.calc(a, b, None)), up(self.dis.calc(b, a, None)))
        return self.flows[(i, j)]

    def image(self, t):
        i, j, u = self._bracket(t)
        A = self.keys[i][1].img
        if j == i or u <= 0.001: return A
        B = self.keys[j][1].img
        if u >= 0.999: return B
        if self.name == "act_wake":      # v6: an eyelid opening uncovers the eye: flow tears it, a smooth dissolve reads as the lid lifting
            w = u * u * (3 - 2 * u); return A * (1 - w) + B * w
        fab, fba = self._flow(i, j)
        Hh, Ww = A.shape[:2]; gy, gx = np.mgrid[0:Hh, 0:Ww].astype(np.float32)
        ia = cv2.remap(A, gx - u * fab[..., 0], gy - u * fab[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        ib = cv2.remap(B, gx - (1 - u) * fba[..., 0], gy - (1 - u) * fba[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return ia * (1 - u) + ib * u

    def palm(self, t):
        i, j, u = self._bracket(t); a, b = self.palms[i], self.palms[j]
        if a is None or b is None: return a if b is None else b
        return a * (1 - u) + b * u


class Source:
    def __init__(self, name):
        self.name = name
        base = {"brain": "brain_off", "sci": "sci_full", "bed_mild": "bed_mild_on", "bed_glass": "bed_glass_near", "dream_hero": "dream_hero_bg", "dream_hero2": "dream_hero2_bg"}.get(name, name)
        if name == "brain_open" and not (PLATES / "brain_open.png").exists(): base = "brain_off"
        self.plate = Plate.get(base)
        if name == "brain": self.alt = Plate.get("brain_on").img
        if name == "sci": self._sci_setup()
        if name == "bed_mild": self.alt = Plate.get("bed_mild_off").img
        if name == "dream_clock": self._clock_setup()
        if name == "bed_glass": self.alt = Plate.get("bed_glass_far").img          # the same camera, focused on her face
        if name == "brain_v3":   # the same camera, the prefrontal cortex lit; only the tint is softened, the anatomy stays sharp
            lit = Plate.get("brain_v3_pfc").img; self.alt = self.plate.img + cv2.GaussianBlur(lit - self.plate.img, (0, 0), 14)
        if name.startswith("dream_hero"): self._hero_setup()
        self.breath = None
        if (PLATES / f"{name}_b1.png").exists(): self._breath_setup(Plate.get(f"{name}_b1").img)

    # breathing: the inhale plate differs only where the chest and duvet rise; interpolate along the optical flow
    def _breath_setup(self, b1):
        b0 = self.plate.img
        g0 = cv2.cvtColor((np.clip(b0, 0, 1) * 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
        g1 = cv2.cvtColor((np.clip(b1, 0, 1) * 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
        dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        fl = dis.calc(g0, g1, None).astype(np.float32)
        Hp, Wp = g0.shape; yy_, xx_ = np.mgrid[0:Hp, 0:Wp].astype(np.float32)
        self.breath = (b1, fl, xx_, yy_)
        print(f"[breath] {self.name}: flow max {np.abs(fl).max():.1f}px", flush=True)

    def _breathe(self, img, t):
        b1, fl, xx_, yy_ = self.breath
        amp = {"bed_face": 0.18, "bed_wide": 0.7}.get(self.name, 0.5)    # in the close-up the inhale plate also lifts the head: keep it slight
        s_ = amp * (0.5 - 0.5 * math.cos(2 * math.pi * (t + 0.6) / 4.6))  # a calm sleeping rhythm, about 13 breaths a minute
        w0 = cv2.remap(img, xx_ - s_ * fl[..., 0], yy_ - s_ * fl[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        w1 = cv2.remap(b1, xx_ + (1 - s_) * fl[..., 0], yy_ + (1 - s_) * fl[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return w0 * (1 - s_) + w1 * s_

    def image(self, t):
        img = self._image(t)
        return self._breathe(img, t) if self.breath is not None else img

    def _image(self, t):
        p = self.plate.img
        if self.name == "brain":
            e = ease((t - 17.18) / 0.45, "smooth"); return p if e <= 0 else p * (1 - e) + self.alt * e
        if self.name == "bed_mild":
            e = ease((t - 36.55) / 0.10, "lin"); return p if e <= 0 else p * (1 - e) + self.alt * e
        if self.name == "sci": return self._sci_image(t)
        if self.name == "dream_clock": return self._clock_image(t)
        if self.name == "brain_v3":    # "साइंस": the prefrontal cortex lights on the model itself (B04 only)
            e = ease((t - 17.203) / 0.55, "smooth") * (1 - ease((t - 18.05) / 0.25, "smooth")) if 15.0 < t < 18.4 else 0.0
            return p if e <= 0 else p * (1 - e) + self.alt * e
        if self.name == "bed_glass":   # the rack focus: from the glass to her face, starting on "तुम" (1.12), landing inside "सोते"
            e = ease((t - 1.12) / 0.42, "inout"); return p if e <= 0 else p * (1 - e) + self.alt * e
        return p

    # v3 "Lucid": the world and her are separate layers (same camera), so an arc moves them against each other
    def _hero_setup(self):
        self.fg0 = Plate.get(f"{self.name}_fg0"); self.fg1 = Plate.get(f"{self.name}_fg1")   # v7: dream_hero2 is a second angle
        for fg in (self.fg0, self.fg1):   # empty film is at infinity in her depth: put it at her depth, or the warp copies her
            zd = float(np.median(fg.depth[fg.alpha > 0.5])); fg.depth = np.where(fg.alpha > 0.02, np.minimum(fg.depth, zd * 1.5), zd).astype(fg.depth.dtype)
            fg.dmin = cv2.erode(fg.depth, np.ones((5, 5), np.uint8))
        import copy
        self.motes_plate = copy.copy(self.plate)      # for motes only: the world's depth with her in it
        self.motes_plate.depth = np.where(self.fg0.alpha > 0.5, np.minimum(self.plate.depth, self.fg0.depth), self.plate.depth)

    def hero_layer(self, t, mv, t_open=10.12):
        mx, my = self.fg0.maps(mv)
        r = lambda a: cv2.remap(a, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        e = ease((t - t_open) / (0.22 if t_open < 20 else 0.30), "smooth")     # rev2: her eyes open just after the cut (10.10), awake when "Lucid" lands
        c = r(self.fg0.img) * (1 - e) + r(self.fg1.img) * e
        a = np.clip(r(self.fg0.alpha) * (1 - e) + r(self.fg1.alpha) * e, 0, 1)[..., None]
        return c, a, e

    # B06: column B rises from the 5.3% level to 15.8% (30.44 s), same particle density, a bright meniscus rides up
    def _sci_setup(self):
        full = self.plate.img; low = Plate.get("sci_low").img; self.low = low
        g = cv2.cvtColor(full, cv2.COLOR_BGR2GRAY); gl = cv2.cvtColor(low, cv2.COLOR_BGR2GRAY)
        Hp, Wp = g.shape
        diff = cv2.GaussianBlur(np.abs(g - gl), (0, 0), 3)
        cols = diff[int(Hp * 0.3):int(Hp * 0.85)].mean(0)
        # v6g: the column is where the two plates differ (the liquid between the two levels); its centre and width, measured
        # (argmax of the difference sat off-centre: the mask cut the tube's left side and the rise showed a step)
        on = np.where(cols > 0.35 * float(cols.max()))[0]; on = on[on > Wp // 2] if (on > Wp // 2).any() else on
        x0, x1 = int(on.min()), int(on.max()); xb = (x0 + x1) // 2; half = (x1 - x0) // 2 + 6
        xa = int(Wp - xb)            # cylinders sit symmetric about the centre
        def meniscus(gray, x):       # the glowing surface line is the brightest row in the column
            col = gray[:, x - 40:x + 40].mean(1); lo, hi = int(Hp * 0.35), int(Hp * 0.75)
            return lo + int(np.argmax(col[lo:hi]))
        self.top_full, self.top_low = meniscus(g, xb), meniscus(gl, xb)
        self.xb, self.xa, self.half = xb, xa, half
        # the A meniscus is at the same height as the low B one
        self.cyl_a_px = (xa, self.top_low); self.cyl_b_px_full = (xb, self.top_full)
        xs = np.arange(Wp, dtype=np.float32)
        self.colmask = np.clip(1 - (np.abs(xs - xb) - half) / 10.0, 0, 1)[None, :, None]
        print(f"[sci] B column x={xb}, top low={self.top_low}, top full={self.top_full}, A x={xa}", flush=True)

    def sci_level(self, t):
        e = ease((t - 30.44) / 1.3, "inout"); return self.top_low + (self.top_full - self.top_low) * e, e

    def _sci_image(self, t):
        full, low = self.plate.img, self.low
        lvl, e = self.sci_level(t)
        if e <= 0: return low
        if e >= 1: return full
        Hp = full.shape[0]; ys = np.arange(Hp, dtype=np.float32)
        below = np.clip((ys - lvl) / 6.0 + 0.5, 0, 1)[:, None, None]        # 1 below the rising level
        inside = low * (1 - below) + full * below
        outside = low * (1 - e) + full * e
        img = outside * (1 - self.colmask) + inside * self.colmask
        # meniscus: a thin bright ellipse riding the level
        m = np.zeros(full.shape[:2], np.float32)
        cv2.ellipse(m, (self.xb, int(lvl)), (int(self.half * 0.92), 5), 0, 0, 360, 1.0, 2, cv2.LINE_AA)
        m = cv2.GaussianBlur(m, (0, 0), 1.5) * 0.9 + cv2.GaussianBlur(m, (0, 0), 7) * 0.8
        return img + m[..., None] * np.array([1.0, 0.9, 0.6], np.float32) * math.sin(math.pi * e) ** 0.5

    # B08: the clock's hands run wrong: rendered crops of the clock region with the hands in other positions
    def _clock_setup(self):
        self.crops = []
        for f in sorted(PLATES.glob("clock_step*.png")):
            im = cv2.imread(str(f), cv2.IMREAD_UNCHANGED); im = im[..., :3].astype(np.float32) / (65535.0 if im.dtype == np.uint16 else 255.0)
            res = cv2.matchTemplate(self.plate.img, im, cv2.TM_SQDIFF); _, _, mn, _ = cv2.minMaxLoc(res)
            hh, ww = im.shape[:2]
            fm = np.ones((hh, ww), np.float32); b = 24
            fm[:b] *= np.linspace(0, 1, b)[:, None]; fm[-b:] *= np.linspace(1, 0, b)[:, None]
            fm[:, :b] *= np.linspace(0, 1, b)[None]; fm[:, -b:] *= np.linspace(1, 0, b)[None]
            self.crops.append((mn, im, fm[..., None]))
        print(f"[clock] {len(self.crops)} hand positions", flush=True)

    def _clock_image(self, t):
        if not self.crops or t < 39.44 or t > 45.6: return self.plate.img
        n = int((t - 39.44) * 7.5) % (len(self.crops) + 1)
        if n == 0: return self.plate.img
        (x, y), im, fm = self.crops[n - 1]; img = self.plate.img.copy()
        hh, ww = im.shape[:2]; img[y:y + hh, x:x + ww] = img[y:y + hh, x:x + ww] * (1 - fm) + im * fm
        return img


# ---------------------------------------------------------------- effects drawn in the moving frame
def splat(canvas, x, y, r, col, amp):
    r = max(r, 0.6); R = int(math.ceil(r * 3)); xi, yi = int(x), int(y)
    x0, x1, y0, y1 = max(xi - R, 0), min(xi + R + 1, W), max(yi - R, 0), min(yi + R + 1, H)
    if x0 >= x1 or y0 >= y1: return
    yy, xx = np.mgrid[y0:y1, x0:x1]
    g = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * r * r)).astype(np.float32) * amp
    canvas[y0:y1, x0:x1] += g[..., None] * col


class Motes:
    """Dust or dream motes in the plate camera's space: they drift, sit behind or in front of objects correctly,
    and grow and soften when near the lens."""
    def __init__(self, plate, n, zr, col, amp, size, drift, seed, stop_t=None, spread=0.55):
        rng = np.random.default_rng(seed); self.p = plate
        self.z = rng.uniform(*zr, n); self.a = rng.uniform(-spread, spread, n); self.b = rng.uniform(-spread * 1.7, spread * 1.7, n)
        self.v = rng.normal(0, 1, (n, 3)) * drift; self.v[:, 1] -= drift * 0.4
        self.ph = rng.uniform(0, 6.28, n); self.col = np.array(col, np.float32); self.amp = amp; self.size = size; self.stop_t = stop_t

    def draw(self, canvas, t, mv, t_shot0):
        dt = t - t_shot0
        if self.stop_t is not None and t > self.stop_t:   # the drift slows to a stop at the awareness moment
            dt = (self.stop_t - t_shot0) + min(t - self.stop_t, 0.8) * (1 - min(t - self.stop_t, 0.8) / 1.6)
        X = self.a * self.z + self.v[:, 0] * dt; Y = self.b * self.z + self.v[:, 1] * dt; Z = self.z + self.v[:, 2] * dt * 0.3
        a, b = X / Z, Y / Z
        u0 = self.p.cx + a * self.p.f; v0 = self.p.cy + b * self.p.f
        inside = (u0 >= 0) & (u0 < self.p.Wp) & (v0 >= 0) & (v0 < self.p.Hp)
        dz = self.p.depth[np.clip(v0.astype(int), 0, self.p.Hp - 1), np.clip(u0.astype(int), 0, self.p.Wp - 1)]
        vis = inside & (Z < dz)
        uo, vo, zz, _ = self.p._forward(a, b, Z, mv)
        k = mv.get("k", 1.0)
        for i in np.where(vis)[0]:
            r = self.size * self.p.f * k / max(zz[i], 0.05)
            tw = 0.75 + 0.25 * math.sin(t * 2.1 + self.ph[i])
            splat(canvas, uo[i], vo[i], min(r, 9), self.col, self.amp * tw * min(1.0, 2.5 / max(r, 1.0)))


def ring_world(canvas, plate, mv, center, radius, z, col, amp, width=2.0):
    th = np.linspace(0, 2 * np.pi, 220)
    P = np.c_[center[0] + radius * np.cos(th), center[1] + radius * np.sin(th), np.full_like(th, z)]
    uo, vo, zz, _ = plate.project_world(P, mv); vis = plate.visible(P, 0.05)
    lay = np.zeros((H, W), np.uint8)
    for i in range(len(th) - 1):
        if vis[i] and vis[i + 1] and zz[i] > 0.1:
            cv2.line(lay, (int(uo[i] * 4), int(vo[i] * 4)), (int(uo[i + 1] * 4), int(vo[i + 1] * 4)), 255, max(1, int(width)), cv2.LINE_AA, shift=2)
    l = lay.astype(np.float32) / 255
    g = l * 0.8 + cv2.GaussianBlur(l, (0, 0), 6) * 1.6 + cv2.GaussianBlur(l, (0, 0), 22) * 1.4
    canvas += g[..., None] * col * amp


def ring_screen(canvas, x, y, r, col, amp, width=2):
    lay = np.zeros((H, W), np.uint8); cv2.circle(lay, (int(x * 4), int(y * 4)), int(r * 4), 255, width, cv2.LINE_AA, shift=2)
    l = lay.astype(np.float32) / 255
    canvas += (l * 0.8 + cv2.GaussianBlur(l, (0, 0), 6) * 1.6 + cv2.GaussianBlur(l, (0, 0), 20) * 1.2)[..., None] * col * amp


def glow(canvas, x, y, r, col, amp):
    yy, xx = np.ogrid[0:H, 0:W]
    canvas += (np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * r * r)).astype(np.float32))[..., None] * col * amp


def pulse(t, t0, rise=0.25, fall=1.6):
    if t < t0: return 0.0
    d = t - t0; return min(1.0, d / rise) * math.exp(-max(0.0, d - rise) / fall)


# ---------------------------------------------------------------- grade
GRADES = {   # exposure (stops), saturation, BGR gain, black lift, contrast
    "night": dict(exp=0.0, sat=0.88, gain=(1.0, 0.98, 0.96), lift=0.012, con=1.06),
    "night_warm": dict(exp=0.0, sat=1.0, gain=(1.0, 0.99, 0.99), lift=0.012, con=1.06),
    "night_dark": dict(exp=-0.7, sat=0.66, gain=(1.03, 0.98, 0.92), lift=0.008, con=1.1),
    "dream": dict(exp=0.0, sat=0.86, gain=(0.95, 0.97, 1.02), lift=0.014, con=1.05),
    "brain": dict(exp=0.0, sat=1.05, gain=(1.0, 1.0, 1.0), lift=0.01, con=1.08),
    "data": dict(exp=0.0, sat=0.8, gain=(1.0, 0.98, 0.96), lift=0.01, con=1.08),
    "lab": dict(exp=0.0, sat=1.0, gain=(1.0, 1.0, 0.98), lift=0.01, con=1.06),
}


def apply_grade(img, g):
    img = img * (2 ** g["exp"]) * np.array(g["gain"], np.float32)
    lum = img.mean(2, keepdims=True); img = lum + (img - lum) * g["sat"]
    img = (img - 0.5) * g["con"] + 0.5
    return img * (1 - g["lift"]) + g["lift"] * np.array([1.0, 0.7, 0.55], np.float32)   # lift toward midnight blue


# ---------------------------------------------------------------- finish
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
_r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 * 0.8 + ((yy - H / 2) / (H / 2)) ** 2 * 0.65)
VIGNETTE = (1 - 0.32 * np.clip(_r - 0.35, 0, 1) ** 1.6)[..., None].astype(np.float32)
_ca = 1.0012
CA_X = ((xx - W / 2) * _ca + W / 2).astype(np.float32); CA_Y = ((yy - H / 2) * _ca + H / 2).astype(np.float32)
CA_X2 = ((xx - W / 2) / _ca + W / 2).astype(np.float32); CA_Y2 = ((yy - H / 2) / _ca + H / 2).astype(np.float32)


def clarity(img):
    """rev2: micro contrast (surface texture, fabric, hair) and a little local contrast (form), highlights protected."""
    lo = cv2.GaussianBlur(img, (0, 0), 2.2); mid = cv2.GaussianBlur(img, (0, 0), 18)
    lum = img.mean(2, keepdims=True); guard = np.clip(1.2 - lum, 0.2, 1.0)
    return np.clip(img + (img - lo) * 0.45 * guard + (lo - mid) * 0.16 * guard, 0, None)


def finish(img, i):
    small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    hi = np.clip(small - 0.74, 0, None)
    bloom = cv2.GaussianBlur(hi, (0, 0), 3) * 0.28 + cv2.GaussianBlur(hi, (0, 0), 12) * 0.32
    halo = cv2.GaussianBlur(hi, (0, 0), 24) * np.array([0.08, 0.1, 0.16], np.float32)      # warm-ish halation edge
    streak = cv2.GaussianBlur(hi, (61, 1), 0) * np.array([0.16, 0.10, 0.05], np.float32)   # rev2: a faint anamorphic streak on highlights
    img = img + cv2.resize(bloom + halo + streak, (W, H), interpolation=cv2.INTER_LINEAR)
    img = img * VIGNETTE
    img[..., 2] = cv2.remap(img[..., 2], CA_X, CA_Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    img[..., 0] = cv2.remap(img[..., 0], CA_X2, CA_Y2, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    img = img / (1 + np.clip(img - 0.85, 0, None) * 0.9)            # soft shoulder on highlights
    rng = np.random.default_rng(i)
    n = rng.normal(0, 1, (H * 2 // 3, W * 2 // 3)).astype(np.float32)
    n = cv2.resize(n, (W, H), interpolation=cv2.INTER_LINEAR)
    lum = img.mean(2, keepdims=True)
    n2 = cv2.resize(rng.normal(0, 1, (H // 3, W // 3)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)   # rev2: a second, coarser grain
    img = img + (n * 0.75 + n2 * 0.5)[..., None] * 0.015 * (0.35 + 0.65 * np.clip(1 - np.abs(lum - 0.45) * 1.6, 0, 1))
    return img


# ---------------------------------------------------------------- keywords
# Premium documentary type: Inter, wide tracking, each word (or spelled letter) set on the narrator's own onset,
# rising 10 px out of a soft blur; a thin rule draws out from the centre under titles. Amber only for 15.8% and COMMENT.
STYLES = {
    "title": dict(font=SEMI, size=74, track=0.16, color=(238, 236, 230)),
    "title_small": dict(font=SEMI, size=60, track=0.16, color=(238, 236, 230)),
    "year": dict(font=BOLD, size=150, track=0.04, color=(238, 236, 230)),
    "num": dict(font=BOLD, size=112, track=0.04, color=(238, 236, 230)),
    "sub": dict(font=SEMI, size=40, track=0.34, color=(206, 212, 226)),
    "tech": dict(font=SEMI, size=72, track=0.22, color=(238, 236, 230)),
    "stat": dict(font=SEMI, size=66, track=0.02, color=(238, 236, 230)),
    "stat_accent": dict(font=BOLD, size=84, track=0.02, color=(238, 170, 92)),
    "cta": dict(font=BOLD, size=62, track=0.24, color=(238, 170, 92)),
}
_kw_cache = {}


def kw_sprites(text, style, parts):
    key = (text, style, tuple(parts))
    if key not in _kw_cache:
        st = STYLES[style]; f = ImageFont.truetype(st["font"], st["size"])
        widths = [f.getlength(c) for c in text]; trk = st["track"] * st["size"]
        tw = sum(widths) + trk * (len(text) - 1)
        pad = 50; w = int(tw + pad * 2); h = int(st["size"] * 1.5 + pad * 2)
        xs = [pad]
        for cw in widths[:-1]: xs.append(xs[-1] + cw + trk)
        layers = []
        for (c0, c1, _) in parts:
            im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
            for ci in range(c0, c1): d.text((xs[ci], pad), text[ci], font=f, fill=255)
            a = np.asarray(im, np.float32) / 255
            layers.append((a, cv2.GaussianBlur(a, (0, 0), 5)))
        full = sum(l[0] for l in layers)
        ys = np.where(full.max(1) > 0.1)[0]; base = (ys.max() if len(ys) else h - pad)
        col = np.array(st["color"][::-1], np.float32) / 255
        _kw_cache[key] = (layers, col, w, h, tw, base)
    return _kw_cache[key]


def _blit(img, x, y, a, col, op, shadow=None):
    h, w = a.shape
    x0, y0 = max(x, 0), max(y, 0); x1, y1 = min(x + w, W), min(y + h, H)
    if x0 >= x1 or y0 >= y1: return
    sa = a[y0 - y:y1 - y, x0 - x:x1 - x, None] * op
    reg = img[y0:y1, x0:x1]
    if shadow is not None: reg *= (1 - shadow[y0 - y:y1 - y, x0 - x:x1 - x, None] * op * 0.55)
    reg[:] = reg * (1 - sa) + col * sa


def draw_keyword(img, kw, t, pos):
    parts = kw["parts"]; layers, col, w, h, tw, base = kw_sprites(kw["text"], kw["style"], parts)
    fout = 1 - ease((t - (kw["t1"] - 0.35)) / 0.35, "smooth")
    if fout <= 0: return
    x = int(pos[0] - w / 2); yc = int(pos[1] - h / 2)
    for (a, ab), (_, _, t0) in zip(layers, parts):
        e = ease((t - t0) / 0.32, "out")
        if e <= 0: continue
        aa = a * e + ab * (1 - e) * 0.8                     # from a soft blur into focus
        sh = cv2.GaussianBlur(aa, (0, 0), 10)
        _blit(img, x, yc + int((1 - e) * 10), aa, col, fout * min(1.0, e * 1.4), shadow=sh)
    if kw.get("rule"):
        r0 = kw.get("rule_at", parts[-1][2] + 0.10)
        e = ease((t - r0) / (0.45 if "rule_at" in kw else 0.6), "out")       # the rule draws once the whole title is on screen
        if e > 0:
            half = tw / 2 * e; yy_ = yc + base + 22
            lay = np.zeros((6, W), np.float32)
            x0 = int(max(pos[0] - half, 0)); x1 = int(min(pos[0] + half, W))
            if x1 > x0:
                lay[2:4, x0:x1] = 1.0
                ramp = np.clip(np.minimum(np.arange(W) - x0, x1 - np.arange(W)) / 40.0, 0, 1)   # soft ends
                lay *= ramp[None]
                y0 = max(yy_, 0); y1 = min(yy_ + 6, H)
                if y1 > y0:
                    reg = img[y0:y1]; la = lay[:y1 - y0, :, None] * 0.55 * fout
                    reg[:] = reg * (1 - la) + col * la


# ---------------------------------------------------------------- per-shot rendering
FX_CACHE = {}


def shot_fx(shot, plate):
    if shot["id"] in FX_CACHE: return FX_CACHE[shot["id"]]
    fx = {}
    seed = sum(map(ord, shot["id"]))
    for f in shot["fx"]:
        if f == "motes_room": fx[f] = Motes(plate, 110, (0.4, 3.2), (1.0, 0.9, 0.8), 0.22, 0.0016, 0.035, seed)
        if f in ("motes_dream", "motes_dream_stop"):
            fx[f] = Motes(plate, 150, (0.6, 9.0), (1.0, 0.85, 0.8), 0.32, 0.0025, 0.06, seed, stop_t=12.74 if f.endswith("stop") else None)
        if f == "motes_data": fx[f] = Motes(plate, 90, (2.0, 14.0), (1.0, 0.9, 0.82), 0.2, 0.006, 0.08, seed)
        if f == "motes_lab": fx[f] = Motes(plate, 90, (0.5, 3.5), (1.0, 0.93, 0.8), 0.2, 0.0014, 0.025, seed)
    FX_CACHE[shot["id"]] = fx
    return fx


SOURCES = {}


def get_source(name):
    if name not in SOURCES: SOURCES[name] = ActSource(name) if name.startswith("act_") else Source(name)
    return SOURCES[name]


def palm_point(shot, t, fallback_plate):
    src = get_source(shot["plate"])
    if isinstance(src, ActSource): return src.palm(t)
    return log_point(fallback_plate, "PALM")


def render_shot(shot, t, extra_k=1.0, blur=0.0, want_depth=False):
    if shot["plate"] == "b3d":      # v3: the true 3D brain
        rgb, depth, cam = b3d().render(b3d_cam(shot, t, extra_k), b3d_state(shot, t), t)
        img = apply_grade(np.ascontiguousarray(rgb[..., ::-1]), dict(GRADES[shot["grade"]]))
        if blur > 0: img = zoom_blur(img, blur)
        mv = dict(k=1.0)
        return (img, mv, None, depth) if want_depth else (img, mv, None)
    src = get_source(shot["plate"])
    if isinstance(src, ActSource): src.set_time(t)
    p = src.plate
    mv = lerp_move(shot["keys"], t)
    mv["k"] = max(mv.get("k", 1.0) * extra_k, 1 / 1.19)
    # keep the frame inside the plate: a pan (or truck) can only use the overscan the zoom leaves
    ke = mv["k"] * getattr(p, "kfix", 1.0)
    room_x = max(0.0, (p.Wp / 2 - W / (2 * ke)) / p.f - 0.002); room_y = max(0.0, (p.Hp / 2 - H / (2 * ke)) / p.f - 0.002)
    mv["pa"] = float(np.clip(mv.get("pa", 0.0), -room_x, room_x)); mv["pb"] = float(np.clip(mv.get("pb", 0.0), -room_y, room_y))
    img, mx, my = p.warp(src.image(t), mv)
    img = cv2.addWeighted(img, 1.35, cv2.GaussianBlur(img, (0, 0), 1.1), -0.35, 0)     # v6d: crisp detail (skin, eyes, hair, cloth)
    eye_open = 0.0
    if shot["plate"].startswith("dream_hero"):
        c, a, eye_open = src.hero_layer(t, mv, shot.get("eyes", 10.12)); img = c * a + img * (1 - a)
    if "xray_540" in shot["fx"]:   # "दिमाग": the network lights up inside her head, seen through the skin
        e = ease((t - 5.40) / 0.52, "inout")
        if e > 0:
            xp = Plate.get("bed_face_xray")
            xc = cv2.remap(xp.img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT); xa = cv2.remap(xp.alpha, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
            soft = cv2.GaussianBlur(xa, (0, 0), 18)[..., None]
            img = img * (1 - 0.42 * e * soft) + (xc * xa[..., None]) * (1.25 * e) + soft * CYAN_BGR * 0.05 * e
    g = dict(GRADES[shot["grade"]]); g["exp"] += shot.get("exp", 0.0)
    img = apply_grade(img, g)
    add = np.zeros_like(img)
    fx = shot_fx(shot, src.motes_plate if shot["plate"].startswith("dream_hero") else p)
    for name, m in fx.items(): m.draw(add, t, mv, shot["start"])
    for f in shot["fx"]:
        if f == "led_blink":
            pass
        if f.startswith("eye_light"):
            t0 = 7.55 if f.endswith("B02") else 37.45
            e = ease((t - t0) / 0.8, "in")
            P = log_point("bed_eye", "TOPEYE")
            if e > 0 and P is not None:
                uo, vo, _, _ = p.project_world(P, mv)
                glow(add, uo[0], vo[0], 120 + 700 * e, MOON_BGR, 1.3 * e)
        if f.startswith("ring_feet"):
            t0 = float(f[-4:]) / 100
            if t0 <= t < t0 + 2.6:
                d = (t - t0) / 2.6
                ring_world(add, p, mv, (0, 0), 0.25 + 3.2 * ease(d, "out"), 0.075, AMBER_BGR, 1.1 * (1 - d) ** 1.3)
                if d > 0.18: ring_world(add, p, mv, (0, 0), 0.25 + 2.2 * ease(d - 0.18, "out"), 0.075, AMBER_BGR, 0.55 * (1 - d) ** 1.5)
        if f.startswith("palm_glow"):
            t0 = float(f[-4:]) / 100; P = palm_point(shot, t, "dream_clock" if t0 > 40 else "dream_mcu")
            if P is not None:
                uo, vo, zz, _ = p.project_world(P, mv); a = 0.35 + 1.1 * pulse(t, t0, 0.3, 1.8)
                glow(add, uo[0], vo[0] - 10, 55 * mv["k"], AMBER_BGR, 0.35 * a)
        if f == "palm_ring_1274":
            P = palm_point(shot, t, "dream_mcu")
            if P is not None and 12.74 <= t < 15.0:
                uo, vo, zz, _ = p.project_world(P, mv); d = (t - 12.74) / 2.2
                for lag, amp in ((0.0, 1.0), (0.22, 0.5)):
                    dd = d - lag
                    if 0 < dd < 1: ring_screen(add, uo[0], vo[0] - 12, (0.04 + 0.15 * ease(dd, "out")) * p.f * mv["k"] / zz[0], AMBER_BGR, amp * (1 - dd) ** 1.8, width=3)
        if f == "clock_ring_4384":
            P = log_point("dream_clock", "CLOCK")
            if P is not None and 43.84 <= t < 46.0:
                uo, vo, zz, _ = p.project_world(P, mv); d = (t - 43.84) / 2.1
                ring_screen(add, uo[0], vo[0], (0.1 + 0.5 * ease(d, "out")) * p.f * mv["k"] / zz[0], AMBER_BGR, 1.0 * (1 - d) ** 1.4)
        if f == "cluster_glow_1726":
            a = pulse(t, 17.26, 0.3, 1.2)
            if a > 0: glow(add, W * 0.62, H * 0.42, 260 * mv["k"], AMBER_BGR, 0.35 * a)
        if f == "moon_glow_open":
            u, v = moon_px(p); uo, vo, _, _ = p.project_plate([u], [v], mv, z=[300.0])
            glow(add, uo[0], vo[0], 260 * mv["k"], MOON_BGR, 0.25 + 0.6 * ease((t - 0.7) / 0.7, "in"))
        if f == "moon_glow_5366":
            a = 0.0 + 0.6 * pulse(t, 53.66, 0.6, 2.5)
            if a > 0:
                u, v = moon_px(p); uo, vo, _, _ = p.project_plate([u], [v], mv, z=[300.0])
                glow(add, uo[0], vo[0], 230 * mv["k"], MOON_BGR, 0.5 * a)
        if f == "aware_glint_332":   # "होश": a glint of amber awareness under her closed eyelid, with a thin anamorphic streak
            a = pulse(t, 3.32, 0.22, 0.9)
            P = log_point("bed_face", "FACE")
            if a > 0.002 and P is not None:
                uo, vo, zz, _ = p.project_world(P, mv)
                glow(add, uo[0], vo[0], 34 * mv["k"], AMBER_BGR, 0.42 * a)
                glow(add, uo[0], vo[0], 110 * mv["k"], AMBER_BGR, 0.10 * a)
        if f == "train_pulses_672":  # "ट्रेन": signals fire through the network from its centre, again and again
            P0 = log_point("brain_open" if (PLATES / "brain_open.log").exists() else "brain_off", "CENTER")
            cx_, cy_ = (p.project_world(P0, mv)[0][0], p.project_world(P0, mv)[1][0]) if P0 is not None else (W / 2, H * 0.5)
            L = np.clip(img.mean(2) / max(float(np.percentile(img.mean(2), 99.5)), 1e-3), 0, 1) ** 1.5
            dist = np.sqrt((xx - cx_) ** 2 + (yy - cy_) ** 2)
            for k_, t0 in enumerate((6.72, 7.02, 7.30, 7.56, 7.80)):
                d = t - t0
                if 0 <= d < 0.9:
                    r = 40 + 900 * ease(d / 0.9, "out")
                    band = np.exp(-((dist - r) / 70) ** 2) * (1 - d / 0.9) * (0.9 + 0.2 * k_)
                    add += (band * L)[..., None] * CYAN_BGR * 1.1
        if f == "light_reveal":   # the opening: a cloud's shadow slides off the moon and its light finds the glass
            if t < 1.0:
                n = fbm(9, 340); front = -0.25 * H + 1.6 * H * ease((t - 0.04) / 0.85, "inout")
                lit = np.clip((front - yy + (n - 0.5) * 420) / 520 + 0.5, 0, 1)[..., None]
                img = img * (0.30 + 0.70 * lit)
        if f == "caustic_250":    # light through the glass's water ripples across her skin (dream light, very faint)
            a = 0.085 * ease((t - 2.50) / 0.45, "smooth") * (1 - ease((t - 3.90) / 0.43, "smooth"))
            if a > 0:
                u = xx * 0.019 + 1.6 * np.sin(yy * 0.011 + t * 1.25); v = yy * 0.015 - 1.4 * np.sin(xx * 0.009 - t * 0.95)
                c = ((np.sin(u) + np.sin(v) + 2) / 4) ** 7
                add += (c * lum01(img) ** 1.3)[..., None] * MOON_BGR * a * 3.0
        if f == "aware_glint_340":   # "होश": amber awareness gathers on her eyelid
            a = pulse(t, BEATS["hosh"], 0.22, 0.9); P = log_point("bed_eye", "TOPEYE")
            if a > 0.002 and P is not None:
                uo, vo, zz, _ = p.project_world(P, mv)
                glow(add, uo[0], vo[0], 60 * mv["k"], AMBER_BGR, 0.40 * a); glow(add, uo[0], vo[0], 210 * mv["k"], AMBER_BGR, 0.08 * a)
        if f == "train_v3" and False:   # removed: pulses from the centre implied a mechanism # "ट्रेन": signals run out from the centre of the brain on each beat, a little stronger each time
            P0 = log_point("brain_v3", "CENTER")
            cx_, cy_ = (lambda r_: (r_[0][0], r_[1][0]))(p.project_world(P0, mv)) if P0 is not None else (W / 2, H / 2)
            L = lum01(img) ** 1.5; dist = None
            for k_, t0 in enumerate(TRAIN_PULSES):
                d = t - t0
                if 0 <= d < 0.85:
                    if dist is None: dist = np.sqrt((xx - cx_) ** 2 + (yy - cy_) ** 2)
                    r = 30 + 820 * ease(d / 0.85, "out")
                    band = np.exp(-((dist - r) / 65) ** 2) * (1 - d / 0.85) * (0.85 + 0.2 * k_)
                    add += (band * L)[..., None] * CYAN_BGR * 1.15
                    glow(add, cx_, cy_, 90 * mv["k"], CYAN_BGR, 0.35 * max(0.0, 1 - d / 0.3))
        if f == "ring_lake_902":  # "अनुभव": a ring of moonlight spreads across the water from her feet
            if BEATS["anubhav"] <= t < BEATS["anubhav"] + 2.0:
                d = (t - BEATS["anubhav"]) / 2.0
                ring_world(add, p, mv, (0, 0), 0.2 + 3.2 * ease(d, "out"), 0.09, MOON_BGR, 0.6 * (1 - d) ** 1.4, width=3)
        if f == "pfc_1720" and False:   # replaced by the lit plate (Source.image) # "साइंस": the prefrontal cortex warms (more active in lucid dreams; illustrative)
            a = pulse(t, 17.203, 0.35, 2.5)
            if a > 0.002:
                uo, vo, zz, _ = p.project_world((-0.33, 0.60, 1.60), mv)
                glow(add, uo[0], vo[0], 150 * mv["k"], AMBER_BGR, 0.30 * a); glow(add, uo[0], vo[0], 60 * mv["k"], AMBER_BGR, 0.35 * a)
        if f == "top_shade":      # a darker upper third where the words sit, as the haze falls off toward the top
            img = img * (1 - 0.42 * np.clip((H * 0.42 - yy) / (H * 0.36), 0, 1) ** 1.3)[..., None]
        if f == "lower_shade":    # a darker lower third under the title, as a lens would fall off toward the water
            img = img * (1 - 0.5 * np.clip((yy - H * 0.60) / (H * 0.36), 0, 1) ** 1.4)[..., None]
        if f == "ring_lake_896":     # "अनुभव": a ring of moonlight spreads across the water from her feet
            if 8.96 <= t < 11.0:
                d = (t - 8.96) / 2.0
                ring_world(add, p, mv, (0, 0), 0.2 + 3.2 * ease(d, "out"), 0.09, MOON_BGR, 0.6 * (1 - d) ** 1.4, width=3)
        if f == "open_bloom":   # frame 0 opens out of the same moon bloom the film ends in (seamless replay)
            e = 1 - ease(t / 1.05, "smooth")
            if e > 0:
                u, v = moon_px(p); uo, vo, _, _ = p.project_plate([u], [v], mv, z=[300.0])
                glow(add, uo[0], vo[0], 300 + 650 * e, MOON_BGR, 0.95 * e)
        if f == "end_bloom":
            e = ease((t - 58.35) / 0.53, "in")
            if e > 0:
                u, v = moon_px(p); uo, vo, _, _ = p.project_plate([u], [v], mv, z=[300.0])
                glow(add, uo[0], vo[0], 300 + 650 * e, MOON_BGR, 0.95 * e)
        if f == "sweep_1964":   # "355": a band of light passes over the field, front to back
            d = (t - 19.64) / 1.4
            if 0 <= d <= 1:
                band = np.exp(-((yy - (H * (0.8 - 0.55 * d))) / 120) ** 2)[..., None] * 0.22 * math.sin(math.pi * d)
                img = img * (1 + band)
        if f == "heads" and not NO_HEADS[0] and t >= HEADS_T0:   # v3: one cyan point on each of the 355 heads
            u_, v_, zz_, _ = heads_px(shot, t)
            flash = None
            if "scanring_2538" in shot["fx"] and 25.383 <= t < 26.6:
                cxr, cyr = float(np.median(u_)), float(np.median(v_)); rr = 900 * ease((t - 25.383) / 1.1, "out")
                dd = np.hypot(u_ - cxr, v_ - cyr); flash = np.exp(-((dd - rr) / 45) ** 2) * (1 - (t - 25.383) / 1.25)
                ring_screen(add, cxr, cyr, rr, CYAN_BGR, 0.55 * (1 - (t - 25.383) / 1.25), width=2)
            img = img * (1 - 0.30 * ease((t - HEADS_T0) / 0.6))       # the figures recede, the data stays
            draw_heads(add, u_, v_, t, zz_, flash)
        if f == "rack_lab":   # focus on the baseline column, racked to the practice column as it rises (30.10-30.55)
            dep = cv2.remap(p.depth, mx, my, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
            xa_, xb_ = src.xa, src.xb; yref = int(src.top_low) + 120
            za = float(p.depth[min(yref, p.Hp - 1), xa_]); zb = float(p.depth[min(yref, p.Hp - 1), xb_])
            e = ease((t - 30.10) / 0.45, "inout"); zf = za + (zb - za) * e
            amt = 1.25 * ease((t - 27.6) / 0.6) * (1 - ease((t - 32.3) / 0.5))
            if amt > 0.02: img = defocus(img, dep, zf, amt)
        if f == "nights" and 46.0 <= t < 49.9:   # moonlight from the window crosses the bed: one night, then the next, faster
            for t0, dur in ((46.05, 1.15), (47.10, 0.90), (47.95, 0.75), (48.65, 0.65), (49.25, 0.60)):
                d = (t - t0) / dur
                if 0 <= d < 1:
                    xc = -0.35 * W + 1.7 * W * ease(d, "inout"); band = np.exp(-(((xx - xc) + 0.45 * (yy - H * 0.55)) / 230) ** 2)
                    img = img * (1 + (band * 0.95 * math.sin(math.pi * d))[..., None] * np.array([1.0, 0.92, 0.86], np.float32))
        if f.startswith("clock_ring") and f != "clock_ring_4384":
            t0 = float(f[-4:]) / 100; P = log_point("dream_clock", "CLOCK")
            pp_ = palm_point(shot, t, "dream_clock")
            if isinstance(get_source(shot["plate"]), ActSource) and pp_ is not None: P = pp_ + np.array([0.0, -0.02, 0.17])
            if P is not None and t0 <= t < t0 + 2.1:
                uo, vo, zz, _ = p.project_world(P, mv); d = (t - t0) / 2.1
                ring_screen(add, uo[0], vo[0], (0.1 + 0.5 * ease(d, "out")) * p.f * mv["k"] / zz[0], AMBER_BGR, 1.0 * (1 - d) ** 1.4)
        if f == "lamp_flicker" and t < 36.55:
            fl = 1 + 0.05 * math.sin(t * 13.1) * math.sin(t * 7.3 + 1) + 0.03 * math.sin(t * 23.7)
            warm = np.clip((img[..., 2] - img[..., 0]) * 3, 0, 1)[..., None]
            img = img * (1 + (fl - 1) * warm)
    if shot["plate"].startswith("dream_hero") and eye_open > 0:   # the light in her palm, now amber
        P = log_point(shot["plate"] + "_fg1", "PALM")
        if P is not None:
            uo, vo, zz, _ = Plate.get(shot["plate"] + "_fg1").project_world(P, mv)
            glow(add, uo[0], vo[0] - 8, 70 * mv["k"], AMBER_BGR, 0.55 * eye_open); glow(add, uo[0], vo[0], 260 * mv["k"], AMBER_BGR, 0.10 * eye_open)
    img = img + add
    if blur > 0: img = zoom_blur(img, blur)
    if want_depth:
        return img, mv, src, cv2.remap(p.depth, mx, my, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
    return img, mv, src


_moon = {}


def moon_px(p):
    if p.name.startswith("act_"): p = Plate.get(p.name.split("/")[0] + "/k00")   # the moon from the first pose: she never moves the camera
    if p.name not in _moon:
        g = cv2.GaussianBlur(cv2.cvtColor(p.img, cv2.COLOR_BGR2GRAY), (0, 0), 15)
        _, _, _, mx = cv2.minMaxLoc(g[: p.Hp // 2]); _moon[p.name] = mx
    return _moon[p.name]


def zoom_blur(img, amt, n=6):
    acc = img.copy()
    for i in range(1, n):
        s = 1 + amt * i / (n - 1)
        M = np.float32([[s, 0, W / 2 * (1 - s)], [0, s, H / 2 * (1 - s)]])
        acc += cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return acc / n


# ---------------------------------------------------------------- transitions (one motivated technique per cut)
_noise = {}


def fbm(seed=5, scale=260):
    """Soft cloud noise in the output frame (for the mist wipe), 0..1."""
    if seed not in _noise:
        rng = np.random.default_rng(seed); acc = np.zeros((H, W), np.float32); amp = 1.0; tot = 0
        for oc in range(4):
            sz = max(2, int(H / (scale / 2 ** oc)))
            n = cv2.resize(rng.random((sz, max(2, sz * W // H))).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
            acc += n * amp; tot += amp; amp *= 0.5
        acc /= tot; _noise[seed] = (acc - acc.min()) / (acc.max() - acc.min())
    return _noise[seed]


def lum01(img):
    L = img.mean(2); return np.clip(L / max(np.percentile(L, 99.5), 1e-3), 0, 1)


def defocus(img, depth, zf, amount):
    """Thin-lens style defocus: blur grows with |1/z - 1/zf|; three blur levels blended per pixel."""
    if amount <= 0.01: return img
    coc = np.clip(np.abs(1 / np.maximum(depth, 0.05) - 1 / zf) * zf * amount, 0, 1)[..., None]
    b1 = cv2.GaussianBlur(img, (0, 0), 4); b2 = cv2.GaussianBlur(img, (0, 0), 11); b3 = cv2.GaussianBlur(img, (0, 0), 22)
    c = coc * 3
    out = np.where(c < 1, img * (1 - c) + b1 * c, np.where(c < 2, b1 * (2 - c) + b2 * (c - 1), b2 * (3 - c) + b3 * (c - 2)))
    return out.astype(np.float32)


def dir_blur(img, dx, dy, n=9):
    if abs(dx) + abs(dy) < 1: return img
    acc = np.zeros_like(img)
    for i in range(n):
        s_ = (i / (n - 1) - 0.5)
        M = np.float32([[1, 0, dx * s_], [0, 1, dy * s_]])
        acc += cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return acc / n


def rotate(img, deg, scale=1.0, cx=W / 2, cy=H / 2):
    M = cv2.getRotationMatrix2D((cx, cy), deg, scale)
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def rot_blur(img, deg, spread, n=8):
    if abs(spread) < 0.3: return rotate(img, deg, 1.12)
    acc = np.zeros_like(img)
    for i in range(n): acc += rotate(img, deg + spread * (i / (n - 1) - 0.5), 1.12)
    return acc / n


def scale_about(img, s_, cx, cy):
    M = np.float32([[s_, 0, cx * (1 - s_)], [0, s_, cy * (1 - s_)]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def point_on(shot, t, P=None, plate_px=None, z=None):
    if shot["plate"] == "b3d":
        B = b3d(); cam = B.camera(b3d_cam(shot, t)); u, v, _ = B.project(cam, [(0.0, 0.0, -0.02)]); return float(u[0]), float(v[0])
    src = get_source(shot["plate"])
    mv = lerp_move(shot["keys"], t)
    if P is not None: uo, vo, _, _ = src.plate.project_world(P, mv)
    else: uo, vo, _, _ = src.plate.project_plate([plate_px[0]], [plate_px[1]], mv, z=z)
    return float(uo[0]), float(vo[0])


def flame_px(p):
    key = p.name + "_flame"
    if key not in _moon:
        warm = cv2.GaussianBlur(p.img[..., 2] - p.img[..., 0] + p.img.mean(2) * 0.5, (0, 0), 6)
        _, _, _, mx = cv2.minMaxLoc(warm); _moon[key] = mx
    return _moon[key]


def transition(kind, A, B, t, pp):
    """Frame of a transition from shot A to shot B at progress pp (0..1)."""
    if kind == "match":        # the dream moon becomes the bedroom's moonlit window: luminance dissolve + a light bridge
        a = render_shot(A, t)[0]; b = render_shot(B, t)[0]
        m = np.clip(pp * 1.6 - 0.6 * (1 - lum01(b)), 0, 1)[..., None]; m = m * m * (3 - 2 * m)
        out = a * (1 - m) + b * m
        ua = point_on(A, t, plate_px=moon_px(Plate.get(A["plate"])), z=[300.0]); ub = point_on(B, t, plate_px=moon_px(Plate.get(B["plate"])), z=[300.0])
        x = ua[0] + (ub[0] - ua[0]) * ease(pp, "inout"); y = ua[1] + (ub[1] - ua[1]) * ease(pp, "inout")
        glow(out, x, y, 220, MOON_BGR, 0.55 * math.sin(math.pi * pp))
        return out
    if kind == "rack":         # focus pulls off her face into the room, then the macro racks into focus
        if pp < 0.5:
            a, _, _, d = render_shot(A, t, want_depth=True); zf = float(np.median(d[H // 3:H // 2, W // 3:2 * W // 3]))
            e = ease(pp / 0.5, "in"); out = defocus(a, d, zf * (1 + 6 * e), 0.25 + 2.2 * e)
            return out * (1 - 0.25 * e)
        b, _, _, d = render_shot(B, t, want_depth=True); zf = float(np.median(d[H // 3:2 * H // 3, W // 3:2 * W // 3]))
        e = 1 - ease((pp - 0.5) / 0.5, "out"); out = defocus(b, d, zf * (1 + 4 * e), 2.4 * e)
        return out * (1 - 0.25 * e)
    if kind == "lidbloom":     # moonlight crosses the eyelid and blooms; the dream emerges out of the light
        m = ease((pp - 0.42) / 0.22, "smooth")
        a = render_shot(A, t)[0] if m < 1 else 0; b = render_shot(B, t, extra_k=1.05 - 0.05 * ease(pp, "out"))[0] if m > 0 else 0
        out = a * (1 - m) + b * m; fl = math.sin(math.pi * pp) ** 2
        return out * (1 - 0.3 * fl) + fl * np.array([0.96, 0.86, 0.80], np.float32) * 0.5
    if kind == "pullthrough":  # through the dark of her closed eye into the mind: push into the eye, the network arrives
        P = log_point("bed_eye", "TOPEYE"); ex, ey = point_on(A, t, P=P) if P is not None else (W / 2, H / 2)
        e = ease(pp / 0.8, "inout")
        a = render_shot(A, t)[0] if pp < 0.85 else None
        b = render_shot(B, t, extra_k=1.35 - 0.35 * ease((pp - 0.4) / 0.6, "out"))[0] if pp > 0.4 else None
        out = np.zeros((H, W, 3), np.float32)
        if a is not None: out += dir_blur(scale_about(a, 1 + 6.0 * e, ex, ey), 0, 0) * (1 - ease((pp - 0.35) / 0.5, "in"))
        if b is not None:
            m = np.clip(((pp - 0.4) / 0.6) * 1.5 - 0.5 * (1 - lum01(b)), 0, 1)[..., None]
            out = out * (1 - m) + b * m
        return out
    if kind == "mist":         # a bank of dream mist drifts across the lens, left to right
        a = render_shot(A, t)[0]; b = render_shot(B, t)[0]; n = fbm(5)
        xs = np.arange(W, dtype=np.float32)[None, :]; front = -0.35 * W + 1.7 * W * ease(pp, "inout")
        d = (front - xs + (n - 0.5) * 520)
        m = np.clip(d / 260 + 0.5, 0, 1)[..., None]
        out = a * (1 - m) + b * m
        haze = np.exp(-(d / 300) ** 2)[..., None] * (0.55 + 0.45 * n[..., None])
        haze = np.clip(haze * 1.25, 0, 1)
        out = out * (1 - 0.75 * haze) + cv2.GaussianBlur(out, (0, 0), 18) * 0.75 * haze
        return out * (1 - 0.25 * haze) + haze * np.array([0.92, 0.86, 0.82], np.float32) * 0.55
    if kind == "luma":         # the dream's motes condense into the network: bright detail first
        a = render_shot(A, t)[0]; b = render_shot(B, t)[0]
        m = np.clip(pp * 1.7 - 0.7 * (1 - lum01(b)), 0, 1)[..., None]; m = m * m * (3 - 2 * m)
        ma = np.clip(1 - (pp * 1.4 - 0.4 * lum01(a)), 0, 1)[..., None]
        return a * ma * (1 - m) + b * m
    if kind == "whip":         # a fast tilt down: the network streaks up out of frame, the field arrives from below
        sp = math.sin(math.pi * pp) ** 1.5 * 620
        if pp < 0.5:
            a = render_shot(A, t)[0]; off = -H * 0.55 * ease(pp / 0.5, "in")
            M = np.float32([[1, 0, 0], [0, 1, off]]); a = cv2.warpAffine(a, M, (W, H), borderMode=cv2.BORDER_REFLECT)
            return dir_blur(a, 0, sp)
        b = render_shot(B, t)[0]; off = H * 0.55 * (1 - ease((pp - 0.5) / 0.5, "out"))
        M = np.float32([[1, 0, 0], [0, 1, off]]); b = cv2.warpAffine(b, M, (W, H), borderMode=cv2.BORDER_REFLECT)
        return dir_blur(b, 0, sp)
    if kind == "lightbar":     # the scan band sweeps up the frame: below it, the lab
        a = render_shot(A, t)[0]; b = render_shot(B, t)[0]
        y0 = H * 1.08 - H * 1.16 * ease(pp, "inout")
        ys = np.arange(H, dtype=np.float32)[:, None, None]
        m = np.clip((ys - y0) / 30 + 0.5, 0, 1)
        out = a * (1 - m) + b * m
        band = np.exp(-((ys - y0) / 9) ** 2) * 1.0 + np.exp(-((ys - y0) / 60) ** 2) * 0.35
        return out + band * CYAN_BGR * 0.9
    if kind == "graphic":      # the rising column's glow travels and becomes the diya's flame
        a = render_shot(A, t)[0]; b = render_shot(B, t)[0]
        m = np.clip(pp * 1.6 - 0.6 * (1 - lum01(b)), 0, 1)[..., None]; m = m * m * (3 - 2 * m)
        out = a * (1 - m) + b * m
        src = SOURCES.get("sci")
        ua = point_on(A, t, plate_px=(src.xb, src.top_full)) if src else (W * 0.7, H * 0.3)
        ub = point_on(B, t, plate_px=flame_px(Plate.get("bed_mild_on")))
        e = ease(pp, "inout"); x = ua[0] + (ub[0] - ua[0]) * e; y = ua[1] + (ub[1] - ua[1]) * e
        col = CYAN_BGR * (1 - e) + AMBER_BGR * e
        glow(out, x, y, 90 - 40 * e, col, 0.9 * math.sin(math.pi * pp) ** 0.7)
        return out
    if kind == "darkcut":      # the lamp is out: a held beat of darkness that the sound carries
        if pp < 0.3: return render_shot(A, t)[0] * (1 - ease(pp / 0.3, "in"))
        if pp < 0.55: return np.zeros((H, W, 3), np.float32) + 0.004
        return render_shot(B, t)[0] * ease((pp - 0.55) / 0.45, "inout")
    if kind == "portal":       # the line of her closed eye opens like a slit onto the dream
        a = render_shot(A, t)[0]; b = render_shot(B, t, extra_k=1.08 - 0.08 * ease(pp, "out"))[0]
        P = log_point("bed_eye", "TOPEYE"); cx, cy = point_on(A, t, P=P) if P is not None else (W / 2, H / 2)
        e = ease(pp, "in"); rx = 40 + 1500 * e; ry = 3 + 1300 * e ** 1.6
        msk = np.zeros((H, W), np.float32)
        cv2.ellipse(msk, (int(cx), int(cy)), (int(rx), int(ry)), float(os.environ.get("LID_ANGLE", "-62")), 0, 360, 1.0, -1, cv2.LINE_AA)
        msk = cv2.GaussianBlur(msk, (0, 0), 6 + 30 * e)[..., None]
        rim = np.clip(msk * (1 - msk) * 4, 0, 1) * math.sin(math.pi * pp)
        return a * (1 - msk) + b * msk + rim * MOON_BGR * 0.28
    if kind == "spin":         # time spins out: a rotational whip around the clock into the dark room
        if pp < 0.5:
            e = ease(pp / 0.5, "in"); img = render_shot(A, t)[0]; ang, sp = 95 * e, 55 * e
        else:
            e = 1 - ease((pp - 0.5) / 0.5, "out"); img = render_shot(B, t)[0]; ang, sp = -95 * e, 55 * e
        sc_ = 1.0 + 0.95 * math.sin(math.radians(min(abs(ang), 90)))        # scaled so no frame edge ever shows
        acc = np.zeros_like(img)
        for j in range(8): acc += rotate(img, ang + sp * (j / 7 - 0.5), sc_)
        return acc / 8 * (1 - 0.45 * e)
    if kind == "window":       # through the bedroom window: the whole dream appears inside the window and fills the frame
        a = render_shot(A, t)[0]; b = render_shot(B, t)[0]
        wx, wy = point_on(A, t, plate_px=moon_px(Plate.get(A["plate"])), z=[300.0])
        e = ease(pp, "inout"); ein = ease(pp, "in")
        a = scale_about(a, 1 + 2.6 * ein, wx, wy)
        sB = 0.16 + 0.84 * ein                                     # the dream, small inside the window, grows to full frame
        bx = wx + (W / 2 - wx) * ein; by = wy + (H / 2 - wy) * ein
        M = np.float32([[sB, 0, bx - sB * W / 2], [0, sB, by - sB * H / 2]])
        bs = cv2.warpAffine(b, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        msk = np.zeros((H, W), np.float32)
        cv2.rectangle(msk, (int(bx - sB * W / 2), int(by - sB * H / 2)), (int(bx + sB * W / 2), int(by + sB * H / 2)), 1.0, -1)
        msk = cv2.GaussianBlur(msk, (0, 0), 4 + 30 * e)[..., None]
        out = a * (1 - msk) + bs * msk
        glow(out, bx, by, 160 + 500 * e, MOON_BGR, 0.35 * math.sin(math.pi * pp))
        return out
    if kind == "dive":         # v3: into her head, through the glowing network, out into the whole brain
        P = log_point("bed_face_xray", "XRAY centre"); cx, cy = point_on(A, t, P=P) if P is not None else (W / 2, H / 2)
        e = ease(pp / 0.8, "in"); s_ = 1 + 5.0 * e
        a = render_shot(A, t)[0] if pp < 0.9 else None
        b = render_shot(B, t)[0] if pp > 0.3 else None
        out = np.zeros((H, W, 3), np.float32)
        if a is not None:
            tx_, ty_ = (W / 2 - cx) * e, (H / 2 - cy) * e
            M = np.float32([[s_, 0, cx * (1 - s_) + tx_], [0, s_, cy * (1 - s_) + ty_]])
            a = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            out = zoom_blur(a, 0.18 * math.sin(math.pi * min(pp / 0.9, 1.0))) * (1 - 0.35 * e)
        if b is not None:
            m = np.clip(((pp - 0.3) / 0.55) * 1.6 - 0.6 * (1 - lum01(b)), 0, 1)[..., None]; m = m * m * (3 - 2 * m)
            out = out * (1 - m) + zoom_blur(b, 0.16 * (1 - ease((pp - 0.3) / 0.7, "out"))) * m
        return out
    if kind == "datafly":      # v3: the dots on the heads fly from the low camera to straight down; the field crossfades
        NO_HEADS[0] = True
        try:
            a = render_shot(A, t)[0]; b = render_shot(B, t)[0]
        finally:
            NO_HEADS[0] = False
        e = ease(pp, "inout"); m = np.clip(pp * 1.5 - 0.25, 0, 1)
        out = a * (1 - m) + b * m
        out = out * (1 - 0.30 * ease((t - HEADS_T0) / 0.6))
        ua, va, za, mva = heads_px(A, t); ub, vb, zb, mvb = heads_px(B, t)
        add = np.zeros_like(out)
        draw_heads(add, ua + (ub - ua) * e, va + (vb - va) * e, t, za + (zb - za) * e)
        return out + add
    if kind == "flare":        # v3: the clock's moment of recognition flares into light; out of it, her lucid moment again
        fl = math.sin(math.pi * pp) ** 2; m = ease((pp - 0.40) / 0.25, "smooth")
        a = render_shot(A, t)[0] if m < 1 else 0; b = render_shot(B, t)[0] if m > 0 else 0
        out = a * (1 - m) + b * m
        streak = np.exp(-((yy - H * 0.47) / (40 + 160 * fl)) ** 2)[..., None] * MOON_BGR * 1.4 * fl
        return out * (1 - 0.25 * fl) + streak + fl * 0.35 * MOON_BGR
    if kind == "stars":        # v3: on into the network; its lights become the dream's stars; the crane begins
        P0 = log_point("brain_v3", "CENTER"); cx, cy = point_on(A, t, P=P0) if P0 is not None else (W / 2, H / 2)
        e = ease(pp, "in"); a = render_shot(A, t)[0] if pp < 0.95 else None
        b = render_shot(B, t)[0]
        out = np.zeros((H, W, 3), np.float32)
        if a is not None: out = zoom_blur(scale_about(a, 1 + 2.6 * e, cx, cy), 0.2 * e) * (1 - 0.3 * e)
        m = np.clip(pp * 1.7 - 0.7 * (1 - lum01(b)), 0, 1)[..., None]; m = m * m * (3 - 2 * m)
        return out * (1 - m) + zoom_blur(b, 0.14 * (1 - pp)) * m
    if kind == "push":         # rev2: a face-locked push: her face in the reveal travels and grows onto her face in the close
        e = ease(pp, "inout"); a = render_shot(A, t)[0]; b = render_shot(B, t)[0]
        fa, fb, r = np.array((455.0, 600.0)), np.array((452.0, 735.0)), 0.91       # v6e: measured on the 1440 plates; eyes' centre in each shot, face size ratio
        c = fa + (fb - fa) * e
        def aff(img, s_, src):
            M = np.array([[s_, 0, c[0] - s_ * src[0]], [0, s_, c[1] - s_ * src[1]]], np.float32)
            return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT101)
        a2 = aff(a, 1 + (r - 1) * e, fa); b2 = aff(b, (1 / r) * (1 - e) + e, fb)
        bl = 0.05 * math.sin(math.pi * pp); a2 = zoom_blur(a2, bl); b2 = zoom_blur(b2, bl)
        m = np.clip(pp * 1.4 - 0.4 * (1 - lum01(b2)), 0, 1)[..., None]; m = m * m * (3 - 2 * m)
        return a2 * (1 - m) + b2 * m
    # fallback: dissolve
    a = render_shot(A, t)[0]; b = render_shot(B, t)[0]; m = ease(pp, "smooth"); return a * (1 - m) + b * m


# ---------------------------------------------------------------- v4b: the dream look
# Every dream-world shot reads as a dream in the language viewers already know: a soft Orton glow, a frame edge that
# melts into lavender haze, a slow shimmer only at the edges (her face, at the centre, is never warped), pale bokeh
# drifting upward, and a soft ring of light that passes through the frame on the word "सपना".
DREAM_SPANS = []
for _s in SHOTS:
    if _s.get("grade") == "dream":
        if DREAM_SPANS and abs(DREAM_SPANS[-1][1] - _s["start"]) < 1e-3: DREAM_SPANS[-1][1] = _s["end"]
        else: DREAM_SPANS.append([_s["start"], _s["end"]])
DREAM_WORDS = (13.752, 54.533)            # "सपना" (measured onsets)
_DM = np.clip((_r - 0.36) / 0.60, 0, 1) ** 1.3                    # 0 in the centre, 1 at the frame edge
_DM_Q = cv2.resize(_DM, (W // 4, H // 4))[..., None]
LAVENDER = np.array([1.0, 0.80, 0.86], np.float32)                 # BGR: a pale violet haze
_BOKEH = np.random.default_rng(42).uniform(0, 1, (26, 5)).astype(np.float32)


def dream_weight(t):
    w = 0.0
    for a_, b_ in DREAM_SPANS:
        w = max(w, min(ease((t - a_ + 0.25) / 0.5, "smooth"), 1 - ease((t - b_ + 0.25) / 0.5, "smooth")))
    return w


def dream_fx(img, t, w):
    q = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    glow_ = cv2.GaussianBlur(q, (0, 0), 6) * 0.5 + cv2.GaussianBlur(q, (0, 0), 16) * 0.5
    soft = cv2.GaussianBlur(q, (0, 0), 5)
    # the edges melt: blurred and hazed; the glow (Orton) everywhere, a screen blend so blacks stay deep
    lay = soft * _DM_Q * 0.9 + q * (1 - _DM_Q * 0.9) - q                         # edge-blur delta, quarter res
    lay = lay + _DM_Q * 0.12 * LAVENDER
    # pale bokeh rising slowly (quarter res, additive)
    bk = np.zeros_like(q); Hq, Wq = q.shape[:2]
    for x0, y0, sz, sp, ph in _BOKEH:
        y = (y0 - t * (0.010 + 0.018 * sp)) % 1.0; x = x0 + 0.015 * math.sin(t * 0.7 + ph * 6.28)
        a_ = (0.16 + 0.20 * sz) * (0.6 + 0.4 * math.sin(t * 1.3 + ph * 9.0)) * min(1.0, y * 4, (1 - y) * 4)
        cv2.circle(bk, (int(x * Wq), int(y * Hq)), int(3 + 6 * sz), (float(a_), float(a_ * 0.85), float(a_ * 0.92)), -1, cv2.LINE_AA)
    bk = cv2.GaussianBlur(bk, (0, 0), 1.6)
    # the ring of light on "सपना": light only, no refraction, so it never bends her
    for tw in DREAM_WORDS:
        d = (t - tw) / 1.6
        if 0 <= d <= 1:
            rr = np.sqrt(((np.arange(Wq)[None] - Wq / 2) / (Wq / 2)) ** 2 * 0.56 + ((np.arange(Hq)[:, None] - Hq * 0.45) / (Hq / 2)) ** 2)
            band = np.exp(-((rr - 1.25 * ease(d, "out")) / 0.06) ** 2) * math.sin(math.pi * d) ** 1.2
            bk = bk + band[..., None].astype(np.float32) * 0.22 * LAVENDER
    up = cv2.resize(lay + bk, (W, H), interpolation=cv2.INTER_LINEAR)
    gl = cv2.resize(glow_, (W, H), interpolation=cv2.INTER_LINEAR)
    out = img + up
    out = 1 - (1 - np.clip(out, 0, 1)) * (1 - 0.18 * np.clip(gl, 0, 1))          # Orton glow (v6d: 0.40 washed her face out)
    # a slow shimmer at the edges only
    sx = (3.2 * _DM * np.sin(yy / 58.0 + t * 1.7)).astype(np.float32); sy = (2.2 * _DM * np.sin(xx / 71.0 + t * 1.3)).astype(np.float32)
    out = cv2.remap(out, xx + sx, yy + sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return img * (1 - w) + out * w


def frame(i):
    t = i / FPS
    idx = max(j for j, s in enumerate(SHOTS) if s["start"] <= t + 1e-9) if t >= 0 else 0
    cur = SHOTS[idx]; nxt = SHOTS[idx + 1] if idx + 1 < len(SHOTS) else None
    out = None
    for A, B in ((SHOTS[idx - 1] if idx > 0 else None, cur), (cur, nxt)):
        if A is None or B is None: continue
        kind, d = B["tin"]
        if kind == "cut" or d == 0: continue
        c = B["start"]
        if c - d / 2 <= t < c + d / 2:
            out = transition(kind, A, B, t, (t - (c - d / 2)) / d); break
    if out is None: out = render_shot(cur, t)[0]
    out = clarity(out)
    dw = dream_weight(t)
    if dw > 0.001: out = dream_fx(out, t, dw)
    draw_graphics(out, t, cur)
    out = finish(out, i)
    return np.clip(out, 0, 1)


_COL = {"amber": G.AMBER, "grey": G.GREY, "cyan": G.CYAN}


def _track(name, cur, t):
    """Screen position of a tracked point in the current shot (the cylinders' values, the arc between them)."""
    src = SOURCES.get("sci")
    if src is None or cur["plate"] != "sci": return None
    mv = lerp_move(cur["keys"], t)
    if name == "cyl_a": u, v = src.cyl_a_px
    elif name == "cyl_b": u, v = src.xb, src.sci_level(t)[0]
    else:
        ua, va = _track("cyl_a", cur, t); ub, vb = _track("cyl_b", cur, t); return ((ua + ub) / 2, min(va, vb) - 150)
    uo, vo, _, _ = src.plate.project_plate([u], [v], mv)
    return (uo[0], vo[0] - 95)


_QM = {}


def qmark_glass(g, t, cur):
    """Where the glass is in this frame: the rim's screen point and the glass's width (projected through the plate)."""
    if cur["plate"] != "bed_glass": return None
    src = SOURCES["bed_glass"]; p = src.plate; mv = lerp_move(cur["keys"], t); gl = g["glass"]
    bx, by = gl["body"]; z = p.depth[int(by), int(bx)]
    us, vs, _, _ = p.project_plate([gl["rim"][0], gl["x0"], gl["x1"]], [gl["rim"][1]] * 3, mv, z=[z] * 3)
    return float(us[0]), float(vs[0]), float(us[2] - us[1])


def qmark(out, g, t, cur=None):
    """rev2: the golden 3D question mark (Blender frames, film/plates/qmark): spins in at t0, lands with a glint, holds,
    then rises a little and dissolves into light before "दिमाग"."""
    i = int(round((t - g["t0"]) * FPS)); n = len(list((PLATES / "qmark").glob("q*.png")))
    if n == 0: return
    i = min(max(i, 0), n - 1)
    if i not in _QM:
        q = cv2.imread(str(PLATES / "qmark" / f"q{i:03d}.png"), cv2.IMREAD_UNCHANGED).astype(np.float32)
        q /= 65535.0 if q.max() > 255 else 255.0; _QM[i] = q
    q = _QM[i]; rgb, a = q[..., :3], q[..., 3:]
    hold = max(0.0, t - (g["t0"] + n / FPS))                     # past the rendered frames: hold the last, with a slow drift
    ex = ease((t - (g["t1"] - 0.42)) / 0.42, "in")              # exit: rises, grows a touch, softens into light
    sc_ = g["scale"] * (1 + 0.06 * ex + 0.01 * hold)
    anchor = qmark_glass(g, t, cur) if ("glass" in g and cur is not None) else None
    if "glass" in g and anchor is None: return
    if anchor is not None:                                        # stands on the rim, as wide as half the glass
        sc_ = anchor[2] * g["glass"]["frac"] / 260.0 * (1 + 0.06 * ex)
    rack = ease((t - 1.12) / 0.42, "inout") if anchor is not None else 0.0   # goes soft with the glass
    if sc_ != 1.0: rgb = cv2.resize(rgb, None, fx=sc_, fy=sc_, interpolation=cv2.INTER_LINEAR); a = cv2.resize(a, None, fx=sc_, fy=sc_, interpolation=cv2.INTER_LINEAR)[..., None]
    if ex > 0 or rack > 0.01:
        sg = 9 * ex + 7.5 * rack; rgb = cv2.GaussianBlur(rgb, (0, 0), sg); a = cv2.GaussianBlur(a, (0, 0), sg)[..., None]
    op = (1 - ex) * min(1.0, (t - g["t0"]) / 0.12)
    h_, w_ = a.shape[:2]; cx, cy = g["pos"][0], g["pos"][1] - 40 * ex - 6 * hold
    if anchor is not None: cx, cy = anchor[0], anchor[1] - 170 * sc_ - 30 * ex     # the glyph's foot on the rim
    x0, y0 = int(cx - w_ / 2), int(cy - h_ / 2); x1, y1 = x0 + w_, y0 + h_
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    if X0 >= X1 or Y0 >= Y1: return
    rs, as_ = rgb[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0], a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] * op
    reg = out[Y0:Y1, X0:X1]
    sh = cv2.GaussianBlur(as_, (0, 0), 22)[..., None] if as_.ndim == 3 else cv2.GaussianBlur(as_, (0, 0), 22)[..., None]
    reg *= 1 - np.clip(sh * 0.55, 0, 0.6)                       # a soft shadow so it sits in the image
    reg[:] = reg * (1 - as_) + rs * as_
    gl = cv2.GaussianBlur(as_, (0, 0), 30); gl = gl[..., None] if gl.ndim == 2 else gl
    land = math.exp(-((t - g["land"]) / 0.12) ** 2)             # the glint on landing
    reg += gl * np.array([0.10, 0.30, 0.55], np.float32) * (0.10 + 0.55 * land + 0.5 * ex)


def draw_graphics(out, t, cur):
    for g in GRAPHICS:
        k = g["kind"]; t0 = g["parts"][0][2] if "parts" in g else g["t0"]
        if t < t0 or t > g["t1"]: continue
        if k == "qmark": qmark(out, g, t, cur); continue
        if k == "text":
            pos = g["pos"]
            if isinstance(pos, str) or (isinstance(pos, tuple) and isinstance(pos[0], str)):
                name, dy = (pos, 0) if isinstance(pos, str) else pos
                p_ = _track(name, cur, t)
                if p_ is None: continue
                pos = (float(np.clip(p_[0], 235, 845)), p_[1] + dy)   # v3: tracked labels stay inside the safe area
            text, parts = g["text"], g["parts"]
            if "count" in g and "sci" in SOURCES:          # the figure counts up with the column: label = height shown
                e = SOURCES["sci"].sci_level(t)[1]
                if e < 1: text = f"{g['count'][0] + (g['count'][1] - g['count'][0]) * e:.1f}%"; parts = [(0, len(text), parts[0][2])]
            G.draw_text(out, text, g["style"], pos, parts, t, g["t1"], color=_COL.get(g.get("color")))
        elif k == "rule": G.rule(out, g["cx"], g["y"], g["half"], g["t0"], g["t1"], t, col=_COL.get(g.get("col"), G.GREY))
        elif k == "dots": G.dots_row(out, g["cx"], g["y"], g["times"], g["t0"], g["t1"], t)
        elif k == "brackets": G.brackets(out, *g["rect"], g["t0"], g["t1"], t)
        elif k == "chevron": G.chevron(out, g["cx"], g["y"], g["t0"], g["t1"], t)
        elif k == "arc":
            a_, b_ = _track("cyl_a", cur, t), _track("cyl_b", cur, t)
            if a_ and b_: G.arc(out, a_[0] + 40, a_[1] - 120, b_[0] - 40, b_[1] - 130, g["t0"], g["t1"], t)
        elif k == "callout3d" and cur["plate"] == "b3d" and g["t0"] - 0.05 <= t < g["t1"] + 0.05:
            B = b3d(); cam = B.camera(b3d_cam(cur, t)); u_, v_, _ = B.project(cam, [g["P"]])
            G.callout(out, float(u_[0]), float(v_[0]), g["lx"], g["ly"], g["text"], g.get("sub"), g["t0"], g["t1"], t, note=g.get("note"))
        elif k == "callout" and cur["plate"] == g["plate"]:
            src = SOURCES[cur["plate"]]; mv = lerp_move(cur["keys"], t)
            uo, vo, _, _ = src.plate.project_world(g["P"], mv)
            G.callout(out, uo[0], vo[0], g["lx"], g["ly"], g["text"], g.get("sub"), g["t0"], g["t1"], t, note=g.get("note"))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--frames", default=None); ap.add_argument("--png", default=None)
    ap.add_argument("--out", default=str(BUILD / "picture.mp4"))
    a = ap.parse_args()
    n = int(round(DURATION * FPS))
    if a.frames:
        s, e, st = (list(map(int, a.frames.split(":"))) + [1])[:3]; idx = range(s, min(e, n), st)
    else: idx = range(n)
    BUILD.mkdir(parents=True, exist_ok=True)
    if a.png:
        Path(a.png).mkdir(parents=True, exist_ok=True)
        for i in idx:
            cv2.imwrite(f"{a.png}/f{i:05d}.jpg", (frame(i) * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92]); print("frame", i, flush=True)
        return
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
    for i in idx:
        f8 = (frame(i) * 255 + np.random.default_rng(i + 7).uniform(0, 1, (H, W, 1))).astype(np.uint8)
        ff.stdin.write(f8.tobytes())
        if i % 30 == 0: print(f"frame {i}/{n}", flush=True)
    ff.stdin.close(); ff.wait(); print("WROTE", a.out)


if __name__ == "__main__":
    main()
