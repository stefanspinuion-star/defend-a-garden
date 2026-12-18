"""The home page hero as a painted scene of layers (GROWIN's render, static/img/scene/manifest.json).

One camera, two lights (golden, night), layers from far to near: sky, far (the horizon islet), mid (island and sea;
`mid` has the lanterns lit, `mid_off` the same frame with them out), near (foliage). Every layer sits in a 16:9 frame
(1920x1080; on a portrait window the 608x1080 crop that starts at x=656) by percent of that frame, so one set of numbers
fits every screen. static/style.css fades the night over the golden light and slides the depths at different speeds
while the page scrolls (CSS scroll timeline; without it the golden light stays), static/js/lanterns.js lights the lamps.
Files: static/img/scene/<layer>-<light>-{1920,1280,m}.{avif,webp}.
"""
from __future__ import annotations

import json

from .common import ROOT, e

MANIFEST = json.loads((ROOT / "static" / "img" / "scene" / "manifest.json").read_text(encoding="utf-8"))
FRAME_W, FRAME_H = MANIFEST["frame"]
PORTRAIT_W = MANIFEST["portrait"]["w"]


def pct(a: float, b: float) -> str:
    return f"{a / b * 100:.4f}".rstrip("0").rstrip(".") + "%"


def place(box: list[int], box_m: list[int]) -> str:
    """Inline custom properties: the layer's box in the landscape frame (--x --y --w --h) and in the portrait one."""
    x0, y0, x1, y1 = box
    m0, n0, m1, n1 = box_m
    return (f"--x:{pct(x0, FRAME_W)};--y:{pct(y0, FRAME_H)};--w:{pct(x1 - x0, FRAME_W)};--h:{pct(y1 - y0, FRAME_H)};"
            f"--mx:{pct(m0, PORTRAIT_W)};--my:{pct(n0, FRAME_H)};--mw:{pct(m1 - m0, PORTRAIT_W)};--mh:{pct(n1 - n0, FRAME_H)}")


def layer(name: str, light: str, p: str, cls: str = "", first: bool = False) -> str:
    """One <picture> of a layer in one light. The golden light loads first; the night one waits (low priority)."""
    box = MANIFEST["layers"][name][light]
    base = f"{p}static/img/scene/{name}-{light}"
    attrs = (' fetchpriority="high"' if first
             else ' loading="lazy" fetchpriority="low" decoding="async"' if light == "night" else ' decoding="async"')
    x0, y0, x1, y1 = box["box"]
    classes = f"layer {cls}".strip()
    return (f'<picture class="{classes}" style="{place(box["box"], box["box_m"])}">'
            f'<source media="(max-aspect-ratio: 3/4)" type="image/avif" srcset="{base}-m.avif">'
            f'<source media="(max-aspect-ratio: 3/4)" type="image/webp" srcset="{base}-m.webp">'
            f'<source media="(max-width: 1280px)" type="image/avif" srcset="{base}-1280.avif">'
            f'<source media="(max-width: 1280px)" type="image/webp" srcset="{base}-1280.webp">'
            f'<source type="image/avif" srcset="{base}-1920.avif">'
            f'<source type="image/webp" srcset="{base}-1920.webp">'
            f'<img src="{base}-1280.webp" alt="" width="{x1 - x0}" height="{y1 - y0}"{attrs}>'
            "</picture>")


def scene(alt: str, p: str) -> str:
    """The scene block. Depths from far to near; each holds the golden pictures and, above them, the night ones
    (the `.dusk` wrapper fades in while the page scrolls). `--lit` (0..1) is how many lanterns the visitor has lit."""
    def g(name: str, **k) -> str:
        return layer(name, "golden", p, **k)

    def n(name: str, **k) -> str:
        return layer(name, "night", p, **k)

    return (
        f'<div class="scene" role="img" aria-label="{e(alt)}"><div class="frame">'
        f'<div class="depth d-sky">{g("sky", first=True)}<div class="dusk">{n("sky")}</div></div>'
        f'<div class="depth d-far">{g("far")}<div class="dusk">{n("far")}</div></div>'
        f'<div class="depth d-mid">{g("mid_off", first=True)}{g("mid", cls="lit")}'
        f'<div class="dusk">{n("mid_off")}{n("mid", cls="lit")}</div></div>'
        f'<div class="depth d-near">{g("near", cls="near")}<div class="dusk">{n("near", cls="near")}</div></div>'
        f'</div><noscript><style>.scene{{--lit:1}}</style></noscript></div>')
