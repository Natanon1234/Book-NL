#!/usr/bin/env python3
"""Unit tests for generated-site URL and HTML-reference preflight checks."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from validate_html import PageParser, local_target


class LocalTargetTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "site"
        (self.root / "chapters").mkdir(parents=True)
        (self.root / "chapters" / "chapter.html").write_text("<html></html>", encoding="utf-8")
        (self.root / "index.html").write_text("<html id='top'></html>", encoding="utf-8")
        self.source = self.root / "chapters" / "chapter.html"

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_relative_url_and_fragment_resolve(self) -> None:
        target = local_target(self.root, self.source, "../index.html#top")
        self.assertEqual(target, (self.root / "index.html", "top"))

    def test_directory_url_resolves_to_index(self) -> None:
        directory = self.root / "appendix"
        directory.mkdir()
        (directory / "index.html").write_text("ok", encoding="utf-8")
        target = local_target(self.root, self.source, "../appendix/")
        self.assertEqual(target, (directory / "index.html", ""))

    def test_external_urls_are_not_local_resources(self) -> None:
        self.assertIsNone(local_target(self.root, self.source, "https://example.org/a.css"))
        self.assertIsNone(local_target(self.root, self.source, "//cdn.example.org/a.js"))

    def test_root_absolute_project_path_is_rejected(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "Root-absolute local URL"):
            local_target(self.root, self.source, "/Book-NL/index.html")

    def test_encoded_path_traversal_is_rejected(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "escapes the published site"):
            local_target(self.root, self.source, "..%2F..%2Foutside.txt")


class PageParserTests(unittest.TestCase):
    def test_extracts_anchors_and_all_supported_resource_attributes(self) -> None:
        parser = PageParser()
        parser.feed(
            '<a id="toc" href="../index.html#top">Contents</a>'
            '<img src="image.png" srcset="small.png 1x, large.png 2x" '
            'data-src="lazy.png" alt="diagram">'
            '<video poster="poster.png"></video>'
            '<object data="object.bin"></object>'
        )
        self.assertIn("toc", parser.anchors)
        self.assertIn(("a", "href", "../index.html#top"), parser.refs)
        self.assertIn(("img", "src", "image.png"), parser.refs)
        self.assertIn(("img", "data-src", "lazy.png"), parser.refs)
        self.assertIn(("video", "poster", "poster.png"), parser.refs)
        self.assertIn(("object", "data", "object.bin"), parser.refs)
        self.assertIn(("img", "srcset", "small.png"), parser.refs)
        self.assertIn(("img", "srcset", "large.png"), parser.refs)


if __name__ == "__main__":
    unittest.main()
