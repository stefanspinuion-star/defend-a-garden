"""Posts: the news list, a page per post (news/<id>.html) and an RSS feed per language.

Two entry shapes live in content/news.json. Old entries (no "v") have a plain "body" list of paragraphs.
Template v2 ("v": 2, plan game-site, "Посты") reads like a studio devlog:
  {"v": 2, "id", "date", "tag", "media": {"img": "<static/img name>"} or {"video": "<static/video stem>", "poster": "<img>"},
   "discord": "<thread link, optional>",
   "<lang>": {"title", "fennick": [2-3 lines in Fennick's voice], "main": [{"head", "before", "after", "text"}],
              "more": [4-8 short items], "fixes": [...], "riddle", "question"}}
"""
from __future__ import annotations

from email.utils import format_datetime
from datetime import datetime, timezone

from .common import LANGS, SITE, T, e, fmt_date, href, page_path, paras, play_button, prefix, rich


def post_page(n: dict) -> str:
    return f'news/{n["id"]}'


def lead(n: dict, lang: str) -> str:
    """First paragraph, for cards, descriptions and the feed."""
    loc = n[lang]
    if n.get("v") == 2:
        return (loc.get("fennick") or [m["text"] for m in loc["main"]])[0]
    return loc["body"][0]


def media_url(n: dict) -> str | None:
    m = n.get("media") or ({"img": n["img"]} if n.get("img") else None)
    if not m:
        return None
    return f'static/img/{m.get("img") or m.get("poster")}.webp'


def media_html(n: dict, p: str) -> str:
    m = n.get("media") or ({"img": n["img"]} if n.get("img") else None)
    if not m:
        return ""
    if m.get("video"):
        v = f'{p}static/video/{m["video"]}'
        return (f'<video class="post-media" muted playsinline loop controls preload="none" poster="{p}static/img/{m["poster"]}.webp" '
                f'width="1216" height="684"><source src="{v}.webm" type="video/webm"><source src="{v}.mp4" type="video/mp4"></video>')
    return f'<img class="post-media" src="{p}static/img/{m["img"]}.webp" alt="" width="1216" height="684">'


def card(n: dict, lang: str, from_page: str = "") -> str:
    p, t = prefix(lang, from_page), T[lang]
    tag = t["tags"].get(n["tag"], n["tag"])
    url = href(lang, post_page(n), lang, from_page)
    img = media_url(n)
    pic = (f'<img src="{p}{img}" alt="" loading="lazy" width="1216" height="684">' if img else "")
    return (f'<article class="card news" id="{e(n["id"])}">{pic}<p class="meta"><time datetime="{n["date"]}">{fmt_date(n["date"], lang)}</time>'
            f' · {e(tag)}</p><h3><a href="{url}">{e(n[lang]["title"])}</a></h3><p>{rich(lead(n, lang))}</p>'
            f'<a class="more" href="{url}">{e(t["read_more"])} →</a></article>')


def body_v2(loc: dict, t: dict) -> str:
    out = []
    if loc.get("fennick"):
        out.append(f'<div class="fennick">{paras(loc["fennick"])}</div>')
    for m in loc.get("main", []):
        was_now = ""
        if m.get("before") or m.get("after"):
            was_now = (f'<div class="was-now"><p><span>{e(t["post_was"])}</span>{rich(m.get("before", ""))}</p>'
                       f'<p><span>{e(t["post_now"])}</span>{rich(m.get("after", ""))}</p></div>')
        out.append(f'<section class="change"><h2>{e(m["head"])}</h2>{was_now}<p>{rich(m["text"])}</p></section>')
    if loc.get("more"):
        out.append(f'<h2>{e(t["post_more"])}</h2><ul class="plain">{"".join(f"<li>{rich(x)}</li>" for x in loc["more"])}</ul>')
    if loc.get("fixes"):
        out.append(f'<details class="fixes"><summary>{e(t["post_fixes"])} ({len(loc["fixes"])})</summary>'
                   f'<ul class="plain">{"".join(f"<li>{rich(x)}</li>" for x in loc["fixes"])}</ul></details>')
    if loc.get("riddle"):
        out.append(f'<aside class="riddle card"><h2>{e(t["post_riddle"])}</h2><p>{rich(loc["riddle"])}</p></aside>')
    if loc.get("question"):
        out.append(f'<p class="question">{rich(loc["question"])}</p>')
    return "".join(out)


def body_post(n: dict, lang: str) -> str:
    t, page = T[lang], post_page(n)
    loc = n[lang]
    tag = t["tags"].get(n["tag"], n["tag"])
    body = body_v2(loc, t) if n.get("v") == 2 else paras(loc["body"])
    discord = n.get("discord") or SITE["discord"]
    return f"""
<article class="wrap post">
  <p class="meta"><a href="{href(lang, 'news', lang, page)}">← {e(t["news_title"])}</a> ·
  <time datetime="{n["date"]}">{fmt_date(n["date"], lang)}</time> · {e(tag)}</p>
  <h1>{e(loc["title"])}</h1>
  {media_html(n, prefix(lang, page))}
  <div class="prose">{body}</div>
  <div class="actions">{play_button(lang)}
    <a class="btn" href="{e(discord)}" rel="noopener">{e(t["post_discuss"])}</a></div>
</article>"""


def post_meta(n: dict, lang: str) -> dict:
    return {"title": n[lang]["title"], "desc": lead(n, lang)[:200].replace("**", ""), "image": media_url(n) or "static/img/og.jpg",
            "type": "article"}


def body_news(lang: str, news: list[dict]) -> str:
    t = T[lang]
    items = "".join(card(n, lang) for n in news)
    return f"""
<section class="wrap page-head"><h1>{e(t["news_title"])}</h1><p class="lede">{e(t["news_lede"])}</p></section>
<section class="wrap news-list">{items}</section>"""


def feed(lang: str, news: list[dict]) -> str:
    """RSS 2.0, ten latest posts. Links are absolute (feed readers have no base)."""
    t, site = T[lang], SITE["siteUrl"]
    items = []
    for n in news[:10]:
        url = f'{site}/{page_path(lang, post_page(n))}'
        when = format_datetime(datetime.fromisoformat(n["date"]).replace(hour=12, tzinfo=timezone.utc))
        items.append(f"<item><title>{e(n[lang]['title'])}</title><link>{url}</link><guid>{url}</guid>"
                     f"<pubDate>{when}</pubDate><description>{e(lead(n, lang).replace('**', ''))}</description></item>")
    home = f'{site}/{page_path(lang, "index")}'.replace("/index.html", "/")
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{e(t["site_name"])}</title>'
            f'<link>{home}</link><description>{e(t["news_lede"])}</description><language>{lang}</language>'
            + "".join(items) + "</channel></rss>\n")


__all__ = ["body_news", "body_post", "card", "feed", "post_meta", "post_page", "LANGS"]
