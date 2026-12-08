#!/usr/bin/env python3
"""
Generate the Jetlag mark: the macOS app icon, the web favicons and the logo
the site's nav and footer show.

The mark is a globe outline crossed by a pink playhead. A dashed meridian
curves down the globe's left half: the camera's original time zone, which the
straight playhead (the corrected time) replaces. The playhead's shield-shaped
head and its line are one shape; the head sits on top of the globe and the
line runs past the bottom by exactly as far as the head stands above the top.

All geometry is defined once, in a 100 × 100 unit space, and drawn two ways:
as SVG text and as PNG via Pillow. Two presets exist: DETAILED for 64 px and
up, and SMALL for favicon sizes, where strokes are a little heavier and the
meridian has fewer, longer dashes so it still resolves at 16–32 px.

Usage:
    python3 design/generate-app-icon.py

Outputs:
    macos/Sources/Assets.xcassets/AppIcon.appiconset/AppIcon.png  (1024, macOS icon shape)
    web/public/apple-touch-icon.png                               (180, full bleed)
    web/public/favicon.png                                        (32)
    web/public/favicon.svg                                        (favicon, nav and footer logo)
"""

import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TOKENS_PATH = Path(__file__).resolve().parent / "tokens.json"

APP_ICON_PATH = REPO / "macos/Sources/Assets.xcassets/AppIcon.appiconset/AppIcon.png"
TOUCH_ICON_PATH = REPO / "web/public/apple-touch-icon.png"
FAVICON_PNG_PATH = REPO / "web/public/favicon.png"
FAVICON_SVG_PATH = REPO / "web/public/favicon.svg"


# ── Colours ───────────────────────────────────────────────────────────────────
#
# The playhead and the ink come from design/tokens.json. The tile is plain
# white: the light tile keeps the globe reading as a globe, and white is not a
# brand colour, so it is not a token.

def token_hex(name):
    return json.loads(TOKENS_PATH.read_text())["colors"][name].lower()


def hex_rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


PLAYHEAD = token_hex("neon-pink")
INK = token_hex("bg-primary")
TILE = "#ffffff"
TILE_EDGE = "#dddddd"          # hairline round the tile, so it holds on white pages
MERIDIAN_OPACITY = 0.5


# ── Geometry ──────────────────────────────────────────────────────────────────
#
# Unit space is 100 × 100. The tile (the rounded square behind the mark)
# spans TILE_MIN..TILE_MAX on both axes.

TILE_MIN, TILE_MAX, TILE_RADIUS = 4.0, 96.0, 22.0
CENTRE = 50.0
GLOBE_RADIUS = 24.0             # to the middle of the globe's stroke
MERIDIAN_RX = 12.0              # the dashed meridian is the left half of this ellipse


@dataclass(frozen=True)
class Preset:
    globe_stroke: float
    line_width: float           # the playhead's line
    head_width: float
    head_height: float          # from the head's top to where it narrows into the line
    head_side: float            # length of the head's straight sides
    head_corner: float          # radius of the head's top corners
    meridian_stroke: float      # 0: no dashed meridian
    dash: float = 0.0
    gap: float = 0.0


DETAILED = Preset(globe_stroke=4, line_width=3, head_width=9, head_height=9,
                  head_side=5, head_corner=1, meridian_stroke=3, dash=4.5, gap=4)
SMALL = Preset(globe_stroke=7, line_width=4, head_width=12, head_height=10,
               head_side=6, head_corner=1.5, meridian_stroke=5, dash=9, gap=7)


@dataclass(frozen=True)
class Playhead:
    head_top: float
    joint: float                # where the head has narrowed to the line's width
    line_end: float             # bottom of the line, including its round end
    globe_top: float            # outer edge of the globe's stroke
    globe_bottom: float


def playhead(p: Preset) -> Playhead:
    """Place the playhead against the globe.

    The head narrows into the line one unit below the globe's outer top edge,
    so the two read as one shape sitting on the globe; the line then runs past
    the globe's outer bottom edge by the same distance the head's top stands
    above its outer top edge.
    """
    globe_top = CENTRE - GLOBE_RADIUS - p.globe_stroke / 2
    globe_bottom = CENTRE + GLOBE_RADIUS + p.globe_stroke / 2
    joint = globe_top + 1
    head_top = joint - p.head_height
    line_end = globe_bottom + (globe_top - head_top)
    return Playhead(head_top, joint, line_end, globe_top, globe_bottom)


def playhead_outline(p: Preset):
    """The playhead's outline as (kind, points) segments: 'L' straight, 'Q'
    one quadratic corner, 'A' the line's round end (centre, radius)."""
    g = playhead(p)
    left, right = CENTRE - p.head_width / 2, CENTRE + p.head_width / 2
    hw, c = p.line_width / 2, p.head_corner
    side = g.head_top + p.head_side
    return [
        ("M", (left + c, g.head_top)),
        ("L", (right - c, g.head_top)),
        ("Q", (right, g.head_top), (right, g.head_top + c)),
        ("L", (right, side)),
        ("L", (CENTRE + hw, g.joint)),
        ("L", (CENTRE + hw, g.line_end - hw)),
        ("A", (CENTRE, g.line_end - hw), hw),
        ("L", (CENTRE - hw, g.joint)),
        ("L", (left, side)),
        ("L", (left, g.head_top + c)),
        ("Q", (left, g.head_top), (left + c, g.head_top)),
    ]


