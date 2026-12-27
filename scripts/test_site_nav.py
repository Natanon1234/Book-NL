#!/usr/bin/env python3
"""Regression checks for root-relative navigation generation."""
from __future__ import annotations

import unittest

from inject_site_nav import EDITOR_NOTE, breadcrumb, ensure_utf8_charset, footer, head_script, header, page_trail, pager, root_prefix, secure_blank_target_links


class SiteNavigationTests(unittest.TestCase):
    def test_root_page_prefix_is_empty(self):
        self.assertEqual(root_prefix("chapter1.html"), "")

    def test_missing_utf8_charset_is_inserted_without_duplicating_existing_one(self):
        source = "<html><head><title>Chapter</title></head><body></body></html>"
        result = ensure_utf8_charset(source)
        self.assertIn('<meta charset="utf-8">', result)
        self.assertEqual(result.count("charset="), 1)
        already_encoded = '<html><head><meta charset="utf-8"><title>Chapter</title></head></html>'
        self.assertEqual(ensure_utf8_charset(already_encoded), already_encoded)

    def test_blank_target_links_keep_existing_rel_and_protect_the_opener(self):
        source = (
            '<a href="https://example.test" target="_blank">External</a>'
            "<a rel='nofollow' target='_blank' href='https://reference.test'>Reference</a>"
            '<a href="/same-tab" target="_self">Same tab</a>'
        )
        result = secure_blank_target_links(source)
        self.assertIn('target="_blank" rel="noopener noreferrer"', result)
        self.assertIn('rel="nofollow noopener noreferrer"', result)
        self.assertIn('target="_self"', result)
        self.assertEqual(secure_blank_target_links(result), result)

    def test_nested_page_prefix_returns_to_site_root(self):
        self.assertEqual(root_prefix("appendices/review/chapter.html"), "../../")

    def test_nested_header_links_return_to_shared_site_root(self):
        html = header("../../")
        self.assertIn('href="../../index.html"', html)
        self.assertIn('href="../../search.html"', html)
        self.assertIn('href="../../Book-NL.pdf"', html)
        self.assertIn('action="../../search.html"', html)

    def test_trail_shows_appendix_and_chapter(self):
        def entry(level, number, title, page, anchor=""):
            return dict(level=level, number=number, title=title, page=page, anchor=anchor)
        entries = [
            entry("chapter", "2", "General Principles", "one.html"),
            entry("part", "D", "Topic Reviews", "d1.html", "#d"),
            entry("chapter", "D1", "Heart", "d1.html", "#d1"),
            entry("chapter", "D2", "Kidney", "d2.html", "#d2"),
        ]
        self.assertEqual([x[0] for x in page_trail(entries, "one.html")], ["2 General Principles"])
        self.assertEqual([x[0] for x in page_trail(entries, "d1.html")], ["D Topic Reviews", "D1 Heart"])
        self.assertEqual([x[0] for x in page_trail(entries, "d2.html")], ["D Topic Reviews", "D2 Kidney"])
        self.assertIn('<span aria-current="page">D2 Kidney</span>', header("../", page_trail(entries, "d2.html")))

    def test_footer_has_human_disclaimer_and_useful_links(self):
        html = footer()
        self.assertIn('href="https://github.com/Natanon1234"', html)
        self.assertIn('href="https://creativecommons.org/licenses/by-sa/4.0/"', html)
        self.assertIn('href="https://github.com/Natanon1234/Book-NL/issues/new"', html)
        self.assertIn("Made by", html)
        self.assertIn("for exam revision, not clinical guidance", html)
        self.assertIn("attribution under the same terms", html)

    def test_footer_links_rebase_on_nested_pages(self):
        html = footer("../../")
        self.assertIn('href="../../index.html"', html)
        self.assertIn('href="../../downloads.html"', html)
        self.assertIn('href="../../Book-NL.pdf"', html)

    def test_breadcrumbs_use_accessible_ordered_list_and_current_page(self):
        html = breadcrumb([("Appendix D", "appendices.html#d"), ("D14 Neuroscience", "d14.html")], "../../")
        self.assertIn('<nav class="crumbs" aria-label="Breadcrumb"><ol>', html)
        self.assertIn('href="../../appendices.html#d"', html)
        self.assertIn('<span aria-current="page">D14 Neuroscience</span>', html)
        self.assertTrue(html.endswith("</ol></nav>"))

    def test_saved_theme_and_layout_are_applied_before_drawing(self):
        self.assertIn("booknl-theme", head_script())
        self.assertIn("booknl-toc", head_script())

    def test_editor_notes_are_restyled_but_other_bold_text_is_not(self):
        self.assertTrue(EDITOR_NOTE.search("<b>[Accuracy check: a <i>b</i> [c] d.]</b>"))
        self.assertFalse(EDITOR_NOTE.search("<b>[illegible]</b> <b>[Editorial</b>"))

    def test_nested_page_loads_root_shared_script(self):
        self.assertIn('src="../../site.js" defer', head_script("../../"))

    def test_existing_nested_header_links_and_assets_are_rebased(self):
        from inject_site_nav import rebase_existing_page_links
        source = (
            '<link rel="stylesheet" href="booknl.css">'
            '<script src="site.js" defer></script>'
            '<header><a href="index.html">Home</a>'
            '<a href="search.html">Search</a><a href="Book-NL.pdf">PDF</a>'
            '<form action="search.html"></form></header>'
        )
        result = rebase_existing_page_links(source, "../../")
        for expected in (
            'href="../../booknl.css"',
            'src="../../site.js"',
            'href="../../index.html"',
            'href="../../search.html"',
            'href="../../Book-NL.pdf"',
            'action="../../search.html"',
        ):
            self.assertIn(expected, result)

    def test_pager_links_are_relative_to_nested_page(self):
        order = {
            "chapters/a.html": {"number": "D1", "title": "One", "level": "chapter"},
            "chapters/b.html": {"number": "D2", "title": "Two", "level": "chapter"},
        }
        html = pager(order, "chapters/b.html", "../")
        self.assertIn('href="../chapters/a.html"', html)
        self.assertIn('href="../index.html"', html)
        self.assertNotIn("{prefix}", html)


if __name__ == "__main__":
    unittest.main()
