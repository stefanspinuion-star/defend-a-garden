"""The page shell: head, header with navigation and languages, footer."""
from __future__ import annotations

from . import almanac, lore, thanks
from .common import LANGS, NAV, SITE, T, e, href, page_path, play_button, prefix


def shell(lang: str, page: str, body: str, meta: dict | None = None) -> str:
    """A whole page. `page` may sit in a folder ("news/<id>"); `meta` overrides title, desc, image (URL from the
    site root) and og type for pages that are not in the i18n tables (posts)."""
    t, p = T[lang], prefix(lang, page)
    section = page.split("/")[0]
    meta = meta or {}
    title = meta.get("title") or t["titles"][page]
    full_title = t["site_name"] if page == "index" else f'{title} · {t["site_name"]}'
    desc = meta.get("desc") or t["descriptions"][page]
    image = meta.get("image") or "static/img/og.jpg"
    feed = f'{prefix(lang, page)}{page_path(lang, "feed").replace(".html", ".xml")}'
    canonical = f'{SITE["siteUrl"]}/{page_path(lang, page)}'.replace("/index.html", "/")
    alternates = "".join(
        f'<link rel="alternate" hreflang="{l}" href="{SITE["siteUrl"]}/{page_path(l, page)}">'.replace("/index.html", "/")
        for l in LANGS)
    nav = "".join(
        f'<a href="{href(lang, n, lang, page)}"{" aria-current=\"page\"" if n == section else ""}>{e(t["nav"][n])}</a>'
        for n in NAV[:2] + (['story'] if lore.STORY else []) + (['almanac'] if almanac.enabled() else []) + NAV[2:])
    langs = "".join(
        f'<a href="{href(l, page, lang, page)}" hreflang="{l}" lang="{l}"{" aria-current=\"true\"" if l == lang else ""}>{l.upper()}</a>'
        for l in LANGS)
    thanks_link = (f' <a href="{href(lang, "thanks", lang, page)}">{e(t["titles"]["thanks"])}</a>'
                   if thanks.enabled() else "")
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full_title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canonical}">
{alternates}
<link rel="alternate" hreflang="x-default" href="{SITE["siteUrl"]}/{page_path(LANGS[0], page)}">
<meta property="og:type" content="{meta.get("type", "website")}">
<meta property="og:title" content="{e(full_title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{SITE["siteUrl"]}/{image}">
<link rel="alternate" type="application/rss+xml" title="{e(t["site_name"])}" href="{feed}">
<meta property="og:url" content="{canonical}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#1B1A14">
<meta name="color-scheme" content="dark">
<link rel="icon" href="{p}static/img/favicon.png">
<link rel="stylesheet" href="{p}static/style.css">
</head>
<body class="page-{page}">
<a class="skip" href="#main">{e(t["skip"])}</a>
<header class="top"><div class="wrap top-inner">
  <a class="brand" href="{href(lang, 'index', lang, page)}"><img src="{p}static/img/icon.webp" alt="" width="36" height="36">{e(t["site_name"])}</a>
  <nav class="nav" aria-label="{e(t["nav_label"])}">{nav}</nav>
  <div class="langs" aria-label="{e(t["lang_label"])}">{langs}</div>
</div></header>
<main id="main">{body}</main>
<footer class="foot"><div class="wrap">
  <p>{play_button(lang, " btn-small")} <a href="{e(SITE["community"])}" rel="noopener">{e(t["community"])}</a>
  <a href="{e(SITE["discord"])}" rel="noopener">Discord</a>
  <a href="{e(SITE["bluesky"])}" rel="noopener">Bluesky</a> <a href="{href(lang, 'press', lang, page)}">{e(t["nav"]["press"])}</a>
  <a href="{href(lang, 'privacy', lang, page)}">{e(t["titles"]["privacy"])}</a>{thanks_link}</p>
  <p class="fine">{e(t["disclaimer"])}</p>
</div></footer>
</body>
</html>
"""

