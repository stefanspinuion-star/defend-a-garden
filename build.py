"""Build the Defend a Garden website into docs/ (GitHub Pages serves that folder).

Standard library only. Content lives in content/: site.json (links, ids, prices), i18n/<lang>.json (every
visible string) and news.json (devlog entries in every language). Run:  python build.py
Each language is a folder (English at the root), pages link relatively so the site works under any path.
"""
from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

from sitegen.common import (CONTENT, LANGS, NAV, NEWS, OUT, PAGES, ROOT, SITE, T, e, fmt_date, href, page_path,
                            paras, play_button, prefix, rich)
from sitegen import almanac, guards, lore, posts, thanks
from sitegen.scene import scene
from sitegen.look import shell


# ---------------------------------------------------------------- page bodies

def body_index(lang: str) -> str:
    t, p = T[lang], prefix(lang)
    features = "".join(
        f'<article class="card feature"><h3>{e(f["title"])}</h3><p>{rich(f["text"])}</p></article>'
        for f in t["features"])
    latest = "".join(posts.card(n, lang) for n in NEWS[:3])
    return f"""
<section class="hero">
  {scene(t["hero_alt"], p)}
  {lanterns(t, p)}
  <div class="hero-inner wrap">
    <p class="eyebrow">{e(t["hero_eyebrow"])}</p>
    <h1>{e(t["hero_title"])}</h1>
    <p class="lede">{e(t["hero_lede"])}</p>
    <div class="actions">{play_button(lang)}
      <a class="btn btn-ghost" href="{href(lang, 'news', lang)}">{e(t["hero_secondary"])}</a></div>
    <p class="fine">{e(t["hero_fine"])}</p>
    <p class="plaque" hidden data-src="{p}stats.json" data-playing="{e(t["plaque_playing"])}" data-visits="{e(t["plaque_visits"])}"><span></span></p>
    <script src="{p}static/js/stats.js" defer></script>
  </div>
</section>
<div class="dusk-run">
<div class="night-sky" aria-hidden="true"><span class="moon"></span><span class="fireflies">{"<i></i>" * 12}</span></div>
<section class="wrap">
  <div class="section-head"><h2>{e(t["latest_title"])}</h2>
    <a href="{href(lang, 'news', lang)}">{e(t["all_news"])} →</a></div>
  <div class="news-list">{latest}</div>
</section>
<section class="wrap story">
  <h2>{e(t["story_title"])}</h2>
  {paras(t["story"])}
</section>
<section class="wrap">
  <h2>{e(t["features_title"])}</h2>
  <div class="grid3">{features}</div>
</section>
{almanac.teaser(lang)}
{lore.teaser(lang)}
<section class="wrap cta">
  <h2>{e(t["cta_title"])}</h2>
  <p>{rich(t["cta_text"])}</p>
  <div class="actions">{play_button(lang)}
    <a class="btn btn-ghost" href="{e(SITE["community"])}" rel="noopener">{e(t["community"])}</a>
    <a class="btn btn-ghost" href="{e(SITE["discord"])}" rel="noopener">Discord</a>
    <a class="btn btn-ghost" href="{e(SITE["bluesky"])}" rel="noopener">Bluesky</a></div>
</section>
</div>"""


def lanterns(t: dict, p: str) -> str:
    """Three lanterns hanging over the hero that a tap lights (static/js/lanterns.js); hidden without JavaScript."""
    lamps = "".join(f'<button class="lantern" type="button" aria-pressed="false" aria-label="{e(t["lantern_label"])}"></button>'
                    for _ in range(3))
    return (f'<div class="lanterns" hidden data-done="{e(t["lantern_done"])}"><p class="lantern-hint">{e(t["lantern_hint"])}</p>'
            f'{lamps}</div><script src="{p}static/js/lanterns.js" defer></script>')


def ugc_block(lang: str) -> str:
    """Avatar items made for the game, shown with their Robux price and a link to their Roblox page. Nothing is sold here."""
    items = SITE.get("ugc") or []
    if not items:
        return ""
    t, p = T[lang], prefix(lang)
    cards = "".join(
        f'<article class="card pass"><img src="{p}static/img/{e(u["img"])}" alt="" width="96" height="96" loading="lazy">'
        f'<div><h3>{e(t["ugc"][u["key"]]["name"])}</h3><p>{rich(t["ugc"][u["key"]]["what"])}</p>'
        f'<p class="price">{int(u["price"])} R$</p>'
        f'<a class="btn btn-small" href="https://www.roblox.com/catalog/{int(u["id"])}" rel="noopener">{e(t["view_on_roblox"])}</a></div></article>'
        for u in items)
    return f'<section class="wrap" id="ugc"><h2>{e(t["ugc_title"])}</h2><p>{rich(t["ugc_lede"])}</p><div class="grid2">{cards}</div></section>'


