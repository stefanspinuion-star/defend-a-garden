"""Story and secrets pages, safe against spoilers.

content/story.json:   [{"ch": 1, "img": "<static/img name, optional>", "<lang>": {"title", "text": [paragraphs]}}]
content/secrets.json: [{"id": "<canon.json secrets id>", "ch": 1, "<lang>": {"hint", "answer"}}]
Only chapters up to site.json -> chapterLive (the last one out in the game) are printed. Chapter 1 is open, later
ones are folded; a secret's answer is always behind "tap to reveal". The texts are written by GROWIN in its story
workshop, checked with story-check against the canon, and published only after the user's "yes".
With no entries a page does not exist and the home page shows no teaser.
"""
from __future__ import annotations

import json

from .common import CONTENT, SITE, T, e, href, paras, prefix

LIVE = int(SITE.get("chapterLive", 1))
STORY = [c for c in json.loads((CONTENT / "story.json").read_text(encoding="utf-8")) if c["ch"] <= LIVE]
SECRETS = [s for s in json.loads((CONTENT / "secrets.json").read_text(encoding="utf-8")) if s["ch"] <= LIVE]


def pages() -> list[str]:
    return (["story"] if STORY else []) + (["secrets"] if SECRETS else [])


def chapter_label(lang: str, n: int) -> str:
    return T[lang]["lore_chapter"].replace("{n}", str(n))


def body_story(lang: str) -> str:
    t, p = T[lang], prefix(lang)
    out = []
    for c in sorted(STORY, key=lambda c: c["ch"]):
        loc = c[lang]
        pic = (f'<img src="{p}static/img/{c["img"]}.webp" alt="" loading="lazy" width="1216" height="684">' if c.get("img") else "")
        inner = f'{pic}<div class="prose">{paras(loc["text"])}</div>'
        head = f'<span class="eyebrow">{e(chapter_label(lang, c["ch"]))}</span> {e(loc["title"])}'
        if c["ch"] == 1:
            out.append(f'<section class="chapter card"><h2>{head}</h2>{inner}</section>')
        else:
            out.append(f'<details class="chapter card"><summary><h2>{head}</h2></summary>{inner}</details>')
    more = (f'<p><a class="btn" href="{href(lang, "secrets", lang)}">{e(t["titles"]["secrets"])} →</a></p>' if SECRETS else "")
    return f"""
<section class="wrap page-head"><h1>{e(t["titles"]["story"])}</h1><p class="lede">{e(t["story_lede"])}</p></section>
<section class="wrap lore">{"".join(out)}{more}</section>"""


def body_secrets(lang: str) -> str:
    t = T[lang]
    cards = []
    for s in sorted(SECRETS, key=lambda s: s["ch"]):
        loc = s[lang]
        cards.append(f'<article class="card secret" id="{e(s["id"])}"><p class="meta">{e(chapter_label(lang, s["ch"]))}</p>'
                     f'<p class="hint">{e(loc["hint"])}</p>'
                     f'<details><summary>{e(t["secret_reveal"])}</summary><p>{e(loc["answer"])}</p></details></article>')
    return f"""
<section class="wrap page-head"><h1>{e(t["titles"]["secrets"])}</h1><p class="lede">{e(t["secrets_lede"])}</p></section>
<section class="wrap grid2">{"".join(cards)}</section>"""


def teaser(lang: str) -> str:
    """Home page block: the first chapter's opening and one folded secret."""
    if not STORY and not SECRETS:
        return ""
    t = T[lang]
    parts = []
    if STORY:
        c = min(STORY, key=lambda c: c["ch"])[lang]
        parts.append(f'<div><h2>{e(t["titles"]["story"])}</h2><p class="story-open">{e(c["text"][0])}</p>'
                     f'<a class="btn" href="{href(lang, "story", lang)}">{e(t["read_more"])} →</a></div>')
    if SECRETS:
        s = SECRETS[0][lang]
        parts.append(f'<div class="card secret"><h2>{e(t["titles"]["secrets"])}</h2><p class="hint">{e(s["hint"])}</p>'
                     f'<details><summary>{e(t["secret_reveal"])}</summary><p>{e(s["answer"])}</p></details>'
                     f'<a class="more" href="{href(lang, "secrets", lang)}">{e(t["secrets_all"])} →</a></div>')
    return f'<section class="wrap lore-teaser" id="lore"><div class="grid2">{"".join(parts)}</div></section>'
