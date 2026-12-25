#!/usr/bin/env python3
"""Tests for site-relative HTML path handling in the search builder."""
from __future__ import annotations

import unittest

from build_search import is_excluded_page


class SearchPagePathTests(unittest.TestCase):
    def test_root_special_pages_are_excluded(self):
        for value in ("index.html", "search.html", "downloads.html", "404.html", "main.html", "main_html.html"):
            with self.subTest(value=value):
                self.assertTrue(is_excluded_page(value))

    def test_nested_files_with_special_basenames_remain_indexable(self):
        for value in ("appendices/review/index.html", "appendices/review/search.html", "chapters/main.html"):
            with self.subTest(value=value):
                self.assertFalse(is_excluded_page(value))


if __name__ == "__main__":
    unittest.main()
