"""Build guards: what a page or a content file must never contain. Each check returns a list of problems.

- No third-party code, styles, fonts or frames: the site collects nothing and loads nothing from other hosts.
- Every <img> has alt, width and height (no layout jumps, screen readers). No GIFs (heavy; use MP4/WebM).
- No payment card number anywhere (13-19 digits that pass the Luhn check). The donation IBAN is checked by format instead.
"""
from __future__ import annotations

import re

_EXTERNAL_SCRIPT = re.compile(r'<script\b[^>]*\bsrc="(?:https?:)?//', re.I)
_EXTERNAL_LINK = re.compile(r'<link\b(?=[^>]*\brel="(?:stylesheet|preload|modulepreload|icon)")[^>]*\bhref="(?:https?:)?//', re.I)
_IFRAME = re.compile(r"<iframe\b", re.I)
_IMG = re.compile(r"<img\b[^>]*>", re.I)
_GIF = re.compile(r'(?:src|srcset|href)="[^"]*\.gif\b', re.I)
_DIGIT_RUN = re.compile(r"(?<![\dA-Za-z])\d(?:[ -]?\d){12,18}(?!\d)")
IBAN_MD = re.compile(r"MD\d{2}[A-Z0-9]{20}")


def luhn_ok(digits: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def card_numbers(text: str) -> list[str]:
    """Digit runs that look like a payment card: 13-19 digits (spaces or dashes allowed) passing Luhn."""
    found = []
    for m in _DIGIT_RUN.finditer(text):
        digits = re.sub(r"[ -]", "", m.group())
        if 13 <= len(digits) <= 19 and luhn_ok(digits):
            found.append(m.group())
    return found


def check_text(text: str, name: str) -> list[str]:
    return [f"{name}: looks like a card number ({n[:4]}…), never publish one" for n in card_numbers(text)]


def check_page(page: str, name: str) -> list[str]:
    problems = []
    if _EXTERNAL_SCRIPT.search(page):
        problems.append(f"{name}: script from another host")
    if _EXTERNAL_LINK.search(page):
        problems.append(f"{name}: stylesheet/font/icon from another host")
    if _IFRAME.search(page):
        problems.append(f"{name}: iframe")
    if _GIF.search(page):
        problems.append(f"{name}: GIF (use MP4/WebM)")
    for tag in _IMG.findall(page):
        for attr in ("alt", "width", "height"):
            if not re.search(rf'\b{attr}="', tag):
                problems.append(f"{name}: <img> without {attr}: {tag[:80]}")
    problems += check_text(page, name)
    return problems
