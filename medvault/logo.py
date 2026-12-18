#!/usr/bin/env python3
"""The mark: a speech balloon with an equals sign in it.

Tallyguard's identity (Assignment 11, "Ink and tone") draws from manga: black ink on white
paper, screentone dots, speech balloons. The mark is the balloon a record speaks in, and the
two bars are the bill and the record agreeing. When a charge has no record, the brand
shouts instead (a jagged balloon), but that is a state on the bill screen, not the logo.

Two cuts of one drawing. Above 24px the outline is the regular weight. At 24px and below
(the navigation rail, the emergency card's header line) the outline and bars get heavier
and the tail shorter, because a thin line at that size turns to grey mush.

The geometry lives here as numbers rather than in an .svg file so the inline SVG, the CSS
mask and the PNG home-screen icons are the same shape by construction. tools/make_icons.py
reads these same constants.
"""
from urllib.parse import quote

INK = "#111111"
PAGE = "#FFFFFF"
GRAPHITE = "#4A4A4A"

BOX = 120.0          # every number below is in a 120 x 120 box
SMALL_AT = 24        # px; this size and below get the heavier cut
TILE_SPAN = 160.0    # the app icon's square, in the same units: the balloon fills ~70% of it

# x, y, width, height, corner radius of the balloon's body; then the tail as three points
# (where it leaves the bottom edge, its tip, where it rejoins); the stroke; the two bars.
REGULAR = {
    "body": (6.0, 14.0, 108.0, 72.0, 16.0),
    "tail": ((58.0, 86.0), (30.0, 108.0), (36.0, 86.0)),
    "stroke": 8.0,
    "bars": ((36.0, 36.0, 48.0, 10.0), (36.0, 54.0, 48.0, 10.0)),
}
SMALL = {
    "body": (7.0, 16.0, 106.0, 72.0, 14.0),     # in by 1: the heavy stroke clipped at 6
    "tail": ((60.0, 88.0), (34.0, 108.0), (38.0, 88.0)),
    "stroke": 13.0,
    "bars": ((32.0, 34.0, 56.0, 15.0), (32.0, 57.0, 56.0, 15.0)),
}


def balloon_path(cut=REGULAR):
    """The outline as an SVG path: a rounded rectangle with the tail cut into its bottom."""
    x, y, w, h, r = cut["body"]
    (ax, ay), (tx, ty), (bx, by) = cut["tail"]
    return (f"M{x + r:g} {y:g}H{x + w - r:g}A{r:g} {r:g} 0 0 1 {x + w:g} {y + r:g}"
            f"V{y + h - r:g}A{r:g} {r:g} 0 0 1 {x + w - r:g} {y + h:g}H{ax:g}"
            f"L{tx:g} {ty:g}L{bx:g} {by:g}H{x + r:g}A{r:g} {r:g} 0 0 1 {x:g} {y + h - r:g}"
            f"V{y + r:g}A{r:g} {r:g} 0 0 1 {x + r:g} {y:g}Z")


def extent(cut=REGULAR):
    """The furthest the drawing reaches, stroke included, as (left, top, right, bottom)."""
    x, y, w, h, _ = cut["body"]
    half = cut["stroke"] / 2
    tail_y = max(p[1] for p in cut["tail"])
    tail_x = min(p[0] for p in cut["tail"])
    return (min(x, tail_x) - half, y - half, x + w + half, max(y + h, tail_y) + half)


def _svg(size, cut, line, fill, label=""):
    """One balloon. No ids, masks or gradients, so any number of them can share a page."""
    aria = f'role="img" aria-label="{label}"' if label else 'aria-hidden="true"'
    bars = "".join(f'<rect x="{bx:g}" y="{by:g}" width="{bw:g}" height="{bh:g}" rx="2" '
                   f'fill="{line}"/>' for bx, by, bw, bh in cut["bars"])
    return (f'<svg class="mvmark" width="{size}" height="{size}" viewBox="0 0 120 120" '
            f'xmlns="http://www.w3.org/2000/svg" {aria}>'
            f'<path d="{balloon_path(cut)}" fill="{fill}" stroke="{line}" '
            f'stroke-width="{cut["stroke"]:g}" stroke-linejoin="round"/>{bars}</svg>')


