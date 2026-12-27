#!/usr/bin/env python3
"""Regression checks for root-relative navigation generation."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from inject_site_nav import (EDITOR_NOTE, breadcrumb, contents_tree, ensure_utf8_charset, footer, head_script, header, home_page, navigation_tree, page_contents, page_trail, pager, root_prefix, secure_blank_target_links, write_site_js)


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

    @staticmethod
    def toc_entries():
        return [
            dict(page="appendices.html", anchor="#appendix-d", level="part", number="D", title="Appendix D"),
            dict(page="d1.html", anchor="#d1", level="chapter", number="D1", title="Cardiovascular"),
            dict(page="d1.html", anchor="#s1", level="section", number="D1.1", title="Heart"),
            dict(page="d1.html", anchor="#ss1", level="subsection", number="D1.1.1", title="Mechanism"),
            dict(page="d1.html", anchor="#sss1", level="subsubsection", number="D1.1.1.1", title="Clinical note"),
            dict(page="d1.html", anchor="#p1", level="paragraph", number="D1.1.1.1.1", title="Clinical detail"),
            dict(page="d1.html", anchor="#sp1", level="subparagraph", number="D1.1.1.1.1.1", title="Clinical subdetail"),
            dict(page="d1.html", anchor="#s2", level="section", number="D1.2", title="Lung"),
        ]

    def test_contents_tree_preserves_every_latex_heading_level(self):
        tree = contents_tree(self.toc_entries())
        part = tree[0]
        chapter = part["children"][0]
        section = chapter["children"][0]
        subsection = section["children"][0]
        subsubsection = subsection["children"][0]
        paragraph = subsubsection["children"][0]
        subparagraph = paragraph["children"][0]
        self.assertEqual(part["level"], "part")
        self.assertEqual(chapter["level"], "chapter")
        self.assertEqual(section["level"], "section")
        self.assertEqual(subsection["level"], "subsection")
        self.assertEqual(subsubsection["level"], "subsubsection")
        self.assertEqual(paragraph["level"], "paragraph")
        self.assertEqual(subparagraph["level"], "subparagraph")

    def test_main_page_part_is_a_non_linked_group_with_published_children(self):
        entries = [
            dict(page="main.html", anchor="#appendices", level="part", number="", title="Appendices"),
            dict(page="appendix-a.html", anchor="#a1", level="chapter", number="A1", title="Physiology"),
        ]
        tree = navigation_tree(entries)
        self.assertEqual(tree[0]["title"], "Appendices")
        self.assertFalse(tree[0]["link"])
        self.assertTrue(tree[0]["children"][0]["link"])

    def test_page_contents_includes_all_heading_levels(self):
        result = page_contents(self.toc_entries(), "d1.html")
        for level in ("subsection", "subsubsection", "paragraph", "subparagraph"):
            self.assertIn(f'class="lvl-{level}"', result)

    def test_navigation_tree_excludes_front_matter_and_bibliography_pages(self):
        entries = [
            dict(page="main.html", anchor="#preface", level="chapter", number="", title="Preface"),
            dict(page="main.html", anchor="#preface-section", level="section", number="1", title="Welcome"),
            dict(page="Bibliography.html", anchor="#references", level="chapter", number="", title="Bibliography"),
            *self.toc_entries(),
        ]
        tree = navigation_tree(entries)
        labels = []

        def collect(nodes):
            for node in nodes:
                labels.append(node["title"])
                collect(node["children"])

        collect(tree)
        self.assertNotIn("Preface", labels)
        self.assertNotIn("Welcome", labels)
        self.assertNotIn("Bibliography", labels)
        self.assertIn("Appendix D", labels)

    def test_home_page_renders_recursive_disclosures_from_the_toc(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "main.html").write_text("<html></html>", encoding="utf-8")
            result = home_page(root, self.toc_entries())
        for label in (
            "Appendix D",
            "Cardiovascular",
            "Heart",
            "Mechanism",
            "Clinical note",
            "1 chapter",
            "2 sections",
            "1 subsection",
            "1 subsubsection",
            "1 paragraph",
            "1 subparagraph",
        ):
            self.assertIn(label, result)
        self.assertIn('<div class="home-nav"><nav class="book-site-nav"', result)
        self.assertIn('href="main.html"', result)

    def test_generated_menu_data_contains_nested_subchapters(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_site_js(root, self.toc_entries())
            generated = (root / "site.js").read_text(encoding="utf-8")
        payload = generated.removeprefix("window.BOOK_NAV=").split(";", 1)[0]
        tree = json.loads(payload)
        child = tree[0]["children"][0]["children"][0]["children"][0]["children"][0]
        self.assertEqual(child["level"], "subsubsection")
        paragraph = child["children"][0]
        subparagraph = paragraph["children"][0]
        self.assertEqual(paragraph["level"], "paragraph")
        self.assertEqual(subparagraph["level"], "subparagraph")
        self.assertTrue(subparagraph["link"])
        self.assertEqual(subparagraph["t"], "D1.1.1.1.1.1 Clinical subdetail")

    def test_nested_page_prefix_returns_to_site_root(self):
        self.assertEqual(root_prefix("appendices/review/chapter.html"), "../../")

    def test_nested_header_links_return_to_shared_site_root(self):
        html = header("../../")
        self.assertIn('href="../../index.html"', html)
        self.assertIn('href="../../search.html"', html)
        self.assertIn('href="../../Book-NL.pdf"', html)
        self.assertIn('href="../../downloads.html"', html)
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
