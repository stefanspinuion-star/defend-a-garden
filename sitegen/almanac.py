"""The almanac: crops, defenders, critters and crafting from the game's own data (content/almanac.json).

The file is written by RobloxProject/tools/export_almanac.luau (GROWIN) at each release; the site never edits it.
Schema (every name/text has en, ro, ru):
  {"crops":     [{"id", "name", "role", "growSec", "seedPrice", "reward", "unlockWave", "picks"?, "regrowSec"?}],
   "defenders": [{"id", "name", "text"}], "critters": [{"id", "name", "text"}], "craft": [{"id", "name", "text"}]}
No file or an empty one: no page, no home teaser.
"""
from __future__ import annotations

import json

from .common import CONTENT, T, e, href

_path = CONTENT / "almanac.json"
DATA = json.loads(_path.read_text(encoding="utf-8")) if _path.exists() else {}
SECTIONS = ("crops", "defenders", "critters", "craft")


def enabled() -> bool:
    return any(DATA.get(s) for s in SECTIONS)


def _dur(sec: int, t: dict) -> str:
    return t["alm_min"].replace("{n}", f"{sec / 60:g}") if sec >= 60 else t["alm_sec"].replace("{n}", str(sec))


def crop_facts(c: dict, lang: str) -> str:
    t = T[lang]
    facts = [t["alm_grows"].replace("{d}", _dur(c["growSec"], t)),
             t["alm_seed"].replace("{n}", str(c["seedPrice"])) if c["seedPrice"] else t["alm_free"],
             t["alm_reward"].replace("{n}", str(c["reward"]))]
    if c.get("picks"):
        facts.append(t["alm_picks"].replace("{n}", str(c["picks"])))
    facts.append(t["alm_from"].replace("{n}", str(c["unlockWave"])) if c["unlockWave"] else t["alm_start"])
    return " · ".join(e(f) for f in facts)


def entry(section: str, x: dict, lang: str) -> str:
    line = x["role"][lang] if section == "crops" else x["text"][lang]
    facts = f'<p class="facts-line">{crop_facts(x, lang)}</p>' if section == "crops" else ""
    return f'<article class="card alm" id="{e(section)}-{e(x["id"])}"><h3>{e(x["name"][lang])}</h3><p>{e(line)}</p>{facts}</article>'


def body_almanac(lang: str) -> str:
    t = T[lang]
    parts = []
    for s in SECTIONS:
        if DATA.get(s):
            parts.append(f'<section class="wrap" id="{s}"><h2>{e(t["alm_sections"][s])}</h2>'
                         f'<div class="grid3">{"".join(entry(s, x, lang) for x in DATA[s])}</div></section>')
    return f"""
<section class="wrap page-head"><h1>{e(t["titles"]["almanac"])}</h1><p class="lede">{e(t["alm_lede"])}</p></section>
{"".join(parts)}"""


def teaser(lang: str) -> str:
    if not DATA.get("crops"):
        return ""
    t = T[lang]
    cards = "".join(entry("crops", c, lang) for c in DATA["crops"][:3])
    return (f'<section class="wrap" id="almanac"><div class="section-head"><h2>{e(t["titles"]["almanac"])}</h2>'
            f'<a href="{href(lang, "almanac", lang)}">{e(t["alm_all"])} →</a></div><div class="grid3">{cards}</div></section>')