def meridian_point(t):
    """Point on the dashed meridian, t from 0 (globe top) to 1 (globe bottom)."""
    a = math.pi * t
    return (CENTRE - MERIDIAN_RX * math.sin(a), CENTRE - GLOBE_RADIUS * math.cos(a))


# ── SVG ───────────────────────────────────────────────────────────────────────

def _n(x):
    return f"{x:.2f}".rstrip("0").rstrip(".")


def _svg_path(p: Preset):
    out = []
    for seg in playhead_outline(p):
        kind = seg[0]
        if kind in ("M", "L"):
            out.append(f"{kind}{_n(seg[1][0])} {_n(seg[1][1])}")
        elif kind == "Q":
            (cx, cy), (x, y) = seg[1], seg[2]
            out.append(f"Q{_n(cx)} {_n(cy)} {_n(x)} {_n(y)}")
        else:
            (cx, cy), r = seg[1], seg[2]
            out.append(f"A{_n(r)} {_n(r)} 0 0 1 {_n(cx - r)} {_n(cy)}")
    return "".join(out) + "Z"


def mark_svg(p: Preset, tile=True):
    """The mark as a standalone SVG document in the 100-unit space."""
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">']
    if tile:
        size = TILE_MAX - TILE_MIN
        parts.append(f'<rect x="{_n(TILE_MIN)}" y="{_n(TILE_MIN)}" width="{_n(size)}" height="{_n(size)}" '
                     f'rx="{_n(TILE_RADIUS)}" fill="{TILE}" stroke="{TILE_EDGE}"/>')
    parts.append(f'<circle cx="{_n(CENTRE)}" cy="{_n(CENTRE)}" r="{_n(GLOBE_RADIUS)}" fill="none" '
                 f'stroke="{INK}" stroke-width="{_n(p.globe_stroke)}"/>')
    if p.meridian_stroke:
        parts.append(f'<path d="M{_n(CENTRE)} {_n(CENTRE - GLOBE_RADIUS)}A{_n(MERIDIAN_RX)} {_n(GLOBE_RADIUS)} '
                     f'0 0 0 {_n(CENTRE)} {_n(CENTRE + GLOBE_RADIUS)}" fill="none" stroke="{INK}" '
                     f'stroke-opacity="{MERIDIAN_OPACITY}" stroke-width="{_n(p.meridian_stroke)}" '
                     f'stroke-dasharray="{_n(p.dash)} {_n(p.gap)}" stroke-linecap="round"/>')
    parts.append(f'<path d="{_svg_path(p)}" fill="{PLAYHEAD}"/>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


# ── PNG ───────────────────────────────────────────────────────────────────────

SUPERSAMPLE = 4

# macOS icon shape on a 1024 canvas: an 824-unit rounded square, 100 in from
# each edge, as in Apple's macOS app icon template.
MAC_CANVAS, MAC_BODY_INSET, MAC_CORNER = 1024, 100, 185.4


def _pillow():
    try:
        from PIL import Image, ImageDraw, ImageFilter
    except ImportError:
        import subprocess
        import tempfile

        venv_dir = Path(tempfile.mkdtemp(prefix="jetlag-icon-"))
        print(f"  Pillow not found — creating temporary venv at {venv_dir}")
        subprocess.check_call([sys.executable, "-m", "venv", str(venv_dir)])
        venv_python = str(venv_dir / "bin" / "python3")
        subprocess.check_call([venv_python, "-m", "pip", "install", "Pillow", "-q"])
        raise SystemExit(subprocess.call([venv_python] + sys.argv))
    return Image, ImageDraw, ImageFilter


def _bezier(p0, p1, p2, steps=12):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
            for t in (i / steps for i in range(1, steps + 1))]


def _outline_points(p: Preset):
    pts = []
    for seg in playhead_outline(p):
        kind = seg[0]
        if kind in ("M", "L"):
            pts.append(seg[1])
        elif kind == "Q":
            pts.extend(_bezier(pts[-1], seg[1], seg[2]))
        else:
            (cx, cy), r = seg[1], seg[2]
            pts.extend((cx + r * math.cos(a), cy + r * math.sin(a))
                       for a in (math.pi * i / 24 for i in range(1, 24)))
    return pts


def _dashes(p: Preset, steps=2000):
    """Sample the meridian into (start, end) dash segments by arc length."""
    pts = [meridian_point(i / steps) for i in range(steps + 1)]
    period, dashes, run, current = p.dash + p.gap, [], 0.0, None
    for a, b in zip(pts, pts[1:]):
        on = (run % period) < p.dash
        if on and current is None:
            current = [a]
        if not on and current is not None:
            current.append(a)
            dashes.append(current)
            current = None
        run += math.dist(a, b)
    if current is not None:
        current.append(pts[-1])
        dashes.append(current)
    return dashes


