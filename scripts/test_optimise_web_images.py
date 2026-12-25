#!/usr/bin/env python3
"""Tests for root- and nested-page image resolution in the HTML optimizer."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from optimise_web_images import relative_web_path, source_path


class WebImagePathTests(unittest.TestCase):
    def test_root_page_image_resolution(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "assets").mkdir()
            image = root / "assets" / "diagram.png"
            image.write_bytes(b"fixture")
            page = root / "chapter.html"
            self.assertEqual(source_path(root, page, "assets/diagram.png"), image)

    def test_nested_page_image_resolution(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "assets").mkdir()
            (root / "appendices" / "review").mkdir(parents=True)
            image = root / "assets" / "diagram.png"
            image.write_bytes(b"fixture")
            page = root / "appendices" / "review" / "chapter.html"
            self.assertEqual(source_path(root, page, "../../assets/diagram.png"), image)
            target = root / "web-images" / "assets" / "diagram.webp"
            self.assertEqual(
                relative_web_path(target, page),
                "../../../web-images/assets/diagram.webp",
            )

    def test_external_and_out_of_site_images_are_ignored(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            page = root / "chapter.html"
            self.assertIsNone(source_path(root, page, "https://example.com/image.png"))
            self.assertIsNone(source_path(root, page, "../../outside.png"))


if __name__ == "__main__":
    unittest.main()
