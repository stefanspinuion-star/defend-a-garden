"""The home page hero: five graded game shots that cross-fade, from content/hero.json.

The first slide is in the page (seen without JavaScript, loaded first); the other four wait in a <template> that
static/js/hero.js adds after the page has loaded, so they never compete with the first picture.
Images: static/img/hero/<img>-{768,1280,1920}.{avif,webp} and <img>-m.{avif,webp} (portrait crop for phones).
"""
from __future__ import annotations

import json

from .common import CONTENT, e

SLIDES = json.loads((CONTENT / "hero.json").read_text(encoding="utf-8"))
WIDTHS = (768, 1280, 1920)


def slide(s: dict, lang: str, p: str, first: bool) -> str:
    base = f'{p}static/img/hero/{s["img"]}'
    land = {fmt: ", ".join(f"{base}-{w}.{fmt} {w}w" for w in WIDTHS) for fmt in ("avif", "webp")}
    extra = ' fetchpriority="high"' if first else ' decoding="async"'
    return (f'<picture class="slide{" on" if first else ""}">'
            f'<source media="(max-aspect-ratio: 3/4)" type="image/avif" srcset="{base}-m.avif">'
            f'<source media="(max-aspect-ratio: 3/4)" type="image/webp" srcset="{base}-m.webp">'
            f'<source type="image/avif" srcset="{land["avif"]}" sizes="100vw">'
            f'<source type="image/webp" srcset="{land["webp"]}" sizes="100vw">'
            f'<img src="{base}-1280.webp" alt="{e(s[lang])}" width="1920" height="1080" style="object-position: {e(s["pos"])}"{extra}>'
            f"</picture>")


def hero_slides(lang: str, p: str, pause_label: str) -> str:
    """The slides block plus the pause button; the caller puts the words on top."""
    rest = "".join(slide(s, lang, p, False) for s in SLIDES[1:])
    return (f'<div class="slides">{slide(SLIDES[0], lang, p, True)}</div>'
            f'<template id="more-slides">{rest}</template>'
            f'<button class="hero-pause" type="button" aria-pressed="false" aria-label="{e(pause_label)}" hidden>'
            f'<span aria-hidden="true"></span></button>'
            f'<script src="{p}static/js/hero.js" defer></script>')
