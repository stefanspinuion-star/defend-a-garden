"""Shared state and helpers of the site generator: content, languages, escaping, links."""
from __future__ import annotations

import html
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
OUT = ROOT / "docs"
LANGS = ["en", "ro", "ru"]  # first one is served at the root
PAGES = ["index", "news", "store", "roadmap", "codes", "press", "privacy"]
NAV = ["index", "news", "store", "roadmap", "codes", "press"]


def load(name: str):
    return json.loads((CONTENT / name).read_text(encoding="utf-8"))


SITE = load("site.json")
NEWS = load("news.json")
T = {lang: load(f"i18n/{lang}.json") for lang in LANGS}

for lang in LANGS[1:]:
    missing = set(T["en"]) - set(T[lang])
    if missing:
        sys.exit(f"i18n/{lang}.json is missing keys: {sorted(missing)}")


def e(text: str) -> str:
    return html.escape(text, quote=True)


def rich(text: str) -> str:
    """Escape, then allow **bold** — the only markup content files may use."""
    out, bold = [], False
    for i, part in enumerate(e(text).split("**")):
        if i:
            bold = not bold
            out.append("<strong>" if bold else "</strong>")
        out.append(part)
    if bold:
        out.append("</strong>")
    return "".join(out)


def paras(lines: list[str]) -> str:
    return "".join(f"<p>{rich(p)}</p>" for p in lines)


def prefix(lang: str, page: str = "") -> str:
    """Path back to the site root from a page; `page` may sit in a folder ("news/<id>")."""
    return "../" * ((lang != LANGS[0]) + page.count("/"))


def page_path(lang: str, page: str) -> str:
    folder = "" if lang == LANGS[0] else f"{lang}/"
    return f"{folder}{page}.html"


def href(lang: str, page: str, from_lang: str, from_page: str = "") -> str:
    """Relative link from page `from_page` of `from_lang` to `page` in `lang`."""
    return prefix(from_lang, from_page) + page_path(lang, page)


def fmt_date(iso: str, lang: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {T[lang]['months'][d.month - 1]} {d.year}"


def play_button(lang: str, extra: str = "") -> str:
    t = T[lang]
    return (f'<a class="btn btn-play{extra}" href="{e(SITE["playUrl"])}" rel="noopener">'
            f'{e(t["play"])}</a>')

