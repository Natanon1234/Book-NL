#!/usr/bin/env python3
"""Tests for extracting curated index terms from LaTeX."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from index_terms import index_terms, parse_index_entry, strip_latex_comments, strip_verbatim_environments


class IndexTermTests(unittest.TestCase):
    def test_verbatim_and_listing_examples_are_not_indexed(self):
        source = (
            r"\\begin{lstlisting}[language=tex]" + "\\n"
            r"\\index{example-only term}" + "\\n"
            r"\\end{lstlisting}" + "\\n"
            r"\\index{real textbook term}" + "\\n"
        )
        cleaned = strip_verbatim_environments(source)
        self.assertNotIn("example-only term", cleaned)
        self.assertIn(r"\\index{real textbook term}", cleaned)

    def test_comment_stripping_preserves_escaped_percent(self):
        source = "% \\index{commented term}\nText \\% retained.\n"
        cleaned = strip_latex_comments(source)
        self.assertNotIn("commented term", cleaned)
        self.assertIn("\\% retained", cleaned)

    def test_hierarchy_and_display_sort_keys(self):
        self.assertEqual(
            parse_index_entry(r"membrane transport!active transport"),
            {"membrane transport", "active transport"},
        )
        self.assertEqual(
            parse_index_entry(r"ATPase@\textit{Na-K ATPase}"),
            {"Na-K ATPase"},
        )

    def test_short_but_meaningful_medical_terms_are_kept(self):
        self.assertEqual(parse_index_entry("pH"), {"pH"})
        self.assertEqual(parse_index_entry("C"), {"C"})
        self.assertEqual(parse_index_entry("K+"), {"K+"})
        self.assertEqual(parse_index_entry("Na+"), {"Na+"})

    def test_math_subscripts_are_joined_to_the_base_term(self):
        self.assertEqual(parse_index_entry(r"TCID@TCID$_{50}$"), {"TCID50"})
        self.assertEqual(parse_index_entry(r"LD@LD$_{50}$"), {"LD50"})
        self.assertEqual(parse_index_entry(r"ID@ID$_{50}$"), {"ID50"})
        self.assertEqual(parse_index_entry(r"oxygen@O$_2$"), {"O2"})

    def test_thai_index_terms_are_preserved(self):
        self.assertEqual(parse_index_entry("เม็ดเลือด!เม็ดเลือดขาว"), {"เม็ดเลือด", "เม็ดเลือดขาว"})

    def test_see_alias_is_not_a_search_term(self):
        self.assertEqual(parse_index_entry(r"cardiac output|see{stroke volume}"), {"cardiac output"})
        self.assertEqual(parse_index_entry(r"kidney|seealso{renal system}"), {"kidney"})

    def test_source_comments_do_not_leak_terms(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "chapters").mkdir()
            (root / "appendices").mkdir()
            (root / "main.tex").write_text(r"\index{front matter term}" + "\n", encoding="utf-8")
            (root / "chapters" / "demo.tex").write_text(
                "% \\index{commented out}\n"
                r"\index{membrane transport!active transport}" + "\n"
                r"\index{cardiac output|see{stroke volume}}" + "\n"
                r"\index{Na-K ATPase@\textit{Na-K ATPase}}" + "\n",
                encoding="utf-8",
            )
            terms = index_terms(root)
            self.assertIn("membrane transport", terms)
            self.assertIn("active transport", terms)
            self.assertIn("Na-K ATPase", terms)
            self.assertIn("front matter term", terms)
            self.assertNotIn("commented out", terms)
            self.assertIn("cardiac output", terms)
            self.assertNotIn("stroke volume", terms)


if __name__ == "__main__":
    unittest.main()