def mark(size=30, uid="a", fill="ink"):
    """The balloon on its own.

    fill="ink" (or the old name "gradient") for a light background: black line, white
    inside. "white" for a dark surface: white line and bars, the surface showing through.
    "mono" takes the colour of the surrounding text, for a mark that should recede.
    uid is kept so old call sites still work; the drawing needs no ids any more.
    """
    del uid
    cut = SMALL if size <= SMALL_AT else REGULAR
    line, inside = {"white": (PAGE, "none"), "mono": ("currentColor", "none")}.get(
        fill, (INK, PAGE))
    return _svg(size, cut, line, inside)


def tile(size=48, uid="t", radius=11.0):
    """The app-icon lockup: a black tile, the balloon in white with ink bars."""
    del uid
    x0, y0, x1, y1 = extent(REGULAR)
    span = TILE_SPAN
    vx, vy = (x0 + x1 - span) / 2, (y0 + y1 - span) / 2     # the balloon centred
    bars = "".join(f'<rect x="{bx:g}" y="{by:g}" width="{bw:g}" height="{bh:g}" rx="2" '
                   f'fill="{INK}"/>' for bx, by, bw, bh in REGULAR["bars"])
    return (f'<svg width="{size}" height="{size}" viewBox="{vx:g} {vy:g} {span:g} {span:g}" '
            f'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
            f'<rect x="{vx:g}" y="{vy:g}" width="{span:g}" height="{span:g}" '
            f'rx="{radius * span / 48:g}" fill="{INK}"/>'
            f'<path d="{balloon_path(REGULAR)}" fill="{PAGE}"/>{bars}</svg>')


def shout(size=64):
    """The "no record" state: the same balloon shouting, its bars no longer agreeing. It
    belongs on a bill line nothing backs, never in place of the logo."""
    import math
    spikes, pts = 13, []
    for i in range(spikes * 2):
        r = 56 if i % 2 == 0 else 42 + 3 * math.sin(i * 1.7)
        a = math.pi * i / spikes - math.pi / 2
        pts.append(f"{60 + r * math.cos(a):.1f},{60 + r * math.sin(a) * .86:.1f}")
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 120 120" '
            f'xmlns="http://www.w3.org/2000/svg" role="img" aria-label="No record">'
            f'<polygon points="{" ".join(pts)}" fill="{PAGE}" stroke="{INK}" stroke-width="6" '
            f'stroke-linejoin="round"/>'
            f'<rect x="36" y="45" width="48" height="10" rx="2" fill="{INK}"/>'
            f'<rect x="36" y="62" width="34" height="10" rx="2" fill="{INK}" '
            f'transform="rotate(-14 53 67)"/></svg>')


def data_uri(svg):
    """For CSS. Percent-encoded rather than base64 so the shape stays readable in the
    stylesheet and a wrong character shows up as a wrong character."""
    return "data:image/svg+xml," + quote(svg, safe="")


def css_url(svg):
    return f'url("{data_uri(svg)}")'


def wordmark(size=19, uid="w", ink=INK, accent=None, fill="ink"):
    """Mark plus name. The name is live text, not an outline: it picks up the page's font,
    stays selectable, and is read aloud by a screen reader. accent is accepted and ignored:
    the old two-colour name is now one ink."""
    del accent
    return (f'<span class="mvlockup">'
            f'{mark(size=round(size * 1.75), uid=uid, fill=fill)}'
            f'<span class="mvname" style="color:{ink};font-size:{size}px">Tallyguard</span>'
            f'</span>')
