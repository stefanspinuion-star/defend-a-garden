"""Site build checks: every page in every language, links resolve, guards clean.  python -m unittest discover -s tests"""
from __future__ import annotations

import re
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import build  # noqa: E402
from sitegen import guards  # noqa: E402


class BuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "docs"
        cls.urls = build.build(out=cls.out)
        cls.pages = {str(f.relative_to(cls.out)).replace("\\", "/"): f.read_text("utf-8") for f in cls.out.rglob("*.html")}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_no_empty_files(self):
        """18.12.2026: a 0-byte near-golden-1280.webp went live and the scene lost its near layer."""
        empty = [str(f.relative_to(self.out)) for f in self.out.rglob("*") if f.is_file() and f.stat().st_size == 0
                 and f.name != ".nojekyll"]
        self.assertEqual(empty, [])

    def test_every_page_in_every_language(self):
        for lang in build.LANGS:
            for page in build.PAGES:
                self.assertIn(build.page_path(lang, page), self.pages, (lang, page))

    def test_internal_links_resolve(self):
        for rel, html in self.pages.items():
            if rel == "404.html":  # absolute links under the Pages base path
                continue
            for link in re.findall(r'(?<![\w-])(?:href|src)="(?!https?:|#|mailto:)([^"#?]+)', html):
                target = (self.out / rel).parent / link
                self.assertTrue(target.resolve().exists(), f"{rel}: {link}")

    def test_guards_clean(self):
        for rel, html in self.pages.items():
            self.assertEqual(guards.check_page(html, rel), [])

    def test_srcset_files_exist(self):
        for rel, html in self.pages.items():
            if rel == "404.html":
                continue
            for srcset in re.findall(r'srcset="([^"]+)"', html):
                for part in srcset.split(","):
                    url = part.strip().split(" ")[0]
                    self.assertTrue(((self.out / rel).parent / url).resolve().exists(), f"{rel}: {url}")

    def test_hero(self):
        """The hero is the layered scene: golden and night pictures of four depths, every file in the manifest exists."""
        for lang in build.LANGS:
            html = self.pages[build.page_path(lang, "index")]
            hero = html[html.index('<section class="hero"'):html.index("</section>")]
            self.assertEqual(hero.count('class="layer'), 10)  # sky, far, mid_off, mid, near golden + the same at night
            self.assertEqual(hero.count('class="layer lit"'), 2)
            self.assertEqual(hero.count('fetchpriority="high"'), 2)  # the sky and the island frame; the night waits
            self.assertIn('loading="lazy" fetchpriority="low"', hero)
            self.assertIn('role="img"', hero)
        golden_mid = re.search(r'srcset="([^"]+/mid_off-golden-1920\.avif)"', self.pages["index.html"]).group(1)
        self.assertLessEqual((self.out / golden_mid).stat().st_size, 200 * 1024)
        phone = re.search(r'srcset="([^"]+/mid_off-golden-m\.avif)"', self.pages["index.html"]).group(1)
        self.assertLessEqual((self.out / phone).stat().st_size, 150 * 1024)

    def test_content_has_no_card_number(self):
        for f in (ROOT / "content").rglob("*.json"):
            self.assertEqual(guards.check_text(f.read_text("utf-8"), f.name), [])