def body_store(lang: str) -> str:
    t, p = T[lang], prefix(lang)
    passes = []
    for ps in SITE["passes"]:
        loc = t["passes"][ps["key"]]
        passes.append(
            f'<article class="card pass"><img src="{p}static/img/{ps["img"]}" alt="" width="96" height="96" loading="lazy">'
            f'<div><h3>{e(loc["name"])}</h3><p>{rich(loc["what"])}</p>'
            f'<p class="free">{e(t["free_path"])}: {rich(loc["free"])}</p>'
            f'<p class="price">{int(ps["price"])} R$</p>'
            f'<a class="btn btn-small" href="https://www.roblox.com/game-pass/{int(ps["id"])}" rel="noopener">'
            f'{e(t["view_on_roblox"])}</a></div></article>')
    products = "".join(
        f'<li><strong>{e(t["products"][pr["key"]]["name"])}</strong> — {pr["price"]} R$. '
        f'{rich(t["products"][pr["key"]]["what"])}</li>'
        for pr in SITE["products"])
    return f"""
<section class="wrap page-head"><h1>{e(t["store_title"])}</h1><p class="lede">{rich(t["store_lede"])}</p></section>
<section class="wrap"><div class="grid2">{''.join(passes)}</div></section>
{ugc_block(lang)}
<section class="wrap"><h2>{e(t["products_title"])}</h2><p>{rich(t["products_lede"])}</p><ul class="plain">{products}</ul>
<p class="fine">{rich(t["store_fine"])}</p></section>"""


def body_roadmap(lang: str) -> str:
    t = T[lang]
    rows = []
    for r in SITE["roadmap"]:
        loc = t["roadmap_items"][r["key"]]
        when = fmt_date(r["date"], lang) if r.get("date") else ""  # the badge already says the status
        rows.append(f'<li class="rm rm-{r["status"]}">' + (f'<span class="rm-when">{e(when)}</span>' if when else "") +
                    f'<span class="rm-badge">{e(t["status"][r["status"]])}</span>'
                    f'<h3>{e(loc["title"])}</h3><p>{rich(loc["text"])}</p></li>')
    return f"""
<section class="wrap page-head"><h1>{e(t["roadmap_title"])}</h1><p class="lede">{rich(t["roadmap_lede"])}</p></section>
<section class="wrap"><ol class="roadmap">{''.join(rows)}</ol></section>"""


def body_codes(lang: str) -> str:
    t = T[lang]
    active = [c for c in SITE["codes"] if c.get("active")]
    if active:
        lis = "".join(f'<li><code>{e(c["code"])}</code> — {e(c[lang])}</li>' for c in active)
        listing = f'<ul class="codes">{lis}</ul>'
    else:
        listing = f'<p class="card empty">{rich(t["codes_none"])}</p>'
    return f"""
<section class="wrap page-head"><h1>{e(t["codes_title"])}</h1><p class="lede">{rich(t["codes_lede"])}</p>
<p class="fine">{e(t["codes_checked"])}: {fmt_date(SITE["codesChecked"], lang)}</p></section>
<section class="wrap">{listing}<h2>{e(t["codes_how_title"])}</h2><ol class="plain">{''.join(f'<li>{rich(s)}</li>' for s in t["codes_how"])}</ol></section>"""


def body_press(lang: str) -> str:
    t, p = T[lang], prefix(lang)
    facts = "".join(f"<dt>{e(k)}</dt><dd>{rich(v)}</dd>" for k, v in t["press_facts"])
    shots = "".join(
        f'<a href="{p}static/press/{s}.jpg"><img src="{p}static/img/{s}.webp" alt="" loading="lazy" width="1216" height="684"></a>'
        for s in SITE["pressShots"])
    return f"""
<section class="wrap page-head"><h1>{e(t["press_title"])}</h1><p class="lede">{rich(t["press_lede"])}</p></section>
<section class="wrap grid2 press">
  <div><h2>{e(t["press_facts_title"])}</h2><dl class="facts">{facts}</dl></div>
  <div><h2>{e(t["press_about_title"])}</h2>{paras(t["press_about"])}
  <h2>{e(t["press_features_title"])}</h2><ul class="plain">{''.join(f'<li>{rich(x)}</li>' for x in t["press_features"])}</ul></div>
</section>
<section class="wrap"><h2>{e(t["press_images_title"])}</h2><p>{rich(t["press_images_text"])}</p>
  <div class="gallery">{shots}</div>
  <p><a class="btn btn-small" href="{p}static/press/icon.png">{e(t["press_icon"])}</a>
  <a class="btn btn-small btn-ghost" href="{p}static/press/hero.jpg">{e(t["press_hero"])}</a></p></section>
<section class="wrap"><h2>{e(t["press_contact_title"])}</h2><p>{rich(t["press_contact"])}</p></section>"""


