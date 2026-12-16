"""Set the approved English keywords over the clean renders (a copy; the raw render is never changed).
Positions come from the camera projection (S3) or the safe upper third (S2). Inter, one family, no effects
beyond a soft shadow for legibility.  Usage: python3 -I blender/scripts/compose_keywords.py
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "lookdev" / "blender_v1"
SEMI = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
BONE = (236, 234, 228); AMBER = (238, 170, 92)


def tracked(draw, xy_center, text, font, fill, tracking=0.0, anchor_y="bs"):
    """Draw text centred on x with letter spacing (tracking in em)."""
    widths = [draw.textlength(c, font=font) for c in text]
    total = sum(widths) + tracking * font.size * (len(text) - 1)
    x = xy_center[0] - total / 2
    for c, w in zip(text, widths):
        draw.text((x, xy_center[1]), c, font=font, fill=fill, anchor="l" + anchor_y[1]); x += w + tracking * font.size


def overlay(src, dst, items):
    base = Image.open(src).convert("RGB"); W, H = base.size
    shadow = Image.new("L", base.size, 0); sd = ImageDraw.Draw(shadow)
    text = Image.new("RGBA", base.size, (0, 0, 0, 0)); td = ImageDraw.Draw(text)
    for it in items:
        f = ImageFont.truetype(it.get("font", SEMI), it["size"])
        tracked(sd, (it["x"], it["y"] + 3), it["text"], f, 150, it.get("tracking", 0))
        tracked(td, (it["x"], it["y"]), it["text"], f, (*it.get("color", BONE), 255), it.get("tracking", 0))
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    out = Image.composite(Image.new("RGB", base.size, (0, 0, 0)), base, shadow.point(lambda v: int(v * 0.55)))
    out.paste(text, (0, 0), text)
    out.save(dst); print("wrote", dst)


if __name__ == "__main__":
    s3 = D / "S3_science_B06_raw.png"
    if s3.exists():   # meniscus rows from the camera projection: 1169 (5.3) and 797 (15.8); cylinder centres x 320 / 760
        overlay(s3, D / "S3_science_B06_keywords.png", [
            {"text": "5.3%", "x": 320, "y": 1169 - 70, "size": 64},
            {"text": "15.8%", "x": 760, "y": 797 - 70, "size": 76, "font": BOLD, "color": AMBER},
        ])
    s2 = D / "S2_character_B03_raw.png"
    if s2.exists():   # LUCID DREAMING is on screen 10.24-13.10 s, so it is present at the 12.74 s awareness beat
        overlay(s2, D / "S2_character_B03_keywords.png", [
            {"text": "LUCID DREAMING", "x": 540, "y": 520, "size": 74, "tracking": 0.08},
        ])