def _lum(hex_: str) -> float:
    rgb = [int(hex_[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4 for c in rgb]
    return .2126 * lin[0] + .7152 * lin[1] + .0722 * lin[2]


def contrast(a: str, b: str) -> float:
    hi, lo = sorted((_lum(a), _lum(b)), reverse=True)
    return (hi + .05) / (lo + .05)


class LookTest(unittest.TestCase):
    css = (ROOT / "static" / "style.css").read_text("utf-8")
    tokens = dict(re.findall(r"--([a-z-]+):\s*(#[0-9A-Fa-f]{6})", css))
    # text colour, background, minimum ratio (WCAG AA: 4.5 body text)
    PAIRS = [("cream", "night", 4.5), ("honey", "night", 4.5), ("muted", "night", 4.5), ("cream", "panel-solid", 4.5),
             ("muted", "panel-solid", 4.5), ("night", "amber", 4.5), ("night", "honey", 4.5), ("night", "leaf", 4.5),
             # the home page's sky (look A) under cream and honey text, the story page's ink on paper
             ("cream", "dusk", 4.5), ("honey", "dusk", 4.5), ("muted", "dusk", 4.5), ("cream", "plum", 4.5),
             ("honey", "plum", 4.5), ("muted", "plum", 4.5), ("ink", "paper", 4.5), ("ink-red", "paper", 4.5)]

    def test_palette_contrast(self):
        for fg, bg, need in self.PAIRS:
            ratio = contrast(self.tokens[fg], self.tokens[bg])
            self.assertGreaterEqual(ratio, need, f"{fg} on {bg}: {ratio:.2f}")

    def test_no_cream_on_leaf_or_amber(self):
        for rule in re.findall(r"\{[^}]*\}", self.css):
            if "color: var(--cream)" in rule:
                self.assertNotRegex(rule, r"background(-color)?:\s*var\(--(leaf|amber)\)", rule)

    def test_reduced_motion_stops_the_light(self):
        self.assertRegex(self.css, r"prefers-reduced-motion: reduce\)\s*\{[^@]*body::before \{ animation: none")

    def test_fonts_self_hosted(self):
        for f in re.findall(r"url\((fonts/[^)]+)\)", self.css):
            self.assertTrue((ROOT / "static" / f).exists(), f)


class PostTest(unittest.TestCase):
    """A template-v2 post next to the real ones: its own page in every language, Discord and Play, a valid feed."""

    @classmethod
    def setUpClass(cls):
        import json
        import xml.etree.ElementTree as ET
        cls.ET = ET
        post = json.loads((ROOT / "tests" / "data" / "post_v2.json").read_text("utf-8"))
        cls.saved = build.NEWS
        build.NEWS = [post] + list(build.NEWS)
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "docs"
        build.build(out=cls.out)

    @classmethod
    def tearDownClass(cls):
        build.NEWS = cls.saved
        cls.tmp.cleanup()

    def test_post_page(self):
        for lang in build.LANGS:
            html = (self.out / build.page_path(lang, "news/test-fish")).read_text("utf-8")
            self.assertIn('<meta property="og:type" content="article">', html)
            self.assertIn("static/img/pier.webp", html)
            self.assertRegex(html, r'<details class="fixes"><summary>[^<]+\(2\)</summary>')
            self.assertIn(build.SITE["discord"], html)
            self.assertIn("btn-play", html)
            self.assertIn('<div class="was-now">', html)
            self.assertIn(f"{lang}: Fishing is fixed", html)

    def test_feed(self):
        for lang in build.LANGS:
            root = self.ET.parse(self.out / build.page_path(lang, "feed").replace(".html", ".xml")).getroot()
            items = root.findall("./channel/item")
            self.assertLessEqual(len(items), 10)
            self.assertIn("test-fish", items[0].find("link").text)

    def test_old_anchor_kept(self):
        self.assertIn('id="test-fish"', (self.out / "news.html").read_text("utf-8"))


class ThanksTest(unittest.TestCase):
    def test_no_ways_no_page(self):
        from sitegen import thanks
        with tempfile.TemporaryDirectory() as tmp, unittest.mock.patch.dict(thanks.DONATE, {}, clear=True):
            out = Path(tmp) / "docs"
            build.build(out=out)
            self.assertFalse((out / "thanks.html").exists())
            self.assertNotIn("thanks.html", (out / "index.html").read_text("utf-8"))

    def test_filled_ways_only(self):
        from sitegen import thanks
        ways = {"kofi": "https://ko-fi.com/example", "iban": "MD24AG000225100013104168"}
        with tempfile.TemporaryDirectory() as tmp, unittest.mock.patch.dict(thanks.DONATE, ways, clear=True):
            out = Path(tmp) / "docs"
            build.build(out=out)
            for lang in build.LANGS:
                html = (out / build.page_path(lang, "thanks")).read_text("utf-8")
                self.assertIn("https://ko-fi.com/example", html)
                self.assertIn('data-copy="MD24AG000225100013104168"', html)
                self.assertNotIn('class="qr"', html)
                self.assertEqual(guards.check_page(html, lang), [])
            self.assertIn('href="thanks.html"', (out / "index.html").read_text("utf-8"))


class LoreTest(unittest.TestCase):
    """Chapters beyond chapterLive never print; secret answers sit inside <details>; empty lore makes no pages."""

    def build_with(self, story, secrets):
        from sitegen import lore
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        out = Path(tmp.name) / "docs"
        live = lore.LIVE
        with unittest.mock.patch.object(lore, "STORY", [c for c in story if c["ch"] <= live]), \
             unittest.mock.patch.object(lore, "SECRETS", [x for x in secrets if x["ch"] <= live]):
            build.build(out=out)
        return out, live

    def test_spoiler_safe(self):
        loc = lambda word: {l: {"title": f"{word} title", "text": [f"{word} opens", "more"], "hint": f"{word} hint",
                                "answer": f"{word} answer"} for l in build.LANGS}
        from sitegen import lore
        story = [{"ch": n, **loc(f"chapter{n}")} for n in range(1, lore.LIVE + 2)]
        secrets = [{"id": f"s{n}", "ch": n, **loc(f"secret{n}")} for n in range(1, lore.LIVE + 2)]
        out, live = self.build_with(story, secrets)
        for lang in build.LANGS:
            st = (out / build.page_path(lang, "story")).read_text("utf-8")
            se = (out / build.page_path(lang, "secrets")).read_text("utf-8")
            self.assertNotIn(f"chapter{live + 1}", st)
            self.assertNotIn(f"secret{live + 1}", se)
            self.assertIn("<details class=\"chapter card\">", st)  # chapter 2 folded
            for n in range(1, live + 1):
                self.assertRegex(se, rf"<details><summary>[^<]+</summary><p>secret{n} answer</p></details>")
            home = (out / build.page_path(lang, "index")).read_text("utf-8")
            self.assertIn("chapter1 opens", home)
            self.assertIn(build.page_path(lang, "story").split("/")[-1], home)

    def test_empty_lore_no_pages(self):
        out, _ = self.build_with([], [])
        self.assertFalse((out / "story.html").exists())
        self.assertNotIn('id="lore"', (out / "index.html").read_text("utf-8"))


class AlmanacTest(unittest.TestCase):
    def test_from_game_data(self):
        import json
        from sitegen import almanac
        data = json.loads((ROOT / "tests" / "data" / "almanac.json").read_text("utf-8"))
        with tempfile.TemporaryDirectory() as tmp, unittest.mock.patch.object(almanac, "DATA", data):
            out = Path(tmp) / "docs"
            urls = build.build(out=out)
            for lang in build.LANGS:
                html = (out / build.page_path(lang, "almanac")).read_text("utf-8")
                count = sum(len(data[s]) for s in almanac.SECTIONS)
                self.assertEqual(html.count('class="card alm"'), count)
                self.assertNotIn('id="craft"', html)  # empty section hidden
                home = (out / build.page_path(lang, "index")).read_text("utf-8")
                self.assertEqual(home.count('class="card alm"'), 3)
            self.assertIn("grows in 3 min", (out / "almanac.html").read_text("utf-8"))
            self.assertIn("6 picks per seed", (out / "almanac.html").read_text("utf-8"))
            self.assertTrue(any(u.endswith("/almanac.html") for u in urls))

    def test_no_data_no_page(self):
        from sitegen import almanac
        with tempfile.TemporaryDirectory() as tmp, unittest.mock.patch.object(almanac, "DATA", {}):
            out = Path(tmp) / "docs"
            build.build(out=out)
            self.assertFalse((out / "almanac.html").exists())


class BuildGuardTest(unittest.TestCase):
    def test_build_refuses_non_https_link_in_content(self):
        with unittest.mock.patch.object(build, "NEWS", [dict(build.NEWS[0], discord="javascript:x")]), \
                tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SystemExit):
                build.build(out=Path(tmp) / "docs")


class HomeStoreTest(unittest.TestCase):
    def test_home_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "docs"
            build.build(out=out)
            html = (out / "index.html").read_text("utf-8")
            marks = ['class="hero"', 'class="card news"', 'class="wrap story"', 'class="wrap cta"']
            pos = [html.index(m) for m in marks]
            self.assertEqual(pos, sorted(pos))
            self.assertNotIn('class="gallery"', html)

    def test_ugc_block(self):
        item = {"key": "lantern", "id": 123, "price": 75, "img": "icon.webp"}
        words = {"name": "Fennick's lantern", "what": "On your back"}
        with tempfile.TemporaryDirectory() as tmp, \
                unittest.mock.patch.dict(build.SITE, {"ugc": [item]}), \
                unittest.mock.patch.dict(build.T["en"], {"ugc": {"lantern": words}}), \
                unittest.mock.patch.dict(build.T["ro"], {"ugc": {"lantern": words}}), \
                unittest.mock.patch.dict(build.T["ru"], {"ugc": {"lantern": words}}):
            out = Path(tmp) / "docs"
            build.build(out=out)
            html = (out / "store.html").read_text("utf-8")
            self.assertIn("https://www.roblox.com/catalog/123", html)
            self.assertIn("75 R$", html)
        self.assertNotIn('id="ugc"', self.empty_store())

    def empty_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "docs"
            build.build(out=out)
            return (out / "store.html").read_text("utf-8")


class GuardTest(unittest.TestCase):
    def test_card_number_caught(self):
        self.assertTrue(guards.card_numbers("pay to 4111 1111 1111 1111 please"))
        self.assertTrue(guards.card_numbers("4111-1111-1111-1111"))

    def test_card_number_evasions_caught(self):
        for text in ("4111  1111  1111  1111", "4111\u00a01111\u00a01111\u00a01111", "4111.1111.1111.1111",
                     "4111&nbsp;1111&nbsp;1111&nbsp;1111", "card4111111111111111"):
            self.assertTrue(guards.card_numbers(text), text)
        self.assertTrue(guards.check_json('{"a": "4111\\u00a01111\\u00a01111\\u00a01111"}', "x"))

    def test_spaced_iban_is_not_a_card(self):
        for n in range(100):  # many IBANs: none may trip the card check
            iban = f"MD{n:02d}AG00{n:04d}{n * 7919 % 10**12:012d}"
            spaced = " ".join(iban[i:i + 4] for i in range(0, 24, 4))
            self.assertFalse(guards.card_numbers(spaced), spaced)

    def test_urls_https_only(self):
        self.assertTrue(guards.check_url("javascript:alert(1)", "x"))
        self.assertFalse(guards.check_url("https://ko-fi.com/x", "x"))

    def test_ids_and_iban_pass(self):
        self.assertFalse(guards.card_numbers("game 109195400982131 pass 2067307731"))  # not Luhn-valid ids
        self.assertFalse(guards.card_numbers("MD24AG000225100013104168"))  # IBAN is letters+digits, not a bare run
        self.assertTrue(guards.IBAN_MD.fullmatch("MD24AG000225100013104168"))

    def test_page_guards(self):
        bad = '<script src="https://cdn.x/y.js"></script><link rel="stylesheet" href="//fonts.g/c"><iframe></iframe><img src="a.gif">'
        self.assertEqual(len(guards.check_page(bad, "x")), 7)  # script, css, iframe, gif, img without alt/width/height
        self.assertEqual(guards.check_page('<img src="a.webp" alt="" width="1" height="1">', "x"), [])


if __name__ == "__main__":
    unittest.main()
