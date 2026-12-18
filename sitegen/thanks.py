"""The thanks page: the author's thanks to players who support the game, and the ways to do it.

Ways come from site.json -> donate {"kofi": "<link>", "miaQr": "<image in static/img>", "iban": "MD..."}; only filled
ones are shown, and with none filled the page and its footer link do not exist at all. Supporters are nicknames
from content/supporters.json, listed only with their consent. Never a card number (guards.py fails the build).
Roblox rule: no link to this page from the game or its description; the words speak to adults.
"""
from __future__ import annotations

import json
import sys

from .common import CONTENT, SITE, T, e, prefix, rich
from .guards import IBAN_MD

DONATE = {k: v for k, v in (SITE.get("donate") or {}).items() if v}
SUPPORTERS = json.loads((CONTENT / "supporters.json").read_text(encoding="utf-8"))

if DONATE.get("iban") and not IBAN_MD.fullmatch(DONATE["iban"].replace(" ", "")):
    sys.exit("site.json donate.iban is not a Moldovan IBAN (MD + 2 digits + 20 letters/digits)")


def enabled() -> bool:
    return bool(DONATE)


def body_thanks(lang: str) -> str:
    t, p = T[lang], prefix(lang)
    ways = []
    if DONATE.get("kofi"):
        ways.append(f'<article class="card way"><h3>Ko-fi</h3><p>{rich(t["thanks_kofi"])}</p>'
                    f'<a class="btn" href="{e(DONATE["kofi"])}" rel="noopener">Ko-fi</a></article>')
    if DONATE.get("miaQr"):
        ways.append(f'<article class="card way"><h3>MIA</h3><p>{rich(t["thanks_mia"])}</p>'
                    f'<img class="qr" src="{p}static/img/{e(DONATE["miaQr"])}" alt="{e(t["thanks_mia_alt"])}" width="220" height="220"></article>')
    if DONATE.get("iban"):
        iban = DONATE["iban"]
        ways.append(f'<article class="card way"><h3>IBAN</h3><p>{rich(t["thanks_iban"])}</p>'
                    f'<p class="iban"><code>{e(iban)}</code></p>'
                    f'<button class="btn btn-small copy" type="button" data-copy="{e(iban.replace(" ", ""))}" '
                    f'data-done="{e(t["thanks_copied"])}">{e(t["thanks_copy"])}</button></article>')
    names = "".join(f"<li>{e(n)}</li>" for n in SUPPORTERS)
    people = f'<ul class="supporters">{names}</ul>' if names else f'<p class="fine">{e(t["thanks_none"])}</p>'
    return f"""
<section class="wrap page-head"><h1>{e(t["thanks_title"])}</h1><div class="prose">{"".join(f"<p>{rich(x)}</p>" for x in t["thanks_text"])}</div></section>
<section class="wrap"><h2>{e(t["thanks_ways"])}</h2><div class="grid3">{"".join(ways)}</div>
<p class="fine">{rich(t["thanks_fine"])}</p></section>
<section class="wrap"><h2>{e(t["thanks_people"])}</h2>{people}</section>
<script src="{p}static/js/copy.js" defer></script>"""
