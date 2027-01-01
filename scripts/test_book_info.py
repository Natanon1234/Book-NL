#!/usr/bin/env python3
"""The website's wording must come from book-info.tex."""
import html
import re
import tempfile
import unittest
from pathlib import Path

import book_info
import inject_site_nav


class BookInfoTest(unittest.TestCase):
    def test_every_value_is_read_from_latex(self):
        source = book_info.SOURCE.read_text(encoding="utf-8").replace("{Book NL}", r"{Notes \& Cases}")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "book-info.tex"
            path.write_text(source, encoding="utf-8")
            self.assertEqual(book_info.load(path)["shortname"], "Notes & Cases")

    def test_a_missing_value_is_named(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "book-info.tex"
            path.write_text(r"\newcommand{\booktitle}{T}", encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "bookfooter"):
                book_info.load(path)

    def test_footer_uses_the_latex_text(self):
        footer = inject_site_nav.footer()
        visible_text = html.unescape(re.sub(r"<[^>]+>", "", footer))
        self.assertIn(inject_site_nav.INFO["footernote"], visible_text)
        self.assertIn("CC-BY-SA licence", visible_text)
        self.assertIn(
            f'href="{html.escape(inject_site_nav.INFO["licenceurl"], quote=True)}"', footer
        )
        self.assertIn('href="mailto:natanonkitti@gmail.com"', footer)


if __name__ == "__main__":
    unittest.main()
