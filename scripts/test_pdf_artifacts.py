#!/usr/bin/env python3
"""Unit tests for strict PDF metadata, font, and text-extraction rules."""
from __future__ import annotations

import unittest

from validate_pdf_artifacts import parse_pdfinfo, text_metrics, unembedded_fonts


PDFINFO = """Title: Example
Pages: 2
Encrypted: no
Page size: 595.276 x 841.89 pts (A4)
PDF version: 1.7
"""


FONT_TABLE = """name                                 type              encoding         emb sub uni object ID
------------------------------------ ----------------- ---------------- --- --- --- ---------
ABCDEF+NotoSans                      CID TrueType      Identity-H       yes yes yes      8  0
GHIJKL+NotoSerif                     CID TrueType      Identity-H       yes yes yes     12  0
"""


class PdfArtifactTests(unittest.TestCase):
    def test_pdfinfo_metadata_is_parsed(self) -> None:
        result = parse_pdfinfo(PDFINFO)
        self.assertEqual(result["pages"], 2)
        self.assertAlmostEqual(result["width"], 595.276)

    def test_encrypted_pdf_is_rejected(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "encrypted"):
            parse_pdfinfo(PDFINFO.replace("Encrypted: no", "Encrypted: yes (print:yes copy:no)"))

    def test_invalid_page_geometry_is_rejected(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "dimensions"):
            parse_pdfinfo(PDFINFO.replace("595.276 x 841.89", "10 x 10"))

    def test_all_fonts_must_be_embedded(self) -> None:
        self.assertEqual(unembedded_fonts(FONT_TABLE), [])
        bad = FONT_TABLE.replace("yes yes yes     12", "no  yes yes     12")
        self.assertEqual(unembedded_fonts(bad), ["GHIJKL+NotoSerif"])

    def test_missing_font_table_is_rejected(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "font table header"):
            unembedded_fonts("no fonts were found")

    def test_text_must_cover_the_reported_pages(self) -> None:
        text = ("This page has selectable textbook content. " * 5) + "\f"
        text += ("This page also contains selectable content. " * 5) + "\f"
        metrics = text_metrics(text, 2)
        self.assertEqual(metrics["pages"], 2)
        with self.assertRaisesRegex(RuntimeError, "page block"):
            text_metrics("Only one page", 2)

    def test_most_pages_must_have_extractable_content(self) -> None:
        text = ("Substantial text content. " * 10) + "\f\f\f\f\f"
        with self.assertRaisesRegex(RuntimeError, "contain extractable text"):
            text_metrics(text, 5)

    def test_chapter_with_only_a_heading_is_accepted(self) -> None:
        self.assertEqual(text_metrics("Bacteriology: Bacteria and Bacterial Diseases C1\f", 1)["pages"], 1)

    def test_page_without_real_text_is_rejected(self) -> None:
        with self.assertRaises(RuntimeError):
            text_metrics("C1  1 of 1\f", 1)

    def test_replacement_characters_are_rejected(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "replacement"):
            text_metrics("Damaged � text" + " content " * 20, 1)


if __name__ == "__main__":
    unittest.main()
