#!/usr/bin/env python3
"""Render the static Agether hero used at the top of the profile README.

Usage: generate_hero.py BANNER.png LOGO.png [OUT.png]

BANNER is the Agether banner (white wordmark and tagline on black). The
wordmark and the tagline are lifted from it as pixels, not re-typeset, so their
proportions match the brand exactly. LOGO is the white "A" emblem on black.
The output is a black panel with rounded, transparent corners, so it sits
cleanly on both the light and the dark GitHub theme.
"""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BANNER, LOGO = sys.argv[1], sys.argv[2]
OUT = sys.argv[3] if len(sys.argv) > 3 else "assets/agether-hero.png"

W, H, SS = 1600, 460, 2
BG = 0
RADIUS, BORDER = 26, 40          # corner radius, border grey level


def mask(path, box, scale):
    """Crop a white-on-black region and return it as a 0..1 coverage map."""
    a = np.asarray(Image.open(path).convert("L")).astype(np.float32)
    x0, y0, x1, y1 = box
    a = np.clip((a[y0:y1, x0:x1] - 6) / (242 - 6), 0, 1)
    im = Image.fromarray((a * 255).astype(np.uint8))
    size = (round((x1 - x0) * scale), round((y1 - y0) * scale))
    return np.asarray(im.resize(size, Image.LANCZOS)).astype(np.float32) / 255


# Brand pieces, coordinates measured on the supplied artwork.
WORD = mask(BANNER, (560, 222, 1445, 314), 0.82)
TAG = mask(BANNER, (488, 344, 1514, 398), 0.82)
EMBLEM = mask(LOGO, (205, 275, 1034, 953), 0.33)

canvas = np.zeros((H, W), np.float32)

# ---- one quiet orbital line behind the lockup ----
orbit = Image.new("L", (W * SS, H * SS), 0)
d = ImageDraw.Draw(orbit)
cx, cy, rx, ry, tilt = W / 2, H / 2 + 4, 700, 150, math.radians(-7)
M = 900
for i in range(M):
    t0, t1 = 2 * math.pi * i / M, 2 * math.pi * (i + 1) / M
    pts = []
    for t in (t0, t1):
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append(((cx + x * math.cos(tilt) - y * math.sin(tilt)) * SS,
                    (cy + x * math.sin(tilt) + y * math.cos(tilt)) * SS))
    c = abs(math.cos(t0))
    front = 1.0 if math.sin(t0) > 0 else 0.55       # far side recedes
    v = (0.10 + 0.55 * c ** 3) * front
    w = 0.7 + 2.2 * c ** 5
    d.line(pts, fill=int(255 * v), width=max(1, round(w * SS)))
orbit = orbit.resize((W, H), Image.LANCZOS)
o = np.asarray(orbit).astype(np.float32) / 255
glow = np.asarray(orbit.filter(ImageFilter.GaussianBlur(7))).astype(np.float32) / 255
canvas = np.clip(o + 0.9 * glow, 0, 1) * 0.55


def put(layer, x, y, gain=1.0):
    h, w = layer.shape
    region = canvas[y:y + h, x:x + w]
    region[:] = region * (1 - layer) + layer * gain


# ---- lockup: emblem | rule | wordmark over tagline ----
gap = 64
block_w = max(WORD.shape[1], TAG.shape[1])
total = EMBLEM.shape[1] + 2 * gap + 1 + block_w
x = (W - total) // 2
put(EMBLEM, x, (H - EMBLEM.shape[0]) // 2)
x += EMBLEM.shape[1] + gap
rule_h = 150
canvas[(H - rule_h) // 2:(H + rule_h) // 2, x] = np.maximum(
    canvas[(H - rule_h) // 2:(H + rule_h) // 2, x], 0.28)
x += 1 + gap
stack_h = WORD.shape[0] + 30 + TAG.shape[0]
y = (H - stack_h) // 2
put(WORD, x + (block_w - WORD.shape[1]) // 2, y)
put(TAG, x + (block_w - TAG.shape[1]) // 2, y + WORD.shape[0] + 30, gain=0.78)

# ---- panel: rounded corners with a hairline border ----
rgb = (canvas * 255).astype(np.uint8)
img = Image.fromarray(rgb).convert("RGBA")
shape = Image.new("L", (W * SS, H * SS), 0)
ImageDraw.Draw(shape).rounded_rectangle([0, 0, W * SS - 1, H * SS - 1], RADIUS * SS, fill=255)
img.putalpha(shape.resize((W, H), Image.LANCZOS))
edge = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
ImageDraw.Draw(edge).rounded_rectangle([1, 1, W * SS - 2, H * SS - 2], RADIUS * SS,
                                       outline=(BORDER, BORDER, BORDER, 255), width=2 * SS)
img = Image.alpha_composite(img, edge.resize((W, H), Image.LANCZOS))
img.save(OUT, optimize=True)
print(OUT, img.size)
