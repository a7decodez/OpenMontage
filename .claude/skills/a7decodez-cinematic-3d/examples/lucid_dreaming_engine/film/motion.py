"""2.5D camera moves through rendered plates.

Each plate is a Cycles still (rendered 20% larger than the 1080x1920 frame), its planar camera depth (EXR) and the
camera's intrinsics. A virtual camera can dolly (tz), truck/pedestal (tx, ty), zoom (k) and pan a little (pa, pb);
every output pixel is traced back into the plate through the depth map (a few fixed-point iterations), so near
things move faster than far things, the way a real camera move looks. Moves stay in front of the render camera
(tz >= 0), so nothing hidden behind an object is ever revealed.
"""
import json, math
from pathlib import Path
import numpy as np, cv2, OpenEXR

W, H = 1080, 1920
import os
PLATES = Path(os.environ.get("PLATES_DIR", Path(__file__).resolve().parent / "plates"))
PROXY = Path(__file__).resolve().parent / "plates_proxy"     # quick low-sample plates for review previews only


V3HAIR = Path(__file__).resolve().parent / "plates_v3"   # v3: the character re-rendered with strand hair (review quality)


def plate_path(name, suffix):
    """The v3 strand-hair plate if there is one, else a final plate if it exists, else its review proxy."""
    v = V3HAIR / f"{name}{suffix}"
    if v.exists() and (V3HAIR / f"{name}.png").exists(): return v
    p = PLATES / f"{name}{suffix}"
    return p if p.exists() or not (PROXY / f"{name}{suffix}").exists() else PROXY / f"{name}{suffix}"


def ease(x, kind="inout"):
    x = min(1.0, max(0.0, x))
    if kind == "in": return x * x * x
    if kind == "out": return 1 - (1 - x) ** 3
    if kind == "lin": return x
    return x * x * (3 - 2 * x) if kind == "smooth" else (4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2)


