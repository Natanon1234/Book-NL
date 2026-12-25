#!/usr/bin/env python3
"""Regression checks for root-relative navigation generation."""
from __future__ import annotations

import unittest

from inject_site_nav import head_script, header, pager, root_prefix


class SiteNavigationTests(unittest.TestCase):
    def test_root_page_prefix_is_empty(self):
        self.assertEqual(root_prefix("chapter1.html"), "")

    def test_nested_page_prefix_returns_to_site_root(self):
        self.assertEqual(root_prefix("appendices/review/chapter.html"), "../../")

    def test_nested_header_links_return_to_shared_site_root(self):
        html = header("../../")
        self.assertIn('href="../../index.html"', html)
        self.assertIn('href="../../search.html"', html)
        self.assertIn('href="../../Book-NL.pdf"', html)
        self.assertIn('action="../../search.html"', html)

    def test_nested_page_loads_root_shared_script(self):
        self.assertIn('src="../../site.js" defer', head_script("../../"))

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
