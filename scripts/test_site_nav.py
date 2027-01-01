#!/usr/bin/env python3
"""Regression checks for root-relative navigation generation."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from inject_site_nav import (
    EDITOR_NOTE, breadcrumb, build_key_term_targets, contents_tree, ensure_utf8_charset, footer, head_script, header,
    home_page, label_locators, link_key_terms, navigation_tree, page_contents, page_trail, pager, root_prefix,
    secure_blank_target_links, write_site_js,
)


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

    def test_key_terms_are_whole_headings_not_fragments(self):
        entries = [
            dict(page="cells.html", anchor="#transport", level="chapter", number="1", title="The Cell Membrane Transport"),
            dict(page="cells.html", anchor="#box", level="section", number="2", title="Box 2.1"),
        ]
        self.assertEqual(build_key_term_targets(entries),
                         {("cell", "membrane", "transport"): ("cells.html", "#transport")})

    def test_author_guides_are_listed_last_and_never_linked(self):
        entries = [
            dict(page="example.html", anchor="", level="part", number="", title="Example Code"),
            dict(page="example.html", anchor="#t", level="section", number="1", title="Typography Helpers"),
            dict(page="one.html", anchor="", level="chapter", number="1", title="General Principles"),
        ]
        tree = navigation_tree(entries)
        self.assertEqual([node["title"] for node in tree], ["Basic Medical Sciences", "For Authors"])
        self.assertEqual(tree[0]["children"][0]["title"], "General Principles")
        self.assertEqual(build_key_term_targets(entries), {})

    def test_terms_do_not_span_punctuation_between_sentences(self):
        targets = {("cell", "membrane"): ("cells.html", "#membrane")}
        self.assertEqual(link_key_terms("<p>a cell. Membrane</p>", "a.html", targets)[1], 0)

    def test_generic_and_front_matter_titles_do_not_become_key_terms(self):
        entries = [
            dict(page="chapter.html", anchor="#r", level="chapter", number="", title="General Principles"),
            dict(page="main.html", anchor="#p", level="chapter", number="", title="Preface"),
            dict(page="Bibliography.html", anchor="#b", level="chapter", number="", title="Cell Membrane"),
        ]
        targets = build_key_term_targets(entries)
        self.assertNotIn(("general", "principles"), targets)
        self.assertNotIn(("preface",), targets)
        self.assertNotIn(("cell", "membrane"), targets)

    def test_ambiguous_key_terms_on_different_pages_are_not_linked(self):
        entries = [
            dict(page="cell.html", anchor="#cell", level="chapter", number="", title="Cell membrane"),
            dict(page="tissue.html", anchor="#tissue", level="chapter", number="", title="Cell membrane"),
        ]
        self.assertNotIn(("cell", "membrane"), build_key_term_targets(entries))

    def test_duplicate_heading_on_same_page_prefers_chapter_anchor(self):
        entries = [
            dict(page="cell.html", anchor="#section", level="section", number="1", title="Cell membrane"),
            dict(page="cell.html", anchor="#chapter", level="chapter", number="1", title="Cell membrane"),
        ]
        self.assertEqual(build_key_term_targets(entries)[("cell", "membrane")], ("cell.html", "#chapter"))

    def test_key_terms_link_case_insensitively_and_support_conservative_plurals(self):
        targets = {
            ("cell", "membrane"): ("cells.html", "#membrane"),
            ("kidney",): ("kidney.html", "#kidney"),
        }
        source = "<p>Cell membranes are selective; the CELL MEMBRANE controls transport. Kidneys filter blood.</p>"
        result, count = link_key_terms(source, "chapter.html", targets)
        self.assertEqual(count, 2)
        self.assertIn('href="cells.html#membrane">Cell membranes</a>', result)
        self.assertNotIn('href="cells.html#membrane">CELL MEMBRANE</a>', result)
        self.assertIn('href="kidney.html#kidney">Kidneys</a>', result)

    def test_longest_overlapping_term_wins_without_suppressing_later_short_terms(self):
        targets = {
            ("cell",): ("cell.html", "#cell"),
            ("cell", "membrane"): ("cell.html", "#membrane"),
        }
        source = "<p>Cell membrane, then a cell.</p>"
        result, count = link_key_terms(source, "chapter.html", targets)
        self.assertEqual(count, 2)
        self.assertIn('href="cell.html#membrane">Cell membrane</a>', result)
        self.assertIn('href="cell.html#cell">cell</a>', result)

    def test_key_terms_respect_word_boundaries_and_punctuation(self):
        targets = {
            ("cell", "membrane"): ("cell.html", "#membrane"),
            ("blood", "pressure"): ("blood.html", "#pressure"),
        }
        source = "<p>Cell-membrane and blood/pressure, but not cellular membrane.</p>"
        result, count = link_key_terms(source, "chapter.html", targets)
        self.assertEqual(count, 2)
        self.assertIn('>Cell-membrane</a>', result)
        self.assertIn('>blood/pressure</a>', result)
        self.assertNotIn('>cellular membrane</a>', result)

    def test_existing_links_code_math_headings_and_navigation_are_not_nested(self):
        targets = {("cell", "membrane"): ("cells.html", "#membrane")}
        source = (
            '<p>ordinary prose without a key term</p>'
            '<a href="external.html">cell membrane already linked</a>'
            '<code>cell membrane</code><pre>cell membrane</pre>'
            '<script>const term = "cell membrane";</script>'
            '<style>.x::after { content: "cell membrane"; }</style>'
            '<h2>cell membrane heading</h2><nav>cell membrane navigation</nav>'
            '<span class="math">cell membrane formula</span>'
            '<span class="MathJax">cell membrane rendered math</span>'
            '<span class="inline-formula">cell membrane inline formula</span>'
            '<span class="equation">cell membrane display equation</span>'
            '<p title="cell membrane attribute">cell membrane visible</p>'
        )
        result, count = link_key_terms(source, "chapter.html", targets)
        self.assertEqual(count, 1)
        self.assertEqual(result.count('class="key-term-link"'), 1)
        self.assertIn('<a href="external.html">cell membrane already linked</a>', result)
        self.assertIn('<code>cell membrane</code>', result)
        self.assertIn('<pre>cell membrane</pre>', result)
        self.assertIn('<script>const term = "cell membrane";</script>', result)
        self.assertIn('<h2>cell membrane heading</h2>', result)
        self.assertIn('<span class="math">cell membrane formula</span>', result)
        self.assertIn('<span class="inline-formula">cell membrane inline formula</span>', result)
        self.assertIn('<span class="equation">cell membrane display equation</span>', result)
        self.assertIn('title="cell membrane attribute"', result)

    def test_each_target_is_linked_only_at_its_first_occurrence(self):
        targets = {("cell", "membrane"): ("cells.html", "#membrane")}
        source = "<p>Cell membrane, then cell membranes, then another cell membrane.</p>"
        result, count = link_key_terms(source, "chapter.html", targets)
        self.assertEqual(count, 1)
        self.assertEqual(result.count('class="key-term-link"'), 1)
        self.assertIn("then cell membranes", result)
        self.assertIn("then another cell membrane", result)

    def test_key_term_linker_escapes_text_without_changing_entity_meaning(self):
        targets = {("cell", "membrane"): ("cells.html", "#membrane")}
        source = "<p>R &amp; D; <strong>cell membrane</strong> &amp; transport.</p>"
        result, count = link_key_terms(source, "chapter.html", targets)
        self.assertEqual(count, 1)
        self.assertIn("R &amp; D", result)
        self.assertIn('<strong><a class="key-term-link" href="cells.html#membrane">cell membrane</a></strong>', result)

    def test_key_term_links_use_relative_paths_for_nested_pages(self):
        targets = {("cell", "membrane"): ("chapters/cell.html", "#membrane")}
        result, count = link_key_terms(
            "<p>cell membrane</p>",
            "appendices/review/renal.html",
            targets,
        )
        self.assertEqual(count, 1)
        self.assertIn('href="../../chapters/cell.html#membrane"', result)

    def test_same_page_terms_link_to_anchors_but_not_to_the_page_top(self):
        targets = {
            ("cell", "membrane"): ("chapter.html", "#membrane"),
            ("mitochondria",): ("chapter.html", ""),
        }
        result, count = link_key_terms(
            "<p>cell membrane and mitochondria</p>",
            "chapter.html",
            targets,
        )
        self.assertEqual(count, 1)
        self.assertIn('href="#membrane"', result)
        self.assertIn("and mitochondria", result)

    def test_key_term_linking_is_idempotent(self):
        targets = {("cell", "membrane"): ("cells.html", "#membrane")}
        first, first_count = link_key_terms("<p>cell membrane</p>", "chapter.html", targets)
        second, second_count = link_key_terms(first, "chapter.html", targets)
        self.assertEqual(first_count, 1)
        self.assertEqual(second_count, 0)
        self.assertEqual(second, first)

    def test_inline_formatting_does_not_create_broken_cross_element_links(self):
        targets = {("cell", "membrane"): ("cells.html", "#membrane")}
        source = "<p>cell <em>membrane</em> is intact.</p>"
        result, count = link_key_terms(source, "chapter.html", targets)
        self.assertEqual(count, 0)
        self.assertEqual(result, source)

    def test_unicode_key_terms_are_supported(self):
        targets = {("เซลล์", "membrane"): ("cells.html", "#membrane")}
        result, count = link_key_terms("<p>เซลล์ membrane</p>", "chapter.html", targets)
        self.assertEqual(count, 1)
        self.assertIn('href="cells.html#membrane"', result)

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

    def test_index_and_citations_name_the_section(self):
        pages = {
            "A.html": '<h2 id="s1"><span class="sectionnumber">D8.1&#x2003;</span>One</h2><a id="LWRindex-1"></a>'
                      '<a id="LWRindex-2"></a><h2 id="s2"><span class="sectionnumber">D8.2</span>Two</h2>'
                      '<a id="cite"></a><div class="booknl-callout-title">Box C3.1: What?</div>'
                      '<a id="box:smear"></a> See <a href="A.html#box:smear">Box</a>.',
            "B.html": '<p>\n<span class="indexitem"><!----></span>insulin, Table <a href="A.html#LWRindex-1">23</a>, '
                      'Item <a\nhref="A.html#LWRindex-2">31</a>\n</p>'
                      '<p>\n<span class="indexitem"><!----></span>smear, ?? C3.1\n</p>'
                      '(cited on pages <a href="A.html#cite">8</a>, <a href="A.html#LWRindex-1">2</a>)',
        }
        result = label_locators(pages)
        self.assertIn('insulin, <a href="A.html#LWRindex-1">D8.1</a>\n</p>', result["B.html"])
        self.assertIn('smear, <a href="A.html#box:smear">D8.2</a>', result["B.html"])
        self.assertIn('(cited in <a href="A.html#cite">D8.2</a>, <a href="A.html#LWRindex-1">D8.1</a>)', result["B.html"])
        self.assertIn('>Box C3.1</a>', result["A.html"])
        self.assertEqual(label_locators(result), result)

    def test_bibliography_is_not_part_of_the_last_appendix(self):
        entries = [
            {"level": "part", "number": "", "title": "Appendix E: Outline", "page": "E.html", "anchor": ""},
            {"level": "chapter", "number": "", "title": "Bibliography", "page": "Bib.html", "anchor": ""},
        ]
        self.assertEqual(page_trail(entries, "Bib.html"), [("Bibliography", "Bib.html")])

    def test_footer_has_human_disclaimer_and_useful_links(self):
        html = footer()
        self.assertIn('href="https://github.com/Natanon1234"', html)
        self.assertIn('href="https://creativecommons.org/licenses/by-sa/4.0/"', html)
        self.assertIn('href="https://github.com/Natanon1234/Book-NL/issues/new"', html)
        self.assertIn("Created and maintained by", html)
        self.assertIn("Please check the accuracy and quality of content", html)
        self.assertIn("For inquiries, please contact", html)
        self.assertIn('href="mailto:natanonkitti@gmail.com"', html)

    def test_footer_links_rebase_on_nested_pages(self):
        html = footer("../../")
        self.assertIn('href="../../index.html"', html)
        self.assertIn('href="../../downloads.html"', html)
        self.assertIn('href="../../Book-NL.pdf"', html)

    def test_breadcrumbs_use_accessible_ordered_list_and_current_page(self):
        html = breadcrumb([("Appendix D", "appendices.html#d"), ("D12 Neuroscience", "d14.html")], "../../")
        self.assertIn('<nav class="crumbs" aria-label="Breadcrumb"><ol>', html)
        self.assertIn('href="../../appendices.html#d"', html)
        self.assertIn('<span aria-current="page">D12 Neuroscience</span>', html)
        self.assertTrue(html.endswith("</ol></nav>"))

    def test_thai_text_keeps_its_font_and_mark_positioning(self):
        root = Path(__file__).resolve().parent.parent
        css = (root / "booknl.css").read_text(encoding="utf-8")
        for rule in ("U+0E00-0E7F", '"mkmk" 1', '"mark" 1'):
            self.assertIn(rule, css)
        self.assertIn('classList.add("thai-text")', (root / "scripts/site.js").read_text(encoding="utf-8"))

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