def body_privacy(lang: str) -> str:
    t = T[lang]
    return f"""
<section class="wrap page-head"><h1>{e(t["privacy_title"])}</h1></section>
<section class="wrap prose">{paras(t["privacy"])}<p class="fine">{e(t["updated"])}: {fmt_date(SITE["privacyUpdated"], lang)}</p></section>"""


BODIES = {"almanac": almanac.body_almanac, "story": lore.body_story, "secrets": lore.body_secrets, "thanks": thanks.body_thanks, "index": body_index, "news": lambda lang: posts.body_news(lang, NEWS), "store": body_store, "roadmap": body_roadmap,
          "codes": body_codes, "press": body_press, "privacy": body_privacy}

def check_sources() -> list[str]:
    """Guards on the content before anything is written: no card numbers, only https links."""
    from sitegen import guards
    problems = []
    for f in sorted(CONTENT.rglob("*.json")):
        problems += guards.check_json(f.read_text(encoding="utf-8"), f.name)
    for key in ("playUrl", "gameUrl", "community", "bluesky", "discord"):
        problems += guards.check_url(SITE.get(key, ""), f"site.json {key}")
    problems += guards.check_url(thanks.DONATE.get("kofi", ""), "site.json donate.kofi")
    for n in NEWS:
        problems += guards.check_url(n.get("discord", ""), f"news {n['id']} discord")
    # 18.12.2026: near-golden-1280.webp reached Pages as 0 bytes and the scene lost its near layer on iPad
    problems += [f"empty file in static/: {f.relative_to(ROOT)}" for f in sorted((ROOT / "static").rglob("*"))
                 if f.is_file() and f.stat().st_size == 0]
    return problems


def build(out: Path = OUT) -> list[str]:
    problems = check_sources()
    if problems:
        sys.exit("build stopped:\n" + "\n".join(problems))
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(ROOT / "static", out / "static")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    urls = []
    for lang in LANGS:
        for page in PAGES + lore.pages() + (["almanac"] if almanac.enabled() else []) + (["thanks"] if thanks.enabled() else []):
            path = out / page_path(lang, page)
            path.parent.mkdir(parents=True, exist_ok=True)
            html = shell(lang, page, BODIES[page](lang))
            bad = guards.check_page(html, page_path(lang, page))
            if bad:
                sys.exit("build stopped:\n" + "\n".join(bad))
            path.write_text(html, encoding="utf-8")
            urls.append(f'{SITE["siteUrl"]}/{page_path(lang, page)}'.replace("/index.html", "/"))
        for n in NEWS:
            page = posts.post_page(n)
            path = out / page_path(lang, page)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(shell(lang, page, posts.body_post(n, lang), posts.post_meta(n, lang)), encoding="utf-8")
            urls.append(f'{SITE["siteUrl"]}/{page_path(lang, page)}')
        (out / page_path(lang, "feed").replace(".html", ".xml")).write_text(posts.feed(lang, NEWS), encoding="utf-8")
    t = T[LANGS[0]]
    not_found = shell(LANGS[0], "index", f"""
<section class="wrap page-head"><h1>{e(t["notfound_title"])}</h1><p class="lede">{e(t["notfound_text"])}</p>
<p><a class="btn" href="index.html">{e(t["nav"]["index"])}</a></p></section>""")
    # GitHub Pages serves 404.html at whatever path was missing, so relative links must become absolute.
    not_found = re.sub(r'(href|src)="(?!https?:|#|mailto:)', rf'\1="{SITE["basePath"]}', not_found)
    (out / "404.html").write_text(not_found, encoding="utf-8")
    (out / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
    (out / "robots.txt").write_text(f'User-agent: *\nAllow: /\nSitemap: {SITE["siteUrl"]}/sitemap.xml\n',
                                    encoding="utf-8")
    print(f"built {len(urls)} pages into {out}")
    return urls


if __name__ == "__main__":
    build()
