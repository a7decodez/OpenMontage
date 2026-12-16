"""True 3D brain shots for the film, rendered in numpy from the anatomical mesh (blender/scripts/lib_brain.py, exported by
export_brain_mesh.py). The surface is resampled into ~3M points, so any camera (orbits, push-ins, reveals) renders in about
a second a frame, where Cycles needs half an hour per still.

What it shows is a simplified anatomical model: the two hemispheres with displaced gyri, cerebellum and brain stem; the
lobes (frontal, parietal, temporal, occipital) divided by the central and lateral sulci (after Gray's Anatomy, lateral
view); the prefrontal cortex, the frontal lobe ahead of the motor and premotor strips, lit on both hemispheres.
World axes: x lateral (left -), y forward, z up; brain length about 1.
"""
import math, numpy as np, cv2
from pathlib import Path

HERE = Path(__file__).resolve().parent
W, H = 1080, 1920
HW, HL, HH, GAP = 0.205, 0.50, 0.33, 0.012


def _ease(x, kind="inout"):
    x = min(1.0, max(0.0, x))
    if kind == "lin": return x
    if kind == "in": return x * x * x
    if kind == "out": return 1 - (1 - x) ** 3
    return x * x * (3 - 2 * x) if kind == "smooth" else (4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2)


_DEF = dict(fov=34.0, tz=-0.02, sy=0.0, sx=0.0, tx=0.0, ty=0.0, roll=0.0, xray=0.0, sulci=0.0, xray_gain=1.0, lobes=0.0,
            frontal=0.0, pfc=0.0, scan=0.0, scan_y=0.0, glow=1.0, hud=0.0)


def lerp_keys(keys, t):
    """keys: [(t, dict, ease)] -> dict at t; each segment uses the ease of its end key."""
    if t <= keys[0][0]: return dict(keys[0][1])
    for (ta, a), (tb, b) in zip(keys, keys[1:]):
        if t <= tb:
            e = _ease((t - ta) / max(tb - ta, 1e-6), b.get("ease", "inout"))
            # v6g: a value one key leaves out eases to the renderer's default (it used to snap there at the next key: a jump)
            out = {}
            for k in (set(a) | set(b)) - {"ease"}:
                va = a.get(k, _DEF.get(k, b.get(k))); vb = b.get(k, _DEF.get(k, a.get(k)))
                out[k] = va + (vb - va) * e
            return out
    return dict(keys[-1][1])


