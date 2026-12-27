#!/usr/bin/env python3
"""Negative tests for the additional generated-HTML semantic checks."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from validate_html_quality import audit_page, validate_site


VALID = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Example page</title></head>
<body><main><h1>Example</h1><label for="q">Search</label>
<input id="q" type="search"><a href="#top" id="top">Back to top</a>
<img src="diagram.svg" alt="A diagram"></main></body></html>"""


class HtmlQualityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "site"
        self.root.mkdir()
        self.page = self.root / "index.html"
        self.page.write_text(VALID, encoding="utf-8")
        (self.root / "chapter.html").write_text(VALID.replace("Example page", "Chapter"), encoding="utf-8")
        svg = '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10" viewBox="0 0 10 10"><rect x="1" y="1" width="8" height="8"/></svg>'
        (self.root / "diagram.svg").write_text(svg, encoding="utf-8")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def replace(self, old: str, new: str) -> None:
        self.page.write_text(self.page.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")

    def test_valid_semantic_page_passes(self) -> None:
        self.assertEqual(audit_page(self.page, self.root), [])

    def test_malformed_svg_fails_even_when_path_exists(self) -> None:
        (self.root / "diagram.svg").write_text("<svg><g></svg>", encoding="utf-8")
        self.assertTrue(any("SVG is not well-formed XML" in item for item in audit_page(self.page, self.root)))

    def test_svg_with_wrong_root_fails(self) -> None:
        (self.root / "diagram.svg").write_text("<html></html>", encoding="utf-8")
        self.assertTrue(any("does not have an <svg> root" in item for item in audit_page(self.page, self.root)))

    def test_missing_image_file_fails(self) -> None:
        (self.root / "diagram.svg").unlink()
        self.assertTrue(any("image reference 'diagram.svg' is invalid" in item for item in audit_page(self.page, self.root)))

    def test_duplicate_ids_fail(self) -> None:
        self.replace('<h1>Example</h1>', '<h1 id="top">Example</h1>')
        self.assertTrue(any("duplicate id" in item for item in audit_page(self.page, self.root)))

    def test_missing_image_alt_fails(self) -> None:
        self.replace('alt="A diagram"', '')
        self.assertTrue(any("must have an alt attribute" in item for item in audit_page(self.page, self.root)))

    def test_missing_lang_and_charset_fail(self) -> None:
        self.replace('<html lang="en">', '<html>')
        self.replace('<meta charset="utf-8">', '')
        issues = audit_page(self.page, self.root)
        self.assertTrue(any("lang attribute" in item for item in issues))
        self.assertTrue(any("UTF-8" in item for item in issues))

    def test_missing_aria_target_fails(self) -> None:
        self.replace('<main>', '<main aria-labelledby="does-not-exist">')
        self.assertTrue(any("references missing id" in item for item in audit_page(self.page, self.root)))

    def test_unsafe_javascript_url_fails(self) -> None:
        self.replace('href="#top"', 'href="javascript:alert(1)"')
        self.assertTrue(any("unsafe URL scheme" in item for item in audit_page(self.page, self.root)))

    def test_input_without_accessible_name_fails(self) -> None:
        self.replace('<label for="q">Search</label>', '')
        self.assertTrue(any("needs an associated" in item for item in audit_page(self.page, self.root)))

    def test_blank_target_without_safe_rel_fails(self) -> None:
        self.replace('href="#top"', 'href="#top" target="_blank"')
        self.assertTrue(any("noopener noreferrer" in item for item in audit_page(self.page, self.root)))

    def test_invalid_utf8_fails(self) -> None:
        self.page.write_bytes(VALID.encode("utf-8") + b"\xff")
        self.assertTrue(any("invalid UTF-8" in item for item in audit_page(self.page, self.root)))

    def test_site_validator_fails_on_any_bad_page(self) -> None:
        self.replace('<html lang="en">', '<html>')
        self.assertTrue(validate_site(self.root))


if __name__ == "__main__":
    unittest.main()
