#!/usr/bin/env python3
"""Tests for site-relative HTML path handling in the search builder."""
from __future__ import annotations

import unittest

from build_search import TermMatcher, is_excluded_page, term_pattern


class SearchPagePathTests(unittest.TestCase):
    def test_root_special_pages_are_excluded(self):
        for value in ("index.html", "search.html", "downloads.html", "404.html", "main.html", "main_html.html"):
            with self.subTest(value=value):
                self.assertTrue(is_excluded_page(value))

    def test_biomedical_subscripts_match_html_text_with_spacing(self):
        self.assertRegex("TCID 50", term_pattern("TCID50"))
        self.assertRegex("TCID50", term_pattern("TCID50"))
        self.assertRegex("O 2", term_pattern("O2"))
        self.assertIsNone(term_pattern("TCID50").search("XTCID 50X"))

    def test_matcher_finds_terms_in_index_order(self):
        matcher = TermMatcher(["Acid", "Acidosis", "TCID50", "\u0e15\u0e31\u0e1a", "renal acidosis"])
        self.assertEqual(matcher.find("renal acidosis"), ["Acidosis", "renal acidosis"])
        self.assertEqual(matcher.find("tcid 50 \u0e42\u0e23\u0e04\u0e15\u0e31\u0e1a"), ["TCID50", "\u0e15\u0e31\u0e1a"])

    def test_nested_files_with_special_basenames_remain_indexable(self):
        for value in ("appendices/review/index.html", "appendices/review/search.html", "chapters/main.html"):
            with self.subTest(value=value):
                self.assertFalse(is_excluded_page(value))


if __name__ == "__main__":
    unittest.main()