class Plate:
    cache = {}

    @classmethod
    def get(cls, name):
        if name not in cls.cache: cls.cache[name] = cls(name)
        return cls.cache[name]

    def __init__(self, name):
        self.name = name
        im = cv2.imread(str(plate_path(name, ".png")), cv2.IMREAD_UNCHANGED)
        self.proxy = plate_path(name, ".png").parent == PROXY
        sc_ = 65535.0 if im.dtype == np.uint16 else 255.0
        self.img = (im[..., :3].astype(np.float32) / sc_)   # BGR, display-referred
        self.alpha = (im[..., 3].astype(np.float32) / sc_) if im.ndim == 3 and im.shape[2] == 4 else None   # layers rendered on a transparent film
        d = list(OpenEXR.File(str(plate_path(name, "_depth.exr"))).channels().values())[0].pixels.astype(np.float32)
        d = np.where(np.isfinite(d) & (d < 1e5), d, 400.0)
        if im.shape[1] < 1200:   # a proxy rendered small: bring it to plate size so every move frames the same
            sz = (1296, int(round(1296 * im.shape[0] / im.shape[1])))
            self.img = cv2.resize(self.img, sz, interpolation=cv2.INTER_CUBIC)
            if self.alpha is not None: self.alpha = cv2.resize(self.alpha, sz, interpolation=cv2.INTER_LINEAR)
            d = cv2.resize(d, sz, interpolation=cv2.INTER_NEAREST)
        self.depth = np.clip(d, 0.02, 400.0)
        self.dmin = cv2.erode(self.depth, np.ones((5, 5), np.uint8))      # favour the nearer surface at edges
        c = json.load(open(plate_path(name, "_cam.json")))
        self.Hp, self.Wp = self.img.shape[:2]
        self.f = c["lens"] / c["sensor"] * max(self.Wp, self.Hp)
        self.kfix = 1296.0 / self.Wp if self.Wp == 1440 else 1.0     # v6d: 1440 px plates keep the framing tuned on 1296 px plates
        self.cx = self.Wp / 2 - c["shift"][0] * max(self.Wp, self.Hp); self.cy = self.Hp / 2 + c["shift"][1] * max(self.Wp, self.Hp)
        self.M = np.array(c["matrix"], np.float64); self.Minv = np.linalg.inv(self.M)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        self.ox = xx - W / 2; self.oy = yy - H / 2

    # ---- output pixel -> plate pixel, through the depth ----
    def maps(self, mv):
        k = mv.get("k", 1.0) * self.kfix; tz = mv.get("tz", 0.0); tx = mv.get("tx", 0.0); ty = mv.get("ty", 0.0)
        ox, oy = self.ox, self.oy
        r = math.radians(mv.get("roll", 0.0))
        if r: c_, s_ = math.cos(r), math.sin(r); ox, oy = ox * c_ + oy * s_, -ox * s_ + oy * c_     # v4b: camera roll
        a1 = ox / (self.f * k) + mv.get("pa", 0.0); b1 = oy / (self.f * k) + mv.get("pb", 0.0)
        mx = (self.cx + a1 * self.f).astype(np.float32); my = (self.cy + b1 * self.f).astype(np.float32)
        if tz == 0 and tx == 0 and ty == 0: return mx, my
        for _ in range(4):
            z = cv2.remap(self.dmin, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            zz = np.maximum(z - tz, 0.02)
            mx = (self.cx + (a1 * zz + tx) / z * self.f).astype(np.float32)
            my = (self.cy + (b1 * zz + ty) / z * self.f).astype(np.float32)
        return mx, my

    def warp(self, img, mv):
        mx, my = self.maps(mv)
        return cv2.remap(img, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT), mx, my

    # ---- world / plate point -> output pixel under a move ----
    def project_world(self, P, mv):
        P = np.atleast_2d(np.asarray(P, np.float64)); loc = (self.Minv @ np.c_[P, np.ones(len(P))].T).T
        z = -loc[:, 2]; a = loc[:, 0] / z; b = -loc[:, 1] / z
        return self._forward(a, b, z, mv)

    def project_plate(self, u, v, mv, z=None):
        u = np.atleast_1d(np.asarray(u, np.float64)); v = np.atleast_1d(np.asarray(v, np.float64))
        if z is None: z = self.depth[np.clip(v.astype(int), 0, self.Hp - 1), np.clip(u.astype(int), 0, self.Wp - 1)]
        return self._forward((u - self.cx) / self.f, (v - self.cy) / self.f, np.asarray(z, np.float64), mv)

    def _forward(self, a, b, z, mv):
        k = mv.get("k", 1.0) * self.kfix; tz = mv.get("tz", 0.0)
        zz = np.maximum(z - tz, 1e-3)
        a1 = (a * z - mv.get("tx", 0.0)) / zz; b1 = (b * z - mv.get("ty", 0.0)) / zz
        du = (a1 - mv.get("pa", 0.0)) * self.f * k; dv = (b1 - mv.get("pb", 0.0)) * self.f * k
        r = math.radians(mv.get("roll", 0.0))
        if r: c_, s_ = math.cos(r), math.sin(r); du, dv = du * c_ - dv * s_, du * s_ + dv * c_
        return W / 2 + du, H / 2 + dv, zz, z

    def visible(self, P, margin=0.03):
        """Is a world point in front of whatever the plate shows at its pixel (for occluding overlays)?"""
        P = np.atleast_2d(np.asarray(P, np.float64)); loc = (self.Minv @ np.c_[P, np.ones(len(P))].T).T
        z = -loc[:, 2]; u = self.cx + loc[:, 0] / z * self.f; v = self.cy - loc[:, 1] / z * self.f
        ui = np.clip(u.astype(int), 0, self.Wp - 1); vi = np.clip(v.astype(int), 0, self.Hp - 1)
        return z < self.depth[vi, ui] + margin


def lerp_move(keys, t):
    """keys: [(time, {move}), ...] with optional 'ease' in the later key. Returns the move at time t, with the v3
    floating camera added: a slow, continuous drift (pan, tilt, breathing zoom) so no frame ever holds still. It is a
    function of time only, so every tracked graphic sees the same camera."""
    m = _lerp_move(keys, t)
    m["pa"] = m.get("pa", 0.0) + 0.0055 * math.sin(2 * math.pi * t / 6.7 + 0.6) + 0.0025 * math.sin(2 * math.pi * t / 2.9 + 1.9)
    m["pb"] = m.get("pb", 0.0) + 0.0045 * math.sin(2 * math.pi * t / 8.3 + 2.2) + 0.0018 * math.sin(2 * math.pi * t / 3.7)
    m["k"] = m.get("k", 1.0) * (1 + 0.012 * math.sin(2 * math.pi * t / 5.3 + 0.3)) * punch(t)
    return m


# v4b: a quick, soft push on the words that carry the story (measured onsets), the way an editor punches in on a beat
PUNCHES = [(10.242, 0.035), (18.372, 0.045), (19.622, 0.040), (25.383, 0.030), (28.262, 0.040), (30.453, 0.050),
           (33.10, 0.030), (39.403, 0.035), (43.863, 0.030), (50.843, 0.040), (56.693, 0.035), (57.543, 0.030)]


def punch(t):
    f = 1.0
    for t0, a in PUNCHES:
        d = t - t0 + 0.06
        if 0 < d < 1.6: f *= 1 + a * min(1.0, d / 0.16) ** 2 * math.exp(-max(0.0, d - 0.16) / 0.55)
    return f


def _lerp_move(keys, t):
    if t <= keys[0][0]: return {k: v for k, v in keys[0][1].items() if k != "ease"}
    for (t0, m0), (t1, m1) in zip(keys, keys[1:]):
        if t <= t1:
            e = ease((t - t0) / max(t1 - t0, 1e-6), m1.get("ease", "inout"))
            out = {}
            for kname in set(m0) | set(m1):
                if kname == "ease": continue
                v0 = m0.get(kname, 1.0 if kname == "k" else 0.0); v1 = m1.get(kname, 1.0 if kname == "k" else 0.0)
                out[kname] = v0 + (v1 - v0) * e
            return out
    return {k: v for k, v in keys[-1][1].items() if k != "ease"}
