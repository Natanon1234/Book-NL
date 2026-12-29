import tempfile
import unittest
from unittest import mock
from pathlib import Path
import sys

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

import publish_chapter_pdfs as publisher
from publish_chapter_pdfs import package_dir


class PackageDirTest(unittest.TestCase):
    def test_prefers_published_dist_package(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            dist = root / "dist"
            published = dist / "package"
            published.mkdir(parents=True)

            self.assertEqual(package_dir(dist), published)

    def test_falls_back_to_build_package(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            dist = root / "dist"
            build = root / "build" / "package"
            build.mkdir(parents=True)

            self.assertEqual(package_dir(dist), build)

    def test_returns_dist_package_when_neither_exists(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            dist = Path(temp) / "dist"

            self.assertEqual(package_dir(dist), dist / "package")


class EveryChapterTest(unittest.TestCase):
    def tree(self, temp: str) -> Path:
        root = Path(temp)
        appendix = root / "appendices" / "appendix 1-X"
        appendix.mkdir(parents=True)
        (root / "chapters").mkdir()
        (root / "chapters" / "chapter1.tex").write_text(r"\chapter[Short]{A Long Title}")
        (root / "chapters" / "chapter-template.tex").write_text(r"\chapter{Chapter Title}")
        (appendix / "two.tex").write_text("\\chapter{First}\n% \\chapter{Commented}\n\\chapter{Second}")
        (appendix / "whole.tex").write_text(r"\chapter{Whole}\subfile{piece.tex}")
        (appendix / "piece.tex").write_text(r"\chapter{Whole}")
        (appendix / "x-volume.tex").write_text(r"\input{list}")
        return root

    def build_all(self, root: Path) -> Path:
        package = root / "package"
        for source in publisher.chapter_sources(root):
            pdf = publisher.built_pdf(source, root, package)
            pdf.parent.mkdir(parents=True, exist_ok=True)
            pdf.write_bytes(b"%PDF")
        return package

    def test_each_chapter_gets_its_own_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = self.tree(temp)
            with mock.patch.object(publisher, "chapter_pages", return_value=[1, 5]), \
                    mock.patch.object(publisher, "extract") as extract:
                done = publisher.publish(self.build_all(root), root / "downloads", root)
            self.assertEqual(sorted(title for title, _, _ in done), ["A Long Title", "First", "Second", "Whole"])
            self.assertEqual([call.args[1:3] for call in extract.call_args_list], [(1, 4), (5, None)])

    def test_a_chapter_without_a_pdf_fails_the_build(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = self.tree(temp)
            with self.assertRaisesRegex(SystemExit, "chapter1.tex"):
                publisher.publish(root / "package", root / "downloads", root)


if __name__ == "__main__":
    unittest.main()