def _norm(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


class Brain3D:
    def __init__(self, n=3_200_000, seed=3):
        d = np.load(HERE / "v3" / "brain_mesh.npz")
        V, B, F = d["V"].astype(np.float32), d["B"].astype(np.float32), d["F"]
        part = d["part"].astype(np.int8)
        # vertex normals of the displaced surface
        fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        vn = np.zeros_like(V)
        for k in range(3): np.add.at(vn, F[:, k], fn)
        vn = _norm(vn)
        bn = np.zeros_like(B); fb = np.cross(B[F[:, 1]] - B[F[:, 0]], B[F[:, 2]] - B[F[:, 0]])
        for k in range(3): np.add.at(bn, F[:, k], fb)
        bn = _norm(bn)
        cav = ((V - B) * bn).sum(1); cav = np.clip((cav - cav.min()) / (np.ptp(cav) + 1e-9), 0, 1)
        # lobes, from the undisplaced hemisphere surface in the unit shape (same frame as lib_brain._landmarks)
        y = B[:, 1] / HL * 0.5; z = (B[:, 2] - 0.02) / HH * 0.33
        yc = -0.04 + (0.37 - z) * (0.12 / 0.35)                     # central sulcus
        zl = -0.10 + (y - 0.24) * (0.14 / -0.44)                   # lateral sulcus
        lobe = np.full(len(V), 4, np.int8)                         # 4 = cerebellum / stem
        hemi = part <= 1
        lobe[hemi] = 1                                             # parietal
        lobe[hemi & (y > yc) & (z > zl)] = 0                       # frontal
        lobe[hemi & (z <= zl) & (y > -0.30)] = 2                   # temporal
        lobe[hemi & (y <= -0.30) & ~((z <= zl) & (y > -0.30))] = 3  # occipital
        # area-weighted surface samples
        rng = np.random.default_rng(seed)
        area = np.linalg.norm(fn, axis=1) * 0.5
        cnt = np.floor(area / area.sum() * n + rng.random(len(F))).astype(np.int64)
        fi = np.repeat(np.arange(len(F)), cnt)
        r1 = np.sqrt(rng.random(len(fi))).astype(np.float32); r2 = rng.random(len(fi)).astype(np.float32)
        w0, w1, w2 = 1 - r1, r1 * (1 - r2), r1 * r2
        a, b, c = F[fi, 0], F[fi, 1], F[fi, 2]
        bary = lambda X: X[a] * w0[:, None] + X[b] * w1[:, None] + X[c] * w2[:, None] if X.ndim == 2 else X[a] * w0 + X[b] * w1 + X[c] * w2
        self.P = bary(B).astype(np.float32); self.N = _norm(bary(bn)).astype(np.float32)   # the smooth shape; folds come from _gyri
        self.cav = bary(cav).astype(np.float32); self.lm = bary(d["lm"]).astype(np.float32); self.pfc = bary(d["pfc"]).astype(np.float32)
        self.lobe = lobe[a]; self.part = part[a]
        self._gyri(rng)
        self.yu = (self.P[:, 1] / 0.5).astype(np.float32)           # -1 back .. 1 front
        m = rng.random((900, 3)).astype(np.float32)
        self.motes = (m - 0.5) * np.array([4.0, 4.0, 3.0], np.float32); self.mote_b = rng.random(900).astype(np.float32)
        self.gx, self.gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))

    def _gyri(self, rng):
        """Cortical folds: level sets of a domain-warped smooth field meander like gyri; sulci are the narrow grooves
        between them. Shading uses the analytic gradient of that height field (bump mapping), so folds catch the light."""
        P = self.P.astype(np.float64)
        def field(n, kmin, kmax, seed):
            r = np.random.default_rng(seed); k = r.normal(size=(n, 3)); k /= np.linalg.norm(k, axis=1, keepdims=True)
            k *= r.uniform(kmin, kmax, (n, 1)); ph = r.uniform(0, 2 * np.pi, n); return k, ph
        kw, pw = field(9, 18.0, 26.0, 21)
        warp = np.stack([np.sin(P @ kw[i::3].T + pw[i::3]).sum(1) for i in range(3)], 1) * 0.010
        Q = P + warp
        km, pm = field(64, 112.0, 128.0, 5)
        ph = Q @ km.T + pm
        m = np.sin(ph).sum(1) / math.sqrt(len(pm) / 2); gm = (np.cos(ph) @ km) / math.sqrt(len(pm) / 2)
        # band-limited noise thresholded: a labyrinth of rounded gyri with narrow sulci between them
        wd = 0.50; g = np.exp(-(m / wd) ** 2)                          # sulci: the zero lines of the field, narrow grooves
        bulge = np.tanh(np.abs(m) / 0.9)                                  # gyri: rounded crowns between them
        h = (1 - g) * (0.35 + 0.65 * bulge)
        grad = ((2 * m / wd ** 2 * g) * (0.35 + 0.65 * bulge) + (1 - g) * 0.65 * np.sign(m) / 0.9 * (1 - bulge ** 2))[:, None] * gm
        cb = self.part >= 2                                             # cerebellum: finer parallel folia
        if cb.any():
            fol = np.sin(P[cb, 2] * 120 + 0.6 * np.sin(P[cb, 0] * 9)); h[cb] = 1 - 0.45 * ((1 - fol) / 2) ** 2
            g2 = np.zeros((cb.sum(), 3)); g2[:, 2] = (1 - fol) * np.cos(P[cb, 2] * 120) * 120 * 0.5; grad[cb] = g2
        stem = self.part == 4; h[stem] = 1; grad[stem] = 0
        n = self.N.astype(np.float64)
        gt = grad - (grad * n).sum(1, keepdims=True) * n
        self.N = _norm(n - 0.0034 * gt).astype(np.float32)
        self.cav = np.clip(0.12 + 0.88 * h, 0, 1).astype(np.float32)

    # ---- camera
    @staticmethod
    def camera(c):
        az, el = math.radians(c["az"]), math.radians(c["el"])
        tgt = np.array([c.get("tx", 0.0), c.get("ty", 0.0), c.get("tz", -0.02)], np.float32)
        pos = tgt + c["dist"] * np.array([math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), math.sin(el)], np.float32)
        fwd = _norm(tgt - pos); right = _norm(np.cross(fwd, np.array([0, 0, 1], np.float32))); up = np.cross(right, fwd)
        roll = math.radians(c.get("roll", 0.0))
        if roll: right, up = right * math.cos(roll) + up * math.sin(roll), up * math.cos(roll) - right * math.sin(roll)
        f = (W / 2) / math.tan(math.radians(c.get("fov", 34.0)) / 2)
        return dict(pos=pos, fwd=fwd, right=right, up=up, f=f, cx=W / 2 + c.get("sx", 0.0), cy=H / 2 + c.get("sy", 0.0))

    @staticmethod
    def project(cam, P):
        q = np.atleast_2d(np.asarray(P, np.float32)) - cam["pos"]
        z = q @ cam["fwd"]; x = q @ cam["right"]; y = q @ cam["up"]
        zz = np.maximum(z, 1e-3)
        return cam["cx"] + cam["f"] * x / zz, cam["cy"] - cam["f"] * y / zz, z

    # ---- frame
    def render(self, c, st, t=0.0):
        """c: camera dict; st: state (xray, lobes, frontal, pfc, sulci, scan, scan_y, hud, glow). Returns RGB 0..1, depth."""
        cam = self.camera(c)
        u, v, z = self.project(cam, self.P)
        to_cam = _norm(cam["pos"] - self.P)
        ndv = (self.N * to_cam).sum(1)
        ok = (z > 0.05) & (u >= 0) & (u < W - 0.5) & (v >= 0) & (v < H - 0.5)
        xi = (u + 0.5).astype(np.int32); yi = (v + 0.5).astype(np.int32)
        img = self._background(cam, st)
        depth = np.full((H, W), 1e4, np.float32)
        xr = st.get("xray", 0.0)
        if xr < 0.999:
            sel = np.nonzero(ok & (ndv > -0.15))[0]
            # visibility at quarter resolution first, so a gap between front samples never shows the surface behind
            qp = (yi[sel] >> 2) * (W // 4 + 1) + (xi[sel] >> 2)
            zmin = np.full((H // 4 + 1) * (W // 4 + 1), 1e9, np.float32); np.minimum.at(zmin, qp, z[sel])
            zq = zmin.reshape(H // 4 + 1, W // 4 + 1); zq = cv2.erode(zq, np.ones((3, 3), np.uint8)).ravel()
            sel = sel[z[sel] < zq[qp] + 0.03]
            pix = yi[sel] * W + xi[sel]
            o = np.lexsort((z[sel], pix)); ps = pix[o]
            first = np.ones(len(ps), bool); first[1:] = ps[1:] != ps[:-1]      # the nearest sample of each pixel
            idx = np.full(H * W, -1, np.int64); idx[ps[first]] = sel[o[first]]
            got = idx >= 0; vis = idx[got]
            col = self._shade(vis, to_cam[vis], ndv[vis], st)
            buf = np.zeros((H * W, 3), np.float32); buf[got] = col
            m = got.astype(np.float32).reshape(H, W); buf = buf.reshape(H, W, 3)
            dz = np.full(H * W, 0, np.float32); dz[got] = z[vis]; dz = dz.reshape(H, W)
            # close the pin holes between samples (normalised 3x3 average where the surface continues)
            for ks in (3, 5):
                mb = cv2.blur(m, (ks, ks)); fill = (m == 0) & (mb > (0.30 if ks == 3 else 0.40))
                bb = cv2.blur(buf * m[..., None], (ks, ks)) / np.maximum(mb, 1e-6)[..., None]
                db = cv2.blur(dz * m, (ks, ks)) / np.maximum(mb, 1e-6)
                buf[fill] = bb[fill]; dz[fill] = db[fill]; m = np.maximum(m, fill.astype(np.float32))
            closed = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
            holes = (closed > 0.5) & (m == 0)
            if holes.any():
                mb = cv2.blur(m, (9, 9)); bb = cv2.blur(buf * m[..., None], (9, 9)) / np.maximum(mb, 1e-6)[..., None]
                db = cv2.blur(dz * m, (9, 9)) / np.maximum(mb, 1e-6)
                buf[holes] = bb[holes]; dz[holes] = db[holes]; m = np.maximum(m, holes.astype(np.float32))
            # v5: ambient occlusion from the depth buffer: folds and the gaps between lobes fall into soft shadow
            dzf = np.where(m > 0, dz, 0); mw = cv2.GaussianBlur(m, (0, 0), 9) + 1e-6
            near = cv2.GaussianBlur(dzf, (0, 0), 9) / mw
            ao = np.clip(1 - np.clip(dz - near, 0, None) * (cam["f"] / max(float(np.median(dz[m > 0])) if (m > 0).any() else 1.0, 0.1)) * 0.004, 0.55, 1.0)
            buf = buf * ao[..., None]
            m = cv2.GaussianBlur(m, (0, 0), 0.7); buf = cv2.GaussianBlur(buf, (0, 0), 0.55)
            a = (m * (1 - xr))[..., None]
            img = img * (1 - a) + buf / np.maximum(m, 1e-3)[..., None] * a
            depth = np.where(m > 0.5, dz, depth)
        if xr > 0.001:                                             # x-ray: the whole surface, additive, brighter at grazing angles
            sel = np.nonzero(ok)[0][::2]
            wgt = (0.05 + 0.95 * (1 - np.abs(ndv[sel])) ** 2.5) * (0.6 + 0.4 * self.cav[sel])
            acc = np.bincount(yi[sel] * W + xi[sel], weights=wgt, minlength=H * W).reshape(H, W).astype(np.float32)
            dens = (cam["f"] / max(float(np.median(z[sel])), 0.1)) ** 2 * 1e-6
            acc = cv2.GaussianBlur(acc, (0, 0), 1.1) * (0.045 / max(dens, 1e-6))
            lmv = np.bincount(yi[sel] * W + xi[sel], weights=self.lm[sel] * (ndv[sel] > 0), minlength=H * W).reshape(H, W).astype(np.float32)
            lmv = cv2.GaussianBlur(lmv, (0, 0), 1.0) * (0.03 / max(dens, 1e-6))
            glass = acc[..., None] * np.array([0.42, 0.55, 1.0], np.float32) + lmv[..., None] * np.array([0.6, 0.85, 1.0], np.float32) * st.get("sulci", 0.0)
            img = img + glass * xr * st.get("xray_gain", 1.0)
            if xr >= 0.999: depth[acc > 0.05] = float(np.median(z[sel]))
        img = self._overlays(img, cam, st, t)
        return np.clip(img, 0, 4), depth, cam

    def _shade(self, s, vdir, ndv, st):
        n = self.N[s]; c0 = np.clip(self.cav[s], 0, 1); cav = c0 * c0 * (3 - 2 * c0)            # v5: soft, rounded folds
        # v5: tissue, not plastic: ivory-rose gyri, warm shadowed sulci (the scene's cool light keeps it in the palette)
        gyrus = np.array([0.80, 0.71, 0.70], np.float32); sulcus = np.array([0.30, 0.19, 0.24], np.float32)
        alb = sulcus + (gyrus - sulcus) * cav[:, None]
        cb = self.part[s] >= 2
        alb[cb] *= np.array([0.86, 0.84, 0.92], np.float32)
        lobes = st.get("lobes", 0.0); lob = self.lobe[s]
        if lobes > 0:
            pal = np.array([[0.36, 0.66, 1.0], [0.62, 0.50, 0.98], [0.30, 0.82, 0.78], [0.44, 0.44, 0.96], [0.66, 0.63, 0.74]], np.float32)
            tint = pal[lob] * (0.35 + 0.65 * cav[:, None])
            alb = alb + (tint - alb) * (0.48 * lobes) * (lob < 4)[:, None]
        fr = st.get("frontal", 0.0)
        if fr > 0:     # the frontal lobe alone, others recede
            k = (lob == 0).astype(np.float32)[:, None]
            alb = alb * (1 - 0.45 * fr * (1 - k)) + (np.array([0.40, 0.68, 1.0], np.float32) * (0.4 + 0.6 * cav[:, None]) - alb) * 0.55 * fr * k
        L1 = _norm(np.array(st.get("key", (-0.55, 0.55, 0.75)), np.float32)); L2 = _norm(np.array((0.6, -0.7, 0.35), np.float32))
        d1 = np.clip((n @ L1) * 0.8 + 0.2, 0, 1); d2 = np.clip(n @ L2, 0, 1)
        hv = _norm(vdir + L1); spec = np.clip((n * hv).sum(1), 0, 1) ** 36 * cav
        fres = np.clip(1 - ndv, 0, 1) ** 3
        amb = np.array([0.10, 0.10, 0.20], np.float32)
        col = alb * (amb + d1[:, None] * np.array([1.0, 0.97, 0.94], np.float32) * 1.05 + d2[:, None] * np.array([0.25, 0.40, 0.75], np.float32) * 0.55)
        spec2 = np.clip((n * hv).sum(1), 0, 1) ** 90 * cav                          # a thin wet sheen on the crowns
        col += spec[:, None] * np.array([0.9, 0.92, 1.0], np.float32) * 0.22 + spec2[:, None] * np.array([0.95, 0.97, 1.0], np.float32) * 0.45
        back = np.clip(-(n @ L1) * 0.5 + 0.5, 0, 1) * fres                            # light through the thin edges (subsurface)
        col += back[:, None] * np.array([0.85, 0.42, 0.40], np.float32) * 0.22
        col += fres[:, None] * np.array([0.35, 0.60, 1.0], np.float32) * 0.40
        pf = st.get("pfc", 0.0)
        if pf > 0:
            p = self.pfc[s] * (lob == 0)
            warm = np.array([1.0, 0.56, 0.20], np.float32)
            col = col * (1 - 0.35 * pf * p[:, None]) + warm * (p * pf * (0.55 + 0.45 * cav))[:, None] * 0.95
        sl = st.get("sulci", 0.0)
        if sl > 0: col += (np.clip(self.lm[s] * 1.6 - 0.6, 0, 1) * sl)[:, None] * np.array([0.75, 0.92, 1.0], np.float32) * 0.75
        sc = st.get("scan", 0.0)
        if sc > 0:     # a scan plane passing front to back (imaging metaphor): a thin cyan band where it cuts the surface
            band = np.exp(-((self.yu[s] - st.get("scan_y", 0.0)) / 0.035) ** 2)
            col += (band * sc)[:, None] * np.array([0.45, 0.85, 1.0], np.float32) * 1.4
        return col.astype(np.float32)

    def _background(self, cam, st):
        g = (self.gy / H)[..., None]
        top = np.array([0.012, 0.016, 0.042], np.float32); bot = np.array([0.030, 0.034, 0.080], np.float32)
        img = top + (bot - top) * g
        u, v, _ = self.project(cam, [(0, 0, -0.02)])
        r2 = ((self.gx - u[0]) ** 2 + (self.gy - v[0]) ** 2) / (520.0 ** 2)
        img = img + np.exp(-r2)[..., None] * np.array([0.07, 0.07, 0.17], np.float32) * st.get("glow", 1.0)
        return img.astype(np.float32)

    def _overlays(self, img, cam, st, t):
        add = np.zeros_like(img)
        # motes: real 3D dust around the brain, drifting, so the camera's movement reads as parallax
        P = self.motes + np.array([0.0, 0.0, 0.02 * t], np.float32)
        P[:, 2] = (P[:, 2] + 1.5) % 3.0 - 1.5
        u, v, z = self.project(cam, P)
        for k in np.nonzero((z > 0.15) & (u > -20) & (u < W + 20) & (v > -20) & (v < H + 20))[0]:
            rr = max(1.0, min(14.0, 2.2 * cam["f"] / 900 / float(z[k]) * 2)); a = float(0.10 + 0.25 * self.mote_b[k])
            a *= min(1.0, 1.2 / (rr * 0.5 + 0.4))
            cv2.circle(add, (int(u[k]), int(v[k])), int(rr), (0.75 * a, 0.80 * a, 1.0 * a), -1, cv2.LINE_AA)
        add = cv2.GaussianBlur(add, (0, 0), 1.6)
        hud = st.get("hud", 0.0)
        if hud > 0:    # orbit ring with degree ticks under the brain (where the camera is in its orbit)
            ang = np.radians(np.arange(0, 361, 2, dtype=np.float32)); R = 0.80
            ring = np.stack([R * np.cos(ang), R * np.sin(ang), np.full_like(ang, -0.62)], 1)
            u, v, z = self.project(cam, ring); pts = np.stack([u, v], 1)
            layer = np.zeros_like(img)
            cv2.polylines(layer, [np.int32(pts * 4)], False, (0.30, 0.55, 0.85), 2, cv2.LINE_AA, shift=2)
            for a_ in range(0, 360, 10):
                aa = math.radians(a_); L = 0.05 if a_ % 30 == 0 else 0.025
                p0 = (R * math.cos(aa), R * math.sin(aa), -0.62); p1 = ((R + L) * math.cos(aa), (R + L) * math.sin(aa), -0.62)
                uu, vv, _ = self.project(cam, [p0, p1])
                cv2.line(layer, (int(uu[0] * 4), int(vv[0] * 4)), (int(uu[1] * 4), int(vv[1] * 4)), (0.30, 0.55, 0.85), 2, cv2.LINE_AA, shift=2)
            add += layer * 0.45 * hud
        return img + add
