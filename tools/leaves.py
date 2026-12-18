"""Draw static/img/leaves.svg: warm light falling through leaves (the site's background light). Standard library only.

Soft honey-coloured spots of light, cut by leaf silhouettes, blurred. The page lays it over the night background with
a blend mode and drifts it slowly (style.css, .light). Deterministic: the same seed draws the same picture.
Run:  python tools/leaves.py
"""
from __future__ import annotations

import math
import random
from pathlib import Path

W, H = 1600, 1000
OUT = Path(__file__).resolve().parent.parent / "static" / "img" / "leaves.svg"


def leaf(x: float, y: float, size: float, angle: float) -> str:
    """A pointed leaf: two arcs between the stem and the tip."""
    l, w = size, size * 0.42
    return (f'<path transform="translate({x:.0f} {y:.0f}) rotate({angle:.0f})" '
            f'd="M0 0 Q{l * .5:.0f} {-w:.0f} {l:.0f} 0 Q{l * .5:.0f} {w:.0f} 0 0Z"/>')


def draw(seed: int = 7) -> str:
    rnd = random.Random(seed)
    spots = []
    for _ in range(34):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H)
        r = rnd.uniform(40, 170)
        a = rnd.uniform(.35, .9)
        spots.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.0f}" fill="url(#g)" opacity="{a:.2f}"/>')
    leaves = []
    for _ in range(26):  # clusters of leaves on a twig
        cx, cy = rnd.uniform(-100, W + 100), rnd.uniform(-100, H + 100)
        base = rnd.uniform(0, 360)
        for _ in range(rnd.randint(4, 8)):
            d = rnd.uniform(0, 90)
            t = math.radians(base + rnd.uniform(-60, 60))
            leaves.append(leaf(cx + d * math.cos(t), cy + d * math.sin(t), rnd.uniform(50, 120), base + rnd.uniform(-70, 70)))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">
<defs>
<radialGradient id="g"><stop offset="0" stop-color="#fff" stop-opacity="1"/><stop offset=".55" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
<filter id="b" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="12"/></filter>
<mask id="m"><g>{''.join(spots)}</g><g fill="#000">{''.join(leaves)}</g></mask>
</defs>
<rect width="{W}" height="{H}" fill="#F3D38A" mask="url(#m)" filter="url(#b)"/>
</svg>
"""


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(draw(), encoding="utf-8")
    print(f"{OUT} {OUT.stat().st_size} bytes")
