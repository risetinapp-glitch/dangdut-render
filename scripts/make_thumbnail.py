#!/usr/bin/env python3
"""Compose a 1280x720 thumbnail from AI base image(s) and a tracklist.

Usage:
  make_thumbnail.py CONFIG.json

Config example, single artist (face right, tracklist left):
  {"mode": "single", "base": "thumb-base-rhoma-irama.webp",
   "line1": "RHOMA IRAMA", "line2": "FULL ALBUM NOSTALGIA",
   "color": [255, 225, 0],
   "titles": ["Syahdu", "Mirasantika"],
   "output": "thumbnail-012-rhoma-irama.jpg"}

Config example, mix (2-3 face strips left, tracklist right):
  {"mode": "mix",
   "bases": ["base-rhoma.webp", "base-mansyur.webp", "base-meggy.webp"],
   "line1": "DANGDUT LAWAS", "line2": "NOSTALGIA",
   "color": [80, 255, 120],
   "titles": ["Begadang", "Jandaku"],
   "output": "thumbnail-012-mix.jpg"}

Base images are AI versions generated from assets/artist-refs in this
skill. The badge count is derived from the titles list, and every title
is printed: font size shrinks until the full list fits. Never print a
badge number larger than the number of listed titles.
"""
import json
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/noto/NotoSans-Black.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
FONT_PATH = next((p for p in FONT_CANDIDATES if os.path.exists(p)),
                 FONT_CANDIDATES[-1])


def font(size):
    return ImageFont.truetype(FONT_PATH, size)


def clean_title(title):
    return re.sub(r"\s*\(feat\..*?\)\s*$", "", title).strip().upper()


def fit_font(draw, text, max_width, start, stroke):
    size = start
    while size > 18:
        candidate = font(size)
        if draw.textlength(text, font=candidate) + 2 * stroke <= max_width:
            return candidate
        size -= 2
    return font(size)


def draw_headline(draw, x, line1, line2, color, max_width):
    f1 = fit_font(draw, line1, max_width, 72, 8)
    draw.text((x, 14), line1, font=f1, fill=(255, 255, 255),
              stroke_width=8, stroke_fill=(0, 0, 0))
    f2 = fit_font(draw, line2, max_width, 54, 7)
    draw.text((x, 96), line2, font=f2, fill=tuple(color),
              stroke_width=7, stroke_fill=(0, 0, 0))


def draw_tracklist(draw, x, y, titles, max_width, max_height):
    lines = [f"{i + 1:02d}. {clean_title(t)}" for i, t in enumerate(titles)]
    size = 30
    while size > 14:
        candidate = font(size)
        line_h = size + 8
        widest = max(draw.textlength(line, font=candidate) for line in lines)
        if widest <= max_width and line_h * len(lines) <= max_height:
            break
        size -= 1
    line_h = size + 8
    for i, line in enumerate(lines):
        draw.text((x, y + i * line_h), line, font=font(size),
                  fill=(255, 255, 130), stroke_width=3,
                  stroke_fill=(0, 0, 0))
    return y + line_h * len(lines)


def draw_badge(draw, x, y, count):
    text = f"{count} LAGU LAWAS"
    badge_font = font(30)
    width = draw.textlength(text, font=badge_font) + 38
    draw.rounded_rectangle([x, y, x + width, y + 52], radius=12,
                           fill=(255, 225, 0))
    draw.text((x + 19, y + 9), text, font=badge_font, fill=(0, 0, 0))


def make_single(cfg):
    img = Image.open(cfg["base"]).convert("RGB").resize((W, H), Image.LANCZOS)
    gradient = Image.new("L", (W, 1))
    for x in range(W):
        if x < 560:
            alpha = 205
        elif x < 720:
            alpha = int(205 * (720 - x) / 160)
        else:
            alpha = 0
        gradient.putpixel((x, 0), alpha)
    img = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), img,
                          gradient.resize((W, H)))
    draw = ImageDraw.Draw(img)
    draw_headline(draw, 24, cfg["line1"], cfg["line2"],
                  cfg.get("color", [255, 225, 0]), 620)
    draw_tracklist(draw, 26, 176, cfg["titles"], 600, 448)
    draw_badge(draw, 24, 652, len(cfg["titles"]))
    return img


def make_mix(cfg):
    bases = cfg["bases"][:3]
    img = Image.new("RGB", (W, H))
    strip_w = 780 // len(bases)
    for i, path in enumerate(bases):
        base = Image.open(path).convert("RGB")
        w, h = base.size
        face = base.crop((int(w * 0.45), 0, w, h)).resize((strip_w, H))
        img.paste(face, (i * strip_w, 0))
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(overlay).rectangle([740, 0, W, H], fill=(0, 0, 0, 165))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    draw = ImageDraw.Draw(img)
    draw_headline(draw, 760, cfg["line1"], cfg["line2"],
                  cfg.get("color", [80, 255, 120]), 496)
    draw_tracklist(draw, 764, 176, cfg["titles"], 492, 448)
    draw_badge(draw, 760, 652, len(cfg["titles"]))
    return img


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return 2
    cfg = json.load(open(sys.argv[1]))
    if not cfg.get("titles"):
        raise SystemExit("config titles must not be empty")
    img = make_mix(cfg) if cfg.get("mode") == "mix" else make_single(cfg)
    out = cfg["output"]
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    img.save(out, quality=92)
    print(out, len(cfg["titles"]), "titles, badge matches list")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
