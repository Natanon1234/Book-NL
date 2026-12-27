#!/usr/bin/env python3
"""Edge-case tests for automatic LaTeX chapter/volume discovery."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from generate_tex_includes import book_chapter_count, generate, list_sources


class GenerateTexIncludesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "chapters").mkdir()
        (self.root / "appendices").mkdir()
        (self.root / "chapters" / "chapter-template.tex").write_text(
            r"\chapter{This is only a template}", encoding="utf-8"
        )

    def tearDown(self) -> None:
        self.temp.cleanup()

    def write(self, relative: str, source: str) -> Path:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source, encoding="utf-8")
        return path

    def read(self, relative: str) -> str:
        return (self.root / "build" / relative).read_text(encoding="utf-8")

    def add_main_source(self) -> None:
        self.write("chapters/chapter99.tex", r"\chapter{Fixture main chapter}")

    def add_volume(self) -> None:
        self.write("appendices/appendix 9-Fixture/fixture-volume.tex", r"\\begin{document}")

    def test_discovers_main_chapters_numerically_and_omits_templates(self) -> None:
        self.add_volume()
        self.write("chapters/chapter10.tex", r"\chapter{Ten}")
        self.write("chapters/chapter2.tex", r"\chapter{Two}")
        self.write("chapters/chapter0.tex", r"\chapter{Planning}")
        self.write("chapters/notes.tex", r"\section{Not a chapter}")
        self.write("chapters/chapter2-draft.tex", r"\chapter{Draft naming}")
        self.write("chapters/chapter3notes.tex", r"\chapter{Invalid naming}")
        counts = generate(self.root, self.root / "build")
        manifest = self.read("generated-main-chapters.tex")
        self.assertEqual(counts["main_chapters"], 3)
        self.assertLess(manifest.index("chapter0.tex"), manifest.index("chapter2.tex"))
        self.assertLess(manifest.index("chapter2.tex"), manifest.index("chapter10.tex"))
        self.assertNotIn("chapter-template.tex", manifest)
        self.assertNotIn("notes.tex", manifest)
        self.assertNotIn("chapter2-draft.tex", manifest)

    def test_chapter_numbers_follow_the_files(self) -> None:
        self.write("chapters/chapter1.tex", r"\chapter{One}")
        self.write("chapters/chapter3.tex", r"\chapter[Short]{Three}")
        folder = "appendices/appendix 1-Fixture/"
        self.write(folder + "fixture-volume.tex", r"\appendixchaptergroup{A}")
        self.write(folder + "01-first.tex", r"\chapter{First}\chapter{Second}\chapter*{Not numbered}")
        self.write(folder + "02-next.tex", r"\chapter{Third}")
        generate(self.root, self.root / "build")
        settings = self.read("generated-settings.tex")
        self.assertIn(r"booknlnumber@chapter3\endcsname{{}{1}}", settings)
        self.assertIn(r"booknlnumber@02-next\endcsname{{A}{2}}", settings)
        self.assertEqual(book_chapter_count(self.root), 5)

        # Adding a chapter in front renumbers the rest; removing one closes the gap.
        self.write("chapters/chapter2.tex", r"\chapter{Two}")
        (self.root / folder / "01-first.tex").unlink()
        generate(self.root, self.root / "build")
        settings = self.read("generated-settings.tex")
        self.assertIn(r"booknlnumber@chapter3\endcsname{{}{2}}", settings)
        self.assertIn(r"booknlnumber@02-next\endcsname{{A}{0}}", settings)
        self.assertNotIn("01-first", settings)

    def test_image_folders_are_found(self) -> None:
        self.add_main_source()
        self.add_volume()
        (self.root / "appendices/appendix 9-Fixture/images").mkdir()
        generate(self.root, self.root / "build")
        self.assertIn(r"{\booknlpath{appendices/appendix 9-Fixture/images/}}", self.read("generated-settings.tex"))

    def test_repeated_appendix_letter_is_reported(self) -> None:
        self.add_main_source()
        for name in ("one", "two"):
            self.write(f"appendices/{name}/{name}-volume.tex", r"\appendixchaptergroup{A}")
        with self.assertRaisesRegex(ValueError, "Appendix letter A"):
            generate(self.root, self.root / "build")

    def test_discovers_volumes_and_top_level_chapters_in_appendix_order(self) -> None:
        self.add_main_source()
        self.write("appendices/appendix-volume.tex", r"\chapter{Collection}")
        self.write("appendices/appendix 2-Pharmacology/pharmacology-volume.tex", r"\begin{document}")
        self.write("appendices/appendix 1-Physiology/physiology-volume.tex", r"\begin{document}")
        self.write(
            "appendices/appendix 1-Physiology/02-membrane.tex",
            r"\standaloneappendixchaptersetup{A}{2}\chapter{Membrane}",
        )
        self.write(
            "appendices/appendix 1-Physiology/01-foundations.tex",
            r"\standaloneappendixchaptersetup{A}{1}\chapter{Foundations}",
        )
        self.write(
            "appendices/appendix 1-Physiology/chapter-template.tex",
            r"\chapter{Template}",
        )
        counts = generate(self.root, self.root / "build")
        volumes = self.read("generated-appendix-volumes.tex")
        chapters = self.read("generated-appendix-chapters/physiology-volume.tex")
        self.assertEqual(counts["appendix_volumes"], 2)
        self.assertEqual(counts["appendix_chapters"], 2)
        self.assertLess(volumes.index("appendix 1-Physiology"), volumes.index("appendix 2-Pharmacology"))
        self.assertNotIn("appendices/appendix-volume.tex", volumes)
        self.assertLess(chapters.index("01-foundations.tex"), chapters.index("02-membrane.tex"))
        self.assertNotIn("chapter-template.tex", chapters)

    def test_nested_paths_are_relative_to_the_file_being_read(self) -> None:
        self.add_main_source()
        self.write("appendices/appendix 1-A/alpha-volume.tex", r"\begin{document}")
        self.write("appendices/appendix 1-A/one.tex", r"\chapter{One}")
        generate(self.root, self.root / "build")
        self.assertIn(
            r"\ifcsname booknlmainbook\endcsname\subfile{appendix 1-A/alpha-volume.tex}"
            r"\else\subfile{\booknlpath{appendices/appendix 1-A/alpha-volume.tex}}\fi",
            self.read("generated-appendix-volumes.tex"))
        self.assertIn(
            r"\ifcsname appendixcollectionparent\endcsname\subfile{one.tex}"
            r"\else\subfile{\booknlpath{appendices/appendix 1-A/one.tex}}\fi",
            self.read("generated-appendix-chapters/alpha-volume.tex"))

    def test_lists_the_same_sources_for_standalone_builds(self) -> None:
        self.add_main_source()
        volume = self.write("appendices/appendix 1-A/alpha-volume.tex", r"\begin{document}")
        chapter = self.write("appendices/appendix 1-A/one.tex", r"\chapter{One}\subfile{topic.tex}")
        topic = self.write("appendices/appendix 1-A/topic.tex", r"\chapter{Topic}")
        self.assertEqual(list_sources(self.root, "volumes"), [volume])
        self.assertEqual(list_sources(self.root, "appendices"), [chapter, topic])

    def test_nested_subfiles_are_not_duplicated_as_volume_chapters(self) -> None:
        self.add_main_source()
        self.write("appendices/appendix 2-Pharmacology/pharmacology-volume.tex", r"\begin{document}")
        self.write(
            "appendices/appendix 2-Pharmacology/overview.tex",
            r"""
            \chapter{Overview}
            \ifSubfilesClassLoaded{
              \subfile{01-pharmacokinetics.tex}
            }{
              \subfile{\booknlroot appendices/appendix 2-Pharmacology/01-pharmacokinetics.tex}
            }
            """,
        )
        self.write(
            "appendices/appendix 2-Pharmacology/01-pharmacokinetics.tex",
            r"\chapter{Pharmacokinetics}",
        )
        self.write(
            "appendices/appendix 2-Pharmacology/02-safe-prescribing.tex",
            r"\standaloneappendixchaptersetup{B}{2}\chapter{Safe prescribing}",
        )
        generate(self.root, self.root / "build")
        chapters = self.read("generated-appendix-chapters/pharmacology-volume.tex")
        self.assertIn("overview.tex", chapters)
        self.assertIn("02-safe-prescribing.tex", chapters)
        self.assertNotIn("01-pharmacokinetics.tex", chapters)

    def test_commented_and_verbatim_chapter_commands_do_not_create_pages(self) -> None:
        self.add_volume()
        self.write("chapters/chapter1.tex", r"""
            % \chapter{Commented out}
            \begin{verbatim}
            \chapter{Example code}
            \end{verbatim}
            \section{Real heading}
        """)
        self.write("chapters/chapter2.tex", r"\chapter{Real chapter}")
        counts = generate(self.root, self.root / "build")
        self.assertEqual(counts["main_chapters"], 1)
        self.assertIn("chapter2.tex", self.read("generated-main-chapters.tex"))
        self.assertNotIn("chapter1.tex", self.read("generated-main-chapters.tex"))

    def test_added_and_deleted_chapters_are_reflected_on_each_run(self) -> None:
        self.add_volume()
        self.write("chapters/chapter1.tex", r"\chapter{First}")
        generate(self.root, self.root / "build")
        initial = self.read("generated-main-chapters.tex")
        self.assertIn("chapter1.tex", initial)

        self.write("chapters/chapter2.tex", r"\chapter{Second}")
        counts = generate(self.root, self.root / "build")
        after_add = self.read("generated-main-chapters.tex")
        self.assertEqual(counts["main_chapters"], 2)
        self.assertIn("chapter2.tex", after_add)

        (self.root / "chapters" / "chapter1.tex").unlink()
        generate(self.root, self.root / "build")
        after_delete = self.read("generated-main-chapters.tex")
        self.assertNotIn("chapter1.tex", after_delete)
        self.assertIn("chapter2.tex", after_delete)

    def test_deleted_appendix_volume_manifest_is_removed(self) -> None:
        self.add_main_source()
        volume_a = self.write("appendices/appendix 1-A/alpha-volume.tex", r"\begin{document}")
        self.write("appendices/appendix 2-B/beta-volume.tex", r"\begin{document}")
        generate(self.root, self.root / "build")
        stale = self.root / "build" / "generated-appendix-chapters" / "alpha-volume.tex"
        self.assertTrue(stale.is_file())

        volume_a.unlink()
        generate(self.root, self.root / "build")
        manifest = self.read("generated-appendix-volumes.tex")
        self.assertNotIn("alpha-volume.tex", manifest)
        self.assertFalse(stale.exists())
        self.assertIn("beta-volume.tex", manifest)

    def test_duplicate_volume_manifest_names_fail_instead_of_overwriting(self) -> None:
        self.add_main_source()
        self.write("appendices/appendix 1-A/alpha-volume.tex", r"\begin{document}")
        self.write("appendices/appendix 2-B/alpha-volume.tex", r"\begin{document}")
        with self.assertRaisesRegex(RuntimeError, "manifest name collision"):
            generate(self.root, self.root / "build")

    def test_sources_without_appendix_volume_are_rejected(self) -> None:
        self.add_main_source()
        with self.assertRaisesRegex(RuntimeError, "No appendix"):
            generate(self.root, self.root / "build")


if __name__ == "__main__":
    unittest.main()
