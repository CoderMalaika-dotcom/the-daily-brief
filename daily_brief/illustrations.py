"""Small black-and-white line illustrations drawn as SVG (no image files needed)."""

from __future__ import annotations

STROKE = 'stroke="#1A1A1A" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" fill="none"'


def _line(a, b) -> str:
    return f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}"/>'


def yoga_svg(fig: dict) -> str:
    """Stick figure from joint coordinates in a 120x80 box (floor at y=76)."""
    n, h = fig["neck"], fig["hip"]
    parts = ['<line x1="2" y1="78" x2="118" y2="78" stroke-width="1" stroke="#777"/>']
    if "spine" in fig:
        c = fig["spine"]
        parts.append(f'<path d="M{n[0]},{n[1]} Q{c[0]},{c[1]} {h[0]},{h[1]}"/>')
    else:
        parts.append(_line(n, h))
    for k, f in zip(fig["knees"], fig["feet"]):
        parts += [_line(h, k), _line(k, f)]
    for e, w in zip(fig["elbows"], fig["hands"]):
        parts += [_line(n, e), _line(e, w)]
    for seg in fig.get("extra", []):
        parts.append(f'<line x1="{seg[0][0]}" y1="{seg[0][1]}" x2="{seg[1][0]}" y2="{seg[1][1]}" stroke-width="1.5" stroke="#555"/>')
    hd = fig["head"]
    parts.append(f'<circle cx="{hd[0]}" cy="{hd[1]}" r="5.5" fill="#FFFDF8"/>')
    return f'<svg viewBox="0 0 120 80" xmlns="http://www.w3.org/2000/svg" {STROKE}>{"".join(parts)}</svg>'


GARDEN = {
    # A pot in cross-section showing the soil layers.
    "pot": '''<svg viewBox="0 0 120 80" xmlns="http://www.w3.org/2000/svg" fill="none" stroke="#1A1A1A" stroke-width="1.4">
<path d="M30 30 L90 30 L82 76 L38 76 Z"/>
<path d="M33 46 L87 46" stroke-dasharray="3 2"/><path d="M35 60 L85 60" stroke-dasharray="3 2"/>
<path d="M60 30 C60 20 60 14 60 10"/><path d="M60 18 C52 12 46 14 44 18 C50 20 56 20 60 18Z"/><path d="M60 14 C68 8 74 10 76 14 C70 16 64 16 60 14Z"/>
<g font-family="serif" font-size="6.5" fill="#1A1A1A" stroke="none"><text x="92" y="40">soil</text><text x="92" y="55">compost</text><text x="92" y="70">sand</text><text x="4" y="40">1 : 1 : 1</text></g>
<circle cx="50" cy="70" r="1.6"/><circle cx="64" cy="72" r="1.4"/><circle cx="72" cy="67" r="1.5"/>
</svg>''',
    # A compost heap with green and brown layers.
    "compost": '''<svg viewBox="0 0 120 80" xmlns="http://www.w3.org/2000/svg" fill="none" stroke="#1A1A1A" stroke-width="1.4">
<path d="M28 20 L28 76 L92 76 L92 20"/>
<path d="M28 34 L92 34"/><path d="M28 46 L92 46"/><path d="M28 58 L92 58"/><path d="M28 68 L92 68"/>
<path d="M34 40 l4 -3 l4 3 M52 40 l4 -3 l4 3 M70 40 l4 -3 l4 3" stroke-width="1"/>
<path d="M34 63 l4 -3 l4 3 M52 63 l4 -3 l4 3 M70 63 l4 -3 l4 3" stroke-width="1"/>
<g font-family="serif" font-size="6.5" fill="#1A1A1A" stroke="none"><text x="95" y="31">brown</text><text x="95" y="43">green</text><text x="95" y="55">brown</text><text x="95" y="66">green</text><text x="2" y="50">2 : 1</text></g>
<path d="M60 14 L60 4 M56 8 L60 4 L64 8"/>
</svg>''',
    # A seedling being transplanted at the right depth.
    "seedling": '''<svg viewBox="0 0 120 80" xmlns="http://www.w3.org/2000/svg" fill="none" stroke="#1A1A1A" stroke-width="1.4">
<path d="M4 50 L116 50"/>
<path d="M36 50 L36 26"/><path d="M36 34 C26 26 20 30 20 34 C26 36 32 36 36 34Z"/><path d="M36 30 C46 22 52 26 52 30 C46 32 40 32 36 30Z"/>
<path d="M36 50 L32 62 M36 50 L36 66 M36 50 L41 61 M34 58 L30 64 M38 59 L42 66" stroke-width="1"/>
<path d="M84 50 L84 34"/><path d="M84 40 C78 34 74 36 74 40 C78 41 82 41 84 40Z"/><path d="M84 37 C90 31 94 33 94 37 C90 38 86 38 84 37Z"/>
<path d="M78 50 L78 56 M90 50 L90 56" stroke-dasharray="2 2"/>
<g font-family="serif" font-size="6.5" fill="#1A1A1A" stroke="none"><text x="18" y="76">transplant at 4-6 leaves</text><text x="70" y="64">sow 2-3x seed size</text></g>
</svg>''',
}


def garden_svg(kind: str) -> str:
    return GARDEN.get(kind, GARDEN["pot"])
