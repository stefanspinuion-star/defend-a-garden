"""The page shell: head, header with navigation and languages, footer."""
from __future__ import annotations

from .common import LANGS, NAV, SITE, T, e, href, page_path, play_button, prefix


def shell(lang: str, page: str, body: str) -> str:
    t, p = T[lang], prefix(lang)
    title = t["titles"][page]
    full_title = t["site_name"] if page == "index" else f'{title} · {t["site_name"]}'
    desc = t["descriptions"][page]
    canonical = f'{SITE["siteUrl"]}/{page_path(lang, page)}'.replace("/index.html", "/")
    alternates = "".join(
        f'<link rel="alternate" hreflang="{l}" href="{SITE["siteUrl"]}/{page_path(l, page)}">'.replace("/index.html", "/")
        for l in LANGS)
    nav = "".join(
        f'<a href="{href(lang, n, lang)}"{" aria-current=\"page\"" if n == page else ""}>{e(t["nav"][n])}</a>'
        for n in NAV)
    langs = "".join(
        f'<a href="{href(l, page, lang)}" hreflang="{l}" lang="{l}"{" aria-current=\"true\"" if l == lang else ""}>{l.upper()}</a>'
        for l in LANGS)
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
<meta property="og:type" content="website">
<meta property="og:title" content="{e(full_title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{SITE["siteUrl"]}/static/img/og.jpg">
<meta property="og:url" content="{canonical}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#1B1A14">
<link rel="icon" href="{p}static/img/favicon.png">
<link rel="stylesheet" href="{p}static/style.css">
</head>
<body class="page-{page}">
<a class="skip" href="#main">{e(t["skip"])}</a>
<header class="top"><div class="wrap top-inner">
  <a class="brand" href="{href(lang, 'index', lang)}"><img src="{p}static/img/icon.webp" alt="" width="36" height="36">{e(t["site_name"])}</a>
  <nav class="nav" aria-label="{e(t["nav_label"])}">{nav}</nav>
  <div class="langs" aria-label="{e(t["lang_label"])}">{langs}</div>
</div></header>
<main id="main">{body}</main>
<footer class="foot"><div class="wrap">
  <p>{play_button(lang, " btn-small")} <a href="{e(SITE["community"])}" rel="noopener">{e(t["community"])}</a> ·
  <a href="{e(SITE["discord"])}" rel="noopener">Discord</a> ·
  <a href="{e(SITE["bluesky"])}" rel="noopener">Bluesky</a> · <a href="{href(lang, 'press', lang)}">{e(t["nav"]["press"])}</a> ·
  <a href="{href(lang, 'privacy', lang)}">{e(t["titles"]["privacy"])}</a></p>
  <p class="fine">{e(t["disclaimer"])}</p>
</div></footer>
</body>
</html>
"""

