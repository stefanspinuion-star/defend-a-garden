"""Site build checks: every page in every language, links resolve, guards clean.  python -m unittest discover -s tests"""
from __future__ import annotations

import re
import sys
import tempfile
import unittest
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

    def test_every_page_in_every_language(self):
        for lang in build.LANGS:
            for page in build.PAGES:
                self.assertIn(build.page_path(lang, page), self.pages, (lang, page))

    def test_internal_links_resolve(self):
        for rel, html in self.pages.items():
            if rel == "404.html":  # absolute links under the Pages base path
                continue
            for link in re.findall(r'(?:href|src)="(?!https?:|#|mailto:)([^"#?]+)', html):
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
        for lang in build.LANGS:
            html = self.pages[build.page_path(lang, "index")]
            hero = html[html.index('<section class="hero"'):html.index("</section>")]
            first, _, rest = hero.partition("<template")
            self.assertEqual(first.count("<picture"), 1)
            self.assertIn('fetchpriority="high"', first)
            self.assertEqual(rest.count("<picture"), 4)  # the other four wait for hero.js
            self.assertRegex(hero, r'<button class="hero-pause"[^>]*aria-pressed="false"')
        first_img = re.search(r'srcset="([^"]+-768\.avif) 768w', self.pages["index.html"]).group(1)
        self.assertLessEqual((self.out / first_img).stat().st_size, 150 * 1024)
        phone = re.search(r'srcset="([^"]+-m\.avif)"', self.pages["index.html"]).group(1)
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
             ("muted", "panel-solid", 4.5), ("night", "amber", 4.5), ("night", "honey", 4.5), ("night", "leaf", 4.5)]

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


class GuardTest(unittest.TestCase):
    def test_card_number_caught(self):
        self.assertTrue(guards.card_numbers("pay to 4111 1111 1111 1111 please"))
        self.assertTrue(guards.card_numbers("4111-1111-1111-1111"))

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
