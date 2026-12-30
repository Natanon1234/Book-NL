#!/usr/bin/env python3
"""Tests for putting Thai marks back on their letters."""
from __future__ import annotations

import unittest

from repair_thai import ThaiSource, repair_html

SOURCE = r"\section{X} แต่สุดท้ายแล้ว คนไทยก็คนไทย\ldots{} ควรรู้โดยอิงจาก \textbf{คุณภาพ} ประกอบวิชาชีพ น้ำ"


class RepairThaiTests(unittest.TestCase):
    def repair(self, page):
        return repair_html(page, ThaiSource([SOURCE]))

    def test_displaced_marks_return_to_their_letters(self):
        self.assertEqual(self.repair("<p>แต่ส\n      ุ ดท้ายแล้ว คนไทยก็คน\nไทย…</p>"),
                         "<p>แต่สุดท้ายแล้ว คนไทยก็คนไทย…</p>")
        self.assertEqual(self.repair("ควรรูโ้ ดยอิงจาก"), "ควรรู้โดยอิงจาก")
        self.assertEqual(self.repair("<b>คณ\n   ุ ภาพ</b>"), "<b>คุณภาพ</b>")

    def test_sara_am_is_one_character(self):
        self.assertEqual(self.repair("น\u0e49\u0e4d\u0e32"), "น้ำ")

    def test_other_text_is_untouched(self):
        for text in ("<a title='ก ้'>plain</a>", "กิ่ กุ้ เกี๊ยะ", "ไม่มีในต้นฉบับ"):
            self.assertEqual(self.repair(text), text)


if __name__ == "__main__":
    unittest.main()
