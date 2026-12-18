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

    def test_content_has_no_card_number(self):
        for f in (ROOT / "content").rglob("*.json"):
            self.assertEqual(guards.check_text(f.read_text("utf-8"), f.name), [])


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