def render_mark(p: Preset, size, place):
    """Draw the mark (no tile) as an RGBA image of size × size.

    place(x, y) maps a unit-space point to output pixels.
    """
    Image, ImageDraw, _ = _pillow()
    s = SUPERSAMPLE
    big = size * s

    def px(pt):
        x, y = place(*pt)
        return (x * s, y * s)

    scale = (place(1, 0)[0] - place(0, 0)[0]) * s
    ink = hex_rgb(INK)
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))

    globe = ImageDraw.Draw(img)
    r_out = (GLOBE_RADIUS + p.globe_stroke / 2) * scale
    cx, cy = px((CENTRE, CENTRE))
    globe.ellipse([cx - r_out, cy - r_out, cx + r_out, cy + r_out],
                  outline=(*ink, 255), width=round(p.globe_stroke * scale))

    if p.meridian_stroke:
        layer = Image.new("RGBA", (big, big), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        w = p.meridian_stroke * scale
        for start, end in _dashes(p):
            a, b = px(start), px(end)
            d.line([a, b], fill=(*ink, 255), width=round(w))
            for x, y in (a, b):
                d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=(*ink, 255))
        alpha = layer.getchannel("A").point(lambda v: round(v * MERIDIAN_OPACITY))
        layer.putalpha(alpha)
        img = Image.alpha_composite(img, layer)

    ImageDraw.Draw(img).polygon([px(pt) for pt in _outline_points(p)], fill=(*hex_rgb(PLAYHEAD), 255))
    return img.resize((size, size), Image.LANCZOS)


def _tile_layer(size, box, radius, edge):
    Image, ImageDraw, _ = _pillow()
    s = SUPERSAMPLE
    img = Image.new("RGBA", (size * s, size * s), (0, 0, 0, 0))
    x0, y0, x1, y1 = (v * s for v in box)
    ImageDraw.Draw(img).rounded_rectangle(
        [x0, y0, x1, y1], radius=radius * s, fill=(*hex_rgb(TILE), 255),
        outline=(*hex_rgb(TILE_EDGE), 255) if edge else None, width=s if edge else 0)
    return img.resize((size, size), Image.LANCZOS)


def _fit(box_min, box_max):
    """Map the unit-space tile onto the pixel box [box_min, box_max]."""
    k = (box_max - box_min) / (TILE_MAX - TILE_MIN)
    return lambda x, y: (box_min + (x - TILE_MIN) * k, box_min + (y - TILE_MIN) * k)


def render_app_icon():
    """1024 px macOS icon: the macOS icon shape on a transparent canvas, with a soft shadow."""
    Image, ImageDraw, ImageFilter = _pillow()
    lo, hi = MAC_BODY_INSET, MAC_CANVAS - MAC_BODY_INSET
    shadow = Image.new("RGBA", (MAC_CANVAS, MAC_CANVAS), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([lo, lo + 12, hi, hi + 12], radius=MAC_CORNER, fill=(0, 0, 0, 70))
    img = shadow.filter(ImageFilter.GaussianBlur(14))
    img = Image.alpha_composite(img, _tile_layer(MAC_CANVAS, (lo, lo, hi, hi), MAC_CORNER, edge=False))
    return Image.alpha_composite(img, render_mark(DETAILED, MAC_CANVAS, _fit(lo, hi)))


def render_touch_icon(size=180):
    """Full-bleed opaque square: iOS rounds the corners itself."""
    Image, _, _ = _pillow()
    img = Image.new("RGBA", (size, size), (*hex_rgb(TILE), 255))
    return Image.alpha_composite(img, render_mark(DETAILED, size, _fit(0, size))).convert("RGB")


def render_favicon(size=32):
    Image, _, _ = _pillow()
    place = lambda x, y: (x * size / 100, y * size / 100)  # noqa: E731
    k = size / 100
    tile = _tile_layer(size, (TILE_MIN * k, TILE_MIN * k, TILE_MAX * k, TILE_MAX * k), TILE_RADIUS * k, edge=True)
    return Image.alpha_composite(tile, render_mark(SMALL, size, place))


# ── Entry point ───────────────────────────────────────────────────────────────

def save_png(img, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(str(path), "PNG")
    print(f"  {path.name:24s} ({img.width}×{img.height})  →  {path}")


def favicon_svg():
    return mark_svg(SMALL)


def main():
    save_png(render_app_icon(), APP_ICON_PATH)
    save_png(render_touch_icon(), TOUCH_ICON_PATH)
    save_png(render_favicon(), FAVICON_PNG_PATH)
    FAVICON_SVG_PATH.write_text(favicon_svg())
    print(f"  {FAVICON_SVG_PATH.name:24s} (vector)     →  {FAVICON_SVG_PATH}")


if __name__ == "__main__":
    main()
