#!/usr/bin/env python3
"""Draw the home-screen icons from the same geometry the inline mark uses.

Run from the project root:  python3 tools/make_icons.py

There is no SVG rasteriser in this project's dependencies and adding one for four files
would be silly, so this samples medvault/logo.py's own curves and fills them with Pillow,
which is already a dependency. The point of reading logo.py rather than keeping a second
copy of the shape is that the icon on a phone's home screen and the mark in the app bar
stay the same drawing when either one changes.
"""
import pathlib
import sys

from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "medvault"))
import logo  # noqa: E402

SS = 4                      # supersample, then LANCZOS down: no jagged edge
OUT = ROOT / "static"
TILE_RADIUS = 0.2237        # the proportion iOS and Android both round a tile by


def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _place(size, frac):
    """Scale and offset that centre the balloon's drawing at this fraction of the icon."""
    x0, y0, x1, y1 = logo.extent(logo.REGULAR)
    k = size * frac / max(x1 - x0, y1 - y0)
    return k, (size - (x1 - x0) * k) / 2 - x0 * k, (size - (y1 - y0) * k) / 2 - y0 * k


def balloon(size, frac):
    """The white balloon (body and tail) as one mask, and the two ink bars as another."""
    k, ox, oy = _place(size, frac)
    x, y, w, h, r = logo.REGULAR["body"]
    shape = Image.new("L", (size, size), 0)
    pen = ImageDraw.Draw(shape)
    pen.rounded_rectangle([x * k + ox, y * k + oy, (x + w) * k + ox, (y + h) * k + oy],
                          radius=r * k, fill=255)
    pen.polygon([(px * k + ox, py * k + oy) for px, py in logo.REGULAR["tail"]], fill=255)
    bars = Image.new("L", (size, size), 0)
    pen = ImageDraw.Draw(bars)
    for bx, by, bw, bh in logo.REGULAR["bars"]:
        pen.rounded_rectangle([bx * k + ox, by * k + oy, (bx + bw) * k + ox, (by + bh) * k + oy],
                              radius=2 * k, fill=255)
    return shape, bars


def rounded_mask(size, radius):
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=255)
    return m


def icon(size, frac=0.68, rounded=True):
    """Ink tile, white balloon, ink bars: the inverse lockup, readable on any wallpaper."""
    big = size * SS
    img = Image.new("RGBA", (big, big), _hex(logo.INK) + (255,))
    shape, bars = balloon(big, frac)
    img.paste(Image.new("RGBA", (big, big), (255, 255, 255, 255)), (0, 0), shape)
    img.paste(Image.new("RGBA", (big, big), _hex(logo.INK) + (255,)), (0, 0), bars)
    if rounded:
        img.putalpha(rounded_mask(big, round(big * TILE_RADIUS)))
    return img.resize((size, size), Image.LANCZOS)


def main():
    OUT.mkdir(exist_ok=True)
    made = [
        ("icon-192.png", icon(192)),
        ("icon-512.png", icon(512)),
        # Apple rounds the touch icon itself, and a transparent corner under that rounding
        # shows as black, so this one is square and opaque.
        ("icon-180.png", icon(180, rounded=False).convert("RGB")),
        # A maskable icon can be cropped to a circle by the launcher, so the balloon sits
        # inside the 80% safe zone and the ink runs to all four edges.
        ("icon-maskable-512.png", icon(512, frac=0.50, rounded=False)),
    ]
    for name, img in made:
        img.save(OUT / name)
        print(f"{name:26} {img.size[0]}x{img.size[1]}  {(OUT / name).stat().st_size:>7,} bytes")


if __name__ == "__main__":
    main()
