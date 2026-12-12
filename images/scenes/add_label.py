#!/usr/bin/env python3
"""Add the disclosure label to a cover render.

    python images/scenes/add_label.py in.png out.png

Writes a copy of in.png with a small plain label in the bottom left of the
centre square (so a square or 5:4 crop keeps it):

    3D render · Design made with AI assistance

White sans-serif text (Segoe UI, else Arial) on a dark-grey rounded
rectangle at about 60 % opacity; the text is about 2.3 % of the image height.
The picture is a Blender render of the real model files, the design was made
with AI assistance: the label says exactly that. Needs Pillow
(pip install pillow).

License: CC BY-NC-SA 4.0. AI-generated, see README.md.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

TEXT = "3D render \u00b7 Design made with AI assistance"
FONTS = [
    r"C:\Windows\Fonts\segoeui.ttf",
    r"C:\Windows\Fonts\arial.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def font(px):
    for f in FONTS:
        if os.path.exists(f):
            return ImageFont.truetype(f, px)
    return ImageFont.load_default(px)


def add_label(src, dst):
    im = Image.open(src).convert("RGBA")
    w, h = im.size
    # font size so the text itself (cap tops to descenders) is ~2.3 % of h
    target = 0.023 * h
    size = round(target)
    for _ in range(5):
        l, t, r, b = font(size).getbbox(TEXT)
        size = max(8, round(size * target / (b - t)))
    f = font(size)
    l, t, r, b = f.getbbox(TEXT)

    pad_x, pad_y = round(0.6 * (b - t)), round(0.4 * (b - t))
    margin = round(0.03 * h)
    safe_left = max(0, (w - h) // 2)          # left edge of the centre square
    x0 = safe_left + margin
    y1 = h - margin
    box = (x0, y1 - (b - t) - 2 * pad_y, x0 + (r - l) + 2 * pad_x, y1)

    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle(box, radius=round(0.5 * pad_y + 0.2 * (b - t)),
                        fill=(40, 40, 40, 153))  # 60 % opacity
    d.text((box[0] + pad_x - l, box[1] + pad_y - t), TEXT, font=f,
           fill=(255, 255, 255, 255))
    Image.alpha_composite(im, layer).convert("RGB").save(dst)
    print(f"label: {dst} ({w} x {h}, text {b - t} px, box {box})")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    add_label(sys.argv[1], sys.argv[2])
