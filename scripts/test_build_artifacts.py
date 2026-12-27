#!/usr/bin/env python3
"""Negative tests for ZIP safety and exact artifact-to-source matching."""
from __future__ import annotations

import tempfile
import unittest
import zipfile
from pathlib import Path

from validate_build_artifacts import archive_files, compare_archive_to_tree, validate_dist


def write_zip(path: Path, root: Path, prefix: str) -> None:
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as archive:
        archive.write(root, f"{prefix}/") if root.is_file() else None
        if root.is_dir():
            for file in root.rglob("*"):
                if file.is_file():
                    archive.write(file, f"{prefix}/{file.relative_to(root).as_posix()}")


class BuildArtifactTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.dist = self.root / "dist"
        self.dist.mkdir()

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_valid_archive_matches_tree_byte_for_byte(self) -> None:
        source = self.dist / "html"
        source.mkdir()
        (source / "index.html").write_text("<h1>Book NL</h1>", encoding="utf-8")
        (source / "asset.js").write_text("const x = 1;", encoding="utf-8")
        archive = self.dist / "Book-NL-html.zip"
        write_zip(archive, source, "html")
        self.assertEqual(compare_archive_to_tree(archive, source, "html"), 2)

    def test_missing_archive_file_is_rejected(self) -> None:
        source = self.dist / "package"
        source.mkdir()
        (source / "README.txt").write_text("package", encoding="utf-8")
        archive = self.dist / "package.zip"
        with zipfile.ZipFile(archive, "w") as output:
            output.writestr("package/README.txt", "package")
        (source / "chapter.pdf").write_bytes(b"%PDF-" + b"x" * 100)
        with self.assertRaisesRegex(RuntimeError, "does not exactly match"):
            compare_archive_to_tree(archive, source, "package")

    def test_archive_path_traversal_is_rejected(self) -> None:
        archive = self.dist / "unsafe.zip"
        with zipfile.ZipFile(archive, "w") as output:
            output.writestr("package/../escape.txt", "no")
        with self.assertRaisesRegex(RuntimeError, "unsafe ZIP member path"):
            archive_files(archive, "package")

    def test_dot_segments_are_rejected(self) -> None:
        archive = self.dist / "dot-segment.zip"
        with zipfile.ZipFile(archive, "w") as output:
            output.writestr("package/./hidden.txt", "no")
        with self.assertRaisesRegex(RuntimeError, "unsafe ZIP member path"):
            archive_files(archive, "package")

    def test_symbolic_links_are_rejected(self) -> None:
        archive = self.dist / "symlink.zip"
        info = zipfile.ZipInfo("package/link")
        info.create_system = 3
        info.external_attr = (0o120777 << 16)
        with zipfile.ZipFile(archive, "w") as output:
            output.writestr(info, "target")
        with self.assertRaisesRegex(RuntimeError, "symbolic link"):
            archive_files(archive, "package")

    def test_unexpected_top_level_directory_is_rejected(self) -> None:
        archive = self.dist / "wrong-root.zip"
        with zipfile.ZipFile(archive, "w") as output:
            output.writestr("other/file.txt", "no")
        with self.assertRaisesRegex(RuntimeError, "unexpected top-level"):
            archive_files(archive, "package")

    def test_duplicate_zip_names_are_rejected(self) -> None:
        archive = self.dist / "duplicate.zip"
        with zipfile.ZipFile(archive, "w") as output:
            output.writestr("package/a.txt", "one")
            output.writestr("package/a.txt", "two")
        with self.assertRaisesRegex(RuntimeError, "duplicate member"):
            archive_files(archive, "package")

    def test_auxiliary_files_cannot_be_published(self) -> None:
        source = self.dist / "package"
        source.mkdir()
        (source / "chapter.log").write_text("build diagnostics", encoding="utf-8")
        archive = self.dist / "package.zip"
        write_zip(archive, source, "package")
        with self.assertRaisesRegex(RuntimeError, "auxiliary file leaked"):
            compare_archive_to_tree(archive, source, "package")

    def test_archive_byte_tampering_is_rejected(self) -> None:
        source = self.dist / "package"
        source.mkdir()
        (source / "README.txt").write_text("original", encoding="utf-8")
        archive = self.dist / "package.zip"
        with zipfile.ZipFile(archive, "w") as output:
            output.writestr("package/README.txt", "altered")
        with self.assertRaisesRegex(RuntimeError, "different bytes"):
            compare_archive_to_tree(archive, source, "package")

    def test_whole_dist_requires_all_publication_artifacts(self) -> None:
        with self.assertRaises(Exception):
            validate_dist(self.dist)


if __name__ == "__main__":
    unittest.main()
