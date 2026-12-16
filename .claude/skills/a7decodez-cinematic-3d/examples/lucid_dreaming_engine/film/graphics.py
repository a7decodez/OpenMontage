"""Motion graphics for the film: one design language for every keyword, label and annotation.

Design rules (film/MOTION_GRAPHICS.md):
  type    Inter Display SemiBold for keywords, Inter Display Light for the quieter word, Inter Medium small caps
          for labels; three sizes (88 / 60 / 28) plus numerals; wide tracking
  colour  bone white; amber only for awareness (AWARE, LUCID moments, RECOGNISE, COMMENT, 15.8%); cyan only on
          the brain's science; labels a cool grey
  motion  letters settle into place out of a soft blur, closing up their tracking (0.42 s, ease out); exits drift
          up a few pixels, open their tracking and soften (0.32 s); lines draw, then their text arrives
  depth   a soft shadow under every glyph (never a box), so type sits in the image rather than on it
Everything is placed by the narrator's measured onsets (timeline.py); nothing appears before it is said.
"""
import math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
F = "/usr/share/fonts/opentype/inter/"
BONE = (238, 236, 230); GREY = (198, 206, 222); AMBER = (238, 170, 92); CYAN = (150, 222, 255)
STYLE = {   # revision 2: heavier, larger, brighter; every style has a soft lifted shadow and a light gradient fill
    "key":     dict(font=F + "InterDisplay-Bold.otf", size=96, track=0.10, color=BONE),
    "key_l":   dict(font=F + "InterDisplay-Medium.otf", size=92, track=0.10, color=BONE),
    "title":   dict(font=F + "InterDisplay-ExtraBold.otf", size=90, track=0.06, color=BONE, grad=(255, 250, 238), grad2=(236, 186, 112)),
    "mid":     dict(font=F + "InterDisplay-Bold.otf", size=70, track=0.11, color=BONE),
    "mid_l":   dict(font=F + "InterDisplay-SemiBold.otf", size=70, track=0.11, color=BONE),
    "label":   dict(font=F + "InterDisplay-SemiBold.otf", size=38, track=0.16, color=(226, 230, 240)),
    "label_s": dict(font=F + "InterDisplay-SemiBold.otf", size=31, track=0.13, color=(214, 220, 234)),
    "year":    dict(font=F + "InterDisplay-Black.otf", size=164, track=0.02, color=BONE),
    "num":     dict(font=F + "InterDisplay-ExtraBold.otf", size=124, track=0.02, color=BONE),
    "tech":    dict(font=F + "InterDisplay-ExtraBold.otf", size=84, track=0.14, color=BONE),
    "stat":    dict(font=F + "InterDisplay-Bold.otf", size=74, track=0.02, color=BONE),
    "stat_accent": dict(font=F + "InterDisplay-ExtraBold.otf", size=94, track=0.02, color=AMBER),
    "cta":     dict(font=F + "InterDisplay-ExtraBold.otf", size=72, track=0.18, color=AMBER),
}


def ease_out(x):
    x = min(1.0, max(0.0, x)); return 1 - (1 - x) ** 3


