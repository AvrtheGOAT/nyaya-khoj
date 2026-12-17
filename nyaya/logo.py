"""The Nyaya Khoj mark: Lady Justice, blindfolded, scales raised, sword lowered.

One geometry, two outputs: an inline SVG for the site (strokes follow the
text colour, so it works in light and dark mode) and Pillow drawing for the
favicons and the Open Graph image (make_brand_assets.py).
Coordinates are on a 48 x 48 grid.
"""

try:  # the Streamlit build uses svg() and draw() without Reflex
    import reflex as rx
except ImportError:  # pragma: no cover
    rx = None


def _quad(p0, p1, p2, n=14):
    pts = []
    for i in range(n + 1):
        t = i / n
        a, b, c = (1 - t) ** 2, 2 * (1 - t) * t, t * t
        pts.append((a * p0[0] + b * p1[0] + c * p2[0], a * p0[1] + b * p1[1] + c * p2[1]))
    return pts


def _pan(cx, y):
    """A shallow bowl hanging at (cx, y)."""
    return [(cx - 2.6, y)] + _quad((cx - 2.6, y), (cx, y + 3.8), (cx + 2.6, y))[1:] + [(cx - 2.6, y)]


# (kind, data, role, width)   role: "ink" follows text colour, "accent" is red-orange
_LEFT = _quad((19.8, 19.6), (17.2, 30), (15.6, 43.4))
_RIGHT = _quad((31.6, 43.4), (30.4, 30), (27.8, 19.6))
SHAPES = [
    # robe: shoulders, a drape to each side, the hem
    ("poly", _quad((27.8, 19.6), (23.8, 16.6), (19.8, 19.6)) + _LEFT[1:]
     + _quad((15.6, 43.4), (23.6, 44.6), (31.6, 43.4))[1:] + _RIGHT[1:], "ink", 1.9),
    # belt and one fold
    ("line", _quad((19.2, 27.4), (23.8, 28.6), (28.6, 27.4)), "ink", 1.5),
    ("line", _quad((23.8, 28.6), (22.6, 36), (23.2, 43.8)), "ink", 1.2),
    # head
    ("circle", (23.8, 9.6, 4.4), "ink", 1.9),
    # blindfold and its tail
    ("line", [(19.4, 9.2), (28.2, 9.2)], "accent", 2.8),
    ("line", _quad((28.2, 9.2), (30.4, 10), (31.4, 13.4)), "accent", 1.7),
    # raised arm, scale stem and beam
    ("line", [(20.2, 21), (9, 13.6)], "ink", 1.9),
    ("line", [(9, 13.6), (9, 3.2)], "ink", 1.9),
    ("line", [(2.4, 5.6), (15.6, 5.6)], "ink", 1.9),
    # strings
    ("line", [(2.4, 5.6), (0, 12.6)], "ink", 1.1),
    ("line", [(2.4, 5.6), (4.8, 12.6)], "ink", 1.1),
    ("line", [(15.6, 5.6), (13.2, 12.6)], "ink", 1.1),
    ("line", [(15.6, 5.6), (18, 12.6)], "ink", 1.1),
    # pans
    ("fill", _pan(2.4, 12.6), "accent", 1.2),
    ("fill", _pan(15.6, 12.6), "accent", 1.2),
    # lowered arm and the sword, point down
    ("line", [(27.6, 21), (34.6, 27)], "ink", 1.9),
    ("line", [(35.8, 24.6), (35.8, 28.6)], "ink", 2.4),
    ("line", [(32.8, 28.6), (38.8, 28.6)], "ink", 1.9),
    ("line", [(35.8, 28.6), (35.8, 44.6)], "ink", 1.5),
]


def _pts(points):
    return " ".join("%.2f,%.2f" % p for p in points)


def svg(ink: str = "currentColor", accent: str = "var(--accent, #FF4500)",
        size: int | None = None, title: str | None = None) -> str:
    parts = []
    for kind, data, role, width in SHAPES:
        colour = accent if role == "accent" else ink
        common = ('stroke="%s" stroke-width="%s" stroke-linecap="round" '
                  'stroke-linejoin="round"' % (colour, width))
        if kind == "circle":
            cx, cy, r = data
            parts.append('<circle cx="%s" cy="%s" r="%s" fill="none" %s/>' % (cx, cy, r, common))
        elif kind == "line":
            parts.append('<polyline points="%s" fill="none" %s/>' % (_pts(data), common))
        elif kind == "poly":
            parts.append('<polygon points="%s" fill="none" %s/>' % (_pts(data), common))
        elif kind == "fill":
            parts.append('<polygon points="%s" fill="%s" %s/>' % (_pts(data), colour, common))
    dims = ' width="%d" height="%d"' % (size, size) if size else ""
    head = ('<title>%s</title>' % title) if title else ""
    role = 'role="img" aria-label="%s"' % title if title else 'aria-hidden="true"'
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-3.4 0.4 46 46"%s %s '
            'focusable="false">%s%s</svg>' % (dims, role, head, "".join(parts)))


def mark(size: int = 32, class_name: str = "logo") -> rx.Component:
    """Inline mark for the page. Decorative: the link around it carries the name."""
    return rx.html(svg(size=size), class_name=class_name)


def draw(d, ox: float, oy: float, scale: float, ink, accent, weight: float = 1.0):
    """Draw the mark with Pillow at offset (ox, oy); the mark spans 46*scale px.
    weight thickens strokes for tiny favicons."""
    def P(p):
        return (ox + (p[0] + 3.4) * scale, oy + (p[1] - 0.4) * scale)

    def stroke(points, colour, width):
        w = max(1, int(round(width * weight * scale)))
        pts = [P(p) for p in points]
        d.line(pts, fill=colour, width=w, joint="curve")
        r = w / 2
        for x, y in (pts[0], pts[-1]):
            d.ellipse([x - r, y - r, x + r, y + r], fill=colour)

    for kind, data, role, width in SHAPES:
        colour = accent if role == "accent" else ink
        if kind == "circle":
            cx, cy, r = data
            c = P((cx, cy))
            rr = r * scale
            d.ellipse([c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr], outline=colour,
                      width=max(1, int(round(width * weight * scale))))
        elif kind in ("line", "poly"):
            stroke(data, colour, width)
        elif kind == "fill":
            d.polygon([P(p) for p in data], fill=colour)
            stroke(data, colour, width)