def smooth(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


_g = {}


def glyph(ch, style):
    """A glyph sprite: sharp alpha, soft alpha, its advance width."""
    key = (ch, style)
    if key not in _g:
        st = STYLE[style]; f = ImageFont.truetype(st["font"], st["size"])
        adv = f.getlength(ch); pad = int(st["size"] * 0.45); w = int(adv + pad * 2) + 2; h = int(st["size"] * 1.45 + pad * 2)
        im = Image.new("L", (w, h), 0); ImageDraw.Draw(im).text((pad, pad), ch, font=f, fill=255)
        a = np.asarray(im, np.float32) / 255
        sh = cv2.GaussianBlur(a, (0, 0), st["size"] * 0.16 + 3); sh = np.roll(sh, int(st["size"] * 0.05) + 1, axis=0)
        sh = np.clip(sh * 1.6, 0, 1)
        _g[key] = (a, cv2.GaussianBlur(a, (0, 0), st["size"] * 0.07 + 1), sh, adv, pad)
    return _g[key]


def layout(text, style):
    st = STYLE[style]; trk = st["track"] * st["size"]
    xs, x = [], 0.0
    for c in text:
        adv = glyph(c, style)[3]; xs.append((x, adv)); x += adv + trk
    return xs, x - trk


_GRAD = {}


def _blit(img, x, y, a, col, op, shadow, grad=None):
    h, w = a.shape; x, y = int(round(x)), int(round(y))
    x0, y0 = max(x, 0), max(y, 0); x1, y1 = min(x + w, W), min(y + h, H)
    if x0 >= x1 or y0 >= y1 or op <= 0.002: return
    sa = a[y0 - y:y1 - y, x0 - x:x1 - x, None] * op
    reg = img[y0:y1, x0:x1]
    if shadow is not None: reg *= (1 - shadow[y0 - y:y1 - y, x0 - x:x1 - x, None] * op * 0.72)
    if grad is None:     # a light gradient: a touch brighter at the top of the letters, a touch deeper at the base
        k = np.linspace(1.06, 0.86, h, dtype=np.float32)[y0 - y:y1 - y, None, None]
        c = np.minimum(col * k, 1.0)
    else:
        g0, g1 = grad; v = np.clip((np.arange(h, dtype=np.float32) - h * 0.30) / (h * 0.40), 0, 1)[y0 - y:y1 - y, None, None]
        c = g0 * (1 - v) + g1 * v
    reg[:] = reg * (1 - sa) + c * sa


def draw_text(img, text, style, pos, onsets, t, t1, color=None, align="center", stagger=0.03, settle=0.22):
    """Kinetic text. onsets: list of (first_char, end_char, t) - each part arrives on its own spoken onset, its
    letters a few ms apart; the part's tracking closes in as it settles. Exits over the last 0.32 s before t1."""
    st = STYLE[style]; col = np.array((color or st["color"])[::-1], np.float32) / 255
    grad = None
    if "grad" in st and color is None: grad = (np.array(st["grad"][::-1], np.float32) / 255, np.array(st["grad2"][::-1], np.float32) / 255)
    xs, tw = layout(text, style)
    x_left = pos[0] - (tw / 2 if align == "center" else (tw if align == "right" else 0))
    ex = smooth((t - (t1 - 0.32)) / 0.32)               # exit progress
    if ex >= 1: return
    for (c0, c1, tp) in onsets:
        if t < tp: continue
        mid = (xs[c0][0] + xs[c1 - 1][0] + xs[c1 - 1][1]) / 2
        for ci in range(c0, c1):
            ch = text[ci]
            if ch == " ": continue
            e = ease_out((t - tp - (ci - c0) * stagger) / 0.42)
            if e <= 0: continue
            a, ab, sh, adv, pad = glyph(ch, style)
            gx = xs[ci][0]; cxg = gx + adv / 2
            spread = settle * (1 - e) + 0.06 * ex                      # tracking closes in, opens on the way out
            x = x_left + cxg + (cxg - mid) * spread - adv / 2 - pad
            y = pos[1] - st["size"] * 0.72 - pad + 12 * (1 - e) - 8 * ex
            sharp = min(1.0, e * 1.15) * (1 - ex)
            aa = a * sharp + ab * (1 - sharp)
            _blit(img, x, y, aa, col, min(1.0, e * 1.6) * (1 - ex), sh, grad)
    return tw


def rule(img, cx, y, half, t0, t1, t, col=GREY, dur=0.45, op=0.6, thick=2):
    e = ease_out((t - t0) / dur) * (1 - smooth((t - (t1 - 0.32)) / 0.32))
    if e <= 0: return
    hw = half * ease_out((t - t0) / dur)
    x0, x1 = int(max(cx - hw, 0)), int(min(cx + hw, W))
    if x1 <= x0: return
    lay = np.zeros((thick + 2, x1 - x0), np.float32); lay[1:1 + thick] = 1.0
    ramp = np.clip(np.minimum(np.arange(x1 - x0), (x1 - x0) - np.arange(x1 - x0)) / 30.0, 0, 1); lay *= ramp[None]
    y = int(y); reg = img[y:y + thick + 2, x0:x1]
    la = lay[:reg.shape[0], :, None] * op * e
    reg[:] = reg * (1 - la) + (np.array(col[::-1], np.float32) / 255) * la


def lines(img, segs, col, op, width=2):
    """Antialiased line segments [(x0, y0, x1, y1), ...] with a faint glow."""
    lay = np.zeros((H, W), np.uint8)
    for (x0, y0, x1, y1) in segs:
        cv2.line(lay, (int(x0 * 4), int(y0 * 4)), (int(x1 * 4), int(y1 * 4)), 255, width, cv2.LINE_AA, shift=2)
    l = lay.astype(np.float32) / 255
    l = np.clip(l + cv2.GaussianBlur(l, (0, 0), 3) * 0.35, 0, 1)[..., None] * op
    c = np.array(col[::-1], np.float32) / 255
    img[:] = img * (1 - l) + c * l


def dot(img, x, y, r, col, op):
    lay = np.zeros((H, W), np.uint8); cv2.circle(lay, (int(x * 4), int(y * 4)), int(r * 4), 255, -1, cv2.LINE_AA, shift=2)
    l = lay.astype(np.float32)[..., None] / 255 * op; c = np.array(col[::-1], np.float32) / 255
    img[:] = img * (1 - l) + c * l


def ring(img, x, y, r, col, op, width=2):
    lay = np.zeros((H, W), np.uint8); cv2.circle(lay, (int(x * 4), int(y * 4)), int(r * 4), 255, width, cv2.LINE_AA, shift=2)
    l = lay.astype(np.float32)[..., None] / 255 * op; c = np.array(col[::-1], np.float32) / 255
    img[:] = img * (1 - l) + c * l


def callout(img, ax, ay, lx, ly, text, sub, t0, t1, t, col=BONE, accent=AMBER, side=1, note=None):
    """A pointer from an anchor (a point in the 3D scene, projected each frame) to a label: the dot lands, the line
    draws out (elbow, then level), then the label arrives along it."""
    ex = smooth((t - (t1 - 0.3)) / 0.3)
    if t < t0 or ex >= 1: return
    e1 = ease_out((t - t0) / 0.18); e2 = ease_out((t - t0 - 0.10) / 0.40)
    op = 1 - ex
    ring(img, ax, ay, 7 + 16 * (1 - e1), accent, 0.9 * e1 * op); dot(img, ax, ay, 3.5, accent, e1 * op)
    ex_, ey_ = lx - side * 60, ly                       # elbow, then level to the label
    segs = []
    d1 = math.hypot(ex_ - ax, ey_ - ay); d2 = abs(lx - ex_); tot = d1 + d2; L = tot * e2
    if L > 0:
        f = min(1.0, L / d1); segs.append((ax, ay, ax + (ex_ - ax) * f, ay + (ey_ - ay) * f))
        if L > d1: segs.append((ex_, ey_, ex_ + (lx - ex_) * (L - d1) / d2, ey_))
    if segs: lines(img, segs, GREY, 0.75 * op)
    tp = t0 + 0.42
    draw_text(img, text, "label", (lx + side * 14, ly - 12), [(0, len(text), tp)], t, t1, color=col, align="left" if side > 0 else "right", settle=0.12)
    if sub: draw_text(img, sub, "label_s", (lx + side * 14, ly + 26), [(0, len(sub), tp + 0.18)], t, t1, align="left" if side > 0 else "right", settle=0.08)
    if note: draw_text(img, note, "label_s", (lx + side * 14, ly + 64), [(0, len(note), tp + 0.40)], t, t1, color=AMBER, align="left" if side > 0 else "right", settle=0.08)


def brackets(img, x0, y0, x1, y1, t0, t1, t, col=GREY, L=34):
    e = ease_out((t - t0) / 0.5) * (1 - smooth((t - (t1 - 0.3)) / 0.3))
    if e <= 0: return
    l = L * e; segs = []
    for (cx, cy, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        segs += [(cx, cy, cx + sx * l, cy), (cx, cy, cx, cy + sy * l)]
    lines(img, segs, col, 0.7 * e)


def dots_row(img, cx, y, times, t0, t1, t, col=CYAN, gap=34, r=6):
    """A row of training beats: an outline per beat that fills when the beat lands."""
    ex = smooth((t - (t1 - 0.3)) / 0.3); e0 = ease_out((t - t0) / 0.3)
    if e0 <= 0 or ex >= 1: return
    n = len(times); x0 = cx - gap * (n - 1) / 2
    for i, tb in enumerate(times):
        x = x0 + gap * i; f = ease_out((t - tb) / 0.18)
        ring(img, x, y, r, GREY, 0.6 * e0 * (1 - ex), 2)
        if f > 0:
            dot(img, x, y, r * f, col, (1 - ex)); ring(img, x, y, r + 14 * f, col, 0.5 * (1 - f) * (1 - ex), 2)


def chevron(img, cx, y, t0, t1, t, col=AMBER, size=22):
    """An up chevron that rises into place (more likely)."""
    e = ease_out((t - t0) / 0.45); ex = smooth((t - (t1 - 0.3)) / 0.3)
    if e <= 0 or ex >= 1: return
    yy = y + 26 * (1 - e)
    for k, a in ((0, 1.0), (1, 0.45)):
        y_ = yy + k * 16
        lines(img, [(cx - size, y_ + size * 0.6, cx, y_), (cx, y_, cx + size, y_ + size * 0.6)], col, a * e * (1 - ex), 3)


def arc(img, xa, ya, xb, yb, t0, t1, t, col=AMBER, lift=120):
    """A rising arc from one value to another, drawn along its length, with an arrow head."""
    e = ease_out((t - t0) / 0.6); ex = smooth((t - (t1 - 0.3)) / 0.3)
    if e <= 0 or ex >= 1: return
    s = np.linspace(0, e, 60); mx, my = (xa + xb) / 2, min(ya, yb) - lift
    px = (1 - s) ** 2 * xa + 2 * (1 - s) * s * mx + s ** 2 * xb; py = (1 - s) ** 2 * ya + 2 * (1 - s) * s * my + s ** 2 * yb
    segs = [(px[i], py[i], px[i + 1], py[i + 1]) for i in range(len(s) - 1)]
    if e > 0.95:
        dx, dy = px[-1] - px[-3], py[-1] - py[-3]; n = math.hypot(dx, dy) + 1e-6; dx, dy = dx / n, dy / n
        segs += [(px[-1], py[-1], px[-1] - 16 * dx + 9 * dy, py[-1] - 16 * dy - 9 * dx), (px[-1], py[-1], px[-1] - 16 * dx - 9 * dy, py[-1] - 16 * dy + 9 * dx)]
    lines(img, segs, col, 0.85 * (1 - ex), 2)
